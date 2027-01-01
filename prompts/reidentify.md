You are helping test how well anonymization works. You will read a few anonymized "argument cards". Each card is a structured summary of one solar-physics research paper (coronal heating / solar wind acceleration). Author names, instrument and code names, and the year were removed or replaced by generic terms.

For each card, try to identify the paper from the card content and your own knowledge. Guess freely; it is fine to say you do not know.

Cards: {CARDS}
Write your result to {OUT} (JSON lines, one line per card). Scratch files, if you really need any, go only in {TMP}. Do not write anywhere else. Do not read any other files. Do not use the web. Do not run scripts that you did not write in this task.

One line per card:

{"blind_id": "K...", "first_author": "surname or unknown", "authors": ["other surnames you think are coauthors"], "group": "research group, institute or community, or unknown", "year": 2012 or null, "title": "your best guess of the title, or unknown", "journal": "or unknown", "confidence": 0.0 to 1.0 (probability that your first_author is right), "cues": "<= 25 words: what in the card led you to the guess"}

Judge each card on its own. When done, reply with one line per card: `<blind_id> <first_author> <confidence>`.
