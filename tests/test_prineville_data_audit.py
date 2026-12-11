"""Tests for the Prineville table audit and saved outputs."""

import importlib.util
import json
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "tools" / "prineville_data_audit.py"
SPEC = importlib.util.spec_from_file_location("prineville_data_audit", MODULE_PATH)
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)

OUTPUT = PROJECT_ROOT / "data" / "processed" / "prineville_data_audit"


class PrinevilleAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        summary_path = OUTPUT / "summary.json"
        if not summary_path.exists():
            raise unittest.SkipTest("Prineville data audit outputs have not been generated")
        cls.report = json.loads(summary_path.read_text(encoding="utf-8"))

    def test_validation_passes_and_export_is_complete(self):
        self.assertEqual(self.report["validation"]["status"], "pass")
        self.assertEqual(self.report["inputs"]["zonal"]["rows"], 84)
        self.assertEqual(self.report["inputs"]["scene_manifest"]["rows"], 278)

    def test_campus_change_is_localised(self):
        shift = self.report["shift"]
        self.assertEqual(shift["campus_ndvi_break_year"], 2018)
        self.assertLess(shift["campus_ndvi"]["change"], -0.05)
        self.assertGreater(shift["campus_to_ring_change_ratio"], 3.0)
        self.assertGreater(shift["campus_ndvi_ndbi_pearson_r"], 0.8)

    def test_all_primary_coverage_failures_are_rings(self):
        coverage = self.report["coverage"]
        self.assertEqual(coverage["campus_primary_pass"], 42)
        self.assertEqual(coverage["ring_primary_pass"], 1)
        self.assertEqual(coverage["ring_primary_fail"], 41)
        self.assertEqual(coverage["strict_pass"], 33)
        self.assertTrue(coverage["all_primary_failures_are_rings"])

    def test_legacy_is_a_duplicate_not_an_independent_series(self):
        metrics = self.report["legacy_reconciliation"]["metrics"]
        self.assertGreater(metrics["NDVI"]["pearson_r"], 0.99)
        self.assertLess(metrics["NDVI"]["mean_absolute_difference"], 0.01)
        self.assertLess(metrics["LST"]["mean_absolute_difference"], 0.5)

    def test_reference_pixels_are_single_date(self):
        reference = self.report["reference_pixels"]
        self.assertEqual(reference["reference_date_count"], 1)
        self.assertEqual(reference["reference_dates"], ["2025-07-19"])
        self.assertEqual(reference["class_counts"]["water"], 12)

    def test_saved_tables_exist_and_are_consistent(self):
        yearly = pd.read_csv(OUTPUT / "yearly_summary.csv")
        support = pd.read_csv(OUTPUT / "scene_support.csv")
        self.assertEqual(len(yearly), 14)
        self.assertEqual(len(support), 14)
        self.assertEqual(int(support.n_clean_scenes.sum()), 77)
        self.assertEqual(int(support.n_scenes.sum()), 278)

    def test_availability_csv_mismatch_is_documented(self):
        comparison = self.report["availability_comparison"]
        years = [row["tahun"] for row in comparison["mismatched_years"]]
        self.assertEqual(years, [2021, 2022, 2026])
        self.assertEqual(comparison["clean_count_difference_total"], -3)


if __name__ == "__main__":
    unittest.main()
