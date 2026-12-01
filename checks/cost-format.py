#!/usr/bin/env python3
"""Check: cost-format  (Kanon 4.0 rule 12; every cost file in ops/runs/ has format 1)

Maintained by: integrity-keeper
Runs without a model. Exit code: 0 = passed, 1 = blocked, 2 = wrong usage / cannot read.

Request ops/mail/integrity-keeper/024 (Tool_Master, operator 25.11.2026 20:24 in chat Secretary_1: „Lass das bitte Tool_Master aufnehmen und
gerade ziehen.“); format: K4 skills/sign/SKILL.md 0.4 „Cost file – format 1“ and skills/run-cost/SKILL.md 0.2 „Run summary – format 1“.
`checks/run-cost.py` answers another question (does every instance have a cost line); this check reads the rest.

Which files: the files `ops/runs/<agent>/<ID>.md` that the checked range adds or changes (default as run-cost: the commits not yet
pushed, else the last commit; `--range`), all files with `--all`, or one file with `--file PATH` (the tests of token-meter).

Files before format 1: a file whose first commit is FORMAT1_SINCE or an ancestor of it (the commit in which sign.py / run_cost.py
first write format 1: K4 471ec47, Token_Meter_Lauf_20261126-062722, 2026-11-26 06:37 CET) is old and passes (rule 6: nothing rewritten).
Outside Git (`--file` of a temp file) the age is unknown: a file whose line 2 is not a head but that has a head line further down counts as old.
In an old file, a head line `Agent: ... · format: 1` that is NOT line 2 (a chat that goes on below its old text) starts the format-1 part:
from the last such line on the file is checked. An old file with its head on line 2 (head set by hand or by an earlier script) is old
as a whole. A file added after FORMAT1_SINCE, or not in Git (`--file` outside a repo), is checked from line 1. `--since REV` replaces the constant.

Rules, each blocking (the message names file, line and rule):
  C1 path ops/runs/<agent>/<ID>.md: <agent> is a known agent name (agent files, name table of agents/README.md), <ID> is a valid Kennung
     (_kennung.KENNUNG) and belongs to <agent>.
  C2 line 1 `# <ID> – cost`; line 2 `Agent: <agent> · kind: <chat|run> · model: <m> · effort: <e> · run: <r> · format: 1`; <agent> is the folder;
     kind run if and only if the ID contains `_Lauf_`; model not empty and not `–`; effort low|medium|high|xhigh|max|unknown;
     kind run: run is a RUN-ID (`<name>-<YYYYMMDD>-<HHMM>`); kind chat: run `–`.
  C3 if ops/state/<agent>.md has a line of this ID under `## Active` in the form of skill start, model, effort and run of the head equal it.
  C4 exactly one cost table: header row = the 15 column names of sign 0.4 in that order, separator row, every row 15 cells. The runner's file
     (agent runner, kind run) has in addition `## Run <RUN-ID>` (= run of the head) and the summary table with its 9 columns.
  C5 kind chat: only rows `answer`, `#` three digits or more, each the previous + 1. Kind run: exactly one row, `run-end`, `#` = `–`.
     No `message` rows.
  C6 cells: time `YYYY-MM-DD HH:MM:SS CET|CEST`; the six raw cells digits only; Tokens call and agent total `^(≤ )?\\d+( \\+ gap)?$`;
     Cost USD `^\\d+\\.\\d{4}$`; `–` only where the note says `not measured – ...` (all number cells `–`) or, for Tokens call and Cost USD,
     `not weighted – model unknown`; Model `–` only with `not measured` or `no new answer since` in the note. No `.` or `,` between digits
     in the number cells (thousands separator).
  C7 a row whose six raw cells equal those of the previous row has Tokens call `0`.
  C8 exactly one line starting `Tokens:` after the cost table (the runner: after the summary); its call and agent-total numbers equal the last
     row's (the runner: run total, agents and runner equal the summary rows), or it reads `Tokens: not measured – <reason>` and the last row
     is `not measured`.
  C9 runner summary: instance rows, then `agents total` = sum of the instance rows (requests, tokens, USD to 0.0001; rows with `–` count in
     no sum), `runner` = the runner's own run-end row, `run total` = agents total + runner; instance cell a valid Kennung, wave `–` or digits.
  C10 no other text in the format-1 part than head, tables, the `## Run` heading, the Tokens line and empty lines.

In force only after the go (AGENTS.md exists in the repo), like run-cost; `--force` checks anyway. When the default FORMAT1_SINCE is not in the
repository's history (another repo), the check passes and says so; `--since REV` names another start commit (unknown REV: exit 2).

Options: --dir DIR (repo; default: the repo that holds this script), --range REV_RANGE, --all, --file PATH (also outside a repo; the state file for
C3 is read from <PATH>/../../../../ops/state/<agent>.md), --since REV, --agents-dir DIR (repeatable), --force, --exempt-author NAME (accepted, no effect),
--staged, --message-file, --repo (accepted for run-all, no effect).
"""
import argparse
import os
import re
import subprocess
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _kennung  # noqa: E402  (shared helper: known agent names, Kennung pattern)

FORMAT1_SINCE = "471ec47"   # K4: sign.py 0.3 / run_cost.py 0.2 write format 1 (Token_Meter_Lauf_20261126-062722, delivery ops/mail/tool-master/095)

COLUMNS = ["#", "Time (measured)", "Kind", "Model", "Requests", "Input", "Cache write 5m", "Cache write 1h", "Cache read", "Output",
           "Tokens call (weighted)", "Tokens agent total (weighted)", "Cost USD (computed)", "Run / task", "Note"]
SUMMARY = ["Agent", "Instance", "Wave", "Model / effort (start text)", "Model (answers)", "Requests", "Tokens (weighted)",
           "Cost USD (computed)", "Note"]
EFFORTS = {"low", "medium", "high", "xhigh", "max", "unknown"}
DASH = "–"
HEAD = re.compile(r"^Agent: (?P<agent>\S+) · kind: (?P<kind>\S+) · model: (?P<model>\S+) · effort: (?P<effort>\S+) · run: (?P<run>\S+) · format: 1\s*$")
HEAD_ANY = re.compile(r"^Agent: .*· format: 1\s*$")
TIME = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} (CET|CEST)$")
NUMBER = re.compile(r"^(≤ )?(\d+)( \+ gap)?$")
USD = re.compile(r"^\d+\.\d{4}$")
RUN_ID = re.compile(r"^\S+-\d{8}-\d{4}$")
RUN_HEADING = re.compile(r"^## Run (\S+)\s*$")
ACTIVE_LINE = re.compile(r"^\s*-\s+(?P<id>\S+) · (?P<kind>chat|run) · since .*? · model (?P<model>\S+) · effort (?P<effort>\S+) · run (?P<run>\S+)")
TOK_AGENT = re.compile(r"^Tokens: call (?:(?P<cs>[≈≤]) (?P<call>\d+)(?P<cg> \+ gap)?|not weighted – model unknown) · agent total "
                       r"(?P<ts>[≈≤]) (?P<tot>\d+)(?P<tg> \+ gap)?(?=[ (·]|$)")
TOK_RUNNER = re.compile(r"^Tokens: run total (?P<s1>[≈≤]) (?P<run>\d+)(?P<g1> \+ gap)? · agents (?P<s2>[≈≤]) (?P<ag>\d+)(?P<g2> \+ gap)? · "
                        r"runner (?:(?P<s3>[≈≤]) (?P<rn>\d+)(?P<g3> \+ gap)?|not measured)")
TOK_NOT_MEASURED = re.compile(r"^Tokens: not measured – \S")


def cells_of(line):
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    return [c.strip() for c in s[1:-1].split("|")]


def num(cell):
    """(n, upper, gap) of a number cell, or None."""
    m = NUMBER.match(cell)
    return (int(m.group(2)), bool(m.group(1)), bool(m.group(3))) if m else None


def cell_of(sym, n, gap):
    return ("≤ " if sym == "≤" else "") + n + (" + gap" if gap else "")


class Report:
    def __init__(self, rel):
        self.rel = rel
        self.problems = []

    def bad(self, line, rule, text):
        self.problems.append("%s:%s: %s %s" % (self.rel, line if line else "-", rule, text))


# ---------------------------------------------------------------- the format-1 part of one file

def split_part(text, old):
    """(lines, start index of the format-1 part, whole_file) or None when the file is old and has no format-1 part."""
    lines = text.splitlines()
    if old:
        heads = [i for i, l in enumerate(lines) if HEAD_ANY.match(l)]
        heads = [i for i in heads if i != 1]
        if not heads:
            return None
        return lines, heads[-1], False
    return lines, 1, True


def read_state(root, agent, instance):
    """(model, effort, run) of the line of this instance under `## Active` in ops/state/<agent>.md, or None."""
    path = os.path.join(root, "ops", "state", agent + ".md")
    if not os.path.isfile(path):
        return None
    found, inside = None, False
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if re.match(r"^## Active\b", line):
                inside = True
                continue
            if inside and line.startswith("## "):
                inside = False
            if inside:
                m = ACTIVE_LINE.match(line)
                if m and m.group("id") == instance:
                    found = (m.group("model"), m.group("effort"), m.group("run"))
    return found


def check_cells(r, lineno, c, kind, prev, prev_no):
    """C5/C6/C7 for one row of the cost table; returns the row number read (for the chain)."""
    note = c[14]
    not_measured = note.startswith("not measured")
    no_new = "no new answer since" in note
    unweighted = "not weighted – model unknown" in note
    # Kind and counter (C5)
    if kind == "chat":
        if c[2] == "message":
            r.bad(lineno, "C5", "row of kind `message` (format 1 has no message rows: a message is signed with time and counter only)")
        elif c[2] != "answer":
            r.bad(lineno, "C5", "kind %r in a chat file (only `answer`)" % c[2])
        if not re.fullmatch(r"\d{3,}", c[0]):
            r.bad(lineno, "C5", "# %r is not a counter of three digits or more" % c[0])
        elif prev_no is not None and int(c[0]) != prev_no + 1:
            r.bad(lineno, "C5", "# %s does not follow #%d (counter without gaps)" % (c[0], prev_no))
    else:
        if c[2] != "run-end":
            r.bad(lineno, "C5", "kind %r in a run file (exactly one row, `run-end`)" % c[2])
        if c[0] != DASH:
            r.bad(lineno, "C5", "# %r of the `run-end` row must be `–`" % c[0])
    # cells (C6)
    if not TIME.match(c[1]):
        r.bad(lineno, "C6", "time %r is not `YYYY-MM-DD HH:MM:SS CET|CEST`" % c[1])
    if c[3] in ("", DASH) and not (not_measured or no_new):
        r.bad(lineno, "C6", "Model is %r (`–` only with `not measured` or `no new answer since` in the note)" % c[3])
    for i in range(4, 13):
        v, name = c[i], COLUMNS[i]
        if re.search(r"\d[.,]\d{3}\b", v) and i != 12:
            r.bad(lineno, "C6", "%s %r has a thousands separator (plain integers only)" % (name, v))
            continue
        if v == DASH:
            if not_measured:
                continue
            if i in (10, 12) and unweighted:
                continue
            r.bad(lineno, "C6", "%s is `–` but the note does not say `not measured – ...`%s" % (name, " or `not weighted – model unknown`" if i in (10, 12) else ""))
            continue
        if not_measured:
            r.bad(lineno, "C6", "%s %r in a `not measured` row (all number cells `–`)" % (name, v))
        elif 4 <= i <= 9:
            if not re.fullmatch(r"\d+", v):
                r.bad(lineno, "C6", "%s %r is not digits only" % (name, v))
        elif i in (10, 11):
            if not NUMBER.match(v):
                r.bad(lineno, "C6", "%s %r is not `[≤ ]<digits>[ + gap]`" % (name, v))
        elif not USD.match(v):
            r.bad(lineno, "C6", "%s %r is not USD with a point and four decimals" % (name, v))
    # C7
    raw = c[4:10]
    if prev is not None and all(re.fullmatch(r"\d+", x) for x in raw) and raw == prev[4:10]:
        if c[10] != "0":
            r.bad(lineno, "C7", "the six raw cells equal those of the previous row but Tokens call is %r (must be `0` and the note `no new answer since #NNN`)" % c[10])
    return int(c[0]) if re.fullmatch(r"\d{3,}", c[0]) else None


def check_summary(r, rows, own, run_row_missing=False):
    """C9: rows = [(lineno, cells)] of the summary table without header; own = cells of the runner's run-end row (or None)."""
    inst, totals = [], {}
    order_ok = True
    for lineno, c in rows:
        if c[0] in ("agents total", "runner", "run total"):
            if c[0] in totals:
                r.bad(lineno, "C9", "row `%s` twice" % c[0])
            totals[c[0]] = (lineno, c)
        else:
            if totals:
                order_ok = False
            inst.append((lineno, c))
    for name in ("agents total", "runner", "run total"):
        if name not in totals:
            r.bad(None, "C9", "summary has no row `%s`" % name)
    if len(totals) < 3:
        return
    if not order_ok or [k for k in totals] != ["agents total", "runner", "run total"]:
        r.bad(totals["agents total"][0], "C9", "rows must be: instance rows, `agents total`, `runner`, `run total`")
    for lineno, c in inst:
        if not _kennung.KENNUNG.match(c[1]):
            r.bad(lineno, "C9", "instance %r is not a valid Kennung" % c[1])
        if not re.fullmatch(r"–|\d+", c[2]):
            r.bad(lineno, "C9", "wave %r is neither `–` nor digits" % c[2])

    def parts(c):
        n_req = int(c[5]) if re.fullmatch(r"\d+", c[5]) else None
        n_tok = num(c[6])
        usd = Decimal(c[7]) if USD.match(c[7]) else None
        for i, name in ((5, "Requests"), (6, "Tokens"), (7, "Cost USD")):
            if c[i] != DASH and ((i == 5 and n_req is None) or (i == 6 and n_tok is None) or (i == 7 and usd is None)):
                r.bad(None, "C9", "%s %r of row `%s` is not a plain number" % (name, c[i], c[0] if c[0] in totals else c[1]))
        return n_req, (n_tok[0] if n_tok else None), usd

    sum_req = sum_tok = 0
    sum_usd = Decimal("0")
    for _, c in inst:
        q, t, u = parts(c)
        sum_req += q or 0
        sum_tok += t or 0
        sum_usd += u or 0
    for name, (lineno, c) in totals.items():
        for i in (5, 6, 7):
            if c[i] != DASH and ((i == 5 and not re.fullmatch(r"\d+", c[i])) or (i == 6 and not num(c[i])) or (i == 7 and not USD.match(c[i]))):
                r.bad(lineno, "C9", "%s %r of row `%s` is not a plain number" % (SUMMARY[i], c[i], name))
                return
    q, t, u = parts(totals["agents total"][1])
    agents = (q, t, u)
    if (q, t, u) != (sum_req, sum_tok, sum_usd.quantize(Decimal("0.0001"))):
        r.bad(totals["agents total"][0], "C9", "`agents total` is %s requests, %s tokens, %s USD but the instance rows add up to %s, %s, %s"
              % (q, t, u, sum_req, sum_tok, sum_usd.quantize(Decimal("0.0001"))))
    rq, rt, ru = parts(totals["runner"][1])
    if own is not None:
        want = (int(own[4]) if re.fullmatch(r"\d+", own[4]) else None, (num(own[10]) or (None,))[0],
                Decimal(own[12]) if USD.match(own[12]) else None)
        if (rq, rt, ru) != want:
            r.bad(totals["runner"][0], "C9", "row `runner` (%s, %s, %s) differs from the run-end row of this file (%s, %s, %s)" % ((rq, rt, ru) + want))
    tq, tt, tu = parts(totals["run total"][1])
    expect = ((agents[0] or 0) + (rq or 0), (agents[1] or 0) + (rt or 0), ((agents[2] or Decimal("0")) + (ru or Decimal("0"))).quantize(Decimal("0.0001")))
    if (tq, tt, tu) != expect:
        r.bad(totals["run total"][0], "C9", "`run total` is %s requests, %s tokens, %s USD but agents total + runner is %s, %s, %s" % ((tq, tt, tu) + expect))


def check_text(rel, text, agent, instance, head_model_known, old, root):
    """All rules of one file; returns (Report, status) with status 'checked' or 'old'."""
    r = Report(rel)
    part = split_part(text, old)
    if part is None:
        return r, "old"
    lines, start, whole = part
    # --- C2: title and head
    head_idx = start
    if whole:
        if not lines or lines[0] != "# %s – cost" % instance:
            r.bad(1, "C2", "line 1 must be `# %s – cost`" % instance)
        if len(lines) < 2 or not HEAD.match(lines[1]):
            found = next((i for i, l in enumerate(lines) if HEAD_ANY.match(l)), None)
            if found is None:
                r.bad(2, "C2", "line 2 is not the head `Agent: <name> · kind: <chat|run> · model: <m> · effort: <e> · run: <r> · format: 1`")
            else:
                r.bad(found + 1, "C2", "the head must be line 2 of a file written in format 1")
            return r, "checked"
    m = HEAD.match(lines[head_idx])
    if not m:
        r.bad(head_idx + 1, "C2", "head line not in the form `Agent: <name> · kind: <chat|run> · model: <m> · effort: <e> · run: <r> · format: 1`")
        return r, "checked"
    kind, model, effort, run = m.group("kind"), m.group("model"), m.group("effort"), m.group("run")
    hl = head_idx + 1
    if m.group("agent") != agent:
        r.bad(hl, "C2", "Agent %r is not the folder %r" % (m.group("agent"), agent))
    if kind not in ("chat", "run"):
        r.bad(hl, "C2", "kind %r (chat or run)" % kind)
    elif (kind == "run") != ("_Lauf_" in instance):
        r.bad(hl, "C2", "kind %s but the ID %s %s `_Lauf_`" % (kind, instance, "has" if "_Lauf_" in instance else "has no"))
    if model == DASH:
        r.bad(hl, "C2", "model is `–` (write the model of the start text, or `unknown`)")
    if effort not in EFFORTS:
        r.bad(hl, "C2", "effort %r is none of %s" % (effort, ", ".join(sorted(EFFORTS))))
    if kind == "run" and not RUN_ID.match(run):
        r.bad(hl, "C2", "kind run: run %r is not a RUN-ID like AgencyRun-20261125-2044" % run)
    if kind == "chat" and run != DASH:
        r.bad(hl, "C2", "kind chat: run must be `–`, not %r" % run)
    # --- C3
    st = read_state(root, agent, instance)
    if st is not None and st != (model, effort, run):
        r.bad(hl, "C3", "head says model %s · effort %s · run %s but ops/state/%s.md says %s · %s · %s" % ((model, effort, run, agent) + st))
    # --- split the body into tables, headings, Tokens lines, other text
    cost_tables, summary_tables, tokens, heading = [], [], [], None
    cur, cur_first, in_run = None, None, False
    last_table_end = None

    def close():
        nonlocal cur, cur_first, last_table_end
        if cur is not None:
            (summary_tables if in_run else cost_tables).append((cur_first, cur))
            last_table_end = cur_first + len(cur) - 1
            cur = None

    for i in range(head_idx + 1, len(lines)):
        line, no = lines[i], i + 1
        if line.lstrip().startswith("|"):
            if cur is None:
                cur, cur_first = [], i
            cur.append(line)
            continue
        close()
        if not line.strip():
            continue
        h = RUN_HEADING.match(line)
        if h:
            if heading:
                r.bad(no, "C10", "second `## Run` heading")
            heading = (no, h.group(1))
            in_run = True
        elif line.startswith("Tokens:"):
            tokens.append((i, line))
        else:
            r.bad(no, "C10", "text %r is not head, table, `## Run` heading or Tokens line" % line[:60])
    close()
    is_runner = agent == "runner" and kind == "run"
    # --- C4
    if len(cost_tables) != 1:
        r.bad(None, "C4", "%d cost tables found (exactly one)" % len(cost_tables))
        return r, "checked"
    first, tbl = cost_tables[0]
    hdr = cells_of(tbl[0])
    if hdr != COLUMNS:
        r.bad(first + 1, "C4", "header row is not the 15 columns of skill sign 0.4 in order")
        return r, "checked"
    if len(tbl) < 2 or not (cells_of(tbl[1]) and len(cells_of(tbl[1])) == 15 and all(re.fullmatch(r":?-+:?", x) for x in cells_of(tbl[1]))):
        r.bad(first + 2, "C4", "second row is not the separator row with 15 cells")
        return r, "checked"
    rows = []
    for k, line in enumerate(tbl[2:], start=first + 3):
        c = cells_of(line)
        if c is None or len(c) != 15:
            r.bad(k, "C4", "row has %s cells (15 expected)" % ("?" if c is None else len(c)))
            continue
        rows.append((k, c))
    if not rows:
        r.bad(first + 1, "C5", "the cost table has no row")
        return r, "checked"
    # --- C5-C7
    if kind == "run" and len(rows) != 1:
        r.bad(rows[1][0] if len(rows) > 1 else first + 1, "C5", "%d rows in a run file (exactly one, `run-end`)" % len(rows))
    prev, prev_no = None, None
    for k, c in rows:
        prev_no = check_cells(r, k, c, kind, prev, prev_no)
        prev = c
    last = rows[-1][1]
    last_not_measured = last[14].startswith("not measured")
    # --- C4/C9: summary
    own = rows[-1][1] if kind == "run" else None
    if is_runner:
        if heading is None:
            r.bad(None, "C4", "the runner's file has no `## Run <RUN-ID>` heading and summary")
        elif heading[1] != run:
            r.bad(heading[0], "C4", "`## Run %s` but the head says run %s" % (heading[1], run))
        if len(summary_tables) != 1:
            r.bad(None, "C4", "%d summary tables found (exactly one after `## Run`)" % len(summary_tables))
        else:
            sfirst, stbl = summary_tables[0]
            if cells_of(stbl[0]) != SUMMARY:
                r.bad(sfirst + 1, "C4", "summary header is not the 9 columns of skill run-cost 0.2")
            elif len(stbl) < 2 or not (cells_of(stbl[1]) and len(cells_of(stbl[1])) == 9):
                r.bad(sfirst + 2, "C4", "summary: second row is not the separator row with 9 cells")
            else:
                srows = []
                for k, line in enumerate(stbl[2:], start=sfirst + 3):
                    c = cells_of(line)
                    if c is None or len(c) != 9:
                        r.bad(k, "C4", "summary row has %s cells (9 expected)" % ("?" if c is None else len(c)))
                    else:
                        srows.append((k, c))
                if len(srows) == len(stbl) - 2:
                    check_summary(r, srows, own)
                    summary_rows = {c[0]: c for _, c in srows}
    elif heading is not None or summary_tables:
        r.bad(heading[0] if heading else None, "C4", "`## Run` summary in a file that is not the runner's")
    # --- C8
    after = last_table_end
    if is_runner and summary_tables:
        after = summary_tables[0][0] + len(summary_tables[0][1]) - 1
    if len(tokens) != 1:
        r.bad(None, "C8", "%d lines starting `Tokens:` (exactly one, below the table%s)" % (len(tokens), " and the summary" if is_runner else ""))
    else:
        i, tl = tokens[0]
        if after is not None and i <= after:
            r.bad(i + 1, "C8", "the `Tokens:` line stands above the end of the %s" % ("summary" if is_runner else "cost table"))
        if is_runner:
            mt = TOK_RUNNER.match(tl)
            if not mt:
                r.bad(i + 1, "C8", "runner's Tokens line is not `Tokens: run total ≈ <n> · agents ≈ <n> · runner ≈ <n>|not measured (...)`")
            elif "summary_rows" in locals():
                for key, sym, n, g in (("run total", mt.group("s1"), mt.group("run"), mt.group("g1")),
                                       ("agents total", mt.group("s2"), mt.group("ag"), mt.group("g2"))):
                    c = summary_rows.get(key)
                    if c and (num(c[6]) or (None,))[0] != int(n):
                        r.bad(i + 1, "C8", "Tokens line says %s %s but the summary row `%s` has %s" % (key, n, key, c[6]))
                c = summary_rows.get("runner")
                if c:
                    if mt.group("rn") is None:
                        if c[6] != DASH:
                            r.bad(i + 1, "C8", "Tokens line says runner not measured but the summary row `runner` has %s" % c[6])
                    elif (num(c[6]) or (None,))[0] != int(mt.group("rn")):
                        r.bad(i + 1, "C8", "Tokens line says runner %s but the summary row `runner` has %s" % (mt.group("rn"), c[6]))
        elif TOK_NOT_MEASURED.match(tl):
            if not last_not_measured:
                r.bad(i + 1, "C8", "`Tokens: not measured` but the last row is measured")
        else:
            mt = TOK_AGENT.match(tl)
            if not mt:
                r.bad(i + 1, "C8", "not `Tokens: call ≈|≤ <n> · agent total ≈|≤ <n> (...)` and not `Tokens: not measured – <reason>`")
            elif last_not_measured:
                r.bad(i + 1, "C8", "the last row is `not measured` but the Tokens line gives numbers")
            else:
                want_total = cell_of(mt.group("ts"), mt.group("tot"), mt.group("tg"))
                want_call = cell_of(mt.group("cs"), mt.group("call"), mt.group("cg")) if mt.group("call") else DASH
                if last[10] != want_call:
                    r.bad(i + 1, "C8", "Tokens line says call %s but the last row has %s" % (want_call, last[10]))
                if last[11] != want_total:
                    r.bad(i + 1, "C8", "Tokens line says agent total %s but the last row has %s" % (want_total, last[11]))
    return r, "checked"


# ---------------------------------------------------------------- git and files

def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout


def rev_exists(repo, rev):
    return git(repo, "rev-parse", "--verify", "-q", rev + "^{commit}")[0] == 0


def is_old(repo, rel, since):
    """True when the first commit of the file is `since` or an ancestor of it."""
    if repo is None or since is None:
        return False
    rc, out = git(repo, "log", "--diff-filter=A", "--format=%H", "--", rel)
    added = out.split()
    if rc != 0 or not added:
        return False
    return subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", added[-1], since], capture_output=True).returncode == 0


def files_in_range(repo, rev_range):
    if rev_range is None:
        if git(repo, "rev-parse", "--verify", "-q", "@{upstream}")[0] == 0:
            rev_range = "@{upstream}..HEAD"
        else:
            rev_range = "-1 HEAD"
    rc, out = git(repo, "log", "--no-merges", "--diff-filter=AM", "--name-only", "--format=", *(rev_range.split() + ["--", "ops/runs"]))
    if rc != 0:
        raise RuntimeError("git log %s failed" % rev_range)
    names = {l.strip() for l in out.splitlines() if re.fullmatch(r"ops/runs/[^/]+/[^/]+\.md", l.strip())}
    return sorted(n for n in names if os.path.isfile(os.path.join(repo, n)))


def check_file(path, repo, since, known, agent_names):
    """(Report, status) for one file; `repo`: its git repository or None; `since`: the start commit or None."""
    path = os.path.abspath(path)
    parts = path.split(os.sep)
    rel = "/".join(parts[-4:])
    r = Report(rel)
    if len(parts) < 4 or parts[-4] != "ops" or parts[-3] != "runs" or not parts[-1].endswith(".md"):
        r.bad(None, "C1", "the path must end in ops/runs/<agent>/<ID>.md")
        return r, "checked"
    agent, instance = parts[-2], parts[-1][:-3]
    if agent not in agent_names:
        r.bad(None, "C1", "%r is not a known agent name (agent files and name table of agents/README.md)" % agent)
    m = _kennung.KENNUNG.match(instance)
    if not m:
        r.bad(None, "C1", "%r is not a valid Kennung" % instance)
    elif _kennung.agent_name(m.group("role"), known) != agent:
        r.bad(None, "C1", "the ID %s belongs to agent %s, not to %s" % (instance, _kennung.agent_name(m.group("role"), known), agent))
    if r.problems:
        return r, "checked"
    root = os.sep.join(parts[:-4])
    old = False
    if repo is not None:
        old = is_old(repo, os.path.relpath(path, repo).replace(os.sep, "/"), since)
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if repo is None:
        # not in Git: the age is unknown; a file that has a head line below its first lines is an old chat file that goes on (skill sign S5)
        ls = text.splitlines()
        old = not (len(ls) > 1 and HEAD_ANY.match(ls[1])) and any(HEAD_ANY.match(l) for l in ls[2:])
    r2, status = check_text(rel, text, agent, instance, known, old, root)
    return r2, status


def repo_of(path):
    d = os.path.dirname(os.path.abspath(path))
    rc, out = git(d, "rev-parse", "--show-toplevel")
    return os.path.realpath(out.strip()) if rc == 0 and out.strip() else None


def main(argv=None):
    here_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = argparse.ArgumentParser(description="every cost file in ops/runs/ has format 1")
    p.add_argument("--dir", default=here_repo)
    p.add_argument("--agents-dir", action="append", default=[])
    p.add_argument("--range")
    p.add_argument("--all", action="store_true")
    p.add_argument("--file", action="append", default=[])
    p.add_argument("--since")
    p.add_argument("--force", action="store_true")
    p.add_argument("--exempt-author", action="append", default=[])
    p.add_argument("--staged", action="store_true")
    p.add_argument("--message-file")
    p.add_argument("--repo", default="")
    a = p.parse_args(argv)
    repo = os.path.realpath(os.path.abspath(a.dir))
    if not a.force and not os.path.isfile(os.path.join(repo, "AGENTS.md")):
        print("cost-format: passed, not in force (no AGENTS.md yet: Kanon 3.4 applies until the go)")
        return 0
    dirs = _kennung.agent_dirs(repo, a.agents_dir)
    known = _kennung.known_in(dirs)
    agent_names = known | _kennung.agent_files(dirs)
    since_rev = a.since or FORMAT1_SINCE
    since = since_rev if rev_exists(repo, since_rev) else None
    if a.since and since is None:
        print("cost-format: --since %s is not a commit of %s" % (a.since, repo))
        return 2
    results = []
    if a.file:
        for f in a.file:
            if not os.path.isfile(f):
                print("cost-format: cannot read %s" % f)
                return 2
            frepo = repo_of(f)
            fsince = since if frepo == repo else (since_rev if frepo and rev_exists(frepo, since_rev) else None)
            results.append(check_file(f, frepo, fsince, known, agent_names))
    else:
        if since is None:
            print("cost-format: passed, not in force here (%s is not in the history of this repository; --since REV names the first commit of format 1)" % since_rev)
            return 0
        try:
            if a.all:
                rels = sorted("ops/runs/%s/%s" % (d, f) for d in (os.listdir(os.path.join(repo, "ops", "runs")) if os.path.isdir(os.path.join(repo, "ops", "runs")) else [])
                              if os.path.isdir(os.path.join(repo, "ops", "runs", d))
                              for f in os.listdir(os.path.join(repo, "ops", "runs", d)) if f.endswith(".md"))
            else:
                rels = files_in_range(repo, a.range)
        except RuntimeError as e:
            print("cost-format: cannot read commits: %s" % e)
            return 2
        for rel in rels:
            results.append(check_file(os.path.join(repo, rel), repo, since, known, agent_names))
    blocked = [r for r, _ in results if r.problems]
    old = sum(1 for _, s in results if s == "old")
    if blocked:
        print("cost-format: BLOCKED")
        for r in blocked:
            for line in r.problems:
                print("  " + line)
        print("  Fix: cost files are written by the scripts of skill sign / run-cost (format 1) and never by hand; a wrong file is reported to the "
              "agent that owns it (rule 5) and to the maintainer of the script (token-meter).")
        return 1
    print("cost-format: passed, %d file(s) checked, %d of them old (before format 1)" % (len(results), old))
    return 0


if __name__ == "__main__":
    sys.exit(main())
