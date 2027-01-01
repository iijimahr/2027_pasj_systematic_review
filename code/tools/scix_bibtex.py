#!/usr/bin/env python3
"""原稿の \\cite の鍵（SciX の bibcode）を集め、refs.bib に無いものを SciX から BibTeX で取って足す。

使い方: python3 -I tools/scix_bibtex.py [manuscript_dir]   （既定は manuscript）
  鍵は bibcode をそのまま使う（例: \\citep{2007ApJS..171..520C}）。bibcode でない鍵は飛ばして名前を出す。
  既に refs.bib にある鍵は取らない（手で直した項目を上書きしない）。
トークンは ~/.config/scix/token。一度に送るのは 200 件まで、間隔 1 秒。
"""
import glob, json, os, re, sys, time, urllib.request

BASE = os.environ.get("SCIX_API", "https://api.scixplorer.org/v1")
BIBCODE = re.compile(r"^\d{4}[A-Za-z&.]{5}[A-Za-z0-9.]{4}[A-Za-z0-9.:][0-9.]{4}[A-Z.]$")

def cited_keys(d):
    keys = set()
    for p in glob.glob(os.path.join(d, "**", "*.tex"), recursive=True):
        s = re.sub(r"(?<!\\)%.*", "", open(p).read())
        for m in re.finditer(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\]){0,2}\{([^}]*)\}", s):
            keys.update(k.strip() for k in m.group(1).split(",") if k.strip())
    return keys

def bib_keys(path):
    if not os.path.exists(path): return set()
    return set(re.findall(r"^@\w+\{([^,]+),", open(path).read(), re.M))

def export(bibcodes, token):
    req = urllib.request.Request(f"{BASE}/export/bibtex", data=json.dumps({"bibcode": bibcodes}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "generic-client"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["export"]

def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "manuscript"
    bib = os.path.join(d, "refs.bib")
    want = sorted(cited_keys(d) - bib_keys(bib))
    other = [k for k in want if not BIBCODE.match(k)]
    todo = [k for k in want if BIBCODE.match(k)]
    if other: print("bibcode でない鍵（手で refs.bib に足す）:", " ".join(other))
    if not todo: print("足す項目なし"); return
    token = open(os.path.expanduser("~/.config/scix/token")).read().strip()
    out = []
    for i in range(0, len(todo), 200):
        if i: time.sleep(1)
        out.append(export(todo[i:i + 200], token))
    with open(bib, "a") as f:
        f.write("\n" + "\n".join(out))
    got = bib_keys(bib)
    miss = [k for k in todo if k not in got]
    print(f"足した: {len(todo) - len(miss)} 件")
    if miss: print("SciX で見つからない:", " ".join(miss))

if __name__ == "__main__":
    main()
