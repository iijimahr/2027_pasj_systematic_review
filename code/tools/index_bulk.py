"""paper/bulk/ の PDF ごとに、ライセンスと許可の段を一覧にして paper/bulk/LICENSES.tsv に書く。
PDF の置き場だけを見ても、外部のモデルに送ってよいかが分かるようにするため（doc/license.md 5.4 節）。

- 読む表（どれもリポジトリで追跡している）:
    標本: search/fetch_ledger.tsv（取得元）と search/license_tiers.tsv（ライセンスと段）
    予備: search/reserve_ledger.tsv と search/reserve_license.tsv（arXiv。CC は段 1、それ以外は段 2）
- 列: file, bibcode, set（sample か reserve）, source, license, tier, url。
  どの表にも無い PDF は set を "unknown"、tier を空にする（外部のモデルに送る前に確かめる）。
- 出力は paper/ の中なので追跡しない（全 worktree で共用）。PDF を足したら、このスクリプトを走らせ直す。

使い方: リポジトリの根で python3 -I tools/index_bulk.py
"""
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BULK = ROOT / "paper" / "bulk"
S = ROOT / "search"


def read(name):
    p = S / name
    return {r["bibcode"]: r for r in csv.DictReader(p.open(), delimiter="\t")} if p.exists() else {}


def fname(bib):
    return re.sub(r"[^A-Za-z0-9._-]", "_", bib) + ".pdf"


def main():
    rows = {}
    led, tiers = read("fetch_ledger.tsv"), read("license_tiers.tsv")
    for b, r in led.items():
        t = tiers.get(b, {})
        rows[fname(b)] = [b, "sample", r["source"], t.get("license", ""), t.get("tier", ""), r["url"]]
    res, lic = read("reserve_ledger.tsv"), read("reserve_license.tsv")
    for b, r in res.items():
        if fname(b) in rows:
            continue
        L = lic[b]["license"]
        rows[fname(b)] = [b, "reserve", "arxiv", L, "1" if "creativecommons.org" in L else "2", r["url"]]
    out = []
    for p in sorted(BULK.glob("*.pdf")):
        out.append([p.name] + rows.get(p.name, ["", "unknown", "", "", "", ""]))
    with (BULK / "LICENSES.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["file", "bibcode", "set", "source", "license", "tier", "url"])
        w.writerows(out)
    n = {}
    for r in out:
        n[(r[2], r[5])] = n.get((r[2], r[5]), 0) + 1
    print(len(out), "本", " ".join(f"{s}/段{t or '?'}={c}" for (s, t), c in sorted(n.items())))


if __name__ == "__main__":
    main()
