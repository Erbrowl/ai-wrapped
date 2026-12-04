#!/usr/bin/env python3
"""Write t3-stats.json (schema of references/t3_prompt.md) from T3 Code's local state. Counts and dates only.

Usage: python3 t3_stats.py [--home ~/.t3] [--until YYYY-MM-DD[THH:MM]] [--out t3-stats.json]

Reads ~/.t3/userdata/statev2.sqlite read-only (URI mode=ro, never copied) and usage-scan-cache-v*.json.
Days and hours use the local time zone: on a server in UTC, run it with TZ=Europe/Paris (or yours).
--until cuts everything at the end of that local day (or at that local time).

Where each figure comes from (tables are orchestration_v2_projection_*, "until" applies to the column named):
- threads_user / threads_subagent: threads.created_at; subagent = payload lineage.relationshipToParent "subagent".
- projects: distinct threads.project_id.
- prompts, prompts_by_day/hour/weekday: messages with role "user" and payload createdBy "user" (created_at);
  messages written by agents, the server or other threads have createdBy "agent".
- assistant_messages: messages with role "assistant".
- runs, run_hours_total, longest_run: runs.requested_at; duration = completed_at - payload startedAt
  (requested_at when missing), completed runs only.
- tool_calls, tool_failures: turn_items of type command_execution, file_change, web_search, dynamic_tool,
  subagent (updated_at); failures = status "failed".
- files_changed_distinct: distinct payload fileName of file_change turn_items.
- pull_requests: distinct (host, repository, number) in projection_thread_pull_requests (linked_at).
- longest_thread: max thread_item_counts.item_count (current count) among threads, dated by threads.created_at.
- longest_work_streak_hours: run intervals merged when the pause between them is under 30 min.
- activity_since: threads imported from T3 v1 (legacy_imports) have messages but no runs nor tool calls;
  when prompts exist before the first run, the date of the first run, else null.
- usage: usage-scan-cache rows [ts_ms, model, session, uncached_in, cache_read, cache_write, output, reasoning, ...]
  (format of T3 0.1.x, cache v17); total = uncached_in + cache_read + cache_write + output (reasoning is
  already in output); "<synthetic>" Claude rows skipped, like T3 does. The cache also lists the log folders it
  counts ("sources"): never add a ccusage export of those folders on top.
"""
import argparse, collections, datetime as dt, glob, json, os, sqlite3, sys

ap = argparse.ArgumentParser()
ap.add_argument("--home", default=os.path.expanduser("~/.t3"))
ap.add_argument("--until")
ap.add_argument("--out", default="t3-stats.json")
a = ap.parse_args()
ud = os.path.join(a.home, "userdata")
if a.until:
    u = dt.datetime.fromisoformat(a.until)
    end = (u + dt.timedelta(days=1) if len(a.until) == 10 else u).astimezone(dt.timezone.utc)
else:
    end = dt.datetime.now(dt.timezone.utc)
E = end.strftime("%Y-%m-%dT%H:%M:%SZ")
P = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
L = lambda s: P(s).astimezone()
D = lambda s: L(s).date().isoformat()

con = sqlite3.connect(f"file:{os.path.join(ud, 'statev2.sqlite')}?mode=ro", uri=True, timeout=10)
q = lambda sql, *p: con.execute(sql, p).fetchall()
T = "orchestration_v2_projection_"

threads = q(f"select created_at, project_id, json_extract(payload_json,'$.lineage.relationshipToParent') from {T}threads where created_at < ?", E)
prompts = [r[0] for r in q(f"select created_at from {T}messages where role='user' and json_extract(payload_json,'$.createdBy')='user' and created_at < ?", E)]
runs = q(f"select requested_at, coalesce(json_extract(payload_json,'$.startedAt'), requested_at), completed_at from {T}runs where requested_at < ?", E)
done = [(P(s), P(c)) for _, s, c in runs if c]
items = dict(((t, st), n) for t, st, n in q(f"select type, status, count(*) from {T}turn_items where updated_at < ? and type in "
                                            "('command_execution','file_change','web_search','dynamic_tool','subagent') group by 1, 2", E))
tool_calls = collections.Counter()
for (t, st), n in items.items():
    tool_calls[t] += n
longest = q(f"select c.item_count, t.created_at from {T}thread_item_counts c join {T}threads t using(thread_id) where t.created_at < ? order by 1 desc limit 1", E)

streak, s0 = (0, None), None
for s, c in sorted(done):
    if s0 is None or (s - e0).total_seconds() >= 1800:
        s0, e0 = s, c
    e0 = max(e0, c)
    if (e0 - s0).total_seconds() > streak[0]:
        streak = ((e0 - s0).total_seconds(), s0)
lr = max(done, key=lambda x: x[1] - x[0], default=None)
hours, wk, by_day = [0] * 24, [0] * 7, collections.Counter()
for p in prompts:
    t = L(p)
    hours[t.hour] += 1; wk[t.weekday()] += 1; by_day[t.date().isoformat()] += 1
first_run = min((r[0] for r in runs), default=None)

out = {
    "period": {"start": D(min(r[0] for r in threads)) if threads else None, "end": (end - dt.timedelta(seconds=1)).astimezone().date().isoformat()},
    "activity_since": D(first_run) if first_run and prompts and min(prompts) < first_run else None,
    "threads_user": sum(r[2] != "subagent" for r in threads), "threads_subagent": sum(r[2] == "subagent" for r in threads),
    "projects": len({r[1] for r in threads}),
    "prompts": len(prompts),
    "assistant_messages": q(f"select count(*) from {T}messages where role='assistant' and created_at < ?", E)[0][0],
    "runs": len(runs), "run_hours_total": round(sum((c - s).total_seconds() for s, c in done) / 3600, 1),
    "longest_run": {"minutes": round((lr[1] - lr[0]).total_seconds() / 60, 1), "date": lr[0].astimezone().date().isoformat()} if lr else None,
    "tool_calls": dict(tool_calls), "tool_failures": sum(n for (t, st), n in items.items() if st == "failed"),
    "files_changed_distinct": q(f"select count(distinct json_extract(payload_json,'$.fileName')) from {T}turn_items where type='file_change' and updated_at < ?", E)[0][0],
    "pull_requests": q("select count(distinct host||'/'||repository||'#'||number) from projection_thread_pull_requests where linked_at < ?", E)[0][0],
    "longest_thread": {"items": longest[0][0], "date": D(longest[0][1])} if longest else None,
    "longest_work_streak_hours": {"hours": round(streak[0] / 3600, 1), "date": streak[1].astimezone().date().isoformat(),
                                  "rule": "continuous activity with pauses under 30 min"} if streak[1] else None,
    "prompts_by_day": dict(sorted(by_day.items())), "prompts_by_hour": hours, "prompts_by_weekday": wk,
}
con.close()

caches = sorted(glob.glob(os.path.join(ud, "usage-scan-cache-v*.json")))
if caches:
    c = json.load(open(caches[-1]))
    models, end_ms = c.get("models") or [], end.timestamp() * 1000
    by_day, by_model, sessions = collections.Counter(), collections.Counter(), set()
    outp = cache_read = 0
    for f in (c.get("files") or {}).values():
        for r in (f.get("r") or []) + (f.get("t") or []):
            if len(r) < 11 or r[0] >= end_ms or (f.get("p") == "claude" and models[r[1]] == "<synthetic>"):
                continue
            n = r[3] + r[4] + r[5] + r[6]
            by_day[dt.datetime.fromtimestamp(r[0] / 1000).date().isoformat()] += n
            by_model[models[r[1]]] += n
            sessions.add(r[2]); outp += r[6]; cache_read += r[4]
    if by_day:
        out["usage"] = {"start": min(by_day), "end": max(by_day), "sessions": len(sessions), "total_tokens": sum(by_day.values()),
                        "output_tokens": outp, "cache_read_tokens": cache_read,
                        "by_model": dict(by_model.most_common()), "by_day": dict(sorted(by_day.items()))}
else:
    print("note: no usage-scan-cache found, usage left out", file=sys.stderr)

json.dump(out, open(a.out, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ("prompts_by_day", "usage")}, indent=1))
if out.get("usage"):
    print("usage:", {k: v for k, v in out["usage"].items() if k not in ("by_day", "by_model")})
