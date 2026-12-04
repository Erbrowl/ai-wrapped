#!/usr/bin/env python3
"""Assemble assets/page/ (index.html plus its parts), inject stats.json and write a self-contained HTML page.

Usage: python3 build_wrapped.py stats.json wrapped.html
"""
import html as H, json, os, re, sys

if len(sys.argv) != 3:
    sys.exit("usage: build_wrapped.py stats.json out.html")
here = os.path.dirname(os.path.abspath(__file__))
page = os.path.join(here, "..", "assets", "page")
read = lambda n: open(os.path.join(page, n), encoding="utf-8").read()
tpl = re.sub(r"^\{\{include (\S+)\}\}\n", lambda m: read(m.group(1)), read("index.html"), flags=re.M)
data = json.load(open(sys.argv[1], encoding="utf-8"))
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
marker = "window.WRAPPED=null;"
if marker not in tpl:
    sys.exit("template marker not found")
html = tpl.replace(marker, "window.WRAPPED=" + blob + ";", 1)
title = H.escape(data.get("title") or "Claude Wrapped")
html = html.replace("<title>Claude Wrapped</title>", f"<title>{title} {data.get('year', '')}</title>", 1)
html = html.replace('aria-label="Claude Wrapped"', f'aria-label="{title}"', 1)
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])), exist_ok=True)
open(sys.argv[2], "w", encoding="utf-8").write(html)
print(f"wrote {sys.argv[2]} ({len(html) // 1024} KB)")
