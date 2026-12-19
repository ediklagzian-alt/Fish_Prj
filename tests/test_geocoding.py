"""Тесты формата результатов OpenWeather Geocoding API."""

import unittest
from unittest.mock import Mock

from services.geocoding import geocode_city
from services.openweather import OpenWeatherClient


class GeocodingTests(unittest.TestCase):
    def test_geocoding_api_response_is_normalized(self):
        client = Mock(spec=OpenWeatherClient)
        client.request_json.return_value = [
            {
                "name": "Paris",
                "local_names": {"ru": "Париж"},
                "lat": 48.8566,
                "lon": 2.3522,
                "country": "FR",
                "state": "Ile-de-France",
            }
        ]

        results = geocode_city("Paris", client=client)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "Париж")
        self.assertEqual(results[0].country, "FR")
        self.assertEqual(results[0].source, "openweather_geocoding")
        self.assertAlmostEqual(results[0].latitude, 48.8566)

    def test_invalid_city_query(self):
        with self.assertRaises(ValueError):
            geocode_city(" ", client=Mock(spec=OpenWeatherClient))

    def test_invalid_country_code(self):
        with self.assertRaises(ValueError):
            geocode_city("Paris", country_code="FRA", client=Mock(spec=OpenWeatherClient))


if __name__ == "__main__":
    unittest.main()
