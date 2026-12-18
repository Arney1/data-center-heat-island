#!/usr/bin/env python3
"""Independent per-scene QA and dated-image check for Boardman.

This reads actual Landsat 8/9 Collection 2 Level-2 pixels from the public
Microsoft Planetary Computer archive (no Earth Engine login) and:

1. Reproduces the GEE scene mask and campus valid fraction for the saved
   Boardman scene manifest, so the manifest can be cross-checked.
2. Computes per-scene zonal NDVI, NDBI and LST for the six configured zones.
3. Renders a dated true-colour / NDVI / NDBI panel for the clearest usable
   summer scene in each requested year, to inspect when clearing appears.

The script only reads small windows around the campus; it does not download
whole scenes. Results are saved under ``data/processed/boardman_scene_qa/``.
"""

from __future__ import annotations

import argparse
import io
import json
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np
import pandas as pd
import rasterio
import requests
from matplotlib.patches import Polygon as MplPolygon
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import array_bounds
from rasterio.windows import from_bounds
from shapely import transform as shapely_transform
from shapely.geometry import Polygon
from shapely.ops import unary_union

PROJECT_ROOT = Path(__file__).resolve().parents[1]
import sys

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from dip_pipeline.config import SITES  # noqa: E402

SITE_ID = "aws_pdx"
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"
COLLECTION = "landsat-c2-l2"
UTM_CRS = "EPSG:32611"
CAMPUS_ZONES = ("0_tapak_penuh", "0a_bangunan", "0b_sisa_tapak")
RING_ZONES = ("1_0-500m", "2_500-1000m", "3_1-2km")
ALL_ZONES = CAMPUS_ZONES + RING_ZONES
CLEAN_SCENE_FRACTION = 0.70

# Reflectance and thermal scales from the Landsat C2 L2 product guide.
SR_SCALE, SR_OFFSET = 2.75e-05, -0.2
LST_SCALE, LST_OFFSET = 0.00341802, -124.15  # DN -> degrees Celsius (149 K - 273.15)
EMIS_SCALE = 0.0001

ASSETS = (
    "qa_pixel",
    "qa_radsat",
    "qa",
    "cdist",
    "red",
    "green",
    "blue",
    "nir08",
    "swir16",
    "lwir11",
    "emis",
)
QA_ASSETS = ("qa_pixel", "qa_radsat", "qa", "cdist", "red", "lwir11")


def request_json(method: str, url: str, **kwargs: Any) -> dict[str, Any]:
    """HTTP request with a small retry for transient rate limits."""
    for attempt in range(5):
        response = requests.request(method, url, timeout=90, **kwargs)
        if response.status_code == 429:
            time.sleep(5 * (attempt + 1))
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError(f"{url} remained rate-limited after retries")


_token: str | None = None


def token() -> str:
    global _token
    if _token is None:
        _token = request_json("GET", TOKEN_URL)["token"]
    return _token


def refresh_token() -> None:
    """Force a new SAS token.

    Microsoft Planetary Computer tokens are short-lived; long QA loops that
    read many scenes can outlive one token and start receiving HTTP 403.
    """
    global _token
    _token = None


def signed(href: str) -> str:
    separator = "&" if "?" in href else "?"
    return f"{href}{separator}{token()}"


def search(start: str, end: str) -> list[dict[str, Any]]:
    payload = {
        "collections": [COLLECTION],
        "intersects": {"type": "Polygon", "coordinates": [SITES[SITE_ID]["campus_bounds"]]},
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "limit": 500,
    }
    page = request_json("POST", STAC_URL, json=payload)
    items = [item for item in page.get("features", []) if isinstance(item, dict)]
    while True:
        nxt = next(
            (link for link in page.get("links", []) if isinstance(link, dict) and link.get("rel") == "next"),
            None,
        )
        if nxt is None:
            break
        body = nxt.get("body")
        if body:
            page = request_json("POST", nxt["href"], json=body)
        else:
            page = request_json("GET", nxt["href"])
        items.extend(item for item in page.get("features", []) if isinstance(item, dict))
    return [
        item
        for item in items
        if str(item.get("id", "")).startswith(("LC08", "LC09"))
    ]


def zones_utm() -> tuple[dict[str, Polygon], tuple[float, float, float, float]]:
    site = SITES[SITE_ID]
    transformer = Transformer.from_crs("EPSG:4326", UTM_CRS, always_xy=True)

    def polygon(coords: list[list[float]]) -> Polygon:
        return Polygon([transformer.transform(lon, lat) for lon, lat in coords])

    campus = polygon(site["campus_bounds"])
    roofs = unary_union([polygon(ring) for ring in site["buildings_multipolygon"]]).intersection(campus)
    zones = {
        "0_tapak_penuh": campus,
        "0a_bangunan": roofs,
        "0b_sisa_tapak": campus.difference(roofs),
        "1_0-500m": campus.buffer(500).difference(campus),
        "2_500-1000m": campus.buffer(1000).difference(campus.buffer(500)),
        "3_1-2km": campus.buffer(2000).difference(campus.buffer(1000)),
    }
    return zones, campus.buffer(2000).bounds


def read_assets(
    item: dict[str, Any], bounds_utm: tuple[float, float, float, float], keys: tuple[str, ...]
) -> tuple[dict[str, np.ndarray], Any, Any]:
    arrays: dict[str, np.ndarray] = {}
    transform = None
    crs = None
    for key in keys:
        asset = item["assets"].get(key)
        if asset is None:
            raise KeyError(f"{item['id']} has no {key} asset")
        with rasterio.open(signed(asset["href"])) as source:
            crs = source.crs
            to_source = Transformer.from_crs(UTM_CRS, source.crs, always_xy=True)
            xs, ys = to_source.transform(
                [bounds_utm[0], bounds_utm[2]], [bounds_utm[1], bounds_utm[3]]
            )
            window = (
                from_bounds(min(xs), min(ys), max(xs), max(ys), transform=source.transform)
                .round_offsets()
                .round_lengths()
            )
            arrays[key] = source.read(1, window=window)
            transform = source.window_transform(window)
    shapes = {array.shape for array in arrays.values()}
    if len(shapes) != 1:
        raise ValueError(f"{item['id']}: band windows have different shapes {sorted(shapes)}")
    return arrays, transform, crs


def zones_for_crs(zones: dict[str, Polygon], crs: Any) -> dict[str, Polygon]:
    """Reproject zone polygons from the Boardman UTM grid to the scene CRS.

    Adjacent Landsat paths over this site are delivered in different UTM zones
    (path 044 in zone 11, path 045 in zone 10), so masking must use the CRS of
    the raster actually read.
    """
    if crs is None or str(crs) == UTM_CRS:
        return zones
    transformer = Transformer.from_crs(UTM_CRS, crs, always_xy=True)

    def project(coords: np.ndarray) -> np.ndarray:
        x, y = transformer.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])

    return {name: shapely_transform(geometry, project) for name, geometry in zones.items()}


def valid_mask(data: dict[str, np.ndarray]) -> np.ndarray:
    valid = (
        ((data["qa_pixel"] & 63) == 0)
        & (data["qa_radsat"] == 0)
        & (data["qa"] * 0.01 < 3.0)
        & (data["cdist"] * 0.01 > 0.2)
    )
    for key in ("red", "nir08", "swir16", "lwir11"):
        if key in data:
            valid = valid & (data[key] > 0)
    return valid


def masks_and_indices(data: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    clean = (
        ((data["qa_pixel"] & 63) == 0)
        & (data["qa_radsat"] == 0)
        & (data["qa"] * 0.01 < 3.0)
        & (data["cdist"] * 0.01 > 0.2)
    )
    valid = valid_mask(data)
    red = data["red"] * SR_SCALE + SR_OFFSET
    nir = data["nir08"] * SR_SCALE + SR_OFFSET
    swir = data["swir16"] * SR_SCALE + SR_OFFSET
    with np.errstate(invalid="ignore", divide="ignore"):
        ndvi = (nir - red) / (nir + red)
        ndbi = (swir - nir) / (swir + nir)
    lst = data["lwir11"] * LST_SCALE + LST_OFFSET
    emis = data["emis"] * EMIS_SCALE
    return {
        "clean": clean,
        "valid": valid,
        "ndvi": ndvi,
        "ndbi": ndbi,
        "lst": lst,
        "emis": emis,
        "red": red,
        "green": data.get("green", data["red"]) * SR_SCALE + SR_OFFSET,
        "blue": data.get("blue", data["red"]) * SR_SCALE + SR_OFFSET,
    }


def zonal_metrics(
    layers: dict[str, np.ndarray], zones: dict[str, Polygon], transform: Any
) -> dict[str, dict[str, float]]:
    result: dict[str, dict[str, float]] = {}
    for zone, geometry in zones.items():
        mask = geometry_mask([geometry], out_shape=layers["valid"].shape, transform=transform, invert=True)
        pixels = int(mask.sum())
        if not pixels:
            continue
        valid = layers["valid"] & mask
        entry = {"pixels": pixels, "valid_fraction": float(layers["valid"][mask].mean())}
        for name in ("ndvi", "ndbi", "lst", "emis"):
            values = layers[name][valid]
            entry[name] = float(np.nanmean(values)) if values.size else float("nan")
        result[zone] = entry
    return result


def campus_fraction(layers: dict[str, np.ndarray], zones: dict[str, Polygon], transform: Any) -> float:
    return zonal_metrics(layers, {"campus": zones["0_tapak_penuh"]}, transform)["campus"][
        "valid_fraction"
    ]


def campus_valid_fraction(valid: np.ndarray, zones: dict[str, Polygon], transform: Any) -> float:
    mask = geometry_mask(
        [zones["0_tapak_penuh"]], out_shape=valid.shape, transform=transform, invert=True
    )
    return float(valid[mask].mean()) if mask.sum() else float("nan")


def index_items(items: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for item in items:
        date = str(item.get("properties", {}).get("datetime", ""))[:10]
        sensor = str(item.get("id", ""))[:4]
        lookup[(date, sensor)] = item
    return lookup


def check_manifest(
    manifest: pd.DataFrame, items: list[dict[str, Any]], zones: dict[str, Polygon], bounds: Any
) -> tuple[pd.DataFrame, dict[str, Any]]:
    lookup = index_items(items)
    rows = []
    for row in manifest.itertuples():
        date = str(row.date)
        sensor = str(row.scene_id)[:4]
        item = lookup.get((date, sensor))
        if item is None:
            rows.append(
                {
                    "tahun": int(row.tahun),
                    "date": date,
                    "scene_id": row.scene_id,
                    "manifest_fraction": float(row.campus_valid_fraction),
                    "computed_fraction": np.nan,
                    "difference": np.nan,
                    "pc_id": None,
                    "status": "not_found_in_public_stac",
                }
            )
            continue
        try:
            data, transform, crs = read_assets(item, bounds, QA_ASSETS)
            scene_zones = zones_for_crs(zones, crs)
            computed = campus_valid_fraction(valid_mask(data), scene_zones, transform)
            status = "campus_not_covered" if np.isnan(computed) else "matched"
        except Exception as error:  # pragma: no cover - network/archive edge case
            computed = np.nan
            status = f"read_error: {error}"
        rows.append(
            {
                "tahun": int(row.tahun),
                "date": date,
                "scene_id": row.scene_id,
                "manifest_fraction": float(row.campus_valid_fraction),
                "computed_fraction": computed,
                "difference": computed - float(row.campus_valid_fraction),
                "pc_id": item["id"],
                "status": status,
            }
        )
    frame = pd.DataFrame(rows)
    matched = frame.loc[frame.status.eq("matched")].dropna(subset=["computed_fraction"])
    summary = {
        "manifest_rows": int(len(frame)),
        "matched_rows": int(len(matched)),
        "not_found_rows": int(frame.status.eq("not_found_in_public_stac").sum()),
        "max_absolute_difference": float(matched.difference.abs().max()) if len(matched) else None,
        "mean_absolute_difference": float(matched.difference.abs().mean()) if len(matched) else None,
        "pearson_r": float(matched.manifest_fraction.corr(matched.computed_fraction))
        if len(matched) > 1
        else None,
        "note": (
            "The independent mask uses QA_PIXEL bits 0-5, QA_RADSAT==0, ST_QA<3 K and "
            "ST_CDIST>0.2 km over the same campus polygon and UTM grid as the GEE export."
        ),
    }
    return frame, summary


def choose_scene(
    items: list[dict[str, Any]],
    year: int,
    zones: dict[str, Polygon],
    bounds: Any,
    preferred_dates: set[str] | None = None,
    min_fraction: float = CLEAN_SCENE_FRACTION,
) -> dict[str, Any] | None:
    candidates = [
        item
        for item in items
        if str(item.get("properties", {}).get("datetime", "")).startswith(str(year))
    ]

    def date_key(item: dict[str, Any]) -> str:
        return str(item.get("properties", {}).get("datetime", ""))[:10]

    def cloud_key(item: dict[str, Any]) -> float:
        cloud = item.get("properties", {}).get("eo:cloud_cover")
        return 101.0 if cloud is None else float(cloud)

    preferred_dates = preferred_dates or set()
    # Try scenes the GEE manifest already marked as clean first; they are the
    # most useful visual check of the export. Then fall back to cloud order.
    preferred = sorted(
        (item for item in candidates if date_key(item) in preferred_dates),
        key=lambda item: (cloud_key(item), date_key(item)),
    )
    others = sorted(
        (item for item in candidates if date_key(item) not in preferred_dates),
        key=lambda item: (cloud_key(item), date_key(item)),
    )
    for item in preferred + others[:12]:
        try:
            data, transform, crs = read_assets(item, bounds, ASSETS)
            scene_zones = zones_for_crs(zones, crs)
            layers = masks_and_indices(data)
            fraction = campus_fraction(layers, scene_zones, transform)
            if fraction >= min_fraction:
                return {
                    "item": item,
                    "data": data,
                    "layers": layers,
                    "transform": transform,
                    "crs": crs,
                    "zones": scene_zones,
                    "fraction": fraction,
                }
        except Exception:
            continue
    return None


def _add_outlines(ax: Any, zones: dict[str, Polygon]) -> None:
    for zone, geometry in zones.items():
        if zone == "0a_bangunan":
            continue
        exterior = np.asarray(geometry.exterior.coords)
        ax.plot(exterior[:, 0], exterior[:, 1], color="black", linewidth=0.6, alpha=0.7)
    roofs = zones["0a_bangunan"]
    polygons = [roofs] if roofs.geom_type == "Polygon" else list(getattr(roofs, "geoms", []))
    for polygon in polygons:
        if polygon.is_empty:
            continue
        exterior = np.asarray(polygon.exterior.coords)
        ax.plot(exterior[:, 0], exterior[:, 1], color="#00e5ff", linewidth=0.7)


def stretch_true_colour(rgb: np.ndarray, valid: np.ndarray, gamma: float = 0.9) -> np.ndarray:
    """Stretch an RGB reflectance stack with one range shared by all bands.

    Per-band stretching can amplify band differences and produce a strong
    colour cast. A single 2nd-98th percentile range across the three visible
    bands preserves the relative colour balance of soil, vegetation and roofs.
    """
    shown = np.where(valid[..., None], rgb, np.nan)
    if not np.isfinite(shown).any():
        return shown
    low = float(np.nanpercentile(shown, 2))
    high = float(np.nanpercentile(shown, 98))
    return np.clip((shown - low) / max(high - low, 1e-3), 0, 1) ** gamma


def render_panels(
    selected: dict[int, dict[str, Any]],
    output: Path,
    title: str = "Boardman campus: dated Landsat true colour, NDVI and NDBI",
) -> None:
    years = sorted(selected)
    if not years:
        return
    figure = plt.figure(figsize=(11.2, 2.6 * len(years)), constrained_layout=True)
    grid = GridSpec(len(years), 5, figure=figure, width_ratios=[1, 1, 1, 0.055, 0.055])
    axes = np.empty((len(years), 3), dtype=object)
    for row in range(len(years)):
        for column in range(3):
            axes[row, column] = figure.add_subplot(grid[row, column])
    cax_ndvi = figure.add_subplot(grid[:, 3])
    cax_ndbi = figure.add_subplot(grid[:, 4])
    images = {}
    for row, year in enumerate(years):
        chosen = selected[year]
        layers = chosen["layers"]
        transform = chosen["transform"]
        scene_zones = chosen["zones"]
        height, width = layers["valid"].shape
        west, south, east, north = array_bounds(height, width, transform)

        # Crop the display to a 1.2 km buffer so the campus is readable; zonal
        # statistics were already computed over the full 2 km window.
        crop = scene_zones["0_tapak_penuh"].buffer(1200).bounds
        col0 = max(0, int(round((crop[0] - west) / transform.a)))
        col1 = min(width, int(round((crop[2] - west) / transform.a)))
        row0 = max(0, int(round((crop[3] - north) / transform.e)))
        row1 = min(height, int(round((crop[1] - north) / transform.e)))
        display = (slice(row0, row1), slice(col0, col1))
        display_extent = (
            west + col0 * transform.a,
            west + col1 * transform.a,
            north + row1 * transform.e,
            north + row0 * transform.e,
        )
        valid = layers["valid"][display]
        rgb = np.dstack(
            [layers["red"][display], layers["green"][display], layers["blue"][display]]
        )
        rgb = stretch_true_colour(rgb, valid)
        for column, (array, label, cmap, limits) in enumerate(
            [
                (rgb, "True colour", None, (0, 1)),
                (layers["ndvi"][display], "NDVI", "RdYlGn", (-0.2, 0.8)),
                (layers["ndbi"][display], "NDBI", "coolwarm", (-0.4, 0.4)),
            ]
        ):
            ax = axes[row, column]
            if array.ndim == 3:
                ax.imshow(array, extent=display_extent)
            else:
                shown = np.where(valid, array, np.nan)
                image = ax.imshow(
                    shown, extent=display_extent, cmap=cmap, vmin=limits[0], vmax=limits[1]
                )
                images[column] = image
            _add_outlines(ax, scene_zones)
            ax.set_xticks([])
            ax.set_yticks([])
            if row == 0:
                ax.set_title(label, fontsize=16)
            if column == 0:
                date = str(chosen["item"]["properties"]["datetime"])[:10]
                ax.set_ylabel(f"{date}\nvalid {chosen['fraction']:.2f}", fontsize=12)
    for column, label, cax in [(1, "NDVI", cax_ndvi), (2, "NDBI", cax_ndbi)]:
        if column in images:
            bar = figure.colorbar(images[column], cax=cax)
            bar.set_label(label, fontsize=12)
            bar.ax.tick_params(labelsize=11)
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=170, bbox_inches="tight")
    plt.close(figure)


def render_paper_imagery(
    selected: dict[int, dict[str, Any]], output: Path, years: tuple[int, ...] = (2020, 2021, 2023)
) -> None:
    """Compact true-colour/NDVI panel for the printable manuscript."""
    available = [year for year in years if year in selected]
    if not available:
        return
    figure, axes = plt.subplots(2, len(available), figsize=(7.2, 4.6), constrained_layout=True)
    if len(available) == 1:
        axes = np.atleast_2d(axes).T
    for column, year in enumerate(available):
        chosen = selected[year]
        layers = chosen["layers"]
        transform = chosen["transform"]
        scene_zones = chosen["zones"]
        height, width = layers["valid"].shape
        west, south, east, north = array_bounds(height, width, transform)
        crop = scene_zones["0_tapak_penuh"].buffer(750).bounds
        col0 = max(0, int(round((crop[0] - west) / transform.a)))
        col1 = min(width, int(round((crop[2] - west) / transform.a)))
        row0 = max(0, int(round((crop[3] - north) / transform.e)))
        row1 = min(height, int(round((crop[1] - north) / transform.e)))
        display = (slice(row0, row1), slice(col0, col1))
        display_extent = (
            west + col0 * transform.a,
            west + col1 * transform.a,
            north + row1 * transform.e,
            north + row0 * transform.e,
        )
        valid = layers["valid"][display]
        rgb = np.dstack(
            [layers["red"][display], layers["green"][display], layers["blue"][display]]
        )
        rgb = stretch_true_colour(rgb, valid)
        panels = [
            (rgb, None, None),
            (layers["ndvi"][display], "RdYlGn", (-0.2, 0.8)),
        ]
        for row, (array, cmap, limits) in enumerate(panels):
            ax = axes[row, column]
            if array.ndim == 3:
                ax.imshow(array, extent=display_extent)
            else:
                shown = np.where(valid, array, np.nan)
                ax.imshow(
                    shown,
                    extent=display_extent,
                    cmap=cmap,
                    vmin=limits[0],
                    vmax=limits[1],
                )
            _add_outlines(ax, scene_zones)
            ax.set_xticks([])
            ax.set_yticks([])
            if row == 0:
                date = str(chosen["item"]["properties"]["datetime"])[:10]
                ax.set_title(date, fontsize=9)
            if column == 0:
                ax.set_ylabel("True colour" if row == 0 else "NDVI", fontsize=9)
    figure.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(figure)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chronology-years", nargs="+", type=int, default=list(range(2019, 2025)))
    parser.add_argument("--qa-years", nargs="+", type=int, default=[2023, 2024])
    parser.add_argument(
        "--manifest",
        type=Path,
        default=PROJECT_ROOT / "data/processed/research_common_inputs/aws_pdx_scene_manifest.csv",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=PROJECT_ROOT / "data/processed/boardman_scene_qa"
    )
    parser.add_argument("--skip-manifest", action="store_true")
    parser.add_argument("--skip-chronology", action="store_true")
    args = parser.parse_args(argv)

    zones, bounds = zones_utm()
    manifest = pd.read_csv(args.manifest)
    report: dict[str, Any] = {
        "site_id": SITE_ID,
        "scope": (
            "Independent Landsat 8/9 C2 L2 reads from the public Microsoft Planetary "
            "Computer archive. Small windows around the campus; no Earth Engine login."
        ),
        "utm_crs": UTM_CRS,
        "mask_rule": "QA_PIXEL bits 0-5 clear, QA_RADSAT==0, ST_QA<3 K, ST_CDIST>0.2 km",
    }
    tables: dict[str, pd.DataFrame] = {}

    if not args.skip_manifest:
        years = sorted({int(year) for year in args.qa_years})
        items = search(f"{min(years)}-06-01", f"{max(years)}-09-30")
        subset = manifest.loc[manifest.tahun.isin(years)]
        frame, summary = check_manifest(subset, items, zones, bounds)
        tables["manifest_comparison"] = frame
        report["manifest_comparison"] = summary
        print(
            f"Manifest QA: {summary['matched_rows']}/{summary['manifest_rows']} matched; "
            f"max |diff|={summary['max_absolute_difference']:.3f}"
        )

    if not args.skip_chronology:
        years = sorted(set(args.chronology_years))
        items = search(f"{min(years)}-06-01", f"{max(years)}-09-30")
        selected: dict[int, dict[str, Any]] = {}
        rows = []
        for year in years:
            clean_manifest = manifest.loc[
                manifest.tahun.eq(year) & manifest.campus_valid_fraction.ge(CLEAN_SCENE_FRACTION)
            ]
            preferred_dates = {str(value) for value in clean_manifest.date.unique()}
            chosen = choose_scene(items, year, zones, bounds, preferred_dates=preferred_dates)
            if chosen is None:
                print(f"{year}: no scene with sufficient campus coverage found")
                continue
            selected[year] = chosen
            metrics = zonal_metrics(chosen["layers"], chosen["zones"], chosen["transform"])
            date = str(chosen["item"]["properties"]["datetime"])[:10]
            for zone, values in metrics.items():
                rows.append(
                    {
                        "tahun": year,
                        "date": date,
                        "pc_id": chosen["item"]["id"],
                        "scene_cloud_cover_pct": chosen["item"]["properties"].get("eo:cloud_cover"),
                        "zona": zone,
                        **values,
                    }
                )
            print(
                f"{year}: {chosen['item']['id']} {date}, "
                f"campus valid {chosen['fraction']:.2f}, "
                f"campus NDVI {metrics['0_tapak_penuh']['ndvi']:.3f}"
            )
        if rows:
            tables["scene_zonal"] = pd.DataFrame(rows)
        figure_path = args.output_dir / "boardman_chronology_panels.png"
        render_panels(selected, figure_path)
        paper_figure_path = args.output_dir / "boardman_paper_imagery.png"
        render_paper_imagery(selected, paper_figure_path)
        chronology = {}
        for year, chosen in selected.items():
            campus = zonal_metrics(
                chosen["layers"], chosen["zones"], chosen["transform"]
            )["0_tapak_penuh"]
            chronology[str(year)] = {
                "pc_id": chosen["item"]["id"],
                "date": str(chosen["item"]["properties"]["datetime"])[:10],
                "scene_cloud_cover_pct": chosen["item"]["properties"].get("eo:cloud_cover"),
                "campus_valid_fraction": chosen["fraction"],
                "campus_ndvi": campus["ndvi"],
                "campus_ndbi": campus["ndbi"],
                "campus_lst_c": campus["lst"],
            }
        report["chronology"] = {
            "years": sorted(selected),
            "figure": str(figure_path),
            "paper_figure": str(paper_figure_path),
            "scenes": chronology,
        }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
    for name, table in tables.items():
        table.to_csv(args.output_dir / f"{name}.csv", index=False, float_format="%.4f")
    print(f"Written to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
