#!/usr/bin/env python3
"""Check: maintainers  (Kanon 4.0; operator 25.11.2026 21:36 „feld im agenten. aufführen in readme- und checker.“; order ops/mail/integrity-keeper/028 point 2)

Maintained by: integrity-keeper
In run-all: yes (since 2026-11-26, Integrity_Keeper_Lauf_20261126-092842, order ops/mail/integrity-keeper/032 item 3; role-master listed the file and cost-format.py, receipt ops/mail/integrity-keeper/033, K4 d3dcd37; replaces 2026-11-25: `In run-all: no` because agents/integrity-keeper.md `maintains:` and the README cell did not yet name this file)
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.

Every skill and every check has exactly one maintainer, and the three places that name it agree:
  1. `maintains:` in the front matter of agents/<name>.md  - the skills (`skills/<name>`) and checks (`checks/<file>`) the agent maintains;
     `[]` if none (agents/README.md "Format")
  2. `maintainer:` in the front matter of skills/<name>/SKILL.md, and the line `Maintained by: <name>` in the head (first 40 lines)
     of every file in checks/ (`*.py` and the extension-less scripts such as run-all; not README.md, tests/)
  3. the column "Maintains" in the table of agents/README.md (read only where it can be read reliably, see below)

Rules, each blocking (the message names file and rule):
  M1 every agent file has the field `maintains:` (a list, `[]` allowed); every entry is `skills/<name>` or `checks/<file>` and exists
  M2 every skill has exactly one `maintainer:` (one known agent name); every check has exactly one `Maintained by:` line (one known agent name)
  M3 every skill and check is listed in `maintains:` of exactly one agent, and that agent is its maintainer (nobody else lists it)
  M4 agents/README.md: the cell "Maintains" of every agent that has an agent file equals its `maintains:`

Reading the README column: `none` (and text after it) = no entry; a backticked `skills/<name>` or `checks/<file>` is one entry; a bare
backticked name (`handover`) is read as the skill or check of that name; backticked `checks/` alone means every file of the folder and
may be followed by "(all <n> files)", which is compared with the number of files. Anything else - an empty cell, a dash, a backticked
name that is no skill and no check - cannot be read reliably: the check blocks and says so (the cell must name the entries).

A planned entry (Run 026 wave 1, ops/mail/integrity-keeper/036 item 3, role-master's proposal 1 of ops/mail/secretary/147): a new skill or check needs its
`maintains:` entry before it lands (M3), so the entry may come before the file: an entry whose comment says `planned` (`  - checks/new.py   # planned - order ...`)
passes M1 while the file does not exist, and the check names it; an entry without the word still blocks (typo, stale name). Order: role-master lists, then the
maintainer lands the file; the README cell (M4) names the entry from the start. The marker may stay after the file is there.

Installed copy: a repo with `agency-install.json` (the copy of the Agency in Project_Repo, skill install) is not judged: its skills and checks are the files of
K4, their maintainers and the README column are K4's (`install.py check` compares the files with K4 by SHA-256); the check passes and says so. `--force` checks anyway.
README: of the folders in --agents-dir the first README that has a column "Maintains" is read.

In force only after the go: while AGENTS.md does not exist the check passes and says "not in force"; `--force` checks anyway.
Not part of the commit range: it reads the state of the repo as it is (like the unit tests); `--range`, `--staged`, `--all`, `--message-file`
and `--repo` are accepted for run-all and have no effect.

Options: --dir DIR (repo, default .), --agents-dir DIR (repeatable; where the agent files lie, default <dir>/agents; with several folders
the first that has agents/<name>.md counts and the README of the first folder that has one is read), --force, --exempt-author NAME (accepted, no effect).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _kennung  # noqa: E402  (shared helper: known agent names, agent folders)

NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
ENTRY = re.compile(r"^(skills/[A-Za-z0-9._-]+|checks/[A-Za-z0-9._-]+)$")
MAINTAINED_BY = re.compile(r"^\s*(?:#\s*)?Maintained by:[ \t]*(.*?)[ \t]*$")
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
           "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16}


def front_matter(text):
    """Lines of the front matter (between the first two `---` lines), or None."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    block = []
    for line in lines[1:]:
        if line.strip() == "---":
            return block
        block.append(line)
    return None


def strip_comment(value):
    value = re.sub(r"\s+#.*$", "", value).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1].strip()
    return value


def maintains_planned(text):
    """Like `maintains_of`, but as (entries, planned): `planned` holds the entries whose comment says `planned` (announced before the file
    exists, rule M1); None, set() when the field is missing."""
    block = front_matter(text)
    if block is None:
        return None, set()
    entries, planned, inside = None, set(), False
    for line in block:
        if re.match(r"^maintains:\s*(#.*)?$", line):
            entries, inside = [], True
            continue
        m = re.match(r"^maintains:\s*\[(.*)\]\s*(#.*)?$", line)
        if m:
            return [strip_comment(x) for x in m.group(1).split(",") if strip_comment(x)], set()
        if inside:
            m = re.match(r"^\s+-\s+(.*)$", line)
            if m:
                value = strip_comment(m.group(1))
                if value:
                    entries.append(value)
                    if re.search(r"\s#.*\bplanned\b", m.group(1), re.I):
                        planned.add(value)
            elif line.strip() and not line.lstrip().startswith("#"):
                inside = False  # next key
    return entries, planned


def maintains_of(text):
    """The list under `maintains:` in the front matter; None when the field is missing."""
    return maintains_planned(text)[0]


def maintainers_of_skill(text):
    """All values of `maintainer:` in the front matter of a SKILL.md (a list: zero or several are rule M2 findings)."""
    block = front_matter(text) or []
    return [strip_comment(m.group(1)) for m in (re.match(r"^maintainer:[ \t]*(.*)$", l) for l in block) if m]


def maintainers_of_check(text):
    """All values of the line `Maintained by: <name>` in the first 40 lines of a check."""
    out = []
    for line in text.splitlines()[:40]:
        m = MAINTAINED_BY.match(line)
        if m:
            out.append(m.group(1).strip())
    return out


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def check_files(repo):
    """Names of the checks in checks/: *.py and extension-less scripts (run-all); not README.md, tests/, caches."""
    folder = os.path.join(repo, "checks")
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder)
                  if os.path.isfile(os.path.join(folder, f)) and not f.startswith(".") and (f.endswith(".py") or "." not in f))


def skill_names(repo):
    folder = os.path.join(repo, "skills")
    if not os.path.isdir(folder):
        return []
    return sorted(d for d in os.listdir(folder) if os.path.isfile(os.path.join(folder, d, "SKILL.md")))


def readme_table(text):
    """Rows {name: cell} of the column "Maintains" of the first table that has one; {} when there is none."""
    rows, col = {}, None
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            if col is not None and rows:
                break
            col = None if not rows else col
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col is None:
            for i, c in enumerate(cells):
                if c.lower() == "maintains":
                    col = i
            continue
        if re.fullmatch(r"-+", cells[0].replace(":", "").replace(" ", "")):
            continue
        if col < len(cells) and NAME.match(cells[0]):
            rows[cells[0]] = cells[col]
    return rows


def readme_entries(cell, skills, checks):
    """(set of entries, problem) for a README cell; problem is a text when the cell cannot be read reliably."""
    text = cell.strip()
    if text.lower().startswith("none"):
        return set(), None
    tokens = re.findall(r"`([^`]+)`", text)
    if not tokens:
        return None, "the cell %r names no entry in backticks (write `none` or the entries)" % text
    entries = set()
    for tok in tokens:
        tok = tok.strip()
        if tok == "checks/":
            entries |= {"checks/" + c for c in checks}
            m = re.search(r"`checks/`\s*\(\s*all\s+(\w+)\s+files?\s*\)", text, re.I)
            if m:
                n = NUMBERS.get(m.group(1).lower(), int(m.group(1)) if m.group(1).isdigit() else None)
                if n is None:
                    return None, "cannot read the count in %r" % m.group(0)
                if n != len(checks):
                    return None, "the cell says `checks/` (all %s files) but checks/ holds %d files" % (m.group(1), len(checks))
        elif ENTRY.match(tok):
            entries.add(tok)
        elif tok in skills:
            entries.add("skills/" + tok)
        elif tok in checks:
            entries.add("checks/" + tok)
        else:
            return None, "the name `%s` in the cell is neither a skill nor a check, and not written as skills/<name> or checks/<file>" % tok
    return entries, None


def collect(repo, agents_dirs, pending=None):
    """Return (problems, counts) for the repo. `pending` (a list, optional) receives the entries announced with `# planned` whose file is not written yet."""
    problems = []
    known = _kennung.known_in(agents_dirs)
    agent_names = sorted(_kennung.agent_files(agents_dirs))
    skills, checks = skill_names(repo), check_files(repo)

    listed = {}      # agent -> set of entries (valid form)
    for name in agent_names:
        path = _kennung.agent_file(agents_dirs, name)
        entries, planned = maintains_planned(read(path))
        rel = "agents/%s.md" % name
        if entries is None:
            problems.append("%s: M1 no field `maintains:` (a list; `[]` if the agent maintains nothing)" % rel)
            continue
        ok = set()
        for e in entries:
            if not ENTRY.match(e):
                problems.append("%s: M1 entry %r is not `skills/<name>` or `checks/<file>`" % (rel, e))
            elif e.startswith("skills/") and e[len("skills/"):] not in skills:
                if e in planned:
                    ok.add(e)
                    if pending is not None:
                        pending.append(e)
                else:
                    problems.append("%s: M1 entry %r does not exist (no skills/%s/SKILL.md); announced before it lands: write `# planned` in the comment of the entry"
                                    % (rel, e, e[len("skills/"):]))
            elif e.startswith("checks/") and e[len("checks/"):] not in checks:
                if e in planned:
                    ok.add(e)
                    if pending is not None:
                        pending.append(e)
                else:
                    problems.append("%s: M1 entry %r does not exist (no such file in checks/); announced before it lands: write `# planned` in the comment of the entry"
                                    % (rel, e))
            else:
                ok.add(e)
            if entries.count(e) > 1 and e in ok:
                problems.append("%s: M1 entry %r is listed twice" % (rel, e))
        listed[name] = ok

    maintainer = {}  # entry -> name
    for s in skills:
        entry = "skills/" + s
        values = maintainers_of_skill(read(os.path.join(repo, "skills", s, "SKILL.md")))
        if len(values) != 1:
            problems.append("%s/SKILL.md: M2 %s `maintainer:` in the front matter (exactly one agent name)" % (entry, "no" if not values else "several"))
        elif not NAME.match(values[0]) or values[0] not in known:
            problems.append("%s/SKILL.md: M2 maintainer %r is not one known agent name" % (entry, values[0]))
        else:
            maintainer[entry] = values[0]
    for c in checks:
        entry = "checks/" + c
        values = maintainers_of_check(read(os.path.join(repo, "checks", c)))
        if len(values) != 1:
            problems.append("%s: M2 %s `Maintained by:` line in the head (exactly one agent name)" % (entry, "no" if not values else "several"))
        elif not NAME.match(values[0]) or values[0] not in known:
            problems.append("%s: M2 maintainer %r is not one known agent name" % (entry, values[0]))
        else:
            maintainer[entry] = values[0]

    for entry in ["skills/" + s for s in skills] + ["checks/" + c for c in checks]:
        who = sorted(n for n, es in listed.items() if entry in es)
        m = maintainer.get(entry)
        if m is None:
            if not who:
                problems.append("%s: M3 listed in no `maintains:` (and no readable maintainer)" % entry)
            continue
        if who != [m]:
            if not who:
                problems.append("%s: M3 maintainer is %s but %s lists it in no `maintains:` (agents/%s.md)" % (entry, m, m, m))
            elif m not in who:
                problems.append("%s: M3 maintainer is %s but it is listed by %s" % (entry, m, ", ".join(who)))
            else:
                problems.append("%s: M3 maintainer is %s but it is also listed by %s" % (entry, m, ", ".join(n for n in who if n != m)))

    readme, rows = None, {}
    for d in agents_dirs:  # the first README that has a column "Maintains"; else the first README (the problem is named for it)
        path = os.path.join(d, "README.md")
        if os.path.isfile(path):
            readme = readme or path
            rows = readme_table(read(path))
            if rows:
                readme = path
                break
    if readme:
        if not rows:
            problems.append("agents/README.md: M4 no table with a column \"Maintains\" found")
        for name in agent_names:
            if name not in listed:
                continue
            if name not in rows:
                problems.append("agents/README.md: M4 no row for %s in the list of names" % name)
                continue
            entries, problem = readme_entries(rows[name], skills, checks)
            if problem:
                problems.append("agents/README.md: M4 row %s: %s" % (name, problem))
            elif entries != listed[name]:
                problems.append("agents/README.md: M4 row %s: column \"Maintains\" has %s, agents/%s.md `maintains:` has %s"
                                % (name, sorted(entries) or "none", name, sorted(listed[name]) or "none"))
    return problems, (len(skills), len(checks), len(agent_names))


def main(argv=None):
    p = argparse.ArgumentParser(description="every skill and check has exactly one maintainer; agent files, SKILL.md, check heads and README agree")
    p.add_argument("--dir", default=".")
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--force", action="store_true")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")  # accepted for run-all; no effect here (it reads the state of the repo)
    p.add_argument("--message-file")
    p.add_argument("--repo", default="")
    a = p.parse_args(argv)
    repo = os.path.abspath(a.dir)
    if not a.force and not os.path.isfile(os.path.join(repo, "AGENTS.md")):
        print("maintainers: passed, not in force (no AGENTS.md yet: Kanon 3.4 applies until the go)")
        return 0
    if not a.force and os.path.isfile(os.path.join(repo, "agency-install.json")):
        print("maintainers: passed, not applicable in an installed copy of the Agency (agency-install.json): the skills and checks here are the "
              "files of private-source-repo, their maintainers are checked there, and `install.py check` compares the files with K4 (SHA-256)")
        return 0
    dirs = _kennung.agent_dirs(repo, a.agents_dir)
    if not any(os.path.isdir(d) for d in dirs):
        print("maintainers: passed, nothing to check (no agents folder: %s)" % ", ".join(dirs))
        return 0
    pending = []
    problems, (n_skills, n_checks, n_agents) = collect(repo, dirs, pending)
    if problems:
        print("maintainers: BLOCKED")
        for line in problems:
            print("  " + line)
        print("  Fix: the maintainer is named in three places that must agree - `maintains:` in agents/<name>.md (role-master), "
              "`maintainer:` in skills/<name>/SKILL.md (tool-master) or `Maintained by:` in the check (its maintainer), "
              "and the column \"Maintains\" in agents/README.md (role-master); a file of another agent goes to its owner as a finding.")
        return 1
    note = "; announced, file not written yet: %s" % ", ".join(sorted(set(pending))) if pending else ""
    print("maintainers: passed, %d skill(s), %d check(s), %d agent file(s)%s" % (n_skills, n_checks, n_agents, note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
