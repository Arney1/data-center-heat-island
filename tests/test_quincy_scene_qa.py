"""Tests for the independent Quincy Landsat/NAIP scene QA."""

import importlib.util
import json
import unittest
from pathlib import Path

import pandas as pd
from shapely.geometry import box

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "tools" / "quincy_scene_qa.py"
SPEC = importlib.util.spec_from_file_location("quincy_scene_qa", MODULE_PATH)
QA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QA)

OUTPUT = PROJECT_ROOT / "data" / "processed" / "quincy_scene_qa"


class ZoneTests(unittest.TestCase):
    def test_six_zones_are_configured(self):
        self.assertEqual(len(QA.ALL_ZONES), 6)
        self.assertIn("0_tapak_penuh", QA.ALL_ZONES)

    def test_naip_tiles_are_selected_once_per_year(self):
        items = [
            {
                "id": "a",
                "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]},
                "properties": {"datetime": "2015-07-01T00:00:00Z"},
            },
            {
                "id": "b",
                "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]},
                "properties": {"datetime": "2017-07-01T00:00:00Z"},
            },
        ]
        selected = QA.select_naip_tiles(items, (2015, 2017, 2019))
        self.assertEqual(sorted(selected), [2015, 2017])
        self.assertEqual(selected[2015]["id"], "a")

    def test_native_projection_preserves_area(self):
        zones = {"0_tapak_penuh": box(560000, 5233000, 561000, 5234000)}
        moved = QA.zones_native(zones, "EPSG:4326")
        area = moved["0_tapak_penuh"].area
        # One square kilometre near 47 N is roughly 1.3e-4 square degrees.
        self.assertGreater(area, 1.0e-4)
        self.assertLess(area, 2.0e-4)


class SavedOutputTests(unittest.TestCase):
    """Guards the committed Quincy QA outputs against silent regressions."""

    @classmethod
    def setUpClass(cls):
        summary_path = OUTPUT / "summary.json"
        if not summary_path.exists():
            raise unittest.SkipTest("Quincy scene QA outputs have not been generated")
        cls.summary = json.loads(summary_path.read_text(encoding="utf-8"))
        cls.landsat = pd.read_csv(OUTPUT / "landsat_scene_zonal.csv")
        cls.naip = pd.read_csv(OUTPUT / "naip_zonal.csv")

    def test_all_clean_scenes_match_the_manifest(self):
        comparison = self.summary["landsat"]["manifest_comparison"]
        self.assertEqual(comparison["manifest_rows"], 26)
        self.assertEqual(comparison["matched_rows"], 26)
        self.assertEqual(comparison["read_error_rows"], 0)
        self.assertEqual(comparison["ambiguous_rows"], 0)
        self.assertLessEqual(comparison["max_absolute_difference"], 1.0e-9)

    def test_every_scene_row_is_matched(self):
        self.assertEqual(set(self.landsat.status), {"matched"})
        self.assertEqual(len(self.landsat), 26)
        self.assertTrue(self.landsat.difference.abs().le(1.0e-9).all())

    def test_campus_ndvi_breaks_between_2015_and_2016(self):
        yearly = self.landsat.groupby("tahun").campus_ndvi.agg(["count", "min", "max", "mean"])
        self.assertEqual(yearly.loc[2015, "count"], 8)
        self.assertEqual(yearly.loc[2016, "count"], 7)
        self.assertEqual(yearly.loc[2017, "count"], 11)
        self.assertGreater(yearly.loc[2015, "min"], 0.4)
        self.assertGreater(yearly.loc[2015, "mean"], 0.65)
        self.assertLess(yearly.loc[2016, "max"], 0.1)
        self.assertLess(yearly.loc[2017, "mean"], 0.15)

    def test_break_is_not_a_single_scene_artifact(self):
        years = self.landsat.groupby("tahun").campus_ndvi.agg(["min", "max"])
        self.assertGreater(years.loc[2015, "min"] - years.loc[2016, "max"], 0.3)

    def test_mean_lst_matches_the_manuscript(self):
        means = self.landsat.groupby("tahun").campus_lst_c.mean()
        self.assertAlmostEqual(means.loc[2015], 37.09, places=2)
        self.assertAlmostEqual(means.loc[2016], 43.23, places=2)
        self.assertAlmostEqual(means.loc[2017], 44.08, places=2)

    def test_naip_sequence_supports_the_candidate_transition(self):
        naip = self.naip.set_index("year")
        self.assertEqual(sorted(naip.index), [2011, 2013, 2015, 2017, 2019, 2021, 2023])
        self.assertGreater(naip.loc[2013, "campus_ndvi"], 0.6)
        self.assertLess(naip.loc[2015, "campus_ndvi"], 0.15)
        self.assertLess(naip.loc[2017, "campus_ndvi"], 0.0)
        self.assertTrue(naip.campus_valid_fraction.between(0, 1).all())

    def test_interpretation_does_not_claim_a_construction_date(self):
        text = self.summary["interpretation"].lower()
        self.assertIn("not a verified construction", text)
        self.assertIn("2016", self.summary["interpretation"])

    def test_saved_figures_exist(self):
        for path in self.summary["figures"].values():
            self.assertTrue(Path(path).exists(), path)


if __name__ == "__main__":
    unittest.main()
