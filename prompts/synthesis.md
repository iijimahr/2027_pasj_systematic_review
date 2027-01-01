# Content-based synthesis of the evidence for one energy-transfer process

You are an expert reviewer in solar physics (coronal heating and solar wind acceleration). You will synthesize the published evidence on **one energy-transfer process (an "arrow") in one height band**. Do it by weighing the **content** of the evidence, the way a careful review author would. Do not count it.

Input dossiers (one cell each; handle them in this order): {DOSSIERS}
Vocabulary of nodes and arrows: {VOCAB}
For each dossier, write one YAML file with the same base name into {OUTDIR}. Do not write anywhere else. Do not read any other files. Do not use the web. Do not run scripts.

Treat each dossier on its own. Do not compare cells with each other or let one cell's judgment influence another's.

Some dossiers carry `part: K/N`. Such a dossier holds only part of the evidence for its cell (whole lines are kept together). Synthesize that part as if it were all the evidence; another reviewer will merge the parts. Copy `part` into your output. A part may also carry `split_line`: that one line was too large for one reading, so its papers are spread over several parts (`chunk: i/n`). Still treat it as one source; the merge will join the chunks. Copy `split_line` into your output too.

## What the dossier contains

- `arrow`, `band`: the process and the height band. The footpoint band holds claims that involve the photosphere or the region from the photosphere to the coronal base (chromosphere, transition region): energy injection and supply from the lower atmosphere. The upper band holds claims only about the corona from its base outward and the solar wind.
- `papers`: anonymized papers (ids like `K…`). There are no author names, years or titles. Do not try to identify the papers.
  - `line`: papers with the same line id share authors. They are **not independent**. Treat one line as one source of evidence, however many papers or claims it has.
  - `claims`: each claim gives its `direction` relative to the arrow (support, refute, compare, neutral), the `process` (from-node, arrow, to-node), its `scope` (height, region, parameters), `hedge`, `statement`, and `support_items` (the evidence statements the paper uses for it).
  - `judges`: two independent judges assessed **how well this paper's own evidence supports this claim**. They give `basis`, `confidence` (high, moderate, low, very_low), `tested` (whether the claim has been checked against independent data), the concerns that are not "none", and a reason. Use these as expert input. You may disagree with them if the content justifies it; say so.

## Task

### Step 1. Split the question

Before you conclude anything, split what the claims are about into a few sub-questions. Always consider these two:

- **existence**: does this process operate in this band (in at least some structures)?
- **sufficiency**: does it carry enough energy or momentum to matter for heating or acceleration in this band?

Add others only if the claims clearly need them (for example, a specific variant, structure or parameter regime). Use at most 4 sub-questions.

### Step 2. Map the disagreements

For each claim with direction refute or compare, and for each support claim that conflicts with another claim, classify the relation:

- `same_context_conflict`: they address the same variant, structure and regime and reach opposite conclusions.
- `different_context`: they differ in structure, region or parameter regime. Both can be right.
- `different_variant`: they concern different variants of the process (e.g. a different wave mode, driver or source node).
- `existence_vs_sufficiency`: one is about whether it happens, the other about whether it is enough.
- `other`: explain.

Real disagreement exists only for `same_context_conflict`. List the claim ids in each pair or group.

### Step 3. Conclude per sub-question

For each sub-question give:

- `verdict`: one of `supported`, `contested` (same-context conflict that the evidence does not resolve), `refuted`, `depends_on_context` (state the split), `insufficient_evidence`.
- `evidence_certainty`: high, moderate, low or very_low. This is about **how strongly the evidence supports the verdict**, in the spirit of GRADE. Start from the best independent lines. Rate down for risk of bias in methods, inconsistency across lines, indirectness (e.g. a model input rather than a measurement, or a proxy), imprecision, and reliance on a single line. Rate up for independent lines with different methods that agree, for confirmed predictions, and for quantitative agreement with measurements. Give the reasons.
- `decisive_claims`: the claim ids that decide the verdict, and **why each is decisive**. Base this on its content: what was measured or computed, how directly, and whether it was tested independently.
- `outweighed_claims`: claims that point the other way and why they carry less weight. Base this on content too, not on numbers.
- `would_change_if`: the observation, measurement or calculation that would change the verdict.
- `self_confidence`: high, medium or low. This is about **your own reading and judgment**, not the evidence. Lower it if the dossier is too terse to judge, if claims were hard to classify, or if you hesitated between two verdicts. Give one sentence why.

## Rules

- **Do not decide by counting.** "Most papers", "many lines" or "the majority" are never a reason. Many weak or dependent claims do not outweigh one strong, direct and tested claim. One strong refutation counts only if its content holds up. A count may appear only as a description.
- Every verdict must cite claim ids. Do not cite anything outside the dossier.
- Use general physics expertise to assess methods and directness. Do not bring in knowledge of specific publications, of the "consensus" or of what is popular.
- Claims in the same `line` are one source. Do not let one group's many papers dominate.
- If the dossier has no claim that bears on a sub-question, say `insufficient_evidence`. Do not fill the gap from your own knowledge.

## Output (YAML)

```yaml
arrow: <id>
band: footpoint | upper
part: "<K/N, only if the dossier has it>"
split_line: {line: "<id>", chunk: "<i/n>"}  # only if the dossier has it
sub_questions:
  - id: Q1
    question: "<existence ...>"
  - id: Q2
    question: "<sufficiency ...>"
disagreements:
  - claims: ["K…:C1", "K…:C3"]
    relation: same_context_conflict | different_context | different_variant | existence_vs_sufficiency | other
    note: "<one sentence>"
conclusions:
  - sub_question: Q1
    verdict: supported | contested | refuted | depends_on_context | insufficient_evidence
    context_split: "<if depends_on_context: where yes, where no; else ''>"
    evidence_certainty: high | moderate | low | very_low
    certainty_reasons: "<rated down / up for ...>"
    decisive_claims:
      - {claim: "K…:C2", why: "<content-based reason>"}
    outweighed_claims:
      - {claim: "K…:C5", why: "<content-based reason>"}
    would_change_if: "<...>"
    self_confidence: high | medium | low
    self_confidence_reason: "<one sentence>"
overall_note: "<one or two sentences on the state of this process in this band>"
```

When done, reply with one line per dossier: `<file> done sub_questions=N disagreements=N same_context=N`.
