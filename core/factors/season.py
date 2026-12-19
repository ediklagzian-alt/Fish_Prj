"""Сезонные оценки. Все шкалы — стартовые эвристические настройки проекта."""

from __future__ import annotations

from datetime import date

# Общая сезонная оценка для условного водоёма умеренной зоны России.
# Это не региональный прогноз и не измерение температуры воды.
GENERAL_MONTHLY_SCORES = [38, 40, 48, 65, 82, 88, 88, 86, 80, 68, 50, 40]


def evaluate_general_season(day: date) -> dict:
    score = GENERAL_MONTHLY_SCORES[day.month - 1]
    return {
        "score": score,
        "description": "Обобщённая сезонная оценка для умеренной зоны; зависит от региона и конкретного водоёма.",
    }


def evaluate_species_season(day: date, parameters: dict | None) -> dict:
    parameters = parameters or {}
    scores = parameters.get("monthly_activity") or GENERAL_MONTHLY_SCORES
    if len(scores) != 12:
        scores = GENERAL_MONTHLY_SCORES
    score = max(0, min(100, int(scores[day.month - 1])))
    return {
        "score": score,
        "description": "Ориентировочная сезонная активность для выбранного вида; сроки меняются по регионам и температуре воды.",
    }
