import os

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from register.models import Profile


class Command(BaseCommand):
    help = 'Production bazasida environment maʼlumotlari bilan admin profil yaratadi yoki yangilaydi.'

    def handle(self, *args, **options):
        username = os.environ.get('ADMIN_USERNAME', '').strip()
        password = os.environ.get('ADMIN_PASSWORD', '').strip()

        if not username or not password:
            self.stdout.write(self.style.WARNING('ADMIN_USERNAME yoki ADMIN_PASSWORD sozlanmagan; admin yaratilmadi.'))
            return

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': os.environ.get('ADMIN_FIRST_NAME', 'Admin').strip(),
                'email': os.environ.get('ADMIN_EMAIL', '').strip(),
                'is_staff': True,
                'is_superuser': True,
                'is_active': True,
            },
        )
        user.first_name = os.environ.get('ADMIN_FIRST_NAME', 'Admin').strip()
        user.email = os.environ.get('ADMIN_EMAIL', '').strip()
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.set_password(password)
        user.save()
        Profile.objects.get_or_create(user=user)

        action = 'yaratildi' if created else 'yangilandi'
        self.stdout.write(self.style.SUCCESS(f'{username} admin profili {action}.'))
