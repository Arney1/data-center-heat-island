#!/usr/bin/env python3
"""Independent per-scene QA and ring-mask diagnosis for Prineville.

This reads public Landsat 8/9 Collection 2 Level-2 pixels from the Microsoft
Planetary Computer archive (no Earth Engine login) and:

1. Recomputes the campus valid fraction for every clean Prineville manifest
   scene in 2017-2024 and compares it with the saved GEE manifest.
2. Diagnoses which QA gate removes ring pixels, per scene and zone:
   QA_PIXEL bits 0-5, QA_RADSAT, ST_QA, ST_CDIST, and zero-filled bands.
3. Renders dated true-colour / NDVI / NDBI panels for the 2017-2024 transition.

Run:

    python tools/prineville_scene_qa.py

Outputs are written to ``data/processed/prineville_scene_qa/``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pyproj import Transformer
from rasterio.features import geometry_mask
from shapely.geometry import Polygon
from shapely.ops import unary_union

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

import boardman_scene_qa as qa  # noqa: E402
from dip_pipeline.config import SITES  # noqa: E402

SITE_ID = "meta_prineville"
UTM_CRS = "EPSG:32611"
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
COLLECTION = "landsat-c2-l2"
CAMPUS_ZONES = ("0_tapak_penuh", "0a_bangunan", "0b_sisa_tapak")
RING_ZONES = ("1_0-500m", "2_500-1000m", "3_1-2km")
ALL_ZONES = CAMPUS_ZONES + RING_ZONES
GATES = ("qa_pixel", "qa_radsat", "st_qa", "st_cdist", "positive_bands")
DEFAULT_YEARS = tuple(range(2017, 2025))
DEFAULT_PANEL_YEARS = (2017, 2018, 2021, 2022, 2024)
DEFAULT_GATE_YEARS = (2017, 2018, 2021, 2022, 2024)


def zones_utm() -> tuple[dict[str, Polygon], tuple[float, float, float, float]]:
    site = SITES[SITE_ID]
    transformer = Transformer.from_crs("EPSG:4326", UTM_CRS, always_xy=True)

    def polygon(coords: list[list[float]]) -> Polygon:
        return Polygon([transformer.transform(lon, lat) for lon, lat in coords])

    campus = polygon(site["campus_bounds"])
    roofs = unary_union([polygon(ring) for ring in site["buildings_multipolygon"]]).intersection(
        campus
    )
    zones = {
        "0_tapak_penuh": campus,
        "0a_bangunan": roofs,
        "0b_sisa_tapak": campus.difference(roofs),
        "1_0-500m": campus.buffer(500).difference(campus),
        "2_500-1000m": campus.buffer(1000).difference(campus.buffer(500)),
        "3_1-2km": campus.buffer(2000).difference(campus.buffer(1000)),
    }
    return zones, campus.buffer(2000).bounds


def search(start: str, end: str) -> list[dict[str, Any]]:
    payload = {
        "collections": [COLLECTION],
        "intersects": {"type": "Polygon", "coordinates": [SITES[SITE_ID]["campus_bounds"]]},
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "limit": 500,
    }
    page = qa.request_json("POST", STAC_URL, json=payload)
    items = [item for item in page.get("features", []) if isinstance(item, dict)]
    while True:
        nxt = next(
            (
                link
                for link in page.get("links", [])
                if isinstance(link, dict) and link.get("rel") == "next"
            ),
            None,
        )
        if nxt is None:
            break
        body = nxt.get("body")
        if body:
            page = qa.request_json("POST", nxt["href"], json=body)
        else:
            page = qa.request_json("GET", nxt["href"])
        items.extend(item for item in page.get("features", []) if isinstance(item, dict))
    return [item for item in items if str(item.get("id", "")).startswith(("LC08", "LC09"))]


def gate_masks(data: dict[str, np.ndarray]) -> tuple[dict[str, np.ndarray], np.ndarray]:
    gates = {
        "qa_pixel": (data["qa_pixel"] & 63) == 0,
        "qa_radsat": data["qa_radsat"] == 0,
        "st_qa": data["qa"] * 0.01 < 3.0,
        "st_cdist": data["cdist"] * 0.01 > 0.2,
        "positive_bands": (
            (data["red"] > 0)
            & (data["nir08"] > 0)
            & (data["swir16"] > 0)
            & (data["lwir11"] > 0)
        ),
    }
    valid = np.logical_and.reduce(list(gates.values()))
    return gates, valid


def scene_zone_rows(
    item: dict[str, Any],
    zones: dict[str, Polygon],
    bounds: tuple[float, float, float, float],
) -> list[dict[str, Any]]:
    data, transform, crs = qa.read_assets(item, bounds, qa.ASSETS)
    scene_zones = qa.zones_for_crs(zones, crs)
    gates, valid = gate_masks(data)
    layers = qa.masks_and_indices(data)
    metrics = qa.zonal_metrics(layers, scene_zones, transform)
    date = str(item["properties"]["datetime"])[:10]
    rows = []
    for zone in ALL_ZONES:
        geometry = scene_zones.get(zone)
        if geometry is None:
            continue
        mask = geometry_mask(
            [geometry], out_shape=valid.shape, transform=transform, invert=True
        )
        pixels = int(mask.sum())
        if not pixels:
            continue
        others_fail = {}
        for gate in GATES:
            other_masks = [gates[key] for key in GATES if key != gate]
            others_pass = np.logical_and.reduce(other_masks)
            others_fail[gate] = float(((~gates[gate]) & others_pass)[mask].mean())
        row = {
            "year": int(item["properties"]["datetime"][:4]),
            "date": date,
            "scene_id": item["id"],
            "zone": zone,
            "pixels": pixels,
            "valid_fraction": float(valid[mask].mean()),
        }
        for gate in GATES:
            row[f"{gate}_fail"] = float((~gates[gate])[mask].mean())
            row[f"{gate}_exclusive"] = others_fail[gate]
        for name in ("ndvi", "ndbi", "lst", "emis"):
            row[name] = float(metrics[zone][name]) if zone in metrics else float("nan")
        exclusive_columns = [f"{gate}_exclusive" for gate in GATES]
        best = max(exclusive_columns, key=lambda key: row[key])
        row["dominant_gate"] = best.removesuffix("_exclusive") if row[best] > 0 else "none"
        rows.append(row)
    return rows


def json_ready(value: Any) -> Any:
    """Convert numpy scalars so ``json.dumps`` accepts the summary."""
    if isinstance(value, dict):
        return {str(key): json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_ready(item) for item in value]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def aggregate_gates(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame()
    rows = []
    for zone, group in frame.groupby("zone", sort=False):
        row: dict[str, Any] = {"zone": zone, "scenes": int(len(group))}
        row["valid_fraction_mean"] = float(group.valid_fraction.mean())
        for gate in GATES:
            row[f"{gate}_fail_mean"] = float(group[f"{gate}_fail"].mean())
            row[f"{gate}_exclusive_mean"] = float(group[f"{gate}_exclusive"].mean())
        dominant = group.loc[group.dominant_gate.ne("none"), "dominant_gate"]
        row["dominant_gate"] = dominant.mode().iloc[0] if len(dominant) else "none"
        row["scenes_with_no_exclusive_failure"] = int(
            group.dominant_gate.eq("none").sum()
        )
        rows.append(row)
    return pd.DataFrame(rows)


def dated_scenes(
    items: list[dict[str, Any]],
    manifest: pd.DataFrame,
    zones: dict[str, Polygon],
    bounds: tuple[float, float, float, float],
    years: tuple[int, ...],
) -> tuple[dict[int, dict[str, Any]], pd.DataFrame]:
    selected: dict[int, dict[str, Any]] = {}
    rows = []
    for year in years:
        preferred = set(
            manifest.loc[
                manifest.tahun.eq(year)
                & manifest.campus_valid_fraction.ge(qa.CLEAN_SCENE_FRACTION),
                "date",
            ].astype(str)
        )
        chosen = qa.choose_scene(
            items, year, zones, bounds, preferred_dates=preferred
        )
        if chosen is None:
            print(f"{year}: no clean scene found")
            continue
        selected[year] = chosen
        metrics = qa.zonal_metrics(chosen["layers"], chosen["zones"], chosen["transform"])
        for zone, values in metrics.items():
            rows.append(
                {
                    "year": year,
                    "date": str(chosen["item"]["properties"]["datetime"])[:10],
                    "scene_id": chosen["item"]["id"],
                    "zone": zone,
                    **values,
                }
            )
        print(
            f"{year}: {chosen['item']['id']} "
            f"{str(chosen['item']['properties']['datetime'])[:10]} "
            f"campus valid {chosen['fraction']:.2f}"
        )
    return selected, pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs="+", type=int, default=list(DEFAULT_YEARS))
    parser.add_argument(
        "--panel-years", nargs="+", type=int, default=list(DEFAULT_PANEL_YEARS)
    )
    parser.add_argument(
        "--gate-years", nargs="+", type=int, default=list(DEFAULT_GATE_YEARS)
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PROJECT_ROOT
        / "data/processed/research_common_inputs/meta_prineville_scene_manifest.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data/processed/prineville_scene_qa",
    )
    args = parser.parse_args(argv)

    years = sorted(set(args.years))
    gate_years = sorted(set(args.gate_years))
    panel_years = tuple(sorted(set(args.panel_years)))
    manifest = pd.read_csv(args.manifest)
    subset = manifest.loc[
        manifest.tahun.isin(years)
        & manifest.campus_valid_fraction.ge(qa.CLEAN_SCENE_FRACTION)
    ].sort_values(["tahun", "date"])
    if subset.empty:
        raise SystemExit("No clean Prineville manifest scenes for the requested years")

    zones, bounds = zones_utm()
    items = search(f"{min(years)}-06-01", f"{max(years)}-09-30")
    lookup = qa.index_items(items)

    print(f"Manifest QA: {len(subset)} clean scenes")
    manifest_frame, manifest_summary = qa.check_manifest(subset, items, zones, bounds)

    gate_rows: list[dict[str, Any]] = []
    gate_subset = subset.loc[subset.tahun.isin(gate_years)]
    print(f"QA-gate diagnosis: {len(gate_subset)} scenes")
    for row in gate_subset.itertuples():
        item = lookup.get((str(row.date), str(row.scene_id)[:4]))
        if item is None:
            print(f"  {row.date}: not in public STAC, skipped")
            continue
        try:
            gate_rows.extend(scene_zone_rows(item, zones, bounds))
            print(f"  {row.date}: read")
        except Exception as error:  # pragma: no cover - archive edge case
            print(f"  {row.date}: read error {error}")
    gate_frame = pd.DataFrame(gate_rows)
    gate_summary = aggregate_gates(gate_frame)

    selected, scene_zonal = dated_scenes(items, manifest, zones, bounds, panel_years)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest_frame.to_csv(
        args.output_dir / "manifest_comparison.csv", index=False, float_format="%.6f"
    )
    gate_frame.to_csv(
        args.output_dir / "gate_scene_zone.csv", index=False, float_format="%.6f"
    )
    gate_summary.to_csv(
        args.output_dir / "gate_by_zone.csv", index=False, float_format="%.6f"
    )
    scene_zonal.to_csv(
        args.output_dir / "scene_zonal.csv", index=False, float_format="%.6f"
    )
    if selected:
        qa.render_panels(
            selected,
            args.output_dir / "prineville_chronology_panels.png",
            title="Prineville campus: dated Landsat true colour, NDVI and NDBI",
        )

    summary = {
        "years": years,
        "clean_manifest_scenes": int(len(subset)),
        "manifest_comparison": manifest_summary,
        "gate_diagnosis": {
            "years": gate_years,
            "scenes_read": int(gate_frame[["date", "scene_id"]].drop_duplicates().shape[0])
            if not gate_frame.empty
            else 0,
            "rows": int(len(gate_frame)),
            "by_zone": json_ready(gate_summary.to_dict(orient="records")),
            "note": (
                "Per-scene gate failure and exclusive failure rates. Exclusive means "
                "the gate is the only failing condition for that pixel. The annual "
                "composite valid_fraction is not a per-scene guarantee; these rates "
                "show which gate removes ring pixels."
            ),
        },
        "dated_scenes": {
            str(year): {
                "date": str(chosen["item"]["properties"]["datetime"])[:10],
                "scene_id": chosen["item"]["id"],
                "campus_valid_fraction": float(chosen["fraction"]),
                "campus_ndvi": float(
                    qa.zonal_metrics(chosen["layers"], chosen["zones"], chosen["transform"])[
                        "0_tapak_penuh"
                    ]["ndvi"]
                ),
                "campus_ndbi": float(
                    qa.zonal_metrics(chosen["layers"], chosen["zones"], chosen["transform"])[
                        "0_tapak_penuh"
                    ]["ndbi"]
                ),
                "campus_lst_c": float(
                    qa.zonal_metrics(chosen["layers"], chosen["zones"], chosen["transform"])[
                        "0_tapak_penuh"
                    ]["lst"]
                ),
            }
            for year, chosen in selected.items()
        },
        "figure": str(args.output_dir / "prineville_chronology_panels.png"),
    }
    (args.output_dir / "summary.json").write_text(
        json.dumps(json_ready(summary), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    print(f"Written to {args.output_dir}")
    print(json.dumps(gate_summary.to_dict(orient="records"), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
