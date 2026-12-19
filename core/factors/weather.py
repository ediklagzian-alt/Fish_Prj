"""Эвристическая оценка погодных условий для рыбалки.

Важное ограничение: OpenWeatherMap сообщает температуру воздуха, а не воды.
Поэтому температура воздуха используется только как слабый погодный фактор и
не подменяет температуру водоёма в биологических профилях рыб.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _clamp(value: float, minimum: float = 0, maximum: float = 100) -> float:
    return max(minimum, min(maximum, value))


def _pressure_score(current: dict[str, Any], forecast: dict[str, Any] | None) -> tuple[float, str]:
    pressure_now = current.get("pressure")
    forecast_items = (forecast or {}).get("items") or []
    if pressure_now is None or not forecast_items:
        return 60.0, "Недостаточно данных для оценки изменения давления."

    current_time = current.get("observed_at_utc")
    target = None
    if current_time:
        try:
            now = datetime.fromisoformat(current_time.replace("Z", "+00:00"))
            candidates = []
            for item in forecast_items:
                stamp = item.get("datetime_utc")
                if not stamp:
                    continue
                dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                hours = (dt - now).total_seconds() / 3600
                if 6 <= hours <= 18 and item.get("pressure") is not None:
                    candidates.append((abs(hours - 12), item))
            if candidates:
                target = min(candidates, key=lambda pair: pair[0])[1]
        except (TypeError, ValueError):
            target = None

    if target is None:
        for item in forecast_items:
            if item.get("pressure") is not None:
                target = item
                break

    if target is None:
        return 60.0, "Прогноз не содержит данных для сравнения давления."

    delta = abs(float(target["pressure"]) - float(pressure_now))
    if delta <= 1:
        score, description = 90, "Давление по прогнозу меняется незначительно."
    elif delta <= 2.5:
        score, description = 78, "Ожидается небольшое изменение давления."
    elif delta <= 4.5:
        score, description = 62, "Ожидается заметное изменение давления."
    elif delta <= 7:
        score, description = 45, "Ожидается существенное изменение давления."
    else:
        score, description = 30, "Ожидается резкое изменение давления."
    return float(score), f"{description} Изменение примерно на {delta:.1f} гПа за ближайшие часы."


def _wind_score(speed: float | None) -> tuple[float, str]:
    if speed is None:
        return 60.0, "Скорость ветра неизвестна."
    speed = float(speed)
    if 1.0 <= speed <= 4.0:
        return 90.0, "Умеренный ветер."
    if speed < 1.0:
        return 75.0, "Слабый ветер или штиль."
    if speed <= 6.0:
        return 72.0, "Умеренно сильный ветер."
    if speed <= 8.0:
        return 52.0, "Сильный ветер может осложнять ловлю."
    return 30.0, "Очень сильный ветер может осложнять ловлю."


def _precipitation_score(current: dict[str, Any], forecast: dict[str, Any] | None) -> tuple[float, str]:
    rain = float(current.get("rain_1h") or current.get("rain_3h") or 0)
    forecast_items = (forecast or {}).get("items") or []
    pop_values = [
        float(item["probability_of_precipitation"])
        for item in forecast_items[:4]
        if item.get("probability_of_precipitation") is not None
    ]
    pop = max(pop_values, default=0.0)
    if rain >= 5 or pop >= 0.85:
        return 30.0, "Сильные осадки или высокая вероятность осадков."
    if rain >= 2 or pop >= 0.65:
        return 48.0, "Вероятны заметные осадки."
    if rain >= 0.5 or pop >= 0.4:
        return 68.0, "Возможны небольшие осадки."
    if rain > 0 or pop >= 0.2:
        return 82.0, "Небольшая вероятность осадков."
    return 95.0, "Существенные осадки не ожидаются."


def _cloudiness_score(cloudiness: float | None) -> tuple[float, str]:
    if cloudiness is None:
        return 60.0, "Облачность неизвестна."
    value = float(cloudiness)
    if 20 <= value <= 75:
        return 82.0, "Переменная облачность."
    if value < 20:
        return 70.0, "Малооблачно или ясно."
    return 68.0, "Преимущественно облачно."


def _air_temperature_score(temperature: float | None) -> tuple[float, str]:
    if temperature is None:
        return 60.0, "Температура воздуха неизвестна."
    value = float(temperature)
    if 12 <= value <= 24:
        return 82.0, "Умеренная температура воздуха."
    if 5 <= value < 12 or 24 < value <= 29:
        return 68.0, "Температура воздуха прохладная или тёплая."
    if 0 <= value < 5 or 29 < value <= 34:
        return 52.0, "Температура воздуха может быть некомфортной."
    return 38.0, "Экстремальная температура воздуха."


def evaluate_weather(current: dict[str, Any], forecast: dict[str, Any] | None = None) -> dict[str, Any]:
    """Возвращает общий погодный балл 0–100 и расшифровку подфакторов."""
    pressure, pressure_note = _pressure_score(current, forecast)
    wind, wind_note = _wind_score(current.get("wind_speed"))
    precipitation, precipitation_note = _precipitation_score(current, forecast)
    cloudiness, cloudiness_note = _cloudiness_score(current.get("cloudiness"))
    air_temperature, temperature_note = _air_temperature_score(current.get("temperature"))

    components = [
        ("Изменение давления", pressure, 30, pressure_note),
        ("Ветер", wind, 25, wind_note),
        ("Осадки", precipitation, 20, precipitation_note),
        ("Облачность", cloudiness, 15, cloudiness_note),
        ("Температура воздуха", air_temperature, 10, temperature_note),
    ]
    score = round(sum(value * weight for _, value, weight, _ in components) / 100)
    return {
        "score": int(_clamp(score)),
        "components": [
            {"name": name, "score": round(value), "weight": weight, "description": note}
            for name, value, weight, note in components
        ],
        "description": "Оценка погодных условий по текущей погоде и ближайшему прогнозу.",
        "limitations": [
            "Температура в API — температура воздуха, а не воды.",
            "Оценка давления учитывает ожидаемое изменение, а не считает высокое или низкое давление само по себе хорошим или плохим.",
        ],
    }
