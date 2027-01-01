"""評価の run（shuffle・veto、Opus）を本番（main、Opus）と比べる（README「評価の結果」）。
- shuffle: 判断（存在・十分性）と証拠の確かさが本番と同じマスの数、本番の自信ごとの一致。
- veto: マスごとに本番と抜いた後の判断（十分性・存在、確かさ付き）。
入力は summarize.py の summary_opus.tsv（main・shuffle・veto）。
使い方: リポジトリの根で python3 -I work/2026-12-01_synthesis/compare_eval.py"""
import collections, csv
D = 'work/2026-12-01_synthesis/out'
def load(run): return {(r['arrow'], r['band']): r for r in csv.DictReader(open(f'{D}/{run}/summary_opus.tsv'), delimiter='\t')}
m = load('main')
s = load('shuffle')
print(f'shuffle {len(s)} マス')
for q in ('exist', 'suff'):
    same = [k for k in s if s[k][q] == m[k][q]]
    samec = [k for k in s if s[k][q + '_cert'] == m[k][q + '_cert']]
    print(f'  {q}: 判断が同じ {len(same)}/{len(s)}  確かさが同じ {len(samec)}/{len(s)}')
    for lv in ('high', 'medium', 'low'):
        ks = [k for k in s if m[k][q + '_self'] == lv]
        if ks: print(f'    本番の自信 {lv:6s}: 同じ {sum(s[k][q] == m[k][q] for k in ks)}/{len(ks)}'
                     f'  （本番の判断 {dict(collections.Counter(m[k][q] for k in ks))}）')
    for k in sorted(set(s) - set(same)):
        print(f'    変わった: {k[0]} {k[1]}  {m[k][q]} ({m[k][q + "_cert"]}, 自信 {m[k][q + "_self"]}) → {s[k][q]} ({s[k][q + "_cert"]})')
v = load('veto')
print(f'veto {len(v)} マス')
for q in ('exist', 'suff'):
    print(f'  {q}: 同じ {sum(v[k][q] == m[k][q] for k in v)}/{len(v)}')
for k in sorted(v):
    print(f'  {k[0]} {k[1]}: 十分性 {m[k]["suff"]} ({m[k]["suff_cert"]}) → {v[k]["suff"]} ({v[k]["suff_cert"]})'
          f'  存在 {m[k]["exist"]} → {v[k]["exist"]}')
