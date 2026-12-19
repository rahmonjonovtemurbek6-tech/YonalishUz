import re
from django.db import transaction
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from courses.validators import validate_image_file
from .models import (
    Profile,
    ensure_profile,
    calculate_level,
    level_title,
    next_level_xp,
    XP_PER_LEVEL,
)


def normalize_phone(value: str):
    if value is None:
        return None
    stripped = str(value).strip()
    if not stripped:
        return None
    phone = re.sub(r'[^\d+]', '', stripped)
    if not re.fullmatch(r'\+998\d{9}', phone):
        raise serializers.ValidationError('Telefon +998 XX XXX XX XX koʻrinishida boʻlishi kerak.')
    return phone


class UserSerializer(serializers.ModelSerializer):
    """Frontendga qaytariladigan foydalanuvchi ma'lumotlari."""
    name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    bio = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    xp = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    level_title = serializers.SerializerMethodField()
    next_level_xp = serializers.SerializerMethodField()
    level_progress_percent = serializers.SerializerMethodField()
    streak_days = serializers.SerializerMethodField()
    longest_streak = serializers.SerializerMethodField()
    daily_goal_minutes = serializers.SerializerMethodField()
    reminder_enabled = serializers.SerializerMethodField()
    reminder_time = serializers.SerializerMethodField()
    dark_mode = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'last_name', 'name', 'email',
            'phone', 'avatar', 'bio', 'is_staff', 'is_superuser', 'role',
            'date_joined', 'xp', 'level', 'level_title', 'next_level_xp',
            'level_progress_percent', 'streak_days', 'longest_streak',
            'daily_goal_minutes', 'reminder_enabled', 'reminder_time', 'dark_mode',
        ]

    def _profile(self, user):
        return ensure_profile(user)

    def get_name(self, user):
        full = f'{user.first_name} {user.last_name}'.strip()
        return full or user.username

    def get_phone(self, user):
        return self._profile(user).phone

    def get_avatar(self, user):
        avatar = self._profile(user).avatar
        if not avatar:
            return None
        request = self.context.get('request')
        url = avatar.url
        return request.build_absolute_uri(url) if request else url

    def get_bio(self, user):
        return self._profile(user).bio

    def get_role(self, user):
        return 'admin' if (user.is_staff or user.is_superuser) else 'student'

    def get_xp(self, user):
        return self._profile(user).xp

    def get_level(self, user):
        p = self._profile(user)
        return calculate_level(p.xp)

    def get_level_title(self, user):
        return level_title(self.get_level(user))

    def get_next_level_xp(self, user):
        return next_level_xp(self.get_level(user))

    def get_level_progress_percent(self, user):
        xp = self._profile(user).xp
        return int((xp % XP_PER_LEVEL) / XP_PER_LEVEL * 100)

    def get_streak_days(self, user):
        return self._profile(user).streak_days

    def get_longest_streak(self, user):
        return self._profile(user).longest_streak

    def get_daily_goal_minutes(self, user):
        return self._profile(user).daily_goal_minutes

    def get_reminder_enabled(self, user):
        return self._profile(user).reminder_enabled

    def get_reminder_time(self, user):
        t = self._profile(user).reminder_time
        return t.strftime('%H:%M') if t else '19:00'

    def get_dark_mode(self, user):
        return self._profile(user).dark_mode


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    username = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(
        write_only=True, min_length=8,
        error_messages={'min_length': 'Parol kamida 8 ta belgidan iborat boʻlishi kerak.'},
    )

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Bu email bilan allaqachon roʻyxatdan oʻtilgan.')
        return value

    def validate_username(self, value):
        value = value.strip()
        if not value:
            return ''
        if not re.fullmatch(r'[A-Za-z0-9_.-]{3,30}', value):
            raise serializers.ValidationError('Username 3-30 ta harf, raqam yoki _ . - belgisidan iborat boʻlishi kerak.')
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('Bu username allaqachon band.')
        return value

    def validate_phone(self, value):
        phone = normalize_phone(value)
        if not phone:
            raise serializers.ValidationError('Telefon raqam kiritilishi shart.')
        if Profile.objects.filter(phone=phone).exists():
            raise serializers.ValidationError('Bu telefon raqam allaqachon roʻyxatdan oʻtgan.')
        return phone

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, data):
        username = data.get('username') or data['email']
        if User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError({'email': ['Bu email/username band.']})
        parts = data['name'].strip().split(None, 1)
        first_name = parts[0]
        last_name = data.get('last_name', '').strip() or (parts[1] if len(parts) > 1 else '')
        user = User.objects.create_user(
            username=username,
            email=data['email'],
            password=data['password'],
            first_name=first_name,
            last_name=last_name,
        )
        Profile.objects.create(user=user, phone=data['phone'])
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.CharField()  # Email yoki username qabul qiladi
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        identifier = data['email'].strip()
        password = data['password']
        user = authenticate(username=identifier, password=password)
        if user is None:
            matched = User.objects.filter(email__iexact=identifier).first()
            if matched:
                user = authenticate(username=matched.username, password=password)
        if user is None:
            raise serializers.ValidationError({'detail': ['Email/username yoki parol notoʻgʻri.']})
        if not user.is_active:
            raise serializers.ValidationError({'detail': ['Bu akkaunt bloklangan.']})
        ensure_profile(user)
        data['user'] = user
        return data


class ProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=False)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    username = serializers.CharField(max_length=150, required=False)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    bio = serializers.CharField(max_length=500, required=False, allow_blank=True)
    avatar = serializers.ImageField(required=False, allow_null=True)
    daily_goal_minutes = serializers.IntegerField(min_value=5, max_value=360, required=False)
    reminder_enabled = serializers.BooleanField(required=False)
    reminder_time = serializers.TimeField(required=False)
    dark_mode = serializers.BooleanField(required=False)

    def validate_avatar(self, value):
        if value:
            validate_image_file(value)
        return value

    def validate_username(self, value):
        value = value.strip()
        if not re.fullmatch(r'[A-Za-z0-9_.-]{3,150}', value):
            raise serializers.ValidationError('Username kamida 3 ta belgidan iborat boʻlishi kerak.')
        user = self.context['user']
        if User.objects.filter(username__iexact=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('Bu username allaqachon band.')
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        user = self.context['user']
        if User.objects.filter(email__iexact=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('Bu email boshqa akkauntga biriktirilgan.')
        return value

    def validate_phone(self, value):
        phone = normalize_phone(value)
        if phone:
            user = self.context['user']
            if Profile.objects.filter(phone=phone).exclude(user=user).exists():
                raise serializers.ValidationError('Bu telefon raqam boshqa akkauntga biriktirilgan.')
        return phone

    @transaction.atomic
    def update(self, user, validated_data):
        profile = ensure_profile(user)
        for field in ('first_name', 'last_name', 'username', 'email'):
            if field in validated_data:
                setattr(user, field, validated_data[field])
        user.save()

        for field in ('phone', 'bio', 'daily_goal_minutes', 'reminder_enabled', 'reminder_time', 'dark_mode'):
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        if 'avatar' in validated_data:
            profile.avatar = validated_data['avatar']
        profile.save()
        return user


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context['user']
        if not user.check_password(value):
            raise serializers.ValidationError('Joriy parol notoʻgʻri.')
        return value

    def validate_new_password(self, value):
        validate_password(value, user=self.context['user'])
        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)

    def validate(self, data):
        email = (data.get('email') or '').strip()
        phone = normalize_phone(data.get('phone') or '') if data.get('phone') else None
        if not email and not phone:
            raise serializers.ValidationError('Email yoki telefon raqamingizni kiriting (+998XXXXXXXXX).')
        data['email'] = email
        data['phone'] = phone
        return data


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    code = serializers.CharField(max_length=6)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        email = (data.get('email') or '').strip()
        phone = normalize_phone(data.get('phone') or '') if data.get('phone') else None
        if not email and not phone:
            raise serializers.ValidationError('Email yoki telefon raqamingizni kiriting.')
        data['email'] = email
        data['phone'] = phone
        return data

    def validate_new_password(self, value):
        validate_password(value)
        return value


class TelegramLoginCodeRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)

    def validate_phone(self, value):
        phone = normalize_phone(value)
        if not phone:
            raise serializers.ValidationError('Telefon raqamingizni kiriting.')
        return phone


class TelegramLoginCodeConfirmSerializer(TelegramLoginCodeRequestSerializer):
    code = serializers.RegexField(r'^[0-9]{6}$')
