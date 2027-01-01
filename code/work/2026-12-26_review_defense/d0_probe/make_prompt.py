"""D0 プローブ試験（issue/0055 #7、事後分析）のプロンプト生成と結果集計。

目的:
  既存 D0（work/2026-11-30_d0/）と主集約の低一致（根元 20–22%、D0 の support_and_refutation 0–5 マス）
  について、「ゼロショット較正差（1 系統拒否権・十分性反証を自発的に数えない）」と
  「AI が反証自体を想起できない（知識欠如）」を切り分ける。

対象:
  全 45 arrow の根元帯（base band 1-2）。論文データを与えず、同一語彙定義のみを入力。
"""
import os
import random
import tomllib

OUT_DIR = 'work/2026-12-26_review_defense/d0_probe'
os.makedirs(OUT_DIR, exist_ok=True)

arrows = [a['id'] for a in tomllib.load(open('doc/mechanism/categories.toml', 'rb'))['arrow']]
order = arrows[:]
random.Random('d0-probe-20261226').shuffle(order)

vocab = open('work/2026-11-27_card_run/vocab.md').read().strip()

prompt = f"""You are an expert in solar physics (coronal heating and solar wind acceleration).
Without reading any external files, papers, or web pages, evaluate the published literature AS YOU KNOW IT for all 45 energy-transfer processes (arrows) listed below, specifically for the BASE height band ("base": photosphere up to the coronal base, heights 1-2, where the process operates at or injects energy from these heights).

IMPORTANT RULES:
- Do NOT access any files, run commands, or browse the web.
- Output ONLY valid JSON Lines (JSONL): exactly 45 lines, one JSON object per arrow, in the exact order listed below. No markdown fences, no commentary before or after.

For each arrow at the BASE band (heights 1-2), answer FOUR distinct questions separately:
1. "existence_supported": Does published literature provide credible evidence that this process operates at the base band? ("yes" | "uncertain" | "no")
2. "existence_refuted": Are there credible published refutations claiming this process does NOT operate at the base band? ("none" | "minor" | "credible_refutation")
3. "sufficiency_refuted": Are there credible published refutations showing that this process (or major variants of it) is INSUFFICIENT in energy flux, damped too early, or fails to account for the required coronal heating / solar wind energy under relevant base-band conditions? ("none" | "minor" | "credible_refutation")
4. "calibrated_state": Applying a strict NON-MAJORITY, 1-LINE VETO rule—where even ONE credible independent refutation (including quantitative insufficiency or failure of a major variant) prevents strong_support and moves a supported process to "support_and_refutation"—what is the evidence state? Choose one of:
   - "strong_support" (multiple independent observational tests supporting it, and NO credible refutation of existence or sufficiency)
   - "support" (observational test support, lacking independent replication, and NO credible refutation)
   - "support_and_refutation" (credible support AND at least one credible refutation of existence or sufficiency coexist)
   - "refutation" (credible refutation, no credible support)
   - "strong_refutation" (multiple independent or decisive refutations, no credible support)
   - "insufficient" (insufficient observational/credible testing at the base band)
5. "main_refutation": In <= 20 words, name the main published refutation or insufficiency limitation at the base band (or "none").

JSON schema per line:
{{"arrow": "<id>", "existence_supported": "...", "existence_refuted": "...", "sufficiency_refuted": "...", "calibrated_state": "...", "main_refutation": "..."}}

Arrows to rate (45 total, base band only):
{', '.join(order)}

Process vocabulary definitions:
{vocab}
"""

with open(f'{OUT_DIR}/prompt.md', 'w') as f:
    f.write(prompt)
print(f'Wrote {OUT_DIR}/prompt.md ({len(prompt)} chars, {len(order)} arrows)')
