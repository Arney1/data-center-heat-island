# Cross-site Landsat LST estimation

This project is an observational **Digital Image Processing (DIP) + Machine Learning (ML)** study. The paper and primary dashboard follow [`docs/RESEARCH_BLUEPRINT.md`](docs/RESEARCH_BLUEPRINT.md) only.

> **Research question:** Do same-season Landsat NDVI and NDBI improve estimates of seasonal zonal land surface temperature when an entire data-center site is withheld from training?

The target is **LST in °C** for one campus zone and one June–September season. This is not air temperature, a point-level forecast, server waste heat, or a causal estimate of data-center operations.

## Focused method

### Digital image processing

[`gee_scripts/03_common_lst_export.js`](gee_scripts/03_common_lst_export.js) applies a common Landsat 8/9 Collection 2 Level-2 protocol at Boardman, Quincy, and Prineville:

1. QA and thermal-quality masking;
2. June–September median compositing on a common UTM grid;
3. zonal extraction of LST, NDVI, and NDBI;
4. scene-manifest export with scene IDs and valid-pixel coverage.

The 30 m output grid resamples coarser thermal observations; it does not create independent 30 m thermal measurements. Each site has 84 possible zone-years (14 years × six zones), for 252 rows before coverage filtering.

### Machine learning

[`dip_pipeline/ml/lst_research.py`](dip_pipeline/ml/lst_research.py) estimates LST with exactly three methods:

- **Training-zone mean** baseline;
- **RF + zone** (Random Forest with categorical zone information; site ID is included only for within-site year holdout);
- **RF + zone + NDVI/NDBI** (the same RF with the two same-season indices added; site ID is omitted for site transfer).

There is **no SVM experiment** in this research blueprint. The older pixel-level land-cover classifier/SVM code remains in the repository for legacy coursework, but is not used in the paper, its results, or the focused dashboard.

The evaluation designs are:

1. **Site holdout:** train on two sites, test all usable years at the third; repeat for all three sites.
2. **Year holdout:** train on 2013–2022, test 2023–2026 at known sites.
3. **Joint holdout:** train on 2013–2022 at the other two sites, test 2023–2026 at the withheld site.

Report site-level MAE, RMSE, and signed bias (`estimate − observed`). Compare the change in MAE from RF + zone to RF + zone + NDVI/NDBI using identical rows. `all_zones` is the primary scope; also review `disjoint_zones` (excluding the overlapping full-campus aggregate) and `campus_only`.

## Standardized results currently available

The common GEE exports retain **211/252** zone-years at the primary rule (zonal coverage ≥70%, and at least one scene with ≥70% valid campus coverage). All 41 exclusions are Prineville distance-ring rows. The strict sensitivity run (≥80% zonal coverage and ≥2 qualifying scenes) retains **201/252** rows.

Primary **all-zone site-holdout MAE (°C)** from `data/processed/research_common_run/scores.csv`:

| Held-out site | Training-zone mean | RF + zone | RF + zone + NDVI/NDBI | RF+indices RMSE | RF+indices bias |
|---|---:|---:|---:|---:|---:|
| Boardman | 6.95 | 6.96 | 2.73 | 3.73 | +1.53 |
| Quincy | 3.82 | 3.80 | 2.75 | 3.33 | +1.05 |
| Prineville | 9.84 | 9.83 | 4.69 | 5.18 | −4.69 |

The all-zone site holdout improves at all three sites when NDVI/NDBI are added. **The matched campus-only check is not uniform:** MAE changes from 9.03 to 4.69 °C at Boardman, 3.18 to 3.91 °C at Quincy, and 10.01 to 5.02 °C at Prineville. Keep this exception and the coverage sensitivity in the paper; do not summarize the result as a universal improvement.

Full scores, predictions, and coverage rows are in:

- Primary: `data/processed/research_common_run/`
- Strict sensitivity: `data/processed/research_common_strict/`
- Older mixed-provenance pilot: `data/processed/research_legacy_pilot/` (**exploration only; not the paper's primary evidence**)

## Reproduce the model tables

The six standardized inputs are already split by site in `data/processed/research_common_inputs/`. From the repository root, run with an installed project environment:

```bash
python -m dip_pipeline.ml.lst_research \
  --export-dir data/processed/research_common_inputs \
  --output-dir data/processed/research_common_rerun
```

Use a new or empty output directory. The command writes `scores.csv`, `predictions.csv`, and `coverage.csv`. To reproduce the strict coverage sensitivity, use a different output directory:

```bash
python -m dip_pipeline.ml.lst_research \
  --export-dir data/processed/research_common_inputs \
  --min-coverage 0.80 --min-clean-scenes 2 \
  --output-dir data/processed/research_strict_rerun
```

To collect a fresh export, run `gee_scripts/03_common_lst_export.js` once per `SITE_ID` in the Earth Engine Code Editor, download both the zonal CSV and scene manifest, and preserve the script revision, export date, geometry, and original files together. The Python run never fetches imagery or silently substitutes synthetic data.

### Boardman data audit

The Boardman common export, scene manifest, and legacy series are reconciled by
a reproducible audit:

```bash
python tools/boardman_data_audit.py
```

It writes `summary.json` and CSV tables to
`data/processed/boardman_data_audit/`. Findings and interpretation are in
[`docs/BOARDMAN_DATA_AUDIT.md`](docs/BOARDMAN_DATA_AUDIT.md). The headline: the
common NDVI/NDBI change is confined to the campus zones and starts in 2021,
the rings stay stable, and the legacy CSV does not reproduce that pattern.

An independent companion check reads the actual public Landsat pixels (no Earth
Engine login), reproduces the 2023–2024 per-scene campus coverage, and renders
dated panels:

```bash
python tools/boardman_scene_qa.py
```

Outputs go to `data/processed/boardman_scene_qa/`. The dated scenes show the
campus going from vegetated (August 2020) to a low-vegetation state by 9 June
2021, before the March 2022 zoning approval, and building-scale change in
2022–2024. To check that the thin 2023–2024 support is not driving the result,
sample every clean manifest scene:

```bash
python tools/boardman_scene_replicates.py
```

This writes `scene_replicates.csv` and `scene_replicates_summary.json`. Six
clean 2022 scenes are absent from the Planetary Computer archive, but all
available 2020–2024 replicates show the same low-vegetation state. This explains
the 2021 spectral onset but is not a verified construction or operating date.

### Prineville data audit

The Prineville common export, manifest, legacy series, availability CSV and
reference pixels are reconciled by:

```bash
python tools/prineville_data_audit.py
```

It writes `summary.json` and CSV tables to
`data/processed/prineville_data_audit/`; interpretation and limits are in
[`docs/PRINEVILLE_CHRONOLOGY_AUDIT.md`](docs/PRINEVILLE_CHRONOLOGY_AUDIT.md).
The headline: the campus NDVI/NDBI break is largest in 2018, the change is about
ten times larger inside the campus than in the rings, and all 42 campus
zone-years pass the primary coverage rule while 41 of 42 distance-ring rows fail
it. The legacy series is a near-duplicate of the common export (NDVI *r* = 0.996)
and the reference pixels all come from one 2025 date, so neither is independent
confirmation. The availability CSV also differs from the manifest by one clean
scene in 2021, 2022 and 2026.

A companion pixel check reads public Landsat scenes, recomputes campus coverage,
attributes ring-pixel loss to specific QA gates, and renders dated panels:

```bash
python tools/prineville_scene_qa.py
```

Outputs go to `data/processed/prineville_scene_qa/`. The 2018 spectral break is a
candidate physical transition, not a verified construction or operating date.

## Dashboard

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/app.py
```

The **Research results** page defaults to the standardized common exports and exposes the three holdout designs, three zone scopes, MAE/RMSE/bias, per-site matched comparisons, coverage exclusions, and residuals by year and zone. The time-series page is supplementary and clearly distinguishes the older dashboard CSVs from the common research exports.

## Paper and journal target

The editable Typst manuscript is [`paper/main.typ`](paper/main.typ); build it with:

```bash
typst compile paper/main.typ paper/main.pdf
```

The minimum target is a suitable **SINTA 3** journal; SINTA 2 is a stretch target, not a claim or guarantee. [`Jurnal Geografi Gea`](https://sinta.kemdiktisaintek.go.id/journals/profile/4766) is a candidate identified in the blueprint. Recheck current accreditation, scope, article requirements, and recent comparable papers before submission. See [`paper/README.md`](paper/README.md) for the readiness checklist.

## Limits to report

- The 500 m grid zones and years are repeated measurements, not independent observations. There are only three sites; do not overstate uncertainty or generalization.
- Prineville has no qualifying ring rows under the primary threshold. Report all-zone and matched campus-only results together.
- Quincy roof geometry and the candidate 2016 transition still need dated-image/permit checks. Prineville's per-year scene support, table audit and ring-coverage diagnosis are in [`docs/PRINEVILLE_CHRONOLOGY_AUDIT.md`](docs/PRINEVILLE_CHRONOLOGY_AUDIT.md): the 2018 spectral break is campus-localised, but it is not a verified construction or operating date. Boardman's exports, per-scene pixel QA, and dated-image check are in [`docs/BOARDMAN_DATA_AUDIT.md`](docs/BOARDMAN_DATA_AUDIT.md): the common NDVI/NDBI change is campus-localised and starts in 2021, the raw imagery shows campus clearing by June 2021, and the clearing predates the March 2022 permit. Do not convert that into a construction date.
- The common and strict exports improve provenance comparability, but do not turn satellite LST into air temperature or evidence of operational heat.

## Checks

```bash
python -m unittest discover -s tests -v
python -m pip check
```

The current Streamlit dashboard and paper do not use the legacy pixel-classification/SVM experiment. Its modules and documentation are retained separately rather than presented as part of the blueprint study.
