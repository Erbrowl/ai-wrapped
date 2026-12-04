# AI Wrapped

English | [Français](README.fr.md)

Your year with Claude and your AI agents, year-end Wrapped style: tokens, prompts, late-night sessions, favorite projects... as an animated story, shareable posters and a video ready for Instagram.

<p align="center"><img src="docs/demo.gif" width="300" alt="The token counter running away, then the favorite hour"></p>

<p align="center">
<img src="docs/tokens.jpg" width="180" alt="Tokens of the year poster">
<img src="docs/anneaux.jpg" width="180" alt="Record session poster">
<img src="docs/minuit.jpg" width="180" alt="Favorite hour poster">
<img src="docs/recap.jpg" width="180" alt="Recap poster">
</p>

<sub>Demo generated from a fictional profile.</sub>

## What you get

- **An animated story** (one HTML page): about forty cards that play by themselves, with a 9-level token counter (from "Hello, world" to "Singularity"), a countdown of your projects, a booster pack of trading cards for your models and your "dev status".
- **Shareable posters** at 1080x1920: tokens, record session, favorite hour, status, dev space, and absurd equivalents (your tokens in "times Les Misérables", your code printed as centimeters of paper...).
- **A video of about 55 s** at 1080x1920, under the limit of an Instagram story, with a stories-style progress bar and swipe transitions. Add the music in Instagram.

The page, posters and video exist in English and French.

## Install

In Claude Code:

```
/plugin marketplace add Erbrowl/ai-wrapped
/plugin install ai-wrapped@ai-wrapped
```

Then just ask: "Make me my AI Wrapped", or run `/ai-wrapped`.

## Skills

| Skill | Role |
|---|---|
| `/ai-wrapped` | Entry point: asks what is missing, sets a work directory, then chains the others |
| `/ai-wrapped:collect` | Gathers every source below into the work directory, without double counting |
| `/ai-wrapped:estimate` | Measured or extrapolated total; asks for your subscription history if logs do not cover the year |
| `/ai-wrapped:html` | Computes the stats and builds the story page |
| `/ai-wrapped:stories` | Exports the posters |
| `/ai-wrapped:video` | Films the video |

## Where the numbers come from

Claude collects everything locally:

| Source | What comes out |
|---|---|
| Your git repositories | commits, lines, hours, streaks, favorite projects |
| Claude Code logs (`~/.claude/projects`) | tokens, models, sessions, prompts, tools |
| Codex logs (`~/.codex/sessions`) | tokens, sessions, prompts |
| T3 Code (**beta**: reads T3's internal schema, may break with a T3 update) | threads, prompts, agent actions, run hours, tokens |
| claude.ai / Claude app, via a data export | conversations and messages (no tokens) |
| [ccusage](https://github.com/ryoppippi/ccusage) (optional) | tokens, models, API-price cost |
| Dashboards you copy by hand | totals over a longer period |

The `collect` skill starts by finding how far back your history goes: `retention_scan.py` lists, per machine, the months with token data, with activity only, or with nothing, plus account hints such as the date of your first Claude Code token and your current plan. For older months, it points you to account-side sources: the claude.ai data export, your billing history (the plan month by month), the Console usage export for API keys.

For months without logs, the `estimate` skill can extrapolate from the subscription you had back then, prefilled from that evidence and confirmed by you month by month. The method, the range and a confidence score are explained in the chat; the story only shows one total.

**Before launching Claude Code on another machine**: Claude Code deletes transcripts older than `cleanupPeriodDays` (30 days by default), and this cleanup may run when it starts. On a machine where it has not run for a while, first run `retention_scan.py` and `claude_logs_stats.py` with plain Python (see `plugins/ai-wrapped/references/machine_prompt.md`), or set `"cleanupPeriodDays": 3650` by hand in that machine's `~/.claude/settings.json`. Install the plugin there afterwards. The same setting keeps your history until the next Wrapped.

## Privacy

Nothing leaves your machine: the scripts read your files locally and the generated page is a self-contained HTML file. They count messages, tools and hours; the content of your conversations, prompts and commits is not analyzed. You choose which repositories to include, exclude or rename before sharing anything.

## Prerequisites

- Python 3.10 or later (standard library only)
- For the posters and the video: [Playwright](https://playwright.dev/python/) (`pip install playwright && playwright install chromium`) and, for the video, [ffmpeg](https://ffmpeg.org/)

## Running the scripts by hand

Everything is in `plugins/ai-wrapped/scripts`. Claude chains them for you, but you can run them yourself:

```
S=plugins/ai-wrapped/scripts
python3 $S/retention_scan.py --machine laptop --git-root ~/code
python3 $S/collect_git.py --root ~/code --author "you@email" --year 2026 --out git.json
python3 $S/claude_logs_stats.py --out logs.json --usage-out usage-claude.json
python3 $S/compute_stats.py --name "Alex" --year 2026 --lang en --git git.json --usage usage-claude.json --logs logs.json --out stats.json
python3 $S/estimate.py stats.json --retention retention-laptop.json --suggest-plans plans-suggested.json
python3 $S/estimate.py stats.json --plans plans.json --out estimate.json
python3 $S/compute_stats.py --name "Alex" --year 2026 --lang en --git git.json --usage usage-claude.json --logs logs.json --estimate estimate.json --out stats.json
python3 $S/build_wrapped.py stats.json wrapped.html
python3 $S/render_share.py wrapped.html images/
python3 $S/render_reel.py wrapped.html wrapped-story.mp4
```

To try it without your data, from the repository root:

```
python3 plugins/ai-wrapped/scripts/build_wrapped.py examples/demo-stats.json demo.html
python3 plugins/ai-wrapped/scripts/build_wrapped.py examples/demo-stats.fr.json demo-fr.html
```

## Disclaimer

Personal, unofficial project, not affiliated with Anthropic or Spotify. "Claude" is a trademark of Anthropic. Token and cost estimates are orders of magnitude.

## License

MIT
