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
  --usage usage-claude-laptop.json --usage usage-codex.json --out stats.json
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py stats.json --lang en --out estimate.json
```

The window is the last 12 rolling months up to today (`--year 2026` for a calendar year). Nothing is
ever projected beyond today. Without `--plans`, or when the measured span covers at least 90 % of the
window, the mode is **measured**: the total is the measured one, there is no confidence score, and you can
stop here.

## 2. Offer the choice

When coverage is below 90 %, say how much of the window the logs cover and offer, upfront, **no estimate**:
the page then shows the measured total only (no `--estimate`). Go on only if the user wants an estimate.

## 3. Prefill the plans from the evidence

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py stats.json --retention retention-laptop.json \
  --retention retention-devbox.json --suggest-plans plans-suggested.json
```

It prints the evidence and a suggested table: months before the account was created as `none`, months
from the earliest measured data on as the current plan tier, the others empty. Months before the first
Claude Code token are NOT zeroed: the plan quota is shared by claude.ai, the desktop and mobile apps and
Claude Code, so someone who used claude.ai heavily before Claude Code burned the same quota. An extrapolated
month therefore stands for all Claude usage under that plan, not only agents. If the user pasted their
billing history (`ai-wrapped:collect`), prefill from the invoices instead, which give the real plan per month.

Ask the plans **as ranges**, in one message, with the evidence next to them: first Claude Code token date,
current plan tier, earliest local trace, earliest commit of the year. For example: "September to December:
Max 5x (measured, your current plan). What did you have from January to August? Your first Claude Code token
is in April: before that, did you hit the limit on claude.ai?" Plans: `none`, `free`, `pro`, `max5x`, `max20x`, `team`, `api`. You expand
the ranges into months.

If the answer contradicts the evidence (a plan other than the current tier for measured months, `none` for
months with activity, a paid plan before the account existed), point it out once and keep the user's answer
if they confirm it. `none` means no Claude subscription that month (nothing on claude.ai nor Claude Code).
"At the limit" counts claude.ai and Claude Code together.

## 4. Confirm, then ask about limits

1. Show the month-by-month table and get a confirmation.
2. Only then, and only for months on a plan **different from the measured one**: did they regularly hit the
   usage limit?

Write `plans.json`:

```json
{"2025-12": {"plan": "none"}, "2026-01": {"plan": "pro", "at_limit": true},
 "2026-09": {"plan": "max5x"}}
```

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py stats.json --plans plans.json --lang en --out estimate.json
```

`estimate.py` refuses while a month of the window has no plan (a suggested month left empty counts as
missing). Ask for the missing months; use `--allow-missing` only if the user cannot tell (those months are
then not estimated, say so).

How it extrapolates: measured days are kept as is; unmeasured days on the measured plan use the measured
daily rate; other plans scale that rate by the quota ratio (Pro and Team 1, Max 5x 5, Max 20x 20) when the
limit was hit, by half of it otherwise; `none` and `free` count as 0 tokens with full reliability.
`estimate.py --selftest` checks it.

## 5. Present the result in the chat only

Give the user, in the conversation:

- the mode (measured or extrapolated) and the central total;
- when extrapolated: the low and high range, the confidence score, its label and its reasons (from
  `confidence.reasons`). A measured total has no confidence score: present none;
- the month-by-month plan table you used;
- that measured months count agent tokens only (Claude Code and Codex logs, ccusage, T3 Code if used), while extrapolated months stand for the
  whole plan quota, claude.ai included: the yearly total is "Claude usage", not "Claude Code usage".

Say clearly that **none of this appears in the deliverables**: the story, the posters and the video show a
single token total (the estimate's total when `--estimate` is passed), with no confidence index, no range,
no distinction between measured and estimated, and never the subscription price.

Then pass `--estimate estimate.json` to `compute_stats.py` when building the page (`ai-wrapped:html`).
