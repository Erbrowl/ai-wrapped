# Collecting on another machine (work laptop, Windows, WSL, devcontainers)

## The prompt (first choice)

On the main machine, `machine_kit.py` prints a prompt to paste into the coding agent already on the other
machine (Claude Code or Codex). The agent writes and runs the extraction with what the machine has
(Python, PowerShell, Node, a shell), installs nothing, reaches no network, and writes
`ai-wrapped-<label>.zip`, counts and dates only. The user brings the zip back (copy, shared folder, USB key,
or an attachment in the conversation) and `import_machine.py` checks every file against its schema before
unpacking it into the work directory. The full procedure, and what to tell the user for each machine, is
section 7 of the `ai-wrapped:collect` skill.

```
python3 machine_kit.py --machine pc --year 2026 --tz Europe/Paris --lang fr
python3 -I import_machine.py ai-wrapped-pc.zip --work ~/ai-wrapped-2026
```

Claude Code deletes transcripts older than `cleanupPeriodDays` (30 days by default), and this cleanup may
run when it starts. On a machine where it has not run for a while, paste the prompt into Codex, or set
`"cleanupPeriodDays": 3650` by hand in that machine's `~/.claude/settings.json` first.

## The command (when the machine has Python 3)

`machine_kit.py --command --os windows|unix` prints one line to paste in PowerShell or a terminal there:
the collectors of the main machine, compressed, with no agent to launch. `--claude-dir` adds a Claude Code
folder (a WSL view of the Windows home, a devcontainer volume), `--out-dir` also writes the runner as a file
to copy over when pasting a long line fails.

## Unusual layouts

Devcontainers, Docker volumes and restored backups hold `.claude` folders the prompt does not look for.
Before the main prompt, paste this one into the agent there, then treat each extra folder it finds like
the prompt's second folder (`logs-<label>-2.json`, `-3`...), changing nothing else:

```
List every Claude Code log location on this machine, read-only, without opening any log in this conversation: ~/.claude and CLAUDE_CONFIG_DIR; on Windows each WSL distribution (wsl -l -v) and, inside WSL, /mnt/c/Users/*/.claude; Docker volumes and devcontainer folders mounted on /root/.claude or /home/*/.claude (docker volume ls, docker volume inspect). For each: the number of *.jsonl files under projects, the first and last modification date, and whether it is the same folder as another one seen from elsewhere (Windows and WSL views of one folder count once). Give only the category of account each uses (personal subscription, company gateway or API key), never a key or a URL.
```
