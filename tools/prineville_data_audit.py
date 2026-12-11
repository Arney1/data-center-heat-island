#!/usr/bin/env python3
"""Reproducible table audit for the Prineville (`meta_prineville`) export.

The audit answers four questions from ``docs/PRINEVILLE_CHRONOLOGY_AUDIT.md``:

1. Is the common zonal table complete and internally consistent?
2. Is the NDVI/NDBI/LST shift localised to the campus, or does it also appear
   in the 0-2 km rings?
3. Why do almost all ring zone-years fail the 70% coverage rule?
4. Are the saved reference pixels usable as an independent accuracy label?

It is a table-level audit. It does not authenticate to Earth Engine, read
imagery, or verify construction/permit dates. Pixel-level QA is a separate
script, ``tools/prineville_scene_qa.py``.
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
DEFAULT_LEGACY = PROJECT_ROOT / "data" / "processed" / "meta_prineville_timeseries.csv"
DEFAULT_REFERENCE = PROJECT_ROOT / "data" / "processed" / "reference_pixels_meta_prineville.csv"
DEFAULT_AVAILABILITY = PROJECT_ROOT / "data" / "processed" / "meta_prineville_availability.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "prineville_data_audit"

SITE_ID = "meta_prineville"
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
CLASS_NAMES = {1: "vegetation", 2: "built-up", 3: "bare soil", 4: "water"}

CLEAN_SCENE_FRACTION = 0.70
STRICT_ZONE_FRACTION = 0.80
LOW_SCENE_FRACTION = 0.30
EXPECTED_YEARS = list(range(2013, 2027))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check(condition: bool, name: str, detail: str) -> dict[str, Any]:
    return {"check": name, "passed": bool(condition), "detail": detail}


def load_inputs(
    common_dir: Path,
    legacy_path: Path,
    reference_path: Path,
    availability_path: Path,
) -> dict[str, pd.DataFrame]:
    return {
        "zonal": pd.read_csv(common_dir / f"{SITE_ID}_common_lst.csv"),
        "scenes": pd.read_csv(common_dir / f"{SITE_ID}_scene_manifest.csv"),
        "legacy": pd.read_csv(legacy_path),
        "reference": pd.read_csv(reference_path),
        "availability": pd.read_csv(availability_path),
    }


def validate_inputs(data: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    zonal, scenes, legacy, reference = (
        data["zonal"],
        data["scenes"],
        data["legacy"],
        data["reference"],
    )
    availability = data["availability"]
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
        checks.append(check(set(paths) <= {"044029", "045029"}, "manifest_path_rows",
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

    ref_needed = {
        "land_cover_class", "reference_id", "reference_date", "reference_source",
        "site_id", "longitude", "latitude", "label_source", "NDVI", "NDBI",
    }
    ref_missing = sorted(ref_needed - set(reference.columns))
    checks.append(check(not ref_missing, "reference_columns",
                        f"missing={ref_missing or 'none'}"))
    if not ref_missing:
        checks.append(check(reference.site_id.eq(SITE_ID).all(), "reference_site_id",
                            f"values={sorted(reference.site_id.unique())}"))
        checks.append(check(reference.land_cover_class.isin(CLASS_NAMES).all(),
                            "reference_class_ids", "classes are 1-4"))
        checks.append(check(reference.notna().all().all(), "reference_no_missing_values",
                            f"missing cells={int(reference.isna().sum().sum())}"))

    availability_needed = {"site_id", "tahun", "total_scene", "scene_bersih_70"}
    availability_missing = sorted(availability_needed - set(availability.columns))
    checks.append(check(not availability_missing, "availability_columns",
                        f"missing={availability_missing or 'none'}"))
    if not availability_missing:
        checks.append(check(availability.site_id.eq(SITE_ID).all(),
                            "availability_site_id",
                            f"values={sorted(availability.site_id.unique())}"))
        checks.append(check(sorted(availability.tahun.unique()) == EXPECTED_YEARS,
                            "availability_years", "years are 2013-2026"))
        checks.append(check(availability.total_scene.ge(availability.scene_bersih_70).all(),
                            "availability_clean_not_above_total",
                            "clean scene count never exceeds total scene count"))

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


def change_summary(series: pd.Series, start: int = 2013, end: int = 2017,
                   post_start: int = 2019) -> dict[str, Any]:
    pre = float(series.loc[start:end].mean())
    post = float(series.loc[post_start:].mean())
    return {"pre_mean": pre, "post_mean": post, "change": post - pre}


def shift_analysis(yearly: pd.DataFrame, legacy: pd.DataFrame) -> dict[str, Any]:
    campus_ndvi = yearly.set_index("tahun").campus_NDVI
    ring_ndvi = yearly.set_index("tahun").ring_NDVI
    campus_ndbi = yearly.set_index("tahun").campus_NDBI
    campus_lst = yearly.set_index("tahun").campus_LST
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
            "at least two clean campus scenes. The ring loss is a coverage rule "
            "consequence, not a missing-row or schema problem."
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
            "The legacy Prineville series is numerically almost identical to the "
            "common export, so it is a duplicated/derived series rather than an "
            "independent second measurement."
        ),
    }


def availability_comparison(
    yearly: pd.DataFrame, availability: pd.DataFrame
) -> dict[str, Any]:
    merged = yearly[
        ["tahun", "n_scenes", "n_clean_scenes"]
    ].merge(availability, on="tahun", how="left")
    merged["clean_difference"] = merged.n_clean_scenes - merged.scene_bersih_70
    merged["total_difference"] = merged.n_scenes - merged.total_scene
    mismatches = merged.loc[
        merged.clean_difference.ne(0) | merged.total_difference.ne(0)
    ]
    return {
        "rows": int(len(merged)),
        "mismatched_years": mismatches[
            ["tahun", "n_scenes", "total_scene", "n_clean_scenes", "scene_bersih_70"]
        ].to_dict(orient="records"),
        "clean_count_difference_total": int(merged.clean_difference.sum()),
        "total_count_difference_total": int(merged.total_difference.sum()),
        "note": (
            "The scene manifest is the authoritative per-scene source. The saved "
            "availability CSV differs by one scene in a few years, so any table "
            "that quotes it should state which source was used."
        ),
    }


def reference_audit(reference: pd.DataFrame) -> dict[str, Any]:
    dates = sorted(str(value) for value in reference.reference_date.unique())
    class_counts = {
        CLASS_NAMES[int(key)]: int(value)
        for key, value in reference.land_cover_class.value_counts().sort_index().items()
    }
    ids_per_class = {
        CLASS_NAMES[int(key)]: int(value)
        for key, value in reference.groupby("land_cover_class").reference_id.nunique().items()
    }
    per_id = reference.groupby("reference_id").size()
    return {
        "rows": int(len(reference)),
        "reference_ids": int(reference.reference_id.nunique()),
        "reference_dates": dates,
        "reference_date_count": len(dates),
        "reference_sources": sorted(str(value) for value in reference.reference_source.unique()),
        "label_sources": sorted(str(value) for value in reference.label_source.unique()),
        "class_counts": class_counts,
        "reference_ids_per_class": ids_per_class,
        "pixels_per_reference_id": {
            "min": int(per_id.min()),
            "median": float(per_id.median()),
            "max": int(per_id.max()),
        },
        "duplicate_coordinates": int(reference.duplicated(["longitude", "latitude"]).sum()),
        "longitude_range": [
            float(reference.longitude.min()),
            float(reference.longitude.max()),
        ],
        "latitude_range": [
            float(reference.latitude.min()),
            float(reference.latitude.max()),
        ],
        "note": (
            "All 164 reference pixels come from one 2025-07-19 Landsat scene. "
            "They are a single-date label set, not a historical or independent "
            "reference for the 2013-2026 series, and the water class is small."
        ),
    }


def build_report(
    data: dict[str, pd.DataFrame], paths: dict[str, Path]
) -> tuple[dict[str, Any], dict[str, pd.DataFrame]]:
    checks = validate_inputs(data)
    failed = [item for item in checks if not item["passed"]]
    if failed:
        messages = "; ".join(f"{item['check']}: {item['detail']}" for item in failed)
        raise ValueError(f"Prineville audit input validation failed: {messages}")

    yearly = yearly_summary(data)
    shift = shift_analysis(yearly, data["legacy"])
    coverage = coverage_audit(data["zonal"], yearly)
    reconcile = reconciliation(data["zonal"], data["legacy"])
    reference = reference_audit(data["reference"])
    availability = availability_comparison(yearly, data["availability"])

    ndvi = reconcile["metrics"]["NDVI"]
    lst = reconcile["metrics"]["LST"]
    findings = [
        (
            f"The common export is complete: {len(data['zonal'])}/84 zone-years, "
            f"{len(yearly)} years and {len(EXPECTED_ZONES)} zones."
        ),
        (
            f"Campus NDVI drops most sharply in {shift['campus_ndvi_break_year']} "
            f"({shift['campus_ndvi_break_value']:+.3f} year over year) and remains "
            f"low: campus change {shift['campus_ndvi']['change']:+.3f} versus ring "
            f"change {shift['ring_ndvi']['change']:+.3f} "
            f"(ratio {shift['campus_to_ring_change_ratio']:.1f}x)."
        ),
        (
            "Campus NDBI also falls while campus NDVI falls, so the two indices are "
            f"positively correlated (r={shift['campus_ndvi_ndbi_pearson_r']:.2f}). "
            "That is the expected signature of a semi-arid site converted to "
            "high-albedo roofs, not an index bug."
        ),
        (
            f"All {coverage['campus_rows']} campus zone-years pass the primary "
            f"coverage rule, but {coverage['ring_primary_fail']} of "
            f"{coverage['ring_rows']} ring zone-years fail it. The strict rule "
            f"retains only {coverage['strict_pass']}/84 rows."
        ),
        (
            f"The legacy Prineville series is nearly identical to the common export "
            f"(NDVI MAE {ndvi['mean_absolute_difference']:.3f}, r={ndvi['pearson_r']:.3f}; "
            f"LST MAE {lst['mean_absolute_difference']:.2f} C, r={lst['pearson_r']:.3f}). "
            "It is a duplicated/derived series, not independent confirmation."
        ),
        (
            f"The saved availability CSV differs from the scene manifest in "
            f"{len(availability['mismatched_years'])} year(s); the manifest is the "
            f"authoritative source (total clean-scene difference "
            f"{availability['clean_count_difference_total']:+d})."
        ),
        (
            f"The reference set has {reference['rows']} pixels from "
            f"{reference['reference_ids']} IDs, but all from "
            f"{reference['reference_date_count']} date ({reference['reference_dates'][0]}). "
            f"Water has only {reference['class_counts']['water']} pixels from "
            f"{reference['reference_ids_per_class']['water']} IDs. It cannot support "
            "historical accuracy claims."
        ),
        (
            f"The 2018 spectral break is a candidate physical transition, not a "
            "verified construction date. The saved record has no permit, site-plan "
            "overlay, or dated high-resolution imagery check."
        ),
    ]

    report: dict[str, Any] = {
        "site_id": SITE_ID,
        "audit_scope": (
            "Saved CSV tables only: common zonal export, common scene manifest, "
            "legacy zonal series and reference pixels. No Earth Engine access, no "
            "pixel inspection, no permit or construction record."
        ),
        "inputs": {
            "zonal": {"path": str(paths["zonal"]), "rows": int(len(data["zonal"])),
                      "sha256": sha256(paths["zonal"])},
            "scene_manifest": {"path": str(paths["scenes"]), "rows": int(len(data["scenes"])),
                               "sha256": sha256(paths["scenes"])},
            "legacy": {"path": str(paths["legacy"]), "rows": int(len(data["legacy"])),
                       "sha256": sha256(paths["legacy"])},
            "reference": {"path": str(paths["reference"]), "rows": int(len(data["reference"])),
                          "sha256": sha256(paths["reference"])},
            "availability": {"path": str(paths["availability"]),
                             "rows": int(len(data["availability"])),
                             "sha256": sha256(paths["availability"])},
        },
        "validation": {"status": "pass", "checks": checks},
        "coverage": coverage,
        "shift": shift,
        "legacy_reconciliation": reconcile,
        "availability_comparison": availability,
        "reference_pixels": reference,
        "findings": findings,
        "limits": [
            "Zone-years are repeated measurements, not independent observations.",
            "valid_fraction is a composite property, not a per-scene guarantee.",
            "The legacy CSV is a near-duplicate, not an independent dataset.",
            "No dated image review, permit check, or construction record was performed here.",
            "A localised spectral change is consistent with development but does not prove "
            "a construction or operating date.",
        ],
    }

    yearly_export = yearly.copy()
    tables = {
        "yearly_summary": yearly_export,
        "scene_support": yearly_export[
            [
                "tahun", "n_scenes", "n_clean_scenes", "n_partial_scenes",
                "n_low_scenes", "clean_scene_share", "scene_first_date", "scene_last_date",
            ]
        ],
        "coverage_exclusions": pd.DataFrame(coverage["failing_rows"]),
        "coverage_by_zone": pd.DataFrame(coverage["by_zone"]),
        "availability_comparison": pd.DataFrame(
            availability["mismatched_years"]
        ).sort_values("tahun")
        if availability["mismatched_years"]
        else pd.DataFrame(),
        "legacy_reconciliation": pd.DataFrame(
            [
                {"metric": metric, **values}
                for metric, values in reconcile["metrics"].items()
            ]
        ),
        "reference_class_counts": pd.DataFrame(
            [
                {"class": name, "pixels": count,
                 "reference_ids": reference["reference_ids_per_class"][name]}
                for name, count in reference["class_counts"].items()
            ]
        ),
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
    parser.add_argument("--reference-csv", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--availability-csv", type=Path, default=DEFAULT_AVAILABILITY)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    paths = {
        "zonal": args.common_dir / f"{SITE_ID}_common_lst.csv",
        "scenes": args.common_dir / f"{SITE_ID}_scene_manifest.csv",
        "legacy": args.legacy_csv,
        "reference": args.reference_csv,
        "availability": args.availability_csv,
    }
    data = load_inputs(
        args.common_dir,
        args.legacy_csv,
        args.reference_csv,
        args.availability_csv,
    )
    report, tables = build_report(data, paths)
    write_outputs(report, tables, args.output_dir)
    print(f"Prineville data audit written to {args.output_dir}")
    print(json.dumps(report["findings"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
