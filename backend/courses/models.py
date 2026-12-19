from django.conf import settings
from django.db import models


class Soha(models.Model):
    FIELD_CHOICES = [
        ('dev', 'Dasturlash'),
        ('lang', 'Tillar'),
        ('design', 'Dizayn'),
        ('biz', 'Biznes'),
        ('science', 'Fan va texnologiyalar'),
        ('other', 'Boshqa sohalar'),
    ]

    nomi = models.CharField(max_length=200)
    rasmi = models.ImageField(upload_to='sohalar/', blank=True, null=True)
    tavsifi = models.TextField(blank=True)
    field_code = models.CharField(
        max_length=50,
        choices=FIELD_CHOICES,
        blank=True,
        default='',
    )
    emoji = models.CharField(max_length=16, blank=True, default='📚')
    tartib = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['tartib', 'id']

    def __str__(self):
        return self.nomi


class Kurs(models.Model):
    LEVEL_CHOICES = [
        ('beginner', 'Boshlangʻich'),
        ('intermediate', 'Oʻrta'),
        ('advanced', 'Yuqori'),
    ]

    soha = models.ForeignKey(
        Soha,
        on_delete=models.CASCADE,
        related_name='kurslar',
    )
    nomi = models.CharField(max_length=200)
    rasmi = models.ImageField(upload_to='kurslar/', blank=True, null=True)
    tavsifi = models.TextField(blank=True)
    davomiyligi = models.CharField(max_length=100, blank=True)
    daraja = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='beginner')
    oqituvchi = models.CharField(max_length=150, blank=True, default='YonalishUZ Ustozlari')
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.nomi


class Bolim(models.Model):
    kurs = models.ForeignKey(Kurs, on_delete=models.CASCADE, related_name='bolimlar')
    nomi = models.CharField(max_length=200)
    tartib = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['tartib', 'id']
        verbose_name = "Kurs boʻlimi"
        verbose_name_plural = "Kurs boʻlimlari"

    def __str__(self):
        return f'{self.kurs.nomi} — {self.nomi}'


class Dars(models.Model):
    kurs = models.ForeignKey(
        Kurs,
        on_delete=models.CASCADE,
        related_name='darslar',
    )
    bolim = models.ForeignKey(Bolim, null=True, blank=True, on_delete=models.SET_NULL, related_name='darslar')
    nomi = models.CharField(max_length=200)
    video = models.URLField(blank=True)
    video_fayl = models.FileField(upload_to='darslar/videos/', blank=True, null=True)
    matn = models.TextField(blank=True)
    pdf_material = models.FileField(upload_to='darslar/pdfs/', blank=True, null=True)
    qoshimcha_fayl = models.FileField(upload_to='darslar/files/', blank=True, null=True)
    tartib = models.PositiveIntegerField(default=1)
    davomiyligi_min = models.PositiveIntegerField(default=15)
    xp_reward = models.PositiveIntegerField(default=25)

    class Meta:
        ordering = ['tartib', 'id']

    def __str__(self):
        return f'{self.kurs.nomi} — {self.nomi}'


class Enrollment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments')
    kurs = models.ForeignKey(Kurs, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'kurs')
        ordering = ['-enrolled_at']

    def __str__(self):
        return f'{self.user.username} -> {self.kurs.nomi}'


class FavoriteCourse(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorite_courses')
    kurs = models.ForeignKey(Kurs, on_delete=models.CASCADE, related_name='favorites')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'kurs')
        ordering = ['-created_at']


class LessonProgress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_progress')
    dars = models.ForeignKey(Dars, on_delete=models.CASCADE, related_name='progress_records')
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    video_watched = models.BooleanField(default=False)
    last_opened_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'dars')
        ordering = ['-last_opened_at']
