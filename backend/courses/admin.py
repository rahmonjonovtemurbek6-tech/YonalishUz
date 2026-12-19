from django.contrib import admin
from .models import Soha, Kurs, Bolim, Dars, Enrollment, FavoriteCourse, LessonProgress


@admin.register(Soha)
class SohaAdmin(admin.ModelAdmin):
    list_display = ['nomi', 'field_code', 'emoji', 'tartib']
    list_filter = ['field_code']


@admin.register(Kurs)
class KursAdmin(admin.ModelAdmin):
    list_display = ['nomi', 'soha', 'daraja', 'davomiyligi', 'is_published']
    list_filter = ['soha', 'daraja', 'is_published']
    search_fields = ['nomi', 'tavsifi']


@admin.register(Bolim)
class BolimAdmin(admin.ModelAdmin):
    list_display = ['nomi', 'kurs', 'tartib']
    list_filter = ['kurs']


@admin.register(Dars)
class DarsAdmin(admin.ModelAdmin):
    list_display = ['nomi', 'kurs', 'tartib', 'davomiyligi_min', 'xp_reward']
    list_filter = ['kurs']


admin.site.register(Enrollment)
admin.site.register(FavoriteCourse)
admin.site.register(LessonProgress)
