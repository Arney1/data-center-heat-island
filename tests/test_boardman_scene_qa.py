"""Tests for the independent Boardman scene QA and dated imagery check."""

import importlib.util
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from affine import Affine
from shapely.geometry import box

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "tools" / "boardman_scene_qa.py"
SPEC = importlib.util.spec_from_file_location("boardman_scene_qa", MODULE_PATH)
QA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QA)

# QA_PIXEL value with bits 0-5 clear (the C2 L2 "clear" code used by GEE).
CLEAR_QA_PIXEL = 21824
TRANSFORM = Affine(30.0, 0.0, 0.0, 0.0, -30.0, 0.0)


def qa_arrays(shape=(2, 2)):
    """Minimal clean QA/band stack; individual tests override one field."""
    return {
        "qa_pixel": np.full(shape, CLEAR_QA_PIXEL, dtype=np.uint16),
        "qa_radsat": np.zeros(shape, dtype=np.uint16),
        "qa": np.full(shape, 150, dtype=np.int16),  # 1.5 K
        "cdist": np.full(shape, 30, dtype=np.int16),  # 0.30 km
        "red": np.full(shape, 10000, dtype=np.uint16),
        "nir08": np.full(shape, 30000, dtype=np.uint16),
        "swir16": np.full(shape, 20000, dtype=np.uint16),
        "lwir11": np.full(shape, 45000, dtype=np.uint16),
        "emis": np.full(shape, 9700, dtype=np.uint16),
    }


class ValidMaskTests(unittest.TestCase):
    def test_clean_stack_is_valid(self):
        self.assertTrue(QA.valid_mask(qa_arrays()).all())

    def test_each_qa_field_can_invalidate_pixels(self):
        cases = {
            "qa_pixel": CLEAR_QA_PIXEL | 1,  # fill bit
            "qa_radsat": 1,
            "qa": 400,  # 4 K
            "cdist": 10,  # 0.10 km
        }
        for key, bad_value in cases.items():
            with self.subTest(field=key):
                data = qa_arrays()
                data[key][0, 0] = bad_value
                mask = QA.valid_mask(data)
                self.assertFalse(mask[0, 0])
                self.assertTrue(mask[1, 1])

    def test_zero_band_is_invalid(self):
        data = qa_arrays()
        data["nir08"][0, 1] = 0
        mask = QA.valid_mask(data)
        self.assertFalse(mask[0, 1])
        self.assertTrue(mask[0, 0])


class IndexTests(unittest.TestCase):
    def test_reflectance_indices_and_thermal_scaling(self):
        layers = QA.masks_and_indices(qa_arrays((1, 1)))
        self.assertAlmostEqual(layers["red"][0, 0], 0.075)
        self.assertAlmostEqual(layers["green"][0, 0], 0.075)
        self.assertAlmostEqual(layers["ndvi"][0, 0], 11 / 14)
        self.assertAlmostEqual(layers["ndbi"][0, 0], -11 / 39)
        self.assertAlmostEqual(layers["lst"][0, 0], 29.6609, places=4)
        self.assertAlmostEqual(layers["emis"][0, 0], 0.97, places=4)

    def test_true_colour_bands_are_scaled_when_present(self):
        data = qa_arrays((1, 1))
        data["green"] = np.full((1, 1), 20000, dtype=np.uint16)
        data["blue"] = np.full((1, 1), 30000, dtype=np.uint16)
        layers = QA.masks_and_indices(data)
        self.assertAlmostEqual(layers["green"][0, 0], 0.35)
        self.assertAlmostEqual(layers["blue"][0, 0], 0.625)


class ZoneTests(unittest.TestCase):
    def test_identity_for_native_crs(self):
        zones = {"0_tapak_penuh": box(0, 0, 10, 10)}
        self.assertIs(QA.zones_for_crs(zones, QA.UTM_CRS), zones)
        self.assertIs(QA.zones_for_crs(zones, None), zones)

    def test_adjacent_path_reprojects_to_other_utm_zone(self):
        zones = {"0_tapak_penuh": box(294778, 5077199, 296071, 5077530)}
        moved = QA.zones_for_crs(zones, "EPSG:32610")["0_tapak_penuh"]
        minx, miny, maxx, maxy = moved.bounds
        self.assertGreater(minx, 700000)
        self.assertLess(maxx, 800000)
        self.assertAlmostEqual(moved.area / zones["0_tapak_penuh"].area, 1.0, places=2)

    def test_zonal_metrics_use_only_valid_pixels(self):
        layers = {
            "valid": np.array([[True, True, True, True], [True, False, True, True]]),
            "ndvi": np.arange(8, dtype=float).reshape(2, 4),
            "ndbi": np.ones((2, 4)),
            "lst": np.full((2, 4), 30.0),
            "emis": np.full((2, 4), 0.97),
        }
        zones = {"west": box(0, -60, 60, 0), "outside": box(1000, 1000, 1010, 1010)}
        metrics = QA.zonal_metrics(layers, zones, TRANSFORM)
        self.assertEqual(list(metrics), ["west"])
        self.assertEqual(metrics["west"]["pixels"], 4)
        self.assertAlmostEqual(metrics["west"]["valid_fraction"], 0.75)
        self.assertAlmostEqual(metrics["west"]["ndvi"], (0 + 1 + 4) / 3)

    def test_campus_valid_fraction(self):
        valid = np.array([[True, False], [True, True]])
        fraction = QA.campus_valid_fraction(
            valid, {"0_tapak_penuh": box(0, -60, 60, 0)}, TRANSFORM
        )
        self.assertAlmostEqual(fraction, 0.75)
        missing = QA.campus_valid_fraction(
            valid, {"0_tapak_penuh": box(1000, 1000, 1010, 1010)}, TRANSFORM
        )
        self.assertTrue(np.isnan(missing))


class ManifestCheckTests(unittest.TestCase):
    def test_check_manifest_matches_by_date_and_sensor(self):
        manifest = pd.DataFrame(
            [
                {
                    "tahun": 2024,
                    "date": "2024-08-04",
                    "scene_id": "LC08_L2SP_044028_20240804_20240815_02_T1",
                    "campus_valid_fraction": 1.0,
                },
                {
                    "tahun": 2024,
                    "date": "2024-08-05",
                    "scene_id": "LC09_L2SP_044028_20240805_20240815_02_T1",
                    "campus_valid_fraction": 0.5,
                },
            ]
        )
        items = [
            {
                "id": "LC08_L2SP_044028_20240804_02_T1",
                "properties": {"datetime": "2024-08-04T18:44:00Z"},
                "assets": {},
            }
        ]
        zones = {"0_tapak_penuh": box(0, -60, 60, 0)}
        original = QA.read_assets

        def fake_read(item, bounds, keys):
            return qa_arrays(), TRANSFORM, QA.UTM_CRS

        QA.read_assets = fake_read
        try:
            frame, summary = QA.check_manifest(manifest, items, zones, (0, -60, 60, 0))
        finally:
            QA.read_assets = original

        self.assertEqual(frame.loc[0, "status"], "matched")
        self.assertEqual(frame.loc[0, "computed_fraction"], 1.0)
        self.assertEqual(frame.loc[1, "status"], "not_found_in_public_stac")
        self.assertEqual(summary["matched_rows"], 1)
        self.assertEqual(summary["not_found_rows"], 1)
        self.assertEqual(summary["max_absolute_difference"], 0.0)


class SavedOutputTests(unittest.TestCase):
    """Guards the committed QA outputs against silent regressions."""

    OUTPUT = PROJECT_ROOT / "data" / "processed" / "boardman_scene_qa"

    @classmethod
    def setUpClass(cls):
        summary_path = cls.OUTPUT / "summary.json"
        if not summary_path.exists():
            raise unittest.SkipTest("Boardman scene QA outputs have not been generated")
        cls.summary = json.loads(summary_path.read_text(encoding="utf-8"))

    def test_manifest_mask_is_reproduced(self):
        comparison = self.summary["manifest_comparison"]
        self.assertEqual(comparison["manifest_rows"], 37)
        self.assertEqual(comparison["matched_rows"], 35)
        self.assertEqual(comparison["not_found_rows"], 2)
        self.assertLess(comparison["max_absolute_difference"], 0.01)
        self.assertGreater(comparison["pearson_r"], 0.999)

    def test_missing_scenes_have_zero_manifest_coverage(self):
        frame = pd.read_csv(self.OUTPUT / "manifest_comparison.csv")
        missing = frame.loc[frame.status.eq("not_found_in_public_stac")]
        self.assertTrue((missing.manifest_fraction == 0).all())

    def test_chronology_recovers_2020_to_2021_clearing(self):
        scenes = self.summary["chronology"]["scenes"]
        self.assertEqual(sorted(scenes), ["2019", "2020", "2021", "2022", "2023", "2024"])
        self.assertGreater(scenes["2020"]["campus_ndvi"], 0.7)
        self.assertLess(scenes["2021"]["campus_ndvi"], 0.4)
        self.assertGreater(scenes["2020"]["campus_ndvi"] - scenes["2021"]["campus_ndvi"], 0.4)
        self.assertLess(scenes["2023"]["campus_ndvi"], 0.1)

    def test_scene_zonal_table_covers_all_zones(self):
        table = pd.read_csv(self.OUTPUT / "scene_zonal.csv")
        self.assertEqual(table.groupby("tahun").zona.nunique().min(), len(QA.ALL_ZONES))
        self.assertTrue(table.valid_fraction.between(0, 1).all())


if __name__ == "__main__":
    unittest.main()
