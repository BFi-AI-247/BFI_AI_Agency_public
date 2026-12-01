#!/usr/bin/env python3
"""Check: run-cost  (Kanon 4.0 rules 12 and 13: "Every run has its cost line")

Maintained by: integrity-keeper
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.

Every instance that committed in the checked range (`Instanz: <Kennung>`; agent = the known agent name that equals the role part without `_` and `-`,
`ProjectAgentA_Lauf_...` -> `project-agent-a`, see _kennung.py)
must have its own file `ops/runs/<agent>/<Kennung>.md` with at least one cost line: a line that contains the word
`tokens` and then a number, or the words `not measured` (rule 12: measured numbers only; no source = say so).
The file lies in the repo that holds the agent's file (`writes:`: its own `ops/runs/<agent>/`): a commit of Tool_Master in Project_Repo is answered by
the cost file in K4 (found through --agents-dir or a clone of K4 next to the checked one); the checked repo is read as well (Run 026 wave 1, 036 item 1).
The exact line format is defined by the skill `run-cost` / `sign` (not yet present); this check reads only that
much and does not judge the numbers.

In force only after the go: while `AGENTS.md` does not exist (only AGENTS.draft.md), the check passes and says
"not in force". `--force` checks anyway. Run it at the end of a run or in CI, not per commit: the cost line is
written at the end of the run, after its earlier commits.

What is checked:
  --range REV_RANGE   the instances of the non-merge commits in the range (`HEAD` = whole history)
  --all               audit: the whole history (same as --range HEAD)
  (neither)           the commits not yet pushed (@{upstream}..HEAD), else the last commit

A segment of the role part of the Kennung may start with a digit (`ProjectMate_1C_Lauf_...` -> `projectmate-1c`).

Options: --dir DIR (repo, default .), --agents-dir DIR (repeatable; where the agent files lie, default <dir>/agents: their
names help to find the agent of a Kennung; `DIR=NAME` as in paths-in-writes), --force, --exempt-author NAME (repeatable; commits of this author are
skipped). --staged, --message-file and --repo are accepted for run-all and have no effect here.
"""
import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _kennung  # noqa: E402  (shared helper: agent name from the Kennung)

LINE = re.compile(r"^Instanz:[ \t]*(.*?)[ \t]*$", re.M)
KENNUNG = _kennung.KENNUNG
COST = re.compile(r"\btokens?\b[^\n]*?(?:\d|not measured)|\bnot measured\b", re.I)


def instances_of(message, known=()):
    """Valid Kennungen named in a commit message, as (agent, Kennung). `known`: agent names (see _kennung)."""
    out = []
    for v in set(LINE.findall(message)):
        m = KENNUNG.match(v)
        if m and not m.group("role").endswith("_Lauf"):
            out.append((_kennung.agent_name(m.group("role"), known), v))
    return out


def has_cost_line(text):
    return any(COST.search(l) for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#"))


def problems_for(repo, instances, dirs=()):
    """`dirs`: the agent folders. The cost file lies in the repo that holds the agent file (`writes:` of every agent: its own `ops/runs/<agent>/`),
    so a commit of Tool_Master in Project_Repo is answered by the cost file in K4; the checked repo is read as well."""
    out = []
    for agent, kennung in sorted(set(instances)):
        rel = "ops/runs/%s/%s.md" % (agent, kennung)
        roots = [repo]
        found = _kennung.agent_file(dirs, agent) if dirs else None
        if found and os.path.realpath(_kennung.home_dir(os.path.dirname(found))) != os.path.realpath(repo):
            roots.insert(0, _kennung.home_dir(os.path.dirname(found)))
        path = next((os.path.join(r, rel) for r in roots if os.path.isfile(os.path.join(r, rel))), None)
        if path is None:
            out.append("%s: no cost file %s%s" % (kennung, rel, " (also looked in %s)" % roots[0] if len(roots) > 1 else ""))
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            if not has_cost_line(f.read()):
                out.append("%s: %s has no cost line (word 'tokens' with a number, or 'not measured' and the reason)"
                           % (kennung, rel))
    return out


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def commits_in_range(repo, rev_range):
    if rev_range is None:
        try:
            git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
            rev_range = "@{upstream}..HEAD"
        except RuntimeError:
            rev_range = "-1 HEAD"
    out = []
    for h in git(repo, "rev-list", "--no-merges", *rev_range.split()).split():
        out.append((git(repo, "log", "-1", "--format=%an", h).strip(), git(repo, "log", "-1", "--format=%B", h)))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="every run has its cost line")
    p.add_argument("--dir", default=".")
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--range")
    p.add_argument("--force", action="store_true")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")  # audit: the whole history (same as --range HEAD)
    p.add_argument("--message-file")
    p.add_argument("--repo", default="")
    a = p.parse_args(argv)
    if a.all and not a.range:
        a.range = "HEAD"
    repo = os.path.abspath(a.dir)
    if not a.force and not os.path.isfile(os.path.join(repo, "AGENTS.md")):
        print("run-cost: passed, not in force (no AGENTS.md yet: Kanon 3.4 applies until the go)")
        return 0
    try:
        commits = commits_in_range(repo, a.range)
    except RuntimeError as e:
        print("run-cost: cannot read commits: %s" % e)
        return 2
    dirs = _kennung.with_siblings(repo, _kennung.agent_dirs(repo, a.agents_dir))
    known = _kennung.known_in(dirs, [os.path.join(repo, "ops", "runs")])
    instances = []
    for author, message in commits:
        if author not in a.exempt_author:
            instances += instances_of(message, known)
    blocked = problems_for(repo, instances, dirs)
    if blocked:
        print("run-cost: BLOCKED")
        for line in blocked:
            print("  " + line)
        print("  Fix: write the cost line of the instance into its own file (skill run-cost); 'not measured' + reason if no source.")
        return 1
    print("run-cost: passed, %d instance(s) checked" % len(set(instances)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
