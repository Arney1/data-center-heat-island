# Research blueprint

**Working title:** Cross-site evaluation of Landsat-based land surface temperature estimation around three data centers

**Research question:** Do same-season Landsat NDVI and NDBI improve estimates of seasonal zonal LST when an entire data-center site is withheld from training?

Boardman, Quincy and Prineville form a comparative case study. The unit of analysis is a campus zone in one June–September season. The estimated quantity is land surface temperature in °C. The project measures transfer of a remote-sensing model across the three sites. Future-year forecasting, point-level prediction and heat attribution would require different data or research designs.

## DIP and evidence

Use `gee_scripts/03_common_lst_export.js` with `SITE_ID` set to `aws_pdx`, `h5_quincy2` and `meta_prineville`. Export one zonal table and one scene manifest per site. Keep the raw exports together in a separate directory and record the script commit, export date and study geometry. The script applies the same Landsat 8/9 product filters, June–September median, thermal and optical masks, UTM grid and zone definitions. It retains scene IDs and valid-pixel fractions for auditing. The 30 m output grid resamples the coarser source thermal observations. [Landsat catalog](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2)

The primary analysis requires finite LST, NDVI and NDBI, at least 70% valid coverage in the zonal composite, and at least one scene in that season that covers 70% of the campus with valid pixels. This initial coverage rule is a study choice. Report all excluded site-years and zone-years. Recheck conclusions with stricter rules, such as 80% zonal coverage or at least two qualifying scenes, using the same rows for the models within each comparison.

| Site | Evidence to reconcile before submission |
|---|---|
| Boardman | Reconciled in [`BOARDMAN_DATA_AUDIT.md`](BOARDMAN_DATA_AUDIT.md). The common export is complete (84/84 zone-years); its NDVI/NDBI change is confined to the campus zones and starts in 2021, while the rings stay stable. Independent pixel QA reproduces the 2023–2024 scene coverage, and dated imagery shows campus clearing by June 2021, before the March 2022 permit, plus building-scale change in 2022–2024. A replicate pass over all clean 2020–2024 scenes preserves the 2020→2021 NDVI separation. The legacy CSV does not reproduce this and is not independent evidence. |
| Quincy | Compare dated aerial imagery with the digitized roof outline and permit map. Treat 2016 as a candidate physical transition while the footprint match and operating date remain open. |
| Prineville | Reconciled in [`PRINEVILLE_CHRONOLOGY_AUDIT.md`](PRINEVILLE_CHRONOLOGY_AUDIT.md). The common export is complete (84/84 zone-years); campus NDVI/NDBI breaks most sharply in 2018 and the change is about ten times larger than in the rings. All 42 campus rows pass the primary coverage rule, while 41 of 42 ring rows fail it; per-scene QA attributes the loss to `ST_QA < 3 K`, not cloud. The legacy series is a near-duplicate and the reference pixels are a single 2025 date, so neither is independent confirmation. The 2018 break remains a candidate transition, not a construction date. |

## ML protocol

Use the training-zone mean, Random Forest with zone information, and the same Random Forest with NDVI and NDBI added. Site ID is available for the within-site year split. For site transfer, both RF variants omit site ID. Fit every model and baseline on the corresponding training fold only.

1. **Primary site holdout:** Train on both other sites and evaluate on all usable years at the withheld site. Repeat for each site.
2. **Year holdout:** Train on 2013–2022, then test 2023–2026 at the known sites.
3. **Joint holdout:** Train on 2013–2022 at the other two sites, then test 2023–2026 at the withheld site.

Report site-level MAE, RMSE, and signed bias (estimate minus observed), plus years and row counts. Use the change in MAE from RF without indices to RF with indices as the primary estimate of feature contribution. Repeat after excluding the full-campus aggregate, which overlaps its roof and non-roof subzones. Also evaluate the full-campus zone alone to compare the same zone type across sites when ring coverage differs. Treat repeated zones and years as dependent measurements. Plot model errors by site and year. If adding uncertainty intervals, define the resampling unit at the year or site level and report the limits imposed by having only three sites. [Blocked validation design](https://doi.org/10.1111/ecog.02881)

## Reproduce and check the outputs

From the project root, with the virtual environment active:

```bash
python -m dip_pipeline.ml.lst_research --export-dir PATH_TO_SIX_EXPORTS --output-dir data/processed/research_common_run
```

The command writes `coverage.csv`, `scores.csv` and `predictions.csv`. Review coverage and year overlap first. The scoring command stops when a required split or training baseline cannot be formed. Add `--min-coverage 0.80 --min-clean-scenes 2` for the stricter run, with a fresh output directory.

Run without `--export-dir` to reproduce the separate development experiment on the existing dashboard tables:

```bash
python -m dip_pipeline.ml.lst_research --output-dir data/processed/research_legacy_rerun
```

The legacy run used 252 zone-year rows and saved two tables in `data/processed/research_legacy_pilot/`. Its data came from different processing histories. The course dashboard and its land-cover classifiers can illustrate the DIP and ML workflow alongside the focused paper experiment.

## Standardized experiment results

On 4 December 2026, two Earth Engine Drive jobs exported the common zonal table and scene manifest for all three sites using the common protocol. The batch-run geometry used coordinates rounded to eight decimal places. The combined CSVs were split by `site_id` into the six inputs in `data/processed/research_common_inputs/`. The zonal exports contain 84 rows per site. The manifest contains 180 Boardman records and 278 records each for Quincy and Prineville, before the campus coverage test.

| Site held out | Zone-years retained | Site-only MAE, RF without indices → RF with indices | Campus-only site holdout MAE, same comparison |
|---|---:|---:|---:|
| Boardman | 84/84 | 6.96 → 2.73 °C | 9.03 → 4.69 °C |
| Quincy | 84/84 | 3.80 → 2.75 °C | 3.18 → 3.91 °C |
| Prineville | 43/84 | 9.83 → 4.69 °C | 10.01 → 5.02 °C |

The main and stricter runs retain 211 and 201 of 252 zone-years, respectively. The all-zone site holdout improves at all three sites under either coverage rule. Boardman and Prineville also improve with the campus-only comparison. Quincy reverses in the campus-only comparison under both rules. At Prineville, all 41 primary exclusions are distance-ring observations. The 500 m–1 km and 1–2 km rings have no qualifying year at the primary threshold, so report the all-zone and campus-only figures together. The result supports a site- and zone-dependent interpretation of transfer.

The input-level coverage, full score tables and held-out estimates are in `data/processed/research_common_run/` and `data/processed/research_common_strict/`. Keep the all-zone results and the matched-zone check together when comparing this experiment with prior studies.

## Manuscript and journal fit

Organize the paper around a study-area map, a data coverage table, a diagram of the three evaluation splits, an error table, and a plot of residuals by site and year. Explain differences that persist across coverage and zone checks. If the indices only help under some conditions, report where they help and where the baseline still performs best.

Start with a focused literature comparison covering Landsat LST around built infrastructure, spectral-index regression, and cross-site evaluation. Compare the finished draft against recent papers in **Jurnal Geografi Gea** and **Jurnal Penelitian Geografi**. Their official SINTA profiles list them at ranks 3 and 4, respectively. Confirm the scope and accreditation before submission. [Gea SINTA profile](https://sinta.kemdiktisaintek.go.id/journals/profile/4766) · [Jurnal Penelitian Geografi SINTA profile](https://sinta.kemdiktisaintek.go.id/journals/profile/12005)

**Readiness check:** All six exports are available and the comparisons run from the saved inputs. Boardman's dated-image, per-scene pixel, and clean-scene replicate checks are complete. Prineville's table audit and per-scene pixel QA are complete: the 2018 break is campus-localised, the ring-coverage loss is attributed to the QA gates, and the legacy series and single-date reference pixels are not independent confirmation. Before submission, finish the Quincy dated-image and footprint checks, add a Prineville dated high-resolution/permit check before any construction claim, review errors by site and year, and write the literature comparison and limitations around the three-site design.
