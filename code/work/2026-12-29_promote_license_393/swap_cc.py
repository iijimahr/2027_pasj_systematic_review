"""CC の手持ちの写しを、出版社の CC 版に差し替える（doc/spec/fetch.md 7.1 節、2026-12-29 の格上げ）。
新しい PDF を paper/cc_swap_20261229/new/<bibcode の安全な名前>.pdf に置いてから走らせる（取得は手かスクリプト、大学の認証は通さない）。
検査（どれも満たせば合格）:
  1. tools/check_bulk.py と同じ基準（1 ページ目の冒頭に題の頭 45 字と筆頭著者の姓）
  2. 正規化した本文（英数字だけの語の列）の一致率（difflib の ratio）が 0.95 以上
  3. 既存のカードの quote（先頭 40 字、check_cards.py と同じ）が新しい本文に見つかる率が、旧い本文での率を下回らない
--apply を付けると、合格したものだけ: 旧い写しを paper/cc_swap_20261229/old/ に移し、新しい PDF を paper/bulk/ に置き、
search/fetch_ledger.tsv の行（source・url・sha256・bytes・fetched）を書き換える。カードと判定はそのまま使う。
使い方: リポジトリの根で python3 -I work/2026-12-29_promote_license_393/swap_cc.py [--apply] <bibcode>:<url> ...
  url は台帳に書く取得元（例: https://ui.adsabs.harvard.edu/link_gateway/<bibcode>/PUB_PDF）"""
import csv, datetime, difflib, glob, hashlib, json, os, re, shutil, subprocess, sys
import yaml
sys.path.insert(0, 'tools')
import check_bulk as C

D = 'paper/cc_swap_20261229'
und = lambda b: re.sub(r'[^A-Za-z0-9._-]', '_', b)
n40 = lambda s: re.sub(r'[^a-z0-9]+', '', str(s).lower())


def text(p):
    return subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True).stdout


def words(t):
    return re.findall(r'[a-z0-9]+', t.lower())


def quotes(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == 'quote' and isinstance(v, str):
                yield v
            else:
                yield from quotes(v)
    elif isinstance(x, list):
        for v in x:
            yield from quotes(v)


args = sys.argv[1:]
apply = '--apply' in args
pairs = [a.split(':', 1) for a in args if a != '--apply']
docs = {}
for f in glob.glob('search/raw/2026-*.json'):
    for d in json.load(open(f))['docs']:
        docs[d['bibcode']] = d
LED = 'search/fetch_ledger.tsv'
rows = list(csv.DictReader(open(LED), delimiter='\t'))
done = []
for b, url in pairs:
    old, new = f'paper/bulk/{und(b)}.pdf', f'{D}/new/{und(b)}.pdf'
    if not os.path.exists(new):
        print(f'{b}\t新しい PDF が無い: {new}'); continue
    t = (docs[b].get('title') or [''])[0]; sur = (docs[b].get('author') or ['?'])[0].split(',')[0]
    c1 = C.ok(new, t, sur)
    to, tn = text(old), text(new)
    ratio = difflib.SequenceMatcher(None, words(to), words(tn), autojunk=False).ratio()
    card = yaml.safe_load(open(f'work/2026-11-27_card_run/out/opus/{und(b)}.yaml'))
    qs = list(quotes(card)); no, nn = n40(to), n40(tn)
    qo = sum(n40(q)[:40] in no for q in qs); qn = sum(n40(q)[:40] in nn for q in qs)
    passed = c1 and ratio >= 0.95 and qn >= qo
    print(f'{b}\t題と筆頭著者 {"OK" if c1 else "NG"}\t本文の一致率 {ratio:.4f}\tquote 旧 {qo}/{len(qs)} 新 {qn}/{len(qs)}\t{"合格" if passed else "不合格"}')
    if passed:
        done.append((b, url, new, old))
if apply and done:
    os.makedirs(f'{D}/old', exist_ok=True)
    for b, url, new, old in done:
        shutil.move(old, f'{D}/old/{und(b)}.pdf')
        shutil.copy2(new, old)
        data = open(old, 'rb').read()
        for r in rows:
            if r['bibcode'] == b:
                assert r['source'] == 'author_copy', (b, r['source'])
                r.update(source='ads', url=url, sha256=hashlib.sha256(data).hexdigest(), bytes=str(len(data)),
                         fetched=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    with open(LED, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    print('差し替えた:', [x[0] for x in done])
