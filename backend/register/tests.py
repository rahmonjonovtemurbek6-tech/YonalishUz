import json
from datetime import timedelta
from io import BytesIO, StringIO
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from django.contrib.auth.models import User

from .models import (
    PasswordResetCode,
    Profile,
    TelegramAccount,
    TelegramLinkToken,
    TelegramLoginCode,
    TelegramRegistration,
)
from .telegram import hash_link_token, process_telegram_update, send_telegram_message


class TelegramAccountLinkTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='telegram-student',
            email='telegram-student@example.test',
            password='StrongPassword123!',
        )
        self.client.force_authenticate(user=self.user)

    @override_settings(TELEGRAM_BOT_TOKEN='bot-secret')
    @patch('register.telegram.urlopen')
    def test_send_telegram_message_includes_reply_keyboard(self, urlopen):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"ok":true}'
        urlopen.return_value = response
        reply_markup = {
            'keyboard': [[{'text': 'Telefon raqamimni yuborish', 'request_contact': True}]],
            'resize_keyboard': True,
            'one_time_keyboard': True,
        }

        self.assertTrue(send_telegram_message(884400, 'Telefonni yuboring', reply_markup=reply_markup))

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode('utf-8'))
        self.assertEqual(payload['reply_markup'], reply_markup)

    @patch('register.views.send_sms')
    @patch('register.views.send_telegram_message', return_value=True)
    def test_password_reset_sends_phone_code_to_linked_telegram(self, send_telegram, send_sms):
        chat_id = 884400
        Profile.objects.create(user=self.user, phone='+998901234567')
        TelegramAccount.objects.create(user=self.user, chat_id=chat_id)

        response = self.client.post(
            '/api/password-reset/request/',
            {'phone': '+998 90 123 45 67'},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('dev_code', response.data)
        send_telegram.assert_called_once()
        self.assertEqual(send_telegram.call_args.args[0], chat_id)
        code = send_telegram.call_args.args[1].split('YonalishUz parolni tiklash kodi: ')[1].split('.')[0]
        send_sms.assert_not_called()
        self.assertTrue(PasswordResetCode.objects.filter(user=self.user, code=code, is_used=False).exists())

        confirmed = self.client.post(
            '/api/password-reset/confirm/',
            {
                'phone': '+998901234567',
                'code': code,
                'new_password': 'AnotherStrongPassword456!',
            },
            format='json',
        )
        self.assertEqual(confirmed.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('AnotherStrongPassword456!'))

    @override_settings(TELEGRAM_BOT_TOKEN='bot-secret', TELEGRAM_BOT_USERNAME='yonalishuz_bot')
    def test_public_bot_info_contains_link_but_never_the_bot_token(self):
        response = self.client.get('/api/telegram/bot/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['configured'])
        self.assertEqual(response.data['url'], 'https://t.me/yonalishuz_bot')
        self.assertNotIn('bot-secret', str(response.data))

    @override_settings(TELEGRAM_BOT_TOKEN='bot-secret', TELEGRAM_BOT_USERNAME='yonalishuz_bot')
    def test_registration_button_deep_link_starts_bot_registration(self):
        response = self.client.get('/api/telegram/bot/?start=register')
        self.assertEqual(response.data['url'], 'https://t.me/yonalishuz_bot?start=register')

    @override_settings(TELEGRAM_BOT_TOKEN='lookup-token', TELEGRAM_BOT_USERNAME='')
    @patch('register.telegram.urlopen')
    def test_public_bot_info_discovers_username_from_token(self, urlopen):
        response_body = MagicMock()
        response_body.__enter__.return_value.read.return_value = json.dumps({
            'ok': True,
            'result': {'username': 'discovered_bot'},
        }).encode()
        urlopen.return_value = response_body

        response = self.client.get('/api/telegram/bot/')

        self.assertTrue(response.data['configured'])
        self.assertEqual(response.data['url'], 'https://t.me/discovered_bot')
        self.assertNotIn('lookup-token', str(response.data))
        self.assertTrue(urlopen.call_args.args[0].full_url.endswith('/getMe'))

    @override_settings(TELEGRAM_BOT_TOKEN='', TELEGRAM_BOT_USERNAME='')
    def test_link_requires_bot_configuration(self):
        response = self.client.post('/api/telegram/link/')
        self.assertEqual(response.status_code, 503)

    @override_settings(
        TELEGRAM_BOT_TOKEN='test-token',
        TELEGRAM_BOT_USERNAME='test_yonalishuz_bot',
        TELEGRAM_WEBHOOK_SECRET='webhook-secret',
    )
    @patch('register.telegram.send_telegram_message')
    def test_one_time_deep_link_connects_account(self, send_message):
        link_response = self.client.post('/api/telegram/link/')
        self.assertEqual(link_response.status_code, 200)
        bot_url = urlparse(link_response.data['url'])
        raw_token = parse_qs(bot_url.query)['start'][0]
        self.assertFalse(TelegramLinkToken.objects.filter(token_hash=raw_token).exists())
        link_token = TelegramLinkToken.objects.get(user=self.user)
        self.assertEqual(link_token.token_hash, hash_link_token(raw_token))

        payload = {
            'message': {
                'text': f'/start {raw_token}',
                'chat': {'id': 884411, 'type': 'private'},
                'from': {'username': 'learner'},
            },
        }
        with self.captureOnCommitCallbacks(execute=True):
            linked = self.client.post(
                '/api/telegram/webhook/',
                payload,
                format='json',
                HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN='webhook-secret',
            )
        self.assertEqual(linked.status_code, 200)
        account = TelegramAccount.objects.get(user=self.user)
        self.assertEqual(account.chat_id, 884411)
        self.assertEqual(account.username, 'learner')
        self.assertIsNotNone(TelegramLinkToken.objects.get(pk=link_token.pk).used_at)
        send_message.assert_called_once()

        replay = self.client.post(
            '/api/telegram/webhook/',
            payload,
            format='json',
            HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN='webhook-secret',
        )
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(TelegramAccount.objects.count(), 1)

    @override_settings(
        TELEGRAM_BOT_TOKEN='test-token',
        TELEGRAM_BOT_USERNAME='test_yonalishuz_bot',
        TELEGRAM_WEBHOOK_SECRET='webhook-secret',
    )
    def test_webhook_rejects_missing_or_incorrect_secret(self):
        response = self.client.post('/api/telegram/webhook/', {}, format='json')
        self.assertEqual(response.status_code, 403)

    @override_settings(
        TELEGRAM_BOT_TOKEN='test-token',
        TELEGRAM_BOT_USERNAME='test_yonalishuz_bot',
        TELEGRAM_WEBHOOK_SECRET='webhook-secret',
    )
    @patch('register.telegram.send_telegram_message')
    def test_expired_link_token_cannot_be_used(self, send_message):
        token = 'expired-one-time-token'
        TelegramLinkToken.objects.create(
            user=self.user,
            token_hash=hash_link_token(token),
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        response = self.client.post(
            '/api/telegram/webhook/',
            {
                'message': {
                    'text': f'/start {token}',
                    'chat': {'id': 224466, 'type': 'private'},
                    'from': {},
                },
            },
            format='json',
            HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN='webhook-secret',
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TelegramAccount.objects.exists())
        send_message.assert_called_once()

    @override_settings(
        TELEGRAM_BOT_TOKEN='bot-secret',
        TELEGRAM_WEBHOOK_SECRET='webhook-secret',
    )
    @patch('register.management.commands.set_telegram_webhook.urlopen')
    def test_webhook_command_sends_secret_without_printing_credentials(self, urlopen):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"ok": true}'
        urlopen.return_value = response
        output = StringIO()

        call_command(
            'set_telegram_webhook',
            'https://academy.example.test/api/telegram/webhook/',
            stdout=output,
        )

        self.assertEqual(output.getvalue().strip(), 'Telegram webhook configured.')
        request = urlopen.call_args.args[0]
        self.assertTrue(request.full_url.endswith('/setWebhook'))
        self.assertNotIn('bot-secret', output.getvalue())
        self.assertIn(b'webhook-secret', request.data)

    @override_settings(TELEGRAM_BOT_TOKEN='bot-secret', TELEGRAM_WEBHOOK_SECRET='webhook-secret')
    def test_webhook_command_rejects_plain_http(self):
        with self.assertRaises(CommandError):
            call_command('set_telegram_webhook', 'http://academy.example.test/api/telegram/webhook/')

    @override_settings(TELEGRAM_BOT_TOKEN='poll-token')
    @patch('register.management.commands.run_telegram_bot.process_telegram_update')
    @patch('register.management.commands.run_telegram_bot.get_telegram_bot_username', return_value='poll_bot')
    @patch('register.management.commands.run_telegram_bot.urlopen')
    def test_polling_command_processes_updates(self, urlopen, get_username, process_update):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            'ok': True,
            'result': [{'update_id': 9, 'message': {'text': '/start'}}],
        }).encode()
        urlopen.side_effect = [response, KeyboardInterrupt]
        output = StringIO()

        call_command('run_telegram_bot', stdout=output)

        process_update.assert_called_once_with({'update_id': 9, 'message': {'text': '/start'}})
        self.assertIn('Polling Telegram bot @poll_bot', output.getvalue())
        self.assertIn('stopped', output.getvalue())

    @override_settings(TELEGRAM_BOT_TOKEN='poll-token')
    @patch('register.management.commands.run_telegram_bot.get_telegram_bot_username', return_value='poll_bot')
    @patch('register.management.commands.run_telegram_bot.urlopen')
    def test_polling_command_explains_webhook_conflict(self, urlopen, get_username):
        urlopen.side_effect = HTTPError(
            'https://api.telegram.org/getUpdates',
            409,
            'Conflict',
            {},
            BytesIO(b'{"ok":false,"description":"Conflict: webhook is active"}'),
        )

        with self.assertRaises(CommandError) as raised:
            call_command('run_telegram_bot')

        self.assertIn('webhook', str(raised.exception).lower())

    @patch('register.telegram.send_telegram_message')
    def test_plain_start_command_sends_welcome_and_available_commands(self, send_message):
        chat_id = 884498

        process_telegram_update({
            'message': {
                'text': '/start',
                'chat': {'id': chat_id, 'type': 'private'},
                'from': {'id': chat_id},
            },
        })

        send_message.assert_called_once()
        self.assertEqual(send_message.call_args.args[0], chat_id)
        self.assertIn('/register', send_message.call_args.args[1])
        self.assertIn('/login', send_message.call_args.args[1])

    @patch('register.telegram.send_telegram_message')
    def test_telegram_registration_verifies_contact_name_and_code_before_site_login(self, send_message):
        chat_id = 884499
        sender = {'id': chat_id, 'username': 'new_student'}
        chat = {'id': chat_id, 'type': 'private'}

        process_telegram_update({'message': {'text': '/register', 'chat': chat, 'from': sender}})
        self.assertTrue(TelegramRegistration.objects.filter(chat_id=chat_id, stage='phone').exists())
        self.assertFalse(User.objects.filter(username__startswith='tg_').exists())

        process_telegram_update({
            'message': {
                'contact': {'user_id': chat_id + 1, 'phone_number': '+998 90 123 45 67'},
                'chat': chat,
                'from': sender,
            },
        })
        self.assertEqual(TelegramRegistration.objects.get(chat_id=chat_id).stage, 'phone')
        self.assertTrue(send_message.call_args.kwargs['reply_markup']['keyboard'][0][0]['request_contact'])

        process_telegram_update({
            'message': {
                'contact': {'user_id': chat_id, 'phone_number': '+998 90 123 45 67'},
                'chat': chat,
                'from': sender,
            },
        })
        self.assertEqual(TelegramRegistration.objects.get(chat_id=chat_id).phone, '+998901234567')
        self.assertEqual(TelegramRegistration.objects.get(chat_id=chat_id).stage, 'name')
        self.assertTrue(send_message.call_args.kwargs['reply_markup']['remove_keyboard'])

        process_telegram_update({'message': {'text': 'New Student', 'chat': chat, 'from': sender}})
        registration = TelegramRegistration.objects.get(chat_id=chat_id)
        self.assertEqual(registration.stage, 'code')
        self.assertFalse(User.objects.filter(username__startswith='tg_').exists())
        sent_code_message = send_message.call_args.args[1]
        code = sent_code_message.split('Tasdiqlash kodingiz: ')[1].splitlines()[0]

        process_telegram_update({'message': {'text': '000000', 'chat': chat, 'from': sender}})
        self.assertFalse(User.objects.filter(username__startswith='tg_').exists())
        self.assertEqual(TelegramRegistration.objects.get(chat_id=chat_id).attempts, 1)

        with self.captureOnCommitCallbacks(execute=True):
            process_telegram_update({'message': {'text': code, 'chat': chat, 'from': sender}})

        user = User.objects.get(username='tg_884499')
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.first_name, 'New')
        self.assertEqual(user.last_name, 'Student')
        self.assertEqual(Profile.objects.get(user=user).phone, '+998901234567')
        self.assertEqual(TelegramAccount.objects.get(user=user).chat_id, chat_id)
        self.assertFalse(TelegramRegistration.objects.filter(chat_id=chat_id).exists())
        self.assertEqual(
            send_message.call_args.args[1],
            'Tasdiqlandi! YoʻnalishUz akkauntingiz yaratildi. Saytga qaytib, telefon raqamingiz bilan Telegram kodini soʻrang.',
        )
        self.assertNotIn('telegram-auth', str(send_message.call_args_list))

    @patch('register.views.send_telegram_message', return_value=True)
    def test_phone_login_code_is_verified_on_site_and_cannot_be_reused(self, send_message):
        chat_id = 884455
        Profile.objects.create(user=self.user, phone='+998901234567')
        TelegramAccount.objects.create(user=self.user, chat_id=chat_id)

        requested = self.client.post(
            '/api/telegram/login/code/request/',
            {'phone': '+998 90 123 45 67'},
            format='json',
        )
        self.assertEqual(requested.status_code, 200)
        send_message.assert_called_once()
        sent_text = send_message.call_args.args[1]
        self.assertIn('YoʻnalishUz saytiga kirish kodi:', sent_text)
        code = sent_text.split('YoʻnalishUz saytiga kirish kodi: ')[1].split('.')[0]
        login_code = TelegramLoginCode.objects.get(user=self.user)

        repeated_request = self.client.post(
            '/api/telegram/login/code/request/',
            {'phone': '+998901234567'},
            format='json',
        )
        self.assertEqual(repeated_request.status_code, 200)
        send_message.assert_called_once()

        wrong_code = self.client.post(
            '/api/telegram/login/code/confirm/',
            {'phone': '+998901234567', 'code': '000000'},
            format='json',
        )
        self.assertEqual(wrong_code.status_code, 400)
        login_code.refresh_from_db()
        self.assertEqual(login_code.attempts, 1)

        verified = self.client.post(
            '/api/telegram/login/code/confirm/',
            {'phone': '+998 90 123 45 67', 'code': code},
            format='json',
        )
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.data['user']['id'], self.user.id)
        self.assertTrue(verified.data['access'])
        login_code.refresh_from_db()
        self.assertIsNotNone(login_code.used_at)

        replay = self.client.post(
            '/api/telegram/login/code/confirm/',
            {'phone': '+998901234567', 'code': code},
            format='json',
        )
        self.assertEqual(replay.status_code, 400)

    @patch('register.telegram.send_telegram_message')
    def test_bot_login_command_does_not_send_site_link(self, send_message):
        chat_id = 884456
        TelegramAccount.objects.create(user=self.user, chat_id=chat_id)

        process_telegram_update({
            'message': {
                'text': '/login',
                'chat': {'id': chat_id, 'type': 'private'},
                'from': {'id': chat_id},
            },
        })

        send_message.assert_called_once()
        self.assertNotIn('http', send_message.call_args.args[1])
        self.assertIn('Kirish kodi shu Telegram chatiga yuboriladi', send_message.call_args.args[1])

    @patch('register.telegram.send_telegram_message')
    def test_registration_deep_link_starts_registration_flow(self, send_message):
        chat_id = 884457

        process_telegram_update({
            'message': {
                'text': '/start@yonalishuz_bot register',
                'chat': {'id': chat_id, 'type': 'private'},
                'from': {'id': chat_id},
            },
        })

        registration = TelegramRegistration.objects.get(chat_id=chat_id)
        self.assertEqual(registration.stage, 'phone')
        send_message.assert_called_once()
        self.assertEqual(send_message.call_args.args[:2], (
            chat_id,
            'Roʻyxatdan oʻtish uchun telefon raqamingizni yuboring.',
        ))
        self.assertTrue(send_message.call_args.kwargs['reply_markup']['keyboard'][0][0]['request_contact'])

@override_settings(TELEGRAM_BOT_TOKEN='bot-secret', TELEGRAM_BOT_USERNAME='test_bot')
class TelegramPollingResilienceTests(TestCase):
    @patch('register.management.commands.run_telegram_bot.close_old_connections')
    @patch('register.management.commands.run_telegram_bot.time.sleep')
    @patch('register.management.commands.run_telegram_bot.process_telegram_update')
    @patch('register.management.commands.run_telegram_bot.urlopen')
    def test_polling_survives_network_and_handler_errors(self, urlopen, process, sleep, _close):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"ok":true,"result":[{"update_id":1},{"update_id":2}]}'
        )
        urlopen.side_effect = [
            URLError(ConnectionResetError(104, 'Connection reset by peer')),
            TimeoutError(),
            HTTPError('url', 502, 'Bad Gateway', {}, BytesIO()),
            response,
            KeyboardInterrupt(),
        ]
        process.side_effect = [RuntimeError('boom'), None]

        with self.assertLogs('register.management.commands.run_telegram_bot', 'ERROR'):
            call_command('run_telegram_bot', stdout=StringIO(), stderr=StringIO())

        self.assertEqual(process.call_count, 2)
        self.assertEqual([c.args[0] for c in sleep.call_args_list[:3]], [1, 2, 4])
        self.assertIn('offset=3', urlopen.call_args.args[0])


class PhoneOnlyAuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registration_does_not_require_email_and_uses_phone_as_username(self):
        response = self.client.post('/api/register/', {
            'name': 'Aziz Aliyev',
            'phone': '+998 90 123 45 67',
            'password': 'StrongPassword123!',
        }, format='json')

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username='+998901234567')
        self.assertEqual(user.email, '')
        self.assertEqual(Profile.objects.get(user=user).phone, '+998901234567')

    def test_login_accepts_phone_number(self):
        registered = self.client.post('/api/register/', {
            'name': 'Dilnoza Karimova',
            'phone': '+998911234567',
            'password': 'StrongPassword123!',
        }, format='json')
        self.assertEqual(registered.status_code, 201)

        response = self.client.post('/api/login/', {
            'identifier': '+998 91 123 45 67',
            'password': 'StrongPassword123!',
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_login_accepts_username_when_registered_with_custom_username(self):
        response = self.client.post('/api/register/', {
            'name': 'Aziza Karimova',
            'username': 'aziza',
            'phone': '+998941234567',
            'password': 'StrongPassword123!',
        }, format='json')
        self.assertEqual(response.status_code, 201)

        response = self.client.post('/api/login/', {
            'identifier': 'aziza',
            'password': 'StrongPassword123!',
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_login_rejects_email_when_user_was_created_with_phone(self):
        registered = self.client.post('/api/register/', {
            'name': 'Bekzod',
            'phone': '+998931234567',
            'password': 'StrongPassword123!',
        }, format='json')
        self.assertEqual(registered.status_code, 201)

        response = self.client.post('/api/login/', {
            'identifier': 'student@example.test',
            'password': 'StrongPassword123!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
