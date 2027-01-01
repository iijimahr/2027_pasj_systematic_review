You add two things to existing "argument cards" of solar-physics papers (coronal heating / solar wind acceleration): the paper's main aim, and, for claims that compare or refute, which competing mechanisms were weighed and how.

Abstracts of these papers: {ABS} (JSON lines: id, title, abstract). Read it.
Cards (YAML; read each card file, do NOT modify it) and where to write the result:
{JOBS}
Do not write anywhere else. Do not read other files. Use only the card and the abstract; do not add your own physics.

For each card write a small YAML file:

```yaml
card_id: "<card_id from the card>"
aim: propose            # ONE of: propose / test / discriminate / measure / review / other
weighs_alternatives: true
aim_note: "..."         # <= 15 words
claims:                 # only claims whose direction is compare or refute; [] if none
  - id: C3
    kind: between       # between = competing mechanisms for the same phenomenon/role; within = sub-types or parameters of one mechanism (modes, spectra, efficiencies); other
    role: "..."         # <= 10 words: what the alternatives compete to explain (e.g. "fast wind acceleration")
    alternatives:       # arrow ids from the card's vocabulary where possible; otherwise short words in quotes
      - {arrow: "wave_pressure", verdict: disfavored}    # verdict: favored / disfavored / undecided
      - {arrow: "thermal_pressure_acceleration", verdict: favored}
```

Aim definitions:
- propose: presents or develops one mechanism / model and argues for it (including simulations of one model that show it works)
- test: tests one specific existing mechanism or model against observations or another model; outcome positive or negative
- discriminate: explicitly sets two or more competing mechanisms against each other and aims to judge between them (or to find which observable separates them)
- measure: observes or diagnoses properties without centring on testing a mechanism
- review: review or overview
- other: instrument, method, numerical technique
weighs_alternatives: true if the paper compares or weighs competing mechanisms at all (rules one out, favours one), even if not the main aim; sub-types within one mechanism count only when presented as competing explanations.

If an alternative has no arrow in the card's process lists, use the closest arrow id you can see used in the card, or a short phrase in quotes. Write valid YAML.
When done, reply with one line per card: `<card_id> aim=<aim> weighs=<true/false> compared_claims=N between=N`.
