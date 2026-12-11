# Boardman common-export data audit

Audit date: 11 December 2026. Scope: the saved `aws_pdx` common Landsat export,
its scene manifest, the legacy Boardman zonal CSV, the derived built-up
trajectory, and an independent read of the public Landsat pixels in 2019–2024.
The table audit does not authenticate to Earth Engine; the companion scene QA
does not use Earth Engine either. Neither verifies construction records.

Status: **the common export passes schema and completeness checks. Its
NDVI/NDBI shift is localised to the campus zones and starts in 2021, while the
surrounding rings stay stable. An independent read of the public Landsat
archive reproduces the scene mask (35/37 comparisons, max difference 0.008) and
shows a real, campus-localised vegetation loss between 9 August 2020 and
9 June 2021 (the earliest clean 2021 scene is already low). That clearing
predates the 29 March 2022 zoning approval, so it still cannot be labelled the
construction start. All clean-scene replicates for 2020–2024 preserve the
2020→2021 NDVI separation. Building-scale change appears in the 2022–2024
imagery, strongest in the true-colour panels. The legacy CSV does not reproduce the
pattern and is not independent evidence.**

Reproduce:

```bash
python tools/boardman_data_audit.py
python tools/boardman_scene_qa.py
python tools/boardman_scene_replicates.py
```

Outputs: `data/processed/boardman_data_audit/summary.json`,
`yearly_summary.csv`, `scene_support.csv`, and
`legacy_reconciliation.csv`; plus
`data/processed/boardman_scene_qa/{summary.json,manifest_comparison.csv,scene_zonal.csv,boardman_chronology_panels.png,boardman_paper_imagery.png,scene_replicates.csv,scene_replicates_summary.json}`.
Regression tests:
`python -m unittest tests.test_boardman_data_audit tests.test_boardman_scene_qa tests.test_boardman_scene_replicates -v`.

## Inputs and checks

| Input | Rows | Used for |
|---|---:|---|
| `research_common_inputs/aws_pdx_common_lst.csv` | 84 | Zone-year LST, NDVI, NDBI, EMIS, coverage |
| `research_common_inputs/aws_pdx_scene_manifest.csv` | 180 | Per-scene dates and campus valid fractions |
| `zonal_lst_timeseries_2013_2026.csv` | 84 | Legacy reconciliation only |
| `builtup_expansion_trajectory.csv` | — | Derived context only |

All 16 validation checks pass: expected site ID, 14 years (2013–2026), six
expected zones, 84 unique zone-years, finite metrics, coverage in [0, 1],
unique scene IDs, dates inside June–September of the labelled year, and
matching legacy row count. The common export retains **84/84** Boardman
zone-years at `valid_fraction = 1.00` in every row; no Boardman row is dropped
by the primary 70% coverage rule.

## The NDVI/NDBI shift is campus-localised

Campus zones are `0_tapak_penuh`, `0a_bangunan`, and `0b_sisa_tapak`. Ring
zones are `1_0-500m`, `2_500-1000m`, and `3_1-2km`.

| Indicator (zone mean) | 2013–2020 | 2021–2026 | Change |
|---|---:|---:|---:|
| Campus NDVI | 0.706 | 0.152 | **−0.554** |
| Ring NDVI | 0.595 | 0.576 | −0.019 |
| Campus NDBI | −0.330 | −0.007 | +0.322 |
| Ring NDBI | −0.237 | −0.245 | −0.009 |
| Campus LST (°C) | 32.50 | 42.22 | +9.72 |
| Ring LST (°C) | 36.07 | 36.22 | +0.15 |
| Campus EMIS | 0.983 | 0.974 | −0.009 |
| Ring EMIS | 0.975 | 0.975 | 0.000 |

The campus change is about **29× larger** than the ring change for NDVI. The
campus-minus-ring NDVI gap first turns negative in **2021** and stays negative.
That spatial pattern is what a local land-cover change looks like; a regional
drought or a scene-processing shift would affect the rings too.

The break year is the largest year-over-year campus NDVI drop:

| Year | Campus NDVI | Ring NDVI | Campus LST | Ring LST | Clean scenes / total |
|---:|---:|---:|---:|---:|---:|
| 2019 | 0.720 | 0.623 | 32.1 | 35.5 | 6 / 12 |
| 2020 | 0.751 | 0.611 | 30.5 | 35.2 | 4 / 11 |
| **2021** | **0.339** | 0.592 | 42.6 | 35.8 | 7 / 10 |
| 2022 | 0.275 | 0.624 | 45.6 | 36.0 | 10 / 15 |
| 2023 | 0.089 | 0.596 | 47.2 | 39.2 | 4 / 17 |
| 2024 | 0.068 | 0.592 | 33.7 | 31.9 | 5 / 20 |
| 2025 | 0.077 | 0.602 | 42.7 | 36.3 | 6 / 18 |
| 2026 | 0.064 | 0.596 | 41.5 | 36.4 | 8 / 18 |

Two cautions follow from this table:

- **2021 is the data break, not a verified construction date.** The county
  zoning approval is dated 29 March 2022, one season later. Site preparation,
  an earlier phase, or a compositing effect are all still possible. Do not
  relabel 2021 as the construction start from these tables alone.
- **LST is noisier than the indices.** 2024 is a clear outlier: campus LST falls
  to 33.7 °C while campus NDVI stays near its low 2023–2026 level. Report
  multi-year means and per-year scene counts rather than a single-year LST jump.

## The legacy series is not a second, independent dataset

The legacy Boardman CSV has the same 84 rows but different provenance and
values. It does not reproduce the campus-localised pattern.

| Comparison (84 matched rows) | Pearson *r* | Mean absolute difference | Common mean | Legacy mean |
|---|---:|---:|---:|---:|
| NDVI | 0.72 | 0.285 | 0.528 | 0.260 |
| NDBI | 0.58 | 0.138 | −0.216 | −0.100 |
| LST (°C) | 0.41 | 3.75 | 36.40 | 33.72 |
| EMIS | 0.46 | 0.014 | 0.977 | 0.963 |

The legacy NDVI drop peaks in 2022, not 2021, and changes the rings almost as
much as the campus (campus −0.132, ring −0.104; ratio 1.3×). The legacy rings
also partly recover after 2024. In other words, the legacy shift is closer to a
regional/compositing pattern than to a campus footprint. **It should not be
cited as independent support for construction, and it should not be mixed with
the common export in one result table.** The common export remains primary; the
legacy series is exploration only.

## Scene support is uneven even when the composite is valid

`valid_fraction` describes the per-zone median composite, not any single
scene. `campus_valid_fraction` describes per-scene support. A year can have a
fully valid composite and still rest on few high-coverage scenes.

| Year | Scenes | Clean (≥0.70) | Partial (0.30–0.70) | Low (<0.30) | Clean share |
|---:|---:|---:|---:|---:|---:|
| 2013 | 8 | 5 | 0 | 3 | 0.63 |
| 2014 | 8 | 7 | 0 | 1 | 0.88 |
| 2015 | 8 | 4 | 0 | 4 | 0.50 |
| 2016 | 10 | 6 | 0 | 4 | 0.60 |
| 2017 | 9 | 4 | 0 | 5 | 0.44 |
| 2018 | 16 | 5 | 3 | 8 | 0.31 |
| 2019 | 12 | 6 | 1 | 5 | 0.50 |
| 2020 | 11 | 4 | 0 | 7 | 0.36 |
| 2021 | 10 | 7 | 0 | 3 | 0.70 |
| 2022 | 15 | 10 | 1 | 4 | 0.67 |
| 2023 | 17 | **4** | 0 | **13** | **0.24** |
| 2024 | 20 | **5** | 0 | **15** | **0.25** |
| 2025 | 18 | 6 | 3 | 9 | 0.33 |
| 2026 | 18 | 8 | 0 | 10 | 0.44 |

Clean campus scenes range from 4 to 10 per year. Eight years fall below five
clean scenes or below half clean coverage. The 2023 shift year is the thinnest
post-2020 support (4 clean of 17 scenes). This does **not** make the export
invalid under the stated rule, which requires at least one clean scene, but it
means 2023 index values must be reported with their scene counts. The
independent per-scene QA below confirms that this support limit is real rather
than a masking error.

## Independent per-scene pixel QA (2023–2024)

`tools/boardman_scene_qa.py` reads small windows from the public Microsoft
Planetary Computer Landsat Collection 2 Level-2 archive (Landsat 8/9), over the
same six polygons and the same UTM grid. It applies the same mask rule as the
export: `QA_PIXEL` bits 0–5 clear, `QA_RADSAT == 0`, `ST_QA < 3 K`, and
`ST_CDIST > 0.2 km`. Adjacent path-045 scenes over this site are delivered in
UTM zone 10, so the polygons are reprojected to the scene CRS before masking.

| Manifest year | Rows | Matched | Not in public STAC | Max abs. difference | Mean abs. difference | Pearson *r* |
|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 17 | 16 | 1 | 0.008 | 0.0006 | 0.99999 |
| 2024 | 20 | 19 | 1 | 0.006 | 0.0006 | 0.99999 |
| **Total** | **37** | **35** | **2** | **0.008** | **0.0006** | **0.99999** |

Both unavailable scenes already carry `campus_valid_fraction = 0.0` in the
manifest, so no usable scene is lost. **The independent mask reproduces the
GEE per-scene coverage almost exactly.** The thin 2023 and 2024 support (4/17
and 5/20 clean scenes) is therefore a real archive/cloud limitation, not a
masking error. Per-scene rows are in `manifest_comparison.csv`.

## Dated imagery, 2019–2024

One low-cloud summer scene per year was selected from the clean manifest dates
and read directly from the public archive. All seven zone means are in
`scene_zonal.csv`; the figure is `boardman_chronology_panels.png`.

| Date | Scene | Cloud % | Campus valid | Campus NDVI | Campus NDBI | Campus LST °C |
|---|---|---:|---:|---:|---:|---:|
| 2019-08-07 | `LC08_L2SP_044028_20190807_02_T1` | 0.61 | 1.00 | 0.619 | −0.238 | 43.9 |
| 2020-08-09 | `LC08_L2SP_044028_20200809_02_T1` | 0.09 | 1.00 | 0.796 | −0.445 | 30.4 |
| **2021-07-11** | `LC08_L2SP_044028_20210711_02_T1` | 0.00 | 1.00 | **0.293** | −0.027 | 55.0 |
| 2022-07-22 | `LC09_L2SP_044028_20220722_02_T1` | 0.00 | 1.00 | 0.276 | **+0.103** | 43.3 |
| 2023-07-01 | `LC08_L2SP_044028_20230701_02_T1` | 0.00 | 1.00 | 0.074 | +0.021 | 49.3 |
| 2024-08-04 | `LC08_L2SP_044028_20240804_02_T1` | 0.09 | 1.00 | 0.065 | −0.026 | 47.7 |

In the same 2021 scene the campus NDVI is 0.293 while the 0–500 m, 500–1000 m,
and 1–2 km rings are 0.595, 0.552, and 0.560. The campus is already bare while
the surrounding irrigated fields remain green. The true-colour, NDVI, and NDBI
panels show the same sequence: a vegetated campus in 2019–2020, a bare strip in
2021, a positive-NDBI core in 2022, and a bright elongated roof by 2023–2024.

What this changes:

- **The 2021 onset is not a compositing artefact.** It is present in raw
  single-scene pixels, so the annual NDVI drop corresponds to a real surface
  change.
- **The change is local and starts before the permit.** Vegetation loss is
  already visible on 9 June 2021, more than nine months before the 29 March 2022
  zoning approval. The imagery cannot distinguish agricultural fallowing,
  field preparation, or early site work; it only shows that the campus field
  was taken out of vegetation before approval.
- **Building-scale change appears after approval.** Campus NDBI turns positive
  in 2022 and a bright roof is visible in 2023–2024, consistent with the
  permitted development. Per-scene NDBI is not monotonic (the 2024 replicate
  mean is slightly negative), so the roof-scale reading rests on the
  true-colour sequence and the 2022 NDBI, not on one index trend. This is still
  not a verified construction or operating date.

Single-scene NDVI and NDBI agree with the annual composite to within about 0.04
on average. Single-scene LST does **not**: it differs from the composite by
about 7 °C on average and by up to 14 °C, because the acquisition time and
thermal state differ. Use the indices for the chronology; do not read a
single-scene LST jump as an operational heat signal.

## All clean-scene replicates, 2020–2024

The one-scene-per-year panel could hide an unusual acquisition. To check that,
`tools/boardman_scene_replicates.py` reads **every** manifest scene with
`campus_valid_fraction >= 0.70` for 2020–2024, using the same public archive and
mask. It reads 4 + 7 + 4 + 4 + 5 = 24 scenes. The 2022 manifest has 10 clean
scenes, but six (2022-06-28, 07-14, 08-15, 08-23, 09-08, 09-16) return 404 from
the Planetary Computer item API and cannot be read without another archive or
credentials; the remaining four are used.

| Year | Clean manifest | Read | Campus NDVI mean (range) | Campus NDBI mean (range) | Ring NDVI mean |
|---:|---:|---:|---|---|---:|
| 2020 | 4 | 4 | 0.672 (0.515–0.796) | −0.306 (−0.445 to −0.140) | 0.568 |
| 2021 | 7 | 7 | 0.346 (0.293–0.385) | −0.070 (−0.099 to −0.027) | 0.545 |
| 2022 | 10 | 4 | 0.284 (0.260–0.330) | +0.100 (0.094–0.104) | 0.605 |
| 2023 | 4 | 4 | 0.086 (0.074–0.092) | +0.016 (0.009–0.021) | 0.591 |
| 2024 | 5 | 5 | 0.068 (0.057–0.074) | −0.027 (−0.030 to −0.026) | 0.496 |

The year separation is not an artefact of scene choice. The **lowest 2020 campus
NDVI (0.515) is still above the highest 2021 value (0.385)**, and the 2021
spread (±0.03) is small relative to the 2020→2021 drop. The 2022 scenes remain
in the low-vegetation range and overlap the lower 2021 values, which fits
clearing plus early site work rather than a completed campus. The 2023 and 2024
ranges are tight (standard deviations 0.008 and 0.007) and well below 2022,
so the thin 2023–2024 clean-scene support does not produce a wide result.

The per-scene LST spread is much wider than the index spread: 2021 ranges from
19.1 to 55.0 °C, 2023 from 44.6 to 56.2 °C, and 2024 from 28.1 to 47.7 °C.
That is acquisition-time and surface-state noise, not an operational heat
signal. Keep LST claims at the multi-year composite level and report the scene
counts. NDBI also is not monotonic across the 2023–2024 replicates, so use the
true-colour panels for the roof-scale reading.

## What the audit supports

1. The Boardman common export is internally complete and passes the stated
   coverage rule for all 84 zone-years.
2. The NDVI/NDBI/EMIS change is spatially confined to the campus zones and
   persists through 2026; the rings remain near baseline.
3. The independent public-archive read reproduces the per-scene campus coverage
   for 2023–2024 to within 0.008, so the weak-support flags are genuine.
4. Dated single scenes show the campus going from vegetated (August 2020) to a
   low-vegetation state (June 2021) while the rings stay green, and show
   building-scale change in 2022–2024. The 2021 onset is therefore a real
   land-cover change, not only a composite statistic.
5. The pattern is consistent with a vegetation-to-built surface transition and
   with local heating of the campus surface.
6. The legacy CSV cannot be used as a second data source or as construction
   evidence.

## What the audit does not support

1. A construction or operating date. Clearing is already visible by 9 June
   2021, before the 29 March 2022 zoning approval, and the imagery cannot say
   whether that clearing was agricultural, preparatory, or unauthorised. The
   later building-scale change is consistent with the permitted project but is
   not a permit or commissioning record.
2. A causal claim about data-center operations, servers, or waste heat. This is
   an observational land-surface signal, not an operational measurement.
3. Independent validation of the digitized campus/roof polygons or of the
   derived built-up trajectory. The trajectory is correlated with campus NDVI
   (*r* = −0.90) but is a project artifact, not a reference label.
4. A general claim beyond Boardman. These results apply to this site and these
   zones only.

## Remaining checks before submission

1. Match the polygon to the approved Z-2956-22 site plan if it becomes
   available; otherwise keep the parcel match explicitly unknown.
2. Keep the paper's Boardman wording descriptive: a localised surface change
   consistent with development, not a verified construction or operational
   effect.
3. The clean-scene replicate check is done for 2020–2024. If more imagery is
   added, extend the same script rather than relying on one scene per year; the
   2023–2024 archive gaps and the six unavailable 2022 items remain.
