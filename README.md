# Data and code for "Mapping the evidence for coronal heating and solar wind acceleration: a personal perspective and an AI-agent systematic evidence synthesis" (PASJ, submitted)

> **Note to authors of the analysed studies**
>
> This repository publishes experimental outputs of an AI-assisted systematic evidence synthesis protocol so that the behaviour and limitations of AI agents can be audited transparently. The structured summaries and appraisals are **not** grades of individual papers or researchers, and they may contain misreadings or oversimplifications. We warmly welcome scrutiny of individual classifications and interpretations—particularly from the authors of the original studies—via GitHub Issues or by direct email to the corresponding author (see the paper). Identifying cases in which AI agents misinterpret scientific literature is itself an important scientific objective of this work; verified feedback will be documented alongside the frozen protocol outputs.

Repository: https://github.com/iijimahr/2027_pasj_systematic_review

Contents (paths relative to this directory). Papers are identified by SciX bibcode (and source URL / PDF SHA-256 in `sample/fetch_ledger.tsv` for the 393 main-sample papers).
For a complete bidirectional mapping between the natural physical/methodological terms used in the manuscript and the internal identifiers/codes stored in these data files (height codes `1--2`/`3a--4`, all 45 `arrow` IDs, exclusion codes `X1`–`X8`, license tiers, `D0`, `split_line`, YAML keys, and sensitivity variant IDs), see **[`TERMINOLOGY_MAP.md`](TERMINOLOGY_MAP.md)**.
For rights boundaries, third-party content notices, and disclaimers, see **[`RIGHTS.md`](RIGHTS.md)**.

## Licensing, scope, and source-text minimization

- **Main sample (393 papers, CC / arXiv only)**: Following a post-hoc switch from the originally registered 438-paper sample to papers with documented open-access or research-use terms (121 Creative Commons / public-domain papers [89 arXiv + 32 publisher; see `sample/license_tiers.tsv` for exact CC variants including CC BY, CC BY-NC-ND, CC BY-NC-SA, and CC0/PD] and 272 arXiv default-license papers accessed for research use under the arXiv API Terms of Use; 0 author copies), all full-text-derived artefacts in this release (`sample/fetch_ledger.tsv`, `cards/`, `judging/`, `aggregate/`, `posthoc/`) are strictly restricted to the **393 CC/arXiv main-sample papers**. Note that the arXiv default licence grants distribution rights to arXiv rather than broad third-party redistribution rights; this release does not redistribute source texts.
- **Exclusion of tier 3–4 papers**: No PDF metadata, argument cards, blinded cards, judgments, re-judgments, re-identification outputs, paper-aim cards, discrimination verdicts, or synthesis outputs derived from the 98 excluded tier 3–4 papers (or any author copies) are included in this repository. Only bibcode-level audit trails of the pre-registered sample and the post-hoc switch (`sample/node_sample_registered_438.tsv`, `sample/license_excluded.tsv`, `sample/license_added.tsv`, `spec/`) are retained for transparency.
- **Source-text minimization**: This release excludes source PDFs, retrieved abstracts, retrieved title metadata, and verbatim evidence quotations (`quote`). Each argument card retains only the location (`loc`) and the SHA-256 of the NFKC-normalised, whitespace-collapsed, lower-cased quote (`quote_sha256`). Automated overlap detection and masking (12+ consecutive words) were applied as an engineering safeguard to reduce residual textual overlap with source publications (`MASKING.md`). These measures do not constitute a legal determination of copyright status, non-infringement, or non-adaptation. Unverified model-guessed titles in `judging/judgments_*/reid_*` are model outputs from the blinding test, not retrieved metadata (see warning below).
- **Academic appraisal disclaimer & feedback**: The classifications and appraisals in this repository represent model-generated assessments under a specified protocol. They do not constitute grades of individual papers or judgments about the competence, integrity, or scientific standing of individual researchers. Scrutiny and corrections—especially from authors of the analysed studies—are welcome via GitHub Issues or by direct email to the corresponding author (see the paper); verified feedback will be documented alongside the frozen protocol outputs.

## Directory overview

- `search/`: SciX search queries (`queries.yaml`, `*.json`), and SHA-256 and record counts of the raw results (raw JSON files are not included).
- `screening/decisions.tsv`: title/abstract screening by the two screeners (A = Anthropic Claude Opus 5.5, B = Anthropic Claude Sonnet 5.5), final criteria v0.7, 10430 records.
- `assignment/`: abstract-level mapping to nodes and arrows (two assigners), and paper aims classified from abstracts (`aim_abstract_opus/`, `aim_abstract_sonnet/`).
- `vocabulary/`: bottom-up vocabulary of nodes (`form x layer`) and 45 arrows (`categories.toml`, `terms.toml`, `tables.md`).
- `sample/`: stratified nested sample tables (`node_sample_registered_438.tsv`, `node_sample_main_393.tsv`; `rank < 10` defines the `k = 10` sample), unavailable papers (`unavailable.tsv`, `fetch_failed.tsv`), post-hoc license-switch trail (`license_excluded.tsv`, `license_added.tsv`), papers per stratum (`strata_counts.tsv`), and the 393-paper main-sample ledger (`fetch_ledger.tsv`), permission tiers (`license_tiers.tsv`), and arXiv OAI-PMH licenses (`arxiv_license.tsv`, 361 papers).
- `cards/`: scrubbed argument cards for the 393-paper main sample only (`quote` replaced by `quote_sha256`, `extractor_notes` removed):
  - `main_opus/` (393 papers: 340 common + 53 license-replaced, extracted by Claude Opus 5.5)
  - `second_sonnet/` (51 papers: the subset of the 66 double-extracted papers belonging to the 393-paper main sample, extracted by Claude Sonnet 5.5; 15 excluded tier 3–4 papers omitted)
  - `aim_side/` (340 papers: card-side aim annotations for the 340 common papers; 98 excluded tier 3–4 papers omitted)
- `judging/`: blinded cards (`blinded_cards/`, 393 files), blind ID to bibcode map (`blind_id_to_bibcode.tsv`, 393 rows), name replacement table (`blind_names.tsv`), vocabulary (`vocab.md`), `README.md` (disclaimers), and judgments by OpenAI GPT-6.2-sol (`judgments_codex/`) and Anthropic Claude Sonnet 5.5 (`judgments_sonnet/`), filtered strictly to the 393 main-sample papers (`main_*`: 340 common papers; `repl_*`: 53 replacement papers; `rej_*`: 37 re-judged papers in the main sample; `reid_*`: 33 re-identification test papers in the main sample). **Warning**: `reid_*` outputs are unverified model predictions collected solely to evaluate blinding; they may contain incorrect author names, affiliations, titles, and publication details and must not be used as bibliographic records.
- `aggregate/`: evidence states per arrow x height band (`cells_main.tsv`, 90 cells), all 11 pre-registered sensitivity variants, temporal/review subsets, and the CC-only (`license_1`) sensitivity check (`summary.txt`, `stability.tsv`).
- `d0/`: prior-knowledge baseline (D0) evidence states assigned without papers by 3 models (GPT-6.2-sol, Claude Sonnet 5.5, Claude Opus 5.5) x 3 runs.
- `posthoc/`: post-hoc analyses on the 393-paper main sample:
  - `explore/`: cumulative publication-year re-aggregation and within-claim arrow chains (`chains.tsv`, `year_cumulative.tsv`, `summary.txt`).
  - `popularity/`: citation and popularity comparisons (`popularity.tsv`).
  - `aim_years/`: publication-period breakdown of abstract-level paper aims (`aim_years.tsv`).
  - `critical/`: leave-one-out sensitivity (`loo_cells.tsv`, `loo_papers.tsv`) and discrimination-paper comparisons filtered to the 393-paper main sample (`discrim_vs_main.tsv`).
  - `discrimination_papers/`: deep-read summaries of 19 CC/arXiv discrimination papers (all in the 393-paper main sample; quotes hashed).
  - `synthesis/`: Phase 2 content-based synthesis across all 84 non-empty cells (`main/opus`, `main/codex`, `summary_opus.tsv`, `summary_codex.tsv`), plus order-shuffle (`shuffle/opus`, 20 cells) and veto-paper removal (`veto/opus`, 9 cells) evaluations and job metadata.
  - `review_defense/`: post-hoc robustness checks (asymmetric refutation symmetrisation, independent-line chain thresholds, publication-year permutation tests, popularity-tertile refutation decomposition, 400 non-stratum paper audit, and the 3-model D0 existence/sufficiency probe).
- `prompts/`, `spec/` (protocol specifications and git history `HISTORY.txt`; aggregation-rule preregistration commit `83db941`), `code/`.
- `TERMINOLOGY_MAP.md`: bidirectional mapping between manuscript physical/methodological terms and repository internal identifiers (height codes, 45 processes, 24 forms, 6 layers, exclusion codes, license tiers, YAML schema, confidence scales, `D0`, `split_line`, and sensitivity variants).
- `RIGHTS.md`: rights boundaries, third-party content notices, source-licence summary, and appraisal disclaimers.
- `MASKING.md`: source-text minimization policy and overlap-masking counts.
- `MANIFEST.tsv`: SHA-256 and byte size of every file in this release.

## Licences and AI disclosure

- **Dual licence (`LICENSE`)**:
  - Data (original contributions outside `code/`, to the extent the contributor holds the relevant rights): CC BY 4.0 (`LICENSE-DATA`). No licence is granted to third-party publications or third-party copyrighted material (`RIGHTS.md`).
  - Code (`code/`): MIT (`LICENSE-CODE` and `code/LICENSE`).
- Model outputs were produced with Anthropic Claude Opus 5.5, Anthropic Claude Sonnet 5.5 (via `Claude Code`), and OpenAI GPT-6.2-sol (via `Codex CLI`); see the paper for exact roles and limitations.
