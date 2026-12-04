#!/usr/bin/env python3
"""Find how far back the history of Claude and AI agent usage goes on this machine. Dates and counts only:
no identifier, no path, no text leaves the machine.

Run it with plain Python BEFORE launching Claude Code on a machine where it has not run for a while: Claude
Code deletes transcripts older than cleanupPeriodDays (30 by default), and that cleanup may run at startup.

Usage: python3 retention_scan.py [--machine laptop] [--out retention-laptop.json] [--extra-dir PATH ...]
                                 [--git-root DIR ...]

Works on Linux, macOS, Windows and WSL (from WSL, add the Windows side with --extra-dir /mnt/c/Users/NAME/.claude).
--extra-dir: a restored backup of a .claude folder (repeatable). --git-root: folders of git repositories.

Writes retention-MACHINE.json and prints a short timeline:
- account: hints read from ~/.claude.json, a fixed list of undocumented keys, each optional: first Claude Code
  token date, account and subscription creation dates, billing and organization type, rate limit tier mapped
  to a plan (pro, max5x, max20x, team, enterprise, else unknown). subscriptionCreatedAt is when the current
  subscription started, not a plan history: the plan may have changed since.
- sources: name, kind (tokens: usable token data; activity: dated activity without tokens; metadata: file dates
  that do not prove usage), first and last date, count and unit.
- activity_by_month: per month, the events of each tokens or activity source; token_months: months with token data.
- first_seen (--git-root): first Claude co-author trailer, first Claude GitHub app commit, first T3 checkpoint ref.
  First dates only, never a usage weight: trailers depend on projects and settings.
- earliest_local_trace: first date of a tokens or activity source; earliest_evidence: that or the first token date.
"""
import argparse, collections, datetime as dt, glob, importlib.util, json, os, re, sqlite3, subprocess, sys

H = os.path.expanduser
SOURCES = []
TIER = (("max_20x", "max20x"), ("max_5x", "max5x"), ("enterprise", "enterprise"), ("team", "team"), ("pro", "pro"))


def local(ts):
    """Epoch (s or ms) or ISO 8601 string -> naive local datetime, or None."""
    try:
        if isinstance(ts, (int, float)):
            return dt.datetime.fromtimestamp(ts / 1000 if ts > 1e11 else ts)
        t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, OSError, OverflowError, AttributeError, TypeError):
        try:
            t = dt.datetime.fromisoformat(ts[:19]).replace(tzinfo=dt.timezone.utc)
        except (ValueError, TypeError):
            return None
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone().replace(tzinfo=None)


class Src:
    def __init__(self, name, kind, unit):
        self.name, self.kind, self.unit, self.n, self.first, self.last = name, kind, unit, 0, None, None
        self.months = collections.Counter()
        SOURCES.append(self)

    def add(self, t):
        if t is None or t.year < 2000:
            return
        self.n += 1
        self.first = t if self.first is None or t < self.first else self.first
        self.last = t if self.last is None or t > self.last else self.last
        self.months[t.strftime("%Y-%m")] += 1


def mtimes(root):
    for dp, _, fn in os.walk(root):
        for f in fn:
            try:
                yield local(os.path.getmtime(os.path.join(dp, f)))
            except OSError:
                pass


def scan_claude(root, tag):
    tok, ses = Src(f"claude-code-logs{tag}", "tokens", "assistant entries with usage"), Src(f"claude-code-sessions{tag}", "activity", "sessions")
    seen = set()
    for f in glob.glob(os.path.join(root, "projects", "**", "*.jsonl"), recursive=True):
        try:
            lines = open(f, encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line in lines:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not isinstance(e, dict) or not e.get("timestamp"):
                continue
            t = local(e["timestamp"])
            if e.get("type") == "assistant" and isinstance((e.get("message") or {}).get("usage"), dict):
                tok.add(t)
            sid = e.get("sessionId") or f
            if sid not in seen:
                seen.add(sid); ses.add(t)
    hist = Src(f"claude-code-prompt-history{tag}", "activity", "prompts")
    try:
        for line in open(os.path.join(root, "history.jsonl"), encoding="utf-8", errors="replace"):
            try:
                hist.add(local(json.loads(line).get("timestamp")))
            except (ValueError, AttributeError):
                pass
    except OSError:
        pass
    for d in ("todos", "file-history", "shell-snapshots", "plans", "session-env", "debug", "paste-cache"):
        s = Src(f"claude-code-{d}{tag}", "activity", "files (modification dates)")
        for t in mtimes(os.path.join(root, d)):
            s.add(t)


def scan_t3(home):
    ud = os.path.join(home, "userdata")
    queries = {"statev2.sqlite": [
        ("t3-prompts", "activity", "prompts", "select created_at from orchestration_v2_projection_messages "
         "where role='user' and json_extract(payload_json,'$.createdBy')='user'"),
        ("t3-runs", "activity", "agent runs", "select requested_at from orchestration_v2_projection_runs"),
        ("t3-v1-prompts", "activity", "prompts", "select created_at from projection_thread_messages where role='user'")],
        "state.sqlite": [("t3-v1-prompts-old-db", "activity", "prompts", "select created_at from projection_thread_messages where role='user'")]}
    for db, qs in queries.items():
        p = os.path.join(ud, db)
        if not os.path.exists(p):
            continue
        if db == "state.sqlite" and os.path.exists(os.path.join(ud, "statev2.sqlite")):
            continue  # statev2 already holds the imported v1 tables: reading both doubles the counts
        con = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=10)
        for name, kind, unit, sql in qs:
            try:
                rows = con.execute(sql)
                s = Src(name, kind, unit)
                for (v,) in rows:
                    s.add(local(v))
            except sqlite3.Error as x:
                print(f"note: {db}: {name} skipped ({x.__class__.__name__}), T3 schema changed?", file=sys.stderr)
        con.close()
    covered = {}
    caches = sorted(glob.glob(os.path.join(ud, "usage-scan-cache-v*.json")))
    if caches:
        try:
            c = json.load(open(caches[-1], encoding="utf-8"))
        except (OSError, ValueError):
            return covered
        per = {}
        for f in (c.get("files") or {}).values():
            p = f.get("p") or "?"
            s = per.get(p) or per.setdefault(p, Src(f"t3-usage-{p}", "tokens", "usage rows"))
            for r in (f.get("r") or []) + (f.get("t") or []):
                if r:
                    s.add(local(r[0]))
        for k, v in (c.get("coveredSince") or {}).items():
            t = local(v)
            if t:
                covered[k.split("\x00")[0]] = t.date().isoformat()  # the key also holds a path: keep the provider only
    return covered


def scan_codex(home):
    s = Src("codex-sessions", "tokens", "session files")
    for d in ("sessions", "archived_sessions"):
        for f in glob.glob(os.path.join(home, d, "**", "*.jsonl"), recursive=True):
            m = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})", os.path.basename(f))
            try:
                s.add(dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}") if m else local(os.path.getmtime(f)))
            except OSError:
                pass


def scan_apps():
    ap, la = os.environ.get("APPDATA"), os.environ.get("LOCALAPPDATA")
    places = [("claude-desktop-logs", "activity", H("~/Library/Logs/Claude")),
              ("claude-desktop-logs", "activity", os.path.join(ap, "Claude", "logs") if ap else None),
              ("claude-desktop-logs", "activity", H("~/.config/Claude/logs")),
              ("claude-desktop-app-data", "metadata", H("~/Library/Application Support/Claude")),
              ("claude-desktop-app-data", "metadata", os.path.join(la, "AnthropicClaude") if la else None)]
    for base in (H("~/.config/Code"), H("~/Library/Application Support/Code"), os.path.join(ap, "Code") if ap else None,
                 H("~/.vscode-server/data")):
        if base and os.path.isdir(os.path.join(base, "logs")):
            places += [("vscode-claude-extension-logs", "activity", p)
                       for p in glob.glob(os.path.join(base, "logs", "*", "**", "Anthropic.claude-code*"), recursive=True)]
    srcs = {}
    for name, kind, p in places:
        if p and os.path.exists(p):
            s = srcs.get(name) or srcs.setdefault(name, Src(name, kind, "files (modification dates)"))
            for t in ([local(os.path.getmtime(p))] if os.path.isfile(p) else mtimes(p)):
                s.add(t)


def first_seen(roots):
    cg = sys.modules.get("collect_git")  # preloaded by the machine_kit.py runner, which has no file next to it
    if cg is None:
        spec = importlib.util.spec_from_file_location("collect_git", os.path.join(os.path.dirname(os.path.abspath(__file__)), "collect_git.py"))
        cg = importlib.util.module_from_spec(spec); spec.loader.exec_module(cg)
    out = {}
    probes = {"claude_coauthor_trailer": ["log", *cg.ALL, "-i", "--grep=co-authored-by: claude", "--format=%aI"],
              "claude_github_app_commit": ["log", *cg.ALL, "--author=noreply@anthropic.com", "--format=%aI"],
              "t3_checkpoint_ref": ["for-each-ref", "refs/t3/", "--format=%(creatordate:iso-strict)"]}
    for r in sorted({x for root in roots for x in cg.find_repos(root)}):
        for k, args in probes.items():
            ds = [t for t in map(local, cg.git(args, r).split()) if t]
            if ds and (k not in out or min(ds).date().isoformat() < out[k]):
                out[k] = min(ds).date().isoformat()
    if out:
        out["note"] = "first seen only, never a usage weight"
    return out


def account(paths):
    for p in paths:
        try:
            c = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        o = c.get("oauthAccount") if isinstance(c.get("oauthAccount"), dict) else {}
        day = lambda v: local(v).date().isoformat() if v and local(v) else None
        enum = lambda v: v if isinstance(v, str) and re.fullmatch(r"[a-z0-9_]{1,64}", v) else None
        tiers = [enum(o.get(k)) for k in ("organizationRateLimitTier", "userRateLimitTier", "organizationType", "seatTier")]
        s = " ".join(t for t in tiers if t)
        a = {"claude_code_first_token": day(c.get("claudeCodeFirstTokenDate")),
             "first_start_on_this_machine": day(c.get("firstStartTime")),
             "account_created": day(o.get("accountCreatedAt")),
             "subscription_created": day(o.get("subscriptionCreatedAt")),
             "billing_type": enum(o.get("billingType")), "organization_type": tiers[2],
             "rate_limit_tier": tiers[0] or tiers[1], "seat_tier": tiers[3],
             "current_plan": next((p for k, p in TIER if k in s), "unknown")}
        if a["subscription_created"]:
            a["subscription_note"] = "start of the current subscription, not a plan history"
        return {k: v for k, v in a.items() if v}
    return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--machine", default="machine", help="a generic label: laptop, devbox, work...")
    ap.add_argument("--out")
    ap.add_argument("--extra-dir", action="append", default=[])
    ap.add_argument("--git-root", action="append", default=[])
    a = ap.parse_args()
    roots = [H("~/.claude")]
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        roots.append(H(os.environ["CLAUDE_CONFIG_DIR"]))
    roots = list(dict.fromkeys(os.path.realpath(r) for r in roots))
    for i, r in enumerate(roots + [H(x) for x in a.extra_dir]):
        scan_claude(r, "" if i == 0 else f" (dir {i + 1})")
    try:
        cleanup = json.load(open(os.path.join(roots[0], "settings.json"), encoding="utf-8")).get("cleanupPeriodDays")
    except (OSError, ValueError, AttributeError):
        cleanup = None
    covered = scan_t3(H("~/.t3"))
    scan_codex(H(os.environ.get("CODEX_HOME") or "~/.codex"))
    scan_apps()
    acc = account([H("~/.claude.json")] + [os.path.join(r, ".claude.json") for r in roots[1:]])
    srcs = [s for s in SOURCES if s.n]
    months = collections.defaultdict(dict)
    for s in srcs:
        if s.kind != "metadata":
            for m, n in s.months.items():
                months[m][s.name] = n
    tokm = sorted({m for s in srcs if s.kind == "tokens" for m in s.months})
    local_first = min((s.first for s in srcs if s.kind != "metadata"), default=None)
    out = {"machine": a.machine, "scanned": dt.date.today().isoformat(), "account": acc,
           "claude_code_cleanup_period_days": cleanup or 30, "cleanup_is_default": cleanup is None,
           "sources": [{"name": s.name, "kind": s.kind, "first": s.first.date().isoformat(), "last": s.last.date().isoformat(),
                        "count": s.n, "unit": s.unit} for s in srcs],
           "t3_usage_covered_since": covered, "activity_by_month": dict(sorted(months.items())), "token_months": tokm,
           "first_seen": first_seen(a.git_root) if a.git_root else {},
           "earliest_local_trace": local_first.date().isoformat() if local_first else None}
    out["earliest_evidence"] = min(filter(None, [out["earliest_local_trace"], acc.get("claude_code_first_token")]), default=None)
    path = a.out or f"retention-{a.machine}.json"
    json.dump(out, open(path, "w", encoding="utf-8"), indent=1)

    print(f"account: created {acc.get('account_created', '?')}, first Claude Code token {acc.get('claude_code_first_token', '?')}, "
          f"current plan {acc.get('current_plan', '?')}" + (f", subscription since {acc['subscription_created']} (not a plan history)"
                                                            if acc.get("subscription_created") else ""))
    print(f"Claude Code keeps transcripts {out['claude_code_cleanup_period_days']} days here"
          + (" (default): set cleanupPeriodDays to keep more" if cleanup is None else ""))
    for s in out["sources"]:
        print(f"  {s['kind']:8} {s['name']:34} {s['first']} -> {s['last']}  {s['count']} {s['unit']}")
    for k, v in out["first_seen"].items():
        if k != "note":
            print(f"  first seen: {k} {v} (a date only, never a usage weight)")
    if months:
        m0 = min(months)
        if acc.get("account_created") and acc["account_created"][:7] < m0:
            m0 = acc["account_created"][:7]
        y, m = int(m0[:4]), int(m0[5:])
        today = dt.date.today()
        print("timeline (tokens / activity only / nothing):")
        while (y, m) <= (today.year, today.month):
            k = f"{y}-{m:02d}"
            what = "tokens" if k in tokm else "activity only" if k in months else "nothing"
            print(f"  {k}  {what:13} " + ", ".join(f"{n} {c}" for n, c in sorted(months.get(k, {}).items())))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    print(f"earliest local trace {out['earliest_local_trace']}, earliest evidence {out['earliest_evidence']} -> {path}")


if __name__ == "__main__":
    main()
