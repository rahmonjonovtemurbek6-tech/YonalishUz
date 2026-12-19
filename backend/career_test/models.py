from django.db import models
from django.conf import settings


class Question(models.Model):
    question = models.CharField(max_length=500)
    tartib = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.question

    class Meta:
        ordering = ['tartib']


class Option(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options'
    )
    emoji = models.CharField(max_length=10, blank=True)
    text = models.CharField(max_length=300)
    field_code = models.CharField(max_length=50)

    def __str__(self):
        return self.text


class TestResult(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    best_field = models.CharField(max_length=100)
    scores = models.JSONField(default=dict)
    answers = models.JSONField(default=list)
    course = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.best_field