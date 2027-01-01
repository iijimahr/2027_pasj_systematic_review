"""集約の結果の事後の探索（doc/spec/aggregate.md 7 節・9 節、plan.md E1〜E4）。どれも事前登録の外の記述。
1. E3 結論の年代依存: ある年までの論文だけで集約し直したときの段階の数と、段階が変わる arrow。
2. E2 水増しの度合い: arrow ごとの論文の数と独立な系統の数の比。
3. E4 総説: 総説だけで集約した段階と、総説を除いた main の比較。
4. E1 引用数: 主張の確信度と論文の引用数（SciX、2026-11-24 時点）の順位相関、段階ごとの引用数の中央値。
5. 併存の分解: 併存のマスで、支持と反証の始点の form（node の形）を比べる。
6. 連なり: カードの一つの主張の中で、前の arrow の終点が次の arrow の始点になっている連なり（論文自身が述べた連なり）を数える。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I tools/explore_aggregate.py <出力 dir>"""
import sys, os, json, collections, csv, yaml
sys.path.insert(0, 'tools'); sys.dont_write_bytecode = True   # tools/ に __pycache__ を作らない
import aggregate_arrows as A
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
ST = A.STAGES
def stages(rows, band='根元'): return collections.Counter(r['stage'] for r in rows if r['band'] == band)
main = {(r['arrow'], r['band']): r for r in A.run({})}

print('== 1. 結論の年代依存（その年までの論文で集約、根元の帯） ==')
prev = None
for y in [1999, 2004, 2009, 2014, 2019, 2026]:
    rows = A.run({'years': (0, y)}); c = stages(rows)
    n = len({x['bib'] for x in A.CL if x['year'] <= y and x['type'] != 'review'})
    print(f'  〜{y}（論文 {n}）: ' + '  '.join(f'{s}={c[s]}' for s in ST))
    cur = {(r['arrow'], r['band']): r['stage'] for r in rows}
    if prev:
        ch = [k for k in cur if k[1] == '根元' and cur[k] != prev[k] and prev[k] != '検証不足']
        if ch: print('      前の区切りから変わった（検証不足からを除く）: ' + ', '.join(f'{k[0]} {prev[k]}→{cur[k]}' for k in ch))
    prev = cur
with open(f'{OUT}/year_cumulative.tsv', 'w') as f:
    f.write('until\tarrow\tband\tstage\tS\tR\n')
    for y in [1999, 2004, 2009, 2014, 2019, 2026]:
        for r in A.run({'years': (0, y)}): f.write(f"{y}\t{r['arrow']}\t{r['band']}\t{r['stage']}\t{r['S']}\t{r['R']}\n")

print()
print('== 2. 論文の数と独立な系統の数の比（主張のある系統 5 以上、根元） ==')
L = sorted([r for r in main.values() if r['band'] == '根元' and r['lines'] >= 5], key=lambda r: -r['papers'] / r['lines'])
for r in L: print(f"  {r['arrow']:28s} 論文 {r['papers']:3d} / 系統 {r['lines']:2d} = {r['papers'] / r['lines']:.1f}")

print()
print('== 3. 総説だけの段階と main（総説を除く）の比較 ==')
rv = {(r['arrow'], r['band']): r for r in A.run({'types': 'review_only'})}
same = diff = 0
for k, r in sorted(rv.items()):
    if r['claims'] == 0: continue
    if r['stage'] == main[k]['stage']: same += 1
    else: diff += 1; print(f"  {k[0]:28s}[{k[1]}] 総説={r['stage']}  main={main[k]['stage']}")
print(f'  総説の主張があるマス: 同じ {same}、違う {diff}')

print()
print('== 4. 引用数 ==')
CIT = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json']:
    for d in json.load(open(f))['docs']: CIT[d['bibcode']] = d.get('citation_count') or 0
cl = [c for c in A.CL if c['type'] != 'review' and c['dir'] in ('support', 'refute')]
x = [CIT.get(c['bib'], 0) / max(1, 2026 - c['year']) for c in cl]; yv = [(c['c']['codex'] + c['c']['sonnet']) / 2 for c in cl]
def rank(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[s[j + 1]] == v[s[i]]: j += 1
        for k in range(i, j + 1): r[s[k]] = (i + j) / 2
        i = j + 1
    return r
def sp(a, b):
    a, b = rank(a), rank(b); n = len(a); ma, mb = sum(a) / n, sum(b) / n
    return sum((p - ma) * (q - mb) for p, q in zip(a, b)) / (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** .5
print(f'  主張の確信度と、年あたりの引用数の順位相関: ρ = {sp(x, yv):+.2f}（n = {len(cl)} 主張）')
xs = [CIT.get(c['bib'], 0) for c in cl]
print(f'  主張の確信度と、引用数（年で割らない）の順位相関: ρ = {sp(xs, yv):+.2f}')
med = lambda v: sorted(v)[len(v) // 2] if v else float('nan')
for s in ST:
    bibs = {b for k, r in main.items() if r['stage'] == s and k[1] == '根元' for c in cl if k[0] in c['arrows'] and c['band'] == '根元' for b in [c['bib']]}
    if bibs: print(f'  根元の段階 {s}: 論文 {len(bibs)}、引用数の中央値 {med([CIT.get(b, 0) for b in bibs])}')

print()
print('== 5. 併存のマスの分解（根元、有力な主張の始点の form） ==')
for k, r in sorted(main.items(), key=lambda kv: -kv[1]['lines']):
    if r['stage'] != '支持・反証の併存' or k[1] != '根元' or r['lines'] < 10: continue
    sup, ref = collections.Counter(), collections.Counter()
    for c in A.CL:
        if c['type'] == 'review' or c['stated'] == 'inferred' or c['band'] != '根元' or k[0] not in c['arrows']: continue
        if (c['c']['codex'] + c['c']['sonnet']) / 2 < 1.5: continue
        card = A.CARDS[(c['bib'], c['claim'])]
        for p in card.get('process') or []:
            if p.get('arrow') != k[0]: continue
            f = (p.get('from') or '?').split('@')[0]
            (sup if c['dir'] == 'support' else ref if c['dir'] == 'refute' else collections.Counter())[f] += 1
    only_ref = [f for f in ref if sup[f] == 0]
    print(f"  {k[0]:26s} S:R={r['S']}:{r['R']}  支持の始点 {dict(sup.most_common(4))}  反証の始点 {dict(ref.most_common(4))}" + (f'  反証だけの始点 {only_ref}' if only_ref else ''))

print()
print('== 6. 論文自身が述べた連なり（一つの主張の中で 2 本以上の arrow がつながるもの） ==')
ch = collections.Counter(); ex = {}
for (bib, cid), card in A.CARDS.items():
    ps = card.get('process') or []
    seq = []
    for p in ps:
        if seq and seq[-1].get('to') == p.get('from'): seq.append(p)
        else:
            if len(seq) >= 2: t = tuple(q['arrow'] for q in seq); ch[t] += 1; ex.setdefault(t, bib)
            seq = [p]
    if len(seq) >= 2: t = tuple(q['arrow'] for q in seq); ch[t] += 1; ex.setdefault(t, bib)
print(f'  連なりの種類 {len(ch)}、延べ {sum(ch.values())}')
for t, n in ch.most_common(25): print(f'  {n:3d}  ' + ' → '.join(t) + f'   例 {ex[t]}')
with open(f'{OUT}/chains.tsv', 'w') as f:
    f.write('count\tchain\texample\n')
    for t, n in ch.most_common(): f.write(f"{n}\t{' > '.join(t)}\t{ex[t]}\n")
