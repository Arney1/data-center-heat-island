# Boardman (Bombing Range Road / PDX-178) Footprint and Chronology Audit

Audit date: 3 December 2026, updated 11 December 2026. Status: **the county record and supplied GEE screenshot support the Boardman site and the current developed-campus outline; the legal parcel boundary and exact construction/operating dates remain unverified**. Dated Landsat scenes now show campus vegetation loss by 9 June 2021, before the March 2022 permit, and building-scale change in 2022–2024; this is a land-cover chronology, not a construction record. The configured periods are still candidate study windows, not verified event labels. The saved common export and independent pixel QA were audited separately on 11 December 2026; see [`BOARDMAN_DATA_AUDIT.md`](BOARDMAN_DATA_AUDIT.md).

“Bombing” is the project’s informal shorthand derived from Bombing Range Road. It is not presented here as an official operator name. This audit concerns the Amazon Data Services campus on Bombing Range Road in Boardman (local `aws_pdx`; commonly listed as PDX-178), not every AWS facility in eastern Oregon.

## Evidence reviewed

| Source | What it supports | What it does not establish |
|---|---|---|
| [Morrow County Planning Commission minutes, 22 February 2022](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=1998,plainText=false%29) and [29 March 2022](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=2001,plainText=false%29) | Zoning Permit Z-2956-22 was for Amazon Data Services, Inc., on tax lot 1701, Assessor’s Map 4N 25E 24, west of Bombing Range Road; the application described a data-center campus with security and water-treatment buildings. The February hearing was continued; the March record documents the continued hearing and unanimous approval of the zoning permit. | A zoning approval is not a construction start, completion, or operating date. The minutes do not verify that the current digitized polygons match the parcel or each proposed building. |
| [Morrow County Planning Commission, 28 June 2022 agenda](https://www.morrowcountyor.gov/sites/default/files/fileattachments/planning_commission/page/16326/06282022_agenda_.pdf) | A later request to amend Z-2956-22 and a partition/replat request for Amazon Data Services on the same tax-lot area appear on the agenda. | An agenda records a request, not its disposition or physical progress. |
| [Morrow County Planning Commission minutes, 28 June 2022](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=2008,plainText=false%29) | Approved LP-N-510-22 / R-N-077-22, creating two parcels from Parcel 1 of Partition Plat 2021-25, and approved the amended Z-2956-22 conditions. The discussion records a UEC substation parcel, an on-site industrial-wastewater holding pond, a transmission line, a noise study, and an archaeological survey. | Approval of a partition or amended conditions is not a construction start, completion, or operating record. The packet's site plan is a permit-set drawing, not an as-built survey or recorded plat. |
| [Baxtel PDX-178 listing](https://baxtel.com/data-center/amazon-pdx-178) | A secondary directory lists the Bombing Range campus as operational and gives 2024 as its build year. | This is not a dated building-by-building completion record. It does not establish when any individual roof became complete or began operating. |
| Local `data/raw/aws_pdx_boardman.geojson` and `dip_pipeline/config.py` | The project’s manually digitized campus outline and four roof polygons are located in the Boardman/Bombing Range Road area. | These files contain no dated imagery references, parcel overlay, operator confirmation, or independent validation of the four roof labels. |
| User-provided GEE screenshot (`2026-12-03_21-47.png`; Satellite basemap) | The red roof polygons visually align with four long buildings; the yellow outline encloses the connected developed campus and support area. The console reports about 38.1435 ha. | The screenshot shows imagery credits but no acquisition date; it is a current-footprint cross-check, not historical chronology or a legal parcel survey. |
| Morrow County `Taxlots_wo_Ownership` FeatureServer, filtered query in `tools/boardman_source_audit.py` | The configured campus polygon intersects current taxlots 100 and 101 on assessor map 04N25E24. | The query does not return parcel geometry. It does not establish how these current lot numbers relate to the 2022 permit's taxlot 1701 or establish legal boundaries. |
| Earth Search STAC, `landsat-c2-l2`, filtered by the configured polygon and June–September dates | Provides Landsat item dates, item IDs, scene-wide cloud metadata, and counts for candidate historical image review. | STAC intersection/counts and scene-wide cloud cover are not pixel-level QA and do not prove the entire AOI is clear or usable. The follow-up pixel QA and dated-image read are now in `tools/boardman_scene_qa.py`. |

## Footprint and local artifact checks

The reproducible local geometry audit reports a valid configured campus polygon of **38.236 ha**, a union of roof polygons clipped to that campus of **13.306 ha**, and **0 ha** overlap double-counting. The screenshot’s Earth Engine console reports **38.1435 ha** for the campus outline, close to the legacy 38.14 ha metadata. These measurements support the approximate size and current visual outline, not a legal parcel boundary or independently verified building areas.

The county's currently published taxlot layer exposes the `taxlot` layer as ID 18. An attribute-only spatial query against the digitized campus polygon returned two intersecting records: map `04N25E24`, taxlot `100`, and map `04N25E24`, taxlot `101`. It did not return parcel geometries. The 2022 permit minutes refer to taxlot `1701` on the same assessor map. A partition/replat or renumbering may explain the difference, but the current query does not prove that relationship; the exact legal parcel match remains **unverified**. The county parcel viewer also cautions that its mapping is not a legal survey.

The [Baxtel listing](https://baxtel.com/data-center/amazon-pdx-178) gives a secondary 127-acre site figure (about 51.4 ha), larger than the roughly 38-ha GEE outline. The supplied screenshot makes a reasonable distinction visible: the project polygon follows the connected developed campus, while the permit/listing area may cover a larger parcel or planned site. That is plausible, not confirmed without an approved parcel/site-plan overlay. Treat the study geometry as the developed-campus AOI, not the full legal property; the four polygons are visual roof annotations, not independently certified buildings.

### Z-2956-22 site plan and parcel records

The public 28 June 2022 Planning Commission packet
([`binder1.pdf`](https://www.morrowcountyor.gov/sites/default/files/fileattachments/planning_commission/meeting/packets/16326/binder1.pdf),
202 scanned pages, SHA-256
`0bea9ef80247f7d3ad2b7e7501753cd6fc2b49fdcda1f66c2617977adc50fc26`)
contains the final findings of fact for ZP-2956-22, the
applicant's narrative, Exhibit 1 (vicinity map, p. 170), and Exhibit 2
(zoning/architectural site plan, p. 185). The findings state that the site-plan
layout is in the record but not attached to the findings (p. 183), while the
narrative refers to an attached master site plan (p. 174). The packet therefore
contains a permit-set plan, not an as-built survey or a recorded partition plat.

The site plan shows a long rectangular parcel along Bombing Range Road with
several building pads, circulation/parking, water-treatment and generator areas.
It is a planning drawing without georeferenced control points, so it cannot be
overlaid quantitatively on the project's UTM polygons. It does corroborate the
general campus layout and the distinction between the full legal site and the
developed-campus AOI.

The applicant's narrative describes Parcel 1 as about **122.97 acres** and
Parcel 2 as about **8.73 acres** for the UEC substation; the zoning application
describes a campus of about 126 acres (the secondary listing says 127 acres).
The project's developed-campus polygon is 38.236 ha (about 94.5 acres), which is
consistent with a developed subset of the larger legal site. The current county
taxlot layer returns lots 100 and 101, not the permit's lot 1701; the approved
June 2022 partition/replat is a plausible explanation for renumbering, but the
recorded plat geometry is not in the packet, so the exact 1701 ↔ 100/101
relationship remains **unverified**. The site plan does not verify the four
digitized roofs, their construction dates, or completion.

The filtered STAC query found the following number of summer Landsat items whose footprints intersect the configured polygon. Counts include all Landsat platforms; the second number restricts to Landsat 8/9. A footprint intersection does not mean every pixel in the campus is covered or clear.

| Year | All Landsat items | Landsat 8/9 items |
|---|---:|---:|
| 2013 | 22 | 8 |
| 2014 | 22 | 8 |
| 2015 | 24 | 8 |
| 2016 | 24 | 10 |
| 2017 | 23 | 8 |
| 2018 | 25 | 15 |
| 2019 | 19 | 12 |
| 2020 | 17 | 10 |
| 2021 | 18 | 10 |
| 2022 | 26 | 17 |
| 2023 | 30 | 17 |
| 2024 | 19 | 19 |
| 2025 | 17 | 17 |
| 2026 | 17 | 17 |

The clearest Landsat 8/9 STAC candidates (ranked by scene-wide cloud metadata, not AOI pixel QA) provide useful GEE image-review dates:

| Candidate period | Candidate summer image dates (item IDs; scene-wide cloud %) |
|---|---|
| Pre (2019–2021) | 2019-08-07 (`LC08_L2SP_044028_20190807_02_T1`; 0.61%), 2020-08-09 (`LC08_L2SP_044028_20200809_02_T1`; 0.09%), 2021-07-11 (`LC08_L2SP_044028_20210711_02_T1`; 0.00%) |
| Transition (2022–2024) | 2022-07-14 (`LC08_L2SP_044028_20220714_02_T1`; 0.00%), 2023-07-01 (`LC08_L2SP_044028_20230701_02_T1`; 0.00%), 2024-07-11 (`LC09_L2SP_044028_20240711_02_T1`; 0.00%) |
| Post (2025–2026) | 2025-07-14 (`LC09_L2SP_044028_20250714_02_T1`; 0.00%), 2026-08-18 (`LC09_L2SP_044028_20260818_02_T1`; 0.05%) |

These were **candidate timestamps only**. They are now resolved by
`tools/boardman_scene_qa.py`, which reads the actual public Landsat pixels over
the same polygons (no GEE login). The reviewed scenes are 2019-08-07,
2020-08-09, 2021-07-11, 2022-07-22, 2023-07-01, and 2024-08-04; all have
`campus_valid_fraction = 1.00` in the independent mask. Two listed candidates
(2022-07-14 and 2024-07-11) were not available as clean public-archive items on
those exact dates, so the nearest clean Landsat 8/9 scenes were used instead.
The 2019 candidate is not the lowest-cloud scene overall, but is a Landsat 8
item on the same WRS path/row as the other listed review scenes, which keeps
the sensor/coverage comparison more consistent. The earliest clean 2021
replicate is 2021-06-09 (campus NDVI 0.385); even that value is below every
clean 2020 scene, so the onset does not depend on the 2021-07-11 panel choice.

The local built-up trajectory CSV shows a sharp increase in its `bangunan` estimate from 0.15 ha in 2019–2021 to 3.6 ha in 2022, 8.9 ha in 2023, and 12.4 ha in 2024. That pattern is temporally consistent with the proposed development, but the CSV is a derived project artifact without independent reference labels or a dated image review protocol in the repository. It is a lead for visual checking, not independent proof of construction chronology. The annual LST CSV has 84 schema-valid rows, but does not provide a per-scene manifest or establish imagery coverage and quality by year.

## Data-series audit update (11 December 2026)

The saved common export and scene manifest were audited with
`tools/boardman_data_audit.py`; full results are in
[`BOARDMAN_DATA_AUDIT.md`](BOARDMAN_DATA_AUDIT.md). The main findings that
affect this chronology audit are:

- The common export is complete for Boardman (84/84 zone-years,
  `valid_fraction = 1.00`), so no row is excluded by the primary coverage rule.
- The common NDVI/NDBI change is confined to the three campus zones; the
  0–500 m, 500 m–1 km and 1–2 km rings stay near baseline. Campus NDVI falls
  from 0.706 (2013–2020) to 0.152 (2021–2026), while ring NDVI changes only
  from 0.595 to 0.576.
- The largest campus NDVI drop is in **2021**, one season before the 29 March
  2022 zoning approval. This remains an unexplained timing gap: site
  preparation, an earlier phase, or a compositing effect are all possible.
- The legacy CSV does not reproduce the campus-localised pattern; its NDVI
  drop peaks in 2022 and affects the rings almost as much as the campus. It is
  not independent evidence.
- Scene support is uneven. 2023 has 17 scenes but only 4 with ≥70% campus
  coverage; 2024 has 5 of 20. Report per-year scene counts with the index values.
- All clean manifest scenes for 2020–2024 were then read directly (24 scenes:
  4/7/4/4/5 by year). The per-year NDVI ranges do not overlap across the
  2020→2021 break, and the 2023–2024 ranges are tight, so the thin 2023–2024
  support is not producing a wide or unstable result. Six clean 2022 manifest
  scenes are absent from the public Planetary Computer archive and remain
  unread; they do not change the available-scene conclusion.

This removes the old "reconcile the new exports with the legacy CSV" task. The
dated-image check is also complete (same date). The independent read reproduces
the per-scene 2023–2024 campus coverage to within 0.008 and shows the campus
already in a low-vegetation state on 9 June 2021 while the surrounding rings stay
green, more than nine months before the 29 March 2022 approval. Building-scale
change appears in 2022–2024. The clearing therefore explains the 2021 spectral
onset, but its cause (agricultural fallowing, field preparation, or early site
work) cannot be resolved from Landsat alone.

## Chronology decision

The code currently assigns:

- candidate pre-period: **2019–2021**;
- candidate construction/transition period: **2022–2024**;
- candidate post-period: **2025–2026**.

The county record provides a strong dated planning milestone on **29 March 2022**. The secondary 2024 listing is consistent with the configured transition window and suggests the campus may have been built by then. Neither source demonstrates that all four digitized roofs were absent in each pre-year, under construction in every transition year, or complete and operating throughout both post-years. The dated Landsat sequence shows vegetation loss by June 2021 and roof-scale change by 2023, but it still does not establish a per-building construction or completion record.

**Decision:** retain these years only as legacy candidate windows for exploratory plots. Keep `chronology_status` as requiring verification. Do not describe them as confirmed pre-construction / post-operation periods, do not treat the 2022–2024 image-derived trajectory as independent validation, and do not use the dates alone to claim an operational heat effect. The GEE paired-comparison/DiD module is disabled. Other before/after maps and model outputs still use these candidate windows and must be described as exploratory, not as verified event effects.

This differs from Quincy: Boardman has a county record for the specific Bombing Range Road data-center application and a secondary reported build year, so candidate periods can be stated transparently. The exact match between that application and the project’s polygon set remains open, just as chronology precision remains open.

## Comparison candidate and regional-reference audit

The configured comparison point is `(-119.6975, 45.8361)` with a 400-m buffer. [OpenStreetMap reverse lookup](https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=45.8361&lon=-119.6975&zoom=16&addressdetails=1) places the point on an unnamed tertiary road in Boardman. The [Port of Morrow describes a real Boardman Industrial Park](https://www.portofmorrow.com/boardman-industrial-park), but that general description does not establish that this particular coordinate/buffer is inside it or represents a non-data-center industrial site. **The point is unverified; it is not a valid control on the evidence reviewed.** The GEE paired-comparison/DiD module is disabled pending a land-use and history check.

The regional-reference mask in the script is the 5–12 km ring, filtered to ESA WorldCover v200 class 40 (cropland in the 2021 map) and SRTM slope below 3°. This gives a reproducible regional cropland subset, but one static land-cover map does not establish stable land use, irrigation, crop rotation, or absence of later development through 2026. It is suitable only as a **descriptive regional reference candidate** for anomalies—not a causal counterfactual. No live GEE area fractions or annual stability statistics have been computed in this audit.

## Evidence still needed

1. The public 28 June 2022 packet's permit-set site plan has now been reviewed
   (see above). The remaining optional gap is the recorded partition plat or a
   georeferenced parcel layer that would test the permit's lot 1701 against the
   current lots 100/101. If unavailable, keep the parcel match explicitly
   unknown; it is not a blocker for the descriptive analysis.
2. ~~For chronology, visually compare date-stamped historical imagery with the same polygons visible.~~ **Done 11 December 2026** with the independent public-archive read in `tools/boardman_scene_qa.py`; the dated panels, six-zone table, and scene IDs are in `BOARDMAN_DATA_AUDIT.md`. All clean manifest scenes for 2020–2024 were then sampled with `tools/boardman_scene_replicates.py`; six clean 2022 scenes are absent from the Planetary Computer archive, but the available scenes and the 2023–2024 replicates support the same low-vegetation state.
3. Separately run the existing `RUN_TERSEDIA` availability module in the authenticated GEE project. The local STAC item counts above are not a substitute: `RUN_TERSEDIA` prints project-filtered total and clean Landsat scenes by year. Those counts establish whether the seasonal temperature series has enough observations; they do not by themselves date construction.
4. For the reference/control audit, export the 2021 WorldCover class proportions in the 400-m candidate buffer and 5–12 km ring, inspect current and historical imagery for development/irrigation context, and check year-to-year valid-pixel coverage. A screenshot of the point alone is not enough to establish land-use comparability.
5. Keep DiD off unless a genuinely comparable non-data-center site, defensible periods, and pre-trend checks are established. Otherwise report annual/zonal patterns descriptively.

## Project files checked

- `data/raw/aws_pdx_boardman.geojson`
- `dip_pipeline/config.py` (periods and `chronology_status`)
- `gee_scripts/01_full_analysis_aws_pdx.js` (periods and enabled analysis modules)
- `data/processed/builtup_expansion_trajectory.csv`
- `data/processed/zonal_lst_timeseries_2013_2026.csv`
- `data/processed/classification/local_audit.json` (local geometry and schema checks)
- `tools/boardman_source_audit.py` (filtered Morrow County parcel and Landsat STAC metadata query; run with `python tools/boardman_source_audit.py`)
- `tools/boardman_scene_qa.py` (independent public-archive pixel QA and dated panels; run with `python tools/boardman_scene_qa.py`)
- `tools/boardman_scene_replicates.py` (all clean-scene replicates for 2020–2024; run with `python tools/boardman_scene_replicates.py`)
- `data/processed/boardman_scene_qa/` (QA summary, per-scene comparison, six-zone table, dated panels, replicate table)
- `data/raw/boardman_records/20220628_pc_packet_binder1.pdf` (public 28 June 2022 Planning Commission packet; source URL in the evidence table)
- `2026-12-03_21-47.png` (user-provided GEE screenshot; visual current-footprint check)

The local audit does not authenticate to Earth Engine, verify a parcel boundary, or validate labels. The scene QA reads public Landsat COGs rather than GEE assets. This document remains a source/imagery audit, not a facility survey or construction record.

## References

- Morrow County Planning Commission, [22 February 2022 minutes](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=1998,plainText=false%29) and [29 March 2022 minutes](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=2001,plainText=false%29).
- Morrow County Planning Commission, [28 June 2022 agenda](https://www.morrowcountyor.gov/sites/default/files/fileattachments/planning_commission/page/16326/06282022_agenda_.pdf).
- Morrow County, [Taxlots without ownership FeatureServer](https://services6.arcgis.com/MQGnkVpUbcAxMorv/ArcGIS/rest/services/Taxlots_wo_Ownership/FeatureServer) (taxlot layer ID 18 at query time; attribute-only spatial intersection query).
- Element 84, [Earth Search STAC API](https://earth-search.aws.element84.com/v1/) (`landsat-c2-l2`; summer items intersecting the configured polygon; scene cloud metadata only).
- Baxtel, [Amazon: PDX-178 Data Center](https://baxtel.com/data-center/amazon-pdx-178) (secondary facility directory; its 2024 build-year/status claim is not a completion certificate).
- OpenStreetMap/Nominatim, [lookup of the configured comparison coordinate](https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=45.8361&lon=-119.6975&zoom=16&addressdetails=1); point classification is a road, not a parcel land-use determination.
- Port of Morrow, [Boardman Industrial Park](https://www.portofmorrow.com/boardman-industrial-park); regional context only, not evidence that the candidate point is inside the park.
- Google Earth Engine Data Catalog, [ESA WorldCover v200](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200) and [SRTM 1 Arc-Second Global](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003).
