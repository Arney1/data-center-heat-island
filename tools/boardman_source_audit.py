#!/usr/bin/env python3
"""Fetch a compact, filtered public-source audit for the Boardman campus.

This is a source-discovery aid, not a parcel survey or a replacement for the
project's authenticated, pixel-level Earth Engine QA workflow.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import date
from pathlib import Path
from typing import Any

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
from dip_pipeline.config import SITES

ARCGIS_SERVICE_URL = (
    "https://services6.arcgis.com/MQGnkVpUbcAxMorv/"
    "ArcGIS/rest/services/Taxlots_wo_Ownership/FeatureServer"
)
STAC_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
STAC_COLLECTION = "landsat-c2-l2"
TIMEOUT_SECONDS = 45

# Only request parcel-identifying / non-sensitive fields. Match both ArcGIS
# field names and aliases because county schemas can expose either convention.
PARCEL_FIELD_GROUPS = {
    "taxlot": {"taxlot", "taxlotid", "taxlotno", "taxlotnum", "taxlotnumber"},
    "assessor_map": {"map", "mapno", "mapnumber", "assessormap", "taxmap", "taxmapno"},
    "parcel_id": {"parcelid", "parcelnumber", "account", "accountid", "acct", "acctnum"},
    "site_address": {"situs", "situsaddress", "siteaddress", "address"},
    "acres": {"acres", "acreage", "gisacres"},
}


def normalized(value: str) -> str:
    return "".join(character.lower() for character in value if character.isalnum())


def decode_json(response: requests.Response, source: str) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as error:
        content_type = response.headers.get("Content-Type", "unspecified")
        raise RuntimeError(
            f"{source} returned invalid or empty JSON "
            f"(HTTP {response.status_code}, content-type={content_type})"
        ) from error
    if not isinstance(payload, dict):
        raise TypeError(f"{source} returned JSON that is not an object")
    return payload


def get_json(url: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
    response = requests.get(
        url,
        params=params,
        timeout=TIMEOUT_SECONDS,
        headers={"User-Agent": "BoardmanSourceAudit/1.0 (research metadata query)"},
    )
    response.raise_for_status()
    payload = decode_json(response, url)
    if "error" in payload:
        error = payload["error"]
        if isinstance(error, dict):
            code = error.get("code", "unknown")
            message = error.get("message") or "no message supplied"
        else:
            code, message = "unknown", str(error) or "no message supplied"
        raise RuntimeError(f"ArcGIS error at {url}: code={code}, message={message}")
    return payload


def selected_parcel_fields(metadata: dict[str, Any]) -> tuple[dict[str, str], str | None]:
    fields = metadata.get("fields", [])
    chosen: dict[str, str] = {}
    object_id_field = metadata.get("objectIdField")

    for field in fields:
        if not isinstance(field, dict) or not field.get("name"):
            continue
        name = str(field["name"])
        alias = str(field.get("alias", ""))
        field_tokens = {normalized(name), normalized(alias)}
        if object_id_field is None and str(field.get("type", "")).endswith("OID"):
            object_id_field = name
        for output_label, aliases in PARCEL_FIELD_GROUPS.items():
            if output_label not in chosen and field_tokens & aliases:
                chosen[output_label] = name

    return chosen, object_id_field


def campus_geometry() -> dict[str, Any]:
    return {
        "rings": [SITES["aws_pdx"]["campus_bounds"]],
        "spatialReference": {"wkid": 4326},
    }


def query_parcels() -> dict[str, Any]:
    service = get_json(ARCGIS_SERVICE_URL, params={"f": "json"})
    layers = [layer for layer in service.get("layers", []) if isinstance(layer, dict)]
    layer = next(
        (item for item in layers if normalized(str(item.get("name", ""))) in {"taxlot", "taxlots"}),
        layers[0] if len(layers) == 1 else None,
    )
    if layer is None:
        available = [str(item.get("name", "unnamed")) for item in layers]
        raise RuntimeError(f"Could not identify the county taxlot layer; available layers: {available}")
    layer_url = f"{ARCGIS_SERVICE_URL}/{layer['id']}"
    metadata = get_json(layer_url, params={"f": "json"})
    fields, object_id_field = selected_parcel_fields(metadata)
    requested = list(dict.fromkeys(([object_id_field] if object_id_field else []) + list(fields.values())))
    out_fields = ",".join(requested) if requested else "*"

    features: list[dict[str, Any]] = []
    offset = 0
    while True:
        payload = get_json(
            f"{layer_url}/query",
            params={
                "f": "json",
                "where": "1=1",
                "geometry": json.dumps(campus_geometry(), separators=(",", ":")),
                "geometryType": "esriGeometryPolygon",
                "spatialRel": "esriSpatialRelIntersects",
                "inSR": 4326,
                "outFields": out_fields,
                "returnGeometry": "false",
                "resultOffset": offset,
                "resultRecordCount": 200,
            },
        )
        page = payload.get("features", [])
        features.extend(feature for feature in page if isinstance(feature, dict))
        if not payload.get("exceededTransferLimit") or not page:
            break
        offset += len(page)

    records = []
    for feature in features:
        attributes = feature.get("attributes", {})
        if not isinstance(attributes, dict):
            continue
        record = {
            label: attributes.get(field_name)
            for label, field_name in fields.items()
            if attributes.get(field_name) is not None
        }
        if object_id_field and attributes.get(object_id_field) is not None:
            record["object_id"] = attributes[object_id_field]
        records.append(record)

    schema_candidates = []
    for field in metadata.get("fields", []):
        if not isinstance(field, dict):
            continue
        name = str(field.get("name", ""))
        alias = str(field.get("alias", ""))
        combined = f"{name} {alias}".lower()
        if any(token in combined for token in ("tax", "parcel", "map", "account", "acre", "address", "situs")):
            schema_candidates.append({"name": name, "alias": alias})

    return {
        "source": layer_url,
        "spatial_test": "parcel intersects configured digitized campus polygon",
        "geometry_returned": False,
        "selected_fields": fields,
        "records": records,
        "schema_candidates": schema_candidates[:20] if not fields else [],
        "note": "County parcel data are a screening cross-check, not a legal survey.",
    }


def stac_request(payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(
        STAC_SEARCH_URL,
        json=payload,
        timeout=TIMEOUT_SECONDS,
        headers={"User-Agent": "BoardmanSourceAudit/1.0 (research metadata query)"},
    )
    response.raise_for_status()
    return decode_json(response, STAC_SEARCH_URL)


def stac_items_for_year(year: int) -> list[dict[str, Any]]:
    payload: dict[str, Any] = {
        "collections": [STAC_COLLECTION],
        "intersects": {
            "type": "Polygon",
            "coordinates": [SITES["aws_pdx"]["campus_bounds"]],
        },
        "datetime": f"{year}-06-01T00:00:00Z/{year}-10-01T00:00:00Z",
        "limit": 100,
    }
    page = stac_request(payload)
    items = [item for item in page.get("features", []) if isinstance(item, dict)]
    seen_next: set[str] = set()

    while True:
        next_link = next(
            (link for link in page.get("links", []) if isinstance(link, dict) and link.get("rel") == "next"),
            None,
        )
        if not next_link:
            break
        href = str(next_link.get("href", ""))
        if not href or href in seen_next:
            break
        seen_next.add(href)
        method = str(next_link.get("method", "GET")).upper()
        if method == "POST":
            response = requests.post(
                href,
                json=next_link.get("body", {}),
                timeout=TIMEOUT_SECONDS,
                headers={"User-Agent": "BoardmanSourceAudit/1.0 (research metadata query)"},
            )
        else:
            response = requests.get(
                href,
                timeout=TIMEOUT_SECONDS,
                headers={"User-Agent": "BoardmanSourceAudit/1.0 (research metadata query)"},
            )
        response.raise_for_status()
        page = decode_json(response, href)
        items.extend(item for item in page.get("features", []) if isinstance(item, dict))

    return items


def compact_scene(item: dict[str, Any]) -> dict[str, Any] | None:
    properties = item.get("properties", {})
    if not isinstance(properties, dict):
        return None
    acquired = properties.get("datetime")
    if not acquired:
        return None
    try:
        acquired_date = date.fromisoformat(str(acquired)[:10])
    except ValueError:
        return None

    cloud_cover = properties.get("eo:cloud_cover")
    if isinstance(cloud_cover, (int, float)):
        cloud_cover = round(float(cloud_cover), 2)
    else:
        cloud_cover = None

    result = {
        "date": acquired_date.isoformat(),
        "item_id": item.get("id"),
        "cloud_cover_pct_scene_wide": cloud_cover,
    }
    for output_key, property_key in (
        ("platform", "platform"),
        ("landsat_scene_id", "landsat:scene_id"),
        ("wrs_path", "landsat:wrs_path"),
        ("wrs_row", "landsat:wrs_row"),
        ("processing_level", "landsat:processing_level"),
    ):
        value = properties.get(property_key)
        if value is not None:
            result[output_key] = value
    return result


def query_scenes(start_year: int, end_year: int) -> dict[str, Any]:
    summaries = {}
    review_candidates = {}
    for year in range(start_year, end_year + 1):
        scenes = [
            scene
            for item in stac_items_for_year(year)
            if (scene := compact_scene(item)) is not None
        ]
        clouds = [
            scene["cloud_cover_pct_scene_wide"]
            for scene in scenes
            if scene.get("cloud_cover_pct_scene_wide") is not None
        ]
        landsat_8_9 = [
            scene for scene in scenes
            if str(scene.get("item_id", "")).startswith(("LC08", "LC09"))
            or str(scene.get("platform", "")).lower() in {"landsat-8", "landsat-9", "landsat 8", "landsat 9"}
        ]
        summaries[str(year)] = {
            "scene_count_all_landsat": len(scenes),
            "landsat_8_9_scene_count": len(landsat_8_9),
            "scene_wide_cloud_cover_pct_min": min(clouds) if clouds else None,
            "scene_wide_cloud_cover_pct_median": round(statistics.median(clouds), 2) if clouds else None,
        }
        review_candidates[str(year)] = sorted(
            landsat_8_9 or scenes,
            key=lambda scene: (
                scene["cloud_cover_pct_scene_wide"] is None,
                scene["cloud_cover_pct_scene_wide"] if scene["cloud_cover_pct_scene_wide"] is not None else 101,
                scene["date"],
            ),
        )[:3]

    return {
        "source": STAC_SEARCH_URL,
        "collection": STAC_COLLECTION,
        "spatial_test": "STAC item intersects configured digitized campus polygon",
        "season": "June 1 through September 30 (UTC)",
        "annual_summary": summaries,
        "clearest_review_candidates_by_year_max_3": review_candidates,
        "note": (
            "Only up to three low-scene-cloud candidates per year are listed, preferring Landsat 8/9; "
            "all-item counts can include Landsat 7 and intersecting adjacent WRS scenes. "
            "Scene-wide STAC cloud cover is metadata for image review only; it is not pixel-level QA. "
            "Run RUN_TERSEDIA in authenticated GEE for the project's clean-pixel scene counts."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-year", type=int, default=2013)
    parser.add_argument("--end-year", type=int, default=2026)
    parser.add_argument("--skip-parcels", action="store_true", help="Skip the Morrow County parcel query")
    parser.add_argument("--skip-stac", action="store_true", help="Skip the Landsat STAC query")
    args = parser.parse_args()
    if args.start_year > args.end_year:
        parser.error("--start-year must be less than or equal to --end-year")

    report: dict[str, Any] = {
        "site": "aws_pdx",
        "campus_polygon_vertices": len(SITES["aws_pdx"]["campus_bounds"]) - 1,
    }
    try:
        if not args.skip_parcels:
            report["county_parcels"] = query_parcels()
        if not args.skip_stac:
            report["landsat_stac"] = query_scenes(args.start_year, args.end_year)
    except (requests.RequestException, ValueError, RuntimeError, TypeError) as error:
        print(f"Source audit request failed ({type(error).__name__}): {error!r}", file=sys.stderr)
        return 2

    print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
