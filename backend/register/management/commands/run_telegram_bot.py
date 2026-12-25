import json
import logging
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from register.telegram import get_telegram_bot_username, process_telegram_update

logger = logging.getLogger(__name__)
MAX_RETRY_DELAY = 30


class Command(BaseCommand):
    help = 'Run the Telegram bot using long polling.'

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError('TELEGRAM_BOT_TOKEN is not configured.')
        username = get_telegram_bot_username()
        self.stdout.write(f'Polling Telegram bot @{username}')
        offset = 0
        retry_delay = 1
        try:
            while True:
                url = f'https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/getUpdates?offset={offset}&timeout=25'
                try:
                    with urlopen(url, timeout=35) as response:
                        data = json.loads(response.read().decode('utf-8'))
                except HTTPError as error:
                    # Rate limits and Telegram server errors pass; anything else needs a fix.
                    if error.code != 429 and error.code < 500:
                        self._fail(error)
                    retry_delay = self._wait(error, retry_delay)
                    continue
                except (OSError, HTTPException, ValueError) as error:
                    # Connection resets, timeouts and truncated responses.
                    retry_delay = self._wait(error, retry_delay)
                    continue
                retry_delay = 1
                if not data.get('ok'):
                    raise CommandError(f"Telegram API xatosi: {data.get('description', 'Nomaʼlum xato')}")
                for update in data.get('result', []):
                    update_id = update.get('update_id')
                    if update_id is not None:
                        offset = max(offset, update_id + 1)
                    close_old_connections()
                    try:
                        process_telegram_update(update)
                    except Exception:
                        logger.exception('Telegram update %s failed', update_id)
                time.sleep(0.1)
        except KeyboardInterrupt:
            self.stdout.write('Polling stopped.')

    def _wait(self, error, delay):
        self.stderr.write(f'Telegram bilan aloqa xatosi: {error}. {delay} s dan keyin qayta uriniladi.')
        time.sleep(delay)
        return min(delay * 2, MAX_RETRY_DELAY)

    def _fail(self, error):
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
