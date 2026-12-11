"""Regression tests for the Prineville per-scene QA and gate diagnosis."""

import json
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "data" / "processed" / "prineville_scene_qa"


class PrinevilleSceneQATests(unittest.TestCase):
    """Guards the saved manifest check, gate diagnosis and dated scenes."""

    @classmethod
    def setUpClass(cls):
        summary_path = OUTPUT / "summary.json"
        if not summary_path.exists():
            raise unittest.SkipTest("Prineville scene QA outputs have not been generated")
        cls.summary = json.loads(summary_path.read_text(encoding="utf-8"))
        cls.manifest = pd.read_csv(OUTPUT / "manifest_comparison.csv")
        cls.gates = pd.read_csv(OUTPUT / "gate_by_zone.csv")
        cls.scene_gates = pd.read_csv(OUTPUT / "gate_scene_zone.csv")

    def test_manifest_comparison_is_mostly_complete(self):
        comparison = self.summary["manifest_comparison"]
        self.assertEqual(comparison["manifest_rows"], 45)
        self.assertEqual(comparison["matched_rows"], 41)
        self.assertEqual(comparison["not_found_rows"], 4)
        self.assertGreater(comparison["pearson_r"], 0.95)
        self.assertLess(comparison["mean_absolute_difference"], 0.01)

    def test_four_2022_scenes_are_absent_from_public_archive(self):
        missing = self.manifest.loc[
            self.manifest.status.eq("not_found_in_public_stac"), "date"
        ].tolist()
        self.assertEqual(
            missing, ["2022-06-27", "2022-07-13", "2022-07-14", "2022-08-22"]
        )

    def test_ring_loss_is_attributed_to_st_qa(self):
        self.assertEqual(self.summary["gate_diagnosis"]["scenes_read"], 27)
        self.assertEqual(len(self.scene_gates), 27 * 6)
        self.assertTrue(self.gates.dominant_gate.eq("st_qa").all())
        ring = self.gates.loc[self.gates.zone.isin(["1_0-500m", "2_500-1000m", "3_1-2km"])]
        self.assertGreater(ring.st_qa_exclusive_mean.min(), 0.35)
        self.assertLess(self.gates.qa_pixel_fail_mean.max(), 0.02)

    def test_campus_fraction_exceeds_ring_fraction(self):
        by_zone = self.gates.set_index("zone").valid_fraction_mean
        campus = by_zone.loc[["0_tapak_penuh", "0a_bangunan", "0b_sisa_tapak"]]
        rings = by_zone.loc[["1_0-500m", "2_500-1000m", "3_1-2km"]]
        self.assertGreater(campus.min(), 0.75)
        self.assertLess(rings.max(), 0.62)

    def test_dated_panels_show_the_2018_ndvi_break(self):
        dated = {int(year): value for year, value in self.summary["dated_scenes"].items()}
        self.assertEqual(sorted(dated), [2017, 2018, 2021, 2022, 2024])
        self.assertGreater(dated[2017]["campus_ndvi"], 0.18)
        self.assertLess(dated[2018]["campus_ndvi"], 0.13)
        self.assertLess(dated[2021]["campus_ndvi"], 0.10)
        for year in (2017, 2018, 2021, 2022, 2024):
            with self.subTest(year=year):
                self.assertGreaterEqual(dated[year]["campus_valid_fraction"], 0.70)


if __name__ == "__main__":
    unittest.main()
