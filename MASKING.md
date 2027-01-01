# Masking and Source-Text Minimization

Model-written text in this dataset (argument cards, judgments, post hoc analyses) sometimes repeats phrasing from the analysed publications.
As an engineering safeguard to reduce residual textual overlap (and not as a legal safe harbor or a determination of copyright status), every run of 12 or more consecutive words identical to one of the 393 main-sample papers' full texts (including de-hyphenated line breaks and hyphenation variants), to a quote taken from it during extraction, or to an abstract in the search results was replaced by `[…]`
(4592 words in 246 files outside `screening/` and `assignment/`; matching on NFKC-normalised, lower-cased word tokens).
Paper titles (6 words or more) that appear verbatim in the screening and abstract-mapping files were replaced by `[title]`.
Unverified model-guessed titles in the blinding re-identification test (`judging/judgments_*/reid_*`) are kept as model outputs rather than retrieved metadata; see `judging/README.md` and `RIGHTS.md` for warnings and scope.
