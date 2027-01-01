#!/usr/bin/env python3
"""SciX（旧 ADS）で検索式の件数だけを数える（rows=0）。結果は TSV で標準出力へ。

使い方: python3 -I tools/scix_count.py <queries.json> [--facet-year]
  queries.json: {"blocks": {"W": "...", ...}, "queries": [{"name": "...", "q": "{W} AND {E}"}, ...]}
トークンは ~/.config/scix/token から読む（リポジトリに置かない）。間隔は 1 秒。
"""
import json, os, sys, time, urllib.parse, urllib.request, datetime

BASE = os.environ.get("SCIX_API", "https://api.scixplorer.org/v1")
TOKEN = open(os.path.expanduser("~/.config/scix/token")).read().strip()

def count(q):
    url = f"{BASE}/search/query?" + urllib.parse.urlencode({"q": q, "rows": 0})
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "generic-client"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["response"]["numFound"], r.headers.get("X-RateLimit-Remaining")

def main():
    spec = json.load(open(sys.argv[1]))
    blocks = spec["blocks"]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    print(f"# {now} {BASE}")
    print("name\tcount\tquery")
    rem = None
    for item in spec["queries"]:
        q = item["q"].format(**{k: f"({v})" for k, v in blocks.items()})
        n, rem = count(q)
        print(f"{item['name']}\t{n}\t{q}", flush=True)
        time.sleep(1)
    print(f"# rate-limit remaining: {rem}")

if __name__ == "__main__":
    main()
