"""標本の論文を、外部のモデルに全文を送ってよいかの許可のはっきりさで 4 つの段に分け、
search/license_tiers.tsv に書く（doc/license.md 5.4 節、事後の感度分析のため）。

段:
  1 = Creative Commons の論文（権利者の明示の許可）
      arXiv: OAI-PMH の <license> が creativecommons.org（search/arxiv_license.tsv、tools/arxiv_license.py）
      それ以外: PDF の 1〜3 ページに "Creative Commons" の表示がある
  2 = arXiv の既定のライセンス（arXiv の API の規約が研究での利用を許す）
  3 = AAS の誌の Free Access（ADS 経由で取った ApJ・ApJL・ApJS で、CC の表示が無いもの）
  4 = それ以外（著者の手持ちの写しで CC の表示が無いもの、ARA&A など。大学の購読で取った可能性がある）

使い方: python3 -I tools/license_tiers.py（pdftotext が要る。PDF は paper/bulk/）
"""
import csv
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "search" / "fetch_ledger.tsv"
ARXIV = ROOT / "search" / "arxiv_license.tsv"
OUT = ROOT / "search" / "license_tiers.tsv"


def pdf_cc(bib):
    p = ROOT / "paper" / "bulk" / (re.sub(r"[^A-Za-z0-9._-]", "_", bib) + ".pdf")
    if not p.exists():
        sys.exit(f"PDF が無い: {p}")
    t = subprocess.run(["pdftotext", "-l", "3", str(p), "-"], capture_output=True, text=True).stdout
    m = re.search(r"Creative\s+Commons\s+(Attribution[\w\s-]*?\d(\.\d)?)", t)
    return ("CC " + re.sub(r"\s+", " ", m.group(1))) if m else ""


def main():
    ax = {r["bibcode"]: r["license"] for r in csv.DictReader(ARXIV.open(), delimiter="\t")}
    rows = []
    for r in csv.DictReader(LEDGER.open(), delimiter="\t"):
        b, s = r["bibcode"], r["source"]
        if s == "arxiv":
            if b not in ax:
                sys.exit(f"arXiv のライセンスが無い: {b}（tools/arxiv_license.py を先に）")
            lic = ax[b]
            tier = 1 if "creativecommons.org" in lic else 2
        else:
            lic = pdf_cc(b)
            if lic:
                tier = 1
            elif s == "ads" and re.match(r"\d{4}ApJ", b):
                lic, tier = "AAS Free Access", 3
            else:
                lic, tier = "unknown", 4
        rows.append([b, s, lic, tier])
    with OUT.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["bibcode", "source", "license", "tier"])
        w.writerows(rows)
    for t in (1, 2, 3, 4):
        n = [x for x in rows if x[3] == t]
        print(f"段 {t}: {len(n)}（" + "、".join(f"{s} {sum(1 for x in n if x[1] == s)}" for s in ("arxiv", "ads", "author_copy")) + "）")


if __name__ == "__main__":
    main()
