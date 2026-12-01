#!/usr/bin/env python3
"""Check: model-allowed  (Kanon 4.1, rule 14 "Model and effort are set before the start"; P3 of K4 docs/rule-keeper/regeln-mechanik.md 0.1)

Maintained by: integrity-keeper
In run-all: no (version 0.1 lies in checks/planned/ until role-master lists it in `maintains:` of agents/integrity-keeper.md and in the README cell - Run 028 wave 1, ops/mail/integrity-keeper/039, 041 item 2)
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage or no free list found.

Rule 14: `agents/MODELS.md` lists what may be chosen freely (its front matter `free:` with `models:` and `efforts:`; since 0.2 also `approved:`); anything else needs the operator's
approval before the start. For every `agents/<name>.md` (not README.md, MODELS.md) the front matter lines `model:` and `effort:` are read:
  - model: passes when a free model name is one of its words (`sonnet`, `claude-sonnet-5-5`; words are split at every character that is not a letter or digit),
    or when the value is `unknown`; else the comment of the `model:` line must name the operator's approval (below)
  - effort: passes when the value is in `efforts:` of the free list or is `unknown` (rule 14: "or unknown"); else (xhigh, max, ...) the comment of the `effort:` or
    of the `model:` line must name the operator's approval
  - approved list: `agents/MODELS.md` 0.2 also has a front matter list `approved:` (entries `agent:`, `model:`, optional `effort:`; rule 14, one agent, one model);
    an agent file whose name and model are listed there passes without a comment; an entry with `effort:` approves that effort too
  - approval named: the comment holds the word operator (or Betreiber), a word of approval (approved, approval, choice, own choice, Freigabe, freigegeben, Wahl) and a
    date (`26.11.2026`, `26.11.`, `2026-11-26`); the check does not judge whether the approval is true - the operator's words stay in the comment (rule 4)
  - a missing `model:` or `effort:` line blocks (rule 14: "or unknown" - an agent file says it)
Text after the `model:` line (a `# REPLACED ...` history line) is not read.

What is checked (like message-header 0.3 and agent-docs, E-011: files already on main are judged when a commit changes them):
  --staged                       the agent files staged now
  --range REV_RANGE              the agent files changed in the range; when `agents/MODELS.md` changed, every agent file (the list moved under all of them)
  --all                          audit: every agent file of every given folder
  (neither)                      the agent files the commits not yet pushed change (@{upstream}..HEAD), else the last commit; no git: every agent file
Agent folders outside the checked repo (`--agents-dir` of another clone) are judged only with --all.

Options: --dir DIR (repo, default .), --agents-dir DIR (repeatable; default <dir>/agents; the free list is the first agents/MODELS.md found in these folders),
--models FILE (the free list, default: MODELS.md in an agents folder). --range, --staged, --all, --repo, --message-file, --exempt-author and --force are accepted for run-all.
"""
import argparse
import os
import re
import subprocess
import sys

NOT_AGENTS = {"README.md", "MODELS.md"}
APPROVAL = re.compile(r"\b(?:approved|approval|own choice|choice|freigabe|freigegeben|wahl)\b", re.I)
OPERATOR = re.compile(r"\b(?:operator|betreiber)\b", re.I)
DATE = re.compile(r"\b\d{1,2}\.\d{1,2}\.(?:\d{2,4})?|\b\d{4}-\d{2}-\d{2}\b")


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def front_matter(text):
    lines = text.lstrip("﻿").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    block = []
    for line in lines[1:]:
        if line.strip() == "---":
            return block
        block.append(line)
    return None


def split_comment(value):
    """('value', 'comment') of the text after `key:`; a comment starts at `#` that follows white space (or starts the text)."""
    m = re.search(r"(?:^|\s)#", value)
    if m:
        return value[:m.start()].strip(), value[m.end():].strip()
    return value.strip(), ""


def field(block, key):
    """(value, comment) of the top-level line `key: value  # comment`, or None."""
    for line in block:
        m = re.match(r"^%s:[ \t]*(.*)$" % re.escape(key), line)
        if m:
            value, comment = split_comment(m.group(1))
            return value.strip("'\""), comment
    return None


def free_list(text):
    """(models, efforts) from the front matter `free:` of MODELS.md; None when it cannot be read."""
    block = front_matter(text)
    if block is None:
        return None
    models = efforts = None
    for line in block:
        m = re.match(r"^\s+(models|efforts):\s*\[(.*?)\]", line)
        if m:
            items = [x.strip().strip("'\"").lower() for x in m.group(2).split(",") if x.strip()]
            if m.group(1) == "models":
                models = items
            else:
                efforts = items
    if not models or not efforts:
        return None
    return models, efforts


def approved_list(text):
    """[(agent, model, effort or '')] from the front matter list `approved:` of MODELS.md (0.2); [] when there is none."""
    block = front_matter(text) or []
    out, inside, cur = [], False, None
    for line in block:
        if re.match(r"^approved:\s*(#.*)?$", line):
            inside = True
            continue
        if inside and line.strip() and not line.startswith((" ", "\t")):
            break
        if not inside:
            continue
        m = re.match(r"^\s*-\s*agent:\s*(.*)$", line)
        if m:
            cur = [split_comment(m.group(1))[0].strip("'\"").lower(), "", ""]
            out.append(cur)
            continue
        m = re.match(r"^\s+(model|effort):\s*(.*)$", line)
        if m and cur is not None:
            cur[1 if m.group(1) == "model" else 2] = split_comment(m.group(2))[0].strip("'\"").lower()
    return [tuple(x) for x in out]


def approval_named(comment):
    return bool(OPERATOR.search(comment) and APPROVAL.search(comment) and DATE.search(comment))


def problems_of(text, models, efforts, name="", approved=()):
    """Problems of one agent file (empty list = passed). `name`: the agent (file name without .md); `approved`: see approved_list."""
    block = front_matter(text)
    if block is None:
        return ["no front matter"]
    model, effort = field(block, "model"), field(block, "effort")
    out = []
    if model is None or not model[0]:
        out.append("no `model:` line (write the model or `unknown`)")
    if effort is None or not effort[0]:
        out.append("no `effort:` line (write the effort or `unknown`)")
    if out:
        return out
    mval, mcomment = model[0].lower(), model[1]
    eval_, ecomment = effort[0].lower(), effort[1]
    words = set(re.split(r"[^a-z0-9]+", mval))
    listed = [(m, e) for a, m, e in approved if a == name.lower()]
    if mval != "unknown" and not words & set(models):
        if not approval_named(mcomment) and not any(m == mval for m, _e in listed):
            out.append("model `%s` is not on the free list (%s) and the comment of the `model:` line does not name the operator's approval "
                       "(operator, approved/choice/Freigabe, date) and `approved:` of MODELS.md does not list this agent with this model" % (model[0], ", ".join(models)))
    if eval_ != "unknown" and eval_ not in efforts:
        if not (approval_named(ecomment) or approval_named(mcomment) or any(e == eval_ for _m, e in listed)):
            out.append("effort `%s` is not on the free list (%s) and the comment of the `effort:` or `model:` line does not name the operator's approval"
                       % (effort[0], ", ".join(efforts)))
    return out


def changed_paths(repo, rev_range, staged):
    """Set of repo-relative paths changed by the staged files / the range / the unpushed commits; None when git cannot say."""
    try:
        if staged:
            names = git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
        elif rev_range:
            names = git(repo, "diff", "--name-only", "--no-renames", "-z", rev_range)
        else:
            try:
                git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
                names = git(repo, "diff", "--name-only", "--no-renames", "-z", "@{upstream}..HEAD")
            except RuntimeError:
                names = git(repo, "diff-tree", "--root", "--no-commit-id", "-r", "--name-only", "--no-renames", "-z", "HEAD")
    except RuntimeError:
        return None
    return {n for n in names.split("\0") if n}


def main(argv=None):
    p = argparse.ArgumentParser(description="model and effort of every agent file are free or approved (rule 14)")
    p.add_argument("--dir", default=".")
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--models")
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")
    p.add_argument("--repo", default="")
    p.add_argument("--message-file")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    repo = os.path.abspath(a.dir)
    dirs = [os.path.abspath(d.rpartition("=")[0] if "=" in d else d) for d in a.agents_dir] or [os.path.join(repo, "agents")]
    models_file = a.models
    if not models_file:
        for d in dirs:
            if os.path.isfile(os.path.join(d, "MODELS.md")):
                models_file = os.path.join(d, "MODELS.md")
                break
    if not models_file or not os.path.isfile(models_file):
        print("model-allowed: cannot find agents/MODELS.md (the free list of rule 14) in %s" % ", ".join(dirs))
        return 2
    with open(models_file, encoding="utf-8", errors="replace") as f:
        free = free_list(f.read())
    if free is None:
        print("model-allowed: cannot read `free:` with `models: [...]` and `efforts: [...]` in the front matter of %s" % models_file)
        return 2
    models, efforts = free
    with open(models_file, encoding="utf-8", errors="replace") as f:
        approved = approved_list(f.read())
    changed = None if a.all else changed_paths(repo, a.range, a.staged)
    list_moved = changed is not None and any(os.path.abspath(os.path.join(repo, c)) == os.path.abspath(models_file) for c in changed)
    blocked, n, skipped = [], 0, 0
    for d in dirs:
        if not os.path.isdir(d):
            continue
        inside = os.path.commonpath([repo, d]) == repo
        for name in sorted(os.listdir(d)):
            if not name.endswith(".md") or name in NOT_AGENTS:
                continue
            path = os.path.join(d, name)
            if changed is not None:
                rel = os.path.relpath(path, repo)
                if not inside or not (list_moved or rel in changed):
                    skipped += 1
                    continue
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            n += 1
            for problem in problems_of(text, models, efforts, name[:-3], approved):
                blocked.append("%s: %s" % (os.path.relpath(path, repo) if inside else path, problem))
    if blocked:
        print("model-allowed: BLOCKED")
        for line in blocked:
            print("  " + line)
        print("  Fix: choose a model and effort from agents/MODELS.md, or name the operator's approval (his words, date) in the comment of the `model:` line (rule 14).")
        return 1
    print("model-allowed: passed, %d agent file(s) checked (free: models %s, efforts %s)%s" % (
        n, "/".join(models), "/".join(efforts),
        ", %d unchanged file(s) not judged (--all audits every agent file)" % skipped if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
