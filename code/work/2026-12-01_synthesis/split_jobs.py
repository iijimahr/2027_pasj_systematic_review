"""dossier を作業の組に分ける（流す前に決める）。
- 15 万字を超えるマスは、系統（line）を割らずに 12 万字以下の部分に分ける（<arrow>__<band>__pK.yaml、part: K/N を付ける）。
- ただし 1 つの系統だけで 12 万字を超えるときは、その系統を論文の境で 12 万字以下の塊に分け、塊ごとに 1 つの部分にする（split_line: {line, chunk: i/n} を付ける。2026-12-29）。
- それ以外のマスと部分は、1 組 10 万字以下（大きいものは 1 つで 1 組）に first-fit decreasing でまとめ、組の中の並びは決まった乱数。
- Opus の組と Codex の組は同じ。出力: <dir>/jobs.json（組 → ファイルの並び）。
使い方: ~/.local/venvs/pdf/bin/python -I work/2026-12-01_synthesis/split_jobs.py <dossier の dir>"""
import json, os, random, sys
import yaml
D = sys.argv[1]
BIG, PART, GROUP = 150_000, 120_000, 100_000
units = []
for f in sorted(os.listdir(D)):
    if not f.endswith('.yaml') or '__p' in f: continue
    p = f'{D}/{f}'; n = os.path.getsize(p)
    if n <= BIG: units.append((f, n)); continue
    d = yaml.safe_load(open(p))
    byline = {}
    for pp in d['papers']: byline.setdefault(pp['line'], []).append(pp)
    parts, cur, size = [], [], 0          # parts: (論文の並び, 割った系統の情報)
    ysz = lambda x: len(yaml.safe_dump(x, allow_unicode=True, sort_keys=False, width=200))
    for L, ps in byline.items():
        s = ysz(ps)
        if s > PART:
            # 1 つの系統だけで 12 万字を超える（2026-12-29 に足した。前の run では部分が 59 万字になり読み切れなかった）:
            # 論文の境で 12 万字以下の塊に分け、塊ごとに 1 つの部分にする。系統の id はマスの中で共通なので、まとめで 1 つの源に戻す
            if cur: parts.append((cur, None)); cur, size = [], 0
            chunks, ch, cs = [], [], 0
            for pp in ps:
                n = ysz([pp])
                if ch and cs + n > PART: chunks.append(ch); ch, cs = [], 0
                ch.append(pp); cs += n
            if ch: chunks.append(ch)
            for i, ch in enumerate(chunks):
                parts.append((ch, {'line': L, 'chunk': f'{i + 1}/{len(chunks)}'}))
            continue
        if cur and size + s > PART: parts.append((cur, None)); cur, size = [], 0
        cur.extend(ps); size += s
    if cur: parts.append((cur, None))
    for k, (ps, sl) in enumerate(parts):
        q = {**{x: d[x] for x in ('arrow', 'band', 'n_papers', 'n_lines')}, 'part': f'{k + 1}/{len(parts)}'}
        if sl: q['split_line'] = sl
        q['papers'] = ps
        g = f[:-5] + f'__p{k + 1}.yaml'
        open(f'{D}/{g}', 'w').write(yaml.safe_dump(q, allow_unicode=True, sort_keys=False, width=200))
        units.append((g, os.path.getsize(f'{D}/{g}')))
random.Random('synth-20261201-groups').shuffle(units)
groups, sizes = [], []                     # first-fit decreasing（大きい順に、入る最初の組へ）
for f, n in sorted(units, key=lambda u: -u[1]):
    for k in range(len(groups)):
        if sizes[k] + n <= GROUP: groups[k].append(f); sizes[k] += n; break
    else: groups.append([f]); sizes.append(n)
for g in groups: random.Random('synth-20261201-order-' + g[0]).shuffle(g)
jobs = {f's{i:02d}': g for i, g in enumerate(groups)}
json.dump(jobs, open(f'{D}/jobs.json', 'w'), indent=0)
print(len(units), '単位', len(jobs), '組', sum('__p' in f for f, _ in units), '部分')
