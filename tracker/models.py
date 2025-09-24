from django.db import models

# Create your models here.


class Profile(models.Model):
    SEX_CHOICES = [
        ("M", "Masculino"),
        ("F", "Femenino"),
    ]
    ACTIVITY_CHOICES = [
        ("sedentary", "Sedentario (poco o ningún ejercicio)"),
        ("light", "Ligero (1-3 días/semana)"),
        ("moderate", "Moderado (3-5 días/semana)"),
        ("active", "Activo (6-7 días/semana)"),
        ("very_active", "Muy activo (entrenamientos intensos)"),
    ]

    name = models.CharField(max_length=100)
    age_years = models.PositiveIntegerField()
    sex = models.CharField(max_length=1, choices=SEX_CHOICES)
    height_cm = models.FloatField(help_text="Altura en centímetros")
    weight_kg = models.FloatField(help_text="Peso en kilogramos")
    activity_level = models.CharField(max_length=20, choices=ACTIVITY_CHOICES, default="sedentary")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.name}"

    # BMI: kg/m^2
    def bmi(self) -> float:
        height_m = self.height_cm / 100.0
        if height_m <= 0:
            return 0.0
        return round(self.weight_kg / (height_m ** 2), 2)

    def bmi_category(self) -> str:
        value = self.bmi()
        if value == 0:
            return "Desconocido"
        if value < 18.5:
            return "Bajo peso"
        if value < 25:
            return "Normal"
        if value < 30:
            return "Sobrepeso"
        return "Obesidad"

    # BMR (Mifflin-St Jeor)
    def bmr(self) -> float:
        if self.sex == "M":
            base = (10 * self.weight_kg) + (6.25 * self.height_cm) - (5 * self.age_years) + 5
        else:
            base = (10 * self.weight_kg) + (6.25 * self.height_cm) - (5 * self.age_years) - 161
        return round(base, 0)

    def activity_multiplier(self) -> float:
        multipliers = {
            "sedentary": 1.2,
            "light": 1.375,
            "moderate": 1.55,
            "active": 1.725,
            "very_active": 1.9,
        }
        return multipliers.get(self.activity_level, 1.2)

    def tdee(self) -> float:
        return round(self.bmr() * self.activity_multiplier(), 0)


class DailyIntake(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="intakes")
    date = models.DateField()
    calories = models.PositiveIntegerField(help_text="Calorías consumidas en el día")
    active_calories = models.PositiveIntegerField(default=0, help_text="Calorías quemadas por ejercicio")

    class Meta:
        unique_together = ("profile", "date")
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.profile.name} - {self.date}: {self.calories} kcal"

    @property
    def net_calories(self) -> int:
        return int(self.calories) - int(self.active_calories or 0)

    def status_vs_tdee(self) -> tuple[str, int]:
        target = int(self.profile.tdee())
        diff = self.net_calories - target
        if diff < -100:
            status = "Déficit"
        elif diff > 100:
            status = "Exceso"
        else:
            status = "En rango"
        return status, diff

    @property
    def status(self) -> str:
        return self.status_vs_tdee()[0]

    @property
    def diff_vs_tdee(self) -> int:
        return self.status_vs_tdee()[1]

    # 7700 kcal ≈ 1 kg
    @property
    def predicted_weight_change_kg(self) -> float:
        return round(-(self.diff_vs_tdee) / 7700.0, 3)

    @property
    def predicted_weight_change_text(self) -> str:
        change = self.predicted_weight_change_kg
        if abs(change) < 0.005:
            return "Mantendrías tu peso"
        amount_abs = abs(change)
        if amount_abs >= 1:
            amount_str = f"{amount_abs:.2f} kg"
        else:
            grams = int(round(amount_abs * 1000))
            amount_str = f"{grams} g"
        if change > 0:
            return f"Bajarías {amount_str}"
        else:
            return f"Subirías {amount_str}"


class ExerciseLog(models.Model):
    EXERCISE_CHOICES = [
        ("run", "Correr"),
        ("walk", "Caminata"),
        ("soccer", "Fútbol"),
        ("bike", "Bicicleta"),
        ("gym", "Gimnasio"),
        ("swim", "Natación"),
        ("other", "Otro"),
    ]

    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="exercises")
    date = models.DateField()
    kind = models.CharField(max_length=20, choices=EXERCISE_CHOICES)
    minutes = models.PositiveIntegerField()
    description = models.CharField(max_length=200, blank=True)
    calories_burned = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.minutes} min - {self.calories_burned} kcal"

    @staticmethod
    def mets_for_kind(kind: str) -> float:
        # Approx MET values; subject to refinement
        table = {
            "run": 9.8,      # running ~ 9.8 MET (moderate)
            "walk": 3.5,
            "soccer": 7.0,
            "bike": 7.5,
            "gym": 6.0,
            "swim": 8.0,
            "other": 5.0,
        }
        return table.get(kind, 5.0)

    def compute_calories(self) -> int:
        # kcal = MET * weight_kg * hours
        hours = self.minutes / 60.0
        kcal = self.mets_for_kind(self.kind) * float(self.profile.weight_kg) * hours
        return int(round(kcal))


class WorkoutPlan(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="plans")
    goal = models.CharField(max_length=50)
    level = models.CharField(max_length=20)
    days = models.PositiveIntegerField()
    equipment = models.CharField(max_length=100, blank=True)
    plan_data = models.JSONField()  # list of days with items
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Plan {self.goal} ({self.level}) - {self.profile.name}"


class PlanDayProgress(models.Model):
    plan = models.ForeignKey(WorkoutPlan, on_delete=models.CASCADE, related_name="progress")
    day_number = models.PositiveIntegerField()
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("plan", "day_number")
        ordering = ["day_number"]

    def __str__(self) -> str:
        return f"Plan {self.plan_id} - Día {self.day_number} - {'OK' if self.completed else 'Pendiente'}"