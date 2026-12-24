import json

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import Resolver404, resolve


class UserDashboardTests(TestCase):
    def test_dashboard_and_api_routes_are_registered(self):
        self.assertEqual(resolve('/user/').url_name, 'user')
        self.assertEqual(resolve('/password-reset/').url_name, 'password-reset-page')
        self.assertEqual(resolve('/api/users/').url_name, 'api-users')
        with self.assertRaises(Resolver404):
            resolve('/home/')

    def test_password_reset_page_is_public_and_has_both_steps(self):
        response = self.client.get('/password-reset/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tasdiqlash kodini olish')
        self.assertContains(response, 'Yangi parolni saqlash')
        self.assertContains(response, '/api/password-reset/request/')
        self.assertContains(response, '/api/password-reset/confirm/')

    def test_dashboard_requires_staff_session_and_supports_csrf_protected_api(self):
        client = Client(enforce_csrf_checks=True)
        guest_response = client.get('/user/', HTTP_ACCEPT='text/html')
        self.assertEqual(guest_response.status_code, 302)
        self.assertIn('/admin/login/', guest_response['Location'])

        staff = User.objects.create_user(
            username='dashboard-staff',
            password='StrongPassword123!',
            is_staff=True,
        )
        client.force_login(staff)
        without_slash = client.get('/user', HTTP_ACCEPT='text/html')
        self.assertEqual(without_slash.status_code, 301)
        self.assertEqual(without_slash['Location'], '/user/')

        page = client.get('/user/', HTTP_ACCEPT='text/html')
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Barcha foydalanuvchilar')

        payload = {
            'username': 'dashboard-student',
            'first_name': 'Test',
            'last_name': 'Student',
            'email': 'dashboard-student@example.test',
            'phone': '+998901234567',
            'password': 'StrongPassword123!',
        }
        no_csrf = client.post(
            '/api/users/',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(no_csrf.status_code, 403)

        csrf_token = client.cookies['csrftoken'].value
        created = client.post(
            '/api/users/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(created.status_code, 201)
        created_user = User.objects.get(username='dashboard-student')
        self.assertTrue(created_user.check_password(payload['password']))
        self.assertEqual(created.data['phone'], payload['phone'])
        self.assertEqual(created_user.profile.phone, payload['phone'])
        self.assertNotIn('password', created.data)
