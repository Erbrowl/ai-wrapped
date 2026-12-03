#!/usr/bin/env python3
"""Collect one person's commits for a year from local git repositories.

Usage:
  python3 collect_git.py --root ~/code --root ~/work --author me@mail.com --author "Mon Nom" \
      --year 2026 --out git.json

- --root: a folder to scan (repos found up to 4 levels deep, bare repos included). Repeatable.
- --repo: one repository path to add explicitly. Repeatable.
- --author: substring matched against author name or email, case-insensitive. Repeatable.
  Defaults to `git config --global user.email` and `user.name`.
  Add "Claude" if commits were made by the Claude GitHub app under your repos.
- --no-lines: skip line counts (faster on huge repos).
Output: a JSON list of commits {repo, hash, date, author, subject, coauthors, add, del}.
Subjects stay local: compute_stats.py only uses their conventional-commit prefix.
"""
import argparse, json, os, re, subprocess, sys

SKIP = {"node_modules", ".venv", "venv", "__pycache__", "target", "dist", "build", ".cache"}


def is_bare(p):
    return all(os.path.exists(os.path.join(p, x)) for x in ("HEAD", "objects", "refs"))


def find_repos(root, depth=4):
    root = os.path.abspath(os.path.expanduser(root))
    out = []
    for dp, dn, fn in os.walk(root):
        level = dp[len(root):].count(os.sep)
        if ".git" in dn or ".git" in fn:
            out.append(dp)
            dn[:] = []
            continue
        if dp.endswith(".git") and is_bare(dp):
            out.append(dp)
            dn[:] = []
            continue
        dn[:] = [d for d in dn if d not in SKIP and not d.startswith(".")] if level < depth else []
    return out


def git(args, cwd):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def repo_name(path):
    n = os.path.basename(os.path.normpath(path))
    return n[:-4] if n.endswith(".git") else n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", action="append", default=[])
    ap.add_argument("--repo", action="append", default=[])
    ap.add_argument("--author", action="append", default=[])
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--no-lines", action="store_true")
    ap.add_argument("--out", default="git.json")
    a = ap.parse_args()
    import datetime
    year = a.year or datetime.date.today().year
    authors = [x.lower() for x in a.author]
    if not authors:
        for k in ("user.email", "user.name"):
            v = subprocess.run(["git", "config", "--global", k], capture_output=True, text=True).stdout.strip()
            if v:
                authors.append(v.lower())
    if not authors:
        sys.exit("No author given and no global git identity found: pass --author.")
    repos = [os.path.abspath(os.path.expanduser(r)) for r in a.repo]
    for r in a.root:
        repos += find_repos(r)
    repos = sorted(set(repos))
    if not repos:
        sys.exit("No git repository found.")
    fmt = "%x1e%H%x1f%aI%x1f%an%x1f%ae%x1f%s%x1f%b%x1f"
    seen, commits = set(), []
    for rp in repos:
        args = ["log", "--all", "--regexp-ignore-case", f"--since={year}-01-01T00:00:00", f"--until={year + 1}-01-01T00:00:00", f"--format={fmt}"]
        args += [f"--author={re.escape(x)}" for x in authors]
        if not a.no_lines:
            args.append("--numstat")
        out = git(args, rp)
        n = 0
        for rec in out.split("\x1e"):
            if not rec.strip():
                continue
            f = rec.split("\x1f")
            if len(f) < 7:
                continue
            h, date, an, ae, subj, body, rest = f[0].strip(), f[1], f[2], f[3], f[4], f[5], f[6]
            who = f"{an} <{ae}>".lower()
            if h in seen or not any(x in who for x in authors):
                continue
            seen.add(h)
            add = dele = 0
            for line in rest.splitlines():
                p = line.split("\t")
                if len(p) == 3 and p[0].isdigit() and p[1].isdigit():
                    add += int(p[0]); dele += int(p[1])
            co = [c.strip() for c in re.findall(r"^Co-authored-by:\s*([^<\n]+)", body, re.I | re.M)]
            commits.append({"repo": repo_name(rp), "hash": h, "date": date, "author": an,
                            "subject": subj, "coauthors": co, "add": add, "del": dele})
            n += 1
        print(f"{repo_name(rp)}: {n} commits", file=sys.stderr)
    json.dump(commits, open(a.out, "w"), ensure_ascii=False)
    print(f"{len(commits)} commits from {len(repos)} repositories -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
