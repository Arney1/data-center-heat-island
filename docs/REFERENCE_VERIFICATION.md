# Reference Verification Log

Purpose: record that each cited paper was checked against its actual content, not only
its title or metadata. Metadata came from Crossref; abstracts came from OpenAlex, the
publisher landing page, or CoLab; full text was read for the open-access papers marked
"full text".

Rules used when citing:

- Cite a paper only for the claim its abstract or full text actually supports.
- Do not transfer numbers from another city, sensor, or period to this study.
- Do not cite a paper as evidence that a data center was operating; the data-center
  references describe sector-wide energy and water footprints only.
- Use the two Indonesian studies for local context and design comparison, not as
  benchmarks for model error.

## Verification table

| Key | Verified content (what the paper actually reports) | Use in this paper | Evidence read |
| --- | --- | --- | --- |
| `rouse1974` | Introduces the normalized difference vegetation index (NDVI) as a band-ratio vegetation indicator. | Definition of NDVI. | Standard primary source; no DOI. |
| `zha2003` | Proposes NDBI from TM imagery; built-up areas mapped in Nanjing at 92.6% accuracy; NDBI separates built-up from vegetation and water. | Definition and intended meaning of NDBI. | Abstract (1,133 chars). |
| `weng2004` | Landsat ETM+ of Indianapolis; LST correlates more strongly with unmixed vegetation fraction than with NDVI; correlation peaks near 120 m; LST is a surface quantity. | LST–vegetation relation is cover- and scale-dependent; LST is not air temperature. | Abstract (CoLab). |
| `voogt2003` | Review of thermal remote sensing of urban climates; much work remains qualitative and sensitive to how the urban surface is described. | Caution that index–LST relations are descriptive, not causal. | Abstract (CoLab). |
| `yuan2007` | Twin Cities, four seasons; LST has a strong linear relation with percent impervious surface in all seasons, whereas the LST–NDVI relation is weaker and season-dependent. | Justifies testing both NDVI and NDBI rather than NDVI alone. | Abstract (CoLab). |
| `xu2008` | Proposes the index-based built-up index (IBI) from SAVI, MNDWI and NDBI; IBI correlates positively with LST and negatively with NDVI. | NDBI is one of several built-up indices with known confusion between bare soil and impervious surface. | Abstract (1,044 chars). |
| `deng2012` | Proposes BCI; BCI tracks impervious abundance more closely (r ≈ 0.8) than NDVI, NDBI or NDISI; NDVI/NDBI confuse soil and impervious surfaces. | Limitation of NDBI; supports interpreting NDBI as a spectral indicator, not a material map. | Abstract (CoLab). |
| `li2013` | Review of LST retrieval algorithms; retrieval is ill-posed and validation is a major difficulty. | General framing of LST retrieval uncertainty. | Abstract (1,120 chars). |
| `sobrino2004` | Compares three LST methods for Landsat TM band 6; single-channel algorithm gives RMSD < 1 K against in situ data in Spain. | Single-channel retrieval background; not a validation of this study. | Abstract (CoLab). |
| `jimenez2003` | Generalized single-channel algorithm requiring water vapour and emissivity; RMSE < 2 K (AVHRR) and < 1.5 K (TM). | Retrieval-method background. | Abstract (1,301 chars). |
| `yu2014` | Compares radiative transfer equation (RTE), split-window and single-channel methods for Landsat 8 TIRS at SURFRAD sites; RTE with band 10 is most accurate (RMSE < 1 K), single-channel least accurate. | Supports using the Collection 2 Level-2 surface-temperature product rather than re-implementing a retrieval. | Abstract + full text. |
| `avdan2016` | Automated Landsat 8 band-10 LST mapping algorithm; validated against near-air temperature (SD 2.4 °C and 2.7 °C), not in situ LST. | Method context only; its validation is weak and is not used as an accuracy benchmark. | Abstract (1,002 chars). |
| `roy2014` | Describes Landsat 8 capabilities, including two thermal bands, improved radiometry and the product vision. | Sensor/product background. | Abstract (1,739 chars). |
| `foga2017` | Compares Landsat cloud and shadow masking algorithms against manual validation masks; CFMask/Fmask confidence bands have the best overall accuracy. | Justifies using the Collection 2 QA band and cloud filtering. | Abstract (Semantic Scholar). |
| `gorelick2017` | Describes Google Earth Engine as a planetary-scale geospatial analysis platform. | Cloud-processing context; this study uses Planetary Computer STAC, not GEE. | Abstract (610 chars). |
| `zhou2014` | MODIS, 32 Chinese cities, 2003–2011; annual mean SUHII 0.01–1.87 °C daytime and 0.35–1.95 °C nighttime; climate dominates spatial variability. | SUHI magnitudes vary strongly by city and season. | Abstract (CoLab). |
| `zhou2019` | Review of satellite SUHI studies; Landsat and MODIS account for ~78% of publications; about two-thirds are local-scale. | Positions this study within local-scale Landsat SUHI work. | Abstract + full text. |
| `chakraborty2019` | Simplified urban-extent algorithm applied to >9,500 urban clusters; global mean SUHI 0.85 °C daytime and 0.55 °C nighttime. | Global context for SUHI intensity. | Abstract (Semantic Scholar). |
| `imhoff2010` | Continental USA, MODIS; UHI amplitude depends on biome; largest (~8 °C) in forest-dominated biomes; urban areas average 2.9 °C warmer than fringe; summer 4.3 °C vs winter 1.3 °C. | Biome/season dependence of surface UHI. | Abstract + full text. |
| `breiman2001` | Defines random forests as ensembles of tree predictors with random feature selection. | Random Forest method. | Full text. |
| `roberts2017` | Random cross-validation underestimates predictive error when data have temporal, spatial, hierarchical or phylogenetic dependence; block CV is needed. | Justifies site- and year-holdout designs. | Abstract (2,053 chars). |
| `meyer2021` | Defines the area of applicability from a predictor-space dissimilarity index weighted by variable importance. | Supports the transfer/domain discussion; not implemented as a separate model here. | Abstract (2,271 chars). |
| `ploton2020` | Central African forest biomass; non-spatial validation suggests >50% variance explained, spatial validation reveals quasi-null predictive power. | Shows why random CV is not evidence of transferability. | Abstract (1,130 chars). |
| `zaki2026` | One fixed Random Forest applied to 16 cities on 5 continents; within-city RMSE 1.07–3.93 °C; leave-one-city-out penalty median 1.76 °C and mean 2.56 °C; four cities exceed 4 °C and need local retraining; within-city accuracy does not predict transfer penalty (r = −0.15). | Closest published analogue for cross-city LST transfer; supports local-validation conclusion. | Abstract (publisher/UNDIP repository). |
| `siddik2021` | US data centers use ~1.8% of national electricity and produce ~0.5% of US GHG emissions; water footprint overlaps water-stressed watersheds. | Sector context only; no site-level operating claim. | Abstract + full text. |
| `masanet2020` | Global data-center energy growth slowed because of efficiency gains; policy can maintain this. | Sector context; cautions against assuming energy use scales with floor area. | Abstract (112 chars). |
| `jones2018` | Nature news feature on data-center electricity use and efficiency. | Public-context citation only; not a quantitative source. | Abstract + article page. |
| `pisyam2024` | Medan, Indonesia; Landsat 8 (2013) and Landsat 9 (2022); LST, NDVI and NDBI with simple regression to describe UHI distribution. | Local Indonesian precedent and contrast in research question. | Abstract (1,633 chars) + PDF landing page. |
| `dama2025` | Kotamobagu, Indonesia, 2002–2022; NDVI and LST, correlation analysis plus field survey. Reported LST falls from 17.4 to 8.7 °C, which is not physically plausible as surface temperature. | Cite for study design/local context only; do not cite its temperature values or correlations as benchmarks. | Abstract (1,420 chars). |
| `tanoori2024` | Shiraz, Iran; compares ML models for LST prediction across land-cover types; DNN and XGBoost perform best; links urban configuration metrics to LST. | Recent ML-for-LST context. | Abstract (CoLab). |
| `ye2023` | Landsat 9 two-channel TIR; ensemble learning estimates LST directly from top-of-atmosphere brightness temperature without external atmospheric parameters. | Recent ML retrieval context; not used as the retrieval method here. | Abstract (1,502 chars). |
| `usgsc2` | USGS product documentation for Landsat Collection 2 Level-2 science products, including surface temperature. | Data source and product definition. | Product page. |

## References checked but deliberately not used

| Candidate | Reason |
| --- | --- |
| `zhu2017` (deep-learning review) | Accurate, but too general for the claims in this paper; adding it would be padding. |
| `zaki2026` preprint/Zenodo records | The peer-reviewed article is cited instead. |
| Additional Gea articles found in search | Not needed; two local precedents are enough, and the paper should not imply a Gea-specific literature review. |

## Notes for the JIKI version

- JIKI uses IEEE numeric citations, so all 32 entries can be cited in order of first
  appearance.
- The abstract must stay 150–250 words and 3–5 keywords.
- Keep sector-wide data-center references in the Introduction/Discussion only; never
  next to a site-level sentence in a way that implies measured operational heat.
- `dama2025` is the weakest source numerically; if a reviewer questions it, the sentence
  can be reduced to "a local NDVI–LST correlation study" without quoting values.
