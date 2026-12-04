#!/usr/bin/env python3
"""Check and unpack the zips made by the machine_kit.py runner on other machines.

Usage: python3 -I import_machine.py ai-wrapped-pc.zip [ai-wrapped-laptop.zip ...] --work ~/ai-wrapped-2026

Each zip is checked before anything is written: flat entry names only (no folder, no absolute path, no
..), JSON files only, named after the machine of its manifest.json, each under 64 MB. A valid zip goes to
WORK/machine-NAME/ (replacing a previous import of that machine); an invalid one is rejected whole.
Prints, per machine, the steps that ran and the files, then the flags to pass to compute_stats.py and
estimate.py for every machine imported so far.

Double counting warnings: two logs files sharing most of their session files (the same .claude folder read
twice, e.g. from WSL through /mnt/c and from Windows), and usage kept with --force next to T3 usage of the
same machine.
"""
import argparse, glob, json, os, re, sys, zipfile

MAX = 64 << 20
FLAGS = (("usage-", "--usage"), ("codex-logs-", "--logs"), ("logs-", "--logs"), ("t3-stats-", "--t3"), ("git-", "--git"),
         ("retention-", "--retention"))


def load(path):
    """-> (manifest, {name: bytes}) or raises ValueError."""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if len(infos) > 64:
            raise ValueError("too many entries")
        for i in infos:
            if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*\.json", i.filename) or i.file_size > MAX:
                raise ValueError(f"unexpected entry {i.filename!r} ({i.file_size} bytes)")
        files = {i.filename: z.read(i) for i in infos}  # reads at most the declared size, CRC checked
    man = json.loads(files.pop("manifest.json", b"null")) or {}
    m = man.get("machine") if isinstance(man, dict) else None
    if not isinstance(m, str) or not re.fullmatch(r"[a-z0-9-]+", m):
        raise ValueError("no valid manifest.json")
    for n, b in files.items():
        if not re.fullmatch(rf"[a-z0-9-]+-{m}(-\d+)?\.json", n):
            raise ValueError(f"{n} is not named after machine {m}")
        json.loads(b)
    return man, files


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("zips", nargs="+")
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    work = os.path.abspath(os.path.expanduser(a.work))
    done, bad = set(), 0
    for p in a.zips:
        try:
            man, files = load(p)
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            print(f"REJECTED {p}: {e}", file=sys.stderr); bad += 1
            continue
        m = man["machine"]
        if m in done:
            print(f"REJECTED {p}: machine {m} already imported from another zip; rerun the kit there with another --machine",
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
        print(f"{m}: {man.get('os')}, Python {man.get('python')}, year {man.get('year')}, "
              f"time zone {man.get('tz') if man.get('tz_applied') else 'of that machine'} ({man.get('utc_offset')}), {man.get('generator')}")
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
