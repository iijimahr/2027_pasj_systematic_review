#!/usr/bin/env python3
"""Compile standalone TikZ figure sources in manuscript/tikz/ into vector PDFs (and optional PNGs).

Usage:
    python3 tools/build_tikz_figures.py [--out-dir DIR] [--aux FILE] [--png] [--require-aux] [NAME ...]

This script only compiles manuscript/tikz/*.tex into manuscript/figures/*.pdf and
never touches experimental data, aggregation, or work/ records.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_FIGURES = (
    "fig_degeneracy",
    "fig_pathway",
    "fig_prisma",
    "fig_card_example",
)

FALLBACK_AUX = r"""\relax
\newlabel{sec:meth_search}{{3.1}{1}}
\newlabel{sec:meth_vocab}{{3.2}{1}}
\newlabel{sec:meth_cards}{{3.3}{1}}
\newlabel{sec:meth_agg}{{3.4}{1}}
"""


def find_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def compile_figure(
    tex_src: Path,
    counts_tex: Path,
    aux_path: Path | None,
    out_dir: Path,
    make_png: bool,
) -> Path:
    name = tex_src.stem
    with tempfile.TemporaryDirectory(prefix=f"tikz_{name}_") as tmp:
        tmp_root = Path(tmp)
        tikz_dir = tmp_root / "tikz"
        gen_dir = tmp_root / "generated"
        build_dir = tmp_root / "build"
        tikz_dir.mkdir()
        gen_dir.mkdir()
        build_dir.mkdir()

        shutil.copy2(tex_src, tikz_dir / tex_src.name)
        if counts_tex.is_file():
            shutil.copy2(counts_tex, gen_dir / "counts.tex")

        if aux_path is not None and aux_path.is_file():
            shutil.copy2(aux_path, build_dir / "main.aux")
        else:
            (build_dir / "main.aux").write_text(FALLBACK_AUX, encoding="utf-8")

        cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_src.name]
        res = subprocess.run(
            cmd,
            cwd=tikz_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if res.returncode != 0:
            sys.stderr.write(res.stdout[-3000:] + "\n")
            raise RuntimeError(f"pdflatex failed for {tex_src.name}")

        bad_lines = [
            ln
            for ln in res.stdout.splitlines()
            if "Undefined" in ln or "There were undefined references" in ln or "Missing character" in ln
        ]
        if bad_lines:
            raise RuntimeError(f"TeX warnings in {tex_src.name}:\n" + "\n".join(bad_lines))

        pdf_out = out_dir / f"{name}.pdf"
        shutil.copy2(tikz_dir / f"{name}.pdf", pdf_out)

        if make_png and shutil.which("pdftoppm"):
            subprocess.run(
                ["pdftoppm", "-png", "-r", "180", "-singlefile", str(pdf_out), str(out_dir / name)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        return pdf_out


def main() -> int:
    repo = find_repo_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="Figure stems to build (default: all 4 TikZ figures)")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=repo / "manuscript" / "figures",
        help="Output directory for generated PDFs (default: manuscript/figures)",
    )
    parser.add_argument(
        "--aux",
        type=Path,
        default=repo / "manuscript" / "build" / "main.aux",
        help="Path to manuscript main.aux for cross-references (default: manuscript/build/main.aux)",
    )
    parser.add_argument("--png", action="store_true", help="Also render 180 dpi PNG previews via pdftoppm")
    parser.add_argument(
        "--require-aux",
        action="store_true",
        help="Fail instead of falling back to default section numbers if main.aux is missing",
    )
    args = parser.parse_args()

    tikz_dir = repo / "manuscript" / "tikz"
    counts_tex = repo / "manuscript" / "generated" / "counts.tex"
    names = args.names if args.names else list(DEFAULT_FIGURES)

    aux_path: Path | None = args.aux if args.aux.is_file() else None
    if aux_path is None:
        if args.require_aux:
            sys.stderr.write(f"error: {args.aux} not found (run latexmk in manuscript/ first)\n")
            return 1
        sys.stderr.write(
            f"note: {args.aux} not found; using fallback section numbers (3.1--3.4) for xr references.\n"
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        tex_src = tikz_dir / f"{name}.tex"
        if not tex_src.is_file():
            sys.stderr.write(f"error: missing TikZ source {tex_src}\n")
            return 1
        pdf_out = compile_figure(tex_src, counts_tex, aux_path, args.out_dir, args.png)
        print(f"built {pdf_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
