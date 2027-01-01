#!/usr/bin/env python3
"""categories.toml と terms.toml を読んで検査し、機構の札を数えて tables.md を作る。

使い方: リポジトリの根で `python3 -I tools/build_mech_tables.py`（引数なし）。
正本は 2 つの TOML。tables.md は生成物なので手で直さない。
"""

from __future__ import annotations

import csv
import re
import sys
import tomllib
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HERE = REPO / "doc" / "mechanism"
CATEGORIES = HERE / "categories.toml"
TERMS = HERE / "terms.toml"
LABELS = REPO / "search" / "raw" / "mechanism_labels.tsv"
OUT = HERE / "tables.md"

ID_RE = re.compile(r"^[a-z_]+$")
N_EXAMPLES = 3
# 札の height 列（選別役の札）から層への近似。term に layer が無いときだけ使う。
HEIGHT_TO_LAYERS = {
    "1": ["photosphere"],
    "2": ["chromosphere", "transition_region"],
    "3a": ["corona"],
    "3b": ["solar_wind"],
    "4": ["solar_wind"],
}


# ----------------------------------------------------------------------
# 読み込みと検査
# ----------------------------------------------------------------------


def load() -> tuple[dict, dict]:
    with CATEGORIES.open("rb") as f:
        cat = tomllib.load(f)
    with TERMS.open("rb") as f:
        terms = tomllib.load(f)
    return cat, terms


def validate(cat: dict, terms: dict) -> list[str]:
    errs: list[str] = []
    layers = cat.get("layer", [])
    forms = cat.get("form", [])
    nodes = cat.get("node", [])
    arrows = cat.get("arrow", [])
    tlist = terms.get("term", [])

    seen: dict[str, str] = {}
    for kind, items, fields in (
        ("layer", layers, ("name", "definition")),
        ("form", forms, ("name", "definition")),
        ("arrow", arrows, ("name", "definition")),
    ):
        for i, it in enumerate(items):
            cid = it.get("id")
            if not cid:
                errs.append(f"{kind}[{i}]: id がない")
                continue
            if not ID_RE.match(cid):
                errs.append(f"{kind}[{i}]: id '{cid}' は英小文字と _ だけにする")
            if cid in seen:
                errs.append(f"id '{cid}' が重複（{seen[cid]} と {kind}）")
            seen[cid] = kind
            for field in fields:
                if not it.get(field):
                    errs.append(f"{kind} '{cid}': {field} がない")

    layer_ids = {x["id"] for x in layers if "id" in x}
    form_ids = {x["id"] for x in forms if "id" in x}
    arrow_ids = {x["id"] for x in arrows if "id" in x}

    node_ids: set[str] = set()
    for i, nd in enumerate(nodes):
        nid, f, l = nd.get("id"), nd.get("form"), nd.get("layer")
        if not nid:
            errs.append(f"node[{i}]: id がない")
            continue
        if nid in node_ids or nid in seen:
            errs.append(f"id '{nid}' が重複")
        node_ids.add(nid)
        if f not in form_ids:
            errs.append(f"node '{nid}': form の '{f}' は form にない")
        if l not in layer_ids:
            errs.append(f"node '{nid}': layer の '{l}' は layer にない")
        if nid != f"{f}@{l}":
            errs.append(f"node '{nid}': id は form@layer（'{f}@{l}'）と一致させる")
    for f in sorted(form_ids - {nd.get("form") for nd in nodes}):
        errs.append(f"form '{f}' に node が無い")

    for a in arrows:
        cid = a.get("id", "?")
        for field in ("from", "to"):
            refs = a.get(field)
            if not isinstance(refs, list) or not refs:
                errs.append(f"arrow '{cid}': {field} はリストで 1 つ以上")
                continue
            for r in refs:
                if r not in node_ids:
                    errs.append(f"arrow '{cid}': {field} の '{r}' は node にない")

    covered: set[str] = set()
    for i, t in enumerate(tlist):
        where = f"term[{i}] '{t.get('text', '?')}'"
        for field in ("text", "candidates", "context", "match"):
            if not t.get(field):
                errs.append(f"{where}: {field} がない")
        for r in t.get("candidates", []):
            if r not in form_ids | arrow_ids:
                errs.append(f"{where}: candidates の '{r}' は form・arrow にない")
            covered.add(r)
        if "layer" in t and t["layer"] not in layer_ids:
            errs.append(f"{where}: layer の '{t['layer']}' は layer にない")
        for field in ("match", "exclude"):
            if t.get(field):
                try:
                    re.compile(t[field], re.IGNORECASE)
                except re.error as e:
                    errs.append(f"{where}: {field} の正規表現が不正: {e}")
    texts = [t.get("text") for t in tlist]
    for tx in sorted({x for x in texts if texts.count(x) > 1}):
        errs.append(f"term の text '{tx}' が重複")
    for cid in sorted((form_ids | arrow_ids) - covered):
        errs.append(f"'{cid}' を候補に持つ term がない")
    for h, ls in HEIGHT_TO_LAYERS.items():
        for l in ls:
            if l not in layer_ids:
                errs.append(f"HEIGHT_TO_LAYERS の '{h}' → '{l}' は layer にない")
    return errs


# ----------------------------------------------------------------------
# 照合と集計
# ----------------------------------------------------------------------


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    for a, b in (("é", "e"), ("É", "E"), ("è", "e")):
        s = s.replace(a, b)
    return s


class Term:
    def __init__(self, idx: int, d: dict):
        self.idx = idx
        self.text = d["text"]
        self.candidates = list(d["candidates"])
        self.context = d["context"]
        self.layer = d.get("layer")
        self.match = re.compile(d["match"], re.IGNORECASE)
        self.exclude = re.compile(d["exclude"], re.IGNORECASE) if d.get("exclude") else None

    def hits(self, s: str) -> bool:
        """除外に当たった部分を埋め草に替えてから match を探す。"""
        if self.exclude is not None:
            s = self.exclude.sub(lambda m: "\0" * len(m.group(0)), s)
        return self.match.search(s) is not None


def read_labels() -> list[tuple[str, str, str, list[str]]]:
    """(id, mech_A, mech_B, 札の高さのリスト)。id の順。"""
    rows = []
    with LABELS.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            hs = [h.strip() for h in (r.get("height") or "").split(",") if h.strip() in HEIGHT_TO_LAYERS]
            rows.append((r["id"], r.get("mech_A", "") or "", r.get("mech_B", "") or "", hs))
    rows.sort(key=lambda r: r[0])
    return rows


class Counts:
    def __init__(self, cat, terms: list[Term], rows):
        self.order = [r[0] for r in rows]
        node_set = {nd["id"] for nd in cat["node"]}
        form_ids = [f["id"] for f in cat["form"]]
        arrow_ids = [a["id"] for a in cat["arrow"]]
        self.term_papers: dict[int, list[str]] = {t.idx: [] for t in terms}
        self.cat_papers: dict[str, list[str]] = {c: [] for c in form_ids + arrow_ids}
        self.node_papers: dict[str, list[str]] = {n: [] for n in node_set}
        self.node_by_term_layer: dict[str, int] = {n: 0 for n in node_set}
        self.form_no_layer: dict[str, int] = {f: 0 for f in form_ids}
        self.form_off_node: dict[str, int] = {f: 0 for f in form_ids}
        self.unmatched = 0
        form_set = set(form_ids)
        for pid, a, b, hs in rows:
            sa, sb = normalize(a), normalize(b)
            hit = [t for t in terms if t.hits(sa) or t.hits(sb)]
            if not hit:
                self.unmatched += 1
            for t in hit:
                self.term_papers[t.idx].append(pid)
            cats = {c for t in hit for c in t.candidates}
            for c in cats:
                self.cat_papers[c].append(pid)
            height_layers = []
            for h in hs:
                for l in HEIGHT_TO_LAYERS[h]:
                    if l not in height_layers:
                        height_layers.append(l)
            for f in sorted(cats & form_set):
                # term ごとに層を決める: layer があればそれ（a）、無ければ height からの近似（b）
                term_layers: set[str] = set()
                use_height = False
                for t in hit:
                    if f in t.candidates:
                        if t.layer:
                            term_layers.add(t.layer)
                        else:
                            use_height = True
                ls = set(term_layers) | (set(height_layers) if use_height else set())
                if not ls:
                    self.form_no_layer[f] += 1
                    continue
                placed = False
                for l in sorted(ls):
                    nid = f"{f}@{l}"
                    if nid in node_set:
                        self.node_papers[nid].append(pid)
                        if l in term_layers:
                            self.node_by_term_layer[nid] += 1
                        placed = True
                if not placed:
                    self.form_off_node[f] += 1


# ----------------------------------------------------------------------
# 出力
# ----------------------------------------------------------------------


def cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def compact_nodes(ids: list[str]) -> str:
    """node の id のリストを form ごとにまとめる（`alfven_wave@{chromosphere, corona}`）。"""
    by: dict[str, list[str]] = {}
    for nid in ids:
        f, l = nid.split("@", 1)
        by.setdefault(f, []).append(l)
    parts = []
    for f, ls in by.items():
        parts.append(f"`{f}@{ls[0]}`" if len(ls) == 1 else f"`{f}@{{{', '.join(ls)}}}`")
    return "、".join(parts)


def build(cat: dict, terms: list[Term], rows, cnt: Counts) -> str:
    layers = [l["id"] for l in cat["layer"]]
    names = {x["id"]: x["name"] for x in cat["form"] + cat["arrow"]}
    terms_of: dict[str, list[str]] = {}
    for t in terms:
        for c in t.candidates:
            terms_of.setdefault(c, []).append(t.text)

    out: list[str] = []
    w = out.append
    w("# 根元の注入の機構の分類（表）")
    w("")
    w("> **生成物。直すのは `categories.toml` と `terms.toml`**（`python3 -I tools/build_mech_tables.py` で作り直す）。")
    w("")
    w(f"入力は `mechanism_labels.tsv`（{len(rows)} 論文、列 `height`・`mech_A`・`mech_B`）。"
      f"どの term にも当たらない論文は {cnt.unmatched} 件（ほとんどは「機構不明」か「-」）。")
    w("")
    w("数え方:")
    w("")
    w("- 照合の前に NFKC で正規化し、`é` を `e` に直す。大文字と小文字を区別しない。term の `exclude` に当たった部分を消してから `match` を探す。A か B のどちらかで当たれば 1。")
    w("- form・arrow・term の数は、それを候補に持つ term（term の行ではその term）に当たった論文の数。"
      "**候補として当たった数で、曖昧な語（「乱流」「波」「横波」「nanoflare」など）は複数の form・arrow に入る**。"
      "数は分類の手がかりで、機構の有力さ・支持の強さを表さない。")
    w("- **node（form × layer）の数**: 論文ごとに、当たった term から form の候補を取り、層を次で決めてその node に数える。"
      "その form を候補に持つ当たった term ごとに、(a) term に `layer` があればその層、"
      "(b) 無ければ札の `height` 列から近似した層（① → photosphere、② → chromosphere と transition_region、③a → corona、③b・④ → solar_wind）を取り、和集合の層の node に数える。"
      "複数の層に当たる論文は各層に数える。")
    w("- **(b) の近似は粗い**: height は選別役が論文ごとに付けた札で、札の中のどの要素の高さかは分からない（例: 「光球の対流 → Alfvén 波 → コロナ加熱」で height が ①・②・③a なら、Alfvén wave も thermal energy も 3 つの層の全部の近似に入る）。"
      "また ② は chromosphere と transition_region の両方に入る。")
    w("- 表のセルの「(a k)」は、そのうち (a)（term の layer）でその層に入った論文の数。"
      "「層なし」は (a) も (b) も無い論文、「node 外」は決まった層にその form の node が無い論文。")
    w("- 例の id は id の順の先頭から 3 つ。")
    w("")

    # 1. form × layer
    w("## 1. form × layer（node）")
    w("")
    w("### 1.1 layer（層）")
    w("")
    w("| id | name | 定義 |")
    w("|---|---|---|")
    for l in cat["layer"]:
        w(f"| `{l['id']}` | {cell(l['name'])} | {cell(l['definition'])} |")
    w("")
    w("### 1.2 form ごとの層の内訳")
    w("")
    w("行が form、列が層。セルは node（form × layer）に数えた論文の数。空のセルはその組の node が無い。")
    w("")
    w(f"| form | 計 | {' | '.join(layers)} | 層なし | node 外 |")
    w(f"|---|---|{'|'.join('---' for _ in layers)}|---|---|")
    node_set = set(cnt.node_papers)
    for f in cat["form"]:
        fid = f["id"]
        cells = []
        for l in layers:
            nid = f"{fid}@{l}"
            if nid not in node_set:
                cells.append("")
            else:
                n = len(cnt.node_papers[nid])
                k = cnt.node_by_term_layer[nid]
                cells.append(f"{n} (a {k})" if k else str(n))
        w(f"| `{fid}` | {len(cnt.cat_papers[fid])} | {' | '.join(cells)} | {cnt.form_no_layer[fid]} | {cnt.form_off_node[fid]} |")
    w("")
    w("### 1.3 form の定義")
    w("")
    w("| id | name | 定義 | 論文の数 | 例の id | term |")
    w("|---|---|---|---|---|---|")
    for f in cat["form"]:
        fid = f["id"]
        ps = cnt.cat_papers[fid]
        w(f"| `{fid}` | {cell(f['name'])} | {cell(f['definition'])} | {len(ps)} | {', '.join(ps[:N_EXAMPLES])} "
          f"| {cell('; '.join(terms_of.get(fid, [])))} |")
    w("")

    # 2. arrow
    w("## 2. arrow（node から node へ移す過程）")
    w("")
    w("from / to は node（`form@layer`）。`form@{a, b}` は同じ form の複数の層をまとめた書き方。")
    w("")
    w("| id | name | from → to | 定義 | 論文の数 | 例の id | term |")
    w("|---|---|---|---|---|---|---|")
    for a in cat["arrow"]:
        aid = a["id"]
        ps = cnt.cat_papers[aid]
        ft = f"{compact_nodes(a['from'])} → {compact_nodes(a['to'])}"
        w(f"| `{aid}` | {cell(a['name'])} | {cell(ft)} | {cell(a['definition'])} | {len(ps)} "
          f"| {', '.join(ps[:N_EXAMPLES])} | {cell('; '.join(terms_of.get(aid, [])))} |")
    w("")

    # 3. reverse lookup
    w("## 3. 用語の逆引き（term → form・arrow の候補）")
    w("")
    w("候補はありそうな順。layer はその term が言う層（form の候補をこの層の node に数える）。")
    w("")
    w("| term | 候補 | layer | 文脈の手がかり | 論文の数 | 例の id |")
    w("|---|---|---|---|---|---|")
    for t in terms:
        cands = "; ".join(f"{names[c]} (`{c}`)" for c in t.candidates)
        ps = cnt.term_papers[t.idx]
        lay = f"`{t.layer}`" if t.layer else ""
        w(f"| {cell(t.text)} | {cell(cands)} | {lay} | {cell(t.context)} | {len(ps)} | {', '.join(ps[:N_EXAMPLES])} |")
    w("")
    return "\n".join(out)


def main() -> int:
    if len(sys.argv) > 1:
        print("引数はとらない", file=sys.stderr)
        return 2
    cat, tdoc = load()
    errs = validate(cat, tdoc)
    if errs:
        print(f"検査で {len(errs)} 件の問題:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1
    terms = [Term(i, d) for i, d in enumerate(tdoc["term"])]
    rows = read_labels()
    cnt = Counts(cat, terms, rows)
    OUT.write_text(build(cat, terms, rows, cnt) + "\n", encoding="utf-8")
    print(
        f"検査 OK。layer {len(cat['layer'])}、form {len(cat['form'])}、node {len(cat['node'])}、"
        f"arrow {len(cat['arrow'])}、term {len(terms)}。論文 {len(rows)}、どの term にも当たらない {cnt.unmatched}。 → {OUT.name}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
