#!/usr/bin/env python3
"""Count stats from Codex CLI session logs (~/.codex/sessions/**/*.jsonl). Counts only: no prompt or
command text leaves the machine. Never reads ~/.codex/auth.json.

Usage: python3 codex_logs_stats.py [--dir ~/.codex/sessions] [--year 2026] [--out codex-logs.json]
                                   [--usage-out usage-codex.json [--force]]

--out: activity in the shape of claude_logs_stats.py (sessions, prompts, active days, prompt hours), to pass
with --logs. Prompts are user messages that are not injected context (those start with "<").
--usage-out: daily tokens in the shape of `ccusage daily --json` (agent "codex", cost left at 0), for all
dates. Tokens come from `token_count` events (payload.info.last_token_usage); an event whose
total_token_usage did not change is a repeat and is skipped. input_tokens includes the cached ones, and
output_tokens includes reasoning. If a T3 Code usage cache already counts this directory, usage from its
coverage date on is skipped (unless --force).
"""
import argparse, collections, datetime as dt, glob, json, os, sys


def t3_covered_since(d):
    """Epoch ms from which a T3 Code usage cache counts directory d, or None. Same function in claude_logs_stats.py."""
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
    """One day in the shape of `ccusage daily --json` (cost left at 0). Same function in claude_logs_stats.py."""
    tot = collections.Counter()
    for b in ms.values():
        tot.update(b)
    return {"date": d, **tot, "totalTokens": sum(tot.values()), "totalCost": 0, "modelsUsed": list(ms),
            "modelBreakdowns": [{"modelName": k, **v, "totalTokens": sum(v.values()), "cost": 0} for k, v in ms.items()],
            "metadata": {"agents": [agent]}}


ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=os.path.expanduser("~/.codex/sessions"))
ap.add_argument("--year", type=int, default=dt.date.today().year)
ap.add_argument("--out", default="codex-logs.json")
ap.add_argument("--usage-out")
ap.add_argument("--force", action="store_true", help="write usage even if T3 Code already counts this directory")
a = ap.parse_args()
covered = None if a.force else t3_covered_since(a.dir)
if covered is not None and a.usage_out:
    print(f"note: a T3 Code usage cache counts this directory since {dt.datetime.fromtimestamp(covered / 1000):%Y-%m-%d}; "
          "usage after that date is skipped (--force to override)", file=sys.stderr)

days = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
sessions, active, prompts_day = set(), set(), collections.Counter()
hours = [0] * 24
for f in glob.glob(os.path.join(a.dir, "**", "*.jsonl"), recursive=True):
    model, last_total = "?", None
    for line in open(f, encoding="utf-8", errors="replace"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        p, ts = e.get("payload"), e.get("timestamp")
        if not isinstance(p, dict) or not ts:
            continue
        t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
        if e.get("type") == "turn_context":
            model = p.get("model") or model
        elif p.get("type") == "token_count" and isinstance(p.get("info"), dict):
            total = p["info"].get("total_token_usage")
            u = p["info"].get("last_token_usage") or {}
            if total == last_total or not u:
                continue
            last_total = total
            if covered is None or t.timestamp() * 1000 < covered:
                cached = u.get("cached_input_tokens") or 0
                b = days[t.date().isoformat()][model]
                b["inputTokens"] += (u.get("input_tokens") or 0) - cached
                b["cacheReadTokens"] += cached
                b["outputTokens"] += u.get("output_tokens") or 0
                b["cacheCreationTokens"] += 0
        elif t.year == a.year and e.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "user":
            text = "".join(x.get("text", "") for x in p.get("content") or [] if isinstance(x, dict))
            if text and not text.lstrip().startswith("<"):
                sessions.add(f); active.add(t.date())
                hours[t.hour] += 1; prompts_day[t.date().isoformat()] += 1

ds = sorted(active)
out = {"sessions": len(sessions), "prompts": sum(prompts_day.values()),
       "start": ds[0].isoformat() if ds else None, "end": ds[-1].isoformat() if ds else None, "active_days": len(ds),
       "prompt_hours": hours, "busiest_prompt_day": max(prompts_day.items(), key=lambda kv: kv[1], default=(None, 0))}
json.dump(out, open(a.out, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "prompt_hours"}, indent=1))
if a.usage_out and days:
    rows = [daily_row(d, ms, "codex") for d, ms in sorted(days.items())]
    json.dump({"daily": rows}, open(a.usage_out, "w"), indent=1)
    print(f"usage: {len(rows)} days -> {a.usage_out}", file=sys.stderr)
elif a.usage_out:
    print("usage: nothing to write", file=sys.stderr)
