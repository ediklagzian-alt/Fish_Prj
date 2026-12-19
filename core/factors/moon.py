"""Лунный фактор. Влияние Луны имеет небольшой вес и трактуется осторожно."""

from __future__ import annotations


def evaluate_moon(moon_phase) -> dict:
    if moon_phase is None:
        return {
            "score": 50,
            "illumination": None,
            "description": "Данные лунной фазы на эту дату отсутствуют; использована нейтральная оценка.",
        }
    illumination = moon_phase.area
    return {
        # Влияние фазы на клёв не имеет надёжной универсальной шкалы.
        # Поэтому для прозрачности фактор отображается, но в расчёт входит нейтрально.
        "score": 50,
        "illumination": round(float(illumination) * 100, 1) if illumination is not None else None,
        "phase_value": moon_phase.phase,
        "category": moon_phase.category,
        "description": "Лунная фаза показана справочно; оценка её влияния нейтральная из-за неопределённости эффекта.",
    }
