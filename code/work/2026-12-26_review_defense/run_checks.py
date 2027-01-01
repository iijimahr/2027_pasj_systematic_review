"""issue/0055 査読防御の追加検証 ①〜⑥（事後分析、トークン 0）。

事前登録済みの主集約（work/2026-11-30_aggregate/）および既存判定データには一切書き込まず、
work/2026-12-26_review_defense/ 以下に独立して結果を出力する。

使い方: リポジトリの根で
  ~/.local/venvs/pdf/bin/python -I work/2026-12-26_review_defense/run_checks.py
"""
import collections
import csv
import glob
import json
import math
import os
import random
import re
import sys
import yaml

sys.path.insert(0, 'tools')
sys.dont_write_bytecode = True
import aggregate_arrows as A

BASE_DIR = 'work/2026-12-26_review_defense'
OUT_DIR = f'{BASE_DIR}/out'
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# 共通メタデータ読み込み（SciX 書誌・blind_id マップ・aim カード）
# ---------------------------------------------------------------------------
META = {}
for f in ['search/raw/2026-11-24_union_v5.json', 'search/raw/2026-11-26_widen_v6.json']:
    for d in json.load(open(f))['docs']:
        b = d['bibcode']
        if b not in META:
            META[b] = {
                'title': (d.get('title') or [''])[0],
                'authors': d.get('author') or [],
                'year': d.get('year') or b[:4],
                'pub': d.get('pub') or '',
                'cit': d.get('citation_count') or 0,
            }

# 主標本 393 本の bibcode → 目隠し ID（judge_run と judge_license の対応を合わせたもの、2026-12-29 から）
BIB_TO_BLIND = dict(A.B2K)

AIM_CARD = {}
for p in glob.glob('work/2026-11-27_card_discrim/out/card/*.yaml'):
    d = yaml.safe_load(open(p))
    AIM_CARD[d['card_id']] = d

# main の検算（既存 cells_main.tsv と 100% 一致を保証）
MAIN_ROWS = A.run(A.VARIANTS['main'])
MAIN = {(r['arrow'], r['band']): r for r in MAIN_ROWS}
DISK_MAIN = {
    (r['arrow'], r['band']): r
    for r in csv.DictReader(open('work/2026-11-30_aggregate/out/cells_main.tsv'), delimiter='\t')
}
for k, r in MAIN.items():
    assert r['stage'] == DISK_MAIN[k]['stage'], (k, r['stage'], DISK_MAIN[k]['stage'])
    assert int(r['S']) == int(DISK_MAIN[k]['S']) and int(r['R']) == int(DISK_MAIN[k]['R'])

# 抄録人気（arrow ごと）
POP = {
    r['stratum'][6:]: int(r['abstract_stage'])
    for r in csv.DictReader(open('manuscript/generated/strata_counts.tsv'), delimiter='\t')
    if r['stratum'].startswith('arrow:')
}


def und(b):
    return b.replace('&', '_')


# ===========================================================================
# ① 1 系統拒否権 8 マス＋境界 30 マス周辺の人間原文照合用リスト抽出
# ===========================================================================
def run_check1():
    loo = list(csv.DictReader(open('work/2026-12-01_critical/out/loo_cells.tsv'), delimiter='\t'))
    # 主張ルックアップ
    cl_by_bib = collections.defaultdict(list)
    for c in A.CL:
        cl_by_bib[c['bib']].append(c)

    veto8 = [r for r in loo if r['main'] == '支持・反証の併存' and r['without'] == '強い支持']
    ref_other = [r for r in loo if r not in veto8 and 'refute:' in r['paper_dirs']]
    sup_only = [r for r in loo if r not in veto8 and 'refute:' not in r['paper_dirs']]

    # veto8 の順序: Rt=0（未検証）を先に、次に arrow 順
    veto8.sort(key=lambda r: (int(MAIN[(r['arrow'], r['band'])]['Rt']), r['arrow'], r['band']))
    ref_other.sort(key=lambda r: (r['main'], r['arrow'], r['band']))

    tsv_rows = []
    md = []
    md.append('# 1 系統拒否権 8 マスおよび LOO 境界論文の人間原文照合シート（事後検証 ①）')
    md.append('')
    md.append('- 目的: 二重抽出 66 本で見つかった背景・引用の誤認（片側抽出の 34–54%）が、1 系統拒否権や境界マスの「偽反証」を生んでいないかを著者が原文 PDF と直接照合するための作業シート。')
    md.append(f'- 対象件数: LOO 変化 32 件（28 本・30 マス）のうち、**Tier A（1 系統拒否権 8 マス＝8 本）**、**Tier B（その他の反証関与境界 10 マス＝7 本追加、重複除き計 15 本・18 マス）**、Tier C（参考：支持 1 本依存 14 マス＝13 本）。')
    md.append('')

    def render_section(title, items, tier_label, expand_claims=True):
        md.append(f'## {title}')
        md.append('')
        for idx, r in enumerate(items, 1):
            bib = r['bibcode']
            arrow = r['arrow']
            band = r['band']
            mcell = MAIN[(arrow, band)]
            meta = META.get(bib, {})
            pdf_rel = f'paper/bulk/{und(bib)}.pdf'
            pdf_exists = os.path.exists(pdf_rel)
            first_au = meta.get('authors', ['?'])[0] if meta.get('authors') else '?'
            n_au = len(meta.get('authors', []))
            au_str = f'{first_au} et al. ({n_au})' if n_au > 1 else first_au

            # 該当論文のその (arrow, band) における主張を全部拾う
            matching = [
                c for c in cl_by_bib[bib]
                if arrow in c['arrows'] and c['band'] == band
                and c['type'] != 'review' and c['stated'] != 'inferred'
                and not all(c['own'][m] == 'no' for m in ('codex', 'sonnet'))
                and c['dir'] in ('support', 'refute')
            ]
            ref_claims = [c for c in matching if c['dir'] == 'refute']

            if expand_claims:
                tag = '【未検証 Rt=0】' if (tier_label == 'TierA' and int(mcell['Rt']) == 0) else ''
                md.append(f"### {tier_label}-{idx}. `{arrow}` [{band}] {tag} — `{bib}`")
                md.append(f"- 状態変化: `{r['main']}` →（この論文を除くと）`{r['without']}`（主集約 `S/St={mcell['S']}/{mcell['St']}`, `R/Rt={mcell['R']}/{mcell['Rt']}`, 系統={mcell['lines']}）")
                md.append(f"- 書誌: {au_str} ({meta.get('year', '?')}), *{meta.get('title', '?')}*（{meta.get('pub', '')}）")
                md.append(f"- PDF: `{pdf_rel}`（{'あり' if pdf_exists else 'なし'}）")
                md.append(f"- 当該マスの論文内主張内訳: `{r['paper_dirs']}`（有効 support/refute {len(matching)} 件、うち refute {len(ref_claims)} 件）")
                for c in (ref_claims if ref_claims else matching):
                    bid = BIB_TO_BLIND[bib]
                    jc = A.JD['codex'][(bid, c['claim'])]
                    js = A.JD['sonnet'][(bid, c['claim'])]
                    card_c = A.CARDS[(bib, c['claim'])]
                    mean_conf = (c['c']['codex'] + c['c']['sonnet']) / 2
                    min_tst = min(c['t']['codex'], c['t']['sonnet'])
                    tst_name = {0: 'untested', 1: 'partly', 2: 'tested'}[min_tst]
                    loc = card_c.get('loc') or {}
                    loc_str = ', '.join(f'{k}:{v}' for k, v in loc.items() if v)
                    quote = (card_c.get('quote') or '').replace('\n', ' ').strip()
                    stmt = (card_c.get('statement') or '').replace('\n', ' ').strip()
                    scope = card_c.get('scope') or {}
                    md.append(f"  - **{c['claim']}** (`{c['dir']}`, conf mean={mean_conf:.1f} [GPT={jc['confidence']}, Sonnet={js['confidence']}], tested min={tst_name} [GPT={jc.get('tested')}, Sonnet={js.get('tested')}], own=[GPT={jc.get('own_claim')}, Sonnet={js.get('own_claim')}])")
                    md.append(f"    - `scope`: height={scope.get('height')}, region={scope.get('region')}, params={scope.get('parameters')}")
                    md.append(f"    - `statement`: {stmt}")
                    md.append(f"    - `loc`: {loc_str}")
                    md.append(f"    - `quote`: \"{quote}\"")
                    tsv_rows.append({
                        'tier': tier_label,
                        'arrow': arrow,
                        'band': band,
                        'main_stage': r['main'],
                        'without_stage': r['without'],
                        'S': mcell['S'],
                        'St': mcell['St'],
                        'R': mcell['R'],
                        'Rt': mcell['Rt'],
                        'bibcode': bib,
                        'year': meta.get('year', ''),
                        'first_author': first_au,
                        'title': meta.get('title', ''),
                        'pdf_path': pdf_rel,
                        'claim_id': c['claim'],
                        'direction': c['dir'],
                        'conf_mean': f'{mean_conf:.1f}',
                        'conf_gpt': jc['confidence'],
                        'conf_sonnet': js['confidence'],
                        'tested_min': tst_name,
                        'loc': loc_str,
                        'statement': stmt,
                        'human_verdict': '',
                        'human_note': '',
                    })
                md.append('- 照合結果: `[ ] 正しい自己反証` / `[ ] 背景・引用の誤認` / `[ ] 向き・arrow 誤り` / `[ ] 確信度・検証判定の過大評価`（メモ: ）')
                md.append('')
            else:
                tsv_rows.append({
                    'tier': tier_label,
                    'arrow': arrow,
                    'band': band,
                    'main_stage': r['main'],
                    'without_stage': r['without'],
                    'S': mcell['S'],
                    'St': mcell['St'],
                    'R': mcell['R'],
                    'Rt': mcell['Rt'],
                    'bibcode': bib,
                    'year': meta.get('year', ''),
                    'first_author': first_au,
                    'title': meta.get('title', ''),
                    'pdf_path': pdf_rel,
                    'claim_id': ';'.join(c['claim'] for c in matching),
                    'direction': 'support_only',
                    'conf_mean': '',
                    'conf_gpt': '',
                    'conf_sonnet': '',
                    'tested_min': '',
                    'loc': '',
                    'statement': '',
                    'human_verdict': '',
                    'human_note': '',
                })

    render_section('Tier A: 1 系統拒否権 8 マス（8 本、最優先）', veto8, 'TierA', expand_claims=True)
    render_section('Tier B: その他の反証関与境界 10 マス（7 本追加、計 15 本）', ref_other, 'TierB', expand_claims=True)

    md.append('## Tier C: 参考（支持 1 本依存の境界 14 マス・13 本）')
    md.append('')
    md.append('| arrow | 帯 | 主集約 → 除外後 | bibcode | 年 | 筆頭著者 | PDF |')
    md.append('|---|---|---|---|---|---|---|')
    render_section('', sup_only, 'TierC', expand_claims=False)
    for r in sup_only:
        bib = r['bibcode']
        meta = META.get(bib, {})
        first_au = meta.get('authors', ['?'])[0] if meta.get('authors') else '?'
        md.append(f"| `{r['arrow']}` | {r['band']} | {r['main']} → {r['without']} | `{bib}` | {meta.get('year', '?')} | {first_au} | `paper/bulk/{und(bib)}.pdf` |")
    md.append('')

    # 著者が照合を書き込んだシートは上書きしない（チェックか、メモの記入があれば別名で書く）
    sheet = f'{BASE_DIR}/human_verification_sheet.md'
    if os.path.exists(sheet):
        cur = open(sheet).read()
        if '[x]' in cur.lower() or re.search(r'（メモ: [^）]', cur):
            sheet = f'{BASE_DIR}/human_verification_sheet_new.md'
            print(f'  著者の記入があるので {sheet} に書く')
    with open(sheet, 'w') as f:
        f.write('\n'.join(md))
    with open(f'{OUT_DIR}/human_verification.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(tsv_rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(tsv_rows)

    print(f'[Check 1] Tier A: {len(veto8)} cells ({len({r["bibcode"] for r in veto8})} papers), '
          f'Tier B: {len(ref_other)} cells ({len({r["bibcode"] for r in ref_other} - {r["bibcode"] for r in veto8})} added papers, '
          f'total unique refute-LOO papers={len({r["bibcode"] for r in veto8 + ref_other})}), '
          f'Tier C: {len(sup_only)} cells')


# ===========================================================================
# ② 集約規則の反証対称化感度分析（Rt >= 1, Rt >= 2, Rt >= 2 + dec, R >= 2）
# ===========================================================================
def run_check2():
    # main と同じ前処理（主張選択・系統構築・S/St/R/Rt/dec 計算）を再利用し、段階写像のみ差し替え
    P = dict(A.BASE)
    ms = P['models']
    cv = lambda c: sum(c['c'][m] for m in ms) / len(ms)
    tv = lambda c: min(c['t'][m] for m in ms)

    use = [
        c for c in A.CL
        if c['band'] is not None
        and c['type'] != 'review'
        and c['stated'] != 'inferred'
        and not all(c['own'][m] == 'no' for m in ms)
    ]

    # 各マスの S, St, R, Rt, dec, has_sr, has_strong を一度計算
    cell_stats = {}
    for a in A.ARROWS:
        for band in A.BANDS:
            cs = [c for c in use if a in c['arrows'] and c['band'] == band]
            sr = [c for c in cs if c['dir'] in ('support', 'refute')]
            L = A.lines_of({c['bib'] for c in sr}, P['indep']) if sr else []
            S = St = R = Rt = 0
            dec = False
            for line in L:
                ls = set(line)
                for d in ('support', 'refute'):
                    x = [c for c in sr if c['bib'] in ls and c['dir'] == d]
                    if not x:
                        continue
                    strong = [c for c in x if cv(c) >= P['thr']]
                    if strong:
                        tested = any(tv(c) >= 1 for c in strong)
                        if d == 'support':
                            S += 1
                            St += tested
                        else:
                            R += 1
                            Rt += tested
                    if d == 'refute' and any(cv(c) >= P['decisive'] and tv(c) == 2 for c in x):
                        dec = True
            cell_stats[(a, band)] = dict(S=S, St=St, R=R, Rt=Rt, dec=dec, sr=bool(sr),
                                         any_strong=any(cv(c) >= P['thr'] for c in sr))

    def classify(st, rule):
        S, St, R, Rt, dec = st['S'], st['St'], st['R'], st['Rt'], st['dec']
        if rule == 'main':
            if (Rt >= 2 or dec) and S == 0: return '強い反証'
            if S >= 1 and R >= 1: return '支持・反証の併存'
            if St >= 2 and R == 0: return '強い支持'
            if St >= 1 and R == 0: return '支持あり'
            if R >= 1 and S == 0: return '反証あり'
            return '検証不足'
        elif rule == 'ref_tested_1':
            # 反証も検証済み（Rt >= 1）を要求
            if (Rt >= 2 or dec) and S == 0: return '強い反証'
            if S >= 1 and Rt >= 1: return '支持・反証の併存'
            if St >= 2 and Rt == 0: return '強い支持'
            if St >= 1 and Rt == 0: return '支持あり'
            if Rt >= 1 and S == 0: return '反証あり'
            return '検証不足'
        elif rule == 'ref_tested_2_or_dec':
            # 支持 St >= 2 と対称に、反証も Rt >= 2（または決定的反証）で併存へ
            r_eff = (Rt >= 2 or dec)
            if r_eff and S == 0: return '強い反証'
            if S >= 1 and r_eff: return '支持・反証の併存'
            if St >= 2 and not r_eff: return '強い支持'
            if St >= 1 and not r_eff: return '支持あり'
            if Rt >= 1 and S == 0: return '反証あり'
            return '検証不足'
        elif rule == 'ref_tested_2_strict':
            # 決定的反証バイパスも外した純粋対称 Rt >= 2
            r_eff = (Rt >= 2)
            if r_eff and S == 0: return '強い反証'
            if S >= 1 and r_eff: return '支持・反証の併存'
            if St >= 2 and not r_eff: return '強い支持'
            if St >= 1 and not r_eff: return '支持あり'
            if Rt >= 1 and S == 0: return '反証あり'
            return '検証不足'
        elif rule == 'ref_any_2':
            # 検証有無は問わず、有力反証 2 系統以上（R >= 2）で併存へ（1 系統拒否権解除）
            r_eff = (R >= 2 or dec)
            if (Rt >= 2 or dec) and S == 0: return '強い反証'
            if S >= 1 and r_eff: return '支持・反証の併存'
            if St >= 2 and not r_eff: return '強い支持'
            if St >= 1 and not r_eff: return '支持あり'
            if R >= 1 and S == 0: return '反証あり'
            return '検証不足'
        raise ValueError(rule)

    # main 一致チェック
    for k, st in cell_stats.items():
        assert classify(st, 'main') == MAIN[k]['stage']

    top10_arrows = [a for a, _ in sorted(POP.items(), key=lambda kv: -kv[1])[:10]]
    rules = [
        ('main', '現行（R >= 1 で併存）'),
        ('ref_tested_1', '反証も検証済み限定（Rt >= 1）'),
        ('ref_any_2', '反証 2 系統以上（R >= 2 または dec）'),
        ('ref_tested_2_or_dec', '検証済み反証 2 系統以上（Rt >= 2 または dec）'),
        ('ref_tested_2_strict', '純粋対称（Rt >= 2 のみ、dec なし）'),
    ]

    summary_rows = []
    diff_rows = []
    print('\n[Check 2] 反証対称化感度分析:')
    print(f'  抄録人気上位 10 arrow: {", ".join(top10_arrows)}')
    for rule, desc in rules:
        for band in A.BANDS:
            cnt = collections.Counter()
            diffs = []
            for a in A.ARROWS:
                k = (a, band)
                stg = classify(cell_stats[k], rule)
                cnt[stg] += 1
                if stg != MAIN[k]['stage']:
                    diffs.append((a, MAIN[k]['stage'], stg, cell_stats[k]))
                    diff_rows.append({
                        'rule': rule,
                        'band': band,
                        'arrow': a,
                        'main_stage': MAIN[k]['stage'],
                        'new_stage': stg,
                        'S': cell_stats[k]['S'],
                        'St': cell_stats[k]['St'],
                        'R': cell_stats[k]['R'],
                        'Rt': cell_stats[k]['Rt'],
                        'dec': int(cell_stats[k]['dec']),
                    })
            top10_sr = sum(1 for a in top10_arrows if classify(cell_stats[(a, band)], rule) == '支持・反証の併存')
            summary_rows.append({
                'rule': rule,
                'desc': desc,
                'band': band,
                'diff_from_main': len(diffs),
                'strong_support': cnt['強い支持'],
                'support': cnt['支持あり'],
                'support_and_refutation': cnt['支持・反証の併存'],
                'refutation': cnt['反証あり'],
                'strong_refutation': cnt['強い反証'],
                'insufficient': cnt['検証不足'],
                'top10_support_and_refutation': top10_sr,
            })
        b_row = [r for r in summary_rows if r['rule'] == rule and r['band'] == '根元'][0]
        u_row = [r for r in summary_rows if r['rule'] == rule and r['band'] == '上空'][0]
        print(f"  {rule:22s} 変化(根元/上空)={b_row['diff_from_main']:2d}/{u_row['diff_from_main']:2d} | "
              f"根元[SS={b_row['strong_support']:2d} S={b_row['support']:2d} SR={b_row['support_and_refutation']:2d} R={b_row['refutation']} I={b_row['insufficient']:2d}] "
              f"top10 SR={b_row['top10_support_and_refutation']:2d}/10 | "
              f"上空[SS={u_row['strong_support']:2d} S={u_row['support']:2d} SR={u_row['support_and_refutation']:2d} R={u_row['refutation']} I={u_row['insufficient']:2d}]")

    with open(f'{OUT_DIR}/refutation_symmetry.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(summary_rows)
    with open(f'{OUT_DIR}/refutation_symmetry_diffs.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(diff_rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(diff_rows)


# ===========================================================================
# ③ Key figure F09（連なり地図）の独立系統数版再集計
# ===========================================================================
def run_check3():
    # 現行 explore_aggregate.py と同一の連続定義で全対を抽出し、bibcode とレビュー有無を紐付ける
    paper_type = {}
    for c in A.CL:
        paper_type[c['bib']] = c['type']

    pair_claims_all = collections.Counter()
    pair_claims_norev = collections.Counter()
    pair_bibs_all = collections.defaultdict(set)
    pair_bibs_norev = collections.defaultdict(set)

    for (bib, cid), card in A.CARDS.items():
        ps = card.get('process') or []
        seq = []
        seqs = []
        for p in ps:
            if seq and seq[-1].get('to') == p.get('from'):
                seq.append(p)
            else:
                if len(seq) >= 2:
                    seqs.append([q['arrow'] for q in seq])
                seq = [p]
        if len(seq) >= 2:
            seqs.append([q['arrow'] for q in seq])
        is_rev = (paper_type.get(bib) == 'review')
        for s in seqs:
            for a, b in zip(s, s[1:]):
                if a != b:
                    pair_claims_all[(a, b)] += 1
                    pair_bibs_all[(a, b)].add(bib)
                    if not is_rev:
                        pair_claims_norev[(a, b)] += 1
                        pair_bibs_norev[(a, b)].add(bib)

    # 現行 chains.tsv との一致検証
    disk_pair = collections.Counter()
    for r in csv.DictReader(open('work/2026-11-30_explore/out/chains.tsv'), delimiter='\t'):
        seq = [x.strip() for x in r['chain'].split('>')]
        for a, b in zip(seq, seq[1:]):
            if a != b:
                disk_pair[(a, b)] += int(r['count'])
    assert disk_pair == pair_claims_all, 'chains.tsv mismatch!'

    rows = []
    for (a, b), n_all in sorted(pair_claims_all.items(), key=lambda kv: (-kv[1], kv[0])):
        bibs_all = pair_bibs_all[(a, b)]
        bibs_nr = pair_bibs_norev[(a, b)]
        lines_all = len(A.lines_of(bibs_all, 'any_author')) if bibs_all else 0
        lines_nr = len(A.lines_of(bibs_nr, 'any_author')) if bibs_nr else 0
        lines_fa = len(A.lines_of(bibs_all, 'first_author')) if bibs_all else 0
        rows.append({
            'from_arrow': a,
            'to_arrow': b,
            'claims_all': n_all,
            'claims_norev': pair_claims_norev[(a, b)],
            'papers_all': len(bibs_all),
            'papers_norev': len(bibs_nr),
            'lines_all': lines_all,
            'lines_norev': lines_nr,
            'lines_first_author': lines_fa,
        })

    with open(f'{OUT_DIR}/chains_lines.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(rows)

    # 混成橋（magnetic release -> wave transport）と欠落矢印の確認
    from arrow_roles import ROLE
    role_of = {v: name for name, ids in ROLE for v in ids.split()}
    mag_rel = {v for v, rn in role_of.items() if rn == 'magnetic release'}
    wave_tr = {v for v, rn in role_of.items() if rn == 'wave transport'}

    print('\n[Check 3] F09 連なり地図の独立系統数版再集計:')
    thr_rows = []
    for label, pred in [
        ('現行 claims_all >= 5', lambda r: r['claims_all'] >= 5),
        ('lines_all >= 2', lambda r: r['lines_all'] >= 2),
        ('lines_all >= 3', lambda r: r['lines_all'] >= 3),
        ('lines_all >= 4', lambda r: r['lines_all'] >= 4),
        ('lines_norev >= 2', lambda r: r['lines_norev'] >= 2),
        ('lines_norev >= 3', lambda r: r['lines_norev'] >= 3),
    ]:
        E = [r for r in rows if pred(r)]
        V = {r['from_arrow'] for r in E} | {r['to_arrow'] for r in E}
        ind_out = [r for r in E if r['from_arrow'] == 'ion_neutral_damping']
        ind_in = [r for r in E if r['to_arrow'] == 'ion_neutral_damping']
        pm_in = [r for r in E if r['to_arrow'] == 'phase_mixing']
        pm_out = [r for r in E if r['from_arrow'] == 'phase_mixing']
        bridge = [r for r in E if r['from_arrow'] in mag_rel and r['to_arrow'] in wave_tr]
        bridge_bibs = set()
        for r in bridge:
            bridge_bibs |= pair_bibs_all[(r['from_arrow'], r['to_arrow'])]
        bridge_lines = len(A.lines_of(bridge_bibs, 'any_author')) if bridge_bibs else 0
        thr_rows.append({
            'criterion': label,
            'edges': len(E),
            'arrows': len(V),
            'ion_neutral_damping_in': len(ind_in),
            'ion_neutral_damping_out': len(ind_out),
            'phase_mixing_in': len(pm_in),
            'phase_mixing_out': len(pm_out),
            'mag_to_wave_edges': len(bridge),
            'mag_to_wave_claims': sum(r['claims_all'] for r in bridge),
            'mag_to_wave_unique_papers': len(bridge_bibs),
            'mag_to_wave_unique_lines': bridge_lines,
        })
        print(f"  {label:22s}: 辺={len(E):3d}, arrow={len(V):2d} | "
              f"ion_neutral_damping(in={len(ind_in)}, out={len(ind_out)}) | "
              f"phase_mixing(in={len(pm_in)}, out={len(pm_out)}) | "
              f"mag→wave: 辺={len(bridge)}, 主張={sum(r['claims_all'] for r in bridge)}, "
              f"論文={len(bridge_bibs)}, 独立系統={bridge_lines}")

    print('  主な magnetic release → wave transport 対:')
    for r in rows:
        if r['from_arrow'] in mag_rel and r['to_arrow'] in wave_tr and r['claims_all'] >= 2:
            print(f"    {r['from_arrow']:26s} → {r['to_arrow']:22s}  claims={r['claims_all']:2d} (nr={r['claims_norev']:2d})  papers={r['papers_all']:2d}  lines={r['lines_all']:2d} (nr={r['lines_norev']:2d})")

    print('  ion_neutral_damping の全出口対（閾値なし）:')
    for r in rows:
        if r['from_arrow'] == 'ion_neutral_damping':
            print(f"    ion_neutral_damping → {r['to_arrow']:26s}  claims={r['claims_all']:2d}  papers={r['papers_all']:2d}  lines={r['lines_all']:2d}")
    print('  phase_mixing の全入口対（閾値なし）:')
    for r in rows:
        if r['to_arrow'] == 'phase_mixing':
            print(f"    {r['from_arrow']:26s} → phase_mixing  claims={r['claims_all']:2d}  papers={r['papers_all']:2d}  lines={r['lines_all']:2d}")

    with open(f'{OUT_DIR}/chains_thresholds.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(thr_rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(thr_rows)


# ===========================================================================
# ④ 累積年代推移（F06）の出版年ランダム置換検定（1,000 回）
# ===========================================================================
def run_check4(n_perm=1000, seed=20261226):
    # 高速化のため、主張を (arrow, band) ごとに前処理し、論文ごとの (S_flag, St_flag, R_flag, Rt_flag, dec_flag, has_sr) を事前計算
    P = dict(A.BASE)
    ms = P['models']
    cv = lambda c: sum(c['c'][m] for m in ms) / len(ms)
    tv = lambda c: min(c['t'][m] for m in ms)

    use = [
        c for c in A.CL
        if c['band'] is not None
        and c['type'] != 'review'
        and c['stated'] != 'inferred'
        and not all(c['own'][m] == 'no' for m in ms)
        and c['dir'] in ('support', 'refute')
    ]

    # 論文リスト（レビュー除く全 417 本の出版年を置換対象にする）
    all_nonrev_bibs = sorted({c['bib'] for c in A.CL if c['type'] != 'review'})
    obs_years = {b: int(b[:4]) for b in all_nonrev_bibs}
    year_pool = [obs_years[b] for b in all_nonrev_bibs]

    # 各マス (arrow, band) で論文単位の貢献フラグを前計算
    # 注意: 著者共有連結成分は「その時点までに含まれる論文集合」で変わるため、
    # 各マス・各カットオフで A.lines_of と等価な Union-Find を実行する
    cell_papers = {}
    for a in A.ARROWS:
        for band in A.BANDS:
            by_bib = collections.defaultdict(list)
            for c in use:
                if a in c['arrows'] and c['band'] == band:
                    by_bib[c['bib']].append(c)
            pinfo = {}
            for bib, cs in by_bib.items():
                s_strong = any(c['dir'] == 'support' and cv(c) >= P['thr'] for c in cs)
                st_strong = any(c['dir'] == 'support' and cv(c) >= P['thr'] and tv(c) >= 1 for c in cs)
                r_strong = any(c['dir'] == 'refute' and cv(c) >= P['thr'] for c in cs)
                rt_strong = any(c['dir'] == 'refute' and cv(c) >= P['thr'] and tv(c) >= 1 for c in cs)
                dec = any(c['dir'] == 'refute' and cv(c) >= P['decisive'] and tv(c) == 2 for c in cs)
                pinfo[bib] = (s_strong, st_strong, r_strong, rt_strong, dec, set(A.AU.get(bib, [])) or {bib})
            cell_papers[(a, band)] = pinfo

    cuts = [1999, 2004, 2009, 2014, 2019, 2026]

    def eval_cumulative(ymap):
        # res[band][cut][stage] = count
        res = {b: {y: collections.Counter() for y in cuts} for b in A.BANDS}
        for (a, band), pinfo in cell_papers.items():
            if not pinfo:
                for y in cuts:
                    res[band][y]['検証不足'] += 1
                continue
            for y in cuts:
                sub = [b for b in pinfo if ymap[b] <= y]
                if not sub:
                    res[band][y]['検証不足'] += 1
                    continue
                # Union-Find on sub
                par = {b: b for b in sub}
                def find(x):
                    while par[x] != x:
                        par[x] = par[par[x]]
                        x = par[x]
                    return x
                owner = {}
                for b in sub:
                    for au in pinfo[b][5]:
                        if au in owner:
                            par[find(b)] = find(owner[au])
                        else:
                            owner[au] = b
                groups = collections.defaultdict(list)
                for b in sub:
                    groups[find(b)].append(b)
                S = St = R = Rt = 0
                dec = False
                for g in groups.values():
                    if any(pinfo[b][0] for b in g):
                        S += 1
                        if any(pinfo[b][1] for b in g):
                            St += 1
                    if any(pinfo[b][2] for b in g):
                        R += 1
                        if any(pinfo[b][3] for b in g):
                            Rt += 1
                    if any(pinfo[b][4] for b in g):
                        dec = True
                if (Rt >= 2 or dec) and S == 0:
                    stg = '強い反証'
                elif S >= 1 and R >= 1:
                    stg = '支持・反証の併存'
                elif St >= 2 and R == 0:
                    stg = '強い支持'
                elif St >= 1 and R == 0:
                    stg = '支持あり'
                elif R >= 1 and S == 0:
                    stg = '反証あり'
                else:
                    stg = '検証不足'
                res[band][y][stg] += 1
        return res

    # 観測値と既存 year_cumulative.tsv の 100% 一致を検証
    obs = eval_cumulative(obs_years)
    disk_yc = collections.defaultdict(collections.Counter)
    for r in csv.DictReader(open('work/2026-11-30_explore/out/year_cumulative.tsv'), delimiter='\t'):
        disk_yc[(r['band'], int(r['until']))][r['stage']] += 1
    for band in A.BANDS:
        for y in cuts:
            for s in A.STAGES:
                assert obs[band][y][s] == disk_yc[(band, y)][s], (band, y, s, obs[band][y][s], disk_yc[(band, y)][s])

    def extract_metrics(res):
        b = res['根元']
        u = res['上空']
        b_ss = [b[y]['強い支持'] for y in cuts]
        b_sall = [b[y]['強い支持'] + b[y]['支持あり'] for y in cuts]
        u_sall_04_26 = [u[y]['強い支持'] + u[y]['支持あり'] for y in cuts if y >= 2004]
        return {
            'base_SS_2014': b[2014]['強い支持'],
            'base_SS_peak': max(b_ss),
            'base_SS_drop_2014_2019': b[2014]['強い支持'] - b[2019]['強い支持'],
            'base_SS_drop_2014_2026': b[2014]['強い支持'] - b[2026]['強い支持'],
            'base_SS_drop_peak_2026': max(b_ss) - b[2026]['強い支持'],
            'base_Sall_2009': b[2009]['強い支持'] + b[2009]['支持あり'],
            'base_Sall_drop_2009_2026': (b[2009]['強い支持'] + b[2009]['支持あり']) - (b[2026]['強い支持'] + b[2026]['支持あり']),
            'base_SR_2009': b[2009]['支持・反証の併存'],
            'base_SR_2014': b[2014]['支持・反証の併存'],
            'base_SR_2019': b[2019]['支持・反証の併存'],
            'upper_Sall_2004': u[2004]['強い支持'] + u[2004]['支持あり'],
            'upper_Sall_range_04_26': max(u_sall_04_26) - min(u_sall_04_26),
            'upper_Sall_diff_26_04': (u[2026]['強い支持'] + u[2026]['支持あり']) - (u[2004]['強い支持'] + u[2004]['支持あり']),
            'upper_SR_2009': u[2009]['支持・反証の併存'],
            'upper_SR_2014': u[2014]['支持・反証の併存'],
        }

    obs_m = extract_metrics(obs)
    rng = random.Random(seed)
    perm_m = collections.defaultdict(list)
    perm_cells = {(b, y, s): [] for b in A.BANDS for y in cuts for s in A.STAGES}

    for _ in range(n_perm):
        yp = year_pool[:]
        rng.shuffle(yp)
        ymap = dict(zip(all_nonrev_bibs, yp))
        r = eval_cumulative(ymap)
        m = extract_metrics(r)
        for k, v in m.items():
            perm_m[k].append(v)
        for b in A.BANDS:
            for y in cuts:
                for s in A.STAGES:
                    perm_cells[(b, y, s)].append(r[b][y][s])

    def pct(vals, q):
        sv = sorted(vals)
        idx = q * (len(sv) - 1)
        lo = int(math.floor(idx))
        hi = int(math.ceil(idx))
        return sv[lo] + (sv[hi] - sv[lo]) * (idx - lo)

    stat_rows = []
    print(f'\n[Check 4] 出版年ランダム置換検定（N_perm = {n_perm}, seed = {seed}）:')
    for k, ov in obs_m.items():
        vals = perm_m[k]
        mean = sum(vals) / len(vals)
        p_ge = (sum(1 for v in vals if v >= ov) + 1) / (len(vals) + 1)
        p_le = (sum(1 for v in vals if v <= ov) + 1) / (len(vals) + 1)
        p_two = min(1.0, 2 * min(p_ge, p_le))
        q025, q50, q975 = pct(vals, 0.025), pct(vals, 0.5), pct(vals, 0.975)
        stat_rows.append({
            'metric': k,
            'observed': ov,
            'null_mean': f'{mean:.2f}',
            'null_p025': f'{q025:.1f}',
            'null_median': f'{q50:.1f}',
            'null_p975': f'{q975:.1f}',
            'p_ge': f'{p_ge:.4f}',
            'p_le': f'{p_le:.4f}',
            'p_two_sided': f'{p_two:.4f}',
        })
        print(f'  {k:28s} obs={ov:3d}  null={mean:5.2f} [{q025:4.1f}, {q975:4.1f}]  p_ge={p_ge:.4f}  p_le={p_le:.4f}  p_2s={p_two:.4f}')

    band_rows = []
    for b in A.BANDS:
        for y in cuts:
            for s in A.STAGES:
                vals = perm_cells[(b, y, s)]
                ov = obs[b][y][s]
                p_ge = (sum(1 for v in vals if v >= ov) + 1) / (len(vals) + 1)
                p_le = (sum(1 for v in vals if v <= ov) + 1) / (len(vals) + 1)
                band_rows.append({
                    'band': b, 'until': y, 'stage': s, 'observed': ov,
                    'null_mean': f'{sum(vals) / len(vals):.2f}',
                    'null_p025': f'{pct(vals, 0.025):.1f}',
                    'null_p50': f'{pct(vals, 0.5):.1f}',
                    'null_p975': f'{pct(vals, 0.975):.1f}',
                    'p_ge': f'{p_ge:.4f}', 'p_le': f'{p_le:.4f}',
                })

    with open(f'{OUT_DIR}/year_permutation_stats.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(stat_rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(stat_rows)
    with open(f'{OUT_DIR}/year_permutation_bands.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(band_rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(band_rows)


# ===========================================================================
# ⑤ 人気 3 分位の反証率上昇の「主役検証 vs 当て馬批判」構造分解
# ===========================================================================
def run_check5():
    P = dict(A.BASE)
    ms = P['models']
    cv = lambda c: sum(c['c'][m] for m in ms) / len(ms)

    # 根元の系統のあるマス（S+R > 0）を抄録人気昇順で 3 分割（popularity/README.md の再現確認）
    base_sr = [MAIN[(a, '根元')] for a in A.ARROWS if MAIN[(a, '根元')]['S'] + MAIN[(a, '根元')]['R'] > 0]
    base_sr.sort(key=lambda r: (POP.get(r['arrow'], 0), r['arrow']))
    n = len(base_sr)
    # 均等 3 分割（n=36 なら 12, 12, 12）
    t_size = n // 3
    tertile_of = {}
    tertiles = [('low', base_sr[:t_size]), ('mid', base_sr[t_size:2 * t_size]), ('high', base_sr[2 * t_size:])]
    print(f'\n[Check 5] 人気 3 分位（根元 S+R>0 の {n} マス）の再現と構造分解:')
    for tname, grp in tertiles:
        S_sum = sum(r['S'] for r in grp)
        R_sum = sum(r['R'] for r in grp)
        lo_p = POP.get(grp[0]['arrow'], 0)
        hi_p = POP.get(grp[-1]['arrow'], 0)
        print(f'  tertile={tname:4s} ({len(grp):2d} arrows, pop {lo_p:3d}–{hi_p:3d}): R/(S+R) = {R_sum}/{S_sum + R_sum} = {R_sum / (S_sum + R_sum):.3f}')
        for r in grp:
            tertile_of[r['arrow']] = tname

    # 各論文の支持 arrow 集合（レビュー除く、有効主張）
    use = [
        c for c in A.CL
        if c['band'] is not None
        and c['type'] != 'review'
        and c['stated'] != 'inferred'
        and not all(c['own'][m] == 'no' for m in ms)
    ]
    sup_arrows_by_bib = collections.defaultdict(set)
    for c in use:
        if c['dir'] == 'support':
            sup_arrows_by_bib[c['bib']].update(c['arrows'])

    # 根元の有力反証主張（conf >= 1.5, dir == refute）を展開（arrow 単位）
    rows = []
    for tname, _ in tertiles:
        c_all = 0
        c_same_sup = 0       # 同一論文が同じ arrow にも support を出している（条件・変種検証型）
        c_other_only = 0     # 同じ arrow には support なし、別 arrow に support あり（当て馬候補）
        c_pure_refute = 0    # 論文内に support 自体なし（純粋反証・検証型）
        aims = collections.Counter()
        weighs = 0
        for c in use:
            if c['band'] != '根元' or c['dir'] != 'refute' or cv(c) < P['thr']:
                continue
            for a in c['arrows']:
                if tertile_of.get(a) != tname:
                    continue
                c_all += 1
                s_set = sup_arrows_by_bib[c['bib']]
                if a in s_set:
                    c_same_sup += 1
                elif s_set - {a}:
                    c_other_only += 1
                else:
                    c_pure_refute += 1
                ac = AIM_CARD.get(c['bib'], {})
                aims[ac.get('aim', '?')] += 1
                if ac.get('weighs_alternatives'):
                    weighs += 1
        rows.append({
            'tertile': tname,
            'strong_refute_claims_base': c_all,
            'same_arrow_also_supported': c_same_sup,
            'other_arrow_supported_only_foil_candidate': c_other_only,
            'no_support_in_paper_pure_critique': c_pure_refute,
            'share_same_arrow_mixed': f'{c_same_sup / c_all:.2f}' if c_all else 'nan',
            'share_foil_candidate': f'{c_other_only / c_all:.2f}' if c_all else 'nan',
            'share_pure_critique': f'{c_pure_refute / c_all:.2f}' if c_all else 'nan',
            'share_weighs_alternatives': f'{weighs / c_all:.2f}' if c_all else 'nan',
            'aim_propose': aims['propose'],
            'aim_test': aims['test'],
            'aim_discriminate': aims['discriminate'],
            'aim_measure': aims['measure'],
            'aim_other': aims['other'],
        })
        print(f"    [{tname:4s}] 有力反証主張(根元)={c_all:3d}: "
              f"同arrow支持併記={c_same_sup:2d}({c_same_sup/c_all:.0%}), "
              f"他arrowのみ支持(当て馬候補)={c_other_only:2d}({c_other_only/c_all:.0%}), "
              f"支持なし純反証={c_pure_refute:2d}({c_pure_refute/c_all:.0%}) | "
              f"weighs={weighs}/{c_all}({weighs/c_all:.0%}) | aims={dict(aims)}")

    # 独立系統単位でも同様にチェック（各マスの R 系統ごとに、当て馬候補のみの系統か・主役検証を含む系統か）
    print('  系統単位（根元の有力反証系統 R の分類）:')
    for tname, grp in tertiles:
        l_total = l_has_self = l_foil_only = 0
        for r in grp:
            a = r['arrow']
            sr = [c for c in use if a in c['arrows'] and c['band'] == '根元' and c['dir'] in ('support', 'refute')]
            L = A.lines_of({c['bib'] for c in sr}, 'any_author') if sr else []
            for line in L:
                ls = set(line)
                rstrong = [c for c in sr if c['bib'] in ls and c['dir'] == 'refute' and cv(c) >= P['thr']]
                if not rstrong:
                    continue
                l_total += 1
                # その系統内の有力反証主張のうち 1 つでも「同arrow支持併記 or 純粋反証」があれば主役検証あり
                has_self = any((a in sup_arrows_by_bib[c['bib']]) or (not sup_arrows_by_bib[c['bib']]) for c in rstrong)
                if has_self:
                    l_has_self += 1
                else:
                    l_foil_only += 1
        print(f'    [{tname:4s}] R系統={l_total:2d}: 主役検証/条件限定含む={l_has_self:2d} ({l_has_self/l_total:.0%}), 当て馬候補のみ={l_foil_only:2d} ({l_foil_only/l_total:.0%})')

    with open(f'{OUT_DIR}/popularity_refute_decomp.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(rows)


# ===========================================================================
# ⑥ 上空の純粋否定 2 件と層落ち 400 本の中身点検
# ===========================================================================
def run_check6():
    # (a) 上空の純粋否定 2 件（eruption, radiative_absorption）
    md = ['# 上空の純粋否定（`refutation`）2 マスの詳細点検（事後検証 ⑥-a）', '']
    for arrow in ['eruption', 'radiative_absorption']:
        m = MAIN[(arrow, '上空')]
        md.append(f"## `{arrow}` [上空]（stage={m['stage']}, S={m['S']}, St={m['St']}, R={m['R']}, Rt={m['Rt']}, lines={m['lines']}, papers={m['papers']}）")
        md.append('')
        cs = [
            c for c in A.CL
            if arrow in c['arrows'] and c['band'] == '上空'
            and c['type'] != 'review' and c['stated'] != 'inferred'
            and not all(c['own'][mo] == 'no' for mo in ('codex', 'sonnet'))
        ]
        for c in cs:
            bib = c['bib']
            bid = BIB_TO_BLIND[bib]
            jc = A.JD['codex'][(bid, c['claim'])]
            js = A.JD['sonnet'][(bid, c['claim'])]
            cc = A.CARDS[(bib, c['claim'])]
            mc = (c['c']['codex'] + c['c']['sonnet']) / 2
            meta = META.get(bib, {})
            md.append(f"- `{bib}` ({meta.get('year')}, {(meta.get('authors') or ['?'])[0]}): **{c['claim']}** `{c['dir']}` conf={mc:.1f} [GPT={jc['confidence']}, Sonnet={js['confidence']}], tested=[GPT={jc.get('tested')}, Sonnet={js.get('tested')}]")
            md.append(f"  - statement: {(cc.get('statement') or '').replace(chr(10), ' ')}")
            md.append(f"  - scope: {cc.get('scope')}")
        md.append('')
    with open(f'{OUT_DIR}/upper_refutation_2.md', 'w') as f:
        f.write('\n'.join(md))

    # (b) 層落ち 400 本の中身点検
    F = json.load(open('search/raw/screen_v07_final.json'))
    ids = {**json.load(open('search/raw/screen_v06/ids.json')), **json.load(open('search/raw/screen_widen/ids.json'))}
    first = {}
    for i in sorted(F):
        first.setdefault(ids[i], i)
    F = {i: F[i] for i in first.values()}
    keep = {i for i, r in F.items() if r['A']['decision'] != 'exclude' or r['B']['decision'] != 'exclude'}
    S_ids = {r['id'] for r in csv.DictReader(open('search/raw/node_sample.tsv'), delimiter='\t') if r['id'] in F}
    U_bibs = {r['bibcode'] for r in csv.DictReader(open('work/2026-11-27_node_sample/unavailable.tsv'), delimiter='\t')}
    dropped = sorted(i for i in keep if i not in S_ids and ids[i] not in U_bibs)
    assert len(dropped) == 400, len(dropped)

    R = {m: {} for m in 'AB'}
    for m in 'AB':
        for p in glob.glob(f'work/2026-11-27_assign_v07/out/{m}/b_*.jsonl'):
            for line in open(p):
                rec = json.loads(line)
                R[m][rec['id']] = rec

    def extract_na(rec):
        ns, ars = set(), set()
        for ch in rec.get('chains') or []:
            for x in ch:
                if '@' in x:
                    ns.add(x)
                else:
                    ars.add(x)
        return ns, ars

    cats = collections.Counter()
    unmapped_cnt = collections.Counter()
    node_union_cnt = collections.Counter()
    arrow_union_cnt = collections.Counter()
    inferred_cnt = 0
    one_screener_only = 0
    rows_400 = []
    for i in dropped:
        ra, rb = R['A'].get(i, {}), R['B'].get(i, {})
        na, aa = extract_na(ra)
        nb, ab = extract_na(rb)
        shared_n = na & nb
        shared_a = aa & ab
        shared_nonthermal = {x for x in shared_n if not x.startswith('thermal_energy@')}
        if shared_n and not shared_nonthermal and not shared_a:
            cat = 'thermal_only_shared'
        elif (na or aa) and (nb or ab):
            cat = 'both_assigned_no_overlap'
        elif (na or aa) or (nb or ab):
            cat = 'one_side_empty'
        else:
            cat = 'both_empty'
        cats[cat] += 1
        for u in (ra.get('unmapped') or []) + (rb.get('unmapped') or []):
            if isinstance(u, str) and u.strip():
                unmapped_cnt[u.strip().lower()] += 1
        for x in (na | nb):
            node_union_cnt[x] += 1
        for x in (aa | ab):
            arrow_union_cnt[x] += 1
        fr = F[i]
        if fr['A'].get('inferred') or fr['B'].get('inferred'):
            inferred_cnt += 1
        if (fr['A']['decision'] == 'exclude') != (fr['B']['decision'] == 'exclude'):
            one_screener_only += 1
        rows_400.append({
            'id': i,
            'bibcode': ids[i],
            'category': cat,
            'screen_A': fr['A']['decision'],
            'screen_B': fr['B']['decision'],
            'inferred': int(bool(fr['A'].get('inferred') or fr['B'].get('inferred'))),
            'n_chains_A': len(ra.get('chains') or []),
            'n_chains_B': len(rb.get('chains') or []),
            'unmapped_A': ';'.join(map(str, ra.get('unmapped') or [])),
            'unmapped_B': ';'.join(map(str, rb.get('unmapped') or [])),
        })

    print(f'\n[Check 6] 上空純粋否定 2 件（out/upper_refutation_2.md 出力済み）＆ 層落ち 400 本:')
    print(f'  内訳: {dict(cats)}')
    print(f'  うち inferred 付き={inferred_cnt}/400 ({inferred_cnt/400:.1%}), 片側選別のみ採択={one_screener_only}/400 ({one_screener_only/400:.1%})')
    print(f'  unmapped 総出現={sum(unmapped_cnt.values())}（異なり {len(unmapped_cnt)}）、上位 15: {unmapped_cnt.most_common(15)}')
    print(f'  片側以上が付与した arrow 上位 10: {arrow_union_cnt.most_common(10)}')
    print(f'  片側以上が付与した node 上位 10: {node_union_cnt.most_common(10)}')

    with open(f'{OUT_DIR}/no_stratum_400.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows_400[0].keys()), delimiter='\t')
        w.writeheader()
        w.writerows(rows_400)


if __name__ == '__main__':
    run_check1()
    run_check2()
    run_check3()
    run_check4()
    run_check5()
    run_check6()
