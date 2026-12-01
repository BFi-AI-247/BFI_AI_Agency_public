#!/usr/bin/env python3
"""Check: commit-instance  (Kanon 4.0, G5: "Every commit names its agent and instance")

Maintained by: integrity-keeper
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.

Rule (CLAUDE.md of this repo): every commit message carries one line
    Instanz: <Kennung>
where <Kennung> is `<Role>_<Nr>` (chat) or `<Role>_Lauf_<YYYYMMDD-HHMMSS>` (run), e.g. `Rule_Keeper_1` or
`Integrity_Keeper_Lauf_20261124-221350`. The agent is the role in lowercase with hyphens (`integrity-keeper`).
A segment of the role part may start with a digit (`ProjectMate_1C_Lauf_20261125-164140` -> `projectmate-1c`).
If agent definitions exist (agents/<name>.md besides README.md and MODELS.md), the agent must be one of them.

What is checked:
  --message-file FILE   one commit message (use as commit-msg hook)
  --range REV_RANGE     every non-merge commit in the range (git rev-list syntax; `HEAD` = whole history)
  --all                          audit: the whole history (same as --range HEAD)
  (neither)             the commits not yet pushed (@{upstream}..HEAD), else the last commit

Options: --dir DIR (repo, default .), --agents-dir DIR (repeatable; where the agent files lie, default <dir>/agents -
e.g. Project_Repo/agents for a repo whose agents are defined there), --exempt-author NAME (repeatable; commits by this
author are skipped, e.g. the operator's own commits). --staged, --force and --repo are accepted for run-all and have no
effect here.
"""
import argparse
import datetime
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _kennung  # noqa: E402  (shared helper: agent name from the Kennung)

LINE = re.compile(r"^Instanz:[ \t]*(.*?)[ \t]*$", re.M)
KENNUNG = _kennung.KENNUNG


def parse_kennung(value, known=()):
    """Return (agent, kind, problem). kind is 'chat' or 'run'. problem is None when valid.
    `known`: agent names (agent files, name table) - the role part is matched to them without `_` and `-`."""
    m = KENNUNG.match(value)
    if not m:
        return None, None, "'%s' is not <Role>_<Nr> or <Role>_Lauf_<YYYYMMDD-HHMMSS>" % value
    role = m.group("role")
    if role.endswith("_Lauf") or role == "Lauf":
        return None, None, "'%s': role part must not end with 'Lauf'" % value
    if m.group("ts"):
        try:
            datetime.datetime.strptime(m.group("ts"), "%Y%m%d-%H%M%S")
        except ValueError:
            return None, None, "'%s': timestamp is not a valid date and time" % value
        kind = "run"
    else:
        kind = "chat"
    return _kennung.agent_name(role, known), kind, None


def known_agents(repo, agents_dirs=()):
    """Names that have an agent file in <repo>/agents or in the --agents-dir folders."""
    return _kennung.agent_files(_kennung.agent_dirs(repo, agents_dirs))


def message_problems(message, agents, known=None):
    """Problems of one commit message (empty list = passed). `agents`: names with an agent file; `known`: all known names (default: agents)."""
    values = LINE.findall(message)
    if not values:
        return ["no line 'Instanz: <Kennung>'"]
    if len(set(values)) > 1:
        return ["several different 'Instanz:' lines: " + ", ".join(sorted(set(values)))]
    if values[0] == "":
        return ["'Instanz:' line is empty"]
    agent, _kind, problem = parse_kennung(values[0], agents if known is None else known)
    if problem:
        return [problem]
    if agents and agent not in agents:
        return ["agent '%s' (from '%s') has no definition agents/%s.md (an agent of another repo: its file lies there, see agents/README.md "
                "column File; pass --agents-dir <clone>/agents or put the clone next to this one)" % (agent, values[0], agent)]
    return []


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def commits_in_range(repo, rev_range):
    """Return [(hash, author, message)] of non-merge commits; the default range is the unpushed commits."""
    if rev_range is None:
        try:
            git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
            rev_range = "@{upstream}..HEAD"
        except RuntimeError:
            rev_range = "-1 HEAD"
    hashes = git(repo, "rev-list", "--no-merges", *rev_range.split()).split()
    out = []
    for h in hashes:
        author = git(repo, "log", "-1", "--format=%an", h).strip()
        out.append((h, author, git(repo, "log", "-1", "--format=%B", h)))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="every commit names its agent and instance")
    p.add_argument("--dir", default=".")
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--range")
    p.add_argument("--message-file")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")  # audit: the whole history (same as --range HEAD)
    p.add_argument("--repo", default="")
    p.add_argument("--force", action="store_true")  # accepted for run-all; has no effect here
    a = p.parse_args(argv)
    if a.all and not a.range:
        a.range = "HEAD"
    repo = os.path.abspath(a.dir)
    dirs = _kennung.with_siblings(repo, _kennung.agent_dirs(repo, a.agents_dir))
    agents = _kennung.agent_files(dirs)
    known = _kennung.known_in(dirs)
    blocked = []
    if a.message_file:
        with open(a.message_file, encoding="utf-8") as f:
            checked = [("message", "", f.read())]
    else:
        try:
            checked = commits_in_range(repo, a.range)
        except RuntimeError as e:
            print("commit-instance: cannot read commits: %s" % e)
            return 2
    n = 0
    for label, author, message in checked:
        if author and author in a.exempt_author:
            continue
        n += 1
        for problem in message_problems(message, agents, known):
            blocked.append("%s: %s" % (label[:12], problem))
    if blocked:
        print("commit-instance: BLOCKED")
        for line in blocked:
            print("  " + line)
        print("  Fix: add one line 'Instanz: <Role>_<Nr>' (or <Role>_Lauf_<YYYYMMDD-HHMMSS>) to the commit message.")
        return 1
    note = "" if agents else " (no agent definitions in agents/ yet: agent existence not checked)"
    print("commit-instance: passed, %d commit(s) checked%s" % (n, note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
