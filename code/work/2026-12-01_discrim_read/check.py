"""分別の論文の抽出（out/*.yaml）を検査する: YAML として読めるか、arrow が語彙にあるか、引用が本文にあるか（正規化した頭 40 字）。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_discrim_read/check.py <本文の dir>"""
import glob, os, re, sys, tomllib, unicodedata
import yaml
TXT = sys.argv[1]
AR = {a['id'] for a in tomllib.load(open('doc/mechanism/categories.toml', 'rb'))['arrow']}
LIG = {'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬀ': 'ff', 'ﬃ': 'ffi', 'ﬄ': 'ffl'}
def norm(s):
    s = unicodedata.normalize('NFKC', s)
    for k, v in LIG.items(): s = s.replace(k, v)
    s = re.sub(r'-\s*\n\s*', '', s)
    return re.sub(r'[^a-z0-9]', '', s.lower())
nq = ok = 0
for p in sorted(glob.glob('work/2026-12-01_discrim_read/out/*.yaml')):
    y = yaml.safe_load(open(p)); b = os.path.basename(p)[:-5]
    t = norm(open(f'{TXT}/{b}.txt', errors='ignore').read())
    bad = [a for alt in y['alternatives'] for a in alt.get('arrows') or [] if a not in AR]
    miss = []
    for e in y.get('evidence') or []:
        nq += 1; q = norm(e['quote'])
        if q[:40] in t or q[-40:] in t: ok += 1
        else: miss.append(e['quote'][:60])
    print(f"{b:24s} 候補 {len(y['alternatives'])} 判別量 {len(y['discriminants'])} {y['result']['strength']:12s} 語彙の外 {bad} 引用の不一致 {miss}")
print(f'引用 {ok} / {nq} が本文にある')
