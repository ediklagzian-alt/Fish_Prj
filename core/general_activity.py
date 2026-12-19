"""Расчёт общей благоприятности условий для рыбалки."""

from __future__ import annotations

from datetime import datetime, timezone

from core.factors.moon import evaluate_moon
from core.factors.season import evaluate_general_season
from core.factors.time_of_day import evaluate_time_of_day
from core.factors.weather import evaluate_weather

GENERAL_WEIGHTS = {
    "weather": 30,
    "season": 20,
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
        return "Благоприятные условия"
    if score >= 65:
        return "Условия скорее благоприятные"
    if score >= 45:
        return "Умеренные условия"
    return "Неблагоприятные условия"


def calculate_general_activity(current_weather: dict, forecast: dict | None = None, moon_phase=None) -> dict:
    """Считает общую оценку без привязки к конкретному виду рыбы.

    Итог — нормированное средневзвешенное значение доступных автоматических
    факторов исходной исследовательской модели. Место ловли и снасти не входят:
    сервис не может достоверно определить их автоматически.
    """
    reference_date = _reference_date(current_weather)
    weather = evaluate_weather(current_weather, forecast)
    season = evaluate_general_season(reference_date.date())
    time_result = evaluate_time_of_day(current_weather)
    moon = evaluate_moon(moon_phase)

    items = [
        {"key": "weather", "name": "Погода и давление", "weight": GENERAL_WEIGHTS["weather"], **weather},
        {"key": "season", "name": "Сезон", "weight": GENERAL_WEIGHTS["season"], **season},
        {"key": "time", "name": "Время суток", "weight": GENERAL_WEIGHTS["time"], **time_result},
        {"key": "moon", "name": "Фаза Луны", "weight": GENERAL_WEIGHTS["moon"], **moon},
    ]
    denominator = sum(item["weight"] for item in items)
    score = round(sum(item["score"] * item["weight"] for item in items) / denominator)

    notes = [
        "Это ориентировочная оценка условий, а не гарантия улова.",
        "Общая оценка не учитывает конкретный вид рыбы, тип водоёма, глубину, течение и снасти.",
        "Сезонная шкала обобщённая для умеренной зоны и не заменяет региональные данные.",
        "Температура воздуха не считается температурой воды.",
    ]
    return {
        "score": max(0, min(100, score)),
        "label": _label(score),
        "factors": items,
        "notes": notes,
        "calculation_type": "general",
    }
