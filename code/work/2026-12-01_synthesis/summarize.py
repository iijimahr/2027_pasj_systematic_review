"""内容による総合判断（out/<run>/<model>/<cell>.yaml、部分 __pK は除く）を集計し、規則による集約（main）と並べる。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_synthesis/summarize.py <run> <model>"""
import collections, csv, glob, os, re, sys
import yaml
RUN, M = sys.argv[1], sys.argv[2]
D = f'work/2026-12-01_synthesis/out/{RUN}/{M}'
BJ = {'footpoint': '根元', 'upper': '上空'}
main = {(r['arrow'], r['band']): r for r in csv.DictReader(open('work/2026-11-30_aggregate/out/cells_main.tsv'), delimiter='\t')}
rows = []
for f in sorted(glob.glob(f'{D}/*.yaml')):
    if re.search(r'__p\d+\.yaml$', f): continue
    a, b = os.path.basename(f)[:-5].split('__')
    y = yaml.safe_load(open(f))
    qs = {q['id']: q['question'] for q in y.get('sub_questions') or []}
    con = {c['sub_question']: c for c in y.get('conclusions') or []}
    def pick(key, default):
        for i, q in qs.items():
            if key in q.lower(): return con.get(i)
        return con.get(default)
    ex, su = pick('exist', 'Q1'), pick('suffic', 'Q2')
    sc = sum(1 for d in y.get('disagreements') or [] if d.get('relation') == 'same_context_conflict')
    m = main[(a, BJ[b])]
    rows.append({'arrow': a, 'band': b, 'rule_stage': m['stage'], 'S': m['S'], 'R': m['R'],
                 'exist': ex and ex['verdict'], 'exist_cert': ex and ex['evidence_certainty'], 'exist_self': ex and ex['self_confidence'],
                 'suff': su and su['verdict'], 'suff_cert': su and su['evidence_certainty'], 'suff_self': su and su['self_confidence'],
                 'n_q': len(qs), 'same_context': sc, 'n_disagree': len(y.get('disagreements') or [])})
os.makedirs(f'work/2026-12-01_synthesis/out/{RUN}', exist_ok=True)
with open(f'work/2026-12-01_synthesis/out/{RUN}/summary_{M}.tsv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
C = collections.Counter
print(len(rows), 'マス')
for k in ('exist', 'suff'):
    print(k, dict(C(r[k] for r in rows)), ' 確かさ', dict(C(r[k + '_cert'] for r in rows)), ' 自信', dict(C(r[k + '_self'] for r in rows)))
print('同じ文脈の対立のあるマス', sum(1 for r in rows if r['same_context']), ' 食い違いの和', sum(r['n_disagree'] for r in rows), ' うち同じ文脈', sum(r['same_context'] for r in rows))
print('\n規則の段階 × 十分性の判断:')
t = C((r['rule_stage'], r['suff']) for r in rows)
V = ['supported', 'depends_on_context', 'contested', 'refuted', 'insufficient_evidence']
print('  ' + ' '.join(f'{v[:10]:>11}' for v in V))
for st in ['強い支持', '支持あり', '支持・反証の併存', '反証あり', '検証不足']:
    print(f'  {st:10s}' + ' '.join(f'{t[(st, v)]:>11}' for v in V))
print('\n規則の段階 × 存在の判断:')
t = C((r['rule_stage'], r['exist']) for r in rows)
for st in ['強い支持', '支持あり', '支持・反証の併存', '反証あり', '検証不足']:
    print(f'  {st:10s}' + ' '.join(f'{t[(st, v)]:>11}' for v in V))
