from django.contrib.auth import get_user_model
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.authentication import SessionAuthentication
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from .serializers import UserSerializer


@method_decorator(staff_member_required, name='dispatch')
class UserDashboardView(TemplateView):
    template_name = 'user.html'


class PasswordResetPageView(TemplateView):
    template_name = 'password_reset.html'


class UserView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request, pk=None):
        User = get_user_model()
        if pk is not None:
            users = get_object_or_404(User, pk=pk)
            serializer = UserSerializer(users)
            return Response(serializer.data)

        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def patch(self, request, pk):
        user = get_object_or_404(get_user_model(), pk=pk)
        if user.is_superuser and not request.user.is_superuser:
            return Response({'detail': 'Superuserni oʻzgartirishga ruxsat yoʻq.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        user = get_object_or_404(get_user_model(), pk=pk)
        if user.is_superuser and not request.user.is_superuser:
            return Response({'detail': 'Superuserni oʻzgartirishga ruxsat yoʻq.'}, status=status.HTTP_403_FORBIDDEN)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

