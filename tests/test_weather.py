import unittest

from app.weather import (
    format_forecast,
    format_weather,
    match_city_districts,
)


def sample_data():
    hourly_times = [f"2026-12-12T{hour:02d}:00" for hour in range(24)]
    return {
        "current": {
            "time": "2026-12-12T00:00",
            "temperature_2m": 12,
            "apparent_temperature": 10,
            "relative_humidity_2m": 65,
            "wind_speed_10m": 8,
            "precipitation": 0,
            "weather_code": 1,
        },
        "hourly": {
            "time": hourly_times,
            "temperature_2m": [12] * 24,
            "precipitation_probability": [10] * 24,
            "precipitation": [0] * 24,
            "weather_code": [1] * 24,
            "wind_speed_10m": [8] * 24,
        },
        "daily": {
            "time": [f"2026-12-{day:02d}" for day in range(12, 26)],
            "weather_code": [1] * 14,
            "temperature_2m_min": [5] * 14,
            "temperature_2m_max": [15] * 14,
            "precipitation_probability_max": [10] * 14,
            "precipitation_sum": [0] * 14,
            "sunrise": ["07:30"] * 14,
            "sunset": ["17:00"] * 14,
        },
    }


class WeatherFormatterTests(unittest.TestCase):
    def test_current_weather_contains_city_and_source(self):
        result = format_weather("Toshkent", sample_data())
        self.assertIn("Toshkent", result)
        self.assertIn("Open-Meteo", result)

    def test_seven_day_forecast_contains_hourly_and_daily_sections(self):
        result = format_forecast("Toshkent", sample_data(), 7)
        self.assertIn("Keyingi 24 soat", result)
        self.assertIn("Kunlik prognoz", result)
        self.assertIn("7 kunlik prognoz", result)

    def test_fourteen_day_forecast_has_uncertainty_note(self):
        result = format_forecast("Toshkent", sample_data(), 14)
        self.assertIn("14 kunlik prognoz", result)
        self.assertIn("noaniqligi", result)



class CityDistrictGeocodingTests(unittest.TestCase):
    def test_accepts_exact_district_name_inside_expected_region(self):
        matches = [{
            "name": "Davlatobod tumani",
            "admin1": "Namangan viloyati",
            "admin2": "Namangan",
        }]
        self.assertEqual(
            match_city_districts(matches, "Davlatobod tumani", "Namangan viloyati", "Namangan shahri"),
            matches,
        )

    def test_accepts_district_in_admin2_inside_expected_region(self):
        matches = [{
            "name": "Namangan",
            "admin1": "Namangan viloyati",
            "admin2": "Yangi Namangan tumani",
        }]
        self.assertEqual(
            match_city_districts(matches, "Yangi Namangan tumani", "Namangan viloyati", "Namangan shahri"),
            matches,
        )

    def test_rejects_same_district_name_in_another_region(self):
        matches = [{
            "name": "Davlatobod",
            "admin1": "Boshqa viloyat",
            "admin2": "Davlatobod",
        }]
        self.assertEqual(
            match_city_districts(matches, "Davlatobod tumani", "Namangan viloyati", "Namangan shahri"),
            [],
        )

    def test_rejects_same_region_district_under_wrong_parent_city(self):
        matches = [{
            "name": "Davlatobod tumani",
            "admin1": "Namangan viloyati",
            "admin2": "Boshqa shahar",
        }]
        self.assertEqual(
            match_city_districts(
                matches, "Davlatobod tumani", "Namangan viloyati", "Namangan shahri"
            ),
            [],
        )

    def test_rejects_parent_city_without_district_match(self):
        matches = [{
            "name": "Namangan",
            "admin1": "Namangan viloyati",
            "admin2": "Namangan tumani",
        }]
        self.assertEqual(
            match_city_districts(matches, "Davlatobod tumani", "Namangan viloyati", "Namangan shahri"),
            [],
        )


if __name__ == "__main__":
    unittest.main()
