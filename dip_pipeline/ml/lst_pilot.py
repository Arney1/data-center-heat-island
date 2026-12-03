"""Exploratory estimation of seasonal zonal LST on held-out years."""

import argparse
from io import StringIO
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from ..config import PROCESSED_DATA_DIR
from ..timeseries import load_zonal_timeseries


FILES = {
    "aws_pdx": "zonal_lst_timeseries_2013_2026.csv",
    "h5_quincy2": "h5_quincy2_timeseries.csv",
    "meta_prineville": "meta_prineville_timeseries.csv",
}
GROUP = ["site_id", "zona"]
INDICES = ["NDVI", "NDBI"]
FIRST_TEST_YEAR = 2023


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--common-export-dir", type=Path,
                        help="Read all three SITE_common_lst.csv exports instead of the legacy dashboard inputs.")
    args = parser.parse_args()
    if args.common_export_dir is None:
        frames = [load_zonal_timeseries(Path(PROCESSED_DATA_DIR) / file, site)
                  for site, file in FILES.items()]
        print("Inputs: repository dashboard CSVs with mixed provenance.")
    else:
        frames = []
        for site in FILES:
            path = args.common_export_dir / f"{site}_common_lst.csv"
            frame = pd.read_csv(path)
            if not {"site_id", "valid_fraction"}.issubset(frame):
                raise ValueError(f"Missing site or coverage metadata in {path}.")
            coverage = pd.to_numeric(frame.valid_fraction, errors="raise")
            if not coverage.between(0, 1).all():
                raise ValueError(f"Invalid composite coverage in {path}.")
            # The common protocol exports absolute LST only. The shared loader
            # expects an anomaly column, which remains missing for every row.
            frame["LSTanom"] = float("nan")
            frames.append(load_zonal_timeseries(StringIO(frame.to_csv(index=False)), site))
            print(f"{site}: {(coverage < 0.7).sum()} of {len(frame)} zone-years below 70% composite coverage.")
    data = pd.concat(frames, ignore_index=True)
    usable = data.dropna(subset=["LST", *INDICES])
    train = usable[usable.tahun < FIRST_TEST_YEAR]
    test = usable[usable.tahun >= FIRST_TEST_YEAR].copy()
    if train.empty or test.empty:
        raise ValueError("The pilot needs complete rows on both sides of the year cutoff.")

    historical = train.groupby(GROUP).LST.mean().rename("Historical mean")
    test = test.join(historical, on=GROUP, validate="many_to_one")
    if test["Historical mean"].isna().any():
        raise ValueError("Each test site and zone needs at least one matching training row.")

    for name, numeric in [("RF site + zone", []), ("RF site + zone + indices", INDICES)]:
        columns = GROUP + numeric
        transform = ColumnTransformer([("site_zone", OneHotEncoder(), GROUP)], remainder="passthrough")
        model = make_pipeline(transform, RandomForestRegressor(
            n_estimators=150, min_samples_leaf=3, random_state=42))
        model.fit(train[columns], train.LST)
        test[name] = model.predict(test[columns])

    print(f"Exploratory zonal LST estimation. Train {train.tahun.min()}–{train.tahun.max()} "
          f"({len(train)} rows), test {test.tahun.min()}–{test.tahun.max()} ({len(test)} rows). "
          f"Dropped {len(data) - len(usable)} rows with missing targets or indices.")
    scores = []
    for site, group in [("all", test), *test.groupby("site_id")]:
        for name in ["Historical mean", "RF site + zone", "RF site + zone + indices"]:
            scores.append({"site": site, "model": name, "n": len(group),
                           "MAE (°C)": mean_absolute_error(group.LST, group[name]),
                           "RMSE (°C)": mean_squared_error(group.LST, group[name]) ** 0.5})
    print(pd.DataFrame(scores).to_string(index=False, float_format=lambda value: f"{value:.2f}"))

    print("\nJoint site and year holdout. Train on 2013–2022 at the other sites, test on 2023–2026 at the held-out site.")
    transfer_scores = []
    for site in FILES:
        other_sites = train[train.site_id.ne(site)]
        held_out = test[test.site_id.eq(site)].copy()
        zone_mean = other_sites.groupby("zona").LST.mean()
        held_out["Training-site zone mean"] = held_out.zona.map(zone_mean)
        if held_out.empty or held_out["Training-site zone mean"].isna().any():
            raise ValueError(f"No matching transfer evaluation data for {site}.")
        for name, numeric in [("RF zone", []), ("RF zone + indices", INDICES)]:
            columns = ["zona", *numeric]
            transform = ColumnTransformer([("zone", OneHotEncoder(), ["zona"])], remainder="passthrough")
            model = make_pipeline(transform, RandomForestRegressor(
                n_estimators=150, min_samples_leaf=3, random_state=42))
            model.fit(other_sites[columns], other_sites.LST)
            held_out[name] = model.predict(held_out[columns])
        for name in ["Training-site zone mean", "RF zone", "RF zone + indices"]:
            transfer_scores.append({"site": site, "model": name, "n": len(held_out),
                                    "MAE (°C)": mean_absolute_error(held_out.LST, held_out[name]),
                                    "RMSE (°C)": mean_squared_error(held_out.LST, held_out[name]) ** 0.5})
    print(pd.DataFrame(transfer_scores).to_string(index=False, float_format=lambda value: f"{value:.2f}"))


if __name__ == "__main__":
    main()
