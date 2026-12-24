from django.contrib import admin
from django.urls import path, include, re_path
from courses.views import MediaFileView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('register.urls')),
    path('api/', include('courses.urls')),
    path('api/', include('learning.urls')),
    path('api/career/', include('career_test.urls')),
    re_path(r'^media/(?P<path>.*)$', MediaFileView.as_view()),
    path('', include('rast.urls')),
]
