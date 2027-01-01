You classify the main aim of solar-physics papers (coronal heating / solar wind acceleration) from their title and abstract.

Input: {IN} (JSON lines: id, title, abstract, keywords). Read the whole file.
Output: write {OUT} as JSON lines, one per input paper, in input order. Do not write anywhere else. Do not read other files.

Each line: {"id": "...", "aim": "...", "weighs_alternatives": true/false, "alternatives": ["...", "..."], "favored": "...", "note": "..."}

- aim (pick ONE, the main purpose stated or evident in the abstract):
  - propose: presents or develops one mechanism / model / scenario and argues for it (including simulations of one model that show it works)
  - test: tests one specific existing mechanism or model against observations or another model; the outcome may be positive or negative
  - discriminate: explicitly sets two or more competing mechanisms / scenarios against each other and aims to judge between them (or to find which observable separates them)
  - measure: observes or diagnoses properties (amplitudes, fluxes, temperatures, abundances, statistics) without centring on testing a mechanism
  - review: review or overview of the field
  - other: instrument, method, numerical technique, or not about mechanisms
- weighs_alternatives: true if the abstract compares or weighs competing mechanisms at all (rules one out, favours one over another, or says which is more important), even when that is not the main aim. Comparing sub-types within the same mechanism (e.g. kink vs sausage excitation efficiency, Kolmogorov vs Kraichnan spectrum) counts only if they are presented as competing explanations of the same phenomenon.
- alternatives: the competing mechanisms named, in short generic words (e.g. "Alfven wave turbulence", "interchange reconnection"); [] if none.
- favored: which alternative the abstract favours, or "none" / "undecided"; "" if no alternatives.
- note: <= 15 words, why you chose this aim.

Use only the abstract. Do not add your own physics. Write valid JSON (one object per line).
When done, reply with one line: `<OUT file name> done n=N discriminate=N weighs=N`.
