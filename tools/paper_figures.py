#!/usr/bin/env python3
"""Build the printable figures used in ``paper/main.typ``.

All figures are regenerated from saved project outputs; no network access is
needed. Run from the repository root:

    python tools/paper_figures.py

Outputs are written to ``paper/figures/`` as 300 dpi PNG files.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle
from pyproj import Transformer
from shapely import transform as shapely_transform
from shapely.geometry import Point, box, shape
from shapely.ops import unary_union

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
OUTPUT_DIR = PROJECT_ROOT / "paper" / "figures"
DATA = PROJECT_ROOT / "data" / "processed"
GEO = PROJECT_ROOT / "data" / "raw" / "geo"

SITE_LABELS = {
    "aws_pdx": "Boardman",
    "h5_quincy2": "Quincy",
    "meta_prineville": "Prineville",
}
SITE_ORDER = ["aws_pdx", "h5_quincy2", "meta_prineville"]
MODEL_LABELS = {
    "zone_mean": "Zone mean",
    "rf_base": "RF + zone",
    "rf_indices": "RF + zone + NDVI/NDBI",
}
MODEL_ORDER = ["zone_mean", "rf_base", "rf_indices"]
COLORS = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "grey": "#666666",
    "light_grey": "#D9D9D9",
}

TO_ALBERS = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)


def set_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
        }
    )


def save(fig: plt.Figure, name: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    fig.savefig(path)
    plt.close(fig)
    return path


def project_geometry(geometry):
    def project(coords: np.ndarray) -> np.ndarray:
        x, y = TO_ALBERS.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])

    return shapely_transform(geometry, project)


def fill_geometry(ax, geometry, facecolor, edgecolor, linewidth, alpha=1.0, zorder=1):
    parts = [geometry] if geometry.geom_type == "Polygon" else list(geometry.geoms)
    for part in parts:
        exterior = np.asarray(part.exterior.coords)
        ax.fill(
            exterior[:, 0],
            exterior[:, 1],
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=linewidth,
            alpha=alpha,
            zorder=zorder,
        )


def lonlat_extent(lon_min, lon_max, lat_min, lat_max) -> tuple[float, float, float, float]:
    lons = np.linspace(lon_min, lon_max, 13)
    lats = np.linspace(lat_min, lat_max, 13)
    grid_lon, grid_lat = np.meshgrid(lons, lats)
    x, y = TO_ALBERS.transform(grid_lon.ravel(), grid_lat.ravel())
    return float(x.min()), float(x.max()), float(y.min()), float(y.max())


def load_geo():
    states = json.loads((GEO / "us_states.geojson").read_text(encoding="utf-8"))
    counties = json.loads((GEO / "us_counties.geojson").read_text(encoding="utf-8"))
    state_shapes = {
        feature["properties"]["name"]: shape(feature["geometry"])
        for feature in states["features"]
    }
    county_shapes = [
        (feature["properties"]["STATE"], shape(feature["geometry"]))
        for feature in counties["features"]
        if feature["properties"]["STATE"] in {"41", "53", "16", "32", "06"}
    ]
    return state_shapes, county_shapes


def figure_study_area() -> Path:
    state_shapes, county_shapes = load_geo()
    fig, ax = plt.subplots(figsize=(5.4, 5.6))
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.99)

    for _, geometry in county_shapes:
        fill_geometry(
            ax,
            project_geometry(geometry),
            facecolor="#FAFAFA",
            edgecolor="#D6D6D6",
            linewidth=0.35,
            zorder=1,
        )
    for name in ("Oregon", "Washington", "Idaho", "Nevada", "California"):
        fill_geometry(
            ax,
            project_geometry(state_shapes[name]),
            facecolor="none",
            edgecolor="#333333",
            linewidth=0.9,
            zorder=2,
        )

    xmin, xmax, ymin, ymax = lonlat_extent(-122.7, -117.0, 43.2, 48.4)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)

    ax.text(
        *TO_ALBERS.transform(-121.7, 44.1),
        "OREGON",
        fontsize=10,
        color="#777777",
        alpha=0.8,
        ha="center",
        va="center",
        zorder=3,
    )
    ax.text(
        *TO_ALBERS.transform(-120.4, 47.7),
        "WASHINGTON",
        fontsize=10,
        color="#777777",
        alpha=0.8,
        ha="center",
        va="center",
        zorder=3,
    )
    ax.text(
        *TO_ALBERS.transform(-117.3, 45.4),
        "IDAHO",
        fontsize=9,
        color="#999999",
        alpha=0.8,
        ha="center",
        va="center",
        zorder=3,
    )

    sites = {
        "aws_pdx": (SITE_LABELS["aws_pdx"] + ", OR", "o", COLORS["blue"], (8, 8)),
        "h5_quincy2": (SITE_LABELS["h5_quincy2"] + ", WA", "s", COLORS["orange"], (8, 10)),
        "meta_prineville": (
            SITE_LABELS["meta_prineville"] + ", OR",
            "^",
            COLORS["green"],
            (8, -14),
        ),
    }
    site_coords = {}
    for site_id, (label, marker, color, offset) in sites.items():
        from dip_pipeline.config import SITES

        bounds = SITES[site_id]["campus_bounds"]
        lon = sum(point[0] for point in bounds) / len(bounds)
        lat = sum(point[1] for point in bounds) / len(bounds)
        x, y = TO_ALBERS.transform(lon, lat)
        site_coords[site_id] = (x, y)
        ax.scatter(
            [x],
            [y],
            s=48,
            marker=marker,
            color=color,
            edgecolor="white",
            linewidth=0.9,
            zorder=6,
        )
        ax.annotate(
            label,
            (x, y),
            xytext=offset,
            textcoords="offset points",
            fontsize=8.2,
            fontweight="bold",
            color="#222222",
            zorder=7,
            path_effects=[path_effects.withStroke(linewidth=2.6, foreground="white")],
        )

    # 50 km scale bar in the lower-left corner.
    x0 = xmin + 0.05 * (xmax - xmin)
    y0 = ymin + 0.055 * (ymax - ymin)
    bar = 50_000.0
    ax.plot([x0, x0 + bar], [y0, y0], color="#222222", lw=3.0, solid_capstyle="butt", zorder=8)
    ax.plot([x0, x0], [y0 - 2_500, y0 + 2_500], color="#222222", lw=1.2, zorder=8)
    ax.plot(
        [x0 + bar, x0 + bar],
        [y0 - 2_500, y0 + 2_500],
        color="#222222",
        lw=1.2,
        zorder=8,
    )
    ax.text(x0 + bar / 2, y0 + 5_500, "50 km", ha="center", va="bottom", fontsize=7)

    ax.annotate(
        "",
        xy=(0.945, 0.90),
        xytext=(0.945, 0.81),
        xycoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.1),
        zorder=8,
    )
    ax.text(
        0.945,
        0.915,
        "N",
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="bold",
    )

    # Locator inset: conterminous United States with Oregon/Washington marked.
    inset = fig.add_axes([0.60, 0.035, 0.37, 0.25], facecolor="white", zorder=10)
    conus_names = [
        name
        for name in state_shapes
        if name not in {"Alaska", "Hawaii", "Puerto Rico", "District of Columbia"}
    ]
    for name in conus_names:
        face = "#D9E8F5" if name in {"Oregon", "Washington"} else "#FFFFFF"
        fill_geometry(
            inset,
            project_geometry(state_shapes[name]),
            facecolor=face,
            edgecolor="#777777",
            linewidth=0.35,
            zorder=2,
        )
    ixmin, ixmax, iymin, iymax = lonlat_extent(-125.0, -66.5, 24.0, 49.5)
    inset.set_xlim(ixmin, ixmax)
    inset.set_ylim(iymin, iymax)
    inset.set_aspect("equal")
    inset.set_xticks([])
    inset.set_yticks([])
    for spine in inset.spines.values():
        spine.set_visible(True)
        spine.set_color("#CCCCCC")
        spine.set_linewidth(0.6)
    inset.add_patch(
        Rectangle(
            (xmin, ymin),
            xmax - xmin,
            ymax - ymin,
            fill=False,
            edgecolor=COLORS["vermillion"],
            linewidth=1.0,
            zorder=5,
        )
    )
    return save(fig, "fig01_study_area.png")


def figure_workflow() -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.3)
    ax.axis("off")

    def box(x, y, width, height, title, subtitle, color):
        patch = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.03,rounding_size=0.08",
            facecolor=color,
            edgecolor="#444444",
            linewidth=0.7,
            zorder=3,
        )
        ax.add_patch(patch)
        ax.text(
            x + width / 2,
            y + height * 0.63,
            title,
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            zorder=4,
        )
        ax.text(
            x + width / 2,
            y + height * 0.27,
            subtitle,
            ha="center",
            va="center",
            fontsize=6.3,
            color="#333333",
            zorder=4,
        )

    def arrow(x0, y0, x1, y1, style="-|>"):
        ax.add_patch(
            FancyArrowPatch(
                (x0, y0),
                (x1, y1),
                arrowstyle=style,
                mutation_scale=9,
                color="#555555",
                linewidth=0.9,
                zorder=2,
            )
        )

    width, height = 1.75, 1.0
    top = 2.65
    top_x = [0.10, 2.10, 4.10, 6.10, 8.10]
    top_boxes = [
        ("Landsat 8/9", "C2 L2, 2013–2026"),
        ("QA masking", "cloud, shadow, thermal"),
        ("Composite", "median Jun–Sep"),
        ("Zonal stats", "six zones"),
        ("Common export", "LST, NDVI, NDBI"),
    ]
    for x, (title, subtitle) in zip(top_x, top_boxes):
        box(x, top, width, height, title, subtitle, "#D9E8F5")
    for x in top_x[:-1]:
        arrow(x + width + 0.02, top + height / 2, x + width + 0.23, top + height / 2)

    bottom = 0.45
    bottom_x = [0.10, 2.10, 4.10, 6.10]
    bottom_boxes = [
        ("Site holdout", "2 sites → 1 site"),
        ("Year holdout", "2013–22 → 2023–26"),
        ("Joint holdout", "site + year"),
        ("Metrics", "MAE, RMSE, bias"),
    ]
    for x, (title, subtitle) in zip(bottom_x, bottom_boxes):
        box(x, bottom, width, height, title, subtitle, "#FCE8D5")

    # Data bus from the common export to the three evaluation designs.
    bus_y = 1.72
    source_x = top_x[-1] + width / 2
    ax.plot([source_x, source_x], [top, bus_y], color="#555555", linewidth=0.9, zorder=2)
    ax.plot(
        [bottom_x[0] + width / 2, source_x],
        [bus_y, bus_y],
        color="#555555",
        linewidth=0.9,
        zorder=2,
    )
    for x in bottom_x[:3]:
        arrow(x + width / 2, bus_y, x + width / 2, bottom + height, style="-|>")
    ax.text(
        source_x - 0.08,
        bus_y + 0.07,
        "test data",
        fontsize=6.2,
        color="#555555",
        ha="right",
        va="bottom",
    )

    for x in bottom_x[:-1]:
        arrow(x + width + 0.02, bottom + height / 2, x + width + 0.23, bottom + height / 2)

    ax.text(
        0.10,
        3.95,
        "Image protocol",
        fontsize=8.0,
        fontweight="bold",
        color="#33506E",
        ha="left",
        va="center",
    )
    ax.text(
        0.10,
        2.05,
        "Transfer evaluation",
        fontsize=8.0,
        fontweight="bold",
        color="#8A4B1E",
        ha="left",
        va="center",
    )
    return save(fig, "fig02_workflow.png")


def figure_model_mae() -> Path:
    scores = pd.read_csv(DATA / "research_common_revision" / "scores.csv")
    scores = scores.loc[scores.split.eq("site")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True)
    panels = [
        ("all_zones", "All zones"),
        ("campus_only", "Campus only"),
    ]
    colors = [COLORS["grey"], COLORS["sky"], COLORS["blue"]]
    x = np.arange(len(SITE_ORDER))
    width = 0.26
    for ax, (scope, title) in zip(axes, panels):
        frame = scores.loc[scores.scope.eq(scope)]
        pivot = frame.pivot(index="site_id", columns="model", values="mae_c").loc[SITE_ORDER]
        for index, model in enumerate(MODEL_ORDER):
            bars = ax.bar(
                x + (index - 1) * width,
                pivot[model],
                width,
                color=colors[index],
                label=MODEL_LABELS[model],
                edgecolor="white",
                linewidth=0.5,
            )
            ax.bar_label(bars, fmt="%.1f", fontsize=6.8, padding=1.5, color="#222222")
        ax.set_xticks(x, [SITE_LABELS[site] for site in SITE_ORDER])
        ax.set_title(title)
        ax.set_ylim(0, 12.2)
        ax.grid(axis="y", color="#E6E6E6", linewidth=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("MAE (°C)")
    handles = [Patch(facecolor=colors[i], label=MODEL_LABELS[MODEL_ORDER[i]]) for i in range(3)]
    fig.legend(
        handles=handles,
        loc="upper center",
        ncol=3,
        frameon=False,
        bbox_to_anchor=(0.5, 1.02),
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return save(fig, "fig03_model_mae.png")


def figure_predictions() -> Path:
    predictions = pd.read_csv(DATA / "research_common_revision" / "predictions.csv")
    predictions = predictions.loc[
        predictions.split.eq("site")
        & predictions.scope.eq("all_zones")
        & predictions.model.eq("rf_indices")
    ]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0), sharex=True, sharey=True)
    limits = (15, 56)
    for ax, site_id in zip(axes, SITE_ORDER):
        frame = predictions.loc[predictions.site_id.eq(site_id)]
        campus = frame.zona.str.startswith("0")
        for mask, label, color, marker in (
            (campus, "Campus", COLORS["vermillion"], "o"),
            (~campus, "Ring", COLORS["blue"], "s"),
        ):
            ax.scatter(
                frame.loc[mask, "LST"],
                frame.loc[mask, "estimated_lst_c"],
                s=13,
                alpha=0.72,
                color=color,
                marker=marker,
                edgecolor="white",
                linewidth=0.25,
                label=label,
            )
        ax.plot(limits, limits, color="#555555", linestyle="--", linewidth=0.8)
        ax.set_xlim(limits)
        ax.set_ylim(limits)
        ax.set_aspect("equal")
        ax.set_title(SITE_LABELS[site_id])
        ax.text(
            0.04,
            0.96,
            f"MAE {frame.error_c.abs().mean():.2f} °C\n"
            f"bias {frame.error_c.mean():+.2f} °C",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=7.2,
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#DDDDDD"),
        )
    axes[0].set_ylabel("Estimated LST (°C)")
    for ax in axes:
        ax.set_xlabel("Observed LST (°C)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return save(fig, "fig04_predictions.png")


def figure_boardman_timeseries() -> Path:
    yearly = pd.read_csv(DATA / "boardman_data_audit" / "yearly_summary.csv")
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 5.6), sharex=True)
    series = [
        ("NDVI", "NDVI", COLORS["green"]),
        ("NDBI", "NDBI", COLORS["vermillion"]),
        ("LST", "LST (°C)", COLORS["blue"]),
    ]
    for index, (column, label, color) in enumerate(series):
        ax = axes[index]
        ax.axvspan(2021, 2026.4, color="#F0E442", alpha=0.16, linewidth=0)
        ax.axvline(2022.25, color="#555555", linestyle=":", linewidth=1.0)
        ax.plot(
            yearly.tahun,
            yearly[f"campus_{column}"],
            marker="o",
            markersize=4,
            linewidth=1.7,
            color=color,
            label="Campus",
        )
        ax.plot(
            yearly.tahun,
            yearly[f"ring_{column}"],
            marker="s",
            markersize=3.5,
            linewidth=1.4,
            color=COLORS["grey"],
            label="Ring 0–2 km",
        )
        ax.set_ylabel(label)
        ax.grid(axis="y", color="#E8E8E8", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.text(
            0.015,
            0.93,
            f"({'abc'[index]})",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=9,
            fontweight="bold",
        )
        if index == 0:
            ax.legend(loc="lower left", frameon=False, ncol=2)
            ax.annotate(
                "zoning permit\nMarch 2022",
                xy=(2022.25, ax.get_ylim()[0]),
                xytext=(2022.55, ax.get_ylim()[0] + 0.18 * (ax.get_ylim()[1] - ax.get_ylim()[0])),
                fontsize=7,
                color="#555555",
                ha="left",
                va="bottom",
            )
    axes[-1].set_xlabel("Year")
    axes[-1].set_xlim(2012.5, 2026.5)
    axes[-1].set_xticks(range(2013, 2027, 2))
    fig.tight_layout()
    return save(fig, "fig05_boardman_timeseries.png")


def figure_residuals() -> Path:
    predictions = pd.read_csv(DATA / "research_common_revision" / "predictions.csv")
    frame = predictions.loc[
        predictions.split.eq("site")
        & predictions.scope.eq("all_zones")
        & predictions.model.eq("rf_indices")
    ]
    pivot = frame.pivot_table(
        index="site_id", columns="tahun", values="error_c", aggfunc="mean"
    ).loc[SITE_ORDER]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    image = ax.imshow(
        pivot.values,
        cmap="RdBu_r",
        vmin=-9,
        vmax=9,
        aspect="auto",
        interpolation="nearest",
    )
    for row in range(pivot.shape[0]):
        for column in range(pivot.shape[1]):
            value = pivot.values[row, column]
            if np.isfinite(value):
                color = "white" if abs(value) > 4.5 else "#222222"
                ax.text(
                    column,
                    row,
                    f"{value:+.1f}",
                    ha="center",
                    va="center",
                    fontsize=6.8,
                    color=color,
                )
    ax.set_xticks(range(pivot.shape[1]), [int(year) for year in pivot.columns])
    ax.set_yticks(range(pivot.shape[0]), [SITE_LABELS[site] for site in SITE_ORDER])
    ax.set_xlabel("Test year")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    colorbar = fig.colorbar(image, ax=ax, fraction=0.03, pad=0.015)
    colorbar.set_label("Bias (°C)", fontsize=8)
    colorbar.ax.tick_params(labelsize=7)
    fig.tight_layout()
    return save(fig, "fig06_residuals.png")


def main() -> int:
    set_style()
    paths = [
        figure_study_area(),
        figure_workflow(),
        figure_model_mae(),
        figure_predictions(),
        figure_boardman_timeseries(),
        figure_residuals(),
    ]
    for path in paths:
        print(path.relative_to(PROJECT_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
