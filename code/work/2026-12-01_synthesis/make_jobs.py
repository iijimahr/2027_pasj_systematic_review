"""総合判断の組ごとの指示を作る（Opus の指示と、Codex 用の dir）。
使い方: リポジトリの根で python3 -I work/2026-12-01_synthesis/make_jobs.py <dossier の dir> <作業の dir> <run 名>
  run 名: main（本番）など。Opus の出力は work/2026-12-01_synthesis/out/<run>/opus/、Codex は .../codex/ に集める（Codex は作業の dir に書き、後で写す）。"""
import json, os, shutil, sys
DS, W, RUN = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
R = os.path.abspath(f'work/2026-12-01_synthesis/out/{RUN}')
for d in (f'{R}/opus', f'{R}/codex', f'{W}/opus_prompts'):
    os.makedirs(d, exist_ok=True)
J = json.load(open(f'{DS}/jobs.json'))
T = open('work/2026-12-01_synthesis/prompt.md').read()
V = os.path.abspath('work/2026-11-27_card_run/vocab.md')
for k, files in J.items():
    open(f'{W}/opus_prompts/{k}.md', 'w').write(T.replace('{DOSSIERS}', ', '.join(f'{DS}/{f}' for f in files)).replace('{VOCAB}', V).replace('{OUTDIR}', f'{R}/opus'))
    cd = f'{W}/codex/{k}'; os.makedirs(f'{cd}/out', exist_ok=True)
    for f in files: shutil.copy(f'{DS}/{f}', f'{cd}/{f}')
    shutil.copy(V, f'{cd}/vocab.md')
    open(f'{cd}/prompt.md', 'w').write(T.replace('{DOSSIERS}', ', '.join(f'./{f}' for f in files)).replace('{VOCAB}', './vocab.md').replace('{OUTDIR}', './out'))
print(len(J), '組')
