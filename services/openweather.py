"""Клиент OpenWeatherMap: текущая погода и прогноз на 5 дней / 3 часа."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from services.location import validate_coordinates

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
GEOCODING_DIRECT_URL = "https://api.openweathermap.org/geo/1.0/direct"


class OpenWeatherError(RuntimeError):
    """Базовая ошибка взаимодействия с OpenWeatherMap."""


class OpenWeatherConfigurationError(OpenWeatherError):
    """Не заданы настройки или API-ключ."""


class OpenWeatherRequestError(OpenWeatherError):
    """API вернул ошибку или запрос не удалось выполнить."""


class OpenWeatherClient:
    def __init__(
        self,
        api_key: str | None = None,
        timeout: int = 15,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("OPENWEATHER_API_KEY")
        if not self.api_key:
            raise OpenWeatherConfigurationError(
                "Не найден OPENWEATHER_API_KEY. Добавьте ключ в .env."
            )
        if timeout <= 0:
            raise ValueError("Тайм-аут должен быть положительным числом.")
        self.timeout = timeout
        self.session = session or requests.Session()

    def request_json(self, url: str, params: dict[str, Any]) -> dict[str, Any] | list:
        """Выполняет GET-запрос, добавляет appid и проверяет ответ API."""
        request_params = dict(params)
        request_params["appid"] = self.api_key

        try:
            response = self.session.get(
                url,
                params=request_params,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise OpenWeatherRequestError(
                "OpenWeatherMap не ответил вовремя. Попробуйте ещё раз."
            ) from exc
        except requests.ConnectionError as exc:
            raise OpenWeatherRequestError(
                "Не удалось подключиться к OpenWeatherMap. Проверьте интернет."
            ) from exc
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            message = "OpenWeatherMap вернул ошибку."
            if status == 401:
                message = "OpenWeatherMap отклонил API-ключ. Проверьте OPENWEATHER_API_KEY."
            elif status == 404:
                message = "OpenWeatherMap не нашёл данные для указанного местоположения."
            elif status == 429:
                message = "Превышен лимит запросов OpenWeatherMap. Попробуйте позже."
            elif status is not None and status >= 500:
                message = "Сервис OpenWeatherMap временно недоступен."
            raise OpenWeatherRequestError(message) from exc
        except requests.RequestException as exc:
            raise OpenWeatherRequestError(
                f"Ошибка запроса к OpenWeatherMap: {exc}"
            ) from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise OpenWeatherRequestError(
                "OpenWeatherMap вернул ответ, который не удалось прочитать как JSON."
            ) from exc

        if isinstance(payload, dict) and payload.get("cod") not in (None, 200, "200"):
            api_message = payload.get("message", "неизвестная ошибка")
            raise OpenWeatherRequestError(
                f"Ошибка OpenWeatherMap: {api_message}"
            )

        return payload

    @staticmethod
    def _timestamp(value: Any) -> str | None:
        if value is None:
            return None
        try:
            return datetime.fromtimestamp(int(value), tz=timezone.utc).isoformat()
        except (TypeError, ValueError, OSError):
            return None

    @classmethod
    def normalize_current_weather(cls, data: dict[str, Any]) -> dict[str, Any]:
        """Преобразует ответ /weather в стабильный формат для проекта."""
        main = data.get("main") or {}
        wind = data.get("wind") or {}
        clouds = data.get("clouds") or {}
        rain = data.get("rain") or {}
        snow = data.get("snow") or {}
        sys_data = data.get("sys") or {}
        weather_items = data.get("weather") or [{}]
        description = weather_items[0] if weather_items else {}

        return {
            "location": {
                "name": data.get("name"),
                "country": sys_data.get("country"),
                "latitude": (data.get("coord") or {}).get("lat"),
                "longitude": (data.get("coord") or {}).get("lon"),
            },
            "observed_at_utc": cls._timestamp(data.get("dt")),
            "timezone_offset_seconds": data.get("timezone"),
            "temperature": main.get("temp"),
            "feels_like": main.get("feels_like"),
            "temp_min": main.get("temp_min"),
            "temp_max": main.get("temp_max"),
            "pressure": main.get("pressure"),
            "humidity": main.get("humidity"),
            "wind_speed": wind.get("speed"),
            "wind_direction": wind.get("deg"),
            "wind_gust": wind.get("gust"),
            "cloudiness": clouds.get("all"),
            "rain_1h": rain.get("1h"),
            "rain_3h": rain.get("3h"),
            "snow_1h": snow.get("1h"),
            "weather_id": description.get("id"),
            "weather_main": description.get("main"),
            "weather_description": description.get("description"),
            "sunrise_utc": cls._timestamp(sys_data.get("sunrise")),
            "sunset_utc": cls._timestamp(sys_data.get("sunset")),
            "units": "metric",
            "pressure_unit": "hPa",
            "wind_speed_unit": "m/s",
        }

    @classmethod
    def normalize_forecast_item(cls, item: dict[str, Any]) -> dict[str, Any]:
        main = item.get("main") or {}
        wind = item.get("wind") or {}
        clouds = item.get("clouds") or {}
        rain = item.get("rain") or {}
        snow = item.get("snow") or {}
        weather_items = item.get("weather") or [{}]
        description = weather_items[0] if weather_items else {}

        return {
            "datetime_utc": cls._timestamp(item.get("dt")),
            "temperature": main.get("temp"),
            "feels_like": main.get("feels_like"),
            "temp_min": main.get("temp_min"),
            "temp_max": main.get("temp_max"),
            "pressure": main.get("pressure"),
            "humidity": main.get("humidity"),
            "wind_speed": wind.get("speed"),
            "wind_direction": wind.get("deg"),
            "wind_gust": wind.get("gust"),
            "cloudiness": clouds.get("all"),
            "rain_3h": rain.get("3h"),
            "snow_3h": snow.get("3h"),
            "probability_of_precipitation": item.get("pop"),
            "weather_id": description.get("id"),
            "weather_main": description.get("main"),
            "weather_description": description.get("description"),
        }

    def get_current_weather(self, latitude: float, longitude: float) -> dict[str, Any]:
        lat, lon = validate_coordinates(latitude, longitude)
        data = self.request_json(
            CURRENT_WEATHER_URL,
            {"lat": lat, "lon": lon, "units": "metric", "lang": "ru"},
        )
        if not isinstance(data, dict):
            raise OpenWeatherRequestError("Неожиданный формат текущей погоды.")
        return self.normalize_current_weather(data)

    def get_forecast(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Возвращает прогноз на 5 дней с шагом 3 часа (если доступен тарифом)."""
        lat, lon = validate_coordinates(latitude, longitude)
        data = self.request_json(
            FORECAST_URL,
            {"lat": lat, "lon": lon, "units": "metric", "lang": "ru"},
        )
        if not isinstance(data, dict):
            raise OpenWeatherRequestError("Неожиданный формат прогноза погоды.")

        city = data.get("city") or {}
        forecast_items = data.get("list") or []
        normalized = [self.normalize_forecast_item(item) for item in forecast_items]

        return {
            "location": {
                "name": city.get("name"),
                "country": city.get("country"),
                "latitude": (city.get("coord") or {}).get("lat", lat),
                "longitude": (city.get("coord") or {}).get("lon", lon),
            },
            "timezone_offset_seconds": city.get("timezone"),
            "items": normalized,
            "count": len(normalized),
        }

    def get_weather_bundle(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Получает текущую погоду и прогноз одним вызовом из кода приложения."""
        current = self.get_current_weather(latitude, longitude)
        forecast = self.get_forecast(latitude, longitude)
        return {"current": current, "forecast": forecast}


def get_weather(latitude: float, longitude: float) -> dict[str, Any]:
    """Удобная функция для получения текущей погоды без создания клиента."""
    return OpenWeatherClient().get_current_weather(latitude, longitude)


def get_forecast(latitude: float, longitude: float) -> dict[str, Any]:
    """Удобная функция для получения 5-дневного прогноза."""
    return OpenWeatherClient().get_forecast(latitude, longitude)
