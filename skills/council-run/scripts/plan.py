#!/usr/bin/env python3
"""council-run / plan – turn the run journal into waves (no model, deterministic, testable).

Skill council-run 0.2 (draft, not in force before the Go in K4). Built by Tool_Master_Lauf_20261124-212626 on the
operator's word 24.11.2026 21:03 ("Toolmaster baut, ja.") after Secretary_1's specification 0.2
(legacy-rules-repo secretary/council-run/konzept-runner-journal.md, sections 4 and 5).
0.2 (Tool_Master_Lauf_20261125-130042, run AgencyRun-20261125-1259, order post/tool_master/051 point 3) follows
specification 0.3 (answers in post/tool_master/050): F1 findings count as mailbox needs by default and the plan shows
the kind of each message; F3 a deadline starts with YYYY-MM-DD (DD.MM. still read, with a hint); A5 projectmate_doku is
planned again, test_guide and idd_paket (chats) are excluded.
0.2.1 (Tool_Master_Lauf_20261125-150217, run AgencyRun-20261125-1501, post/tool_master/054 from Rule_Keeper_1, place set
in K4 2faafc5): the journal lives in K4 ops/queue/ from the Go, one folder per announcer named after the AGENT
(secretary, project-secretary), while a need writes the INSTANCE (von: project_secretary_1). A need now passes when its folder is
the agent part of von (project_secretary_1 -> project-secretary) or, as before the Go, von itself; --anmelder takes agent names or
IDs, default secretary,project-secretary.

Inputs
  --journal DIR      run journal, in K4 ops/queue (from the Go; K-006): one sub-folder per announcer
                     (DIR/<agent>/*, e.g. ops/queue/project-secretary/; before the Go the ID form secretary_1/ still passes), one small file per need
                     (spec 4.1: id, von, rolle, was, nachrichten, needs, spur, modell, frist, groesse, zurueckgezogen).
                     DIR/runner/ is the runner's state folder and is not read as needs.
  --stand FILE       state kept by the runner (spec 4.2), default DIR/runner/stand.json:
                     {"bedarfe": {"<id>": {"status": "offen|geplant|fertig", "run": "...", "welle": 1, "grund": "..."}}}
  --zaehlung FILE    output of the count script (today secretary/council-run/zaehlen.py) – source of mailbox needs (4.3)
  --parallel N       places per wave (default 1)          --limit N   agents in total (default 10)
  --anmelder LIST    allowed announcers, comma-separated agent names or IDs (default secretary,project-secretary; spec 4.1;
                     an ID such as Secretary_1 counts through its agent part)
  --ohne-befunde     mailbox needs only from Auftrag and Anfrage (0.2: findings count by default, spec 0.3 4.3 / F1);
                     --mit-befunden is still accepted and has no effect
  --schaetzung FILE  {"klein": n, "mittel": n, "groß": n} – estimate per size; without it: none (spec 9: not derived)
  --format json|text text = one line per agent (spec 7.1, readable on a phone)

Rules (spec 5, in this order): 1 merge needs of one role into one start · 2 layers from needs · 3 places: at most
PARALLEL per wave, never two instances of a role, at most one project role per wave · 4 write areas: not before the Go
(3.4 role files are prose) · 5 order within a layer: deadline, then project before others, then oldest need · 6 LIMIT:
whatever does not fit stays open.

Output: the plan with a checksum (sha256 over parameters, waves, open and withdrawn – not over time or paths), so an
approval file can name exactly the plan the operator saw (spec 7).
"""
import argparse, hashlib, json, os, re, sys
from datetime import datetime

VERSION = '0.2.1'

# Mailboxes that never get a mailbox need (spec 0.3 4.3 = Lauf-Auftrag 0.6, 5.3; A5 in post/tool_master/050).
EXCLUDED_MAILBOXES = {
    'regeln': 'Rule_Keeper – the operator talks to it directly (20.11. 13:14)',
    'secretary': 'Secretary chat (spec 4.3)',
    'project_secretary': 'Secretary chat (spec 4.3)',
    'test_guide': 'chat role (spec 0.3 4.3, A5)',
    'idd_paket': 'chat role (spec 0.3 4.3, A5)',
    'mistral_project': 'role with Mistral (Lauf-Auftrag 5.3)',
    'mistral_2': 'role with Mistral (Lauf-Auftrag 5.3)',
    'mistral_techstack': 'role with Mistral (Lauf-Auftrag 5.3)',
    'datamart_auskunft': 'role with NYGPT (Lauf-Auftrag 5.3)',
    'dateisortierung': 'role with NYGPT (Lauf-Auftrag 5.3)',
    'projectd_lesetest': 'Mistral run (role file projectd-lesetest.md)',
    'integrity_keeper': 'own scheduled run (Lauf-Auftrag 5.3)',
    'projectc': 'own scheduled run (Lauf-Auftrag 5.3)',
    'verbrauch': 'role without instance (Lauf-Auftrag 5.3)',
}
# Roles that otherwise never run – a journal need for them is planned (explicit announcement) but gets a hint.
EXCLUDED_ROLES = {'rulekeeper', 'secretary', 'nysecretary', 'testguide', 'iddpaket', 'mistralproject', 'mistral2',
                  'mistraltechstack', 'datamartauskunft', 'dateisortierung', 'dokolesetest', 'integritykeeper',
                  'projectc', 'verbrauch'}   # 0.2: projectmatedoku planned again (A5: Claude agent since R-025)
# project track (Lauf-Auftrag 5.5, operator 20.11. 15:47/15:53): never two of them in one wave.
project_ROLES = {'projectmatepy', 'projectagenta', 'projectmatezentrale', 'reviewprojectmate', 'projectmate1c'}

SIZES = {'klein': 0, 'mittel': 1, 'groß': 2, 'gross': 2}
MODELS_FREE = {'sonnet': 0, 'opus': 1}
EFFORTS = {'low': 0, 'medium': 1, 'high': 2, 'xhigh': 3, 'max': 4}
FIELDS = ('id', 'von', 'rolle', 'was', 'nachrichten', 'needs', 'spur', 'modell', 'frist', 'groesse', 'zurueckgezogen')
REQUIRED = ('id', 'von', 'rolle', 'was')


def role_key(name):
    """Project-Agent-A, ProjectAgentA, project_agent_a -> projectagenta."""
    return re.sub(r'[^a-z0-9]', '', (name or '').lower())


def parse_list(value):
    v = (value or '').strip()
    if v.startswith('[') and v.endswith(']'):
        v = v[1:-1]
    return [x.strip().strip('"\'') for x in v.split(',') if x.strip().strip('"\'')]


def parse_need_file(text):
    """key: value lines; '#' starts a comment at line start or after whitespace; code fences are ignored."""
    fields, unknown = {}, []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith('#') or s.startswith('```'):
            continue
        s = re.sub(r'\s+#.*$', '', s)
        m = re.match(r'^([A-Za-z_]+)\s*:\s*(.*)$', s)
        if not m:
            continue
        k, v = m.group(1).lower(), m.group(2).strip()
        if k not in FIELDS:
            unknown.append(k)
            continue
        fields[k] = v
    return fields, unknown


def parse_model(text):
    """'opus high' -> ('opus', 'high'); returns (model, effort, free?)."""
    parts = (text or '').lower().split()
    model = parts[0] if parts else ''
    effort = parts[1] if len(parts) > 1 else 'high'
    free = model in MODELS_FREE and effort in ('low', 'medium', 'high')
    return model, effort, free


def default_model(size):
    """Rule of thumb from Lauf-Auftrag 0.6 section 6 (effort never below high): big builds opus, else sonnet.
    ⟦proposal Tool_Master⟧ – open point for Secretary_1."""
    return ('opus', 'high') if size == 'groß' else ('sonnet', 'high')


DATE_ISO = re.compile(r'(\d{4})-(\d{2})-(\d{2})')
DATE_DE = re.compile(r'(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4})?')


def deadline_key(frist, year):
    """(0, date) parsed · (1, '') deadline given but no date found · (2, '') no deadline."""
    f = (frist or '').strip()
    if not f:
        return (2, '')
    m = DATE_ISO.search(f)
    if m:
        return (0, '%s-%s-%s' % m.groups())
    m = DATE_DE.search(f)
    if m:
        d, mo, y = m.group(1), m.group(2), m.group(3) or year
        return (0, '%s-%02d-%02d' % (y, int(mo), int(d)))
    return (1, '')


def age_key(need):
    m = re.match(r'^(\d{8})', need['id'])
    if m:
        return (m.group(1), need['id'])
    d = re.sub(r'[^0-9]', '', need.get('datum', ''))[:8]
    return (d or '99999999', need['id'])


def msg_ref(text):
    """'post/project_agent_a/041', 'project_agent_a/041' or a file name -> ('project_agent_a', '041')."""
    m = re.search(r'(?:post/)?([A-Za-z0-9_\-]+)/(\d{3})', text)
    return (m.group(1), m.group(2)) if m else None


def agent_of(von):
    """Agent name of an announcer ID: 'project_secretary_1' -> 'project-secretary', 'Secretary_Lauf_20261125-150217' -> 'secretary'.
    K4 names folders after the agent (CLAUDE.md: one lowercase, hyphenated name per agent, the same in every folder)."""
    v = (von or '').strip()
    v = re.sub(r'_(?:Lauf_\d{8}-\d{4,6}|\d+)$', '', v)
    return v.lower().replace('_', '-')


def announcer_ok(von, folder):
    """0.2.1 (post/tool_master/054): folder = agent part of von (K4 ops/queue/<agent>/) or von itself (form before the Go)."""
    f = folder.lower()
    return f == (von or '').lower() or f == agent_of(von)


def announcer_allowed(von, allowed):
    return (von or '').lower() in allowed or agent_of(von) in {agent_of(x) for x in allowed}


def read_journal(journal, allowed):
    needs, errors = [], []
    if not os.path.isdir(journal):
        return needs, errors
    for announcer in sorted(os.listdir(journal)):
        folder = os.path.join(journal, announcer)
        if announcer == 'runner' or announcer.startswith('.') or not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if name.startswith('.') or name.lower().startswith('readme') or not os.path.isfile(path):
                continue
            rel = os.path.join(announcer, name)
            with open(path, encoding='utf-8', errors='replace') as fh:
                fields, unknown = parse_need_file(fh.read())
            missing = [k for k in REQUIRED if not fields.get(k)]
            if missing:
                errors.append(dict(file=rel, error='missing fields: ' + ', '.join(missing)))
                continue
            size = (fields.get('groesse') or 'mittel').lower()
            problems = []
            if size not in SIZES:
                problems.append('groesse must be klein | mittel | groß')
            spur = (fields.get('spur') or '').lower()
            if spur and spur not in ('project', 'council', 'privat'):
                problems.append('spur must be project | council | privat')
            if not announcer_ok(fields['von'], announcer):
                problems.append('von (%s) does not match the announcer folder (%s)' % (fields['von'], announcer))
            if not announcer_allowed(fields['von'], allowed):
                problems.append('announcer not allowed (spec 4.1): ' + fields['von'])
            needs.append(dict(
                id=fields['id'], source='journal', file=rel, von=fields['von'], rolle=fields['rolle'],
                was=fields['was'], nachrichten=parse_list(fields.get('nachrichten')),
                needs=parse_list(fields.get('needs')), spur=spur, modell=fields.get('modell', ''),
                frist=fields.get('frist', ''), groesse='groß' if size == 'gross' else size,
                zurueckgezogen=(fields.get('zurueckgezogen') or '').lower() in ('ja', 'yes', 'true'),
                problems=problems, unknown_fields=unknown))
    return needs, errors


def kind_of(art):
    """'Auftrag (Secretary …)' -> 'Auftrag'; the plan shows the kind of every mailbox message (spec 0.3 4.3, F1)."""
    a = (art or '').strip()
    for k in ('Auftrag', 'Anfrage', 'Befund'):
        if a.lower().startswith(k.lower()):
            return k
    return a.split()[0] if a else '?'


def mailbox_needs(count, covered, with_findings):
    """Spec 4.3: one need per mailbox for fresh orders, requests and (default since 0.2) findings no journal need covers."""
    kinds = ('auftrag', 'anfrage', 'befund') if with_findings else ('auftrag', 'anfrage')
    out, hints = [], []
    for box in sorted((count or {}).get('postfaecher', {})):
        entry = count['postfaecher'][box]
        if box in EXCLUDED_MAILBOXES:
            hints.append('mailbox %s not planned: %s' % (box, EXCLUDED_MAILBOXES[box]))
            continue
        if not entry.get('zuordnung'):
            hints.append('mailbox %s not planned: no role file' % box)
            continue
        msgs = entry.get('nachrichten', [])
        if msgs and all((m.get('von') or '').lower().startswith('integrity_keeper') for m in msgs):
            hints.append('mailbox %s not planned: only messages from Integrity_Keeper' % box)
            continue
        fresh = [m for m in msgs if any((m.get('art') or '').strip().lower().startswith(k) for k in kinds)
                 and (box, m.get('nummer')) not in covered]
        if not fresh:
            continue
        has_order = any((m.get('art') or '').strip().lower().startswith('auftrag') for m in fresh)
        out.append(dict(
            id='postfach:' + box, source='postfach', file=None, von='count', rolle=entry['zuordnung'].get('rolle') or box,
            was='fresh messages in post/%s/' % box,
            nachrichten=['post/%s/%s' % (box, m['datei']) for m in fresh], arten=[kind_of(m.get('art')) for m in fresh],
            needs=[], spur='', modell='', frist='',
            groesse='mittel' if has_order else 'klein', zurueckgezogen=False, problems=[], unknown_fields=[],
            datum=min((m.get('datum') or '')[:19] for m in fresh)))
    return out, hints


def find_cycles(needs_by_id):
    """Ids that lie on a needs-cycle (they can never become ready)."""
    on_cycle, state = set(), {}

    def visit(i, stack):
        state[i] = 1
        stack.append(i)
        for d in needs_by_id[i]['needs']:
            if d not in needs_by_id:
                continue
            if state.get(d) == 1:
                on_cycle.update(stack[stack.index(d):])
            elif not state.get(d):
                visit(d, stack)
        stack.pop()
        state[i] = 2

    for i in sorted(needs_by_id):
        if not state.get(i):
            visit(i, [])
    return on_cycle


def make_plan(journal_needs, errors, state, count, parallel=1, limit=10, with_findings=True, estimate=None):
    status = {k: v for k, v in (state or {}).get('bedarfe', {}).items()}
    hints, open_, withdrawn, done = [], [], [], []

    # duplicate ids are both invalid
    seen = {}
    for n in journal_needs:
        seen.setdefault(n['id'], []).append(n)
    for i, lst in seen.items():
        if len(lst) > 1:
            for n in lst:
                n['problems'].append('id %s used %d times' % (i, len(lst)))

    candidates = []
    for n in journal_needs:
        st = status.get(n['id'], {}).get('status', 'offen')
        if n['unknown_fields']:
            hints.append('%s: unknown fields ignored: %s' % (n['file'], ', '.join(sorted(set(n['unknown_fields'])))))
        if st == 'fertig':
            done.append(n['id'])
        elif n['zurueckgezogen']:
            withdrawn.append(n['id'])
        elif n['problems']:
            open_.append(dict(id=n['id'], role=n['rolle'], source='journal', reason='invalid: ' + '; '.join(n['problems'])))
        elif st == 'geplant':
            s = status[n['id']]
            open_.append(dict(id=n['id'], role=n['rolle'], source='journal',
                              reason='state "geplant" (run %s, wave %s) – no result yet; not planned again'
                                     % (s.get('run', '?'), s.get('welle', '?'))))
        else:
            candidates.append(n)
            if n['frist'] and not DATE_ISO.match(n['frist'].strip()):
                hints.append('%s: frist should start with YYYY-MM-DD (spec 0.3 4.1, F3): "%s"' % (n['id'], n['frist']))
            if role_key(n['rolle']) in EXCLUDED_ROLES:
                hints.append('%s: role %s is otherwise never started (Lauf-Auftrag 5.3); planned because it was '
                             'announced explicitly' % (n['id'], n['rolle']))

    covered = set()
    for n in candidates:
        for ref in n['nachrichten']:
            r = msg_ref(ref)
            if r:
                covered.add(r)
    box_needs, box_hints = mailbox_needs(count, covered, with_findings)
    hints += box_hints
    if count is None:
        hints.append('no count given (--zaehlung): no mailbox needs')
    candidates += box_needs

    by_id = {n['id']: n for n in candidates}
    cycle = find_cycles(by_id)
    for n in list(candidates):
        if n['id'] in cycle:
            open_.append(dict(id=n['id'], role=n['rolle'], source=n['source'], reason='needs-cycle'))
            candidates.remove(n)
            del by_id[n['id']]

    placed = {}            # id -> wave number
    waves, starts_total = [], 0
    remaining = list(candidates)
    while remaining and starts_total < limit:
        wave_no = len(waves) + 1
        ready = []
        for n in remaining:
            ok = True
            for d in n['needs']:
                if status.get(d, {}).get('status') == 'fertig' and d not in by_id:
                    continue
                if d in placed and placed[d] < wave_no:
                    continue
                ok = False
                break
            if ok:
                ready.append(n)
        if not ready:
            break
        groups = {}
        for n in ready:                                      # rule 1: one start per role
            groups.setdefault(role_key(n['rolle']), []).append(n)
        starts = []
        for rk, ns in groups.items():
            year = next((n['id'][:4] for n in ns if re.match(r'^\d{8}', n['id'])), str(datetime.now().year))
            project = rk in project_ROLES or any(n['spur'] == 'project' for n in ns)
            key = (min(deadline_key(n['frist'], year) for n in ns), 0 if project else 1,
                   min(age_key(n) for n in ns), rk)            # rule 5
            starts.append((key, rk, project, sorted(ns, key=age_key)))
        starts.sort(key=lambda s: s[0])
        chosen, project_in_wave = [], False
        for key, rk, project, ns in starts:                     # rules 3 and 6
            if len(chosen) >= parallel or starts_total + len(chosen) >= limit:
                break
            if project and project_in_wave:
                continue
            chosen.append((rk, project, ns))
            project_in_wave = project_in_wave or project
        wave = dict(wave=wave_no, starts=[])
        for rk, project, ns in chosen:
            wave['starts'].append(build_start(ns, project, estimate))
            for n in ns:
                placed[n['id']] = wave_no
                remaining.remove(n)
        waves.append(wave)
        starts_total += len(chosen)

    known = {n['id'] for n in journal_needs} | set(status) | set(by_id)
    for n in remaining:
        missing = [d for d in n['needs'] if d not in placed
                   and not (status.get(d, {}).get('status') == 'fertig' and d not in by_id)]
        unknown = [d for d in missing if d not in known]
        if unknown:
            reason = 'needs unknown: ' + ', '.join(unknown)
        elif missing:
            reason = 'needs not delivered: ' + ', '.join(missing)
        else:
            reason = 'LIMIT %d reached' % limit
        open_.append(dict(id=n['id'], role=n['rolle'], source=n['source'], reason=reason))

    open_.sort(key=lambda x: x['id'])
    core = dict(parameters=dict(parallel=parallel, limit=limit, with_findings=with_findings),
                waves=waves, open=open_, withdrawn=sorted(withdrawn))
    checksum = 'sha256:' + hashlib.sha256(
        json.dumps(core, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()
    total = None
    if estimate:
        total = sum(s['estimate'] or 0 for w in waves for s in w['starts'])
    return dict(skill='council-run', script='plan', version=VERSION, **core, done=sorted(done), errors=errors,
                hints=hints, estimate_total=total, checksum=checksum)


def build_start(ns, project, estimate):
    size = max((n['groesse'] for n in ns), key=lambda s: SIZES[s])
    explicit = [parse_model(n['modell']) for n in ns if n['modell']]
    notes = []
    if explicit:
        model = max((m for m, e, f in explicit), key=lambda m: MODELS_FREE.get(m, 9))
        effort = max((e for m, e, f in explicit), key=lambda e: EFFORTS.get(e, 9))
        if len({(m, e) for m, e, f in explicit}) > 1:
            notes.append('several model wishes – highest taken')
    else:
        model, effort = default_model(size)
        notes.append('model by rule of thumb (no wish in the needs)')
    approval = not (model in MODELS_FREE and effort in ('low', 'medium', 'high'))
    if approval:
        notes.append('needs the operator\'s approval (Kanon §6.5): %s %s' % (model, effort))
    role = ns[0]['rolle']
    return dict(role=role, model=model, effort=effort, size=size, project=project, approval_needed=approval,
                estimate=(estimate or {}).get(size) if estimate else None,
                points=[dict(id=n['id'], source=n['source'], was=n['was'], nachrichten=n['nachrichten'],
                             arten=n.get('arten', []), needs=n['needs'], frist=n['frist'] or None) for n in ns],
                notes=notes)


def as_text(plan):
    lines = ['Plan %s · PARALLEL %d · LIMIT %d · council-run plan %s' % (
        plan['checksum'][7:19], plan['parameters']['parallel'], plan['parameters']['limit'], plan['version'])]
    for w in plan['waves']:
        lines.append('Welle %d' % w['wave'])
        for s in w['starts']:
            pts = ', '.join(('[Postfach] ' + ' '.join(
                '%s %s' % (re.sub(r'^post/[^/]+/(\d{3}).*$', r'\1', x), k)
                for x, k in zip(p['nachrichten'], p.get('arten') or ['?'] * len(p['nachrichten']))))
                            if p['source'] == 'postfach' else p['id'] for p in s['points'])
            flag = ' · FREIGABE NÖTIG' if s['approval_needed'] else ''
            est = (' · ≈%s' % format(s['estimate'], ',').replace(',', '.')) if s['estimate'] else ''
            lines.append('  %s · %s %s · %s%s%s · %s' % (s['role'], s['model'], s['effort'], s['size'],
                                                       ' · project' if s['project'] else '', est + flag, pts))
    if plan['open']:
        lines.append('Offen')
        lines += ['  %s (%s) – %s' % (o['id'], o['role'], o['reason']) for o in plan['open']]
    if plan['errors']:
        lines.append('Fehler im Journal')
        lines += ['  %s – %s' % (e['file'], e['error']) for e in plan['errors']]
    return '\n'.join(lines)


def load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser(description='council-run plan: journal -> waves')
    ap.add_argument('--journal', required=True)
    ap.add_argument('--stand')
    ap.add_argument('--zaehlung')
    ap.add_argument('--parallel', type=int, default=1)
    ap.add_argument('--limit', type=int, default=10)
    ap.add_argument('--anmelder', default='secretary,project-secretary')
    ap.add_argument('--ohne-befunde', action='store_true')
    ap.add_argument('--mit-befunden', action='store_true', help='no effect since 0.2 (findings count by default)')
    ap.add_argument('--schaetzung')
    ap.add_argument('--format', choices=('json', 'text'), default='json')
    a = ap.parse_args(argv)
    if a.parallel < 1 or a.limit < 0:
        raise SystemExit('PARALLEL must be >= 1 and LIMIT >= 0')
    allowed = {x.strip().lower() for x in a.anmelder.split(',') if x.strip()}
    needs, errors = read_journal(a.journal, allowed)
    stand_path = a.stand or os.path.join(a.journal, 'runner', 'stand.json')
    state = load_json(stand_path) if os.path.isfile(stand_path) else {}
    count = load_json(a.zaehlung) if a.zaehlung else None
    estimate = load_json(a.schaetzung) if a.schaetzung else None
    plan = make_plan(needs, errors, state, count, a.parallel, a.limit, not a.ohne_befunde, estimate)
    plan['computed_at'] = datetime.now().astimezone().isoformat(timespec='seconds')
    if a.format == 'text':
        print(as_text(plan))
    else:
        json.dump(plan, sys.stdout, ensure_ascii=False, indent=1)
        print()


if __name__ == '__main__':
    main()
