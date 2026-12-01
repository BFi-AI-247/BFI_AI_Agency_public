#!/usr/bin/env python3
"""Check: message-header  (Kanon 4.0, G5: "Every message has a complete header")

Maintained by: integrity-keeper
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.
Version 0.3 default range, see below (0.2: Integrity_Keeper_Lauf_20261125-210806, 2026-11-25, order ops/mail/integrity-keeper/023 point 3 and 022 finding 2):
two forms, chosen by the time in `Datum/Uhrzeit` against the go (2026-11-25 19:56 CET, K4 CHANGELOG K-008).

Messages are the files `<mail-dir>/<inbox>/NNN_von_<sender>_<topic>.md` (K4: ops/mail/<agent>/; the archive archive_repo
post/<role>/ - pass it with --mail-dir). Fields follow K4 skills/mail/SKILL.md ("Header after the Go" and "Header until the
Go"); the header is the block of `Key: value` lines at the top of the file, up to the first empty line (indented lines
continue the value above).

Form "after the go" (Datum/Uhrzeit from the go on, or not readable and no Regelstand `kanon_NN ...` - the strict form is the default):
  required  Nummer, Postfach, Von, An, Art, Thema, Datum/Uhrzeit, RUN-ID, Antwort auf, Regelstand
  forbidden Vorgänger-Hash (the hash chain ended with Kanon 4.0, K4 ops/mail/README.md)
  Regelstand  `<x.y> · Logstand: K-NNN · Erfahrungsstand: E-NNN` (or a dash for the last), e.g. `4.0 · Logstand: K-008 · ...`
Form "archive" (Datum/Uhrzeit before the go: messages written under Kanon 3.4 and moved byte for byte by `mail.py migrate`;
the old rules applied when they were written). By default they are counted and not checked (`--archive` checks them with
the old rules: Vorgänger-Hash required, Regelstand `kanon_01 <x.y>` with `Logstand: L-NNN`).
Messages in the legacy Markdown form of the old inboxes (`# 015 · post/<folder>/`, no header lines; migrated unchanged)
count as archive as well.
Both forms:
  Nummer          three digits, equal to NNN in the file name
  Postfach        equal to the name of the inbox folder (case and '-'/'_' ignored)
  Art             starts with one of: Auftrag, Anfrage, Befund, Quittung, Lieferung, Information, Berichtigung,
                  Werkzeug-Erfahrung (text after it, e.g. a reason in brackets, is allowed)
  Datum/Uhrzeit   YYYY-MM-DD HH:MM:SS CET|CEST (gemessen)  - or (Kontextangabe, nicht gemessen)
  Antwort auf     a file name/path, or the dash '-' / en dash
  Thema, Von, An (after the go), RUN-ID: not empty
Fields may be relaxed with --optional NAME[,NAME] (in both forms). Extra fields are allowed. README.md files and files
without the pattern NNN_ are skipped.

What is checked (version 0.3, Integrity_Keeper_Lauf_20261126-124258, order ops/mail/integrity-keeper/035 item 2 - a message is judged when a
commit adds or changes it, by the rules of that time; messages already on main stay unchanged, rule 6, and a later rule or check does not block them):
  --range REV_RANGE | --staged   only message files changed in the range / staged (git)
  (neither)                      the message files the commits not yet pushed change (@{upstream}..HEAD), else the last commit; when git cannot say
                                 (no repository, no commit) every message file under --mail-dir
  --all                          audit: every message file under --mail-dir, old ones too (they block with the rules of today - read the list as a backlog)

Options: --dir DIR (repo, default .), --mail-dir DIR (default <dir>/ops/mail), --optional, --archive, --all, --go "YYYY-MM-DD HH:MM:SS",
--message-file, --repo and --agents-dir are accepted for run-all; --message-file, --repo and --agents-dir have no effect here.
"""
import argparse
import os
import re
import subprocess
import sys

GO = "2026-11-25 19:56:00"  # CET, K4 CHANGELOG K-008; messages timed before it are "archive"
REQUIRED = ["Nummer", "Postfach", "Von", "Art", "Thema", "Datum/Uhrzeit", "RUN-ID", "Antwort auf",
            "Vorgänger-Hash", "Regelstand"]          # form "archive" (Kanon 3.4, until the go)
REQUIRED_NEW = ["Nummer", "Postfach", "Von", "An", "Art", "Thema", "Datum/Uhrzeit", "RUN-ID", "Antwort auf",
                "Regelstand"]                         # form "after the go" (Kanon 4.0, skills/mail 0.3)
ARTEN = ["Auftrag", "Anfrage", "Befund", "Quittung", "Lieferung", "Information", "Berichtigung",
         "Werkzeug-Erfahrung"]
DASH = "[-–—]"
FILE = re.compile(r"^(\d{3})_von_.+\.md$")
FIELD = re.compile(r"^([^:\n]+):[ \t]*(.*?)[ \t]*$")
TIME = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} (?:CET|CEST) \((?:gemessen|Kontextangabe, nicht gemessen)\)$")
HASH = re.compile(r"^(?:sha256 [0-9a-f]{64}|%s)(?:\s.*)?$" % DASH)
STAND = re.compile(r"^kanon_\d+ \d+\.\d+\b.*\bLogstand: L-\d+\b.*\bErfahrungsstand: (?:E-\d+|%s)" % DASH)
STAND_NEW = re.compile(r"^\d+\.\d+\b.*\bLogstand: K-\d+\b.*\bErfahrungsstand: (?:E-\d+|%s)" % DASH)
TIME_HEAD = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\b")
ART = re.compile(r"^(?:%s)(?![\w-])" % "|".join(re.escape(a) for a in ARTEN))


def header_of(text):
    """Return {field: value} of the header block (first block of Key: value lines)."""
    fields, last = {}, None
    for line in text.lstrip("﻿").splitlines():
        if not line.strip():
            if fields:
                break
            continue
        if line[0] in " \t" and last:  # continuation of a wrapped value
            fields[last] = (fields[last] + " " + line.strip()).strip()
            continue
        m = FIELD.match(line)
        if not m:
            break
        last = m.group(1).strip()
        fields.setdefault(last, m.group(2))
    return fields


def norm(name):
    return re.sub(r"[-_ ]", "", name).lower()


LEGACY = re.compile(r"^\s*# \d{3} · post/", re.M)


def is_legacy_markdown(text):
    """The old Markdown-bullet form ('# 015 · post/<folder>/' and '- **Von:** ...', before 14.11.2026): no `Key: value`
    header at all; such messages came with `mail.py migrate` byte for byte and count as archive."""
    return bool(LEGACY.match(text.lstrip("\ufeff")))


def form_of(header, go=None):
    """'archive' when Datum/Uhrzeit is readable and before the go; when it is not readable, when the Regelstand names
    Kanon 01 ('kanon_NN ...'); else 'new' (the strict form is the default)."""
    m = TIME_HEAD.match(header.get("Datum/Uhrzeit", ""))
    if m:
        return "archive" if m.group(1) < (go or GO) else "new"
    return "archive" if header.get("Regelstand", "").startswith("kanon_") else "new"


def problems_of(path, text, optional=(), form=None, go=None):
    """Problems of one message file (empty list = passed). form: 'archive', 'new' or None (chosen by the time)."""
    base = os.path.basename(path)
    inbox = os.path.basename(os.path.dirname(path))
    m = FILE.match(base)
    if not m:
        return ["file name is not NNN_von_<sender>_<topic>.md"]
    h = header_of(text)
    if not h:
        if is_legacy_markdown(text):
            return ["no header (legacy Markdown form of the old inboxes; archive)"]
        return ["no header (first lines must be 'Nummer: ...' and so on)"]
    form = form or form_of(h, go)
    required = REQUIRED if form == "archive" else REQUIRED_NEW
    out = []
    for key in required:
        if key in optional:
            continue
        if key not in h:
            out.append("field '%s' is missing" % key)
        elif not h[key]:
            out.append("field '%s' is empty" % key)
    def bad(key, ok, msg):
        if key in h and h[key] and key not in optional and not ok:
            out.append("%s: %s (is '%s')" % (key, msg, h[key][:60]))
    bad("Nummer", h.get("Nummer") == m.group(1), "must be %s like the file name" % m.group(1))
    bad("Postfach", norm(h.get("Postfach", "")) == norm(inbox), "must be the inbox folder '%s'" % inbox)
    bad("Art", bool(ART.match(h.get("Art", ""))), "must start with one of " + ", ".join(ARTEN))
    bad("Datum/Uhrzeit", bool(TIME.match(h.get("Datum/Uhrzeit", ""))),
        "must be 'YYYY-MM-DD HH:MM:SS CET|CEST (gemessen)'")
    if form == "archive":
        bad("Vorgänger-Hash", bool(HASH.match(h.get("Vorgänger-Hash", ""))), "must be 'sha256 <64 hex>' or a dash")
        bad("Regelstand", bool(STAND.match(h.get("Regelstand", ""))),
            "must be 'kanon_01 x.y · Logstand: L-NNN · Erfahrungsstand: E-NNN'")
    else:
        if "Vorgänger-Hash" in h and "Vorgänger-Hash" not in optional:
            out.append("field 'Vorgänger-Hash' must not be there after the go (hash chain dropped, ops/mail/README.md)")
        bad("Regelstand", bool(STAND_NEW.match(h.get("Regelstand", ""))),
            "must be '<x.y> · Logstand: K-NNN · Erfahrungsstand: E-NNN' after the go")
    return out


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def unpushed_files(repo):
    """Absolute paths of the files the commits not yet pushed change (else the last commit); None when git cannot say."""
    try:
        try:
            git(repo, "rev-parse", "--verify", "-q", "@{upstream}")
            names = git(repo, "diff", "--name-only", "--no-renames", "-z", "@{upstream}..HEAD")
        except RuntimeError:
            names = git(repo, "diff-tree", "--root", "--no-commit-id", "-r", "--name-only", "--no-renames", "-z", "HEAD")
    except RuntimeError:
        return None
    return {os.path.join(repo, n) for n in names.split("\0") if n}


def message_files(mail_dir):
    found = []
    for root, _dirs, files in os.walk(mail_dir):
        for f in sorted(files):
            if f.endswith(".md") and f != "README.md" and re.match(r"^\d{3}_", f):
                found.append(os.path.join(root, f))
    return sorted(found)


def main(argv=None):
    p = argparse.ArgumentParser(description="every message has a complete header")
    p.add_argument("--dir", default=".")
    p.add_argument("--mail-dir")
    p.add_argument("--agents-dir", action="append", default=[])  # accepted for run-all; has no effect here
    p.add_argument("--optional", default="")
    p.add_argument("--archive", action="store_true", help="also check messages timed before the go (old rules)")
    p.add_argument("--go", default=GO, help="time of the go, 'YYYY-MM-DD HH:MM:SS' CET (default %s)" % GO)
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true", help="audit: every message file, not only those the commits not yet pushed change")
    p.add_argument("--message-file")
    p.add_argument("--repo", default="")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--force", action="store_true")  # accepted for run-all; has no effect here
    a = p.parse_args(argv)
    repo = os.path.abspath(a.dir)
    mail = os.path.abspath(a.mail_dir or os.path.join(repo, "ops", "mail"))
    optional = {x.strip() for x in a.optional.split(",") if x.strip()}
    files = message_files(mail) if os.path.isdir(mail) else []
    default_mode = False
    if a.range or a.staged:
        try:
            if a.staged:
                names = git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
            else:
                names = git(repo, "diff", "--name-only", "--no-renames", "-z", a.range)
        except RuntimeError as e:
            print("message-header: cannot read changes: %s" % e)
            return 2
        changed = {os.path.join(repo, n) for n in names.split("\0") if n}
        files = [f for f in files if f in changed]
    elif not a.all:
        changed = unpushed_files(repo)
        if changed is not None:
            files = [f for f in files if f in changed]
            default_mode = True
    blocked, checked, archived = [], 0, 0
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        head = header_of(text)
        if not a.archive and FILE.match(os.path.basename(path)) and (
                form_of(head, a.go) == "archive" if head else is_legacy_markdown(text)):
            archived += 1
            continue
        checked += 1
        for problem in problems_of(path, text, optional, go=a.go):
            blocked.append("%s: %s" % (os.path.relpath(path, mail), problem))
    if blocked:
        print("message-header: BLOCKED")
        for line in blocked:
            print("  " + line)
        print("  Fix: a sent message is never changed - send a message of type Berichtigung with the right header.")
        return 1
    print("message-header: passed, %d message(s) checked%s%s" % (
        checked, ", %d archive message(s) before the go not checked (use --archive)" % archived if archived else "",
        " (those the commits not yet pushed change; --all audits the whole folder)" if default_mode else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
