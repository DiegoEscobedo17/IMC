from django import forms
from .models import Profile, DailyIntake, ExerciseLog


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            "name",
            "age_years",
            "sex",
            "height_cm",
            "weight_kg",
            "activity_level",
        ]
        labels = {
            "name": "Nombre",
            "age_years": "Edad (años)",
            "sex": "Sexo",
            "height_cm": "Altura (cm)",
            "weight_kg": "Peso (kg)",
            "activity_level": "Actividad",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "age_years": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "sex": forms.Select(attrs={"class": "form-select"}),
            "height_cm": forms.NumberInput(attrs={"class": "form-control", "step": "0.1", "min": 0}),
            "weight_kg": forms.NumberInput(attrs={"class": "form-control", "step": "0.1", "min": 0}),
            "activity_level": forms.Select(attrs={"class": "form-select"}),
        }


class DailyIntakeForm(forms.ModelForm):
    class Meta:
        model = DailyIntake
        fields = [
            "date",
            "calories",
            "active_calories",
        ]
        labels = {
            "date": "Fecha",
            "calories": "Calorías consumidas",
            "active_calories": "Calorías activas (quemadas)",
        }
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "calories": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "active_calories": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }


class IntakeCaloriesForm(forms.ModelForm):
    class Meta:
        model = DailyIntake
        fields = [
            "date",
            "calories",
        ]
        labels = {
            "date": "Fecha",
            "calories": "Calorías consumidas",
        }
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "calories": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }


class ActiveCaloriesForm(forms.ModelForm):
    class Meta:
        model = DailyIntake
        fields = [
            "date",
            "active_calories",
        ]
        labels = {
            "date": "Fecha",
            "active_calories": "Calorías activas (quemadas)",
        }
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "active_calories": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }


class ProfileSelectForm(forms.Form):
    profile = forms.ModelChoiceField(
        label="Perfil",
        queryset=Profile.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
        required=True,
    )


class ExerciseLogForm(forms.ModelForm):
    class Meta:
        model = ExerciseLog
        fields = ["date", "kind", "minutes", "description"]
        labels = {
            "date": "Fecha",
            "kind": "Ejercicio",
            "minutes": "Minutos",
            "description": "Descripción (opcional)",
        }
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "kind": forms.Select(attrs={"class": "form-select"}),
            "minutes": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "description": forms.TextInput(attrs={"class": "form-control"}),
        }


class HistoryFilterForm(forms.Form):
    PRESET_CHOICES = [
        ("today", "Hoy"),
        ("last7", "Últimos 7 días"),
        ("this_week", "Esta semana"),
        ("this_month", "Este mes"),
        ("last_month", "Mes pasado"),
        ("custom", "Personalizado"),
    ]

    profile = forms.ModelChoiceField(
        label="Perfil",
        queryset=Profile.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
        required=True,
    )
    preset = forms.ChoiceField(
        label="Rango",
        choices=PRESET_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
        required=True,
    )
    start = forms.DateField(
        label="Desde",
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    end = forms.DateField(
        label="Hasta",
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )


class WorkoutsFilterForm(forms.Form):
    GOAL_CHOICES = [
        ("", "Todos"),
        ("perder_peso", "Para perder peso"),
        ("abdominales", "Para abdominales"),
        ("piernas", "Piernas"),
        ("brazos", "Brazos"),
        ("espalda", "Espalda"),
        ("pecho", "Pecho"),
    ]

    goal = forms.ChoiceField(label="Objetivo", choices=GOAL_CHOICES, required=False, widget=forms.Select(attrs={"class": "form-select"}))
    body_part = forms.CharField(label="Parte del cuerpo", required=False, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "cardio, chest, back…"}))
    target = forms.CharField(label="Músculo objetivo", required=False, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "abs, quads…"}))
    equipment = forms.CharField(label="Equipo", required=False, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "body weight, dumbbell…"}))
    search = forms.CharField(label="Buscar", required=False, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "sentadillas, planchas…"}))
    limit = forms.IntegerField(label="Límite", required=False, min_value=1, max_value=60, initial=20, widget=forms.NumberInput(attrs={"class": "form-control"}))


class PlanGeneratorForm(forms.Form):
    GOAL_CHOICES = [
        ("perder_peso", "Perder peso"),
        ("abdominales", "Abdominales"),
        ("piernas", "Piernas"),
        ("brazos", "Brazos"),
        ("espalda", "Espalda"),
        ("pecho", "Pecho"),
    ]
    LEVEL_CHOICES = [
        ("beginner", "Principiante"),
        ("intermediate", "Intermedio"),
        ("advanced", "Avanzado"),
    ]

    goal = forms.ChoiceField(label="Objetivo", choices=GOAL_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    level = forms.ChoiceField(label="Nivel", choices=LEVEL_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    days = forms.IntegerField(label="Días", min_value=7, max_value=60, initial=30, widget=forms.NumberInput(attrs={"class": "form-control"}))
    equipment = forms.CharField(label="Equipo (opcional)", required=False, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "body weight, dumbbell…"}))
