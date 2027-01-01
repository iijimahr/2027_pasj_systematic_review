"""D0（事前知識の基準線、plan.md D0、イシュー 0017）の組。論文を与えずに、arrow × 高さの帯ごとの証拠の状態をモデルに付けさせる。
状態の定義は集約（doc/spec/aggregate.md 6.2 節）の 6 段階と同じ。モデルごとに 3 回、arrow の順を決まった乱数で変える。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-11-30_d0/make_jobs.py <プロンプトの出力 dir> <tmp の dir>"""
import tomllib, random, os, sys, shutil, json
P, TMP = sys.argv[1:3]; D = 'work/2026-11-30_d0'
for d in (P, f'{D}/out'): os.makedirs(d, exist_ok=True)
A = [a['id'] for a in tomllib.load(open('doc/mechanism/categories.toml', 'rb'))['arrow']]
V = os.path.abspath('work/2026-11-27_card_run/vocab.md'); t = open(f'{D}/prompt.md').read(); jobs = []
for rep in range(3):
    order = A[:]; random.Random(f'd0-{rep}').shuffle(order)
    for m in ['sonnet', 'opus', 'codex']:
        n = f'{m}_r{rep}'; os.makedirs(f'{D}/out/{m}', exist_ok=True)
        if m == 'codex':
            cd = f'{TMP}/codex/{n}'; os.makedirs(f'{cd}/tmp', exist_ok=True); shutil.copy(V, f'{cd}/vocab.md')
            open(f'{cd}/prompt.md', 'w').write(t.replace('{VOCAB}', './vocab.md').replace('{ARROWS}', ', '.join(order)).replace('{OUT}', f'./r{rep}.jsonl').replace('{TMP}', './tmp'))
        else:
            open(f'{P}/{n}.md', 'w').write(t.replace('{VOCAB}', V).replace('{ARROWS}', ', '.join(order)).replace('{OUT}', os.path.abspath(f'{D}/out/{m}/r{rep}.jsonl')).replace('{TMP}', f'{TMP}/{n}'))
            jobs.append(n)
print(json.dumps(jobs))
