import json
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Configure the Telegram bot webhook.'

    def add_arguments(self, parser):
        parser.add_argument('url')

    def handle(self, *args, **options):
        url = options['url']
        if not url.startswith('https://'):
            raise CommandError('Telegram webhook requires HTTPS.')
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError('TELEGRAM_BOT_TOKEN is not configured.')
        if not settings.TELEGRAM_WEBHOOK_SECRET:
            raise CommandError('TELEGRAM_WEBHOOK_SECRET is not configured.')
        payload = json.dumps({
            'url': url,
            'secret_token': settings.TELEGRAM_WEBHOOK_SECRET,
        }).encode('utf-8')
        request = Request(
            f'https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/setWebhook',
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        with urlopen(request, timeout=15) as response:
            json.loads(response.read().decode('utf-8'))
        self.stdout.write('Telegram webhook configured.')
