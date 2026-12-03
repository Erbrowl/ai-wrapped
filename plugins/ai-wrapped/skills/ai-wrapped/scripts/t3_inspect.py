#!/usr/bin/env python3
"""Describe T3 Code's local state without printing any conversation content.

Prints, for ~/.t3/userdata/statev2.sqlite: each table, its row count, its columns, and min/max of
date-like and numeric columns. For usage-scan-cache-*.json: the shape of the JSON (keys, types,
list lengths) and the range of date-like values. Text values are never printed.

Usage: python3 t3_inspect.py [--home ~/.t3]
"""
import argparse, glob, json, os, re, sqlite3

ap = argparse.ArgumentParser()
ap.add_argument("--home", default=os.path.expanduser("~/.t3"))
a = ap.parse_args()
ud = os.path.join(a.home, "userdata")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")

db = os.path.join(ud, "statev2.sqlite")
if os.path.exists(db):
    # read in place, read-only: nothing is copied or written to the database
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
    tables = [r[0] for r in con.execute("select name from sqlite_master where type='table' order by name")]
    print(f"== statev2.sqlite: {len(tables)} tables")
    for t in tables:
        n = con.execute(f'select count(*) from "{t}"').fetchone()[0]
        cols = con.execute(f'pragma table_info("{t}")').fetchall()
        print(f"\n[{t}] {n} rows")
        for c in cols:
            name, typ = c[1], c[2]
            info = ""
            if n and re.search(r"(at|time|date|ts|created|updated|count|tokens|cost|duration)", name, re.I):
                try:
                    lo, hi = con.execute(f'select min("{name}"), max("{name}") from "{t}"').fetchone()
                    if isinstance(lo, (int, float)) or (isinstance(lo, str) and DATE.match(lo)):
                        info = f"  min={lo} max={hi}"
                except sqlite3.Error:
                    pass
            print(f"  - {name} {typ}{info}")
        if n and any(c[1] in ("kind", "type", "role", "provider", "status") for c in cols):
            for c in cols:
                if c[1] in ("kind", "type", "role", "provider", "status"):
                    vals = con.execute(f'select "{c[1]}", count(*) from "{t}" group by 1 order by 2 desc limit 12').fetchall()
                    print(f"    {c[1]} values: {vals}")
    con.close()
else:
    print("no statev2.sqlite")


def shape(x, depth=0, key="root", dates=None):
    pad = "  " * depth
    if isinstance(x, dict):
        print(f"{pad}{key}: object, {len(x)} keys")
        ks = list(x)
        sample = ks[:8]
        if all(DATE.match(str(k)) for k in ks[:20]) and ks:
            print(f"{pad}  (keys are dates: {min(ks)} -> {max(ks)})")
            sample = ks[:1]
        elif len(ks) > 40:
            print(f"{pad}  (many keys, showing structure of the first)")
            sample = ks[:1]
        for k in sample:
            if depth < 5:
                shape(x[k], depth + 1, k if not ("/" in str(k) or "\\" in str(k)) else "<path>", dates)
    elif isinstance(x, list):
        print(f"{pad}{key}: list of {len(x)}")
        if x and depth < 5:
            shape(x[0], depth + 1, "[0]", dates)
    elif isinstance(x, str):
        if DATE.match(x):
            dates.append(x[:10])
            print(f"{pad}{key}: date-like string")
        else:
            print(f"{pad}{key}: string")
    else:
        print(f"{pad}{key}: {type(x).__name__} = {x}" if isinstance(x, (int, float)) else f"{pad}{key}: {type(x).__name__}")


for f in sorted(glob.glob(os.path.join(ud, "usage-scan-cache*.json"))):
    print(f"\n== {os.path.basename(f)} ({os.path.getsize(f) // 1024} KB)")
    d = json.load(open(f))
    dates = []
    shape(d, 0, "root", dates)
    txt = open(f).read()
    found = sorted(set(re.findall(r'"(20\d\d-\d\d-\d\d)', txt)))
    if found:
        print(f"date range in file: {found[0]} -> {found[-1]} ({len(found)} distinct days)")
