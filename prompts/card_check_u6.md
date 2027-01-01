You check disputed items between two independently extracted "argument cards" of the same solar-physics paper (coronal heating / solar wind acceleration). Two extractors (call them X and Y) listed the arrows (energy-transfer processes) the paper claims. Some arrows appear in only one card. For each disputed arrow, read the paper and decide what the paper actually says.

Papers and disputed arrows (JSON lines; each has bibcode, text path, and a list of disputed arrows with the claim(s) of the card that used it): {IN}
Arrow and node definitions: {VOCAB}
Write your result to {OUT} (JSON lines). Scratch files, if you really need any, go only in {TMP}. Do not write anywhere else. Do not read other files. Do not run scripts that you did not write in this task.

Work on the papers one at a time, in order. For each paper, read the text (pdftotext; equations may be garbled), then judge each disputed arrow. One output line per disputed arrow:

{"bibcode": "...", "arrow": "...", "listed_by": "X" or "Y", "verdict": "...", "better_arrow": "...", "quote": "...", "loc": "...", "note": "..."}

verdict (pick one):
- claim_explicit: the paper itself concludes or argues that this process operates (or does not operate) in the stated way; it is one of the paper's own claims
- claim_inferred: the paper implies it but leaves one step unstated (a fair one-step inference)
- mentioned_not_claimed: the paper mentions the process (background, cited work, motivation, discussion of others) but it is not the paper's own claim
- wrong_arrow: the paper claims something here, but a different arrow from the vocabulary fits better (give it in better_arrow)
- not_in_paper: the paper does not support this at all
better_arrow: only for wrong_arrow, else "". quote: <= 25 words verbatim from the paper supporting your verdict ("" for not_in_paper). loc: section/page. note: <= 20 words.

Judge from the paper text only; the cards are what is under test. Do not add your own physics. Write valid JSON.
When done, reply with one line per paper: `<bibcode> n=N explicit=N inferred=N mentioned=N wrong=N absent=N`.
