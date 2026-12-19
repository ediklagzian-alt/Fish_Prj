"""Автоматические тесты погодных сервисов без реальных запросов в интернет."""

import os
import unittest
from unittest.mock import Mock, patch

from services.location import location_from_coordinates, validate_coordinates
from services.openweather import (
    OpenWeatherClient,
    OpenWeatherConfigurationError,
    OpenWeatherRequestError,
)


class LocationTests(unittest.TestCase):
    def test_valid_coordinates(self):
        self.assertEqual(validate_coordinates("53.20", "50.15"), (53.2, 50.15))

    def test_rejects_out_of_range_coordinates(self):
        with self.assertRaises(ValueError):
            validate_coordinates(91, 50)
        with self.assertRaises(ValueError):
            validate_coordinates(53, 181)

    def test_rejects_nan_and_infinity(self):
        with self.assertRaises(ValueError):
            validate_coordinates(float("nan"), 50)
        with self.assertRaises(ValueError):
            validate_coordinates(53, float("inf"))

    def test_location_factory(self):
        location = location_from_coordinates(53.2, 50.15)
        self.assertEqual(location.latitude, 53.2)
        self.assertEqual(location.longitude, 50.15)


class OpenWeatherTests(unittest.TestCase):
    def test_missing_api_key(self):
        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": ""}):
            with self.assertRaises(OpenWeatherConfigurationError):
                OpenWeatherClient(api_key="")

    def test_normalizes_current_weather(self):
        sample = {
            "name": "Samara",
            "coord": {"lat": 53.2, "lon": 50.15},
            "dt": 1730000000,
            "timezone": 14400,
            "main": {
                "temp": 12.5,
                "feels_like": 11.0,
                "pressure": 1013,
                "humidity": 65,
            },
            "wind": {"speed": 3.2, "deg": 180},
            "clouds": {"all": 40},
            "weather": [{"id": 800, "main": "Clear", "description": "ясно"}],
            "sys": {"country": "RU"},
        }
        normalized = OpenWeatherClient.normalize_current_weather(sample)
        self.assertEqual(normalized["temperature"], 12.5)
        self.assertEqual(normalized["pressure"], 1013)
        self.assertEqual(normalized["wind_speed"], 3.2)
        self.assertEqual(normalized["humidity"], 65)
        self.assertEqual(normalized["location"]["name"], "Samara")

    def test_current_weather_sends_metric_coordinates(self):
        session = Mock()
        response = Mock()
        response.json.return_value = {
            "name": "Samara",
            "coord": {"lat": 53.2, "lon": 50.15},
            "main": {"temp": 10, "pressure": 1010, "humidity": 50},
            "wind": {"speed": 2},
            "weather": [{}],
        }
        session.get.return_value = response

        client = OpenWeatherClient(api_key="test-key", session=session)
        result = client.get_current_weather(53.2, 50.15)

        self.assertEqual(result["temperature"], 10)
        kwargs = session.get.call_args.kwargs
        self.assertEqual(kwargs["params"]["lat"], 53.2)
        self.assertEqual(kwargs["params"]["lon"], 50.15)
        self.assertEqual(kwargs["params"]["units"], "metric")

    def test_forecast_normalization(self):
        item = {
            "dt": 1730000000,
            "main": {"temp": 8, "pressure": 1012, "humidity": 70},
            "wind": {"speed": 4},
            "clouds": {"all": 90},
            "pop": 0.4,
            "weather": [{"description": "небольшой дождь"}],
        }
        normalized = OpenWeatherClient.normalize_forecast_item(item)
        self.assertEqual(normalized["temperature"], 8)
        self.assertEqual(normalized["pressure"], 1012)
        self.assertEqual(normalized["probability_of_precipitation"], 0.4)

    def test_api_error_translation(self):
        session = Mock()
        response = Mock()
        response.status_code = 401
        response.raise_for_status.side_effect = __import__("requests").HTTPError(response=response)
        session.get.return_value = response
        client = OpenWeatherClient(api_key="test-key", session=session)
        with self.assertRaisesRegex(OpenWeatherRequestError, "API-ключ"):
            client.get_current_weather(53.2, 50.15)


if __name__ == "__main__":
    unittest.main()
