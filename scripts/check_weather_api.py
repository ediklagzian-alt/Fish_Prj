"""Ручная проверка OpenWeatherMap с реальным API-ключом из .env.

Запуск из корня проекта:
    python scripts/check_weather_api.py
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from services.openweather import OpenWeatherClient, OpenWeatherError


def main():
    # Координаты Самары — контрольная точка для проверки.
    latitude, longitude = 53.20, 50.15

    try:
        client = OpenWeatherClient()
        current = client.get_current_weather(latitude, longitude)
        forecast = client.get_forecast(latitude, longitude)
    except OpenWeatherError as exc:
        print(f"Не удалось проверить OpenWeatherMap: {exc}")
        raise SystemExit(1)

    print("OpenWeatherMap подключён успешно.")
    print(f"Место: {current['location']['name'] or 'не определено'}")
    print(f"Температура: {current['temperature']} °C")
    print(f"Давление: {current['pressure']} гПа")
    print(f"Влажность: {current['humidity']} %")
    print(f"Ветер: {current['wind_speed']} м/с")
    print(f"Облачность: {current['cloudiness']} %")
    print(f"Записей прогноза: {forecast['count']}")
    if forecast["items"]:
        first = forecast["items"][0]
        print(
            "Ближайший прогноз: "
            f"{first['datetime_utc']}, {first['temperature']} °C, "
            f"давление {first['pressure']} гПа"
        )


if __name__ == "__main__":
    main()
