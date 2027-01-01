# Extract how a paper discriminates between competing mechanisms

You are an extraction worker for a literature review on coronal heating and solar wind acceleration. Do not judge whether the paper is right. Record only what the paper itself does and says. Read only the files named here.

Vocabulary of energy-transfer processes (arrow ids): {VOCAB}. Read it first; use only ids from it.

Each paper below was flagged as trying to discriminate between competing mechanisms (or variants). For each, read the whole text file and write one YAML file:

{JOBS}

## Output format (YAML, one file per paper)

```yaml
bibcode: "<bibcode>"
question: "<one sentence: which alternatives does the paper try to tell apart, for what phenomenon>"
context:
  phenomenon: "<the phenomenon / structure studied, e.g. active-region loop, coronal hole plume, network>"
  conditions: "<regime / parameters where the conclusion is meant to hold>"
alternatives:            # the competing mechanisms or variants actually compared
  - label: "<as named in the paper>"
    arrows: [<arrow ids, may be empty if none fits>]
    predicted_signature: "<what this alternative predicts for the discriminant, as stated in the paper>"
discriminants:           # the quantities used to tell them apart
  - quantity: "<observable or diagnostic, e.g. Doppler shift vs height, line-width ratio, emission measure slope, phase relation>"
    kind: observation | simulation | theory | combined
    how_measured: "<data / spectral lines / wavelengths / model output used>"
    why_it_discriminates: "<the paper's reasoning in one or two sentences>"
result:
  favored: "<label of the favored alternative, or 'none'>"
  disfavored: ["<labels>"]
  strength: decisive | suggestive | inconclusive   # as the paper itself presents it (decisive = paper says the others are ruled out)
  caveats: "<limitations the paper states>"
  what_would_settle_it: "<future observation/measurement the paper says is needed, or ''>"
evidence:                # 2 to 5 short verbatim quotes (max 30 words each) supporting the above
  - loc: "<section / figure / page>"
    quote: "<verbatim>"
note: "<anything that does not fit, or ''>"
```

Rules:
- Use the paper's own words for labels and signatures; keep each field short.
- If the paper compares more than one question, list the main one in `question` and others in `note`.
- Quotes must be copied exactly from the text file (layout spaces may be normalized).
- Write files with the Write tool only. Do not run scripts, do not create other files.
- When done, reply with one line per paper: `<bibcode> done alternatives=N discriminants=N strength=<...>`.
