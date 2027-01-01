#!/bin/sh
# 原稿の図をまとめて作り直す（manuscript/figures/ に png と pdf）。リポジトリの根で sh tools/build_figures.sh
# 集約・探索・D0 の比較のスクリプトも走らせ直す（どれもトークン 0、入力は search/raw と work/ の判定）。
set -e
F=manuscript/figures; mkdir -p $F
~/.local/venvs/pdf/bin/python -I tools/aggregate_arrows.py work/2026-11-30_aggregate/out > work/2026-11-30_aggregate/summary.txt
~/.local/venvs/pdf/bin/python -I tools/explore_aggregate.py work/2026-11-30_explore/out > work/2026-11-30_explore/summary.txt
~/.local/venvs/plot/bin/python -I tools/plot_aggregate.py work/2026-11-30_aggregate/out $F work/2026-11-30_explore/out work/2026-12-26_review_defense/out
~/.local/venvs/plot/bin/python -I tools/plot_corpus.py $F
~/.local/venvs/plot/bin/python -I tools/plot_chains.py work/2026-12-26_review_defense/out/chains_lines.tsv work/2026-11-30_aggregate/out/cells_main.tsv $F 3 lines_norev chains
~/.local/venvs/pdf/bin/python -I tools/count_prisma.py > /dev/null   # 図 2 の件数（manuscript/generated/counts.tex）
python3 -I tools/make_appendix_tex.py > /dev/null   # 付録の検索と語彙の表（manuscript/generated/）
~/.local/venvs/plot/bin/python -I tools/plot_d0.py $F
git status --short work/ | head
