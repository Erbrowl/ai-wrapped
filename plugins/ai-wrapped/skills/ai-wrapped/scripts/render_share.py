#!/usr/bin/env python3
"""Export the share images of wrapped.html as 1080x1920 PNG, ready to post as stories.

Usage: python3 render_share.py wrapped.html out_dir [keys]
  keys: comma-separated image ids (default: the SHARE list below). Missing ones are skipped.
  Images: recap, favoris, tokens, livres, semaines, anneaux, papier, debut, outils, minuit, seance, statut, espace, modele, top-modeles.
  Any other story card id (intro, pic, commits...) also works: it is shown alone, without interface.
Needs Playwright: pip install playwright && playwright install chromium (the page loads its fonts from Google Fonts).
"""
import asyncio, os, sys

SHARE = "recap,favoris,tokens,livres,semaines,papier,anneaux,debut,outils,minuit,seance,statut,espace,modele,top-modeles"

async def main(html, out, keys, setup=None, chrome=None):
    from playwright.async_api import async_playwright
    os.makedirs(out, exist_ok=True)
    url = "file://" + os.path.abspath(html)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=chrome or os.environ.get("CHROME") or None)
        for k in keys:
            pg = await b.new_page(viewport={"width": 360, "height": 640}, device_scale_factor=3)
            if setup:
                await setup(pg)
            await pg.goto(url + "#share-" + k)
            await pg.wait_for_function("document.documentElement.dataset.ready==='1'")
            await pg.evaluate("document.fonts.ready")
            await pg.wait_for_timeout(800)
            shown = await pg.evaluate("document.documentElement.classList.contains('xmode') ? document.documentElement.dataset.shown : document.querySelector('.card.on').dataset.k")
            if shown != k:
                print(f"{k}: no such image, skipped"); await pg.close(); continue
            f = os.path.join(out, f"wrapped-{k}.png")
            await pg.screenshot(path=f); print(f); await pg.close()
        await b.close()

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    keys = (sys.argv[3] if len(sys.argv) > 3 else SHARE).split(",")
    asyncio.run(main(sys.argv[1], sys.argv[2], keys))
