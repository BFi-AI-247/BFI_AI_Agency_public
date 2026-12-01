#!/usr/bin/env python3
"""Check: token-patterns  (rule 10 "an incident becomes a check"; M5 of ops/mail/secretary/225, need ops/queue/secretary/20261201-sec-48)

Maintained by: integrity-keeper
In run-all: no (version 0.1 lies in checks/planned/ until role-master lists it in `maintains:` of agents/integrity-keeper.md and in the README cell; then `git mv` into checks/ and this line says yes - sec-48, delivery names the steps)
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage or git cannot be read.

Incident: a plain-text access token stood in the comment block of an example script that was analysed for the Agency. It was never copied into
any repo; the operator revokes it. A token that reaches a commit is readable by everyone who can read the repo and stays in its history,
so the only safe place to stop it is before the commit: this check blocks it.

It reads every line a commit ADDS, in every text file (messages, docs, scripts, state files alike), and the commit message itself.
It judges each commit alone, never the net change of a range: a token added in one commit and removed in the next is still in the history
that gets pushed. Old lines of a file are not read again (rule 6: the commit that wrote them was judged then; `--all` is the audit).

Blocks (patterns, written in this source as fragments so that the check does not block itself and needs no exemption):
  T1 GitHub token: one of the prefixes `github_pat_`, `ghp_`, `gho_`, `gpo_`, `ghu_`, `ghs_`, `ghr_` followed by a body of at least 20
     characters (letters and digits, for `github_pat_` also `_`), not directly behind a letter or digit.
  T2 private key header: `-----BEGIN`, optional words in capitals, `PRIVATE KEY` (RSA, EC, OPENSSH, ENCRYPTED, PGP ... all kinds).

What does NOT block, on purpose: the bare prefix in prose (K4 documents name the prefixes, e.g. the order of this check and message 225), the
sentence "-----BEGIN ... PRIVATE KEY" with dots or an ellipsis, and a placeholder or a name. A body counts as a token only when it looks like
one: at least 8 different characters and at least one digit, one capital and one small letter (a real token is random base 62 - the chance that
one lacks a class is below one in a hundred million). So `ghp_` plus a row of `x` (the way to write an example) and a snake_case identifier
that happens to start with a prefix pass. Not covered, a limit and not a promise: other kinds of secrets (cloud keys, passwords, tokens of other
services), a token split over two lines, a token in an encoded blob. The check is a net under the writer's care, not a replacement for it.

The message names file, line, rule, pattern kind and the commit - never the match itself (a message must not repeat a secret). Fix: remove the
secret and keep it out of the text; a commit that is not pushed yet is your own and may be rewritten before the push (never a pushed one,
never with `--amend` in a shared repo); a token that was pushed or only written into a file of the Agency must be revoked by the operator
(report it as a request to secretary, K4 `ops/mail/secretary/`).

What is read:
  --staged                   the lines staged now, and the commit message in --message-file (commit-msg hook, run-all --staged --message-file "$1")
  --range REV_RANGE          every non-merge commit of the range (git log syntax; `A..B`, `-3 HEAD`; `HEAD` = whole history), its added lines and message
  --all                      audit: the whole history, every added line and every message (old finds block - read them as a backlog)
  --message-file FILE        one commit message (also without --staged)
  (nothing)                  the commits not yet pushed (@{upstream}..HEAD), else the last commit

Options: --dir DIR (repo, default .). --agents-dir, --exempt-author, --repo, --exclude and --force are accepted for run-all and have no effect
here: there is no author, file or `--force` that a secret is excused by.
"""
import argparse
import os
import re
import subprocess
import sys

# The prefixes are cut in two so that no line of this file (nor of its test) holds a token pattern.
PREFIXES = ["github" + "_pat_", "gh" + "p_", "gh" + "o_", "gp" + "o_", "gh" + "u_", "gh" + "s_", "gh" + "r_"]
MIN_BODY = 20
TOKEN = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(p) for p in PREFIXES) + r")([A-Za-z0-9_]{%d,})" % MIN_BODY)
KEY = re.compile("-----" + "BEGIN" + r"(?: [A-Z0-9]+)* PRIVATE" + " KEY")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
RULES = {
    "T1": "GitHub access token (prefix %s)",
    "T2": "private key header",
}


def looks_like_token(body):
    """A body that is random base 62 (digit, capital, small letter, 8 different characters)."""
    if len(set(body)) < 8:
        return False
    return bool(re.search(r"[0-9]", body) and re.search(r"[A-Z]", body) and re.search(r"[a-z]", body))


def findings_in(text):
    """[(rule, detail)] of the secrets in one line of text (the match itself is never returned)."""
    found = []
    for m in TOKEN.finditer(text):
        body = m.group(2)
        # a classic token has no `_` in its body: the match may run on into a following identifier; judge the part before `_`
        # for the classic prefixes, the whole body for the fine-grained one
        if m.group(1) != PREFIXES[0]:
            body = body.split("_")[0]
            if len(body) < MIN_BODY:
                continue
        if looks_like_token(body):
            found.append(("T1", RULES["T1"] % m.group(1)))
    if KEY.search(text):
        found.append(("T2", RULES["T2"]))
    return found


def git(repo, *args):
    r = subprocess.run(["git", "-c", "core.quotepath=false", "-C", repo] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def parse_patch(patch, label):
    """From `git diff -U0` / `git log -p -U0 --format=commit %H` output: [(label, path, line number, text)] of every added line.
    A header `commit <40 hex>` sets the label (short hash); deleted files and binary files have no added lines."""
    out = []
    path, cur, in_hunk = None, 0, False
    for raw in patch.split("\n"):
        if re.match(r"^commit [0-9a-f]{40}$", raw):
            label, path, in_hunk = raw[7:14], None, False
            continue
        if raw.startswith("diff --git "):
            path, in_hunk = None, False
            continue
        if not in_hunk and raw.startswith("+++ "):
            target = raw[4:].split("\t")[0]
            path = target[2:] if target.startswith("b/") else None
            continue
        m = HUNK.match(raw)
        if m:
            in_hunk, cur = True, int(m.group(1))
            continue
        if in_hunk and raw.startswith("+") and path:
            out.append((label, path, cur, raw[1:].rstrip("\r")))
            cur += 1
    return out


def default_range(repo):
    try:
        git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
        return "@{upstream}..HEAD"
    except RuntimeError:
        return "-1 HEAD"


def read_lines(repo, rev_range, staged, all_history, message_file):
    """(added lines, messages): added = [(label, path, n, text)], messages = [(label, text)]."""
    added, messages = [], []
    if staged:
        added += parse_patch(git(repo, "diff", "--cached", "-U0", "-M"), "staged")
    else:
        tokens = ("HEAD" if all_history else (rev_range or default_range(repo))).split()
        added += parse_patch(git(repo, "log", "--no-merges", "-p", "-U0", "-M", "--format=commit %H", "--root", *tokens), "?")
        log = git(repo, "log", "--no-merges", "--format=%h%x00%B%x01", "--root", *tokens)
        for chunk in log.split("\x01"):
            if "\x00" in chunk:
                label, body = chunk.split("\x00", 1)
                messages.append((label.strip(), body))
    if message_file:
        with open(message_file, encoding="utf-8", errors="replace") as f:
            messages.append(("message file", f.read()))
    return added, messages


def main(argv=None):
    p = argparse.ArgumentParser(description="blocks commits that add a GitHub token or a private key header")
    p.add_argument("--dir", default=".")
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")
    p.add_argument("--message-file")
    p.add_argument("--exclude", action="append", default=[])
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--repo", default="")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    repo = os.path.abspath(a.dir)
    try:
        added, messages = read_lines(repo, a.range, a.staged, a.all, a.message_file)
    except (RuntimeError, OSError) as e:
        print("token-patterns: cannot read the changes: %s" % e)
        return 2
    blocked = []
    for label, path, n, text in added:
        for rule, what in findings_in(text):
            blocked.append("  %s:%d: %s %s (%s)" % (path, n, rule, what, label))
    for label, body in messages:
        for n, text in enumerate(body.split("\n"), 1):
            for rule, what in findings_in(text):
                blocked.append("  commit message line %d: %s %s (%s)" % (n, rule, what, label))
    if blocked:
        print("token-patterns: BLOCKED")
        for line in blocked:
            print(line)
        print("  The match is not shown on purpose. Remove the secret from the text; a token that left your machine (pushed, or written into a file of "
              "the Agency) must be revoked by the operator: ask secretary (K4 ops/mail/secretary/). Unpushed own commit: rewrite it before the push, never a pushed one.")
        return 1
    print("token-patterns: passed, %d added line(s) and %d commit message(s) read%s" % (
        len(added), len(messages), " (whole history, --all)" if a.all else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
