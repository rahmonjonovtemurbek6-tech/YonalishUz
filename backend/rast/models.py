from django.db import models


class User(models.Model):
    name = models.CharField(max_length=100)
    age = models.IntegerField()
    create_at = models.DateTimeField(auto_now_add=True)
    rasm = models.ImageField(upload_to='rasm/', blank=True, null=True)
    

    def __str__(self):
        return self.name
