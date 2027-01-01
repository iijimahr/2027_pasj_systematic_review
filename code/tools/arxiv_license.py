"""台帳（search/fetch_ledger.tsv）の arXiv の論文のライセンスを arXiv の OAI-PMH から取り、
search/arxiv_license.tsv に書く（doc/license.md）。

- 取るのはメタデータ（CC0）だけで、全文は取らない。
- 1 件ずつ 3 秒の間隔をあける。途中で止めても、書いた分は飛ばして続きから取る。
- <license> が無い論文は、arXiv の既定のライセンス（非独占の配布許諾）として "default" と書く。
- OAI-PMH が返すのは記録の現在のライセンス（最新版のもの）。版ごとの違いは見ない。

使い方: python3 -I tools/arxiv_license.py
"""
import csv
import pathlib
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "search" / "fetch_ledger.tsv"
OUT = ROOT / "search" / "arxiv_license.tsv"
URL = "https://oaipmh.arxiv.org/oai?verb=GetRecord&identifier=oai:arXiv.org:{}&metadataPrefix=arXiv"
UA = "review-paper-license-check/0.1"
NS = {"o": "http://www.openarchives.org/OAI/2.0/", "a": "http://arxiv.org/OAI/arXiv/"}
WAIT = 3.0


def arxiv_ids():
    rows = csv.DictReader(LEDGER.open(), delimiter="\t")
    for r in rows:
        if r["source"] != "arxiv":
            continue
        m = re.search(r"/pdf/(.+?)(v\d+)?$", r["url"])
        if not m:
            sys.exit(f"arXiv の id を読めない: {r['url']}")
        yield r["bibcode"], m.group(1)


def fetch(aid):
    req = urllib.request.Request(URL.format(aid), headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as f:
                return f.read()
        except Exception as e:  # 503 などは待って取り直す
            print(f"  {aid}: {e}、待って取り直す", file=sys.stderr)
            time.sleep(30 * (attempt + 1))
    sys.exit(f"{aid} を取れなかった")


def main():
    done = set()
    if OUT.exists():
        done = {r["arxiv_id"] for r in csv.DictReader(OUT.open(), delimiter="\t")}
    new = not OUT.exists()
    with OUT.open("a", newline="") as fo:
        w = csv.writer(fo, delimiter="\t", lineterminator="\n")
        if new:
            w.writerow(["bibcode", "arxiv_id", "license", "updated", "checked"])
        for bib, aid in arxiv_ids():
            if aid in done:
                continue
            root = ET.fromstring(fetch(aid))
            err = root.find("o:error", NS)
            if err is not None:
                sys.exit(f"{aid}: {err.get('code')} {err.text}")
            meta = root.find(".//a:arXiv", NS)
            lic = meta.findtext("a:license", default="", namespaces=NS).strip() or "default"
            upd = meta.findtext("a:updated", default="", namespaces=NS) or meta.findtext("a:created", default="", namespaces=NS)
            w.writerow([bib, aid, lic, upd, time.strftime("%Y-%m-%d")])
            fo.flush()
            print(aid, lic)
            time.sleep(WAIT)


if __name__ == "__main__":
    main()
