"""Оценка времени суток относительно местных восхода и заката."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


def _parse_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def get_day_period(weather: dict[str, Any], now_utc: datetime | None = None) -> str:
    now_utc = now_utc or _parse_utc(weather.get("observed_at_utc")) or datetime.now(timezone.utc)
    sunrise = _parse_utc(weather.get("sunrise_utc"))
    sunset = _parse_utc(weather.get("sunset_utc"))
    if sunrise is None or sunset is None:
        offset = int(weather.get("timezone_offset_seconds") or 0)
        local_hour = (now_utc + timedelta(seconds=offset)).hour
        if 5 <= local_hour < 9:
            return "рассвет"
        if 9 <= local_hour < 17:
            return "день"
        if 17 <= local_hour < 21:
            return "вечер"
        return "ночь"

    minutes_after_sunrise = (now_utc - sunrise).total_seconds() / 60
    minutes_before_sunset = (sunset - now_utc).total_seconds() / 60
    if -60 <= minutes_after_sunrise <= 120:
        return "рассвет"
    if -120 <= minutes_before_sunset <= 60:
        return "вечер"
    if minutes_after_sunrise > 120 and minutes_before_sunset > 120:
        return "день"
    return "ночь"


def evaluate_time_of_day(weather: dict[str, Any], parameters: dict | None = None) -> dict:
    parameters = parameters or {}
    period = get_day_period(weather)
    preferences = parameters.get("time_scores") or {
        "рассвет": 85,
        "день": 65,
        "вечер": 85,
        "ночь": 65,
    }
    score = int(preferences.get(period, 65))
    return {
        "score": max(0, min(100, score)),
        "period": period,
        "description": f"Сейчас период: {period}.",
    }
