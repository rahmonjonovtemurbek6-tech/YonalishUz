import hashlib
import json
import secrets
from datetime import timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from .models import (
    Profile,
    TelegramAccount,
    TelegramLinkToken,
    TelegramLoginCode,
    TelegramRegistration,
)


def hash_link_token(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def hash_telegram_code(code):
    return hashlib.sha256(str(code).encode('utf-8')).hexdigest()


def normalize_phone(phone):
    digits = ''.join(char for char in str(phone) if char.isdigit())
    if not digits:
        return ''
    if digits.startswith('998') and len(digits) == 12:
        return '+' + digits
    if len(digits) == 9:
        return '+998' + digits
    return '+' + digits


def get_telegram_bot_username():
    if settings.TELEGRAM_BOT_USERNAME:
        return settings.TELEGRAM_BOT_USERNAME
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        return ''
    try:
        request = Request(f'https://api.telegram.org/bot{token}/getMe', method='GET')
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
        if data.get('ok'):
            return data.get('result', {}).get('username', '')
    except Exception:
        return ''
    return ''


def send_telegram_message(chat_id, text, reply_markup=None):
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        return False
    message = {'chat_id': chat_id, 'text': text}
    if reply_markup is not None:
        message['reply_markup'] = reply_markup
    payload = json.dumps(message).encode('utf-8')
    request = Request(
        f'https://api.telegram.org/bot{token}/sendMessage',
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
        return bool(data.get('ok'))
    except Exception:
        return False


def create_telegram_link(user):
    token = settings.TELEGRAM_BOT_TOKEN
    username = get_telegram_bot_username()
    if not token or not username:
        return None
    raw_token = secrets.token_urlsafe(32)
    TelegramLinkToken.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
    TelegramLinkToken.objects.create(
        user=user,
        token_hash=hash_link_token(raw_token),
        expires_at=timezone.now() + timedelta(minutes=settings.TELEGRAM_LINK_TOKEN_TTL_MINUTES),
    )
    return f'https://t.me/{username}?start={urlencode({"start": raw_token}).split("=", 1)[1]}'


def _chat_and_sender(message):
    chat = message.get('chat') or {}
    sender = message.get('from') or {}
    return chat, sender


def _process_start(message):
    chat, sender = _chat_and_sender(message)
    chat_id = chat.get('id')
    text = str(message.get('text') or '')
    parts = text.split(maxsplit=1)
    if len(parts) < 2 or not chat_id:
        return
    raw_token = parts[1].strip()
    token = TelegramLinkToken.objects.select_related('user').filter(
        token_hash=hash_link_token(raw_token),
        used_at__isnull=True,
        expires_at__gt=timezone.now(),
    ).first()
    if not token:
        send_telegram_message(chat_id, 'Link muddati tugagan yoki allaqachon ishlatilgan.')
        return
    with transaction.atomic():
        TelegramAccount.objects.update_or_create(
            user=token.user,
            defaults={
                'chat_id': chat_id,
                'username': sender.get('username', ''),
            },
        )
        token.used_at = timezone.now()
        token.save(update_fields=['used_at'])
    send_telegram_message(chat_id, 'Telegram akkauntingiz YoʻnalishUz akkauntiga ulandi.')


def _start_registration(chat_id):
    TelegramRegistration.objects.update_or_create(
        chat_id=chat_id,
        defaults={
            'phone': '',
            'name': '',
            'code_hash': '',
            'stage': 'phone',
            'attempts': 0,
            'expires_at': timezone.now() + timedelta(minutes=15),
        },
    )
    _send_registration_phone_prompt(chat_id)


def _send_registration_phone_prompt(chat_id, text='Roʻyxatdan oʻtish uchun telefon raqamingizni yuboring.'):
    send_telegram_message(
        chat_id,
        text,
        reply_markup={
            'keyboard': [[{'text': '📱 Telefon raqamimni yuborish', 'request_contact': True}]],
            'resize_keyboard': True,
            'one_time_keyboard': True,
        },
    )


def _send_login_instructions(chat_id):
    account = TelegramAccount.objects.filter(chat_id=chat_id).select_related('user').first()
    if account:
        send_telegram_message(
            chat_id,
            'Kirish kodi shu Telegram chatiga yuboriladi. Saytdagi telefon raqamingizni kiriting.',
        )
    else:
        send_telegram_message(chat_id, 'Avval sayt akkauntingizni Telegram botga ulang.')


def _send_welcome(chat_id):
    send_telegram_message(
        chat_id,
        'Assalomu alaykum! YoʻnalishUz botiga xush kelibsiz.\n'
        'Roʻyxatdan oʻtish uchun /register yuboring.\n'
        'Akkaunt ulangan boʻlsa, /login yuboring.',
    )


def process_telegram_update(update):
    message = update.get('message') or update.get('edited_message')
    if not isinstance(message, dict):
        return
    chat, sender = _chat_and_sender(message)
    chat_id = chat.get('id')
    if not chat_id:
        return
    text = str(message.get('text') or '').strip()
    command, _, argument = text.partition(' ')
    command = command.split('@', 1)[0].lower()
    argument = argument.strip()

    if command == '/start':
        if argument == 'register':
            _start_registration(chat_id)
        elif argument == 'login':
            _send_login_instructions(chat_id)
        elif argument:
            _process_start(message)
        else:
            _send_welcome(chat_id)
        return

    if command == '/login':
        _send_login_instructions(chat_id)
        return

    if command == '/register':
        _start_registration(chat_id)
        return

    registration = TelegramRegistration.objects.filter(chat_id=chat_id).first()
    if not registration or registration.expires_at <= timezone.now():
        if registration:
            registration.delete()
            send_telegram_message(chat_id, 'Roʻyxatdan oʻtish vaqti tugadi. Qayta boshlash uchun /register yuboring.')
        else:
            _send_welcome(chat_id)
        return

    contact = message.get('contact')
    if registration.stage == 'phone':
        if not isinstance(contact, dict) or contact.get('user_id') != chat_id:
            _send_registration_phone_prompt(
                chat_id,
                'Iltimos, quyidagi tugma orqali oʻz telefon raqamingizni yuboring.',
            )
            return
        phone = normalize_phone(contact.get('phone_number'))
        if not phone:
            _send_registration_phone_prompt(chat_id, 'Telefon raqami notoʻgʻri. Tugma orqali qayta yuboring.')
            return
        registration.phone = phone
        registration.stage = 'name'
        registration.save(update_fields=['phone', 'stage'])
        send_telegram_message(
            chat_id,
            'Ism va familiyangizni kiriting.',
            reply_markup={'remove_keyboard': True},
        )
        return

    if registration.stage == 'name':
        name = text.strip()
        if len(name) < 2:
            send_telegram_message(chat_id, 'Ism va familiyani toʻliq kiriting.')
            return
        registration.name = name
        registration.stage = 'code'
        code = f'{secrets.randbelow(900000) + 100000}'
        registration.code_hash = hash_telegram_code(code)
        registration.expires_at = timezone.now() + timedelta(minutes=5)
        registration.save(update_fields=['name', 'stage', 'code_hash', 'expires_at'])
        send_telegram_message(chat_id, f'Tasdiqlash kodingiz: {code}\nKod 5 daqiqa amal qiladi.')
        return

    if registration.stage == 'code':
        if not secrets.compare_digest(hash_telegram_code(text), registration.code_hash):
            registration.attempts += 1
            if registration.attempts >= 5:
                registration.delete()
                send_telegram_message(chat_id, 'Juda koʻp xato urinish. /register orqali qayta boshlang.')
            else:
                registration.save(update_fields=['attempts'])
                send_telegram_message(chat_id, 'Tasdiqlash kodi notoʻgʻri.')
            return
        if Profile.objects.filter(phone=registration.phone).exists():
            registration.delete()
            send_telegram_message(chat_id, 'Bu telefon raqami bilan akkaunt mavjud.')
            return

        name_parts = registration.name.split(maxsplit=1)
        username = f'tg_{chat_id}'
        user = User.objects.create(
            username=username,
            first_name=name_parts[0],
            last_name=name_parts[1] if len(name_parts) > 1 else '',
        )
        user.set_unusable_password()
        user.save(update_fields=['password'])
        Profile.objects.create(user=user, phone=registration.phone)
        TelegramAccount.objects.update_or_create(
            user=user,
            defaults={
                'chat_id': chat_id,
                'username': sender.get('username', ''),
            },
        )
        registration.delete()
        send_telegram_message(
            chat_id,
            'Tasdiqlandi! YoʻnalishUz akkauntingiz yaratildi. Saytga qaytib, telefon raqamingiz bilan Telegram kodini soʻrang.',
        )
