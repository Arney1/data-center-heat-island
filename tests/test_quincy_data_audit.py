"""Tests for the Quincy table audit and saved outputs."""

import importlib.util
import json
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "tools" / "quincy_data_audit.py"
SPEC = importlib.util.spec_from_file_location("quincy_data_audit", MODULE_PATH)
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)

OUTPUT = PROJECT_ROOT / "data" / "processed" / "quincy_data_audit"


class QuincyAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        summary_path = OUTPUT / "summary.json"
        if not summary_path.exists():
            raise unittest.SkipTest("Quincy data audit outputs have not been generated")
        cls.report = json.loads(summary_path.read_text(encoding="utf-8"))

    def test_validation_passes_and_export_is_complete(self):
        self.assertEqual(self.report["validation"]["status"], "pass")
        self.assertEqual(self.report["inputs"]["zonal"]["rows"], 84)
        self.assertEqual(self.report["inputs"]["scene_manifest"]["rows"], 278)

    def test_campus_change_is_localised(self):
        shift = self.report["shift"]
        self.assertEqual(shift["campus_ndvi_break_year"], 2016)
        self.assertLess(shift["campus_ndvi"]["change"], -0.5)
        self.assertGreater(shift["campus_to_ring_change_ratio"], 3.0)
        self.assertLess(shift["campus_ndvi_ndbi_pearson_r"], -0.8)

    def test_all_zone_years_pass_both_coverage_rules(self):
        coverage = self.report["coverage"]
        self.assertEqual(coverage["primary_pass"], 84)
        self.assertEqual(coverage["primary_fail"], 0)
        self.assertEqual(coverage["strict_pass"], 84)
        self.assertEqual(coverage["campus_valid_fraction_min"], 1.0)
        self.assertEqual(coverage["ring_valid_fraction_min"], 1.0)
        self.assertEqual(coverage["failing_rows"], [])

    def test_legacy_differs_from_expanded_boundary(self):
        metrics = self.report["legacy_reconciliation"]["metrics"]
        self.assertGreater(metrics["NDVI"]["pearson_r"], 0.99)
        self.assertAlmostEqual(metrics["NDVI"]["mean_absolute_difference"], 0.011, places=3)
        self.assertAlmostEqual(metrics["LST"]["mean_absolute_difference"], 0.79, places=2)

    def test_builtup_trajectory_steps_in_2016(self):
        builtup = self.report["builtup_trajectory"]
        self.assertEqual(builtup["building_ha_first_nonzero_year"], 2016)
        self.assertEqual(builtup["building_ha_zero_years"], [2013, 2014, 2015])

    def test_saved_tables_exist_and_are_consistent(self):
        yearly = pd.read_csv(OUTPUT / "yearly_summary.csv")
        support = pd.read_csv(OUTPUT / "scene_support.csv")
        self.assertEqual(len(yearly), 14)
        self.assertEqual(len(support), 14)
        self.assertEqual(int(support.n_scenes.sum()), 278)
        self.assertEqual(int(support.n_clean_scenes.sum()), 160)

    def test_campus_lst_rise_is_anomalous_vs_rings(self):
        shift = self.report["shift"]
        self.assertGreater(shift["campus_lst"]["change"], 8.0)
        self.assertLess(shift["ring_lst"]["change"], 1.0)


if __name__ == "__main__":
    unittest.main()
