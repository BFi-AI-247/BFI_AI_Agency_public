#!/usr/bin/env python3
"""Check: paths-in-writes  (Kanon 4.0, G5: "Changed paths lie inside the paths your agent definition allows")

Maintained by: integrity-keeper
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.

For every commit: the instance (line `Instanz: <Kennung>`) gives the agent (`Integrity_Keeper_Lauf_...` ->
`integrity-keeper`); `agents/<agent>.md` lists in its front matter `writes:` the paths the agent may change
(format: agents/README.md). Every path the commit changes (added, modified, deleted, both sides of a rename)
must match one entry. Blocked, with a clear message, when
  - the commit has no readable `Instanz:` line, or
  - agents/<agent>.md is missing or has no `writes:` list, or
  - a changed path matches no entry.

Entries: `<repo>:<glob>` applies in the repo of that name; `<glob>` without prefix applies in the repo that holds the agent file
(agents/README.md "Format"). The checked repo is `--repo NAME`, else the clone given by --dir (the name of its `origin` URL and its folder
name). So one call over Project_Repo reads the project agents (entries without prefix) and role-master or tool-master (entries `Project_Repo:`),
and one call over K4 reads a message of project_secretary_1 against `private-source-repo:ops/mail/secretary/**` of agents/project-secretary.md
(Run 026 wave 1, ops/mail/integrity-keeper/036 items 1 and 2). The repo that holds an agent file is read from its clone; `--agents-dir DIR=NAME`
names it when the folder is not a clone of that repo. An agent file that is in no given folder is looked for in a clone of K4 or Project_Repo that
lies next to the checked clone (`_kennung.with_siblings`). Without a git clone around (tests, loose folders) the old rule holds: without
`--repo` the entries without prefix, with `--repo NAME` only `NAME:`.
Globs: `*` = within one folder level, `**` = any depth (also nothing), `?` = one character.

What is checked:
  --staged --message-file FILE   the paths staged now, with the message about to be committed (commit-msg hook)
  --range REV_RANGE              every non-merge commit in the range (`HEAD` = whole history)
  --all                          audit: the whole history (same as --range HEAD)
  (neither)                      the commits not yet pushed (@{upstream}..HEAD), else the last commit

Options: --dir DIR (repo, default .), --agents-dir DIR (repeatable; where agents/<agent>.md lie, default <dir>/agents; the
first folder that has the file counts - e.g. Project_Repo/agents and K4 agents together; `DIR=NAME` says which repo holds DIR), --exempt-author NAME
(repeatable), --force (accepted for run-all, no effect).

A segment of the role part of the Kennung may start with a digit (`ProjectMate_1C_Lauf_...` -> `projectmate-1c`).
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


def agent_of(message, known=()):
    """Return (agent, problem) from the Instanz line of a commit message. `known`: agent names (see _kennung)."""
    values = set(LINE.findall(message))
    if not values or values == {""}:
        return None, "no line 'Instanz: <Kennung>' (see check commit-instance)"
    if len(values) > 1:
        return None, "several different 'Instanz:' lines"
    m = KENNUNG.match(next(iter(values)))
    if not m or m.group("role").endswith("_Lauf"):
        return None, "'%s' is not a valid Kennung (see check commit-instance)" % next(iter(values))
    return _kennung.agent_name(m.group("role"), known), None


def writes_of(text):
    """Return the list under `writes:` in the front matter, or None when there is none."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    block = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        block.append(line)
    else:
        return None
    entries, inside = None, False
    for line in block:
        if re.match(r"^writes:\s*(#.*)?$", line):
            entries, inside = [], True
            continue
        m = re.match(r"^writes:\s*\[(.*)\]\s*(#.*)?$", line)
        if m:
            return [clean(x) for x in m.group(1).split(",") if clean(x)]
        if inside:
            m = re.match(r"^\s+-\s+(.*)$", line)
            if m:
                value = clean(m.group(1))
                if value:
                    entries.append(value)
            elif line.strip() and not line.lstrip().startswith("#"):
                inside = False  # next key
    return entries


def clean(value):
    value = re.sub(r"\s+#.*$", "", value).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def glob_regex(glob):
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif glob.startswith("**", i):
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        elif glob[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return re.compile("^" + out + "$")


def entries_for(writes, repo_name, home=None):
    """Globs that apply in the checked repo `repo_name`: entries `<repo>:<glob>` of that repo, and the entries without prefix when they
    mean this repo. Without prefix = the repo that holds the agent file (agents/README.md): `home` is the set of normalised names of that
    repo (see _kennung.home_names). With `home=None` (not known) the old rule holds: without `repo_name` the unprefixed entries, else
    only the prefixed ones."""
    globs = []
    mine = {_kennung.norm(repo_name)} if repo_name else set()
    for entry in writes:
        m = re.match(r"^([A-Za-z0-9_.-]+):(.+)$", entry)
        if m:
            if repo_name and _kennung.norm(m.group(1)) in mine:
                globs.append(m.group(2).strip())
        elif (not repo_name) if home is None else bool(home & mine):
            globs.append(entry)
    return globs


def outside(paths, globs):
    regexes = [glob_regex(g.lstrip("/")) for g in globs]
    return [p for p in paths if not any(r.match(p) for r in regexes)]


def problems_for(message, paths, agents_dir, repo_name, repo_dir=None):
    """`agents_dir`: one folder or a list of folders (the first that has agents/<agent>.md counts).
    `repo_dir`: the clone that is checked. With it the checked repo is known by name (`repo_name`, else the names of the clone) and an entry
    without prefix counts when the agent file lies in that repo; without it the old rule of `entries_for` holds."""
    dirs = [agents_dir] if isinstance(agents_dir, str) else list(agents_dir)
    if repo_dir:
        dirs = _kennung.with_siblings(repo_dir, dirs)
    agent, problem = agent_of(message, _kennung.known_in(dirs))
    if problem:
        return [problem]
    path = _kennung.agent_file(dirs, agent)
    if not path:
        return ["agent '%s' has no definition agents/%s.md - cannot tell what it may write (an agent of another repo: its file lies there, "
                "see agents/README.md column File; pass --agents-dir <clone>/agents or put the clone next to this one)" % (agent, agent)]
    with open(path, encoding="utf-8") as f:
        writes = writes_of(f.read())
    if not writes:
        return ["agents/%s.md has no 'writes:' list in its front matter" % agent]
    if repo_dir:
        home = _kennung.home_names(os.path.dirname(path))
        names = {_kennung.norm(repo_name)} if repo_name else _kennung.repo_names(repo_dir)
        # the checked repo may answer to several names (origin URL, folder); an entry applies when its prefix is one of them
        globs = []
        for n in sorted(names):
            for g in entries_for(writes, n, home):
                if g not in globs:
                    globs.append(g)
        label = "repo '%s'" % (repo_name or os.path.basename(os.path.abspath(repo_dir)))
    else:
        globs = entries_for(writes, repo_name)
        label = "repo '%s'" % repo_name if repo_name else "this repo"
    bad = outside(paths, globs)
    if not globs and paths:
        return ["agents/%s.md has no writes: entries for %s" % (agent, label)]
    return ["%s is outside writes: of %s" % (p, agent) for p in bad]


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
        author = git(repo, "log", "-1", "--format=%an", h).strip()
        message = git(repo, "log", "-1", "--format=%B", h)
        names = git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "--no-renames", "-z", h)
        out.append((h, author, message, [n for n in names.split("\0") if n]))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="changed paths lie inside writes: of the agent")
    p.add_argument("--dir", default=".")
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--repo", default="")
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")  # audit: the whole history (same as --range HEAD)
    p.add_argument("--message-file")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--force", action="store_true")  # accepted for run-all; has no effect here
    a = p.parse_args(argv)
    if a.all and not a.range:
        a.range = "HEAD"
    repo = os.path.abspath(a.dir)
    agents_dir = _kennung.agent_dirs(repo, a.agents_dir)
    try:
        if a.staged:
            if not a.message_file:
                print("paths-in-writes: --staged needs --message-file")
                return 2
            with open(a.message_file, encoding="utf-8") as f:
                message = f.read()
            names = git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
            checked = [("staged", "", message, [n for n in names.split("\0") if n])]
        else:
            checked = commits_in_range(repo, a.range)
    except (RuntimeError, OSError) as e:
        print("paths-in-writes: cannot read changes: %s" % e)
        return 2
    blocked, n = [], 0
    for label, author, message, paths in checked:
        if author and author in a.exempt_author:
            continue
        n += 1
        for problem in problems_for(message, paths, agents_dir, a.repo, repo):
            blocked.append("%s: %s" % (label[:12], problem))
    if blocked:
        print("paths-in-writes: BLOCKED")
        for line in blocked:
            print("  " + line)
        print("  Fix: a path outside writes: is not yours - do not change it (send a finding to its owner), or ask role-master")
        print("  to extend writes:. A missing agents/<name>.md or writes: list is created by role-master.")
        return 1
    print("paths-in-writes: passed, %d commit(s) checked" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
