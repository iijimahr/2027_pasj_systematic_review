# Terminology and Internal-Identifier Map (`TERMINOLOGY_MAP.md`)

This document maps the human-readable physical and methodological terms used in the PASJ review paper
to the internal identifiers, YAML/TSV column names, and enum values stored in this release repository.
Because several short tokens (e.g., `inferred`, `high`, `minor`, `support`, `line`) appear in multiple pipeline stages with distinct meanings,
the primary key is the pair **(Context, Internal ID)**.

## 1. Spatial Regions and Height Codes

| Internal ID | Context | Paper term (EN) | Notes / physical definition |
|---|---|---|---|
| `1` | Screening / taxonomy | Photosphere (part of base band) | Photospheric layer (~6,000 K) |
| `2` | Screening / taxonomy | Photosphere to coronal base (part of base band) | Chromosphere and transition region |
| `1--2`, `base`, `根元` | Aggregation / cards | Base band (photosphere–coronal base) | Primary target band of this review |
| `3a` | Screening / taxonomy | Sub-Alfvénic corona (part of upper band) | Coronal base to the Alfvén radius |
| `3b` | Screening / taxonomy | Outer corona (part of upper band) | Tens of solar radii |
| `4` | Screening / taxonomy | Interplanetary space (part of upper band) | Beyond outer corona / solar wind |
| `3a--4`, `upper`, `上空` | Aggregation / cards | Upper band (corona–solar wind) | Secondary band (requires base link in corpus) |

## 2. Energy States (`node` = `form` × `layer`)

In the paper, `node` is introduced in Sec. 3.2 as an energy state defined by an **energy form** (`form`, 24 types) and a **plasma regime** (`layer`, 6 regimes).
Plasma regimes are classified by physical state rather than geometric altitude (e.g., cool prominence plasma is assigned to `chromosphere` regardless of height).

### 2.1 Plasma Regimes (`layer`, 6 regimes)

| Internal ID | Figure label | Vocabulary name |
|---|---|---|
| `subsurface` | subsurface | subsurface (convection zone) |
| `photosphere` | photosphere | photosphere |
| `chromosphere` | chromosphere | chromosphere (cool, partially ionized plasma) |
| `transition_region` | transition region | transition region |
| `corona` | corona | corona |
| `solar_wind` | solar wind | solar wind / heliosphere |

### 2.2 Energy Forms (`form`, 24 types)

| Internal ID | Figure label (Fig. 4) | Vocabulary name |
|---|---|---|
| `convective_ke` | convective KE | convective kinetic energy |
| `vortex_flow_ke` | vortex flow KE | vortex / swirl flow kinetic energy |
| `p_mode_oscillation` | p-mode oscillation | p-mode / global oscillation energy |
| `global_flow_ke` | large-scale flow KE | large-scale flow kinetic energy (differential rotation, meridional flow) |
| `magnetic_energy` | magnetic energy | magnetic energy (magnetic flux, near-potential) |
| `magnetic_free_energy` | magnetic free energy | magnetic free energy (stress, current sheet, twist) |
| `alfven_wave` | Alfvén wave | Alfvén wave |
| `kinetic_alfven_wave` | kinetic Alfvén wave | kinetic Alfvén wave (KAW) |
| `ion_cyclotron_wave` | ion-cyclotron wave | ion cyclotron wave (high-frequency wave) |
| `kink_wave` | kink wave | kink wave (transverse wave) |
| `sausage_wave` | sausage wave | sausage wave |
| `acoustic_wave` | acoustic wave | acoustic wave |
| `slow_wave` | slow wave | slow magnetoacoustic wave |
| `fast_wave` | fast wave | fast magnetoacoustic wave |
| `gravity_wave` | gravity wave | internal gravity wave (acoustic-gravity wave) |
| `kinetic_plasma_wave` | kinetic plasma wave | kinetic plasma wave (ion acoustic, lower hybrid, whistler, drift, Langmuir) |
| `bulk_flow_ke` | bulk flow KE | bulk flow kinetic energy and mass (jet, spicule, upflow) |
| `solar_wind_bulk_ke` | solar wind bulk KE | solar wind bulk kinetic energy |
| `thermal_energy` | thermal energy | thermal energy (heating) |
| `nonthermal_particles` | non-thermal particles | non-thermal particles (beams, suprathermal tails) |
| `radiation` | radiation | radiation |
| `gravitational_energy` | gravitational energy | gravitational potential energy |
| `exotic_energy` | exotic energy | exotic energy source (axion, dark matter, neutron, accretion) |
| `wave_unspecified` | wave (unspecified) | MHD wave / wave (type unspecified) |

## 3. Physical Process Vocabulary (`arrow`, 45 processes)

In the paper, `arrow` is defined in Sec. 3.2 as an energy transport or conversion process and referred to in Sec. 4 and Figs. 6–7 using natural physical names.
In Fig. 7 (energy pathway map), **circles** represent physical processes (`arrow`), and **directed links** represent consecutive processes reported within a single claim in primary papers (width proportional to the square root of independent research groups).

| Internal ID (`arrow`) | Physical role (Figs. 6–7) | Paper / Figure label | Vocabulary full name |
|---|---|---|---|
| `wave_excitation` | injection | wave excitation | wave excitation (driving by flows / oscillations) |
| `footpoint_stressing` | injection | footpoint stressing | footpoint stressing (shear / twist / helicity injection) |
| `small_scale_dynamo` | injection | small-scale dynamo | small-scale dynamo |
| `flux_emergence` | injection | flux emergence | flux emergence |
| `flux_cancellation` | injection | flux cancellation | flux cancellation / convergence |
| `flux_tube_interaction` | injection | flux-tube interaction | flux tube / loop interaction (collision, coalescence) |
| `large_scale_flux_transport` | injection | large-scale flux transport | large-scale flux transport |
| `electrodynamic_coupling` | injection | electrodynamic coupling | electrodynamic coupling (circuit, thermoelectric, induced electric field) |
| `gravitational_release` | injection | gravitational energy release | gravitational energy release |
| `braiding_thinning` | magnetic release | braiding & sheet thinning | braiding / current sheet formation |
| `magnetic_relaxation` | magnetic release | magnetic relaxation | magnetic relaxation / helicity condensation |
| `magnetic_reconnection` | magnetic release | magnetic reconnection | magnetic reconnection |
| `interchange_reconnection` | magnetic release | interchange reconnection | interchange reconnection |
| `eruption` | magnetic release | eruption | eruption (minifilament / flux rope) |
| `plasmoid_formation` | magnetic release | plasmoid formation | tearing / plasmoid formation |
| `upward_propagation` | wave transport | upward propagation | upward propagation / transmission (energy flux) |
| `wave_reflection` | wave transport | wave reflection | wave reflection |
| `mode_conversion` | wave transport | mode conversion | mode conversion / mode coupling |
| `resonant_absorption` | wave transport | resonant absorption | resonant absorption |
| `parametric_decay_instability` | wave transport | parametric decay instability | parametric decay instability (PDI) |
| `turbulent_cascade` | wave transport | turbulent cascade | turbulent cascade |
| `turbulent_dissipation` | dissipation | turbulent dissipation | turbulent dissipation (turbulent heating) |
| `ion_cyclotron_resonance` | dissipation | ion-cyclotron resonance | ion cyclotron resonance |
| `landau_damping` | dissipation | Landau damping | Landau damping / collisionless damping |
| `kelvin_helmholtz_instability` | dissipation | Kelvin–Helmholtz instability | Kelvin-Helmholtz / shear-flow instability |
| `ion_neutral_damping` | dissipation | ion–neutral damping | ion-neutral damping / ambipolar diffusion |
| `ohmic_dissipation` | dissipation | Ohmic dissipation | Ohmic / resistive / viscous dissipation |
| `kinetic_instability` | dissipation | kinetic instability | kinetic / plasma instability |
| `shock_dissipation` | dissipation | shock dissipation | shock formation and dissipation |
| `phase_mixing` | dissipation | phase mixing | phase mixing |
| `compressional_heating` | dissipation | compressional heating | compressional / adiabatic heating |
| `beam_heating` | dissipation | beam heating | beam (collisional) heating |
| `velocity_filtration` | dissipation | velocity filtration | velocity filtration |
| `particle_acceleration` | dissipation | particle acceleration | particle acceleration |
| `pumping` | dissipation | magnetic/ionization pumping | magnetic / ionization pumping |
| `exotic_energy_release` | dissipation | exotic energy release | exotic energy release |
| `thermal_pressure_acceleration` | heat, mass and wind | thermal pressure acceleration | thermal pressure acceleration |
| `wave_pressure` | heat, mass and wind | wave pressure | wave pressure / ponderomotive force |
| `magnetic_force_acceleration` | heat, mass and wind | Lorentz-force acceleration | Lorentz / diamagnetic force acceleration |
| `mass_energy_advection` | heat, mass and wind | mass & energy advection | mass and energy advection (mass supply, enthalpy flux) |
| `chromospheric_evaporation` | heat, mass and wind | chromospheric evaporation | chromospheric evaporation |
| `thermal_conduction` | heat, mass and wind | thermal conduction | thermal conduction |
| `radiative_cooling` | heat, mass and wind | radiative cooling | radiative cooling |
| `radiative_absorption` | heat, mass and wind | radiative absorption | radiative absorption / radiation pressure |
| `thermal_instability` | heat, mass and wind | thermal instability | thermal instability / thermal non-equilibrium |

## 4. Search Queries, Screening Decisions, and Exclusion Codes

| Internal ID | Context | Paper term (EN) | Notes |
|---|---|---|---|
| `main_arrow_v4` | `search/queries.yaml` | Solar-wind source query | Main query 1 (3,253 records) |
| `root_v5` | `search/queries.yaml` | Lower-atmosphere energy-injection query | Main query 2 (7,229 records; full text printed in Sec. 3.1) |
| `review_v5` | `search/queries.yaml` | Review-article query | Main query 3 (144 records) |
| `widen_v6` | `search/queries.yaml` | Mechanism-agnostic widened query | Expanded query without mechanism terms (1,012 records) |
| `include` / `exclude` / `unsure` | `screening/decisions.tsv` | Included / excluded / uncertain | Independent dual screening by two AI screeners |
| `inferred` | Screening (`screening/decisions.tsv`) | One-step inferential retention | Record kept when a single inferential step links base transport to coronal/wind supply |
| `X1` | Preprocessing | Duplicate record | Removed prior to AI screening (bibcode/DOI/arXiv ID) |
| `X2` | Preprocessing | Non-article document type | Removed prior to AI screening (only refereed `doctype:article` kept) |
| `X3` | Screening exclusion | Off-topic | Outside solar coronal heating / wind acceleration scope (e.g., other stars, CMEs, flares) |
| `X4` | Screening exclusion | No energy-injection claim | Does not discuss a physical source/injection mechanism |
| `X5` | Preprocessing / screening | Ineligible year or language | Pre-1940 or non-English |
| `X6` | Full-text retrieval | Full text unavailable | Tracked separately in retrieval (`sample/unavailable.tsv`) |
| `X7` | Screening exclusion | Outside target pathways (`other arrow`) | Coronal/kinetic heating only without lower-atmosphere injection |
| `X8` | Screening exclusion | No lower-atmosphere link (`height outside base`) | Upper-atmosphere propagation/dissipation only |
| `split` | Screening summary | Excluded for different reasons | Excluded by both screeners with different reason codes |
| `unmapped` | `assignment/abstract_assignment.tsv` | Out-of-vocabulary free-text concepts | Process descriptions not matched to the 45-process vocabulary |

## 5. Sampling and License Eligibility

| Internal ID | Context | Paper term (EN) | Notes |
|---|---|---|---|
| `stratum` | `sample/node_sample_*.tsv` | Sampling stratum | 126 strata: non-thermal nodes + abstract-agreed candidate processes |
| `rank < 10` (`k = 10`) | Sampling | Target cap per stratum ($k = 10$) | 0-indexed rank; available count $n_s$, sampled count $m_s$ |
| `tier 1` | `sample/license_tiers.tsv` | Creative Commons (CC) licensed version | 121 papers in main sample (89 arXiv CC + 32 publisher CC) |
| `tier 2` | `sample/license_tiers.tsv` | arXiv perpetual-license version | 272 papers in main sample |
| `tier 3` | License audit (excluded) | Non-CC publisher free-access version | e.g., AAS Free Access; 72 removed in post-hoc switch |
| `tier 4` | License audit (excluded) | Other unclear-license version | 26 removed in post-hoc switch |
| `author_copy` | Fetch ledger (excluded) | Author-held copy | 0 papers in the 393-paper CC/arXiv main sample |
| `no_source` / `fetch_failed` | Retrieval | No publicly accessible full text / download failed | Replaced iteratively by next rank in stratum |
| `license_1` | `aggregate/cells_license_1.tsv` | CC-only sensitivity analysis | Restricted to the 121 CC-licensed (`tier 1`) papers |

## 6. Argument Card YAML Schema and Appraisal Scales

| Internal ID | Context | Paper / Fig. 5 term (EN) | Notes |
|---|---|---|---|
| `arrows` | Card YAML | `processes` (process sequence) | Ordered list of process IDs in a claim |
| `height` | Card YAML | `region` (height band) | `base` or `upper` |
| `dir` (`support`/`refute`/`compare`/`neutral`) | Card YAML | `stance` (claim stance) | Distinguishes claim direction from aggregated evidence state |
| `loc` | Card YAML | `section` (source location) | Section/figure/page location in the paper |
| `quote` → `quote_sha256` | Release scrubbing | Verbatim quotation hash | NFKC-normalised, lower-cased SHA-256 hash in release |
| `inferred` | Card extraction | Inferred claim | Claim inferred during extraction rather than explicitly stated (excluded from main aggregation) |
| `own_claim` (`yes`/`no`) | Appraisal JSONL | Own finding (`own_finding`) | Whether the claim reports the paper's own result rather than cited background |
| `basis` (`direct_obs`/`indirect_obs`/`simulation`/`theory`/`none`) | Appraisal JSONL | Evidence basis | Type of supporting evidence for the claim |
| `method`, `indirectness`, `imprecision`, `coherence`, `alternatives` (`alt`), `tuning` | Appraisal JSONL | Six GRADE/CERQual concerns | Rated `none`, `minor`, or `serious` |
| `prediction_confirmed`, `multiple_lines` | Appraisal JSONL | Two upgrade factors | Prior prediction confirmed; corroboration by independent evidence lines |
| `confidence` (`very_low`/`low`/`moderate`/`high`, 0–3) | Appraisal JSONL | Claim-level evidence confidence (0–3) | Distinct from post-hoc synthesis self-rated confidence and CLI reasoning effort |
| `tested` (`tested`/`partly`/`untested`) | Appraisal JSONL | Observational comparison status (`obs_comparison`) | Directly tested, partly compared, or untested against observations |

### Distinction Among Three Confidence / Effort Scales

| Scale | Internal values | Context | Paper term |
|---|---|---|---|
| Claim-level evidence confidence | `very_low` (0), `low` (1), `moderate` (2), `high` (3) | `judging/judgments_*` | Claim confidence (0–3); mean $\ge 1.5$ defines credible claims |
| Synthesis self-rated confidence | `low`, `medium`, `high` | `posthoc/synthesis/` | Model self-rated confidence in post-hoc content synthesis |
| Model execution effort | `reasoning effort: high` | Codex CLI (`GPT-6.2-sol`) | Reasoning-effort setting (execution metadata, not an evidence rating) |

## 7. Aggregation, Evidence States, and Sensitivity Variant IDs

| Internal ID | Context | Paper term (EN) | Notes |
|---|---|---|---|
| `line` | `aggregate/` | Independent research group | Connected component of co-authorship graph within each process–band cell |
| `cell` | `aggregate/` | Process–band cell | 45 processes × 2 height bands = 90 cells |
| `S`, `St`, `R`, `Rt` | `aggregate/cells_*.tsv` | $S, S_{\rm t}, R, R_{\rm t}$ | Independent groups with credible (mean conf. $\ge 1.5$) supporting/refuting claims (`t` = `tested` or `partly`) |
| `強い支持` / `strong_support` | Aggregation / D0 | *strong support* | $S_{\rm t} \ge 2$ and $R = 0$ |
| `支持あり` / `support` | Aggregation / D0 | *support* | $S_{\rm t} = 1$ and $R = 0$ |
| `支持・反証の併存` / `support_and_refutation` | Aggregation / D0 | *support and refutation* | $S \ge 1$ and $R \ge 1$ |
| `反証あり` / `refutation` | Aggregation / D0 | *refutation* | $R \ge 1$ and $S = 0$ |
| `強い反証` / `strong_refutation` | Aggregation / D0 | *strong refutation* | ($R_{\rm t} \ge 2$ or decisive refutation [mean $\ge 2.5$ & `tested`]) and $S = 0$ |
| `検証不足` / `insufficient` | Aggregation / D0 | *insufficient* | None of the above (records 3 sub-reasons: no claims, no credible claims, credible but untested) |
| `model_codex` / `model_sonnet` | Sensitivity (prereg.) | Single appraiser (GPT-6.2-sol / Claude Sonnet 5.5 only) | Preregistered variants 1–2 |
| `conf_min` | Sensitivity (prereg.) | Minimum of two models' confidence | Preregistered variant 3 |
| `with_inferred` | Sensitivity (prereg.) | Include inferred claims | Preregistered variant 4 |
| `own_either_no` | Sensitivity (prereg.) | Strict own-finding filter (drop if either says no) | Preregistered variant 5 |
| `indep_first_author` | Sensitivity (prereg.) | Groups defined by first author only | Preregistered variant 6 |
| `thr_1.0` / `thr_2.0` | Sensitivity (prereg.) | Credible confidence threshold 1.0 / 2.0 | Preregistered variants 7–8 |
| `strong_1` / `strong_3` | Sensitivity (prereg.) | *strong support* threshold 1 / 3 groups | Preregistered variants 9–10 |
| `decisive_2.0` | Sensitivity (prereg.) | Decisive-refutation threshold 2.0 | Preregistered variant 11 |
| `ref_tested_1` | Sensitivity (post-hoc) | Observationally compared refutation only ($R_{\rm t} \ge 1$) | Post-hoc refutation-symmetry variant 1 |
| `ref_any_2` | Sensitivity (post-hoc) | Refutation $\ge 2$ groups ($R \ge 2$ or decisive) | Post-hoc refutation-symmetry variant 2 |
| `ref_tested_2_or_dec` | Sensitivity (post-hoc) | Symmetric refutation ($R_{\rm t} \ge 2$ or decisive) | Post-hoc refutation-symmetry variant 3 |

## 8. Post-Hoc Synthesis, No-Literature Baseline (`D0`), and Exploratory Labels

| Internal ID | Context | Paper term (EN) | Notes |
|---|---|---|---|
| `D0` | `d0/` | No-literature baseline (prior rating without supplied papers) | 3 models × 3 runs across all 90 cells |
| `has_support` / `refute_only` / `insufficient` | `d0` 3-way collapse | Three-category collapsed comparison | Collapses *strong support* + *support* + *support and refutation*, *refutation* + *strong refutation*, and *insufficient* |
| `d0_probe` (`minor`) | `posthoc/review_defense/d0_probe/` | Post-hoc existence/sufficiency probe (incl. minor/partial caveats) | Base 45 cells with explicit existence vs. sufficiency separation |
| `split_line` | `posthoc/synthesis/` | Block-split full-record synthesis | Splits large co-authorship groups across input chunks to avoid excerpting |
| `supported` / `depends_on_context` / `insufficient_evidence` | `posthoc/synthesis/` | Existence/sufficiency supported / context-dependent / insufficient evidence | Post-hoc content synthesis verdict categories |
| `propose`, `test`, `discriminate`, `measure`, `review`, `other` | `posthoc/aim_years/` | Six primary research aims | Abstract-level classification of 2,854 papers |
| `simulation`, `observation`, `theory`, `review`, `analysis` | Card `type` | Five study types | `analysis` = statistical/secondary data analysis |
| `decisive`, `suggestive`, `inconclusive` | `posthoc/discrimination_papers/` | Decisive / suggestive / inconclusive discrimination | Author-framed discrimination conclusions across 19 deep-read papers |
| `upper_SR_2014` | `posthoc/review_defense/year_permutation_stats.tsv` | Upper-band *support and refutation* cell count up to 2014 | Only metric with one-sided permutation $p = 0.017$ |

## 9. Preregistration Changelog and Methodological Notes

- **Aggregation-rule preregistration**: Recorded in git history (`spec/HISTORY.txt`, commit `83db941`; pre-computation update `1b8f96d` removing the weakest-link rule for chains).
- **Boundary alignment**: Mean claim confidence threshold is inclusive ($\ge 1.5$), and the three sub-reasons for insufficient evidence are unified under *insufficient* (preserving sub-reason counts in `aggregate/cells_*.tsv`).
- **Post-hoc sample switch**: Switched from the initially registered 438-paper sample to the 393-paper CC/arXiv-only sample after verifying the 14-cell difference (`sample/node_sample_registered_438.tsv` → `sample/node_sample_main_393.tsv`). Quality-audit subsamples (66 double-extracted, 44 re-judged, 50 re-identification) and the full-text comparator rate (53.2%) were conducted on the pre-switch sample; this release exposes only the 393-paper main-sample subsets (`cards/second_sonnet/`: 51 papers; `judging/judgments_*/rej_*`: 37 papers; `reid_*`: 33 papers).
