# Rights, Third-Party Content, and Disclaimers

This document clarifies the copyright, licensing, and usage boundaries of this repository. It is provided for transparency and scholarly hygiene and does not constitute legal advice.

## 1. Scope of licences

- **Data (original contributions)**: Licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0) **only to the extent that the contributor holds the relevant rights** (see `LICENSE-DATA`). This applies to the original selection, arrangement, taxonomy, structured annotations, protocol specifications, and analysis outputs where applicable.
- **Code (`code/`)**: Separately licensed under the MIT License (see `LICENSE-CODE` and `code/LICENSE`).
- **No licence over third-party content**: No licence is granted to third-party publications, third-party copyrighted material, bibliographic databases, or any other material for which the contributor does not hold licensing rights. No exclusive rights are asserted over facts, bibliographic identifiers, or public-domain material.

## 2. Source-text minimization and analysed publications

- **No source PDFs, abstracts, or verbatim quotes**: Full texts, retrieved abstracts, and verbatim evidence quotations (`quote`) from source publications are excluded from this release. Cards retain only source locations (`loc`) and normalised SHA-256 hashes (`quote_sha256`).
- **Automated overlap masking**: As an engineering safeguard, runs of 12 or more consecutive words matching main-sample full texts, quotes, or retrieved abstracts are replaced with `[…]` (see `MASKING.md`). Low lexical overlap and automated masking are engineering risk-reduction measures and do **not** constitute a legal safe harbor or a determination of copyright status, non-infringement, or non-adaptation.
- **Source licences of the 393 main-sample papers**:
  - **Creative Commons / public-domain papers (121 papers; tier 1)**: Includes 97 CC BY 4.0, 4 CC BY 3.0, 3 CC0, 3 public-domain, 9 CC BY-NC-ND (8 arXiv 4.0, 1 publisher 3.0), and 5 CC BY-NC-SA (4 arXiv 4.0, 1 arXiv 3.0) papers (`sample/license_tiers.tsv`, `sample/arxiv_license.tsv`).
  - **arXiv perpetual-license papers (272 papers; tier 2)**: Retrieved and analysed for research purposes under the arXiv API Terms of Use. The arXiv non-exclusive distribution licence grants distribution rights to arXiv rather than broad third-party redistribution rights to source manuscripts; accordingly, this release does not redistribute source PDFs or retrieved abstracts and is structured to publish independently designed physical-process metadata and evaluation outputs. This design description is not a legal determination of non-infringement or non-adaptation.
- **Bibliographic identifiers**: SciX bibcodes and public source URLs are included solely for scholarly reference and traceability.

## 3. Re-identification outputs (`judging/judgments_*/reid_*`)

Re-identification outputs are unverified model predictions collected solely to evaluate the effectiveness of blinding.
They may contain incorrect author names, affiliations, titles, and publication details and **must not be used as bibliographic records** (see `judging/README.md`).

## 4. Academic appraisal disclaimer and feedback from original authors

The classifications, argument cards, and appraisals in this repository represent model-generated assessments under a specified research protocol.
They **do not constitute grades of individual papers or judgments about the competence, integrity, or scientific standing of individual researchers**, and they may contain misreadings or oversimplifications.
We warmly welcome scrutiny of individual classifications and interpretations—particularly from the authors of the original studies—via GitHub Issues on https://github.com/iijimahr/2027_pasj_systematic_review or by direct email to the corresponding author (see the paper).
Identifying cases in which AI agents misinterpret scientific literature is itself an important scientific objective of this work; verified feedback and corrections will be documented alongside the frozen protocol outputs.
