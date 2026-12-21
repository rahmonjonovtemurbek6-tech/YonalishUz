import json

from django.conf import settings
from pywebpush import webpush

from register.telegram import send_telegram_message
from register.models import TelegramAccount
from .models import Notification, PushSubscription


def send_web_push(user, notification):
    if not (settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY):
        return

    payload = json.dumps({
        'title': notification.title,
        'body': notification.message,
    })
    subscriptions = PushSubscription.objects.filter(user=user)
    for subscription in subscriptions:
        webpush(
            subscription_info={
                'endpoint': subscription.endpoint,
                'keys': {
                    'p256dh': subscription.p256dh,
                    'auth': subscription.auth,
                },
            },
            data=payload,
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={'sub': settings.VAPID_SUBJECT},
            timeout=5,
        )


def deliver_notification(notification_id):
    notification = Notification.objects.select_related('user').filter(pk=notification_id).first()
    if not notification:
        return
    account = TelegramAccount.objects.filter(user=notification.user).first()
    if account and settings.TELEGRAM_BOT_TOKEN:
        send_telegram_message(account.chat_id, f'{notification.title}\n\n{notification.message}')

    send_web_push(notification.user, notification)
