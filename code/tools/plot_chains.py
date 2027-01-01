"""F09: Key figure — 連なりの地図（独立系統数版、事後の探索）。

- 点 = arrow。左半分は根元の帯（1-2）、右半分は上空の帯（3a-4）の事前登録された evidence state。
- 線 = カードの一つの主張の中で続けて書かれた arrow の隣り合う対。
  非多数決の原則に合わせ、線幅・表示閾値には「独立系統数（著者共有連結成分の数）」を用いる（issue/0054, 0055 ③）。
- 凡例は「Nodes（事前登録・非多数決の evidence state）」と「Edges（事後探索・独立系統数）」を視覚分離する。

使い方: リポジトリの根で
  ~/.local/venvs/plot/bin/python -I tools/plot_chains.py <chains_lines.tsv> <cells_main.tsv> <図の出力 dir> [min_lines=3] [col=lines_all]
"""
import collections
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from arrow_roles import ROLE, ARROW_LABEL

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch, Wedge

CH, CELLS, OUT = sys.argv[1:4]
MIN = int(sys.argv[4]) if len(sys.argv) > 4 else 3
COL_KEY = sys.argv[5] if len(sys.argv) > 5 else 'lines_norev'
TAG = sys.argv[6] if len(sys.argv) > 6 else 'chains'

EN = {
    '強い支持': 'strong support',
    '支持あり': 'support',
    '支持・反証の併存': 'support and refutation',
    '反証あり': 'refutation',
    '強い反証': 'strong refutation',
    '検証不足': 'insufficient',
}
COL = {
    '強い支持': '#1c5cab',
    '支持あり': '#5598e7',
    '支持・反証の併存': '#d9a400',
    '反証あり': '#e8766a',
    '強い反証': '#a61f1a',
    '検証不足': '#d6d5d0',
}

pair = {}
for r in csv.DictReader(open(CH), delimiter='\t'):
    a, b = r['from_arrow'], r['to_arrow']
    v = int(r[COL_KEY])
    if a != b and v > 0:
        pair[(a, b)] = v

E = {e: n for e, n in pair.items() if n >= MIN}
V = sorted({x for e in E for x in e})
allv = {x for e in pair for x in e}
st = {(r['arrow'], r['band']): r['stage'] for r in csv.DictReader(open(CELLS), delimiter='\t')}

col_of = {v: j for j, (_, ids) in enumerate(ROLE) for v in ids.split()}
assert all(v in col_of for v in V), [v for v in V if v not in col_of]
L = len(ROLE)
cols = [sorted(v for v in V if col_of[v] == j) for j in range(L)]
pos = {v: i for c in cols for i, v in enumerate(c)}
nb = collections.defaultdict(list)
for a, b in E:
    nb[a].append(b)
    nb[b].append(a)
for _ in range(30):
    for c in cols:
        c.sort(key=lambda v: (sum(pos[u] for u in nb[v]) / len(nb[v]), v))
        for i, v in enumerate(c):
            pos[v] = i

H = max(len(c) for c in cols)
xy = {}
for j, c in enumerate(cols):
    off = (H - len(c)) / 2
    for i, v in enumerate(c):
        xy[v] = (j * 3.15, -(i + off) * 1.02)

dag = [e for e in E if col_of[e[1]] > col_of[e[0]]]

plt.rcParams.update({'font.size': 7})
_xs = [p[0] for p in xy.values()]
_ys = [p[1] for p in xy.values()]
_w = max(_xs) - min(_xs) + 2.4
_h = max(_ys) - min(_ys) + 2.1
fig, ax = plt.subplots(figsize=(7.6, 7.6 * _h / _w + 0.92))

R = 0.21
mx = max(E.values())


def edge_lw(n):
    return 0.55 + 2.85 * math.sqrt(n / mx)


# 上位の太い前向き対＋混成橋のみ数値を表示してラベル重なりを防ぐ
label_min = 9
mag_rel = {v for v in V if col_of[v] == 1}
wave_tr = {v for v in V if col_of[v] == 2}

for (a, b), n in sorted(E.items(), key=lambda t: t[1]):
    (x1, y1), (x2, y2) = xy[a], xy[b]
    back = x2 < x1
    same = x2 == x1
    rad = 0.48 if same else (0.30 if back else 0.08)
    is_bridge = (a in mag_rel and b in wave_tr)
    col = '#b9b8b3' if (back or same) else ('#3b5478' if is_bridge else '#85847f')
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2),
        connectionstyle=f'arc3,rad={rad}', arrowstyle='-|>', mutation_scale=7,
        lw=edge_lw(n), color=col, alpha=0.90 if not (back or same) else 0.70,
        shrinkA=8.5, shrinkB=9.5, zorder=1
    ))
    if (n >= label_min or is_bridge) and not (back or same):
        # 2 列以上またぐ線は他ノード・文字を避ける位置に配置
        if (a, b) == ('wave_excitation', 'upward_propagation'):
            t, dy = 0.24, 0.14
        elif (a, b) == ('interchange_reconnection', 'upward_propagation'):
            t, dy = 0.52, 0.16
        elif (a, b) == ('magnetic_reconnection', 'upward_propagation'):
            t, dy = 0.54, -0.18
        elif x2 - x1 > 3.6:
            t, dy = 0.32, 0.11
        else:
            t, dy = 0.50, 0.11
        ax.text(
            x1 + t * (x2 - x1), y1 + t * (y2 - y1) + dy, str(n),
            fontsize=5.8, fontweight='bold' if is_bridge else 'normal',
            color='#243b5e' if is_bridge else '#4a4946', ha='center', va='center', zorder=4,
            bbox=dict(boxstyle='round,pad=0.10', fc='white', ec='none', alpha=0.88)
        )

for v, (x, y) in xy.items():
    for k, band in enumerate(['根元', '上空']):
        s = st.get((v, band), '検証不足')
        ax.add_patch(Wedge(
            (x, y), R, 90 if k == 0 else -90, 270 if k == 0 else 90,
            facecolor=COL[s], edgecolor='white', lw=0.8, zorder=2
        ))
    ax.text(
        x, y - R - 0.08, ARROW_LABEL.get(v, v.replace('_', ' ')), ha='center', va='top', fontsize=6.1, color='#0b0b0b', zorder=3,
        bbox=dict(boxstyle='round,pad=0.07', fc='white', ec='none', alpha=0.84)
    )

for j, (name, _) in enumerate(ROLE):
    ax.text(j * 3.15, 0.78, name, ha='center', va='bottom', fontsize=7.2, fontweight='bold', color='#40403d')

xs = [p[0] for p in xy.values()]
ys = [p[1] for p in xy.values()]
ax.set_xlim(min(xs) - 1.15, max(xs) + 1.15)
ax.set_ylim(min(ys) - 0.65, max(ys) + 1.15)
ax.set_aspect('equal')
ax.axis('off')

# 凡例を 2 ブロック（Circles: preregistered vs Directed links: post-hoc）へ明瞭分離
node_handles = [Patch(facecolor=COL[s], label=EN[s]) for s in COL]
leg1 = fig.legend(
    handles=node_handles, loc='lower center', ncol=6, frameon=False, fontsize=6.3,
    bbox_to_anchor=(0.5, 0.068), handlelength=1.1, columnspacing=0.85,
    title='Circles (physical processes) — evidence state (preregistered rules, non-majority; left = base [phot.–cor. base], right = upper [corona–wind])',
    title_fontsize=6.4,
)
leg1._legend_box.align = 'center'

sample_vals = [MIN, 10, mx]
edge_handles = [
    Line2D([0], [0], color='#85847f', lw=edge_lw(v), label=f'{v} groups') for v in sample_vals
] + [
    Line2D([0], [0], color='#3b5478', lw=edge_lw(10), label='reconnection→wave bridge'),
    Line2D([0], [0], color='#b9b8b3', lw=1.2, label='same-column / reverse'),
]
leg2 = fig.legend(
    handles=edge_handles, loc='lower center', ncol=5, frameon=False, fontsize=6.2,
    bbox_to_anchor=(0.5, 0.008), handlelength=1.6, columnspacing=0.95,
    title=f'Directed links — post-hoc co-occurrence in primary-paper claims (≥ {MIN} independent research groups, width ∝ √groups)',
    title_fontsize=6.4,
)
leg2._legend_box.align = 'center'

fig.subplots_adjust(left=0.01, right=0.99, top=0.97, bottom=0.155)
os.makedirs(OUT, exist_ok=True)
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/{TAG}.{e}', dpi=200)
plt.close(fig)
print(f'{TAG} (MIN={MIN}, {COL_KEY}): 対 {len(pair)}、描いた対 {len(E)}、arrow {len(V)}/{len(allv)}、右向き外 {len(E) - len(dag)}')
