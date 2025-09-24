import os
import random
import requests
from typing import Any, Dict, List, Optional

# Optional RapidAPI (not required)
RAPIDAPI_HOST = "exercisedb.p.rapidapi.com"
RAPIDAPI_BASE = f"https://{RAPIDAPI_HOST}"

# Free sources
EXERCISEDB_VERCEL = "https://exercisedbapi.vercel.app/api"
GITHUB_RAW_ALL = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises.json"

_CACHE_ALL: Optional[List[Dict[str, Any]]] = None


def _safe_get(url: str, timeout: int = 12, headers: Optional[Dict[str, str]] = None) -> Optional[List[Dict[str, Any]]]:
    try:
        resp = requests.get(url, timeout=timeout, headers=headers or {})
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                return data
    except Exception:
        return None
    return None


_NAME_MAP = {
    "jumping jacks": "Saltos tijera",
    "plank": "Plancha",
    "mountain climber": "Escalador",
    "push-up": "Flexiones",
    "push up": "Flexiones",
    "squat": "Sentadilla",
    "bodyweight squat": "Sentadilla (peso corporal)",
    "lunge": "Zancada",
    "burpee": "Burpee",
    "crunch": "Abdominales",
    "sit-up": "Abdominales completos",
    "bicycle crunch": "Abdominales bicicleta",
    "jump rope": "Saltar la cuerda",
    "row": "Remo",
    "pull-up": "Dominadas",
    "chin-up": "Dominadas supinas",
}

_BODYPART_MAP = {
    "cardio": "Cardio",
    "upper legs": "Piernas",
    "lower legs": "Pantorrillas",
    "upper arms": "Brazos",
    "lower arms": "Antebrazos",
    "chest": "Pecho",
    "back": "Espalda",
    "waist": "Zona media",
    "shoulders": "Hombros",
    "neck": "Cuello",
}

_TARGET_MAP = {
    "abs": "Abdominales",
    "quads": "Cuádriceps",
    "glutes": "Glúteos",
    "hamstrings": "Isquiotibiales",
    "calves": "Gemelos",
    "pectorals": "Pectorales",
    "lats": "Dorsales",
    "spine": "Espinales",
    "biceps": "Bíceps",
    "triceps": "Tríceps",
    "delts": "Deltoides",
    "forearms": "Antebrazos",
    "abductors": "Abductores",
    "adductors": "Aductores",
    "cardiovascular system": "Sistema cardiovascular",
}

_EQUIPMENT_MAP = {
    "body weight": "Peso corporal",
    "dumbbell": "Mancuernas",
    "barbell": "Barra",
    "kettlebell": "Kettlebell",
    "band": "Banda elástica",
    "medicine ball": "Balón medicinal",
    "cable": "Polea",
    "ez barbell": "Barra EZ",
    "rope": "Cuerda",
    "assisted": "Asistido",
}


def _translate_name(name: str) -> str:
    key = (name or "").strip().lower()
    for en, es in _NAME_MAP.items():
        if en in key:
            return es
    return name.title() if name else "Ejercicio"


def translate_exercise(item: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(item)
    out["name"] = _translate_name(item.get("name", ""))
    bp = (item.get("bodyPart") or "").lower()
    out["bodyPart"] = _BODYPART_MAP.get(bp, item.get("bodyPart", "").title())
    tg = (item.get("target") or "").lower()
    out["target"] = _TARGET_MAP.get(tg, item.get("target", "").title())
    eq = (item.get("equipment") or "").lower()
    out["equipment"] = _EQUIPMENT_MAP.get(eq, item.get("equipment", "").title())
    return out


def _rapid_headers() -> Optional[Dict[str, str]]:
    key = os.environ.get("EXERCISEDB_RAPIDAPI_KEY")
    if not key:
        return None
    return {
        "X-RapidAPI-Key": key,
        "X-RapidAPI-Host": RAPIDAPI_HOST,
    }


def _get_all_exercises() -> List[Dict[str, Any]]:
    global _CACHE_ALL
    if _CACHE_ALL is not None:
        return _CACHE_ALL

    # 1) GitHub dataset (free, includes gifUrl)
    data = _safe_get(GITHUB_RAW_ALL)

    # 2) Public mirror as fallback
    if not data:
        data = _safe_get(f"{EXERCISEDB_VERCEL}/exercises")

    # 3) Optional RapidAPI if key is present (not required)
    if not data and _rapid_headers():
        data = _safe_get(f"{RAPIDAPI_BASE}/exercises", headers=_rapid_headers())

    # 4) Minimal hardcoded fallback
    if not data:
        data = [
            {"id": "0483", "name": "Jumping jacks", "bodyPart": "cardio", "target": "cardiovascular system", "equipment": "body weight", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0483.gif"},
            {"id": "0027", "name": "Plank", "bodyPart": "waist", "target": "abs", "equipment": "body weight", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0027.gif"},
            {"id": "0001", "name": "Bodyweight squat", "bodyPart": "upper legs", "target": "quads", "equipment": "body weight", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0001.gif"},
            {"id": "0662", "name": "Push-up", "bodyPart": "chest", "target": "pectorals", "equipment": "body weight", "gifUrl": "https://d205bpvrqc9yn1.cloudfront.net/0662.gif"},
        ]

    # Normalize gifUrl to https and fallback from id
    normalized: List[Dict[str, Any]] = []
    for x in data or []:
        item = dict(x)
        gif = item.get("gifUrl") or item.get("gif_url") or ""
        if gif.startswith("http://"):
            gif = "https://" + gif[len("http://"):]
        if not gif:
            ex_id = str(item.get("id") or "").strip()
            if ex_id:
                gif = f"https://d205bpvrqc9yn1.cloudfront.net/{ex_id}.gif"
        if gif:
            item["gifUrl"] = gif
        normalized.append(item)

    _CACHE_ALL = normalized
    return _CACHE_ALL


def fetch_exercises(
    goal: Optional[str] = None,
    body_part: Optional[str] = None,
    target: Optional[str] = None,
    equipment: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    # Map goal to dataset filters
    goal_mapping = {
        "perder_peso": {"body_part": "cardio"},
        "abdominales": {"target": "abs"},
        "piernas": {"body_part": "upper legs"},
        "brazos": {"body_part": "upper arms"},
        "espalda": {"body_part": "back"},
        "pecho": {"body_part": "chest"},
    }
    if goal and goal in goal_mapping:
        preset = goal_mapping[goal]
        body_part = body_part or preset.get("body_part")
        target = target or preset.get("target")

    data = _get_all_exercises()

    # Filtering (dataset fields are en inglés)
    def _match(item: Dict[str, Any]) -> bool:
        if body_part and str(item.get("bodyPart", "")).lower() != body_part.lower():
            return False
        if target and str(item.get("target", "")).lower() != target.lower():
            return False
        if equipment and equipment.lower() not in str(item.get("equipment", "")).lower():
            return False
        if search:
            term = search.lower()
            if term not in str(item.get("name", "")).lower() and term not in str(item.get("target", "")).lower() and term not in _translate_name(item.get("name", "")).lower():
                return False
        return True

    filtered = [x for x in data if _match(x)]

    # Randomize a bit so the first results vary
    random.shuffle(filtered)

    # Translate to Spanish
    translated = [translate_exercise(x) for x in filtered]

    return translated[: max(1, min(limit, 60))]
