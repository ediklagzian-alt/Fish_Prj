"""Консольная проверка погоды по городу или координатам.

Примеры запуска из корня проекта:
    python scripts/GetTheWeather.py --city Самара
    python scripts/GetTheWeather.py --city Самара --region Самарская
    python scripts/GetTheWeather.py --lat 53.20 --lon 50.15 --forecast
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app import app
from services.geocoding import resolve_city
from services.location import location_from_coordinates
from services.openweather import OpenWeatherClient, OpenWeatherError


def parse_args():
    parser = argparse.ArgumentParser(description="Получение погоды через OpenWeatherMap")
    parser.add_argument("--city", help="Название города")
    parser.add_argument("--region", help="Регион для уточнения совпадений в SQLite")
    parser.add_argument("--country-code", help="Двухбуквенный код страны, например FR или RU")
    parser.add_argument("--lat", type=float, help="Широта")
    parser.add_argument("--lon", type=float, help="Долгота")
    parser.add_argument("--forecast", action="store_true", help="Дополнительно получить прогноз на 5 дней")
    args = parser.parse_args()

    coordinates_provided = args.lat is not None or args.lon is not None
    if args.city and coordinates_provided:
        parser.error("Укажите либо --city, либо пару --lat и --lon.")
    if args.city is None and (args.lat is None or args.lon is None):
        parser.error("Укажите --city или одновременно --lat и --lon.")
    return args


def choose_location(args):
    if args.city:
        with app.app_context():
            results = resolve_city(
                args.city,
                region=args.region,
                country_code=args.country_code,
                limit=5,
            )

        if not results:
            raise ValueError(f"Не удалось найти город: {args.city}")
        if len(results) == 1:
            return results[0]

        print("Найдено несколько вариантов:")
        for index, result in enumerate(results, start=1):
            region = f", {result.region}" if result.region else ""
            country = f", {result.country}" if result.country else ""
            print(
                f"{index}. {result.name}{region}{country} "
                f"({result.latitude}, {result.longitude})"
            )
        while True:
            choice = input("Выберите номер города: ").strip()
            if choice.isdigit() and 1 <= int(choice) <= len(results):
                return results[int(choice) - 1]
            print("Некорректный номер. Попробуйте ещё раз.")

    return location_from_coordinates(args.lat, args.lon)


def main():
    args = parse_args()

    try:
        location = choose_location(args)
        client = OpenWeatherClient()
        current = client.get_current_weather(location.latitude, location.longitude)

        print(f"\nМестоположение: {location.name}")
        if location.region:
            print(f"Регион: {location.region}")
        if location.country:
            print(f"Страна: {location.country}")
        print(f"Координаты: {location.latitude}, {location.longitude}")
        print(f"Источник координат: {location.source}")
        print("\nТекущая погода:")
        print(f"Температура: {current['temperature']} °C")
        print(f"Ощущается как: {current['feels_like']} °C")
        print(f"Давление: {current['pressure']} гПа")
        print(f"Влажность: {current['humidity']} %")
        print(f"Ветер: {current['wind_speed']} м/с")
        print(f"Направление ветра: {current['wind_direction']}°")
        print(f"Облачность: {current['cloudiness']} %")
        print(f"Осадки за 1 час: {current['rain_1h'] or 0} мм")
        print(f"Описание: {current['weather_description']}")

        if args.forecast:
            forecast = client.get_forecast(location.latitude, location.longitude)
            print(f"\nПрогноз: {forecast['count']} временных точек")
            for item in forecast["items"][:8]:
                print(
                    f"{item['datetime_utc']}: {item['temperature']} °C, "
                    f"давление {item['pressure']} гПа, "
                    f"ветер {item['wind_speed']} м/с, "
                    f"осадки {item['probability_of_precipitation']}"
                )

    except (ValueError, OpenWeatherError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
