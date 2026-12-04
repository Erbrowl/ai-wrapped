# Collecting on another machine (work laptop, Windows, WSL, devcontainers)

Claude Code deletes transcripts older than `cleanupPeriodDays` (30 days by default), and this cleanup may
run when Claude Code starts. On a machine where it has not run for a while, launching it (to install the
plugin or to ask an agent) can erase the history you came for. Collect first, without Claude Code.

## 1. The machine kit (first choice)

On the main machine, `machine_kit.py` prints one line per machine, to paste into PowerShell (Windows) or a
terminal (Linux, macOS, WSL) there. It needs Python 3 only: nothing to clone or install, no Claude Code.
It reads Claude Code, Codex and, where present, T3 Code data (git with `--git-root`) and writes
`ai-wrapped-<label>.zip`, counts and dates only. The user brings the zip back (copy, shared folder, USB
key, or an attachment in the conversation) and `import_machine.py` unpacks it into the work directory.
The full procedure, and what to tell the user for each machine, is section 7 of the `ai-wrapped:collect`
skill.

```
python3 machine_kit.py --os windows --machine pc --year 2026 --tz Europe/Paris
python3 machine_kit.py --os unix --machine wsl --year 2026 --tz Europe/Paris --claude-dir /mnt/c/Users/NAME/.claude
python3 -I import_machine.py ai-wrapped-pc.zip --work ~/ai-wrapped-2026
```

To keep the history from now on, set `"cleanupPeriodDays": 3650` by hand in that machine's
`~/.claude/settings.json` before launching Claude Code there.

## Fallback: give this prompt to an agent on that machine

When the kit cannot run there (no Python, a policy that blocks pasted commands, an unusual layout), paste
this prompt into a Claude session on that machine, once its history is safe (`cleanupPeriodDays` set by
hand first). It looks for every local agent trace (Claude Code in a terminal or in VS Code, on Windows,
WSL or devcontainers, and T3 Code if installed) and writes files for `compute_stats.py`.

```
I am preparing a "Wrapped" of my year with my AI agents. Take an inventory of every agent trace on this machine and output aggregated statistics. Counts and dates only: no prompt, message, title, file path, project name or client name in the results. Read-only everywhere, change nothing.

1. Inventory (show it to me before computing):
   - On Windows and in each WSL distribution (wsl -l -v; inside WSL, the Windows home is under /mnt/c/Users/...): .claude folders (projects/*.jsonl = Claude Code sessions, including those of the VS Code extension), .t3 folders (userdata/statev2.sqlite database and usage-scan-cache-v*.json), the CLAUDE_CONFIG_DIR variable.
   - Docker volumes and persistent devcontainer folders that contain a .claude (docker volume ls, docker volume inspect; folders mounted on /root/.claude or /home/*/.claude).
   - For each location: number of files, date range, and, only if T3 Code is installed, whether its usage cache already covers it (its "sources" key). A log must never be counted twice: the same folder seen from Windows and from WSL is one location.
   - Which account each location goes through: personal Claude subscription, or company gateway or API key (ANTHROPIC_BASE_URL, ANTHROPIC_API_KEY, "env" settings in settings.json, apiKeyHelper). Give only the category, never the key or the URL.

2. For T3 (if present): ~/t3-stats-<machine>.json, following exactly the rules and the shape of this schema:
{
    "period": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
    "activity_since": "YYYY-MM-DD or null (date from which runs and tool calls are complete)",
    "threads_user": 0, "threads_subagent": 0, "projects": 0,
    "prompts": 0, "assistant_messages": 0,
    "runs": 0, "run_hours_total": 0.0, "longest_run": {"minutes": 0.0, "date": "YYYY-MM-DD"},
    "tool_calls": {"command_execution": 0, "file_change": 0, "web_search": 0, "dynamic_tool": 0, "subagent": 0},
    "tool_failures": 0, "files_changed_distinct": 0, "pull_requests": 0,
    "longest_thread": {"items": 0, "date": "YYYY-MM-DD"},
    "longest_work_streak_hours": {"hours": 0.0, "date": "YYYY-MM-DD", "rule": "continuous activity with pauses under 30 min"},
    "prompts_by_day": {"YYYY-MM-DD": 0},
    "prompts_by_hour": [24 integers, from 0 to 23 h],
    "prompts_by_weekday": [7 integers, Monday to Sunday],
    "usage": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "sessions": 0, "total_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0,
              "by_model": {"model-name": 0}, "by_day": {"YYYY-MM-DD": 0}}
   }
   Rules: database opened read-only without a copy; local time; only the prompts I typed count (not subagents nor notifications); v2 tables only if old threads were imported into them; activity_since = date from which runs and tool calls are complete.

3. For each Claude Code log location (all of them without T3 Code; with it, those its usage cache does not cover):
   - logs-<machine>-<place>.json with: sessions, prompts (messages I typed, excluding tool_result, isMeta and isSidechain), replies, start, end, active_days, tools (calls per tool name), tool_calls, files_edited (distinct files touched by Edit, Write, MultiEdit and NotebookEdit), models (messages per model, without "<synthetic>"), longest_session_h and longest_session_date (longest stretch of continuous activity across sessions, pauses under 30 min), prompt_hours (24 integers), busiest_prompt_day [date, count].
   - usage-<machine>-<place>.json: the output of `npx -y ccusage@latest daily --json` with CLAUDE_CONFIG_DIR pointed at that folder. If npx is not available, or a policy of this machine forbids it, say so and skip.
   - <place> is a generic label (windows, wsl, devcontainer-1...), not a project name.

4. To finish, a summary of a few lines: the files produced, what each covers (dates, personal or company account), the duplicates set aside, and what you are unsure of. Remind me that Claude Code deletes its logs after 30 days by default.
```
