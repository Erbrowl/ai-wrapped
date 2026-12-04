#!/usr/bin/env python3
"""Turn git.json (collect_git.py) and ccusage JSON exports into stats.json for the Wrapped page.

Usage:
  python3 compute_stats.py --name "Alex" --year 2026 --git git.json \
      --usage usage-devbox.json --usage usage-laptop.json \
      --group "Orbit=orbit-app,orbit-infra" --desc "Orbit=Planificateur de trajets" \
      --exclude secret-client-repo --first-chat "2026-01-13|Écrire un script de sauvegarde" --out stats.json
  python3 compute_stats.py --selftest

Every input is optional except --name: cards without data are simply not shown.
"profile" holds what sets two Wrapped apart: peak hour and chronotype, week and weekend share, shape of the
year by month, agent archetype (from tools, actions per prompt and models; works without git).
--git repeats (one file per machine): a commit found in several files (same repository cloned twice) counts once.
--usage takes ccusage-shaped files: `npx -y ccusage@latest daily --json`, claude_logs_stats.py --usage-out or
codex_logs_stats.py --usage-out. All usage sources are summed: never pass two sources for the same logs.
--lang sets the language of the page, the posters and the dates written here (en by default).
--logs with --t3: the logs only replace T3's generic tool categories with real tool names; their prompts and
sessions are never added to T3's (T3 already counts them).
--title and --ai override the title ("Claude Wrapped") and the assistant named in sentences ("Claude"). Absent, they
come from the data: one provider at 80% or more of the tokens (else prompts, else AI co-authors of commits) names
them, otherwise "AI Wrapped" with generic wording (ai null).
"""
import argparse, collections, datetime as dt, json, os, re, tempfile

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
AGENT_PROVIDER = {"claude": "anthropic", "codex": "openai", "gemini": "google", "antigravity": "google"}
# Auto title per provider at 80% or more of the usage. OpenAI usage only comes from Codex for now.
BRAND = {"anthropic": ("Claude Wrapped", "Claude"), "openai": ("GPT Wrapped", "Codex"), "google": ("Gemini Wrapped", "Gemini")}
AI = "Claude"
TYPES = ["feat", "fix", "docs", "test", "refactor", "chore", "build", "ci", "perf", "style", "adr"]


def model_provider(m):
    m = m.lower()
    if re.search(r"claude|anthropic|opus|sonnet|haiku", m):
        return "anthropic"
    if re.search(r"gpt|codex|openai|^o\d", m):
        return "openai"
    return "google" if "gemini" in m else "other"


def coauthor_provider(name):
    """AI provider of a commit author or co-author name ("Claude Opus 4.5", "copilot-swe-agent[bot]", "Alex (aider)"),
    None for a person. Jules and Devin only as bot names: both are also first names."""
    n = name.lower().strip()
    if re.search(r"claude|anthropic", n):
        return "anthropic"
    if re.search(r"codex|openai|chatgpt", n):
        return "openai"
    if re.search(r"gemini|google-labs-jules", n) or re.fullmatch(r"jules(\[bot\])?", n):
        return "google"
    if re.search(r"copilot|cursor|opencode", n) or re.match(r"aider\b", n) or n.endswith("(aider)") \
            or re.fullmatch(r"devin( ai|-ai-integration(\[bot\])?)", n):
        return "other"
    return None


def brand(shares):
    """{provider: weight} -> (title, assistant name or None): a provider at 80% or more names the Wrapped."""
    tot = sum(shares.values())
    if tot:
        p, v = max(shares.items(), key=lambda kv: kv[1])
        if v / tot >= .8 and p in BRAND:
            return BRAND[p]
    return "AI Wrapped", None


def pretty_model(m):
    m = re.sub(r"\(.*?\)", "", m).strip()
    m = re.sub(r"-\d{4}-\d{2}-\d{2}$", "", m)
    if re.fullmatch(r"o\d[\w.-]*", m, flags=re.I):
        return m.lower()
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
    name = re.sub(r"^GPT (\d)", r"GPT-\1", " ".join(words))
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


ARCHETYPE = {
    "en": {"conductor": ("The conductor", "{sub} subagents sent on missions. You delegate like a boss."),
           "plugged": ("The plugged-in", "{mcp}% of your agents' actions go through MCP tools. Plugged into everything that moves."),
           "researcher": ("The researcher", "{web} web searches and page reads. Always one question ahead."),
           "autopilot": ("The autopilot", "{pp} actions per prompt on average. One sentence from you, an afternoon of work for them."),
           "terminal": ("The terminal native", "{term}% of the actions are shell commands. The terminal is still your best friend."),
           "writer": ("The writer", "{edit}% of the actions are file edits. Writes more than it talks."),
           "talker": ("The conversationalist", "Fewer actions, more conversation. You think it through with {ai} first."),
           "loyalist": ("The loyalist", "{top}% of your tokens on {model}. Loyal to the post."),
           "taster": ("The model taster", "{n} models tried, none above {top}%. You like to compare."),
           "allrounder": ("The all-rounder", "Commands, edits, searches, a bit of everything. And it works.")},
    "fr": {"conductor": ("Le chef d'orchestre", "{sub} sous-agents envoyés en mission. Tu délègues comme un chef."),
           "plugged": ("Le branché", "{mcp} % des actions de tes agents passent par des outils MCP. Branché sur tout ce qui bouge."),
           "researcher": ("Le chercheur", "{web} recherches et lectures web. Toujours une question d'avance."),
           "autopilot": ("Le pilote automatique", "{pp} actions par prompt en moyenne. Une phrase de toi, un après-midi de travail pour eux."),
           "terminal": ("L'enfant du terminal", "{term} % des actions sont des commandes. Le terminal reste ton meilleur ami."),
           "writer": ("La plume", "{edit} % des actions modifient des fichiers. Ça écrit plus que ça ne parle."),
           "talker": ("Le causeur", "Moins d'actions, plus de discussion. Tu réfléchis avec {ai} d'abord."),
           "loyalist": ("Le fidèle", "{top} % de tes tokens sur {model}. Fidèle au poste."),
           "taster": ("Le dégustateur", "{n} modèles essayés, aucun au-dessus de {top} %. Tu aimes comparer."),
           "allrounder": ("Le couteau suisse", "Commandes, modifications, recherches, un peu de tout. Et ça marche.")},
}
# Claude Code tool names and T3 Code categories, by kind of work
TOOL_KIND = {"Bash": "term", "command_execution": "term", "Edit": "edit", "Write": "edit", "MultiEdit": "edit",
             "NotebookEdit": "edit", "file_change": "edit", "WebSearch": "web", "WebFetch": "web", "web_search": "web",
             "dynamic_tool": "mcp", "Agent": "sub", "Task": "sub", "subagent": "sub"}


def num(n):
    s = f"{round(n):,}"
    return s.replace(",", " ") if LANG == "fr" else s


def tool_kinds(calls):
    """Raw tool counts -> (calls per kind, total of the tools a user would recognize)."""
    k, total = collections.Counter(), 0
    for n, v in calls.items():
        if n in HIDDEN_TOOLS or n == "Skill" or n.startswith("mcp__t3-code__"):
            continue
        total += v
        kind = "mcp" if n.startswith("mcp__") else TOOL_KIND.get(n)
        if kind:
            k[kind] += v
    return k, total


def archetype(kinds=None, calls=0, prompts=0, per_prompt=None, models=(), tokens=0, model_count=0, chats=0):
    """How the agents were used, git or not: the first trait that stands out wins.
    models: [(name, tokens)] biggest first; chats: prompts typed on claude.ai."""
    kinds = kinds or {}
    sh = lambda k: kinds.get(k, 0) / calls if calls else 0
    top = models[0][1] / tokens if models and tokens else 0
    a = None
    if calls >= 50:  # below that, tool shares are noise
        if kinds.get("sub", 0) >= 10 and prompts and kinds["sub"] / prompts >= .15:
            a = "conductor"
        elif sh("mcp") >= .15:
            a = "plugged"
        elif sh("web") >= .12:
            a = "researcher"
        elif per_prompt and per_prompt >= 15:
            a = "autopilot"
        elif sh("term") >= .5:
            a = "terminal"
        elif sh("edit") >= .3:
            a = "writer"
    if not a and ((calls and prompts >= 20 and per_prompt < 2) or chats > prompts):
        a = "talker"
    elif not a and top >= .8:
        a = "loyalist"
    elif not a and model_count >= 3 and 0 < top < .5:
        a = "taster"
    elif not a and (calls or prompts or models):
        a = "allrounder"
    if not a:
        return None
    t, txt = ARCHETYPE[LANG][a]
    pc = lambda x: round(x * 100)
    return {"id": a, "title": t, "text": txt.format(sub=num(kinds.get("sub", 0)), mcp=pc(sh("mcp")), web=num(kinds.get("web", 0)),
                                                    pp=round(per_prompt or 0), term=pc(sh("term")), edit=pc(sh("edit")),
                                                    top=pc(top), model=models[0][0] if models else "", n=model_count,
                                                    ai=AI or {"en": "your AI", "fr": "ton IA"}[LANG])}


def chrono(h):
    """Peak hour -> 0 deep night, 1 dawn, 2 morning, 3 afternoon, 4 evening, 5 late evening."""
    return 0 if h < 5 else 1 if h < 8 else 2 if h < 12 else 3 if h < 17 else 4 if h < 21 else 5


def week_of(by_day):
    w = [0] * 7
    for d, v in by_day.items():
        w[dt.date.fromisoformat(d).weekday()] += v
    return w


def week_profile(week):
    tot = sum(week)
    if not tot:
        return None
    we = (week[5] + week[6]) / tot  # an even spread puts 2/7 on weekends
    return {"week": week, "weekday": DAYS[LANG][week.index(max(week))], "weekend_share": round(we, 3),
            "week_kind": "weekend" if we >= .4 else "weekdays" if we <= .1 else "mixed"}


def month_keys(a, b):
    y, m, out = int(a[:4]), int(a[5:7]), []
    while f"{y}-{m:02d}" <= b[:7]:
        out.append(f"{y}-{m:02d}")
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    return out


def monthly(by_day):
    """{iso date: value} -> [[YYYY-MM, value per day]]: a month started on the 20th is not a weak month.
    An edge month with under 7 days covered is left out: too few days to say anything."""
    ds = sorted(d for d, v in by_day.items() if v)
    if not ds:
        return []
    tot, n = collections.Counter(), collections.Counter()
    d, end = dt.date.fromisoformat(ds[0]), dt.date.fromisoformat(ds[-1])
    while d <= end:
        k = d.isoformat()
        tot[k[:7]] += by_day.get(k, 0); n[k[:7]] += 1
        d += dt.timedelta(days=1)
    ks = sorted(n)
    while len(ks) > 1 and n[ks[0]] < 7:
        ks.pop(0)
    while len(ks) > 1 and n[ks[-1]] < 7:
        ks.pop()
    return [[k, tot[k] / n[k]] for k in ks]


def trajectory(months):
    """Shape of the year from [[YYYY-MM, value]] (4 months at least): rise, fade, peak, summer or steady."""
    if len(months) < 4:
        return None
    v = [x[1] for x in months]
    a, b = (v[0] + v[1]) / 2, (v[-2] + v[-1]) / 2
    p = v.index(max(v))
    if 1 < p < len(v) - 2 and v[p] >= 2 * max(a, b):
        kind = "summer" if months[p][0][5:] in ("06", "07", "08") else "peak"
    elif b >= 1.5 * a:
        kind = "rise"
    elif a >= 1.5 * b:
        kind = "fade"
    else:
        kind = "steady"
    return {"kind": kind, "ratio": round(b / a, 1) if a else None, "peak": months[p][0]}


def profile(st, t3raw, logs_tools, chat_raw):
    """What makes this Wrapped differ from another one: rhythm, shape of the year, agent archetype."""
    p = {}
    t, lg, g, u = (st.get(k) or {} for k in ("t3", "logs", "git", "usage"))
    t3raw = t3raw or {}
    for hours, of in ((t.get("prompt_hours"), "prompts"), (lg.get("prompt_hours"), "prompts"), (g.get("hours"), "commits")):
        if hours and max(hours):
            h = hours.index(max(hours))
            p.update(peak_hour=h, chrono=chrono(h), hours=hours, hours_of=of)
            break
    w = next((week_profile(x) for x in (t3raw.get("prompts_by_weekday"), week_of(u.get("by_day") or {}), g.get("week")) if x and sum(x)), None)
    if w:
        p.update(w)
    bm = (chat_raw or {}).get("by_month") or {}
    ks = sorted(k for k, v in bm.items() if v)
    mo = monthly(u.get("by_day") or {}) or monthly(t3raw.get("prompts_by_day") or {}) or \
        ([[k, bm.get(k, 0)] for k in month_keys(ks[0], ks[-1])] if ks else [])
    tr = trajectory(mo)
    if tr:
        p["months"] = [[k, round(v)] for k, v in mo]
        p["trajectory"] = tr
    kinds, calls = tool_kinds(t3raw.get("tool_calls") or {} if st.get("t3") else logs_tools)
    models = [(m["name"], m["tokens"]) for m in u.get("models") or [] if m.get("tokens")]
    a = archetype(kinds, calls, t.get("prompts") or lg.get("prompts") or 0, t.get("per_prompt") or lg.get("per_prompt"),
                  models, u.get("total_tokens") or 0, u.get("model_count") or len(models), (chat_raw or {}).get("human_messages") or 0)
    if a:
        p["archetype"] = a
    return p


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
    # commits written with an AI: an AI co-author, or an AI as the author (a one-word name, a bot, aider);
    # "Claude Martin" as the author is a person
    claude, cmod, provs = [], collections.Counter(), collections.Counter()
    for c in cs:
        co = [x for x in c.get("coauthors", []) if coauthor_provider(x)]
        a = c["author"].strip()
        ai_author = coauthor_provider(a) and (" " not in a or re.search(r"\[bot\]$|\(aider\)$", a, re.I))
        if co or ai_author:
            claude.append(c)
            provs[coauthor_provider(a if ai_author else co[0])] += 1
            cmod.update(pretty_model(x) for x in co)
    cm = collections.Counter(c["t"].strftime("%Y-%m") for c in claude)
    allm = sorted({c["t"].strftime("%Y-%m") for c in cs})
    months = [[MONTHS[LANG][int(m[5:]) - 1].capitalize(), cm.get(m, 0)] for m in allm][-8:] if claude else []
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
        "weekday": DAYS[LANG][wd.most_common(1)[0][0]], "week": [wd[i] for i in range(7)],
        "streak": {"longest": best, "from": fmt_date(bs), "to": fmt_date(be), "current": run},
        "busiest": {"count": top_day, "dates": [fmt_date(x) for x in busiest[:3]]},
        "types": dict(types), "persona": {"title": p[0], "text": p[1]},
        "projects": [{"name": n, "commits": v, "desc": descs.get(n, "")} for n, v in proj.most_common(9)],
        "claude": {"commits": len(claude), "months": months,
                   "models": [{"name": n, "commits": v} for n, v in cmod.most_common(5)], "providers": dict(provs)},
        "grid": grid[-182:],
    }


def ccusage_raw(files):
    raw = {"by_day": collections.Counter(), "by_model": collections.Counter(), "output": 0, "cache_read": 0,
           "cost": 0.0, "agents": set(), "sessions": 0, "providers": collections.Counter()}
    for f in files:
        data = json.load(open(f))
        rows = data.get("daily", data if isinstance(data, list) else [])
        for x in rows:
            d = x.get("period") or x.get("date")
            if not d:
                continue
            ags = (x.get("metadata") or {}).get("agents", [])
            for a in ags:
                raw["agents"].add(AGENTS.get(a, a.capitalize()))
            # one agent on the row names the provider; otherwise (plain ccusage, mixed rows) the model does
            agent_p = AGENT_PROVIDER.get(ags[0], "other") if len(ags) == 1 else None
            bks = x.get("modelBreakdowns") or []
            if not bks:
                raw["providers"][agent_p or "other"] += x.get("totalTokens", 0)
                raw["by_day"][d] += x.get("totalTokens", 0)
                raw["output"] += x.get("outputTokens", 0); raw["cache_read"] += x.get("cacheReadTokens", 0)
                raw["cost"] += x.get("totalCost", x.get("costUSD", 0)) or 0
                continue
            for b in bks:
                t = sum(b.get(k, 0) or 0 for k in ("inputTokens", "outputTokens", "cacheReadTokens", "cacheCreationTokens"))
                raw["by_day"][d] += t
                raw["by_model"][b.get("modelName", "?")] += t
                raw["providers"][agent_p or model_provider(b.get("modelName", "?"))] += t
                raw["output"] += b.get("outputTokens", 0) or 0
                raw["cache_read"] += b.get("cacheReadTokens", 0) or 0
                raw["cost"] += b.get("cost", b.get("costUSD", 0)) or 0
    return raw


def t3_usage_raw(u):
    return {"by_day": collections.Counter(u.get("by_day") or {}), "by_model": collections.Counter(u.get("by_model") or {}),
            "output": u.get("output_tokens") or 0, "cache_read": u.get("cache_read_tokens") or 0, "cost": 0.0,
            "agents": set(), "sessions": u.get("sessions") or 0, "total": u.get("total_tokens") or 0,
            "providers": sum((collections.Counter({model_provider(m): v}) for m, v in (u.get("by_model") or {}).items()),
                             collections.Counter())}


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


def choose_brand(raws, logs, chat, git):
    """Title and assistant name from the data mix: tokens per provider, else prompts, else AI co-authors in git.
    logs: the --logs files; codex_logs_stats.py writes no "replies", claude_logs_stats.py does."""
    shares = sum((r["providers"] for r in raws), collections.Counter())
    if not sum(shares.values()):
        for x in logs:
            shares["anthropic" if "replies" in x else "openai"] += x.get("prompts") or 0
        shares["anthropic"] += (chat or {}).get("human_messages") or 0
    if not sum(shares.values()):
        shares = collections.Counter(((git or {}).get("claude") or {}).get("providers") or {})
    return brand(shares)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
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
    ap.add_argument("--title", help='title of the Wrapped, 40 characters at most ("Claude Wrapped", "AI Wrapped"...); '
                                    "chosen from the usage mix when absent")
    ap.add_argument("--ai", help='assistant named in sentences, 20 characters at most ("Claude", "Codex"); "" for generic '
                                 "wording; chosen from the usage mix when absent")
    ap.add_argument("--out", default="stats.json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.name:
        ap.error("--name is required")
    if a.title is not None and not 0 < len(a.title.strip()) <= 40:
        ap.error("--title takes 1 to 40 characters")
    if a.ai is not None and len(a.ai.strip()) > 20:
        ap.error("--ai takes 20 characters at most")
    global LANG, AI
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
    raws, merged, c = [], None, None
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
    logs_tools = sum((collections.Counter(json.load(open(f)).get("tools") or {}) for f in a.logs), collections.Counter())
    st["title"], st["ai"] = choose_brand(raws, [json.load(open(f)) for f in a.logs], c, st.get("git"))
    if a.title is not None:
        st["title"] = a.title.strip()
    if a.ai is not None:
        st["ai"] = a.ai.strip() or None
    AI = st["ai"]
    st["profile"] = profile(st, merged, logs_tools, c)
    json.dump(st, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk not in ("grid", "hours", "daily", "by_day", "types", "week", "months")}) for k, v in st.items()}, ensure_ascii=False, indent=1))


def selftest():
    global LANG
    for LANG in ("en", "fr"):
        seen = set()
        cases = [
            ("conductor", dict(kinds={"sub": 300, "term": 600}, calls=2000, prompts=1000, per_prompt=2)),
            ("plugged", dict(kinds={"mcp": 400, "term": 600}, calls=2000, prompts=200, per_prompt=10)),
            ("researcher", dict(kinds={"web": 300, "term": 600}, calls=2000, prompts=200, per_prompt=10)),
            ("autopilot", dict(kinds={"term": 600, "edit": 400}, calls=3000, prompts=150, per_prompt=20)),
            ("terminal", dict(kinds={"term": 1200, "edit": 300}, calls=2000, prompts=200, per_prompt=10)),
            ("writer", dict(kinds={"term": 500, "edit": 700}, calls=2000, prompts=200, per_prompt=10)),
            ("talker", dict(kinds={"term": 20, "edit": 10}, calls=60, prompts=40, per_prompt=1.5)),
            ("talker", dict(chats=300)),
            ("loyalist", dict(prompts=80, models=[("Opus 5.5", 900), ("Sonnet 5.5", 100)], tokens=1000, model_count=2)),
            ("loyalist", dict(kinds={"term": 10}, calls=20, prompts=10, per_prompt=2, models=[("GPT 5", 95)], tokens=100, model_count=1)),
            ("taster", dict(models=[("A", 40), ("B", 30), ("C", 20), ("D", 10)], tokens=100, model_count=4)),
            ("allrounder", dict(kinds={"term": 400, "edit": 300, "web": 100}, calls=1500, prompts=200, per_prompt=7.5,
                                models=[("A", 60), ("B", 40)], tokens=100, model_count=2)),
        ]
        for want, kw in cases:
            got = archetype(**kw)
            assert got and got["id"] == want, (LANG, want, got)
            assert "{" not in got["text"] and got["title"], got
            seen.add(want)
        assert seen == set(ARCHETYPE[LANG]), set(ARCHETYPE[LANG]) - seen
        assert archetype() is None
        assert archetype(kinds={"sub": 5}, calls=40, prompts=30, per_prompt=4)["id"] == "allrounder", "a few calls set no trait"
        assert [chrono(h) for h in range(24)] == [0] * 5 + [1] * 3 + [2] * 4 + [3] * 5 + [4] * 4 + [5] * 3
        assert week_profile([1, 1, 1, 1, 1, 5, 5])["week_kind"] == "weekend"
        assert week_profile([5, 9, 5, 5, 5, 0, 0])["week_kind"] == "weekdays"
        w = week_profile([4, 4, 4, 4, 6, 3, 3])
        assert w["week_kind"] == "mixed" and w["weekday"] == DAYS[LANG][4], w
        assert week_profile([0] * 7) is None
        assert week_of({"2026-12-05": 3, "2026-12-07": 2}) == [2, 0, 0, 0, 0, 3, 0]
    assert monthly({"2026-01-01": 31, "2026-03-31": 31}) == [["2026-01", 1], ["2026-02", 0], ["2026-03", 1]]
    assert monthly({"2026-01-29": 9, "2026-02-01": 28, "2026-03-03": 9}) == [["2026-02", 1]], "edge months under 7 days dropped"
    assert archetype(prompts=900, models=[("GPT 5", 45), ("o4", 35), ("GPT 5 mini", 20)], tokens=100, model_count=3)["id"] == "taster", \
        "no tool data (Codex) is not a conversation"
    assert month_keys("2025-11", "2026-02") == ["2025-11", "2025-12", "2026-01", "2026-02"]
    M = lambda *v: [[f"2026-{i + 1:02d}", x] for i, x in enumerate(v)]
    assert trajectory(M(1, 1, 1)) is None, "three months tell no story"
    assert trajectory(M(1, 1, 2, 4, 8, 8)) == {"kind": "rise", "ratio": 8.0, "peak": "2026-05"}
    assert trajectory(M(8, 8, 4, 2, 1, 1))["kind"] == "fade"
    assert trajectory(M(5, 6, 5, 4, 5, 6))["kind"] == "steady"
    assert trajectory(M(1, 1, 1, 9, 1, 1))["kind"] == "peak"
    assert trajectory(M(1, 1, 1, 1, 1, 1, 9, 1, 1))["kind"] == "summer"
    assert trajectory(M(1, 1, 1, 1, 1, 1, 1, 1, 9))["kind"] == "rise", "a last-month jump is a rise, not a peak"
    brand_selftest()
    print("selftest ok")


def brand_selftest():
    global AI, LANG
    pm = {"gpt-5-codex": "GPT-5 Codex", "gpt-5.1": "GPT-5.1", "gpt-4o-2024-08-06": "GPT-4o", "o3": "o3", "o4-mini": "o4-mini",
          "gemini-2.5-pro": "Gemini 2.5 Pro", "claude-opus-4-1": "Opus 4.1", "claude-haiku-4-5": "Haiku 4.5",
          "claude-3-5-sonnet-20241022": "3.5 Sonnet", "Claude Opus 4.5": "Opus 4.5"}
    for k, v in pm.items():
        assert pretty_model(k) == v, (k, pretty_model(k))
    co = {"Claude": "anthropic", "Claude Opus 4.5": "anthropic", "Codex": "openai", "ChatGPT": "openai", "Copilot": "other",
          "copilot-swe-agent[bot]": "other", "google-labs-jules[bot]": "google", "Jules": "google", "Gemini": "google",
          "Cursor Agent": "other", "Alex (aider)": "other", "aider (gpt-4o)": "other", "Devin AI": "other",
          "devin-ai-integration[bot]": "other", "opencode": "other", "Jules Martin": None, "Devin Smith": None, "Alex": None}
    for k, v in co.items():
        assert coauthor_provider(k) == v, (k, coauthor_provider(k))
    raw = lambda **p: {"providers": collections.Counter(p)}
    cb = lambda raws=(), logs=(), chat=None, git=None: choose_brand(list(raws), list(logs), chat, git)
    assert cb([raw(anthropic=900, openai=100)]) == ("Claude Wrapped", "Claude")
    assert cb([raw(openai=1000)]) == ("GPT Wrapped", "Codex")
    assert cb([raw(google=85, anthropic=15)]) == ("Gemini Wrapped", "Gemini")
    assert cb([raw(anthropic=500), raw(openai=500)]) == ("AI Wrapped", None), "a 50/50 mix is generic"
    assert cb([raw(other=900, anthropic=100)]) == ("AI Wrapped", None), "Cursor or OpenCode name no brand"
    assert cb([raw(anthropic=10)], logs=[{"prompts": 999}]) == ("Claude Wrapped", "Claude"), "tokens first"
    assert cb(logs=[{"prompts": 50}], chat={"human_messages": 10}) == ("GPT Wrapped", "Codex"), "codex logs have no replies"
    assert cb(logs=[{"prompts": 50, "replies": 60}, {"prompts": 50}]) == ("AI Wrapped", None)
    assert cb(chat={"human_messages": 300}) == ("Claude Wrapped", "Claude"), "claude.ai alone"
    assert cb() == ("AI Wrapped", None), "no data"
    g = lambda **p: {"claude": {"providers": p}}
    assert cb(git=g(openai=9, other=1)) == ("GPT Wrapped", "Codex"), "git only: co-authors decide"
    assert cb(git=g(anthropic=5, other=5)) == ("AI Wrapped", None)
    assert cb([raw(anthropic=100)], git=g(openai=50)) == ("Claude Wrapped", "Claude"), "co-authors only without usage"
    rows = [{"date": "2026-03-02", "modelBreakdowns": [{"modelName": "gpt-5-codex", "inputTokens": 80}], "metadata": {"agents": ["codex"]}},
            {"date": "2026-03-03", "modelBreakdowns": [{"modelName": "claude-opus-4-5", "inputTokens": 15}]},
            {"date": "2026-03-04", "totalTokens": 5, "metadata": {"agents": ["opencode"]}}]
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "u.json")
        json.dump({"daily": rows}, open(f, "w"))
        assert ccusage_raw([f])["providers"] == {"openai": 80, "anthropic": 15, "other": 5}
    assert t3_usage_raw({"by_model": {"claude-opus-4-5": 7, "gpt-5": 3}})["providers"] == {"anthropic": 7, "openai": 3}
    LANG = "en"
    commits = [{"repo": "r", "date": f"2026-03-0{i + 1}T10:00:00+01:00", "author": au, "subject": "feat: x", "coauthors": co}
               for i, (au, co) in enumerate([("Alex", ["Codex"]), ("Alex", ["Claude Opus 4.5"]), ("copilot-swe-agent[bot]", []),
                                             ("Claude Martin", []), ("Alex", ["Jules Martin"]), ("Alex (aider)", [])])]
    gc = git_stats(commits, 2026, {}, {}, set())["claude"]
    assert gc["commits"] == 4 and gc["providers"] == {"openai": 1, "anthropic": 1, "other": 2}, gc
    for LANG in ("en", "fr"):
        for AI, want in (("Codex", "Codex"), (None, {"en": "your AI", "fr": "ton IA"}[LANG])):
            assert want in archetype(chats=300)["text"], (LANG, AI)
    AI = "Claude"


if __name__ == "__main__":
    main()
