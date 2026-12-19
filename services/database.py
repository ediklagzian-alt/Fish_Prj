"""Вспомогательные операции чтения лунной фазы и сохранения истории."""

from __future__ import annotations

from datetime import date

from extensions import db
from models import ActivityHistory, MoonPhase


def get_moon_phase(day: date) -> MoonPhase | None:
    return MoonPhase.query.filter_by(date=day).first()


def save_activity_history(
    *,
    calculation_type: str,
    location,
    score: int,
    weather: dict,
    species_id: int | None = None,
) -> ActivityHistory:
    record = ActivityHistory(
        city_id=location.city_id,
        species_id=species_id,
        calculation_type=calculation_type,
        location_name=location.name,
        latitude=location.latitude,
        longitude=location.longitude,
        air_temperature=weather.get("temperature"),
        pressure=weather.get("pressure"),
        wind_speed=weather.get("wind_speed"),
        activity_score=score,
        weather_snapshot={
            "observed_at_utc": weather.get("observed_at_utc"),
            "humidity": weather.get("humidity"),
            "cloudiness": weather.get("cloudiness"),
            "weather_description": weather.get("weather_description"),
        },
    )
    db.session.add(record)
    db.session.commit()
    return record


def get_history(limit: int = 50) -> list[dict]:
    """Возвращает историю вместе с названиями города и вида рыбы."""
    from models import City, FishSpecies

    rows = (
        db.session.query(ActivityHistory, City.name, FishSpecies.name)
        .outerjoin(City, ActivityHistory.city_id == City.id)
        .outerjoin(FishSpecies, ActivityHistory.species_id == FishSpecies.id)
        .order_by(ActivityHistory.created_at.desc())
        .limit(limit)
        .all()
    )
    result = []
    for record, city_name, fish_name in rows:
        result.append({
            "record": record,
            "city_name": city_name or record.location_name or "По координатам",
            "fish_name": fish_name,
            "kind_label": "Общая активность" if record.calculation_type == "general" else (fish_name or "Вид рыбы"),
        })
    return result
