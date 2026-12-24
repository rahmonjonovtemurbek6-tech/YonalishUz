from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient
from courses.models import Dars, Kurs, Soha
from register.models import PasswordResetCode
from learning.models import (
    Achievement,
    CourseReview,
    ExerciseQuestion,
    ExerciseSet,
    LessonNote,
    LessonPost,
    Notification,
    PushSubscription,
    TestAttempt,
    TestAttemptAnswer,
)


class PlatformAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='student@test.uz',
            email='student@test.uz',
            password='StrongPassword123!',
            first_name='Ali',
        )
        self.admin = User.objects.create_user(
            username='admin@test.uz',
            email='admin@test.uz',
            password='AdminPassword123!',
            first_name='Admin',
            is_staff=True,
        )
        self.soha = Soha.objects.create(nomi='Dasturlash', field_code='dev', emoji='💻')
        self.kurs = Kurs.objects.create(soha=self.soha, nomi='Python', daraja='beginner', davomiyligi='2 hafta')
        self.dars1 = Dars.objects.create(kurs=self.kurs, nomi='Kirish', tartib=1, davomiyligi_min=15, xp_reward=25)
        self.dars2 = Dars.objects.create(kurs=self.kurs, nomi='Sikllar', tartib=2, davomiyligi_min=20, xp_reward=30)
        Achievement.objects.create(
            code='first_lesson', title='Birinchi qadam', description='1 ta dars',
            rule_type='lessons_count', threshold=1, xp_bonus=50,
        )
        self.ex_set = ExerciseSet.objects.create(
            title='Python Quiz', exercise_type='quiz', kurs=self.kurs, xp_per_correct=10, bonus_xp=15
        )
        self.q1 = ExerciseQuestion.objects.create(
            exercise_set=self.ex_set,
            question_type='quiz',
            prompt='2 + 2 = ?',
            options=['3', '4', '5'],
            correct_answer='1',
            explanation='2 + 2 teng 4.',
        )
        self.q_fill = ExerciseQuestion.objects.create(
            exercise_set=self.ex_set,
            question_type='fill',
            prompt='I ___ to school.',
            options=['go', 'goes'],
            correct_answer='go',
            explanation='I bilan go ishlatiladi.',
        )
        self.q_order = ExerciseQuestion.objects.create(
            exercise_set=self.ex_set,
            question_type='order',
            prompt='Gap tuzing',
            options=['day', 'every', 'I', 'code'],
            correct_answer='I code every day',
            explanation='Toʻgʻri tartib: I code every day.',
        )
        self.q_qa = ExerciseQuestion.objects.create(
            exercise_set=self.ex_set,
            question_type='qa',
            prompt='HTML qisqartmasi?',
            options=[],
            correct_answer='HyperText Markup Language',
            explanation='HyperText Markup Language.',
        )

    def test_admin_can_create_admin_with_username_and_password_without_phone(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post('/api/admin/users/', {
            'username': 'new_admin',
            'password': 'StrongPassword123!',
        }, format='json')

        self.assertEqual(response.status_code, 201)
        created = User.objects.get(username='new_admin')
        self.assertTrue(created.is_staff)
        self.assertTrue(created.check_password('StrongPassword123!'))
        self.assertIsNone(created.profile.phone)

    def test_auth_and_permissions(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.get('/api/admin/stats/')
        self.assertEqual(res.status_code, 403)

        self.client.force_authenticate(user=self.admin)
        res_admin = self.client.get('/api/admin/stats/')
        self.assertEqual(res_admin.status_code, 200)

    def test_user_cannot_modify_xp_via_profile(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.patch('/api/me/', {'first_name': 'Vali', 'xp': 99999}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['first_name'], 'Vali')
        self.assertEqual(res.data['xp'], 0)

    def test_lesson_completion_and_certificate(self):
        self.client.force_authenticate(user=self.user)
        r1 = self.client.post(f'/api/lessons/{self.dars1.id}/complete/')
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.data['progress_percent'], 50)
        self.assertEqual(r1.data['user']['xp'], 75)

        r1_again = self.client.post(f'/api/lessons/{self.dars1.id}/complete/')
        self.assertEqual(r1_again.data['xp_awarded'], 0)
        self.assertEqual(r1_again.data['user']['xp'], 75)

        r2 = self.client.post(f'/api/lessons/{self.dars2.id}/complete/')
        self.assertEqual(r2.data['progress_percent'], 100)
        self.assertIsNotNone(r2.data['certificate_code'])

    def test_lesson_requires_watched_video_and_perfect_lesson_test(self):
        self.dars1.video = 'https://www.youtube.com/watch?v=test'
        self.dars1.save()
        self.ex_set.dars = self.dars1
        self.ex_set.save()

        self.client.force_authenticate(user=self.user)
        before_video = self.client.post(f'/api/lessons/{self.dars1.id}/complete/')
        self.assertEqual(before_video.status_code, 400)

        detail_before_watch = self.client.get(f'/api/exercises/{self.ex_set.id}/')
        self.assertEqual(detail_before_watch.status_code, 403)

        before_watch_submit = self.client.post(
            f'/api/exercises/{self.ex_set.id}/submit/',
            {
                'answers': {
                    str(self.q1.id): '1',
                    str(self.q_fill.id): 'go',
                    str(self.q_order.id): 'I code every day',
                    str(self.q_qa.id): 'HyperText Markup Language',
                },
                'duration_seconds': 40,
            },
            format='json',
        )
        self.assertEqual(before_watch_submit.status_code, 403)
        self.assertEqual(self.ex_set.attempts.count(), 0)

        watched = self.client.post(f'/api/lessons/{self.dars1.id}/video-watched/')
        self.assertEqual(watched.status_code, 200)

        before_test_pass = self.client.post(f'/api/lessons/{self.dars1.id}/complete/')
        self.assertEqual(before_test_pass.status_code, 400)

        submit = self.client.post(
            f'/api/exercises/{self.ex_set.id}/submit/',
            {
                'answers': {
                    str(self.q1.id): '1',
                    str(self.q_fill.id): 'go',
                    str(self.q_order.id): 'I code every day',
                    str(self.q_qa.id): 'HyperText Markup Language',
                },
                'duration_seconds': 40,
            },
            format='json',
        )
        self.assertEqual(submit.status_code, 200)
        self.assertEqual(submit.data['percentage'], 100)
        self.assertGreater(submit.data['xp_earned'], 0)

        completed = self.client.post(f'/api/lessons/{self.dars1.id}/complete/')
        self.assertEqual(completed.status_code, 200)
        self.assertGreater(completed.data['xp_awarded'], 0)

    def test_video_lesson_without_assigned_test_does_not_award_lesson_xp(self):
        self.dars1.video = 'https://www.youtube.com/watch?v=test'
        self.dars1.save()
        self.client.force_authenticate(user=self.user)
        self.client.post(f'/api/lessons/{self.dars1.id}/video-watched/')

        response = self.client.post(f'/api/lessons/{self.dars1.id}/complete/')
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.data['tests_required'])
        self.assertFalse(self.user.lesson_progress.get(dars=self.dars1).completed)

    def test_all_exercise_types_and_leaderboard_and_activity(self):
        self.client.force_authenticate(user=self.user)
        detail = self.client.get(f'/api/exercises/{self.ex_set.id}/')
        self.assertEqual(detail.status_code, 200)
        self.assertNotIn('correct_answer', detail.data['questions'][0])

        submit = self.client.post(
            f'/api/exercises/{self.ex_set.id}/submit/',
            {
                'answers': {
                    str(self.q1.id): '1',
                    str(self.q_fill.id): 'go',
                    str(self.q_order.id): 'I code every day',
                    str(self.q_qa.id): 'HyperText Markup Language',
                },
                'duration_seconds': 40,
            },
            format='json',
        )
        self.assertEqual(submit.status_code, 200)
        self.assertEqual(submit.data['score'], 4)
        self.assertEqual(submit.data['percentage'], 100)
        self.assertEqual(submit.data['xp_earned'], 55)  # 4*10 + 15 bonus

        act = self.client.get('/api/activity/')
        self.assertEqual(act.status_code, 200)
        self.assertEqual(act.data['totals']['total_tests_completed'], 1)

        lb = self.client.get('/api/leaderboard/?period=all')
        self.assertEqual(lb.status_code, 200)
        self.assertEqual(lb.data['me']['rank'], 1)

    def test_partial_then_perfect_awards_full_xp_only_once(self):
        self.client.force_authenticate(user=self.user)
        url = f'/api/exercises/{self.ex_set.id}/submit/'
        answers = {str(self.q1.id): '2', str(self.q_fill.id): 'go',
                   str(self.q_order.id): 'I code every day',
                   str(self.q_qa.id): 'HyperText Markup Language'}
        failed = self.client.post(url, {'answers': answers}, format='json')
        self.assertEqual(failed.status_code, 200)
        self.assertEqual(failed.data['xp_earned'], 0)
        answers[str(self.q1.id)] = '1'
        expired = self.client.post(url, {'answers': answers, 'timed_out': True}, format='json')
        self.assertFalse(expired.data['passed'])
        self.assertEqual(expired.data['xp_earned'], 0)
        passed = self.client.post(url, {'answers': answers}, format='json')
        self.assertEqual(passed.data['xp_earned'], 55)
        repeated = self.client.post(url, {'answers': answers}, format='json')
        self.assertEqual(repeated.data['xp_earned'], 0)

    def test_password_reset_and_schedule(self):
        res_req = self.client.post('/api/password-reset/request/', {'email': 'student@test.uz'}, format='json')
        self.assertEqual(res_req.status_code, 200)
        self.assertNotIn('dev_code', res_req.data)
        code = PasswordResetCode.objects.get(user=self.user, is_used=False).code
        res_conf = self.client.post(
            '/api/password-reset/confirm/',
            {'email': 'student@test.uz', 'code': code, 'new_password': 'NewStrongPassword456!'},
            format='json',
        )
        self.assertEqual(res_conf.status_code, 200)

        self.client.force_authenticate(user=self.user)
        sch = self.client.post(
            '/api/schedule/',
            {'day_of_week': 0, 'title': 'Python takrorlash', 'start_time': '19:00', 'duration_minutes': 30},
            format='json',
        )
        self.assertEqual(sch.status_code, 201)

    def test_leaderboard_ranking_by_xp(self):
        from learning.services import apply_study_activity
        apply_study_activity(self.user, xp_delta=1000)
        apply_study_activity(self.admin, xp_delta=30)

        self.client.force_authenticate(user=self.user)
        for period in ('all', 'weekly', 'monthly'):
            res = self.client.get(f'/api/leaderboard/?period={period}')
            self.assertEqual(res.status_code, 200)
            top = res.data['top_users']
            self.assertEqual(top[0]['id'], self.user.id)
            self.assertEqual(top[0]['xp'], 1000)
            self.assertEqual(top[0]['rank'], 1)
            self.assertEqual(top[1]['id'], self.admin.id)
            self.assertEqual(top[1]['xp'], 30)
            self.assertEqual(top[1]['rank'], 2)

    def test_lesson_note_is_private_and_persisted(self):
        self.client.force_authenticate(user=self.user)
        saved = self.client.put(
            f'/api/lessons/{self.dars1.id}/notes/',
            {'content': 'Looplarni takrorlash', 'is_bookmarked': True},
            format='json',
        )
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.data['content'], 'Looplarni takrorlash')
        self.assertTrue(saved.data['is_bookmarked'])
        self.assertEqual(LessonNote.objects.filter(user=self.user, dars=self.dars1).count(), 1)

        self.client.force_authenticate(user=self.admin)
        other_user_note = self.client.get(f'/api/lessons/{self.dars1.id}/notes/')
        self.assertEqual(other_user_note.status_code, 200)
        self.assertEqual(other_user_note.data['content'], '')
        self.assertFalse(other_user_note.data['is_bookmarked'])

    def test_course_review_is_validated_and_updated_in_place(self):
        self.client.force_authenticate(user=self.user)
        invalid = self.client.post(
            f'/api/courses/{self.kurs.id}/reviews/',
            {'rating': 6, 'comment': 'Too high'},
            format='json',
        )
        self.assertEqual(invalid.status_code, 400)

        first = self.client.post(
            f'/api/courses/{self.kurs.id}/reviews/',
            {'rating': 4, 'comment': 'Yaxshi kurs'},
            format='json',
        )
        self.assertEqual(first.status_code, 200)
        self.client.post(
            f'/api/courses/{self.kurs.id}/reviews/',
            {'rating': 5, 'comment': 'Juda yaxshi'},
            format='json',
        )
        reviews = self.client.get(f'/api/courses/{self.kurs.id}/reviews/')
        self.assertEqual(reviews.data['count'], 1)
        self.assertEqual(reviews.data['average_rating'], 5)
        self.assertEqual(reviews.data['my_review']['comment'], 'Juda yaxshi')
        self.assertEqual(CourseReview.objects.filter(user=self.user, kurs=self.kurs).count(), 1)

    def test_lesson_discussion_replies_must_belong_to_same_lesson(self):
        self.client.force_authenticate(user=self.user)
        question = self.client.post(
            f'/api/lessons/{self.dars1.id}/discussion/',
            {'message': 'Bu mavzuni yana tushuntirib bera olasizmi?'},
            format='json',
        )
        self.assertEqual(question.status_code, 201)
        reply = self.client.post(
            f'/api/lessons/{self.dars1.id}/discussion/',
            {'message': 'Albatta, misol bilan koʻrib chiqing.', 'parent': question.data['id']},
            format='json',
        )
        self.assertEqual(reply.status_code, 201)
        self.assertEqual(LessonPost.objects.count(), 2)

        invalid_reply = self.client.post(
            f'/api/lessons/{self.dars2.id}/discussion/',
            {'message': 'Notoʻgʻri dars', 'parent': question.data['id']},
            format='json',
        )
        self.assertEqual(invalid_reply.status_code, 404)

    def test_mistakes_endpoint_returns_only_the_users_latest_wrong_answer(self):
        attempt = TestAttempt.objects.create(
            user=self.user, exercise_set=self.ex_set, score=0, total_questions=1, percentage=0,
        )
        TestAttemptAnswer.objects.create(
            attempt=attempt, question=self.q1, user_answer='2', is_correct=False,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/exercises/mistakes/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['question_id'], self.q1.id)
        self.assertEqual(response.data[0]['correct_answer'], '4')

    def test_push_config_and_subscription_are_user_scoped(self):
        self.client.force_authenticate(user=self.user)
        config = self.client.get('/api/notifications/push/config/')
        self.assertEqual(config.status_code, 200)
        self.assertFalse(config.data['enabled'])

        payload = {
            'subscription': {
                'endpoint': 'https://fcm.googleapis.com/fcm/send/device123',
                'keys': {'p256dh': 'public-key-value', 'auth': 'auth-secret'},
            },
        }
        saved = self.client.post(
            '/api/notifications/push/subscriptions/',
            payload,
            format='json',
        )
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(PushSubscription.objects.get().user, self.user)

        self.client.force_authenticate(user=self.admin)
        self.client.delete(
            '/api/notifications/push/subscriptions/',
            {'endpoint': payload['subscription']['endpoint']},
            format='json',
        )
        self.assertTrue(PushSubscription.objects.filter(user=self.user).exists())

    def test_push_subscription_rejects_non_https_endpoint_and_incomplete_keys(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            '/api/notifications/push/subscriptions/',
            {
                'subscription': {
                    'endpoint': 'http://push.example.test/device/123',
                    'keys': {'p256dh': 'public-key-value', 'auth': 'auth-secret'},
                },
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(PushSubscription.objects.exists())

        invalid_keys = self.client.post(
            '/api/notifications/push/subscriptions/',
            {
                'subscription': {
                    'endpoint': 'https://fcm.googleapis.com/fcm/send/device123',
                    'keys': {'p256dh': '', 'auth': ''},
                },
            },
            format='json',
        )
        self.assertEqual(invalid_keys.status_code, 400)

        invalid_host = self.client.post(
            '/api/notifications/push/subscriptions/',
            {
                'subscription': {
                    'endpoint': 'https://127.0.0.1/admin/',
                    'keys': {'p256dh': 'public-key-value', 'auth': 'auth-secret'},
                },
            },
            format='json',
        )
        self.assertEqual(invalid_host.status_code, 400)

    def test_notification_delivery_runs_after_commit(self):
        from unittest.mock import patch

        with patch('learning.signals.deliver_notification') as deliver:
            with self.captureOnCommitCallbacks(execute=True):
                notification = Notification.objects.create(
                    user=self.user, title='Yangi kurs', message='Kursga qoʻshildingiz.',
                    notif_type='course',
                )
            deliver.assert_called_once_with(notification.id)

    def test_web_push_delivery_uses_saved_subscription_and_vapid_configuration(self):
        from unittest.mock import patch
        from django.test import override_settings
        from learning.delivery import send_web_push

        subscription = PushSubscription.objects.create(
            user=self.user,
            endpoint='https://fcm.googleapis.com/fcm/send/device456',
            p256dh='public-key-value',
            auth='auth-secret',
        )
        notification = Notification.objects.create(
            user=self.user,
            title='Dars tayyor',
            message='Yangi dars qoʻshildi.',
            notif_type='course',
        )
        with override_settings(
            VAPID_PUBLIC_KEY='public-key',
            VAPID_PRIVATE_KEY='private.pem',
            VAPID_SUBJECT='mailto:test@example.test',
        ):
            with patch('learning.delivery.webpush') as send:
                send_web_push(self.user, notification)

        send.assert_called_once()
        self.assertEqual(send.call_args.kwargs['subscription_info']['endpoint'], subscription.endpoint)
        self.assertEqual(send.call_args.kwargs['timeout'], 5)

    def test_notification_delivery_sends_to_linked_telegram_account_only(self):
        from unittest.mock import patch
        from django.test import override_settings
        from learning.delivery import deliver_notification
        from register.models import TelegramAccount

        TelegramAccount.objects.create(user=self.user, chat_id=900100)
        notification = Notification.objects.create(
            user=self.user,
            title='XP olindi',
            message='+20 XP',
            notif_type='xp',
        )
        with override_settings(VAPID_PUBLIC_KEY='', VAPID_PRIVATE_KEY=''):
            with patch('learning.delivery.send_telegram_message') as send:
                deliver_notification(notification.id)

        send.assert_called_once_with(900100, 'XP olindi\n\n+20 XP')
