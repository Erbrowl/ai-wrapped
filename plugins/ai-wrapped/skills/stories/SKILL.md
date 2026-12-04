---
name: stories
description: Exports the shareable story posters of an AI Wrapped as 1080x1920 PNG images from the built wrapped.html. Use when the user wants images to post as stories, or after ai-wrapped:html when posters were requested.
---

# Story posters

Talk to the user in their language. The posters take their language from the page, so build it with the
right `--lang` first (`ai-wrapped:html`).

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_share.py out/wrapped.html out/posters/
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_share.py out/wrapped.html out/posters/ tokens,recap,minuit
```

Run it from the work directory: the posters go to `<work dir>/out/posters/`.

It exports up to 15 PNG posters at 1080x1920. Needs Playwright (`pip install playwright && playwright
install chromium`, or `uvx --with playwright python ...`); the page loads its fonts from Google Fonts.

They follow the images year-end Wrapped recaps generate when you tap "Share" (not screenshots of the
story): one text color per image, a title that speaks to the person like the rest of the Wrapped, and a
short knowing line when it fits (by token level, favorite hour, #1 tool...), a grainy background with an
organic thermal blot, a big number with a halo, a round badge with the person's initial and
the title in capitals ("CLAUDE WRAPPED 2026", "AI WRAPPED 2026"...) in the footer.

Posters (ids):

- `recap`: chrome objects, top projects and top models, tokens, status.
- `favoris`: favorite project, model, agent and tool.
- `tokens`: tokens of the year.
- Four silly equivalents: `anneaux` (record session as "times the extended Lord of the Rings", trilogy
  counted as 12 h 06), `livres` (output tokens as "times Les Misérables", 750,000 tokens a copy),
  `semaines` (agent run hours in 40-hour weeks), `papier` (added lines printed at 50 per 0.1 mm sheet).
- `debut` (first conversation), `outils` (favorite tools), `minuit` (favorite hour), `seance` (longest
  non-stop session), `statut` (dev status, with or without git), `espace` (dev space), `modele` (#1 model),
  `top-modeles`.

Any other story card id (`intro`, `pic`, `commits`, `jour`, `annee`...) also works: it is shown alone, without interface.
Missing ones are skipped. The page itself shows a poster alone when `#share-<id>` is added to its address
(for example `#share-recap`), and "Share the story" in the story opens the matching poster.

No poster shows a confidence index, a range, a measured period or a subscription price. Deliver them with
the page, as the Deliver section of `ai-wrapped:html` says: absolute paths, open or fetch command, artifact
files only after asking, and the user moves them to a phone with their own tools.
