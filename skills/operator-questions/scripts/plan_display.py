#!/usr/bin/env python3
"""operator-questions / plan_display – print the run plan for the operator, one line per start, never wrapping.

Skill operator-questions 0.1 (built by Tool_Builder_Lauf_20261127-124757, run AgencyRun-20261127-1211, need
ops/queue/secretary/20261126-sec-28; format by the operator, chat Secretary_3, 27.11.2026 11:5x and 12:0x).

It runs council-run's plan.py (--format json) over the run journal and prints:

  Plan <12 characters of the checksum> · PARALLEL <n> · LIMIT <n>
  Welle <N>
    <role> · <model> <effort> · [<size> · ][project · ]<need ids> · <one-line task>

One line per start, no column padding, no line longer than --width (default 100): the task is cut at a word boundary
with "…" when it does not fit. It reads only; it writes nothing.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

VERSION = '0.1'
HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.abspath(os.path.join(HERE, '..', '..'))
DEFAULT_REPO = os.path.abspath(os.path.join(SKILLS, '..'))
SEP = ' · '
ELLIPSIS = '…'
MIN_TASK = 12                       # a task shorter than this is not worth a line; ids are shortened first
PROVENANCE = re.compile(r'^(?:N\d+\s*[-–—]\s*)?carried from [^:]*:\s*', re.I)
CLAUSE_END = re.compile(r'\s[-–—]\s|\s\(|:\s|;\s|\.\s')
# files in the journal folders that are not needs (the start statements of a run) – never an error of the plan
NOT_A_NEED = re.compile(r'^start-\d+\.md$')


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def strip_parens(text):
    """Remove parenthesised groups, innermost first (one level of nesting is enough for need texts)."""
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r'\s*\([^()]*\)', '', text)
    return text


def short_task(was, limit=None):
    """First clause of a need's `was:` text, at least ~20 characters, cut at a word boundary with an ellipsis."""
    t = ' '.join((was or '').split())
    t = PROVENANCE.sub('', t)
    t = strip_parens(t)
    t = t.replace('`', '')
    clauses, pos = [], 0
    for m in CLAUSE_END.finditer(t):
        clauses.append(t[pos:m.start()])
        pos = m.end()
    clauses.append(t[pos:])
    out = ''
    for c in clauses:
        out = (out + ' – ' + c) if out else c
        if len(out) >= 20:
            break
    out = out.strip(' -–—:;,.')
    return fit(out, limit) if limit is not None else out


def fit(text, limit):
    """Cut text to at most limit characters, at a word boundary, with the ellipsis counted."""
    if limit <= 0:
        return ''
    if len(text) <= limit:
        return text
    if limit == 1:
        return ELLIPSIS
    cut = text[:limit - 1]
    if ' ' in cut and text[limit - 1] != ' ':
        cut = cut[:cut.rfind(' ')]
    return cut.rstrip(' -–—:;,.') + ELLIPSIS


def short_ids(ids):
    """Ids that share the leading date part print it once: '20261126-sec-24, sec-27'."""
    out = []
    first = None
    for i in ids:
        head, sep, rest = i.partition('-')
        if first is None or not sep or head != first:
            out.append(i)
            first = head if sep else None
        else:
            out.append(rest)
    return ', '.join(out)


def start_line(start, width, with_size=False):
    pts = start['points']
    ids = [p['id'] for p in pts]
    head = [start['role'], '%s %s' % (start['model'], start['effort'])]
    if with_size:
        head.append(start['size'])
    if start.get('project'):
        head.append('project')
    prefix = '  ' + SEP.join(head) + SEP
    id_text = short_ids(ids)
    if len(prefix) + len(id_text) + len(SEP) + MIN_TASK > width and len(ids) > 1:
        id_text = '%s +%d' % (ids[0], len(ids) - 1)
    task = short_task(pts[0]['was'])
    if len(ids) > 1 and len(prefix) + len(id_text) + len(SEP) + len(task) + 5 <= width:
        task += ' (+%d)' % (len(ids) - 1)
    room = width - len(prefix) - len(id_text) - len(SEP)
    line = prefix + id_text
    if room >= MIN_TASK:
        line += SEP + fit(task, room)
    return fit_line(line, width)


def fit_line(line, width):
    """Last guard: nothing leaves this script longer than width (a wrapped line is the failure this skill exists for)."""
    return line if len(line) <= width else line[:width - 1] + ELLIPSIS


def newest_start_statement(queue):
    files = sorted(glob.glob(os.path.join(queue, '*', 'start-*.md')))
    return files[-1] if files else None


def read_start_statement(path):
    """PARALLEL, LIMIT and checksum named by a start statement (`PARALLEL 4, LIMIT 10, checksum sha256:…`)."""
    with open(path, encoding='utf-8', errors='replace') as fh:
        text = fh.read()
    m = re.search(r'PARALLEL\s+(\d+)\s*,\s*LIMIT\s+(\d+)', text)
    c = re.search(r'sha256:([0-9a-f]{64})', text)
    return (int(m.group(1)), int(m.group(2))) if m else None, (c.group(1) if c else None)


def run_plan(plan_py, journal, parallel, limit):
    if not os.path.isfile(plan_py):
        raise Fail('plan.py not found: %s' % plan_py)
    cmd = [sys.executable, '-I', plan_py, '--journal', journal, '--parallel', str(parallel), '--limit', str(limit),
           '--format', 'json']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise Fail('plan.py failed (exit %d): %s' % (r.returncode, (r.stderr or r.stdout).strip()[:300]))
    try:
        return json.loads(r.stdout)
    except ValueError as e:
        raise Fail('plan.py printed no JSON: %s' % e)


def render(plan, width, with_size=False, bound_checksum=None, statement_name=None):
    lines = ['Plan %s%sPARALLEL %d%sLIMIT %d' % (plan['checksum'][7:19], SEP, plan['parameters']['parallel'], SEP,
                                                 plan['parameters']['limit'])]
    for w in plan['waves']:
        lines.append('Welle %d' % w['wave'])
        for s in w['starts']:
            lines.append(start_line(s, width, with_size))
    if not plan['waves']:
        lines.append('Keine Starts geplant.')
    if plan['open']:
        lines.append('Offen')
        for o in plan['open']:
            lines.append(fit_line('  %s%s%s%s%s' % (o['id'], SEP, o['role'], SEP, o['reason']), width))
    errors = [e for e in plan['errors'] if not NOT_A_NEED.match(os.path.basename(e['file']))]
    if errors:
        lines.append('Fehler im Journal')
        for e in errors:
            lines.append(fit_line('  %s – %s' % (e['file'], e['error']), width))
    if bound_checksum and bound_checksum != plan['checksum'][7:]:
        lines.append(fit_line('Hinweis: %s nennt %s – dieser Plan ist ein anderer.' % (statement_name, bound_checksum[:12]),
                              width))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='operator-questions plan_display: the run plan, one line per start')
    ap.add_argument('--repo', default=DEFAULT_REPO, help='the K4 clone (default: the clone that holds this script)')
    ap.add_argument('--journal', help='run journal (default: <repo>/ops/queue)')
    ap.add_argument('--parallel', type=int, help='default: from the newest start statement')
    ap.add_argument('--limit', type=int, help='default: from the newest start statement')
    ap.add_argument('--width', type=int, default=100, help='longest line, default 100')
    ap.add_argument('--size', action='store_true', help='also print the size of each start (klein/mittel/groß)')
    ap.add_argument('--plan-py', help='default: <repo>/skills/council-run/scripts/plan.py')
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    repo = os.path.abspath(a.repo)
    journal = a.journal or os.path.join(repo, 'ops', 'queue')
    plan_py = a.plan_py or os.path.join(repo, 'skills', 'council-run', 'scripts', 'plan.py')
    if a.width < 40:
        print('--width must be at least 40', file=sys.stderr)
        return 2
    stmt = newest_start_statement(journal)
    params, bound = (None, None)
    if stmt:
        params, bound = read_start_statement(stmt)
    parallel = a.parallel if a.parallel is not None else (params[0] if params else None)
    limit = a.limit if a.limit is not None else (params[1] if params else None)
    if parallel is None or limit is None or parallel < 1 or limit < 0:
        print('PARALLEL and LIMIT are not known: no start statement names them in %s – pass --parallel and --limit'
              % journal, file=sys.stderr)
        return 2
    try:
        plan = run_plan(plan_py, journal, parallel, limit)
    except Fail as e:
        print('plan_display: %s' % e, file=sys.stderr)
        return e.code
    # the note about the bound checksum only when the parameters came from that statement (same parameters, same plan)
    use_bound = bound if (a.parallel is None and a.limit is None) else None
    print(render(plan, a.width, a.size, use_bound, os.path.basename(stmt) if stmt else None))
    return 0


if __name__ == '__main__':
    sys.exit(main())
