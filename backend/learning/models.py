from django.conf import settings
from django.db import models
from courses.models import Soha, Kurs, Dars


class ExerciseSet(models.Model):
    TYPE_CHOICES = [
        ('quiz', 'Variantli test'),
        ('fill', 'Boʻsh joyni toʻldirish'),
        ('order', 'Soʻzlarni tartiblash'),
        ('qa', 'Savol-javob'),
        ('timed', 'Vaqtli test'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    exercise_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='quiz')
    soha = models.ForeignKey(Soha, null=True, blank=True, on_delete=models.SET_NULL, related_name='exercise_sets')
    kurs = models.ForeignKey(Kurs, null=True, blank=True, on_delete=models.SET_NULL, related_name='exercise_sets')
    dars = models.ForeignKey(Dars, null=True, blank=True, on_delete=models.SET_NULL, related_name='exercise_sets')
    time_limit_seconds = models.PositiveIntegerField(default=0)
    xp_per_correct = models.PositiveIntegerField(default=10)
    bonus_xp = models.PositiveIntegerField(default=15)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.title} ({self.get_exercise_type_display()})'


class ExerciseQuestion(models.Model):
    QUESTION_TYPES = [
        ('quiz', 'Variantli'),
        ('fill', 'Boʻsh joyni toʻldirish'),
        ('order', 'Soʻzlarni tartiblash'),
        ('qa', 'Savol-javob'),
    ]

    exercise_set = models.ForeignKey(ExerciseSet, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='quiz')
    prompt = models.TextField()
    hint = models.CharField(max_length=300, blank=True)
    options = models.JSONField(default=list, blank=True)
    correct_answer = models.TextField()
    explanation = models.TextField(blank=True)
    order_index = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order_index', 'id']

    def __str__(self):
        return f'{self.exercise_set.title}: {self.prompt[:50]}'


class TestAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='test_attempts')
    exercise_set = models.ForeignKey(ExerciseSet, on_delete=models.CASCADE, related_name='attempts')
    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    percentage = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    duration_seconds = models.PositiveIntegerField(default=0)
    timed_out = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class TestAttemptAnswer(models.Model):
    attempt = models.ForeignKey(TestAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(ExerciseQuestion, on_delete=models.CASCADE)
    user_answer = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)


class DailyActivity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_activities')
    date = models.DateField()
    minutes_studied = models.PositiveIntegerField(default=0)
    lessons_completed = models.PositiveIntegerField(default=0)
    tests_completed = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    goal_bonus_awarded = models.BooleanField(default=False)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']


class Achievement(models.Model):
    RULE_TYPES = [
        ('lessons_count', 'Tugatilgan darslar soni'),
        ('tests_count', 'Ishlangan testlar soni'),
        ('perfect_test', '100% natijali test'),
        ('streak_days', 'Ketma-ket oʻqilgan kunlar'),
        ('xp_total', 'Umumiy XP'),
        ('courses_completed', 'Tugatilgan kurslar soni'),
        ('manual', 'Qoʻlda beriladigan'),
    ]

    code = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=300)
    icon = models.CharField(max_length=30, default='trophy')
    xp_bonus = models.PositiveIntegerField(default=50)
    rule_type = models.CharField(max_length=30, choices=RULE_TYPES, default='lessons_count')
    threshold = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['threshold', 'id']

    def __str__(self):
        return self.title


class UserAchievement(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='user_achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name='user_unlocks')
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'achievement')
        ordering = ['-unlocked_at']


class Notification(models.Model):
    TYPES = [
        ('achievement', 'Yutuq'),
        ('course', 'Kurs'),
        ('reminder', 'Eslatma'),
        ('xp', 'XP Bonus'),
        ('info', 'Maʼlumot'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=150)
    message = models.TextField()
    notif_type = models.CharField(max_length=30, choices=TYPES, default='info')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class PushSubscription(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='push_subscriptions')
    endpoint = models.URLField(max_length=2048, unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'Push subscription for user {self.user_id}'


class StudyScheduleItem(models.Model):
    DAYS = [
        (0, 'Dushanba'),
        (1, 'Seshanba'),
        (2, 'Chorshanba'),
        (3, 'Payshanba'),
        (4, 'Juma'),
        (5, 'Shanba'),
        (6, 'Yakshanba'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='schedule_items')
    day_of_week = models.PositiveSmallIntegerField(choices=DAYS, default=0)
    title = models.CharField(max_length=200)
    kurs = models.ForeignKey(Kurs, null=True, blank=True, on_delete=models.SET_NULL)
    start_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(default=30)
    last_completed_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['day_of_week', 'start_time', 'id']


class Certificate(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certificates')
    kurs = models.ForeignKey(Kurs, on_delete=models.CASCADE, related_name='certificates')
    certificate_code = models.CharField(max_length=32, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'kurs')
        ordering = ['-issued_at']


class LessonNote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_notes')
    dars = models.ForeignKey(Dars, on_delete=models.CASCADE, related_name='learner_notes')
    content = models.TextField(blank=True, max_length=5000)
    is_bookmarked = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'dars')
        ordering = ['-updated_at']


class CourseReview(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='course_reviews')
    kurs = models.ForeignKey(Kurs, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'kurs')
        ordering = ['-updated_at']


class LessonPost(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_posts')
    dars = models.ForeignKey(Dars, on_delete=models.CASCADE, related_name='discussion_posts')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies')
    message = models.CharField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']


class Murojaat(models.Model):
    STATUS = [
        ('new', 'Yangi'),
        ('answered', 'Javob berilgan'),
        ('closed', 'Yopilgan'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='murojaatlar')
    mavzu = models.CharField(max_length=150)
    xabar = models.TextField(max_length=3000)
    holat = models.CharField(max_length=20, choices=STATUS, default='new')
    javob = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Murojaat'
        verbose_name_plural = 'Murojaatlar'

    def __str__(self):
        return self.mavzu
