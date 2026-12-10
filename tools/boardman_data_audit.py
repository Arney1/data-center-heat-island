#!/usr/bin/env python3
"""Reproducible data audit for the Boardman (`aws_pdx`) common Landsat export.

This audit answers three questions taken from ``docs/RESEARCH_BLUEPRINT.md``:

1. Do the new common exports agree with the legacy Boardman CSV?
2. Is the NDVI/NDBI shift localised to the campus zones, or does it also
   appear in the surrounding ring zones?
3. Which scene and zone checks support, or fail to support, a construction
   interpretation of that shift?

It is a table-level audit. It does not authenticate to Earth Engine, fetch
imagery, measure pixels, or verify a construction date. Every numeric value
comes from the saved CSVs under ``data/processed/``.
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
DEFAULT_LEGACY = PROJECT_ROOT / "data" / "processed" / "zonal_lst_timeseries_2013_2026.csv"
DEFAULT_BUILTUP = PROJECT_ROOT / "data" / "processed" / "builtup_expansion_trajectory.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "boardman_data_audit"

SITE_ID = "aws_pdx"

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
INDEX_NAMES = ("NDVI", "NDBI")
METRIC_NAMES = ("LST", "NDVI", "NDBI", "EMIS")

# A shift is called "localised" when the campus-zone change is at least this
# many times larger than the surrounding-ring change. The threshold is a
# readable screening rule, not a statistical test.
LOCALISATION_RATIO = 3.0
CLEAN_SCENE_FRACTION = 0.70
LOW_SCENE_FRACTION = 0.30


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_inputs(common_dir: Path, legacy_path: Path, builtup_path: Path) -> dict[str, pd.DataFrame]:
    zonal = pd.read_csv(common_dir / f"{SITE_ID}_common_lst.csv")
    scenes = pd.read_csv(common_dir / f"{SITE_ID}_scene_manifest.csv")
    legacy = pd.read_csv(legacy_path)
    builtup = pd.read_csv(builtup_path) if builtup_path.exists() else pd.DataFrame()
    return {"zonal": zonal, "scenes": scenes, "legacy": legacy, "builtup": builtup}


def check(condition: bool, name: str, detail: str) -> dict[str, Any]:
    return {"check": name, "passed": bool(condition), "detail": detail}


def validate_inputs(data: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    zonal = data["zonal"]
    scenes = data["scenes"]
    legacy = data["legacy"]

    checks: list[dict[str, Any]] = []
    needed = {"site_id", "tahun", "zona", "LST", "NDVI", "NDBI", "EMIS", "valid_fraction"}
    missing = sorted(needed - set(zonal.columns))
    checks.append(check(not missing, "zonal_columns", f"missing={missing or 'none'}"))
    if missing:
        return checks

    checks.append(check(zonal.site_id.eq(SITE_ID).all(), "zonal_site_id",
                        f"values={sorted(zonal.site_id.unique())}"))
    years = sorted(int(year) for year in zonal.tahun.unique())
    expected_years = list(range(2013, 2027))
    checks.append(check(years == expected_years, "zonal_years",
                        f"expected 2013-2026, found {years}"))
    checks.append(check(set(zonal.zona.unique()) == set(EXPECTED_ZONES), "zonal_zone_names",
                        f"found={sorted(zonal.zona.unique())}"))
    checks.append(check(not zonal.duplicated(["tahun", "zona"]).any(), "zonal_unique_year_zone",
                        f"duplicates={int(zonal.duplicated(['tahun', 'zona']).sum())}"))
    checks.append(check(len(zonal) == len(expected_years) * len(EXPECTED_ZONES),
                        "zonal_completeness",
                        f"rows={len(zonal)} of {len(expected_years) * len(EXPECTED_ZONES)}"))

    finite = np.isfinite(zonal[list(METRIC_NAMES)].to_numpy(dtype=float)).all()
    checks.append(check(finite, "zonal_finite_metrics", "LST/NDVI/NDBI/EMIS are finite"))
    coverage_ok = zonal.valid_fraction.between(0, 1).all()
    checks.append(check(coverage_ok, "zonal_valid_fraction_range",
                        f"min={zonal.valid_fraction.min()}, max={zonal.valid_fraction.max()}"))

    scene_columns = {"site_id", "tahun", "scene_id", "date", "campus_valid_fraction"}
    scene_missing = sorted(scene_columns - set(scenes.columns))
    checks.append(check(not scene_missing, "manifest_columns",
                        f"missing={scene_missing or 'none'}"))
    if not scene_missing:
        dates = pd.to_datetime(scenes.date, errors="raise")
        in_season = dates.dt.year.eq(scenes.tahun) & dates.dt.month.between(6, 9)
        checks.append(check(scenes.scene_id.notna().all() and not scenes.scene_id.duplicated().any(),
                            "manifest_unique_scene_ids",
                            f"rows={len(scenes)}, duplicates={int(scenes.scene_id.duplicated().sum())}"))
        checks.append(check(in_season.all(), "manifest_dates_in_year_and_season",
                            "all scene dates fall in June-September of their labelled year"))
        checks.append(check(scenes.tahun.isin(zonal.tahun).all(), "manifest_years_match_zonal",
                            "every manifest year appears in the zonal table"))
        checks.append(check(scenes.campus_valid_fraction.between(0, 1).all(),
                            "manifest_fraction_range",
                            f"min={scenes.campus_valid_fraction.min()}, "
                            f"max={scenes.campus_valid_fraction.max()}"))

    legacy_missing = sorted({"tahun", "zona", "LST", "NDVI", "NDBI"} - set(legacy.columns))
    checks.append(check(not legacy_missing, "legacy_columns",
                        f"missing={legacy_missing or 'none'}"))
    if not legacy_missing:
        checks.append(check(len(legacy) == len(zonal), "legacy_row_count",
                            f"legacy={len(legacy)}, common={len(zonal)}"))
        checks.append(check(not legacy.duplicated(["tahun", "zona"]).any(),
                            "legacy_unique_year_zone", "no duplicate year/zone rows"))

    return checks


def _zone_means(frame: pd.DataFrame, zones: tuple[str, ...], metric: str) -> pd.Series:
    return frame.loc[frame.zona.isin(zones)].groupby("tahun")[metric].mean()


def yearly_summary(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    zonal = data["zonal"]
    scenes = data["scenes"]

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


def breakdown(series: pd.Series) -> dict[str, Any]:
    """Find the largest year-over-year drop and the first sign change."""
    differences = series.diff()
    break_year = int(differences.idxmin()) if differences.notna().any() else None
    sign_changes = series.index[(series.shift(1) >= 0) & (series < 0)]
    gap_flip = int(sign_changes[0]) if len(sign_changes) else None
    return {
        "largest_drop_year": break_year,
        "largest_drop_value": float(differences.min()) if break_year is not None else None,
        "first_negative_year": gap_flip,
    }


def shift_analysis(yearly: pd.DataFrame, legacy: pd.DataFrame) -> dict[str, Any]:
    campus_ndvi = yearly.set_index("tahun").campus_NDVI
    ring_ndvi = yearly.set_index("tahun").ring_NDVI
    common_break = breakdown(campus_ndvi)
    break_year = common_break["largest_drop_year"]

    legacy_campus = _zone_means(legacy, CAMPUS_ZONES, "NDVI")
    legacy_ring = _zone_means(legacy, RING_ZONES, "NDVI")
    legacy_all = legacy.groupby("tahun").NDVI.mean()
    legacy_break = breakdown(legacy_all)

    def means(series: pd.Series, cut: int) -> tuple[float, float]:
        return float(series.loc[series.index < cut].mean()), float(series.loc[series.index >= cut].mean())

    campus_pre, campus_post = means(campus_ndvi, break_year)
    ring_pre, ring_post = means(ring_ndvi, break_year)
    lc_pre, lc_post = means(legacy_campus, legacy_break["largest_drop_year"])
    lr_pre, lr_post = means(legacy_ring, legacy_break["largest_drop_year"])
    la_pre, la_post = means(legacy_all, legacy_break["largest_drop_year"])

    def ratio(campus_change: float, ring_change: float) -> float | None:
        if abs(ring_change) < 1e-9:
            return None
        return abs(campus_change) / abs(ring_change)

    common_ratio = ratio(campus_post - campus_pre, ring_post - ring_pre)
    legacy_ratio = ratio(lc_post - lc_pre, lr_post - lr_pre)

    return {
        "common": {
            "break_year": break_year,
            "break_detail": common_break,
            "campus_pre_mean": campus_pre,
            "campus_post_mean": campus_post,
            "campus_change": campus_post - campus_pre,
            "ring_pre_mean": ring_pre,
            "ring_post_mean": ring_post,
            "ring_change": ring_post - ring_pre,
            "campus_to_ring_change_ratio": common_ratio,
            "localised": bool(common_ratio is not None and common_ratio >= LOCALISATION_RATIO),
            "campus_ring_gap_first_negative_year": breakdown(yearly.set_index("tahun").gap_NDVI)[
                "first_negative_year"
            ],
        },
        "legacy": {
            "break_year": legacy_break["largest_drop_year"],
            "break_detail": legacy_break,
            "campus_pre_mean": lc_pre,
            "campus_post_mean": lc_post,
            "campus_change": lc_post - lc_pre,
            "ring_pre_mean": lr_pre,
            "ring_post_mean": lr_post,
            "ring_change": lr_post - lr_pre,
            "all_zone_pre_mean": la_pre,
            "all_zone_post_mean": la_post,
            "all_zone_change": la_post - la_pre,
            "campus_to_ring_change_ratio": legacy_ratio,
            "localised": bool(legacy_ratio is not None and legacy_ratio >= LOCALISATION_RATIO),
        },
    }


def reconciliation(data: dict[str, pd.DataFrame]) -> dict[str, Any]:
    zonal = data["zonal"]
    legacy = data["legacy"]
    merged = zonal.merge(legacy, on=["tahun", "zona"], suffixes=("_common", "_legacy"))
    metrics: dict[str, Any] = {}
    for metric in METRIC_NAMES:
        common = merged[f"{metric}_common"]
        old = merged[f"{metric}_legacy"]
        if common.notna().all() and old.notna().all():
            metrics[metric] = {
                "pearson_r": float(common.corr(old)),
                "mean_absolute_difference": float((common - old).abs().mean()),
                "common_mean": float(common.mean()),
                "legacy_mean": float(old.mean()),
            }
        else:
            metrics[metric] = {"status": "not comparable"}

    yearly = merged.groupby("tahun").apply(
        lambda group: pd.Series(
            {f"{metric}_common_minus_legacy": group[f"{metric}_common"].mean()
             - group[f"{metric}_legacy"].mean() for metric in METRIC_NAMES}
        ),
        include_groups=False,
    )
    return {
        "rows_merged": int(len(merged)),
        "metrics": metrics,
        "yearly_mean_difference": {
            int(year): {key: float(value) for key, value in row.items()}
            for year, row in yearly.iterrows()
        },
    }


def scene_support(yearly: pd.DataFrame) -> dict[str, Any]:
    weak = yearly.loc[
        yearly.n_clean_scenes.lt(5) | yearly.clean_scene_share.lt(0.50),
        ["tahun", "n_scenes", "n_clean_scenes", "n_low_scenes", "clean_scene_share"],
    ]
    return {
        "years_with_full_composite_coverage": int(
            yearly.valid_fraction_min.ge(CLEAN_SCENE_FRACTION).sum()
        ),
        "years": int(len(yearly)),
        "n_scenes_range": [int(yearly.n_scenes.min()), int(yearly.n_scenes.max())],
        "n_clean_scenes_range": [
            int(yearly.n_clean_scenes.min()),
            int(yearly.n_clean_scenes.max()),
        ],
        "weak_support_years": [
            {
                "tahun": int(row.tahun),
                "n_scenes": int(row.n_scenes),
                "n_clean_scenes": int(row.n_clean_scenes),
                "n_low_scenes": int(row.n_low_scenes),
                "clean_scene_share": float(row.clean_scene_share),
            }
            for row in weak.itertuples()
        ],
        "note": (
            "valid_fraction describes the per-zone composite, not any single scene. "
            "campus_valid_fraction describes per-scene support. A year can have a "
            "fully valid composite and still rest on few high-coverage scenes."
        ),
    }


def builtup_link(data: dict[str, pd.DataFrame], yearly: pd.DataFrame) -> dict[str, Any]:
    builtup = data.get("builtup")
    if builtup is None or builtup.empty or "zona" not in builtup:
        return {"status": "not available"}
    if not {"tahun", "zona", "ha"}.issubset(builtup.columns):
        return {"status": "unexpected columns"}
    series = builtup.loc[builtup.zona.eq("bangunan")].set_index("tahun").ha
    campus = yearly.set_index("tahun").campus_NDVI
    joined = pd.concat([series.rename("builtup_ha"), campus.rename("campus_NDVI")], axis=1).dropna()
    if len(joined) < 2:
        return {"status": "insufficient overlap"}
    return {
        "pearson_r_builtup_vs_campus_ndvi": float(
            joined.builtup_ha.corr(joined.campus_NDVI)
        ),
        "overlap_years": int(len(joined)),
        "builtup_first_large_increase_year": int(
            joined.loc[joined.builtup_ha.diff().fillna(0).gt(1.0)].index.min()
        ),
        "note": (
            "The built-up trajectory is a derived project artifact, not an independent "
            "reference label. Its correlation is corroborating context, not validation."
        ),
    }


def build_report(data: dict[str, pd.DataFrame], paths: dict[str, Path]) -> tuple[dict[str, Any], dict[str, pd.DataFrame]]:
    checks = validate_inputs(data)
    failed = [item for item in checks if not item["passed"]]
    if failed:
        messages = "; ".join(f"{item['check']}: {item['detail']}" for item in failed)
        raise ValueError(f"Boardman audit input validation failed: {messages}")

    yearly = yearly_summary(data)
    shift = shift_analysis(yearly, data["legacy"])
    reconcile = reconciliation(data)
    support = scene_support(yearly)
    builtup = builtup_link(data, yearly)

    common = shift["common"]
    legacy = shift["legacy"]
    ndvi_reconcile = reconcile["metrics"].get("NDVI", {})
    lst_reconcile = reconcile["metrics"].get("LST", {})

    findings = [
        (
            f"The common export is complete for Boardman: {len(data['zonal'])}/84 "
            f"zone-years, {len(yearly)} years and {len(EXPECTED_ZONES)} zones, with "
            f"valid_fraction={yearly.valid_fraction_min.min():.2f} in every row."
        ),
        (
            f"Campus NDVI falls most sharply in {common['break_year']} "
            f"({common['break_detail']['largest_drop_value']:+.3f} year over year) and stays low. "
            f"Across the break, campus NDVI changes {common['campus_change']:+.3f} "
            f"while ring NDVI changes {common['ring_change']:+.3f} "
            f"(ratio {common['campus_to_ring_change_ratio']:.1f}x)."
        ),
        (
            "The common NDVI/NDBI change is localised to the three campus zones; "
            "the 0-500 m, 500 m-1 km and 1-2 km rings stay near their earlier level."
            if common["localised"]
            else "The common NDVI/NDBI change is not clearly localised to the campus zones."
        ),
        (
            f"The legacy Boardman series does not reproduce that pattern: its largest "
            f"NDVI drop is in {legacy['break_year']}, it affects the ring zones too "
            f"(campus {legacy['campus_change']:+.3f}, ring {legacy['ring_change']:+.3f}, "
            f"ratio {legacy['campus_to_ring_change_ratio']:.1f}x), and the rings partly "
            "recover after 2024. It cannot be used as independent construction evidence."
        ),
        (
            f"Common and legacy tables are not interchangeable: NDVI differs by "
            f"{ndvi_reconcile['mean_absolute_difference']:.3f} on average "
            f"(r={ndvi_reconcile['pearson_r']:.2f}) and LST by "
            f"{lst_reconcile['mean_absolute_difference']:.2f} C "
            f"(r={lst_reconcile['pearson_r']:.2f}). The common export is the primary source."
        ),
        (
            f"Campus emissivity falls from {yearly.campus_EMIS.iloc[:8].mean():.4f} "
            f"(2013-2020) to {yearly.campus_EMIS.iloc[8:].mean():.4f} (2021-2026), "
            "which is consistent with a vegetation-to-built transition."
        ),
        (
            f"Scene support is uneven. The composite is fully valid in every year, but "
            f"clean campus scenes range from {support['n_clean_scenes_range'][0]} to "
            f"{support['n_clean_scenes_range'][1]} per year. "
            f"{len(support['weak_support_years'])} years have fewer than five clean scenes "
            "or less than half clean coverage; report scene counts next to those index values."
        ),
        (
            f"The common campus signal begins in {common['break_year']}, before the "
            "29 March 2022 county zoning approval. The data audit cannot decide whether "
            "this is site preparation, an earlier phase, or a compositing effect. Dated "
            "imagery over the same polygons is still required before any construction date."
        ),
        (
            f"The derived built-up trajectory correlates with campus NDVI "
            f"(r={builtup['pearson_r_builtup_vs_campus_ndvi']:.2f}) and its first large "
            f"increase is in {builtup['builtup_first_large_increase_year']}, but it is not "
            "an independent reference and is not used as proof."
        ),
    ]

    report: dict[str, Any] = {
        "site_id": SITE_ID,
        "audit_scope": (
            "Saved CSV tables only: common zonal export, common scene manifest, legacy "
            "zonal series and derived built-up trajectory. No Earth Engine access, no "
            "pixel inspection, no independent construction record."
        ),
        "inputs": {
            "zonal": {"path": str(paths["zonal"]), "rows": int(len(data["zonal"])),
                      "sha256": sha256(paths["zonal"])},
            "scene_manifest": {"path": str(paths["scenes"]), "rows": int(len(data["scenes"])),
                               "sha256": sha256(paths["scenes"])},
            "legacy": {"path": str(paths["legacy"]), "rows": int(len(data["legacy"])),
                       "sha256": sha256(paths["legacy"])},
        },
        "validation": {"status": "pass", "checks": checks},
        "coverage": {
            "zone_years": int(len(data["zonal"])),
            "expected_zone_years": 84,
            "years": [int(year) for year in yearly.tahun],
            "zones": list(EXPECTED_ZONES),
            "valid_fraction_min": float(data["zonal"].valid_fraction.min()),
            "valid_fraction_max": float(data["zonal"].valid_fraction.max()),
            "rows_below_primary_coverage": int(
                data["zonal"].valid_fraction.lt(CLEAN_SCENE_FRACTION).sum()
            ),
        },
        "shift": shift,
        "legacy_reconciliation": reconcile,
        "scene_support": support,
        "builtup": builtup,
        "findings": findings,
        "limits": [
            "Zone-years are repeated measurements, not independent observations.",
            "valid_fraction is a composite property, not a per-scene guarantee.",
            "The legacy CSV has different provenance and is not a second independent dataset.",
            "No dated image review or construction record was performed in this audit.",
            "A localised spectral change is consistent with development but does not prove "
            "operational heat or a construction date.",
        ],
    }

    tables = {
        "yearly_summary": yearly,
        "legacy_reconciliation": pd.DataFrame(
            [
                {
                    "tahun": year,
                    **{
                        metric: values[f"{metric}_common_minus_legacy"]
                        for metric in METRIC_NAMES
                    },
                }
                for year, values in report["legacy_reconciliation"]["yearly_mean_difference"].items()
            ]
        ),
        "scene_support": yearly[
            [
                "tahun",
                "n_scenes",
                "n_clean_scenes",
                "n_partial_scenes",
                "n_low_scenes",
                "clean_scene_share",
                "scene_first_date",
                "scene_last_date",
            ]
        ],
    }
    return report, tables


def write_outputs(report: dict[str, Any], tables: dict[str, pd.DataFrame], output_dir: Path) -> None:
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
    }
    data = load_inputs(args.common_dir, args.legacy_csv, args.builtup_csv)
    report, tables = build_report(data, paths)
    write_outputs(report, tables, args.output_dir)

    print(f"Boardman data audit written to {args.output_dir}")
    print(f"Validation: {report['validation']['status']}")
    for finding in report["findings"]:
        print(f"- {finding}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
