#!/usr/bin/env python3
"""Merge one private-dashboard db document into the public site's data files.

Usage:
  python3 tools/sync.py briefing path/to/YYYY-MM-DD.json   # a briefings/{date} doc
  python3 tools/sync.py picks    path/to/YYYY-MM-DD.json   # a picks/{monday} doc (filename = Monday)

Only public fields are kept: briefings drop the private Claude Doc link and tasks
(`doc` points to the public b/DATE.html page when it exists),
picks drop `wants`. Updates data/meta.json with today's date.
Optional English copies ride along: a briefing doc may carry `en` {headlines, tracks},
a picks doc may carry `en` {items, know} (same order as the Chinese lists) and `city`
("Philadelphia" | "Shenzhen"); the site's 中/EN toggle uses them.
"""
import json, os, sys, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda n: os.path.join(ROOT, "data", n)
def load(n, default):
    try:
        with open(D(n), encoding="utf8") as f: return json.load(f)
    except FileNotFoundError: return default
def save(n, v):
    with open(D(n), "w", encoding="utf8") as f: json.dump(v, f, ensure_ascii=False)
kind, path = sys.argv[1], sys.argv[2]
doc = json.load(open(path, encoding="utf8"))
key = doc.get("date") or doc.get("week") or os.path.basename(path)[:-5]
if kind == "briefing":
    rows = {x["date"]: x for x in load("briefings.json", [])}
    row = {"date": key, **{k: doc[k] for k in ("tag", "headlines", "tracks", "en") if k in doc}}
    row.get("tracks", {}).pop("task", None)  # tasks stay private
    row.get("en", {}).get("tracks", {}).pop("task", None)
    if os.path.exists(os.path.join(ROOT, "b", key + ".html")):
        row["doc"] = "b/" + key + ".html"  # public full-text page, never the private Claude Doc
    rows[key] = row
    save("briefings.json", [rows[k] for k in sorted(rows)])
elif kind == "picks":
    p = load("picks.json", {})
    p[key] = {"items": doc.get("items", []), "know": doc.get("know", [])}
    for k in ("en", "city"):
        if k in doc: p[key][k] = doc[k]
    save("picks.json", p)
else:
    sys.exit("kind must be briefing or picks")
meta = load("meta.json", {})
meta["updated"] = datetime.date.today().isoformat()
if kind == "picks" and doc.get("city"): meta["city"] = doc["city"]
save("meta.json", meta)
print("synced", kind, key)
