"""抄録の段階の人気（arrow の層の論文の数）と、全文の解析の evidence state を比べる（事後の探索、事前登録の外、トークン 0）。
- 人気: manuscript/generated/strata_counts.tsv の arrow の abstract_stage（2 つの振り分け役が抄録から同じ始点・arrow・終点を置いた論文）。
- 解析: tools/aggregate_arrows.py の main（arrow × 高さの帯ごとの段階と系統の数 S・St・R・Rt）。
出力: out/popularity.tsv と標準出力（順位相関など）。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_popularity/compare.py"""
import csv, os, sys, math
sys.path.insert(0, 'tools'); sys.dont_write_bytecode = True
import aggregate_arrows as A
D = 'work/2026-12-01_popularity'; os.makedirs(f'{D}/out', exist_ok=True)
pop = {r['stratum'][6:]: int(r['abstract_stage']) for r in csv.DictReader(open('manuscript/generated/strata_counts.tsv'), delimiter='\t') if r['stratum'].startswith('arrow:')}
main = A.run(A.VARIANTS['main'])
def rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2
        i = j + 1
    return r
def spear(a, b):
    ra, rb = rank(a), rank(b); ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)); den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else float('nan')
rows = []
for r in main:
    rows.append({'arrow': r['arrow'], 'band': r['band'], 'abstract_papers': pop.get(r['arrow'], 0), 'stage': r['stage'], 'sub': r['sub'],
                 'papers': r['papers'], 'lines': r['lines'], 'S': r['S'], 'St': r['St'], 'R': r['R'], 'Rt': r['Rt']})
with open(f'{D}/out/popularity.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
for band in A.BANDS:
    B = [r for r in rows if r['band'] == band]
    X = [r['abstract_papers'] for r in B]
    print(f'[{band}] {len(B)} マス')
    print('  順位相関（抄録の論文の数と）: 解析の論文', f"{spear(X, [r['papers'] for r in B]):.2f}", ' 系統', f"{spear(X, [r['lines'] for r in B]):.2f}",
          ' 支持の系統 S', f"{spear(X, [r['S'] for r in B]):.2f}", ' 反証の系統 R', f"{spear(X, [r['R'] for r in B]):.2f}")
    E = [r for r in B if r['S'] + r['R'] > 0]
    print('  系統のあるマスで、反証の割合 R/(S+R) と', f"{spear([r['abstract_papers'] for r in E], [r['R'] / (r['S'] + r['R']) for r in E]):.2f}",
          '、強い支持の割合 St/S と', f"{spear([r['abstract_papers'] for r in E if r['S']], [r['St'] / r['S'] for r in E if r['S']]):.2f}", f'（{len(E)} マス）')
    for st in A.STAGES:
        v = sorted(r['abstract_papers'] for r in B if r['stage'] == st)
        if v: print(f'  {st:10s} {len(v):2d} マス  抄録の論文の中央値 {v[len(v) // 2]:4d}  範囲 {v[0]}–{v[-1]}')
    print('  抄録で多い順の上位 10:')
    for r in sorted(B, key=lambda r: -r['abstract_papers'])[:10]:
        print(f"    {r['arrow']:28s} 抄録 {r['abstract_papers']:4d}  {r['stage']}  S={r['S']} St={r['St']} R={r['R']} Rt={r['Rt']}")
