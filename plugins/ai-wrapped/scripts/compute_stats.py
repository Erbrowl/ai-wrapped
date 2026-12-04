#!/usr/bin/env python3
"""Turn git.json (collect_git.py) and ccusage JSON exports into stats.json for the Wrapped page.

Usage:
  python3 compute_stats.py --name "Alex" --year 2026 --git git.json \
      --usage usage-devbox.json --usage usage-laptop.json \
      --group "Orbit=orbit-app,orbit-infra" --desc "Orbit=Planificateur de trajets" \
      --exclude secret-client-repo --first-chat "2026-01-13|Écrire un script de sauvegarde" --out stats.json

Every input is optional except --name: cards without data are simply not shown.
--git repeats (one file per machine): a commit found in several files (same repository cloned twice) counts once.
--usage takes ccusage-shaped files: `npx -y ccusage@latest daily --json`, claude_logs_stats.py --usage-out or
codex_logs_stats.py --usage-out. All usage sources are summed: never pass two sources for the same logs.
--lang sets the language of the page, the posters and the dates written here (en by default).
--logs with --t3: the logs only replace T3's generic tool categories with real tool names; their prompts and
sessions are never added to T3's (T3 already counts them).
"""
import argparse, collections, datetime as dt, json, re

MONTHS = {"fr": ["janv.", "févr.", "mars", "avril", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
          "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]}
DAYS = {"fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
        "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]}
LANG = "en"
TOOLS = {"fr": [("command_execution", "Commandes"), ("dynamic_tool", "Outils MCP"), ("web_search", "Recherches web"),
                ("file_change", "Modifications de fichiers"), ("subagent", "Sous-agents")],
         "en": [("command_execution", "Commands"), ("dynamic_tool", "MCP tools"), ("web_search", "Web searches"),
                ("file_change", "File edits"), ("subagent", "Subagents")]}
PERSONA = {
    "fr": [("L'architecte qui documente", "Tu aimes poser les choses par écrit : {docs} commits de doc contre {feat} de fonctionnalités."),
           ("Le gardien des tests", "{test} commits de tests. Rien ne passe sans filet."),
           ("Le pompier de service", "{fix} correctifs contre {feat} nouveautés. Tu éteins les feux avant qu'ils prennent."),
           ("Le jardinier du code", "Refactors et ménage à la pelle. Ton code ressort toujours plus propre."),
           ("Le noctambule", "{night} % de tes commits partent entre minuit et 5 h."),
           ("Le bâtisseur", "{total} commits, et toujours une nouvelle brique à poser.")],
    "en": [("The documenting architect", "You like writing things down: {docs} docs commits versus {feat} feature commits."),
           ("The test keeper", "{test} test commits. Nothing ships without a safety net."),
           ("The firefighter on call", "{fix} fixes versus {feat} new features. You put fires out before they spread."),
           ("The code gardener", "Refactors and cleanup by the shovelful. Your code always comes out cleaner."),
           ("The night owl", "{night}% of your commits land between midnight and 5 a.m."),
           ("The builder", "{total} commits, and always another brick to lay.")],
}
AGENTS = {"claude": "Claude Code", "codex": "Codex", "antigravity": "Antigravity", "gemini": "Gemini CLI",
          "opencode": "OpenCode", "amp": "Amp", "cursor": "Cursor"}
TYPES = ["feat", "fix", "docs", "test", "refactor", "chore", "build", "ci", "perf", "style", "adr"]


def pretty_model(m):
    m = re.sub(r"\(.*?\)", "", m).strip()
    m = re.sub(r"^claude[- ]", "", m, flags=re.I)
    parts = re.split(r"[- ]", m)
    out = []
    for p in parts:
        if out and p.isdigit() and re.fullmatch(r"[\d.]+", out[-1]):
            out[-1] += "." + p
        else:
            out.append(p)
    words = []
    for w in out:
        if w.lower() == "gpt":
            words.append("GPT")
        elif re.fullmatch(r"[\d.]+", w):
            words.append(w)
        else:
            words.append(w[:1].upper() + w[1:])
    name = " ".join(words)
    return re.sub(r"(\d{8})$", "", name).strip()


def fmt_date(d):
    m = MONTHS[LANG][d.month - 1]
    if LANG == "en":
        return f"{m} {d.day}"
    return f"{d.day} {m}" if d.day != 1 else f"1er {m}"


def fmt_time(t):
    return f"{t.hour} h {t.minute:02d}" if LANG == "fr" else f"{t.hour}:{t.minute:02d}"


def persona(types, night_share, claude_share, total):
    typed = sum(types.values()) or 1
    sh = {k: v / typed for k, v in types.items()}
    docs, feat, fix = types.get("docs", 0), types.get("feat", 0), types.get("fix", 0)
    if docs >= feat and sh.get("docs", 0) >= .18:
        i = 0
    elif sh.get("test", 0) >= .15:
        i = 1
    elif fix > feat and fix >= 20:
        i = 2
    elif sh.get("refactor", 0) + sh.get("chore", 0) >= .25:
        i = 3
    elif night_share >= .25:
        i = 4
    else:
        i = 5
    t, txt = PERSONA[LANG][i]
    return t, txt.format(docs=docs, feat=feat, fix=fix, test=types.get("test", 0), night=round(night_share * 100), total=total)


def git_stats(commits, year, groups, descs, exclude):
    g2 = {}
    for disp, members in groups.items():
        for m in members:
            g2[m] = disp
    cs = [c for c in commits if c["repo"] not in exclude]
    if not cs:
        return None
    for c in cs:
        c["t"] = dt.datetime.fromisoformat(c["date"])
        c["proj"] = g2.get(c["repo"], c["repo"])
    cs.sort(key=lambda c: c["t"])
    hours = [0] * 24
    wd = collections.Counter()
    days = collections.Counter()
    types = collections.Counter()
    for c in cs:
        hours[c["t"].hour] += 1
        wd[c["t"].weekday()] += 1
        days[c["t"].date()] += 1
        m = re.match(r"(\w+)(\(.+?\))?!?:", c.get("subject", ""))
        if m and m.group(1).lower() in TYPES:
            types[m.group(1).lower()] += 1
    night = sum(hours[0:5])
    late = max(cs, key=lambda c: ((c["t"].hour + 24) if c["t"].hour < 6 else c["t"].hour, c["t"].minute))
    ds = sorted(days)
    best = cur = 1
    bs = be = ds[0]
    s = ds[0]
    for a, b in zip(ds, ds[1:]):
        if (b - a).days == 1:
            cur += 1
        else:
            cur, s = 1, b
        if cur > best:
            best, bs, be = cur, s, b
    today = dt.date.today()
    run = 0
    d = today if today in days else today - dt.timedelta(days=1)
    while d in days:
        run += 1
        d -= dt.timedelta(days=1)
    top_day = max(days.values())
    busiest = [x for x in ds if days[x] == top_day]
    proj = collections.Counter(c["proj"] for c in cs)
    claude = [c for c in cs if any("claude" in x.lower() for x in c["coauthors"]) or c["author"].lower() == "claude"]
    cm = collections.Counter(c["t"].strftime("%Y-%m") for c in claude)
    allm = sorted({c["t"].strftime("%Y-%m") for c in cs})
    months = [[MONTHS[LANG][int(m[5:]) - 1].capitalize(), cm.get(m, 0)] for m in allm][-8:] if claude else []
    cmod = collections.Counter()
    for c in claude:
        for x in c["coauthors"]:
            if "claude" in x.lower():
                cmod[pretty_model(x)] += 1
    first = cs[0]
    p = persona(types, night / len(cs), len(claude) / len(cs), len(cs))
    grid_start = ds[0] - dt.timedelta(days=ds[0].weekday())
    grid = []
    d = grid_start
    while d <= max(ds[-1], today if today.year == year else ds[-1]):
        grid.append(days.get(d, 0))
        d += dt.timedelta(days=1)
    return {
        "commits": len(cs), "repos": len({c["repo"] for c in cs}), "active_days": len(days),
        "lines_added": sum(c.get("add", 0) for c in cs), "lines_deleted": sum(c.get("del", 0) for c in cs),
        "first": {"date": fmt_date(first["t"]), "time": fmt_time(first["t"]), "repo": first["proj"]},
        "hours": hours, "peak_hour": hours.index(max(hours)), "night": night,
        "latest": {"date": fmt_date(late["t"]), "time": fmt_time(late["t"]), "repo": late["proj"]},
        "weekday": DAYS[LANG][wd.most_common(1)[0][0]],
        "streak": {"longest": best, "from": fmt_date(bs), "to": fmt_date(be), "current": run},
        "busiest": {"count": top_day, "dates": [fmt_date(x) for x in busiest[:3]]},
        "types": dict(types), "persona": {"title": p[0], "text": p[1]},
        "projects": [{"name": n, "commits": v, "desc": descs.get(n, "")} for n, v in proj.most_common(9)],
        "claude": {"commits": len(claude), "months": months,
                   "models": [{"name": n, "commits": v} for n, v in cmod.most_common(5)]},
        "grid": grid[-182:],
    }


def ccusage_raw(files):
    raw = {"by_day": collections.Counter(), "by_model": collections.Counter(), "output": 0, "cache_read": 0,
           "cost": 0.0, "agents": set(), "sessions": 0}
    for f in files:
        data = json.load(open(f))
        rows = data.get("daily", data if isinstance(data, list) else [])
        for x in rows:
            d = x.get("period") or x.get("date")
            if not d:
                continue
            for a in (x.get("metadata") or {}).get("agents", []):
                raw["agents"].add(AGENTS.get(a, a.capitalize()))
            bks = x.get("modelBreakdowns") or []
            if not bks:
                raw["by_day"][d] += x.get("totalTokens", 0)
                raw["output"] += x.get("outputTokens", 0); raw["cache_read"] += x.get("cacheReadTokens", 0)
                raw["cost"] += x.get("totalCost", x.get("costUSD", 0)) or 0
                continue
            for b in bks:
                t = sum(b.get(k, 0) or 0 for k in ("inputTokens", "outputTokens", "cacheReadTokens", "cacheCreationTokens"))
                raw["by_day"][d] += t
                raw["by_model"][b.get("modelName", "?")] += t
                raw["output"] += b.get("outputTokens", 0) or 0
                raw["cache_read"] += b.get("cacheReadTokens", 0) or 0
                raw["cost"] += b.get("cost", b.get("costUSD", 0)) or 0
    return raw


def t3_usage_raw(u):
    return {"by_day": collections.Counter(u.get("by_day") or {}), "by_model": collections.Counter(u.get("by_model") or {}),
            "output": u.get("output_tokens") or 0, "cache_read": u.get("cache_read_tokens") or 0, "cost": 0.0,
            "agents": set(), "sessions": u.get("sessions") or 0, "total": u.get("total_tokens") or 0}


def finalize_usage(raws):
    by_day, by_model = collections.Counter(), collections.Counter()
    out = cache = sessions = 0
    cost = 0.0
    agents = set()
    for r in raws:
        by_day.update(r["by_day"]); by_model.update(r["by_model"])
        out += r["output"]; cache += r["cache_read"]; cost += r["cost"]; sessions += r["sessions"]; agents |= r["agents"]
    total = sum(by_day.values())
    if not total:
        return None
    ds = sorted(by_day)
    D = lambda s: fmt_date(dt.date.fromisoformat(s))
    a, b = dt.date.fromisoformat(ds[0]), dt.date.fromisoformat(ds[-1])
    daily = []
    while a <= b:
        daily.append(by_day.get(a.isoformat(), 0)); a += dt.timedelta(days=1)
    big = max(ds, key=lambda d: by_day[d])
    mods = collections.Counter()
    for k, v in by_model.items():
        mods[pretty_model(k)] += v
    u = {"total_tokens": total, "output_tokens": out, "cache_share": round(cache / total, 3),
         "start": D(ds[0]), "end": D(ds[-1]), "days": len(ds),
         "biggest": {"date": D(big), "tokens": by_day[big]}, "daily": daily[-90:], "by_day": dict(sorted(by_day.items())),
         "models": [{"name": n, "tokens": v} for n, v in mods.most_common(5)], "model_count": len(by_model),
         "agents": sorted(agents), "books": round(out / 750000, 1)}
    if cost:
        u["cost_usd"] = round(cost)
    if sessions:
        u["sessions"] = sessions
    return u


# Agent plumbing, not work the user would recognize as a tool.
HIDDEN_TOOLS = {"SubagentHandback", "ToolSearch", "TodoWrite", "TodoRead", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet",
                "TaskStop", "TaskOutput", "ExitPlanMode", "EnterPlanMode", "SendMessage", "ListAgents", "Monitor", "BashOutput",
                "KillShell", "KillBash", "AskUserQuestion", "ListMcpResourcesTool", "ReadMcpResourceTool", "EnterWorktree",
                "ExitWorktree", "CronCreate", "CronDelete", "CronList", "PushNotification", "ScheduleWakeup"}


def hidden_tool(n):
    return n in HIDDEN_TOOLS or n in ("Agent", "Task", "Skill") or n.startswith("mcp__t3-code__")


def tool_name(n):
    """WebFetch -> "Web fetch", mcp__server__list_events -> "list events (MCP)"."""
    if n.startswith("mcp__"):
        parts = n.split("__")
        return parts[-1].replace("_", " ") + " (MCP)"
    w = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", n).split(" ")
    return " ".join([w[0]] + [x.lower() for x in w[1:]])


def logs_stats(files):
    L = [json.load(open(f)) for f in files]
    tools = collections.Counter()
    for x in L:
        tools.update(x.get("tools", {}))
    busiest = max((x.get("busiest_prompt_day") or [None, 0] for x in L), key=lambda b: b[1])
    longest = max(L, key=lambda x: x.get("longest_session_h", 0))
    D = lambda s: fmt_date(dt.date.fromisoformat(s)) if s else None
    starts = [x["start"] for x in L if x.get("start")]
    ends = [x["end"] for x in L if x.get("end")]
    prompts = sum(x.get("prompts", 0) for x in L)
    calls = sum(x.get("tool_calls", 0) for x in L)
    ph = [sum((x.get("prompt_hours") or [0] * 24)[i] for x in L) for i in range(24)]
    return {
        "start_iso": min(starts) if starts else None, "prompt_hours": ph,
        "machines": len(L), "sessions": sum(x.get("sessions", 0) for x in L), "prompts": prompts,
        "tool_calls": calls, "per_prompt": round(calls / prompts, 1) if prompts else None,
        "files_edited": sum(x.get("files_edited", 0) for x in L),
        "subagents": tools.get("Agent", 0) + tools.get("Task", 0), "skills": tools.get("Skill", 0),
        "top_tools": [{"name": tool_name(n), "calls": v} for n, v in tools.most_common() if not hidden_tool(n)][:5],
        "longest_h": longest.get("longest_session_h", 0), "longest_date": D(longest.get("longest_session_date")),
        "busiest": {"date": D(busiest[0]), "prompts": busiest[1]} if busiest[0] else None,
        "start": D(min(starts)) if starts else None, "end": D(max(ends)) if ends else None,
    }


def hm(hours):
    h = int(hours); m = round((hours - h) * 60)
    if m == 60:
        h, m = h + 1, 0
    return f"{h} h {m:02d}" if LANG == "fr" else f"{h}h {m:02d}m"


def merge_t3(ds):
    """Sum several t3-stats.json (one per machine)."""
    if len(ds) == 1:
        return ds[0]
    m = {"period": {"start": min(d["period"]["start"] for d in ds), "end": max(d["period"]["end"] for d in ds)}}
    for k in ("threads_user", "threads_subagent", "projects", "prompts", "assistant_messages", "runs", "run_hours_total",
              "tool_failures", "files_changed_distinct", "pull_requests"):
        m[k] = sum(d.get(k) or 0 for d in ds)
    m["tool_calls"] = dict(sum((collections.Counter(d.get("tool_calls") or {}) for d in ds), collections.Counter()))
    for k, f in (("longest_run", "minutes"), ("longest_thread", "items"), ("longest_work_streak_hours", "hours")):
        m[k] = max((d.get(k) or {} for d in ds), key=lambda x: x.get(f) or 0)
    m["prompts_by_day"] = dict(sum((collections.Counter(d.get("prompts_by_day") or {}) for d in ds), collections.Counter()))
    for k, n in (("prompts_by_hour", 24), ("prompts_by_weekday", 7)):
        m[k] = [sum((d.get(k) or [0] * n)[i] for d in ds) for i in range(n)]
    since = [d["activity_since"] for d in ds if d.get("activity_since")]
    if since:
        m["activity_since"] = min(since)
    # prompts counted per machine from its own activity_since, so that tools/prompt stays consistent
    m["_p_since"] = sum(sum(v for k, v in (d.get("prompts_by_day") or {}).items() if not d.get("activity_since") or k >= d["activity_since"]) for d in ds)
    m["_usage_list"] = [d.get("usage") for d in ds if (d.get("usage") or {}).get("total_tokens")]
    return m


def t3_stats(d):
    """Map one merged t3-stats.json to activity stats (usage is handled by finalize_usage)."""
    D = lambda s: fmt_date(dt.date.fromisoformat(s)) if s else None
    tc = d.get("tool_calls") or {}
    since = d.get("activity_since")
    pbd = d.get("prompts_by_day") or {}
    reliable = {k: v for k, v in pbd.items() if not since or k >= since}
    p_since = d.get("_p_since") or sum(reliable.values())
    calls = sum(tc.values())
    hours = d.get("prompts_by_hour") or []
    wk = d.get("prompts_by_weekday") or []
    lr, lt, ws = d.get("longest_run") or {}, d.get("longest_thread") or {}, d.get("longest_work_streak_hours") or {}
    bd = max(reliable.items(), key=lambda kv: kv[1]) if reliable else None
    return {
        "start_iso": (d.get("period") or {}).get("start"),
        "start": D((d.get("period") or {}).get("start")), "end": D((d.get("period") or {}).get("end")), "since": D(since),
        "threads": d.get("threads_user"), "projects": d.get("projects"), "prompts": d.get("prompts"),
        "runs": d.get("runs"), "run_hours": d.get("run_hours_total"),
        "longest_run": {"time": hm(lr["minutes"] / 60), "date": D(lr.get("date"))} if lr.get("minutes") else None,
        "tools": [{"name": n, "calls": tc[k]} for k, n in TOOLS[LANG] if tc.get(k)],
        "tool_calls": calls, "per_prompt": round(calls / p_since, 1) if p_since and calls else None,
        "failures": d.get("tool_failures"), "file_changes": tc.get("file_change"), "files_distinct": d.get("files_changed_distinct"),
        "subagents": tc.get("subagent"), "pull_requests": d.get("pull_requests"),
        "longest_thread": {"items": lt.get("items"), "date": D(lt.get("date"))} if lt.get("items") else None,
        "work_streak": {"time": hm(ws["hours"]), "date": D(ws.get("date"))} if ws.get("hours") else None,
        "prompt_hours": hours, "peak_prompt_hour": hours.index(max(hours)) if hours and max(hours) else None,
        "weekday": DAYS[LANG][wk.index(max(wk))] if wk and max(wk) else None,
        "busiest": {"date": D(bd[0]), "prompts": bd[1]} if bd else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--git", action="append", default=[], help="git.json from collect_git.py; repeatable, commits deduplicated by hash")
    ap.add_argument("--usage", action="append", default=[])
    ap.add_argument("--group", action="append", default=[], help='"Display=repo1,repo2"')
    ap.add_argument("--desc", action="append", default=[], help='"Project=one-line description"')
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--usage-manual", help="JSON file with totals read from a dashboard (T3, console...); its keys override the ccusage figures")
    ap.add_argument("--logs", action="append", default=[], help="output of claude_logs_stats.py, one per machine")
    ap.add_argument("--t3", action="append", default=[], help="t3-stats.json produced on a T3 Code machine; repeatable")
    ap.add_argument("--estimate", help="estimate.json from estimate.py: its total replaces the measured one on the page")
    ap.add_argument("--chat", help="chat-stats.json from claude_export_stats.py (claude.ai conversations, no tokens)")
    ap.add_argument("--lang", choices=["en", "fr"], default="en")
    ap.add_argument("--first-chat", help='"YYYY-MM-DD|title of the first conversation of the year"')
    ap.add_argument("--out", default="stats.json")
    a = ap.parse_args()
    global LANG
    LANG = a.lang
    groups = {g.split("=", 1)[0].strip(): [x.strip() for x in g.split("=", 1)[1].split(",")] for g in a.group}
    descs = {g.split("=", 1)[0].strip(): g.split("=", 1)[1].strip() for g in a.desc}
    st = {"name": a.name, "year": a.year, "lang": a.lang}
    if a.git:
        commits = {}  # the same repository cloned on two machines: count each commit once
        for f in a.git:
            for c in json.load(open(f)):
                commits.setdefault(c.get("hash") or id(c), c)
        st["git"] = git_stats(list(commits.values()), a.year, groups, descs, set(a.exclude))
    raws = []
    if a.usage:
        raws.append(ccusage_raw(a.usage))
    if a.t3:
        ds = [json.load(open(f)) for f in a.t3]
        merged = merge_t3(ds)
        for u in merged.pop("_usage_list", None) or [d.get("usage") for d in ds if (d.get("usage") or {}).get("total_tokens")]:
            raws.append(t3_usage_raw(u))
        st["t3"] = t3_stats(merged)
    if raws:
        st["usage"] = finalize_usage(raws)
        if a.t3:
            st["usage"]["source"] = "T3 Code" + (" + ccusage" if a.usage else "")
    if a.usage_manual:
        man = json.load(open(a.usage_manual))
        u = st.get("usage") or {}
        if any(k in man for k in ("total_tokens", "start", "end")):
            for k in ("biggest", "daily", "days", "by_day"):
                u.pop(k, None)
        u.update(man)
        if u.get("output_tokens"):
            u["books"] = round(u["output_tokens"] / 750000, 1)
        st["usage"] = u
    if a.logs:
        st["logs"] = logs_stats(a.logs)
    if st.get("t3") and (st.get("logs") or {}).get("top_tools"):
        # T3 already counts these sessions and prompts: the logs only bring real tool names
        # instead of T3's generic categories.
        st["t3"]["tools"] = st["logs"]["top_tools"]
        # logs from machines without T3 (another laptop) are not in T3's totals: add their prompts
        free = [f for f in a.logs if not json.load(open(f)).get("t3_covered")]
        if free:
            t, lg = st["t3"], logs_stats(free)
            t["prompts"] = (t.get("prompts") or 0) + lg["prompts"]
            t["threads"] = (t.get("threads") or 0) + lg["sessions"]
            if t.get("prompt_hours"):
                t["prompt_hours"] = [x + y for x, y in zip(t["prompt_hours"], lg["prompt_hours"])]
                t["peak_prompt_hour"] = t["prompt_hours"].index(max(t["prompt_hours"]))
    if a.estimate:
        st["estimate"] = json.load(open(a.estimate))
    if a.chat:
        c = json.load(open(a.chat))
        bm = max((c.get("by_month") or {}).items(), key=lambda kv: kv[1], default=None)
        bd = c.get("busiest_day") or {}
        st["chat"] = {"conversations": c.get("conversations"), "messages": (c.get("human_messages") or 0) + (c.get("assistant_messages") or 0),
                      "busiest_month": {"month": bm[0], "messages": bm[1]} if bm else None,
                      "busiest_day": {"date": fmt_date(dt.date.fromisoformat(bd["date"])), "messages": bd.get("messages")} if bd.get("date") else None}
    if a.first_chat:
        d, t = a.first_chat.split("|", 1)
        st["first_chat"] = {"date": fmt_date(dt.date.fromisoformat(d.strip())), "iso": d.strip(), "title": t.strip()}
    json.dump(st, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk not in ("grid", "hours", "daily", "by_day", "types")}) for k, v in st.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
