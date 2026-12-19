from django.urls import path
from . import views

urlpatterns = [
    # Mashqlar va testlar
    path('exercises/', views.ExerciseSetListView.as_view()),
    path('exercises/history/', views.ExerciseHistoryView.as_view()),
    path('exercises/mistakes/', views.ExerciseMistakesView.as_view()),
    path('exercises/<int:pk>/', views.ExerciseSetDetailView.as_view()),
    path('exercises/<int:pk>/submit/', views.ExerciseSubmitView.as_view()),
    path('lessons/<int:pk>/notes/', views.LessonNoteView.as_view()),
    path('lessons/<int:pk>/discussion/', views.LessonDiscussionView.as_view()),
    path('courses/<int:pk>/reviews/', views.CourseReviewsView.as_view()),

    # Faollik, yutuqlar, reyting
    path('activity/', views.ActivityDashboardView.as_view()),
    path('activity/log/', views.ActivityLogTimeView.as_view()),
    path('achievements/', views.AchievementsListView.as_view()),
    path('leaderboard/', views.LeaderboardView.as_view()),

    # Bildirishnomalar, jadval, sertifikatlar
    path('notifications/', views.NotificationListView.as_view()),
    path('notifications/push/config/', views.PushConfigView.as_view()),
    path('notifications/push/subscriptions/', views.PushSubscriptionView.as_view()),
    path('notifications/read-all/', views.NotificationMarkAllReadView.as_view()),
    path('notifications/<int:pk>/read/', views.NotificationMarkReadView.as_view()),
    path('schedule/', views.StudyScheduleListCreateView.as_view()),
    path('schedule/<int:pk>/', views.StudyScheduleDetailView.as_view()),
    path('certificates/', views.CertificateListView.as_view()),
    path('certificates/<str:code>/', views.CertificateDetailView.as_view()),

    # Murojaatlar
    path('contact/', views.ContactView.as_view()),

    # Admin Panel API
    path('admin/sections/', views.AdminBolimListCreateView.as_view()),
    path('admin/sections/<int:pk>/', views.AdminBolimDetailView.as_view()),
    path('admin/contacts/', views.AdminMurojaatListView.as_view()),
    path('admin/contacts/<int:pk>/', views.AdminMurojaatDetailView.as_view()),
    path('admin/notifications/', views.AdminNotificationView.as_view()),
    path('admin/certificates/', views.AdminCertificateListView.as_view()),
    path('admin/certificates/<int:pk>/', views.AdminCertificateDetailView.as_view()),
    path('admin/stats/', views.AdminStatsView.as_view()),
    path('admin/fields/', views.AdminSohaListCreateView.as_view()),
    path('admin/fields/<int:pk>/', views.AdminSohaDetailView.as_view()),
    path('admin/courses/', views.AdminKursListCreateView.as_view()),
    path('admin/courses/<int:pk>/', views.AdminKursDetailView.as_view()),
    path('admin/lessons/', views.AdminDarsListCreateView.as_view()),
    path('admin/lessons/<int:pk>/', views.AdminDarsDetailView.as_view()),
    path('admin/exercises/', views.AdminExerciseListCreateView.as_view()),
    path('admin/exercises/<int:pk>/', views.AdminExerciseDetailView.as_view()),
    path('admin/questions/', views.AdminQuestionListCreateView.as_view()),
    path('admin/questions/<int:pk>/', views.AdminQuestionDetailView.as_view()),
    path('admin/achievements/', views.AdminAchievementListCreateView.as_view()),
    path('admin/achievements/<int:pk>/', views.AdminAchievementDetailView.as_view()),
    path('admin/users/', views.AdminUsersListView.as_view()),
    path('admin/users/<int:pk>/', views.AdminUserDetailView.as_view()),
]
