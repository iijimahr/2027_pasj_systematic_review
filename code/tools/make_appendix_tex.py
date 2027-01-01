"""原稿の付録の表を記録から作る（手で直さない）。
- manuscript/generated/search_table.tex: 検索の一覧（search/queries.yaml の名前・日付・件数・生の結果の SHA-256 の頭）。式の全文はデータに置く。
- manuscript/generated/vocab_table.tex: arrow の語彙（doc/mechanism/categories.toml の id と始点・終点の層、層は略号）。並びは tools/arrow_roles.py の役割。
- manuscript/generated/strata_counts.tsv: 層（node と arrow、work/2026-11-27_node_sample/make_sample.py と同じ決め方）ごとの論文の数。
  公開するデータに入れ、原稿では表にしない。列: 抄録の段階（入手できない論文を含む、bibcode で数える）、
  標本（search/raw/node_sample.tsv の rank < 10）、許可の段による入れ替えの標本（search/raw/node_sample_license.tsv、事後の分析）。
使い方: リポジトリの根で python3 -I tools/make_appendix_tex.py（トークン 0）"""
import csv, glob, json, os, re, sys, tomllib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from arrow_roles import ROLE

OUT = 'manuscript/generated'
USE = {'main_arrow_v4': 'main (wave / reconnection, solar wind)', 'root_v5': 'main (energy input from the lower atmosphere)',
       'review_v5': 'main (reviews)', 'widen_v6': 'widened (field, flow and footpoint terms)'}
tex = lambda s: s.replace('\\', r'\textbackslash{}').replace('_', r'\_').replace('&', r'\&').replace('%', r'\%').replace('#', r'\#')

# 検索: queries.yaml は「- name:」で始まる平らな項目の並び（yaml のライブラリに頼らない）
recs, cur = [], None
for line in open('search/queries.yaml'):
    m = re.match(r'^(- )?\s*(\w+):\s*(.*)$', line.rstrip('\n'))
    if not m: continue
    if m.group(1): cur = {}; recs.append(cur)
    cur[m.group(2)] = m.group(3).strip().strip('"')
rows = []
for r in recs:
    if r['name'] not in USE: continue
    rows.append(f"\\texttt{{{tex(r['name'])}}} & {r['retrieved'][:10]} & {int(r['count']):,} & \\texttt{{{r['raw_sha256'][:12]}}} & {USE[r['name']]} \\\\")
assert len(rows) == len(USE), [r['name'] for r in recs]
HEAD = '% tools/make_appendix_tex.py が作る。手で直さない（表の中で \\input を使うと組めないので、表ごと書き出す）。\n'
open(f'{OUT}/search_table.tex', 'w').write(HEAD + '\\begin{table*}\n\\tbl{SciX の検索の一覧。}{%\n\\begin{tabular}{lllll}\n\\hline\n'
    + '名前 & 取得日 & 件数 & SHA-256（頭 12 桁） & 役割 \\\\\n\\hline\n' + '\n'.join(rows) + '\n\\hline\n\\end{tabular}}\\label{tab:search}\n'
    + '\\begin{tabnote}\n件数は SciX が返した数で、文書の型・年・重複で除く前のもの。\n\\end{tabnote}\n\\end{table*}\n')

# 語彙
C = tomllib.load(open('doc/mechanism/categories.toml', 'rb'))
A = {a['id']: a for a in C['arrow']}
order = [(name, v) for name, ids in ROLE for v in ids.split()]
assert sorted(v for _, v in order) == sorted(A), set(A) ^ {v for _, v in order}
lay = [l['id'] for l in C['layer']]
AB = {'subsurface': 'SS', 'photosphere': 'PH', 'chromosphere': 'CH', 'transition_region': 'TR', 'corona': 'CO', 'solar_wind': 'SW'}
assert set(AB) == set(lay), lay
def layers(nodes):   # 紙の幅に収めるため略号で
    s = {n.split('@')[1] for n in nodes}
    return ', '.join(AB[l] for l in lay if l in s)
# 層ごとの論文の数（make_sample.py と同じ決め方）
RA = {m: {} for m in 'AB'}
for m in 'AB':
    for p in glob.glob(f'work/2026-11-27_assign_v07/out/{m}/b_*.jsonl'):
        for l in open(p): r = json.loads(l); RA[m][r['id']] = r
IDS = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}
nodes = lambda r: {x for c in r['chains'] for x in c if '@' in x}
trip = lambda r: {(c[j - 1], c[j], c[j + 1]) for c in r['chains'] for j in range(1, len(c) - 1, 2)}
STR = {}
for i in RA['A']:
    a, b = RA['A'][i], RA['B'][i]
    for x in {x for x in nodes(a) & nodes(b) if not x.startswith('thermal_energy@')} | {'arrow:' + t[1] for t in trip(a) & trip(b)}:
        STR.setdefault(x, set()).add(IDS[i])
def sample(p):
    out = {}
    for r in csv.DictReader(open(p), delimiter='\t'):
        if int(r['rank']) < 10:
            for x in r['nodes'].split(','): out.setdefault(x, set()).add(r['bibcode'])
    return out
SM, SL = sample('search/raw/node_sample.tsv'), sample('search/raw/node_sample_license.tsv')
with open(f'{OUT}/strata_counts.tsv', 'w') as f:
    f.write('stratum\tabstract_stage\tsample_k10\tlicense_replaced_k10\n')
    for x in sorted(STR, key=lambda x: (x.startswith('arrow:'), x)):
        f.write(f'{x}\t{len(STR[x])}\t{len(SM.get(x, ()))}\t{len(SL.get(x, ()))}\n')
rows, last = [], None
for name, v in order:
    a = A[v]
    head = name if name != last else ''
    if last is not None and name != last: rows.append('\\hline')
    last = name
    rows.append(f"{head} & \\texttt{{{tex(v)}}} & {layers(a['from'])} $\\to$ {layers(a['to'])} \\\\")
open(f'{OUT}/vocab_table.tex', 'w').write(HEAD + '\\begin{table*}\n\\tbl{arrow（energy-transfer process）の語彙。}{%\n\\footnotesize\n\\begin{tabular}{lll}\n\\hline\n'
    + '役割 & arrow & 層（始点 $\\to$ 終点） \\\\\n\\hline\n' + '\n'.join(rows) + '\n\\hline\n\\end{tabular}}\\label{tab:vocab}\n'
    + '\\begin{tabnote}\nSS: subsurface、PH: photosphere、CH: chromosphere、TR: transition region、CO: corona、SW: solar wind。\n\\end{tabnote}\n\\end{table*}\n')
print('検索', len(USE), '件、arrow', len(order), '本')
