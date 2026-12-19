import json
import time
from urllib.error import HTTPError
from urllib.request import urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from register.telegram import get_telegram_bot_username, process_telegram_update


class Command(BaseCommand):
    help = 'Run the Telegram bot using long polling.'

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError('TELEGRAM_BOT_TOKEN is not configured.')
        username = get_telegram_bot_username()
        self.stdout.write(f'Polling Telegram bot @{username}')
        offset = 0
        try:
            while True:
                url = f'https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/getUpdates?offset={offset}&timeout=25'
                with urlopen(url, timeout=35) as response:
                    data = json.loads(response.read().decode('utf-8'))
                if not data.get('ok'):
                    raise CommandError(f"Telegram API xatosi: {data.get('description', 'Nomaʼlum xato')}")
                for update in data.get('result', []):
                    update_id = update.get('update_id')
                    if update_id is not None:
                        offset = max(offset, update_id + 1)
                    process_telegram_update(update)
                time.sleep(0.1)
        except KeyboardInterrupt:
            self.stdout.write('Polling stopped.')
        except HTTPError as error:
            try:
                details = json.loads(error.read().decode('utf-8'))
                description = details.get('description', str(error))
            except (UnicodeDecodeError, json.JSONDecodeError):
                description = str(error)
            if error.code == 409:
                raise CommandError(
                    f'Telegram webhook faol. Polling uchun webhookni oʻchiring. Telegram javobi: {description}'
                ) from error
            raise CommandError(f'Telegram API xatosi (HTTP {error.code}): {description}') from error
