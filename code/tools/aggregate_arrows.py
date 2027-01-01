"""arrow ごとの証拠の集約（doc/spec/aggregate.md 0.3 の 1〜6 節を機械的に当てる）。
入力: 判定（work/2026-11-28_judge_run/out/{codex,sonnet}/main_*.jsonl と work/2026-12-01_license_replace/out/{codex,sonnet}/main_*.jsonl）、
      目隠し ID と bibcode の対応（search/raw/judge_run/map.tsv、search/raw/judge_license/map.tsv）、
      元のカード（work/2026-11-27_card_run/out/opus/、work/2026-12-01_license_replace/out/opus/）、
      主標本 393 本（search/raw/node_sample_license.tsv の順位 < 10、許可の段 1・2 だけ。2026-12-29 から）、
      著者（search/raw の SciX の記録）、arrow の一覧（doc/mechanism/categories.toml）。
出力: <出力 dir>/cells_<別案>.tsv（arrow × 高さの帯ごとの段階と数）、summary.txt は標準出力。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I tools/aggregate_arrows.py <出力 dir>（import すると run() と CL などが使える）
実装の細部（仕様に書いていないところ）:
- 主張の process に arrow が複数あれば、それぞれの arrow に数える。高さの帯: scope.height に "1" か "2" があれば根元、"3a"・"3b"・"4" だけなら上空。
- St・Rt: その系統に、有力（閾値以上）かつ検証あり（tested か partly）の主張が 1 つでもあれば数える。
- 系統の代表（最良の確信度の報告用）: 確信度が最大の主張。"""
import json, glob, os, sys, csv, tomllib, collections, yaml
J = 'work/2026-11-28_judge_run'
CONF = {'very_low': 0, 'low': 1, 'moderate': 2, 'high': 3}
TST = {'untested': 0, 'partly': 1, 'tested': 2}
STAGES = ['強い支持', '支持あり', '支持・反証の併存', '反証あり', '強い反証', '検証不足']
ARROWS = [a['id'] for a in tomllib.load(open('doc/mechanism/categories.toml', 'rb'))['arrow']]
BANDS = ['根元', '上空']
mp = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in list(open('search/raw/judge_run/map.tsv'))[1:]}
und = lambda b: b.replace('&', '_')
AU = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json']:
    for d in json.load(open(f))['docs']: AU[d['bibcode']] = [a.split(',')[0].strip().lower() for a in d.get('author') or []]
JD = {}
for m in ['codex', 'sonnet']:
    JD[m] = {}
    for f in glob.glob(f'{J}/out/{m}/main_*.jsonl'):
        for l in open(f):
            if l.strip(): r = json.loads(l); JD[m][(r['blind_id'], r['claim'])] = r
# 主張の表
def load_claims(mp, card_dir, jd, out, cards=None):
    for bid, bib in mp.items():
        card = yaml.safe_load(open(f'{card_dir}/{und(bib)}.yaml'))
        for c in card.get('claims') or []:
            if cards is not None: cards[(bib, c['id'])] = c
            k = (bid, c['id']); a, b = jd['codex'].get(k), jd['sonnet'].get(k)
            if not a or not b: print('判定の欠け', k); continue
            h = set(map(str, (c.get('scope') or {}).get('height') or []))
            band = '根元' if h & {'1', '2'} else ('上空' if h & {'3a', '3b', '4'} else None)
            out.append({'bib': bib, 'year': int(bib[:4]), 'type': (card.get('paper_type') or ['?'])[0], 'claim': c['id'],
                        'arrows': sorted({p.get('arrow') for p in c.get('process') or [] if p.get('arrow')}), 'band': band,
                        'stated': c.get('stated'), 'dir': c.get('direction'),
                        'c': {m: CONF[r['confidence']] for m, r in (('codex', a), ('sonnet', b))},
                        't': {m: TST.get(r.get('tested'), 0) for m, r in (('codex', a), ('sonnet', b))},
                        'own': {m: r.get('own_claim') for m, r in (('codex', a), ('sonnet', b))}})
# 主標本（2026-12-29 から）: 許可の段 1・2（CC か arXiv）だけの 393 本（doc/spec/fetch.md 7.1 節）。
# 登録した 438 本（judge_run）のうち 393 本に残る 340 本と、入れ替えで入った 53 本（license_replace）を合わせる。
# 結果を見た後に登録した標本から切り替えた（逸脱、doc/spec/fetch.md 7.1 節に記録）。
CL_REG = []; CARDS_REG = {}   # 登録した 438 本（比較の参照だけ。集約の main には使わない）
load_claims(mp, 'work/2026-11-27_card_run/out/opus', JD, CL_REG, CARDS_REG)
LR = 'work/2026-12-01_license_replace'
mpx = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in list(open('search/raw/judge_license/map.tsv'))[1:]}
jdx = {m: {} for m in ('codex', 'sonnet')}
for m in jdx:
    for f in glob.glob(f'{LR}/out/{m}/main_*.jsonl'):
        for l in open(f):
            if l.strip(): r = json.loads(l); jdx[m][(r['blind_id'], r['claim'])] = r
CLX = []; CARDSX = {}
load_claims(mpx, f'{LR}/out/opus', jdx, CLX, CARDSX)
SAMPLE = {r['bibcode'] for r in csv.DictReader(open('search/raw/node_sample_license.tsv'), delimiter='\t') if int(r['rank']) < 10}
assert len(SAMPLE) == 393, len(SAMPLE)
assert not set(mp) & set(mpx), '目隠し ID の重複'
for m in JD: JD[m].update(jdx[m])   # 目隠し ID は重ならない
CL = [c for c in CL_REG + CLX if c['bib'] in SAMPLE]
CARDS = {k: v for k, v in {**CARDS_REG, **CARDSX}.items() if k[0] in SAMPLE}   # CARDS: (bibcode, 主張 id) → カードの主張（探索で使う）
assert len({c['bib'] for c in CL} | {k[0] for k in CARDS}) == 393
# bibcode → 目隠し ID、元のカードの置き場、目隠しのカードの置き場（下流のスクリプト用）
B2K = {**{b: k for k, b in mp.items()}, **{b: k for k, b in mpx.items()}}
B2K = {b: k for b, k in B2K.items() if b in SAMPLE}
CARD_DIR = {b: (f'{LR}/out/opus' if b in mpx.values() else 'work/2026-11-27_card_run/out/opus') for b in SAMPLE}
BLIND_DIR = {b: ('search/raw/judge_license/cards' if b in mpx.values() else 'search/raw/judge_run/cards') for b in SAMPLE}

BASE = dict(conf='mean', models=('codex', 'sonnet'), inferred=False, own='both_no', indep='any_author', thr=1.5, strong=2, decisive=2.5,
            types='no_review', years=None, tiers=None)
# 全文を外部のモデルに送ってよいかの許可の段（doc/license.md 5.4 節、tools/license_tiers.py）。事後の感度分析で、事前登録の外
TIER = {r['bibcode']: int(r['tier']) for r in csv.DictReader(open('search/license_tiers.tsv'), delimiter='\t')} if os.path.exists('search/license_tiers.tsv') else {}
VARIANTS = {
    'main': {},
    'model_codex': dict(models=('codex',)), 'model_sonnet': dict(models=('sonnet',)),
    'conf_min': dict(conf='min'), 'with_inferred': dict(inferred=True), 'own_either_no': dict(own='either_no'),
    'indep_first_author': dict(indep='first_author'), 'thr_1.0': dict(thr=1.0), 'thr_2.0': dict(thr=2.0),
    'strong_1': dict(strong=1), 'strong_3': dict(strong=3), 'decisive_2.0': dict(decisive=2.0),
    'review_only': dict(types='review_only'), 'before_2010': dict(years=(0, 2009)), 'from_2010': dict(years=(2010, 9999)),
}
# 主標本が段 1・2 だけになったので、残す別案は段 1（CC）だけ（2026-12-29、著者）。license_12・license_123・license_replaced は main と同じになるので消した
if TIER:
    VARIANTS.update({'license_1': dict(tiers={1})})
LICENSE = [v for v in VARIANTS if v.startswith('license_')]
SENS = ['model_codex', 'model_sonnet', 'conf_min', 'with_inferred', 'own_either_no', 'indep_first_author', 'thr_1.0', 'thr_2.0', 'strong_1', 'strong_3', 'decisive_2.0']

def lines_of(bibs, indep):
    """そのマスの論文だけで、著者の共有のつながりをたどって系統に分ける"""
    bibs = sorted(bibs); par = {b: b for b in bibs}
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    key = {b: (set(AU.get(b, [])) if indep == 'any_author' else set(AU.get(b, [])[:1])) or {b} for b in bibs}
    owner = {}
    for b in bibs:
        for a in key[b]:
            if a in owner: par[f(b)] = f(owner[a])
            else: owner[a] = b
    g = collections.defaultdict(list)
    for b in bibs: g[f(b)].append(b)
    return list(g.values())

def run(o):
    P = {**BASE, **o}; ms = P['models']
    rows = []
    def ok(c):
        if c['band'] is None: return False
        if P['types'] == 'no_review' and c['type'] == 'review': return False
        if P['types'] == 'review_only' and c['type'] != 'review': return False
        if P['years'] and not (P['years'][0] <= c['year'] <= P['years'][1]): return False
        if P['tiers'] and TIER.get(c['bib']) not in P['tiers']: return False
        if not P['inferred'] and c['stated'] == 'inferred': return False
        no = [c['own'][m] == 'no' for m in ms]
        if (all(no) if P['own'] == 'both_no' else any(no)): return False
        return True
    cv = lambda c: (sum(c['c'][m] for m in ms) / len(ms)) if P['conf'] == 'mean' else min(c['c'][m] for m in ms)
    tv = lambda c: min(c['t'][m] for m in ms)
    use = [c for c in CL if ok(c)]
    for a in ARROWS:
        for band in BANDS:
            cs = [c for c in use if a in c['arrows'] and c['band'] == band]
            sr = [c for c in cs if c['dir'] in ('support', 'refute')]
            ncompare = sum(1 for c in cs if c['dir'] == 'compare')
            L = lines_of({c['bib'] for c in sr}, P['indep']) if sr else []
            S = St = R = Rt = 0; dec = False; best = {'support': None, 'refute': None}
            for line in L:
                ls = set(line)
                for d in ('support', 'refute'):
                    x = [c for c in sr if c['bib'] in ls and c['dir'] == d]
                    if not x: continue
                    mx = max(cv(c) for c in x)
                    best[d] = mx if best[d] is None else max(best[d], mx)
                    strong = [c for c in x if cv(c) >= P['thr']]
                    if strong:
                        tested = any(tv(c) >= 1 for c in strong)
                        if d == 'support': S += 1; St += tested
                        else: R += 1; Rt += tested
                    if d == 'refute' and any(cv(c) >= P['decisive'] and tv(c) == 2 for c in x): dec = True
            sub = ''
            if (Rt >= 2 or dec) and S == 0: st = '強い反証'
            elif S >= 1 and R >= 1: st = '支持・反証の併存'; sub = '決定的な反証あり' if dec else ''
            elif St >= P['strong'] and R == 0: st = '強い支持'
            elif St >= 1 and R == 0: st = '支持あり'
            elif R >= 1 and S == 0: st = '反証あり'
            else:
                st = '検証不足'
                sub = '主張なし' if not sr else ('有力な主張なし' if S == 0 and R == 0 and not any(cv(c) >= P['thr'] for c in sr) else '有力だが未検証')
            rows.append({'arrow': a, 'band': band, 'stage': st, 'sub': sub, 'S': S, 'St': St, 'R': R, 'Rt': Rt,
                         'lines': len(L), 'papers': len({c['bib'] for c in sr}), 'claims': len(sr), 'compare': ncompare,
                         'best_support': '' if best['support'] is None else f"{best['support']:.1f}",
                         'best_refute': '' if best['refute'] is None else f"{best['refute']:.1f}"})
    return rows

if __name__ == '__main__':
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    R = {}
    for v, o in VARIANTS.items():
        R[v] = run(o)
        with open(f'{OUT}/cells_{v}.tsv', 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(R[v][0]), delimiter='\t'); w.writeheader(); w.writerows(R[v])
    key = lambda r: (r['arrow'], r['band'])
    main = {key(r): r for r in R['main']}
    print(f'主張 {len(CL)}（高さの帯なし {sum(1 for c in CL if c["band"] is None)}）、論文 {len({c["bib"] for c in CL})}')
    for band in BANDS:
        c = collections.Counter(r['stage'] for r in R['main'] if r['band'] == band)
        s = collections.Counter(r['sub'] for r in R['main'] if r['band'] == band and r['stage'] == '検証不足')
        print(f'[{band}] ' + '  '.join(f'{x}={c[x]}' for x in STAGES) + '   検証不足の内訳: ' + ', '.join(f'{k}={v}' for k, v in s.items()))
    print()
    print('感度分析（main と段階が違うマスの数、根元/上空）:')
    stab = collections.Counter()
    for v in SENS:
        d = [k for k in main if {key(r): r for r in R[v]}[k]['stage'] != main[k]['stage']]
        for k in main:
            if k not in d: stab[k] += 1
        print(f'  {v:20s} {sum(1 for k in d if k[1] == "根元"):3d} / {sum(1 for k in d if k[1] == "上空"):3d}  ' + ', '.join(f'{k[0]}[{k[1]}]' for k in d[:6]) + (' …' if len(d) > 6 else ''))
    if LICENSE:
        print()
        print('許可の段で絞った集約（事後、doc/license.md 5.4 節。main と段階が違うマスの数、根元/上空）:')
        nb = lambda o: len({c['bib'] for c in CL if TIER.get(c['bib']) in o['tiers']})
        for v in LICENSE:
            d = [k for k in main if {key(r): r for r in R[v]}[k]['stage'] != main[k]['stage']]
            print(f'  {v:20s} 論文 {nb(VARIANTS[v]):3d}  {sum(1 for k in d if k[1] == "根元"):3d} / {sum(1 for k in d if k[1] == "上空"):3d}  ' + ', '.join(f'{k[0]}[{k[1]}]:{main[k]["stage"]}→{ {key(r): r for r in R[v]}[k]["stage"]}' for k in d[:8]) + (' …' if len(d) > 8 else ''))
    with open(f'{OUT}/stability.tsv', 'w') as f:
        f.write('arrow\tband\tstage\tstable_fraction\n')
        for k in sorted(main): f.write(f'{k[0]}\t{k[1]}\t{main[k]["stage"]}\t{stab[k] / len(SENS):.2f}\n')
    print()
    print('main（根元の帯、主張のあるマス）:')
    for r in sorted(R['main'], key=lambda r: (r['band'] != '根元', STAGES.index(r['stage']), r['arrow'])):
        if r['claims'] == 0: continue
        print(f"  [{r['band']}] {r['arrow']:28s} {r['stage']}{('（' + r['sub'] + '）') if r['sub'] else ''}  S={r['S']} St={r['St']} R={r['R']} Rt={r['Rt']} 系統={r['lines']} 論文={r['papers']} 主張={r['claims']} compare={r['compare']} 最良 支持={r['best_support']} 反証={r['best_refute']} 安定={stab[key(r)] / len(SENS):.2f}")
