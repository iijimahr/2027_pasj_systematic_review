"""D0（論文なしのモデルの事前の評価）と集約（論文を読んだ判定からの段階）の比較。
- モデルごとに 3 回の最頻の状態（同数なら 1 回目）と、3 回の一致の割合。
- 集約の main（work/2026-11-30_aggregate/out/cells_main.tsv）との一致率、Cohen の κ（重みなし）、食い違いの表、混同行列の図。
使い方: リポジトリの根で ~/.local/venvs/plot/bin/python -I work/2026-11-30_d0/compare.py"""
import json, glob, csv, collections, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D = 'work/2026-11-30_d0'
ST = ['strong_support', 'support', 'support_and_refutation', 'refutation', 'strong_refutation', 'insufficient']
JA = {'強い支持': 'strong_support', '支持あり': 'support', '支持・反証の併存': 'support_and_refutation', '反証あり': 'refutation', '強い反証': 'strong_refutation', '検証不足': 'insufficient'}
BAND = {'根元': 'base', '上空': 'upper'}
agg = {(r['arrow'], BAND[r['band']]): JA[r['stage']] for r in csv.DictReader(open('work/2026-11-30_aggregate/out/cells_main.tsv'), delimiter='\t')}
M = ['codex', 'sonnet', 'opus']
def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = collections.Counter(a), collections.Counter(b)
    pe = sum(pa[s] * pb[s] for s in ST) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')
mode = {}
for m in M:
    reps = []
    for f in sorted(glob.glob(f'{D}/out/{m}/r*.jsonl')):
        d = {}
        for l in open(f):
            if l.strip():
                r = json.loads(l); d[(r['arrow'], r['band'])] = r['state']
        reps.append(d)
    miss = [len(set(agg) - set(d)) for d in reps]; bad = sum(1 for d in reps for v in d.values() if v not in ST)
    mode[m] = {}; agree = []
    for k in agg:
        v = [d.get(k) for d in reps if d.get(k) in ST]
        if not v: continue
        c = collections.Counter(v); top = max(c.values()); mode[m][k] = next(x for x in v if c[x] == top); agree.append(top / len(v))
    ks = [k for k in agg if k in mode[m]]
    print(f'{m:7s} 回 {len(reps)} 欠け {miss} 値の誤り {bad}  3 回の一致の平均 {sum(agree) / len(agree):.2f}')
    print(f'        D0 の分布: ' + '  '.join(f'{s}={sum(1 for k in ks if mode[m][k] == s)}' for s in ST))
    print(f'        集約との一致 {sum(mode[m][k] == agg[k] for k in ks) / len(ks):.0%}  κ={kappa([mode[m][k] for k in ks], [agg[k] for k in ks]):.2f}')
    for b in ('base', 'upper'):
        kb = [k for k in ks if k[1] == b]
        print(f'          {b}: 一致 {sum(mode[m][k] == agg[k] for k in kb) / len(kb):.0%}  κ={kappa([mode[m][k] for k in kb], [agg[k] for k in kb]):.2f}')
print('集約の分布: ' + '  '.join(f'{s}={sum(1 for k in agg if agg[k] == s)}' for s in ST))
print()
print('モデル間の D0 の一致:')
for i, a in enumerate(M):
    for b in M[i + 1:]:
        ks = [k for k in agg if k in mode[a] and k in mode[b]]
        print(f'  {a}–{b}: {sum(mode[a][k] == mode[b][k] for k in ks) / len(ks):.0%}  κ={kappa([mode[a][k] for k in ks], [mode[b][k] for k in ks]):.2f}')
print()
print('根元の帯で、3 モデルの D0 がそろって集約と違うマス:')
for k in sorted(agg):
    if k[1] == 'base' and all(k in mode[m] and mode[m][k] != agg[k] for m in M):
        print(f'  {k[0]:28s} 集約={agg[k]:24s} D0=' + ', '.join(mode[m][k] for m in M))
SH = {'strong_support': 'strong\nsupport', 'support': 'support', 'support_and_refutation': 'support &\nrefutation', 'refutation': 'refutation', 'strong_refutation': 'strong\nrefutation', 'insufficient': 'insufficient'}
fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
ramp = ['#fcfcfb', '#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b']
for ax, m in zip(axes, M):
    ks = [k for k in agg if k in mode[m]]
    c = collections.Counter((mode[m][k], agg[k]) for k in ks); mx = max(c.values())
    for i, a in enumerate(ST):
        for j, b in enumerate(ST):
            v = c[(a, b)]; fc = ramp[0] if v == 0 else ramp[min(7, 1 + int(v / mx * 6.999))]
            ax.add_patch(plt.Rectangle((j + 0.04, 5 - i + 0.04), 0.92, 0.92, facecolor=fc, lw=1.2 if i == j else 0, edgecolor='#0b0b0b' if i == j else fc))
            if v: ax.text(j + 0.5, 5 - i + 0.5, str(v), ha='center', va='center', fontsize=7, color='white' if fc in ramp[5:] else '#0b0b0b')
    ax.set_xlim(0, 6); ax.set_ylim(0, 6); ax.set_title(m.capitalize(), fontsize=9)
    ax.set_xticks([j + 0.5 for j in range(6)]); ax.set_xticklabels([SH[s] for s in ST], fontsize=6, rotation=90)
    ax.set_yticks([5 - i + 0.5 for i in range(6)]); ax.set_yticklabels([SH[s] for s in ST], fontsize=6)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
axes[0].set_ylabel('prior rating without papers (D0)', fontsize=8)
fig.supxlabel('evidence state from the judged cards (aggregation)', fontsize=8)
fig.tight_layout()
os.makedirs('work/2026-11-30_aggregate/fig', exist_ok=True)
for e in ('png', 'pdf'): fig.savefig(f'work/2026-11-30_aggregate/fig/d0_confusion.{e}', dpi=200)

# 記述（事後）: 支持の側があるか（strong_support・support・併存）／反証だけ／検証不足 の 3 つに畳んだ一致
C3 = {'strong_support': 'has_support', 'support': 'has_support', 'support_and_refutation': 'has_support', 'refutation': 'refute_only', 'strong_refutation': 'refute_only', 'insufficient': 'insufficient'}
print()
print('3 つに畳んだ一致（支持あり系／反証だけ／検証不足、事後の記述）:')
for m in M:
    ks = [k for k in agg if k in mode[m]]
    print(f'  {m}: {sum(C3[mode[m][k]] == C3[agg[k]] for k in ks) / len(ks):.0%}')
