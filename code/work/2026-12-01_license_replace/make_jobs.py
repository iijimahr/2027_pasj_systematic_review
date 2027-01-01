"""入れ替えで新しく入った論文（new_papers.tsv）のカードと判定の指示を作る（doc/spec/fetch.md 7.1 節の 4）。
本番と同じ指示・語彙・組の大きさ・モデルにする。
- cards: 本番の work/2026-11-27_card_run/prompt.md と vocab.md。Opus だけ（Sonnet の突き合わせの部分標本は作らない）。
  組は本番と同じ乱数の塩（20261127-card）で並べ、1 組 3 本（語数の和が 45000 を超えるなら減らす）。出力は out/opus/。
- judge: 本番の work/2026-11-28_judge_run/prompt.md。目隠し ID は本番と同じ鍵。5 枚ずつの組（乱数の塩 judge-main-20261201-license）。
  Sonnet の指示と、Codex 用の dir（カード・vocab・プロンプトだけ）を作る。再判定と言い当ては行わない。
  目隠し ID と bibcode の対応は search/raw/judge_license/map.tsv（追跡しない）。
使い方（リポジトリの根で）:
  python3 -I work/2026-12-01_license_replace/make_jobs.py cards <本文の dir> <プロンプトの出力 dir>
  ~/.local/venvs/pdf/bin/python -I tools/card_blind.py work/2026-12-01_license_replace/out/opus <目隠し版の dir> search/raw/blind/blind_log_license.tsv
  python3 -I work/2026-12-01_license_replace/make_jobs.py judge <目隠し版の dir> <プロンプトの出力 dir> <tmp の dir>
"""
import csv
import hashlib
import hmac
import json
import os
import random
import shutil
import sys

D = 'work/2026-12-01_license_replace'
NEW = [r['bibcode'] for r in csv.DictReader(open(f'{D}/new_papers.tsv'), delimiter='\t')]
und = lambda b: b.replace('&', '_')
mode = sys.argv[1]

if mode == 'cards':
    txt, P = map(os.path.abspath, sys.argv[2:4])
    os.makedirs(P, exist_ok=True)
    os.makedirs(f'{D}/out/opus', exist_ok=True)
    h = lambda x: hashlib.sha256(f'20261127-card-{x}'.encode()).hexdigest()
    words = lambda x: len(open(f'{txt}/{und(x)}.txt', errors='ignore').read().split())
    groups, cur, w = [], [], 0
    for x in sorted(NEW, key=h):
        n = words(x)
        if cur and (len(cur) == 3 or w + n > 45000):
            groups.append(cur); cur, w = [], 0
        cur.append(x); w += n
    if cur:
        groups.append(cur)
    T = open('work/2026-11-27_card_run/prompt.md').read()
    V = os.path.abspath('work/2026-11-27_card_run/vocab.md')
    for i, g in enumerate(groups):
        jobs = '\n'.join(f'{j + 1}. bibcode {x}: text {txt}/{und(x)}.txt -> write card to {os.path.abspath(f"{D}/out/opus/{und(x)}.yaml")}' for j, x in enumerate(g))
        open(f'{P}/opus_{i:03d}.md', 'w').write(T.replace('{JOBS}', '\n' + jobs).replace('{VOCAB}', V))
    json.dump({f'opus_{i:03d}': g for i, g in enumerate(groups)}, open(f'{D}/card_groups.json', 'w'), indent=0)
    print(len(groups), '組', sum(map(len, groups)), '本')

elif mode == 'judge':
    BL, P, TMP = map(os.path.abspath, sys.argv[2:5])
    R = os.path.abspath('search/raw/judge_license')
    for d in (f'{R}/cards', P, f'{D}/out/sonnet', f'{D}/out/codex'):
        os.makedirs(d, exist_ok=True)
    KEY = open(os.path.expanduser('~/.config/review_blind/key')).read().strip().encode()
    bid = lambda b: 'K' + hmac.new(KEY, b.encode(), hashlib.sha256).hexdigest()[:10]
    ids = {bid(b): b for b in NEW}
    assert len(ids) == len(NEW) and all(os.path.exists(f'{BL}/{i}.yaml') for i in ids)
    for i in ids:
        shutil.copy(f'{BL}/{i}.yaml', f'{R}/cards/{i}.yaml')
    V = os.path.abspath('work/2026-11-27_card_run/vocab.md')
    shutil.copy(V, f'{R}/vocab.md')
    order = sorted(ids)
    random.Random('judge-main-20261201-license').shuffle(order)
    groups = {f'main_{g // 5:02d}': order[g:g + 5] for g in range(0, len(order), 5)}
    with open(f'{R}/map.tsv', 'w') as o:
        o.write('blind_id\tbibcode\n')
        for i in sorted(ids):
            o.write(f'{i}\t{ids[i]}\n')
    json.dump(groups, open(f'{D}/judge_groups.json', 'w'), indent=0)
    T = open('work/2026-11-28_judge_run/prompt.md').read()
    for n, L in groups.items():
        open(f'{P}/sonnet_{n}.md', 'w').write(T.replace('{CARDS}', ', '.join(f'{R}/cards/{i}.yaml' for i in L)).replace('{VOCAB}', f'{R}/vocab.md')
                                              .replace('{OUT}', os.path.abspath(f'{D}/out/sonnet/{n}.jsonl')).replace('{TMP}', f'{TMP}/sonnet_{n}'))
        cd = f'{TMP}/codex/{n}'
        os.makedirs(f'{cd}/tmp', exist_ok=True)
        for i in L:
            shutil.copy(f'{BL}/{i}.yaml', f'{cd}/{i}.yaml')
        shutil.copy(V, f'{cd}/vocab.md')
        open(f'{cd}/prompt.md', 'w').write(T.replace('{CARDS}', ', '.join(f'./{i}.yaml' for i in L)).replace('{VOCAB}', './vocab.md')
                                           .replace('{OUT}', f'./{n}.jsonl').replace('{TMP}', './tmp'))
    print(len(groups), '組', len(ids), '枚')
