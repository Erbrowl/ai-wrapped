---
name: collect
description: Collects every data source of an AI Wrapped into the work directory (git commits, Claude Code logs and tokens, Codex, T3 Code, claude.ai exports, other machines, manual dashboards) without double counting. Use as the first step of /ai-wrapped, or when the user asks to gather or refresh their Wrapped data.
---

# Collect the sources

Talk to the user in their language. Write every file into the work directory chosen by `/ai-wrapped`
(default `~/ai-wrapped-<year>/`), never into a repository. Every source is optional. All collectors
output counts and dates only: no prompt, message, file content or command text.

Scripts are run as `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py`. Run Python that reads exports or
logs with `-I` when possible.

## Time zone

Scripts use the machine's local time for days and hours. On a server set to UTC, prefix each command with
the user's zone, for example `TZ=Europe/Paris python3 ...`, or the favorite hour will be off.

## 1. Git commits

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/collect_git.py --root ~/code --author me@mail.com --author "My Name" --year 2026 --out git.json
```

- `--root` scans up to 4 levels deep (bare repositories included), `--repo` adds one repository. Both repeat.
- Repositories only on GitHub: clone them as **full bare clones** (`git clone --bare URL`) into a folder of
  the work directory, then `--root` on it. A `--filter=blob:none` clone makes line counts very slow.
- git applies the author filter itself, so forks of big projects stay fast. `--no-lines` skips line counts.

## 2. Claude Code logs and tokens

On each machine where Claude Code runs:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/claude_logs_stats.py --out logs-MACHINE.json --usage-out usage-claude-MACHINE.json
```

- `--out`: sessions, prompts, tool calls, files edited, longest session (pass with `--logs`).
- `--usage-out`: daily tokens in the shape of `ccusage daily --json`, all dates (pass with `--usage`).
- On Windows: `--dir "%USERPROFILE%\.claude\projects"`.

## 3. Codex

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/codex_logs_stats.py --out codex-logs.json --usage-out usage-codex.json
```

Pass `codex-logs.json` with `--logs` and `usage-codex.json` with `--usage`. It never reads `~/.codex/auth.json`.

## 4. T3 Code (beta)

**Beta**: this collector reads T3 Code's internal SQLite schema and its usage cache (format v17 of T3 0.1.x).
Both can change with any T3 release. Say so to the user.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/t3_stats.py --out t3-stats.json
```

Pass it with `--t3` (repeatable, one per machine). If it fails, or the numbers look wrong after a T3
update, run `t3_inspect.py` (structure only, no text values) and fall back to the prompt in
`${CLAUDE_PLUGIN_ROOT}/references/t3_prompt.md`, given to an agent running on that machine.

## 5. claude.ai and the Claude app

Chat usage has no tokens: it only feeds the conversations card and the first conversation of the year.

- Ask the user to export their data: claude.ai, Settings, Privacy, Export data. A zip arrives by e-mail.
- The export reader is **untested on a real export**. Run the inspection first; it prints keys, types and
  lengths, never values:

  ```bash
  python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/claude_export_stats.py export.zip --inspect
  python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/claude_export_stats.py export.zip --year 2026 --out chat-stats.json --first-chat-out first-chat.txt
  ```

  If the format differs, say so and adapt the script rather than guessing.
- `first-chat.txt` holds `YYYY-MM-DD|title`. Show the title to the user and ask whether it may appear on
  the page before passing it with `--first-chat`.
- Alternative when you run inside the Claude app with conversation history tools: count the
  conversations and messages per month of the year yourself and write `chat-stats.json` with the same
  shape (`conversations`, `human_messages`, `assistant_messages`, `by_month` `{"YYYY-MM": n}`,
  `busiest_day` `{"date", "messages"}`). For the first conversation, find the oldest of the year and ask
  before using its title.

## 6. ccusage (optional)

`npx -y ccusage@latest daily --json > usage-ccusage-MACHINE.json` reads the same Claude Code logs as
`claude_logs_stats.py --usage-out`. Use one or the other for a given machine, never both. It needs Node.
Recent versions also count Codex and other agents found on the machine (rows with `"agent": "all"`): with
a ccusage export, do not pass `usage-codex.json` for the same machine either.

## 7. Other machines

For a work laptop, WSL, the VS Code extension or devcontainers, see
`${CLAUDE_PLUGIN_ROOT}/references/machine_prompt.md`. Preferred: install the plugin there and run the
same scripts. Fallback: give the prompt to an agent on that machine. Copy the resulting files into the
work directory.

## 8. Manual dashboards

If a dashboard covers a longer period than the logs (T3 Code usage panel, the Anthropic console...), ask
for a screenshot or the figures and write `usage-manual.json`. Its keys replace the computed ones:

```json
{
 "source": "T3 Code, last 90 days",
 "start": "Aug 20", "end": "Dec 3",
 "total_tokens": 5120000000, "output_tokens": 31200000,
 "cache_share": 0.95, "cost_usd": 3100, "cache_savings_usd": 21000,
 "sessions": 635,
 "agents": [{"name": "Claude Code", "sessions": 520, "tokens": 4610000000}],
 "models": [{"name": "Opus 5.5", "tokens": 4150000000}]
}
```

Copy the figures as displayed. Invent none: an unknown key stays absent.

## Double counting

`compute_stats.py` **sums** every usage source (`--usage` files and the usage inside `--t3`).

- `claude_logs_stats.py` and `codex_logs_stats.py` detect a T3 usage cache that already counts their
  directory and skip usage from its coverage date on. Do not use `--force` when you also pass that
  machine's `--t3`: it would count the same days twice. `--force` is for comparing sources only.
- Never pass a ccusage export and a `--usage-out` file for the same logs.
- Never pass a ccusage export for logs a T3 usage cache counts (its `sources` key lists them).

## Caveats to tell the user

- Claude Code deletes its local logs after 30 days by default, so the logs often cover the last month
  only. For next year, suggest `"cleanupPeriodDays": 3650` in `~/.claude/settings.json`.
- Employer-paid usage (API key or company gateway) and personal subscriptions are different things. Ask
  before mixing them, and say so in the reply if they are mixed.

Then hand over to `ai-wrapped:estimate`.
