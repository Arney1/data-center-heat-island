#!/usr/bin/env python3
"""Sample every clean Boardman scene in selected years.

The chronology audit uses one low-cloud scene per year. The 2023 and 2024
manifests are thin, so this companion check reads *all* scenes that the saved
manifest marks as clean (campus valid fraction >= 0.70) and reports the
per-scene spread of campus NDVI/NDBI/LST.

It reuses the public-archive readers in ``boardman_scene_qa.py`` and needs
network access to the Microsoft Planetary Computer STAC/COG endpoints. Run:

    python tools/boardman_scene_replicates.py

Outputs (under ``data/processed/boardman_scene_qa/``):

* ``scene_replicates.csv`` -- one row per clean manifest scene
* ``scene_replicates_summary.json`` -- per-year count and spread
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

import boardman_scene_qa as qa  # noqa: E402

DEFAULT_YEARS = (2020, 2021, 2022, 2023, 2024)


def scene_metrics(
    item: dict, zones: dict, bounds: tuple[float, float, float, float]
) -> dict[str, float]:
    data, transform, crs = qa.read_assets(item, bounds, qa.ASSETS)
    scene_zones = qa.zones_for_crs(zones, crs)
    layers = qa.masks_and_indices(data)
    metrics = qa.zonal_metrics(layers, scene_zones, transform)
    campus = metrics["0_tapak_penuh"]
    ring_values = [metrics[zone] for zone in qa.RING_ZONES if zone in metrics]
    return {
        "computed_fraction": campus["valid_fraction"],
        "campus_ndvi": campus["ndvi"],
        "campus_ndbi": campus["ndbi"],
        "campus_lst_c": campus["lst"],
        "campus_emis": campus["emis"],
        "ring_ndvi": float(np.nanmean([value["ndvi"] for value in ring_values])),
        "ring_ndbi": float(np.nanmean([value["ndbi"] for value in ring_values])),
        "ring_lst_c": float(np.nanmean([value["lst"] for value in ring_values])),
        "ring_emis": float(np.nanmean([value["emis"] for value in ring_values])),
    }


def summarize(frame: pd.DataFrame, years: list[int]) -> dict:
    per_year = {}
    for year in years:
        subset = frame.loc[frame.tahun.eq(year) & frame.status.eq("matched")]
        if subset.empty:
            per_year[str(year)] = {"matched_scenes": 0}
            continue
        per_year[str(year)] = {
            "matched_scenes": int(len(subset)),
            "campus_ndvi_mean": float(subset.campus_ndvi.mean()),
            "campus_ndvi_min": float(subset.campus_ndvi.min()),
            "campus_ndvi_max": float(subset.campus_ndvi.max()),
            "campus_ndvi_std": float(subset.campus_ndvi.std(ddof=1))
            if len(subset) > 1
            else 0.0,
            "campus_ndbi_mean": float(subset.campus_ndbi.mean()),
            "campus_ndbi_min": float(subset.campus_ndbi.min()),
            "campus_ndbi_max": float(subset.campus_ndbi.max()),
            "campus_lst_c_mean": float(subset.campus_lst_c.mean()),
            "campus_lst_c_min": float(subset.campus_lst_c.min()),
            "campus_lst_c_max": float(subset.campus_lst_c.max()),
            "ring_ndvi_mean": float(subset.ring_ndvi.mean()),
        }
    return {
        "years": years,
        "clean_manifest_scenes": int(len(frame)),
        "matched_scenes": int(frame.status.eq("matched").sum()),
        "per_year": per_year,
        "note": (
            "Every manifest scene with campus_valid_fraction >= 0.70 is attempted. "
            "Scenes absent from the public archive are reported as "
            "not_found_in_public_stac. These are descriptive per-scene spreads, "
            "not independent construction dates; the single-scene LST remains "
            "sensitive to acquisition time."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs="+", type=int, default=list(DEFAULT_YEARS))
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PROJECT_ROOT
        / "data/processed/research_common_inputs/aws_pdx_scene_manifest.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data/processed/boardman_scene_qa",
    )
    args = parser.parse_args(argv)

    years = sorted(set(args.years))
    manifest = pd.read_csv(args.manifest)
    subset = manifest.loc[
        manifest.tahun.isin(years)
        & manifest.campus_valid_fraction.ge(qa.CLEAN_SCENE_FRACTION)
    ].sort_values(["tahun", "date"])
    if subset.empty:
        raise SystemExit("No clean manifest scenes for the requested years")

    zones, bounds = qa.zones_utm()
    items = qa.search(f"{min(years)}-06-01", f"{max(years)}-09-30")
    lookup = qa.index_items(items)

    rows = []
    for row in subset.itertuples():
        date = str(row.date)
        sensor = str(row.scene_id)[:4]
        item = lookup.get((date, sensor))
        base = {
            "tahun": int(row.tahun),
            "date": date,
            "scene_id": row.scene_id,
            "manifest_fraction": float(row.campus_valid_fraction),
            "pc_id": None,
            "status": "not_found_in_public_stac",
            "cloud_cover_pct": None,
        }
        if item is not None:
            base["pc_id"] = item["id"]
            base["cloud_cover_pct"] = item.get("properties", {}).get("eo:cloud_cover")
            try:
                base.update(scene_metrics(item, zones, bounds))
                base["status"] = "matched"
            except Exception as error:  # pragma: no cover - archive edge case
                base["status"] = f"read_error: {error}"
        rows.append(base)
        print(f"{row.tahun} {date}: {base['status']}")
        # Keep the JSON serialisable and the log readable.
        if not np.isfinite(base.get("campus_ndvi", np.nan)):
            print("  ndvi unavailable")

    frame = pd.DataFrame(rows)
    summary = summarize(frame, years)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(
        args.output_dir / "scene_replicates.csv",
        index=False,
        float_format="%.4f",
    )
    (args.output_dir / "scene_replicates_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    print(json.dumps(summary["per_year"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
