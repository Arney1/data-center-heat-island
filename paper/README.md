# Draft paper (Typst)

[`main.typ`](main.typ) is the editable manuscript and [`references.bib`](references.bib) its bibliography. It follows [`docs/RESEARCH_BLUEPRINT.md`](../docs/RESEARCH_BLUEPRINT.md) as the sole research design.

## Build

From the repository root with Typst installed:

```bash
typst compile paper/main.typ paper/main.pdf
```

## Research scope

- **DIP:** common Landsat 8/9 QA/thermal-quality masking, June–September median compositing, zonal LST/NDVI/NDBI extraction, and retained scene/coverage manifests.
- **ML:** training-zone mean, Random Forest with zone, and the same Random Forest with NDVI/NDBI added.
- **Evaluation:** site holdout, year holdout (2013–2022 to 2023–2026), joint site-and-year holdout; all-zones primary plus disjoint-zones and campus-only checks.
- **Metrics:** site-level MAE, RMSE, signed bias, sample counts and test years, with 70%/one-scene primary coverage and 80%/two-scene sensitivity.

SVM and pixel land-cover classification are **not** used in this paper. Existing classifier modules are legacy course work and do not define this study.

## Before journal submission

- Replace author/affiliation placeholders and apply the selected journal's current template.
- Add a verified study-area map, evaluation-split diagram, and residual plots by site/year from the saved predictions.
- Reproduce all three splits and zone scopes from the six common GEE exports; archive script revision, geometry, export date, and output fingerprints.
- Complete the Quincy dated footprint/permit review. Boardman and Prineville audits, including dated imagery, per-scene QA, and the Prineville ring-gate diagnosis, are documented in `docs/`.
- Compare results under the strict coverage run, report every exclusion, and retain the Quincy campus-only reversal in the abstract/discussion.
- Finish a focused comparison with recent Landsat LST, spectral-index regression, and cross-site transfer papers; review relevant recent articles in both Jurnal Geografi Gea and Jurnal Penelitian Geografi as specified by the blueprint.
- Target at least **SINTA 3**; SINTA 2 is aspirational. [`Jurnal Geografi Gea`](https://sinta.kemdiktisaintek.go.id/journals/profile/4766) is a candidate from the blueprint. Verify its current accreditation, scope, author instructions, fees, and review schedule through official sources before submission. This is a target, not a guarantee of acceptance.
