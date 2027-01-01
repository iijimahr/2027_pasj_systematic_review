"""標本(k) の論文がそろうまで、入手と入れ替えを繰り返す（doc/spec/fetch.md 5.1 節）。
1. make_sample.py で標本を作る（unavailable.tsv の論文は除き、各層の次の順位に入れ替える）。
2. 台帳に無い論文を、arXiv → 著者の手持ちの PDF（注釈を消す）→ 出版社のオープンアクセスの順で取る。
3. 取れなかった論文を unavailable.tsv（bibcode, reason）に足して 1 に戻る。台帳に無い論文が無くなったら終わり。
使い方: リポジトリの根で python3 -I work/2026-11-27_node_sample/fill_sample.py <k> <papers_index.json>
  papers_index.json: 著者の手持ちの PDF の 1 ページ目の文字（~/Papers からの相対パスまたは絶対パス → 文字。scratchpad、追跡しない）。
4. 写しを作ったら tools/check_bulk.py で題と筆頭著者を確かめ、通らなければ写しと台帳の行を消して入手できないとする。"""
import csv, json, os, re, subprocess, sys
sys.dont_write_bytecode = True
k, IDX = int(sys.argv[1]), sys.argv[2]
PY_PDF = os.path.expanduser('~/.local/venvs/pdf/bin/python')
U = 'work/2026-11-27_node_sample/unavailable.tsv'
docs = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json', 'search/raw/2026-11-24_outside_v5.json']:
    for d in json.load(open(f))['docs']: docs[d['bibcode']] = d
sys.path.insert(0, 'tools')
import check_bulk as C
# idx: 著者の手持ちの PDF の 1 ページ目の冒頭（パス → 文字）。2026-11-27 に照合を厳しくした:
# 前は 1〜2 ページ目の DOI（参考文献の DOI も拾う）と題の語の 85% で照らし、73 本中 51 本が別の論文だった。
idx = {os.path.join(os.path.expanduser('~/Papers'), p): C.norm(v[:2500]) for p, v in json.load(open(IDX)).items() if v}
def author_copy(b):
    d = docs[b]; k = C.title_key((d.get('title') or [''])[0])
    sur = (d.get('author') or ['?'])[0].split(',')[0]
    parts = [C.norm(x) for x in re.split(r'[\s\-]+', sur) if len(C.norm(x)) >= 3] or [C.norm(sur)]
    if len(k) < 10: return []
    return sorted(p for p, h in idx.items() if k in h and any(x in h for x in parts))
def read(path): return list(csv.DictReader(open(path), delimiter='\t')) if os.path.exists(path) else []
if not os.path.exists(U): open(U, 'w').write('bibcode\treason\n')
for it in range(20):
    subprocess.run(['python3', '-I', 'work/2026-11-27_node_sample/make_sample.py'], check=True, capture_output=True)
    have = {r['bibcode'] for r in read('search/fetch_ledger.tsv')}
    unav = {r['bibcode'] for r in read(U)}
    need = [r['bibcode'] for r in read('search/raw/node_sample.tsv') if int(r['rank']) < k and r['bibcode'] not in have]
    print(f'round {it}: 標本 {sum(1 for r in read("search/raw/node_sample.tsv") if int(r["rank"]) < k)}、未入手 {len(need)}', flush=True)
    if not need: break
    # 著者の手持ち（arXiv に無いものだけ）
    M = {}
    for b in need:
        ax = any(str(x).lower().startswith('arxiv:') for x in docs[b].get('identifier', []))
        if not ax:
            h = author_copy(b)
            if h: M[b] = {'cat': 'author', 'files': h}
    if M:
        mp = os.path.join(os.path.dirname(IDX), 'match_round.json'); json.dump(M, open(mp, 'w'))
        subprocess.run([PY_PDF, '-I', 'tools/strip_annots.py', mp], check=True)
        chk = subprocess.run(['python3', '-I', 'tools/check_bulk.py', *M], capture_output=True, text=True).stdout
        badb = {l.split('\t')[1] for l in chk.splitlines() if l.startswith('要確認')}
        if badb:
            rows = read('search/fetch_ledger.tsv')
            with open('search/fetch_ledger.tsv', 'w') as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n'); w.writeheader()
                w.writerows(r for r in rows if r['bibcode'] not in badb)
            for b in badb:
                os.remove('paper/bulk/' + b.replace('&', '_').replace('/', '_') + '.pdf')
            print('照合に通らない写しを消した:', sorted(badb), flush=True)
    subprocess.run(['python3', '-I', 'tools/fetch_papers.py', 'search/raw/node_sample.tsv', str(k), 'arxiv'], check=True)
    subprocess.run(['python3', '-I', 'tools/fetch_papers.py', 'search/raw/node_sample.tsv', str(k), 'ads'], check=True)
    have = {r['bibcode'] for r in read('search/fetch_ledger.tsv')}
    failed = {r['bibcode']: r['error'] for r in read('search/fetch_failed.tsv')}
    with open(U, 'a') as f:
        for b in need:
            if b not in have and b not in unav:
                f.write(f"{b}\t{'取得に失敗: ' + failed[b] if b in failed else '入手先なし（購読のみ・ADS のスキャンだけ、手持ちにも無い）'}\n")
