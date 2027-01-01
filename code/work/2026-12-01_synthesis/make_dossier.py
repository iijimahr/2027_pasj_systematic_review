"""内容による総合判断（事後の分析）の入力: arrow × 高さの帯のマスごとの証拠の束（dossier）を作る。
- 主張は main の集約と同じ選び方（tools/aggregate_arrows.py の main の ok と同じ: 総説を除く、inferred を除く、2 判定役が両方 own_claim = no を除く）。
  向きは support・refute・compare・neutral のすべて（内容で読むので neutral と compare も渡す）。
- 主張ごとに: 目隠しのカードの主張（process・scope・statement・hedge・quantitative）、その主張に reasoning でつながる evidence（240 字まで）、
  2 つの判定役の判定（basis・confidence・tested・none でない懸念の段階・理由）、系統の id（同じ系統 = 著者を共有、独立でない）。
  判定役の出力は main_*.jsonl だけを読む（reid は論文の言い当てを含むので読まない）。
- 論文は目隠しの id（K…）だけで示す。年・著者・bibcode・quote は入れない。
- 主標本は 393 本（2026-12-29 から、tools/aggregate_arrows.py の CL）。目隠しのカードは A.BLIND_DIR、判定は A.JD（main_*.jsonl だけ）。
出力: <出力 dir>/<arrow>__<band>.yaml（band は footpoint か upper）と sizes.tsv（主張の数、文字数）。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_synthesis/make_dossier.py <出力 dir> [--shuffle <seed>] [--drop <bibcode>...]"""
import csv, json, os, random, sys, collections
import yaml
sys.path.insert(0, 'tools'); sys.dont_write_bytecode = True
import aggregate_arrows as A
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
args = sys.argv[2:]
seed = args[args.index('--shuffle') + 1] if '--shuffle' in args else None
drop = set(args[args.index('--drop') + 1:]) if '--drop' in args else set()
BEN = {'根元': 'footpoint', '上空': 'upper'}
# 主標本 393 本（2026-12-29 から）: 目隠し ID・目隠しのカード・判定は judge_run（共通の 340 本）と judge_license（新しく入った 53 本）を合わせる
B2K = A.B2K
CARD = {}
def card(b):
    if b not in CARD: CARD[b] = yaml.safe_load(open(f"{A.BLIND_DIR[b]}/{B2K[b]}.yaml"))
    return CARD[b]
# 判定は main_*.jsonl だけ（A.JD。reid（言い当て）と rej は読まない。言い当ては論文の特定を含む）
JD = {(k[0], k[1], m): r for m in ('sonnet', 'codex') for k, r in A.JD[m].items()}
use = [c for c in A.CL if c['type'] != 'review' and c['stated'] != 'inferred' and not all(c['own'][m] == 'no' for m in ('codex', 'sonnet')) and c['bib'] not in drop]
cut = lambda t, n=240: t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + ' …'
sizes = []
for a in A.ARROWS:
    for band in A.BANDS:
        cs = [c for c in use if a in c['arrows'] and c['band'] == band]
        if not cs: continue
        L = A.lines_of({c['bib'] for c in cs}, 'any_author')
        line = {b: f'L{i + 1}' for i, g in enumerate(L) for b in g}
        papers = collections.OrderedDict()
        for c in cs: papers.setdefault(c['bib'], []).append(c)
        order = list(papers)
        if seed: random.Random(f'{seed}-{a}-{band}').shuffle(order)
        items = []
        for b in order:
            y = card(b); K = B2K[b]
            ev = {e['id']: e for k in ('evidence', 'premises', 'assumptions') for e in (y.get(k) or [])}
            pc = []
            for c in papers[b]:
                cl = next(x for x in y['claims'] if x['id'] == c['claim'])
                links = sorted({i for r in (y.get('reasoning') or []) if r.get('to') == c['claim'] for i in (r.get('from') or []) if i in ev})
                jd = {}
                for m in ('sonnet', 'codex'):
                    r = JD.get((K, c['claim'], m))
                    if r:
                        jd[m] = {k: r[k] for k in ('basis', 'confidence', 'tested') if k in r}
                        jd[m]['concerns'] = {k: r[k][0] for k in ('method', 'indirectness', 'imprecision', 'coherence', 'alternatives', 'tuning') if k in r and r[k][0] != 'none'}
                        jd[m]['reason'] = r.get('reason', '')
                pc.append({'claim_id': f"{K}:{c['claim']}", 'direction': cl['direction'], 'process': cl['process'], 'scope': cl.get('scope'),
                           'hedge': cl.get('hedge'), 'quantitative': cl.get('quantitative'), 'statement': cl['statement'],
                           'support_items': [cut(ev[i].get('statement', '')) for i in links if i.startswith('E')],
                           'judges': jd})
            items.append({'paper': K, 'line': line[b], 'paper_type': y.get('paper_type'), 'claims': pc})
        d = {'arrow': a, 'band': BEN[band], 'n_papers': len(papers), 'n_lines': len(L), 'papers': items}
        s = yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200)
        open(f'{OUT}/{a}__{BEN[band]}.yaml', 'w').write(s)
        sizes.append((a, BEN[band], len(cs), len(papers), len(s)))
with open(f'{OUT}/sizes.tsv', 'w') as f:
    f.write('arrow\tband\tclaims\tpapers\tchars\n')
    for r in sizes: f.write('\t'.join(map(str, r)) + '\n')
print(len(sizes), 'マス', sum(r[4] for r in sizes), '文字', '最大', max(sizes, key=lambda r: r[4]))
