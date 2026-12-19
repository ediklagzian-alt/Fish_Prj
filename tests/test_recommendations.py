import unittest
from types import SimpleNamespace

from core.recommendations import get_recommendations
from core.factors.weather import evaluate_weather
from core.factors.time_of_day import get_day_period


class RecommendationTests(unittest.TestCase):
    def test_profile_recommendations_are_returned(self):
        profile = SimpleNamespace(parameters={
            "preferred_baits": ["червь", "опарыш"],
            "best_times": ["рассвет"],
            "methods": ["фидер"],
            "seasonal_notes": ["Примечание"],
        })
        result = get_recommendations(profile, month=5)
        self.assertEqual(result["preferred_baits"], ["червь", "опарыш"])
        self.assertEqual(result["best_times"], ["рассвет"])
        self.assertEqual(result["methods"], ["фидер"])

    def test_weather_score_is_bounded(self):
        current = {
            "temperature": 18,
            "pressure": 1012,
            "wind_speed": 3,
            "cloudiness": 40,
            "rain_1h": 0,
        }
        result = evaluate_weather(current, None)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        self.assertEqual(len(result["components"]), 5)

    def test_day_period_uses_sunrise_and_sunset(self):
        weather = {
            "observed_at_utc": "2026-06-15T01:15:00+00:00",
            "sunrise_utc": "2026-06-15T01:00:00+00:00",
            "sunset_utc": "2026-06-15T19:00:00+00:00",
        }
        self.assertEqual(get_day_period(weather), "рассвет")


if __name__ == "__main__":
    unittest.main()
