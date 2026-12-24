from django.urls import path
from .views import PasswordResetPageView, UserDashboardView, UserView

urlpatterns = [
    path('user/', UserDashboardView.as_view(), name='user'),
    path('password-reset/', PasswordResetPageView.as_view(), name='password-reset-page'),
    path('api/users/', UserView.as_view(), name='api-users'),
    path('api/users/<int:pk>/', UserView.as_view(), name='api-user-detail'),
]