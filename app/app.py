"""Dashboard for the blueprint's Landsat LST cross-site regression study."""
import sys
from pathlib import Path

import folium
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from streamlit_folium import st_folium

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from dip_pipeline.config import SITES
from dip_pipeline.timeseries import load_zonal_timeseries

DATA_DIR = BASE_DIR / "data" / "processed"
RESEARCH_RUNS = {
    "Common coverage (70%, >=1 clean scene)": "research_common_run",
    "Strict sensitivity (80%, >=2 clean scenes)": "research_common_strict",
}
SITE_LABELS = {
    "aws_pdx": "AWS PDX Boardman",
    "h5_quincy2": "H5 Quincy II",
    "meta_prineville": "Meta Prineville",
}
MODEL_LABELS = {
    "zone_mean": "Training-zone mean",
    "rf_base": "RF + zone",
    "rf_indices": "RF + zone + NDVI/NDBI",
}
SPLIT_LABELS = {
    "site": "Site holdout (train on other two sites)",
    "year": "Year holdout (train 2013–2022; test 2023–2026)",
    "site_and_year": "Joint holdout (other sites, 2013–2022 → target site, 2023–2026)",
}
SCOPE_LABELS = {
    "all_zones": "All zones (primary)",
    "disjoint_zones": "Disjoint zones (exclude full-campus aggregate)",
    "campus_only": "Full-campus zone only",
}

st.set_page_config(page_title="Cross-site Landsat LST", page_icon="🛰️", layout="wide")
site_id = st.sidebar.selectbox("Target / study site", list(SITE_LABELS),
                               format_func=SITE_LABELS.get)
site = SITES[site_id]
page = st.sidebar.radio("Explore", ["Research results", "Overview",
                                    "LST, NDVI/NDBI & image coverage", "Study area"])
st.sidebar.caption("Landsat 8/9 Collection 2 Level-2 · June–September · 2013–2026")
st.sidebar.caption("30 m output grid; Landsat thermal source observations are coarser.")
st.title("Cross-site Landsat LST estimation")


def read_timeseries():
    filename = ("zonal_lst_timeseries_2013_2026.csv" if site_id == "aws_pdx"
                else f"{site_id}_timeseries.csv")
    saved = DATA_DIR / filename
    if site_id == "h5_quincy2":
        saved = DATA_DIR / "research_common_inputs" / "h5_quincy2_common_lst.csv"
    if saved.is_file():
        with st.sidebar.expander("Review another zonal time-series CSV"):
            uploaded = st.file_uploader("Upload a CSV", type="csv", key=f"ts_{site_id}")
    else:
        uploaded = st.sidebar.file_uploader("Upload a zonal time-series CSV", type="csv",
                                            key=f"ts_{site_id}")
    source = uploaded if uploaded is not None else saved
    if uploaded is None and not saved.is_file():
        return None
    try:
        frame = load_zonal_timeseries(source, site_id)
        st.sidebar.caption(f"Loaded {'uploaded' if uploaded is not None else 'saved'} CSV: {source.name}")
        return frame
    except (ValueError, OSError, UnicodeError) as error:
        st.error(f"The time-series CSV could not be loaded: {error}")
        return None


def read_availability():
    if site_id == "h5_quincy2":
        coverage = pd.read_csv(DATA_DIR / "research_common_run" / "coverage.csv")
        rows = coverage.loc[coverage.site_id.eq(site_id), ["tahun", "n_scenes", "n_clean_scenes"]]
        return rows.drop_duplicates().rename(columns={
            "n_scenes": "total_scene", "n_clean_scenes": "scene_bersih_70"
        }).sort_values("tahun")
    path = DATA_DIR / f"{site_id}_availability.csv"
    if not path.is_file():
        return None
    try:
        frame = pd.read_csv(path)
        needed = {"tahun", "total_scene", "scene_bersih_70"}
        if not needed.issubset(frame.columns):
            raise ValueError(f"Missing columns: {sorted(needed - set(frame.columns))}")
        if "site_id" in frame and not frame["site_id"].eq(site_id).all():
            raise ValueError(f"site_id must be {site_id}")
        for column in needed:
            frame[column] = pd.to_numeric(frame[column], errors="raise")
        if frame["tahun"].duplicated().any():
            raise ValueError("Duplicate years")
        return frame.sort_values("tahun")
    except (ValueError, OSError, UnicodeError) as error:
        st.error(f"The scene-availability CSV could not be loaded: {error}")
        return None


def read_research_run(run_name):
    directory = DATA_DIR / run_name
    scores = pd.read_csv(directory / "scores.csv")
    predictions = pd.read_csv(directory / "predictions.csv")
    coverage_path = directory / "coverage.csv"
    coverage = pd.read_csv(coverage_path) if coverage_path.is_file() else None
    score_columns = {"scope", "split", "site_id", "model", "n_train", "n_test",
                     "test_years", "mae_c", "rmse_c", "bias_c"}
    prediction_columns = {"scope", "split", "site_id", "tahun", "zona", "model",
                          "LST", "estimated_lst_c", "error_c"}
    if not score_columns.issubset(scores.columns):
        raise ValueError(f"Invalid scores.csv schema in {run_name}.")
    if not prediction_columns.issubset(predictions.columns):
        raise ValueError(f"Invalid predictions.csv schema in {run_name}.")
    if coverage is not None and not {"site_id", "tahun", "zona", "included"}.issubset(coverage.columns):
        raise ValueError(f"Invalid coverage.csv schema in {run_name}.")
    return scores, predictions, coverage


def site_map():
    lon, lat = site["campus_centroid"]
    result = folium.Map(location=[lat, lon], zoom_start=13, tiles="OpenStreetMap")
    folium.Polygon([[point[1], point[0]] for point in site["campus_bounds"]],
                   color="cyan", weight=3, tooltip="Study campus boundary").add_to(result)
    folium.Marker([lat, lon], tooltip=SITE_LABELS[site_id]).add_to(result)
    return result


def show_index_comparison(frame, zones):
    preferred = "0_tapak_penuh" if "0_tapak_penuh" in zones else zones[0]
    zone = st.selectbox("Zone for NDVI/NDBI comparison", zones,
                        index=zones.index(preferred), key=f"indices_{site_id}")
    series = frame.loc[frame.zona.eq(zone)].sort_values("tahun")
    figure = make_subplots(specs=[[{"secondary_y": True}]])
    figure.add_trace(go.Scatter(x=series.tahun, y=series.NDVI, mode="lines+markers",
                                name="NDVI"), secondary_y=False)
    figure.add_trace(go.Scatter(x=series.tahun, y=series.NDBI, mode="lines+markers",
                                name="NDBI"), secondary_y=True)
    figure.update_layout(title=f"NDVI and NDBI · {zone}", xaxis_title="Year",
                         legend={"orientation": "h", "y": 1.12})
    figure.update_yaxes(title_text="NDVI", secondary_y=False)
    figure.update_yaxes(title_text="NDBI", secondary_y=True)
    st.plotly_chart(figure, width="stretch")
    changes = []
    for index_name in ("NDVI", "NDBI"):
        valid = series.dropna(subset=[index_name])
        if valid.empty:
            changes.append({"Index": index_name, "Valid years": 0,
                            "First value": None, "Last value": None, "Change": None})
        else:
            changes.append({"Index": index_name, "Valid years": len(valid),
                            "First value": valid.iloc[0][index_name],
                            "Last value": valid.iloc[-1][index_name],
                            "Change": valid.iloc[-1][index_name] - valid.iloc[0][index_name]})
    st.dataframe(pd.DataFrame(changes), hide_index=True, width="stretch")
    st.caption("NDVI uses NIR and red; NDBI uses SWIR1 and NIR. They are not complements, so both can decrease. The axes use separate scales. Endpoint changes are descriptive; check scene manifests and valid-pixel support before interpreting them.")


def show_research_results():
    run_label = st.selectbox("Standardized export set", list(RESEARCH_RUNS))
    run_name = RESEARCH_RUNS[run_label]
    try:
        scores, predictions, coverage = read_research_run(run_name)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"Research outputs could not be loaded: {error}")
        st.info("Run `dip_pipeline.ml.lst_research` using all six common GEE exports first.")
        return

    split = st.selectbox("Evaluation split", list(SPLIT_LABELS),
                         format_func=SPLIT_LABELS.get)
    scope = st.selectbox("Zone scope", list(SCOPE_LABELS),
                         format_func=SCOPE_LABELS.get)
    selected = scores.loc[scores.scope.eq(scope) & scores.split.eq(split)].copy()
    target = selected.loc[selected.site_id.eq(site_id)].set_index("model")
    if target.empty or not {"zone_mean", "rf_base", "rf_indices"}.issubset(target.index):
        st.warning("This target site has no complete set of scores for the selected split and scope.")
        return

    target_row = target.loc["rf_indices"]
    base_mae = float(target.loc["rf_base", "mae_c"])
    index_mae = float(target.loc["rf_indices", "mae_c"])
    improvement = base_mae - index_mae
    st.caption(f"Target site: {SITE_LABELS[site_id]} · {run_label}. Positive ΔMAE means adding NDVI/NDBI reduced error versus RF + zone.")
    columns = st.columns(4)
    columns[0].metric("RF + NDVI/NDBI · MAE", f"{index_mae:.2f} °C")
    columns[1].metric("RF + NDVI/NDBI · RMSE", f"{target_row.rmse_c:.2f} °C")
    columns[2].metric("RF + NDVI/NDBI · bias", f"{target_row.bias_c:+.2f} °C")
    columns[3].metric("MAE reduction from indices", f"{improvement:+.2f} °C")

    model_order = ["zone_mean", "rf_base", "rf_indices"]
    detail = target.loc[model_order, ["n_train", "n_test", "test_years",
                                     "mae_c", "rmse_c", "bias_c"]].copy()
    detail.insert(0, "Model", [MODEL_LABELS[model] for model in model_order])
    detail = detail.rename(columns={"n_train": "Train rows", "n_test": "Test rows",
                                    "test_years": "Test years", "mae_c": "MAE (°C)",
                                    "rmse_c": "RMSE (°C)", "bias_c": "Bias (°C)"})
    st.dataframe(detail.reset_index(drop=True), hide_index=True, width="stretch")

    wide = selected.pivot(index="site_id", columns="model", values="mae_c")
    if {"rf_base", "rf_indices", "zone_mean"}.issubset(wide.columns):
        wide["MAE reduction (RF + zone → + indices, °C)"] = wide.rf_base - wide.rf_indices
        wide.index = wide.index.map(SITE_LABELS)
        st.subheader("Matched site comparison")
        st.dataframe(wide.rename(columns=MODEL_LABELS).reset_index(names="Target site"),
                     hide_index=True, width="stretch")

    if coverage is not None:
        summary = coverage.groupby("site_id").included.agg(
            total_rows="size", retained_rows="sum").reset_index()
        summary["excluded_rows"] = summary.total_rows - summary.retained_rows
        summary["site_id"] = summary.site_id.map(SITE_LABELS)
        st.subheader("Coverage and exclusions")
        st.caption("Coverage is the same for all models in a comparison. Main: zonal valid fraction ≥70% and ≥1 scene with ≥70% campus coverage. Strict sensitivity: ≥80% and ≥2 qualifying scenes.")
        st.dataframe(summary.rename(columns={"site_id": "Site", "total_rows": "Rows",
                                             "retained_rows": "Retained", "excluded_rows": "Excluded"}),
                     hide_index=True, width="stretch")
        with st.expander("Inspect zone-year coverage rows"):
            st.dataframe(coverage, hide_index=True, width="stretch")

    st.subheader("Held-out errors by year and zone")
    residual_model = st.selectbox("Residual model", model_order, index=2,
                                  format_func=MODEL_LABELS.get)
    residuals = predictions.loc[
        predictions.scope.eq(scope) & predictions.split.eq(split)
        & predictions.site_id.eq(site_id) & predictions.model.eq(residual_model)
    ]
    if residuals.empty:
        st.info("No held-out predictions are available for this selection.")
    else:
        figure = px.scatter(residuals, x="tahun", y="error_c", color="zona",
                            hover_data=["LST", "estimated_lst_c"],
                            labels={"tahun": "Test year", "error_c": "Estimate − observed LST (°C)",
                                    "zona": "Zone"},
                            title=f"{MODEL_LABELS[residual_model]} residuals · {SITE_LABELS[site_id]}")
        figure.add_hline(y=0, line_dash="dash", line_color="gray")
        st.plotly_chart(figure, width="stretch")
        st.caption("Positive residual means overestimation. Zone-years repeat within sites and are not independent observations; only three sites are available, so uncertainty claims must respect that limit.")


def show_overview():
    st.subheader("Research question")
    st.write("Do same-season Landsat NDVI and NDBI improve estimates of seasonal zonal LST when an entire data-center site is withheld from training?")
    st.write("The unit of analysis is a campus zone in one June–September season. The target is land surface temperature (°C), not air temperature, server heat, or a causal operational effect.")

    columns = st.columns(3)
    columns[0].metric("Study sites", "3")
    columns[1].metric("Site-year-zone rows", "252")
    columns[2].metric("Primary rows retained", "211 / 252")
    st.markdown("### Research pipeline")
    st.markdown("**DIP:** Landsat QA and thermal/optical masking → calibrated seasonal median composites → zonal LST, NDVI, NDBI, valid-pixel and scene-manifest exports.")
    st.markdown("**ML:** training-zone mean baseline → Random Forest with zone information → the same RF with NDVI and NDBI added.")
    st.markdown("**Evaluation:** site holdout, year holdout (2013–2022 → 2023–2026), and joint site-and-year holdout. The strict coverage run checks sensitivity to 80% zonal coverage and at least two qualifying scenes.")
    st.info("Adding NDVI and NDBI lowers site-holdout MAE at all three sites across eligible zones and on the full campus alone. Prineville retains one distance-ring observation under the primary rule.")
    st.caption("Canonical design: docs/RESEARCH_BLUEPRINT.md · Manuscript source: paper/main.typ")


if site_id == "h5_quincy2" or page == "Research results":
    st.info("Quincy · 12 December 2026 export · 4.76 ha including the eastern paved area. "
            "Primary site holdout: MAE fell from 4.09 to 2.60 °C across zones and from 3.88 to 1.67 °C for the campus alone.")

if page == "Research results":
    show_research_results()

elif page == "Overview":
    show_overview()

elif page == "LST, NDVI/NDBI & image coverage":
    frame = read_timeseries()
    if frame is None:
        st.info("No usable zonal time series is available. Upload a site-specific CSV from the sidebar.")
    else:
        if site_id == "aws_pdx":
            st.warning("Boardman's dashboard CSV is the legacy series. The common-export audit found a campus-localised NDVI/NDBI change starting in 2021, and the independent dated-image check shows campus clearing by June 2021 while the rings stay green. That clearing predates the March 2022 permit, so it is not a construction date. The legacy shift affects all zones and can recover in the rings; do not read it as construction evidence. See docs/BOARDMAN_DATA_AUDIT.md.")
        elif site_id == "h5_quincy2":
            st.warning("NAIP imagery shows fields in June 2015 and roofs by July 2017. The 2016 spectral change is a candidate transition. The opening date remains unverified.")
        else:
            st.warning("Prineville has years with few qualifying scenes and incomplete distance-ring coverage. Keep its scene manifest with any trend interpretation.")

        zones = frame.zona.unique().tolist()
        selected_zones = st.multiselect("Zones", zones,
                                        default=["0_tapak_penuh"] if "0_tapak_penuh" in zones else zones[:1])
        variable = st.selectbox("Quantity", ["LST", "NDVI", "NDBI"])
        if variable in {"NDVI", "NDBI"}:
            show_index_comparison(frame, zones)
        view = frame.loc[frame.zona.isin(selected_zones)]
        if not view.empty:
            st.line_chart(view.pivot(index="tahun", columns="zona", values=variable))
            st.dataframe(view.groupby("zona")[variable].agg(
                valid_years="count", mean="mean", minimum="min", maximum="max"),
                width="stretch")
            st.dataframe(view, hide_index=True, width="stretch")
            st.download_button("Download selected zone-years", view.to_csv(index=False),
                               file_name=f"{site_id}_zonal_timeseries.csv", mime="text/csv")

        availability = read_availability()
        if availability is not None:
            with st.expander("Annual image availability"):
                st.bar_chart(availability.set_index("tahun")[
                    ["total_scene", "scene_bersih_70"]])
                st.caption("A qualifying clean scene has at least 70% valid pixels over the campus. This count is a site-level screen, not a substitute for the per-zone composite valid_fraction in the common research export.")
                st.dataframe(availability, hide_index=True, width="stretch")

elif page == "Study area":
    st_folium(site_map(), height=520, use_container_width=True,
              key=f"study_area_{site_id}")
    st.caption("Configured campus boundary. The analysis uses the six campus/roof/remainder/distance zones defined by the common GEE export script; footprint and zone suitability still require review.")
    st.write(f"**Location:** {site['location']}")
    st.write("The 30 m output grid does not create independent 30 m thermal measurements; Landsat surface-temperature source observations are coarser.")
    st.caption("Shared zone definitions and export protocol: gee_scripts/03_common_lst_export.js")

st.divider()
st.caption("Cross-site Landsat LST estimation · DIP preprocessing + Random Forest regression")
