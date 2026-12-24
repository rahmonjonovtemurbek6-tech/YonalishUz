from django.shortcuts import render

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from courses.models import Kurs, Soha
from .models import Question, TestResult
from .serializers import QuestionSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def questions(request):
    data = Question.objects.all()
    serializer = QuestionSerializer(data, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_result(request):
    answers = request.data.get('answers', [])
    course = request.data.get('course', '')

    if not isinstance(answers, list) or not answers:
        return Response({'error': 'Javoblar yuborilmadi'}, status=400)

    scores = {code: 0 for code, _ in Soha.FIELD_CHOICES}

    for answer in answers:
        if isinstance(answer, str) and answer in scores:
            scores[answer] += 1

    if not any(scores.values()):
        return Response({'error': 'Javoblar notoʻgʻri'}, status=400)

    best_field = max(scores, key=scores.get)
    courses = Kurs.objects.filter(soha__field_code=best_field, is_published=True)

    result = TestResult.objects.create(
        user=request.user,
        best_field=best_field,
        scores=scores,
        answers=answers,
        course=str(course)[:200]
    )

    return Response({
        'id': result.id,
        'best_field': result.best_field,
        'scores': result.scores,
        'course': result.course,
        'recommended_courses': [{'id': k.id, 'nomi': k.nomi, 'daraja': k.daraja} for k in courses[:5]],
    })
