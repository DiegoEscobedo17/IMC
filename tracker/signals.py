from datetime import date as _date
from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from .models import ExerciseLog, DailyIntake


@receiver(pre_save, sender=ExerciseLog)
def compute_burned_kcal(sender, instance: ExerciseLog, **kwargs):
    # Calculate calories burned before saving
    instance.calories_burned = instance.compute_calories()


def _sync_active_calories(profile, day):
    total = ExerciseLog.objects.filter(profile=profile, date=day).aggregate_sum()


@receiver(post_save, sender=ExerciseLog)
@receiver(post_delete, sender=ExerciseLog)
def sync_daily_active_calories(sender, instance: ExerciseLog, **kwargs):
    day = instance.date
    profile = instance.profile
    total = ExerciseLog.objects.filter(profile=profile, date=day).values_list("calories_burned", flat=True)
    total_kcal = sum(total) if total else 0
    obj, created = DailyIntake.objects.get_or_create(profile=profile, date=day, defaults={"calories": 0, "active_calories": total_kcal})
    if not created:
        if obj.active_calories != total_kcal:
            obj.active_calories = total_kcal
            obj.save(update_fields=["active_calories"])
