import unittest

from datetime import datetime, timedelta, timezone

from app.weather import (
    format_forecast,
    format_weather,
    match_city_districts,
    match_region_areas,
    _validate_weather_data,
)
from app.weather_sources import normalize_met_data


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


class WeatherPayloadValidationTests(unittest.TestCase):
    def test_accepts_complete_open_meteo_shaped_payload(self):
        data = sample_data()
        self.assertIs(_validate_weather_data(data), data)

    def test_rejects_missing_hourly_series(self):
        data = sample_data()
        data["hourly"].pop("wind_speed_10m")
        with self.assertRaisesRegex(ValueError, "qatorlari to‘liq emas"):
            _validate_weather_data(data)

    def test_rejects_misaligned_daily_series(self):
        data = sample_data()
        data["daily"]["sunset"].pop()
        with self.assertRaisesRegex(ValueError, "uzunligi mos emas"):
            _validate_weather_data(data)

    def test_rejects_missing_current_temperature(self):
        data = sample_data()
        data["current"]["temperature_2m"] = None
        with self.assertRaisesRegex(ValueError, "harorat qiymati yaroqsiz"):
            _validate_weather_data(data)


class WeatherFormatterTests(unittest.TestCase):
    def test_current_weather_contains_city_and_required_attribution(self):
        result = format_weather("Toshkent", sample_data())
        self.assertIn("Toshkent", result)
        self.assertIn("Open-Meteo", result)
        self.assertIn("CC BY 4.0", result)
        self.assertNotIn("MET Norway", result)
        self.assertIn("stansiyaning bevosita o‘lchovi emas", result)

    def test_seven_day_forecast_contains_hourly_and_daily_sections(self):
        result = format_forecast("Toshkent", sample_data(), 7)
        self.assertIn("Keyingi 24 soat", result)
        self.assertIn("Kunlik prognoz", result)
        self.assertIn("7 kunlik prognoz", result)
        self.assertIn("Open-Meteo", result)
        self.assertIn("CC BY 4.0", result)
        self.assertIn("stansiyaning bevosita o‘lchovi", result)

    def test_fourteen_day_forecast_has_uncertainty_note(self):
        result = format_forecast("Toshkent", sample_data(), 14)
        self.assertIn("14 kunlik prognoz", result)
        self.assertIn("noaniqligi", result)
        self.assertIn("Open-Meteo", result)



class BackupProviderTests(unittest.TestCase):
    def test_met_payload_is_normalized_to_internal_weather_shape(self):
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        stamps = [now - timedelta(hours=1), now + timedelta(hours=1), now + timedelta(hours=7)]
        series = []
        for index, stamp in enumerate(stamps):
            series.append({
                "time": stamp.isoformat().replace("+00:00", "Z"),
                "data": {
                    "instant": {"details": {
                        "air_temperature": 18 + index,
                        "relative_humidity": 55,
                        "wind_speed": 2,
                        "air_pressure_at_sea_level": 1012,
                    }},
                    "next_1_hours": {
                        "summary": {"symbol_code": "clearsky_day"},
                        "details": {
                            "precipitation_amount": 0,
                            "probability_of_precipitation": 5,
                        },
                    },
                },
            })

        result = normalize_met_data({"properties": {"timeseries": series}})
        self.assertEqual(result["_provider"], "MET Norway")
        self.assertEqual(result["current"]["temperature_2m"], 18)
        self.assertEqual(result["current"]["wind_speed_10m"], 7.2)
        self.assertEqual(result["current"]["weather_code"], 0)
        self.assertTrue(result["daily"]["time"])
        self.assertLessEqual(len(result["hourly"]["time"]), 3)

    def test_backup_attribution_is_visible_and_license_linked(self):
        data = normalize_met_data({"properties": {"timeseries": [{
            "time": datetime.now(timezone.utc).isoformat(),
            "data": {
                "instant": {"details": {"air_temperature": 18}},
                "next_1_hours": {"summary": {"symbol_code": "fair_day"}, "details": {}},
            },
        }]}})
        result = format_weather("Toshkent", data)
        self.assertIn("MET Norway", result)
        self.assertIn("CC BY 4.0", result)

    def test_fourteen_day_request_does_not_claim_unavailable_backup_days(self):
        data = normalize_met_data({"properties": {"timeseries": [
            {
                "time": (datetime.now(timezone.utc) + timedelta(days=index)).isoformat(),
                "data": {
                    "instant": {"details": {"air_temperature": 18 + index}},
                    "next_6_hours": {
                        "summary": {"symbol_code": "fair_day"},
                        "details": {"precipitation_amount": 0, "probability_of_precipitation": 0},
                    },
                },
            }
            for index in range(9)
        ]}})
        result = format_forecast("Toshkent", data, 14)
        self.assertIn("9 kunlik prognoz", result)
        self.assertIn("Hozircha 9 kun uchun prognoz mavjud", result)



class RegionAreaGeocodingTests(unittest.TestCase):
    def test_accepts_english_region_spelling_for_samarkand(self):
        matches = [{
            "name": "Ishtikhan",
            "admin1": "Samarkand Region",
            "admin2": "Ishtikhan District",
            "country_code": "UZ",
            "latitude": 39.966,
            "longitude": 66.486,
        }]
        self.assertEqual(
            match_region_areas(matches, "Ishtixon tumani", "Samarqand viloyati"),
            matches,
        )

    def test_rejects_same_area_name_in_wrong_region(self):
        matches = [{
            "name": "Ishtixon",
            "admin1": "Buxoro Region",
            "admin2": "Ishtixon District",
            "country_code": "UZ",
        }]
        self.assertEqual(
            match_region_areas(matches, "Ishtixon tumani", "Samarqand viloyati"),
            [],
        )

    def test_accepts_english_region_alias_for_andijan(self):
        matches = [{
            "name": "Andijan",
            "admin1": "Andijan Region",
            "admin2": "",
            "country_code": "UZ",
        }]
        self.assertEqual(
            match_region_areas(matches, "Andijon shahri", "Andijon viloyati"),
            matches,
        )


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
