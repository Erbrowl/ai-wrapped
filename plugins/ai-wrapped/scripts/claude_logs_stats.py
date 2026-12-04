#!/usr/bin/env python3
"""Count stats from Claude Code session logs (~/.claude/projects/**/*.jsonl). Counts only: no prompt,
file content or command text leaves the machine.

Usage: python3 claude_logs_stats.py [--dir ~/.claude/projects] [--year 2026] [--out logs-NOM.json]
                                    [--usage-out usage-NOM.json [--force]]

--usage-out also writes the daily token usage in the shape of `ccusage daily --json` (cost left at 0),
for all dates, not only --year, so that estimate.py can use a rolling window. Streaming writes several
lines per assistant message: each (message.id, requestId) is counted once. If a T3 Code usage cache
already counts this directory, usage from its coverage date on is skipped (unless --force).
longest_session_h is the longest stretch of continuous activity (pauses under 30 min), across sessions.
"""
import argparse, collections, datetime as dt, glob, json, os, sys


def t3_covered_since(d):
    """Epoch ms from which a T3 Code usage cache counts directory d, or None. Same function in codex_logs_stats.py."""
    rd = os.path.realpath(os.path.expanduser(d))
    for f in glob.glob(os.path.expanduser("~/.t3/userdata/usage-scan-cache-v*.json")):
        try:
            c = json.load(open(f))
        except (OSError, ValueError):
            continue
        for k, s in (c.get("sources") or {}).items():
            if os.path.realpath(os.path.expanduser(s.get("dir", ""))) == rd:
                return (c.get("coveredSince") or {}).get(k, 0)
    return None


def daily_row(d, ms, agent):
    """One day in the shape of `ccusage daily --json` (cost left at 0). Same function in codex_logs_stats.py."""
    tot = collections.Counter()
    for b in ms.values():
        tot.update(b)
    return {"date": d, **tot, "totalTokens": sum(tot.values()), "totalCost": 0, "modelsUsed": list(ms),
            "modelBreakdowns": [{"modelName": k, **v, "totalTokens": sum(v.values()), "cost": 0} for k, v in ms.items()],
            "metadata": {"agents": [agent]}}


ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=os.path.expanduser("~/.claude/projects"))
ap.add_argument("--year", type=int, default=dt.date.today().year)
ap.add_argument("--out", default="logs.json")
ap.add_argument("--usage-out")
ap.add_argument("--force", action="store_true", help="write usage even if T3 Code already counts this directory")
a = ap.parse_args()
covered = None if a.force else t3_covered_since(a.dir)
if covered is not None:
    print(f"note: a T3 Code usage cache counts this directory since {dt.datetime.fromtimestamp(covered / 1000):%Y-%m-%d}: "
          "usage after that date is skipped; with that machine's t3-stats.json, pass this --out file with --logs "
          "for tool names only (its prompts and sessions are not added to T3's). --force to override", file=sys.stderr)
usage = {}

sess = collections.defaultdict(list)
tools, models, files, prompts_day = collections.Counter(), collections.Counter(), set(), collections.Counter()
prompts = replies = 0
hours = [0] * 24
for f in glob.glob(os.path.join(a.dir, "**", "*.jsonl"), recursive=True):
    for line in open(f, encoding="utf-8", errors="replace"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        ts = e.get("timestamp")
        if not ts:
            continue
        t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
        m = e.get("message") or {}
        if a.usage_out and e.get("type") == "assistant" and isinstance(m.get("usage"), dict) and m.get("model") != "<synthetic>" \
                and (covered is None or t.timestamp() * 1000 < covered):
            usage.setdefault((m.get("id") or e.get("uuid"), e.get("requestId")), (t.date().isoformat(), m.get("model") or "?", m["usage"]))
        if t.year != a.year:
            continue
        sid = e.get("sessionId") or os.path.basename(f)
        sess[sid].append(t)
        c = m.get("content")
        if e.get("type") == "user" and not e.get("isMeta"):
            is_prompt = isinstance(c, str) or (isinstance(c, list) and any(x.get("type") == "text" for x in c if isinstance(x, dict)))
            if is_prompt and not e.get("isSidechain"):
                prompts += 1; hours[t.hour] += 1; prompts_day[t.date().isoformat()] += 1
        elif e.get("type") == "assistant":
            replies += 1
            if m.get("model") and not m["model"].startswith("<"):  # "<synthetic>": local error replies, not a model
                models[m["model"]] += 1
            for x in c if isinstance(c, list) else []:
                if isinstance(x, dict) and x.get("type") == "tool_use":
                    tools[x.get("name", "?")] += 1
                    p = (x.get("input") or {}).get("file_path")
                    if p and x.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                        files.add(p)

# A resumed session spans days: the record is the longest stretch of activity, across sessions, with pauses
# under 30 min (same rule as T3's work streak).
longest, s0, e0 = (0, None), None, None
for t in sorted(t for ts in sess.values() for t in ts):
    if s0 is None or (t - e0).total_seconds() >= 1800:
        s0 = t
    e0 = t
    if (e0 - s0).total_seconds() > longest[0]:
        longest = ((e0 - s0).total_seconds(), s0)
days = sorted({t.date() for ts in sess.values() for t in ts})
out = {
    "sessions": len(sess), "prompts": prompts, "replies": replies,
    "start": days[0].isoformat() if days else None, "end": days[-1].isoformat() if days else None,
    "active_days": len(days), "tools": dict(tools.most_common(25)), "tool_calls": sum(tools.values()),
    "files_edited": len(files), "models": dict(models.most_common(8)),
    "longest_session_h": round(longest[0] / 3600, 1), "longest_session_date": longest[1].date().isoformat() if longest[1] else None,
    "prompt_hours": hours, "busiest_prompt_day": max(prompts_day.items(), key=lambda kv: kv[1], default=(None, 0)),
    "t3_covered": t3_covered_since(a.dir) is not None,
}
json.dump(out, open(a.out, "w"), indent=1)
if a.usage_out and usage:
    days = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for d, model, u in usage.values():
        b = days[d][model]
        b["inputTokens"] += u.get("input_tokens") or 0
        b["outputTokens"] += u.get("output_tokens") or 0
        b["cacheCreationTokens"] += u.get("cache_creation_input_tokens") or 0
        b["cacheReadTokens"] += u.get("cache_read_input_tokens") or 0
    rows = [daily_row(d, ms, "claude") for d, ms in sorted(days.items())]
    json.dump({"daily": rows}, open(a.usage_out, "w"), indent=1)
    print(f"usage: {len(usage)} messages over {len(rows)} days -> {a.usage_out}", file=sys.stderr)
elif a.usage_out:
    print("usage: nothing to write", file=sys.stderr)
print(json.dumps({k: v for k, v in out.items() if k != "prompt_hours"}, indent=1))
