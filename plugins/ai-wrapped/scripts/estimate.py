#!/usr/bin/env python3
"""Estimate the tokens of a whole window (12 rolling months, or a calendar year) from the measured days,
with a confidence index when extrapolated. Never projects beyond today.

Usage: python3 estimate.py stats.json [--plans plans.json] [--year 2026] [--allow-missing] [--lang en|fr] [--out estimate.json]
       python3 estimate.py stats.json --retention retention-laptop.json [--retention ...] --suggest-plans plans-suggested.json
       python3 estimate.py --selftest

--suggest-plans (with --retention, outputs of retention_scan.py) only prefills a plans table for the user to
confirm, then exits: months before the account was created -> none, months from the earliest measured data
on -> the current plan tier, others plan null, to be declared (including months before the first Claude Code
token: the plan quota is shared with claude.ai, so an extrapolated month stands for all Claude usage). It prints the evidence next to it. A null plan still counts as missing when passed with --plans.

stats.json: output of compute_stats.py (uses usage.by_day). plans.json: the subscription of each month,
{"2026-01": {"plan": "pro", "at_limit": true}, ...}, plans: none, free, pro, max5x, max20x, team, api.

- Measured span: first to last day with data; days inside it count as measured, even at zero.
  coverage = measured days / window days.
- No plans, or coverage >= 0.9: mode "measured", the total is the measured one, nothing is extrapolated.
- Otherwise every month of the window needs a plan (else refusal, or --allow-missing to skip those months).
  The reference rate is the measured daily mean under the plan of the measured months. Unmeasured days of
  a month are estimated as rate x days x ratio, with a reliability r:
    same plan as measured: ratio 1, r 0.7;
    other plan, limit hit: ratio = quota(plan) / quota(reference), r 0.5 (quotas: pro/team 1, max5x 5, max20x 20);
    other plan, limit not confirmed, or api: ratio = quota ratio x 0.5 (1 x 0.5 for api), r 0.25;
    none or free: 0 tokens, r 1.
  low/high = central x (1 -/+ (1 - r)).
- Extrapolated mode only: confidence = 100 x (coverage + sum(days_i / window days x r_i)), times span/30 when
  the span is under 30 days. >= 80 high, >= 50 medium, else low. A measured total has no confidence score.
"""
import argparse, collections, datetime as dt, json, sys

QUOTA = {"pro": 1, "team": 1, "max5x": 5, "max20x": 20}
PLANS = set(QUOTA) | {"none", "free", "api"}
R = {"same_plan": .7, "limit_confirmed": .5, "guess": .25, "none": 1}
TXT = {
    "en": {"high": "high", "medium": "medium", "low": "low", "measured": "Measured",
           "share": "{p} % of the window measured ({d} days)",
           "same_plan": "{n} days on the same plan, at the measured rate",
           "limit_confirmed": "{n} days on {plan}, limit hit: rate x {r:g} (quota ratio)",
           "guess": "{n} days on {plan}, limit not confirmed: rate x {r:g} (half the quota ratio, a guess)",
           "none": "{n} days without a subscription: 0 tokens",
           "free": "{n} days on the free plan: counted as 0 (tiny quota)",
           "team": "Team counted like Pro",
           "missing": "{n} days without a declared plan, not estimated",
           "short": "measured over {n} days only: confidence lowered",
           "note_measured": "Measured total: no extrapolation.",
           "note_extra": "Measured days kept as is; other months estimated from the declared plans."},
    "fr": {"high": "élevée", "medium": "moyenne", "low": "faible", "measured": "Mesuré",
           "share": "{p} % de la période mesurés ({d} jours)",
           "same_plan": "{n} jours sous le même abonnement, au rythme mesuré",
           "limit_confirmed": "{n} jours en {plan}, limite atteinte : rythme x {r:g} (rapport des quotas)",
           "guess": "{n} jours en {plan}, limite non confirmée : rythme x {r:g} (moitié du rapport des quotas, à l'estime)",
           "none": "{n} jours sans abonnement : 0 token",
           "free": "{n} jours en offre gratuite : comptés à 0 (quota minime)",
           "team": "Team compté comme Pro",
           "missing": "{n} jours sans abonnement déclaré, non estimés",
           "short": "mesuré sur {n} jours seulement : confiance réduite",
           "note_measured": "Total mesuré, sans extrapolation.",
           "note_extra": "Jours mesurés gardés tels quels ; autres mois estimés selon les abonnements déclarés."},
}


def days(a, b):
    while a <= b:
        yield a
        a += dt.timedelta(days=1)


def estimate(by_day, start, end, plans=None, allow_missing=False, lang="en"):
    """by_day: {iso date: tokens}. Raises SystemExit with a message when it refuses."""
    tx = TXT[lang]
    data = {dt.date.fromisoformat(k): v for k, v in by_day.items() if v}
    if not data:
        raise SystemExit("no measured usage (usage.by_day is empty): nothing to extrapolate from")
    m0, m1 = max(min(data), start), min(max(data), end)
    if m0 > m1:
        raise SystemExit("no measured usage inside the window")
    wdays = (end - start).days + 1
    span = (m1 - m0).days + 1
    measured = sum(v for d, v in data.items() if start <= d <= end)
    coverage = span / wdays
    label = f"{start.isoformat()} → {end.isoformat()}"
    out = {"label": label, "start": start.isoformat(), "end": end.isoformat(),
           "measured_start": m0.isoformat(), "measured_end": m1.isoformat(), "measured_tokens": measured,
           "coverage": round(coverage, 3)}
    reasons = [tx["share"].format(p=round(coverage * 100), d=span)]
    parts = [{"label": tx["measured"], "period": f"{m0.isoformat()} → {m1.isoformat()}", "tokens": measured, "measured": True}]
    total = low = high = measured
    weight = 0.0
    if plans and coverage < .9:
        mo = lambda d: d.strftime("%Y-%m")
        gaps = [d for d in days(start, end) if not m0 <= d <= m1]
        missing = sorted({mo(d) for d in days(start, end) if not (plans.get(mo(d)) or {}).get("plan")})
        bad = sorted({p["plan"] for p in plans.values() if p.get("plan") and p["plan"] not in PLANS})
        if bad:
            raise SystemExit(f"unknown plan(s) {bad}; use one of {sorted(PLANS)}")
        if missing and not allow_missing:
            raise SystemExit("no plan declared for " + ", ".join(missing) + " (declare every month of the window, or pass --allow-missing)")
        per_plan = collections.defaultdict(lambda: [0, 0])
        for d in days(m0, m1):
            p = (plans.get(mo(d)) or {}).get("plan")
            per_plan[p][0] += data.get(d, 0); per_plan[p][1] += 1
        rate_all = measured / span
        ref = max((p for p in per_plan if p), key=lambda p: per_plan[p][1], default=None)
        groups = []
        for d in gaps:
            pl = plans.get(mo(d)) or {}
            p = pl.get("plan")
            if not p:
                basis, ratio, rate = "missing", 0, 0
            elif p in ("none", "free"):
                basis, ratio, rate = "none", 0, 0
            elif p in per_plan:
                basis, ratio, rate = "same_plan", 1, per_plan[p][0] / per_plan[p][1]
            elif p in QUOTA and ref in QUOTA:
                q = QUOTA[p] / QUOTA[ref]
                basis, ratio, rate = ("limit_confirmed", q, rate_all) if pl.get("at_limit") is True else ("guess", q * .5, rate_all)
            else:
                basis, ratio, rate = "guess", .5, rate_all
            g = groups[-1] if groups else None
            if not g or (g["plan"], g["basis"]) != (p, basis) or (d - g["to"]).days != 1:
                g = {"plan": p, "basis": basis, "ratio": ratio, "from": d, "to": d, "n": 0, "tokens": 0.0}
                groups.append(g)
            g["to"] = d; g["n"] += 1; g["tokens"] += rate * ratio
        for g in groups:
            if g["basis"] == "missing":
                reasons.append(tx["missing"].format(n=g["n"]))
                continue
            r = R[g["basis"]]
            c = round(g["tokens"])
            total += c; low += round(c * r); high += round(c * (2 - r))
            weight += g["n"] / wdays * r
            key = "free" if g["plan"] == "free" else g["basis"]
            reasons.append(tx[key].format(n=g["n"], plan=g["plan"], r=round(g["ratio"], 2)))
            parts.append({"label": f"{g['plan']} ({g['basis']})", "period": f"{g['from'].isoformat()} → {g['to'].isoformat()}",
                          "tokens": c, "measured": False})
        if any(g["plan"] == "team" for g in groups):
            reasons.append(tx["team"])
        out["mode"] = "extrapolated"
    else:
        out["mode"] = "measured"
    out.update({"total_tokens": total, "low_tokens": low, "high_tokens": high, "parts": parts,
                "note": tx["note_extra" if out["mode"] == "extrapolated" else "note_measured"]})
    if out["mode"] == "extrapolated":
        score = 100 * (coverage + weight)
        if span < 30:
            score *= span / 30
            reasons.append(tx["short"].format(n=span))
        score = min(100, round(score))
        lv = "high" if score >= 80 else "medium" if score >= 50 else "low"
        out["confidence"] = {"score": score, "level": lv, "label": tx[lv], "reasons": reasons}
    return out


def suggest(retentions, by_day, start, end):
    """Prefilled plans for the user to confirm: none before the account existed, the current plan from the
    earliest measured month on, null (to declare) in between. The plan quota is shared by claude.ai, the apps
    and Claude Code, so months before the first Claude Code token are declared, not zeroed: heavy claude.ai
    use under the same plan burns the same quota."""
    accs = [r.get("account") or {} for r in retentions]
    first = min((x["account_created"] for x in accs if x.get("account_created")), default=None)
    cur = next((x["current_plan"] for x in accs if x.get("current_plan") in PLANS), None)
    measured = [k[:7] for k, v in by_day.items() if v] + [m for r in retentions for m in r.get("token_months") or []]
    m0 = min(measured, default=None)
    out = {}
    for m in sorted({d.strftime("%Y-%m") for d in days(start, end)}):
        if first and m < first[:7]:
            out[m] = {"plan": "none", "why": "before the Claude account was created"}
        elif cur and m0 and m >= m0:
            out[m] = {"plan": cur, "why": "measured data, current plan"}
        else:
            out[m] = {"plan": None, "why": "to declare"}
    return out


def selftest():
    D = dt.date
    full = {d.isoformat(): 100 for d in days(D(2026, 1, 1), D(2026, 12, 31))}
    e = estimate(full, D(2026, 1, 1), D(2026, 12, 31), {"2026-01": {"plan": "pro"}})
    assert e["mode"] == "measured" and "confidence" not in e, e
    for bad in ({}, {"2026-03-01": 0}):
        try:
            estimate(bad, D(2026, 1, 1), D(2026, 12, 31)); assert False, "no data must be refused"
        except SystemExit:
            pass
    half = {d.isoformat(): 100 for d in days(D(2026, 7, 1), D(2026, 12, 31))}
    allpro = {f"2026-{m:02d}": {"plan": "pro"} for m in range(1, 13)}
    e = estimate(half, D(2026, 1, 1), D(2026, 12, 31), allpro)
    assert e["mode"] == "extrapolated" and 50 < e["confidence"]["score"] < 90, e["confidence"]
    assert e["low_tokens"] < e["total_tokens"] < e["high_tokens"] and e["parts"][1]["label"] == "pro (same_plan)", e
    assert abs(e["total_tokens"] - 36500) < 100, e["total_tokens"]
    try:
        estimate(half, D(2026, 1, 1), D(2026, 12, 31), {k: v for k, v in allpro.items() if k != "2026-02"}); assert False
    except SystemExit as x:
        assert "2026-02" in str(x)
    mixed = dict(allpro, **{f"2026-{m:02d}": {"plan": "max5x"} for m in range(7, 13)})
    e = estimate(half, D(2026, 1, 1), D(2026, 12, 31), mixed)
    assert e["parts"][1]["label"] == "pro (guess)" and e["total_tokens"] < 18400 * 1.1, e
    # none: 0 tokens, full reliability
    early = dict(allpro, **{f"2026-{m:02d}": {"plan": "none"} for m in range(1, 4)})
    e = estimate(half, D(2026, 1, 1), D(2026, 12, 31), early)
    assert e["parts"][1]["label"] == "none (none)" and e["parts"][1]["tokens"] == 0, e["parts"]
    assert abs(e["total_tokens"] - (36500 - 9000)) < 100, e["total_tokens"]
    # suggest-plans from a retention file (invented dates)
    ret = {"account": {"account_created": "2026-03-14", "claude_code_first_token": "2026-05-02", "current_plan": "max5x"},
           "token_months": ["2026-06"]}
    s = suggest([ret], half, D(2026, 1, 1), D(2026, 12, 31))
    assert [s[f"2026-{m:02d}"]["plan"] for m in range(1, 13)] == ["none", "none", None, None, None] + ["max5x"] * 7, s
    try:
        estimate(half, D(2026, 1, 1), D(2026, 12, 31), s); assert False, "null plans must be refused"
    except SystemExit as x:
        assert "2026-03" in str(x)
    assert all(v["plan"] is None for v in suggest([{"account": {"current_plan": "enterprise"}}], {}, D(2026, 1, 1), D(2026, 2, 1)).values())
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stats", nargs="?")
    ap.add_argument("--plans")
    ap.add_argument("--year", type=int, help="calendar year instead of the 12 rolling months")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--lang", choices=["en", "fr"], default="en")
    ap.add_argument("--out", default="estimate.json")
    ap.add_argument("--retention", action="append", default=[], help="retention-MACHINE.json from retention_scan.py")
    ap.add_argument("--suggest-plans", metavar="OUT", help="write a prefilled plans table to confirm, then exit")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.stats:
        ap.error("stats.json is required")
    today = dt.date.today()
    if a.year:
        start, end = dt.date(a.year, 1, 1), min(dt.date(a.year, 12, 31), today)
    else:
        start, end = today - dt.timedelta(days=364), today
    st = json.load(open(a.stats))
    by_day = (st.get("usage") or {}).get("by_day") or {}
    if a.suggest_plans:
        rets = [json.load(open(f)) for f in a.retention]
        accs = [r.get("account") or {} for r in rets]
        first = lambda k: min((x[k] for x in accs if x.get(k)), default=None)
        ev = {"claude_code_first_token": first("claude_code_first_token"),
              "current_plan": next((x["current_plan"] for x in accs if x.get("current_plan")), None),
              "account_created": first("account_created"), "subscription_created": first("subscription_created"),
              "earliest_local_trace": min((r["earliest_local_trace"] for r in rets if r.get("earliest_local_trace")), default=None),
              "earliest_measured_day": min((k for k, v in by_day.items() if v), default=None),
              "first_commit_of_the_year": ((st.get("git") or {}).get("first") or {}).get("date")}
        s = suggest(rets, by_day, start, end)
        json.dump(s, open(a.suggest_plans, "w"), indent=1)
        print("evidence:", json.dumps(ev, ensure_ascii=False))
        for m, v in s.items():
            print(f"  {m}  {v['plan'] or '?':7} {v['why']}")
        print(f"-> {a.suggest_plans} (a suggestion: every month must be confirmed or edited by the user)")
        return
    e = estimate(by_day, start, end, json.load(open(a.plans)) if a.plans else None, a.allow_missing, a.lang)
    json.dump(e, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(e, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
