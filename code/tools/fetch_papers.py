#!/usr/bin/env python3
"""標本の論文の PDF を 1 本ずつ取り、台帳に記録する（doc/spec/fetch.md 4・5 節）。

使い方: リポジトリの根で python3 -I tools/fetch_papers.py <sample.tsv> <k> <source>
  sample.tsv: search/raw/node_sample.tsv（id, bibcode, rank, ...）。rank < k の論文だけ。
  source: arxiv（export.arxiv.org の PDF、最新版）か ads（ADS の転送の入口 link_gateway から、ADS が持つスキャン ADS_PDF を先に、無ければ出版社の PDF PUB_PDF。オープンアクセスのものだけ）。
保存: paper/bulk/<bibcode の安全な名前>.pdf（共用、追跡しない）。
台帳: search/fetch_ledger.tsv（追跡する。bibcode, id, source, url, sha256, bytes, fetched）。取得済みは取り直さない。
失敗: search/fetch_failed.tsv（追跡する。bibcode, source, error）。失敗したものは取り直さない（入れ替えに回す）。
間隔は 1 本ごとに 3 秒以上。User-Agent は一般的な名前（連絡先は送らない）。
"""
import csv, hashlib, json, os, re, sys, time, datetime, urllib.request
sample, k, source = sys.argv[1], int(sys.argv[2]), sys.argv[3]
assert source in ('arxiv', 'ads')
docs = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json', 'search/raw/2026-11-24_outside_v5.json']:
    for d in json.load(open(f))['docs']: docs[d['bibcode']] = d
L = 'search/fetch_ledger.tsv'
done = set()
if os.path.exists(L):
    done = {(r['bibcode'], r['source']) for r in csv.DictReader(open(L), delimiter='\t')}
else:
    open(L, 'w').write('bibcode\tid\tsource\turl\tsha256\tbytes\tfetched\n')
os.makedirs('paper/bulk', exist_ok=True)
F = 'search/fetch_failed.tsv'
if not os.path.exists(F): open(F, 'w').write('bibcode\tsource\terror\n')
failed = {(r['bibcode'], r['source']) for r in csv.DictReader(open(F), delimiter='\t')}
rows = [r for r in csv.DictReader(open(sample), delimiter='\t') if int(r['rank']) < k]
n_ok = n_skip = n_err = 0
for r in rows:
    b = r['bibcode']
    d = docs[b]; es = set(d.get('esources') or [])
    ax = [x[6:] for x in d.get('identifier', []) if str(x).lower().startswith('arxiv:')]
    if any(x[0] == b for x in done) or (b, source) in failed: n_skip += 1; continue
    if source == 'arxiv':
        if not ax: n_skip += 1; continue
        urls = [f'https://export.arxiv.org/pdf/{ax[0]}', f'https://arxiv.org/pdf/{ax[0]}']  # 406 のときは arxiv.org から
    else:
        urls = []
        # ADS のスキャン（link_gateway/ADS_PDF・articles.adsabs.harvard.edu）は 2026-11-27 に機械からの取得を受け付けなかった（500・202 の空の応答）ので使わない
        if 'PUB_PDF' in es and 'OPENACCESS' in d.get('property', []): urls.append(f'https://ui.adsabs.harvard.edu/link_gateway/{b}/PUB_PDF')
        if ax or not urls: n_skip += 1; continue
    path = 'paper/bulk/' + re.sub(r'[^A-Za-z0-9._-]', '_', b) + '.pdf'
    try:
        data = None
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (literature review script)', 'Accept': 'application/pdf,*/*'})
                data = urllib.request.urlopen(req, timeout=120).read()
                if data[:4] == b'%PDF': break
                print('retry', b, url, 'not a PDF', flush=True); data = None; time.sleep(5)
            except Exception as e:
                print('retry', b, url, e, flush=True); time.sleep(3.5)
        assert data and data[:4] == b'%PDF', 'not a PDF'
        open(path, 'wb').write(data)
        with open(L, 'a') as f:
            f.write(f"{b}\t{r['id']}\t{source}\t{url}\t{hashlib.sha256(data).hexdigest()}\t{len(data)}\t{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}\n")
        n_ok += 1
    except Exception as e:
        n_err += 1; print('ERR', b, e, flush=True)
        with open(F, 'a') as f: f.write(f"{b}\t{source}\t{str(e)[:80]}\n")
    time.sleep(5)
print('ok', n_ok, 'skip', n_skip, 'err', n_err)
