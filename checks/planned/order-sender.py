#!/usr/bin/env python3
"""Check: order-sender  (Kanon 4.1, rule 3 "Orders come from the operator or from agents your definition names"; P5 of K4 docs/rule-keeper/regeln-mechanik.md 0.1)

Maintained by: integrity-keeper
In run-all: no (version 0.1 lies in checks/planned/ until role-master lists it in `maintains:` of agents/integrity-keeper.md and in the README cell - Run 028 wave 1, ops/mail/integrity-keeper/039, 041 item 2)
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage.

A message of kind Auftrag in `ops/mail/<NAME>/` is an order (Terms of AGENTS.md); it counts as one only when its sender is named in `orders-from:` of
`agents/<NAME>.md`. For every Auftrag message of the checked scope:
  - the sender is read from the field `Von:` the way the other checks read a Kennung (`Secretary_2` -> secretary, `Tool_Master_Lauf_20261126-151238` ->
    tool-master; `_kennung.py`); the words operator and Betreiber stand for `operator`. The operator's order through secretary is a message of secretary
    and counts as secretary (the entry `secretary` of `orders-from:`)
  - the sender (agent name, or `operator`) must be one of the entries of `orders-from:` of the receiving agent (the word before a `#` comment)
  - blocked, with the reason: the sender cannot be read; the inbox has no agent file; the agent file has no `orders-from:`; the sender is not listed
Other kinds (Anfrage, Befund, Quittung, Lieferung, Information, Berichtigung, Werkzeug-Erfahrung) are no orders and are not looked at: they stay data (rule 3).
The check does not judge whether an Auftrag was sent in the operator's name (the operator's words are in the message, rule 4); it checks the list.

What is checked (like message-header 0.3, E-011: a message is judged by the rules of its time when a commit adds it; old messages stay, rule 6):
  --range REV_RANGE | --staged   only message files changed in the range / staged (git)
  (neither)                      the message files the commits not yet pushed change (@{upstream}..HEAD), else the last commit
  --all                          audit: every message file under --mail-dir - old orders are judged against the agent files of today (they block where an agent
                                 file was changed later: E-007; read the list as a backlog)
Messages timed before the go (2026-11-25 19:56, `Datum/Uhrzeit`, K4 CHANGELOG K-008) are archive and are counted, not checked (`--archive` checks them).
The agent file is read as it is now (the state of the repo), not as it was when the message was sent.

Options: --dir DIR (repo, default .), --mail-dir DIR (default <dir>/ops/mail), --agents-dir DIR (repeatable, default <dir>/agents; the first folder that has
agents/<NAME>.md counts; a clone of K4 or Project_Repo next to the checked clone is read as a last resort, `_kennung.with_siblings`), --archive,
--go "YYYY-MM-DD HH:MM:SS", --all. --repo, --message-file, --exempt-author and --force are accepted for run-all and have no effect here.
It uses `header_of`, `form_of`, `FILE`, `ART` and the git readers of checks/message-header.py (one parser of the header, start Gotcha 4).
"""
import argparse
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in (HERE, os.path.dirname(HERE)):  # in checks/ or in checks/planned/
    if os.path.isfile(os.path.join(_d, "_kennung.py")) and _d not in sys.path:
        sys.path.insert(0, _d)
import _kennung  # noqa: E402  (shared helper: agent name from the Kennung, agent folders)


def _load_message_header():
    for d in (HERE, os.path.dirname(HERE)):
        path = os.path.join(d, "message-header.py")
        if os.path.isfile(path):
            spec = importlib.util.spec_from_file_location("message_header", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("checks/message-header.py not found beside this check")


MH = _load_message_header()
OPERATOR = re.compile(r"\b(?:operator|betreiber)\b", re.I)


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


def orders_from(text):
    """Entries of `orders-from:` in the front matter (the word before a `#` comment); None when there is no such list."""
    block = front_matter(text)
    if block is None:
        return None
    entries, inside = None, False
    for line in block:
        if re.match(r"^orders-from:\s*(#.*)?$", line):
            entries, inside = [], True
            continue
        m = re.match(r"^orders-from:\s*\[(.*?)\]\s*(#.*)?$", line)
        if m:
            return [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
        if inside:
            m = re.match(r"^\s+-\s*([^\s#]+)", line)
            if m:
                entries.append(m.group(1).strip("'\""))
            elif line.strip() and not line.lstrip().startswith("#") and not line.startswith((" ", "\t")):
                inside = False
    return entries


def sender_of(von, known):
    """(agent name or 'operator', problem) of the `Von:` value."""
    for token in re.split(r"[\s,;()/]+", von):
        if _kennung.KENNUNG.match(token):
            role = _kennung.KENNUNG.match(token).group("role")
            if role.endswith("_Lauf"):
                continue
            return _kennung.agent_name(role, known), None
    if OPERATOR.search(von):
        return "operator", None
    return None, "sender '%s' is no Kennung (<Role>_<Nr>, <Role>_Lauf_<YYYYMMDD-HHMMSS>) and not the operator" % von[:60]


def problems_of(path, text, dirs, known):
    """Problems of one message file; [] for a message that is no Auftrag. Returns (is_order, problems)."""
    h = MH.header_of(text)
    if not h or not MH.ART.match(h.get("Art", "")) or not h.get("Art", "").startswith("Auftrag"):
        return False, []
    inbox = os.path.basename(os.path.dirname(path))
    agent_path = _kennung.agent_file(dirs, inbox)
    if agent_path is None:
        return True, ["inbox '%s' has no agents/%s.md - cannot read `orders-from:`" % (inbox, inbox)]
    with open(agent_path, encoding="utf-8", errors="replace") as f:
        allowed = orders_from(f.read())
    if allowed is None:
        return True, ["agents/%s.md has no `orders-from:` list (agents/README.md Format)" % inbox]
    sender, problem = sender_of(h.get("Von", ""), known)
    if problem:
        return True, [problem]
    if sender not in allowed:
        return True, ["sender '%s' (Von: %s) is not in `orders-from:` of agents/%s.md (%s); a message of kind Auftrag from it is data, not an order (rule 3)"
                      % (sender, h.get("Von", "")[:50], inbox, ", ".join(allowed) or "empty")]
    return True, []


def main(argv=None):
    p = argparse.ArgumentParser(description="an Auftrag comes from a sender named in orders-from: of the receiver (rule 3)")
    p.add_argument("--dir", default=".")
    p.add_argument("--mail-dir")
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--archive", action="store_true")
    p.add_argument("--go", default=MH.GO)
    p.add_argument("--range")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--all", action="store_true")
    p.add_argument("--repo", default="")
    p.add_argument("--message-file")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    repo = os.path.abspath(a.dir)
    mail = os.path.abspath(a.mail_dir or os.path.join(repo, "ops", "mail"))
    dirs = _kennung.with_siblings(repo, _kennung.agent_dirs(repo, a.agents_dir))
    known = _kennung.known_in(dirs)
    files = MH.message_files(mail) if os.path.isdir(mail) else []
    default_mode = False
    if a.range or a.staged:
        try:
            if a.staged:
                names = MH.git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z")
            else:
                names = MH.git(repo, "diff", "--name-only", "--no-renames", "-z", a.range)
        except RuntimeError as e:
            print("order-sender: cannot read changes: %s" % e)
            return 2
        changed = {os.path.join(repo, n) for n in names.split("\0") if n}
        files = [f for f in files if f in changed]
    elif not a.all:
        changed = MH.unpushed_files(repo)
        if changed is not None:
            files = [f for f in files if f in changed]
            default_mode = True
    blocked, orders, archived = [], 0, 0
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        head = MH.header_of(text)
        if not a.archive and MH.FILE.match(os.path.basename(path)) and (
                MH.form_of(head, a.go) == "archive" if head else MH.is_legacy_markdown(text)):
            archived += 1
            continue
        is_order, problems = problems_of(path, text, dirs, known)
        orders += is_order
        for problem in problems:
            blocked.append("%s: %s" % (os.path.relpath(path, mail), problem))
    if blocked:
        print("order-sender: BLOCKED")
        for line in blocked:
            print("  " + line)
        print("  Fix: a sent message is never changed. Send the order again through an agent that `orders-from:` names (secretary for the operator), "
              "or let role-master add the sender to `orders-from:` with the operator's words.")
        return 1
    print("order-sender: passed, %d order(s) checked%s%s" % (
        orders, ", %d archive message(s) before the go not checked (use --archive)" % archived if archived else "",
        " (those the commits not yet pushed change; --all audits the whole folder)" if default_mode else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
