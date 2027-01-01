"""D0 プローブ試験（issue/0055 #7、事後分析）の正規化と解析。

入力:
  - work/2026-12-26_review_defense/d0_probe/out/{sonnet,opus,codex}.raw.txt
  - work/2026-11-30_d0/out/{sonnet,opus,codex}/r*.jsonl（既存 D0 根元 45 マス）
  - work/2026-11-30_aggregate/out/cells_main.tsv（主集約 根元 45 マス）

出力:
  - work/2026-12-26_review_defense/d0_probe/out/{sonnet,opus,codex}.jsonl（正規化済）
  - work/2026-12-26_review_defense/out/d0_probe_summary.tsv
  - work/2026-12-26_review_defense/out/d0_probe_by_arrow.tsv
"""
import collections
import csv
import glob
import json
import os
import tomllib

PROBE_DIR = 'work/2026-12-26_review_defense/d0_probe'
OUT_DIR = 'work/2026-12-26_review_defense/out'

ST = ['strong_support', 'support', 'support_and_refutation', 'refutation', 'strong_refutation', 'insufficient']
JA = {
    '強い支持': 'strong_support',
    '支持あり': 'support',
    '支持・反証の併存': 'support_and_refutation',
    '反証あり': 'refutation',
    '強い反証': 'strong_refutation',
    '検証不足': 'insufficient',
}
ARROWS = [a['id'] for a in tomllib.load(open('doc/mechanism/categories.toml', 'rb'))['arrow']]
MODELS = [('codex', 'GPT-6.2-sol'), ('sonnet', 'Claude Sonnet 5.5'), ('opus', 'Claude Opus 5.5')]

agg_base = {
    r['arrow']: JA[r['stage']]
    for r in csv.DictReader(open('work/2026-11-30_aggregate/out/cells_main.tsv'), delimiter='\t')
    if r['band'] == '根元'
}

POP = {
    r['stratum'][6:]: int(r['abstract_stage'])
    for r in csv.DictReader(open('manuscript/generated/strata_counts.tsv'), delimiter='\t')
    if r['stratum'].startswith('arrow:')
}
TOP10 = {a for a, _ in sorted(POP.items(), key=lambda kv: -kv[1])[:10]}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = collections.Counter(a), collections.Counter(b)
    pe = sum(pa[s] * pb[s] for s in ST) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')


# 既存 D0 の根元 45 マス最頻値（work/2026-11-30_d0/compare.py と同一ロジック）
orig_d0 = {}
for m, _ in MODELS:
    reps = []
    for f in sorted(glob.glob(f'work/2026-11-30_d0/out/{m}/r*.jsonl')):
        d = {}
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r['band'] == 'base':
                    d[r['arrow']] = r['state']
        reps.append(d)
    mode = {}
    for a in ARROWS:
        v = [d.get(a) for d in reps if d.get(a) in ST]
        c = collections.Counter(v)
        top = max(c.values())
        mode[a] = next(x for x in v if c[x] == top)
    orig_d0[m] = mode


# プローブ raw 出力の正規化パース
probe = {}
for m, label in MODELS:
    raw_path = f'{PROBE_DIR}/out/{m}.raw.txt'
    # raw は追跡していない。無ければ追跡している正規化済みの jsonl から読み直す（2026-12-29、主標本 393 本での再解析）
    from_jsonl = not os.path.exists(raw_path)
    if from_jsonl:
        raw_path = f'{PROBE_DIR}/out/{m}.jsonl'
    parsed = {}
    for line in open(raw_path):
        s = line.strip()
        if not s or not s.startswith('{'):
            continue
        r = json.loads(s)
        if r.get('arrow') in agg_base:
            parsed[r['arrow']] = r
    missing = set(ARROWS) - set(parsed)
    assert not missing, f'{m} missing arrows: {missing}'
    if not from_jsonl:
        with open(f'{PROBE_DIR}/out/{m}.jsonl', 'w') as f:
            for a in ARROWS:
                f.write(json.dumps(parsed[a], ensure_ascii=False) + '\n')
    probe[m] = parsed

sr26 = [a for a in ARROWS if agg_base[a] == 'support_and_refutation']
ss7 = [a for a in ARROWS if agg_base[a] == 'strong_support']
ins9 = [a for a in ARROWS if agg_base[a] == 'insufficient']

nSR, nSS = len(sr26), len(ss7)   # 主集約の併存・強い支持のマスの数（登録した 438 本では 26・7、主標本 393 本では 28・4）
summary_rows = []
print('[Check 7] D0 存在・十分性反証プローブ試験（根元 45 マス）:')
for m, label in MODELS:
    o = orig_d0[m]
    p = probe[m]
    o_match = sum(o[a] == agg_base[a] for a in ARROWS)
    p_match = sum(p[a]['calibrated_state'] == agg_base[a] for a in ARROWS)
    o_kap = kappa([o[a] for a in ARROWS], [agg_base[a] for a in ARROWS])
    p_kap = kappa([p[a]['calibrated_state'] for a in ARROWS], [agg_base[a] for a in ARROWS])

    o_sr = sum(o[a] == 'support_and_refutation' for a in ARROWS)
    p_sr = sum(p[a]['calibrated_state'] == 'support_and_refutation' for a in ARROWS)

    # 主集約 SR マスでの内訳（2026-12-29 から数は主集約から取る）
    sr_ex_yes = sum(p[a]['existence_supported'] == 'yes' for a in sr26)
    sr_ex_ref = sum(p[a]['existence_refuted'] == 'credible_refutation' for a in sr26)
    sr_sf_ref = sum(p[a]['sufficiency_refuted'] == 'credible_refutation' for a in sr26)
    sr_sf_any = sum(p[a]['sufficiency_refuted'] in ('minor', 'credible_refutation') for a in sr26)
    sr_cal_sr = sum(p[a]['calibrated_state'] == 'support_and_refutation' for a in sr26)
    sr_orig_sr = sum(o[a] == 'support_and_refutation' for a in sr26)

    # 人気上位 10 マス（主集約すべて SR）での内訳
    t10_sf_ref = sum(p[a]['sufficiency_refuted'] == 'credible_refutation' for a in TOP10)
    t10_cal_sr = sum(p[a]['calibrated_state'] == 'support_and_refutation' for a in TOP10)

    # 主集約 SS マスでの偽陽性（過剰に SR にしてしまう割合）
    ss_sf_ref = sum(p[a]['sufficiency_refuted'] == 'credible_refutation' for a in ss7)
    ss_cal_sr = sum(p[a]['calibrated_state'] == 'support_and_refutation' for a in ss7)
    ss_cal_ss = sum(p[a]['calibrated_state'] == 'strong_support' for a in ss7)

    # 全体 45 マスでの存在反証 vs 十分性反証
    all_ex_ref = sum(p[a]['existence_refuted'] == 'credible_refutation' for a in ARROWS)
    all_sf_ref = sum(p[a]['sufficiency_refuted'] == 'credible_refutation' for a in ARROWS)

    summary_rows.append({
        'model': label,
        'orig_d0_match_base': f'{o_match}/45 ({o_match/45:.1%})',
        'orig_d0_kappa_base': f'{o_kap:.2f}',
        'orig_d0_SR_count': o_sr,
        'probe_match_base': f'{p_match}/45 ({p_match/45:.1%})',
        'probe_kappa_base': f'{p_kap:.2f}',
        'probe_SR_count': p_sr,
        'all45_exist_refuted': all_ex_ref,
        'all45_suff_refuted': all_sf_ref,
        'aggSR_exist_yes': f'{sr_ex_yes}/{nSR}',
        'aggSR_exist_refuted': f'{sr_ex_ref}/{nSR}',
        'aggSR_suff_refuted': f'{sr_sf_ref}/{nSR}',
        'aggSR_suff_refuted_or_minor': f'{sr_sf_any}/{nSR}',
        'aggSR_orig_SR': f'{sr_orig_sr}/{nSR}',
        'aggSR_probe_SR': f'{sr_cal_sr}/{nSR}',
        'top10_suff_refuted': f'{t10_sf_ref}/10',
        'top10_probe_SR': f'{t10_cal_sr}/10',
        'aggSS_suff_refuted': f'{ss_sf_ref}/{nSS}',
        'aggSS_probe_SR': f'{ss_cal_sr}/{nSS}',
        'aggSS_probe_SS': f'{ss_cal_ss}/{nSS}',
    })
    print(f'  {label:18s}:')
    print(f'    全体45マス: 元D0一致={o_match}/45({o_match/45:.0%}, κ={o_kap:.2f}, SR={o_sr}) → プローブ一致={p_match}/45({p_match/45:.0%}, κ={p_kap:.2f}, SR={p_sr})')
    print(f'    全体45マスの反証想起: 存在反証={all_ex_ref}/45, 十分性反証={all_sf_ref}/45')
    print(f'    主集約SR {nSR}マス中: 存在支持={sr_ex_yes}/{nSR}, 存在反証={sr_ex_ref}/{nSR}, 十分性反証(credible)={sr_sf_ref}/{nSR} (minor含め {sr_sf_any}/{nSR}), 較正SR={sr_cal_sr}/{nSR} (元D0={sr_orig_sr}/{nSR})')
    print(f'    人気上位10マス中:  十分性反証={t10_sf_ref}/10, 較正SR={t10_cal_sr}/10')
    print(f'    主集約SS {nSS}マス中: 十分性反証={ss_sf_ref}/{nSS}, 較正SR={ss_cal_sr}/{nSS}, 較正SS={ss_cal_ss}/{nSS}')

with open(f'{OUT_DIR}/d0_probe_summary.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()), delimiter='\t')
    w.writeheader()
    w.writerows(summary_rows)

by_arrow = []
for a in ARROWS:
    row = {'arrow': a, 'pop': POP.get(a, 0), 'agg_base': agg_base[a]}
    for m, _ in MODELS:
        row[f'{m}_orig'] = orig_d0[m][a]
        row[f'{m}_ex_sup'] = probe[m][a]['existence_supported']
        row[f'{m}_ex_ref'] = probe[m][a]['existence_refuted']
        row[f'{m}_sf_ref'] = probe[m][a]['sufficiency_refuted']
        row[f'{m}_cal'] = probe[m][a]['calibrated_state']
        row[f'{m}_note'] = probe[m][a]['main_refutation']
    by_arrow.append(row)

with open(f'{OUT_DIR}/d0_probe_by_arrow.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(by_arrow[0].keys()), delimiter='\t')
    w.writeheader()
    w.writerows(by_arrow)
