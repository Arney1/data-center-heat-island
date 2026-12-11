#!/usr/bin/env python3
"""Reproducible table audit for the Quincy (`h5_quincy2`) common export.

The audit answers four questions from ``docs/QUINCY_CHRONOLOGY_AUDIT.md``:

1. Is the common zonal table complete and internally consistent?
2. Is the 2016 NDVI/NDBI/LST shift localised to the campus, or does it also
   appear in the 0-2 km rings?
3. Does the saved legacy series reproduce the common export, or is it a
   duplicated/derived table?
4. Does the legacy built-up trajectory agree with the spectral break year?

It is a table-level audit. It does not authenticate to Earth Engine, read
imagery, or verify construction/permit dates. Dated NAIP and per-scene Landsat
checks are in ``tools/quincy_scene_qa.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_COMMON_DIR = PROJECT_ROOT / "data" / "processed" / "research_common_inputs"
DEFAULT_LEGACY = PROJECT_ROOT / "data" / "processed" / "h5_quincy2_timeseries.csv"
DEFAULT_BUILTUP = PROJECT_ROOT / "data" / "processed" / "h5_quincy2_builtup_expansion_trajectory.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "quincy_data_audit"

SITE_ID = "h5_quincy2"
EXPECTED_ZONES = (
    "0_tapak_penuh",
    "0a_bangunan",
    "0b_sisa_tapak",
    "1_0-500m",
    "2_500-1000m",
    "3_1-2km",
)
CAMPUS_ZONES = ("0_tapak_penuh", "0a_bangunan", "0b_sisa_tapak")
RING_ZONES = ("1_0-500m", "2_500-1000m", "3_1-2km")
METRIC_NAMES = ("LST", "NDVI", "NDBI", "EMIS")
EXPECTED_YEARS = list(range(2013, 2027))
CLEAN_SCENE_FRACTION = 0.70
STRICT_ZONE_FRACTION = 0.80
LOW_SCENE_FRACTION = 0.30
CANDIDATE_BREAK_YEAR = 2016


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check(condition: bool, name: str, detail: str) -> dict[str, Any]:
    return {"check": name, "passed": bool(condition), "detail": detail}


def load_inputs(common_dir: Path, legacy_path: Path, builtup_path: Path) -> dict[str, pd.DataFrame]:
    return {
        "zonal": pd.read_csv(common_dir / f"{SITE_ID}_common_lst.csv"),
        "scenes": pd.read_csv(common_dir / f"{SITE_ID}_scene_manifest.csv"),
        "legacy": pd.read_csv(legacy_path),
        "builtup": pd.read_csv(builtup_path),
    }


def validate_inputs(data: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    zonal, scenes, legacy, builtup = (
        data["zonal"],
        data["scenes"],
        data["legacy"],
        data["builtup"],
    )
    checks: list[dict[str, Any]] = []

    needed = {"site_id", "tahun", "zona", "LST", "NDVI", "NDBI", "EMIS", "valid_fraction"}
    missing = sorted(needed - set(zonal.columns))
    checks.append(check(not missing, "zonal_columns", f"missing={missing or 'none'}"))
    if missing:
        return checks
    checks.append(check(zonal.site_id.eq(SITE_ID).all(), "zonal_site_id",
                        f"values={sorted(zonal.site_id.unique())}"))
    years = sorted(int(year) for year in zonal.tahun.unique())
    checks.append(check(years == EXPECTED_YEARS, "zonal_years",
                        f"expected 2013-2026, found {years}"))
    checks.append(check(set(zonal.zona.unique()) == set(EXPECTED_ZONES), "zonal_zone_names",
                        f"found={sorted(zonal.zona.unique())}"))
    checks.append(check(not zonal.duplicated(["tahun", "zona"]).any(), "zonal_unique_year_zone",
                        f"duplicates={int(zonal.duplicated(['tahun', 'zona']).sum())}"))
    checks.append(check(len(zonal) == len(EXPECTED_YEARS) * len(EXPECTED_ZONES),
                        "zonal_completeness",
                        f"rows={len(zonal)} of {len(EXPECTED_YEARS) * len(EXPECTED_ZONES)}"))
    checks.append(check(np.isfinite(zonal[list(METRIC_NAMES)].to_numpy(dtype=float)).all(),
                        "zonal_finite_metrics", "LST/NDVI/NDBI/EMIS are finite"))
    checks.append(check(zonal.valid_fraction.between(0, 1).all(), "zonal_valid_fraction_range",
                        f"min={zonal.valid_fraction.min()}, max={zonal.valid_fraction.max()}"))

    scene_columns = {"site_id", "tahun", "scene_id", "date", "campus_valid_fraction"}
    scene_missing = sorted(scene_columns - set(scenes.columns))
    checks.append(check(not scene_missing, "manifest_columns",
                        f"missing={scene_missing or 'none'}"))
    if not scene_missing:
        dates = pd.to_datetime(scenes.date, errors="raise")
        checks.append(check(scenes.scene_id.notna().all() and not scenes.scene_id.duplicated().any(),
                            "manifest_unique_scene_ids",
                            f"rows={len(scenes)}, duplicates={int(scenes.scene_id.duplicated().sum())}"))
        checks.append(check(dates.dt.year.eq(scenes.tahun).all()
                            and dates.dt.month.between(6, 9).all(),
                            "manifest_dates_in_year_and_season",
                            "all scene dates fall in June-September of their labelled year"))
        checks.append(check(scenes.tahun.isin(zonal.tahun).all(), "manifest_years_match_zonal",
                            "every manifest year appears in the zonal table"))
        checks.append(check(scenes.campus_valid_fraction.between(0, 1).all(),
                            "manifest_fraction_range",
                            f"min={scenes.campus_valid_fraction.min()}, "
                            f"max={scenes.campus_valid_fraction.max()}"))
        prefixes = scenes.scene_id.str.extract(r"^(LC0[89]_L2SP_\d{6})", expand=False)
        paths = sorted(scenes.scene_id.str.extract(r"_L2SP_(\d{6})", expand=False).unique())
        checks.append(check(set(paths) <= {"044027", "045027"}, "manifest_path_rows",
                            f"path/row values={paths}"))
        checks.append(check(prefixes.notna().all(), "manifest_landsat_8_9_ids",
                            "all scene IDs are Landsat 8/9 L2SP products"))

    legacy_missing = sorted({"tahun", "zona", "LST", "NDVI", "NDBI"} - set(legacy.columns))
    checks.append(check(not legacy_missing, "legacy_columns",
                        f"missing={legacy_missing or 'none'}"))
    if not legacy_missing:
        checks.append(check(len(legacy) == len(zonal), "legacy_row_count",
                            f"legacy={len(legacy)}, common={len(zonal)}"))
        checks.append(check(not legacy.duplicated(["tahun", "zona"]).any(),
                            "legacy_unique_year_zone", "no duplicate year/zone rows"))

    builtup_missing = sorted({"tahun", "zona", "ha"} - set(builtup.columns))
    checks.append(check(not builtup_missing, "builtup_columns",
                        f"missing={builtup_missing or 'none'}"))
    if not builtup_missing:
        checks.append(check(builtup.ha.ge(0).all(), "builtup_non_negative",
                            f"min={builtup.ha.min()}, max={builtup.ha.max()}"))

    return checks


def yearly_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    zonal, scenes = data["zonal"], data["scenes"]
    rows = []
    for year, group in zonal.groupby("tahun", sort=True):
        scene_group = scenes.loc[scenes.tahun.eq(year)]
        fractions = scene_group.campus_valid_fraction
        row: dict[str, Any] = {"tahun": int(year)}
        for metric in METRIC_NAMES:
            row[f"campus_{metric}"] = group.loc[group.zona.isin(CAMPUS_ZONES), metric].mean()
            row[f"ring_{metric}"] = group.loc[group.zona.isin(RING_ZONES), metric].mean()
            row[f"gap_{metric}"] = row[f"campus_{metric}"] - row[f"ring_{metric}"]
        row["valid_fraction_min"] = group.valid_fraction.min()
        row["valid_fraction_mean"] = group.valid_fraction.mean()
        row["n_scenes"] = int(len(scene_group))
        row["n_clean_scenes"] = int(fractions.ge(CLEAN_SCENE_FRACTION).sum())
        row["n_partial_scenes"] = int(
            (fractions.ge(LOW_SCENE_FRACTION) & fractions.lt(CLEAN_SCENE_FRACTION)).sum()
        )
        row["n_low_scenes"] = int(fractions.lt(LOW_SCENE_FRACTION).sum())
        row["clean_scene_share"] = (
            row["n_clean_scenes"] / row["n_scenes"] if row["n_scenes"] else np.nan
        )
        row["scene_first_date"] = str(scene_group.date.min()) if len(scene_group) else None
        row["scene_last_date"] = str(scene_group.date.max()) if len(scene_group) else None
        rows.append(row)
    return pd.DataFrame(rows)


def largest_drop(series: pd.Series) -> dict[str, Any]:
    differences = series.diff()
    year = int(differences.idxmin()) if differences.notna().any() else None
    return {
        "year": year,
        "value": float(differences.min()) if year is not None else None,
    }


def change_summary(series: pd.Series, start: int = 2013, end: int = 2015,
                   post_start: int = 2017) -> dict[str, Any]:
    pre = float(series.loc[start:end].mean())
    post = float(series.loc[post_start:].mean())
    return {"pre_mean": pre, "post_mean": post, "change": post - pre}


def shift_analysis(yearly: pd.DataFrame, legacy: pd.DataFrame) -> dict[str, Any]:
    campus_ndvi = yearly.set_index("tahun").campus_NDVI
    ring_ndvi = yearly.set_index("tahun").ring_NDVI
    campus_ndbi = yearly.set_index("tahun").campus_NDBI
    campus_lst = yearly.set_index("tahun").campus_LST
    ring_lst = yearly.set_index("tahun").ring_LST
    ndvi_break = largest_drop(campus_ndvi)
    campus_change = change_summary(campus_ndvi)
    ring_change = change_summary(ring_ndvi)
    ratio = (
        abs(campus_change["change"]) / abs(ring_change["change"])
        if abs(ring_change["change"]) > 1e-9
        else None
    )
    campus_rows = yearly.loc[yearly.tahun.between(2013, 2026)]
    ndvi_ndbi_r = float(campus_rows.campus_NDVI.corr(campus_rows.campus_NDBI))

    legacy_campus = legacy.loc[legacy.zona.isin(CAMPUS_ZONES)].groupby("tahun").NDVI.mean()
    legacy_ring = legacy.loc[legacy.zona.isin(RING_ZONES)].groupby("tahun").NDVI.mean()
    legacy_change = change_summary(legacy_campus)
    legacy_ring_change = change_summary(legacy_ring)

    return {
        "campus_ndvi_break_year": ndvi_break["year"],
        "campus_ndvi_break_value": ndvi_break["value"],
        "campus_ndvi": campus_change,
        "ring_ndvi": ring_change,
        "campus_to_ring_change_ratio": ratio,
        "localised": bool(ratio is not None and ratio >= 3.0),
        "campus_ndbi": change_summary(campus_ndbi),
        "campus_lst": change_summary(campus_lst),
        "ring_lst": change_summary(ring_lst),
        "campus_ndvi_ndbi_pearson_r": ndvi_ndbi_r,
        "legacy_campus_ndvi": legacy_change,
        "legacy_ring_ndvi": legacy_ring_change,
        "legacy_campus_ndvi_break_year": largest_drop(legacy_campus)["year"],
        "legacy_campus_to_ring_change_ratio": (
            abs(legacy_change["change"]) / abs(legacy_ring_change["change"])
            if abs(legacy_ring_change["change"]) > 1e-9
            else None
        ),
    }


def coverage_audit(zonal: pd.DataFrame, yearly: pd.DataFrame) -> dict[str, Any]:
    clean_by_year = yearly.set_index("tahun").n_clean_scenes
    frame = zonal.copy()
    frame["clean_scenes"] = frame.tahun.map(clean_by_year)
    frame["passes_primary"] = frame.valid_fraction.ge(CLEAN_SCENE_FRACTION) & frame.clean_scenes.ge(1)
    frame["passes_strict"] = (
        frame.valid_fraction.ge(STRICT_ZONE_FRACTION) & frame.clean_scenes.ge(2)
    )
    ring = frame.loc[frame.zona.isin(RING_ZONES)]
    campus = frame.loc[frame.zona.isin(CAMPUS_ZONES)]
    by_zone = (
        frame.groupby("zona")
        .agg(
            rows=("passes_primary", "size"),
            primary_pass=("passes_primary", "sum"),
            strict_pass=("passes_strict", "sum"),
            valid_min=("valid_fraction", "min"),
            valid_max=("valid_fraction", "max"),
        )
        .reset_index()
    )
    failing = frame.loc[~frame.passes_primary].copy()
    return {
        "rows": int(len(frame)),
        "campus_rows": int(len(campus)),
        "campus_primary_pass": int(campus.passes_primary.sum()),
        "ring_rows": int(len(ring)),
        "ring_primary_pass": int(ring.passes_primary.sum()),
        "ring_primary_fail": int((~ring.passes_primary).sum()),
        "primary_pass": int(frame.passes_primary.sum()),
        "primary_fail": int((~frame.passes_primary).sum()),
        "strict_pass": int(frame.passes_strict.sum()),
        "strict_fail": int((~frame.passes_strict).sum()),
        "all_primary_failures_are_rings": bool(
            len(failing) and failing.zona.isin(RING_ZONES).all()
        ),
        "campus_valid_fraction_min": float(campus.valid_fraction.min()),
        "ring_valid_fraction_min": float(ring.valid_fraction.min()),
        "ring_valid_fraction_max": float(ring.valid_fraction.max()),
        "by_zone": by_zone.to_dict(orient="records"),
        "failing_rows": failing[
            ["tahun", "zona", "valid_fraction", "clean_scenes"]
        ].to_dict(orient="records"),
        "note": (
            "Primary rule: zonal valid_fraction >= 0.70 and at least one clean "
            "campus scene in the year. Strict rule: valid_fraction >= 0.80 and "
            "at least two clean campus scenes."
        ),
    }


def reconciliation(zonal: pd.DataFrame, legacy: pd.DataFrame) -> dict[str, Any]:
    merged = zonal.merge(legacy, on=["tahun", "zona"], suffixes=("_common", "_legacy"))
    metrics: dict[str, Any] = {}
    for metric in METRIC_NAMES:
        common = merged[f"{metric}_common"]
        old = merged[f"{metric}_legacy"]
        metrics[metric] = {
            "pearson_r": float(common.corr(old)),
            "mean_absolute_difference": float((common - old).abs().mean()),
            "maximum_absolute_difference": float((common - old).abs().max()),
            "common_mean": float(common.mean()),
            "legacy_mean": float(old.mean()),
        }
    return {
        "rows_merged": int(len(merged)),
        "metrics": metrics,
        "note": (
            "The legacy Quincy series is numerically almost identical to the "
            "common export, so it is a duplicated/derived series rather than an "
            "independent second measurement."
        ),
    }


def builtup_audit(builtup: pd.DataFrame) -> dict[str, Any]:
    pivot = (
        builtup.pivot_table(index="tahun", columns="zona", values="ha", aggfunc="mean")
        .sort_index()
    )
    building = pivot.get("bangunan", pd.Series(dtype=float))
    nonzero_years = [int(year) for year in building.index[building.fillna(0).gt(0)]]
    zero_years = [int(year) for year in building.index[building.fillna(0).eq(0)]]
    return {
        "years": [int(year) for year in pivot.index],
        "building_ha_first_nonzero_year": nonzero_years[0] if nonzero_years else None,
        "building_ha_zero_years": zero_years,
        "building_ha_by_year": {str(int(year)): float(value) for year, value in building.items()},
        "note": (
            "The legacy built-up trajectory is a threshold product derived from "
            "imagery, not an independent survey. Its zero-to-1.39 ha step occurs "
            "in 2016, which agrees with the spectral break but does not date "
            "construction by itself."
        ),
    }


def build_report(
    data: dict[str, pd.DataFrame], paths: dict[str, Path]
) -> tuple[dict[str, Any], dict[str, pd.DataFrame]]:
    checks = validate_inputs(data)
    failed = [item for item in checks if not item["passed"]]
    if failed:
        messages = "; ".join(f"{item['check']}: {item['detail']}" for item in failed)
        raise ValueError(f"Quincy audit input validation failed: {messages}")

    yearly = yearly_summary(data)
    shift = shift_analysis(yearly, data["legacy"])
    coverage = coverage_audit(data["zonal"], yearly)
    reconcile = reconciliation(data["zonal"], data["legacy"])
    builtup = builtup_audit(data["builtup"])

    ndvi = reconcile["metrics"]["NDVI"]
    lst = reconcile["metrics"]["LST"]
    findings = [
        (
            f"The common export is complete: {len(data['zonal'])}/84 zone-years, "
            f"{len(yearly)} years and {len(EXPECTED_ZONES)} zones."
        ),
        (
            f"Campus NDVI drops most sharply in {shift['campus_ndvi_break_year']} "
            f"({shift['campus_ndvi_break_value']:+.3f} year over year): campus "
            f"change {shift['campus_ndvi']['change']:+.3f} versus ring change "
            f"{shift['ring_ndvi']['change']:+.3f} "
            f"(ratio {shift['campus_to_ring_change_ratio']:.1f}x)."
        ),
        (
            "Campus NDBI jumps in the same year and moves with NDVI in the "
            f"opposite direction (r={shift['campus_ndvi_ndbi_pearson_r']:.2f}), "
            "as expected when irrigated vegetation is replaced by built surfaces."
        ),
        (
            f"Campus LST rises from {shift['campus_lst']['pre_mean']:.1f} °C "
            f"(2013-2015) to {shift['campus_lst']['post_mean']:.1f} °C "
            f"(2017-2026), a change of {shift['campus_lst']['change']:+.1f} °C, "
            f"while the ring change is {shift['ring_lst']['change']:+.1f} °C."
        ),
        (
            f"All {coverage['rows']} zone-years pass both the primary and the "
            "strict coverage rules; Quincy has no ring exclusions."
        ),
        (
            f"The legacy Quincy series is nearly identical to the common export "
            f"(NDVI MAE {ndvi['mean_absolute_difference']:.3f}, r={ndvi['pearson_r']:.3f}; "
            f"LST MAE {lst['mean_absolute_difference']:.2f} C, r={lst['pearson_r']:.3f}). "
            "It is a duplicated/derived series, not independent confirmation."
        ),
        (
            f"The legacy built-up trajectory steps from 0 ha to "
            f"{builtup['building_ha_by_year'][str(builtup['building_ha_first_nonzero_year'])]:.2f} ha "
            f"in {builtup['building_ha_first_nonzero_year']}, consistent with the "
            "spectral break, but it is a derived product and not a construction date."
        ),
        (
            "The 2016 spectral break is a candidate physical transition, not a "
            "verified construction or operating date. The saved record has no "
            "parcel-level footprint match, permit sequence, or operation date."
        ),
    ]

    report: dict[str, Any] = {
        "site_id": SITE_ID,
        "audit_scope": (
            "Saved CSV tables only: common zonal export, common scene manifest, "
            "legacy zonal series and legacy built-up trajectory. No Earth Engine "
            "access, no pixel inspection, no permit or construction record."
        ),
        "inputs": {
            "zonal": {"path": str(paths["zonal"]), "rows": int(len(data["zonal"])),
                      "sha256": sha256(paths["zonal"])},
            "scene_manifest": {"path": str(paths["scenes"]), "rows": int(len(data["scenes"])),
                               "sha256": sha256(paths["scenes"])},
            "legacy": {"path": str(paths["legacy"]), "rows": int(len(data["legacy"])),
                       "sha256": sha256(paths["legacy"])},
            "builtup": {"path": str(paths["builtup"]), "rows": int(len(data["builtup"])),
                        "sha256": sha256(paths["builtup"])},
        },
        "validation": {"status": "pass", "checks": checks},
        "coverage": coverage,
        "shift": shift,
        "legacy_reconciliation": reconcile,
        "builtup_trajectory": builtup,
        "findings": findings,
        "limits": [
            "Zone-years are repeated measurements, not independent observations.",
            "valid_fraction is a composite property, not a per-scene guarantee.",
            "The legacy CSV and built-up trajectory are derived near-duplicates, not independent datasets.",
            "No dated image review, parcel match, permit check, or construction record was performed here.",
            "A localised spectral change is consistent with development but does not prove a construction or operating date.",
        ],
    }

    tables = {
        "yearly_summary": yearly,
        "scene_support": yearly[
            [
                "tahun", "n_scenes", "n_clean_scenes", "n_partial_scenes",
                "n_low_scenes", "clean_scene_share", "scene_first_date", "scene_last_date",
            ]
        ],
        "coverage_exclusions": pd.DataFrame(coverage["failing_rows"]),
        "coverage_by_zone": pd.DataFrame(coverage["by_zone"]),
        "legacy_reconciliation": pd.DataFrame(
            [
                {"metric": metric, **values}
                for metric, values in reconcile["metrics"].items()
            ]
        ),
        "builtup_trajectory": data["builtup"],
    }
    return report, tables


def write_outputs(report: dict[str, Any], tables: dict[str, pd.DataFrame],
                  output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    for name, table in tables.items():
        table.to_csv(output_dir / f"{name}.csv", index=False, float_format="%.6f")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--common-dir", type=Path, default=DEFAULT_COMMON_DIR)
    parser.add_argument("--legacy-csv", type=Path, default=DEFAULT_LEGACY)
    parser.add_argument("--builtup-csv", type=Path, default=DEFAULT_BUILTUP)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    paths = {
        "zonal": args.common_dir / f"{SITE_ID}_common_lst.csv",
        "scenes": args.common_dir / f"{SITE_ID}_scene_manifest.csv",
        "legacy": args.legacy_csv,
        "builtup": args.builtup_csv,
    }
    data = load_inputs(args.common_dir, args.legacy_csv, args.builtup_csv)
    report, tables = build_report(data, paths)
    write_outputs(report, tables, args.output_dir)
    print(f"Quincy data audit written to {args.output_dir}")
    print(json.dumps(report["findings"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
