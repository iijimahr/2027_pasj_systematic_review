# Judging and Blinding Verification Outputs

This directory contains blinded argument cards (`blinded_cards/`), the blind-ID mapping (`blind_id_to_bibcode.tsv`), the name replacement table (`blind_names.tsv`), and claim-level judgments (`judgments_codex/`, `judgments_sonnet/`) strictly filtered to the 393 CC/arXiv main-sample papers.

## Warning on re-identification test outputs (`judgments_*/reid_*`)

Re-identification outputs (`reid_*.jsonl`) are **unverified model predictions** collected solely to evaluate the effectiveness of blinding.
They frequently disagree across models and may contain **incorrect author names, affiliations, titles, journals, or publication years**.
They **must not be used as bibliographic records** or treated as factual metadata about any researcher or publication.

## Scope of model appraisals

The classifications and appraisals in `judgments_*` represent model-generated assessments under a specified protocol.
They evaluate the strength of evidence presented for specific physical processes and **do not constitute grades of individual papers or judgments about the competence, integrity, or scientific standing of individual researchers**.
We welcome scrutiny of individual classifications and interpretations—particularly from the authors of the original studies—via GitHub Issues or by direct email to the corresponding author (see the paper); verified feedback will be documented alongside the frozen protocol outputs.
