"""抄録の段階の図（F03: node_map、F04: corpus_years 2 パネル統合＋後方互換の years / aim_years）。
- node_map (F03): 選別を通った論文（3016 本、重複を除く）で、form（行）× layer（列）ごとの論文の数を濃淡で。
  下段括弧内は主標本（393 本、許可の段 1・2 だけ。2026-12-29 から）に入った論文数。1 頁にキャプションごと収まるよう高さを縮小。
- corpus_years (F04): 旧 years（左パネル a: 年代ヒストグラム）と旧 aim_years（右パネル b: 年代ごとの研究目的推移）の
  2 パネル統合図。右下ラベル（discriminate / review）の重なり解消と件数 790 の視認性を改善。
使い方: リポジトリの根で ~/.local/venvs/plot/bin/python -I tools/plot_corpus.py <図の出力 dir>"""
import json, glob, csv, os, sys, math, tomllib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from arrow_roles import FORM_LABEL, LAYER_LABEL
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

D = 'work/2026-11-27_assign_v07/out'
R = {m: {} for m in 'AB'}
for m in 'AB':
    for p in glob.glob(f'{D}/{m}/b_*.jsonl'):
        for l in open(p):
            r = json.loads(l)
            R[m][r['id']] = r
ids = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}
nodes = lambda r: {x for c in r['chains'] for x in c if '@' in x}
N = {i: nodes(R['A'][i]) & nodes(R['B'][i]) for i in R['A'] if i in R['B']}
seen = set()
for i in sorted(N):
    if ids[i] in seen:
        del N[i]
    else:
        seen.add(ids[i])

cat = tomllib.load(open('doc/mechanism/categories.toml', 'rb'))
LAY = [l['id'] for l in cat['layer']]
FORM = [f['id'] for f in cat['form']]
cnt = collections.Counter(x for s in N.values() for x in s)
SMP = {r['bibcode'] for r in csv.DictReader(open('search/raw/node_sample_license.tsv'), delimiter='\t') if int(r['rank']) < 10}   # 主標本 393 本（doc/spec/fetch.md 7.1 節）
cs = collections.Counter(x for i, s in N.items() if ids[i] in SMP for x in s)
assert sum(ids[i] in SMP for i in N) == len(SMP)

plt.rcParams.update({'font.size': 7.5, 'xtick.color': '#52514e', 'ytick.color': '#0b0b0b'})

# --- F03: node_map（1 頁内にキャプションごと収まるよう縮小改修） ---
forms = [f for f in FORM if any(cnt[f'{f}@{l}'] for l in LAY)]
mx = max(cnt.values())
ramp = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b']
fig, ax = plt.subplots(figsize=(6.0, 0.255 * len(forms) + 1.05))
for i, f in enumerate(forms):
    for j, l in enumerate(LAY):
        v = cnt[f'{f}@{l}']
        y = len(forms) - i - 1
        fc = '#fcfcfb' if v == 0 else ramp[min(6, int(math.log(v) / math.log(mx + 1) * 7))]
        ax.add_patch(plt.Rectangle((j + 0.04, y + 0.06), 0.92, 0.88, facecolor=fc, lw=0))
        if v:
            ax.text(j + 0.5, y + 0.5, f'{v}\n({cs[f"{f}@{l}"]})', ha='center', va='center',
                    fontsize=5.2, linespacing=0.92, color='white' if fc in ramp[3:] else '#0b0b0b')
ax.set_xlim(0, len(LAY))
ax.set_ylim(0, len(forms))
ax.set_xticks([j + 0.5 for j in range(len(LAY))])
ax.set_xticklabels([LAYER_LABEL.get(l, l.replace('_', '\n')) for l in LAY], fontsize=7.2)
ax.xaxis.tick_top()
ax.set_yticks([len(forms) - i - 0.5 for i in range(len(forms))])
ax.set_yticklabels([FORM_LABEL.get(f, f.replace('_', ' ')) for f in forms], fontsize=7.2)
for s in ax.spines.values():
    s.set_visible(False)
ax.tick_params(length=0)
ax.set_title(
    f'Papers per energy state at the abstract stage (N = {len(N)}, log shading)\n'
    f'in parentheses: main sample (N = {len(SMP)}; CC/arXiv only, <10 if unavailable)',
    fontsize=7.2, pad=16
)
fig.tight_layout()
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/node_map.{e}', dpi=200)
plt.close(fig)

# --- データ準備: 年代分布 & 研究目的推移 ---
yr = lambda b: int(b[:4])
pop = [yr(ids[i]) for i in N]
card = [yr(b) for b in SMP]   # 主標本 393 本のカード（card_run と license_replace）
# 入れ替えた論文: 入手できない（unavailable.tsv）と、許可の段 3・4 で除いた・飛ばした（license_replace/excluded.tsv）
unb = {r['bibcode'] for r in csv.DictReader(open('work/2026-11-27_node_sample/unavailable.tsv'), delimiter='\t')}
unb |= {r['bibcode'] for r in csv.DictReader(open('work/2026-12-01_license_replace/excluded.tsv'), delimiter='\t')}
un = [yr(b) for b in unb]

AR = {}
for p in sorted(glob.glob('work/2026-11-27_card_discrim/out/abs_opus/*.jsonl')):
    for l in open(p):
        r = json.loads(l)
        AR[r['id']] = r
noabs = lambda r: r['aim'] == 'other' and ('title only' in r['note'].lower() or 'no abstract' in r['note'].lower())
seen, rows = set(), []
for i in sorted(AR):
    b = ids[i]
    if b in seen or i not in N:
        continue
    seen.add(b)
    if not noabs(AR[i]):
        rows.append((yr(b), AR[i]['aim'], AR[i]['weighs_alternatives']))

AIMS = ['propose', 'test', 'discriminate', 'measure', 'review', 'other']
NAME = {
    'propose': 'propose (new model)',
    'test': 'test (one model)',
    'discriminate': 'discriminate (several)',
    'measure': 'measure / diagnose',
    'review': 'review',
    'other': 'method, code, other',
}
COLA = {
    'propose': '#1c5cab',
    'test': '#5598e7',
    'discriminate': '#d94f1e',
    'measure': '#659947',
    'review': '#7d5ec2',
    'other': '#9a9993',
}
LABEL_COL = {
    'propose': '#144787',
    'test': '#2e6db8',
    'discriminate': '#c43e10',
    'measure': '#46732d',
    'review': '#6244a3',
    'other': '#666560',
}
aim_bins = [(1940, 1979), (1980, 1989), (1990, 1999), (2000, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2026)]
lab = ['–1979', '1980s', '1990s', '2000–04', '2005–09', '2010–14', '2015–19', '2020–26']
cnt_a = [collections.Counter(a for y, a, w in rows if lo <= y <= hi) for lo, hi in aim_bins]
wgh = [sum(1 for y, a, w in rows if lo <= y <= hi and w) for lo, hi in aim_bins]
NN = [sum(c.values()) for c in cnt_a]


def draw_years_panel(ax, show_panel_label=False):
    bins = list(range(1940, 2031, 5))
    ax.hist(pop, bins=bins, color='#9ec5f4', label=f'abstract stage (N = {len(pop)})', rwidth=0.92)
    ax.hist(card, bins=bins, color='#1c5cab', label=f'argument cards (N = {len(card)})', rwidth=0.6)
    ax.hist(un, bins=bins, histtype='step', color='#d94f1e', lw=1.4, label=f'unavailable or not CC/arXiv, replaced (N = {len(un)})')
    ax.axvline(1992, color='#52514e', ls=':', lw=0.9, zorder=2)
    ax.text(1990.8, 1.35, '1992', ha='right', va='bottom', fontsize=6.2, color='#52514e',
            bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.82))
    ax.set_yscale('log')
    ax.set_ylim(0.7, 900)
    ax.set_xlabel('publication year (5-year bins)', fontsize=7.5)
    ax.set_ylabel('papers', fontsize=7.5)
    ax.spines[['top', 'right']].set_visible(False)
    ax.grid(axis='y', color='#e6e5e0', lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=6.4, loc='upper left')
    ax.tick_params(labelsize=6.8)
    if show_panel_label:
        ax.set_title('(a) Publication-year distribution', loc='left', fontsize=8, fontweight='bold', pad=8)


def draw_aims_panel(ax, show_panel_label=False):
    x = list(range(len(lab)))
    ends = []
    # 重なりやすい discriminate を前面 (zorder=5) に配置し、マーカー形状で review と区別
    markers = {'propose': 'o', 'measure': 's', 'test': '^', 'review': 'D', 'discriminate': 'o', 'other': 'v'}
    zords = {'propose': 4, 'measure': 4, 'test': 3, 'review': 3, 'discriminate': 5, 'other': 2}
    for a in ['propose', 'measure', 'test', 'review', 'discriminate', 'other']:
        v = [c[a] / n * 100 for c, n in zip(cnt_a, NN)]
        lw = 2.0 if a in ('propose', 'measure', 'discriminate') else 1.4
        ms = 3.2 if a == 'discriminate' else 2.6
        ax.plot(x, v, color=COLA[a], lw=lw, marker=markers[a], ms=ms, zorder=zords[a])
        ends.append([v[-1], NAME[a], LABEL_COL[a], a])
    vw = [w / n * 100 for w, n in zip(wgh, NN)]
    ax.plot(x, vw, '--', color='#52514e', lw=1.3, marker='o', ms=2.3, zorder=3)
    ends.append([vw[-1], 'weighs alternatives', '#40403d', 'weighs'])

    # 右端ラベルの衝突解消: 値が近接する discriminate / review を明確に分離
    # 下から順: review (< discriminate) の順で十分な gap=4.9 を確保
    priority = {'review': 0, 'discriminate': 1, 'other': 2, 'test': 3, 'weighs': 4, 'propose': 5, 'measure': 6}
    ends.sort(key=lambda e: (round(e[0], 1), priority[e[3]]))
    gap = 4.9
    pos = []
    for e in ends:
        base_y = max(2.0, e[0])
        pos.append(max(base_y, pos[-1] + gap) if pos else base_y)
    # 上限 57 を超えないよう押し戻し、下端も 1.2 以上を維持
    if pos[-1] > 57:
        pos[-1] = 57
        for k in range(len(pos) - 2, -1, -1):
            pos[k] = min(pos[k], pos[k + 1] - gap)
    for e, y in zip(ends, pos):
        col = e[2]
        fw = 'bold' if e[3] == 'discriminate' else 'normal'
        ax.plot([x[-1] + 0.14, x[-1] + 0.45, x[-1] + 0.62], [e[0], y, y], color=col, lw=0.65, alpha=0.75)
        ax.text(x[-1] + 0.68, y, e[1], fontsize=6.2, color=col, fontweight=fw, va='center')

    ax.text(-0.45, 64.2, 'n =', ha='right', va='bottom', fontsize=5.6, color='#52514e')
    for i, n in enumerate(NN):
        fw = 'bold' if i == len(NN) - 1 else 'normal'
        ax.text(i, 64.2, f'{n}', ha='center', va='bottom', fontsize=5.8, fontweight=fw, color='#30302e')

    ax.set_ylim(0, 69)
    ax.set_xlim(-0.55, len(lab) + 3.7)
    ax.set_ylabel('share of papers (%)', fontsize=7.5)
    ax.set_yticks(range(0, 61, 10))
    ax.grid(axis='y', color='#e6e5e0', lw=0.6)
    ax.set_axisbelow(True)
    ax.set_xticks(x)
    ax.set_xticklabels(lab, rotation=38, ha='right', fontsize=6.6)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(axis='y', labelsize=6.8)
    if show_panel_label:
        ax.set_title('(b) Research aims across decades (N = 2,854)', loc='left', fontsize=8, fontweight='bold', pad=8)


# --- F04: 2 パネル統合図 corpus_years.{png,pdf} ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.5, 3.3), gridspec_kw={'width_ratios': [1.0, 1.28], 'wspace': 0.28})
draw_years_panel(ax1, show_panel_label=True)
draw_aims_panel(ax2, show_panel_label=True)
fig.subplots_adjust(left=0.08, right=0.98, top=0.90, bottom=0.18, wspace=0.28)
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/corpus_years.{e}', dpi=200)
plt.close(fig)

# 後方互換のため単体版 years / aim_years も同じ改善版で出力
fig, ax = plt.subplots(figsize=(6.4, 3.0))
draw_years_panel(ax, show_panel_label=False)
fig.tight_layout()
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/years.{e}', dpi=200)
plt.close(fig)

fig, ax = plt.subplots(figsize=(4.1, 3.1))
draw_aims_panel(ax, show_panel_label=False)
fig.tight_layout()
for e in ('png', 'pdf'):
    fig.savefig(f'{OUT}/aim_years.{e}', dpi=200)
plt.close(fig)

print('pop', len(pop), 'card', len(card), 'unavailable', len(un), 'card<1992', sum(y < 1992 for y in card), 'pop<1992', sum(y < 1992 for y in pop))
print('aim_years', sum(NN), '本（抄録の無い', sum(1 for i in AR if noabs(AR[i])), '本を除く）')
