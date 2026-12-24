from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    MeView,
    ChangePasswordView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    TelegramLinkView,
    TelegramBotInfoView,
    TelegramLoginCodeRequestView,
    TelegramLoginCodeConfirmView,
    TelegramWebhookView,
)

urlpatterns = [
    path('register/', RegisterView.as_view()),
    path('login/', LoginView.as_view()),
    path('logout/', LogoutView.as_view()),
    path('me/', MeView.as_view()),
    path('change-password/', ChangePasswordView.as_view()),
    path('password-reset/request/', PasswordResetRequestView.as_view()),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),
    path('telegram/link/', TelegramLinkView.as_view()),
    path('telegram/bot/', TelegramBotInfoView.as_view()),
    path('telegram/login/code/request/', TelegramLoginCodeRequestView.as_view()),
    path('telegram/login/code/confirm/', TelegramLoginCodeConfirmView.as_view()),
    path('telegram/webhook/', TelegramWebhookView.as_view()),
]
