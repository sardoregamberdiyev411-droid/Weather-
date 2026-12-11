import unittest

from app.regions import REGIONS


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

    def test_tashkent_city_uses_siat_spelling(self):
        region = next(item for item in REGIONS if item["id"] == "ts")
        self.assertIn("Sirg‘ali tumani", region["districts"])
        self.assertNotIn("Sergeli tumani", region["districts"])

    def test_catalog_has_175_named_districts(self):
        count = sum(len(region["districts"]) for region in REGIONS)
        self.assertEqual(count, 175)

    def test_namangan_city_districts_are_nested_under_city(self):
        region = next(item for item in REGIONS if item["id"] == "nm")
        self.assertEqual(
            region["city_districts"]["Namangan shahri"],
            ["Davlatobod tumani", "Yangi Namangan tumani"],
        )
        self.assertNotIn("Davlatobod tumani", region["districts"])
        self.assertNotIn("Yangi Namangan tumani", region["districts"])

    def test_samarkand_city_and_district_are_separate(self):
        region = next(item for item in REGIONS if item["id"] == "sa")
        self.assertIn("Samarqand shahri", region["cities"])
        self.assertIn("Samarqand tumani", region["districts"])
        self.assertIn("Kattaqo‘rg‘on shahri", region["cities"])
        self.assertIn("Kattaqo‘rg‘on tumani", region["districts"])


if __name__ == "__main__":
    unittest.main()
