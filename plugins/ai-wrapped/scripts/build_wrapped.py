#!/usr/bin/env python3
"""Inject stats.json into the Wrapped template and write a self-contained HTML page.

Usage: python3 build_wrapped.py stats.json wrapped.html
"""
import json, os, sys

if len(sys.argv) != 3:
    sys.exit("usage: build_wrapped.py stats.json out.html")
here = os.path.dirname(os.path.abspath(__file__))
tpl = open(os.path.join(here, "..", "assets", "template.html"), encoding="utf-8").read()
data = json.load(open(sys.argv[1], encoding="utf-8"))
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
marker = "window.WRAPPED=null;"
if marker not in tpl:
    sys.exit("template marker not found")
html = tpl.replace(marker, "window.WRAPPED=" + blob + ";", 1)
html = html.replace("<title>Claude Wrapped</title>", f"<title>Claude Wrapped {data.get('year', '')}</title>", 1)
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])), exist_ok=True)
open(sys.argv[2], "w", encoding="utf-8").write(html)
print(f"wrote {sys.argv[2]} ({len(html) // 1024} KB)")
