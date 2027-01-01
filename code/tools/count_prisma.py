"""PRISMA のフロー図の件数を記録から数え、原稿の TeX のマクロに書き出す（doc/prisma/flow.md 2 節の流れ）。
入力（どれも search/raw か work/、トークン 0）:
  検索 search/raw/2026-11-24_union_v5.json・2026-11-26_widen_v6.json、選別 search/raw/screen_v07_final.json、
  層別の標本 search/raw/node_sample.tsv（rank < k）、入手できない論文 work/2026-11-27_node_sample/unavailable.tsv、
  主張と判定 tools/aggregate_arrows.py の CL、集約のマス work/2026-11-30_aggregate/out/cells_main.tsv、
  取得元 search/fetch_ledger.tsv、許可の段 search/license_tiers.tsv、
  主標本（2026-12-29 から、許可の段 1・2 だけ）search/raw/node_sample_license.tsv と work/2026-12-01_license_replace/excluded.tsv。
出力: manuscript/generated/counts.tex（\\newcommand の並び、原稿の本文と図で使う）。要約は標準出力。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I tools/count_prisma.py"""
import collections, csv, json, os, sys
sys.path.insert(0, 'tools'); sys.dont_write_bytecode = True
import aggregate_arrows as A

K = 10  # 標本の各層の本数（work/2026-11-27_node_sample/make_sample.py）
n = collections.OrderedDict()
def put(name, v, note):
    n[name] = (v, note); print(f'{name:28s} {v:>7}  {note}')

# 検索
v5 = len(json.load(open('search/raw/2026-11-24_union_v5.json'))['docs'])
v6 = len(json.load(open('search/raw/2026-11-26_widen_v6.json'))['docs'])
put('nSearchMain', v5, '検索 v5（機構の語を含む式の和）')
put('nSearchWiden', v6, '検索 v6（機構の語を含まない広げた式。v5 と 6 件が重なる）')
F = json.load(open('search/raw/screen_v07_final.json'))
ids = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}
put('nRecords', len(F), '選別した記録（v5 の全件 + v6 のうち選別したもの）')
# v5 と v6 の両方に入った論文（6 件）は別の id で 2 回選別された（後で気づいた。残す・落とすは 2 回とも同じ）。
# 数えるのは bibcode で 1 本にしてから（id の若い方を残す）。
first = {}
for i in sorted(F): first.setdefault(ids[i], i)
dup = len(F) - len(first)
put('nDuplicates', dup, '重複（v5 と v6 の両方に入り 2 回選別した。後で除いた）')
F = {i: F[i] for i in first.values()}
put('nScreened', len(F), '題と抄録で選別した論文（重複を除く、2 つの選別役、基準 0.7）')
# 選別
keep = {i for i, r in F.items() if r['A']['decision'] != 'exclude' or r['B']['decision'] != 'exclude'}
put('nScreenKept', len(keep), 'どちらかが残す')
put('nScreenExcl', len(F) - len(keep), '両方が落とす')
rc = collections.Counter()
for i, r in F.items():
    if i in keep: continue
    a, b = r['A'].get('reason'), r['B'].get('reason')
    rc[a if a == b else 'split'] += 1
for code, name in [('X3', 'nExclXthree'), ('X4', 'nExclXfour'), ('X7', 'nExclXseven'), ('X8', 'nExclXeight'), ('X5', 'nExclXfive'), ('split', 'nExclSplit')]:
    put(name, rc.get(code, 0), f'落とした理由 {code}（split = 2 つの選別役で理由が違う）')
inf = sum(1 for i in keep if F[i]['A'].get('inferred') or F[i]['B'].get('inferred'))
put('nKeptInferred', inf, '残すもののうち、どちらかが inferred（一歩の補い）')
# 標本
# node_sample.tsv は入手できない論文（unavailable.tsv）を層から除いた後の順位なので、その行を持たない。
# 層に入る論文 = node_sample.tsv の行 + 入手できない論文（どれも標本に選ばれた論文で、層に入る）。
S = [r for r in csv.DictReader(open('search/raw/node_sample.tsv'), delimiter='\t') if r['id'] in F]
U = list(csv.DictReader(open('work/2026-11-27_node_sample/unavailable.tsv'), delimiter='\t'))
kb = {ids[i] for i in keep}
assert all(u['bibcode'] in kb for u in U) and not {u['bibcode'] for u in U} & {r['bibcode'] for r in S}
put('nWithNode', len(S) + len(U), '2 つの振り分け役が共通の node か arrow を置いた（層に入る）')
put('nNoNode', len(keep) - len(S) - len(U), 'thermal energy 以外に共通の node も arrow も無く層に入らない')
smp = [r for r in S if int(r['rank']) < K]
put('nSought', len(smp) + len(U), f'全文の入手を試みた（標本 k = {K} と、入手できず入れ替えた論文）')
put('nNotRetrieved', len(U), '入手できない（入れ替えた）')
put('nNoSource', sum(1 for u in U if u['reason'].startswith('入手先なし')), 'うち入手先なし（購読のみ・スキャンだけ）')
put('nFetchFailed', sum(1 for u in U if u['reason'].startswith('取得に失敗')), 'うち取得に失敗')
put('nSampleRegistered', len(smp), '登録した標本（全文を入手、k = 10。2026-12-29 まで主標本）')
# 主標本（2026-12-29 から）: 許可の段 1・2（CC か arXiv）だけ。登録した標本の段 3・4 を除き、各層の次の順位の段 1・2 の論文に入れ替えた
# （doc/spec/fetch.md 7.1 節。結果を見た後の切り替え）。node_sample_license.tsv は unavailable.tsv と excluded.tsv の論文を除いた後の順位
reg = {r['bibcode'] for r in smp}
X = list(csv.DictReader(open('work/2026-12-01_license_replace/excluded.tsv'), delimiter='\t'))
xb = {x['bibcode'] for x in X}
SL = [r for r in csv.DictReader(open('search/raw/node_sample_license.tsv'), delimiter='\t') if r['id'] in F]
assert len(SL) + len(U) + len(xb - {u['bibcode'] for u in U}) == len(S) + len(U)
smp = [r for r in SL if int(r['rank']) < K]
sb = {r['bibcode'] for r in smp}
assert sb == A.SAMPLE
put('nLicRemoved', len(reg - sb), '登録した標本から除いた論文（段 3・4）')
put('nLicRemovedTierThree', sum(1 for x in X if x['reason'] == '登録した標本で段 3'), 'うち段 3（AAS の Free Access）')
put('nLicRemovedTierFour', sum(1 for x in X if x['reason'] == '登録した標本で段 4'), 'うち段 4（手持ちの写し・ARA&A）')
put('nLicSkipped', len(X) - len(reg - sb), '入れ替えの候補で飛ばした論文（取得に失敗・入手先なし・段 3・4）')
put('nLicAdded', len(sb - reg), '入れ替えで新しく入った論文')
put('nNotSampled', len(SL) - len(smp), '層に入るが標本に入らない（順位が k 以上）')
put('nSample', len(smp), '主標本（全文を入手、許可の段 1・2 だけ）')
# 取得元と、外部のモデルに全文を送ってよいかの許可の段（doc/license.md 5.4 節、tools/license_tiers.py）
led = [r for r in csv.DictReader(open('search/fetch_ledger.tsv'), delimiter='\t') if r['bibcode'] in sb]
assert len(led) == len(sb)
src = collections.Counter(r['source'] for r in led)
put('nSrcArxiv', src['arxiv'], '取得元 arXiv')
put('nSrcPublisher', src['ads'], '取得元 出版社の CC 版（ADS の転送）')
put('nSrcAuthor', src['author_copy'], '取得元 著者の手持ちの写し（CC の表示があるもの）')
tier = collections.Counter(A.TIER[b] for b in sb)
for t, name in [(1, 'nTierOne'), (2, 'nTierTwo'), (3, 'nTierThree'), (4, 'nTierFour')]:
    put(name, tier[t], f'許可の段 {t}（1 CC、2 arXiv の既定、3 AAS の Free Access、4 それ以外）')
yr = collections.Counter('pre1992' if int(b[:4]) < 1992 else ('pre2010' if int(b[:4]) < 2010 else 'from2010') for b in sb)
put('nSampleBeforeNineTwo', yr['pre1992'], '主標本のうち 1992 年より前')
put('nSampleNineTwoToZeroNine', yr['pre2010'], '主標本のうち 1992〜2009 年')
put('nSampleFromTen', yr['from2010'], '主標本のうち 2010 年以降')
# カードと判定
CL = A.CL
bibs = {c['bib'] for c in CL}
assert len(bibs) == len(smp), (len(bibs), len(smp))
put('nCards', len(bibs), '論証カード（Opus）')
put('nClaims', len(CL), '主張（2 つの判定役が全部を判定）')
s1 = [c for c in CL if c['type'] != 'review']
put('nClaimsReview', len(CL) - len(s1), '総説の主張（集約から除き、別に報告）')
put('nPapersReview', len(bibs) - len({c['bib'] for c in s1}), '総説の論文')
s2 = [c for c in s1 if c['stated'] != 'inferred']
put('nClaimsInferred', len(s1) - len(s2), 'stated = inferred（除く）')
s3 = [c for c in s2 if not all(c['own'][m] == 'no' for m in ('codex', 'sonnet'))]
put('nClaimsNotOwn', len(s2) - len(s3), '2 つの判定役が両方 own_claim = no（除く）')
s4 = [c for c in s3 if c['band'] and c['dir'] in ('support', 'refute') and c['arrows']]
put('nClaimsNeutral', len(s3) - len(s4), 'neutral・compare（段階には使わない）')
put('nClaimsUsed', len(s4), '集約に使う主張（support・refute）')
put('nClaimsSupport', sum(c['dir'] == 'support' for c in s4), 'うち support')
put('nClaimsRefute', sum(c['dir'] == 'refute' for c in s4), 'うち refute')
put('nPapersUsed', len({c['bib'] for c in s4}), '集約に使う論文')
cells = list(csv.DictReader(open('work/2026-11-30_aggregate/out/cells_main.tsv'), delimiter='\t'))
withc = [r for r in cells if int(r['lines']) > 0]
put('nCells', len(cells), 'arrow × 高さの帯のマス')
put('nCellsWithLines', len(withc), 'support か refute の系統があるマス')
put('nLinesSum', sum(int(r['lines']) for r in withc), '系統の数の和（マスごとに数える）')

key = lambda r: (r['arrow'], r['band'])
rm = {key(r): r['stage'] for r in A.run(A.VARIANTS['main'])}
ndiff = lambda v: sum(1 for r in A.run(A.VARIANTS[v]) if r['stage'] != rm[key(r)])
sens = [ndiff(v) for v in A.SENS]
put('nSensMin', min(sens), '事前登録の感度分析で main と段階が違うマスの数の最小')
put('nSensMax', max(sens), '同じく最大')
put('nLicOneDiff', ndiff('license_1'), '段 1（CC）だけに絞ると main と段階が違うマスの数')
put('nLicOnePapers', len({c['bib'] for c in CL if A.TIER.get(c['bib']) == 1}), '段 1（CC）の論文')
# 登録した 438 本で集約した場合との違い（切り替えの判断に使った比較。別案としては持たない）
cl, A.CL = A.CL, A.CL_REG
reg_st = {key(r): r['stage'] for r in A.run(A.VARIANTS['main'])}
A.CL = cl
put('nRegDiff', sum(1 for k, v in rm.items() if v != reg_st[k]), '登録した 438 本の集約と段階が違うマスの数')
put('nRegStrongLost', sum(1 for k, v in reg_st.items() if v == '強い支持' and rm[k] != '強い支持'), '登録した 438 本で強い支持、主標本で強い支持でないマス')
put('nRegStrongGained', sum(1 for k, v in reg_st.items() if v != '強い支持' and rm[k] == '強い支持'), '主標本で新しく強い支持になったマス')

os.makedirs('manuscript/generated', exist_ok=True)
with open('manuscript/generated/counts.tex', 'w') as f:
    f.write('% tools/count_prisma.py が作る（手で直さない）。\n')
    for k, (v, note) in n.items():
        f.write(f'\\newcommand{{\\{k}}}{{{format(v, ",").replace(",", "{,}")}}}% {note}\n')
