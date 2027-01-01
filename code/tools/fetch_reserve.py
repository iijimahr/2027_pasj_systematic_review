"""標本を増やすときの予備として、層別の順位表（search/raw/node_sample.tsv）のうち
まだ取っていない arXiv の論文のライセンスを OAI-PMH で調べ、Creative Commons の論文の PDF を取る（イシュー 0049）。

- 標本の台帳（search/fetch_ledger.tsv、公開する束に入る）には書かない。予備は別の表に書く:
    search/reserve_license.tsv: bibcode, arxiv_id, rank, license, updated, checked
    search/reserve_ledger.tsv:  bibcode, arxiv_id, rank, url, sha256, bytes, fetched
  標本に入れると決めたら、そのとき標本の台帳へ移す。
- 順位（rank、論文が属する層での最小の順位）の小さい順に調べる。k を上げたときに先に入る論文から。
- ライセンスは tools/arxiv_license.py と同じ取り方（<license> が無ければ "default"）。
- PDF は既定で CC の論文（creativecommons.org、doc/license.md 5.4 節の段 1）だけ取る。--tier2 を付けると arXiv の既定のライセンス（段 2）も取る。保存は paper/bulk/（共用、追跡しない）。
- PDF を取ったら paper/bulk/LICENSES.tsv（PDF ごとのライセンスと段、tools/index_bulk.py）を作り直す。
- PDF の取得が 5 回続けて失敗したら止める（断られている恐れ）。
- 間隔: OAI-PMH は 1 件ごとに 3 秒、PDF は 1 本ごとに 5 秒（--wait 秒で変える）。途中で止めても、書いた分は飛ばして続きから。

使い方: リポジトリの根で python3 -I tools/fetch_reserve.py [license|pdf|all] [--max-rank N] [--tier2] [--wait 秒]
"""
import csv
import datetime
import hashlib
import json
import os
import pathlib
import re
import runpy
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "search" / "raw" / "node_sample.tsv"
LEDGER = ROOT / "search" / "fetch_ledger.tsv"
LIC = ROOT / "search" / "reserve_license.tsv"
RES = ROOT / "search" / "reserve_ledger.tsv"
DOCS = ["2026-11-24_union_v5.json", "2026-11-26_widen_v6.json", "2026-11-24_outside_v5.json"]
OAI = "https://oaipmh.arxiv.org/oai?verb=GetRecord&identifier=oai:arXiv.org:{}&metadataPrefix=arXiv"
NS = {"o": "http://www.openarchives.org/OAI/2.0/", "a": "http://arxiv.org/OAI/arXiv/"}
UA = "Mozilla/5.0 (literature review script)"


def candidates(max_rank):
    docs = {}
    for f in DOCS:
        for d in json.load((ROOT / "search" / "raw" / f).open())["docs"]:
            docs[d["bibcode"]] = d
    done = {r["bibcode"] for r in csv.DictReader(LEDGER.open(), delimiter="\t")}
    rank = {}
    for r in csv.DictReader(SAMPLE.open(), delimiter="\t"):
        rank[r["bibcode"]] = min(int(r["rank"]), rank.get(r["bibcode"], 10**9))
    out = []
    for b, rk in sorted(rank.items(), key=lambda x: (x[1], x[0])):
        if b in done or rk >= max_rank:
            continue
        ax = [str(x)[6:] for x in docs.get(b, {}).get("identifier", []) if str(x).lower().startswith("arxiv:")]
        if ax:
            out.append((b, ax[0], rk))
    return out


def get(url, accept="*/*"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as f:
                return f.read()
        except Exception as e:  # 503 などは待って取り直す
            print(f"  {url}: {e}、待って取り直す", file=sys.stderr, flush=True)
            time.sleep(30 * (attempt + 1))
    return None


def table(path, header):
    if not path.exists():
        path.write_text("\t".join(header) + "\n")
    return {r["bibcode"]: r for r in csv.DictReader(path.open(), delimiter="\t")}


def licenses(cands):
    done = table(LIC, ["bibcode", "arxiv_id", "rank", "license", "updated", "checked"])
    with LIC.open("a", newline="") as fo:
        w = csv.writer(fo, delimiter="\t", lineterminator="\n")
        for b, aid, rk in cands:
            if b in done:
                continue
            raw = get(OAI.format(aid))
            if raw is None:
                print("ERR license", b, aid, flush=True)
                continue
            root = ET.fromstring(raw)
            err = root.find("o:error", NS)
            if err is not None:
                print("ERR", aid, err.get("code"), err.text, flush=True)
                time.sleep(3)
                continue
            meta = root.find(".//a:arXiv", NS)
            lic = meta.findtext("a:license", default="", namespaces=NS).strip() or "default"
            upd = meta.findtext("a:updated", default="", namespaces=NS) or meta.findtext("a:created", default="", namespaces=NS)
            w.writerow([b, aid, rk, lic, upd, time.strftime("%Y-%m-%d")])
            fo.flush()
            print(rk, aid, lic, flush=True)
            time.sleep(3)


def pdfs(max_rank, tier2=False, wait=5.0):
    lic = table(LIC, ["bibcode", "arxiv_id", "rank", "license", "updated", "checked"])
    done = table(RES, ["bibcode", "arxiv_id", "rank", "url", "sha256", "bytes", "fetched"])
    os.makedirs(ROOT / "paper" / "bulk", exist_ok=True)
    rows = sorted(lic.values(), key=lambda r: (int(r["rank"]), r["bibcode"]))
    fails = 0
    with RES.open("a", newline="") as fo:
        w = csv.writer(fo, delimiter="\t", lineterminator="\n")
        for r in rows:
            b, aid = r["bibcode"], r["arxiv_id"]
            if b in done or int(r["rank"]) >= max_rank or not (tier2 or "creativecommons.org" in r["license"]):
                continue
            data = url = None
            for url in (f"https://export.arxiv.org/pdf/{aid}", f"https://arxiv.org/pdf/{aid}"):
                data = get(url, "application/pdf,*/*")
                if data and data[:4] == b"%PDF":
                    break
                data = None
            if data is None:
                print("ERR pdf", b, aid, flush=True)
                fails += 1
                if fails >= 5:  # 続けて失敗したら、断られている恐れがあるので止める
                    sys.exit("PDF の取得が 5 回続けて失敗したので止める")
                time.sleep(wait)
                continue
            fails = 0
            path = ROOT / "paper" / "bulk" / (re.sub(r"[^A-Za-z0-9._-]", "_", b) + ".pdf")
            path.write_bytes(data)
            now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            w.writerow([b, aid, r["rank"], url, hashlib.sha256(data).hexdigest(), len(data), now])
            fo.flush()
            print("ok", r["rank"], b, len(data), flush=True)
            time.sleep(wait)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    max_rank = int(sys.argv[sys.argv.index("--max-rank") + 1]) if "--max-rank" in sys.argv else 10**9
    if mode in ("license", "all"):
        licenses(candidates(max_rank))
    if mode in ("pdf", "all"):
        wait = float(sys.argv[sys.argv.index("--wait") + 1]) if "--wait" in sys.argv else 5.0
        pdfs(max_rank, "--tier2" in sys.argv, wait)
        runpy.run_path(str(ROOT / "tools" / "index_bulk.py"), run_name="__main__")  # paper/bulk/LICENSES.tsv を作り直す


if __name__ == "__main__":
    main()
