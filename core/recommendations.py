"""Формирование справочных рекомендаций по выбранному виду рыбы."""

from __future__ import annotations


def get_recommendations(profile, month: int | None = None) -> dict:
    parameters = profile.parameters or {}
    notes = list(parameters.get("seasonal_notes") or [])
    if month is not None:
        seasonal = parameters.get("monthly_notes") or {}
        note = seasonal.get(str(month))
        if note:
            notes.insert(0, note)

    return {
        "preferred_baits": parameters.get("preferred_baits") or [],
        "best_times": parameters.get("best_times") or [],
        "methods": parameters.get("methods") or [],
        "seasonal_notes": notes,
        "spawning_note": parameters.get("spawning_note") or "Сроки нереста зависят от региона и температуры воды.",
        "general_note": parameters.get("recommendation_note") or "Рекомендации ориентировочные; учитывайте местные правила рыболовства и особенности водоёма.",
    }
