"""Codex の部分を Codex でまとめるための dir を作る（make_merge.py の出力を Codex の作業 dir に写す）。
- 入力: make_merge.py <dossier の dir> <作業の dir> <run> codex が作った <作業の dir>/merge/<cell>/（cited.yaml と prompt.md）。
- 出力: <作業の dir>/codex_merge/<cell>/ に、部分の判断・cited.yaml・語彙・本番の指示（prompt_main.md）を写し、
  まとめの指示 prompt.md のパスをその dir の中の相対名に置き換える。まとめの出力は ./out/<cell>.yaml（後で out/<run>/codex/ へ写す）。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_synthesis/prep_codex_merge.py <作業の dir> <run>"""
import glob, os, shutil, sys
W, RUN = os.path.abspath(sys.argv[1]), sys.argv[2]
O = os.path.abspath(f'work/2026-12-01_synthesis/out/{RUN}/codex')
MAIN = os.path.abspath('work/2026-12-01_synthesis/prompt.md')
VOCAB = os.path.abspath('work/2026-11-27_card_run/vocab.md')
for md in sorted(glob.glob(f'{W}/merge/*/')):
    c = os.path.basename(md.rstrip('/'))
    cd = f'{W}/codex_merge/{c}'
    os.makedirs(f'{cd}/out', exist_ok=True)
    p = open(f'{md}/prompt.md').read()
    parts = sorted(glob.glob(f'{O}/{c}__p*.yaml'))
    for f in parts:
        shutil.copy(f, cd)
        p = p.replace(f, os.path.basename(f))
    shutil.copy(f'{md}/cited.yaml', cd); p = p.replace(f'{md.rstrip("/")}/cited.yaml', 'cited.yaml')
    shutil.copy(VOCAB, f'{cd}/vocab.md'); p = p.replace(VOCAB, 'vocab.md')
    shutil.copy(MAIN, f'{cd}/prompt_main.md'); p = p.replace(MAIN, 'prompt_main.md')
    p = p.replace(f'{O}/{c}.yaml', f'out/{c}.yaml')
    assert '/Users/' not in p, (c, [l for l in p.splitlines() if '/Users/' in l])
    open(f'{cd}/prompt.md', 'w').write(p)
    print(c, len(parts), '部分')
