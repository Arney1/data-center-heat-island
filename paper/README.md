# Manuscript

## Current submission build: JIKI (English, LaTeX)

[`jiki/main.tex`](jiki/main.tex) is the anonymized manuscript for *Jurnal Ilmu
Komputer dan Informasi* (JIKI, SINTA 2, no APC). [`jiki/title_page.tex`](jiki/title_page.tex)
is uploaded separately and carries the author details. The bibliography is
[`jiki/references.bib`](jiki/references.bib), with every cited entry checked
against its actual abstract or full text in
[`docs/REFERENCE_VERIFICATION.md`](../docs/REFERENCE_VERIFICATION.md).

From `paper/jiki/`:

```bash
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode title_page.tex
```

`main.pdf` is double-blind: it has no authors, affiliations, e-mail, or
acknowledgement. `title_page.pdf` must not be uploaded with the review copy.
The current build uses A4, 3 cm margins, IEEEtran conference/compsoc style,
Times text, 32 cited references, a 196-word abstract, and five keywords.

### JIKI checklist

- [x] Title is 13 words (limit 20).
- [x] Abstract is 196 words (limit 200).
- [x] Five keywords.
- [x] Sections: Introduction, Related Work, Methodology, Results and Analysis, Conclusion.
- [x] Numeric IEEE references in citation order, `IEEEtran.bst`.
- [x] Tables use the template's 8 pt table text and no vertical rules.
- [x] Figure captions follow the template caption style.
- [x] Manuscript is anonymized; author details are on the separate title page.
- [ ] Fill the corresponding-author e-mail and ORCID fields in `title_page.tex`.
- [ ] Add the final DOI/volume/issue lines if the editor supplies them.

## Earlier Typst draft

[`main.typ`](main.typ) is the earlier Indonesian draft and [`references.bib`](references.bib)
its bibliography. It follows [`docs/RESEARCH_BLUEPRINT.md`](../docs/RESEARCH_BLUEPRINT.md)
and is retained for provenance; it is not the submission file.

## Build (Typst draft)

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

- Verify the corresponding-author e-mail and ORCID fields, then compile `jiki/title_page.tex`.
- All three splits and zone scopes are reproduced from the six common GEE exports; script revision, geometry, export date, and output fingerprints still need archiving.
- Boardman, Prineville, and Quincy table, per-scene, and NAIP audits are complete and documented in `docs/`. Quincy roof geometry and the official site plan still need matching; 2016 remains a candidate transition.
- Keep the all-zone and campus-only results together and retain the Quincy campus-only reversal in the abstract and discussion.
- Re-check the JIKI author guidelines, APC status, and template immediately before submission; the current files follow the December 2026 template in `/tmp/opencode/jiki/mainTemplate_JIKI.tex`.
- Target **JIKI** (SINTA 2, no APC). `Jurnal Geografi Gea` (SINTA 3) is a fallback. Verify accreditation, scope, fees, and review schedule through official sources before submission. This is a target, not a guarantee of acceptance.
