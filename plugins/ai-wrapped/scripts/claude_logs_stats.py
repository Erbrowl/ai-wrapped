#!/usr/bin/env python3
"""Count stats from Claude Code session logs (~/.claude/projects/**/*.jsonl). Counts only: no prompt,
file content or command text leaves the machine.

Usage: python3 claude_logs_stats.py [--dir ~/.claude/projects] [--year 2026] [--out logs-NOM.json]
"""
import argparse, collections, datetime as dt, glob, json, os

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=os.path.expanduser("~/.claude/projects"))
ap.add_argument("--year", type=int, default=dt.date.today().year)
ap.add_argument("--out", default="logs.json")
a = ap.parse_args()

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
        if t.year != a.year:
            continue
        sid = e.get("sessionId") or os.path.basename(f)
        sess[sid].append(t)
        m = e.get("message") or {}
        c = m.get("content")
        if e.get("type") == "user" and not e.get("isMeta"):
            is_prompt = isinstance(c, str) or (isinstance(c, list) and any(x.get("type") == "text" for x in c if isinstance(x, dict)))
            if is_prompt and not e.get("isSidechain"):
                prompts += 1; hours[t.hour] += 1; prompts_day[t.date().isoformat()] += 1
        elif e.get("type") == "assistant":
            replies += 1
            if m.get("model"):
                models[m["model"]] += 1
            for x in c if isinstance(c, list) else []:
                if isinstance(x, dict) and x.get("type") == "tool_use":
                    tools[x.get("name", "?")] += 1
                    p = (x.get("input") or {}).get("file_path")
                    if p and x.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                        files.add(p)

spans = []
for sid, ts in sess.items():
    ts.sort()
    spans.append(((ts[-1] - ts[0]).total_seconds(), ts[0]))
longest = max(spans, default=(0, None))
days = sorted({t.date() for ts in sess.values() for t in ts})
out = {
    "sessions": len(sess), "prompts": prompts, "replies": replies,
    "start": days[0].isoformat() if days else None, "end": days[-1].isoformat() if days else None,
    "active_days": len(days), "tools": dict(tools.most_common(12)), "tool_calls": sum(tools.values()),
    "files_edited": len(files), "models": dict(models.most_common(8)),
    "longest_session_h": round(longest[0] / 3600, 1), "longest_session_date": longest[1].date().isoformat() if longest[1] else None,
    "prompt_hours": hours, "busiest_prompt_day": max(prompts_day.items(), key=lambda kv: kv[1], default=(None, 0)),
}
json.dump(out, open(a.out, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "prompt_hours"}, indent=1))
