#!/usr/bin/env python3
"""SciX（旧 ADS）で検索式の結果を全件取り、生の JSON を保存し、queries.yaml に記録を足す。

使い方: python3 -I tools/scix_fetch.py <queries.json> <query_name> <out_dir>
  queries.json は tools/scix_count.py と同じ形（blocks と queries）。
  生の結果: <out_dir>/<日付>_<query_name>.json（抄録を含むので追跡しない）
  記録: search/queries.yaml に、式・日時・件数・入口・結果の sha256 を足す（追跡する）。
トークンは ~/.config/scix/token。1 ページ 2000 件、間隔 1 秒、並びは bibcode の昇順（関連度の並びは使わない）。
"""
import json, os, sys, time, hashlib, datetime, urllib.parse, urllib.request

BASE = os.environ.get("SCIX_API", "https://api.scixplorer.org/v1")
TOKEN = open(os.path.expanduser("~/.config/scix/token")).read().strip()
FL = "bibcode,title,abstract,keyword,year,pubdate,doctype,property,doi,identifier,pub,author,aff,citation_count,esources"

def page(q, start):
    url = f"{BASE}/search/query?" + urllib.parse.urlencode({"q": q, "fl": FL, "rows": 2000, "start": start, "sort": "bibcode asc"})
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "generic-client"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["response"]

def main():
    spec_path, name, out_dir = sys.argv[1:4]
    spec = json.load(open(spec_path))
    item = next(x for x in spec["queries"] if x["name"] == name)
    q = item["q"].format(**{k: f"({v})" for k, v in spec["blocks"].items()})
    now = datetime.datetime.now(datetime.timezone.utc)
    docs, start = [], 0
    while True:
        r = page(q, start); docs += r["docs"]; start += len(r["docs"])
        if start >= r["numFound"] or not r["docs"]: break
        time.sleep(1)
    assert len(docs) == r["numFound"], (len(docs), r["numFound"])
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{now:%Y-%m-%d}_{name}.json")
    blob = json.dumps({"query": q, "api": BASE, "retrieved": now.isoformat(), "fl": FL, "docs": docs}, ensure_ascii=False, indent=0).encode()
    open(out, "wb").write(blob)
    sha = hashlib.sha256(blob).hexdigest()
    with open("search/queries.yaml", "a") as f:
        f.write(f"- name: {name}\n  retrieved: \"{now.isoformat()}\"\n  api: {BASE}\n  count: {len(docs)}\n  raw: {out}\n  raw_sha256: {sha}\n  spec: {spec_path}\n  query: {json.dumps(q, ensure_ascii=False)}\n")
    print(len(docs), out, sha)

if __name__ == "__main__":
    main()
