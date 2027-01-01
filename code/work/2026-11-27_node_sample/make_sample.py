"""node と arrow で層別に、入れ子の標本を作る（k を後から増やしても前の標本を含む）。
- 層は node と arrow の和（著者 2026-11-27）。論文の数の多い主張に引っ張られないよう、少数の arrow にも枠を作る。
- node: A・B の両方が置いた node（積集合、work/2026-11-27_assign_v07/out）。熱（thermal_energy@…）は加熱の行き先なので層の軸から外す。
- arrow: A・B の両方が同じ「始点・arrow・終点」を置いたものの arrow（推定の補いの癖を減らすため、一致したものだけ）。層は arrow の id で分ける。
- 各層の中の順: 「直接で両方 include」を先に、その中と残りは seed 20261127 の乱数の順。
- 論文の順位 = その論文が持つ層での順位の最小。標本(k) = 順位 < k の論文。k を増やすと前の標本を含む。
- 入手できない論文（unavailable.tsv の bibcode）は除き、各 node の中で次の順位の論文に入れ替える（著者 2026-11-27）。順位は除いた後の位置で数える。
出力: search/raw/node_sample.tsv（id, bibcode, rank, priority, nodes）。大きいので追跡しない（このスクリプトで作り直せる）。
使い方: リポジトリの根で python3 -I work/2026-11-27_node_sample/make_sample.py [<除く論文の tsv>... <出力>]
  引数を付けると、unavailable.tsv に加えて別の tsv の bibcode も除き、出力先を変える（許可の段による入れ替え、doc/spec/fetch.md 7.1 節）。引数無しは前と同じ。"""
import json, glob, random, os, csv, sys
D = 'work/2026-11-27_assign_v07/out'
R = {m: {} for m in 'AB'}
for m in 'AB':
    for p in glob.glob(f'{D}/{m}/b_*.jsonl'):
        for l in open(p): r = json.loads(l); R[m][r['id']] = r
F = json.load(open('search/raw/screen_v07_final.json'))
ids = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}
nodes = lambda r: {x for c in r['chains'] for x in c if '@' in x}
def trip(r):
    return {(c[j-1], c[j], c[j+1]) for c in r['chains'] for j in range(1, len(c) - 1, 2)}
S = {i: {x for x in nodes(R['A'][i]) & nodes(R['B'][i]) if not x.startswith('thermal_energy@')}
        | {'arrow:' + t[1] for t in trip(R['A'][i]) & trip(R['B'][i])} for i in R['A']}
pri = {i: 0 if (F[i]['A']['decision'] == 'include' and F[i]['B']['decision'] == 'include' and not (F[i]['A'].get('inferred') or F[i]['B'].get('inferred'))) else 1 for i in S}
rnd = {i: random.Random(f'20261127-{i}').random() for i in S}
by = {}
for i, ns in S.items():
    for x in ns: by.setdefault(x, []).append(i)
U = 'work/2026-11-27_node_sample/unavailable.tsv'
excl = {r['bibcode'] for r in csv.DictReader(open(U), delimiter='\t')} if os.path.exists(U) else set()
OUT = 'search/raw/node_sample.tsv'
if len(sys.argv) > 2:
    OUT = sys.argv[-1]
    for x in sys.argv[1:-1]:
        if os.path.exists(x): excl |= {r['bibcode'] for r in csv.DictReader(open(x), delimiter='\t')}
rank = {}
for x, L in by.items():
    L[:] = [i for i in L if ids[i] not in excl]
    L.sort(key=lambda i: (pri[i], rnd[i]))
    for r, i in enumerate(L): rank[i] = min(rank.get(i, 10**9), r)
rows = sorted(rank, key=lambda i: (rank[i], pri[i], rnd[i]))
with open(OUT, 'w') as f:
    f.write('id\tbibcode\trank\tpriority\tnodes\n')
    for i in rows: f.write(f"{i}\t{ids[i]}\t{rank[i]}\t{pri[i]}\t{','.join(sorted(S[i]))}\n")
for k in (5, 10, 20): print('k', k, sum(1 for i in rank if rank[i] < k))
print('層', len(by), 'うち arrow', sum(x.startswith('arrow:') for x in by))
