---
name: collect
description: Collects every data source of an AI Wrapped into the work directory (retention scan, git commits, Claude Code logs and tokens, Codex, T3 Code, claude.ai exports, other machines, manual dashboards) without double counting. Use as the first step of /ai-wrapped, or when the user asks to gather or refresh their Wrapped data.
---

# Collect the sources

Talk to the user in their language. Write every file into the work directory chosen by `/ai-wrapped`
(default `~/ai-wrapped-<year>/`), never into a repository. Every source is optional. All collectors
output counts and dates only: no prompt, message, file content or command text.

Scripts are run as `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py`. Run Python that reads exports or
logs with `-I` when possible.

## Time zone

Scripts use the machine's local time for days and hours. Prefix every command, on every machine, with the
zone the user confirmed in `/ai-wrapped`: `TZ=Europe/Paris python3 ...` (not on native Windows, where Python
follows the Windows time zone). The examples below leave it out for brevity.

## 0. Retention first

Before collecting, find how far back this machine goes (other machines: section 7, the prompt asks for the
same scan there):

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/retention_scan.py --machine laptop --git-root ~/code
```

It writes `retention-laptop.json` (dates and counts only) and prints the account hints, each source with its
first and last date, and a month-by-month timeline.

**Warning, before touching another machine**: Claude Code deletes transcripts older than
`cleanupPeriodDays` (30 days by default), and this cleanup may run when Claude Code starts. On another
machine where Claude Code has not run for a while, launching it to paste the prompt of section 7 can delete
the history first: there, paste the prompt into Codex if it is installed, or set `"cleanupPeriodDays": 3650`
by hand in that machine's `~/.claude/settings.json` before launching Claude Code, or use the `--command`
line if the machine has Python.

Show the user, merged across machines:

- the timeline: months with token data, months with activity only, months with nothing;
- the account hints: first Claude Code token, current plan, account creation. The subscription creation
  date is when the current subscription started, not a plan history: the plan may have changed since.

Then list the account-side sources that go further back than the machines, and ask which ones to fetch:

- **claude.ai data export**: every conversation since the account was created (section 5). No tokens.
- **Billing history**: claude.ai, Settings, Billing. The invoice list gives the plan month by month. The user
  pastes it or a screenshot; you fill `plans.json` from it for `ai-wrapped:estimate`. Keep amounts out of
  every file and deliverable.
- **Anthropic Console usage export** for API keys (Console, Usage, export): a longer history. Its CSV format
  is not documented publicly, so there is no parser: ask for the monthly figures and write
  `usage-manual.json` (section 8).
- **GitHub**: dates of activity only (`collect_git.py --github`), never a usage weight.

Git trailers and T3 checkpoint refs only give "first seen" dates: never infer Claude's share or usage from
them. Pass the retention files to `ai-wrapped:estimate` (`--retention`).

## 1. Git commits

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/collect_git.py --root ~/code --year 2026 --list-authors
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/collect_git.py --root ~/code --author me@mail.com --author "My Name" --year 2026 --out git.json
```

- `--list-authors` prints the most frequent authors of the year with their counts, in the terminal only:
  let the user pick their identities. Never write that list into a file or a repository.
- **Claude GitHub app**: if `Claude <noreply@anthropic.com>` shows up, ask the user whether to include the
  commits the app made in their repositories. Never include them by default; if they agree, add
  `--author noreply@anthropic.com`.
- `--root` scans up to 4 levels deep (bare repositories included), `--repo` adds one repository. Both repeat.
- Repositories only on GitHub: `--github <work dir>/github` lists the user's repositories with `gh` (logged
  in) and bare-clones those not found locally and pushed during the year; empty ones are skipped, forks are
  listed but not cloned. Without `gh`, clone them as **full bare clones** (`git clone --bare URL`) and
  `--root` on that folder. A `--filter=blob:none` clone makes line counts very slow.
- T3 Code checkpoint refs (`refs/t3/`) are left out. git applies the author filter itself, so forks of big
  projects stay fast. `--no-lines` skips line counts.
- It prints the UTC offsets of the commits: the time zone hint for `/ai-wrapped`.

## 2. Claude Code logs and tokens

On this machine (other machines: section 7):

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/claude_logs_stats.py --out logs-MACHINE.json --usage-out usage-claude-MACHINE.json
```

- `--out`: sessions, prompts, tool calls, files edited, longest stretch of activity (pass with `--logs`).
- `--usage-out`: daily tokens in the shape of `ccusage daily --json`, all dates (pass with `--usage`).
- Claude Code in a terminal and in the VS Code extension both write to `~/.claude/projects`. A custom
  `CLAUDE_CONFIG_DIR` or a devcontainer volume: `--dir <that folder>/projects`, one run per folder.
- On Windows: `--dir "%USERPROFILE%\.claude\projects"`.
- Only for T3 Code users: when the machine's T3 usage cache already counts these logs (the script says so),
  still pass the `--out` file with `--logs` next to `--t3`: it then only brings real tool names (Bash, Read,
  Web fetch...) instead of T3's categories; T3 counts the prompts and sessions.

## 3. Codex

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/codex_logs_stats.py --out codex-logs.json --usage-out usage-codex.json
```

Pass `codex-logs.json` with `--logs` and `usage-codex.json` with `--usage`. It never reads `~/.codex/auth.json`.

## 4. T3 Code (beta, only if the user runs it)

Skip this section when there is no `~/.t3` folder. **Beta**: this collector reads T3 Code's internal SQLite schema and its usage cache (format v17 of T3 0.1.x).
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

When the user names other machines (a Windows PC, a Mac, a work laptop, WSL, a server), give them, for each
one, a **prompt to paste into the coding agent already on that machine** (Claude Code or Codex). A machine
that holds agent logs has an agent, not always Python: the agent writes and runs the extraction itself
with what the machine has (Python, PowerShell, Node, a shell). Nothing to install, no network, no plugin.

1. For each machine, ask a short generic label (`pc`, `mac`, `work`, `wsl`), which agent runs there, and
   whether to count commits there (then: where the repositories are, and the git identity). For WSL on a PC
   where Claude Code also runs on the Windows side, collect each side from its own agent, never one side
   through `/mnt/c`: the same folder would count twice.
2. Build each prompt here:

   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/machine_kit.py --machine pc --year 2026 --tz Europe/Paris --lang fr
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/machine_kit.py --machine mac --year 2026 --tz Europe/Paris \
     --git-root ~/code --author me@mail.com
   ```

   It prints the prompt on stdout (about 15,000 characters: the schemas and counting rules of the
   collectors) and a note on stderr. `--lang` is the language the agent talks in (pass the user's).
   `--git-root` and `--author` work as in `collect_git.py`. T3 Code is collected only where `~/.t3` exists
   (optional, beta; `--no-t3` leaves it out of the prompt).
3. Write each prompt to a file in the work directory and show one block per machine, with:
   - where to paste it: a new Claude Code or Codex session on that machine, started in a folder where the
     zip may land (the home folder is fine);
   - the prompt in a code block of its own, to copy whole (or the file path, if the user copies it over);
   - what it does: reads only, installs nothing; Claude Code, Codex and T3 Code data if present, git if asked;
     writes counts and dates into `ai-wrapped-<label>.zip` in that folder (the git file also holds
     repository names, author names and commit subjects, as here); the agent shows the numbers at the end;
   - what to send back: that zip, copied to this machine (scp, a shared or synced folder, a USB key) or
     attached in this conversation if the client takes files, with its path;
   - the cleanup warning of section 0 when Claude Code has not run there for a while.

   **Alternative when the machine has Python 3**: `--command --os windows|unix` prints instead one line to
   paste in PowerShell or a terminal, running the very collectors of this machine, with no agent to launch
   (`--claude-dir`, `--out-dir`: see `machine_kit.py --help`).
4. Import each zip received:

   ```bash
   python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/import_machine.py ~/Downloads/ai-wrapped-pc.zip --work <work dir>
   ```

   It checks every file against its schema and rejects the whole zip if one does not fit, with a message:
   give it to the user to paste into the agent on that machine, which fixes the files. Otherwise it unpacks
   the zip into `<work dir>/machine-<label>/`, lists the steps (tell the user which failed), notes that an
   agent-made zip may differ slightly from the collectors, warns about double counting, and prints the
   `--usage`, `--logs`, `--git`, `--t3` flags for `compute_stats.py` and the `--retention` flags for
   `estimate.py`, to add to this machine's own files.

For unusual layouts (devcontainers, Docker volumes, a restored backup of a `.claude` folder), see
`${CLAUDE_PLUGIN_ROOT}/references/machine_prompt.md`.

## 8. Manual dashboards

If a dashboard covers a longer period than the logs (T3 Code usage panel, the Anthropic Console...), ask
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

`compute_stats.py` **sums** every usage source (`--usage` files and the usage inside `--t3`). Each log
folder must be counted once:

- Never pass a ccusage export and a `--usage-out` file for the same logs.
- One `.claude` folder, one pair of files: a folder read from two places (WSL through `/mnt/c` and Windows
  itself, a synced or copied folder) counts twice. `import_machine.py` warns when two zips share most of
  their session files.
- The same repository cloned on several machines is fine: `--git` repeats and counts each commit once.
- T3 Code users only: `claude_logs_stats.py` and `codex_logs_stats.py` detect a T3 usage cache that
  already counts their directory and skip usage from its coverage date on. Do not use `--force` when you
  also pass that machine's `--t3`: it would count the same days twice. `--logs` next to `--t3` only replaces
  T3's tool categories. Never pass a ccusage export for logs a T3 usage cache counts (its `sources` key).

## Caveats to tell the user

- Claude Code deletes its local logs after 30 days by default, so the logs often cover the last month
  only. For next year, suggest `"cleanupPeriodDays": 3650` in `~/.claude/settings.json`.
- Employer-paid usage (API key or company gateway) and personal subscriptions are different things. Ask
  before mixing them, and say so in the reply if they are mixed.

Then hand over to `ai-wrapped:estimate`.
