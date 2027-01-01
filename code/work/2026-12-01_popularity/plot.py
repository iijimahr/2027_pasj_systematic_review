"""抄録の段階の人気（arrow の論文の数、対数）と evidence state の図（事後の探索）。out/popularity.tsv から。
使い方: リポジトリの根で ~/.local/venvs/plot/bin/python -I work/2026-12-01_popularity/plot.py"""
import csv, math, random
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D = 'work/2026-12-01_popularity'
COL = {'強い支持': '#1c5cab', '支持あり': '#5598e7', '支持・反証の併存': '#d9a400', '反証あり': '#e8766a', '強い反証': '#a61f1a', '検証不足': '#a3a29d'}
EN = {'強い支持': 'strong support', '支持あり': 'support', '支持・反証の併存': 'support and refutation', '反証あり': 'refutation', '強い反証': 'strong refutation', '検証不足': 'insufficient'}
ST = ['強い支持', '支持あり', '支持・反証の併存', '反証あり', '検証不足']
R = list(csv.DictReader(open(f'{D}/out/popularity.tsv'), delimiter='\t'))
plt.rcParams.update({'font.size': 8, 'axes.edgecolor': '#52514e', 'xtick.color': '#52514e', 'ytick.color': '#0b0b0b'})
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharex=True, sharey=True)
for ax, band, title in zip(axes, ['根元', '上空'], ['footpoint band', 'upper band']):
    for r in R:
        if r['band'] != band: continue
        y = len(ST) - 1 - ST.index(r['stage'])
        x = max(1, int(r['abstract_papers']))
        jit = random.Random(r['arrow']).uniform(-0.22, 0.22)
        ax.scatter(x, y + jit, s=30, color=COL[r['stage']], edgecolor='white', linewidth=1.2, zorder=3)
        if x >= 500 or (band == '上空' and r['stage'] in ('強い支持', '支持あり') and x >= 50):
            ax.annotate(r['arrow'], (x, y + jit), xytext=(4, 0), textcoords='offset points', fontsize=5.5, color='#52514e', va='center')
    ax.set_xscale('log'); ax.set_xlim(0.8, 2000)
    ax.set_yticks(range(len(ST))); ax.set_yticklabels([EN[s] for s in reversed(ST)])
    ax.set_title(title, fontsize=8.5)
    ax.set_xlabel('papers at the abstract stage (log)')
    ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='x', color='#e6e5e0', lw=0.6); ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)
fig.suptitle('Popularity at the abstract stage vs evidence state from full texts (one point per arrow)', fontsize=9)
fig.tight_layout()
for e in ('png', 'pdf'): fig.savefig(f'{D}/out/popularity.{e}', dpi=200)
