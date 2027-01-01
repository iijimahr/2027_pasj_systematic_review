"""arrow ごとの集約の図（F05: stage_map、F06: year_cumulative、F08: sensitivity）。

- stage_map (F05):
  45 arrow を tools/arrow_roles.py の 5 つの物理役割グループ順（F09 と同順、各グループ内は系統数降順）に並べ、
  左: Evidence state 色＋S:R＋安定度点、中: S:R 水平比率バー（黄色の壁の内訳可視化）、右: 検証量（独立系統数）の 3 列構成。
  凡例は insufficient に統一、図題は実装実態に合わせて mean conf. ≥ 1.5 と明記（issue/0053, 0054）。
- sensitivity (F08):
  事前登録 11 別案（モデル名は GPT-6.2-sol / Claude Sonnet 5.5 に統一）の下部に、
  水平破線で分離して post-hoc 反証対称化 3 案（issue/0055 ②）を併記。
- year_cumulative (F06):
  累積年代推移（凡例 insufficient 統一、任意で permutation 検定結果の 1 行注記）。

使い方:
  ~/.local/venvs/plot/bin/python -I tools/plot_aggregate.py <集約の out dir> <図の出力 dir> [explore out dir] [review_defense out dir]
"""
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
from matplotlib.patches import Patch

IN, OUT = sys.argv[1:3]
EXPLORE = sys.argv[3] if len(sys.argv) > 3 else None
DEFENSE = sys.argv[4] if len(sys.argv) > 4 else 'work/2026-12-26_review_defense/out'
os.makedirs(OUT, exist_ok=True)

rd = lambda v: list(csv.DictReader(open(f'{IN}/cells_{v}.tsv'), delimiter='\t'))
main = rd('main')
stab = {
    (r['arrow'], r['band']): float(r['stable_fraction'])
    for r in csv.DictReader(open(f'{IN}/stability.tsv'), delimiter='\t')
}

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
BANDS = ['根元', '上空']
BEN = {'根元': 'base\n(phot.–base)', '上空': 'upper\n(corona–wind)'}
BEN_1L = {'根元': 'base (photosphere–coronal base)', '上空': 'upper (corona–wind)'}
cell = {(r['arrow'], r['band']): r for r in main}

# --- F05: 5 物理役割グループ順（各グループ内は総系統数降順） ---
grouped_rows = []  # ('header', role_name) or ('arrow', arrow_id)
for role_name, ids_str in ROLE:
    ids = [a for a in ids_str.split() if (a, '根元') in cell]
    ids.sort(key=lambda a: (-sum(int(cell[(a, b)]['lines']) for b in BANDS), a))
    grouped_rows.append(('header', role_name))
    for a in ids:
        grouped_rows.append(('arrow', a))

# Y 座標計算（上から下へ、ヘッダー行は高さ 0.72、arrow 行は高さ 1.0）
y_pos = []
cur_y = 0.0
for kind, _ in grouped_rows:
    h = 0.78 if kind == 'header' else 1.0
    cur_y -= h
    y_pos.append((cur_y, h))
total_h = -cur_y
# 0..total_h に反転シフト
y_pos = [(y + total_h, h) for y, h in y_pos]

plt.rcParams.update({
    'font.size': 7.5,
    'axes.edgecolor': '#52514e',
    'axes.labelcolor': '#0b0b0b',
    'xtick.color': '#52514e',
    'ytick.color': '#0b0b0b',
})

dark = {'強い支持', '強い反証'}
mx_lines = max(int(r['lines']) for r in main)
BLUE_RAMP = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b']


def blue_shade(v):
    if v == 0:
        return '#fcfcfb'
    return BLUE_RAMP[min(len(BLUE_RAMP) - 1, int(math.log(v) / math.log(mx_lines + 1) * len(BLUE_RAMP)))]


fig, axes = plt.subplots(
    1, 3, figsize=(7.6, 10.2),
    gridspec_kw={'width_ratios': [1.05, 0.72, 0.85], 'wspace': 0.07}
)

# Panel 1: Evidence state + S:R
ax0, ax1, ax2 = axes
yticks, ylabels = [], []
for (kind, name), (yb, h) in zip(grouped_rows, y_pos):
    if kind == 'header':
        # 5 役割グループ見出し（左端に太字、全パネルに薄い帯と上線）
        for ax in axes:
            ax.add_patch(plt.Rectangle((0, yb + 0.08), 2, h - 0.14, facecolor='#f0efe9', edgecolor='none', zorder=0))
        ax0.text(-0.08, yb + h * 0.48, name.upper(), ha='right', va='center',
                 fontsize=6.5, fontweight='bold', color='#2f4b6e', clip_on=False)
        continue

    yticks.append(yb + 0.5)
    ylabels.append(ARROW_LABEL.get(name, name.replace('_', ' ')))

    for j, b in enumerate(BANDS):
        r = cell[(name, b)]
        # Panel 1: Evidence state
        fc = COL[r['stage']]
        hatch = '////' if r['sub'] == '主張なし' else None
        ax0.add_patch(plt.Rectangle((j + 0.04, yb + 0.07), 0.92, 0.86, facecolor=fc, edgecolor='white', lw=0, hatch=hatch))
        if int(r['claims']):
            dot = ' •' if stab[(name, b)] < 0.75 else ''
            t = f"{r['S']}:{r['R']}{dot}"
            tc = 'white' if r['stage'] in dark else '#0b0b0b'
            ax0.text(j + 0.5, yb + 0.5, t, ha='center', va='center', fontsize=6.0, color=tc)

        # Panel 2: S:R 水平比率バー（黄色の壁の中身を直感化）
        S_val, R_val = int(r['S']), int(r['R'])
        tot = S_val + R_val
        bar_y, bar_h = yb + 0.16, 0.68
        if tot == 0:
            ax1.add_patch(plt.Rectangle((j + 0.06, bar_y), 0.88, bar_h, facecolor='#efeee9', edgecolor='none'))
        else:
            s_w = 0.88 * (S_val / tot)
            r_w = 0.88 * (R_val / tot)
            if s_w > 0:
                ax1.add_patch(plt.Rectangle((j + 0.06, bar_y), s_w, bar_h, facecolor='#2a78d6', edgecolor='none'))
            if r_w > 0:
                ax1.add_patch(plt.Rectangle((j + 0.06 + s_w, bar_y), r_w, bar_h, facecolor='#d94f1e', edgecolor='none'))
            # 中央の 50% 参照目盛り（薄い白線）
            ax1.plot([j + 0.50, j + 0.50], [bar_y, bar_y + bar_h], color='white', lw=0.45, alpha=0.55)

        # Panel 3: Amount of testing (lines)
        lv = int(r['lines'])
        ax2.add_patch(plt.Rectangle((j + 0.04, yb + 0.07), 0.92, 0.86, facecolor=blue_shade(lv), edgecolor='white', lw=0))
        if lv:
            ax2.text(j + 0.5, yb + 0.5, str(lv), ha='center', va='center', fontsize=6.0,
                     color='white' if lv >= 8 else '#0b0b0b')

titles = [
    'Evidence state (S:R = groups\nwith mean conf. ≥ 1.5)',
    'S : R share\n(support vs refute)',
    'Independent research groups\n(with claims, log shading)',
]
for ax, title in zip(axes, titles):
    ax.set_xlim(0, 2)
    ax.set_ylim(0, total_h)
    ax.set_xticks([0.5, 1.5])
    ax.set_xticklabels([BEN[b] for b in BANDS], fontsize=6.4)
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title, fontsize=7.8, fontweight='bold', pad=14)

ax0.set_yticks(yticks)
ax0.set_yticklabels(ylabels, fontsize=6.8)
ax1.set_yticks([])
ax2.set_yticks([])

# 列優先で 2 行 × 5 列に整列（1 列目: strong support / support, 2 列目: S&R / refutation, 3 列目: strong ref / insufficient, 4 列目: no claim / blank, 5 列目: S share / R share）
leg_handles = [
    Patch(facecolor=COL['強い支持'], label=EN['強い支持']),
    Patch(facecolor=COL['支持あり'], label=EN['支持あり']),
    Patch(facecolor=COL['支持・反証の併存'], label=EN['支持・反証の併存']),
    Patch(facecolor=COL['反証あり'], label=EN['反証あり']),
    Patch(facecolor=COL['強い反証'], label=EN['強い反証']),
    Patch(facecolor=COL['検証不足'], label=EN['検証不足']),
    Patch(facecolor='#d6d5d0', hatch='////', label='no claim'),
    Patch(facecolor='none', edgecolor='none', label=''),
    Patch(facecolor='#2a78d6', label='S share (center)'),
    Patch(facecolor='#d94f1e', label='R share (center)'),
]
fig.legend(handles=leg_handles, loc='lower center', ncol=5, frameon=False, fontsize=6.5,
           bbox_to_anchor=(0.56, 0.004), handlelength=1.2, columnspacing=0.95)
fig.text(0.56, 0.056, '• state changes in > 25% of 11 preregistered variants; rows grouped by physical role (same order as pathway map)',
         ha='center', fontsize=6.0, color='#52514e')
fig.subplots_adjust(left=0.25, right=0.985, top=0.925, bottom=0.075, wspace=0.06)
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/stage_map.{e}', dpi=200)
plt.close(fig)

# --- F08: sensitivity（事前登録 11 別案 ＋ 破線下部に post-hoc 反証対称化 3 案） ---
SENS = [
    ('model_codex', 'GPT-6.2-sol only'),
    ('model_sonnet', 'Claude Sonnet 5.5 only'),
    ('conf_min', 'min of two models'),
    ('with_inferred', 'include inferred claims'),
    ('own_either_no', 'drop if either says not own finding'),
    ('indep_first_author', 'groups by first author'),
    ('thr_1.0', 'threshold 1.0'),
    ('thr_2.0', 'threshold 2.0'),
    ('strong_1', 'strong support: 1 group'),
    ('strong_3', 'strong support: 3 groups'),
    ('decisive_2.0', 'decisive refutation 2.0'),
]

posthoc_items = []
ref_sym_path = f'{DEFENSE}/refutation_symmetry.tsv' if DEFENSE else None
if ref_sym_path and os.path.exists(ref_sym_path):
    sym = {(r['rule'], r['band']): int(r['diff_from_main']) for r in csv.DictReader(open(ref_sym_path), delimiter='\t')}
    posthoc_items = [
        ('ref_tested_1', 'refutation obs.-compared only (Rt ≥ 1)', sym[('ref_tested_1', '根元')], sym[('ref_tested_1', '上空')]),
        ('ref_any_2', 'refutation ≥ 2 groups (R ≥ 2 or dec.)', sym[('ref_any_2', '根元')], sym[('ref_any_2', '上空')]),
        ('ref_tested_2_or_dec', 'symmetric refutation (Rt ≥ 2 or dec.)', sym[('ref_tested_2_or_dec', '根元')], sym[('ref_tested_2_or_dec', '上空')]),
    ]

# 座標割り当て（上: 事前登録 11 案、間に 0.7 ギャップ＋破線、下: post-hoc 3 案）
n_pre = len(SENS)
n_post = len(posthoc_items)
gap = 0.85 if n_post else 0.0
total_rows = n_pre + n_post
fig_h = 3.4 + (1.15 if n_post else 0.0)
fig, ax = plt.subplots(figsize=(6.8, fig_h))

y_pre = [n_post + gap + (n_pre - 1 - i) for i in range(n_pre)]
y_post = [n_post - 1 - i for i in range(n_post)]

for k, (b, c) in enumerate(zip(BANDS, ['#2a78d6', '#eb6834'])):
    vals_pre = [sum(1 for r, m in zip(rd(v), main) if r['band'] == b and r['stage'] != m['stage']) for v, _ in SENS]
    off = 0.19 if k == 0 else -0.19
    ax.barh([yy + off for yy in y_pre], vals_pre, height=0.35, color=c, label=BEN_1L[b])
    for yy, v in zip(y_pre, vals_pre):
        ax.text(v + 0.25, yy + off, str(v), va='center', fontsize=6.5, color='#40403d')

if posthoc_items:
    sep_y = n_post - 0.5 + gap * 0.55
    ax.axhline(sep_y, color='#52514e', ls='--', lw=0.9)
    ax.text(20.6, sep_y + 0.14, 'Preregistered variants (11)', ha='right', va='bottom',
            fontsize=6.5, fontweight='bold', color='#52514e')
    ax.text(20.6, sep_y - 0.16, 'Post-hoc refutation-rule variants (3)', ha='right', va='top',
            fontsize=6.5, fontweight='bold', color='#7a3e20')
    for k, (idx, c) in enumerate([(2, '#2a78d6'), (3, '#eb6834')]):
        off = 0.19 if k == 0 else -0.19
        vals_post = [it[idx] for it in posthoc_items]
        ax.barh([yy + off for yy in y_post], vals_post, height=0.35, color=c, alpha=0.72, hatch='///', edgecolor='white', lw=0.4)
        for yy, v in zip(y_post, vals_post):
            ax.text(v + 0.25, yy + off, str(v), va='center', fontsize=6.5, color='#40403d')

all_y = y_pre + y_post
all_lbl = [l for _, l in SENS] + [it[1] for it in posthoc_items]
ax.set_yticks(all_y)
ax.set_yticklabels(all_lbl, fontsize=7.2)
ax.set_xlim(0, 21.2)
ax.set_xlabel('cells whose evidence state differs from the main analysis (45 per band)', fontsize=7.6)
ax.spines[['top', 'right']].set_visible(False)
ax.grid(axis='x', color='#e6e5e0', lw=0.6)
ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=7.0, loc='upper right')
fig.tight_layout()
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/sensitivity.{e}', dpi=200)
plt.close(fig)
print('ok stage_map & sensitivity')

# --- F06: year_cumulative（凡例 insufficient 統一 ＋ permutation 検定注記） ---
if EXPLORE and os.path.exists(f'{EXPLORE}/year_cumulative.tsv'):
    yc = list(csv.DictReader(open(f'{EXPLORE}/year_cumulative.tsv'), delimiter='\t'))
    ys = sorted({int(r['until']) for r in yc})
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 3.15), sharey=True)
    for ax, b in zip(axes, BANDS):
        bottom = [0] * len(ys)
        for s in COL:
            v = [sum(1 for r in yc if int(r['until']) == y and r['band'] == b and r['stage'] == s) for y in ys]
            ax.bar(range(len(ys)), v, bottom=bottom, color=COL[s], width=0.7, edgecolor='white', linewidth=0.9, label=EN[s])
            bottom = [p + q for p, q in zip(bottom, v)]
        ax.set_xticks(range(len(ys)))
        ax.set_xticklabels([f'≤{y}' for y in ys], fontsize=7)
        ax.set_title(BEN_1L[b], fontsize=8.8, fontweight='bold')
        ax.spines[['top', 'right']].set_visible(False)
    axes[0].set_ylabel('physical processes (of 45)', fontsize=7.6)
    fig.supxlabel('papers published up to the year', fontsize=7.6, y=0.065)
    axes[1].legend(frameon=False, fontsize=6.6, loc='upper left', bbox_to_anchor=(1.0, 1.0))

    perm_path = f'{DEFENSE}/year_permutation_stats.tsv' if DEFENSE else None
    if perm_path and os.path.exists(perm_path):
        pm = {r['metric']: r for r in csv.DictReader(open(perm_path), delimiter='\t')}
        note = (f"Year-permutation test (1,000 shuffles): base strong-support drop 2014→2026 "
                f"obs={pm['base_SS_drop_2014_2026']['observed']} vs null {pm['base_SS_drop_2014_2026']['null_mean']} "
                f"(p={float(pm['base_SS_drop_2014_2026']['p_ge']):.2f}); upper support+strong range 2004–2026 "
                f"obs={pm['upper_Sall_range_04_26']['observed']} vs null {pm['upper_Sall_range_04_26']['null_mean']} "
                f"(p={float(pm['upper_Sall_range_04_26']['p_le']):.2f}).")
        fig.text(0.5, 0.008, note, ha='center', va='bottom', fontsize=5.8, color='#52514e')
        fig.subplots_adjust(left=0.07, right=0.80, top=0.89, bottom=0.22, wspace=0.08)
    else:
        fig.tight_layout()
    for e in ('png', 'pdf'):
        fig.savefig(f'{OUT}/year_cumulative.{e}', dpi=200)
    plt.close(fig)
    print('ok year_cumulative')
