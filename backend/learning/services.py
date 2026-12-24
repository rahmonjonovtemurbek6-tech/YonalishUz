import uuid
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from courses.models import Enrollment, LessonProgress
from register.models import ensure_profile, calculate_level
from .models import (
    Achievement,
    Certificate,
    DailyActivity,
    Notification,
    TestAttempt,
    UserAchievement,
)


DAILY_GOAL_BONUS_XP = 30


def _refresh_streak(profile, today):
    if profile.last_study_date == today:
        if profile.streak_days == 0:
            profile.streak_days = 1
    elif profile.last_study_date == today - timedelta(days=1):
        profile.streak_days += 1
    else:
        profile.streak_days = 1
    profile.last_study_date = today
    if profile.streak_days > profile.longest_streak:
        profile.longest_streak = profile.streak_days


def evaluate_achievements(user):
    profile = ensure_profile(user)
    lessons_count = LessonProgress.objects.filter(user=user, completed=True).count()
    tests_count = TestAttempt.objects.filter(user=user, percentage=100, timed_out=False).values("exercise_set").distinct().count()
    has_perfect = TestAttempt.objects.filter(user=user, percentage=100, timed_out=False).exists()
    courses_completed = Enrollment.objects.filter(user=user, completed_at__isnull=False).count()

    unlocked_ids = set(
        UserAchievement.objects.filter(user=user).values_list('achievement_id', flat=True)
    )
    newly_unlocked = []

    for ach in Achievement.objects.exclude(id__in=unlocked_ids):
        met = False
        if ach.rule_type == 'lessons_count':
            met = lessons_count >= ach.threshold
        elif ach.rule_type == 'tests_count':
            met = tests_count >= ach.threshold
        elif ach.rule_type == 'perfect_test':
            met = has_perfect
        elif ach.rule_type == 'streak_days':
            met = profile.streak_days >= ach.threshold
        elif ach.rule_type == 'xp_total':
            met = profile.xp >= ach.threshold
        elif ach.rule_type == 'courses_completed':
            met = courses_completed >= ach.threshold

        if met:
            UserAchievement.objects.create(user=user, achievement=ach)
            newly_unlocked.append(ach)
            if ach.xp_bonus:
                profile.xp += ach.xp_bonus
                profile.level = calculate_level(profile.xp)
            Notification.objects.create(
                user=user,
                title=f'Yangi yutuq: {ach.title}!',
                message=f'{ach.description} (+{ach.xp_bonus} XP)',
                notif_type='achievement',
            )

    if newly_unlocked:
        profile.save()

    return newly_unlocked


@transaction.atomic
def apply_study_activity(user, *, minutes_delta=0, lessons_delta=0, tests_delta=0, xp_delta=0):
    today = timezone.localdate()
    profile = ensure_profile(user)
    _refresh_streak(profile, today)

    daily, _ = DailyActivity.objects.get_or_create(user=user, date=today)
    daily.minutes_studied += max(0, int(minutes_delta))
    daily.lessons_completed += max(0, int(lessons_delta))
    daily.tests_completed += max(0, int(tests_delta))

    total_xp = max(0, int(xp_delta))
    goal_bonus_given = False
    if daily.minutes_studied >= profile.daily_goal_minutes and not daily.goal_bonus_awarded:
        daily.goal_bonus_awarded = True
        total_xp += DAILY_GOAL_BONUS_XP
        goal_bonus_given = True
        Notification.objects.create(
            user=user,
            title='Kunlik maqsad bajarildi!',
            message=f'Bugungi {profile.daily_goal_minutes} daqiqalik maqsadingiz uchun +{DAILY_GOAL_BONUS_XP} bonus XP berildi.',
            notif_type='xp',
        )

    daily.xp_earned += total_xp
    daily.save()

    profile.xp += total_xp
    profile.level = calculate_level(profile.xp)
    profile.save()

    unlocked = evaluate_achievements(user)
    return {
        'xp_awarded': total_xp,
        'goal_bonus_given': goal_bonus_given,
        'unlocked_achievements': unlocked,
        'profile': profile,
        'daily': daily,
    }


@transaction.atomic
def record_lesson_completion(user, dars):
    now = timezone.now()
    Enrollment.objects.get_or_create(user=user, kurs=dars.kurs)
    progress, _ = LessonProgress.objects.get_or_create(user=user, dars=dars)
    first_time = not progress.completed
    if first_time:
        progress.completed = True
        progress.completed_at = now
        progress.save()

    xp_delta = dars.xp_reward if first_time else 0
    minutes_delta = dars.davomiyligi_min if first_time else 0
    lessons_delta = 1 if first_time else 0

    # Kursning barcha darslari tugallanganini tekshirish
    course_lesson_ids = list(dars.kurs.darslar.values_list('id', flat=True))
    completed_count = LessonProgress.objects.filter(
        user=user, dars_id__in=course_lesson_ids, completed=True
    ).count()

    certificate = None
    if course_lesson_ids and completed_count >= len(course_lesson_ids):
        enrollment = Enrollment.objects.filter(user=user, kurs=dars.kurs).first()
        if enrollment and not enrollment.completed_at:
            enrollment.completed_at = now
            enrollment.save()
        cert, created = Certificate.objects.get_or_create(
            user=user,
            kurs=dars.kurs,
            defaults={'certificate_code': f'YN-{uuid.uuid4().hex[:8].upper()}'},
        )
        if created:
            certificate = cert
            Notification.objects.create(
                user=user,
                title='Sertifikat tayyor!',
                message=f'"{dars.kurs.nomi}" kursini 100% tugatdingiz va sertifikat oldingiz.',
                notif_type='course',
            )

    activity_res = apply_study_activity(
        user,
        minutes_delta=minutes_delta,
        lessons_delta=lessons_delta,
        xp_delta=xp_delta,
    )

    progress_percent = round((completed_count / len(course_lesson_ids)) * 100) if course_lesson_ids else 0
    return {
        'first_time': first_time,
        'progress_percent': progress_percent,
        'completed_count': completed_count,
        'total_lessons': len(course_lesson_ids),
        'certificate': certificate,
        **activity_res,
    }


def _normalize_text(val: str) -> str:
    return ' '.join(str(val or '').strip().lower().split())


def check_question_answer(question, user_answer) -> bool:
    qtype = question.question_type
    if qtype == 'quiz':
        if user_answer is None or user_answer == '':
            return False
        # Variant indeksi yoki aniq matn bo'lishi mumkin
        if str(user_answer).strip() == str(question.correct_answer).strip():
            return True
        opts = question.options or []
        try:
            idx = int(question.correct_answer)
            if 0 <= idx < len(opts) and _normalize_text(user_answer) == _normalize_text(opts[idx]):
                return True
        except (ValueError, TypeError):
            pass
        return False

    if qtype == 'order':
        return _normalize_text(user_answer) == _normalize_text(question.correct_answer)

    # 'fill' yoki 'qa': '|' bilan ajratilgan bir nechta to'g'ri javob variantlarini qo'llab-quvvatlaydi
    accepted = [_normalize_text(part) for part in str(question.correct_answer).split('|') if part.strip()]
    normalized_user = _normalize_text(user_answer)
    if not normalized_user:
        return False
    if normalized_user in accepted:
        return True
    # 'qa' uchun asosiy kalit so'zlar mos kelsa ham tekshirish
    if qtype == 'qa':
        for acc in accepted:
            if len(acc) >= 4 and acc in normalized_user:
                return True
    return False


def format_correct_answer_display(question) -> str:
    if question.question_type == 'quiz':
        opts = question.options or []
        try:
            idx = int(question.correct_answer)
            if 0 <= idx < len(opts):
                return str(opts[idx])
        except (ValueError, TypeError):
            pass
    return str(question.correct_answer).split('|')[0]
