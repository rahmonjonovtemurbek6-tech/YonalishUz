import json

from django.conf import settings

from register.telegram import send_telegram_message
from register.models import TelegramAccount
from .models import Notification, PushSubscription


def deliver_notification(notification_id):
    notification = Notification.objects.select_related('user').filter(pk=notification_id).first()
    if not notification:
        return
    account = TelegramAccount.objects.filter(user=notification.user).first()
    if account and settings.TELEGRAM_BOT_TOKEN:
        send_telegram_message(account.chat_id, f'{notification.title}\n{notification.message}')

    if not (settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY):
        return
    try:
        from pywebpush import webpush
        subscription = PushSubscription.objects.filter(user=notification.user)
        payload = json.dumps({
            'title': notification.title,
            'body': notification.message,
        })
        for item in subscription:
            webpush(
                subscription_info={
                    'endpoint': item.endpoint,
                    'keys': {'p256dh': item.p256dh, 'auth': item.auth},
                },
                data=payload,
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={'sub': settings.VAPID_SUBJECT},
            )
    except Exception:
        return
