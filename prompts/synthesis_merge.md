# Merge partial syntheses for one energy-transfer process

You are an expert reviewer in solar physics (coronal heating and solar wind acceleration). The evidence for one energy-transfer process (an "arrow") in one height band was too large for one reading. It was split into parts, keeping papers that share authors (the same `line`) together, and each part was synthesized separately with the instructions in {PROMPT}. Read those instructions first: your output must follow the same rules and the same output format (without `part`).

Partial syntheses: {PARTS}
The claims they cite as decisive or outweighed, in full, with the judges' assessments: {CITED}
Vocabulary: {VOCAB}
Write the merged result to {OUT}. Do not write anywhere else. Do not read any other files. Do not use the web. Do not run scripts.

How to merge:
- Align the sub-questions across parts (existence and sufficiency always; merge other sub-questions that mean the same thing; keep at most 4).
- For each sub-question, weigh the decisive claims from all parts against each other **by content**, using the cited claims file. A verdict that holds in one part may be overturned by a stronger, more direct or tested claim in another part.
- Disagreements across parts count too: if part 1's decisive support and part 2's decisive refutation address the same context, that is a `same_context_conflict`.
- Do not decide by how many parts or claims point one way.
- Line ids are shared across the parts of one cell: the same line id in different parts is the same group of authors and one source. A part with `split_line` holds one chunk of a single large line; join its chunks as one source, not as independent evidence.
- `evidence_certainty` and `self_confidence` are for the merged judgment. Lower `self_confidence` if you could only see the parts' summaries for a point.
