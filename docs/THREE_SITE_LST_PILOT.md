# Three-site DIP and LST regression pilot

The pilot asks whether Landsat NDVI and NDBI improve estimates of seasonal
zonal land-surface temperature at a held-out site. The input is one row per
zone and year. The indices are from the target year, so the experiment is a
historical estimation test. A point-level experiment would require pixel data.

## Local data audit

| Site | Evidence reviewed | Outstanding check |
|---|---|---|
| Boardman | The common export has 84/84 zone-years. Its NDVI/NDBI change is confined to the campus zones and begins in 2021; the surrounding rings stay stable. Independent public-archive pixel QA reproduces the 2023–2024 scene coverage, and dated scenes show campus clearing by 9 June 2021 while the rings stay green, with building-scale change in 2022–2024. A replicate pass over all clean 2020–2024 scenes preserves the 2020→2021 NDVI separation. The legacy CSV's shift affects all zones and does not reproduce this pattern. See [`BOARDMAN_DATA_AUDIT.md`](BOARDMAN_DATA_AUDIT.md). | The clearing predates the March 2022 permit and is not a verified construction date. The 2023–2024 clean-scene support remains thin, and the Z-2956-22 site-plan overlay is still optional/unverified. |
| Quincy | The expanded 4.76 ha campus export has 84/84 zone-years. Campus NDVI falls from 0.776 in 2015 to 0.077 in 2016 and campus LST rises from 33.94 to 43.83 °C while the rings rise by about 0.4 °C. The earlier 2.78 ha polygon remains an archived boundary-sensitivity run (campus-only MAE 3.18→3.91 °C); with the expanded polygon, campus-only MAE falls from 3.88 to 1.67 °C (primary). Independent scene QA re-read 26 clean 2015–2017 scenes on the earlier polygon and reproduced the manifest coverage exactly (26/26, maximum difference 0.000); 2015 and 2016 campus NDVI ranges do not overlap. NAIP shows crop rows in 2015 and the roof complex in 2017. See [`QUINCY_CHRONOLOGY_AUDIT.md`](QUINCY_CHRONOLOGY_AUDIT.md). | The expanded footprint is applied as a fixed mask to all years. Roof geometry and the official site plan still need matching. Keep 2016 as a candidate physical transition; the building's opening date remains unverified. |
| Prineville | The common export has 84/84 zone-years. Campus NDVI/NDBI falls most sharply in 2018 and the change is about ten times larger than in the rings; all 42 campus zone-years pass the primary coverage rule while 41 of 42 ring rows fail it. The legacy series is a near-duplicate of the common export (NDVI *r* = 0.996), and the 164 reference pixels all come from 2025-07-19 (49 vegetation, 43 built-up, 60 bare soil, 12 water) with only five water IDs. The availability CSV differs from the manifest by one clean scene in 2021, 2022 and 2026. See [`PRINEVILLE_CHRONOLOGY_AUDIT.md`](PRINEVILLE_CHRONOLOGY_AUDIT.md). | The 2018 spectral break is a candidate physical transition, not a verified construction or operating date. Check original reference polygons and dated high-resolution imagery before field-accuracy claims. The label source is from the same sensor family as the predictors. |

[Genesis site plan](https://ecology.wa.gov/getattachment/68ce68d0-598a-4504-b900-edb7d2022517/20151223YahooNoticeofConstructionApp.pdf#page=36) · [2015 Washington NAIP imagery](https://imagery.geoplatform.gov/iipp/rest/services/NAIP/NAIP2015_CONUS/ImageServer)

## Executed experiment

Run `python -m dip_pipeline.ml.lst_pilot` from the project root. The first
experiment trains on 2013–2022 from all three sites and tests on 2023–2026.
The second holds out both the target site and the test years. Each transfer
test trains on 120 rows from the other two sites and evaluates 24 target rows.
Site IDs are excluded from transfer predictors. The forest uses seed 42 and
fixed parameters, and the baseline is fitted only on training-site zone means.

| Held-out site | Training-zone mean MAE | RF zone MAE | RF zone + NDVI/NDBI MAE | RF with indices RMSE |
|---|---:|---:|---:|---:|
| Boardman | 9.85 °C | 9.84 °C | 11.86 °C | 12.27 °C |
| Quincy | 1.99 °C | 2.04 °C | 5.63 °C | 6.15 °C |
| Prineville | 10.89 °C | 10.91 °C | 4.56 °C | 4.71 °C |

The indices improve transfer to Prineville and worsen transfer to Boardman and
Quincy in this run. The existing CSVs have mixed provenance. The 24 rows per
site cover four years and include overlapping zones, so they should not be
treated as 24 independent replicates. These figures establish a baseline for
reruns with a common export protocol.

### Revised common-export results (18 December 2026)

The submission manuscript uses the revised common export with the expanded
4.76 ha Quincy footprint, the 70%/one-scene primary coverage rule, and the
80%/two-scene strict rule. Primary screening retains **211 of 252** zone-years
(Boardman 84, Quincy 84, Prineville 43); strict screening retains **201**
(Prineville 33). The Prineville primary rows are 42 campus rows plus one 0–500 m
ring row in 2022 (valid fraction 0.702); 41 of 42 ring rows fail, mostly on
`ST_QA < 3 K`.

Under all-zone site holdout, RF + zone → RF + both MAE changes are:
Boardman 7.03 → 2.34 °C, Quincy 4.09 → 2.60 °C, and Prineville 9.69 → 3.44 °C.
The zone-free OLS index baseline gives 2.67, 1.85, and 4.13 °C respectively
(lowest at Quincy). Single-index RF ablations (NDVI / NDBI / both) are
2.33 / 2.44 / 2.34 °C at Boardman, 3.12 / 2.71 / 2.60 °C at Quincy, and
4.66 / 3.86 / 3.44 °C at Prineville.

Models are refitted separately within each scope and zone-years receive equal
weight. Campus-only MAE with indices is 3.93, 1.67, and 3.82 °C; the changes
from RF + zone are +5.27, +2.21, and +5.96 °C. Disjoint-zone MAE falls from
6.58 to 2.28 °C at Boardman, 4.19 to 2.88 °C at Quincy, and 9.58 to 3.98 °C at
Prineville. Joint site-and-year holdout reduces MAE by +1.62, +1.60, and
+6.54 °C, respectively. Strict-rule ΔMAE values are reported in Table 4 of the
manuscript. The earlier 2.78 ha Quincy polygon produced a campus-only reversal
(3.18 → 3.91 °C); it is retained as an explicit boundary-sensitivity check, not
as the primary result.

Outputs for the revised run are in
`data/processed/research_common_revision/` and
`data/processed/research_common_strict_revision/` (`scores.csv`,
`predictions.csv`, `coverage.csv`), and the results are reported in
`paper/jiki/main.tex`.

## Common Earth Engine export

Open `gee_scripts/03_common_lst_export.js` in Code Editor. Run it once for each
`SITE_ID` (`aws_pdx`, `h5_quincy2`, `meta_prineville`) and submit the two Drive
tasks it creates. The script uses the same Landsat 8/9 Tier 1 L2SP collections,
June–September median, shared optical and thermal mask, six campus zones, and
30 m UTM output grid. Each zonal table supplies coverage alongside absolute LST,
and the scene manifest records product IDs, dates, and valid campus fractions.
Count scenes with `campus_valid_fraction >= 0.70` by site and year for the
availability audit. The thermal measurement's native resolution is coarser
than the 30 m sampling grid. The Quincy view also lists and displays available
dated NAIP imagery for a footprint check.

Save the downloads in a separate directory and run:

```bash
python -m dip_pipeline.ml.lst_pilot --common-export-dir PATH_TO_EXPORTS
```

This mode reports composite coverage below 70% and retains complete rows for
consistent comparison with the first pilot. Before making a publication claim,
specify a coverage rule, check sensitivity to excluding low-coverage years,
and add a site-and-time evaluation that reports uncertainty by year and site.
The export script passed JavaScript syntax checking. Live export and visual NAIP
inspection still require an authenticated Earth Engine session.

[Landsat 8 Collection 2 Level-2 catalog](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2)
