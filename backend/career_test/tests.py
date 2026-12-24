from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase


class CareerTestAPI(APITestCase):
    def test_questions_and_result(self):
        call_command('seed_career', verbosity=0)
        self.assertEqual(len(self.client.get('/api/career/questions/').data), 5)
        self.client.force_authenticate(get_user_model().objects.create_user('u', password='x'))
        ok = self.client.post('/api/career/save-result/', {'answers': ['dev', 'dev', 'lang']}, format='json')
        self.assertEqual(ok.data['best_field'], 'dev')
        bad = self.client.post('/api/career/save-result/', {'answers': [{'a': 1}]}, format='json')
        self.assertEqual(bad.status_code, 400)
