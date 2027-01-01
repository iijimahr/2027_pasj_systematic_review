"""許可の段による入れ替えの標本を作る（doc/spec/fetch.md 7.1 節、事後の分析）。
1. 登録した標本（k=10）の段 3・4 の論文を excluded.tsv に書く（search/license_tiers.tsv から）。
2. make_sample.py に unavailable.tsv と excluded.tsv を渡して、search/raw/node_sample_license.tsv を作る。
3. 台帳に無い論文を arXiv → 出版社のオープンアクセスの順で取る（著者の手持ちの写しは使わない）。
4. arXiv で取った論文のライセンスを取り（tools/arxiv_license.py）、段を付け直す（tools/license_tiers.py）。
5. 取れなかった論文と、段 3・4 になった論文を excluded.tsv に足して 2 に戻る。標本の全部が段 1・2 になったら終わり。
使い方: リポジトリの根で python3 -I work/2026-12-01_license_replace/fill_license.py
"""
import csv
import os
import subprocess
import sys

K = 10
D = 'work/2026-12-01_license_replace'
X = f'{D}/excluded.tsv'
U = 'work/2026-11-27_node_sample/unavailable.tsv'
S = 'search/raw/node_sample_license.tsv'


def read(p):
    return list(csv.DictReader(open(p), delimiter='\t')) if os.path.exists(p) else []


def run(*a):
    subprocess.run(list(a), check=True)


def tiers():
    run('python3', '-I', 'tools/license_tiers.py')
    return {r['bibcode']: int(r['tier']) for r in read('search/license_tiers.tsv')}


def add_excl(rows):
    new = not os.path.exists(X)
    with open(X, 'a') as f:
        if new:
            f.write('bibcode\treason\n')
        for b, why in rows:
            f.write(f'{b}\t{why}\n')


if not os.path.exists(X):
    T = tiers()
    base = [r['bibcode'] for r in read('search/raw/node_sample.tsv') if int(r['rank']) < K]
    add_excl([(b, f'登録した標本で段 {T[b]}') for b in base if T.get(b) in (3, 4)])

for it in range(20):
    run('python3', '-I', 'work/2026-11-27_node_sample/make_sample.py', X, S)
    samp = [r['bibcode'] for r in read(S) if int(r['rank']) < K]
    have = {r['bibcode'] for r in read('search/fetch_ledger.tsv')}
    need = [b for b in samp if b not in have]
    print(f'round {it}: 標本 {len(samp)}、未入手 {len(need)}', flush=True)
    if need:
        run('python3', '-I', 'tools/fetch_papers.py', S, str(K), 'arxiv')
        run('python3', '-I', 'tools/fetch_papers.py', S, str(K), 'ads')
        run('python3', '-I', 'tools/arxiv_license.py')
    T = tiers()
    have = {r['bibcode'] for r in read('search/fetch_ledger.tsv')}
    failed = {r['bibcode']: r['error'] for r in read('search/fetch_failed.tsv')}
    bad = []
    for b in samp:
        if b not in have:
            bad.append((b, '取得に失敗: ' + failed[b] if b in failed else '入手先なし（arXiv に無く、出版社のオープンアクセスも無い）'))
        elif T.get(b) in (3, 4):
            bad.append((b, f'段 {T[b]}'))
    if not bad:
        print('全部が段 1・2 になった', flush=True)
        break
    add_excl(bad)
else:
    sys.exit('20 回で収束しなかった')

base = {r['bibcode'] for r in read('search/raw/node_sample.tsv') if int(r['rank']) < K}
samp = {r['bibcode'] for r in read(S) if int(r['rank']) < K}
print(f'登録した標本 {len(base)}、入れ替えた標本 {len(samp)}、除いた {len(base - samp)}、新しく入った {len(samp - base)}')
with open(f'{D}/new_papers.tsv', 'w') as f:
    f.write('bibcode\ttier\n')
    for b in sorted(samp - base):
        f.write(f'{b}\t{T[b]}\n')
