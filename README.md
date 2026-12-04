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

## What makes it yours

No two Wrapped come out the same: every card is computed from your own numbers, and a card without data simply does not show.

| What | Comes from | Possible outcomes |
|---|---|---|
| Token level | your total for the year | Hello, world · Prompt kiddie · Vibe coder · Context overflow · 10x engineer · It's over 9000 · 429 Too Many Requests · GPU shortage · Singularity |
| Dev status | how your agents work: subagents, MCP tools, web, actions per prompt, commands, edits, model mix | The conductor · The plugged-in · The researcher · The autopilot · The terminal native · The writer · The conversationalist · The loyalist · The model taster · The all-rounder |
| Git side of the status | your conventional commit prefixes | The documenting architect · The test keeper · The firefighter on call · The code gardener · The night owl · The builder |
| Chronotype | the hour you prompt (or commit) the most | Night owl (before 5 a.m.) · Early bird (5 to 8) · Morning person (8 to noon) · Afternoon person (noon to 5 p.m.) · Evening person (5 to 9 p.m.) · Late-night coder (after 9 p.m.), each with its own dev space and closing line |
| Your week | activity by weekday | your favorite day, and weekend warrior (40% or more on weekends), weekends stay sacred (10% or less) or in between |
| Your year | activity month by month, from 4 months of data | ended the year N times stronger · a flying start · a peak month · a summer peak · a steady pace |

The status comes from your agent and Claude usage whenever there is some; with git alone, the git persona takes over, and with both, the git persona follows as a second line.

The title and the assistant named in the sentences come from your data too: "Claude Wrapped" when Claude makes up 80% or more of your usage, "GPT Wrapped" (with Codex in the sentences) or "Gemini Wrapped" the same way, and "AI Wrapped" with sentences about "your agents" for a mix. Claude proposes them before building the page, and you can pick another one or type your own (`--title` and `--ai` of `compute_stats.py`).

| Source | Cards it adds |
|---|---|
| Claude Code logs | tokens, models, prompts, actions per prompt and favorite tools, files touched, longest session, favorite hour, day and year |
| Codex logs | tokens, models, prompts, favorite hour, day and year |
| T3 Code | sessions, agent working hours, longest non-stop session, favorite tools, favorite hour, day and year |
| git | commits, peak commit hour, streak, project countdown, first commit, git persona |
| claude.ai export | conversations and busiest month, first conversation (with a title you approve), your year without agent logs |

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

## Several machines

Tell Claude which other machines you use (Windows PC, Mac, work laptop, WSL, server) and which agent runs there. For each one it gives you a prompt to paste into Claude Code or Codex on that machine: the agent there writes and runs the extraction with what the machine already has (Python, PowerShell, Node, a shell), with nothing to install and no network, and reads Claude Code, Codex, T3 Code (optional, if present) and, if you ask, git. It writes `ai-wrapped-<machine>.zip` (counts and dates) in its current folder and shows you the numbers. Bring that file back to your main machine (copy, shared folder, USB key, or attach it in the conversation): Claude checks every file against its schema, unpacks it and adds it to the totals, warning you if a folder was read twice. A machine with Python can run a one-line command instead (`machine_kit.py --command`).

**Careful with Claude Code on a machine where it has not run for a while**: it deletes transcripts older than `cleanupPeriodDays` (30 days by default), and this cleanup may run when it starts. Paste the prompt into Codex there, or first set `"cleanupPeriodDays": 3650` by hand in that machine's `~/.claude/settings.json`, which also keeps your history until the next Wrapped.

## Where the results go

Everything lands in your work folder (`~/ai-wrapped-<year>/` by default), the deliverables in `out/`: `wrapped.html`, `posters/` and `wrapped-story.mp4`. Claude gives their paths and offers to open them; if it runs on a remote machine, it gives you the `scp` command to fetch them, and where artifacts are available it can publish the page with the posters and video after asking. To post them, move them to your phone with what you already use (cloud drive, AirDrop, a message to yourself).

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
python3 $S/build_wrapped.py stats.json out/wrapped.html
python3 $S/render_share.py out/wrapped.html out/posters/
python3 $S/render_reel.py out/wrapped.html out/wrapped-story.mp4 --max-mb 15
python3 $S/machine_kit.py --machine pc --year 2026                 # a prompt for the agent on another machine
python3 $S/import_machine.py ai-wrapped-pc.zip --work .            # then add its files to compute_stats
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
