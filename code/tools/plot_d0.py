"""F07: D0（論文なしの事前評価）と主集約の混同行列（d0_confusion.{png,pdf}）。

モデル名は manuscript/blueprint/TERMINOLOGY.md に従い統一表記する:
  GPT-6.2-sol / Claude Sonnet 5.5 / Claude Opus 5.5
既存の work/2026-11-30_d0/out/ および work/2026-11-30_aggregate/out/ は読み取り専用とし、
出力先 dir（例: manuscript/figures）へ直接書き出す。

使い方: リポジトリの根で
  ~/.local/venvs/plot/bin/python -I tools/plot_d0.py <出力 dir>
"""
import collections
import csv
import glob
import json
import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

D = 'work/2026-11-30_d0'
ST = ['strong_support', 'support', 'support_and_refutation', 'refutation', 'strong_refutation', 'insufficient']
JA = {
    '強い支持': 'strong_support',
    '支持あり': 'support',
    '支持・反証の併存': 'support_and_refutation',
    '反証あり': 'refutation',
    '強い反証': 'strong_refutation',
    '検証不足': 'insufficient',
}
BAND = {'根元': 'base', '上空': 'upper'}
agg = {
    (r['arrow'], BAND[r['band']]): JA[r['stage']]
    for r in csv.DictReader(open('work/2026-11-30_aggregate/out/cells_main.tsv'), delimiter='\t')
}

MODELS = [
    ('codex', 'GPT-6.2-sol'),
    ('sonnet', 'Claude Sonnet 5.5'),
    ('opus', 'Claude Opus 5.5'),
]

mode = {}
for m, _ in MODELS:
    reps = []
    for f in sorted(glob.glob(f'{D}/out/{m}/r*.jsonl')):
        d = {}
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                d[(r['arrow'], r['band'])] = r['state']
        reps.append(d)
    mode[m] = {}
    for k in agg:
        v = [d.get(k) for d in reps if d.get(k) in ST]
        if not v:
            continue
        c = collections.Counter(v)
        top = max(c.values())
        mode[m][k] = next(x for x in v if c[x] == top)

SH = {
    'strong_support': 'strong\nsupport',
    'support': 'support',
    'support_and_refutation': 'support &\nrefutation',
    'refutation': 'refutation',
    'strong_refutation': 'strong\nrefutation',
    'insufficient': 'insufficient',
}

fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.65), sharey=True)
ramp = ['#fcfcfb', '#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b']
for ax, (m, label) in zip(axes, MODELS):
    ks = [k for k in agg if k in mode[m]]
    c = collections.Counter((mode[m][k], agg[k]) for k in ks)
    mx = max(c.values())
    for i, a in enumerate(ST):
        for j, b in enumerate(ST):
            v = c[(a, b)]
            fc = ramp[0] if v == 0 else ramp[min(7, 1 + int(v / mx * 6.999))]
            ax.add_patch(plt.Rectangle(
                (j + 0.04, 5 - i + 0.04), 0.92, 0.92,
                facecolor=fc, lw=1.2 if i == j else 0, edgecolor='#0b0b0b' if i == j else fc
            ))
            if v:
                ax.text(j + 0.5, 5 - i + 0.5, str(v), ha='center', va='center',
                        fontsize=7, color='white' if fc in ramp[5:] else '#0b0b0b')
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 6)
    ax.set_title(label, fontsize=8.8, fontweight='bold', pad=6)
    ax.set_xticks([j + 0.5 for j in range(6)])
    ax.set_xticklabels([SH[s] for s in ST], fontsize=6.2, rotation=90)
    ax.set_yticks([5 - i + 0.5 for i in range(6)])
    ax.set_yticklabels([SH[s] for s in ST], fontsize=6.2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)

axes[0].set_ylabel('prior rating without supplied papers', fontsize=8)
fig.supxlabel('evidence state from the judged cards (preregistered rules)', fontsize=8)
fig.tight_layout()
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/d0_confusion.{e}', dpi=200)
plt.close(fig)
print('wrote d0_confusion.{png,pdf}')
