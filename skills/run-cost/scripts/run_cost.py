#!/usr/bin/env python3
"""run_cost.py 0.2 – skill `run-cost` (maintainer: token-meter; definition skills/run-cost/SKILL.md 0.2.1, tool-master).

At the end of a run: measure what the run cost from its own agent file, without its final answer (Kanon 3.4 §4.8).
Weighting: skills/sign/scripts/weights.py; cost file and switches: skills/sign/scripts/sign.py.

  python3 -I skills/run-cost/scripts/run_cost.py agent  --agent <name> --instance <ID>
          [--agent-id <id> | --description "<text of the agent call>" | --own-session [--session <id>]]
          [--expect-model <part of id>] [--effort <e>] [--run-id <RUN-ID>] [--task <text>] [--decisions N]
          [--repo <K4 clone>] [--old-repos …] [--dry-run]
  python3 -I skills/run-cost/scripts/run_cost.py runner --instance Runner_Lauf_<…> --run-id <RUN-ID>
          --agents "<ID>=<agent-id>[@<wave>][,<ID>=<agent-id>[@<wave>]…]" [--session <runner session id>]
          [--expect-model <m>] [--effort <e>] [--repo …] [--dry-run]

0.2 (order ops/mail/token-meter/019 S6, S7; 022 item 3): ops/runs format 1 (skill sign 0.4 „Cost file – format 1“, run-cost „Run
summary – format 1“): head from the `## Active` line of ops/state/<agent>.md, else --expect-model / --effort / --run-id, else
`unknown` (a run without a RUN-ID: exit 1); exactly one row `run-end`; digits only; the runner's file = its own run-end row +
the run summary, totals computed. `--own-session` (022 item 3, Gotcha 9): the run of a scheduled task has no agent file – its
own session file `~/.claude/projects/<folder>/<CLAUDE_CODE_SESSION_ID>.jsonl` is the source; agent files of its own subagents
are not part of it (they belong to the instances' rows) and are named in the hint.

Choosing the file (agent): --agent-id; else the agent files of the own session (CLAUDE_CODE_SESSION_ID) whose meta.json
"description" equals --description (case ignored); else the only agent file without "finished": true. More than one
candidate or none → no number, exit 2 – never pick one (Gotcha 2).

Where it writes: after the go, or for an agent IN FORCE in K4 (runner, integrity-keeper): ops/runs/<agent>/<ID>.md –
agent: the run-end row and the line "Tokens: call ≈ … · agent total ≈ … (measured, weighted, without final answer; …)";
runner: its run-end row and the run summary. A file that already has a format-1 part is never extended (exit 1). Until the go (all others): legacy-rules-repo
token-meter/messen.py lauf --agent <id> --anhaengen into token-meter/tabellen/<agent>.md; nothing in K4.

Output: first line the German cost line for state and log, then Quelle: and Hinweis: lines.
Exit: 0 measured · 2 not measured (the line "Tokens: not measured – <reason>" is still written after the go) · 1 wrong usage.
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIGN = os.path.abspath(os.path.join(HERE, '..', '..', 'sign', 'scripts'))
if SIGN not in sys.path:
    sys.path.insert(0, SIGN)
import sign as S  # noqa: E402
import weights as W  # noqa: E402

VERSION = '0.2'
Usage, NotMeasured = S.Usage, S.NotMeasured


def meta_of(path):
    try:
        with open(path[:-len('.jsonl')] + '.meta.json', encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def agent_files(session=None):
    sid = session or os.environ.get('CLAUDE_CODE_SESSION_ID')
    files = glob.glob(os.path.join(S.PROJECTS, '*', sid, 'subagents', 'agent-*.jsonl')) if sid else []
    if not files:
        files = glob.glob(os.path.join(S.PROJECTS, '*', '*', 'subagents', 'agent-*.jsonl'))
    return sorted(files)


def by_id(agent_id, session=None):
    agent_id = agent_id.replace('agent-', '')
    found = [p for p in agent_files(session) if os.path.basename(p) == 'agent-%s.jsonl' % agent_id]
    if len(found) != 1:
        raise NotMeasured('Agentendatei agent-%s.jsonl: %d gefunden (erwartet 1)' % (agent_id, len(found)))
    return found[0], 'ausdrücklich (--agent-id)'


def choose(agent_id=None, description=None):
    """(path, how chosen) or NotMeasured."""
    if agent_id:
        return by_id(agent_id)
    cand = agent_files()
    if not cand:
        raise NotMeasured('keine Agentendatei unter %s/*/*/subagents/' % S.PROJECTS)
    how = 'einzige nicht beendete Agentendatei (meta.json ohne finished)'
    if description:
        cand = [p for p in cand if str(meta_of(p).get('description', '')).strip().lower() == description.strip().lower()]
        if not cand:
            raise NotMeasured('keine Agentendatei mit description „%s“' % description)
        how = 'description „%s“' % description
        if len(cand) == 1:
            return cand[0], how
    open_ = [p for p in cand if meta_of(p).get('finished') is not True]
    if len(open_) == 1:
        return open_[0], how + (', davon die einzige nicht beendete' if description else '')
    raise NotMeasured('%d nicht beendete Agentendateien%s – mit --description "<Rolle> Lauf" oder --agent-id wählen (%s)' % (
        len(open_), ' mit dieser description' if description else '', ', '.join(os.path.basename(p) for p in open_[:4]) or '–'))


def model_check(expect, meta, w):
    """Hints when the model of the start text differs from meta.json or from the model field of the answers (Gotcha 3)."""
    out = []
    fields = [m for m in w['models'] if m]
    if expect and not any(expect in m for m in fields):
        out.append('Modell: erwartet „%s“ (Startangabe), Modellfeld der Antworten %s – Abweichung, nicht verborgen' % (
            expect, models_text(w)))
    elif expect and any(expect not in m for m in fields):
        out.append('Modell: neben „%s“ auch %s im Modellfeld' % (expect, models_text(w)))
    meta_model = ' '.join(str(meta.get(k, '')) for k in ('model', 'pickedEffortModel'))
    if expect and meta and expect not in meta_model:
        out.append('Modell: meta.json nennt %s, erwartet „%s“' % (meta_model.strip() or '–', expect))
    return out


def models_text(w):
    return S.models_cell(w['models'])


def measure_file(path):
    answers, last = W.read_answers(path)
    if not answers:
        raise NotMeasured('keine Antwort mit usage in %s' % os.path.basename(path))
    return answers, W.weigh(answers), W.raw(answers)


def subagent_files(src):
    """Agent files of the own subagents of a session file (<session>/subagents/agent-*.jsonl)."""
    return sorted(glob.glob(os.path.join(src[:-len('.jsonl')], 'subagents', 'agent-*.jsonl')))


def gap_note(src):
    """(gap?, note, hint): a session or agent file whose first record is a compaction mark holds only the part after the
    compaction (Secretary_1 finding 021, Gotcha 6) – the part before it is not measured."""
    info = W.compaction_info(src)
    if info['at_start']:
        return True, 'gap: file restarts at a compaction (%s); the part before it is not measured' % info['first'], \
            'Verdichtung: die Datei beginnt mit einer Verdichtungsmarke (%d Marken, erste %s) – der Teil davor ist nicht gemessen' % (info['marks'], info['first'])
    if info['marks']:
        return False, '', 'Verdichtungsmarken in der Datei: %d (die Datei beginnt davor – nichts fehlt, soweit prüfbar)' % info['marks']
    return False, '', ''


def refuse_second_measurement(path):
    """Exactly one row run-end (S6): a file that already has a format-1 part is not extended."""
    if S.has_format1(path):
        raise Usage('%s already has a format-1 part (one run-end row per instance) – nothing written; a second measurement would '
                    'make a second row' % os.path.relpath(path))


def run_end_row(now, run_id, task, src_models, r, w, total, t_up, t_gap, gap, notes):
    task = ' · '.join(x for x in (run_id, task) if x) or '–'
    call = w['weighted']
    unsplit = max(r['cw'] - r['cw5'] - r['cw1h'], 0)
    notes = list(notes)
    if w['unknown']:
        notes.append('not weighted – model unknown: %s' % S.unknown_text(w))
    if w['empty']:
        notes.append('%d answer(s) without tokens' % sum(w['empty'].values()))
    if unsplit:
        notes.append('upper bound: %d cache write without split counted as 1 hour (in Cache write 1h)' % unsplit)
    return {'#': '–', 'Time (measured)': S.stamp(now), 'Kind': 'run-end', 'Run / task': task.replace('|', '/'),
            'Model': S.models_cell(src_models), 'Requests': str(r['requests']), 'Input': str(r['input']),
            'Cache write 5m': str(r['cw5']), 'Cache write 1h': str(r['cw1h'] + unsplit), 'Cache read': str(r['cr']),
            'Output': str(r['out']), 'Tokens call (weighted)': S.num_cell(call, w['upper'], gap),
            'Tokens agent total (weighted)': S.num_cell(total, t_up, t_gap),
            'Cost USD (computed)': '%.4f' % w['usd'] if w['usd'] is not None else '–',
            'Note': '; '.join(notes + ['without final answer']).replace('|', '/')}


def agent_mode(a, out):
    now = S.berlin()
    if not S.k4_writes(a.repo, a.agent):
        return agent_until_go(a, out, now)
    path = S.cost_path(a.repo, a.agent, a.instance)
    kind, h_model, h_effort, h_run = S.head_values(a.repo, a.agent, a.instance, a.expect_model, a.effort, a.run_id)
    if kind != 'run':
        raise Usage('%s is not a run ID (<Role>_Lauf_<YYYYMMDD-HHMMSS>) – run-cost is for runs' % a.instance)
    head2 = S.head_line(a.agent, kind, h_model, h_effort, h_run)
    refuse_second_measurement(path)
    task = ' · '.join(x for x in (h_run, a.task) if x) or '–'
    dec_en = ' · decisions %d' % a.decisions if a.decisions is not None else ''
    base = {'#': '–', 'Time (measured)': S.stamp(now), 'Kind': 'run-end', 'Run / task': task.replace('|', '/')}
    try:
        if a.own_session:
            src, how = S.session_file(a.session)
            how = 'eigene Sitzungsdatei (%s)' % how
        else:
            src, how = choose(a.agent_id, a.description)
        answers, w, r = measure_file(src)
    except NotMeasured as e:
        out.append('Tokens: nicht gemessen – %s' % e)
        out.append('Datei: ' + ('dry run, nothing written' if a.dry_run else S.write_row(
            path, a.instance, head2, dict(base, Note='not measured – %s' % str(e).replace('|', '/')),
            'Tokens: not measured – %s%s' % (str(e).replace('\n', ' '), dec_en))))
        return 2
    meta = {} if a.own_session else meta_of(src)
    hints = model_check(a.expect_model, meta, w)
    gap, gnote, ghint = gap_note(src)
    if ghint:
        hints.append(ghint)
    if a.own_session:
        subs = subagent_files(src)
        if subs:
            hints.append('%d Agentendatei(en) unter %s/subagents gehören den Instanzen, nicht dieser Zeile – nicht gezählt' % (
                len(subs), os.path.basename(src)[:-len('.jsonl')]))
    total, t_up, t_gap = S.agent_total(a.repo, a.agent)
    call = w['weighted']
    total += call or 0
    t_up, t_gap = t_up or (w['upper'] and call is not None), t_gap or gap
    name = os.path.basename(src)
    clock = now.strftime('%H:%M:%S')
    if w['unknown']:
        hints.append('nicht gewichtet – Modell unbekannt: %s; in Aufruf und Rolle gesamt nicht enthalten (weights.py FACTORS)' % S.unknown_text(w))
    notes = [gnote] if gnote else []
    notes += ['after pause %d min' % m for _, m in W.pauses(answers)]
    if a.own_session:
        notes.append('own session file of a scheduled run')
    row = run_end_row(now, h_run, a.task, w['models'], r, w, total, t_up, t_gap, gap, notes)
    kind_src = 'session file' if a.own_session else 'agent file'
    tline = S.tokens_line_en(call, w['upper'], gap, total, t_up, t_gap, '%s %s, %s' % (kind_src, name, clock),
                             tail=', without final answer') + dec_en
    if call is None:
        ger_call = 'Aufruf: nicht gewichtet – Modell unbekannt (%s)' % S.unknown_text(w)
    else:
        ger_call = 'Aufruf ' + S.ger(call, w['upper'], gap)
    out.append('Tokens %s · Rolle gesamt %s (gemessen, gewichtet, ohne Schlussantwort; Quelle Sitzungsprotokoll, %s %s, %s)%s' % (
        ger_call, S.ger(total, t_up, t_gap), 'Sitzungsdatei' if a.own_session else 'Agentendatei', name, clock,
        ' · Entscheidungen %d' % a.decisions if a.decisions is not None else ''))
    out.append('Quelle: %s · Wahl: %s · meta: %s · Modellfeld: %s · letzte Antwort: %s' % (
        src, how, {k: meta.get(k) for k in ('description', 'model', 'effort', 'pickedEffortModel', 'finished') if k in meta} or '–',
        S.models_cell(w['models']), S.stamp(S.berlin(W.utc(answers[-1]['t1'] or answers[-1]['t0']))) if answers[-1].get('t0') else '–'))
    out.append('Datei: ' + ('dry run, nothing written' if a.dry_run else S.write_row(path, a.instance, head2, row, tline)))
    out += ['Hinweis: ' + h for h in hints]
    return 0


def agent_until_go(a, out, now):
    dig = S.old_clone(a.repo, a.old_repos, 'legacy-rules-repo')
    try:
        src, how = choose(a.agent_id, a.description)
        aid = os.path.basename(src)[len('agent-'):-len('.jsonl')]
        _, w, _ = measure_file(src)
        hints = model_check(a.expect_model, meta_of(src), w)
        if not dig:
            raise NotMeasured('legacy-rules-repo nicht gefunden (--old-repos)')
        argv = ['lauf', '--rolle', a.agent, '--kennung', a.instance, '--agent', aid]
        if a.run_id:
            argv += ['--run-id', a.run_id]
        if a.task:
            argv += ['--vorhaben', a.task]
        if not a.dry_run:
            argv.append('--anhaengen')
        code, footer, rest = S.messen_call(dig, argv)
    except NotMeasured as e:
        out.append('Tokens: nicht gemessen – %s' % e)
        out.append('Datei: nichts geschrieben (bis zum Go: Tabelle in legacy-rules-repo, keine Zeile ohne Zahl)')
        return 2
    dec = ' · Entscheidungen %d' % a.decisions if a.decisions is not None else ''
    out.append((footer or 'Tokens: nicht gemessen – messen.py gab keine Fußzeile') + dec)
    out.append('Quelle: %s · Wahl: %s · bis zum Go: legacy-rules-repo token-meter/messen.py %s' % (src, how, ' '.join(argv)))
    out += rest
    out += ['Hinweis: ' + h for h in hints]
    if a.dry_run:
        out.append('Datei: dry run, nothing written')
    return 0 if code == 0 and footer and 'nicht gemessen' not in footer else 2


SUMMARY_COLS = ['Agent', 'Instance', 'Wave', 'Model / effort (start text)', 'Model (answers)', 'Requests', 'Tokens (weighted)',
                'Cost USD (computed)', 'Note']


def agent_of_instance(k4, instance):
    """Agent name of an instance ID as `start` does it: the role part without hyphens/underscores matches a name in
    agents/ (ProjectAgentA_Lauf_… → project-agent-a); else lowercase with `_` → `-`."""
    m = S.ID_RE.match(instance or '')
    role = m.group('role') if m else instance
    for p in sorted(glob.glob(os.path.join(k4, 'agents', '*.md'))):
        n = os.path.basename(p)[:-3]
        if S.norm(n) == S.norm(role):
            return n
    return role.lower().replace('_', '-')


def head_model_effort(k4, agent, instance):
    """`model / effort` from the format-1 head line of the instance's own cost file (written from its start text), or –."""
    p = S.cost_path(k4, agent, instance)
    if os.path.isfile(p):
        with open(p, encoding='utf-8') as f:
            for line in f:
                if S.FMT1.match(line):
                    m = re.search(r'model: (\S+) · effort: (\S+)', line)
                    if m:
                        return '%s / %s' % (m.group(1), m.group(2))
    return '–'


def parse_agents(spec):
    """"<ID>=<agent-id>[@<wave>],…" → [(ID, agent-id, wave|'–')] in the order given."""
    pairs = []
    for part in [x.strip() for x in spec.split(',') if x.strip()]:
        if '=' not in part:
            raise Usage('--agents: "<ID>=<agent-id>[@<wave>]" expected, got %r' % part)
        iid, rest = (x.strip() for x in part.split('=', 1))
        aid, _, wave = rest.partition('@')
        if not iid or not aid.strip():
            raise Usage('--agents: "<ID>=<agent-id>[@<wave>]" expected, got %r' % part)
        pairs.append((iid, aid.strip(), wave.strip() or '–'))
    if not pairs:
        raise Usage('--agents names no instance')
    return pairs


def runner_mode(a, out):
    S.check_id(a.instance, 'runner')
    now = S.berlin()
    pairs = parse_agents(a.agents)
    if not S.k4_writes(a.repo, 'runner'):
        raise Usage('runner: until the go only a pilot (agents/runner.md IN FORCE) writes ops/runs/')
    path = S.cost_path(a.repo, 'runner', a.instance)
    kind, h_model, h_effort, h_run = S.head_values(a.repo, 'runner', a.instance, a.expect_model, a.effort, a.run_id)
    head2 = S.head_line('runner', kind, h_model, h_effort, h_run)
    refuse_second_measurement(path)
    rows, a_req, a_tok, a_usd, a_up, missing = [], 0, 0, 0.0, False, 0
    for iid, aid, wave in pairs:
        agent = agent_of_instance(a.repo, iid)
        me = head_model_effort(a.repo, agent, iid)
        try:
            src, _ = by_id(aid, a.session)
            answers, w, r = measure_file(src)
        except NotMeasured as e:
            missing += 1
            rows.append([agent, iid, wave, me, '–', '–', '–', '–', 'not measured – %s' % str(e).replace('|', '/')])
            continue
        note = []
        gap, gnote, _ = gap_note(src)
        if gnote:
            note.append(gnote)
        if w['unknown']:
            note.append('not weighted – model unknown: %s' % S.unknown_text(w))
        if w['upper']:
            note.append('upper bound (cache write without split as 1 hour)')
        call = w['weighted']
        a_req += r['requests']
        a_tok += call or 0
        a_usd += w['usd'] or 0
        a_up = a_up or (w['upper'] and call is not None)
        rows.append([agent, iid, wave, me, S.models_cell(w['models']), str(r['requests']), S.num_cell(call, w['upper'], gap),
                     '%.4f' % w['usd'] if w['usd'] is not None else '–', '; '.join(note).replace('|', '/') or '–'])
    rows.append(['agents total', '–', '–', '–', '–', str(a_req), S.num_cell(a_tok, a_up), '%.4f' % a_usd,
                 '%d instance(s) not measured, not in the total' % missing if missing else '–'])
    # the runner's own run-end row: its own session, without its final answer
    r_call = r_usd = None
    r_up = r_gap = False
    r_req = 0
    task = a.task
    try:
        src, _ = S.session_file(a.session)
        answers, w, r = measure_file(src)
        r_gap, gnote, ghint = gap_note(src)
        total, t_up, t_gap = S.agent_total(a.repo, 'runner')
        r_call, r_usd, r_up, r_req = w['weighted'], w['usd'], w['upper'], r['requests']
        total += r_call or 0
        t_up, t_gap = t_up or (r_up and r_call is not None), t_gap or r_gap
        notes = [gnote] if gnote else []
        notes += ['session %s' % os.path.basename(src)]
        own = run_end_row(now, h_run, task, w['models'], r, w, total, t_up, t_gap, r_gap, notes)
        r_models = S.models_cell(w['models'])
        rows.append(['runner', a.instance, '–', head_model_effort_of(h_model, h_effort), r_models, str(r_req),
                     S.num_cell(r_call, r_up, r_gap), '%.4f' % r_usd if r_usd is not None else '–',
                     'without final answer' + ('; ' + gnote if gnote else '')])
        r_err = None
    except NotMeasured as e:
        r_err = str(e).replace('|', '/')
        own = {'#': '–', 'Time (measured)': S.stamp(now), 'Kind': 'run-end', 'Run / task': ' · '.join(x for x in (h_run, task) if x).replace('|', '/'),
               'Note': 'not measured – %s' % r_err}
        rows.append(['runner', a.instance, '–', head_model_effort_of(h_model, h_effort), '–', '–', '–', '–', 'not measured – %s' % r_err])
    run_tok = a_tok + (r_call or 0)
    run_usd = a_usd + (r_usd or 0)
    run_up = a_up or (r_up and r_call is not None)
    rows.append(['run total', '–', '–', '–', '–', str(a_req + r_req), S.num_cell(run_tok, run_up), '%.4f' % run_usd,
                 'runner not measured, not in the total' if r_err else '–'])
    tline = 'Tokens: run total %s · agents %s · runner %s (measured, weighted; %s)' % (
        S.en_num(run_tok, run_up), S.en_num(a_tok, a_up),
        S.en_num(r_call, r_up, r_gap) if r_call is not None else 'not measured', now.strftime('%H:%M:%S'))
    body = S.TABLE_HEAD + [S.row_line(own), '', '## Run %s' % a.run_id, '', '| ' + ' | '.join(SUMMARY_COLS) + ' |',
                           '|' + '---|' * len(SUMMARY_COLS)] + ['| ' + ' | '.join(c) + ' |' for c in rows] + ['', tline]
    out.append('Tokens Lauf gesamt %s · Agenten %s · Runner %s (gemessen, gewichtet, ohne Schlussantwort)' % (
        S.ger(run_tok, run_up), S.ger(a_tok, a_up), S.ger(r_call, r_up, r_gap) if r_call is not None else 'nicht gemessen'))
    if a.dry_run:
        out.append('Datei: dry run, nothing written')
        out += (['# %s – cost' % a.instance, head2, ''] + body)
    else:
        prefix, lines = S.new_part(path, a.instance, head2, body)
        S.put(path, prefix, lines, [S.row_line(own)])
        out.append('Datei: run-end row and run summary written to %s and read back (not committed)' % path)
    if missing:
        out.append('Hinweis: %d Instanz(en) nicht gemessen, nicht in der Summe' % missing)
    if r_err:
        out.append('Hinweis: Runner nicht gemessen – %s' % r_err)
    return 0 if r_call is not None else 2


def head_model_effort_of(model, effort):
    return '%s / %s' % (model, effort)


def args(argv):
    p = S.Parser(prog='run_cost.py')
    sub = p.add_subparsers(dest='mode')
    ag = sub.add_parser('agent')
    ag.error = p.error
    ag.add_argument('--agent', required=True)
    ag.add_argument('--instance', required=True)
    g = ag.add_mutually_exclusive_group()
    g.add_argument('--agent-id', dest='agent_id')
    g.add_argument('--description')
    g.add_argument('--own-session', dest='own_session', action='store_true')
    ag.add_argument('--session')
    ag.add_argument('--task')
    ag.add_argument('--decisions', type=int)
    ru = sub.add_parser('runner')
    ru.error = p.error
    ru.add_argument('--instance', required=True)
    ru.add_argument('--agents', required=True)
    ru.add_argument('--session')
    ru.add_argument('--task')
    for sp in (ag, ru):
        sp.add_argument('--expect-model', dest='expect_model')
        sp.add_argument('--effort')
        sp.add_argument('--run-id', dest='run_id')
        sp.add_argument('--repo')
        sp.add_argument('--old-repos', dest='old_repos')
        sp.add_argument('--dry-run', dest='dry_run', action='store_true')
    a = p.parse_args(argv)
    if a.mode is None:
        raise Usage('mode missing: agent | runner (Gotcha 5)')
    if a.mode == 'agent':
        S.check_id(a.instance, a.agent)
        if a.session and not a.own_session:
            raise Usage('--session only with --own-session')
        if a.decisions is not None and a.decisions < 0:
            raise Usage('--decisions must not be negative')
    a.repo = os.path.abspath(a.repo or S.default_k4())
    return a


def main(argv=None):
    out = []
    try:
        a = args(sys.argv[1:] if argv is None else argv)
        code = agent_mode(a, out) if a.mode == 'agent' else runner_mode(a, out)
    except Usage as e:
        sys.stderr.write('run_cost.py: %s\n' % e)
        return 1
    print('\n'.join(out))
    return code


if __name__ == '__main__':
    sys.exit(main())
