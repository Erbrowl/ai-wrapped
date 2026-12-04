#!/usr/bin/env python3
"""Count claude.ai / Claude app conversations from a data export (Settings, Privacy, Export data: a zip with
conversations.json arrives by e-mail). Counts and dates only; no tokens (the export has none).
UNTESTED on a real export: the expected format is a list of conversations with uuid, name, created_at,
chat_messages[{sender: human|assistant, created_at}]. Run --inspect first to check the structure.

Usage: python3 claude_export_stats.py export.zip|conversations.json --inspect
       python3 claude_export_stats.py export.zip|conversations.json [--year 2026] [--out chat-stats.json] [--first-chat-out first-chat.txt]

--inspect prints keys, types and list lengths only, never values.
The title of the first conversation of the year goes only to --first-chat-out ("YYYY-MM-DD|title"), for the
user to read and approve before passing it to compute_stats.py --first-chat.
"""
import argparse, collections, datetime as dt, json, sys, zipfile


def load(path):
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            name = next((n for n in z.namelist() if n.split("/")[-1] == "conversations.json"), None)
            if not name:
                sys.exit("no conversations.json in the zip")
            return json.loads(z.read(name))
    return json.load(open(path, encoding="utf-8"))


def shape(x, depth=0, key="root"):
    pad = "  " * depth
    if isinstance(x, dict):
        print(f"{pad}{key}: object, keys {sorted(x)}")
        for k in sorted(x):
            if depth < 4:
                shape(x[k], depth + 1, k)
    elif isinstance(x, list):
        kinds = sorted({type(v).__name__ for v in x})
        print(f"{pad}{key}: list of {len(x)} ({', '.join(kinds)})")
        merged = {}
        for v in x[:200]:
            if isinstance(v, dict):
                for k, vv in v.items():
                    merged.setdefault(k, vv)
        if merged and depth < 4:
            shape(merged, depth + 1, "[items]")
    else:
        print(f"{pad}{key}: {type(x).__name__}")


def ts(s):
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--inspect", action="store_true")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--out", default="chat-stats.json")
    ap.add_argument("--first-chat-out", default="first-chat.txt")
    a = ap.parse_args()
    data = load(a.export)
    if a.inspect:
        return shape(data)
    convs = data if isinstance(data, list) else None
    first = convs[0] if convs and isinstance(convs[0], dict) else {}
    msgs = first.get("chat_messages")
    m0 = msgs[0] if isinstance(msgs, list) and msgs and isinstance(msgs[0], dict) else {}
    if not ({"created_at", "chat_messages"} <= set(first) and {"sender", "created_at"} <= set(m0)):
        sys.exit("unexpected export format. Found: top level " + type(data).__name__
                 + (f", conversation keys {sorted(first)}" if first else "")
                 + (f", message keys {sorted(m0)}" if m0 else "") + ". Run --inspect and adapt the script.")
    n_conv, human, assistant = 0, 0, 0
    days, months, hours = collections.Counter(), collections.Counter(), [0] * 24
    longest, firstc = None, None
    for c in convs:
        ms = [m for m in c.get("chat_messages") or [] if m.get("created_at") and ts(m["created_at"]).year == a.year]
        if not ms:
            continue
        n_conv += 1
        start = ts(c.get("created_at") or ms[0]["created_at"])
        if not firstc or start < firstc[0]:
            firstc = (start, c.get("name") or "")
        if not longest or len(ms) > longest[0]:
            longest = (len(ms), start.date().isoformat())
        for m in ms:
            t = ts(m["created_at"])
            if m.get("sender") == "human":
                human += 1; hours[t.hour] += 1; days[t.date().isoformat()] += 1; months[t.strftime("%Y-%m")] += 1
            elif m.get("sender") == "assistant":
                assistant += 1
    if not n_conv:
        sys.exit(f"no conversation in {a.year}")
    busiest = max(days.items(), key=lambda kv: kv[1], default=(None, 0))
    out = {"year": a.year, "conversations": n_conv, "human_messages": human, "assistant_messages": assistant,
           "active_days": len(days), "by_month": dict(sorted(months.items())), "by_hour": hours,
           "busiest_day": {"date": busiest[0], "messages": busiest[1]},
           "longest_conversation": {"messages": longest[0], "date": longest[1]}}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "by_hour"}, indent=1))
    if firstc:
        open(a.first_chat_out, "w", encoding="utf-8").write(f"{firstc[0].date().isoformat()}|{firstc[1]}\n")
        print(f"first conversation of {a.year}: {firstc[0].date().isoformat()}, title written to {a.first_chat_out} (not shown here)")


if __name__ == "__main__":
    main()
