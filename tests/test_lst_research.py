import unittest

import numpy as np
import pandas as pd

from dip_pipeline.ml.lst_research import MODELS, predict_split


class LstResearchModelTests(unittest.TestCase):
    def test_predict_split_contains_baselines_and_ablations(self):
        rng = np.random.default_rng(7)
        rows = []
        for zone in ["A", "B", "C"]:
            for _ in range(30):
                ndvi = rng.uniform(-0.2, 0.8)
                ndbi = rng.uniform(-0.4, 0.5)
                rows.append({
                    "zona": zone,
                    "NDVI": ndvi,
                    "NDBI": ndbi,
                    "LST": 12.0 + 6.0 * ndvi - 4.0 * ndbi,
                })
        data = pd.DataFrame(rows)
        # Each zone must appear in training so the zone-mean baseline is defined.
        train = data.groupby("zona", group_keys=False).head(20).copy()
        test = data.drop(train.index).copy()

        result = predict_split(train, test, ["zona"])

        for model in MODELS:
            self.assertIn(model, result.columns)
            self.assertTrue(np.isfinite(result[model]).all(), model)
        self.assertLess((result["ols_indices"] - result["LST"]).abs().max(), 1e-6)

    def test_predict_split_rejects_unseen_zone_baseline(self):
        train = pd.DataFrame({
            "zona": ["A", "A"], "NDVI": [0.1, 0.2], "NDBI": [0.0, 0.1], "LST": [10.0, 11.0],
        })
        test = pd.DataFrame({
            "zona": ["B"], "NDVI": [0.3], "NDBI": [0.2], "LST": [12.0],
        })
        with self.assertRaises(ValueError):
            predict_split(train, test, ["zona"])


if __name__ == "__main__":
    unittest.main()
