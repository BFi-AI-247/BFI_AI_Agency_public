#!/usr/bin/env python3
"""Check: no-delete  (Kanon 4.1, rule 6 "Delete nothing"; P1 of K4 docs/rule-keeper/regeln-mechanik.md 0.1)

Maintained by: integrity-keeper
In run-all: no (version 0.1 lies in checks/planned/ until role-master lists it in `maintains:` of agents/integrity-keeper.md and in the README cell - Run 028 wave 1, ops/mail/integrity-keeper/039, 041 item 2)
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.

Rule 6: what no longer holds is marked as replaced and the new state is added - a commit deletes no file. Every non-merge commit of the
checked range is read with `git diff-tree --name-status -M`: a path with status D blocks. A rename (R, also with edits, similarity
at least 50 %) is no deletion, a copy is none either. Not looked at: lines removed inside a file (the Kanon asks for "marked as replaced"
in the text; that is a judgment, not a yes or no) and branches (preview branches may be overwritten; branch protection is a setting of the
repo, adapters/github/, tool-master).

Not deletions (generated, not content; named in the summary): files under a folder `__pycache__` and files `*.pyc`. Anything else that must go
needs `--allow GLOB` on the command line (repeatable; `*` = within one folder level, `**` = any depth); there is no allow list in the repo,
so a deletion is a decision that is visible in the call.

What is checked:
  --staged               the deletions staged now (commit-msg or pre-commit hook)
  --range REV_RANGE      every non-merge commit in the range (git rev-list syntax; `HEAD` = whole history); `A..B`
  --all                  audit: the whole history (same as --range HEAD); old deletions block - read the list as a backlog
  (neither)              the commits not yet pushed (@{upstream}..HEAD), else the last commit

Options: --dir DIR (repo, default .), --allow GLOB (repeatable), --find-renames N (similarity in percent, default 50),
--exempt-author NAME (repeatable). --message-file, --repo, --agents-dir and --force are accepted for run-all and have no effect here.
"""
import argparse
import os
import re
import subprocess
import sys


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def glob_regex(pattern):
    """`*` = within one folder level, `**` = any depth (also nothing), `?` = one character."""
    out, i = "", 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
            continue
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
            continue
        out += "[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c)
        i += 1
    return re.compile("^" + out + "$")


def is_cache(path):
    """Generated Python caches are no content (K4 f1e9463 removed tracked ones)."""
    return "__pycache__" in path.split("/") or path.endswith(".pyc")


def parse_status(raw):
    """`git ... --name-status -z` output -> [(status letter, path)] for D entries only; R and C take two paths and are skipped."""
    parts = raw.split("\0")
    deleted, i = [], 0
    while i < len(parts) and parts[i]:
        status = parts[i]
        if status[0] in "RC":
            i += 3
        else:
            if status[0] == "D" and i + 1 < len(parts):
                deleted.append(parts[i + 1])
            i += 2
    return deleted


def commit_deletions(repo, rev, rename):
    raw = git(repo, "diff-tree", "--root", "-r", "--no-commit-id", "--name-status", "-z", "--find-renames=%d%%" % rename, rev)
    return parse_status(raw)


def staged_deletions(repo, rename):
    return parse_status(git(repo, "diff", "--cached", "--name-status", "-z", "--find-renames=%d%%" % rename))


def commits_in_range(repo, rev_range):
    """[(hash, author, subject)] of the non-merge commits; the default range is the unpushed commits, else the last one."""
    if rev_range is None:
        try:
            git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
            rev_range = "@{upstream}..HEAD"
        except RuntimeError:
            rev_range = "-1 HEAD"
    out = []
    for h in git(repo, "rev-list", "--no-merges", *rev_range.split()).split():
        out.append((h, git(repo, "log", "-1", "--format=%an", h).strip(), git(repo, "log", "-1", "--format=%s", h).strip()))
    return out


def judge(deleted, allow):
    """Split deleted paths into (blocked, caches, allowed)."""
    blocked, caches, allowed = [], [], []
    for path in deleted:
        if is_cache(path):
            caches.append(path)
        elif any(a.match(path) for a in allow):
            allowed.append(path)
        else:
            blocked.append(path)
    return blocked, caches, allowed


def main(argv=None):
    p = argparse.ArgumentParser(description="a commit deletes no file (rule 6)")
    p.add_argument("--dir", default=".")
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")
    p.add_argument("--allow", action="append", default=[])
    p.add_argument("--find-renames", type=int, default=50)
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--message-file")  # accepted for run-all; no effect
    p.add_argument("--repo", default="")  # accepted for run-all; no effect
    p.add_argument("--agents-dir", action="append", default=[])  # accepted for run-all; no effect
    p.add_argument("--force", action="store_true")  # accepted for run-all; no effect
    a = p.parse_args(argv)
    if a.all and not a.range:
        a.range = "HEAD"
    repo = os.path.abspath(a.dir)
    allow = [glob_regex(x) for x in a.allow]
    blocked, n_commits, n_cache, n_allowed = [], 0, 0, 0
    try:
        if a.staged:
            b, c, al = judge(staged_deletions(repo, a.find_renames), allow)
            n_cache, n_allowed = len(c), len(al)
            blocked += ["staged: %s" % x for x in b]
            n_commits = 1
        else:
            for h, author, _subject in commits_in_range(repo, a.range):
                if author and author in a.exempt_author:
                    continue
                n_commits += 1
                b, c, al = judge(commit_deletions(repo, h, a.find_renames), allow)
                n_cache += len(c)
                n_allowed += len(al)
                blocked += ["%s: %s" % (h[:12], x) for x in b]
    except RuntimeError as e:
        print("no-delete: cannot read commits: %s" % e)
        return 2
    if blocked:
        print("no-delete: BLOCKED")
        for line in blocked:
            print("  deleted " + line)
        print("  Fix: rule 6 - keep the file and mark it as replaced in its first lines; a move is a rename (git mv), not a deletion.")
        return 1
    note = ""
    if n_cache:
        note += "; %d generated cache file(s) not counted" % n_cache
    if n_allowed:
        note += "; %d deletion(s) allowed by --allow" % n_allowed
    print("no-delete: passed, %d commit(s) checked%s" % (n_commits, note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
