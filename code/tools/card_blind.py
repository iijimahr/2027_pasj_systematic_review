"""論証カードの目隠し版を作る（doc/spec/judge.md 3 節、doc/spec/card.md U1・U4）。
- 落とす: card_id（鍵付きハッシュの目隠し ID に置き換え）、quote・loc・card_ref、extractor_notes、書誌・独立性・出所の欄（あれば）。
- 置き換える（'Wind' は文頭の wind と区別できないので入れない）: その論文の著者の姓（4 文字以上）→ "[author]"、装置・衛星・コードの名前（下の NAMES）→ 一般名。
- 残す: paper_type・origin_type・claims（process・stated・direction・scope・quantitative・hedge・statement）・evidence・premises・
  assumptions・reasoning・predictions・diagnostics・limitations・missing・overflow。年はカードに無い。
鍵は ~/.config/review_blind/key（リポジトリの外、無ければ作る）。対応表は <出力 dir>/../blind_map.tsv に書かず、鍵から作り直せるので残さない。
置き換えた数は標準出力に出す（言い当ての試験と、目隠しの漏れの報告に使う）。
置き換えの記録（目隠し ID・bibcode・元の語・置き換え先）は <記録の場所>（既定 search/raw/blind/blind_log.tsv、追跡しない）に書く。
目隠し ID と論文の対応が分かるので判定役には読ませない。データの公開のときに、置き換え表（doc/spec/judge_blind_names.tsv）と一緒に出す。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I tools/card_blind.py <カードの dir> <出力 dir> [<記録の場所>]"""
import yaml, glob, os, re, sys, hmac, hashlib, json, secrets, collections
src, out = sys.argv[1:3]
LOG = sys.argv[3] if len(sys.argv) > 3 else 'search/raw/blind/blind_log.tsv'
os.makedirs(os.path.dirname(LOG), exist_ok=True); rows = []
os.makedirs(out, exist_ok=True)
kp = os.path.expanduser('~/.config/review_blind/key')
if not os.path.exists(kp):
    os.makedirs(os.path.dirname(kp), exist_ok=True)
    open(kp, 'w').write(secrets.token_hex(32)); os.chmod(kp, 0o600)
KEY = open(kp).read().strip().encode()
bid = lambda b: 'K' + hmac.new(KEY, b.encode(), hashlib.sha256).hexdigest()[:10]
AU = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json']:
    for d in json.load(open(f))['docs']: AU[d['bibcode']] = d.get('author') or []
# 装置・衛星・コード → 一般名（大文字小文字を区別、語の境界で）。表は doc/spec/judge_blind_names.tsv（データの公開のときに出す）
NAMES = dict(l.rstrip('\n').split('\t') for l in list(open('doc/spec/judge_blind_names.tsv', encoding='utf-8'))[1:] if l.strip())
NRE = re.compile(r'\b(' + '|'.join(re.escape(k) for k in sorted(NAMES, key=len, reverse=True)) + r')\b')
DROP_KEYS = {'quote', 'loc', 'card_ref', 'extractor_notes', 'card_id', 'bibliography', 'independence', 'provenance', 'counts'}
cnt = collections.Counter(); per = {}
def clean(x, sur, c):
    if isinstance(x, dict): return {k: clean(v, sur, c) for k, v in x.items() if k not in DROP_KEYS}
    if isinstance(x, list): return [clean(v, sur, c) for v in x]
    if isinstance(x, str):
        for s in sur:
            x, n = re.subn(r'\b' + re.escape(s) + r'\b', '[author]', x); c['author'] += n
            if n: c['_log'].append(('author', s, '[author]', n))
        for m in NRE.finditer(x): c['_log'].append(('name', m.group(1), NAMES[m.group(1)], 1))
        x, n = NRE.subn(lambda m: NAMES[m.group(1)], x); c['name'] += n
        return x
    return x
for f in sorted(glob.glob(f'{src}/*.yaml')):
    b = os.path.basename(f)[:-5]; bb = b.replace('A_A', 'A&A').replace('Ap_SS', 'Ap&SS').replace('ARA_A', 'ARA&A')
    sur = {a.split(',')[0].strip() for a in AU.get(bb, [])}
    sur = {s for s in sur if len(s) >= 4}
    c = collections.Counter(); c['_log'] = []
    card = clean(yaml.safe_load(open(f)), sur, c)
    card = {'blind_id': bid(bb), **card}
    yaml.safe_dump(card, open(f'{out}/{bid(bb)}.yaml', 'w'), allow_unicode=True, sort_keys=False, width=1000)
    rows += [(bid(bb), bb, *r) for r in c.pop('_log')]
    cnt.update(c); per[bid(bb)] = dict(c)
with open(LOG, 'w', encoding='utf-8') as o:
    o.write('blind_id\tbibcode\tkind\toriginal\treplacement\tcount\n')
    for r in rows: o.write('\t'.join(map(str, r)) + '\n')
print(json.dumps({'cards': len(per), 'replaced': dict(cnt), 'cards_with_author': sum(1 for v in per.values() if v.get('author')),
                  'cards_with_name': sum(1 for v in per.values() if v.get('name')), 'no_author_list': sum(1 for f in glob.glob(f'{src}/*.yaml') if not AU.get(os.path.basename(f)[:-5].replace('A_A', 'A&A').replace('Ap_SS', 'Ap&SS').replace('ARA_A', 'ARA&A')))}, ensure_ascii=False))
