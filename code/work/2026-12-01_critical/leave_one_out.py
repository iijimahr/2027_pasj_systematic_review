"""決定的な論文: 論文を 1 本ずつ抜いて main の集約をやり直し、evidence state が変わるマスを数える（事後の探索、トークン 0）。
- 抜くのはその論文の主張すべて（tools/aggregate_arrows.py の CL から）。系統の数え直しも含め、規則はそのまま。
- あわせて、分別を目的とする論文（work/2026-11-27_card_discrim/out/card の aim: discriminate）の有利・不利の判定を、main の evidence state と並べる。
出力: out/loo_cells.tsv（論文 × 変わったマス）、out/loo_papers.tsv（論文ごとの変わったマスの数）、out/discrim_vs_main.tsv。要約は標準出力。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_critical/leave_one_out.py"""
import collections, csv, glob, os, sys
import yaml
sys.path.insert(0, 'tools'); sys.dont_write_bytecode = True
import aggregate_arrows as A
D = 'work/2026-12-01_critical'; os.makedirs(f'{D}/out', exist_ok=True)
key = lambda r: (r['arrow'], r['band'])
P = A.VARIANTS['main']
main = {key(r): r for r in A.run(P)}
ALL = A.CL
bibs = sorted({c['bib'] for c in ALL})
cells, per = [], {}
for b in bibs:
    A.CL = [c for c in ALL if c['bib'] != b]
    new = {key(r): r for r in A.run(P)}
    d = [k for k in main if new[k]['stage'] != main[k]['stage']]
    per[b] = d
    for k in d:
        dirs = collections.Counter(c['dir'] for c in ALL if c['bib'] == b and k[0] in c['arrows'] and c['band'] == k[1])
        cells.append({'bibcode': b, 'arrow': k[0], 'band': k[1], 'main': main[k]['stage'], 'without': new[k]['stage'],
                      'paper_dirs': ','.join(f'{x}:{n}' for x, n in sorted(dirs.items()))})
A.CL = ALL
with open(f'{D}/out/loo_cells.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(cells[0]), delimiter='\t'); w.writeheader(); w.writerows(cells)
with open(f'{D}/out/loo_papers.tsv', 'w') as f:
    f.write('bibcode\tcells_changed\n')
    for b in sorted(bibs, key=lambda b: (-len(per[b]), b)): f.write(f'{b}\t{len(per[b])}\n')
n = collections.Counter(len(v) for v in per.values())
print(f'論文 {len(bibs)} 本。抜くと evidence state が変わるマスの数ごとの論文: ' + '、'.join(f'{k} マス {n[k]} 本' for k in sorted(n)))
fr = collections.Counter((c['main'], c['without']) for c in cells)
print('変わり方（main → 抜いた後）:'); [print(f'  {a} → {b}: {m}') for (a, b), m in fr.most_common()]
byc = collections.defaultdict(list)
for c in cells: byc[(c['arrow'], c['band'])].append(c['bibcode'])
print(f'1 本の論文で変わりうるマス: {len(byc)} / {len(main)}')
for st in A.STAGES:
    ks = [k for k in main if main[k]['stage'] == st]
    if ks: print(f'  {st:10s} {sum(k in byc for k in ks):2d} / {len(ks):2d} マス')
print('main で strong support・refutation のマスと、それを決める論文:')
for k in sorted(byc):
    if main[k]['stage'] in ('強い支持', '反証あり', '強い反証'):
        print(f"  [{k[1]}] {k[0]:28s} {main[k]['stage']}  ← " + ', '.join(f"{c['bibcode']}({c['paper_dirs']}→{c['without']})" for c in cells if (c['arrow'], c['band']) == k))

# 分別の論文
rows = []
CLB = {(c['bib'], c['claim']): c for c in ALL}
for p in sorted(glob.glob('work/2026-11-27_card_discrim/out/card/*.yaml')):
    y = yaml.safe_load(open(p))
    if y.get('aim') != 'discriminate': continue
    for cl in y.get('claims') or []:
        if cl.get('kind') != 'between': continue
        c = CLB.get((y['card_id'], cl['id']))
        band = c['band'] if c else None
        for alt in cl.get('alternatives') or []:
            k = (alt['arrow'], band)
            rows.append({'bibcode': y['card_id'], 'claim': cl['id'], 'band': band or '', 'arrow': alt['arrow'], 'verdict': alt['verdict'],
                         'main_stage': main[k]['stage'] if k in main else '', 'paper_changes_cell': 'yes' if k in byc and y['card_id'] in byc[k] else ''})
with open(f'{D}/out/discrim_vs_main.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
print()
print(f"分別の論文 {len({r['bibcode'] for r in rows})} 本の between の判定 {len(rows)} 個（高さの帯のあるもの {sum(1 for r in rows if r['main_stage'])}）:")
t = collections.Counter((r['verdict'], r['main_stage']) for r in rows if r['main_stage'])
for v in sorted({r['verdict'] for r in rows}):
    print(f'  {v:12s} ' + '  '.join(f'{st}={t[(v, st)]}' for st in A.STAGES if t[(v, st)]))
