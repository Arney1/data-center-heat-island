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
Times text, 38 cited references (35 journal/proceedings, 34 with DOI, 23 from 2022–2026 and 26 from 2021–2026), a 195-word abstract, and five keywords. The revised clean build is 13 pages.

`main_highlighted.tex` / `main_highlighted.pdf` is the tracked-changes version
(15 pages) generated with `latexdiff --type=CFONT` against `HEAD:paper/jiki/main.tex`,
with float markers removed and table-rule/length fixes applied so it compiles with
the available packages. It uses `references_highlighted.bib` (current references
plus retired entries cited in deleted text). Compile it with:
`pdflatex main_highlighted.tex`, `bibtex main_highlighted`, then `pdflatex` twice.

### JIKI checklist

- [x] Title is 13 words (limit 20).
- [x] Abstract is 195 words (limit 200; JIKI range 150–250).
- [x] Five keywords.
- [x] Sections: Introduction, Related Work, Methodology, Results and Analysis, Conclusion.
- [x] Numeric IEEE references in citation order, `IEEEtran.bst`; 38 cited entries, all verified in `docs/REFERENCE_VERIFICATION.md`.
- [x] Tables use the template's 8 pt table text and no vertical rules.
- [x] Figure captions follow the template caption style.
- [x] Manuscript is anonymized; author details are on the separate title page.
- [x] Review response table and highlighted revision are in `jiki/RESPONSE_TO_REVIEWERS.md` and `jiki/main_highlighted.pdf`.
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
- **ML:** training-zone mean, zone-free OLS on NDVI/NDBI, Random Forest with zone, and RF ablations with NDVI alone, NDBI alone, or both.
- **Evaluation:** site holdout, year holdout (2013–2022 to 2023–2026), joint site-and-year holdout; models refitted separately in all-zone, disjoint-zone, and campus-only scopes with equal weight per zone-year.
- **Metrics:** site-level MAE, RMSE, signed bias, sample counts and test years, with 70%/one-scene primary coverage and 80%/two-scene sensitivity; per-zone residuals and Boardman-2024 outlier sensitivity.

SVM and pixel land-cover classification are **not** used in this paper. Existing classifier modules are legacy course work and do not define this study.

## Before journal submission

- Verify the corresponding-author e-mail and ORCID fields, then compile `jiki/title_page.tex`.
- All three splits and zone scopes are reproduced from the six common GEE inputs and stored in `data/processed/research_common_revision/` (primary, 211 rows) and `research_common_strict_revision/` (strict, 201 rows), including OLS and single-index ablations.
- The 12 December 2026 rerun uses the expanded 4.76 ha Quincy footprint as a fixed mask across all years. The earlier 2.78 ha pixel-level QA and the earlier campus-only reversal (3.18→3.91 °C) are retained as boundary-sensitivity evidence. Roof geometry and permit/parcel matching remain open checks and are disclosed in the manuscript.
- Re-check the JIKI author guidelines, APC status, and template immediately before submission; the current files follow the December 2026 template in `/tmp/opencode/jiki/mainTemplate_JIKI.tex`.
- Target **JIKI** (SINTA 2, no APC). `Jurnal Geografi Gea` (SINTA 3) is a fallback. Verify accreditation, scope, fees, and review schedule through official sources before submission. This is a target, not a guarantee of acceptance.
