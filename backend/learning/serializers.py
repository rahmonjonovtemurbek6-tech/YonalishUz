from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import serializers
from courses.models import Bolim, Dars, Kurs, Soha
from courses.validators import (
    validate_attachment_file,
    validate_image_file,
    validate_pdf_file,
    validate_video_file,
)
from register.models import ensure_profile, calculate_level, level_title
from .models import (
    Achievement,
    Certificate,
    ExerciseQuestion,
    ExerciseSet,
    Murojaat,
    Notification,
    StudyScheduleItem,
    TestAttempt,
    UserAchievement,
)


class ExerciseQuestionPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExerciseQuestion
        fields = ['id', 'question_type', 'prompt', 'hint', 'options', 'order_index']


class ExerciseQuestionAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExerciseQuestion
        fields = [
            'id', 'exercise_set', 'question_type', 'prompt', 'hint',
            'options', 'correct_answer', 'explanation', 'order_index',
        ]


class ExerciseSetListSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source='get_exercise_type_display', read_only=True)
    soha_nomi = serializers.CharField(source='soha.nomi', read_only=True, default='')
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True, default='')
    questions_count = serializers.SerializerMethodField()
    attempts_count = serializers.SerializerMethodField()
    best_percentage = serializers.SerializerMethodField()

    class Meta:
        model = ExerciseSet
        fields = [
            'id', 'title', 'description', 'exercise_type', 'type_label',
            'soha', 'soha_nomi', 'kurs', 'kurs_nomi', 'dars',
            'time_limit_seconds', 'xp_per_correct', 'bonus_xp',
            'is_published', 'questions_count', 'attempts_count', 'best_percentage',
        ]

    def get_questions_count(self, obj):
        return obj.questions.count()

    def get_attempts_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.attempts.filter(user=request.user).count()
        return 0

    def get_best_percentage(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            best = obj.attempts.filter(user=request.user).order_by('-percentage').first()
            return best.percentage if best else None
        return None


class ExerciseSetAdminSerializer(serializers.ModelSerializer):
    questions_count = serializers.SerializerMethodField()

    class Meta:
        model = ExerciseSet
        fields = [
            'id', 'title', 'description', 'exercise_type', 'soha', 'kurs',
            'dars', 'time_limit_seconds', 'xp_per_correct', 'bonus_xp',
            'is_published', 'questions_count',
        ]

    def get_questions_count(self, obj):
        return obj.questions.count()


class TestAttemptSerializer(serializers.ModelSerializer):
    exercise_title = serializers.CharField(source='exercise_set.title', read_only=True)
    exercise_type = serializers.CharField(source='exercise_set.exercise_type', read_only=True)

    class Meta:
        model = TestAttempt
        fields = [
            'id', 'exercise_set', 'exercise_title', 'exercise_type',
            'score', 'total_questions', 'percentage', 'xp_earned',
            'duration_seconds', 'timed_out', 'created_at',
        ]


class AchievementSerializer(serializers.ModelSerializer):
    rule_label = serializers.CharField(source='get_rule_type_display', read_only=True)

    class Meta:
        model = Achievement
        fields = ['id', 'code', 'title', 'description', 'icon', 'xp_bonus', 'rule_type', 'rule_label', 'threshold']


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'title', 'message', 'notif_type', 'is_read', 'created_at']


class StudyScheduleItemSerializer(serializers.ModelSerializer):
    day_label = serializers.CharField(source='get_day_of_week_display', read_only=True)
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True, default='')
    completed_today = serializers.SerializerMethodField()

    class Meta:
        model = StudyScheduleItem
        fields = [
            'id', 'day_of_week', 'day_label', 'title', 'kurs', 'kurs_nomi',
            'start_time', 'duration_minutes', 'last_completed_date', 'completed_today',
        ]

    def get_completed_today(self, obj):
        return obj.last_completed_date == timezone.localdate()


class CertificateSerializer(serializers.ModelSerializer):
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True)
    soha_nomi = serializers.CharField(source='kurs.soha.nomi', read_only=True)
    student_name = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = ['id', 'kurs', 'kurs_nomi', 'soha_nomi', 'student_name', 'certificate_code', 'issued_at']

    def get_student_name(self, obj):
        full = f'{obj.user.first_name} {obj.user.last_name}'.strip()
        return full or obj.user.username


class AdminSohaSerializer(serializers.ModelSerializer):
    courses_count = serializers.SerializerMethodField()
    rasmi_url = serializers.SerializerMethodField()

    class Meta:
        model = Soha
        fields = ['id', 'nomi', 'rasmi', 'rasmi_url', 'tavsifi', 'field_code', 'emoji', 'tartib', 'courses_count']

    def validate_rasmi(self, value):
        return validate_image_file(value)

    def get_courses_count(self, obj):
        return obj.kurslar.count()

    def get_rasmi_url(self, obj):
        if not obj.rasmi:
            return None
        req = self.context.get('request')
        return req.build_absolute_uri(obj.rasmi.url) if req else obj.rasmi.url


class AdminKursSerializer(serializers.ModelSerializer):
    soha_nomi = serializers.CharField(source='soha.nomi', read_only=True)
    daraja_label = serializers.CharField(source='get_daraja_display', read_only=True)
    rasmi_url = serializers.SerializerMethodField()
    lessons_count = serializers.SerializerMethodField()

    class Meta:
        model = Kurs
        fields = [
            'id', 'soha', 'soha_nomi', 'nomi', 'rasmi', 'rasmi_url', 'tavsifi',
            'davomiyligi', 'daraja', 'daraja_label', 'oqituvchi', 'is_published', 'lessons_count',
        ]

    def validate_rasmi(self, value):
        return validate_image_file(value)

    def get_rasmi_url(self, obj):
        if not obj.rasmi:
            return None
        req = self.context.get('request')
        return req.build_absolute_uri(obj.rasmi.url) if req else obj.rasmi.url

    def get_lessons_count(self, obj):
        return obj.darslar.count()


class AdminDarsSerializer(serializers.ModelSerializer):
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True)
    bolim_nomi = serializers.CharField(source='bolim.nomi', read_only=True, default='')
    video_fayl_url = serializers.SerializerMethodField()
    pdf_material_url = serializers.SerializerMethodField()
    qoshimcha_fayl_url = serializers.SerializerMethodField()

    class Meta:
        model = Dars
        fields = [
            'id', 'kurs', 'kurs_nomi', 'bolim', 'bolim_nomi', 'nomi', 'video', 'video_fayl', 'video_fayl_url',
            'matn', 'pdf_material', 'pdf_material_url', 'qoshimcha_fayl', 'qoshimcha_fayl_url',
            'tartib', 'davomiyligi_min', 'xp_reward',
        ]

    def validate(self, attrs):
        bolim = attrs.get('bolim')
        kurs = attrs.get('kurs') or getattr(self.instance, 'kurs', None)
        if bolim and kurs and bolim.kurs_id != kurs.id:
            raise serializers.ValidationError({'bolim': 'Boʻlim tanlangan kursga tegishli emas.'})
        return attrs

    def validate_video_fayl(self, value):
        return validate_video_file(value)

    def validate_pdf_material(self, value):
        return validate_pdf_file(value)

    def validate_qoshimcha_fayl(self, value):
        return validate_attachment_file(value)

    def _url(self, f):
        if not f:
            return None
        req = self.context.get('request')
        return req.build_absolute_uri(f.url) if req else f.url

    def get_video_fayl_url(self, obj):
        return self._url(obj.video_fayl)

    def get_pdf_material_url(self, obj):
        return self._url(obj.pdf_material)

    def get_qoshimcha_fayl_url(self, obj):
        return self._url(obj.qoshimcha_fayl)


class AdminUserSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    xp = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    level_title = serializers.SerializerMethodField()
    streak_days = serializers.SerializerMethodField()
    lessons_completed = serializers.SerializerMethodField()
    tests_completed = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'name',
            'phone', 'is_active', 'is_staff', 'is_superuser', 'date_joined',
            'xp', 'level', 'level_title', 'streak_days', 'lessons_completed', 'tests_completed',
        ]

    def get_name(self, obj):
        full = f'{obj.first_name} {obj.last_name}'.strip()
        return full or obj.username

    def get_phone(self, obj):
        return ensure_profile(obj).phone

    def get_xp(self, obj):
        return ensure_profile(obj).xp

    def get_level(self, obj):
        return calculate_level(ensure_profile(obj).xp)

    def get_level_title(self, obj):
        return level_title(self.get_level(obj))

    def get_streak_days(self, obj):
        return ensure_profile(obj).streak_days

    def get_lessons_completed(self, obj):
        return obj.lesson_progress.filter(completed=True).count()

    def get_tests_completed(self, obj):
        return obj.test_attempts.count()


class AdminBolimSerializer(serializers.ModelSerializer):
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True)
    lessons_count = serializers.SerializerMethodField()

    class Meta:
        model = Bolim
        fields = ['id', 'kurs', 'kurs_nomi', 'nomi', 'tartib', 'lessons_count']

    def get_lessons_count(self, obj):
        return obj.darslar.count()


class MurojaatCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Murojaat
        fields = ['id', 'mavzu', 'xabar', 'holat', 'javob', 'created_at']
        read_only_fields = ['id', 'holat', 'javob', 'created_at']

    def validate_mavzu(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError('Mavzu juda qisqa.')
        return value

    def validate_xabar(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError('Xabar kamida 10 ta belgidan iborat boʻlsin.')
        return value


class AdminMurojaatSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True, default='')

    class Meta:
        model = Murojaat
        fields = ['id', 'username', 'mavzu', 'xabar', 'holat', 'javob', 'created_at', 'answered_at']
        read_only_fields = ['id', 'username', 'mavzu', 'xabar', 'created_at', 'answered_at']


class AdminCertificateSerializer(serializers.ModelSerializer):
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Certificate
        fields = ['id', 'username', 'kurs', 'kurs_nomi', 'certificate_code', 'issued_at']
