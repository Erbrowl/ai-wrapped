---
name: estimate
description: Decides whether the token total of an AI Wrapped is measured or extrapolated, asks the user for their subscription history month by month when logs do not cover the window, runs estimate.py and explains the result in the chat. Use after ai-wrapped:collect, or when the user asks how their yearly token total was estimated.
---

# Estimate the token total

Talk to the user in their language and pass `--lang en|fr` to match (`fr` when the user writes French,
`en` otherwise). Work in the work directory set by `/ai-wrapped`.

## 1. Measure first

`estimate.py` reads `usage.by_day` from a `stats.json`, so build one from the collected usage first
(see `ai-wrapped:html` for all flags; `--estimate` is not passed yet):

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/compute_stats.py --name "Alex" --lang en \
  --usage usage-claude-laptop.json --t3 t3-stats.json --out stats.json
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py stats.json --lang en --out estimate.json
```

The window is the last 12 rolling months up to today (`--year 2026` for a calendar year). Nothing is
ever projected beyond today. Without `--plans`, or when the measured span covers at least 90 % of the
window, the mode is **measured**: the total is the measured one and you can stop here.

## 2. Ask for the subscription history

When coverage is below 90 %, ask once, in a single message:

- Which Claude subscription they had over the window. Plans: `none`, `free`, `pro`, `max5x`, `max20x`,
  `team`, `api`. Let them answer in ranges ("Pro from January to August, then Max 5x"); you expand the
  ranges into months.
- For months on a plan different from the measured ones: did they regularly hit the usage limit?

Show the month-by-month table back and get a confirmation before writing anything. Then write
`plans.json`:

```json
{"2025-12": {"plan": "pro", "at_limit": true}, "2026-01": {"plan": "pro", "at_limit": true},
 "2026-09": {"plan": "max5x"}}
```

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py stats.json --plans plans.json --lang en --out estimate.json
```

`estimate.py` refuses when a month of the window has no plan. Ask for the missing months; use
`--allow-missing` only if the user cannot tell (those months are then not estimated, say so).

How it extrapolates: measured days are kept as is; unmeasured days on the measured plan use the measured
daily rate; other plans scale that rate by the quota ratio (Pro and Team 1, Max 5x 5, Max 20x 20) when the
limit was hit, by half of it otherwise; `none` and `free` count as 0. `estimate.py --selftest` checks it.

## 3. Present the result in the chat only

Give the user, in the conversation:

- the mode (measured or extrapolated) and the central total;
- the low and high range;
- the confidence score, its label, and its reasons (from `confidence.reasons`);
- the month-by-month plan table you used;
- that claude.ai chat usage is not counted in tokens (the export has none).

Say clearly that **none of this appears in the deliverables**: the story, the posters and the video show a
single token total (the estimate's total when `--estimate` is passed), with no confidence index, no range,
no distinction between measured and estimated, and never the subscription price.

Then pass `--estimate estimate.json` to `compute_stats.py` when building the page (`ai-wrapped:html`).
