"""判定の本番の組分け（doc/spec/judge.md 0.2）。
- 本番: 目隠し版のカード全部を決まった乱数で混ぜ、5 枚ずつの組（main_NN）。どのモデルにも同じ組を渡す。
- 再判定（5 節 1）: 1 割（44 枚）を別の乱数で選び、別の組・別の順で（rej_NN）。
- 言い当て（5 節 3）: 2010 年より前と後から 25 枚ずつ、10 枚ずつの組（reid_NN）。
目隠し版のカード・目隠し ID と bibcode の対応は search/raw/judge_run/（追跡しない）。追跡するのは目隠し ID と組の一覧だけ。
Codex の組は、カード・vocab・プロンプトだけを置いた dir（<tmp>/codex/<組>/）で動かす。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-11-28_judge_run/make_jobs.py <目隠し版のカードの dir> <プロンプトの出力 dir> <tmp の dir>"""
import glob, os, random, shutil, sys, json, hmac, hashlib
BL, P, TMP = sys.argv[1:4]
D = 'work/2026-11-28_judge_run'; R = os.path.abspath('search/raw/judge_run')
for d in (f'{R}/cards', P): os.makedirs(d, exist_ok=True)
KEY = open(os.path.expanduser('~/.config/review_blind/key')).read().strip().encode()
bid = lambda b: 'K' + hmac.new(KEY, b.encode(), hashlib.sha256).hexdigest()[:10]
fix = lambda b: b.replace('A_A', 'A&A').replace('Ap_SS', 'Ap&SS').replace('ARA_A', 'ARA&A')
bibs = [fix(os.path.basename(f)[:-5]) for f in sorted(glob.glob('work/2026-11-27_card_run/out/opus/*.yaml'))]
ids = {bid(b): b for b in bibs}
assert len(ids) == len(bibs) and all(os.path.exists(f'{BL}/{i}.yaml') for i in ids)
for i in ids: shutil.copy(f'{BL}/{i}.yaml', f'{R}/cards/{i}.yaml')
V = os.path.abspath('work/2026-11-27_card_run/vocab.md'); shutil.copy(V, f'{R}/vocab.md')
order = sorted(ids); random.Random('judge-main-20261128').shuffle(order)
groups = {f'main_{g // 5:02d}': order[g:g + 5] for g in range(0, len(order), 5)}
rej = sorted(ids); r2 = random.Random('judge-rejudge-20261128'); rej = r2.sample(rej, 44); r2.shuffle(rej)
groups.update({f'rej_{g // 5:02d}': rej[g:g + 5] for g in range(0, len(rej), 5)})
old = sorted(i for i in ids if int(ids[i][:4]) < 2010); new = sorted(i for i in ids if int(ids[i][:4]) >= 2010)
r3 = random.Random('judge-reid-20261128'); reid = r3.sample(old, 25) + r3.sample(new, 25); r3.shuffle(reid)
groups.update({f'reid_{g // 10:02d}': reid[g:g + 10] for g in range(0, len(reid), 10)})
with open(f'{R}/map.tsv', 'w') as o:
    o.write('blind_id\tbibcode\n')
    for i in sorted(ids): o.write(f'{i}\t{ids[i]}\n')
json.dump(groups, open(f'{D}/groups.json', 'w'), indent=0)
T = {'main': open(f'{D}/prompt.md').read(), 'rej': open(f'{D}/prompt.md').read(), 'reid': open(f'{D}/prompt_reid.md').read()}
jobs = []
for n, L in groups.items():
    t = T[n.split('_')[0]]
    for m in ['sonnet']:
        os.makedirs(f'{D}/out/{m}', exist_ok=True)
        open(f'{P}/{m}_{n}.md', 'w').write(t.replace('{CARDS}', ', '.join(f'{R}/cards/{i}.yaml' for i in L)).replace('{VOCAB}', f'{R}/vocab.md')
            .replace('{OUT}', os.path.abspath(f'{D}/out/{m}/{n}.jsonl')).replace('{TMP}', f'{TMP}/{m}_{n}'))
        jobs.append(f'{m}_{n}')
    cd = f'{TMP}/codex/{n}'; os.makedirs(f'{cd}/tmp', exist_ok=True)
    for i in L: shutil.copy(f'{BL}/{i}.yaml', f'{cd}/{i}.yaml')
    shutil.copy(V, f'{cd}/vocab.md')
    open(f'{cd}/prompt.md', 'w').write(t.replace('{CARDS}', ', '.join(f'./{i}.yaml' for i in L)).replace('{VOCAB}', './vocab.md')
        .replace('{OUT}', f'./{n}.jsonl').replace('{TMP}', './tmp'))
print(len(jobs), sum(n.startswith('main') for n in groups), sum(n.startswith('rej') for n in groups), sum(n.startswith('reid') for n in groups))
