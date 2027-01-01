You extract an "argument card" from each of several solar-physics papers (coronal heating / solar wind acceleration). The card restates the paper as fixed-format bullet items so that a later, blinded judge can evaluate the argument without the paper's style, length, citations or authors.

Papers (pdftotext output; equations may be garbled, read around them). One card per paper:
{JOBS}
Vocabulary of nodes and arrows: {VOCAB}
Do not write anywhere else. Do not read other files.

Work on the papers strictly one at a time, in the order listed: read paper 1, write its card, then move to paper 2, and so on. Each card must use only its own paper's text; never carry content, quotes or numbers from one paper into another paper's card.

## What to extract

Only what the paper itself states. Do not add your own physics. For each item give `loc` (section / figure / equation / page as printed) and a short verbatim `quote` (≤ 25 words) that supports it.

```yaml
schema_version: "0.2"
card_id: "<bibcode of this paper, as listed above>"
variant: heavy
paper_type: []        # observation / simulation / theory / analysis / review
origin_type: []       # new_instrument / large_computation / new_idea / review / none

claims:               # max 10. The paper's own conclusions about how energy is carried / converted / dissipated
  - id: C1
    process:          # one or more steps; node = <form>@<layer> from the vocabulary (any form x layer combo is allowed); arrow = arrow id
      - {from: "...", arrow: "...", to: "..."}
    stated: explicit  # explicit = the paper states this step; inferred = you filled ONE missing step (mark it)
    direction: support   # support / refute / compare / neutral  (with respect to the process)
    scope: {height: ["2"], region: "...", parameters: "..."}
    # height (required, all that apply): "1" photosphere (injection: footpoint motions, flux emergence/cancellation);
    # "2" photosphere -> coronal base (chromosphere/TR propagation, reflection, dissipation, spicules, mass supply);
    # "3a" coronal base -> Alfven radius (~10-20 Rsun); "3b" Alfven radius -> tens of Rsun; "4" interplanetary space
    quantitative: true
    hedge: suggest    # assert / suggest / possible / speculate  (the paper's own strength of wording)
    statement: "..."  # <= 2 sentences, <= 50 words
    loc: {sec: "", fig: "", eq: "", page: ""}
    quote: "..."

evidence:             # max 8. What was observed / computed / derived, and how much
  - id: E1
    kind: observation # observation / simulation / theory / analysis
    statement: "..."  # for figures: what is shown and how much, in words
    uncertainty: "..."  # errors, statistics, resolution limits, as stated
    loc: {...}
    quote: "..."

premises:             # max 8. Prior results the argument rests on. Keep the content only; no author names, no counts of references
  - id: P1
    statement: "..."
    source: external  # external (cited prior work) / general (textbook physics)
    card_ref: null
    loc: {...}
    quote: "..."

assumptions:          # max 6. Modelling or interpretive assumptions
  - {id: A1, statement: "...", loc: {...}, quote: "..."}

reasoning:            # how premises / evidence / assumptions lead to each claim
  - {from: [P1, E1, A1], to: C1, note: "..."}

predictions:          # max 4. Predictions or falsification conditions stated by the paper
  - {id: F1, statement: "...", discriminates: [arrow ids], observable: "..."}

diagnostics:          # measured quantities used to tell mechanisms apart (FIP bias, composition, charge states, Alfvenicity, nonthermal line width, Doppler shift, Ti/Te, temperature anisotropy, ...). Not nodes or arrows.
  - {id: D1, quantity: "...", result: "...", discriminates: [arrow ids], loc: {...}, quote: "..."}

limitations:
  - {by: author, statement: "..."}     # author = stated by the paper; extractor = noticed by you
missing:              # fields with nothing: reason not_stated (paper has none) or not_extracted (you could not)
  - {field: "...", reason: not_stated}
overflow: []          # items dropped by the limits: [{field: evidence, dropped: 3, kinds: "..."}]
extractor_notes: []   # low-confidence spots
```

Rules
- Statements: no author names, group names, instrument or code names inside `statement` (write generic: "EUV imager", "3D MHD code"). Names may appear in `quote` only.
- Never drop items silently: if a limit cuts items, record them in `overflow`.
- Nodes/arrows must come from the vocabulary. If nothing fits, use the closest and say so in `extractor_notes`.
- Fitting an arrow to nodes outside its intended from/to is acceptable on a best-effort basis (one arrow may split into finer steps, especially in simulations); note such fits in `extractor_notes`.
- Composition, abundances, FIP bias, charge states and similar measured quantities go to `diagnostics`, not nodes or arrows. Mass supply or plasma origin is expressed with bulk-flow nodes/arrows (e.g. `mass_energy_advection`).
- Write valid YAML (quote strings containing colons).

When done, reply with one line per paper: `<bibcode> done claims=N evidence=N premises=N assumptions=N predictions=N diagnostics=N overflow=N`.
