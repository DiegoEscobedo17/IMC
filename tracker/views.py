import os
import hashlib
import urllib.parse
import requests
from django.http import HttpResponseRedirect, Http404, FileResponse, HttpResponse
from django.conf import settings
from datetime import date, timedelta
import calendar
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.db.models import Sum, F
from django.utils import timezone
from .models import Profile, DailyIntake, ExerciseLog, WorkoutPlan, PlanDayProgress
from .forms import (
    ProfileForm,
    DailyIntakeForm,
    IntakeCaloriesForm,
    ActiveCaloriesForm,
    ProfileSelectForm,
    ExerciseLogForm,
    HistoryFilterForm,
    WorkoutsFilterForm,
    PlanGeneratorForm,
)
from .services.exercises import fetch_exercises
from .services.plan import generate_plan


def get_current_profile(request) -> Profile | None:
    profile_id = request.session.get("selected_profile_id")
    if profile_id:
        try:
            return Profile.objects.get(pk=profile_id)
        except Profile.DoesNotExist:
            pass
    return Profile.objects.first()


def dashboard(request):
    # Handle profile selection POST first
    if request.method == "POST" and "select_profile" in request.POST:
        select_form = ProfileSelectForm(request.POST)
        if select_form.is_valid():
            request.session["selected_profile_id"] = select_form.cleaned_data["profile"].pk
            return redirect("tracker:dashboard")
    else:
        select_form = ProfileSelectForm()

    profile = get_current_profile(request)
    if not profile:
        return redirect("tracker:profile_new")

    # Rebind the selection form to highlight current selection
    select_form = ProfileSelectForm(initial={"profile": profile.pk})

    today = date.today()
    today_entry = DailyIntake.objects.filter(profile=profile, date=today).first()
    status = None
    diff = 0
    net_today = None

    if request.method == "POST" and "select_profile" not in request.POST:
        if "submit_intake" in request.POST:
            intake_form = IntakeCaloriesForm(request.POST)
            active_form = ActiveCaloriesForm(initial={"date": today, "active_calories": today_entry.active_calories if today_entry else 0})
            exercise_form = ExerciseLogForm()
            if intake_form.is_valid():
                d = intake_form.cleaned_data
                obj, created = DailyIntake.objects.get_or_create(
                    profile=profile,
                    date=d["date"],
                    defaults={"calories": d["calories"]},
                )
                if not created:
                    obj.calories = d["calories"]
                    obj.save()
                return redirect("tracker:dashboard")
        elif "submit_active" in request.POST:
            active_form = ActiveCaloriesForm(request.POST)
            intake_form = IntakeCaloriesForm(initial={"date": today, "calories": today_entry.calories if today_entry else 0})
            exercise_form = ExerciseLogForm()
            if active_form.is_valid():
                d = active_form.cleaned_data
                obj, created = DailyIntake.objects.get_or_create(
                    profile=profile,
                    date=d["date"],
                    defaults={"active_calories": d["active_calories"]},
                )
                if not created:
                    obj.active_calories = d["active_calories"]
                    obj.save()
                return redirect("tracker:dashboard")
        elif "submit_exercise" in request.POST:
            exercise_form = ExerciseLogForm(request.POST)
            intake_form = IntakeCaloriesForm(initial={"date": today, "calories": today_entry.calories if today_entry else 0})
            active_form = ActiveCaloriesForm(initial={"date": today, "active_calories": today_entry.active_calories if today_entry else 0})
            if exercise_form.is_valid():
                log = exercise_form.save(commit=False)
                log.profile = profile
                log.save()
                return redirect("tracker:dashboard")
        else:
            return redirect("tracker:dashboard")
    else:
        intake_form = IntakeCaloriesForm(initial={"date": today, "calories": today_entry.calories if today_entry else None})
        active_form = ActiveCaloriesForm(initial={"date": today, "active_calories": today_entry.active_calories if today_entry else None})
        exercise_form = ExerciseLogForm(initial={"date": today})

    # refresh info
    today_entry = DailyIntake.objects.filter(profile=profile, date=today).first()
    if today_entry:
        status, diff = today_entry.status_vs_tdee()
        net_today = today_entry.net_calories

    todays_exercises = ExerciseLog.objects.filter(profile=profile, date=today)

    context = {
        "profile": profile,
        "bmi": profile.bmi(),
        "bmi_category": profile.bmi_category(),
        "bmr": int(profile.bmr()),
        "tdee": int(profile.tdee()),
        "today_entry": today_entry,
        "status": status,
        "diff": diff,
        "net_today": net_today,
        "intake_form": intake_form,
        "active_form": active_form,
        "exercise_form": exercise_form,
        "todays_exercises": todays_exercises,
        "profile_select_form": select_form,
        "recent_intakes": DailyIntake.objects.filter(profile=profile)[:10],
    }
    return render(request, "dashboard.html", context)


def profile_new(request):
    if request.method == "POST":
        form = ProfileForm(request.POST)
        if form.is_valid():
            profile = form.save()
            request.session["selected_profile_id"] = profile.pk
            return redirect("tracker:dashboard")
    else:
        form = ProfileForm()
    return render(request, "profile_form.html", {"form": form, "title": "Crear perfil"})


def profile_edit(request, pk: int):
    profile = get_object_or_404(Profile, pk=pk)
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("tracker:dashboard")
    else:
        form = ProfileForm(instance=profile)
    return render(request, "profile_form.html", {"form": form, "title": "Editar perfil"})


def intake_add(request):
    profile = get_current_profile(request)
    if not profile:
        return redirect("tracker:profile_new")

    if request.method == "POST":
        form = DailyIntakeForm(request.POST)
        if form.is_valid():
            intake = form.save(commit=False)
            intake.profile = profile
            intake.save()
            return redirect("tracker:intake_list")
    else:
        form = DailyIntakeForm(initial={"date": date.today()})
    return render(request, "intake_form.html", {"form": form})


def _compute_preset_range(preset: str) -> tuple[date, date]:
    today = date.today()
    if preset == "today":
        return today, today
    if preset == "last7":
        return today - timedelta(days=6), today
    if preset == "this_week":
        start = today - timedelta(days=today.weekday())  # Monday
        end = start + timedelta(days=6)
        return start, end
    if preset == "this_month":
        start = today.replace(day=1)
        last_day = calendar.monthrange(today.year, today.month)[1]
        end = today.replace(day=last_day)
        return start, end
    if preset == "last_month":
        month = today.month - 1 or 12
        year = today.year - 1 if today.month == 1 else today.year
        start = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end = date(year, month, last_day)
        return start, end
    return today - timedelta(days=6), today


def intake_list(request):
    current = get_current_profile(request)
    initial = {
        "profile": current.pk if current else None,
        "preset": "last7",
    }

    form = HistoryFilterForm(request.GET or None, initial=initial)
    if form.is_valid():
        profile = form.cleaned_data["profile"]
        preset = form.cleaned_data["preset"]
        start = form.cleaned_data.get("start")
        end = form.cleaned_data.get("end")
        if preset != "custom":
            start, end = _compute_preset_range(preset)
        else:
            if not start or not end:
                # fallback if custom without dates
                start, end = _compute_preset_range("last7")
    else:
        profile = current or Profile.objects.first()
        start, end = _compute_preset_range("last7")
        form = HistoryFilterForm(initial={"profile": profile.pk if profile else None, "preset": "last7", "start": start, "end": end})

    if not profile:
        return redirect("tracker:profile_new")

    intakes = DailyIntake.objects.filter(profile=profile, date__gte=start, date__lte=end).order_by("-date")
    exercises = ExerciseLog.objects.filter(profile=profile, date__gte=start, date__lte=end).order_by("-date")

    totals = intakes.aggregate(total_cal=Sum("calories"), total_act=Sum("active_calories"))
    total_cal = totals.get("total_cal") or 0
    total_act = totals.get("total_act") or 0
    total_net = sum((i.net_calories for i in intakes))

    tdee = int(profile.tdee())
    total_diff = sum((i.net_calories - tdee for i in intakes))
    predicted_kg = round(-(total_diff) / 7700.0, 3)
    if abs(predicted_kg) < 0.005:
        predicted_text = "Mantendrías tu peso"
    else:
        amount_abs = abs(predicted_kg)
        if amount_abs >= 1:
            amount_str = f"{amount_abs:.2f} kg"
        else:
            grams = int(round(amount_abs * 1000))
            amount_str = f"{grams} g"
        predicted_text = f"Bajarías {amount_str}" if predicted_kg > 0 else f"Subirías {amount_str}"

    total_ex_kcal = exercises.aggregate(total=Sum("calories_burned")).get("total") or 0

    intake_rows = [{"intake": i, "diff": i.net_calories - tdee} for i in intakes]

    context = {
        "filter_form": form,
        "profile": profile,
        "start": start,
        "end": end,
        "tdee": tdee,
        "intakes": intakes,
        "intake_rows": intake_rows,
        "exercises": exercises,
        "total_cal": total_cal,
        "total_act": total_act,
        "total_net": total_net,
        "total_diff": total_diff,
        "predicted_text": predicted_text,
        "total_ex_kcal": total_ex_kcal,
    }
    return render(request, "intake_list.html", context)


def exercise_edit(request, pk: int):
    profile = get_current_profile(request)
    log = get_object_or_404(ExerciseLog, pk=pk, profile=profile)
    if request.method == "POST":
        form = ExerciseLogForm(request.POST, instance=log)
        if form.is_valid():
            form.save()
            return redirect("tracker:dashboard")
    else:
        form = ExerciseLogForm(instance=log)
    return render(request, "exercise_form.html", {"form": form, "title": "Editar ejercicio"})


def exercise_delete(request, pk: int):
    profile = get_current_profile(request)
    log = get_object_or_404(ExerciseLog, pk=pk, profile=profile)
    if request.method == "POST":
        log.delete()
        return redirect("tracker:dashboard")
    return render(request, "exercise_confirm_delete.html", {"log": log})


def workouts(request):
    form = WorkoutsFilterForm(request.GET or None)
    exercises = []
    if form.is_valid():
        exercises = fetch_exercises(
            goal=form.cleaned_data.get("goal") or None,
            body_part=(form.cleaned_data.get("body_part") or None),
            target=(form.cleaned_data.get("target") or None),
            equipment=(form.cleaned_data.get("equipment") or None),
            search=(form.cleaned_data.get("search") or None),
            limit=form.cleaned_data.get("limit") or 20,
        )
    else:
        exercises = fetch_exercises(limit=20)
    return render(request, "workouts.html", {"form": form, "exercises": exercises})


def workout_plan(request):
    profile = get_current_profile(request)
    form = PlanGeneratorForm(request.GET or None)
    plan = []
    if form.is_valid():
        plan = generate_plan(
            goal=form.cleaned_data["goal"],
            level=form.cleaned_data["level"],
            days=form.cleaned_data["days"],
            equipment=form.cleaned_data.get("equipment") or None,
        )
        if request.GET.get("save") == "1" and profile:
            # Deactivate previous active plans
            WorkoutPlan.objects.filter(profile=profile, is_active=True).update(is_active=False)
            wp = WorkoutPlan.objects.create(
                profile=profile,
                goal=form.cleaned_data["goal"],
                level=form.cleaned_data["level"],
                days=form.cleaned_data["days"],
                equipment=form.cleaned_data.get("equipment") or "",
                plan_data=plan,
                is_active=True,
            )
            # Create progress records
            PlanDayProgress.objects.bulk_create([
                PlanDayProgress(plan=wp, day_number=i) for i in range(1, int(form.cleaned_data["days"]) + 1)
            ])
            return redirect("tracker:plan_detail", pk=wp.pk)
    else:
        form = PlanGeneratorForm(initial={"goal": "perder_peso", "level": "beginner", "days": 30})

    # Active plan summary for current profile
    active_plan = None
    completed = 0
    total_days = 0
    if profile:
        active_plan = WorkoutPlan.objects.filter(profile=profile, is_active=True).first()
        if active_plan:
            total_days = active_plan.days
            completed = active_plan.progress.filter(completed=True).count()

    return render(request, "workout_plan.html", {
        "form": form,
        "plan": plan,
        "profile": profile,
        "active_plan": active_plan,
        "completed": completed,
        "total_days": total_days,
    })


def plan_detail(request, pk: int):
    profile = get_current_profile(request)
    plan = get_object_or_404(WorkoutPlan, pk=pk, profile=profile)
    # Pair days with progress
    progress_map = {p.day_number: p for p in plan.progress.all()}
    days = []
    for d in plan.plan_data:
        dn = d.get("day")
        prog = progress_map.get(dn)
        days.append({
            "day": dn,
            "items": d.get("items", []),
            "note": d.get("note", ""),
            "completed": prog.completed if prog else False,
            "progress_id": prog.id if prog else None,
        })
    return render(request, "plan_detail.html", {"plan": plan, "days": days})


def plan_toggle_day(request, pk: int, day: int):
    profile = get_current_profile(request)
    plan = get_object_or_404(WorkoutPlan, pk=pk, profile=profile)
    prog, _ = PlanDayProgress.objects.get_or_create(plan=plan, day_number=day)
    prog.completed = not prog.completed
    prog.completed_at = timezone.now() if prog.completed else None
    prog.save(update_fields=["completed", "completed_at"])
    return redirect("tracker:plan_detail", pk=pk)


def proxy_gif(request):
    url = request.GET.get("url")
    if not url:
        raise Http404("Missing url")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise Http404("Invalid scheme")

    ext = os.path.splitext(parsed.path)[1].lower() or ".gif"
    if ext not in (".gif", ".png", ".jpg", ".jpeg", ".webp"):
        ext = ".gif"

    name = hashlib.sha256(url.encode("utf-8")).hexdigest() + ext
    media_dir = settings.MEDIA_ROOT / "exercise_gifs"
    media_dir.mkdir(parents=True, exist_ok=True)
    local_path = media_dir / name

    # If cached, serve
    if local_path.exists():
        content_type = {
            ".gif": "image/gif",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
        }.get(ext, "image/gif")
        return FileResponse(open(local_path, "rb"), content_type=content_type)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
        "Referer": "https://example.com/",
    }

    content = None
    content_type = None

    # Try direct
    try:
        r = requests.get(url, timeout=25, headers=headers)
        if r.status_code == 200 and r.content:
            content = r.content
            content_type = r.headers.get("Content-Type", None)
    except Exception:
        content = None

    # Fallback via images.weserv.nl (public image proxy)
    if content is None:
        try:
            proxied = "https://images.weserv.nl/?url=" + urllib.parse.quote(url, safe="") + "&n=-1"  # n=-1: keep animation
            r2 = requests.get(proxied, timeout=25, headers=headers)
            if r2.status_code == 200 and r2.content:
                content = r2.content
                content_type = r2.headers.get("Content-Type", None)
        except Exception:
            content = None

    if content:
        # Best-effort cache
        try:
            with open(local_path, "wb") as f:
                f.write(content)
        except Exception:
            pass
        return HttpResponse(content, content_type=content_type or "image/gif")

    raise Http404("Unable to fetch gif")
