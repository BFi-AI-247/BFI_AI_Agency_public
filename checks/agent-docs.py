#!/usr/bin/env python3
"""Check: agent-docs  (skill agency-docs, rules F1-F7; K4 CHANGELOG K-010 to K-014; request ops/mail/integrity-keeper/034, order 035)

Maintained by: integrity-keeper
In run-all: yes (old lines are not read, so the 64 files that still hold the old form do not block)
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage or git cannot be read.

The mechanical part of the form of files that agents load. It reads only the lines a commit ADDS (a new file counts as all added),
never the old lines of a file: rewriting a file is the moment to change its form, not every commit that touches it.
A line that the same change removes elsewhere (the text of a SKILL.md moved word for word into references/, a rename with edits) is old text that
moved, not an added line: it is not read (skills/README.md blueprint; run 025 order „Text wandert beim Umbau wortgleich“). Text that comes from
another repository or from outside the change counts as new.
A line that the change only edits keeps its old beginning: what a changed line has in common with the old line it replaces, from the start of the line
(the old prefix, e.g. "**Start:**" or a list number), is old text. A rule counts as broken only when the new line holds more of the offence than that
unchanged beginning does (D3: more `**` pairs, D4: more tags, D2: more `<!--`; D5: the number is not in the unchanged beginning). D1 (trailing space)
is always the new end of the line and always counts. Which old line a new one replaces: in one hunk of the diff the removed line with the longest common beginning,
each old line used once. A line added without an old line to replace, or whose offence stands behind the common beginning, is new and blocks as before.

Files in scope (paths relative to the repo root):
  AGENTS.md, CLAUDE.md (any folder) · agents/*.md · skills/*/SKILL.md · skills/*/references/**/*.md · README.md of a folder
  (not the root README.md, which is the operator's; not docs/, not ops/mail/) · ops/state/*.md
  Not in scope: messages (ops/mail/), German documents for the operator (docs/), CHANGELOG.md, RATIONALE.md, skills/*/CHANGELOG.md.
  `--exclude GLOB` (repeatable, fnmatch on the path) removes more, e.g. the product READMEs of another repo (`--exclude 'datamart/*'`).

Blocks, on an added line, never inside the YAML front matter at the top of the file, never inside a fenced code block
(``` or ~~~), and - for D2 to D4 - never inside code marks (`...` or ``...``, also over several lines of one paragraph) or inside the operator's quote „...“ (rule 4: his words
stay as he wrote them, K-010 quotes a `<name>`):
  D1 trailing space or tab                                   (F3)
  D2 `<!--`  an HTML comment                                 (F4)
  D3 `**`    bold (also a bare glob such as checks/**)       (F4, F5)
  D4 `<` ... `>` an HTML tag or a placeholder like <name> that the rendered view hides   (F4, F5)
  D5 AGENTS.md only: a line that starts with a list number `N.` (F2)
Not blocked, on purpose: `~~...~~` (rule 6: replaced text, F1), a single `*`, `<-`, `->`, `<=`, `a < b`,
`a<b`. F1, F6 and F7 are judgment and stay with the writer. The message names file, line, rule and the fix
"write it in the form of skill agency-docs F<n>".

What is read:
  --range REV_RANGE          `A..B` or `A...B`: the net change from A to B (a line added and removed again inside the range is not read);
                             anything else (`HEAD` = whole history, `-1 HEAD`): the lines each commit adds
  --staged                   the lines staged now (commit-msg hook, run-all --staged)
  (neither)                  the commits not yet pushed (@{upstream}..HEAD), else the last commit
  --all                      audit: every line of every file in scope in the work tree (the old files block; run it to see the backlog)

Options: --dir DIR (repo, default .), --exclude GLOB. --agents-dir, --exempt-author, --force, --repo and --message-file are accepted for run-all and
have no effect here.
"""
import argparse
import fnmatch
import os
import re
import subprocess
import sys

RULES = {
    "D1": ("trailing space or tab", "F3", "remove the spaces at the end of the line (no line break made of two spaces)"),
    "D2": ("HTML comment `<!--`", "F4", "no HTML comment; the history of a file goes to its change log"),
    "D3": ("`**` (bold)", "F4", "no bold; put a glob or a name with `*` in code marks (F5)"),
    "D4": ("`<...>` outside code marks (HTML tag or placeholder)", "F4/F5", "put the placeholder or path in code marks, e.g. `<name>`"),
    "D5": ("line starts with a list number", "F2", "an item that other files cite by number is a heading: `### Rule N - Title.`, text below"),
}

CODE_SPAN = re.compile(r"(`+)(.+?)\1")
OPERATOR_QUOTE = re.compile("„[^“\n]*“")   # the operator's words stay as he wrote them (rule 4), also with a <name> in them
TAG = re.compile(r"(?<![A-Za-z0-9])<[A-Za-z/!][^<>\n]*>")
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
LIST_NUMBER = re.compile(r"^\s*\d+\.[ \t]")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def in_scope(path, excludes=()):
    """True when the (repo-relative, forward-slash) path is a file whose form this check judges."""
    if any(fnmatch.fnmatch(path, g) for g in excludes):
        return False
    base = path.rsplit("/", 1)[-1]
    if path.startswith("docs/") or path.startswith("ops/mail/"):
        return False
    if base in ("AGENTS.md", "CLAUDE.md"):
        return True
    if re.match(r"^agents/[^/]+\.md$", path):
        return True
    if re.match(r"^skills/[^/]+/SKILL\.md$", path) or re.match(r"^skills/[^/]+/references/.+\.md$", path):
        return True
    if re.match(r"^ops/state/[^/]+\.md$", path):
        return True
    return base == "README.md" and "/" in path


def skipped_lines(text):
    """Line numbers (1-based) that are not judged: the YAML front matter at the top and everything inside fenced code blocks
    (the fence lines too)."""
    lines = text.replace("\r\n", "\n").split("\n")
    skip = set()
    i = 0
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() == "---":
                skip.update(range(1, j + 2))
                i = j + 1
                break
    fence = None
    for n in range(i, len(lines)):
        m = FENCE.match(lines[n])
        if fence is None:
            if m:
                fence = (m.group(1)[0], len(m.group(1)))
                skip.add(n + 1)
        else:
            skip.add(n + 1)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not lines[n].strip().lstrip("`~"):
                fence = None
    return skip


def bare_lines(lines, skip):
    """The lines with code marks cut out, also a code span that runs over several lines of one paragraph (markdown ends a span
    at a blank line). Returns one string per line, same numbering; lines in `skip` are returned unchanged."""
    out = list(lines)
    n = 0
    while n < len(lines):
        if (n + 1) in skip or not lines[n].strip():
            n += 1
            continue
        m = n
        while m < len(lines) and (m + 1) not in skip and lines[m].strip():
            m += 1
        text = "\n".join(lines[n:m])
        text = re.sub(r"(`+)(.+?)\1", lambda mo: "\n" * mo.group(0).count("\n"), text, flags=re.S)
        parts = text.split("\n")
        # a span that swallowed newlines leaves fewer parts; pad so the numbering holds
        parts += [""] * ((m - n) - len(parts))
        out[n:m] = parts[:m - n]
        n = m
    return [OPERATOR_QUOTE.sub("", b) if i + 1 not in skip else b for i, b in enumerate(out)]


def line_problems(path, line, bare=None, old=None):
    """Rules (D1..D5) broken by one line of text (no line break). Code marks are cut out for D2 to D4 (`bare`: the line already cut,
    see bare_lines; default: cut within this one line). `old`: the old line this one replaces in the change (see the head): what the two lines
    have in common from the start is old text, so D2 to D5 count only when the new line holds more of the offence than that beginning;
    D1 (the end of the new line) always counts."""
    line = line.rstrip("\r\n")
    found = []
    if line.endswith((" ", "\t")):
        found.append("D1")
    bare = OPERATOR_QUOTE.sub("", CODE_SPAN.sub("", line)) if bare is None else bare
    kept = ""
    if old is not None:
        kept = line[:common_prefix(line, old.rstrip("\r\n"))]
    kbare = OPERATOR_QUOTE.sub("", CODE_SPAN.sub("", kept))   # the beginning judged alone (a span left open in it stays unjudged: conservative)
    if bare.count("<!--") > kbare.count("<!--"):
        found.append("D2")
    if bare.count("**") > kbare.count("**"):
        found.append("D3")
    if "D2" not in found and len(TAG.findall(bare)) > len(TAG.findall(kbare)):
        found.append("D4")
    if path.rsplit("/", 1)[-1] == "AGENTS.md" and LIST_NUMBER.match(line) and not (kept and LIST_NUMBER.match(kept)):
        found.append("D5")
    return found


def git(repo, *args):
    r = subprocess.run(["git", "-c", "core.quotepath=false", "-C", repo] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def common_prefix(a, b):
    """Length of the common beginning of two strings."""
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def pair_lines(old_lines, new_lines):
    """Pair each new line of one hunk with the removed line it most likely replaces: the longest common beginning (at least one
    character), each old line used once. Returns {index in new_lines: old line}."""
    cands = []
    for ni, nl in enumerate(new_lines):
        for oi, ol in enumerate(old_lines):
            k = common_prefix(nl, ol)
            if k:
                cands.append((-k, ni, oi))
    cands.sort()
    pairs, used_new, used_old = {}, set(), set()
    for _, ni, oi in cands:
        if ni in used_new or oi in used_old:
            continue
        pairs[ni] = old_lines[oi]
        used_new.add(ni)
        used_old.add(oi)
    return pairs


def parse_patch(patch, label):
    """From `git diff -U0` / `git log -p -U0` output return (changes, removed, olds): changes = [(label, path, [line numbers added in the
    new file])], removed = {label: set of removed lines, trailing whitespace cut}, olds = {(label, path, line number): the removed line of the
    same hunk that the added line most likely replaces}. A header line `commit <hash>` (log) changes the label."""
    path, nums, in_hunk = None, [], False
    out, removed, olds = [], {}, {}
    hunk_old, hunk_new = [], []   # removed lines and (line number, text) of added lines of the open hunk

    def close_hunk():
        if path and hunk_old and hunk_new:
            for ni, old in pair_lines(hunk_old, [t for _, t in hunk_new]).items():
                olds[(label, path, hunk_new[ni][0])] = old
        hunk_old.clear()
        hunk_new.clear()

    cur = 0
    for raw in patch.split("\n"):
        if raw.startswith("commit ") and re.match(r"^commit [0-9a-f]{40}", raw):
            close_hunk()
            if path and nums:
                out.append((label, path, nums))
            path, nums, in_hunk = None, [], False
            label = raw[7:14]
            continue
        if raw.startswith("diff --git "):
            close_hunk()
            if path and nums:
                out.append((label, path, nums))
            path, nums, in_hunk = None, [], False
            continue
        if not in_hunk and raw.startswith("+++ "):
            target = raw[4:].split("\t")[0]
            path = target[2:] if target.startswith("b/") else None  # /dev/null: deleted file
            continue
        m = HUNK.match(raw)
        if m:
            close_hunk()
            in_hunk = True
            if path:
                start = int(m.group(1))
                count = 1 if m.group(2) is None else int(m.group(2))
                nums.extend(range(start, start + count))
                cur = start
            continue
        if in_hunk and raw.startswith("-"):
            removed.setdefault(label, set()).add(raw[1:].rstrip())
            hunk_old.append(raw[1:].rstrip("\r"))
        elif in_hunk and raw.startswith("+"):
            hunk_new.append((cur, raw[1:].rstrip("\r")))
            cur += 1
    close_hunk()
    if path and nums:
        out.append((label, path, nums))
    return out, removed, olds


def content_at(repo, rev, path):
    """Text of a file at a revision ('' = index, None = work tree)."""
    if rev is None:
        with open(os.path.join(repo, path), encoding="utf-8", errors="replace") as f:
            return f.read()
    return git(repo, "show", "%s:%s" % (rev, path))


def added_lines(repo, rev_range, staged, excludes):
    """[(label, path, lineno, text, text without code marks, old line it replaces or None)] of the lines the range / the index adds, in files in scope."""
    changes = []  # (label, path, nums, rev)
    removed, olds = {}, {}
    if staged:
        found, removed, olds = parse_patch(git(repo, "diff", "--cached", "-U0", "-M"), "staged")
        for label, path, nums in found:
            changes.append((label, path, nums, ""))
    else:
        if rev_range is None:
            try:
                git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
                rev_range = "@{upstream}..HEAD"
            except RuntimeError:
                rev_range = "-1 HEAD"
        tokens = rev_range.split()
        if len(tokens) == 1 and re.search(r"\.\.\.?", tokens[0]) and not tokens[0].startswith("-"):
            tip = re.split(r"\.\.\.?", tokens[0])[1] or "HEAD"
            found, removed, olds = parse_patch(git(repo, "diff", "-U0", "-M", tokens[0]), rev_range)
            for label, path, nums in found:
                changes.append((label, path, nums, tip))
        else:
            patch = git(repo, "log", "--no-merges", "-p", "-U0", "-M", "--format=commit %H", "--root", *tokens)
            found, removed, olds = parse_patch(patch, "?")
            for label, path, nums in found:
                changes.append((label, path, nums, label))
    out = []
    cache = {}
    for label, path, nums, rev in changes:
        if not in_scope(path, excludes):
            continue
        key = (rev, path)
        if key not in cache:
            try:
                text = content_at(repo, rev, path)
            except RuntimeError:
                continue
            lines, skip = text.replace("\r\n", "\n").split("\n"), skipped_lines(text)
            cache[key] = (lines, skip, bare_lines(lines, skip))
        lines, skip, bare = cache[key]
        for n in nums:
            if n in skip or n > len(lines):
                continue
            if lines[n - 1].strip() and lines[n - 1].rstrip() in removed.get(label, ()):
                continue  # a line moved from another place of the same change (a split of a file, a rename with edits): old text
            out.append((label, path, n, lines[n - 1], bare[n - 1], olds.get((label, path, n))))
    return out


def all_lines(repo, excludes):
    out = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), repo).replace(os.sep, "/")
            if not f.endswith(".md") or not in_scope(rel, excludes):
                continue
            text = content_at(repo, None, rel)
            lines, skip = text.replace("\r\n", "\n").split("\n"), skipped_lines(text)
            bare = bare_lines(lines, skip)
            for n, line in enumerate(lines, 1):
                if n not in skip:
                    out.append(("work tree", rel, n, line, bare[n - 1], None))
    return sorted(out)


def main(argv=None):
    p = argparse.ArgumentParser(description="form of files that agents load (skill agency-docs), added lines only")
    p.add_argument("--dir", default=".")
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")
    p.add_argument("--exclude", action="append", default=[])
    p.add_argument("--agents-dir", action="append", default=[])  # accepted for run-all; no effect here
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--message-file")
    p.add_argument("--repo", default="")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    repo = os.path.abspath(a.dir)
    try:
        lines = all_lines(repo, a.exclude) if a.all else added_lines(repo, a.range, a.staged, a.exclude)
    except (RuntimeError, OSError) as e:
        print("agent-docs: cannot read the changes: %s" % e)
        return 2
    blocked, seen = [], set()
    for label, path, n, text, bare, old in lines:
        seen.add(path)
        for rule in line_problems(path, text, bare, old):
            what, f, fix = RULES[rule]
            blocked.append("  %s:%d: %s %s (%s) - %s - write it in the form of skill agency-docs %s" % (
                path, n, rule, what, label, fix, f.split("/")[0]))
    if blocked:
        print("agent-docs: BLOCKED")
        for line in blocked:
            print(line)
        print("  Fix: change only the lines named above; the form is in skill agency-docs (rules F1-F7). Old lines are not read.")
        return 1
    print("agent-docs: passed, %d added line(s) in %d file(s) of the scope checked%s" % (
        len(lines), len(seen), " (whole files, --all)" if a.all else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
