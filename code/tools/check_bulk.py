"""台帳の PDF が、その bibcode の論文かを確かめる（doc/spec/fetch.md 5.1 節 8）。
1 ページ目の冒頭 2500 字に、題の頭 45 字（英数字だけにしたもの）がそのまま載っていて、筆頭著者の姓もあれば合格。
（題の頭 30 字では、抄録の言い回しとたまたま一致した例がある: 2026-11-27、1981ApJ...249..340A）
載っていなければ「要確認」として bibcode・入手先・題・冒頭を出す（目で確かめる）。
使い方: リポジトリの根で python3 -I tools/check_bulk.py [--ledger 台帳] [bibcode ...]（省くと台帳の全部。予備は --ledger search/reserve_ledger.tsv）"""
import csv, glob, json, re, subprocess, sys, unicodedata


FOLD = str.maketrans({'ı': 'i', 'ø': 'o', 'Ø': 'O', 'ł': 'l', 'Ł': 'L', 'ß': 'ss', 'æ': 'ae', 'đ': 'd'})


def norm(s):
    s = s.translate(FOLD)
    return re.sub(r'[^a-z0-9]+', '', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower())


def title_key(title):
    return norm(title)[:45]


def head(pdf, pages=1, n=2500):
    t = subprocess.run(['pdftotext', '-f', '1', '-l', str(pages), pdf, '-'], capture_output=True, text=True).stdout
    return ' '.join(t.split())[:n]


def ok(pdf, title, surname):
    k, h = title_key(title), norm(head(pdf))
    parts = [norm(x) for x in re.split(r'[\s\-]+', surname) if len(norm(x)) >= 3] or [norm(surname)]
    return len(k) >= 10 and k in h and any(x in h for x in parts)


if __name__ == '__main__':
    docs = {}
    for f in glob.glob('search/raw/2026-*.json'):
        for d in json.load(open(f))['docs']:
            docs[d['bibcode']] = d
    args = sys.argv[1:]
    ledger = 'search/fetch_ledger.tsv'
    if args[:1] == ['--ledger']:
        ledger, args = args[1], args[2:]
    rows = list(csv.DictReader(open(ledger), delimiter='\t'))
    want = set(args)
    bad = 0
    for r in rows:
        b = r['bibcode']
        if want and b not in want:
            continue
        pdf = 'paper/bulk/' + b.replace('&', '_').replace('/', '_') + '.pdf'
        t = (docs.get(b, {}).get('title') or [''])[0]
        sur = ((docs.get(b, {}).get('author') or ['?'])[0]).split(',')[0]
        if not ok(pdf, t, sur):
            bad += 1
            print(f"要確認\t{b}\t{r.get('source', 'arxiv')}\t{t[:70]}\t{head(pdf, 1, 200)}")
    print(f'# {len(rows) if not want else len(want)} 本中 要確認 {bad}', file=sys.stderr)
