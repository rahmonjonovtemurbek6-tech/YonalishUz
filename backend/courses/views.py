import mimetypes
import os
import re

from django.conf import settings
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils._os import safe_join
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from learning.models import ExerciseSet
from learning.serializers import ExerciseSetListSerializer
from learning.services import apply_study_activity, evaluate_achievements, record_lesson_completion
from .models import Dars, Enrollment, FavoriteCourse, Kurs, LessonProgress, Soha
from .serializers import DarsSerializer, KursSerializer, SohaSerializer


class MediaFileView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, path):
        try:
            file_path = safe_join(settings.MEDIA_ROOT, path)
        except (AttributeError, ValueError):
            raise Http404

        if not os.path.isfile(file_path):
            raise Http404

        file_size = os.path.getsize(file_path)
        content_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        range_header = request.headers.get('Range')

        if range_header:
            match = re.match(r'bytes=(\d*)-(\d*)', range_header)
            if match:
                start_text, end_text = match.groups()
                if start_text:
                    start = int(start_text)
                    end = int(end_text) if end_text else file_size - 1
                else:
                    suffix_length = int(end_text or 0)
                    start = max(file_size - suffix_length, 0)
                    end = file_size - 1
                if start >= file_size:
                    return Response(status=416, headers={
                        'Content-Range': f'bytes */{file_size}',
                    })
                # Katta video butunlay xotiraga o'qilmasin: 2 MB bo'laklab beriladi
                end = min(end, file_size - 1, start + 2 * 1024 * 1024 - 1)
                if end < start:
                    return HttpResponse(status=416, headers={'Content-Range': f'bytes */{file_size}'})
                with open(file_path, 'rb') as file_handle:
                    file_handle.seek(start)
                    content = file_handle.read(end - start + 1)
                response = HttpResponse(content, status=206, content_type=content_type)
                response['Content-Length'] = str(end - start + 1)
                response['Content-Range'] = f'bytes {start}-{end}/{file_size}'
                response['Accept-Ranges'] = 'bytes'
                return response

        response = FileResponse(open(file_path, 'rb'), content_type=content_type)
        response['Accept-Ranges'] = 'bytes'
        response['Content-Length'] = str(file_size)
        return response


class SohaListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        sohalar = Soha.objects.annotate(
            published_courses_count=Count('kurslar', filter=Q(kurslar__is_published=True))
        ).order_by('tartib', 'id')
        serializer = SohaSerializer(sohalar, many=True, context={'request': request})
        return Response(serializer.data)


class KursListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = Kurs.objects.select_related('soha').filter(is_published=True)

        field = request.GET.get('field')
        if field:
            if str(field).isdigit():
                qs = qs.filter(soha_id=int(field))
            else:
                qs = qs.filter(soha__field_code=field)

        level = request.GET.get('level')
        if level:
            qs = qs.filter(daraja=level)

        q = (request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(Q(nomi__icontains=q) | Q(tavsifi__icontains=q) | Q(soha__nomi__icontains=q))

        if request.user.is_authenticated:
            if request.GET.get('enrolled') == '1':
                qs = qs.filter(enrollments__user=request.user)
            if request.GET.get('favorite') == '1':
                qs = qs.filter(favorites__user=request.user)

        serializer = KursSerializer(qs.distinct(), many=True, context={'request': request})
        return Response(serializer.data)


class KursDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        kurs = get_object_or_404(Kurs.objects.select_related('soha'), pk=pk, is_published=True)
        kurs_data = KursSerializer(kurs, context={'request': request}).data
        lessons = kurs.darslar.order_by('tartib', 'id')
        lessons_data = DarsSerializer(lessons, many=True, context={'request': request}).data
        exercises = ExerciseSet.objects.filter(kurs=kurs, is_published=True)
        exercises_data = ExerciseSetListSerializer(exercises, many=True, context={'request': request}).data
        return Response({
            **kurs_data,
            'lessons': lessons_data,
            'exercises': exercises_data,
        })


class EnrollCourseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        kurs = get_object_or_404(Kurs, pk=pk, is_published=True)
        enrollment, created = Enrollment.objects.get_or_create(user=request.user, kurs=kurs)
        if created:
            from learning.models import Notification
            Notification.objects.create(
                user=request.user,
                title='Yangi kurs qoʻshildi',
                message=f'"{kurs.nomi}" kursi oʻqish roʻyxatingizga qoʻshildi. Oʻqishni boshlang!',
                notif_type='course',
            )
        return Response(
            {
                'enrolled': True,
                'created': created,
                'kurs': KursSerializer(kurs, context={'request': request}).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ToggleFavoriteCourseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        kurs = get_object_or_404(Kurs, pk=pk, is_published=True)
        fav = FavoriteCourse.objects.filter(user=request.user, kurs=kurs).first()
        if fav:
            fav.delete()
            is_favorite = False
        else:
            FavoriteCourse.objects.create(user=request.user, kurs=kurs)
            is_favorite = True
        return Response({'is_favorite': is_favorite, 'kurs_id': kurs.id})


class DarsListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        course_id = request.GET.get('kurs')
        if not course_id or not str(course_id).isdigit():
            return Response({'error': 'Kurs ID yuborilmadi'}, status=status.HTTP_400_BAD_REQUEST)
        data = Dars.objects.select_related('kurs').filter(kurs_id=int(course_id)).order_by('tartib', 'id')
        serializer = DarsSerializer(data, many=True, context={'request': request})
        return Response(serializer.data)


class DarsDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        lessons = Dars.objects.select_related('kurs')
        if not request.user.is_staff:
            lessons = lessons.filter(kurs__is_published=True)
        dars = get_object_or_404(lessons, pk=pk)
        LessonProgress.objects.get_or_create(user=request.user, dars=dars)
        data = DarsSerializer(dars, context={'request': request}).data
        exercises = ExerciseSet.objects.filter(dars=dars, is_published=True)
        data['exercises'] = ExerciseSetListSerializer(exercises, many=True, context={'request': request}).data
        return Response(data)


class CompleteLessonView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        dars = get_object_or_404(Dars.objects.select_related('kurs'), pk=pk)
        progress, _ = LessonProgress.objects.get_or_create(user=request.user, dars=dars)

        if not progress.completed:
            has_video = bool(dars.video or dars.video_fayl)
            if has_video:
                if not progress.video_watched:
                    return Response({
                        'completed': False,
                        'detail': 'XP olish uchun videoni oxirigacha koʻring.',
                        'video_watched': False,
                    }, status=status.HTTP_400_BAD_REQUEST)

            exercise_sets = ExerciseSet.objects.filter(dars=dars, is_published=True)
            if has_video and not any(exercise.questions.exists() for exercise in exercise_sets):
                return Response({
                    'completed': False,
                    'detail': 'XP olish uchun avval darsga test biriktirilishi kerak.',
                    'tests_required': True,
                }, status=status.HTTP_400_BAD_REQUEST)
            for exercise in exercise_sets:
                if exercise.questions.exists() and not exercise.attempts.filter(user=request.user, percentage=100, timed_out=False).exists():
                    return Response({
                        'completed': False,
                        'detail': 'XP olish uchun dars mashqlarini 100% bajarish kerak.',
                        'tests_passed': False,
                    }, status=status.HTTP_400_BAD_REQUEST)

        result = record_lesson_completion(request.user, dars)
        from register.serializers import UserSerializer
        return Response({
            'completed': True,
            'first_time': result['first_time'],
            'xp_awarded': result['xp_awarded'],
            'goal_bonus_given': result['goal_bonus_given'],
            'progress_percent': result['progress_percent'],
            'completed_count': result['completed_count'],
            'total_lessons': result['total_lessons'],
            'certificate_code': result['certificate'].certificate_code if result['certificate'] else None,
            'unlocked_achievements': [
                {'code': a.code, 'title': a.title, 'xp_bonus': a.xp_bonus}
                for a in result['unlocked_achievements']
            ],
            'user': UserSerializer(request.user, context={'request': request}).data,
        })


class MarkLessonVideoWatchedView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        dars = get_object_or_404(Dars, pk=pk)
        progress, _ = LessonProgress.objects.get_or_create(user=request.user, dars=dars)
        progress.video_watched = True
        progress.save(update_fields=['video_watched', 'last_opened_at'])
        return Response({
            'video_watched': True,
        })


class LogStudyTimeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        get_object_or_404(Dars, pk=pk)
        try:
            minutes = int(request.data.get('minutes', 1))
        except (TypeError, ValueError):
            minutes = 1
        minutes = max(1, min(minutes, 15))
        res = apply_study_activity(request.user, minutes_delta=minutes)
        evaluate_achievements(request.user)
        return Response({
            'minutes_studied_today': res['daily'].minutes_studied,
            'xp_awarded': res['xp_awarded'],
            'goal_bonus_given': res['goal_bonus_given'],
        })
