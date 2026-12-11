"""Regression tests for the all-clean-scene Boardman replicate check."""

import json
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "data" / "processed" / "boardman_scene_qa"


class ReplicateOutputTests(unittest.TestCase):
    """Guards the replicate CSV/JSON and the year-separation claim."""

    @classmethod
    def setUpClass(cls):
        summary_path = OUTPUT / "scene_replicates_summary.json"
        table_path = OUTPUT / "scene_replicates.csv"
        if not summary_path.exists() or not table_path.exists():
            raise unittest.SkipTest("Boardman replicate outputs have not been generated")
        cls.summary = json.loads(summary_path.read_text(encoding="utf-8"))
        cls.table = pd.read_csv(table_path)

    def test_every_clean_manifest_scene_is_accounted_for(self):
        self.assertEqual(self.summary["years"], [2020, 2021, 2022, 2023, 2024])
        self.assertEqual(self.summary["clean_manifest_scenes"], 30)
        self.assertEqual(self.summary["matched_scenes"], 24)
        self.assertEqual(len(self.table), 30)
        self.assertEqual(int(self.table.status.eq("matched").sum()), 24)

    def test_per_year_matched_counts_are_stable(self):
        expected = {2020: 4, 2021: 7, 2022: 4, 2023: 4, 2024: 5}
        for year, count in expected.items():
            with self.subTest(year=year):
                subset = self.table.loc[
                    self.table.tahun.eq(year) & self.table.status.eq("matched")
                ]
                self.assertEqual(len(subset), count)
                self.assertEqual(
                    self.summary["per_year"][str(year)]["matched_scenes"], count
                )

    def test_2020_and_2021_ndvi_ranges_do_not_overlap(self):
        ndvi_2020 = self.table.loc[
            self.table.tahun.eq(2020) & self.table.status.eq("matched"), "campus_ndvi"
        ]
        ndvi_2021 = self.table.loc[
            self.table.tahun.eq(2021) & self.table.status.eq("matched"), "campus_ndvi"
        ]
        self.assertGreater(ndvi_2020.min(), ndvi_2021.max())
        self.assertGreater(ndvi_2020.min() - ndvi_2021.max(), 0.10)

    def test_post_2022_ndvi_stays_low(self):
        for year in (2023, 2024):
            with self.subTest(year=year):
                values = self.table.loc[
                    self.table.tahun.eq(year) & self.table.status.eq("matched"),
                    "campus_ndvi",
                ]
                self.assertLess(values.max(), 0.10)


if __name__ == "__main__":
    unittest.main()
