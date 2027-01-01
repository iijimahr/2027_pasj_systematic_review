"""年代ごとの論文の目的の内訳（事後の探索、トークン 0）。
- 抄録の段階（選別で残した論文、重複を除く）の目的の分類（work/2026-11-27_card_discrim/out/abs_opus、Opus が抄録から 6 つから 1 つ選んだ）。
- 目的: propose（自説の提案）・test（1 つの説の検証）・discriminate（複数の説の分別）・measure（測定・診断）・review（総説）・other。
- あわせて weighs_alternatives（主な目的でなくても競い合う説を比べている）の割合。
出力: out/aim_years.png・.pdf（追跡しない）、out/aim_years.tsv。
使い方: リポジトリの根で ~/.local/venvs/plot/bin/python -I work/2026-12-01_aim_years/plot.py"""
import collections, glob, json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D = 'work/2026-12-01_aim_years'; os.makedirs(f'{D}/out', exist_ok=True)
ids = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}
R = {}
for p in sorted(glob.glob('work/2026-11-27_card_discrim/out/abs_opus/*.jsonl')):
    for l in open(p):
        r = json.loads(l); R[r['id']] = r
seen, rows = set(), []
for i in sorted(R):                       # bibcode で 1 本に（id の若い方）
    b = ids[i]
    if b in seen: continue
    seen.add(b); rows.append((int(b[:4]), R[i]['aim'], R[i]['weighs_alternatives']))
AIMS = ['propose', 'test', 'discriminate', 'measure', 'review', 'other']
COL = {'propose': '#1c5cab', 'test': '#5598e7', 'discriminate': '#eb6834', 'measure': '#a3c97a', 'review': '#8a6fc9', 'other': '#d6d5d0'}
bins = [(1940, 1979), (1980, 1989), (1990, 1999), (2000, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2026)]
lab = ['–1979', '1980s', '1990s', '2000–04', '2005–09', '2010–14', '2015–19', '2020–26']
cnt = [collections.Counter(a for y, a, w in rows if lo <= y <= hi) for lo, hi in bins]
wgh = [sum(1 for y, a, w in rows if lo <= y <= hi and w) for lo, hi in bins]
N = [sum(c.values()) for c in cnt]
with open(f'{D}/out/aim_years.tsv', 'w') as f:
    f.write('period\tn\t' + '\t'.join(AIMS) + '\tweighs_alternatives\n')
    for L, c, n, w in zip(lab, cnt, N, wgh): f.write(f'{L}\t{n}\t' + '\t'.join(str(c[a]) for a in AIMS) + f'\t{w}\n')
plt.rcParams.update({'font.size': 8, 'axes.edgecolor': '#52514e', 'xtick.color': '#52514e', 'ytick.color': '#52514e'})
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.5), gridspec_kw={'width_ratios': [3, 2]})
x = range(len(lab)); bottom = [0] * len(lab)
for a in AIMS:
    v = [c[a] / n * 100 if n else 0 for c, n in zip(cnt, N)]
    ax.bar(x, v, bottom=bottom, color=COL[a], width=0.75, edgecolor='white', linewidth=1, label=a)
    bottom = [b + y for b, y in zip(bottom, v)]
for i, n in enumerate(N): ax.text(i, 101.5, f'{n}', ha='center', fontsize=6.5, color='#52514e')
ax.set_xticks(list(x)); ax.set_xticklabels(lab, rotation=40, ha='right'); ax.set_ylabel('share of papers (%)'); ax.set_ylim(0, 108)
ax.spines[['top', 'right']].set_visible(False); ax.set_title('Aim of the paper (abstract stage; numbers = papers)', fontsize=8.5)
ax.legend(frameon=False, fontsize=6.5, loc='upper left', bbox_to_anchor=(1.0, 1.0))
for a, ls in [('discriminate', '-'), ('test', '-'), ('review', '-')]:
    ax2.plot(list(x), [c[a] / n * 100 for c, n in zip(cnt, N)], ls, color=COL[a], lw=2, marker='o', ms=3.5, label=a)
ax2.plot(list(x), [w / n * 100 for w, n in zip(wgh, N)], '--', color='#52514e', lw=1.5, marker='o', ms=3, label='weighs alternatives')
ax2.set_xticks(list(x)); ax2.set_xticklabels(lab, rotation=40, ha='right'); ax2.set_ylabel('%')
ax2.spines[['top', 'right']].set_visible(False); ax2.grid(axis='y', color='#e6e5e0', lw=0.6); ax2.set_axisbelow(True)
ax2.legend(frameon=False, fontsize=6.5, ncol=2, loc='upper center', bbox_to_anchor=(0.5, -0.32)); ax2.set_title('Selected aims', fontsize=8.5)
fig.tight_layout()
for e in ('png', 'pdf'): fig.savefig(f'{D}/out/aim_years.{e}', dpi=200)
print(open(f'{D}/out/aim_years.tsv').read())
