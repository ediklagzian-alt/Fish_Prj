"""Тесты расчёта активности без обращений к OpenWeatherMap и SQLite."""

import unittest
from datetime import date
from types import SimpleNamespace

from core.calculator import calculate_species_activity
from core.general_activity import calculate_general_activity


class CalculatorTests(unittest.TestCase):
    def setUp(self):
        self.current = {
            "observed_at_utc": "2026-06-15T08:00:00+00:00",
            "timezone_offset_seconds": 10800,
            "temperature": 22,
            "pressure": 1014,
            "humidity": 60,
            "wind_speed": 3,
            "wind_direction": 180,
            "cloudiness": 45,
            "rain_1h": 0,
            "sunrise_utc": "2026-06-15T01:00:00+00:00",
            "sunset_utc": "2026-06-15T19:00:00+00:00",
        }
        self.forecast = {
            "items": [
                {"datetime_utc": "2026-06-15T20:00:00+00:00", "pressure": 1014,
                 "probability_of_precipitation": 0.1, "temperature": 19}
            ]
        }
        self.profile = SimpleNamespace(
            factor_weights={"weather": 30, "season": 20, "spawning": 15, "time": 15, "moon": 5},
            parameters={
                "monthly_activity": [40, 40, 50, 60, 80, 90, 90, 85, 75, 60, 45, 40],
                "spawning_months": [5, 6],
                "spawning_activity_score": 40,
                "time_scores": {"рассвет": 90, "день": 65, "вечер": 85, "ночь": 50},
            },
        )

    def test_general_score_is_in_range(self):
        result = calculate_general_activity(self.current, self.forecast, None)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        self.assertEqual(result["calculation_type"], "general")
        self.assertEqual(len(result["factors"]), 4)

    def test_species_score_is_in_range(self):
        result = calculate_species_activity(self.current, self.forecast, None, self.profile)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        self.assertEqual(result["calculation_type"], "species")
        self.assertEqual(len(result["factors"]), 5)

    def test_species_result_contains_limitations(self):
        result = calculate_species_activity(self.current, self.forecast, None, self.profile)
        self.assertTrue(any("температуру воды" in note.lower() for note in result["notes"]))

    def test_missing_forecast_is_supported(self):
        result = calculate_general_activity(self.current, None, None)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)


if __name__ == "__main__":
    unittest.main()
