#!/usr/bin/env python3
"""Film the Wrapped as a 1080x1920 MP4 to post as an Instagram story ("people watching my Wrapped").

Usage: python3 render_reel.py wrapped.html out.mp4 [scenes] [--max-mb 15]
  scenes: comma-separated card_id:seconds (default: the REEL list below, the funniest and most
  telling cards, under the 60 s limit of an Instagram story). Missing cards are skipped.
  --max-mb: re-encode at a higher CRF until the file fits (an Artifact takes binary files up to 15 MB).
  The size is printed at the end.
Needs Playwright (pip install playwright && playwright install chromium) and ffmpeg.

The whole sequence is filmed in one go inside the page: a segmented progress bar at the top
(one segment per card, all the same width; each fills over its card's duration), and each card slides in over the previous one,
like swiping to the next story. The page runs on a virtual clock: every frame advances time by
exactly 1/30 s and every CSS animation and transition is set to that time, so counters, ticking
dates, flips and slides land on their frames whatever the speed of the machine. Each frame is
captured only after the browser has painted it, so no frame comes out half drawn.
No sound: add music in Instagram.
"""
import asyncio, os, subprocess, sys

FPS = 30
REEL = ("intro:2.5,debut:4.5,riche:2,tokens:6,pic:3,livres:3,sessions:3,prompts:3,actions:3,runs:3,"
        "seance:3,question:2,minuit:3,commits:3,serie:3,statut:3,espace:3.5,fin:2.5")

CLOCK = """
(() => {
  let vt = 0, q = [], id = 0;
  const nraf = window.requestAnimationFrame.bind(window);
  window.__painted = () => new Promise(r => nraf(() => nraf(r)));
  performance.now = () => vt;
  window.requestAnimationFrame = cb => { q.push([++id, cb]); return id; };
  window.cancelAnimationFrame = n => { q = q.filter(([i]) => i !== n); };
  window.__step = dt => {
    vt += dt;
    const run = q; q = [];
    for (const [, cb] of run) { try { cb(vt); } catch (e) {} }
    for (const a of document.getAnimations()) {
      if (a.__s === undefined) { a.__s = vt - (a.currentTime || 0); a.pause(); }
      a.currentTime = vt - a.__s;
    }
  };
})();
"""

async def record(html, out, scenes=REEL, setup=None, chrome=None):
    from playwright.async_api import async_playwright
    url = "file://" + os.path.abspath(html)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=chrome or os.environ.get("CHROME") or None)
        pg = await b.new_page(viewport={"width": 360, "height": 640}, device_scale_factor=3)
        await pg.add_init_script(CLOCK)
        if setup:
            await setup(pg)
        await pg.goto(url + "#reel=" + scenes)
        await pg.wait_for_function("document.documentElement.dataset.ready==='1'")
        kept = await pg.evaluate("[...document.querySelectorAll('.card')].map(c=>c.dataset.k)")
        secs = sum(float(x.split(":")[1]) for x in scenes.split(",") if x.split(":")[0] in kept)
        print("cards:", ", ".join(kept), f"({secs:.1f} s)")
        total = secs + 0.6
        n = round(total * FPS)
        tmp = out[:-4] + ".part.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                               "-c:v", "mjpeg", "-i", "-",
                               "-vf", f"scale=1080:1920,fade=t=in:st=0:d=0.3:color=0x1e1e1e,fade=t=out:st={total - 0.5:.2f}:d=0.5:color=0x1e1e1e,format=yuv420p",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                               "-r", str(FPS), "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
        for f in range(n):
            await pg.evaluate(f"__step({1000 / FPS})")
            await pg.evaluate("__painted()")  # wait until the browser has painted this step
            ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
        ff.stdin.close()
        if ff.wait() != 0:
            raise SystemExit("ffmpeg failed")
        os.replace(tmp, out)
        await b.close()
    print(out)

def shrink(path, max_mb):
    """Re-encode from the first render, a little harder each time, until the file is at most max_mb (10^6 bytes)."""
    src = path[:-4] + ".full.mp4"
    os.replace(path, src)
    for crf in (23, 26, 29, 32, 35):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], check=True)
        if os.path.getsize(path) <= max_mb * 1e6:
            break
    os.remove(src)


if __name__ == "__main__":
    args, max_mb = sys.argv[1:], None
    if "--max-mb" in args:
        i = args.index("--max-mb")
        max_mb = float(args[i + 1]); del args[i:i + 2]
    if len(args) < 2 or not args[1].endswith(".mp4"):
        sys.exit(__doc__)
    asyncio.run(record(args[0], args[1], args[2] if len(args) > 2 else REEL))
    if max_mb and os.path.getsize(args[1]) > max_mb * 1e6:
        shrink(args[1], max_mb)
    mb = os.path.getsize(args[1]) / 1e6
    print(f"{args[1]}: {mb:.1f} MB" + (f", still over {max_mb:g} MB" if max_mb and mb > max_mb else ""))
