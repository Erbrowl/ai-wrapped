# Collecting on another machine (work laptop, Windows, WSL, devcontainers)

## 1. First, scan with plain Python, before launching Claude Code there

Claude Code deletes transcripts older than `cleanupPeriodDays` (30 days by default), and this cleanup may
run when Claude Code starts. On a machine where it has not run for a while, launching it (to install the
plugin or to ask an agent) can erase the history you came for. So first, in a terminal, without Claude Code:

```
git clone --depth 1 https://github.com/Erbrowl/ai-wrapped
cd ai-wrapped/plugins/ai-wrapped/scripts
TZ=Europe/Paris python3 retention_scan.py --machine work --git-root ~/code
TZ=Europe/Paris python3 claude_logs_stats.py --out logs-work.json --usage-out usage-claude-work.json
```

Use the user's time zone; on native Windows, run `py` instead of `python3` and leave `TZ` out (Python
follows the Windows time zone). From WSL, add the Windows side with `--extra-dir /mnt/c/Users/NAME/.claude`
(and `--dir` for `claude_logs_stats.py`). Copy the JSON files into the work directory: they hold counts and
dates only.

To keep the history from now on, set `"cleanupPeriodDays": 3650` by hand in that machine's
`~/.claude/settings.json` before launching Claude Code.

## 2. Then: install the plugin there

In Claude Code on that machine:

```
/plugin marketplace add Erbrowl/ai-wrapped
/plugin install ai-wrapped@ai-wrapped
```

Then run the other collectors described in the `ai-wrapped:collect` skill on that machine
(`codex_logs_stats.py`, `t3_stats.py`), with a machine label in the output names, and copy the JSON files
into the work directory.

## Fallback: give this prompt to an agent on that machine

When the plugin cannot be installed there (company policy, no Claude Code, only the VS Code extension),
paste this prompt into a Claude session on that machine, after step 1. It looks for every local agent trace (T3, Claude
Code in a terminal or in VS Code, on Windows, WSL or devcontainers) and writes files for `compute_stats.py`.

```
I am preparing a "Wrapped" of my year with my AI agents. Take an inventory of every agent trace on this machine and output aggregated statistics. Counts and dates only: no prompt, message, title, file path, project name or client name in the results. Read-only everywhere, change nothing.

1. Inventory (show it to me before computing):
   - On Windows and in each WSL distribution (wsl -l -v; inside WSL, the Windows home is under /mnt/c/Users/...): .claude folders (projects/*.jsonl = Claude Code sessions, including those of the VS Code extension), .t3 folders (userdata/statev2.sqlite database and usage-scan-cache-v*.json), the CLAUDE_CONFIG_DIR variable.
   - Docker volumes and persistent devcontainer folders that contain a .claude (docker volume ls, docker volume inspect; folders mounted on /root/.claude or /home/*/.claude).
   - For each location: number of files, date range, and whether the T3 usage cache already covers it (its "sources" key). A log must never be counted twice.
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

3. For each Claude Code log location NOT covered by T3:
   - logs-<machine>-<place>.json with: sessions, prompts (messages I typed, excluding tool_result, isMeta and isSidechain), replies, start, end, active_days, tools (calls per tool name), tool_calls, files_edited (distinct files touched by Edit, Write, MultiEdit and NotebookEdit), models (messages per model, without "<synthetic>"), longest_session_h and longest_session_date (longest stretch of continuous activity across sessions, pauses under 30 min), prompt_hours (24 integers), busiest_prompt_day [date, count].
   - usage-<machine>-<place>.json: the output of `npx -y ccusage@latest daily --json` with CLAUDE_CONFIG_DIR pointed at that folder. If npx is not available, or a policy of this machine forbids it, say so and skip.
   - <place> is a generic label (windows, wsl, devcontainer-1...), not a project name.

4. To finish, a summary of a few lines: the files produced, what each covers (dates, personal or company account), the duplicates set aside, and what you are unsure of. Remind me that Claude Code deletes its logs after 30 days by default.
```
