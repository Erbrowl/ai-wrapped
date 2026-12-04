#!/usr/bin/env python3
"""Check and unpack the zips made on other machines, by an agent from the machine_kit.py prompt or by its --command.

Usage: python3 -I import_machine.py ai-wrapped-pc.zip [ai-wrapped-laptop.zip ...] --work ~/ai-wrapped-2026
       python3 import_machine.py --selftest

Each zip is checked before anything is written: flat entry names only (no folder, no absolute path, no
..), JSON files only, each under 64 MB, named KIND-MACHINE[-N].json after the machine of its manifest.json,
and each file against the schema of its kind: expected keys only, counts as non-negative numbers, dates as
ISO dates, short labels where the schema has strings (longer text only in git commit subjects). A valid
zip goes to WORK/machine-NAME/ (replacing a previous import of that machine); an invalid one is rejected
whole, with a message to paste back to the agent that made it. A zip made by an agent gets a note: its
counts may differ slightly from those of the collectors.
Prints, per machine, the steps that ran and the files, then the flags to pass to compute_stats.py and
estimate.py for every machine imported so far.

Double counting warnings: two logs files sharing most of their session files (the same .claude folder read
twice, e.g. from WSL through /mnt/c and from Windows), and usage kept with --force next to T3 usage of the
same machine.
"""
import argparse, datetime as dt, glob, json, math, os, re, sys, zipfile

MAX = 64 << 20
FLAGS = (("usage-", "--usage"), ("codex-logs-", "--logs"), ("logs-", "--logs"), ("t3-stats-", "--t3"), ("git-", "--git"),
         ("retention-", "--retention"))

# Schemas, restating the collectors' outputs. Atoms: "int" and "num" (>= 0), "bool", "date" (YYYY-MM-DD),
# "month", "time" (ISO date-time), "hash", "label" (short, no slash), "name" (short, inner slash allowed: models,
# IANA zones), "text" (git subject). A set: allowed values. A dict: exact keys, "?key" optional. A list: fixed
# positions. ("null", s): s or null. ("list", s, n): items of s, exactly n if n. ("map", key, value).
N = lambda s: ("null", s)
L = lambda s, n=None: ("list", s, n)
MAP = lambda k, v: ("map", k, v)
FOUR = {"inputTokens": "int", "outputTokens": "int", "cacheCreationTokens": "int", "cacheReadTokens": "int", "totalTokens": "int"}
USAGE = {"daily": L(dict(FOUR, date="date", totalCost="num", modelsUsed=L("name"),
                         modelBreakdowns=L(dict(FOUR, modelName="name", cost="num")), metadata={"agents": L({"claude", "codex"})}))}
BUSIEST = [N("date"), "int"]
SCHEMAS = {
    "logs": {"sessions": "int", "prompts": "int", "replies": "int", "start": N("date"), "end": N("date"), "active_days": "int",
             "tools": MAP("label", "int"), "tool_calls": "int", "files_edited": "int", "models": MAP("name", "int"),
             "longest_session_h": "num", "longest_session_date": N("date"), "prompt_hours": L("int", 24),
             "busiest_prompt_day": BUSIEST, "t3_covered": "bool"},
    "codex-logs": {"sessions": "int", "prompts": "int", "start": N("date"), "end": N("date"), "active_days": "int",
                   "prompt_hours": L("int", 24), "busiest_prompt_day": BUSIEST},
    "usage-claude": USAGE, "usage-codex": USAGE,
    "t3-stats": {"period": {"start": N("date"), "end": "date"}, "activity_since": N("date"), "threads_user": "int",
                 "threads_subagent": "int", "projects": "int", "prompts": "int", "assistant_messages": "int", "runs": "int",
                 "run_hours_total": "num", "longest_run": N({"minutes": "num", "date": "date"}), "tool_calls": MAP("label", "int"),
                 "tool_failures": "int", "files_changed_distinct": "int", "pull_requests": "int",
                 "longest_thread": N({"items": "int", "date": "date"}),
                 "longest_work_streak_hours": N({"hours": "num", "date": "date", "rule": {"continuous activity with pauses under 30 min"}}),
                 "prompts_by_day": MAP("date", "int"), "prompts_by_hour": L("int", 24), "prompts_by_weekday": L("int", 7),
                 "?usage": {"start": "date", "end": "date", "sessions": "int", "total_tokens": "int", "output_tokens": "int",
                            "cache_read_tokens": "int", "by_model": MAP("name", "int"), "by_day": MAP("date", "int")}},
    "retention": {"machine": "label", "scanned": "date",
                  "account": {"?claude_code_first_token": "date", "?first_start_on_this_machine": "date", "?account_created": "date",
                              "?subscription_created": "date", "?billing_type": "label", "?organization_type": "label",
                              "?rate_limit_tier": "label", "?seat_tier": "label",
                              "?current_plan": {"pro", "max5x", "max20x", "team", "enterprise", "unknown"},
                              "?subscription_note": {"start of the current subscription, not a plan history"}},
                  "claude_code_cleanup_period_days": "int", "cleanup_is_default": "bool",
                  "sources": L({"name": "label", "kind": {"tokens", "activity", "metadata"}, "first": "date", "last": "date",
                                "count": "int", "unit": "label"}),
                  "t3_usage_covered_since": MAP("label", "date"), "activity_by_month": MAP("month", MAP("label", "int")),
                  "token_months": L("month"),
                  "first_seen": {"?claude_coauthor_trailer": "date", "?claude_github_app_commit": "date", "?t3_checkpoint_ref": "date",
                                 "?note": {"first seen only, never a usage weight"}},
                  "earliest_local_trace": N("date"), "earliest_evidence": N("date")},
    "git": L({"repo": "label", "hash": "hash", "date": "time", "author": "label", "subject": "text", "coauthors": L("label"),
              "add": "int", "del": "int"}),
}
MANIFEST = {"generator": "label", "machine": "label", "?os": "label", "?python": "label", "?agent": "label", "?runtime": "label",
            "?year": "int", "?tz": N("name"), "?tz_applied": "bool", "?utc_offset": "label", "?force": "bool",
            "?steps": L({"step": "label", "status": {"ok", "failed", "skipped"}, "?seconds": "num", "?error": "label"}),
            "?files": L("label"), "?claude_dirs": MAP("label", L("hash"))}
NAME = re.compile(r"(%s)-(.+?)(-\d+)?\.json" % "|".join(sorted(SCHEMAS, key=len, reverse=True)))


def short(v, n, slash):
    return isinstance(v, str) and 0 < len(v) <= n and v.isprintable() and "\\" not in v and not v.startswith(("/", "~")) \
        and not re.match(r"[A-Za-z]:", v) and (slash or "/" not in v)


def parses(f, v):
    try:
        f(v)
        return True
    except (TypeError, ValueError):
        return False


ATOMS = {
    "int": lambda v: type(v) is int and v >= 0,
    "num": lambda v: type(v) in (int, float) and math.isfinite(v) and v >= 0,
    "bool": lambda v: type(v) is bool,
    "date": lambda v: isinstance(v, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", v) and parses(dt.date.fromisoformat, v),
    "month": lambda v: isinstance(v, str) and re.fullmatch(r"\d{4}-\d\d", v) and parses(dt.date.fromisoformat, v + "-01"),
    "time": lambda v: isinstance(v, str) and len(v) <= 40 and re.match(r"\d{4}-\d\d-\d\dT", v)
    and parses(dt.datetime.fromisoformat, v.replace("Z", "+00:00")),
    "hash": lambda v: isinstance(v, str) and re.fullmatch(r"[0-9a-f]{7,64}", v),
    "label": lambda v: short(v, 100, False),
    "name": lambda v: short(v, 100, True),
    "text": lambda v: short(v, 500, True),
}
WHAT = {"int": "an integer >= 0", "num": "a number >= 0", "date": "a date YYYY-MM-DD", "month": "a month YYYY-MM",
        "time": "an ISO date-time", "hash": "a hex hash", "label": "a short label (100 characters, no path, no slash)",
        "name": "a short name (100 characters, no path)", "text": "one line of 500 characters at most, no path", "bool": "true or false"}


def check(v, s, at):
    """Raises ValueError naming the first value under path `at` that does not fit schema s."""
    def bad(what):
        shown = json.dumps(v)
        raise ValueError(f"{at}: expected {what}, got {shown[:60] + '...' if len(shown) > 60 else shown}")
    if isinstance(s, str):
        if not ATOMS[s](v):
            bad(WHAT[s])
    elif isinstance(s, set):
        if v not in s:
            bad("one of " + ", ".join(sorted(map(json.dumps, s))))
    elif isinstance(s, dict):
        if not isinstance(v, dict):
            bad("an object")
        keys = {k.lstrip("?"): k for k in s}
        for k in v:
            if k not in keys:
                raise ValueError(f"{at}: unexpected key {json.dumps(k)[:60]}, allowed: {', '.join(keys)}")
        for k, sk in keys.items():
            if k in v:
                check(v[k], s[sk], f"{at}.{k}")
            elif not sk.startswith("?"):
                raise ValueError(f"{at}: missing key {k}")
    elif isinstance(s, list):
        if not isinstance(v, list) or len(v) != len(s):
            bad(f"a list of {len(s)} items")
        for i, (x, sx) in enumerate(zip(v, s)):
            check(x, sx, f"{at}[{i}]")
    elif s[0] == "null":
        if v is not None:
            check(v, s[1], at)
    elif s[0] == "list":
        if not isinstance(v, list) or s[2] is not None and len(v) != s[2]:
            bad("a list" + (f" of {s[2]} items" if s[2] else ""))
        for i, x in enumerate(v):
            check(x, s[1], f"{at}[{i}]")
    else:  # map
        if not isinstance(v, dict):
            bad("an object")
        for k, x in v.items():
            check(k, s[1], f"{at} key")
            check(x, s[2], f"{at}.{k}")


def load(path):
    """-> (manifest, {name: bytes}) or raises ValueError."""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if len(infos) > 64:
            raise ValueError("too many entries")
        for i in infos:
            if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*\.json", i.filename) or i.file_size > MAX:
                raise ValueError(f"unexpected entry {i.filename[:80]!r} ({i.file_size} bytes): flat JSON entries only, no folder")
        files = {i.filename: z.read(i) for i in infos}  # reads at most the declared size, CRC checked
    try:
        man = json.loads(files.pop("manifest.json"))
    except (KeyError, ValueError):
        raise ValueError("no valid manifest.json")
    check(man, MANIFEST, "manifest.json")
    m = man["machine"]
    if not re.fullmatch(r"[a-z0-9-]+", m):
        raise ValueError("manifest.json: machine must hold lowercase letters, digits and dashes only")
    for n, b in files.items():
        k = NAME.fullmatch(n)
        if not k or k[2] != m:
            raise ValueError(f"{n} is not named KIND-{m}.json, KIND one of {', '.join(SCHEMAS)}")
        try:
            data = json.loads(b)
        except ValueError as e:
            raise ValueError(f"{n}: not valid JSON ({e})")
        check(data, SCHEMAS[k[1]], n)
    return man, files


def selftest():
    import io, tempfile
    day = {"date": "2026-11-02", "inputTokens": 1, "outputTokens": 2, "cacheCreationTokens": 0, "cacheReadTokens": 3, "totalTokens": 6,
           "totalCost": 0, "modelsUsed": ["m"], "metadata": {"agents": ["codex"]},
           "modelBreakdowns": [{"modelName": "m", "inputTokens": 1, "outputTokens": 2, "cacheCreationTokens": 0, "cacheReadTokens": 3,
                                "totalTokens": 6, "cost": 0}]}
    logs = {"sessions": 1, "prompts": 2, "start": "2026-11-02", "end": "2026-11-02", "active_days": 1, "prompt_hours": [0] * 23 + [2],
            "busiest_prompt_day": ["2026-11-02", 2]}
    good = {"manifest.json": {"generator": "agent from the ai-wrapped prompt 0", "machine": "pc", "tz": "Europe/Paris"},
            "codex-logs-pc.json": logs, "usage-codex-pc.json": {"daily": [day]}}

    def run(files):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as zf:
            for n, v in files.items():
                zf.writestr(n, json.dumps(v))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.zip")
            open(p, "wb").write(b.getvalue())
            return load(p)

    assert run(good)[0]["machine"] == "pc"
    rejects = {
        "unknown key with a long string": {"codex-logs-pc.json": dict(logs, note="x" * 300)},
        "negative count": {"codex-logs-pc.json": dict(logs, prompts=-1)},
        "file of another machine": {"codex-logs-laptop.json": logs},
        "unknown kind": {"notes-pc.json": logs},
        "path entry": {"x/logs-pc.json": logs},
        "bad date": {"codex-logs-pc.json": dict(logs, start="2026-13-01")},
        "path value": {"usage-codex-pc.json": {"daily": [dict(day, modelsUsed=["/home/me/x"])]}},
        "23 hours": {"codex-logs-pc.json": dict(logs, prompt_hours=[1] * 23)},
        "bool as count": {"codex-logs-pc.json": dict(logs, sessions=True)},
    }
    for what, extra in rejects.items():
        try:
            run(dict(good, **extra))
        except ValueError as e:
            print(f"rejected as expected ({what}): {e}")
            continue
        raise AssertionError(f"accepted: {what}")
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("zips", nargs="*")
    ap.add_argument("--work")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.zips or not a.work:
        ap.error("give the zips and --work")
    work = os.path.abspath(os.path.expanduser(a.work))
    done, bad = set(), 0
    for p in a.zips:
        try:
            man, files = load(p)
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            print(f"REJECTED {os.path.basename(p)}: {e}. If an agent made it from the ai-wrapped prompt, paste this line to "
                  "that agent: it fixes the file and writes the zip again.", file=sys.stderr); bad += 1
            continue
        m = man["machine"]
        if m in done:
            print(f"REJECTED {p}: machine {m} already imported from another zip; collect it again there with another label",
                  file=sys.stderr); bad += 1
            continue
        done.add(m)
        d = os.path.join(work, "machine-" + m)
        os.makedirs(d, exist_ok=True)
        for f in glob.glob(os.path.join(d, "*.json")):
            os.remove(f)
        for n, b in files.items():
            open(os.path.join(d, n), "wb").write(b)
        json.dump(man, open(os.path.join(d, "manifest.json"), "w"), indent=1)
        print(f"{m}: {man.get('os')}, {man.get('runtime') or 'Python %s' % man.get('python')}, year {man.get('year')}, "
              f"time zone {man.get('tz') if man.get('tz_applied') else 'of that machine'} ({man.get('utc_offset')}), {man.get('generator')}")
        if "agent" in man["generator"]:
            print("  note: made by an agent from the prompt, not by the collectors: counts may differ slightly from theirs")
        for s in man.get("steps") or []:
            print(f"  {s.get('status'):7} {s.get('step')}" + (f" ({s['error']})" if s.get("error") else ""))
        print("  files: " + (", ".join(sorted(files)) or "none"))

    mans = {}
    for f in sorted(glob.glob(os.path.join(work, "machine-*", "manifest.json"))):
        man = json.load(open(f))
        mans[man["machine"]] = (os.path.dirname(f), man)
    logs = [(f"{m}/{n}", set(h)) for m, (_, man) in mans.items() for n, h in (man.get("claude_dirs") or {}).items()]
    for i, (n1, h1) in enumerate(logs):
        for n2, h2 in logs[i + 1:]:
            share = len(h1 & h2) / (min(len(h1), len(h2)) or 1)
            if share >= .5:
                print(f"WARNING double counting: {n1} and {n2} share {share:.0%} of their session files, the same .claude "
                      "folder read twice: keep the logs and usage files of only one of them", file=sys.stderr)
    for m, (d, man) in mans.items():
        t3 = glob.glob(os.path.join(d, "t3-stats-*.json"))
        if man.get("force") and t3 and json.load(open(t3[0])).get("usage") and glob.glob(os.path.join(d, "usage-*.json")):
            print(f"WARNING double counting: {m} was collected with --force and has T3 usage: its usage-*.json files repeat "
                  "the days T3 counts; pass only its t3-stats file for usage", file=sys.stderr)
    flags = []
    for m, (d, _) in mans.items():
        for f in sorted(os.listdir(d)):
            flag = next((fl for pre, fl in FLAGS if f.startswith(pre)), None)
            if flag:
                flags.append((flag, os.path.join(d, f)))
    if flags:
        print(f"\nmachines imported in {work}: {', '.join(mans)}")
        print("compute_stats.py: " + " ".join(f"{fl} {f}" for fl, f in flags if fl != "--retention"))
        print("estimate.py: " + " ".join(f"{fl} {f}" for fl, f in flags if fl == "--retention"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
