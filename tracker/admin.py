from django.contrib import admin
from .models import Profile, DailyIntake


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "age_years", "sex", "height_cm", "weight_kg", "activity_level")


@admin.register(DailyIntake)
class DailyIntakeAdmin(admin.ModelAdmin):
    list_display = ("profile", "date", "calories")
    list_filter = ("date",)
    search_fields = ("profile__name",)
