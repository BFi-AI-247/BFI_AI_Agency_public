#!/usr/bin/env python3
"""sign.py 0.5 – skill `sign` (maintainer: token-meter; definition skills/sign/SKILL.md 0.4.1, tool-master).

One call gives the whole signature line: measured time (Europe/Berlin), answer counter #NNN of the instance, compression
count, tokens since the previous signature. Weighting: weights.py (the one factor table).

  python3 -I skills/sign/scripts/sign.py chat --agent <name> --instance <ID> [--k <n>|?] [--k-base N]
          [--session <id>] [--continued [--no-usage N]] [--run-id <id>] [--task <text>] [--repo <K4>] [--dry-run] [--from N]
  python3 -I skills/sign/scripts/sign.py app  --agent <name> --instance <ID> [--k <n>|?] --model <part of id>
          --model-source <text> --requests N --input N --cache-write N --cache-read N --output N [--continued [--no-usage N]] …
  python3 -I skills/sign/scripts/sign.py run  --agent <name> --instance <ID> [--k <n>|?] [--repo …] [--dry-run]
  (all modes also take --old-repos <clones>, e.g. archive_repo,legacy-rules-repo,Project_Repo, and --model --effort --run-id for the
   head of a new cost file; 0.3: ops/runs format 1 – skill sign 0.4 "Cost file – format 1"; a run writes no row (S2))
  K (0.4, order ops/mail/token-meter/023 = tool-master 073; SKILL.md 0.4.1 bullet `K<n>`, Gotcha 11): in mode chat the script
  counts the compactions itself: K = number of records with "subtype":"compact_boundary" in the session file (not the summary
  records) + --k-base N (whole number >= 0, default 0: compactions before the retained part of the file). --k given -> it wins;
  the second output line says "K from --k (override)" and what the file would give. The row of the cost file ends its Note with
  `K<n>`. Modes app and run: --k, else K? (unchanged). The record format is the one of Secretary_1's finding (021) – no
  compacted session file was available (assumption, see tests: class KFromSessionFile).
  --from N (all modes, N >= 1): only for an instance without a signature yet – the first signature gets #N and the count
  goes on from there (an instance that has counted before its cost file exists, e.g. a chat at the go). With a signature
  already there: exit 1, nothing printed, nothing written. "Signature yet" = a row of kind answer or message in
  ops/runs/<agent>/<ID>.md (after the go and for pilots), else a signature line of this ID in archive_repo post/**/*.md.

Where it writes (switch as in checks/: AGENTS.md exists in the K4 clone = after the go):
  after the go, or for an agent whose K4 agents/<name>.md is IN FORCE (pilots: runner, integrity-keeper – same rule as
  skills/run-cost "Where it writes"): one row in ops/runs/<agent>/<ID>.md, read back; counter = signature rows + 1.
  until the go (all others): tokens through legacy-rules-repo token-meter/messen.py 0.3.3+ (chat → messen.py chat,
  app → messen.py summen) into token-meter/tabellen/<agent>.md exactly as messen.py writes it; the K4 file is not
  written; counter = highest "#NNN" of this ID in the signature lines of archive_repo post/**/*.md + 1 (see Hinweis).
Commit and push stay with the agent (skill mail, commit form).

Output: first line the signature, then Zeit:, Quelle:, Datei:, Hinweis: lines.
  No usage source (0.5, order 20261126-sec-12; Mistral under fair use, no session known): exit 2 as before, but the printed line ends
  after the time – no "Tokens: …" clause; a "Hinweis:" line says why; the cost row is still written ("not measured – no usage
  source …", rule 12). Every other reason for "nicht gemessen" keeps the clause.
Exit: 0 measured · 2 signature printed with "Tokens: nicht gemessen – <Grund>" (no usage source: without the clause) · 1 wrong usage (nothing printed to
stdout, nothing written; the reason on stderr).
"""
import argparse
import glob
import io
import os
import re
import sys
from contextlib import redirect_stdout
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import weights as W  # noqa: E402

VERSION = '0.5'
PROJECTS = os.path.expanduser('~/.claude/projects')   # read at call time (tests replace it)
COLS = ['#', 'Time (measured)', 'Kind', 'Model', 'Requests', 'Input', 'Cache write 5m', 'Cache write 1h', 'Cache read',
        'Output', 'Tokens call (weighted)', 'Tokens agent total (weighted)', 'Cost USD (computed)', 'Run / task', 'Note']
SIGNED = ('answer', 'message')
NO_SOURCE_EN = 'no usage source (no session known: CLAUDE_CODE_SESSION_ID missing, --session not named)'
ID_RE = re.compile(r'^(?P<role>[A-Za-z][A-Za-z0-9_-]*?)_(?:\d+|Lauf_\d{8}-\d{4,6})$')


class Usage(Exception):
    """Wrong usage → exit 1, nothing printed, nothing written."""


class NotMeasured(Exception):
    """No number → exit 2, the signature carries "Tokens: nicht gemessen – <Grund>"."""


class NoUsageSource(NotMeasured):
    """The instance has no usage source at all – no session known (e.g. Mistral under fair use; order 20261126-sec-12). Exit 2 as
    before, but the printed signature line omits the "Tokens: …" clause; the cost row is still written with "not measured – <reason>"
    (rule 12). A session that is named but cannot be read stays a plain NotMeasured: that is a failure, and the clause says so."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Usage(message)


# ---------------------------------------------------------------- names, time, places

def norm(s):
    return (s or '').lower().replace('_', '').replace('-', '')


def check_id(instance, agent):
    """The role part of the ID must equal the agent name without hyphens and underscores (Gotcha 4):
    ProjectAgentA_Lauf_20261125-130042 ↔ project-agent-a passes, Tool_Master_1 ↔ token-meter does not."""
    m = ID_RE.match(instance or '')
    if not m:
        raise Usage('ID %r is neither <Role>_<n> nor <Role>_Lauf_<YYYYMMDD-HHMMSS>' % instance)
    if norm(m.group('role')) != norm(agent):
        raise Usage('ID %s does not belong to agent %s (role part %s) – each agent writes only its own file' % (
            instance, agent, m.group('role')))


def berlin(now=None):
    """Measured time in Europe/Berlin – from the clock, independent of TZ in the environment (Gotcha 8)."""
    from zoneinfo import ZoneInfo
    return (now or datetime.now().astimezone()).astimezone(ZoneInfo('Europe/Berlin'))


def stamp(dt):
    return dt.strftime('%Y-%m-%d %H:%M:%S %Z')


def default_k4():
    return os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def after_go(k4):
    return os.path.isfile(os.path.join(k4, 'AGENTS.md'))


def in_force(k4, agent):
    """agents/<name>.md says IN FORCE (and not NOT IN FORCE) – same test as skills/start/scripts/start.py."""
    p = os.path.join(k4, 'agents', agent + '.md')
    if not os.path.isfile(p):
        return False
    with open(p, encoding='utf-8') as f:
        return re.search(r'(?<!NOT )IN FORCE', f.read()) is not None


def k4_writes(k4, agent):
    return after_go(k4) or in_force(k4, agent)


def old_clone(k4, old_repos, name):
    """Clone of archive_repo or legacy-rules-repo: from --old-repos (matched by folder name), else next to the K4 clone."""
    for d in [x for x in (old_repos or '').split(',') if x.strip()]:
        if norm(os.path.basename(os.path.normpath(d.strip()))) == norm(name):
            return os.path.abspath(d.strip())
    d = os.path.join(os.path.dirname(os.path.abspath(k4)), name)
    return d if os.path.isdir(d) else None


# ---------------------------------------------------------------- cost file, format 1 (after the go; run_cost.py uses it too)

FMT1 = re.compile(r'^Agent: .+ · format: 1\s*$')       # the head line of a format-1 file or part (skill sign 0.4)
ACTIVE_LINE = re.compile(r'^- (?P<id>\S+) · (?P<kind>chat|run) · since .*? · model (?P<model>\S+) · effort (?P<effort>\S+) · run (?P<run>\S+)')


def cost_path(k4, agent, instance):
    return os.path.join(k4, 'ops', 'runs', agent, instance + '.md')


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def is_sep(c):
    return re.fullmatch(r'[-: ]+', ''.join(c)) is not None


def kind_of(instance):
    return 'run' if '_Lauf_' in instance else 'chat'


def state_head(k4, agent, instance):
    """model, effort, run of the instance's line under "## Active" in ops/state/<agent>.md (written by skill start from the
    start text), or None."""
    p = os.path.join(k4, 'ops', 'state', agent + '.md')
    if not os.path.isfile(p):
        return None
    inside = False
    with open(p, encoding='utf-8') as f:
        for ln in f:
            if re.match(r'^## ', ln):
                inside = bool(re.match(r'^## Active\b', ln))
                continue
            if inside:
                m = ACTIVE_LINE.match(ln)
                if m and m.group('id') == instance:
                    return {'model': m.group('model'), 'effort': m.group('effort'), 'run': m.group('run')}
    return None


def head_values(k4, agent, instance, model=None, effort=None, run_id=None):
    """(kind, model, effort, run) of the head of a cost file (format 1): the `## Active` line of the state file, else the
    arguments, else `unknown` – never `–`; a run without a RUN-ID is a usage error (S1, S6)."""
    kind = kind_of(instance)
    st = state_head(k4, agent, instance) or {}
    mod = st.get('model') or model or 'unknown'
    eff = st.get('effort') or effort or 'unknown'
    if kind == 'run':
        run = st.get('run') if st.get('run') not in (None, '–') else run_id
        if not run:
            raise Usage('run %s: no RUN-ID – neither a line under "## Active" in ops/state/%s.md nor --run-id' % (instance, agent))
    else:
        run = '–'
    return kind, mod, eff, run


def head_line(agent, kind, model, effort, run):
    return 'Agent: %s · kind: %s · model: %s · effort: %s · run: %s · format: 1' % (agent, kind, model, effort, run)


def read_rows(path, all_parts=False):
    """Rows of the cost table (COLS) of one instance file – only the format-1 part (below the first head line
    `Agent: … · format: 1`); the older text of a file before format 1 counts in no total (all_parts=True: every COLS table)."""
    if not os.path.isfile(path):
        return []
    rows, ours, on = [], False, all_parts
    with open(path, encoding='utf-8') as f:
        for line in f:
            if FMT1.match(line):
                on = True
            if not on:
                continue
            if not line.startswith('|'):
                ours = ours and line.strip() == ''
                continue
            c = cells(line)
            if c == COLS:
                ours = True
                continue
            if ours and len(c) == len(COLS) and not is_sep(c):
                rows.append(dict(zip(COLS, c)))
    return rows


def has_format1(path):
    if not os.path.isfile(path):
        return False
    with open(path, encoding='utf-8') as f:
        return any(FMT1.match(l) for l in f)


def file_counter(path):
    """Highest number in the first cell of any table row of the file (format 1 and older layouts: `| 155 |`,
    `| 154 (addition) |`) or None if the file has none – the counter of a chat goes on across the old text."""
    best = None
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8') as f:
        for line in f:
            if not line.startswith('|'):
                continue
            c = cells(line)
            m = re.match(r'\d+', c[0]) if c else None
            if m:
                best = max(best or 0, int(m.group()))
    return best


def cell_num(c):
    m = re.search(r'\d+', c or '')
    return int(m.group()) if m else None


def row_raw(r):
    """Cumulative raw values of a row, or None if the row has none (not measured)."""
    vals = [cell_num(r.get(k)) for k in ('Requests', 'Input', 'Cache read', 'Output')]
    if None in vals:
        return None
    return {'requests': vals[0], 'input': vals[1], 'cr': vals[2], 'out': vals[3],
            'cw': (cell_num(r.get('Cache write 5m')) or 0) + (cell_num(r.get('Cache write 1h')) or 0)}


def agent_total(k4, agent):
    """Sum of "Tokens call (weighted)" over all format-1 rows in ops/runs/<agent>/*.md – computed, never typed (Gotcha 9).
    Returns (sum, upper bound?, gap?)."""
    total, upper, gap = 0, False, False
    for p in sorted(glob.glob(os.path.join(k4, 'ops', 'runs', agent, '*.md'))):
        for r in read_rows(p):
            c = r.get('Tokens call (weighted)', '')
            n = cell_num(c)
            if n is None:
                continue
            total += n
            upper = upper or '≤' in c
            gap = gap or 'gap' in c
    return total, upper, gap


def num_cell(n, upper=False, gap=False):
    """A number cell of the file: digits, prefix `≤ ` for an upper bound, suffix ` + gap` after a compaction."""
    if n is None:
        return '–'
    return ('≤ %d' % n if upper else '%d' % n) + (' + gap' if gap else '')


def ger(n, upper=False, gap=False):
    """The number of the German signature line (dots; „+ Lücke“ only here)."""
    return ('≤ %s' if upper else '≈ %s') % W.dots(n) + (' + Lücke' if gap else '')


def en_num(n, upper=False, gap=False):
    return ('≤ ' if upper else '≈ ') + '%d' % n + (' + gap' if gap else '')


def tokens_line_en(call, call_upper, call_gap, total, total_upper, total_gap, source, tail=''):
    """The one `Tokens:` line below the table (plain integers)."""
    c = en_num(call, call_upper, call_gap) if call is not None else 'not weighted – model unknown'
    return 'Tokens: call %s · agent total %s (measured, weighted%s; source %s)' % (c, en_num(total, total_upper, total_gap), tail, source)


def row_line(row):
    return '| ' + ' | '.join(row.get(k, '–') or '–' for k in COLS) + ' |'


TABLE_HEAD = ['| ' + ' | '.join(COLS) + ' |', '|' + '---|' * len(COLS)]


def new_part(path, instance, head2, body):
    """Lines to write for a file that has no format-1 part yet and the text before them (rule 6: old text byte for byte).
    New file: `# <ID> – cost`, head line, empty line, body. File before format 1: its text, an empty line, the head line, an
    empty line, body (skill sign 0.4, „Files before format 1“)."""
    if not os.path.isfile(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        return '', ['# %s – cost' % instance, head2, ''] + body
    with open(path, encoding='utf-8') as f:
        old = f.read()
    return old + ('' if old.endswith('\n') or old == '' else '\n'), [''] + [head2, ''] + body


def put(path, prefix, lines, check):
    text = prefix + '\n'.join(lines) + '\n'
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    with open(path, encoding='utf-8') as f:
        back = f.read()
    if back != text or any(back.count(c) != 1 for c in check):
        raise NotMeasured('read-back of %s failed: row not exactly once' % path)


def write_row(path, instance, head2, row, tokens_line=None):
    """Appends one row to the format-1 table of the instance file and sets the one "Tokens:" line below it. A new file gets
    its head; a file before format 1 gets head and table below its old text. Reads back (Kanon 3.4 §4.2)."""
    line = row_line(row)
    if not has_format1(path):
        prefix, lines = new_part(path, instance, head2, TABLE_HEAD + [line] + (['', tokens_line] if tokens_line else []))
        put(path, prefix, lines, [line])
        return 'row appended to %s and read back: exactly once (not committed)' % path
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    while lines and lines[-1] == '':
        lines.pop()
    fi = next(i for i, x in enumerate(lines) if FMT1.match(x))
    hdr = [i for i, x in enumerate(lines) if i > fi and x.startswith('|') and cells(x) == COLS]
    if hdr:
        end = hdr[0] + 1
        while end < len(lines) and lines[end].startswith('|'):
            end += 1
        lines.insert(end, line)
        end += 1
    else:
        lines += [''] + TABLE_HEAD + [line]
        end = len(lines)
    if tokens_line:
        after = [i for i in range(end, len(lines)) if lines[i].startswith('Tokens:')]
        if after:
            lines[after[0]] = tokens_line
        else:
            lines[end:end] = ['', tokens_line]
    put(path, '', lines, [line])
    return 'row appended to %s and read back: exactly once (not committed)' % path


def mail_counter(repos, instance):
    """Highest `#NNN` of this ID in the signature lines of ops/mail/**/*.md in the given clones (S2); (best, found)."""
    best, found = 0, False
    pat = re.compile(r'^%s · #(\d+)\b' % re.escape(instance), re.M)
    for repo in repos:
        for p in glob.glob(os.path.join(repo, 'ops', 'mail', '**', '*.md'), recursive=True):
            try:
                with open(p, encoding='utf-8') as f:
                    for m in pat.finditer(f.read()):
                        best, found = max(best, int(m.group(1))), True
            except OSError:
                continue
    return best, found


def mail_repos(k4, old_repos):
    return [k4] + [os.path.abspath(d.strip()) for d in (old_repos or '').split(',') if d.strip()]


def models_cell(counter):
    return ', '.join('%s (%d)' % (m, n) for m, n in counter.items()) or '–'


def unknown_text(w):
    return ', '.join('%s: %d' % kv for kv in sorted(w['unknown'].items()))


# ---------------------------------------------------------------- sources

def session_file(session=None):
    sid = session or os.environ.get('CLAUDE_CODE_SESSION_ID')
    if not sid:
        raise NoUsageSource('keine Sitzung bekannt (CLAUDE_CODE_SESSION_ID fehlt, --session nicht genannt)')
    found = glob.glob(os.path.join(PROJECTS, '*', '%s.jsonl' % sid))
    if len(found) != 1:
        raise NotMeasured('Sitzung %s: %d Sitzungsdateien unter %s (erwartet 1)' % (sid, len(found), PROJECTS))
    return found[0], ('--session' if session else 'CLAUDE_CODE_SESSION_ID')


def post_counter(archive_repo, instance):
    """Until the go: the next counter = the highest #NNN of this ID in signature lines of archive_repo post/**/*.md + 1
    (second value: whether the ID has any signature line there)."""
    best, found = 0, False
    pat = re.compile(r'^%s · #(\d+)\b' % re.escape(instance), re.M)
    for p in glob.glob(os.path.join(archive_repo, 'post', '*', '*.md')):
        try:
            with open(p, encoding='utf-8') as f:
                for m in pat.finditer(f.read()):
                    best, found = max(best, int(m.group(1))), True
        except OSError:
            continue
    return best + 1, found


def messen_call(dig, argv):
    """Runs legacy-rules-repo token-meter/messen.py main(argv) in this process; returns (exit, footer, other lines)."""
    path = os.path.join(dig, 'token-meter', 'messen.py')
    if not os.path.isfile(path):
        raise NotMeasured('token-meter/messen.py nicht gefunden in %s' % dig)
    import importlib.util
    spec = importlib.util.spec_from_file_location('messen_k3', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = mod.main(argv)
    footer, rest = None, []
    for line in buf.getvalue().splitlines():
        if line.startswith('Fußzeile: '):
            footer = line[len('Fußzeile: '):]
        elif not line.startswith('Zeit: '):
            rest.append(line)
    return code, footer, rest


# ---------------------------------------------------------------- the three modes

def prev_time_of(row):
    try:
        from zoneinfo import ZoneInfo
        t = datetime.strptime(row['Time (measured)'][:19], '%Y-%m-%d %H:%M:%S')
        return t.replace(tzinfo=ZoneInfo('Europe/Berlin'))
    except (ValueError, KeyError):
        return None


def zero_weigh():
    """No new answer since the previous row: call 0 (S4), never a copy of the previous row."""
    from collections import Counter
    return {'weighted': 0, 'upper': False, 'low': 0, 'high': 0, 'usd': 0.0, 'unknown': {}, 'empty': {}, 'models': Counter(),
            'known_answers': 0}


def restart_reason(a, prev, prev_t, answers):
    """Why the session file does not continue the previous row (None if it does): fewer answers than the row counted, other
    raw values in the first answers, or the file starts after the previous measurement (older lines gone)."""
    n = prev['requests']
    if n > len(answers):
        return 'die vorige Zeile nennt %d Anfragen, die Datei hat %d' % (n, len(answers))
    first = W.raw(answers[:n])
    if any(first[k] != prev[k] for k in ('input', 'cw', 'cr', 'out')):
        return 'die Rohwerte der vorigen Zeile passen nicht zu den ersten %d Antworten der Datei' % n
    info = W.compaction_info(a.src)
    t0 = W.utc(info['first_ts'] or '')
    if prev_t is not None and t0 is not None and t0 > prev_t:
        return 'die Datei beginnt (%s) nach der vorigen Messung – die älteren Zeilen fehlen' % info['first_ts']
    return None


def measure_chat(a, prev, prev_t, prev_no, answers):
    """Call since the previous measured row. Returns dict for the row and the signature.
    0.3 (Secretary_1 finding, ops/mail/token-meter/021): a session file that restarts at a compaction is recognised by its
    compaction mark (or by --continued); the part before the compaction is „not measured“ – never a difference across it."""
    hints, gap, notes = [], False, []
    if prev is None:
        new = answers
        hints.append('erste Zeile dieser Instanz: Aufruf = Sitzung bis jetzt (%d Antworten)' % len(answers))
        if a.legacy:
            notes.append('first row of format 1: whole session so far; the rows above are not counted')
    else:
        broken = restart_reason(a, prev, prev_t, answers)
        info = W.compaction_info(a.src)
        if broken and not a.continued and not info['marks']:
            raise NotMeasured('%s – Verdichtung der Sitzung oder andere Sitzung? Bei Verdichtung --continued nennen' % broken)
        if a.continued and not broken:
            raise Usage('--continued: the session file continues the previous row – measure without it (else counted twice)')
        if broken:
            new, gap = answers, True
            how = ('automatisch erkannt an der Verdichtungsmarke (%d in der Datei, letzte %s)' % (info['marks'], info['last'])
                   if not a.continued else '--continued')
            hints.append('Verdichtung (%s): gezählt ist die ganze Datei ab der Verdichtung (%s); die Anfragen zwischen der Zeile #%s '
                         'und der Verdichtung sind nicht gemessen' % (how, broken, prev_no))
            notes.append('gap: file restarted at a compaction (%s); requests between #%s and the compaction not measured' % (
                info['last'] or 'mark not found', prev_no))
        else:
            new = answers[prev['requests']:]
            if not new:
                notes.append('no new answer since #%s' % prev_no)
    w = W.weigh(new) if new else zero_weigh()
    start = len(answers) - len(new)
    notes += ['after pause %d min' % m for _, m in W.pauses(answers, start)]
    return {'answers': answers, 'new': new, 'w': w, 'gap': gap, 'hints': hints, 'notes': notes, 'raw': W.raw(answers)}


def measure_app(a, prev, prev_t, prev_no):
    cur = {'requests': a.requests, 'input': a.input, 'cw': a.cache_write, 'cr': a.cache_read, 'out': a.output}
    hints, gap, notes = [], False, []
    if prev is None:
        diff = dict(cur)
        hints.append('erste Zeile dieser Instanz: Aufruf = Summen der Sitzung bis jetzt')
        if a.legacy:
            notes.append('first row of format 1: whole session so far; the rows above are not counted')
    elif a.continued:
        diff, gap = dict(cur), True
        hints.append('Zusammenfassung des Chats: explain-usage zählt neu; Aufruf = ganze neue Summe, der Teil davor ist nicht gezählt')
    else:
        diff = {k: cur[k] - prev[k] for k in cur}
        if any(v < 0 for v in diff.values()):
            raise NotMeasured('Summen kleiner als in der vorigen Zeile – Zusammenfassung des Chats? Dann --continued nennen')
        if not any(diff.values()):
            notes.append('no new answer since #%s' % prev_no)
    if a.no_usage:
        hints.append('%d Antwort(en) ohne Verbrauchsangabe nicht gezählt' % a.no_usage)
    w = W.weigh_sums(a.model, diff['input'], diff['cw'], diff['cr'], diff['out'])
    if prev_t is not None:
        minutes = (berlin() - prev_t).total_seconds() / 60
        if minutes > W.PAUSE_MIN and diff['cw'] >= W.LARGE_WRITE:
            notes.append('after pause %d min' % round(minutes))
    hints.append('Modell %s laut %s; explain-usage teilt das Cache-Schreiben nicht: Obergrenze (alles 1 Stunde)%s' % (
        a.model, a.model_source, ', Spanne %s bis %s' % (W.dots(w['low']), W.dots(w['high'])) if w['low'] is not None else ''))
    return {'w': w, 'gap': gap, 'hints': hints, 'notes': notes, 'raw': cur}


def tokens_text(w, call_gap, total, total_upper, total_gap):
    """German token part of the signature (token-meter verfahren.md §4)."""
    extra = ''
    if w['unknown']:
        extra = '; nicht gewichtet – Modell unbekannt: %s Antwort(en)' % unknown_text(w)
    if w['weighted'] is None:
        call = 'Aufruf: nicht gewichtet – Modell unbekannt (%s)' % unknown_text(w)
        return 'Tokens %s · Rolle gesamt %s (gemessen, gewichtet)' % (call, ger(total, total_upper, total_gap))
    upper_note = '; Obergrenze: Cache-Schreiben als 1 Stunde gerechnet' if w['upper'] or total_upper else ''
    return 'Tokens Aufruf %s · Rolle gesamt %s (gemessen, gewichtet%s%s)' % (
        ger(w['weighted'], w['upper'], call_gap), ger(total, total_upper, total_gap), upper_note, extra)


def args(argv):
    p = Parser(prog='sign.py')
    p.add_argument('mode', choices=['chat', 'app', 'run'])
    p.add_argument('--agent', required=True)
    p.add_argument('--instance', required=True)
    p.add_argument('--k')
    p.add_argument('--k-base', dest='k_base', type=int)
    p.add_argument('--session')
    p.add_argument('--continued', action='store_true')
    p.add_argument('--no-usage', dest='no_usage', type=int)
    p.add_argument('--run-id', dest='run_id')
    p.add_argument('--task')
    p.add_argument('--repo')
    p.add_argument('--old-repos', dest='old_repos')
    p.add_argument('--dry-run', dest='dry_run', action='store_true')
    p.add_argument('--from', dest='from_n', type=int)
    p.add_argument('--model')
    p.add_argument('--effort')
    p.add_argument('--model-source', dest='model_source')
    for n in ('requests', 'input', 'cache-write', 'cache-read', 'output'):
        p.add_argument('--' + n, dest=n.replace('-', '_'), type=int)
    a = p.parse_args(argv)
    if a.no_usage is not None and not a.continued:
        raise Usage('--no-usage only with --continued')
    if a.mode == 'app':
        if not a.model or not a.model_source or None in (a.requests, a.input, a.cache_write, a.cache_read, a.output):
            raise Usage('app needs --model --model-source --requests --input --cache-write --cache-read --output')
        if min(a.requests, a.input, a.cache_write, a.cache_read, a.output) < 0:
            raise Usage('sums must not be negative')
    if a.mode == 'run' and (a.continued or a.session):
        raise Usage('run: no tokens here – the run measures at its end with run-cost')
    if a.from_n is not None and a.from_n < 1:
        raise Usage('--from is a whole number from 1')
    if a.k is not None and not re.fullmatch(r'\d+|\?', str(a.k)):
        raise Usage('--k is a number or ?')
    if a.k_base is not None and a.mode != 'chat':
        raise Usage('--k-base only in mode chat (K is counted from the session file there)')
    if a.k_base is not None and a.k_base < 0:
        raise Usage('--k-base is a whole number from 0')
    a.k_base = a.k_base or 0
    check_id(a.instance, a.agent)
    a.repo = os.path.abspath(a.repo or default_k4())
    return a


def k_text(k):
    return 'K? (nicht prüfbar)' if k == '?' else 'K%s' % k


def resolve_k(a):
    """(K, second output line or None) – 0.4 (order ops/mail/token-meter/023). Mode chat: K = compact_boundary records of the
    session file + --k-base; --k given wins and the line says so and what the file would give. Modes app and run: --k, else '?'
    (no line). The record format is assumed from Secretary_1's finding 021 (weights.compaction_info 'boundaries')."""
    if a.mode != 'chat':
        return (a.k if a.k is not None else '?'), None
    file_k = why = basis = None
    try:
        src, _ = session_file(a.session)
        n = W.compaction_info(src)['boundaries']
        file_k = n + a.k_base
        basis = '%d compact_boundary record(s) in the session file + --k-base %d' % (n, a.k_base)
    except NotMeasured as e:
        why = str(e)
    if a.k is not None:
        would = 'the session file would give K%d (%s)' % (file_k, basis) if file_k is not None else 'the session file gives no count (%s)' % why
        return a.k, 'K: K%s from --k (override); %s' % (a.k, would)
    if file_k is None:
        return '?', 'K: K? (nicht prüfbar) – %s; pass --k' % why
    return str(file_k), 'K: K%d from the session file: %s' % (file_k, basis)


def run(a, out):
    now = berlin()
    a.k, a.k_line = resolve_k(a)
    head = '%s · #%%03d · %s · %s (gemessen)' % (a.instance, k_text(a.k), stamp(now))
    if not k4_writes(a.repo, a.agent):
        return until_go(a, out, now, head)
    if a.mode == 'run':
        return run_message(a, out, now, head)
    path = cost_path(a.repo, a.agent, a.instance)
    kind, h_model, h_effort, h_run = head_values(a.repo, a.agent, a.instance, a.model, a.effort, a.run_id)
    head2 = head_line(a.agent, kind, h_model, h_effort, h_run)
    last = file_counter(path)
    counter = (last or 0) + 1
    if a.from_n is not None:
        if last is not None:
            raise Usage('--from %d: %s already has signature rows (next would be #%03d) – --from only for the first signature; nothing written' % (
                a.from_n, os.path.relpath(path, a.repo), counter))
        counter = a.from_n
    a.legacy = os.path.isfile(path) and not has_format1(path)
    task = ' · '.join(x for x in (a.run_id, a.task) if x) or '–'
    base = {'#': '%03d' % counter, 'Time (measured)': stamp(now), 'Kind': 'answer', 'Run / task': task.replace('|', '/')}
    prev_rows = [r for r in read_rows(path) if r.get('Kind') == 'answer' and row_raw(r) is not None]
    prev = row_raw(prev_rows[-1]) if prev_rows else None
    prev_t = prev_time_of(prev_rows[-1]) if prev_rows else None
    prev_no = prev_rows[-1]['#'] if prev_rows else None
    clock = now.strftime('%H:%M:%S')
    try:
        if a.mode == 'chat':
            a.src, choice = session_file(a.session)
            answers, last_t = W.read_answers(a.src)
            if not answers:
                raise NotMeasured('keine Antwort mit usage in %s' % a.src)
            m = measure_chat(a, prev, prev_t, prev_no, answers)
            source = 'Quelle: %s · Wahl: %s · Modellfeld: %s · letzte Antwort: %s' % (
                a.src, choice, models_cell(m['w']['models']), stamp(berlin(W.utc(answers[-1]['t1'] or answers[-1]['t0']))) if answers[-1].get('t0') else '–')
            model_cell = models_cell(m['w']['models'])
            src_en = 'session file %s, %s' % (os.path.basename(a.src), clock)
        else:
            m = measure_app(a, prev, prev_t, prev_no)
            source = 'Quelle: explain-usage (Summen der Sitzung, übergeben), Modell laut %s' % a.model_source
            model_cell = '%s (from %s)' % (a.model, a.model_source.replace('|', '/'))
            src_en = 'explain-usage, %s' % clock
    except NotMeasured as e:
        no_source = isinstance(e, NoUsageSource)
        reason = NO_SOURCE_EN if no_source else str(e).replace('|', '/')
        row = dict(base, Note='not measured – %s; K%s' % (reason, a.k))
        # 0.5: no usage source at all (Mistral, fair use) → the line carries time and counter only; every other reason keeps the clause
        out.append(head % counter + ('' if no_source else ' · Tokens: nicht gemessen – %s' % e))
        out.append('Zeit: %s (gemessen)' % stamp(now))
        out.append('Datei: ' + ('dry run, nothing written' if a.dry_run else
                                write_row(path, a.instance, head2, row, 'Tokens: not measured – %s' % reason.replace('\n', ' '))))
        if no_source:
            out.append('Hinweis: Tokens-Klausel entfällt – keine Verbrauchsquelle: %s; die Kostenzeile steht mit „not measured“ in der Datei (Regel 12)' % e)
        return 2
    w, r = m['w'], m['raw']
    total, t_up, t_gap = agent_total(a.repo, a.agent)
    call = w['weighted']
    total += call or 0
    t_up, t_gap = t_up or (w['upper'] and call is not None), t_gap or m['gap']
    notes = list(m['notes'])
    if w['unknown']:
        notes.append('not weighted – model unknown: %s' % unknown_text(w))
    if w['empty']:
        notes.append('%d answer(s) without tokens' % sum(w['empty'].values()))
    if a.mode == 'app':
        cw5, cw1 = 0, r['cw']
        notes.append('upper bound: all %d cache write without split counted as 1 hour (in Cache write 1h)%s' % (
            r['cw'], ', span %s–%s' % (w['low'], w['high']) if w['low'] is not None else ''))
    else:
        unsplit = max(r['cw'] - r['cw5'] - r['cw1h'], 0)
        cw5, cw1 = r['cw5'], r['cw1h'] + unsplit
        if unsplit:
            notes.append('upper bound: %d cache write without split counted as 1 hour (in Cache write 1h)' % unsplit)
    notes.append('K%s' % a.k)
    row = dict(base, Model=model_cell, Requests=str(r['requests']), Input=str(r['input']),
               **{'Cache write 5m': str(cw5), 'Cache write 1h': str(cw1), 'Cache read': str(r['cr']), 'Output': str(r['out']),
                  'Tokens call (weighted)': num_cell(call, w['upper'], m['gap']),
                  'Tokens agent total (weighted)': num_cell(total, t_up, t_gap),
                  'Cost USD (computed)': '%.4f' % w['usd'] if w['usd'] is not None else '–',
                  'Note': '; '.join(notes).replace('|', '/') or '–'})
    tline = tokens_line_en(call, w['upper'], m['gap'], total, t_up, t_gap, src_en)
    out.append(head % counter + ' · ' + tokens_text(w, m['gap'], total, t_up, t_gap))
    out.append('Zeit: %s (gemessen)' % stamp(now))
    out.append(source)
    out.append('Datei: ' + ('dry run, nothing written' if a.dry_run else write_row(path, a.instance, head2, row, tline)))
    out += ['Hinweis: ' + h for h in m['hints']]
    out += ['Hinweis: Zeile „%s“' % n for n in m['notes']]
    if w['unknown']:
        out.append('Hinweis: nicht gewichtet – Modell unbekannt: %s; in Aufruf und Rolle gesamt nicht enthalten (weights.py FACTORS)' % unknown_text(w))
    return 0


def run_message(a, out, now, head):
    """Mode run after the go (S2): no row, no file. The counter is the highest #NNN of this ID in the signature lines of
    ops/mail/**/*.md of the K4 clone and of each clone of --old-repos, + 1; the run's cost is its one run-end row (run-cost)."""
    best, found = mail_counter(mail_repos(a.repo, a.old_repos), a.instance)
    counter = best + 1
    if a.from_n is not None:
        if found:
            raise Usage('--from %d: %s already signed in ops/mail (next would be #%03d) – --from only for the first signature; nothing written' % (
                a.from_n, a.instance, counter))
        counter = a.from_n
    out.append(head % counter + ' · Tokens: am Ende des Laufs (run-cost)')
    out.append('Zeit: %s (gemessen)' % stamp(now))
    out.append('Datei: nichts geschrieben (ein Lauf schreibt keine Zeilen beim Signieren; Kosten am Ende mit run-cost)')
    out.append('Hinweis: Zähler = höchste #NNN dieser Kennung in den Signaturzeilen von ops/mail/**/*.md (%s) + 1' % ', '.join(mail_repos(a.repo, a.old_repos)))
    return 0


def until_go(a, out, now, head):
    """Before the go: no K4 file. Tokens through messen.py into the old table; counter from archive_repo post signatures."""
    c1 = old_clone(a.repo, a.old_repos, 'archive_repo')
    if not c1:
        raise Usage('until the go the counter is read from archive_repo post/ – clone not found (--old-repos)')
    counter, signed = post_counter(c1, a.instance)
    if a.from_n is not None:
        if signed:
            raise Usage('--from %d: %s already has signature lines in archive_repo post/ (next would be #%03d) – --from only for the first signature; nothing written' % (
                a.from_n, a.instance, counter))
        counter = a.from_n
    hints = ['bis zum Go: Zähler = höchste #NNN dieser Kennung in den Signaturzeilen von archive_repo post/ + 1 (%s); '
             'Antworten im Chat, die keine Nachricht sind, zählt er nicht' % c1]
    if a.mode == 'run':
        out.append(head % counter + ' · Tokens: am Ende des Laufs (run-cost)')
        out.append('Zeit: %s (gemessen)' % stamp(now))
        out.append('Datei: nichts geschrieben (bis zum Go keine K4-Datei; Kanon 3.4 §4.8: der Lauf misst am Ende)')
        out += ['Hinweis: ' + h for h in hints]
        return 0
    dig = old_clone(a.repo, a.old_repos, 'legacy-rules-repo')
    argv = []
    if a.mode == 'chat':
        argv = ['chat', '--rolle', a.agent, '--kennung', a.instance, '--neu'] + (['--sitzung', a.session] if a.session else [])
    else:
        argv = ['summen', '--rolle', a.agent, '--kennung', a.instance, '--modell', a.model, '--modellquelle', a.model_source,
                '--anfragen', str(a.requests), '--eingabe', str(a.input), '--cache-schreiben', str(a.cache_write),
                '--cache-lesen', str(a.cache_read), '--ausgabe', str(a.output)]
    if a.continued:
        argv.append('--fortsetzung')
    if a.no_usage:
        argv += ['--ohne-angabe', str(a.no_usage)]
    if a.run_id:
        argv += ['--run-id', a.run_id]
    if a.task:
        argv += ['--vorhaben', a.task]
    if not a.dry_run:
        argv.append('--anhaengen')
    try:
        if not dig:
            raise NotMeasured('legacy-rules-repo nicht gefunden (--old-repos)')
        code, footer, rest = messen_call(dig, argv)
    except NotMeasured as e:
        code, footer, rest = 2, 'Tokens: nicht gemessen – %s' % e, []
    out.append(head % counter + ' · ' + (footer or 'Tokens: nicht gemessen – messen.py gab keine Fußzeile'))
    out.append('Zeit: %s (gemessen)' % stamp(now))
    out.append('Quelle: legacy-rules-repo token-meter/messen.py %s (bis zum Go, Kanon 3.4 §4.8)' % ' '.join(argv))
    out += rest
    out += ['Hinweis: ' + h for h in hints]
    if a.dry_run:
        out.append('Datei: dry run, nothing written')
    return 0 if code == 0 and footer and 'nicht gemessen' not in footer else 2


def main(argv=None):
    out = []
    try:
        a = args(sys.argv[1:] if argv is None else argv)
        code = run(a, out)
        if getattr(a, 'k_line', None):
            out.insert(1, a.k_line)
    except Usage as e:
        sys.stderr.write('sign.py: %s\n' % e)
        return 1
    print('\n'.join(out))
    return code


if __name__ == '__main__':
    sys.exit(main())
