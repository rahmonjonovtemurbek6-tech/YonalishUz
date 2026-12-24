from rest_framework.throttling import AnonRateThrottle
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from .models import PasswordResetCode, Profile, TelegramAccount, TelegramLoginCode
from .sms import send_sms
from .telegram import (
    create_telegram_link,
    get_telegram_bot_username,
    hash_telegram_code,
    process_telegram_update,
    send_telegram_message,
)
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
    ProfileUpdateSerializer,
    ChangePasswordSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    TelegramLoginCodeRequestSerializer,
    TelegramLoginCodeConfirmSerializer,
)


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {'access': str(refresh.access_token), 'refresh': str(refresh)}


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {'user': UserSerializer(user, context={'request': request}).data, **tokens_for(user)},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        return Response({'user': UserSerializer(user, context={'request': request}).data, **tokens_for(user)})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass
        return Response({'detail': 'Tizimdan muvaffaqiyatli chiqdingiz.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        return Response(UserSerializer(request.user, context={'request': request}).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, context={'user': request.user}, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.update(request.user, serializer.validated_data)
        return Response(UserSerializer(user, context={'request': request}).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'user': request.user})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'detail': 'Parol muvaffaqiyatli yangilandi.'})


def find_reset_user(phone):
    if phone:
        profile = Profile.objects.select_related('user').filter(phone=phone).first()
        return profile.user if profile else None
    return None


def reset_user_from(data):
    if data['phone']:
        return find_reset_user(data['phone'])
    users = list(get_user_model().objects.filter(email__iexact=data['email'], is_active=True)[:2])
    return users[0] if len(users) == 1 else None


class ResetThrottle(AnonRateThrottle):
    # Kodni tanlab topishga (brute force) qarshi cheklov
    scope = 'password_reset'
    rate = '10/hour'


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ResetThrottle]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        user = reset_user_from(serializer.validated_data)
        if user:
            PasswordResetCode.objects.filter(user=user, is_used=False).update(is_used=True)
            code = f'{secrets.randbelow(900000) + 100000}'
            PasswordResetCode.objects.create(
                user=user,
                code=code,
                expires_at=timezone.now() + timedelta(minutes=15),
            )
            if phone:
                message = f'YonalishUz parolni tiklash kodi: {code}. Kod 15 daqiqa amal qiladi.'
                account = TelegramAccount.objects.filter(user=user).first()
                sent = send_telegram_message(account.chat_id, message) if account else False
                if not sent:
                    send_sms(phone, message)
            else:
                send_mail('YonalishUz: parolni tiklash', f'Tiklash kodi: {code}. Kod 15 daqiqa amal qiladi.',
                          settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)

        return Response({
            'detail': 'Agar akkaunt mavjud boʻlsa, kod ulangan Telegram botga yoki SMS orqali yuborildi.',
        })


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ResetThrottle]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data['code'].strip()
        new_password = serializer.validated_data['new_password']

        user = reset_user_from(serializer.validated_data)
        if not user:
            return Response({'detail': 'Maʼlumot yoki tasdiqlash kodi notoʻgʻri.'}, status=status.HTTP_400_BAD_REQUEST)

        reset_obj = PasswordResetCode.objects.filter(
            user=user,
            code=code,
            is_used=False,
            expires_at__gt=timezone.now(),
        ).first()
        if not reset_obj:
            return Response({'detail': 'Kod notoʻgʻri yoki muddati tugagan.'}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        reset_obj.is_used = True
        reset_obj.save()
        return Response({'detail': 'Parol muvaffaqiyatli tiklandi. Endi tizimga kirishingiz mumkin.'})


class TelegramLinkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        account = TelegramAccount.objects.filter(user=request.user).first()
        bot_username = get_telegram_bot_username()
        return Response({
            'linked': bool(account),
            'username': account.username if account else '',
            'bot_configured': bool(bot_username),
        })

    def post(self, request):
        link = create_telegram_link(request.user)
        if not link:
            return Response(
                {'detail': 'Telegram bot hali serverda sozlanmagan.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({'url': link, 'expires_in_minutes': settings.TELEGRAM_LINK_TOKEN_TTL_MINUTES})

    def delete(self, request):
        TelegramAccount.objects.filter(user=request.user).delete()
        return Response({'linked': False})


class TelegramBotInfoView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        username = get_telegram_bot_username()
        start = request.query_params.get('start', '')
        start = start if start in {'register', 'login'} else ''
        bot_url = f'https://t.me/{username}' if username else ''
        if bot_url and start:
            bot_url += f'?start={start}'
        return Response({
            'configured': bool(username),
            'url': bot_url,
        })


class TelegramLoginCodeRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TelegramLoginCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        response_data = {
            'detail': 'Agar raqam Telegram akkauntga ulangan boʻlsa, kirish kodi botga yuborildi.',
        }
        profile = Profile.objects.select_related('user').filter(phone=phone).first()
        if not profile or not profile.user.is_active:
            return Response(response_data)
        account = TelegramAccount.objects.filter(user=profile.user).first()
        if not account:
            return Response(response_data)

        now = timezone.now()
        with transaction.atomic():
            User.objects.select_for_update().get(pk=profile.user_id)
            recent_code = TelegramLoginCode.objects.filter(
                user=profile.user,
                used_at__isnull=True,
                expires_at__gt=now,
                created_at__gte=now - timedelta(seconds=60),
            ).exists()
            if recent_code:
                return Response(response_data)

            TelegramLoginCode.objects.filter(
                user=profile.user,
                used_at__isnull=True,
            ).update(used_at=now)
            code = f'{secrets.randbelow(900000) + 100000}'
            login_code = TelegramLoginCode.objects.create(
                user=profile.user,
                code_hash=hash_telegram_code(code),
                expires_at=now + timedelta(minutes=5),
            )
            if not send_telegram_message(
                account.chat_id,
                f'YoʻnalishUz saytiga kirish kodi: {code}. Kod 5 daqiqa amal qiladi.',
            ):
                login_code.used_at = timezone.now()
                login_code.save(update_fields=['used_at'])
                return Response(
                    {'detail': 'Kodni Telegramga yuborib boʻlmadi. Bot sozlamasini tekshiring.'},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

        return Response(response_data)


class TelegramLoginCodeConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TelegramLoginCodeConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        code = serializer.validated_data['code']
        invalid_response = Response(
            {'detail': 'Telefon raqami yoki kod notoʻgʻri, muddati tugagan.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

        with transaction.atomic():
            profile = Profile.objects.select_for_update().select_related('user').filter(phone=phone).first()
            if not profile or not profile.user.is_active:
                return invalid_response
            if not TelegramAccount.objects.filter(user=profile.user).exists():
                return invalid_response
            login_code = TelegramLoginCode.objects.select_for_update().filter(
                user=profile.user,
                used_at__isnull=True,
                expires_at__gt=timezone.now(),
            ).first()
            if not login_code:
                return invalid_response

            if not secrets.compare_digest(hash_telegram_code(code), login_code.code_hash):
                login_code.attempts += 1
                update_fields = ['attempts']
                if login_code.attempts >= 5:
                    login_code.used_at = timezone.now()
                    update_fields.append('used_at')
                login_code.save(update_fields=update_fields)
                return invalid_response

            login_code.used_at = timezone.now()
            login_code.save(update_fields=['used_at'])
            user = profile.user

        return Response({
            'user': UserSerializer(user, context={'request': request}).data,
            **tokens_for(user),
        })


class TelegramWebhookView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        expected_secret = settings.TELEGRAM_WEBHOOK_SECRET
        provided_secret = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
        if not expected_secret or not settings.TELEGRAM_BOT_TOKEN:
            return Response({'detail': 'Telegram webhook serverda sozlanmagan.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        if not secrets.compare_digest(provided_secret, expected_secret):
            return Response({'detail': 'Webhook token notoʻgʻri.'}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            return Response({'detail': 'Telegram update notoʻgʻri formatda.'}, status=status.HTTP_400_BAD_REQUEST)
        process_telegram_update(request.data)
        return Response({'ok': True})
