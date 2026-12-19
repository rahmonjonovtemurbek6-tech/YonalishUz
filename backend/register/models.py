import datetime
from django.db import models
from django.contrib.auth.models import User


XP_PER_LEVEL = 150


def calculate_level(xp: int) -> int:
    return 1 + max(0, int(xp)) // XP_PER_LEVEL


def level_title(level: int) -> str:
    if level <= 2:
        return 'Yangi boshlovchi'
    if level <= 5:
        return 'Izlanuvchi'
    if level <= 9:
        return 'Bilimdon'
    if level <= 14:
        return 'Tajribali'
    return 'Ustoz darajasi'


def next_level_xp(level: int) -> int:
    return level * XP_PER_LEVEL


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(blank=True, default='')

    xp = models.PositiveIntegerField(default=0)
    level = models.PositiveIntegerField(default=1)
    streak_days = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_study_date = models.DateField(null=True, blank=True)

    daily_goal_minutes = models.PositiveIntegerField(default=30)
    reminder_enabled = models.BooleanField(default=True)
    reminder_time = models.TimeField(default=datetime.time(19, 0))
    dark_mode = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username} ({self.phone or "no-phone"})'


def ensure_profile(user: User) -> Profile:
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


class PasswordResetCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reset_codes')
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.email} - {self.code}'


class TelegramAccount(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='telegram_account')
    chat_id = models.BigIntegerField(unique=True)
    username = models.CharField(max_length=64, blank=True)
    linked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Telegram account for {self.user_id}'


class TelegramLinkToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='telegram_link_tokens')
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Telegram link token for {self.user_id}'


class TelegramLoginCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='telegram_login_codes')
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Telegram login code for {self.user_id}'


class TelegramRegistration(models.Model):
    chat_id = models.BigIntegerField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=150, blank=True)
    code_hash = models.CharField(max_length=64, blank=True)
    stage = models.CharField(max_length=10, default='phone')
    attempts = models.PositiveSmallIntegerField(default=0)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Telegram registration for chat {self.chat_id}'
