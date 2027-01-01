"""公開用のデータの束を作る（doc/spec/report.md「データの公開」、イシュー 0044）。
- 選んだファイルだけを <出力 dir> に写す。全文・抄録・題・argument card の原文の引用（quote）は入れない。
- 主標本 393 本（CC / arXiv 限定、許可の段 1–2、手持ち写し 0 本）に合わせて、
  段 3・4 および手持ち写し（旧 438 本時の除外 98 本および台帳の非 393 本計 109 本）に由来する
  PDF 台帳・カード・目隠しカード・判定・再判定・言い当て・aim・分別比較・synthesis 出力を一切含めない。
- 事前登録（438 本）から事後 CC/arXiv 切替（393 本）への透明な経緯は、抄録段階の層別順位表と
  bibcode レベルの除外・追加一覧（sample/node_sample.tsv, sample/license_excluded.tsv,
  sample/license_added.tsv 等）および spec/ で追跡可能とする。
- カードは quote を正規化した SHA-256（quote_sha256）に置き換え、extractor_notes を落とす。
- 選別の判定は、選別役ごとの判定・理由の符号・高さ・inferred・機構の札・短いメモを bibcode で並べた TSV にする。
- 論文の全文（393 本の PDF）・抄録・カードの quote と 12 語以上続けて一致する所を伏せ字「[…]」にし、
  選別と振り分けのファイルの 6 語以上の題を「[title]」にする（著者 2026-12-03）。
- 最後に漏れと段 3–4 ゼロ混入を厳格に検査し、全ファイルの SHA-256 を MANIFEST.tsv に書く。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I tools/make_release.py <出力 dir>（出力 dir は空か無いこと）
公開先は https://github.com/iijimahr/2027_pasj_systematic_review（当面は非公開。Zenodo の DOI は出版時、イシュー 0044）。"""
import collections, csv, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, tomllib, unicodedata
import yaml

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TOOLS_DIR)
sys.path.insert(0, TOOLS_DIR)
sys.dont_write_bytecode = True
from arrow_roles import ROLE, ARROW_LABEL, FORM_LABEL, LAYER_LABEL

OUT = sys.argv[1]
if os.path.exists(OUT) and os.listdir(OUT):
    sys.exit(f'{OUT} が空でない')
os.makedirs(OUT, exist_ok=True)
FILES = []

def put(src, dst):
    d = os.path.join(OUT, dst)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copyfile(src, d)
    FILES.append(dst)

def put_glob(pattern, dstdir, exclude=()):
    n = 0
    for s in sorted(glob.glob(pattern)):
        if any(x in os.path.basename(s) for x in exclude):
            continue
        put(s, os.path.join(dstdir, os.path.basename(s)))
        n += 1
    return n

def write(dst, text):
    d = os.path.join(OUT, dst)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    with open(d, 'w', encoding='utf-8') as fh:
        fh.write(text)
    FILES.append(dst)

def write_tsv(dst, fieldnames, rows):
    d = os.path.join(OUT, dst)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    with open(d, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    FILES.append(dst)

def read_tsv(path):
    with open(path, encoding='utf-8') as fh:
        return list(csv.DictReader(fh, delimiter='\t'))

def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s)).strip().lower()

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def bib_from_yaml_path(path):
    return os.path.basename(path)[:-5].replace('_', '&')

# 0. 主標本 393 本（段 1–2 限定）と禁止リスト（段 3–4 / author_copy）の確定
NS_REG = read_tsv('search/raw/node_sample.tsv')
NS_LIC = read_tsv('search/raw/node_sample_license.tsv')
REG_BIBS = {r['bibcode'] for r in NS_REG if int(r['rank']) < 10}
MAIN_BIBS = {r['bibcode'] for r in NS_LIC if int(r['rank']) < 10}
LT_ROWS = read_tsv('search/license_tiers.tsv')
LT_BY_BIB = {r['bibcode']: r for r in LT_ROWS}
FL_ROWS = read_tsv('search/fetch_ledger.tsv')
FL_BY_BIB = {r['bibcode']: r for r in FL_ROWS}

assert len(REG_BIBS) == 438, f'expected 438 registered, got {len(REG_BIBS)}'
assert len(MAIN_BIBS) == 393, f'expected 393 main sample, got {len(MAIN_BIBS)}'
for b in MAIN_BIBS:
    assert b in LT_BY_BIB and LT_BY_BIB[b]['tier'] in ('1', '2'), f'non tier 1-2 in main: {b}'
    assert b in FL_BY_BIB and FL_BY_BIB[b]['source'] in ('arxiv', 'ads'), f'bad source in main: {b}'

FORBIDDEN_BIBS = (REG_BIBS - MAIN_BIBS) | {
    r['bibcode'] for r in LT_ROWS if r['tier'] not in ('1', '2') or r['source'] == 'author_copy'
} | {
    r['bibcode'] for r in FL_ROWS if r['bibcode'] not in MAIN_BIBS
}
assert not (MAIN_BIBS & FORBIDDEN_BIBS), 'overlap between main and forbidden bibs'

MAP_REG = read_tsv('search/raw/judge_run/map.tsv')
MAP_LIC = read_tsv('search/raw/judge_license/map.tsv')
ALLOWED_BLIND_IDS = {r['blind_id'] for r in MAP_REG if r['bibcode'] in MAIN_BIBS} | {
    r['blind_id'] for r in MAP_LIC if r['bibcode'] in MAIN_BIBS
}
FORBIDDEN_BLIND_IDS = {r['blind_id'] for r in MAP_REG if r['bibcode'] in FORBIDDEN_BIBS} | {
    r['blind_id'] for r in MAP_LIC if r['bibcode'] in FORBIDDEN_BIBS
}
assert len(ALLOWED_BLIND_IDS) == 393, f'expected 393 allowed blind_ids, got {len(ALLOWED_BLIND_IDS)}'
assert not (ALLOWED_BLIND_IDS & FORBIDDEN_BLIND_IDS), 'overlap in blind_ids'

ids = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}

# 1. 検索: 式と生の結果のハッシュ（生の結果は抄録を含むので入れない）
put('search/queries.yaml', 'search/queries.yaml')
for f in ['search/main_arrow_v4.json', 'search/root_v5.json', 'search/root_v6.json']:
    put(f, f)
rows = ['file\tsha256\tn_docs']
RAW = sorted(glob.glob('search/raw/2026-11-*.json'))
for f in RAW:
    b = open(f, 'rb').read()
    rows.append(f'{os.path.basename(f)}\t{hashlib.sha256(b).hexdigest()}\t{len(json.loads(b)["docs"])}')
write('search/raw_results_sha256.tsv', '\n'.join(rows) + '\n')

# 2. 選別（基準 0.7 の最終版、2 つの選別役、抄録段階）
F = json.load(open('search/raw/screen_v07_final.json'))
K = ['decision', 'reason', 'review', 'height', 'inferred', 'mechanism', 'note']
os.makedirs(os.path.join(OUT, 'screening'), exist_ok=True)
with open(os.path.join(OUT, 'screening/decisions.tsv'), 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n')
    w.writerow(['id', 'bibcode'] + [f'{m}_{k}' for m in 'AB' for k in K])
    for i in sorted(F):
        r = F[i]
        w.writerow([i, ids[i]] + [(','.join(map(str, r[m].get(k) or [])) if k == 'height' else r[m].get(k, '')) for m in 'AB' for k in K])
FILES.append('screening/decisions.tsv')

# 3. 機構の対応付け（抄録、2 つの振り分け役）と語彙
os.makedirs(os.path.join(OUT, 'assignment'), exist_ok=True)
with open(os.path.join(OUT, 'assignment/abstract_assignment.tsv'), 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n')
    w.writerow(['id', 'bibcode', 'assigner', 'chains', 'unmapped', 'diagnostics', 'note'])
    for m in 'AB':
        for p in sorted(glob.glob(f'work/2026-11-27_assign_v07/out/{m}/b_*.jsonl')):
            for l in open(p, encoding='utf-8'):
                r = json.loads(l)
                w.writerow([
                    r['id'], ids.get(r['id'], ''), m,
                    ' | '.join(' -> '.join(c) for c in r['chains']),
                    ','.join(r.get('unmapped') or []),
                    ','.join(r.get('diagnostics') or []),
                    r.get('note', ''),
                ])
FILES.append('assignment/abstract_assignment.tsv')
put_glob('work/2026-11-27_card_discrim/out/abs_opus/*.jsonl', 'assignment/aim_abstract_opus')
put_glob('work/2026-11-27_card_discrim/out/abs_sonnet/*.jsonl', 'assignment/aim_abstract_sonnet')
for f in ['doc/mechanism/categories.toml', 'doc/mechanism/terms.toml', 'doc/mechanism/tables.md', 'doc/mechanism/README.md']:
    put(f, 'vocabulary/' + os.path.basename(f))

# 4. 標本・入手・ライセンス（段 3–4 / author_copy の PDF 台帳・tier 詳細は除外し、bibcode レベルの経緯表のみ残す）
put('search/raw/node_sample.tsv', 'sample/node_sample_registered_438.tsv')
put('search/raw/node_sample_license.tsv', 'sample/node_sample_main_393.tsv')
put('work/2026-11-27_node_sample/unavailable.tsv', 'sample/unavailable.tsv')
put('search/fetch_failed.tsv', 'sample/fetch_failed.tsv')
put('work/2026-12-01_license_replace/excluded.tsv', 'sample/license_excluded.tsv')
put('work/2026-12-01_license_replace/new_papers.tsv', 'sample/license_added.tsv')
put('manuscript/generated/strata_counts.tsv', 'sample/strata_counts.tsv')

fl_main = [r for r in FL_ROWS if r['bibcode'] in MAIN_BIBS]
assert len(fl_main) == 393
write_tsv('sample/fetch_ledger.tsv', list(FL_ROWS[0].keys()), fl_main)

lt_main = [r for r in LT_ROWS if r['bibcode'] in MAIN_BIBS]
assert len(lt_main) == 393
write_tsv('sample/license_tiers.tsv', list(LT_ROWS[0].keys()), lt_main)

al_rows = read_tsv('search/arxiv_license.tsv')
al_main = [r for r in al_rows if r['bibcode'] in MAIN_BIBS]
assert len(al_main) == 361
write_tsv('sample/arxiv_license.tsv', list(al_rows[0].keys()), al_main)

# 5. argument card（主標本 393 本のみ。quote → quote_sha256、extractor_notes を落とす）
QUOTES = []
def scrub(x):
    if isinstance(x, dict):
        y = {}
        for k, v in x.items():
            if k == 'extractor_notes':
                continue
            if k == 'quote':
                for q in (v if isinstance(v, list) else [v]):
                    if isinstance(q, str) and q.strip():
                        QUOTES.append(q)
                y['quote_sha256'] = (
                    [sha(norm(q)) for q in v] if isinstance(v, list)
                    else (sha(norm(v)) if isinstance(v, str) and v.strip() else None)
                )
            else:
                y[k] = scrub(v)
        return y
    if isinstance(x, list):
        return [scrub(v) for v in x]
    return x

NC = collections.Counter()
# 5a. main_opus (340 common + 53 license-replaced = 393)
seen_main_cards = set()
for src in ['work/2026-11-27_card_run/out/opus', 'work/2026-12-01_license_replace/out/opus']:
    for f in sorted(glob.glob(f'{src}/*.yaml')):
        bib = bib_from_yaml_path(f)
        if bib not in MAIN_BIBS:
            continue
        assert bib not in seen_main_cards, f'duplicate main card: {bib}'
        seen_main_cards.add(bib)
        c = scrub(yaml.safe_load(open(f, encoding='utf-8')))
        write(f'cards/main_opus/{os.path.basename(f)}', yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=1000))
        NC['cards/main_opus'] += 1
assert NC['cards/main_opus'] == 393, f"expected 393 main cards, got {NC['cards/main_opus']}"

# 5b. second_sonnet (66 double-extracted -> 51 in main 393; 15 tier 3-4 excluded)
for f in sorted(glob.glob('work/2026-11-27_card_run/out/sonnet/*.yaml')):
    bib = bib_from_yaml_path(f)
    if bib not in MAIN_BIBS:
        continue
    c = scrub(yaml.safe_load(open(f, encoding='utf-8')))
    write(f'cards/second_sonnet/{os.path.basename(f)}', yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=1000))
    NC['cards/second_sonnet'] += 1

# 5c. aim_side (438 -> 340 in main 393; 98 tier 3-4 excluded)
for f in sorted(glob.glob('work/2026-11-27_card_discrim/out/card/*.yaml')):
    bib = bib_from_yaml_path(f)
    if bib not in MAIN_BIBS:
        continue
    put(f, f'cards/aim_side/{os.path.basename(f)}')
    NC['cards/aim_side'] += 1

# 6. 判定（主標本 393 本の目隠しカード・ID 対応表・判定・再判定・言い当てのみ）
map_main = [r for r in MAP_REG if r['bibcode'] in MAIN_BIBS] + [r for r in MAP_LIC if r['bibcode'] in MAIN_BIBS]
assert len(map_main) == 393
write_tsv('judging/blind_id_to_bibcode.tsv', list(MAP_REG[0].keys()), map_main)
put('search/raw/judge_run/vocab.md', 'judging/vocab.md')
put('doc/spec/judge_blind_names.tsv', 'judging/blind_names.tsv')

n_blind = 0
for run in ['search/raw/judge_run', 'search/raw/judge_license']:
    for f in sorted(glob.glob(f'{run}/cards/*.yaml')):
        bid = os.path.basename(f)[:-5]
        if bid not in ALLOWED_BLIND_IDS:
            continue
        put(f, f'judging/blinded_cards/{os.path.basename(f)}')
        n_blind += 1
assert n_blind == 393, f'expected 393 blinded cards, got {n_blind}'

def copy_filtered_jsonl(src_pattern, dstdir, prefix=''):
    n_files, n_lines, seen_ids = 0, 0, set()
    for f in sorted(glob.glob(src_pattern)):
        kept = []
        for line in open(f, encoding='utf-8'):
            if not line.strip():
                continue
            obj = json.loads(line)
            bid = obj.get('blind_id') or obj.get('id') or obj.get('paper_id')
            if bid in ALLOWED_BLIND_IDS:
                kept.append(line.rstrip('\n'))
                seen_ids.add(bid)
        if kept:
            bn = prefix + os.path.basename(f)
            write(f'{dstdir}/{bn}', '\n'.join(kept) + '\n')
            n_files += 1
            n_lines += len(kept)
    return n_files, n_lines, len(seen_ids)

JSTATS = {}
for m in ['codex', 'sonnet']:
    d = f'judging/judgments_{m}'
    JSTATS[f'{m}_main'] = copy_filtered_jsonl(f'work/2026-11-28_judge_run/out/{m}/main_*.jsonl', d)
    JSTATS[f'{m}_repl'] = copy_filtered_jsonl(f'work/2026-12-01_license_replace/out/{m}/main_*.jsonl', d, prefix='repl_')
    JSTATS[f'{m}_rej'] = copy_filtered_jsonl(f'work/2026-11-28_judge_run/out/{m}/rej_*.jsonl', d)
    JSTATS[f'{m}_reid'] = copy_filtered_jsonl(f'work/2026-11-28_judge_run/out/{m}/reid_*.jsonl', d)
    assert JSTATS[f'{m}_main'][2] == 340 and JSTATS[f'{m}_repl'][2] == 53, JSTATS

# 7. 集約、感度分析、D0、事後の探索・分析（すべて主標本 393 本の最新版）
put_glob('work/2026-11-30_aggregate/out/*.tsv', 'aggregate')
put('work/2026-11-30_aggregate/summary.txt', 'aggregate/summary.txt')

for m in ['codex', 'sonnet', 'opus']:
    put_glob(f'work/2026-11-30_d0/out/{m}/*', f'd0/{m}')
put('work/2026-11-30_d0/summary.txt', 'd0/summary.txt')

put_glob('work/2026-11-30_explore/out/*', 'posthoc/explore')
put('work/2026-11-30_explore/summary.txt', 'posthoc/explore/summary.txt')
put_glob('work/2026-12-01_popularity/out/*', 'posthoc/popularity')
put('work/2026-12-01_aim_years/out/aim_years.tsv', 'posthoc/aim_years/aim_years.tsv')

# critical: loo_cells, loo_papers は 393 本生成済み。discrim_vs_main.tsv は段 3–4 行を除外フィルタ。
put('work/2026-12-01_critical/out/loo_cells.tsv', 'posthoc/critical/loo_cells.tsv')
put('work/2026-12-01_critical/out/loo_papers.tsv', 'posthoc/critical/loo_papers.tsv')
dvm_rows = read_tsv('work/2026-12-01_critical/out/discrim_vs_main.tsv')
dvm_main = [r for r in dvm_rows if r['bibcode'] in MAIN_BIBS]
write_tsv('posthoc/critical/discrim_vs_main.tsv', list(dvm_rows[0].keys()), dvm_main)

# discrimination_papers (19 本すべて 393 本に包含、quote → quote_sha256)
n_disc = 0
for f in sorted(glob.glob('work/2026-12-01_discrim_read/out/*.yaml')):
    bib = bib_from_yaml_path(f)
    assert bib in MAIN_BIBS, f'non-main paper in discrim_read: {bib}'
    write(f'posthoc/discrimination_papers/{os.path.basename(f)}', yaml.safe_dump(scrub(yaml.safe_load(open(f, encoding='utf-8'))), allow_unicode=True, sort_keys=False, width=1000))
    n_disc += 1
assert n_disc == 19

# content-based synthesis (Phase 2: 393 本の最新版のみ。*_438 は一切入れない)
for run in ['main', 'shuffle', 'veto']:
    for m in ['opus', 'codex']:
        put_glob(f'work/2026-12-01_synthesis/out/{run}/{m}/*.yaml', f'posthoc/synthesis/{run}/{m}')
put_glob('work/2026-12-01_synthesis/out/main/summary_*.tsv', 'posthoc/synthesis/main')
for meta in ['jobs.json', 'jobs_shuffle.json', 'jobs_veto.json', 'sizes.tsv', 'variants.json']:
    put(f'work/2026-12-01_synthesis/{meta}', f'posthoc/synthesis/{meta}')

# post-hoc review defense checks (393 本最新版; human_verification の題/quote 含む作業シートと旧見出しメモは除外)
for fn in ['refutation_symmetry.tsv', 'refutation_symmetry_diffs.tsv',
           'chains_lines.tsv', 'chains_thresholds.tsv',
           'year_permutation_stats.tsv', 'year_permutation_bands.tsv',
           'popularity_refute_decomp.tsv', 'no_stratum_400.tsv',
           'd0_probe_summary.tsv', 'd0_probe_by_arrow.tsv']:
    put(f'work/2026-12-26_review_defense/out/{fn}', f'posthoc/review_defense/{fn}')
put_glob('work/2026-12-26_review_defense/d0_probe/out/*.jsonl', 'posthoc/review_defense/d0_probe')

# 8. プロンプト、仕様、コード
PROMPTS = {
    'screen_v07': 'work/2026-11-26_rescreen_all/prompt_screen_v07.md',
    'mechanism_labels': 'work/2026-11-24_mechanism_list/prompt_list.md',
    'assign_v07': 'work/2026-11-27_assign_v07/prompt_assign.md',
    'card': 'work/2026-11-27_card_run/prompt.md',
    'card_vocab': 'work/2026-11-27_card_run/vocab.md',
    'aim_abstract': 'work/2026-11-27_card_discrim/prompt_abs.md',
    'aim_card': 'work/2026-11-27_card_discrim/prompt_card.md',
    'card_check_u6': 'work/2026-11-28_card_reconcile/prompt_u6.md',
    'judge': 'work/2026-11-28_judge_run/prompt.md',
    'reidentify': 'work/2026-11-28_judge_run/prompt_reid.md',
    'd0': 'work/2026-11-30_d0/prompt.md',
    'd0_probe': 'work/2026-12-26_review_defense/d0_probe/prompt.md',
    'discrimination_read': 'work/2026-12-01_discrim_read/prompt.md',
    'synthesis': 'work/2026-12-01_synthesis/prompt.md',
    'synthesis_merge': 'work/2026-12-01_synthesis/prompt_merge.md',
}
for k, f in PROMPTS.items():
    ptxt = open(f, encoding='utf-8').read()
    # 公開束のプロンプトからローカル開発環境の絶対パス（/Users/.../wt/<branch>/）を除去
    ptxt = re.sub(r'/Users/[^/\s]+/2026_review_paper(?:/wt/[^/\s]+)?/', '', ptxt)
    write(f'prompts/{k}.md', ptxt)
for sp in sorted(glob.glob(os.path.join(REPO_DIR, 'doc/spec/*.md'))):
    bn = os.path.basename(sp)
    stxt = open(sp, encoding='utf-8').read()
    if bn == 'fetch.md':
        # 公開束コピーでのみ、内部の編集やり取りと環境依存のホーム配下パスを整理する
        # （標本変更・手持ち写し使用・外部 AI 利用・ライセンス判断・事後変更の事実は保持し、開発リポジトリ正本は変更しない）
        stxt = stxt.replace('  - 方針が変わったまま戻らなかったことを著者が赤字で指摘した。方針の確認は 3 度目になる。\n', '')
        stxt = stxt.replace('（`~/Papers`、約 2400 本）', '（ローカルの保管ディレクトリ、約 2400 本）')
    write(f'spec/{bn}', stxt)
hist = subprocess.run(
    ['git', '-C', REPO_DIR, 'log', '--date=iso', '--format=%H %ad %s', '--', 'doc/spec', 'doc/mechanism/categories.toml'],
    capture_output=True, text=True, check=True,
).stdout
write('spec/HISTORY.txt', '# Specification and vocabulary change history (git log of development repository).\n# Preregistration of aggregation rules: 83db941; pre-computation update: 1b8f96d.\n' + hist)

EXCLUDE_TOOLS = {
    os.path.join(TOOLS_DIR, 'check_leak.py'),
    os.path.join(TOOLS_DIR, 'make_worktree.sh'),
    os.path.join(TOOLS_DIR, 'run_mdguard_style.sh'),
}
CODE = sorted(set(glob.glob(os.path.join(TOOLS_DIR, '*.py')) + glob.glob(os.path.join(TOOLS_DIR, '*.sh'))) - EXCLUDE_TOOLS)
for f in CODE:
    put(f, 'code/tools/' + os.path.basename(f))
for w in ['2026-11-27_node_sample', '2026-11-28_judge_run', '2026-11-30_d0',
          '2026-12-01_license_replace', '2026-12-01_popularity', '2026-12-01_critical',
          '2026-12-01_discrim_read', '2026-12-01_synthesis', '2026-12-01_aim_years',
          '2026-12-26_review_defense', '2026-12-26_review_defense/d0_probe',
          '2026-12-29_promote_license_393']:
    for f in sorted(glob.glob(f'work/{w}/*.py')):
        put(f, f'code/{f}')

# 8b. 伏せ字（著者 2026-12-03、イシュー 0044）
# 主標本 393 本の全文（paper/bulk/*.pdf を pdftotext したもの）・全検索結果の抄録・カードの quote と
# 12 語以上続けて一致する所を「[…]」に置き換える。
# 選別と振り分けのファイルでは、6 語以上の題が丸ごと現れたら「[title]」に置き換える（6-gram 索引で高速・厳密照合）。
MASK_N = 12
def toks(text):
    return [(unicodedata.normalize('NFKC', m.group()).lower(), m.start(), m.end()) for m in re.finditer(r'\w+', text)]

FT = os.environ.get('FULLTEXT') or tempfile.mkdtemp(prefix='release_ft_')
cleanup_ft = not bool(os.environ.get('FULLTEXT'))
PDFS_BULK = {os.path.basename(f)[:-4]: f for f in glob.glob('paper/bulk/*.pdf')}
MG = set()
GF = set()   # 全文 8-gram（9 節の検査用）
N8 = 8
def g8(words):
    return [' '.join(words[i:i + N8]) for i in range(len(words) - N8 + 1)]
def W(t):
    return re.findall(r'\w+', norm(t))

def add_grams(text, add_g8_to=None):
    w = [t[0] for t in toks(text)]
    if len(w) >= MASK_N:
        MG.update(hash(' '.join(w[i:i + MASK_N])) for i in range(len(w) - MASK_N + 1))
    if add_g8_to is not None and len(w) >= N8:
        add_g8_to.update(g8(w))

nft = 0
for bib in sorted(MAIN_BIBS):
    stem = bib.replace('&', '_')
    t = os.path.join(FT, stem + '.txt')
    if not os.path.exists(t):
        assert stem in PDFS_BULK, f'missing bulk PDF for {bib}'
        subprocess.run(['pdftotext', '-q', PDFS_BULK[stem], t], check=True)
    raw_ft = open(t, errors='ignore').read()
    add_grams(raw_ft, add_g8_to=GF)
    # PDF 行末ハイフン改行および語内ハイフン揺れ（例: non-linear / nonlinear）も照合対象に含める
    dehyph_ft = re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', raw_ft)
    if dehyph_ft != raw_ft:
        add_grams(dehyph_ft, add_g8_to=GF)
    nohyph_ft = re.sub(r'(\w)-(\w)', r'\1\2', dehyph_ft)
    if nohyph_ft != dehyph_ft:
        add_grams(nohyph_ft, add_g8_to=GF)
    nft += 1
assert nft == 393, f'expected 393 full texts, got {nft}'

GA = set()
TITLE_BY_KEY6 = collections.defaultdict(list)
TITLES_NORM = set()
for f in RAW:
    for doc in json.load(open(f, encoding='utf-8'))['docs']:
        abs_txt = doc.get('abstract') or ''
        add_grams(abs_txt, add_g8_to=GA)
        for t in doc.get('title') or []:
            w = W(t)
            if len(w) >= 6:
                nt = norm(t)
                TITLES_NORM.add(nt)
                key6 = ' '.join(w[:6])
                pat = re.compile(r'\W+'.join(map(re.escape, re.findall(r'\w+', t))), re.I)
                TITLE_BY_KEY6[key6].append((nt, pat))

GQ = set()
for q in QUOTES:
    add_grams(q, add_g8_to=GQ)

def mask_str(x):
    tk = toks(x)
    n = len(tk)
    if n < MASK_N:
        return x, 0
    cov = [False] * n
    for i in range(n - MASK_N + 1):
        if hash(' '.join(t[0] for t in tk[i:i + MASK_N])) in MG:
            for j in range(i, i + MASK_N):
                cov[j] = True
    if not any(cov):
        return x, 0
    out, last, i, k = [], 0, 0, 0
    while i < n:
        if cov[i]:
            j = i
            while j + 1 < n and cov[j + 1]:
                j += 1
            out.append(x[last:tk[i][1]])
            out.append('[…]')
            last = tk[j][2]
            k += j - i + 1
            i = j + 1
        else:
            i += 1
    out.append(x[last:])
    return ''.join(out), k

def mask_obj(x):
    if isinstance(x, dict):
        y, k = {}, 0
        for kk, v in x.items():
            if kk == 'quote_sha256':
                y[kk] = v
                continue
            y[kk], kv = mask_obj(v)
            k += kv
        return y, k
    if isinstance(x, list):
        y, k = [], 0
        for v in x:
            v2, kv = mask_obj(v)
            y.append(v2)
            k += kv
        return y, k
    if isinstance(x, str):
        return mask_str(x)
    return x, 0

def mask_titles_in_text(txt):
    w = W(txt)
    if len(w) < 6:
        return txt, 0
    seen_pats = []
    seen_nt = set()
    for i in range(len(w) - 5):
        k6 = ' '.join(w[i:i + 6])
        if k6 in TITLE_BY_KEY6:
            for nt, pat in TITLE_BY_KEY6[k6]:
                if nt not in seen_nt:
                    seen_nt.add(nt)
                    seen_pats.append(pat)
    k = 0
    for pat in seen_pats:
        if pat.search(txt):
            txt, kt = pat.subn('[title]', txt)
            k += kt
    return txt, k

MASKED = {}
DATA_DIRS = ('screening/', 'assignment/', 'cards/', 'judging/', 'posthoc/', 'aggregate/', 'd0/', 'sample/')
for rel in FILES:
    if not rel.startswith(DATA_DIRS):
        continue
    path = os.path.join(OUT, rel)
    txt = open(path, encoding='utf-8').read()
    k = 0
    if rel.endswith('.yaml'):
        obj, k = mask_obj(yaml.safe_load(txt))
        if k:
            txt = yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=1000)
    elif rel.endswith('.jsonl'):
        lines = []
        for l in txt.splitlines():
            if l.strip():
                o, kl = mask_obj(json.loads(l))
                k += kl
                lines.append(json.dumps(o, ensure_ascii=False) if kl else l)
            else:
                lines.append(l)
        if k:
            txt = '\n'.join(lines) + '\n'
    else:
        txt, k = mask_str(txt)
    if rel.startswith(('screening/', 'assignment/')):
        txt, kt = mask_titles_in_text(txt)
        k += kt
    if k:
        open(path, 'w', encoding='utf-8').write(txt)
        MASKED[rel] = k

if cleanup_ft:
    shutil.rmtree(FT, ignore_errors=True)

non_sa_words = sum(v for k, v in MASKED.items() if not k.startswith(('screening/', 'assignment/')))
non_sa_files = len([k for k in MASKED if not k.startswith(('screening/', 'assignment/'))])
print(f'伏せ字: 全文 {nft} 本と抄録・quote で {len(MASKED)} ファイル、{sum(MASKED.values())} 語（題は件数）を伏せた')

write('MASKING.md', f"""# Masking and Source-Text Minimization

Model-written text in this dataset (argument cards, judgments, post hoc analyses) sometimes repeats phrasing from the analysed publications.
As an engineering safeguard to reduce residual textual overlap (and not as a legal safe harbor or a determination of copyright status), every run of {MASK_N} or more consecutive words identical to one of the 393 main-sample papers' full texts (including de-hyphenated line breaks and hyphenation variants), to a quote taken from it during extraction, or to an abstract in the search results was replaced by `[…]`
({non_sa_words} words in {non_sa_files} files outside `screening/` and `assignment/`; matching on NFKC-normalised, lower-cased word tokens).
Paper titles (6 words or more) that appear verbatim in the screening and abstract-mapping files were replaced by `[title]`.
Unverified model-guessed titles in the blinding re-identification test (`judging/judgments_*/reid_*`) are kept as model outputs rather than retrieved metadata; see `judging/README.md` and `RIGHTS.md` for warnings and scope.
""")

# 9. 漏れの検査（抄録・quote・全文・題・quote 欄・バイナリ・abstract 欄）
MAX_RUN = int(os.environ.get('MAX_RUN', '11'))
def longest(words, G):
    best = run = 0
    for g in g8(words):
        if g in G:
            run += 1
            best = max(best, run + N8 - 1)
        else:
            run = 0
    return best

def find_title_hit(txt, words):
    if len(words) < 6:
        return ''
    nt = norm(txt)
    checked = set()
    for i in range(len(words) - 5):
        k6 = ' '.join(words[i:i + 6])
        if k6 in TITLE_BY_KEY6:
            for tnorm, _ in TITLE_BY_KEY6[k6]:
                if tnorm not in checked:
                    checked.add(tnorm)
                    if tnorm in nt:
                        return tnorm
    return ''

hits, rep = [], ['path\tlongest_run_abstract\tlongest_run_quote\tlongest_run_fulltext\ttitle']
for rel in FILES:
    fullp = os.path.join(OUT, rel)
    raw_bytes = open(fullp, 'rb').read()
    if b'\x00' in raw_bytes or b'\x0c' in raw_bytes:
        hits.append((rel, 'binary_or_formfeed', 0, 0, ''))
        continue
    try:
        txt = raw_bytes.decode('utf-8')
    except UnicodeDecodeError:
        hits.append((rel, 'non_utf8', 0, 0, ''))
        continue
    w = W(txt)
    la, lq, lf = longest(w, GA), longest(w, GQ), longest(w, GF)
    tt = find_title_hit(txt, w)
    if la >= N8 or lq >= N8 or lf >= N8 or tt:
        rep.append(f'{rel}\t{la}\t{lq}\t{lf}\t{bool(tt)}')
    is_data = rel.startswith(DATA_DIRS)
    bad_quote = is_data and bool(re.search(r'^\s*quote:', txt, re.M))
    bad_abstract = is_data and bool(re.search(r'"abstract"\s*:', txt))
    if (is_data and (la > MAX_RUN or lq > MAX_RUN or lf > MAX_RUN)) or (tt and rel.startswith(('screening/', 'assignment/'))) or bad_quote or bad_abstract:
        hits.append((rel, la, lq, lf, f'title={bool(tt)} quote={bad_quote} abs={bad_abstract}'))

# 9b. 段 3–4 および著者手持ち写し由来情報のゼロ混入検査（厳格ゲート）
# 抄録段階の選別・振り分け・層別履歴ファイル（bibcode 列のみ）は除外し、全文以降の全データで 0 件を強制する。
BIB_HISTORY_ALLOW = {
    'sample/node_sample_registered_438.tsv',
    'sample/node_sample_main_393.tsv',
    'sample/unavailable.tsv',
    'sample/fetch_failed.tsv',
    'sample/license_excluded.tsv',
    'posthoc/review_defense/no_stratum_400.tsv',
}
FORB_BID_PAT = re.compile(r'\b(?:' + '|'.join(re.escape(x) for x in sorted(FORBIDDEN_BLIND_IDS)) + r')\b')
FORB_BIB_PAT = re.compile(r'(?:' + '|'.join(re.escape(x) for x in sorted(FORBIDDEN_BIBS)) + r')')

tier34_hits = []
for rel in FILES:
    fullp = os.path.join(OUT, rel)
    txt = open(fullp, encoding='utf-8').read()
    # 1) 段 3–4 の blind_id は束のどこにも一切存在してはならない
    m_bid = FORB_BID_PAT.search(txt)
    if m_bid:
        tier34_hits.append((rel, 'forbidden_blind_id', m_bid.group(0)))
    # 2) 全文以降の全データファイルで段 3–4 の bibcode と author_copy は 0 件
    if rel.startswith(('cards/', 'judging/', 'aggregate/', 'd0/', 'posthoc/', 'sample/')) and rel not in BIB_HISTORY_ALLOW:
        m_bib = FORB_BIB_PAT.search(txt)
        if m_bib:
            tier34_hits.append((rel, 'forbidden_bibcode', m_bib.group(0)))
        if 'author_copy' in txt:
            tier34_hits.append((rel, 'author_copy_string', 'author_copy'))

# 9c. ローカル絶対パス（/Users/・iijimahr-agent）の残存検査（安全チェック用コードのリテラルは除く）
PATH_CHECK_ALLOW = {'code/work/2026-12-01_synthesis/prep_codex_merge.py', 'code/tools/make_release.py'}
for rel in FILES:
    if rel in PATH_CHECK_ALLOW:
        continue
    txt = open(os.path.join(OUT, rel), encoding='utf-8').read()
    if '/Users/' in txt or 'iijimahr-agent' in txt:
        hits.append((rel, 'local_path_leak', 0, 0, ''))

open(os.path.join(OUT, '..', os.path.basename(OUT.rstrip('/')) + '_leak_report.tsv'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
if hits or tier34_hits:
    for h in hits[:20]:
        print('漏れ:', *h)
    for h in tier34_hits[:20]:
        print('段3-4混入:', *h)
    sys.exit(f'検査失敗: 漏れ {len(hits)} 件、段3-4混入 {len(tier34_hits)} 件（MAX_RUN={MAX_RUN}）。束は {OUT} に残した（公開しない）。')

# 10. TERMINOLOGY_MAP・README・ライセンス・CITATION・MANIFEST
def build_terminology_map():
    cat = tomllib.load(open('doc/mechanism/categories.toml', 'rb'))
    layers_by_id = {x['id']: x for x in cat['layer']}
    forms_by_id = {x['id']: x for x in cat['form']}
    arrows_by_id = {x['id']: x for x in cat['arrow']}

    lines = [
        '# Terminology and Internal-Identifier Map (`TERMINOLOGY_MAP.md`)',
        '',
        'This document maps the human-readable physical and methodological terms used in the PASJ review paper',
        'to the internal identifiers, YAML/TSV column names, and enum values stored in this release repository.',
        'Because several short tokens (e.g., `inferred`, `high`, `minor`, `support`, `line`) appear in multiple pipeline stages with distinct meanings,',
        'the primary key is the pair **(Context, Internal ID)**.',
        '',
        '## 1. Spatial Regions and Height Codes',
        '',
        '| Internal ID | Context | Paper term (EN) | Notes / physical definition |',
        '|---|---|---|---|',
        '| `1` | Screening / taxonomy | Photosphere (part of base band) | Photospheric layer (~6,000 K) |',
        '| `2` | Screening / taxonomy | Photosphere to coronal base (part of base band) | Chromosphere and transition region |',
        '| `1--2`, `base`, `根元` | Aggregation / cards | Base band (photosphere–coronal base) | Primary target band of this review |',
        '| `3a` | Screening / taxonomy | Sub-Alfvénic corona (part of upper band) | Coronal base to the Alfvén radius |',
        '| `3b` | Screening / taxonomy | Outer corona (part of upper band) | Tens of solar radii |',
        '| `4` | Screening / taxonomy | Interplanetary space (part of upper band) | Beyond outer corona / solar wind |',
        '| `3a--4`, `upper`, `上空` | Aggregation / cards | Upper band (corona–solar wind) | Secondary band (requires base link in corpus) |',
        '',
        '## 2. Energy States (`node` = `form` × `layer`)',
        '',
        'In the paper, `node` is introduced in Sec. 3.2 as an energy state defined by an **energy form** (`form`, 24 types) and a **plasma regime** (`layer`, 6 regimes).',
        'Plasma regimes are classified by physical state rather than geometric altitude (e.g., cool prominence plasma is assigned to `chromosphere` regardless of height).',
        '',
        '### 2.1 Plasma Regimes (`layer`, 6 regimes)',
        '',
        '| Internal ID | Figure label | Vocabulary name |',
        '|---|---|---|',
    ]
    for lid in [x['id'] for x in cat['layer']]:
        fl = LAYER_LABEL.get(lid, lid).replace('\n', ' ')
        lines.append(f'| `{lid}` | {fl} | {layers_by_id[lid]["name"]} |')

    lines += [
        '',
        '### 2.2 Energy Forms (`form`, 24 types)',
        '',
        '| Internal ID | Figure label (Fig. 4) | Vocabulary name |',
        '|---|---|---|',
    ]
    for fid in [x['id'] for x in cat['form']]:
        fl = FORM_LABEL.get(fid, fid.replace('_', ' '))
        lines.append(f'| `{fid}` | {fl} | {forms_by_id[fid]["name"]} |')

    lines += [
        '',
        '## 3. Physical Process Vocabulary (`arrow`, 45 processes)',
        '',
        'In the paper, `arrow` is defined in Sec. 3.2 as an energy transport or conversion process and referred to in Sec. 4 and Figs. 6–7 using natural physical names.',
        'In Fig. 7 (energy pathway map), **circles** represent physical processes (`arrow`), and **directed links** represent consecutive processes reported within a single claim in primary papers (width proportional to the square root of independent research groups).',
        '',
        '| Internal ID (`arrow`) | Physical role (Figs. 6–7) | Paper / Figure label | Vocabulary full name |',
        '|---|---|---|---|',
    ]
    for role_name, ids_str in ROLE:
        for aid in ids_str.split():
            lbl = ARROW_LABEL.get(aid, aid.replace('_', ' '))
            vname = arrows_by_id[aid]['name'] if aid in arrows_by_id else lbl
            lines.append(f'| `{aid}` | {role_name} | {lbl} | {vname} |')

    lines += [
        '',
        '## 4. Search Queries, Screening Decisions, and Exclusion Codes',
        '',
        '| Internal ID | Context | Paper term (EN) | Notes |',
        '|---|---|---|---|',
        '| `main_arrow_v4` | `search/queries.yaml` | Solar-wind source query | Main query 1 (3,253 records) |',
        '| `root_v5` | `search/queries.yaml` | Lower-atmosphere energy-injection query | Main query 2 (7,229 records; full text printed in Sec. 3.1) |',
        '| `review_v5` | `search/queries.yaml` | Review-article query | Main query 3 (144 records) |',
        '| `widen_v6` | `search/queries.yaml` | Mechanism-agnostic widened query | Expanded query without mechanism terms (1,012 records) |',
        '| `include` / `exclude` / `unsure` | `screening/decisions.tsv` | Included / excluded / uncertain | Independent dual screening by two AI screeners |',
        '| `inferred` | Screening (`screening/decisions.tsv`) | One-step inferential retention | Record kept when a single inferential step links base transport to coronal/wind supply |',
        '| `X1` | Preprocessing | Duplicate record | Removed prior to AI screening (bibcode/DOI/arXiv ID) |',
        '| `X2` | Preprocessing | Non-article document type | Removed prior to AI screening (only refereed `doctype:article` kept) |',
        '| `X3` | Screening exclusion | Off-topic | Outside solar coronal heating / wind acceleration scope (e.g., other stars, CMEs, flares) |',
        '| `X4` | Screening exclusion | No energy-injection claim | Does not discuss a physical source/injection mechanism |',
        '| `X5` | Preprocessing / screening | Ineligible year or language | Pre-1940 or non-English |',
        '| `X6` | Full-text retrieval | Full text unavailable | Tracked separately in retrieval (`sample/unavailable.tsv`) |',
        '| `X7` | Screening exclusion | Outside target pathways (`other arrow`) | Coronal/kinetic heating only without lower-atmosphere injection |',
        '| `X8` | Screening exclusion | No lower-atmosphere link (`height outside base`) | Upper-atmosphere propagation/dissipation only |',
        '| `split` | Screening summary | Excluded for different reasons | Excluded by both screeners with different reason codes |',
        '| `unmapped` | `assignment/abstract_assignment.tsv` | Out-of-vocabulary free-text concepts | Process descriptions not matched to the 45-process vocabulary |',
        '',
        '## 5. Sampling and License Eligibility',
        '',
        '| Internal ID | Context | Paper term (EN) | Notes |',
        '|---|---|---|---|',
        '| `stratum` | `sample/node_sample_*.tsv` | Sampling stratum | 126 strata: non-thermal nodes + abstract-agreed candidate processes |',
        '| `rank < 10` (`k = 10`) | Sampling | Target cap per stratum ($k = 10$) | 0-indexed rank; available count $n_s$, sampled count $m_s$ |',
        '| `tier 1` | `sample/license_tiers.tsv` | Creative Commons (CC) licensed version | 121 papers in main sample (89 arXiv CC + 32 publisher CC) |',
        '| `tier 2` | `sample/license_tiers.tsv` | arXiv perpetual-license version | 272 papers in main sample |',
        '| `tier 3` | License audit (excluded) | Non-CC publisher free-access version | e.g., AAS Free Access; 72 removed in post-hoc switch |',
        '| `tier 4` | License audit (excluded) | Other unclear-license version | 26 removed in post-hoc switch |',
        '| `author_copy` | Fetch ledger (excluded) | Author-held copy | 0 papers in the 393-paper CC/arXiv main sample |',
        '| `no_source` / `fetch_failed` | Retrieval | No publicly accessible full text / download failed | Replaced iteratively by next rank in stratum |',
        '| `license_1` | `aggregate/cells_license_1.tsv` | CC-only sensitivity analysis | Restricted to the 121 CC-licensed (`tier 1`) papers |',
        '',
        '## 6. Argument Card YAML Schema and Appraisal Scales',
        '',
        '| Internal ID | Context | Paper / Fig. 5 term (EN) | Notes |',
        '|---|---|---|---|',
        '| `arrows` | Card YAML | `processes` (process sequence) | Ordered list of process IDs in a claim |',
        '| `height` | Card YAML | `region` (height band) | `base` or `upper` |',
        '| `dir` (`support`/`refute`/`compare`/`neutral`) | Card YAML | `stance` (claim stance) | Distinguishes claim direction from aggregated evidence state |',
        '| `loc` | Card YAML | `section` (source location) | Section/figure/page location in the paper |',
        '| `quote` → `quote_sha256` | Release scrubbing | Verbatim quotation hash | NFKC-normalised, lower-cased SHA-256 hash in release |',
        '| `inferred` | Card extraction | Inferred claim | Claim inferred during extraction rather than explicitly stated (excluded from main aggregation) |',
        '| `own_claim` (`yes`/`no`) | Appraisal JSONL | Own finding (`own_finding`) | Whether the claim reports the paper\'s own result rather than cited background |',
        '| `basis` (`direct_obs`/`indirect_obs`/`simulation`/`theory`/`none`) | Appraisal JSONL | Evidence basis | Type of supporting evidence for the claim |',
        '| `method`, `indirectness`, `imprecision`, `coherence`, `alternatives` (`alt`), `tuning` | Appraisal JSONL | Six GRADE/CERQual concerns | Rated `none`, `minor`, or `serious` |',
        '| `prediction_confirmed`, `multiple_lines` | Appraisal JSONL | Two upgrade factors | Prior prediction confirmed; corroboration by independent evidence lines |',
        '| `confidence` (`very_low`/`low`/`moderate`/`high`, 0–3) | Appraisal JSONL | Claim-level evidence confidence (0–3) | Distinct from post-hoc synthesis self-rated confidence and CLI reasoning effort |',
        '| `tested` (`tested`/`partly`/`untested`) | Appraisal JSONL | Observational comparison status (`obs_comparison`) | Directly tested, partly compared, or untested against observations |',
        '',
        '### Distinction Among Three Confidence / Effort Scales',
        '',
        '| Scale | Internal values | Context | Paper term |',
        '|---|---|---|---|',
        '| Claim-level evidence confidence | `very_low` (0), `low` (1), `moderate` (2), `high` (3) | `judging/judgments_*` | Claim confidence (0–3); mean $\\ge 1.5$ defines credible claims |',
        '| Synthesis self-rated confidence | `low`, `medium`, `high` | `posthoc/synthesis/` | Model self-rated confidence in post-hoc content synthesis |',
        '| Model execution effort | `reasoning effort: high` | Codex CLI (`GPT-6.2-sol`) | Reasoning-effort setting (execution metadata, not an evidence rating) |',
        '',
        '## 7. Aggregation, Evidence States, and Sensitivity Variant IDs',
        '',
        '| Internal ID | Context | Paper term (EN) | Notes |',
        '|---|---|---|---|',
        '| `line` | `aggregate/` | Independent research group | Connected component of co-authorship graph within each process–band cell |',
        '| `cell` | `aggregate/` | Process–band cell | 45 processes × 2 height bands = 90 cells |',
        '| `S`, `St`, `R`, `Rt` | `aggregate/cells_*.tsv` | $S, S_{\\rm t}, R, R_{\\rm t}$ | Independent groups with credible (mean conf. $\\ge 1.5$) supporting/refuting claims (`t` = `tested` or `partly`) |',
        '| `強い支持` / `strong_support` | Aggregation / D0 | *strong support* | $S_{\\rm t} \\ge 2$ and $R = 0$ |',
        '| `支持あり` / `support` | Aggregation / D0 | *support* | $S_{\\rm t} = 1$ and $R = 0$ |',
        '| `支持・反証の併存` / `support_and_refutation` | Aggregation / D0 | *support and refutation* | $S \\ge 1$ and $R \\ge 1$ |',
        '| `反証あり` / `refutation` | Aggregation / D0 | *refutation* | $R \\ge 1$ and $S = 0$ |',
        '| `強い反証` / `strong_refutation` | Aggregation / D0 | *strong refutation* | ($R_{\\rm t} \\ge 2$ or decisive refutation [mean $\\ge 2.5$ & `tested`]) and $S = 0$ |',
        '| `検証不足` / `insufficient` | Aggregation / D0 | *insufficient* | None of the above (records 3 sub-reasons: no claims, no credible claims, credible but untested) |',
        '| `model_codex` / `model_sonnet` | Sensitivity (prereg.) | Single appraiser (GPT-6.2-sol / Claude Sonnet 5.5 only) | Preregistered variants 1–2 |',
        '| `conf_min` | Sensitivity (prereg.) | Minimum of two models\' confidence | Preregistered variant 3 |',
        '| `with_inferred` | Sensitivity (prereg.) | Include inferred claims | Preregistered variant 4 |',
        '| `own_either_no` | Sensitivity (prereg.) | Strict own-finding filter (drop if either says no) | Preregistered variant 5 |',
        '| `indep_first_author` | Sensitivity (prereg.) | Groups defined by first author only | Preregistered variant 6 |',
        '| `thr_1.0` / `thr_2.0` | Sensitivity (prereg.) | Credible confidence threshold 1.0 / 2.0 | Preregistered variants 7–8 |',
        '| `strong_1` / `strong_3` | Sensitivity (prereg.) | *strong support* threshold 1 / 3 groups | Preregistered variants 9–10 |',
        '| `decisive_2.0` | Sensitivity (prereg.) | Decisive-refutation threshold 2.0 | Preregistered variant 11 |',
        '| `ref_tested_1` | Sensitivity (post-hoc) | Observationally compared refutation only ($R_{\\rm t} \\ge 1$) | Post-hoc refutation-symmetry variant 1 |',
        '| `ref_any_2` | Sensitivity (post-hoc) | Refutation $\\ge 2$ groups ($R \\ge 2$ or decisive) | Post-hoc refutation-symmetry variant 2 |',
        '| `ref_tested_2_or_dec` | Sensitivity (post-hoc) | Symmetric refutation ($R_{\\rm t} \\ge 2$ or decisive) | Post-hoc refutation-symmetry variant 3 |',
        '',
        '## 8. Post-Hoc Synthesis, No-Literature Baseline (`D0`), and Exploratory Labels',
        '',
        '| Internal ID | Context | Paper term (EN) | Notes |',
        '|---|---|---|---|',
        '| `D0` | `d0/` | No-literature baseline (prior rating without supplied papers) | 3 models × 3 runs across all 90 cells |',
        '| `has_support` / `refute_only` / `insufficient` | `d0` 3-way collapse | Three-category collapsed comparison | Collapses *strong support* + *support* + *support and refutation*, *refutation* + *strong refutation*, and *insufficient* |',
        '| `d0_probe` (`minor`) | `posthoc/review_defense/d0_probe/` | Post-hoc existence/sufficiency probe (incl. minor/partial caveats) | Base 45 cells with explicit existence vs. sufficiency separation |',
        '| `split_line` | `posthoc/synthesis/` | Block-split full-record synthesis | Splits large co-authorship groups across input chunks to avoid excerpting |',
        '| `supported` / `depends_on_context` / `insufficient_evidence` | `posthoc/synthesis/` | Existence/sufficiency supported / context-dependent / insufficient evidence | Post-hoc content synthesis verdict categories |',
        '| `propose`, `test`, `discriminate`, `measure`, `review`, `other` | `posthoc/aim_years/` | Six primary research aims | Abstract-level classification of 2,854 papers |',
        '| `simulation`, `observation`, `theory`, `review`, `analysis` | Card `type` | Five study types | `analysis` = statistical/secondary data analysis |',
        '| `decisive`, `suggestive`, `inconclusive` | `posthoc/discrimination_papers/` | Decisive / suggestive / inconclusive discrimination | Author-framed discrimination conclusions across 19 deep-read papers |',
        '| `upper_SR_2014` | `posthoc/review_defense/year_permutation_stats.tsv` | Upper-band *support and refutation* cell count up to 2014 | Only metric with one-sided permutation $p = 0.017$ |',
        '',
        '## 9. Preregistration Changelog and Methodological Notes',
        '',
        '- **Aggregation-rule preregistration**: Recorded in git history (`spec/HISTORY.txt`, commit `83db941`; pre-computation update `1b8f96d` removing the weakest-link rule for chains).',
        '- **Boundary alignment**: Mean claim confidence threshold is inclusive ($\\ge 1.5$), and the three sub-reasons for insufficient evidence are unified under *insufficient* (preserving sub-reason counts in `aggregate/cells_*.tsv`).',
        '- **Post-hoc sample switch**: Switched from the initially registered 438-paper sample to the 393-paper CC/arXiv-only sample after verifying the 14-cell difference (`sample/node_sample_registered_438.tsv` → `sample/node_sample_main_393.tsv`). Quality-audit subsamples (66 double-extracted, 44 re-judged, 50 re-identification) and the full-text comparator rate (53.2%) were conducted on the pre-switch sample; this release exposes only the 393-paper main-sample subsets (`cards/second_sonnet/`: 51 papers; `judging/judgments_*/rej_*`: 37 papers; `reid_*`: 33 papers).',
    ]
    return '\n'.join(lines) + '\n'

write('TERMINOLOGY_MAP.md', build_terminology_map())

write('judging/README.md', """# Judging and Blinding Verification Outputs

This directory contains blinded argument cards (`blinded_cards/`), the blind-ID mapping (`blind_id_to_bibcode.tsv`), the name replacement table (`blind_names.tsv`), and claim-level judgments (`judgments_codex/`, `judgments_sonnet/`) strictly filtered to the 393 CC/arXiv main-sample papers.

## Warning on re-identification test outputs (`judgments_*/reid_*`)

Re-identification outputs (`reid_*.jsonl`) are **unverified model predictions** collected solely to evaluate the effectiveness of blinding.
They frequently disagree across models and may contain **incorrect author names, affiliations, titles, journals, or publication years**.
They **must not be used as bibliographic records** or treated as factual metadata about any researcher or publication.

## Scope of model appraisals

The classifications and appraisals in `judgments_*` represent model-generated assessments under a specified protocol.
They evaluate the strength of evidence presented for specific physical processes and **do not constitute grades of individual papers or judgments about the competence, integrity, or scientific standing of individual researchers**.
We welcome scrutiny of individual classifications and interpretations—particularly from the authors of the original studies—via GitHub Issues or by direct email to the corresponding author (see the paper); verified feedback will be documented alongside the frozen protocol outputs.
""")

write('RIGHTS.md', """# Rights, Third-Party Content, and Disclaimers

This document clarifies the copyright, licensing, and usage boundaries of this repository. It is provided for transparency and scholarly hygiene and does not constitute legal advice.

## 1. Scope of licences

- **Data (original contributions)**: Licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0) **only to the extent that the contributor holds the relevant rights** (see `LICENSE-DATA`). This applies to the original selection, arrangement, taxonomy, structured annotations, protocol specifications, and analysis outputs where applicable.
- **Code (`code/`)**: Separately licensed under the MIT License (see `LICENSE-CODE` and `code/LICENSE`).
- **No licence over third-party content**: No licence is granted to third-party publications, third-party copyrighted material, bibliographic databases, or any other material for which the contributor does not hold licensing rights. No exclusive rights are asserted over facts, bibliographic identifiers, or public-domain material.

## 2. Source-text minimization and analysed publications

- **No source PDFs, abstracts, or verbatim quotes**: Full texts, retrieved abstracts, and verbatim evidence quotations (`quote`) from source publications are excluded from this release. Cards retain only source locations (`loc`) and normalised SHA-256 hashes (`quote_sha256`).
- **Automated overlap masking**: As an engineering safeguard, runs of 12 or more consecutive words matching main-sample full texts, quotes, or retrieved abstracts are replaced with `[…]` (see `MASKING.md`). Low lexical overlap and automated masking are engineering risk-reduction measures and do **not** constitute a legal safe harbor or a determination of copyright status, non-infringement, or non-adaptation.
- **Source licences of the 393 main-sample papers**:
  - **Creative Commons / public-domain papers (121 papers; tier 1)**: Includes 97 CC BY 4.0, 4 CC BY 3.0, 3 CC0, 3 public-domain, 9 CC BY-NC-ND (8 arXiv 4.0, 1 publisher 3.0), and 5 CC BY-NC-SA (4 arXiv 4.0, 1 arXiv 3.0) papers (`sample/license_tiers.tsv`, `sample/arxiv_license.tsv`).
  - **arXiv perpetual-license papers (272 papers; tier 2)**: Retrieved and analysed for research purposes under the arXiv API Terms of Use. The arXiv non-exclusive distribution licence grants distribution rights to arXiv rather than broad third-party redistribution rights to source manuscripts; accordingly, this release does not redistribute source PDFs or retrieved abstracts and is structured to publish independently designed physical-process metadata and evaluation outputs. This design description is not a legal determination of non-infringement or non-adaptation.
- **Bibliographic identifiers**: SciX bibcodes and public source URLs are included solely for scholarly reference and traceability.

## 3. Re-identification outputs (`judging/judgments_*/reid_*`)

Re-identification outputs are unverified model predictions collected solely to evaluate the effectiveness of blinding.
They may contain incorrect author names, affiliations, titles, and publication details and **must not be used as bibliographic records** (see `judging/README.md`).

## 4. Academic appraisal disclaimer and feedback from original authors

The classifications, argument cards, and appraisals in this repository represent model-generated assessments under a specified research protocol.
They **do not constitute grades of individual papers or judgments about the competence, integrity, or scientific standing of individual researchers**, and they may contain misreadings or oversimplifications.
We warmly welcome scrutiny of individual classifications and interpretations—particularly from the authors of the original studies—via GitHub Issues on https://github.com/iijimahr/2027_pasj_systematic_review or by direct email to the corresponding author (see the paper).
Identifying cases in which AI agents misinterpret scientific literature is itself an important scientific objective of this work; verified feedback and corrections will be documented alongside the frozen protocol outputs.
""")

write('README.md', f"""# Data and code for "Mapping the evidence for coronal heating and solar wind acceleration: a personal perspective and an AI-agent systematic evidence synthesis" (PASJ, submitted)

> **Note to authors of the analysed studies**
>
> This repository publishes experimental outputs of an AI-assisted systematic evidence synthesis protocol so that the behaviour and limitations of AI agents can be audited transparently. The structured summaries and appraisals are **not** grades of individual papers or researchers, and they may contain misreadings or oversimplifications. We warmly welcome scrutiny of individual classifications and interpretations—particularly from the authors of the original studies—via GitHub Issues or by direct email to the corresponding author (see the paper). Identifying cases in which AI agents misinterpret scientific literature is itself an important scientific objective of this work; verified feedback will be documented alongside the frozen protocol outputs.

Repository: https://github.com/iijimahr/2027_pasj_systematic_review

Contents (paths relative to this directory). Papers are identified by SciX bibcode (and source URL / PDF SHA-256 in `sample/fetch_ledger.tsv` for the 393 main-sample papers).
For a complete bidirectional mapping between the natural physical/methodological terms used in the manuscript and the internal identifiers/codes stored in these data files (height codes `1--2`/`3a--4`, all 45 `arrow` IDs, exclusion codes `X1`–`X8`, license tiers, `D0`, `split_line`, YAML keys, and sensitivity variant IDs), see **[`TERMINOLOGY_MAP.md`](TERMINOLOGY_MAP.md)**.
For rights boundaries, third-party content notices, and disclaimers, see **[`RIGHTS.md`](RIGHTS.md)**.

## Licensing, scope, and source-text minimization

- **Main sample (393 papers, CC / arXiv only)**: Following a post-hoc switch from the originally registered 438-paper sample to papers with documented open-access or research-use terms (121 Creative Commons / public-domain papers [89 arXiv + 32 publisher; see `sample/license_tiers.tsv` for exact CC variants including CC BY, CC BY-NC-ND, CC BY-NC-SA, and CC0/PD] and 272 arXiv default-license papers accessed for research use under the arXiv API Terms of Use; 0 author copies), all full-text-derived artefacts in this release (`sample/fetch_ledger.tsv`, `cards/`, `judging/`, `aggregate/`, `posthoc/`) are strictly restricted to the **393 CC/arXiv main-sample papers**. Note that the arXiv default licence grants distribution rights to arXiv rather than broad third-party redistribution rights; this release does not redistribute source texts.
- **Exclusion of tier 3–4 papers**: No PDF metadata, argument cards, blinded cards, judgments, re-judgments, re-identification outputs, paper-aim cards, discrimination verdicts, or synthesis outputs derived from the 98 excluded tier 3–4 papers (or any author copies) are included in this repository. Only bibcode-level audit trails of the pre-registered sample and the post-hoc switch (`sample/node_sample_registered_438.tsv`, `sample/license_excluded.tsv`, `sample/license_added.tsv`, `spec/`) are retained for transparency.
- **Source-text minimization**: This release excludes source PDFs, retrieved abstracts, retrieved title metadata, and verbatim evidence quotations (`quote`). Each argument card retains only the location (`loc`) and the SHA-256 of the NFKC-normalised, whitespace-collapsed, lower-cased quote (`quote_sha256`). Automated overlap detection and masking (12+ consecutive words) were applied as an engineering safeguard to reduce residual textual overlap with source publications (`MASKING.md`). These measures do not constitute a legal determination of copyright status, non-infringement, or non-adaptation. Unverified model-guessed titles in `judging/judgments_*/reid_*` are model outputs from the blinding test, not retrieved metadata (see warning below).
- **Academic appraisal disclaimer & feedback**: The classifications and appraisals in this repository represent model-generated assessments under a specified protocol. They do not constitute grades of individual papers or judgments about the competence, integrity, or scientific standing of individual researchers. Scrutiny and corrections—especially from authors of the analysed studies—are welcome via GitHub Issues or by direct email to the corresponding author (see the paper); verified feedback will be documented alongside the frozen protocol outputs.

## Directory overview

- `search/`: SciX search queries (`queries.yaml`, `*.json`), and SHA-256 and record counts of the raw results (raw JSON files are not included).
- `screening/decisions.tsv`: title/abstract screening by the two screeners (A = Anthropic Claude Opus 5.5, B = Anthropic Claude Sonnet 5.5), final criteria v0.7, {len(F)} records.
- `assignment/`: abstract-level mapping to nodes and arrows (two assigners), and paper aims classified from abstracts (`aim_abstract_opus/`, `aim_abstract_sonnet/`).
- `vocabulary/`: bottom-up vocabulary of nodes (`form x layer`) and 45 arrows (`categories.toml`, `terms.toml`, `tables.md`).
- `sample/`: stratified nested sample tables (`node_sample_registered_438.tsv`, `node_sample_main_393.tsv`; `rank < 10` defines the `k = 10` sample), unavailable papers (`unavailable.tsv`, `fetch_failed.tsv`), post-hoc license-switch trail (`license_excluded.tsv`, `license_added.tsv`), papers per stratum (`strata_counts.tsv`), and the 393-paper main-sample ledger (`fetch_ledger.tsv`), permission tiers (`license_tiers.tsv`), and arXiv OAI-PMH licenses (`arxiv_license.tsv`, 361 papers).
- `cards/`: scrubbed argument cards for the 393-paper main sample only (`quote` replaced by `quote_sha256`, `extractor_notes` removed):
  - `main_opus/` ({NC['cards/main_opus']} papers: 340 common + 53 license-replaced, extracted by Claude Opus 5.5)
  - `second_sonnet/` ({NC['cards/second_sonnet']} papers: the subset of the 66 double-extracted papers belonging to the 393-paper main sample, extracted by Claude Sonnet 5.5; 15 excluded tier 3–4 papers omitted)
  - `aim_side/` ({NC['cards/aim_side']} papers: card-side aim annotations for the 340 common papers; 98 excluded tier 3–4 papers omitted)
- `judging/`: blinded cards (`blinded_cards/`, 393 files), blind ID to bibcode map (`blind_id_to_bibcode.tsv`, 393 rows), name replacement table (`blind_names.tsv`), vocabulary (`vocab.md`), `README.md` (disclaimers), and judgments by OpenAI GPT-6.2-sol (`judgments_codex/`) and Anthropic Claude Sonnet 5.5 (`judgments_sonnet/`), filtered strictly to the 393 main-sample papers (`main_*`: 340 common papers; `repl_*`: 53 replacement papers; `rej_*`: {JSTATS['codex_rej'][2]} re-judged papers in the main sample; `reid_*`: {JSTATS['codex_reid'][2]} re-identification test papers in the main sample). **Warning**: `reid_*` outputs are unverified model predictions collected solely to evaluate blinding; they may contain incorrect author names, affiliations, titles, and publication details and must not be used as bibliographic records.
- `aggregate/`: evidence states per arrow x height band (`cells_main.tsv`, 90 cells), all 11 pre-registered sensitivity variants, temporal/review subsets, and the CC-only (`license_1`) sensitivity check (`summary.txt`, `stability.tsv`).
- `d0/`: prior-knowledge baseline (D0) evidence states assigned without papers by 3 models (GPT-6.2-sol, Claude Sonnet 5.5, Claude Opus 5.5) x 3 runs.
- `posthoc/`: post-hoc analyses on the 393-paper main sample:
  - `explore/`: cumulative publication-year re-aggregation and within-claim arrow chains (`chains.tsv`, `year_cumulative.tsv`, `summary.txt`).
  - `popularity/`: citation and popularity comparisons (`popularity.tsv`).
  - `aim_years/`: publication-period breakdown of abstract-level paper aims (`aim_years.tsv`).
  - `critical/`: leave-one-out sensitivity (`loo_cells.tsv`, `loo_papers.tsv`) and discrimination-paper comparisons filtered to the 393-paper main sample (`discrim_vs_main.tsv`).
  - `discrimination_papers/`: deep-read summaries of 19 CC/arXiv discrimination papers (all in the 393-paper main sample; quotes hashed).
  - `synthesis/`: Phase 2 content-based synthesis across all 84 non-empty cells (`main/opus`, `main/codex`, `summary_opus.tsv`, `summary_codex.tsv`), plus order-shuffle (`shuffle/opus`, 20 cells) and veto-paper removal (`veto/opus`, 9 cells) evaluations and job metadata.
  - `review_defense/`: post-hoc robustness checks (asymmetric refutation symmetrisation, independent-line chain thresholds, publication-year permutation tests, popularity-tertile refutation decomposition, 400 non-stratum paper audit, and the 3-model D0 existence/sufficiency probe).
- `prompts/`, `spec/` (protocol specifications and git history `HISTORY.txt`; aggregation-rule preregistration commit `83db941`), `code/`.
- `TERMINOLOGY_MAP.md`: bidirectional mapping between manuscript physical/methodological terms and repository internal identifiers (height codes, 45 processes, 24 forms, 6 layers, exclusion codes, license tiers, YAML schema, confidence scales, `D0`, `split_line`, and sensitivity variants).
- `RIGHTS.md`: rights boundaries, third-party content notices, source-licence summary, and appraisal disclaimers.
- `MASKING.md`: source-text minimization policy and overlap-masking counts.
- `MANIFEST.tsv`: SHA-256 and byte size of every file in this release.

## Licences and AI disclosure

- **Dual licence (`LICENSE`)**:
  - Data (original contributions outside `code/`, to the extent the contributor holds the relevant rights): CC BY 4.0 (`LICENSE-DATA`). No licence is granted to third-party publications or third-party copyrighted material (`RIGHTS.md`).
  - Code (`code/`): MIT (`LICENSE-CODE` and `code/LICENSE`).
- Model outputs were produced with Anthropic Claude Opus 5.5, Anthropic Claude Sonnet 5.5 (via `Claude Code`), and OpenAI GPT-6.2-sol (via `Codex CLI`); see the paper for exact roles and limitations.
""")

LICENSE_DATA_TEXT = """Except where otherwise indicated, original contributions to this dataset (everything except code/) are licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0), to the extent that the contributor holds the relevant rights:
https://creativecommons.org/licenses/by/4.0/

This license applies to the original selection, arrangement, annotations, classifications, and other research outputs in this repository, where applicable. No license is granted to third-party publications, third-party copyrighted material, or any other material for which the contributor does not hold licensing rights. Bibliographic identifiers are provided for scholarly reference and traceability. No exclusive rights are asserted over facts, public-domain material, or other content that is not protected by applicable intellectual property laws.

Software under code/ is separately licensed under the MIT License. See LICENSE-CODE and code/LICENSE. For additional third-party content notices and disclaimers, see RIGHTS.md.
"""

LICENSE_CODE_TEXT = """MIT License

Copyright (c) 2026 Haruhisa Iijima

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

write('LICENSE', """Dual-Licensed Repository (Data: CC BY 4.0 / Code: MIT)

This repository contains both research data and software under separate licences:

1. Data and documentation (everything outside code/):
   Licensed under CC BY 4.0, limited to original contributions for which the contributor holds the relevant rights.
   See LICENSE-DATA and RIGHTS.md for the exact scope and third-party content notices.

2. Software (code/):
   Licensed under the MIT License.
   See LICENSE-CODE and code/LICENSE.
""")
write('LICENSE-DATA', LICENSE_DATA_TEXT)
write('LICENSE-CODE', LICENSE_CODE_TEXT)
write('code/LICENSE', LICENSE_CODE_TEXT)
write('CITATION.cff', """cff-version: 1.2.0
type: dataset
message: "If you use these data or code, please cite the paper and this dataset. Original data contributions (outside code/) are licensed under CC-BY-4.0 (see LICENSE-DATA and RIGHTS.md); software under code/ is licensed under MIT (see LICENSE-CODE and code/LICENSE)."
title: "Data and code for: Mapping the evidence for coronal heating and solar wind acceleration: a personal perspective and an AI-agent systematic evidence synthesis"
authors:
  - family-names: Iijima
    given-names: Haruhisa
    orcid: "https://orcid.org/0000-0002-1007-181X"
license-url: "https://github.com/iijimahr/2027_pasj_systematic_review/blob/main/LICENSE"
repository-code: "https://github.com/iijimahr/2027_pasj_systematic_review"
""")

man = ['path\tsha256\tbytes']
for rel in sorted(FILES):
    b = open(os.path.join(OUT, rel), 'rb').read()
    man.append(f'{rel}\t{hashlib.sha256(b).hexdigest()}\t{len(b)}')
open(os.path.join(OUT, 'MANIFEST.tsv'), 'w', encoding='utf-8').write('\n'.join(man) + '\n')
print(f'完了: {len(FILES)} ファイル（+MANIFEST.tsv）、漏れ検査・段3-4ゼロ混入検査を通過（伏せ字 {sum(MASKED.values())}、照らした題 {len(TITLES_NORM)}、quote {len(QUOTES)}）→ {OUT}')
