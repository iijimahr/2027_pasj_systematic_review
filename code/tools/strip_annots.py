#!/usr/bin/env python3
"""著者の手持ちの PDF から注釈（ハイライト・コメント・手書きの注釈など）を全部消した写しを作り、台帳に記録する。
目隠しのため: 著者の書き込みがカード作り・判定の AI に届かないようにする。原本（~/Papers）には触らない。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I tools/strip_annots.py <match.json>
  match.json: {bibcode: {cat, files: [path, ...]}}（標本との照合の結果）。arXiv で取れるもの（cat == arxiv）は使わない。
保存: paper/bulk/<bibcode の安全な名前>.pdf。台帳: search/fetch_ledger.tsv（source = author_copy、url は空、元のファイル名は記録しない）。
消した後に注釈の数が 0 であること、埋め込みファイルが無いことを確かめる。本文に焼き込まれた書き込みは消せない（別に目視で確かめる）。
"""
import sys, json, re, os, hashlib, datetime, csv, pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
M = json.load(open(sys.argv[1]))
L = 'search/fetch_ledger.tsv'
done = {(r['bibcode'], r['source']) for r in csv.DictReader(open(L), delimiter='\t')} if os.path.exists(L) else set()
n = 0
for b, v in M.items():
    if v['cat'] == 'arxiv' or (b, 'author_copy') in done: continue
    src = v['files'][0]
    doc = pymupdf.open(src)
    for pg in doc:
        for a in list(pg.annots() or []): pg.delete_annot(a)
        for w in list(pg.widgets() or []): pg.delete_widget(w)
    for name in list(doc.embfile_names()): doc.embfile_del(name)
    doc.set_metadata({})
    path = 'paper/bulk/' + re.sub(r'[^A-Za-z0-9._-]', '_', b) + '.pdf'
    doc.save(path, garbage=4, deflate=True)
    chk = pymupdf.open(path)
    assert sum(1 for pg in chk for _ in (pg.annots() or [])) == 0 and chk.embfile_count() == 0, b
    data = open(path, 'rb').read()
    with open(L, 'a') as f:
        f.write(f"{b}\t\tauthor_copy\t\t{hashlib.sha256(data).hexdigest()}\t{len(data)}\t{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}\n")
    n += 1
print('stripped', n)
