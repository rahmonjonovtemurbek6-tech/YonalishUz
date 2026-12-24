from django.contrib import admin
from .models import (
    Achievement,
    Certificate,
    DailyActivity,
    ExerciseQuestion,
    ExerciseSet,
    Murojaat,
    Notification,
    StudyScheduleItem,
    TestAttempt,
    TestAttemptAnswer,
    UserAchievement,
)

admin.site.register(ExerciseSet)
admin.site.register(ExerciseQuestion)
admin.site.register(TestAttempt)
admin.site.register(TestAttemptAnswer)
admin.site.register(DailyActivity)
admin.site.register(Achievement)
admin.site.register(UserAchievement)
admin.site.register(Notification)
admin.site.register(StudyScheduleItem)
admin.site.register(Certificate)
admin.site.register(Murojaat)
