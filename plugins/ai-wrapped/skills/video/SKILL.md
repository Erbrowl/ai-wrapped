---
name: video
description: Films the AI Wrapped story as a vertical 1080x1920 MP4 of about 55 seconds, ready for an Instagram story. Use when the user wants a video of their Wrapped, or after ai-wrapped:html when the video was requested.
---

# Story video

Talk to the user in their language. The video takes its language from the page, so build it with the
right `--lang` first (`ai-wrapped:html`).

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_reel.py out/wrapped.html out/wrapped-story.mp4
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_reel.py out/wrapped.html out/wrapped-story.mp4 "intro:2.5,tokens:6,minuit:3,fin:2.5"
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_reel.py out/wrapped.html out/wrapped-story.mp4 --max-mb 15
```

Run it from the work directory. It prints the file size at the end. `--max-mb 15` re-encodes at a higher
compression until the video fits under 15 MB, the limit of a binary file in an artifact: use it before
publishing the video with the page. Deliver it as the Deliver section of `ai-wrapped:html` says.

Needs Playwright (`pip install playwright && playwright install chromium`, or `uvx --with playwright
python ...`) and ffmpeg. Allow a few minutes: run it in the background on a slow machine.

What it films: a vertical 1080x1920 video at 30 frames per second, about 55 s (an Instagram story lasts
60 s at most), with the most telling cards in an order that tells the year (how much, how, when, who):
intro, first conversation; "rich in tokens", counter, biggest day, "times Les Misérables"; sessions,
prompts, actions per prompt, agent working hours, record session; question then favorite hour, commits and
the paper stack, streak; status, dev space; the year. No recap and no model cards.

- Cards last 3 s (2 s for one-line hooks, more for the scrolling date and the counter).
- Filmed in one go, with a segmented bar at the top (one segment per card, all the same width, each
  filling at the speed of its card).
- Two kinds of transitions: between chapters, the whole card slides over the previous one like moving to
  the next story; inside a sequence (announcement then number, question then answer, sessions then
  prompts then actions...), the background stays and only the text changes, by zoom, upward, blur or
  sideways slide. The page does the same transitions when you step one card forward.
- The page runs on a virtual clock and each frame is captured only once drawn, so the animation stays
  smooth even on a slow machine.
- Content stays inside the area Instagram does not cover (neither the top header nor the bottom reply bar).
- No sound: the user adds music in Instagram.

To change the cards or their durations, pass `id:seconds,id:seconds` as the third argument. Missing cards
are skipped.
