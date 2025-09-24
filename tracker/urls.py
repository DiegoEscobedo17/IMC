from django.urls import path
from . import views

app_name = "tracker"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("perfil/nuevo/", views.profile_new, name="profile_new"),
    path("perfil/<int:pk>/editar/", views.profile_edit, name="profile_edit"),
    path("ingesta/nueva/", views.intake_add, name="intake_add"),
    path("ingestas/", views.intake_list, name="intake_list"),
    path("ejercicio/<int:pk>/editar/", views.exercise_edit, name="exercise_edit"),
    path("ejercicio/<int:pk>/eliminar/", views.exercise_delete, name="exercise_delete"),
    path("rutinas/", views.workout_plan, name="workout_plan"),
    path("rutinas/<int:pk>/", views.plan_detail, name="plan_detail"),
    path("rutinas/<int:pk>/toggle/<int:day>/", views.plan_toggle_day, name="plan_toggle_day"),
    path("proxy-gif/", views.proxy_gif, name="proxy_gif"),
]
