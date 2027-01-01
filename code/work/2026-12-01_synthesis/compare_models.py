"""Opus と Codex の総合判断の一致（README「評価」の 1 と 3）。summary_opus.tsv・summary_codex.tsv（summarize.py）から。
- 判断の一致（割合と Cohen の κ）、証拠の確かさの一致（重み付き κ、二次の重み）。
- 自信の較正: Opus の自己申告の自信ごとの、Codex との一致の割合。
使い方: python3 -I work/2026-12-01_synthesis/compare_models.py"""
import collections, csv
D = 'work/2026-12-01_synthesis/out/main'
o = {(r['arrow'], r['band']): r for r in csv.DictReader(open(f'{D}/summary_opus.tsv'), delimiter='\t')}
c = {(r['arrow'], r['band']): r for r in csv.DictReader(open(f'{D}/summary_codex.tsv'), delimiter='\t')}
K = sorted(o.keys() & c.keys())
CERT = ['very_low', 'low', 'moderate', 'high']
def kappa(a, b, w=None, cats=None):
    cats = cats or sorted(set(a) | set(b)); n = len(a); idx = {x: i for i, x in enumerate(cats)}; m = len(cats)
    W = (lambda i, j: 1 - ((i - j) / (m - 1)) ** 2) if w else (lambda i, j: 1.0 if i == j else 0.0)
    po = sum(W(idx[x], idx[y]) for x, y in zip(a, b)) / n
    pa, pb = collections.Counter(a), collections.Counter(b)
    pe = sum(W(idx[x], idx[y]) * pa[x] * pb[y] for x in cats for y in cats) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')
for q in ('exist', 'suff'):
    a = [o[k][q] for k in K]; b = [c[k][q] for k in K]
    print(f'{q}: 一致 {sum(x == y for x, y in zip(a, b))}/{len(K)}  κ {kappa(a, b):.2f}  '
          f'確かさの重み付き κ {kappa([o[k][q + "_cert"] for k in K], [c[k][q + "_cert"] for k in K], w=True, cats=CERT):.2f}')
    t = collections.Counter((x, y) for x, y in zip(a, b))
    V = ['supported', 'depends_on_context', 'contested', 'refuted', 'insufficient_evidence']
    print('  Opus \\ Codex ' + ' '.join(f'{v[:8]:>9}' for v in V))
    for v in V: print(f'  {v[:12]:12s} ' + ' '.join(f'{t[(v, w)]:>9}' for w in V))
    for s in ('high', 'medium', 'low'):
        ks = [k for k in K if o[k][q + '_self'] == s]
        if ks: print(f'  Opus の自信 {s:6s}: Codex と一致 {sum(o[k][q] == c[k][q] for k in ks)}/{len(ks)}')
    # 証拠不足を除いた一致（判断がついたマスだけ）
    ks = [k for k in K if o[k][q] != 'insufficient_evidence' and c[k][q] != 'insufficient_evidence']
    print(f'  両方が証拠不足でないマス: 一致 {sum(o[k][q] == c[k][q] for k in ks)}/{len(ks)}')
