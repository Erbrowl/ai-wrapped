#!/usr/bin/env python3
"""Build what collects the AI Wrapped data on another machine, with nothing to install there.

Usage: python3 machine_kit.py --machine pc [--year 2026] [--tz Europe/Paris] [--lang en|fr]
           [--git-root PATH ...] [--author ID ...] [--no-t3]
       python3 machine_kit.py --command --os windows|unix --machine pc [same options]
           [--claude-dir PATH ...] [--force] [--out-dir DIR]

Run it on the main machine. By default it prints on stdout a prompt to paste into the coding agent already
on the other machine (Claude Code or Codex): the agent writes and runs the extraction itself with whatever
runtime is there (Python, PowerShell, Node, a shell), installs nothing and reaches no network. The prompt
holds the schemas and counting rules of the collectors below, so that the numbers match; --lang sets the
language the agent talks in.

--command, when the machine has Python 3: the same collectors as the main machine, packed into one line to
paste in PowerShell (--os windows) or any POSIX shell (--os unix: Linux, macOS, WSL), with no agent to
launch (Claude Code's startup cleanup can delete old transcripts). Notes for the user go to stderr.

The runner of --command reads only. Each step runs if its source exists: retention scan (always), Claude Code logs for
~/.claude, CLAUDE_CONFIG_DIR and each --claude-dir (a WSL view of the Windows home, a devcontainer...),
Codex, T3 Code (beta, skipped with --no-t3), git (only with --git-root; --author as in collect_git.py).
One failing step does not stop the others. It writes ai-wrapped-MACHINE.zip in the current folder (the home
folder if that one is not writable): the collectors' JSON files plus manifest.json (machine, OS family,
Python, year, time zone, steps, files, generator version, short hashes of the session file names so that
import_machine.py can spot two zips reading the same folder). Counts and dates only, except git-MACHINE.json
which holds repository names and commit subjects, as collect_git.py does on the main machine.

--tz: applied on Linux, macOS and WSL. Windows Python cannot switch zones: the Windows setting is used.
The prompt asks the agent to apply it, else to use the system zone and say so in the manifest.
--force: keep Claude Code and Codex usage that a T3 Code usage cache already counts (comparison only).
--out-dir: also write the runner as a plain file, ai-wrapped-collect.py, to copy over (scp, USB key...).
"""
import argparse, base64, json, os, re, shlex, sys, zlib

SCRIPTS = ("retention_scan.py", "claude_logs_stats.py", "codex_logs_stats.py", "t3_stats.py", "collect_git.py")
WIN_MAX = 32767 - 512  # CreateProcess limit, minus room for py.exe relaunching python.exe by its full path

# The rules below restate the collectors in SCRIPTS: change them together.
PROMPT_HEAD = """Collect my AI agent usage statistics on this machine for an "AI Wrapped" of __YEAR__, machine label "__M__". __LANG__

Rules, all mandatory:
- Read only, and only these (~ is the home folder, %USERPROFILE% on Windows): ~/.claude/projects, ~/.claude/history.jsonl, cleanupPeriodDays in ~/.claude/settings.json, the fields of ~/.claude.json named in step R, the modification dates of the files named in step R, ~/.codex/sessions and ~/.codex/archived_sessions__T3READ____GITREAD__. If CLAUDE_CONFIG_DIR is set to another folder, read it like ~/.claude (second folder); if CODEX_HOME is set, it replaces ~/.codex. Never read .credentials.json, auth.json, keys, tokens, nor environment variables other than CLAUDE_CONFIG_DIR, CODEX_HOME, APPDATA and LOCALAPPDATA.
- Never show log contents in this conversation (no cat, no file viewer): write one script and let it read the files. To learn a format, print key names and types only.
- Use a runtime this machine already has (Python 3, PowerShell, Node, a POSIX shell). Install nothing, use no network.
- Output counts and dates only: never prompt or message text, file contents, file paths, folder or project names, command text, identifiers.__GITNOTE__
- Time zone __TZ__: convert every timestamp (ISO 8601, or epoch in ms) to it before taking a date (YYYY-MM-DD), a month (YYYY-MM) or an hour. If the runtime cannot, use the system zone and set tz_applied false.
- A missing source: its file is not written. A failing step does not stop the others.
- Follow each schema exactly: the same keys, no other key, integers for counts, null where stated; 0 and "YYYY-MM-DD" are placeholders. Key order does not matter.
- At the end write ai-wrapped-__M__.zip in the current folder: the JSON files below plus manifest.json, flat (entry names without folder). With Python: zipfile; PowerShell: Compress-Archive; else zip.

1. logs-__M__.json and usage-claude-__M__.json (Claude Code). For the second folder: logs-__M__-2.json and usage-claude-__M__-2.json. Skip a folder without a projects subfolder.
Read every *.jsonl under projects, recursively (subfolders such as subagents included). Each line is a JSON entry; skip lines that do not parse or have no "timestamp". m = entry.message (or {}).
- Usage, every year: entries with type "assistant", m.usage an object and m.model not "<synthetic>"__T3CUT__. Count each key (m.id, else entry.uuid; entry.requestId) once: the first line met, files read top to bottom. Add per local day and per model (m.model, else "?"): inputTokens += usage.input_tokens, outputTokens += usage.output_tokens, cacheCreationTokens += usage.cache_creation_input_tokens, cacheReadTokens += usage.cache_read_input_tokens (missing or null = 0).
- Everything else: only entries whose local date is in __YEAR__.
  sessions: distinct entry.sessionId (else the file name). active_days, start, end: distinct local dates of these entries, first and last (null if none).
  prompts: entries with type "user", isMeta not true, isSidechain not true, and m.content a string or a list holding an object with type "text". prompt_hours[local hour] += 1; busiest_prompt_day = [date, prompts] of the day with most prompts ([null, 0] if none).
  replies: entries with type "assistant". models: count per m.model, skipping a missing one or one starting with "<"; keep the 8 largest. tools: count each m.content item with type "tool_use" by its name (else "?"); keep the 25 largest; tool_calls = the sum over all names. files_edited: distinct input.file_path of tool_use items named Edit, Write, MultiEdit or NotebookEdit.
  longest_session_h: sort all timestamps of these entries, all sessions together; a stretch restarts when the gap to the previous one is 1800 s or more; the longest stretch (last minus first), in hours rounded to 1 decimal, and longest_session_date its local start date (0 and null if none).
logs: {"sessions": 0, "prompts": 0, "replies": 0, "start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "active_days": 0, "tools": {"Bash": 0}, "tool_calls": 0, "files_edited": 0, "models": {"model-name": 0}, "longest_session_h": 0.0, "longest_session_date": "YYYY-MM-DD", "prompt_hours": [24 integers, hour 0 to 23], "busiest_prompt_day": ["YYYY-MM-DD", 0], "t3_covered": false}
usage-claude (only if some usage): {"daily": [one row per day, sorted by date]}, a row: {"date": "YYYY-MM-DD", "inputTokens": 0, "outputTokens": 0, "cacheCreationTokens": 0, "cacheReadTokens": 0, "totalTokens": sum of the four, "totalCost": 0, "modelsUsed": ["model-name"], "modelBreakdowns": [{"modelName": "model-name", the four counts of that model, "totalTokens": 0, "cost": 0}], "metadata": {"agents": ["claude"]}}

2. codex-logs-__M__.json and usage-codex-__M__.json (Codex): every *.jsonl under ~/.codex/sessions, recursively. Per file, model = "?" and last_total = null; per line, skip it unless it parses with an object "payload" and a "timestamp"; p = payload:
- type "turn_context": model = p.model if set.
- else p.type "token_count" with p.info an object: total = p.info.total_token_usage, u = p.info.last_token_usage; skip if u is empty or missing, or total equals last_total (same value); else last_total = total__T3CUT__, and per local day and model: cached = u.cached_input_tokens; inputTokens += u.input_tokens - cached, cacheReadTokens += cached, outputTokens += u.output_tokens, cacheCreationTokens += 0.
- else, local date in __YEAR__, type "response_item", p.type "message", p.role "user": text = the joined "text" fields of p.content; a prompt if text is not empty and does not start with "<" after leading spaces: count it in prompt_hours and per day, and the file as a session.
codex-logs: {"sessions": files with a prompt, "prompts": 0, "start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "active_days": days with a prompt, "prompt_hours": [24 integers], "busiest_prompt_day": ["YYYY-MM-DD", 0]}
usage-codex (only if some usage): the shape of usage-claude, with "agents": ["codex"].
__T3__
__GIT__
R. retention-__M__.json (how far back the history goes). A source counts dated events: it keeps its count n, its first and last local date and n per month; events before year 2000 are ignored; sources with no event are left out. Sources (name, kind, unit):
- per Claude folder (suffix " (dir 2)" in the names for the second): "claude-code-logs", tokens, "assistant entries with usage": every entry with type "assistant" and m.usage an object, all years. "claude-code-sessions", activity, "sessions": each sessionId (else the file), at its first entry met. "claude-code-prompt-history", activity, "prompts": the "timestamp" of each line of history.jsonl. "claude-code-X" for X in todos, file-history, shell-snapshots, plans, session-env, debug, paste-cache: activity, "files (modification dates)", the modification date of each file under that subfolder.
- "codex-sessions", tokens, "session files": each *.jsonl under ~/.codex/sessions and archived_sessions, dated by the YYYY-MM-DDTHH-MM-SS in its name (local time as written), else its modification date.
- "claude-desktop-logs", activity, "files (modification dates)": files under ~/Library/Logs/Claude, %APPDATA%/Claude/logs, ~/.config/Claude/logs. "claude-desktop-app-data", metadata, same unit: ~/Library/Application Support/Claude, %LOCALAPPDATA%/AnthropicClaude. "vscode-claude-extension-logs", activity, same unit: files under logs/*/**/Anthropic.claude-code* of ~/.config/Code, ~/Library/Application Support/Code, %APPDATA%/Code, ~/.vscode-server/data.__T3RET__
account, from ~/.claude.json (else the second folder's .claude.json; {} if none), o = its oauthAccount; dates are local dates, enum values kept only if they match [a-z0-9_]{1,64}; leave out empty fields: "claude_code_first_token" (claudeCodeFirstTokenDate), "first_start_on_this_machine" (firstStartTime), "account_created" (o.accountCreatedAt), "subscription_created" (o.subscriptionCreatedAt), "billing_type" (o.billingType), "organization_type" (o.organizationType), "rate_limit_tier" (o.organizationRateLimitTier, else o.userRateLimitTier), "seat_tier" (o.seatTier), "current_plan": the first of max_20x -> "max20x", max_5x -> "max5x", enterprise, team, pro found in those four values joined, else "unknown"; with subscription_created add "subscription_note": "start of the current subscription, not a plan history". No other field of that file.
{"machine": "__M__", "scanned": "today YYYY-MM-DD", "account": {}, "claude_code_cleanup_period_days": cleanupPeriodDays or 30, "cleanup_is_default": true if not set, "sources": [{"name": "claude-code-logs", "kind": "tokens|activity|metadata", "first": "YYYY-MM-DD", "last": "YYYY-MM-DD", "count": 0, "unit": "..."}], "t3_usage_covered_since": {__T3COV__}, "activity_by_month": {"YYYY-MM": {"source name": n}} (sources of kind tokens or activity), "token_months": ["YYYY-MM" with tokens sources, sorted], "first_seen": {__FIRSTSEEN__}, "earliest_local_trace": first date of the tokens and activity sources or null, "earliest_evidence": the earlier of earliest_local_trace and account.claude_code_first_token, or null}

M. manifest.json: {"generator": "agent from the ai-wrapped prompt __VERSION__", "machine": "__M__", "os": "windows|macos|linux|wsl", "agent": "claude-code|codex|other", "runtime": "e.g. python 3.12 or powershell 5.1", "year": __YEAR__, "tz": "__TZ__", "tz_applied": true, "utc_offset": "UTC+01:00 (now, in the zone used)", "steps": [{"step": "retention|claude-logs|claude-logs-2|codex__T3STEP____GITSTEP__", "status": "ok|failed|skipped", "error": "short error type, only when failed"}], "files": [the other JSON file names, sorted], "claude_dirs": {"logs-__M__.json": [first 10 hex characters of the SHA-256 of each *.jsonl file name under that projects folder (name only, UTF-8), distinct, sorted]}}

Finally show me the files written and their top-level numbers (sessions, prompts, active days, first and last date, total tokens per usage file, commits), and any step that failed. Then tell me to bring ai-wrapped-__M__.zip (give its full path) back to the main machine: copy it there (shared folder, USB key, scp) or attach it in the conversation there. If the main machine rejects it, I will paste its message here for you to fix the files.
"""

PROMPT_T3 = """
3. t3-stats-__M__.json (T3 Code, beta), only if ~/.t3/userdata/statev2.sqlite exists and you can open it read-only (URI mode=ro, never copied) with a tool already here; else skip this step. Dates and hours local; "T x" stands for the table orchestration_v2_projection_x:
- threads = select created_at, project_id, json_extract(payload_json,'$.lineage.relationshipToParent') from T threads. prompts = select created_at from T messages where role='user' and json_extract(payload_json,'$.createdBy')='user'. runs = select requested_at, coalesce(json_extract(payload_json,'$.startedAt'), requested_at), completed_at from T runs; done runs = those with completed_at, duration = completed_at - the second column.
- tool_calls: count per type of T turn_items with type in (command_execution, file_change, web_search, dynamic_tool, subagent) (only types present); tool_failures: those with status 'failed'. files_changed_distinct: count(distinct json_extract(payload_json,'$.fileName')) of T turn_items with type 'file_change'. pull_requests: count(distinct host||'/'||repository||'#'||number) from projection_thread_pull_requests. assistant_messages: T messages with role 'assistant'. longest_thread: the largest T thread_item_counts.item_count, dated by its thread's created_at.
- longest_work_streak_hours: done runs sorted by start; a run joins the current streak if it starts less than 1800 s after the streak's latest end. activity_since: date of the first run if a prompt is older than it, else null.
- usage: the last ~/.t3/userdata/usage-scan-cache-v*.json by name; models = its "models"; rows = "r" and "t" arrays of each value of "files" (f); a row r of 11 items or more is [ts_ms, model index, session, uncached_in, cache_read, cache_write, output, ...]; skip it if f.p is "claude" and models[r[1]] is "<synthetic>"; tokens = r[3]+r[4]+r[5]+r[6]. Leave "usage" out if no row.
{"period": {"start": "first thread date", "end": "today"}, "activity_since": null, "threads_user": threads whose relationship is not "subagent", "threads_subagent": 0, "projects": distinct project_id, "prompts": 0, "assistant_messages": 0, "runs": 0, "run_hours_total": 0.0, "longest_run": {"minutes": 0.0, "date": "start date"} or null, "tool_calls": {"command_execution": 0}, "tool_failures": 0, "files_changed_distinct": 0, "pull_requests": 0, "longest_thread": {"items": 0, "date": "YYYY-MM-DD"} or null, "longest_work_streak_hours": {"hours": 0.0, "date": "start date", "rule": "continuous activity with pauses under 30 min"} or null, "prompts_by_day": {"YYYY-MM-DD": 0}, "prompts_by_hour": [24 integers], "prompts_by_weekday": [7 integers, Monday first], "usage": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD", "sessions": distinct r[2], "total_tokens": 0, "output_tokens": sum of r[6], "cache_read_tokens": sum of r[4], "by_model": {"model-name": tokens}, "by_day": {"YYYY-MM-DD": tokens}}}
Hours and minutes rounded to 1 decimal. If this file is written, the T3 usage cache may already count the Claude Code and Codex logs: for the projects or sessions folder P, if an entry s of the cache's "sources" has s.dir equal to P (after resolving links), its key k gives c = coveredSince[k] (epoch ms, 0 if missing): skip usage at or after c in steps 1 and 2. logs.t3_covered is true when such an entry exists, even if this file is not written.
"""

PROMPT_GIT = """
4. git-__M__.json (commits of __YEAR__). Repositories under __ROOTS__, up to 4 levels deep: a folder holding .git (folder or file) is a repository, not descended further; a folder named *.git holding HEAD, objects and refs is a bare one; skip hidden folders and node_modules, .venv, venv, __pycache__, target, dist, build, .cache. Authors (case-insensitive substrings of "name <email>"): __AUTHORS__. In each repository run:
git log --exclude=refs/t3/* --all --regexp-ignore-case --fixed-strings --since=__YEAR__-01-01T00:00:00 --until=__NEXT__-01-01T00:00:00 --author=<each author> --numstat "--format=%x1e%H%x1f%aI%x1f%an%x1f%ae%x1f%s%x1f%b%x1f"
Split records on \\x1e and fields on \\x1f (skip records with fewer than 7 fields); keep a commit if an author matches "an <ae>", once per hash. add and del sum the numstat lines whose first two columns are numbers; coauthors are the names in body lines "Co-authored-by: NAME <" (case-insensitive), trimmed. repo = the folder name without ".git".
[{"repo": "name", "hash": "full hash", "date": "%aI as is", "author": "%an", "subject": "%s", "coauthors": ["name"], "add": 0, "del": 0}]
"""


def prompt(machine, year, tz, lang, roots, authors, t3, version):
    git = bool(roots)
    fs = {"claude_coauthor_trailer": "git log --exclude=refs/t3/* --all -i --grep=co-authored-by: claude --format=%aI",
          "claude_github_app_commit": "git log --exclude=refs/t3/* --all --author=noreply@anthropic.com --format=%aI",
          "t3_checkpoint_ref": "git for-each-ref refs/t3/ --format=%(creatordate:iso-strict)"}
    sub = {
        "__T3__": PROMPT_T3 if t3 else "", "__GIT__": PROMPT_GIT if git else "",
        "__T3READ__": ", ~/.t3/userdata" if t3 else "", "__GITREAD__": ", the git repositories under " + ", ".join(roots) if git else "",
        "__GITNOTE__": " Only exception: git-__M__.json holds repository names, author and co-author names and commit subjects, "
                       "as on the main machine." if git else "",
        "__T3CUT__": " (and, with T3, before its coverage date: see step 3)" if t3 else "",
        "__T3RET__": "\n- T3, if readable as in step 3: \"t3-prompts\", activity, \"prompts\" (the prompts of step 3); \"t3-runs\", activity, "
                     "\"agent runs\" (runs.requested_at); \"t3-v1-prompts\", activity, \"prompts\" (select created_at from "
                     "projection_thread_messages where role='user', if that table exists); \"t3-usage-<f.p>\", tokens, \"usage rows\" "
                     "(each cache row of step 3, by r[0], none skipped)." if t3 else "",
        "__T3COV__": "provider (cache key up to its first NUL character): local date of coveredSince" if t3 else "",
        "__FIRSTSEEN__": ("the earliest local date over all repositories of step 4 of: " + "; ".join(f'"{k}" ({v})' for k, v in fs.items())
                          + '; then "note": "first seen only, never a usage weight"; {} if none') if git else "",
        "__T3STEP__": "|t3 (beta)" if t3 else "", "__GITSTEP__": "|git" if git else "",
        "__ROOTS__": ", ".join(roots), "__AUTHORS__": ", ".join(authors) if authors else
        "git config --global user.email and user.name, lowercased",
        "__LANG__": "Talk to me in French; the files stay in English." if lang == "fr" else "Talk to me in English.",
        "__TZ__": tz or "of this machine", "__VERSION__": version, "__YEAR__": str(year), "__NEXT__": str(year + 1), "__M__": machine}
    text = PROMPT_HEAD
    for k, v in sub.items():
        text = text.replace(k, v)
    return text.replace('"tz": "of this machine"', '"tz": null')

RUNNER = r'''#!/usr/bin/env python3
"""AI Wrapped collector for one machine, generated by machine_kit.py. Reads only; writes ai-wrapped-MACHINE.zip."""
import argparse, contextlib, datetime as dt, hashlib, io, json, os, platform, re, shutil, sys, tempfile, time, types, zipfile

VERSION = __VERSION__
SOURCES = __SOURCES__
H = os.path.expanduser


def fingerprint(projects):
    """Short hashes of the session file names: lets the main machine spot two zips reading the same folder."""
    return sorted({hashlib.sha256(f.encode()).hexdigest()[:10] for _, _, fs in os.walk(projects) for f in fs if f.endswith(".jsonl")})


def run(script, args):
    """Run an embedded collector as `python script args`. Returns None, or the error type (never its message,
    which may hold a path, in the manifest)."""
    argv, sys.argv = sys.argv, [script] + args
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(SOURCES[script], script, "exec"), {"__name__": "__main__", "__file__": script})
    except SystemExit as e:
        if e.code not in (None, 0):
            print("  %s: exit %s" % (script, e.code), file=sys.stderr)
            return "SystemExit"
    except Exception as e:
        print("  %s: %s: %s" % (script, type(e).__name__, e), file=sys.stderr)
        return type(e).__name__
    finally:
        sys.argv = argv
    return None


def main():
    ap = argparse.ArgumentParser(prog="ai-wrapped-collect")
    ap.add_argument("--machine", required=True)
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--tz")
    ap.add_argument("--git-root", action="append", default=[])
    ap.add_argument("--author", action="append", default=[])
    ap.add_argument("--claude-dir", action="append", default=[])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-t3", action="store_true")
    a = ap.parse_args()
    tz_applied = bool(a.tz) and hasattr(time, "tzset")
    if tz_applied:
        os.environ["TZ"] = a.tz
        time.tzset()
    m = re.sub(r"[^a-z0-9-]+", "-", a.machine.lower()).strip("-") or "machine"
    osname = "wsl" if "microsoft" in platform.release().lower() else {"win32": "windows", "darwin": "macos"}.get(sys.platform, sys.platform)
    z = dt.datetime.now().astimezone().strftime("%z")
    offset = "UTC%s:%s" % (z[:3], z[3:])
    cg = types.ModuleType("collect_git")
    exec(compile(SOURCES["collect_git.py"], "collect_git.py", "exec"), cg.__dict__)
    sys.modules["collect_git"] = cg  # retention_scan.py imports it for the first-seen dates

    tmp = tempfile.mkdtemp(prefix="ai-wrapped-")
    o = lambda f: os.path.join(tmp, f)
    steps, fps = [], {}

    def step(name, script, args, when=True):
        if not when:
            steps.append({"step": name, "status": "skipped"})
            return False
        t0 = time.time()
        err = run(script, args)
        steps.append(dict({"step": name, "status": "failed" if err else "ok", "seconds": round(time.time() - t0, 1)},
                          **({"error": err} if err else {})))
        return not err

    base = list(dict.fromkeys(os.path.realpath(H(d)) for d in ("~/.claude", os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")))
    extra = [d for d in dict.fromkeys(os.path.realpath(H(x)) for x in a.claude_dir) if d not in base]
    claude = [d for d in base + extra if os.path.isdir(os.path.join(d, "projects"))]
    year = ["--year", str(a.year)]
    step("retention", "retention_scan.py", ["--machine", m, "--out", o("retention-%s.json" % m)]
         + [x for d in extra for x in ("--extra-dir", d)] + [x for r in a.git_root for x in ("--git-root", r)])
    t3_ok = step("t3 (beta)", "t3_stats.py", ["--out", o("t3-stats-%s.json" % m)],
                 os.path.exists(H("~/.t3/userdata/statev2.sqlite")) and not a.no_t3)
    # Without T3's own figures, its usage cache must not cut the Claude Code and Codex usage short.
    force = ["--force"] if a.force or not t3_ok else []
    for i, d in enumerate(claude):
        s = m if i == 0 else "%s-%d" % (m, i + 1)
        if step("claude-logs" if i == 0 else "claude-logs-%d" % (i + 1), "claude_logs_stats.py",
                ["--dir", os.path.join(d, "projects"), "--out", o("logs-%s.json" % s), "--usage-out", o("usage-claude-%s.json" % s)] + year + force):
            fps["logs-%s.json" % s] = fingerprint(os.path.join(d, "projects"))
    if not claude:
        step("claude-logs", "", [], False)
    codex = os.path.join(H(os.environ.get("CODEX_HOME") or "~/.codex"), "sessions")
    step("codex", "codex_logs_stats.py", ["--dir", codex, "--out", o("codex-logs-%s.json" % m), "--usage-out", o("usage-codex-%s.json" % m)]
         + year + force, os.path.isdir(codex))
    step("git", "collect_git.py", ["--out", o("git-%s.json" % m)] + year + [x for r in a.git_root for x in ("--root", r)]
         + [x for w in a.author for x in ("--author", w)], bool(a.git_root))

    files = sorted(f for f in os.listdir(tmp) if f.endswith(".json"))
    man = {"generator": "ai-wrapped machine kit " + VERSION, "machine": m, "os": osname, "python": platform.python_version(),
           "year": a.year, "tz": a.tz, "tz_applied": tz_applied, "utc_offset": offset, "force": a.force,
           "steps": steps, "files": files, "claude_dirs": fps}
    name = "ai-wrapped-%s.zip" % m
    for folder in (os.getcwd(), H("~")):
        path = os.path.abspath(os.path.join(folder, name))
        try:
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
                for f in files:
                    zf.write(o(f), f)
                zf.writestr("manifest.json", json.dumps(man, indent=1))
            break
        except OSError:
            continue
    else:
        sys.exit("cannot write %s in the current folder nor in the home folder" % name)
    shutil.rmtree(tmp, ignore_errors=True)

    print("ai-wrapped: machine %s (%s, Python %s), year %d, time zone %s (%s)"
          % (m, osname, man["python"], a.year, a.tz if tz_applied else "of this machine", offset))
    if a.tz and not tz_applied:
        print("  %s cannot be applied here: the system time zone is used, check that it is %s" % (a.tz, a.tz))
    for s in steps:
        if s["status"] != "skipped":
            print("  %-6s %s%s" % (s["status"], s["step"], " (%s)" % s["error"] if s.get("error") else ""))
    git = any(s["step"] == "git" and s["status"] == "ok" for s in steps)
    print("-> %s\n   %d files, counts and dates only%s." % (path, len(files), ", plus repository names and commit subjects in the git file" if git else ""))
    print("Bring this file back to the main machine (copy it over, or attach it in the conversation there).")


if __name__ == "__main__":
    main()
'''


HERE = os.path.dirname(os.path.abspath(__file__))


def version():
    return json.load(open(os.path.join(HERE, "..", ".claude-plugin", "plugin.json"), encoding="utf-8"))["version"]


def runner():
    src = {n: open(os.path.join(HERE, n), encoding="utf-8").read() for n in SCRIPTS}
    return RUNNER.replace("__VERSION__", repr(version())).replace("__SOURCES__", repr(src))


def ps(s):
    return s if re.fullmatch(r"[A-Za-z0-9_.:/=+-]+", s) else "'" + s.replace("'", "''") + "'"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--machine", required=True, help="a generic label: pc, laptop, work, wsl...")
    ap.add_argument("--year", type=int)
    ap.add_argument("--tz", help="IANA name, e.g. Europe/Paris")
    ap.add_argument("--lang", choices=["en", "fr"], default="en", help="language the agent talks in (prompt)")
    ap.add_argument("--git-root", action="append", default=[])
    ap.add_argument("--author", action="append", default=[])
    ap.add_argument("--no-t3", action="store_true")
    ap.add_argument("--command", action="store_true", help="print the Python command instead of the prompt")
    ap.add_argument("--os", choices=["windows", "unix"], help="--command only")
    ap.add_argument("--claude-dir", action="append", default=[], help="--command only")
    ap.add_argument("--force", action="store_true", help="--command only")
    ap.add_argument("--out-dir", help="--command only")
    a = ap.parse_args()
    import datetime
    machine = re.sub(r"[^a-z0-9-]+", "-", a.machine.lower()).strip("-") or "machine"
    year = a.year or datetime.date.today().year
    if not a.command:
        print(prompt(machine, year, a.tz, a.lang, a.git_root, a.author, not a.no_t3, version()), end="")
        print(f"\nPaste the prompt above into Claude Code or Codex on '{machine}'. Its agent reads only, installs nothing "
              f"and writes ai-wrapped-{machine}.zip in its current folder.", file=sys.stderr)
        return
    if not a.os:
        ap.error("--command needs --os")
    win = a.os == "windows"
    paths = lambda flag, xs: [y for x in xs for y in (flag, x.rstrip("\\") if win and len(x) > 3 else x)]  # a trailing \ escapes the closing quote
    args = ["--machine", machine, "--year", str(year)] + (["--tz", a.tz] if a.tz else []) \
        + paths("--git-root", a.git_root) + [y for x in a.author for y in ("--author", x)] + paths("--claude-dir", a.claude_dir) \
        + (["--force"] if a.force else []) + (["--no-t3"] if a.no_t3 else [])
    code = runner()
    b64 = base64.b64encode(zlib.compress(code.encode("utf-8"), 9)).decode()
    boot = "import zlib,base64;exec(zlib.decompress(base64.b64decode('%s')))" % b64
    # Inside the double quotes neither shell may see a quote, $, backtick, backslash or ! of its own.
    assert re.fullmatch(r"[A-Za-z0-9+/=]+", b64) and not set(boot) & set('"$`\\!')
    if win:
        line = ("$p = if (Get-Command py -ErrorAction SilentlyContinue) {'py'} else {'python'}; & $p -c \"%s\" %s"
                % (boot, " ".join(map(ps, args))))
        if len(line) > WIN_MAX:
            sys.exit("the command is %d characters, over the Windows limit: use --out-dir and the file instead" % len(line))
    else:
        line = 'python3 -c "%s" %s' % (boot, " ".join(map(shlex.quote, args)))
    print(line)
    where = "PowerShell" if win else "a terminal (Linux, macOS or WSL shell)"
    print(f"\nPaste the line above into {where} on '{machine}': {len(line)} characters"
          + (f" (Windows limit {WIN_MAX + 512})" if win else "") + ". It reads only and writes "
          f"ai-wrapped-{machine}.zip in the current folder.", file=sys.stderr)
    if win and a.tz:
        print(f"On Windows the runner uses the Windows time zone: check that it is {a.tz}.", file=sys.stderr)
    if a.out_dir:
        os.makedirs(a.out_dir, exist_ok=True)
        f = os.path.join(a.out_dir, "ai-wrapped-collect.py")
        open(f, "w", encoding="utf-8").write(code)
        q = ps if win else shlex.quote
        print(f"Or copy {os.path.abspath(f)} there and run: {'py' if win else 'python3'} ai-wrapped-collect.py "
              + " ".join(map(q, args)), file=sys.stderr)


if __name__ == "__main__":
    main()
