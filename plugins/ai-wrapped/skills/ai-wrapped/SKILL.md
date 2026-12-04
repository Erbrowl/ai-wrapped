---
name: ai-wrapped
description: Builds a year-end "Wrapped" of someone's usage of Claude and AI agents (animated story page, shareable story posters, Instagram video) from git, Claude Code, Codex, T3 Code and claude.ai data. Use when someone asks for their AI Wrapped, Claude Wrapped, their year with Claude, or their agent usage stats presented as a Wrapped.
---

# AI Wrapped

Entry point. It gathers what is missing, then chains the other skills of this plugin:
`ai-wrapped:collect`, `ai-wrapped:estimate`, then the outputs the user picked among
`ai-wrapped:html`, `ai-wrapped:stories` and `ai-wrapped:video`. Load each of them by name when you reach it.

## Language

Talk to the user in their language. Every script that writes visible text takes `--lang en|fr`:
pass `fr` when the user writes French, `en` otherwise (the default). Keep the same value for the whole run.

## Principles

- **Stats, not subjects.** Never tell or summarize the content of conversations, prompts or commits.
  Show numbers only: tokens, sessions, commits, lines, hours, streaks, projects, models.
- **No brand logos** (Anthropic, Spotify, tool vendors). The page is a personal recap, not an imitation
  of an official product.
- **Never infer Claude's share from commits.** `Co-authored-by: Claude` trailers depend on projects,
  settings and employer rules, and they changed during the year. Claude's involvement is measured with
  usage (tokens, sessions, logs), never with those trailers.
- **Repository names appear on the page.** Before generating anything, show the list of repositories
  and projects to the user and offer to exclude or rename client or internal ones
  (`--exclude`, `--group` with a single member renames, `--desc` adds a one-line description).
- Every source is optional: a card without data is not shown.
- Never invent a number. An unknown figure stays absent.

## Ask once

Ask only for what is missing, in a single message:

1. The **display name** shown on the page.
2. **Where the git repositories are** (local folders, or GitHub repositories) and **which git identity**
   the user commits with (e-mail, name). If they are unsure, `collect_git.py --list-authors` shows the most
   frequent authors in their terminal (see `ai-wrapped:collect`).
3. **Where their agents run** (laptop, devbox, server, work machine), for the usage part.
4. **Their time zone**, as an IANA name (`Europe/Paris`, `America/New_York`). Suggest one from the dominant
   UTC offset of their commits (`collect_git.py` prints it) or from the machine, but let them confirm:
   servers often run in UTC, and the favorite hour, days and streaks depend on it.
5. **Which outputs** they want: the HTML story, the story posters, the video (any combination).

## Time zone

Run every collector with the confirmed zone in front of it, on every machine (Linux, macOS, WSL):
`TZ=Europe/Paris python3 ...`. On native Windows, do not set `TZ` (Python there does not read IANA names):
it follows the Windows time zone, so check that it is the user's.

## Work directory

Create a work directory outside any git repository, by default `~/ai-wrapped-<year>/`, and write every
intermediate file there (git.json, usage files, stats.json, estimate.json, outputs). Nothing personal
goes into a repository.

## Flow

1. `ai-wrapped:collect`: retention scan first (how far back each machine goes), then every available
   source into the work directory.
2. `ai-wrapped:estimate`: decide measured vs extrapolated, ask for the subscription history if needed,
   write `estimate.json`. Its details stay in the chat.
3. Show the repository and project list, apply exclusions and renames.
4. The chosen outputs: `ai-wrapped:html` always builds the page (posters and video are rendered from it),
   then `ai-wrapped:stories` and `ai-wrapped:video` if requested.
5. In the reply, say in one line which sources were used and over which period.
