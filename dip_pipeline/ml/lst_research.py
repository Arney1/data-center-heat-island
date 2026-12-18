"""Evaluate LST transfer and write reproducible coverage and error tables."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from ..config import PROCESSED_DATA_DIR
from ..timeseries import load_zonal_timeseries
from .lst_pilot import FILES, FIRST_TEST_YEAR, INDICES


def read_inputs(export_dir):
    frames = []
    coverage = []
    for site, legacy in FILES.items():
        if export_dir is None:
            frames.append(load_zonal_timeseries(Path(PROCESSED_DATA_DIR) / legacy, site))
            continue
        zonal = pd.read_csv(export_dir / f"{site}_common_lst.csv")
        scenes = pd.read_csv(export_dir / f"{site}_scene_manifest.csv")
        for frame, needed in [(zonal, {"zona", "LST", *INDICES, "valid_fraction"}),
                              (scenes, {"scene_id", "date", "campus_valid_fraction"})]:
            missing = (needed | {"site_id", "tahun"}) - set(frame)
            if missing or not frame.site_id.eq(site).all():
                raise ValueError(f"{site}: wrong site or missing columns {sorted(missing)}.")
            frame["tahun"] = pd.to_numeric(frame.tahun, errors="raise")
            if not (frame.tahun.between(2013, 2026) & frame.tahun.mod(1).eq(0)).all():
                raise ValueError(f"{site}: invalid observation year.")
        for frame, column in [(zonal, "valid_fraction"), (scenes, "campus_valid_fraction")]:
            frame[column] = pd.to_numeric(frame[column], errors="raise")
            if not frame[column].between(0, 1).all():
                raise ValueError(f"{site}: invalid values in {column}.")
        dates = pd.to_datetime(scenes.date, errors="raise")
        if (scenes.scene_id.isna().any() or scenes.duplicated(["scene_id"]).any()
                or not (dates.dt.year.eq(scenes.tahun) & dates.dt.month.between(6, 9)).all()
                or not scenes.tahun.isin(zonal.tahun).all()):
            raise ValueError(f"{site}: invalid, duplicated or out-of-season scene metadata.")
        if zonal.empty or zonal.zona.isna().any() or zonal.duplicated(["tahun", "zona"]).any():
            raise ValueError(f"{site}: missing or duplicate year/zone rows.")
        for column in ["LST", *INDICES]:
            zonal[column] = pd.to_numeric(zonal[column], errors="raise")
            if np.isinf(zonal[column]).any():
                raise ValueError(f"{site}: infinite values in {column}.")
        counts = scenes.assign(clean=scenes.campus_valid_fraction.ge(0.70)).groupby("tahun").agg(
            n_scenes=("scene_id", "size"), n_clean_scenes=("clean", "sum"))
        zonal = zonal.join(counts, on="tahun", validate="many_to_one")
        zonal[["n_scenes", "n_clean_scenes"]] = zonal[["n_scenes", "n_clean_scenes"]].fillna(0).astype(int)
        coverage.append(zonal[["site_id", "tahun", "zona", "valid_fraction", "n_scenes", "n_clean_scenes"]])
        frames.append(zonal)
    return pd.concat(frames, ignore_index=True), pd.concat(coverage, ignore_index=True) if coverage else None


MODELS = ("zone_mean", "ols_indices", "rf_base", "rf_ndvi", "rf_ndbi", "rf_indices")


def predict_split(train, test, categories):
    if train.empty or test.empty:
        raise ValueError("A split has no usable training or test rows.")
    test = test.join(train.groupby(categories).LST.mean().rename("zone_mean"),
                     on=categories, validate="many_to_one")
    if test.zone_mean.isna().any():
        raise ValueError("A test zone has no matching training baseline.")
    # A deliberately simple, zone-free linear baseline on the two indices.
    ols = LinearRegression().fit(train[INDICES], train.LST)
    test["ols_indices"] = ols.predict(test[INDICES])
    # The ablation holds the RF configuration fixed and changes only the predictors.
    for name, indices in [("rf_base", []), ("rf_ndvi", ["NDVI"]),
                          ("rf_ndbi", ["NDBI"]), ("rf_indices", INDICES)]:
        cols = categories + indices
        encoder = ColumnTransformer([("categorical", OneHotEncoder(), categories)], remainder="passthrough")
        model = make_pipeline(encoder, RandomForestRegressor(n_estimators=150, min_samples_leaf=3, random_state=42))
        model.fit(train[cols], train.LST)
        test[name] = model.predict(test[cols])
    return test


def evaluate(data):
    earlier = data.tahun.lt(FIRST_TEST_YEAR)
    scores = []
    predictions = []
    scopes = {
        "all_zones": data,
        "disjoint_zones": data[data.zona.ne("0_tapak_penuh")],
        "campus_only": data[data.zona.eq("0_tapak_penuh")],
    }
    for scope, selected in scopes.items():
        early = earlier.loc[selected.index]
        for site in FILES:
            target = selected.site_id.eq(site)
            for split, train_mask, test_mask, categories in [
                ("year", early, ~early & target, ["site_id", "zona"]),
                ("site", ~target, target, ["zona"]),
                ("site_and_year", ~target & early, target & ~early, ["zona"]),
            ]:
                train, test = selected.loc[train_mask], selected.loc[test_mask]
                result = predict_split(train, test, categories)
                for model in MODELS:
                    error = result[model] - result.LST
                    scores.append(dict(scope=scope, split=split, site_id=site, model=model,
                        n_train=len(train), n_test=len(test), test_years=test.tahun.nunique(),
                        mae_c=error.abs().mean(), rmse_c=np.sqrt(error.pow(2).mean()), bias_c=error.mean()))
                    predictions.append(result[["site_id", "tahun", "zona", "LST"]].assign(
                        scope=scope, split=split, model=model, estimated_lst_c=result[model], error_c=error))
    return pd.DataFrame(scores), pd.concat(predictions, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-dir", type=Path, help="Directory containing all six common Earth Engine exports.")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--min-coverage", type=float, default=0.70)
    parser.add_argument("--min-clean-scenes", type=int, default=1)
    args = parser.parse_args()
    if not 0 <= args.min_coverage <= 1 or args.min_clean_scenes < 1:
        parser.error("Coverage must be between 0 and 1 and clean scene count must be positive.")
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        parser.error("Choose a new or empty output directory.")
    data, coverage = read_inputs(args.export_dir)
    eligibility = data[["LST", *INDICES]].notna().all(axis=1)
    if coverage is not None:
        eligibility &= (data.valid_fraction.ge(args.min_coverage)
                        & data.n_clean_scenes.ge(args.min_clean_scenes))
        coverage = coverage.assign(included=eligibility, min_coverage=args.min_coverage,
                                   min_clean_scenes=args.min_clean_scenes)
    scores, predictions = evaluate(data[eligibility])
    source = "common_gee_exports" if coverage is not None else "legacy_mixed_provenance_pilot"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scores.assign(source=source).to_csv(args.output_dir / "scores.csv", index=False)
    predictions.assign(source=source).to_csv(args.output_dir / "predictions.csv", index=False)
    if coverage is not None:
        coverage.to_csv(args.output_dir / "coverage.csv", index=False)
    print(f"{source}: retained {eligibility.sum()} of {len(data)} rows. Results in {args.output_dir}.")
    print(scores.query("scope == 'all_zones' and model in ['zone_mean', 'rf_indices']").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
