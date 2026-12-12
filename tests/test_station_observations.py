import unittest

from app.station_observations import _weather_code


class MeteostatConditionMappingTests(unittest.TestCase):
    def test_clear_and_cloudy_codes(self):
        self.assertEqual(_weather_code(1), 0)
        self.assertEqual(_weather_code(3), 2)
        self.assertEqual(_weather_code(4), 3)

    def test_rain_snow_fog_and_thunderstorm_codes(self):
        self.assertEqual(_weather_code(5), 45)
        self.assertEqual(_weather_code(8), 61)
        self.assertEqual(_weather_code(16), 75)
        self.assertEqual(_weather_code(23), 96)

    def test_unknown_or_missing_codes_are_not_guessed(self):
        self.assertIsNone(_weather_code(None))
        self.assertIsNone(_weather_code("unknown"))
        self.assertIsNone(_weather_code(99))


if __name__ == "__main__":
    unittest.main()
