# Reference Verification Log

Purpose: record that each cited paper was checked against its actual content, not only
its title or metadata. Metadata came from Crossref; abstracts came from OpenAlex, the
publisher landing page, or CoLab; full text was read for the open-access papers marked
"full text".

Rules used when citing:

- Cite a paper only for the claim its abstract or full text actually supports.
- Do not transfer numbers from another city, sensor, or period to this study.
- Do not cite a paper as evidence that a data center was operating; the data-center
  references describe sector-wide footprints, siting, or measured background effects
  only.
- Use the Indonesian studies for local context and design comparison, not as
  benchmarks for model error.

## Audit summary (18 December 2026 revision)

Current `paper/jiki/references.bib`: **38 cited entries**, all matched to in-text
citations, no uncited entries left in the file.

- **Primary journal/proceedings sources:** 35 of 38 (92.1%). The three remaining
  entries are official online documents (`usgsc2`, `morrow2022`, `ecology2015`).
- **DOI available and recorded:** 34 of 38 (89.5%). The four without DOI are the
  1974 proceedings paper `rouse1974` and the three online documents.
- **Recency:** 26 of 38 from 2021–2026 (68.4%); 23 of 38 from 2022–2026 (60.5%).
- **Citation style:** IEEE numeric via `IEEEtran.bst`; order follows first
  appearance in the compiled manuscript.

During the revision, older references that were no longer needed for a claim were
retired so the bibliography would reflect the current scope and recency target.
Retired keys: `weng2004`, `yuan2007`, `xu2008`, `deng2012`, `sobrino2004`,
`jimenez2003`, `yu2014`, `avdan2016`, `zhou2014`, `chakraborty2019`, `imhoff2010`,
`masanet2020`, `jones2018`. They were verified previously, but the related passages
were replaced by recent validation, index, and data-center studies.

## Verification table

| Key | Verified content (what the paper actually reports) | Use in this paper | Evidence read |
| --- | --- | --- | --- |
| `rouse1974` | Introduces the normalized difference vegetation index (NDVI) as a band-ratio vegetation indicator. | Definition of NDVI. | Standard primary source; no DOI. |
| `breiman2001` | Defines random forests as ensembles of tree predictors with random feature selection. | Random Forest method. | Full text. |
| `voogt2003` | Review of thermal remote sensing of urban climates; much work remains qualitative and sensitive to how the urban surface is described. | Caution that index–LST relations are descriptive, not causal. | Abstract (CoLab). |
| `zha2003` | Proposes NDBI from TM imagery; built-up areas mapped in Nanjing at 92.6% accuracy; NDBI separates built-up from vegetation and water. | Definition and intended meaning of NDBI. | Abstract (1,133 chars). |
| `li2013` | Review of LST retrieval algorithms; retrieval is ill-posed and validation is a major difficulty. | General framing of LST retrieval uncertainty. | Abstract (1,120 chars). |
| `roy2014` | Describes Landsat 8 capabilities, including two thermal bands, improved radiometry, and the product vision. | Sensor/product background. | Abstract (1,739 chars). |
| `ecology2015` | Washington Department of Ecology Project Genesis notice of construction application (23 December 2015); describes planned expansion at 1500 M Street NE, east of the existing facility at 1010 Yahoo Way. | Primary planning document for the Quincy eastern expansion; not a construction or opening date and not a parcel match. | Official application PDF (location description p. 9; site plan Fig. 2). |
| `foga2017` | Compares Landsat cloud and shadow masking algorithms against manual validation masks; CFMask/Fmask confidence bands have the best overall accuracy. | Justifies using the Collection 2 QA band and cloud filtering. | Abstract (Semantic Scholar). |
| `gorelick2017` | Describes Google Earth Engine as a planetary-scale geospatial analysis platform. | Cloud-processing context; this study uses GEE for the common export and Planetary Computer for independent pixel QA. | Abstract (610 chars). |
| `roberts2017` | Random cross-validation underestimates predictive error when data have temporal, spatial, hierarchical, or phylogenetic dependence; block CV is needed. | Justifies site- and year-holdout designs. | Abstract (2,053 chars). |
| `zhou2019` | Review of satellite SUHI studies; Landsat and MODIS account for ~78% of publications; about two-thirds are local-scale. | Positions this study within local-scale Landsat SUHI work. | Abstract + full text. |
| `ploton2020` | Central African forest biomass; non-spatial validation suggests >50% variance explained, spatial validation reveals quasi-null predictive power. | Shows why random CV is not evidence of transferability. | Abstract (1,130 chars). |
| `khan2021` | Beijing LULC indices and LST: vegetation index negatively and built-up indices positively related to LST; multivariate R² = 0.41, stepwise R² = 0.44. | Multiple indices explain LST but no single index is a complete description. | Abstract. |
| `meyer2021` | Defines the area of applicability from a predictor-space dissimilarity index weighted by variable importance. | Supports the transfer/domain discussion; not implemented as a separate model here. | Abstract (2,271 chars). |
| `siddik2021` | US data centers use ~1.8% of national electricity and produce ~0.5% of US GHG emissions; water footprint overlaps water-stressed watersheds. | Sector context only; no site-level operating claim. | Abstract + full text. |
| `meng2022` | Landsat 9 Level-2 LST product uses an RTE algorithm at 30 m; T-based validation at SURFRAD/BSRN sites gives mean bias 0.24 K and RMSE 3.42 K; agrees closely with Landsat 7/8 LST. | Operational LST product uncertainty context; supports using the Collection 2 product rather than re-implementing retrieval. | Abstract. |
| `morrow2022` | Morrow County Planning Commission minutes, 29 March 2022: continued hearing and unanimous approval of Zoning Permit Z-2956-22 for Amazon Data Services on tax lot 1701. | Primary planning-milestone source for the Boardman permit date; not a construction, completion, or operating date; not proof the digitized polygons match the parcel. | Official county minutes. |
| `zhang2022` | Urban Tethys-Chloris simulations for 49 Northern Hemisphere urban clusters, 2009–2019; daytime/nighttime surface and canopy UHI drivers depend on background climate and urban fabric. | Mechanistic evidence that UHI drivers differ by climate and between day/night. | Abstract. |
| `du2023` | 5,643 cities, 2003–2020: daytime surface UHI trend (0.19 °C/decade) is nearly six times the canopy trend (0.03 °C/decade); drivers differ between surface/canopy and day/night. | Surface and canopy urban heat islands are not interchangeable; global context. | Abstract. |
| `wang2023` | Spatial+ cross-validation considers both geographic and feature spaces; achieved the smallest error difference from reference error versus random and block CV in biomass and house-price experiments. | Supports spatially aware validation designs. | Abstract. |
| `ye2023` | Landsat 9 two-channel TIR; ensemble learning estimates LST directly from top-of-atmosphere brightness temperature without external atmospheric parameters. | Recent ML retrieval context; not used as the retrieval method here. | Abstract (1,502 chars). |
| `arunab2024` | Adds spatial information to RF and XGBoost for LST prediction; reported error ranges −2.267 to 1.292 °C (RF) and −1.675 to 1.439 °C (XGBoost); uses SHAP and spatial error checks. | Within-region ML LST prediction context; supports including spatial/zone information. | Abstract. |
| `jerleus2024` | Swedish data-center sector environmental footprint (energy, water, GHG) and multi-criteria siting tool; identified 68 data centers with site-suitability index ≤45% as less ideally located. | Sector-wide siting and footprint context only; no site-level operating claim. | Abstract. |
| `liu2024` | Bibliometric review of 8,260 Web of Science articles; vegetation cover and land-use type are the most critical UHI factors; reviews ML, CA, ANN, WRF, and CFD approaches. | Recent review of computational intelligence in UHI research. | Abstract. |
| `pisyam2024` | Medan, Indonesia; Landsat 8 (2013) and Landsat 9 (2022); LST, NDVI, and NDBI with simple regression to describe UHI distribution. | Local Indonesian precedent and contrast in research question. | Abstract (1,633 chars) + PDF landing page. |
| `su2024` | Eleven split-window algorithms adapted to Landsat 9 TIRS-2; simulation plus SURFRAD ground measurements; split-window algorithms reduced bias and RMSE relative to RTE by 1.30 K and 1.0 K. | Retrieval uncertainty context; supports using the operational product while noting alternative algorithms. | Abstract. |
| `tanoori2024` | Shiraz, Iran; compares ML models for LST prediction across land-cover types; DNN and XGBoost perform best; links urban configuration metrics to LST. | Recent ML-for-LST context; within-city design. | Abstract (CoLab). |
| `usgsc2` | USGS product documentation for Landsat Collection 2 Level-2 science products, including surface temperature and reflectance scaling/QA. | Data source and product definition. | Product page. |
| `dama2025` | Kotamobagu, Indonesia, 2002–2022; NDVI and LST, correlation analysis plus field survey. Reported LST falls from 17.4 to 8.7 °C, which is not physically plausible as surface temperature. | Local context/design only; do not cite its temperature values or correlations as benchmarks. | Abstract (1,420 chars). |
| `duan2025` | Okara, Pakistan, 1991–2023: vegetation cover fell 22.6% and urban area rose 64.1%; NDVI–LST negative (R² 0.55–0.69) and NDBI–LST positive (R² 0.62–0.69). | Recent empirical support for opposite-signed NDVI/NDBI associations with LST. | Abstract. |
| `he2025` | 211 ground sites from five validation networks; evaluates spatial representativeness across 1, 3, 5, and 10 km scales using Landsat LST and Random Forest; identifies scale-dependent representativeness. | Point validation is scale-dependent; supports caution about validation design. | Abstract. |
| `purwoko2025` | Jakarta, 2023–2024, combined Landsat 8/9: LST–NDBI positive (R > 0.67) and LST–NDVI negative (R ≈ −0.5); sensors consistent. | Recent local Indonesian index–LST context. | Abstract. |
| `zhao2025` | Review of remote sensing UHI monitoring: platforms from Landsat and AVHRR to Sentinel and ECOSTRESS; LST extraction, intensity metrics, data fusion, and accuracy assessment/validation. | Recent review positioning and validation context. | Abstract. |
| `ayek2026` | Landsat 8 Collection 2 Level-2 vs 382 SURFRAD observations (2023–2025): RMSE 4.20 °C, R² = 0.91, r = 0.98, warm bias 1.75 °C; seasonal, water-vapour, and terrain effects. | Quantifies operational product uncertainty relevant to interpreting errors. | Abstract. |
| `devries2026` | Carbon and water footprints of data centers/AI; operator disclosure is insufficient to separate AI from non-AI workloads; 2025 AI carbon/water footprint ranges given. | Sector footprint and disclosure-gap context only; no site-level operating claim. | Abstract. |
| `sailor2026` | First vehicle-based air-temperature transects around four operational Phoenix data centers; downwind warming up to 2.2 °C, average 0.7–0.9 °C, detectable up to 500 m. | Shows why independent air-temperature exposure measurements are needed and why fixed-footprint LST cannot be used to infer facility heat. | Abstract. |
| `zaki2026` | One fixed RF applied to 16 cities on five continents; within-city RMSE 1.07–3.93 °C; leave-one-city-out penalty median 1.76 °C and mean 2.56 °C; four cities exceed 4 °C and need local retraining; within-city accuracy does not predict transfer penalty (r = −0.15). | Closest published analogue for cross-city LST transfer; supports local-validation conclusion. | Abstract (publisher/UNDIP repository). |
| `zhang2026` | Urban transfer-learning framework for CONUS air temperature; satellite LST substantially overestimates urban heat-stress magnitude and intra-city spatial variability relative to air temperature. | Caution that Landsat LST is not air temperature or heat-stress exposure. | Abstract. |

## Verifications obtained during this revision

All 19 newly added entries (17 journal articles + 2 official online documents) were
checked against Crossref metadata and the OpenAlex/publisher abstract or the
primary document itself. Claims in `paper/jiki/main.tex` were written to match the
abstract wording; for example, the He et al. (2025) scale range is reported as
1–10 km rather than extrapolated to the 30 m output grid, and the Sailor et al.
(2026) measurements are described as around four operational facilities in Phoenix,
not at the three study sites.

## References checked but deliberately not used

| Candidate | Reason |
| --- | --- |
| `zhu2017` (deep-learning review) | Accurate, but too general for the claims in this paper; adding it would be padding. |
| `zaki2026` preprint/Zenodo records | The peer-reviewed article is cited instead. |
| Additional Gea articles found in search | Not needed; two local precedents are enough, and the paper should not imply a Gea-specific literature review. |
| Retired older entries listed above | Their passages were replaced or removed during the revision to keep the bibliography focused and meet the recency target. |
| `zheng2024` RSE Landsat-9 retrieval | No open abstract/full text was retrieved during this audit; skipped rather than citing from metadata alone. |
| `sari2024` Sleman NDBI | Abstract was not publicly retrievable from OpenAlex/Crossref/Semantic Scholar; skipped rather than citing unverified content. |

## Notes for the JIKI version

- JIKI uses IEEE numeric citations, so all 38 entries are cited and appear in the
  compiled reference list.
- The abstract is 195 words and has five keywords (150–250-word JIKI range).
- Keep sector-wide data-center references in the Introduction/Discussion only; never
  next to a site-level sentence in a way that implies measured operational heat.
- `dama2025` is the weakest source numerically; if a reviewer questions it, the sentence
  can be reduced to "a local NDVI–LST correlation study" without quoting values.
- `morrow2022` and `ecology2015` are planning documents. Cite them as permit/application
  milestones only, never as verified construction or operating dates.
