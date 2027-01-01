"""部分に分けたマスのまとめの指示を作る（prompt_merge.md）。
- 入力: 部分の判断（out/<run>/<model>/<cell>__pK.yaml）と、そこで decisive・outweighed・disagreements に挙がった主張の全文（dossier の部分から取り出す）。
- 出力: <作業の dir>/merge/<cell>/（cited.yaml と指示 prompt.md）。まとめの出力は out/<run>/<model>/<cell>.yaml。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_synthesis/make_merge.py <dossier の dir> <作業の dir> <run> <model>"""
import glob, os, re, sys
import yaml
DS, W, RUN, M = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4]
O = os.path.abspath(f'work/2026-12-01_synthesis/out/{RUN}/{M}')
T = open('work/2026-12-01_synthesis/prompt_merge.md').read()
cells = sorted({re.sub(r'__p\d+\.yaml$', '', os.path.basename(f)) for f in glob.glob(f'{DS}/*__p*.yaml')})
for c in cells:
    parts = sorted(glob.glob(f'{O}/{c}__p*.yaml'))
    dparts = sorted(glob.glob(f'{DS}/{c}__p*.yaml'))
    if len(parts) != len(dparts):
        print('部分がそろっていない', c, len(parts), '/', len(dparts)); continue
    ids = set()
    for p in parts:
        ids |= set(re.findall(r'K[0-9a-f]{10}:C\d+', open(p).read()))
    cited = []
    for d in dparts:
        for pp in yaml.safe_load(open(d))['papers']:
            for cl in pp['claims']:
                if cl['claim_id'] in ids: cited.append({'line': pp['line'], 'paper_type': pp['paper_type'], **cl})
    md = f'{W}/merge/{c}'; os.makedirs(md, exist_ok=True)
    open(f'{md}/cited.yaml', 'w').write(yaml.safe_dump({'cell': c, 'claims': cited}, allow_unicode=True, sort_keys=False, width=200))
    open(f'{md}/prompt.md', 'w').write(T.replace('{PROMPT}', os.path.abspath('work/2026-12-01_synthesis/prompt.md')).replace('{PARTS}', ', '.join(parts))
        .replace('{CITED}', f'{md}/cited.yaml').replace('{VOCAB}', os.path.abspath('work/2026-11-27_card_run/vocab.md')).replace('{OUT}', f'{O}/{c}.yaml'))
    print(c, len(parts), '部分', len(cited), '主張', os.path.getsize(f'{md}/cited.yaml'), '字')
