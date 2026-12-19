from django.urls import path
from . import views

urlpatterns = [
    path('fields/', views.SohaListView.as_view()),
    path('courses/', views.KursListView.as_view()),
    path('courses/<int:pk>/', views.KursDetailView.as_view()),
    path('courses/<int:pk>/enroll/', views.EnrollCourseView.as_view()),
    path('courses/<int:pk>/favorite/', views.ToggleFavoriteCourseView.as_view()),
    path('lessons/', views.DarsListView.as_view()),
    path('lessons/<int:pk>/', views.DarsDetailView.as_view()),
    path('lessons/<int:pk>/complete/', views.CompleteLessonView.as_view()),
    path('lessons/<int:pk>/video-watched/', views.MarkLessonVideoWatchedView.as_view()),
    path('lessons/<int:pk>/study-time/', views.LogStudyTimeView.as_view()),
]
