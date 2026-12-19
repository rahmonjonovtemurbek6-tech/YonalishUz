from django.contrib import admin
from django.utils import timezone
from .models import Profile, PasswordResetCode, calculate_level


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'xp', 'level', 'streak_days']
    search_fields = ['user__first_name', 'user__username', 'user__email', 'phone']

    def save_model(self, request, obj, form, change):
        old_xp = 0
        if change and obj.pk:
            old_xp = Profile.objects.filter(pk=obj.pk).values_list('xp', flat=True).first() or 0
        obj.level = calculate_level(obj.xp)
        super().save_model(request, obj, form, change)
        delta = obj.xp - old_xp
        if delta > 0:
            from learning.models import DailyActivity
            daily, _ = DailyActivity.objects.get_or_create(user=obj.user, date=timezone.localdate())
            daily.xp_earned += delta
            daily.save(update_fields=['xp_earned'])


@admin.register(PasswordResetCode)
class PasswordResetCodeAdmin(admin.ModelAdmin):
    list_display = ['user', 'code', 'is_used', 'expires_at']
    list_filter = ['is_used']
