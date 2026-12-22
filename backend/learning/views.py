from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from urllib.parse import urlparse
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from courses.models import Bolim, Dars, Enrollment, Kurs, LessonProgress, Soha
from register.models import Profile, calculate_level, ensure_profile, level_title
from register.serializers import UserSerializer, normalize_phone
from .models import (
    Achievement,
    Certificate,
    CourseReview,
    DailyActivity,
    ExerciseQuestion,
    ExerciseSet,
    Murojaat,
    Notification,
    PushSubscription,
    LessonNote,
    LessonPost,
    StudyScheduleItem,
    TestAttempt,
    TestAttemptAnswer,
    UserAchievement,
)
from .serializers import (
    AchievementSerializer,
    AdminBolimSerializer,
    AdminCertificateSerializer,
    AdminDarsSerializer,
    AdminMurojaatSerializer,
    AdminKursSerializer,
    AdminSohaSerializer,
    AdminUserSerializer,
    CertificateSerializer,
    ExerciseQuestionAdminSerializer,
    ExerciseQuestionPublicSerializer,
    ExerciseSetAdminSerializer,
    ExerciseSetListSerializer,
    MurojaatCreateSerializer,
    NotificationSerializer,
    StudyScheduleItemSerializer,
    TestAttemptSerializer,
)
from .services import (
    apply_study_activity,
    check_question_answer,
    format_correct_answer_display,
)
from .delivery import deliver_notification


WEEKDAY_LABELS_UZ = ['Du', 'Se', 'Chor', 'Pay', 'Ju', 'Sha', 'Yak']
ALLOWED_PUSH_ENDPOINT_HOSTS = {
    'fcm.googleapis.com',
    'web.push.apple.com',
    'updates.push.services.mozilla.com',
    'push.services.mozilla.com',
}


class ExerciseSetListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ExerciseSet.objects.select_related('soha', 'kurs', 'dars').filter(is_published=True)
        ex_type = request.GET.get('type')
        if ex_type:
            qs = qs.filter(exercise_type=ex_type)
        kurs_id = request.GET.get('kurs')
        if kurs_id and str(kurs_id).isdigit():
            qs = qs.filter(kurs_id=int(kurs_id))
        soha_id = request.GET.get('soha')
        if soha_id and str(soha_id).isdigit():
            qs = qs.filter(soha_id=int(soha_id))
        serializer = ExerciseSetListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


class ExerciseSetDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        ex_set = get_object_or_404(ExerciseSet.objects.select_related('soha', 'kurs', 'dars'), pk=pk, is_published=True)
        if ex_set.dars_id and (ex_set.dars.video or ex_set.dars.video_fayl):
            progress = LessonProgress.objects.filter(user=request.user, dars_id=ex_set.dars_id).first()
            if not progress or not progress.video_watched:
                return Response(
                    {'detail': 'Testni ishlash uchun avval dars videosini oxirigacha koʻring.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
        data = ExerciseSetListSerializer(ex_set, context={'request': request}).data
        questions = ex_set.questions.order_by('order_index', 'id')
        data['questions'] = ExerciseQuestionPublicSerializer(questions, many=True).data
        return Response(data)


class ExerciseSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        ex_set = get_object_or_404(ExerciseSet, pk=pk, is_published=True)
        if ex_set.dars_id and (ex_set.dars.video or ex_set.dars.video_fayl):
            progress = LessonProgress.objects.filter(user=request.user, dars_id=ex_set.dars_id).first()
            if not progress or not progress.video_watched:
                return Response(
                    {'detail': 'Testni ishlash uchun avval dars videosini oxirigacha koʻring.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
        questions = list(ex_set.questions.order_by('order_index', 'id'))
        if not questions:
            return Response({'detail': 'Ushbu mashqda savollar mavjud emas.'}, status=status.HTTP_400_BAD_REQUEST)

        raw_answers = request.data.get('answers') or {}
        if not isinstance(raw_answers, dict):
            return Response({'detail': 'Javoblar formati notoʻgʻri.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            duration_seconds = max(0, int(request.data.get('duration_seconds', 0)))
        except (TypeError, ValueError):
            duration_seconds = 0
        timed_out = bool(request.data.get('timed_out', False))

        # Har bir savolga javob berilishi shart. Boʻsh javob bilan test topshirilmaydi.
        missing_questions = []
        for q in questions:
            answer = raw_answers.get(str(q.id), raw_answers.get(q.id, ''))
            if isinstance(answer, list):
                answer = ' '.join(str(x) for x in answer)
            if not str(answer if answer is not None else '').strip():
                missing_questions.append(q.id)
        if missing_questions:
            return Response({
                'detail': 'Barcha savollarga javob bering. Javobsiz savollar bor.',
                'missing_questions': missing_questions,
            }, status=status.HTTP_400_BAD_REQUEST)

        # Bir foydalanuvchining parallel topshirishlarini ketma-ket bajaramiz.
        User.objects.select_for_update().get(pk=request.user.pk)
        limit = ex_set.time_limit_seconds or (90 if ex_set.exercise_type == 'timed' else 0)
        timed_out = timed_out or bool(limit and duration_seconds >= limit)

        correct_count = 0
        question_results = []
        attempt = TestAttempt.objects.create(
            user=request.user,
            exercise_set=ex_set,
            total_questions=len(questions),
            duration_seconds=duration_seconds,
            timed_out=timed_out,
        )

        for q in questions:
            user_ans = raw_answers.get(str(q.id), raw_answers.get(q.id, ''))
            if isinstance(user_ans, list):
                user_ans = ' '.join(str(x) for x in user_ans)
            is_correct = check_question_answer(q, user_ans)
            if is_correct:
                correct_count += 1
            TestAttemptAnswer.objects.create(
                attempt=attempt,
                question=q,
                user_answer=str(user_ans or ''),
                is_correct=is_correct,
            )
            question_results.append({
                'question_id': q.id,
                'prompt': q.prompt,
                'user_answer': str(user_ans or ''),
                'correct_answer': format_correct_answer_display(q),
                'is_correct': is_correct,
                'explanation': q.explanation or 'Toʻgʻri javob bilan solishtirib chiqing.',
            })

        percentage = round((correct_count / len(questions)) * 100)

        # Ball/XP faqat barcha savollar toʻgʻri bajarilganda beriladi.
        # Qisman yoki notoʻgʻri natijaga XP berilmaydi.
        xp_to_award = 0
        xp_blocked_by_video = False
        is_perfect = correct_count == len(questions) and not timed_out
        if is_perfect:
            if ex_set.dars_id and (ex_set.dars.video or ex_set.dars.video_fayl):
                video_requirement_met = LessonProgress.objects.filter(
                    user=request.user, dars_id=ex_set.dars_id, video_watched=True
                ).exists()
                xp_blocked_by_video = not video_requirement_met
            if not xp_blocked_by_video and not ex_set.attempts.filter(
                user=request.user, xp_earned__gt=0
            ).exclude(pk=attempt.pk).exists():
                xp_to_award = correct_count * ex_set.xp_per_correct + ex_set.bonus_xp

        attempt.score = correct_count
        attempt.percentage = percentage
        attempt.xp_earned = xp_to_award
        attempt.save()

        minutes_spent = max(1, round(duration_seconds / 60)) if duration_seconds else 2
        activity_res = {'goal_bonus_given': False, 'unlocked_achievements': []}
        if is_perfect:
            activity_res = apply_study_activity(
                request.user, minutes_delta=minutes_spent if xp_to_award else 0,
                tests_delta=1 if xp_to_award else 0, xp_delta=xp_to_award,
            )

        return Response({
            'attempt_id': attempt.id,
            'score': correct_count,
            'total_questions': len(questions),
            'percentage': percentage,
            'passed': is_perfect,
            'xp_earned': xp_to_award,
            'xp_blocked_by_video': xp_blocked_by_video,
            'goal_bonus_given': activity_res['goal_bonus_given'],
            'duration_seconds': duration_seconds,
            'timed_out': timed_out,
            'results': question_results,
            'unlocked_achievements': [
                {'code': a.code, 'title': a.title, 'xp_bonus': a.xp_bonus}
                for a in activity_res['unlocked_achievements']
            ],
            'user': UserSerializer(request.user, context={'request': request}).data,
        })


class ExerciseHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        attempts = TestAttempt.objects.select_related('exercise_set').filter(user=request.user)[:30]
        return Response(TestAttemptSerializer(attempts, many=True).data)


class ExerciseMistakesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        answers = TestAttemptAnswer.objects.filter(
            attempt__user=request.user, is_correct=False
        ).select_related('question', 'attempt__exercise_set').order_by('-attempt__created_at')
        seen = set()
        items = []
        for answer in answers:
            question = answer.question
            if question.id in seen:
                continue
            seen.add(question.id)
            items.append({
                'question_id': question.id,
                'exercise_id': answer.attempt.exercise_set_id,
                'exercise_title': answer.attempt.exercise_set.title,
                'prompt': question.prompt,
                'user_answer': answer.user_answer,
                'correct_answer': format_correct_answer_display(question),
                'explanation': question.explanation,
                'created_at': answer.attempt.created_at,
            })
        return Response(items)


class LessonNoteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        dars = get_object_or_404(Dars, pk=pk)
        note, _ = LessonNote.objects.get_or_create(user=request.user, dars=dars)
        return Response({'content': note.content, 'is_bookmarked': note.is_bookmarked})

    def put(self, request, pk):
        dars = get_object_or_404(Dars, pk=pk)
        note, _ = LessonNote.objects.get_or_create(user=request.user, dars=dars)
        content = request.data.get('content', note.content)
        if not isinstance(content, str) or len(content) > 5000:
            return Response({'detail': 'Qayd 5000 belgidan oshmasligi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        note.content = content
        if 'is_bookmarked' in request.data:
            note.is_bookmarked = bool(request.data['is_bookmarked'])
        note.save()
        return Response({'content': note.content, 'is_bookmarked': note.is_bookmarked})


class CourseReviewsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        kurs = get_object_or_404(Kurs, pk=pk)
        reviews = list(kurs.reviews.select_related('user').all())
        return Response({
            'average_rating': round(sum(r.rating for r in reviews) / len(reviews), 1) if reviews else 0,
            'count': len(reviews),
            'my_review': next(
                ({'rating': r.rating, 'comment': r.comment} for r in reviews if r.user_id == request.user.id),
                None,
            ),
            'items': [{
                'id': r.id,
                'name': r.user.get_full_name() or r.user.username,
                'rating': r.rating,
                'comment': r.comment,
                'updated_at': r.updated_at,
            } for r in reviews],
        })

    def post(self, request, pk):
        kurs = get_object_or_404(Kurs, pk=pk, is_published=True)
        try:
            rating = int(request.data.get('rating'))
        except (TypeError, ValueError):
            return Response({'detail': 'Bahoni 1 dan 5 gacha kiriting.'}, status=status.HTTP_400_BAD_REQUEST)
        comment = request.data.get('comment', '')
        if not 1 <= rating <= 5 or not isinstance(comment, str) or len(comment) > 1000:
            return Response({'detail': 'Baho 1–5 oraligʻida, izoh esa 1000 belgigacha boʻlishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        review, _ = CourseReview.objects.update_or_create(
            user=request.user, kurs=kurs,
            defaults={'rating': rating, 'comment': comment.strip()},
        )
        return Response({'rating': review.rating, 'comment': review.comment})


class LessonDiscussionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        dars = get_object_or_404(Dars, pk=pk)
        posts = dars.discussion_posts.select_related('user').all()
        return Response([{
            'id': post.id,
            'parent': post.parent_id,
            'user_id': post.user_id,
            'name': post.user.get_full_name() or post.user.username,
            'message': post.message,
            'created_at': post.created_at,
        } for post in posts])

    def post(self, request, pk):
        dars = get_object_or_404(Dars, pk=pk)
        message = request.data.get('message', '')
        parent_id = request.data.get('parent')
        if not isinstance(message, str) or not message.strip() or len(message) > 2000:
            return Response({'detail': 'Xabar 1–2000 belgi oraligʻida boʻlishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        parent = None
        if parent_id:
            parent = get_object_or_404(LessonPost, pk=parent_id, dars=dars, parent__isnull=True)
        post = LessonPost.objects.create(
            user=request.user, dars=dars, parent=parent, message=message.strip()
        )
        return Response({
            'id': post.id, 'parent': post.parent_id, 'user_id': post.user_id,
            'name': request.user.get_full_name() or request.user.username,
            'message': post.message, 'created_at': post.created_at,
        }, status=status.HTTP_201_CREATED)


class ActivityDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        profile = ensure_profile(user)
        today = timezone.localdate()

        today_obj, _ = DailyActivity.objects.get_or_create(user=user, date=today)
        goal = profile.daily_goal_minutes or 30
        today_progress = min(100, round((today_obj.minutes_studied / goal) * 100)) if goal else 0

        # Hafta (dushanbadan yakshanbagacha joriy hafta)
        monday = today - timedelta(days=today.weekday())
        week_dates = [monday + timedelta(days=i) for i in range(7)]
        week_records = {
            r.date: r for r in DailyActivity.objects.filter(user=user, date__gte=monday, date__lte=week_dates[-1])
        }
        weekly = []
        weekly_total_minutes = 0
        weekly_xp = 0
        for d in week_dates:
            rec = week_records.get(d)
            mins = rec.minutes_studied if rec else 0
            xp = rec.xp_earned if rec else 0
            weekly_total_minutes += mins
            weekly_xp += xp
            weekly.append({
                'date': d.isoformat(),
                'label': WEEKDAY_LABELS_UZ[d.weekday()],
                'minutes': mins,
                'xp': xp,
                'lessons': rec.lessons_completed if rec else 0,
                'tests': rec.tests_completed if rec else 0,
                'percent': min(100, round((mins / goal) * 100)) if goal else 0,
                'is_today': d == today,
            })

        # Oylik statistika (oxirgi 30 kun va 4 hafta kesimida)
        month_start = today - timedelta(days=29)
        month_qs = DailyActivity.objects.filter(user=user, date__gte=month_start, date__lte=today)
        month_agg = month_qs.aggregate(
            total_minutes=Sum('minutes_studied'),
            total_lessons=Sum('lessons_completed'),
            total_tests=Sum('tests_completed'),
            total_xp=Sum('xp_earned'),
        )
        month_map = {r.date: r for r in month_qs}
        monthly_weeks = []
        for w in range(4):
            w_end = today - timedelta(days=(3 - w) * 7)
            w_start = w_end - timedelta(days=6)
            w_mins = sum(
                month_map[w_start + timedelta(days=k)].minutes_studied
                for k in range(7)
                if (w_start + timedelta(days=k)) in month_map
            )
            w_xp = sum(
                month_map[w_start + timedelta(days=k)].xp_earned
                for k in range(7)
                if (w_start + timedelta(days=k)) in month_map
            )
            monthly_weeks.append({
                'label': f'{w + 1}-hafta',
                'minutes': w_mins,
                'xp': w_xp,
            })

        total_lessons_completed = LessonProgress.objects.filter(user=user, completed=True).count()
        total_tests_completed = TestAttempt.objects.filter(user=user, percentage=100, timed_out=False).values("exercise_set").distinct().count()
        enrolled_courses_count = Enrollment.objects.filter(user=user).count()
        completed_courses_count = Enrollment.objects.filter(user=user, completed_at__isnull=False).count()
        certificates_count = Certificate.objects.filter(user=user).count()
        total_minutes = DailyActivity.objects.filter(user=user).aggregate(t=Sum('minutes_studied'))['t'] or 0
        last_progress = (
            LessonProgress.objects.filter(user=user)
            .select_related('dars__kurs')
            .order_by('-last_opened_at')
            .first()
        )
        last_lesson = None
        if last_progress:
            last_lesson = {
                'id': last_progress.dars_id,
                'nomi': last_progress.dars.nomi,
                'kurs_id': last_progress.dars.kurs_id,
                'kurs_nomi': last_progress.dars.kurs.nomi,
                'completed': last_progress.completed,
                'opened_at': last_progress.last_opened_at,
            }

        return Response({
            'today': {
                'date': today.isoformat(),
                'minutes_studied': today_obj.minutes_studied,
                'daily_goal_minutes': goal,
                'remaining_minutes': max(0, goal - today_obj.minutes_studied),
                'progress_percent': today_progress,
                'lessons_completed': today_obj.lessons_completed,
                'tests_completed': today_obj.tests_completed,
                'xp_earned': today_obj.xp_earned,
                'goal_bonus_awarded': today_obj.goal_bonus_awarded,
            },
            'weekly': weekly,
            'weekly_total_minutes': weekly_total_minutes,
            'weekly_total_hours': round(weekly_total_minutes / 60, 1),
            'weekly_xp': weekly_xp,
            'monthly': {
                'total_minutes': month_agg['total_minutes'] or 0,
                'total_lessons': month_agg['total_lessons'] or 0,
                'total_tests': month_agg['total_tests'] or 0,
                'total_xp': month_agg['total_xp'] or 0,
                'weeks': monthly_weeks,
            },
            'totals': {
                'total_xp': profile.xp,
                'level': calculate_level(profile.xp),
                'level_title': level_title(calculate_level(profile.xp)),
                'streak_days': profile.streak_days,
                'longest_streak': profile.longest_streak,
                'total_lessons_completed': total_lessons_completed,
                'total_tests_completed': total_tests_completed,
                'enrolled_courses_count': enrolled_courses_count,
                'completed_courses_count': completed_courses_count,
                'certificates_count': certificates_count,
                'total_minutes': total_minutes,
            },
            'last_lesson': last_lesson,
        })


class ActivityLogTimeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            minutes = int(request.data.get('minutes', 1))
        except (TypeError, ValueError):
            minutes = 1
        minutes = max(1, min(minutes, 15))
        res = apply_study_activity(request.user, minutes_delta=minutes)
        return Response({
            'minutes_studied_today': res['daily'].minutes_studied,
            'xp_awarded': res['xp_awarded'],
            'goal_bonus_given': res['goal_bonus_given'],
            'user': UserSerializer(request.user, context={'request': request}).data,
        })


class AchievementsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        profile = ensure_profile(user)
        lessons_count = LessonProgress.objects.filter(user=user, completed=True).count()
        tests_count = TestAttempt.objects.filter(user=user).count()
        has_perfect = 1 if TestAttempt.objects.filter(user=user, percentage=100, timed_out=False).exists() else 0
        courses_completed = Enrollment.objects.filter(user=user, completed_at__isnull=False).count()

        unlocked_map = {
            ua.achievement_id: ua.unlocked_at
            for ua in UserAchievement.objects.filter(user=user).select_related('achievement')
        }

        items = []
        for ach in Achievement.objects.all():
            current = 0
            if ach.rule_type == 'lessons_count':
                current = lessons_count
            elif ach.rule_type == 'tests_count':
                current = tests_count
            elif ach.rule_type == 'perfect_test':
                current = has_perfect
            elif ach.rule_type == 'streak_days':
                current = profile.streak_days
            elif ach.rule_type == 'xp_total':
                current = profile.xp
            elif ach.rule_type == 'courses_completed':
                current = courses_completed

            unlocked_at = unlocked_map.get(ach.id)
            items.append({
                'id': ach.id,
                'code': ach.code,
                'title': ach.title,
                'description': ach.description,
                'icon': ach.icon,
                'xp_bonus': ach.xp_bonus,
                'rule_type': ach.rule_type,
                'threshold': ach.threshold,
                'current_progress': min(current, ach.threshold),
                'unlocked': unlocked_at is not None,
                'unlocked_at': unlocked_at,
            })

        history = [
            {
                'id': ua.id,
                'title': ua.achievement.title,
                'description': ua.achievement.description,
                'icon': ua.achievement.icon,
                'xp_bonus': ua.achievement.xp_bonus,
                'unlocked_at': ua.unlocked_at,
            }
            for ua in UserAchievement.objects.filter(user=user).select_related('achievement').order_by('-unlocked_at')
        ]

        return Response({
            'unlocked_count': len(unlocked_map),
            'total_count': len(items),
            'items': items,
            'history': history,
        })


class LeaderboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.GET.get('period', 'all')
        today = timezone.localdate()

        users = list(User.objects.filter(is_active=True).select_related('profile'))
        for u in users:
            ensure_profile(u)

        period_xp = {}
        if period == 'weekly':
            start = today - timedelta(days=6)
            rows = DailyActivity.objects.filter(date__gte=start).values('user_id').annotate(xp=Sum('xp_earned'))
            period_xp = {r['user_id']: r['xp'] or 0 for r in rows}
        elif period == 'monthly':
            start = today - timedelta(days=29)
            rows = DailyActivity.objects.filter(date__gte=start).values('user_id').annotate(xp=Sum('xp_earned'))
            period_xp = {r['user_id']: r['xp'] or 0 for r in rows}

        lesson_counts = dict(
            LessonProgress.objects.filter(completed=True)
            .values('user_id')
            .annotate(cnt=Count('id'))
            .values_list('user_id', 'cnt')
        )
        test_counts = dict(
            TestAttempt.objects.values('user_id')
            .annotate(cnt=Count('id'))
            .values_list('user_id', 'cnt')
        )

        ranked = []
        for u in users:
            prof = u.profile
            xp_val = period_xp.get(u.id, 0) if period in ('weekly', 'monthly') else prof.xp
            full_name = f'{u.first_name} {u.last_name}'.strip() or u.username
            avatar_url = request.build_absolute_uri(prof.avatar.url) if prof.avatar else None
            ranked.append({
                'id': u.id,
                'name': full_name,
                'username': u.username,
                'avatar': avatar_url,
                'xp': xp_val,
                'total_xp': prof.xp,
                'level': calculate_level(prof.xp),
                'level_title': level_title(calculate_level(prof.xp)),
                'streak_days': prof.streak_days,
                'lessons_completed': lesson_counts.get(u.id, 0),
                'tests_completed': test_counts.get(u.id, 0),
                'is_me': u.id == request.user.id,
            })

        ranked.sort(key=lambda x: (-x['xp'], -x['total_xp'], -x['streak_days'], x['id']))
        me_entry = None
        for idx, row in enumerate(ranked, start=1):
            row['rank'] = idx
            if row['is_me']:
                me_entry = row

        return Response({
            'period': period,
            'top_users': ranked[:50],
            'me': me_entry,
            'total_users': len(ranked),
        })


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Notification.objects.filter(user=request.user)[:40]
        unread = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({
            'unread_count': unread,
            'items': NotificationSerializer(qs, many=True).data,
        })


class PushConfigView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        configured = bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)
        return Response({
            'enabled': configured,
            'public_key': settings.VAPID_PUBLIC_KEY if configured else '',
        })


class PushSubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        subscription = request.data.get('subscription')
        if not isinstance(subscription, dict):
            return Response({'detail': 'Push obunasi notoʻgʻri.'}, status=status.HTTP_400_BAD_REQUEST)
        endpoint = subscription.get('endpoint')
        keys = subscription.get('keys')
        if not isinstance(endpoint, str) or len(endpoint) > 2048 or not isinstance(keys, dict):
            return Response({'detail': 'Push obunasi maʼlumotlari toʻliq emas.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            URLValidator(schemes=['https'])(endpoint)
        except ValidationError:
            return Response({'detail': 'Push endpoint HTTPS manzil boʻlishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        hostname = (urlparse(endpoint).hostname or '').lower()
        if hostname not in ALLOWED_PUSH_ENDPOINT_HOSTS:
            return Response({'detail': 'Push endpoint ishonchli push xizmatidan boʻlishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)

        p256dh = keys.get('p256dh')
        auth = keys.get('auth')
        if not all(isinstance(value, str) and 1 <= len(value) <= 255 for value in (p256dh, auth)):
            return Response({'detail': 'Push kalitlari notoʻgʻri.'}, status=status.HTTP_400_BAD_REQUEST)

        PushSubscription.objects.update_or_create(
            endpoint=endpoint,
            defaults={'user': request.user, 'p256dh': p256dh, 'auth': auth},
        )
        return Response({'subscribed': True}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        endpoint = request.data.get('endpoint')
        if not isinstance(endpoint, str) or not endpoint:
            return Response({'detail': 'Push endpoint kiritilishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        PushSubscription.objects.filter(user=request.user, endpoint=endpoint).delete()
        return Response({'subscribed': False})


class NotificationMarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk, user=request.user)
        notif.is_read = True
        notif.save(update_fields=['is_read'])
        return Response({'id': notif.id, 'is_read': True})


class NotificationMarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'ok': True})


class StudyScheduleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = StudyScheduleItem.objects.filter(user=request.user).select_related('kurs')
        return Response(StudyScheduleItemSerializer(items, many=True).data)

    def post(self, request):
        serializer = StudyScheduleItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(user=request.user)
        return Response(StudyScheduleItemSerializer(item).data, status=status.HTTP_201_CREATED)


class StudyScheduleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        item = get_object_or_404(StudyScheduleItem, pk=pk, user=request.user)
        if request.data.get('toggle_today'):
            today = timezone.localdate()
            if item.last_completed_date == today:
                item.last_completed_date = None
                item.save(update_fields=['last_completed_date'])
            else:
                item.last_completed_date = today
                item.save(update_fields=['last_completed_date'])
                apply_study_activity(request.user, minutes_delta=item.duration_minutes)
            return Response(StudyScheduleItemSerializer(item).data)

        serializer = StudyScheduleItemSerializer(item, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        item = get_object_or_404(StudyScheduleItem, pk=pk, user=request.user)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CertificateListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        certs = Certificate.objects.filter(user=request.user).select_related('kurs', 'kurs__soha', 'user')
        return Response(CertificateSerializer(certs, many=True).data)


class CertificateDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, code):
        cert = get_object_or_404(Certificate.objects.select_related('kurs', 'kurs__soha', 'user'), certificate_code=code)
        if cert.user != request.user and not request.user.is_staff:
            return Response({'detail': 'Ruxsat yoʻq.'}, status=status.HTTP_403_FORBIDDEN)
        return Response(CertificateSerializer(cert).data)


# ===================== ADMIN PANEL API =====================

class AdminStatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        today = timezone.localdate()
        start = today - timedelta(days=6)
        weekly_rows = []
        for i in range(7):
            d = start + timedelta(days=i)
            agg = DailyActivity.objects.filter(date=d).aggregate(
                minutes=Sum('minutes_studied'),
                lessons=Sum('lessons_completed'),
                tests=Sum('tests_completed'),
                xp=Sum('xp_earned'),
            )
            weekly_rows.append({
                'date': d.isoformat(),
                'label': WEEKDAY_LABELS_UZ[d.weekday()],
                'minutes': agg['minutes'] or 0,
                'lessons': agg['lessons'] or 0,
                'tests': agg['tests'] or 0,
                'xp': agg['xp'] or 0,
            })

        recent_attempts = TestAttempt.objects.select_related('user', 'exercise_set')[:10]
        return Response({
            'counts': {
                'users': User.objects.count(),
                'active_users': User.objects.filter(is_active=True).count(),
                'fields': Soha.objects.count(),
                'courses': Kurs.objects.count(),
                'lessons': Dars.objects.count(),
                'exercises': ExerciseSet.objects.count(),
                'questions': ExerciseQuestion.objects.count(),
                'enrollments': Enrollment.objects.count(),
                'completed_lessons': LessonProgress.objects.filter(completed=True).count(),
                'test_attempts': TestAttempt.objects.count(),
                'certificates': Certificate.objects.count(),
            },
            'weekly_activity': weekly_rows,
            'recent_attempts': [
                {
                    'id': a.id,
                    'user_name': f'{a.user.first_name} {a.user.last_name}'.strip() or a.user.username,
                    'exercise_title': a.exercise_set.title,
                    'percentage': a.percentage,
                    'xp_earned': a.xp_earned,
                    'created_at': a.created_at,
                }
                for a in recent_attempts
            ],
        })


class AdminSohaListCreateView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        qs = Soha.objects.all().order_by('tartib', 'id')
        return Response(AdminSohaSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        serializer = AdminSohaSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(AdminSohaSerializer(obj, context={'request': request}).data, status=status.HTTP_201_CREATED)


class AdminSohaDetailView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def patch(self, request, pk):
        obj = get_object_or_404(Soha, pk=pk)
        serializer = AdminSohaSerializer(obj, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = get_object_or_404(Soha, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminKursListCreateView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        qs = Kurs.objects.select_related('soha').all().order_by('-id')
        return Response(AdminKursSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        serializer = AdminKursSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(AdminKursSerializer(obj, context={'request': request}).data, status=status.HTTP_201_CREATED)


class AdminKursDetailView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def patch(self, request, pk):
        obj = get_object_or_404(Kurs, pk=pk)
        serializer = AdminKursSerializer(obj, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = get_object_or_404(Kurs, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminDarsListCreateView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        qs = Dars.objects.select_related('kurs').all().order_by('kurs_id', 'tartib', 'id')
        kurs_id = request.GET.get('kurs')
        if kurs_id and str(kurs_id).isdigit():
            qs = qs.filter(kurs_id=int(kurs_id))
        return Response(AdminDarsSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        serializer = AdminDarsSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(AdminDarsSerializer(obj, context={'request': request}).data, status=status.HTTP_201_CREATED)


class AdminDarsDetailView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def patch(self, request, pk):
        obj = get_object_or_404(Dars, pk=pk)
        serializer = AdminDarsSerializer(obj, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = get_object_or_404(Dars, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminExerciseListCreateView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = ExerciseSet.objects.all().order_by('-id')
        return Response(ExerciseSetAdminSerializer(qs, many=True).data)

    def post(self, request):
        serializer = ExerciseSetAdminSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(ExerciseSetAdminSerializer(obj).data, status=status.HTTP_201_CREATED)


class AdminExerciseDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        obj = get_object_or_404(ExerciseSet, pk=pk)
        serializer = ExerciseSetAdminSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = get_object_or_404(ExerciseSet, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminQuestionListCreateView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = ExerciseQuestion.objects.all().order_by('exercise_set_id', 'order_index', 'id')
        set_id = request.GET.get('exercise_set')
        if set_id and str(set_id).isdigit():
            qs = qs.filter(exercise_set_id=int(set_id))
        return Response(ExerciseQuestionAdminSerializer(qs, many=True).data)

    def post(self, request):
        serializer = ExerciseQuestionAdminSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(ExerciseQuestionAdminSerializer(obj).data, status=status.HTTP_201_CREATED)


class AdminQuestionDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        obj = get_object_or_404(ExerciseQuestion, pk=pk)
        serializer = ExerciseQuestionAdminSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = get_object_or_404(ExerciseQuestion, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminAchievementListCreateView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(AchievementSerializer(Achievement.objects.all(), many=True).data)

    def post(self, request):
        serializer = AchievementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(AchievementSerializer(obj).data, status=status.HTTP_201_CREATED)


class AdminAchievementDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        obj = get_object_or_404(Achievement, pk=pk)
        serializer = AchievementSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        obj = get_object_or_404(Achievement, pk=pk)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminUsersListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        users = User.objects.select_related('profile').order_by('-date_joined')
        return Response(AdminUserSerializer(users, many=True).data)

    @transaction.atomic
    def post(self, request):
        first_name = str(request.data.get('first_name', '')).strip()
        last_name = str(request.data.get('last_name', '')).strip()
        username = str(request.data.get('username', '')).strip()
        email = str(request.data.get('email', '')).strip()
        password = str(request.data.get('password', '')).strip()
        phone_raw = str(request.data.get('phone', '')).strip()

        if not first_name:
            return Response({'detail': 'Ism kiritilishi shart.'}, status=status.HTTP_400_BAD_REQUEST)
        if not username:
            username = phone_raw
        if len(username) < 3:
            return Response({'detail': 'Username kamida 3 ta belgidan iborat boʻlishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(username__iexact=username).exists():
            return Response({'detail': 'Bu username band.'}, status=status.HTTP_400_BAD_REQUEST)
        if not phone_raw:
            return Response({'detail': 'Telefon raqami kiritilishi shart.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            phone = normalize_phone(phone_raw)
        except Exception as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if Profile.objects.filter(phone=phone).exists():
            return Response({'detail': 'Bu telefon raqam allaqachon roʻyxatdan oʻtgan.'}, status=status.HTTP_400_BAD_REQUEST)
        if not password or len(password) < 8:
            return Response({'detail': 'Parol kamida 8 ta belgidan iborat boʻlishi kerak.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(password)
        except ValidationError as exc:
            return Response({'detail': ' '.join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        user = User(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            is_staff=True,
            is_active=True,
        )
        user.set_password(password)
        user.save()
        Profile.objects.create(user=user, phone=phone)
        return Response(AdminUserSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminUserDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.id == request.user.id and request.data.get('is_active') is False:
            return Response({'detail': 'Oʻzingizni bloklay olmaysiz.'}, status=status.HTTP_400_BAD_REQUEST)
        if 'is_active' in request.data:
            target.is_active = bool(request.data['is_active'])
        if 'is_staff' in request.data and target.id != request.user.id:
            target.is_staff = bool(request.data['is_staff'])
        target.save()
        return Response(AdminUserSerializer(target).data)


# ---------- Kurs boʻlimlari (admin) ----------
class AdminBolimListCreateView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = Bolim.objects.select_related('kurs').all().order_by('kurs_id', 'tartib', 'id')
        kurs_id = request.GET.get('kurs')
        if kurs_id and str(kurs_id).isdigit():
            qs = qs.filter(kurs_id=int(kurs_id))
        return Response(AdminBolimSerializer(qs, many=True).data)

    def post(self, request):
        serializer = AdminBolimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        return Response(AdminBolimSerializer(obj).data, status=status.HTTP_201_CREATED)


class AdminBolimDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        obj = get_object_or_404(Bolim, pk=pk)
        serializer = AdminBolimSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        get_object_or_404(Bolim, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------- Murojaatlar ----------
class ContactView(APIView):
    """Oʻquvchi oʻz murojaatini yuboradi va oʻzinikini koʻradi."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Murojaat.objects.filter(user=request.user)
        return Response(MurojaatCreateSerializer(qs, many=True).data)

    def post(self, request):
        # Spamdan himoya: soatiga 5 tadan koʻp emas
        since = timezone.now() - timedelta(hours=1)
        if Murojaat.objects.filter(user=request.user, created_at__gte=since).count() >= 5:
            return Response({'detail': 'Koʻp murojaat yubordingiz. Birozdan soʻng urinib koʻring.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        serializer = MurojaatCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save(user=request.user)
        return Response(MurojaatCreateSerializer(obj).data, status=status.HTTP_201_CREATED)


class AdminMurojaatListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = Murojaat.objects.select_related('user').all()
        holat = request.GET.get('holat')
        if holat in ('new', 'answered', 'closed'):
            qs = qs.filter(holat=holat)
        return Response(AdminMurojaatSerializer(qs[:300], many=True).data)


class AdminMurojaatDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        obj = get_object_or_404(Murojaat, pk=pk)
        serializer = AdminMurojaatSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        javob = serializer.validated_data.get('javob')
        with transaction.atomic():
            saved = serializer.save()
            if javob and javob.strip():
                saved.holat = 'answered' if saved.holat == 'new' else saved.holat
                saved.answered_at = timezone.now()
                saved.save(update_fields=['holat', 'answered_at'])
                if saved.user_id:
                    Notification.objects.create(
                        user_id=saved.user_id,
                        title='Murojaatingizga javob berildi',
                        message=f'"{saved.mavzu}" boʻyicha javob: {javob.strip()[:300]}',
                        notif_type='info',
                    )
        return Response(AdminMurojaatSerializer(saved).data)

    def delete(self, request, pk):
        get_object_or_404(Murojaat, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------- Bildirishnomalar (admin) ----------
class AdminNotificationView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        latest = Notification.objects.select_related('user').order_by('-created_at')[:30]
        return Response([
            {'id': n.id, 'username': n.user.username, 'title': n.title, 'message': n.message,
             'notif_type': n.notif_type, 'is_read': n.is_read, 'created_at': n.created_at}
            for n in latest
        ])

    def post(self, request):
        title = str(request.data.get('title', '')).strip()
        message = str(request.data.get('message', '')).strip()
        notif_type = request.data.get('notif_type') or 'info'
        user_id = request.data.get('user')
        if not title or not message:
            return Response({'detail': 'Sarlavha va matn majburiy.'}, status=status.HTTP_400_BAD_REQUEST)
        if len(title) > 150:
            return Response({'detail': 'Sarlavha 150 belgidan oshmasin.'}, status=status.HTTP_400_BAD_REQUEST)
        if notif_type not in dict(Notification.TYPES):
            return Response({'detail': 'Notoʻgʻri tur.'}, status=status.HTTP_400_BAD_REQUEST)
        if user_id:
            users = User.objects.filter(pk=user_id, is_active=True)
            if not users.exists():
                return Response({'detail': 'Foydalanuvchi topilmadi.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            users = User.objects.filter(is_active=True)
        notifications = [
            Notification(user=u, title=title, message=message, notif_type=notif_type)
            for u in users
        ]
        Notification.objects.bulk_create(notifications, batch_size=500)
        if settings.TELEGRAM_BOT_TOKEN or (settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY):
            for notification in notifications:
                transaction.on_commit(
                    lambda notification_id=notification.pk: deliver_notification(notification_id),
                    robust=True,
                )
        return Response({'sent': users.count()}, status=status.HTTP_201_CREATED)


# ---------- Sertifikatlar (admin) ----------
class AdminCertificateListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = Certificate.objects.select_related('user', 'kurs').all()[:300]
        return Response(AdminCertificateSerializer(qs, many=True).data)


class AdminCertificateDetailView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, pk):
        get_object_or_404(Certificate, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
