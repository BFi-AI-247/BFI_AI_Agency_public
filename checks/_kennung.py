"""Shared helper of the checks: agent name from the role part of a Kennung (not a check; run-all skips files starting with "_").

Maintained by: integrity-keeper
The role part of a Kennung is written in CamelCase or with underscores (`ProjectAgentA_Lauf_...`, `Integrity_Keeper_1`);
the agent name is lowercase and hyphenated (`project-agent-a`, `integrity-keeper`). Underscores and hyphens do not decide:
the role part is compared with the known agent names without `_` and `-` (same rule as skills/mail agencylib.id_matches_agent).
Known names: agents/*.md, the name table of agents/README.md, and (run-cost) the folders ops/runs/*. When no known name
fits, the name is derived by splitting at underscores and CamelCase boundaries (a digit does not start a new part:
`ProjectMate_1C` -> `project-mate-1c`).

A segment of the role part may start with a digit when it also holds a letter (`ProjectMate_1C`, `Role_2FA`); a segment of
digits alone is the number of a chat (`Rule_Keeper_1`), so `Rule_1_2` is not a Kennung. The pattern lives here once
(`KENNUNG`), the checks commit-instance, paths-in-writes and run-cost use it (post/integrity_keeper/021).

Which repo holds an agent file (`home_names`, `--agents-dir DIR=NAME`) and the clones of K4 or Project_Repo next to the checked clone
(`with_siblings`, a last resort for agent files) serve commit-instance, paths-in-writes and run-cost (Run 026 wave 1, ops/mail/integrity-keeper/036).

`--agents-dir DIR` (repeatable) names folders with agent files other than `<repo>/agents` - e.g. `Project_Repo/agents` -
so that commits of agents defined in another repo can be checked (`agent_dirs`, `known_in`, `agent_file`).
"""
import os
import re
import subprocess

# Repos whose agents/ folder holds agent files (K4 `agents/README.md`, column "File"). A clone of one of them next to the checked
# clone is read as a last resort for agent files (`with_siblings`).
AGENT_REPOS = ("private-source-repo", "Project_Repo")
_HOME = {}  # abs agents folder -> repo name given as `--agents-dir DIR=NAME`

NOT_AGENTS = {"README.md", "MODELS.md"}
SEGMENT = r"(?:[A-Za-z][A-Za-z0-9]*|\d+[A-Za-z][A-Za-z0-9]*)"
KENNUNG = re.compile(
    r"^(?P<role>[A-Za-z][A-Za-z0-9]*(?:_" + SEGMENT + r")*)_(?P<tail>\d+|Lauf_(?P<ts>\d{8}-\d{6}))$"
)


def norm(text):
    return text.lower().replace("_", "").replace("-", "")


def known_names(agents_dir, extra_dirs=()):
    """Set of agent names: agent files, rows of the name table in agents/README.md, sub-folders of extra_dirs."""
    names = set()
    if os.path.isdir(agents_dir):
        names |= {f[:-3] for f in os.listdir(agents_dir) if f.endswith(".md") and f not in NOT_AGENTS}
        readme = os.path.join(agents_dir, "README.md")
        if os.path.isfile(readme):
            with open(readme, encoding="utf-8", errors="replace") as f:
                for line in f:
                    m = re.match(r"^\|\s*([a-z0-9][a-z0-9-]*)\s*\|", line)
                    if m and m.group(1) != "name":
                        names.add(m.group(1))
    return names | folder_names(extra_dirs)


def folder_names(dirs):
    """Names of the sub-folders of `dirs` (run-cost: ops/runs/<agent>/)."""
    names = set()
    for d in dirs:
        if os.path.isdir(d):
            names |= {n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n)) and re.fullmatch(r"[a-z0-9][a-z0-9-]*", n)}
    return names


def agent_dirs(repo, given=()):
    """Folders that hold the agent files: the given --agents-dir values, else <repo>/agents.

    A value may be `DIR=NAME`: NAME is the repo that holds DIR (see `home_names`); without it the repo is read from the clone."""
    out = []
    for value in given:
        path, eq, name = value.rpartition("=")
        if eq and path and name and "/" not in name and "\\" not in name:
            d = os.path.abspath(path)
            _HOME[d] = name
        else:
            d = os.path.abspath(value)
        out.append(d)
    return out or [os.path.join(repo, "agents")]


def repo_names(path):
    """Normalised names a clone answers to: the last part of its `origin` URL and the folder name of its work tree."""
    path = os.path.abspath(path)
    root = path
    top = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode == 0 and top.stdout.strip():
        root = top.stdout.strip()
    names = {norm(os.path.basename(root.rstrip("/\\")))}
    url = subprocess.run(["git", "-C", root, "remote", "get-url", "origin"], capture_output=True, text=True)
    if url.returncode == 0 and url.stdout.strip():
        last = re.split(r"[/:]", url.stdout.strip().rstrip("/"))[-1]
        names.add(norm(re.sub(r"\.git$", "", last)))
    names.discard("")
    return names


def home_names(agents_dir):
    """Normalised names of the repo that holds the agents/ folder `agents_dir` (`DIR=NAME` wins; else its clone, see repo_names)."""
    d = os.path.abspath(agents_dir)
    if d in _HOME:
        return {norm(_HOME[d])}
    return repo_names(os.path.dirname(d))


def home_dir(agents_dir):
    """The work tree (clone root) that holds the agents/ folder."""
    return os.path.dirname(os.path.abspath(agents_dir))


def with_siblings(repo, dirs):
    """`dirs` plus the agents/ folder of a clone of an Agency repo (AGENT_REPOS) that lies next to `repo` and is not in `dirs` yet.

    Last resort: agent files in the given folders win. So a commit of an agent whose file lies in the other repo is read there
    (K4 checks over a message of project_secretary_1; checks in a copy over a commit of Tool_Master)."""
    out = list(dirs)
    have = {os.path.realpath(d) for d in out}
    parent = os.path.dirname(os.path.abspath(repo))
    if not os.path.isdir(parent):
        return out
    wanted = {norm(n) for n in AGENT_REPOS}
    for entry in sorted(os.listdir(parent)):
        cand = os.path.join(parent, entry, "agents")
        if norm(entry) in wanted and os.path.isdir(cand) and os.path.realpath(cand) not in have \
                and os.path.realpath(os.path.join(parent, entry)) != os.path.realpath(repo):
            out.append(cand)
            have.add(os.path.realpath(cand))
    return out


def known_in(dirs, extra_dirs=()):
    """Known agent names of several agent folders (union); `extra_dirs` (e.g. ops/runs) are read once."""
    names = set()
    for d in dirs:
        names |= known_names(d)
    return names | folder_names(extra_dirs)


def agent_files(dirs):
    """Names that have an agent file (agents/<name>.md) in any of the folders."""
    names = set()
    for d in dirs:
        if os.path.isdir(d):
            names |= {f[:-3] for f in os.listdir(d) if f.endswith(".md") and f not in NOT_AGENTS}
    return names


def agent_file(dirs, agent):
    """Path of agents/<agent>.md in the first folder that has it, else None."""
    for d in dirs:
        path = os.path.join(d, agent + ".md")
        if os.path.isfile(path):
            return path
    return None


def agent_name(role, known=()):
    """Agent name for the role part of a Kennung, e.g. 'ProjectAgentA' -> 'project-agent-a'."""
    n = norm(role)
    for k in sorted(known):
        if norm(k) == n:
            return k
    return re.sub(r"(?<=[a-z])(?=[A-Z])", "-", role.replace("_", "-")).lower()
