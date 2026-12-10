"""Regression tests for the Boardman common-export data audit."""

import importlib.util
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "tools" / "boardman_data_audit.py"
SPEC = importlib.util.spec_from_file_location("boardman_data_audit", MODULE_PATH)
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def load_audit_inputs():
    return AUDIT.load_inputs(
        PROJECT_ROOT / "data" / "processed" / "research_common_inputs",
        PROJECT_ROOT / "data" / "processed" / "zonal_lst_timeseries_2013_2026.csv",
        PROJECT_ROOT / "data" / "processed" / "builtup_expansion_trajectory.csv",
    )


def paths_for_audit():
    common = PROJECT_ROOT / "data" / "processed" / "research_common_inputs"
    return {
        "zonal": common / "aws_pdx_common_lst.csv",
        "scenes": common / "aws_pdx_scene_manifest.csv",
        "legacy": PROJECT_ROOT / "data" / "processed" / "zonal_lst_timeseries_2013_2026.csv",
    }


class BoardmanDataAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.tables = AUDIT.build_report(load_audit_inputs(), paths_for_audit())

    def test_validation_passes_on_saved_exports(self):
        self.assertEqual(self.report["validation"]["status"], "pass")
        self.assertEqual(self.report["coverage"]["zone_years"], 84)
        self.assertEqual(self.report["coverage"]["rows_below_primary_coverage"], 0)

    def test_common_campus_shift_is_localised(self):
        common = self.report["shift"]["common"]
        self.assertEqual(common["break_year"], 2021)
        self.assertTrue(common["localised"])
        self.assertGreater(common["campus_to_ring_change_ratio"], 3.0)
        self.assertLess(common["campus_change"], -0.4)
        self.assertGreater(common["ring_change"], -0.1)

    def test_legacy_shift_is_not_localised(self):
        legacy = self.report["shift"]["legacy"]
        self.assertEqual(legacy["break_year"], 2022)
        self.assertFalse(legacy["localised"])
        self.assertLess(legacy["campus_to_ring_change_ratio"], 3.0)

    def test_common_and_legacy_are_not_interchangeable(self):
        metrics = self.report["legacy_reconciliation"]["metrics"]
        self.assertGreater(metrics["NDVI"]["mean_absolute_difference"], 0.2)
        self.assertLess(metrics["LST"]["pearson_r"], 0.6)

    def test_scene_tiers_sum_to_total_scenes(self):
        for row in self.tables["scene_support"].itertuples():
            self.assertEqual(
                row.n_clean_scenes + row.n_partial_scenes + row.n_low_scenes,
                row.n_scenes,
                msg=f"tier counts do not sum to total scenes in {row.tahun}",
            )

    def test_weak_scene_support_is_flagged(self):
        weak_years = {item["tahun"] for item in self.report["scene_support"]["weak_support_years"]}
        self.assertIn(2023, weak_years)
        self.assertIn(2024, weak_years)

    def test_missing_zone_raises(self):
        data = load_audit_inputs()
        data["zonal"] = data["zonal"].loc[data["zonal"].zona.ne("0_tapak_penuh")].copy()
        with self.assertRaisesRegex(ValueError, "zonal_zone_names|zonal_completeness"):
            AUDIT.build_report(data, paths_for_audit())

    def test_missing_metric_is_reported(self):
        data = load_audit_inputs()
        data["zonal"] = data["zonal"].drop(columns=["NDBI"])
        with self.assertRaisesRegex(ValueError, "zonal_columns"):
            AUDIT.build_report(data, paths_for_audit())

    def test_shift_break_uses_largest_drop(self):
        series = pd.Series([0.8, 0.7, 0.3, 0.2], index=[2019, 2020, 2021, 2022])
        result = AUDIT.breakdown(series)
        self.assertEqual(result["largest_drop_year"], 2021)
        self.assertAlmostEqual(result["largest_drop_value"], -0.4)


if __name__ == "__main__":
    unittest.main()
