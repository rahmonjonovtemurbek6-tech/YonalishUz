from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .delivery import deliver_notification
from .models import Notification


@receiver(post_save, sender=Notification)
def schedule_notification_delivery(sender, instance, created, **kwargs):
    if created:
        notification_id = instance.pk
        transaction.on_commit(
            lambda: deliver_notification(notification_id),
            robust=True,
        )
