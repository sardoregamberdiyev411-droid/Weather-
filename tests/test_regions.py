import unittest

from app.regions import REGIONS, area_menu_options


class RegionCatalogTests(unittest.TestCase):
    def test_has_fourteen_top_level_regions(self):
        self.assertEqual(len(REGIONS), 14)
        self.assertEqual(len({region["id"] for region in REGIONS}), 14)

    def test_each_region_has_unique_area_names(self):
        for region in REGIONS:
            areas = region["cities"] + region["districts"]
            with self.subTest(region=region["name"]):
                self.assertTrue(areas)
                self.assertEqual(len(areas), len(set(areas)))

    def test_tashkent_region_includes_tashkent_district(self):
        region = next(item for item in REGIONS if item["id"] == "to")
        self.assertIn("Toshkent tumani", region["districts"])

    def test_city_catalog_matches_siat_administrative_city_rows(self):
        expected_cities = {
            "kr": ["Nukus shahri"],
            "an": ["Andijon shahri", "Xonobod shahri"],
            "bu": ["Buxoro shahri", "Kogon shahri"],
            "ji": ["Jizzax shahri"],
            "qa": ["Qarshi shahri", "Shahrisabz shahri"],
            "na": ["Navoiy shahri", "Zarafshon shahri", "G‘ozg‘on shahri"],
            "nm": ["Namangan shahri"],
            "sa": ["Samarqand shahri", "Kattaqo‘rg‘on shahri"],
            "su": ["Termiz shahri"],
            "si": ["Guliston shahri", "Shirin shahri", "Yangiyer shahri"],
            "to": [
                "Nurafshon shahri",
                "Olmaliq shahri",
                "Angren shahri",
                "Bekobod shahri",
                "Chirchiq shahri",
                "Ohangaron shahri",
                "Yangiyo‘l shahri",
            ],
            "fa": [
                "Farg‘ona shahri",
                "Qo‘qon shahri",
                "Quvasoy shahri",
                "Marg‘ilon shahri",
            ],
            "xo": ["Urganch shahri", "Xiva shahri"],
            "ts": [],
        }
        for region in REGIONS:
            with self.subTest(region=region["id"]):
                self.assertEqual(region["cities"], expected_cities[region["id"]])
        self.assertEqual(sum(len(region["cities"]) for region in REGIONS), 31)

    def test_tashkent_city_uses_siat_spelling(self):
        region = next(item for item in REGIONS if item["id"] == "ts")
        self.assertIn("Sirg‘ali tumani", region["districts"])
        self.assertNotIn("Sergeli tumani", region["districts"])

    def test_catalog_matches_177_siat_district_total(self):
        top_level_count = sum(len(region["districts"]) for region in REGIONS)
        city_district_count = sum(
            len(items)
            for region in REGIONS
            for items in region.get("city_districts", {}).values()
        )
        self.assertEqual(top_level_count, 175)
        self.assertEqual(city_district_count, 2)
        self.assertEqual(top_level_count + city_district_count, 177)

    def test_each_region_matches_siat_district_total(self):
        expected_counts = {
            "kr": 16,
            "an": 14,
            "bu": 11,
            "ji": 12,
            "qa": 14,
            "na": 8,
            "nm": 13,
            "sa": 14,
            "su": 14,
            "si": 8,
            "to": 15,
            "fa": 15,
            "xo": 11,
            "ts": 12,
        }
        for region in REGIONS:
            city_district_count = sum(
                len(items)
                for items in region.get("city_districts", {}).values()
            )
            actual = len(region["districts"]) + city_district_count
            with self.subTest(region=region["id"]):
                self.assertEqual(actual, expected_counts[region["id"]])

    def test_namangan_city_districts_are_nested_under_city(self):
        region = next(item for item in REGIONS if item["id"] == "nm")
        self.assertEqual(
            region["city_districts"]["Namangan shahri"],
            ["Davlatobod tumani", "Yangi Namangan tumani"],
        )
        self.assertNotIn("Davlatobod tumani", region["districts"])
        self.assertNotIn("Yangi Namangan tumani", region["districts"])

    def test_namangan_city_is_selectable_and_has_separate_district_menu(self):
        region = next(item for item in REGIONS if item["id"] == "nm")
        options = area_menu_options(region)
        self.assertIn(("area", 0, "Namangan shahri"), options)
        self.assertIn(
            ("citydistricts", 0, "Namangan shahri — ichki tumanlari"),
            options,
        )
        self.assertIn(("area", 1, "Mingbuloq tumani"), options)

    def test_samarkand_city_and_district_are_separate(self):
        region = next(item for item in REGIONS if item["id"] == "sa")
        self.assertIn("Samarqand shahri", region["cities"])
        self.assertIn("Samarqand tumani", region["districts"])
        self.assertIn("Kattaqo‘rg‘on shahri", region["cities"])
        self.assertIn("Kattaqo‘rg‘on tumani", region["districts"])


if __name__ == "__main__":
    unittest.main()
