# Boardman common-export data audit

Audit date: 11 December 2026. Scope: the saved `aws_pdx` common Landsat export,
its scene manifest, the legacy Boardman zonal CSV, and the derived built-up
trajectory. This is a table-level audit; it does not authenticate to Earth
Engine, inspect imagery, or verify construction records.

Status: **the common export passes schema and completeness checks. Its
NDVI/NDBI shift is localised to the campus zones and starts in 2021, while the
surrounding rings stay stable. The legacy CSV does not reproduce that pattern
and is not independent evidence. A 2021 onset and the exact construction
history remain unresolved and still require dated-image review.**

Reproduce:

```bash
python tools/boardman_data_audit.py
```

Outputs: `data/processed/boardman_data_audit/summary.json`,
`yearly_summary.csv`, `scene_support.csv`, and
`legacy_reconciliation.csv`. Regression tests:
`python -m unittest tests.test_boardman_data_audit -v`.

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
means 2023 index values must be reported with their scene counts and should be
checked against per-scene pixel QA before publication.

## What the audit supports

1. The Boardman common export is internally complete and passes the stated
   coverage rule for all 84 zone-years.
2. The NDVI/NDBI/EMIS change is spatially confined to the campus zones and
   persists through 2026; the rings remain near baseline.
3. The pattern is consistent with a vegetation-to-built surface transition and
   with local heating of the campus surface.
4. The legacy CSV cannot be used as a second data source or as construction
   evidence.

## What the audit does not support

1. A construction or operating date. The data break (2021) precedes the county
   zoning approval (March 2022), and no dated image review was performed.
2. A causal claim about data-center operations, servers, or waste heat. This is
   an observational land-surface signal, not an operational measurement.
3. Independent validation of the digitized campus/roof polygons or of the
   derived built-up trajectory. The trajectory is correlated with campus NDVI
   (*r* = −0.90) but is a project artifact, not a reference label.
4. A general claim beyond Boardman. These results apply to this site and these
   zones only.

## Remaining checks before submission

1. In GEE or dated aerial imagery, review the same polygons in 2020, 2021,
   2022, and 2023 (candidate Landsat dates are listed in
   [`BOARDMAN_CHRONOLOGY_AUDIT.md`](BOARDMAN_CHRONOLOGY_AUDIT.md)) and record
   whether clearing/grading is visible before the 2022 permit.
2. Run per-scene pixel QA over the campus for the low-clean years, especially
   2023 and 2024, and keep the image IDs with the export.
3. Match the polygon to the approved Z-2956-22 site plan if it becomes
   available; otherwise keep the parcel match explicitly unknown.
4. Keep the paper's Boardman wording descriptive: a localised surface change
   consistent with development, not a verified construction or operational
   effect.
