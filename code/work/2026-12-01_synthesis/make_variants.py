"""総合判断の評価のための別の run の入力を作る（README「評価」の 2 と 4、流す前に固定）。
- shuffle: 分けていないマス（15 万字以下。登録した 438 本で 70 マス、主標本 393 本で 75 マス）から、大きさの三分位ごとに 7・7・6、決まった乱数（synth-20261201-shuffle-pick）で 20 マスを選び、
  論文の並びを入れ替えた dossier（make_dossier.py --shuffle synth-20261201）を使う。
- veto: 1 本抜きで、その論文の反証だけで支持・反証の併存になっていた マス（登録した 438 本で 8、主標本 393 本で 9。../2026-12-01_critical/out/loo_cells.tsv）。その論文を抜いた dossier を使う。
  15 万字を超えるマスは split_jobs.py と同じ決め方で部分に分ける（まとめは make_merge.py）。
出力: <作業の dir>/<run>/dossier/ と jobs.json、run は shuffle と veto。指示は make_jobs.py で作る。
使い方: リポジトリの根で ~/.local/venvs/pdf/bin/python -I work/2026-12-01_synthesis/make_variants.py <本番の dossier の dir> <作業の dir>"""
import csv, json, os, random, shutil, subprocess, sys
DS, W = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PY = os.path.expanduser('~/.local/venvs/pdf/bin/python')
sz = {f'{r["arrow"]}__{r["band"]}.yaml': int(r['chars']) for r in csv.DictReader(open(f'{DS}/sizes.tsv'), delimiter='\t')}
small = sorted((f for f, n in sz.items() if n <= 150_000), key=lambda f: (sz[f], f))
k = len(small); terc = [small[:k // 3], small[k // 3:2 * k // 3], small[2 * k // 3:]]
pick = []
for t, n in zip(terc, (7, 7, 6)):
    pick += sorted(random.Random(f'synth-20261201-shuffle-pick-{t[0]}').sample(t, n))
# 主標本 393 本（2026-12-29 から）の 1 系統の拒否権 9 マス（../2026-12-01_critical/out/loo_cells.tsv の 支持・反証の併存 → 強い支持）。
# 登録した 438 本の 8 マスは beam_heating 根元・eruption 根元・ion_cyclotron_resonance 上空・magnetic_force_acceleration 根元・
# radiative_cooling 根元・radiative_cooling 上空・resonant_absorption 上空・turbulent_dissipation 根元（out/veto_438/）
VETO = {'chromospheric_evaporation__footpoint': '2012ApJ...754L...4T', 'eruption__footpoint': '2025ApJ...990...77H',
        'magnetic_force_acceleration__footpoint': '2015ApJ...802...26K', 'mass_energy_advection__upper': '2016ApJ...831L...2L',
        'radiative_cooling__footpoint': '2020MNRAS.499.1385V', 'resonant_absorption__upper': '2019A&A...623A..37P',
        'turbulent_cascade__footpoint': '2024ApJ...970...66B', 'turbulent_dissipation__footpoint': '2005ApJS..156..265C',
        'wave_pressure__upper': '2002ApJ...578..598S'}
def build(run, cells, extra):
    d = f'{W}/{run}/dossier'; os.makedirs(d, exist_ok=True)
    for c, args in cells:
        tmp = f'{W}/{run}/tmp_{c}'
        subprocess.run([PY, '-I', 'work/2026-12-01_synthesis/make_dossier.py', tmp] + args, check=True, stdout=subprocess.DEVNULL)
        shutil.copy(f'{tmp}/{c}.yaml', f'{d}/{c}.yaml')
        for f in os.listdir(tmp): os.remove(f'{tmp}/{f}')
        os.rmdir(tmp)
    with open(f'{d}/sizes.tsv', 'w') as f:
        f.write('arrow\tband\tclaims\tpapers\tchars\n')
        for c, _ in cells:
            a, b = c.split('__'); f.write(f'{a}\t{b}\t\t\t{os.path.getsize(f"{d}/{c}.yaml")}\n')
    subprocess.run([PY, '-I', 'work/2026-12-01_synthesis/split_jobs.py', d], check=True)
build('shuffle', [(f[:-5], ['--shuffle', 'synth-20261201']) for f in pick], None)
build('veto', [(c, ['--drop', b]) for c, b in VETO.items()], None)
json.dump({'shuffle': [f[:-5] for f in pick], 'veto': VETO}, open('work/2026-12-01_synthesis/variants.json', 'w'), indent=1)
print('shuffle', [f[:-5] for f in pick])
