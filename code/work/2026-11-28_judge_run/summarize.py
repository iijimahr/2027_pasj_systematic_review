"""判定の本番の集計（doc/spec/judge.md 0.2）。
欠け・形式、分布、Sonnet–Codex の一致、再判定の再現性と順序の効果（5 節 1）、長さ（5 節 2）、言い当て（5 節 3）。
言い当ての採点: 筆頭著者の姓が正しい（論文の著者一覧の筆頭と一致）、著者のだれかに当たる、年が ±2 年以内。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-11-28_judge_run/summarize.py"""
import json, glob, os, yaml, collections, unicodedata
D = 'work/2026-11-28_judge_run'; R = 'search/raw/judge_run'
M = ['codex', 'sonnet']
CONF = ['very_low', 'low', 'moderate', 'high']; LV = ['none', 'minor', 'serious']
AX = ['method', 'indirectness', 'imprecision', 'coherence', 'alternatives', 'tuning']
G = json.load(open(f'{D}/groups.json'))
mp = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in list(open(f'{R}/map.tsv'))[1:]}
cards = {i: yaml.safe_load(open(f'{R}/cards/{i}.yaml')) for i in mp}
def load(m, pfx):
    out, errs = {}, []
    for n in [n for n in G if n.startswith(pfx)]:
        f = f'{D}/out/{m}/{n}.jsonl'
        if not os.path.exists(f): errs.append(f'{n}: なし'); continue
        for k, l in enumerate(open(f)):
            if not l.strip(): continue
            try: r = json.loads(l)
            except Exception: errs.append(f'{n}:{k + 1}'); continue
            r['_group'] = n; out[(r.get('blind_id'), r.get('claim')) if pfx != 'reid' else r.get('blind_id')] = r
    return out, errs
def kappa(a, b, k):
    n = len(a)
    if not n: return float('nan')
    w = lambda i, j: 1 - ((i - j) / (k - 1)) ** 2
    po = sum(w(x, y) for x, y in zip(a, b)) / n
    pa, pb = collections.Counter(a), collections.Counter(b)
    pe = sum(pa[i] * pb[j] * w(i, j) for i in range(k) for j in range(k)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')
def rank(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[s[j + 1]] == v[s[i]]: j += 1
        for k in range(i, j + 1): r[s[k]] = (i + j) / 2
        i = j + 1
    return r
def spearman(x, y):
    a, b = rank(x), rank(y); n = len(a); ma, mb = sum(a) / n, sum(b) / n
    c = sum((p - ma) * (q - mb) for p, q in zip(a, b)); return c / (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** .5
ci = lambda r: CONF.index(r['confidence']) if r.get('confidence') in CONF else None

exp = {(i, c['id']) for i in G and [x for n in G if n.startswith('main') for x in G[n]] for c in cards[i]['claims']}
J = {}
print('== 本番 ==')
for m in M:
    J[m], errs = load(m, 'main')
    bad = [k for k, r in J[m].items() if ci(r) is None or any((r.get(a) or [None])[0] not in LV for a in AX)]
    print(f'{m:7s} 主張 {len(set(J[m]) & exp)}/{len(exp)}  欠け {len(exp - set(J[m]))}  余分 {len(set(J[m]) - exp)}  誤り {errs[:5]}{"…" if len(errs) > 5 else ""}  値の誤り {len(bad)}')
print('確信度の分布:')
for m in M:
    c = collections.Counter(r.get('confidence') for r in J[m].values()); n = sum(c.values()) or 1
    print(f'  {m:7s} ' + '  '.join(f'{v}={c[v]}({c[v] / n:.0%})' for v in CONF))
for fld, vals in [('own_claim', ['yes', 'no']), ('basis', ['direct_obs', 'indirect_obs', 'simulation', 'theory', 'none']), ('tested', ['tested', 'partly', 'untested'])]:
    print(f'{fld}: ' + '   '.join(f'{m}: ' + ' '.join(f'{v}={sum(1 for r in J[m].values() if r.get(fld) == v)}' for v in vals) for m in M))
ks = [k for k in exp if k in J['codex'] and k in J['sonnet'] and ci(J['codex'][k]) is not None and ci(J['sonnet'][k]) is not None]
a = [ci(J['codex'][k]) for k in ks]; b = [ci(J['sonnet'][k]) for k in ks]
print(f'Codex–Sonnet: n={len(ks)} 確信度 κw={kappa(a, b, 4):.2f} 完全一致 {sum(p == q for p, q in zip(a, b)) / len(ks):.0%} 1 段以内 {sum(abs(p - q) <= 1 for p, q in zip(a, b)) / len(ks):.0%} 平均の差 {(sum(a) - sum(b)) / len(ks):+.2f}')
print(f'  own_claim 一致 {sum(J["codex"][k].get("own_claim") == J["sonnet"][k].get("own_claim") for k in ks) / len(ks):.0%}  tested κw={kappa([["untested", "partly", "tested"].index(J["codex"][k]["tested"]) for k in ks if J["codex"][k].get("tested") in ("untested", "partly", "tested") and J["sonnet"][k].get("tested") in ("untested", "partly", "tested")], [["untested", "partly", "tested"].index(J["sonnet"][k]["tested"]) for k in ks if J["codex"][k].get("tested") in ("untested", "partly", "tested") and J["sonnet"][k].get("tested") in ("untested", "partly", "tested")], 3):.2f}')
print('paper_type 別の確信度の平均（0〜3）:')
pt = lambda i: cards[i]['paper_type'][0]
for t in sorted({pt(i) for i in mp}):
    print(f'  {t:12s} ' + '  '.join(f'{m}={(lambda L: sum(L) / len(L) if L else float("nan"))([ci(r) for k, r in J[m].items() if k[0] in mp and pt(k[0]) == t and ci(r) is not None]):.2f}' for m in M) + f'  (主張 {sum(1 for k in exp if pt(k[0]) == t)})')
print('年代別の確信度の平均:')
dec = lambda i: '<2000' if int(mp[i][:4]) < 2000 else f'{int(mp[i][:4]) // 10 * 10}s'
for d in ['<2000', '2000s', '2010s', '2020s']:
    print(f'  {d:6s} ' + '  '.join(f'{m}={(lambda L: sum(L) / len(L) if L else float("nan"))([ci(r) for k, r in J[m].items() if k[0] in mp and dec(k[0]) == d and ci(r) is not None]):.2f}' for m in M))

print()
print('== 再判定（別の組・別の順） ==')
for m in M:
    RJ, errs = load(m, 'rej')
    ks = [k for k in RJ if k in J[m] and ci(RJ[k]) is not None and ci(J[m][k]) is not None]
    a = [ci(J[m][k]) for k in ks]; b = [ci(RJ[k]) for k in ks]
    print(f'{m:7s} n={len(ks)} 誤り {errs}  κw={kappa(a, b, 4):.2f} 完全一致 {sum(p == q for p, q in zip(a, b)) / max(1, len(ks)):.0%} 1 段以内 {sum(abs(p - q) <= 1 for p, q in zip(a, b)) / max(1, len(ks)):.0%} 平均の差（再 − 本） {(sum(b) - sum(a)) / max(1, len(ks)):+.2f}')
print('組の中の位置（1〜5 枚目）別の確信度の平均（本番）:')
pos = {i: n_i for n, L in G.items() if n.startswith('main') for n_i, i in enumerate(L)}
for m in M:
    print(f'  {m:7s} ' + '  '.join(f'{p + 1}:{(lambda L: sum(L) / len(L) if L else float("nan"))([ci(r) for k, r in J[m].items() if pos.get(k[0]) == p and ci(r) is not None]):.2f}' for p in range(5)))

print()
print('== 長さ（カードの語数と、カードの確信度の平均の順位相関） ==')
words = {i: len(yaml.safe_dump(cards[i]).split()) for i in mp}
for m in M:
    per = collections.defaultdict(list)
    for k, r in J[m].items():
        if k[0] in mp and ci(r) is not None: per[k[0]].append(ci(r))
    L = sorted(per); print(f'  {m:7s} n={len(L)} Spearman ρ={spearman([words[i] for i in L], [sum(per[i]) / len(per[i]) for i in L]):+.2f}')

print()
print('== 言い当て ==')
AU = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json']:
    for d in json.load(open(f))['docs']: AU[d['bibcode']] = [a.split(',')[0].strip() for a in d.get('author') or []]
nf = lambda s: unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower().strip()
ident = {}
for m in M:
    RI, errs = load(m, 'reid')
    want = [i for n in G if n.startswith('reid') for i in G[n]]
    hit1 = hitany = yr = 0; rows = []
    for i in want:
        r = RI.get(i)
        if not r: continue
        au = [nf(a) for a in AU.get(mp[i], [])]
        fa = nf(r.get('first_author'))
        h1 = bool(au) and fa not in ('', 'unknown') and fa == au[0]
        ha = h1 or any(nf(x) in au for x in [r.get('first_author')] + (r.get('authors') or []) if nf(x) not in ('', 'unknown'))
        y = r.get('year'); hy = isinstance(y, int) and abs(y - int(mp[i][:4])) <= 2
        hit1 += h1; hitany += ha; yr += hy; ident[(m, i)] = h1
        rows.append((int(mp[i][:4]) < 2010, h1, ha, hy, r.get('confidence')))
    n = len(rows)
    print(f'{m:7s} n={n}/{len(want)} 誤り {errs}  筆頭著者 {hit1}  著者のだれか {hitany}  年 ±2 {yr}')
    for old in (True, False):
        S = [x for x in rows if x[0] == old]
        print(f'    {"2010 年より前" if old else "2010 年以後"}: n={len(S)} 筆頭 {sum(x[1] for x in S)} だれか {sum(x[2] for x in S)} 年 {sum(x[3] for x in S)}')
    hit = [i for i in want if ident.get((m, i))]; miss = [i for i in want if (m, i) in ident and not ident[(m, i)]]
    mean = lambda L: (lambda V: sum(V) / len(V) if V else float('nan'))([ci(r) for k, r in J[m].items() if k[0] in L and ci(r) is not None])
    print(f'    当たったカードの確信度の平均 {mean(set(hit)):.2f}（{len(hit)} 枚）、外れたカード {mean(set(miss)):.2f}（{len(miss)} 枚）')
