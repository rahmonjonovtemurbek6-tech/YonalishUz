from rest_framework import serializers
from .models import Soha, Kurs, Dars, Enrollment, FavoriteCourse, LessonProgress


def build_media_url(field_file, request=None):
    if not field_file:
        return None
    url = field_file.url
    return request.build_absolute_uri(url) if request else url


class SohaSerializer(serializers.ModelSerializer):
    courses_count = serializers.SerializerMethodField()
    rasmi_url = serializers.SerializerMethodField()

    class Meta:
        model = Soha
        fields = ['id', 'nomi', 'rasmi', 'rasmi_url', 'tavsifi', 'field_code', 'emoji', 'tartib', 'courses_count']

    def get_courses_count(self, obj):
        if hasattr(obj, 'published_courses_count'):
            return obj.published_courses_count
        return obj.kurslar.filter(is_published=True).count()

    def get_rasmi_url(self, obj):
        return build_media_url(obj.rasmi, self.context.get('request'))


class DarsSerializer(serializers.ModelSerializer):
    kurs_nomi = serializers.CharField(source='kurs.nomi', read_only=True)
    bolim_nomi = serializers.CharField(source='bolim.nomi', read_only=True, default='')
    is_completed = serializers.SerializerMethodField()
    video_fayl_url = serializers.SerializerMethodField()
    pdf_material_url = serializers.SerializerMethodField()
    qoshimcha_fayl_url = serializers.SerializerMethodField()
    prev_lesson_id = serializers.SerializerMethodField()
    next_lesson_id = serializers.SerializerMethodField()
    video_watched = serializers.SerializerMethodField()
    tests_passed = serializers.SerializerMethodField()

    class Meta:
        model = Dars
        fields = [
            'id', 'kurs', 'kurs_nomi', 'bolim', 'bolim_nomi', 'nomi', 'video', 'video_fayl', 'video_fayl_url',
            'matn', 'pdf_material', 'pdf_material_url', 'qoshimcha_fayl', 'qoshimcha_fayl_url',
            'tartib', 'davomiyligi_min', 'xp_reward', 'is_completed',
            'prev_lesson_id', 'next_lesson_id',
            'video_watched', 'tests_passed',
        ]

    def _completed_ids(self):
        if 'completed_lesson_ids' in self.context:
            return self.context['completed_lesson_ids']
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            ids = set(
                LessonProgress.objects.filter(user=request.user, completed=True).values_list('dars_id', flat=True)
            )
            self.context['completed_lesson_ids'] = ids
            return ids
        return set()

    def get_is_completed(self, obj):
        return obj.id in self._completed_ids()

    def get_video_fayl_url(self, obj):
        return build_media_url(obj.video_fayl, self.context.get('request'))

    def get_pdf_material_url(self, obj):
        return build_media_url(obj.pdf_material, self.context.get('request'))

    def get_qoshimcha_fayl_url(self, obj):
        return build_media_url(obj.qoshimcha_fayl, self.context.get('request'))

    def get_video_watched(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        progress = LessonProgress.objects.filter(user=request.user, dars=obj).first()
        return bool(progress and progress.video_watched)

    def get_tests_passed(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        from learning.models import ExerciseSet
        exercise_sets = ExerciseSet.objects.filter(dars=obj, is_published=True)
        if not exercise_sets.exists():
            return True
        for exercise in exercise_sets:
            if exercise.questions.exists() and not exercise.attempts.filter(user=request.user, percentage=100, timed_out=False).exists():
                return False
        return True

    def _ordered_ids(self, obj):
        cache = self.context.setdefault('course_lesson_ids_cache', {})
        if obj.kurs_id not in cache:
            cache[obj.kurs_id] = list(
                Dars.objects.filter(kurs_id=obj.kurs_id).order_by('tartib', 'id').values_list('id', flat=True)
            )
        return cache[obj.kurs_id]

    def get_prev_lesson_id(self, obj):
        ids = self._ordered_ids(obj)
        try:
            idx = ids.index(obj.id)
            return ids[idx - 1] if idx > 0 else None
        except ValueError:
            return None

    def get_next_lesson_id(self, obj):
        ids = self._ordered_ids(obj)
        try:
            idx = ids.index(obj.id)
            return ids[idx + 1] if idx < len(ids) - 1 else None
        except ValueError:
            return None


class KursSerializer(serializers.ModelSerializer):
    soha_nomi = serializers.CharField(source='soha.nomi', read_only=True)
    soha_code = serializers.CharField(source='soha.field_code', read_only=True)
    daraja_label = serializers.CharField(source='get_daraja_display', read_only=True)
    rasmi_url = serializers.SerializerMethodField()
    lessons_count = serializers.SerializerMethodField()
    completed_lessons_count = serializers.SerializerMethodField()
    progress_percent = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    next_lesson_id = serializers.SerializerMethodField()
    enrolled_count = serializers.SerializerMethodField()

    class Meta:
        model = Kurs
        fields = [
            'id', 'soha', 'soha_nomi', 'soha_code', 'nomi', 'rasmi', 'rasmi_url',
            'tavsifi', 'davomiyligi', 'daraja', 'daraja_label', 'oqituvchi',
            'is_published', 'created_at', 'lessons_count', 'completed_lessons_count',
            'progress_percent', 'is_enrolled', 'is_favorite', 'next_lesson_id', 'enrolled_count',
        ]

    def get_rasmi_url(self, obj):
        return build_media_url(obj.rasmi, self.context.get('request'))

    def _lesson_ids(self, obj):
        return list(obj.darslar.order_by('tartib', 'id').values_list('id', flat=True))

    def _completed_ids(self):
        if 'completed_lesson_ids' in self.context:
            return self.context['completed_lesson_ids']
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            ids = set(
                LessonProgress.objects.filter(user=request.user, completed=True).values_list('dars_id', flat=True)
            )
            self.context['completed_lesson_ids'] = ids
            return ids
        return set()

    def _enrolled_ids(self):
        if 'enrolled_course_ids' in self.context:
            return self.context['enrolled_course_ids']
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            ids = set(Enrollment.objects.filter(user=request.user).values_list('kurs_id', flat=True))
            self.context['enrolled_course_ids'] = ids
            return ids
        return set()

    def _favorite_ids(self):
        if 'favorite_course_ids' in self.context:
            return self.context['favorite_course_ids']
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            ids = set(FavoriteCourse.objects.filter(user=request.user).values_list('kurs_id', flat=True))
            self.context['favorite_course_ids'] = ids
            return ids
        return set()

    def get_lessons_count(self, obj):
        return obj.darslar.count()

    def get_completed_lessons_count(self, obj):
        lesson_ids = self._lesson_ids(obj)
        completed = self._completed_ids()
        return sum(1 for lid in lesson_ids if lid in completed)

    def get_progress_percent(self, obj):
        lesson_ids = self._lesson_ids(obj)
        if not lesson_ids:
            return 0
        done = sum(1 for lid in lesson_ids if lid in self._completed_ids())
        return round((done / len(lesson_ids)) * 100)

    def get_is_enrolled(self, obj):
        return obj.id in self._enrolled_ids()

    def get_is_favorite(self, obj):
        return obj.id in self._favorite_ids()

    def get_next_lesson_id(self, obj):
        lesson_ids = self._lesson_ids(obj)
        if not lesson_ids:
            return None
        completed = self._completed_ids()
        for lid in lesson_ids:
            if lid not in completed:
                return lid
        return lesson_ids[0]

    def get_enrolled_count(self, obj):
        return obj.enrollments.count()
