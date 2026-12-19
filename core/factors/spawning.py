"""Приближённая оценка нерестового периода по календарным месяцам."""

from __future__ import annotations


def _months_between(month: int, start: int | None, end: int | None) -> bool:
    if start is None or end is None:
        return False
    if start <= end:
        return start <= month <= end
    return month >= start or month <= end


def evaluate_spawning(month: int, parameters: dict | None) -> dict:
    parameters = parameters or {}
    months = parameters.get("spawning_months") or []
    if month in months:
        score = int(parameters.get("spawning_activity_score", 40))
        status = "Вероятный нерестовый период"
        description = parameters.get("spawning_note") or "Сроки нереста приблизительные и зависят от региона и температуры воды."
    else:
        score = int(parameters.get("normal_spawning_score", 80))
        status = "Вне указанного нерестового периода"
        description = "Календарный ориентир; фактические сроки зависят от водоёма и температуры воды."
    return {"score": max(0, min(100, score)), "status": status, "description": description}
