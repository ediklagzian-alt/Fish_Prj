"""Расчёт индивидуальной активности выбранного вида рыбы."""

from __future__ import annotations

from datetime import datetime, timezone

from core.factors.moon import evaluate_moon
from core.factors.season import evaluate_species_season
from core.factors.spawning import evaluate_spawning
from core.factors.time_of_day import evaluate_time_of_day
from core.factors.weather import evaluate_weather

DEFAULT_SPECIES_WEIGHTS = {
    "weather": 30,
    "season": 20,
    "spawning": 15,
    "time": 15,
    "moon": 5,
}


def _reference_date(current_weather: dict) -> datetime:
    stamp = current_weather.get("observed_at_utc")
    if stamp:
        try:
            return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            pass
    return datetime.now(timezone.utc)


def _label(score: int) -> str:
    if score >= 80:
        return "Высокая ориентировочная активность"
    if score >= 65:
        return "Хорошие условия"
    if score >= 45:
        return "Средняя активность"
    return "Низкая ориентировочная активность"


def calculate_species_activity(current_weather: dict, forecast: dict | None, moon_phase, profile) -> dict:
    """Рассчитывает оценку вида по общему погодному фактору и профилю вида."""
    parameters = profile.parameters or {}
    configured_weights = profile.factor_weights or {}
    weights = {**DEFAULT_SPECIES_WEIGHTS, **configured_weights}

    reference_date = _reference_date(current_weather)
    weather = evaluate_weather(current_weather, forecast)
    season = evaluate_species_season(reference_date.date(), parameters)
    spawning = evaluate_spawning(reference_date.month, parameters)
    time_result = evaluate_time_of_day(current_weather, parameters)
    moon = evaluate_moon(moon_phase)

    values = {
        "weather": ("Погода и давление", weather),
        "season": ("Сезонные особенности", season),
        "spawning": ("Нерестовый период", spawning),
        "time": ("Время суток", time_result),
        "moon": ("Фаза Луны", moon),
    }

    factors = []
    weighted_sum = 0.0
    total_weight = 0.0
    for key, (name, result) in values.items():
        weight = max(0, float(weights.get(key, 0)))
        factors.append({"key": key, "name": name, "weight": weight, **result})
        weighted_sum += float(result["score"]) * weight
        total_weight += weight

    score = round(weighted_sum / total_weight) if total_weight else 50
    return {
        "score": max(0, min(100, score)),
        "label": _label(score),
        "factors": factors,
        "notes": [
            "Оценка эвристическая и не обучена на большой выборке фактических уловов.",
            "Календарные сезонные и нерестовые ориентиры зависят от региона и температуры воды.",
            "Температура воздуха не подменяет температуру воды; при отсутствии водных измерений температурный профиль водоёма не применяется.",
        ],
        "calculation_type": "species",
    }
