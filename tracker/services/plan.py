from typing import Any, Dict, List, Optional
import random
from .exercises import fetch_exercises


def _sample(pool: List[Dict[str, Any]], k: int) -> List[Dict[str, Any]]:
    if not pool:
        return []
    if k >= len(pool):
        return list(pool)
    return random.sample(pool, k)


def _is_time_based(ex_name: str, body_part: Optional[str], target: Optional[str]) -> bool:
    name = (ex_name or "").lower()
    if any(key in name for key in ["plank", "jack", "mountain", "jump rope", "burpee"]):
        return True
    if (body_part or "").lower() == "cardio":
        return True
    return False


def _ensure_gif_url(ex: Dict[str, Any]) -> str:
    gif = ex.get("gifUrl") or ex.get("gif_url") or ""
    if gif:
        return gif
    ex_id = str(ex.get("id") or "").strip()
    if ex_id:
        # IDs in ExerciseDB are zero-padded strings like 0001
        return f"https://d205bpvrqc9yn1.cloudfront.net/{ex_id}.gif"
    return ""


def generate_plan(goal: str = "perder_peso", level: str = "beginner", days: int = 30, equipment: Optional[str] = None) -> List[Dict[str, Any]]:
    days = max(1, min(days, 60))

    # Pools from API
    cardio_pool = fetch_exercises(body_part="cardio", equipment=equipment, limit=50)
    abs_pool = fetch_exercises(target="abs", equipment=equipment, limit=50)
    legs_pool = fetch_exercises(body_part="upper legs", equipment=equipment, limit=50)
    chest_pool = fetch_exercises(body_part="chest", equipment=equipment, limit=40)
    back_pool = fetch_exercises(body_part="back", equipment=equipment, limit=40)
    arms_pool = fetch_exercises(body_part="upper arms", equipment=equipment, limit=40)
    shoulders_pool = fetch_exercises(body_part="shoulders", equipment=equipment, limit=30)

    # Fallback minimal names if API thin
    fallback = [
        {"name": "Sentadillas", "bodyPart": "upper legs", "target": "quads", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0001.gif"},
        {"name": "Zancadas", "bodyPart": "upper legs", "target": "glutes", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0013.gif"},
        {"name": "Plancha", "bodyPart": "waist", "target": "abs", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0027.gif"},
        {"name": "Abdominales", "bodyPart": "waist", "target": "abs", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0003.gif"},
        {"name": "Saltos tijera", "bodyPart": "cardio", "target": "cardio", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0483.gif"},
        {"name": "Flexiones", "bodyPart": "chest", "target": "pectorals", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0662.gif"},
    ]

    # Build goal-driven pools
    if goal == "abdominales":
        primary = abs_pool or fallback
        secondary = (cardio_pool + legs_pool) or fallback
    elif goal == "piernas":
        primary = legs_pool or fallback
        secondary = (cardio_pool + abs_pool) or fallback
    elif goal == "brazos":
        primary = arms_pool or fallback
        secondary = (chest_pool + back_pool + shoulders_pool) or fallback
    elif goal == "espalda":
        primary = back_pool or fallback
        secondary = (cardio_pool + abs_pool) or fallback
    elif goal == "pecho":
        primary = chest_pool or fallback
        secondary = (arms_pool + shoulders_pool + abs_pool) or fallback
    else:  # perder_peso / general
        primary = (cardio_pool + abs_pool) or fallback
        secondary = (legs_pool + chest_pool + back_pool + arms_pool + shoulders_pool) or fallback

    # Volume by level
    if level == "advanced":
        series = 5
        reps_min, reps_max = 15, 25
        sec_min, sec_max = 40, 60
        per_day = 6
    elif level == "intermediate":
        series = 4
        reps_min, reps_max = 12, 20
        sec_min, sec_max = 30, 45
        per_day = 5
    else:  # beginner
        series = 3
        reps_min, reps_max = 10, 15
        sec_min, sec_max = 20, 30
        per_day = 5

    plan: List[Dict[str, Any]] = []

    for d in range(1, days + 1):
        # Rotate: every 7th day is recovery (lighter volume)
        is_recovery = (d % 7 == 0)
        day_items: List[Dict[str, Any]] = []

        # Select exercises
        picks_primary = _sample(primary, min(2, per_day))
        remaining = per_day - len(picks_primary)
        picks_secondary = _sample(secondary, remaining)
        picks = picks_primary + picks_secondary
        if not picks:
            picks = fallback[:per_day]

        # Build items
        for ex in picks:
            name = ex.get("name") or ex.get("nameSpanish") or ex.get("name_en") or ex.get("name") or "Ejercicio"
            body_part = ex.get("bodyPart")
            target = ex.get("target")
            item: Dict[str, Any] = {"name": name, "series": max(1, series - 1) if is_recovery else series}
            # include/fallback gif url
            gif = _ensure_gif_url(ex)
            if gif:
                item["gifUrl"] = gif
            if _is_time_based(name, body_part, target):
                secs = random.randint(sec_min, sec_max)
                if is_recovery:
                    secs = max(15, int(secs * 0.7))
                item["seconds"] = secs
            else:
                reps = random.randint(reps_min, reps_max)
                if is_recovery:
                    reps = max(8, int(reps * 0.8))
                item["reps"] = reps
            day_items.append(item)

        plan.append({
            "day": d,
            "items": day_items,
            "note": "Día de recuperación activa" if is_recovery else "",
        })

    return plan
