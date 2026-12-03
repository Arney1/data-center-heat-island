# Boardman (Bombing Range Road / PDX-178) Footprint and Chronology Audit

Audit date: 3 December 2026. Status: **site identity is supported at the project/location level; the configured footprint and exact construction/operating dates remain unverified**. The periods in the code are still candidate study windows, not verified event labels.

“Bombing” is the project’s informal shorthand derived from Bombing Range Road. It is not presented here as an official operator name. This audit concerns the Amazon Data Services campus on Bombing Range Road in Boardman (local `aws_pdx`; commonly listed as PDX-178), not every AWS facility in eastern Oregon.

## Evidence reviewed

| Source | What it supports | What it does not establish |
|---|---|---|
| [Morrow County Planning Commission minutes, 22 February 2022](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=1998,plainText=false%29) and [29 March 2022](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=2001,plainText=false%29) | Zoning Permit Z-2956-22 was for Amazon Data Services, Inc., on tax lot 1701, Assessor’s Map 4N 25E 24, west of Bombing Range Road; the application described a data-center campus with security and water-treatment buildings. The February hearing was continued; the March record documents the continued hearing and unanimous approval of the zoning permit. | A zoning approval is not a construction start, completion, or operating date. The minutes do not verify that the current digitized polygons match the parcel or each proposed building. |
| [Morrow County Planning Commission, 28 June 2022 agenda](https://www.morrowcountyor.gov/sites/default/files/fileattachments/planning_commission/page/16326/06282022_agenda_.pdf) | A later request to amend Z-2956-22 and a partition/replat request for Amazon Data Services on the same tax-lot area appear on the agenda. | An agenda records a request, not its disposition or physical progress. |
| [Baxtel PDX-178 listing](https://baxtel.com/data-center/amazon-pdx-178) | A secondary directory lists the Bombing Range campus as operational and gives 2024 as its build year. | This is not a dated building-by-building completion record. It does not establish when any individual roof became complete or began operating. |
| Local `data/raw/aws_pdx_boardman.geojson` and `dip_pipeline/config.py` | The project’s manually digitized campus outline and four roof polygons are located in the Boardman/Bombing Range Road area. | These files contain no dated imagery references, parcel overlay, operator confirmation, or independent validation of the four roof labels. |

## Footprint and local artifact checks

The reproducible local geometry audit reports a valid configured campus polygon of **38.236 ha**, a union of roof polygons clipped to that campus of **13.306 ha**, and **0 ha** overlap double-counting. These are measurements of the supplied digitization, not verified parcel or building areas. The older metadata values (38.14 ha and 13.27 ha) are close to the calculated geometry but do not independently validate it.

The [Baxtel listing](https://baxtel.com/data-center/amazon-pdx-178) gives a secondary 127-acre site figure for the proposed campus (about 51.4 ha), larger than the configured polygon. These may describe different extents (parcel/development site versus the project’s digitized analysis footprint); no parcel-boundary overlay has been completed. Do not label the 38.236 ha geometry as the full legal campus or assume the four polygons are verified data halls.

The local built-up trajectory CSV shows a sharp increase in its `bangunan` estimate from 0.15 ha in 2019–2021 to 3.6 ha in 2022, 8.9 ha in 2023, and 12.4 ha in 2024. That pattern is temporally consistent with the proposed development, but the CSV is a derived project artifact without independent reference labels or a dated image review protocol in the repository. It is a lead for visual checking, not independent proof of construction chronology. The annual LST CSV has 84 schema-valid rows, but does not provide a per-scene manifest or establish imagery coverage and quality by year.

## Chronology decision

The code currently assigns:

- candidate pre-period: **2019–2021**;
- candidate construction/transition period: **2022–2024**;
- candidate post-period: **2025–2026**.

The county record provides a strong dated planning milestone on **29 March 2022**. The secondary 2024 listing is consistent with the configured transition window and suggests the campus may have been built by then. Neither source demonstrates that all four digitized roofs were absent in each pre-year, under construction in every transition year, or complete and operating throughout both post-years. No historical image sequence or per-building permit/completion record was reviewed for this audit.

**Decision:** retain these years only as legacy candidate windows for exploratory plots. Keep `chronology_status` as requiring verification. Do not describe them as confirmed pre-construction / post-operation periods, do not treat the 2022–2024 image-derived trajectory as independent validation, and do not use the dates alone to claim an operational heat effect. The existing Boardman before/after or paired-comparison modules need independent control and image-quality checks before research interpretation.

This differs from Quincy: Boardman has a county record for the specific Bombing Range Road data-center application and a secondary reported build year, so candidate periods can be stated transparently. The exact match between that application and the project’s polygon set remains open, just as chronology precision remains open.

## Evidence still needed

1. Obtain the full Z-2956-22 findings/site plan and relevant building or occupancy records. Record application, approval, amendment, construction, completion, and operating milestones separately.
2. Overlay the tax lot and approved site plan with the project campus outline; verify each of the four roof polygons against dated high-resolution imagery. Preserve image provider, acquisition date, and review notes/screenshots.
3. Inspect a consistent June–September Landsat sequence around 2019–2026, report valid scene/pixel counts by year and zone, and identify the first persistent built-up signal. Exclude transition years from any pre/post summary only after the image review supports the chosen boundaries.
4. Revisit the 127-acre versus 38.236-ha extent mismatch and document whether the study polygon intentionally covers a subset of the approved site.
5. Check the industrial comparison location and regional reference land cover independently; do not call either a causal control merely because it is configured in the script.

## Project files checked

- `data/raw/aws_pdx_boardman.geojson`
- `dip_pipeline/config.py` (periods and `chronology_status`)
- `gee_scripts/01_full_analysis_aws_pdx.js` (periods and enabled analysis modules)
- `data/processed/builtup_expansion_trajectory.csv`
- `data/processed/zonal_lst_timeseries_2013_2026.csv`
- `data/processed/classification/local_audit.json` (local geometry and schema checks)

The local audit does not authenticate to Earth Engine, fetch historical imagery, verify a parcel boundary, or validate labels. This document is a source/metadata audit, not a new GEE analysis or facility survey.

## References

- Morrow County Planning Commission, [22 February 2022 minutes](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=1998,plainText=false%29) and [29 March 2022 minutes](https://morrowcoor.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=2001,plainText=false%29).
- Morrow County Planning Commission, [28 June 2022 agenda](https://www.morrowcountyor.gov/sites/default/files/fileattachments/planning_commission/page/16326/06282022_agenda_.pdf).
- Baxtel, [Amazon: PDX-178 Data Center](https://baxtel.com/data-center/amazon-pdx-178) (secondary facility directory; its 2024 build-year/status claim is not a completion certificate).
