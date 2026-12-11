#!/usr/bin/env python3
"""Independent per-scene and dated-NAIP QA for Quincy.

This complements ``tools/quincy_data_audit.py`` without Earth Engine:

1. Recomputes campus coverage and zonal NDVI/NDBI/LST for every clean Quincy
   scene in 2015-2017, using exact path/row matching against the public
   Microsoft Planetary Computer Landsat archive.
2. Renders a multi-date USDA NAIP sequence (2011-2023) over the same campus and
   roof polygons, so the pre/post footprint change can be inspected directly.
3. Computes simple NAIP NDVI inside the campus and roof polygons as a supporting
   check, with an explicit warning that NAIP acquisition dates differ in crop
   phenology.

Outputs are written to ``data/processed/quincy_scene_qa/``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
import requests
from matplotlib.patches import Polygon as MplPolygon
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely import transform as shapely_transform
from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

import boardman_scene_qa as qa  # noqa: E402
from dip_pipeline.config import SITES  # noqa: E402

SITE_ID = "h5_quincy2"
UTM_CRS = "EPSG:32611"
NAIP_CRS = "EPSG:26911"
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
NAIP_TOKEN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"
NAIP_COLLECTION = "naip"
CAMPUS_ZONES = ("0_tapak_penuh", "0a_bangunan", "0b_sisa_tapak")
RING_ZONES = ("1_0-500m", "2_500-1000m", "3_1-2km")
ALL_ZONES = CAMPUS_ZONES + RING_ZONES
DEFAULT_LANDSAT_YEARS = (2015, 2016, 2017)
DEFAULT_NAIP_YEARS = (2011, 2013, 2015, 2017, 2019, 2021, 2023)
READ_ATTEMPTS = 3
READ_BACKOFF_SECONDS = 4.0

_naip_token: str | None = None


def naip_token() -> str:
    global _naip_token
    if _naip_token is None:
        _naip_token = qa.request_json("GET", NAIP_TOKEN_URL)["token"]
    return _naip_token


def signed_naip(href: str) -> str:
    separator = "&" if "?" in href else "?"
    return f"{href}{separator}{naip_token()}"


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


def search_landsat(start: str, end: str) -> list[dict[str, Any]]:
    body = {
        "collections": ["landsat-c2-l2"],
        "intersects": {"type": "Polygon", "coordinates": [SITES[SITE_ID]["campus_bounds"]]},
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "limit": 500,
    }
    page = qa.request_json("POST", STAC_URL, json=body)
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
        if nxt.get("body"):
            page = qa.request_json("POST", nxt["href"], json=nxt["body"])
        else:
            page = qa.request_json("GET", nxt["href"])
        items.extend(item for item in page.get("features", []) if isinstance(item, dict))
    return [item for item in items if str(item.get("id", "")).startswith(("LC08", "LC09"))]


def scene_metrics(
    item: dict[str, Any],
    zones: dict[str, Polygon],
    bounds: tuple[float, float, float, float],
) -> tuple[dict[str, dict[str, float]], float]:
    qa.refresh_token()
    data, transform, crs = qa.read_assets(item, bounds, qa.ASSETS)
    scene_zones = qa.zones_for_crs(zones, crs)
    layers = qa.masks_and_indices(data)
    metrics = qa.zonal_metrics(layers, scene_zones, transform)
    campus_mask = geometry_mask(
        [scene_zones["0_tapak_penuh"]],
        out_shape=layers["valid"].shape,
        transform=transform,
        invert=True,
    )
    fraction = float(layers["valid"][campus_mask].mean()) if campus_mask.sum() else float("nan")
    return metrics, fraction


def match_manifest(
    manifest: pd.DataFrame,
    items: list[dict[str, Any]],
    zones: dict[str, Polygon],
    bounds: tuple[float, float, float, float],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    by_id = {str(item["id"]): item for item in items}
    rows: list[dict[str, Any]] = []
    for row in manifest.sort_values("date").itertuples():
        parts = str(row.scene_id).split("_")
        prefix = "_".join(parts[:4])
        matches = [item for scene_id, item in by_id.items() if scene_id.startswith(prefix)]
        entry: dict[str, Any] = {
            "tahun": int(row.tahun),
            "date": str(row.date),
            "scene_id": str(row.scene_id),
            "manifest_fraction": float(row.campus_valid_fraction),
        }
        if len(matches) != 1:
            entry.update(
                {
                    "pc_id": None,
                    "computed_fraction": np.nan,
                    "difference": np.nan,
                    "status": "not_found_in_public_stac" if not matches else "ambiguous",
                }
            )
            rows.append(entry)
            continue
        item = matches[0]
        last_error: Exception | None = None
        metrics: dict[str, dict[str, float]] | None = None
        fraction = float("nan")
        for attempt in range(READ_ATTEMPTS):
            try:
                metrics, fraction = scene_metrics(item, zones, bounds)
                break
            except Exception as error:  # transient COG/tile read failures
                last_error = error
                if attempt + 1 < READ_ATTEMPTS:
                    time.sleep(READ_BACKOFF_SECONDS * (attempt + 1))
        if metrics is None:
            entry.update(
                {
                    "pc_id": item["id"],
                    "computed_fraction": np.nan,
                    "difference": np.nan,
                    "status": "read_error",
                    "error": str(last_error).splitlines()[-1][:200] if last_error else "",
                }
            )
            rows.append(entry)
            continue
        campus = metrics.get("0_tapak_penuh", {})
        entry.update(
            {
                "pc_id": item["id"],
                "computed_fraction": fraction,
                "difference": fraction - float(row.campus_valid_fraction),
                "status": "matched",
                "campus_ndvi": campus.get("ndvi", np.nan),
                "campus_ndbi": campus.get("ndbi", np.nan),
                "campus_lst_c": campus.get("lst", np.nan),
                "campus_emis": campus.get("emis", np.nan),
            }
        )
        rows.append(entry)
    frame = pd.DataFrame(rows)
    matched = frame.loc[frame.status.eq("matched")]
    pearson = (
        float(matched.manifest_fraction.corr(matched.computed_fraction))
        if len(matched) > 1
        else float("nan")
    )
    summary = {
        "manifest_rows": int(len(frame)),
        "matched_rows": int(len(matched)),
        "not_found_rows": int(frame.status.eq("not_found_in_public_stac").sum()),
        "ambiguous_rows": int(frame.status.eq("ambiguous").sum()),
        "read_error_rows": int(frame.status.eq("read_error").sum()),
        "max_absolute_difference": float(matched.difference.abs().max()) if len(matched) else None,
        "mean_absolute_difference": float(matched.difference.abs().mean()) if len(matched) else None,
        "pearson_r": pearson if np.isfinite(pearson) else None,
        "note": (
            "Exact path/row matching, not date+sensor only. The independent mask "
            "uses QA_PIXEL bits 0-5, QA_RADSAT==0, ST_QA<3 K and ST_CDIST>0.2 km "
            "over the same campus polygon and UTM grid as the GEE export."
        ),
    }
    return frame, summary


def search_naip() -> list[dict[str, Any]]:
    body = {
        "collections": [NAIP_COLLECTION],
        "intersects": {"type": "Polygon", "coordinates": [SITES[SITE_ID]["campus_bounds"]]},
        "limit": 200,
    }
    page = qa.request_json("POST", STAC_URL, json=body)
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
        if nxt.get("body"):
            page = qa.request_json("POST", nxt["href"], json=nxt["body"])
        else:
            page = qa.request_json("GET", nxt["href"])
        items.extend(item for item in page.get("features", []) if isinstance(item, dict))
    return items


def select_naip_tiles(items: list[dict[str, Any]], years: tuple[int, ...]) -> dict[int, dict[str, Any]]:
    centroid = Point(*SITES[SITE_ID]["campus_centroid"])
    selected: dict[int, dict[str, Any]] = {}
    for year in years:
        candidates = [
            item
            for item in items
            if str(item["properties"].get("datetime", ""))[:4] == str(year)
        ]
        if not candidates:
            continue

        def contains(item: dict[str, Any]) -> bool:
            try:
                return shape(item["geometry"]).contains(centroid)
            except Exception:
                return False

        chosen = next((item for item in candidates if contains(item)), None)
        if chosen is None:
            chosen = min(
                candidates,
                key=lambda item: shape(item["geometry"]).distance(centroid),
            )
        selected[year] = chosen
    return selected


def zones_native(zones_utm_grid: dict[str, Polygon], crs: str) -> dict[str, Polygon]:
    transformer = Transformer.from_crs(UTM_CRS, crs, always_xy=True)

    def project(coords: np.ndarray) -> np.ndarray:
        x, y = transformer.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])

    return {name: shapely_transform(geometry, project) for name, geometry in zones_utm_grid.items()}


def read_naip(
    item: dict[str, Any], campus: Polygon, buffer_m: float = 220.0
) -> tuple[np.ndarray, Any, Any]:
    asset = item["assets"]["image"]
    with rasterio.open(signed_naip(asset["href"])) as source:
        transformer = Transformer.from_crs(UTM_CRS, source.crs, always_xy=True)
        minx, miny, maxx, maxy = campus.buffer(buffer_m).bounds
        xs, ys = transformer.transform([minx, maxx], [miny, maxy])
        window = (
            from_bounds(min(xs), min(ys), max(xs), max(ys), transform=source.transform)
            .round_offsets()
            .round_lengths()
        )
        array = source.read(window=window)
        transform = source.window_transform(window)
        crs = source.crs
    return array, transform, crs


def naip_metrics(
    array: np.ndarray,
    transform: Any,
    zones_native: dict[str, Polygon],
) -> dict[str, dict[str, float]]:
    valid = np.logical_and.reduce([band > 0 for band in array]) & (array.shape[0] >= 4)
    red = array[0].astype(float)
    nir = array[3].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        ndvi = (nir - red) / (nir + red)
    result: dict[str, dict[str, float]] = {}
    for name, geometry in zones_native.items():
        mask = geometry_mask([geometry], out_shape=valid.shape, transform=transform, invert=True)
        if not mask.sum():
            continue
        inside = mask & valid
        result[name] = {
            "pixels": int(mask.sum()),
            "valid_fraction": float(valid[mask].mean()),
            "ndvi": float(np.nanmean(ndvi[inside])) if inside.sum() else float("nan"),
        }
    return result


def render_naip_panels(
    records: list[dict[str, Any]], output: Path, title: str
) -> None:
    columns = 3
    rows = int(np.ceil(len(records) / columns))
    figure, axes = plt.subplots(rows, columns, figsize=(10, 3.2 * rows), constrained_layout=True)
    axes = np.atleast_1d(axes).ravel()
    for ax, record in zip(axes, records):
        array = record["array"]
        rgb = np.dstack([array[0], array[1], array[2]]).astype(float)
        valid = np.logical_and.reduce([band > 0 for band in array])
        rgb = np.where(valid[..., None], rgb, np.nan)
        if np.isfinite(rgb).any():
            low = np.nanpercentile(rgb, 2, axis=(0, 1))
            high = np.nanpercentile(rgb, 98, axis=(0, 1))
            rgb = np.clip((rgb - low) / np.maximum(high - low, 1e-3), 0, 1) ** 0.85
        transform = record["transform"]
        height, width = valid.shape
        west = transform.c
        north = transform.f
        east = west + width * transform.a
        south = north + height * transform.e
        ax.imshow(rgb, extent=(west, east, south, north))
        zones = record["zones_native"]
        for name, color, linewidth in [
            ("0_tapak_penuh", "#00e5ff", 1.8),
            ("0a_bangunan", "#ff3b30", 1.4),
        ]:
            geometry = zones.get(name)
            if geometry is None:
                continue
            polygons = [geometry] if geometry.geom_type == "Polygon" else list(geometry.geoms)
            for polygon in polygons:
                ax.add_patch(
                    MplPolygon(
                        np.asarray(polygon.exterior.coords),
                        closed=True,
                        fill=False,
                        edgecolor=color,
                        linewidth=linewidth,
                    )
                )
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(
            f"{record['date']} | campus NDVI {record['campus_ndvi']:.2f}",
            fontsize=9,
        )
    for ax in axes[len(records):]:
        ax.axis("off")
    figure.suptitle(title, fontsize=12)
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=170, bbox_inches="tight")
    plt.close(figure)


def render_landsat_timeline(
    frame: pd.DataFrame, naip_dates: list[str], output: Path, title: str
) -> None:
    figure, axes = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True, constrained_layout=True)
    dates = pd.to_datetime(frame.date)
    for ax, column, label in [
        (axes[0], "campus_ndvi", "Campus NDVI"),
        (axes[1], "campus_ndbi", "Campus NDBI"),
    ]:
        ax.plot(dates, frame[column], "o-", color="#1f77b4", markersize=3.5, linewidth=1.2)
        for value in naip_dates:
            ax.axvline(pd.Timestamp(value), color="#d62728", linestyle="--", linewidth=0.8, alpha=0.7)
        ax.set_ylabel(label)
        ax.grid(alpha=0.25)
    axes[0].set_title(title, fontsize=11)
    axes[1].set_xlabel("Acquisition date (red dashed lines = NAIP dates)")
    figure.savefig(output, dpi=170, bbox_inches="tight")
    plt.close(figure)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--landsat-years", nargs="+", type=int, default=list(DEFAULT_LANDSAT_YEARS)
    )
    parser.add_argument("--naip-years", nargs="+", type=int, default=list(DEFAULT_NAIP_YEARS))
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PROJECT_ROOT
        / "data/processed/research_common_inputs/h5_quincy2_scene_manifest.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data/processed/quincy_scene_qa",
    )
    args = parser.parse_args(argv)

    landsat_years = tuple(sorted(set(args.landsat_years)))
    naip_years = tuple(sorted(set(args.naip_years)))
    manifest = pd.read_csv(args.manifest)
    subset = manifest.loc[
        manifest.tahun.isin(landsat_years)
        & manifest.campus_valid_fraction.ge(qa.CLEAN_SCENE_FRACTION)
    ].sort_values("date")
    if subset.empty:
        raise SystemExit("No clean Quincy manifest scenes for the requested years")

    zones, bounds = zones_utm()
    items = search_landsat(f"{min(landsat_years)}-05-01", f"{max(landsat_years)}-10-31")
    print(f"Landsat manifest QA: {len(subset)} clean scenes")
    manifest_frame, manifest_summary = match_manifest(subset, items, zones, bounds)
    print(
        f"  matched {manifest_summary['matched_rows']}/{manifest_summary['manifest_rows']}; "
        f"max |diff|={manifest_summary['max_absolute_difference']:.3f}"
    )

    naip_items = search_naip()
    selected = select_naip_tiles(naip_items, naip_years)
    naip_records: list[dict[str, Any]] = []
    naip_rows: list[dict[str, Any]] = []
    for year, item in selected.items():
        array, transform, crs = read_naip(item, zones["0_tapak_penuh"])
        native_zones = zones_native(zones, crs)
        metrics = naip_metrics(array, transform, native_zones)
        campus = metrics.get("0_tapak_penuh", {})
        roofs = metrics.get("0a_bangunan", {})
        naip_records.append(
            {
                "year": year,
                "date": str(item["properties"]["datetime"])[:10],
                "array": array,
                "transform": transform,
                "zones_native": native_zones,
                "campus_ndvi": float(campus.get("ndvi", np.nan)),
            }
        )
        naip_rows.append(
            {
                "year": year,
                "date": str(item["properties"]["datetime"])[:10],
                "item_id": item["id"],
                "gsd_m": item["properties"].get("gsd"),
                "campus_ndvi": float(campus.get("ndvi", np.nan)),
                "roof_ndvi": float(roofs.get("ndvi", np.nan)),
                "campus_valid_fraction": float(campus.get("valid_fraction", np.nan)),
                "roof_valid_fraction": float(roofs.get("valid_fraction", np.nan)),
            }
        )
        print(
            f"  NAIP {year}: {item['id']} campus NDVI {campus.get('ndvi', float('nan')):.3f}"
        )

    naip_frame = pd.DataFrame(naip_rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest_frame.to_csv(
        args.output_dir / "landsat_scene_zonal.csv", index=False, float_format="%.6f"
    )
    naip_frame.to_csv(args.output_dir / "naip_zonal.csv", index=False, float_format="%.6f")

    if naip_records:
        render_naip_panels(
            naip_records,
            args.output_dir / "quincy_naip_sequence.png",
            "Quincy campus: USDA NAIP sequence with campus (cyan) and roof (red) polygons",
        )
    matched = manifest_frame.loc[manifest_frame.status.eq("matched")].sort_values("date")
    if len(matched):
        render_landsat_timeline(
            matched,
            naip_frame.date.tolist(),
            args.output_dir / "quincy_landsat_transition.png",
            "Quincy campus per-scene Landsat 2015-2017",
        )

    summary = {
        "site_id": SITE_ID,
        "scope": (
            "Exact path/row Landsat QA plus USDA NAIP windows over the campus. "
            "No Earth Engine login; small windows only."
        ),
        "mask_rule": "QA_PIXEL bits 0-5 clear, QA_RADSAT==0, ST_QA<3 K, ST_CDIST>0.2 km",
        "landsat": {
            "years": list(landsat_years),
            "manifest_comparison": manifest_summary,
            "scenes": matched[
                [
                    "date", "scene_id", "pc_id", "manifest_fraction", "computed_fraction",
                    "difference", "campus_ndvi", "campus_ndbi", "campus_lst_c",
                ]
            ].to_dict(orient="records"),
            "per_year": {
                str(year): {
                    "scenes": int(len(group)),
                    "ndvi_min": float(group.campus_ndvi.min()),
                    "ndvi_max": float(group.campus_ndvi.max()),
                    "ndvi_mean": float(group.campus_ndvi.mean()),
                    "ndbi_mean": float(group.campus_ndbi.mean()),
                    "lst_mean_c": float(group.campus_lst_c.mean()),
                }
                for year, group in matched.groupby("tahun")
            },
        },
        "naip": {
            "years": list(naip_years),
            "zonal": naip_frame.to_dict(orient="records"),
            "note": (
                "NAIP NDVI is a supporting visual check, not a calibrated time "
                "series: acquisition dates differ in crop phenology, and the "
                "2019-2023 tiles have a finer ground sample distance."
            ),
        },
        "figures": {
            "naip_sequence": str(args.output_dir / "quincy_naip_sequence.png"),
            "landsat_transition": str(args.output_dir / "quincy_landsat_transition.png"),
        },
        "interpretation": (
            "The 2015 NAIP tile still shows crop rows inside the campus polygon and "
            "the 2017 tile shows the roof complex. The change therefore lies between "
            "23 June 2015 and 18 July 2017; the 2016 Landsat break is inside that "
            "interval. This is not a verified construction or operating date."
        ),
    }
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    print(f"Written to {args.output_dir}")
    print(json.dumps(summary["landsat"]["per_year"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
