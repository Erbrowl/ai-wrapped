#!/usr/bin/env python3
"""Collect one person's commits for a year from local git repositories.

Usage:
  python3 collect_git.py --root ~/code --root ~/work --author me@mail.com --author "Mon Nom" \
      --year 2026 --out git.json
  python3 collect_git.py --root ~/code --year 2026 --list-authors
  python3 collect_git.py --root ~/code --github ~/ai-wrapped-2026/github --author me@mail.com --year 2026 --out git.json

- --root: a folder to scan (repos found up to 4 levels deep, bare repos included). Repeatable.
- --repo: one repository path to add explicitly. Repeatable.
- --author: substring matched against author name or email, case-insensitive. Repeatable.
  Defaults to `git config --global user.email` and `user.name`.
  Commits of the Claude GitHub app (author noreply@anthropic.com) are only included when the user asks
  for them: then pass --author noreply@anthropic.com.
- --list-authors: print the most frequent authors of the year over the scanned repos, with counts, for the
  user to pick their identities. Terminal only: nothing is written. Exits after.
- --github DIR: list your GitHub repositories with `gh repo list`, bare-clone into DIR those not found
  locally and pushed during the year (empty ones skipped), then scan them too. Forks are listed, not cloned.
- --no-lines: skip line counts (faster on huge repos).
T3 Code checkpoint refs (refs/t3/) are left out of the scan.
Both modes print the UTC offsets of the commits found, a hint for the user's time zone.
Output: a JSON list of commits {repo, hash, date, author, subject, coauthors, add, del}.
Subjects stay local: compute_stats.py only uses their conventional-commit prefix.
"""
import argparse, collections, json, os, re, subprocess, sys

SKIP = {"node_modules", ".venv", "venv", "__pycache__", "target", "dist", "build", ".cache"}
ALL = ["--exclude=refs/t3/*", "--all"]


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


def github_clone(dest, local, year):
    r = subprocess.run(["gh", "repo", "list", "--limit", "1000", "--json", "name,nameWithOwner,isFork,isEmpty,pushedAt"],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("gh repo list failed: " + r.stderr.strip())
    os.makedirs(dest, exist_ok=True)
    forks = []
    for x in json.loads(r.stdout):
        if x["isEmpty"] or x["name"] in local or (x.get("pushedAt") or "") < f"{year}":
            continue
        if x["isFork"]:
            forks.append(x["nameWithOwner"])
            continue
        path = os.path.join(dest, x["name"] + ".git")
        if not os.path.exists(path):
            print(f"cloning {x['nameWithOwner']} (bare)", file=sys.stderr)
            subprocess.run(["gh", "repo", "clone", x["nameWithOwner"], path, "--", "--bare", "--quiet"])
    if forks:
        print(f"forks not cloned ({len(forks)}): {', '.join(forks)}. If you committed to one, "
              f"`gh repo clone OWNER/NAME {dest}/NAME.git -- --bare` (a big upstream is slow).", file=sys.stderr)
    return find_repos(dest)


def print_offsets(dates):
    c = collections.Counter(d[19:] or "Z" for d in dates)
    if c:
        print("commit UTC offsets: " + ", ".join(f"{k} {round(v / len(dates) * 100)}%" for k, v in c.most_common(3)), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", action="append", default=[])
    ap.add_argument("--repo", action="append", default=[])
    ap.add_argument("--author", action="append", default=[])
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--list-authors", action="store_true")
    ap.add_argument("--github", metavar="DIR")
    ap.add_argument("--no-lines", action="store_true")
    ap.add_argument("--out", default="git.json")
    a = ap.parse_args()
    import datetime
    year = a.year or datetime.date.today().year
    since = [f"--since={year}-01-01T00:00:00", f"--until={year + 1}-01-01T00:00:00"]
    repos = [os.path.abspath(os.path.expanduser(r)) for r in a.repo]
    for r in a.root:
        repos += find_repos(r)
    if a.github:
        repos += github_clone(os.path.abspath(os.path.expanduser(a.github)), {repo_name(r) for r in repos}, year)
    repos = sorted(set(repos))
    if not repos:
        sys.exit("No git repository found.")
    if a.list_authors:
        who, dates = collections.Counter(), []
        for rp in repos:
            for line in git(["log", *ALL, *since, "--format=%aI%x1f%an <%ae>"], rp).splitlines():
                d, _, w = line.partition("\x1f")
                who[w] += 1; dates.append(d)
        for w, n in who.most_common(20):
            print(f"{n:6d}  {w}")
        print_offsets(dates)
        return
    authors = [x.lower() for x in a.author]
    if not authors:
        for k in ("user.email", "user.name"):
            v = subprocess.run(["git", "config", "--global", k], capture_output=True, text=True).stdout.strip()
            if v:
                authors.append(v.lower())
    if not authors:
        sys.exit("No author given and no global git identity found: pass --author.")
    fmt = "%x1e%H%x1f%aI%x1f%an%x1f%ae%x1f%s%x1f%b%x1f"
    seen, commits = set(), []
    for rp in repos:
        # --fixed-strings: re.escape is Python syntax, and in git's regex "\+" (GitHub noreply e-mails) is a quantifier
        args = ["log", *ALL, "--regexp-ignore-case", "--fixed-strings", *since, f"--format={fmt}"]
        args += [f"--author={x}" for x in authors]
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
    print_offsets([c["date"] for c in commits])


if __name__ == "__main__":
    main()
