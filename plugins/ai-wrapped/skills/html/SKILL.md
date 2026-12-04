---
name: html
description: Computes stats.json from the collected sources and builds the self-contained animated HTML story of an AI Wrapped, then delivers it as an Artifact or a file. Use after ai-wrapped:collect and ai-wrapped:estimate, or when the user asks to (re)build their Wrapped page.
---

# Build the HTML story

Talk to the user in their language and pass `--lang en|fr` to match (`fr` when the user writes French,
`en` otherwise). The page text, dates, numbers, posters and video all follow this value.

A self-contained HTML page: a phone-format story that plays by itself, in the spirit of year-end Wrapped
recaps (charcoal background, blurred thermal waves at top and bottom, iridescent ribbons, wide colored
titles, a counter that runs away, question then answer, floating objects before the status, a portal to
the "dev space", a countdown, holographic trading cards, light speed, final recap). No brand logo.

## Compute and build

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/compute_stats.py --name "Alex" --year 2026 --lang en \
  --git git.json \
  --usage usage-claude-laptop.json --usage usage-codex.json --usage-manual usage-manual.json \
  --logs logs-laptop.json --logs codex-logs.json \
  --chat chat-stats.json --first-chat "2026-01-13|Write a backup script" \
  --estimate estimate.json \
  --group "Orbit=orbit-app,orbit-infra" --desc "Orbit=Trip planner" \
  --exclude client-confidential-repo --out stats.json
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_wrapped.py stats.json out/wrapped.html
```

- Only `--name` is required; pass what `ai-wrapped:collect` produced, other machines included (the flags
  `import_machine.py` printed). `--git`, `--usage` and `--logs` repeat, one per machine.
- T3 Code users only: `--t3 t3-stats.json` (repeatable). With `--t3`, `--logs` only supplies the real tool
  names (Bash, Read, Web fetch...): T3 counts the prompts and sessions.
- `--group` merges repositories under one project name (a single member renames), `--desc` adds a
  one-line description, `--exclude` drops a repository.
- `--estimate`: its `total_tokens` becomes the only token total of the page. Without it, the measured total.
- `--first-chat` only with a title the user approved.
- **Privacy**: repository names appear on the page. Before building, show the list to the user and offer to
  exclude or rename client or internal repositories.
- Read the summary `compute_stats.py` prints. Flag any odd figure (zero commits, dates outside the year,
  author badly filtered) before building the page.

## Title and assistant name

`compute_stats.py` picks them from the data and writes them to stats.json as `title` and `ai`: one provider at
80% or more of the tokens (else of the prompts, else of the AI co-authors of commits when git is the only
source) gives "Claude Wrapped" / "Claude", "GPT Wrapped" / "Codex" or "Gemini Wrapped" / "Gemini"; any other mix
gives "AI Wrapped" with `ai` null, and the sentences then speak of "your agents" instead of naming one.

After the first run, read `title` and `ai` from stats.json and show the user the proposal next to the
alternatives: "Claude Wrapped", "GPT Wrapped", "AI Wrapped", or their own text (40 characters at most for the
title, 20 for the assistant name). If they pick something else, rerun the same command with both flags, for
example `--title "AI Wrapped" --ai ""` (empty `--ai`: generic sentences) or `--title "GPT Wrapped" --ai Codex`.
When you can, ask in the same message as the repository and project check.

## Deliver

Every deliverable goes under `<work dir>/out/`: `wrapped.html`, `posters/*.png` (`ai-wrapped:stories`),
`wrapped-story.mp4` (`ai-wrapped:video`). Always give their absolute paths. Then, by where you run:

- **Before anything leaves the work directory**: the page shows the display name and the project names
  (and the first conversation title if one was approved). Have the user check them first.
- **Claude Code on the user's own computer** (the usual case): offer to open the page or the folder:
  `open PATH` on macOS, `xdg-open PATH` on Linux, `start "" "PATH"` on Windows. Open nothing without a yes.
- **Claude Code on a remote machine** (SSH, devbox, container, cloud session): the user cannot see files
  there. Give the command to run **on their own computer** to fetch the folder, for example
  `scp -r USER@HOST:/home/alex/ai-wrapped-2026/out ./ai-wrapped-out`, with the real absolute path, and
  the user and host filled in when you know them (placeholders otherwise).
- **Artifact tool available**: offer to publish the page (artifacts start private; ask first, title
  the stats.json title and the year, "Claude Wrapped 2026" for example). With it, the posters and the video can go as files of the same artifact, to be
  downloaded from a phone for Instagram. A binary file must stay under 15 MB: render the video with
  `--max-mb 15` (`ai-wrapped:video`).
- **To a phone without an artifact**: the user moves the files with what they already use (a cloud drive,
  AirDrop, a message to themselves). Never upload them to a third-party service yourself.
- Never hand-edit the template for one person: everything goes through `stats.json`. To change the design,
  edit the parts under `${CLAUDE_PLUGIN_ROOT}/assets/page/` (`index.html` lists them with `{{include name}}` lines, `build_wrapped.py` assembles them); the `window.WRAPPED=null;` marker in `index.html` must stay.
- In the reply, say in one line which sources were used and over which period.

## The cards

In order, each one only if its data exists. Each card carries one idea: a number, its label, at most one
short sentence.

intro · "Let's start at the beginning" (the date scrolls up to the first conversation) · claude.ai
conversations · "It was a year rich in tokens" then a counter on an absolute 9-level scale with geeky names
(Hello, world < 10 M, Prompt kiddie, Vibe coder 100 M, Context overflow 500 M, 10x engineer 1 B, It's over
9000 3 B, 429 Too Many Requests 10 B, GPU shortage 20 B, Singularity 50 B, each with a short line shown once
the counter stops; the estimate's total if there is one) · output tokens as "times Les Misérables" · cache
share · biggest day (with the bars of the last 90 days) · your year month by month (from 4 months: rise,
flying start, peak, summer peak or steady) · question then favorite hour (one of six chronotypes, "Night
owl?" to "Late-night coder?", with the 24-hour bars) · favorite weekday with its weekend share · sessions then
favorite agents · prompts · actions per prompt and tools · agent working hours · longest session · "sparks
were flying" then dev status (one of ten agent archetypes from tools, actions per prompt and models; the git
persona from conventional commit prefixes when there is only git, as a second line when there are both) ·
commits · peak hour · streak · project countdown (#3, #2, #1, top 5, generated thermal covers) · portal
then dev space (blurred glowing illustration, sky, text and closing line from the chronotype) · booster pack, holo
cards #3, #2, #1 and top models (share of tokens) · "Oh, and one more thing!" then first commit · the year ·
"Wow, what a year!" · recap.

Playback is automatic (3 to 9 s per card). Tap right to go forward, left or the top arrow to go back, long
press to pause. "Share the story" shows the card alone for a screenshot (and copies the recap text on the
last one). On a computer, arrow keys and the space bar work too.

Big numbers and titles shrink by themselves when they overflow, and a crowded card tightens. Still check
the phone-format rendering if you add cards.
