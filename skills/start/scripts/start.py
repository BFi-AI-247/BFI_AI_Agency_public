#!/usr/bin/env python3
"""Skill start: first step of every instance – read and check, register (rule 15), print the start sheet.

Version 0.1.6, 2026-11-26, Tool_Builder_Lauf_20261126-065307 (maintainer tool-builder since 2026-11-26; order
ops/mail/tool-builder/001 item 2a-c): exact anchor of "## Active", wording for model/effort "unknown", a new agent
whose agents/<name>.md is IN FORCE and that has no state file gets ops/state/<name>.md created at its registration.
Before: maintainer tool-master since 2026-11-25 (operator 21:36 „übergib an tool master“; K4 ops/mail/tool-master/081 item 1, agents/tool-master.md writes); before: secretary. Version 0.1, 2026-11-25, Secretary_1, built after skills/start/SKILL.md 0.1 (Tool_Master).
Not in force before the go. Open mail comes from skills/mail/scripts/agencylib.py (one implementation with mail and count).

  start.py open  --agent <name> --instance <ID> --kind chat|run [--model m] [--effort e] [--run-id R] [--until "<time>"]
                 [--repo <K4 clone>] [--old-repos <archive_repo>,<legacy-rules-repo>] [--check-only] [--format text|json]
                 [--commit-text <file>]
  start.py close --agent <name> --instance <ID> [--repo …] [--old-repos …] [--commit-text <file>]

Exit codes: 0 sheet printed (and registered) · 1 a file could not be read or the entry did not reach the server ·
2 wrong usage (unknown agent, ID does not match the agent) · 3 another instance is active – write nothing.

Registration happens in K4 ops/state/<name>.md, section "## Active" – after the go for every agent, before the go for
agents whose K4 agent file is IN FORCE (pilots). Until the go every other agent registers by hand in DIENST of its old role
file (Kanon 3.4 §6.2); the sheet says so.
"""
import argparse
import fcntl
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'mail', 'scripts'))
import agencylib as L  # noqa: E402

# 0.1.6 (item 2a; skill start Gotcha 18, ops/mail/tool-master/089 C): the heading itself, not a wrapped text line that
# begins with "## Active"
ACTIVE = re.compile(r'^## Active( instances)?\s*$')
LINE = re.compile(r'^- (\S+) · (chat|run) · since (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \S+ \(measured\)(.*)$')


def in_force(k4, agent):
    p = os.path.join(k4, 'agents', agent + '.md')
    if L.after_go(k4):
        return os.path.isfile(p)
    return os.path.isfile(p) and re.search(r'(?<!NOT )IN FORCE', open(p, encoding='utf-8').read()) is not None


def newest_id(path, pattern):
    if not path or not os.path.isfile(path):
        return None
    ids = re.findall(pattern, open(path, encoding='utf-8', errors='replace').read(), re.M)
    return max(ids, key=lambda s: int(s[2:])) if ids else None


def find_file(name, old_repos):
    for d in old_repos:
        for sub in ('betrieb', os.path.join('betrieb', 'rollen')):
            p = os.path.join(d, sub, name)
            if os.path.isfile(p):
                return p
    return None


def lessons_file(role_text, old_repos):
    """The lessons file named in the STÄNDE block of an old role file – forms differ: „neuester Eintrag in
    tool-master-erfahrungen.md“, „secretary/erfahrungen.md“, „(archive_repo/betrieb/project-agent-a-erfahrungen.md)“."""
    m = re.search(r'^STÄNDE:(.*?)(?=^[A-ZÄÖÜ][A-ZÄÖÜ \-]+:)', role_text, re.M | re.S)
    for c in re.findall(r'([\w./\-]*erfahrungen\.md)', m.group(1) if m else role_text):
        parts = c.split('/')
        for d in old_repos:
            same = parts[0].lower().replace('_', '').replace('-', '') == \
                os.path.basename(os.path.normpath(d)).lower().replace('_', '').replace('-', '')
            rel = '/'.join(parts[1:]) if same and len(parts) > 1 else c
            for p in (os.path.join(d, rel), os.path.join(d, 'betrieb', os.path.basename(c))):
                if os.path.isfile(p):
                    return p
    return None


def lessons_fallback(role_path):
    """STÄNDE names no file („E-000, solange die Datei fehlt“) but the file exists by now: betrieb/<role>-erfahrungen.md."""
    if not role_path:
        return None
    stem = os.path.splitext(os.path.basename(role_path))[0]
    p = os.path.join(os.path.dirname(os.path.dirname(role_path)), stem + '-erfahrungen.md')
    return p if os.path.isfile(p) else None


def sources(a):
    """Paths and versions to read, per the table 'Where it reads' of SKILL.md."""
    k4, go = a.repo, L.after_go(a.repo)
    # 0.1.3: home of the agent – K4, or the work project repo for agents whose file lives there (column "File");
    # moved = its agent file says IN FORCE there and its state file exists (umzug.md 3, 4.3)
    info = L.names(k4).get(a.agent, {})
    home = L.repo_dir('Project_Repo', a.old_repos) if 'Project_Repo' in info.get('file', '') else k4
    home = home or k4
    pilot = in_force(home, a.agent) and os.path.isfile(os.path.join(home, 'ops', 'state', a.agent + '.md'))
    s = {}
    if go:
        s['rules'] = os.path.join(k4, 'AGENTS.md')
        s['rules_version'] = L.head_field(open(s['rules'], encoding='utf-8').read(), 'Version') or 'unknown'
        s['log'] = os.path.join(k4, 'CHANGELOG.md')
        # 0.1.3 (Rule_Keeper ops/mail/secretary/113): the K4 log counts K-NNN; its head names „L-001 bis L-083“
        s['log_state'] = newest_id(s['log'], r'^(K-\d{3})\b') or 'unknown'
    else:
        ds = L.repo_dir('legacy-rules-repo', a.old_repos)
        s['rules'] = os.path.join(ds or '', 'kanon', 'kanon_01_single_agent', 'regeln.md')
        first = open(s['rules'], encoding='utf-8').readline() if os.path.isfile(s['rules']) else ''
        m = re.search(r'Regelstand:\s*(kanon_01 \S+)', first)
        s['rules_version'] = m.group(1) if m else 'unknown'
        s['log'] = os.path.join(ds or '', 'kanon', 'AENDERUNGEN.md')
        s['log_state'] = newest_id(s['log'], r'\b(L-\d{3})\b') or 'unknown'
    old = L.old_role_file(a.agent, k4, a.old_repos)
    s['home'] = home
    # 0.1.6 (item 2c; skill start Gotcha 20): a new agent – agents/<name>.md says IN FORCE, no old role file, no state file
    # yet (tool-builder, 2026-11-26) – registers in K4; open creates ops/state/<name>.md with its "## Active" line
    new = (go and not pilot and not old and os.path.isfile(os.path.join(home, 'agents', a.agent + '.md'))
           and re.search(r'(?<!NOT )IN FORCE', open(os.path.join(home, 'agents', a.agent + '.md'), encoding='utf-8').read())
           is not None and not os.path.isfile(os.path.join(home, 'ops', 'state', a.agent + '.md')))
    s['new_state'] = bool(new)
    if pilot or new:
        s['definition'] = os.path.join(home, 'agents', a.agent + '.md')
        s['state'] = os.path.join(home, 'ops', 'state', a.agent + '.md')
        s['lessons'] = os.path.join(home, 'ops', 'lessons', a.agent + '.md')
        s['lessons_state'] = newest_id(s['lessons'], r'^(?:#+ )?([EL]-\d{3})') or 'E-000'
        s['register'] = 'k4'
    else:
        s['definition'] = old
        s['state'] = old
        txt = open(old, encoding='utf-8').read() if old else ''
        s['lessons'] = lessons_file(txt, a.old_repos) or lessons_fallback(old)
        s['lessons_state'] = newest_id(s['lessons'], r'^(?:#+ )?(E-\d{3})') or 'E-000'
        s['register'] = 'dienst'
        s['not_moved'] = go   # after the go: not moved yet – the old role file is the definition until the move (4.3)
    s['old_role_file'] = old
    missing = [k for k in ('rules', 'definition', 'state') if not s.get(k)
               or (not os.path.isfile(s[k]) and not (k == 'state' and s['new_state']))]
    if missing:
        raise RuntimeError('cannot read: ' + ', '.join('%s (%s)' % (k, s.get(k)) for k in missing))
    return s


def active_entries(state_path):
    out = []
    if not os.path.isfile(state_path):
        return out
    for ln in open(state_path, encoding='utf-8').read().split('\n'):
        m = LINE.match(ln)
        if m and '– ended' not in m.group(4):
            since = L.parse_stamp(m.group(3))
            out.append(dict(id=m.group(1), kind=m.group(2), since=m.group(3), stale=L.older_than(since, 24), line=ln))
    return out


def active_unparsed(state_path):
    """0.1.2 (Rule_Keeper 108 S1): list items of the section "## Active…" that are not in the line format of this skill
    (older free-form entries). The script cannot judge them; the sheet shows them so that the instance checks by hand."""
    if not os.path.isfile(state_path):
        return []
    out, inside = [], False
    for ln in open(state_path, encoding='utf-8').read().split('\n'):
        if ln.startswith('## '):
            inside = bool(ACTIVE.match(ln))
            continue
        if inside and ln.startswith('- ') and not LINE.match(ln):
            out.append(ln[:200])
    return out


def add_line(state_path, line, created_by=None):
    txt = open(state_path, encoding='utf-8').read() if os.path.isfile(state_path) else ''
    if not txt and created_by:
        txt = created_by
    lines = txt.rstrip('\n').split('\n') if txt else []
    idx = next((i for i, ln in enumerate(lines) if ACTIVE.match(ln)), None)
    if idx is None:
        lines += ['', '## Active', '', line]
    else:
        end = idx + 1
        while end < len(lines) and not lines[end].startswith('## '):
            end += 1
        while end > idx + 1 and lines[end - 1].strip() == '':
            end -= 1
        lines.insert(end, line)
    open(state_path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')


def commit(a, rel, subject, repo=None):
    ct = a.commit_text
    if not ct:
        ct = '/tmp/agency-start-commit-%d.txt' % os.getpid()
        open(ct, 'w', encoding='utf-8').write('%s\n\nInstanz: %s\n' % (subject, a.instance))
    mail = os.path.join(HERE, '..', '..', 'mail', 'scripts', 'mail.py')
    r = subprocess.run([sys.executable, '-I', mail, 'commit', '--repo', repo or a.repo, '--instance', a.instance,
                        '--path', rel, '--commit-text', ct], capture_output=True, text=True)
    try:
        res = json.loads(r.stdout.strip().split('\n')[-1])
    except Exception:  # noqa: BLE001
        res = dict(on_server='nein', fehler=(r.stderr or r.stdout).strip()[:300])
    return res


def models_note(k4, model, effort):
    """0.1.1 (B2, Run 018): compare with the front matter 'free:' of agents/MODELS.md (models, efforts), not the whole text –
    the text also names the models that need approval."""
    p = os.path.join(k4, 'agents', 'MODELS.md')
    if not model or model == 'unknown' or not os.path.isfile(p):
        return 'not checked'
    if not effort or effort == 'unknown':
        effort = None
    txt = open(p, encoding='utf-8').read()
    fm = txt.split('---')[1] if txt.startswith('---') and txt.count('---') >= 2 else txt
    def lst(key):
        m = re.search(r'^\s*' + key + r':\s*\[([^\]]*)\]', fm, re.M)
        return [x.strip().lower() for x in m.group(1).split(',')] if m else []
    models, efforts = lst('models'), lst('efforts')
    if not models:
        return 'not checked (no free: models in MODELS.md)'
    ok_model = any(f and f in model.lower() for f in models)
    ok_effort = not effort or effort.lower() in efforts
    return 'free (MODELS.md)' if ok_model and ok_effort else 'not free – needs approval (rule 14)'


def model_line(a):
    """0.1.6 (item 2b; skill start Gotcha 19, ops/mail/tool-master/073 item 4): „unknown“ is recorded, not a choice – it no
    longer reads as „not free – needs approval“. A known model that is not free is still named."""
    unknown = [x for x in (a.model, a.effort) if not x or x == 'unknown']
    if not unknown:
        return '%s / %s (from start text) · %s' % (a.model, a.effort, models_note(a.repo, a.model, a.effort))
    line = '%s / %s (not named in the start text) – recorded (rule 14)' % (a.model or 'unknown', a.effort or 'unknown')
    if a.model and a.model != 'unknown' and models_note(a.repo, a.model, None).startswith('not free'):
        line += ' · model %s not free – needs approval (rule 14)' % a.model
    return line


def cmd_open(a):
    s = sources(a)
    rel_state = os.path.relpath(s['state'], s['home']) if s['register'] == 'k4' else None
    mail_dir, rel_mail = None, None
    try:
        mail_dir, rel_mail = L.mailbox(a.agent, a.repo, a.old_repos)
    except L.UsageError as e:
        mail_note = str(e)
    else:
        mail_note = ''
    msgs = L.open_mail(os.path.join(mail_dir, os.path.dirname(rel_mail)), os.path.basename(rel_mail),
                       owners=L.folder_owners(a.repo, a.old_repos),
                       extra_roots=L.mail_roots(a.repo, a.old_repos) if L.after_go(a.repo) else ()) if mail_dir else []
    until = L.parse_stamp(a.until) if a.until else None
    before = [m for m in msgs if not until or not L.parse_stamp(m['time']) or L.parse_stamp(m['time']) <= until]
    after = [m for m in msgs if m not in before]
    t = L.stamp()
    sheet = dict(start=a.instance, agent=a.agent, kind=a.kind, run_id=a.run_id or '–', time=t + ' (measured)',
                 versions=dict(rules=s['rules_version'], log=s['log_state'], lessons=s['lessons_state']),
                 read=list(dict.fromkeys(x for x in (s['rules'], s['log'], s['definition'], s['state'], s['lessons']) if x)),
                 model=model_line(a),
                 open_mail=[dict(number=m['number'], kind=m['kind'], sender=m['sender'], time=m['time'][:19],
                                 topic=m['topic'], file='%s/%s' % (rel_mail, m['file'])) for m in before],
                 after_start_statement=[dict(number=m['number'], topic=m['topic']) for m in after],
                 mail_note=mail_note)
    code = 0
    if s['register'] == 'dienst':
        sheet['active'] = (('not moved yet (umzug.md 4.3): the old role file is your definition until your move – register '
                            'by hand in DIENST of %s; your inbox is %s') % (s['old_role_file'], rel_mail)
                           if s.get('not_moved') else
                           'until the go: register by hand in DIENST of %s (Kanon 3.4 §6.2)' % s['old_role_file'])
    else:
        lock = open('/tmp/agency-start-%s.lock' % a.agent, 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            L.sync(s['home'])
            act = active_entries(s['state'])
            others = [e for e in act if e['id'] != a.instance and not e['stale']]
            stale = [e for e in act if e['stale']]
            mine = [e for e in act if e['id'] == a.instance]
            notes = ['stale, ended by the 24-hour rule: %s since %s' % (e['id'], e['since']) for e in stale]
            free = active_unparsed(s['state'])
            if free:
                sheet['active_unparsed'] = free
                notes.append('%d free-form line(s) under "## Active" not read by the script – check them by hand '
                             '(Rule_Keeper 108 S1)' % len(free))
            blocking = [e for e in others if e['kind'] == 'run' or a.kind == 'chat']
            if blocking:
                e = blocking[0]
                sheet['active'] = 'another instance active: %s (%s) since %s – write nothing' % (e['id'], e['kind'], e['since'])
                code = 3
            elif mine:
                sheet['active'] = 'already registered: ' + mine[0]['line']
            elif a.check_only:
                sheet['active'] = 'check only – nothing registered' + (
                    ' (new agent: open creates %s)' % rel_state if s['new_state'] else '')
            else:
                line = '- %s · %s · since %s (measured) · model %s · effort %s · run %s' % (
                    a.instance, a.kind, t, a.model, a.effort, a.run_id or '–')
                add_line(s['state'], line, created_by=(
                    '# %s – state\n\nCreated by skill start (start.py 0.1.6) at the registration of %s, %s (measured): new agent, '
                    'agents/%s.md IN FORCE, no state file before (Gotcha 20). Fill „What applies now“ and „Open“ by hand.\n\n'
                    '## What applies now\n\n## Open\n' % (a.agent, a.instance, t, a.agent)) if s['new_state'] else None)
                if s['new_state']:
                    notes.append('state file created: %s (new agent, skill start Gotcha 20)' % rel_state)
                res = commit(a, rel_state, 'ops/state/%s.md: %s registered (skill start)' % (a.agent, a.instance),
                             repo=s['home'])
                if res.get('on_server') != 'ja':
                    sheet['active'] = 'registration NOT on the server: %s' % res.get('fehler', res)
                    code = 1
                else:
                    sheet['active'] = 'registered ' + line
                    if [e for e in others if e['kind'] == 'chat'] and a.kind == 'run':
                        notes.append('chat %s must not write until this run signs out' %
                                     [e['id'] for e in others if e['kind'] == 'chat'][0])
            sheet['notes'] = notes
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
    out(a, sheet)
    return code


def cmd_close(a):
    s = sources(a)
    if s['register'] != 'k4':
        out(a, dict(start=a.instance, active='sign out by hand in DIENST of %s (not moved yet)' % s['old_role_file']))
        return 0
    lock = open('/tmp/agency-start-%s.lock' % a.agent, 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        L.sync(s['home'])
        lines = open(s['state'], encoding='utf-8').read().split('\n')
        idx = [i for i, ln in enumerate(lines) if LINE.match(ln) and LINE.match(ln).group(1) == a.instance
               and '– ended' not in ln]
        if not idx:
            out(a, dict(start=a.instance, active='no open entry of this instance – nothing changed'))
            return 0
        lines[idx[-1]] += ' – ended %s (measured)' % L.stamp()
        open(s['state'], 'w', encoding='utf-8').write('\n'.join(lines))
        res = commit(a, os.path.relpath(s['state'], s['home']),
                     'ops/state/%s.md: %s signed out (skill start)' % (a.agent, a.instance), repo=s['home'])
        out(a, dict(start=a.instance, active='signed out' if res.get('on_server') == 'ja' else 'sign-out NOT on the server'))
        return 0 if res.get('on_server') == 'ja' else 1
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)


def out(a, sheet):
    if getattr(a, 'format', 'text') == 'json':
        print(L.dumps(sheet))
        return
    print('start · %s · %s · %s · run %s · %s' % (sheet.get('start'), sheet.get('agent', a.agent), sheet.get('kind', '–'),
                                                   sheet.get('run_id', '–'), sheet.get('time', L.stamp() + ' (measured)')))
    v = sheet.get('versions')
    if v:
        print('versions   rules %s · log %s · lessons %s        ← quote these in message heads' % (v['rules'], v['log'], v['lessons']))
        print('read       ' + ' · '.join(p or '–' for p in sheet['read']))
    print('active     ' + sheet.get('active', ''))
    for n in sheet.get('notes', []):
        print('note       ' + n)
    for ln in sheet.get('active_unparsed', []):      # 0.1.4 (Tool_Master 118 B2): the lines themselves, not only their number
        print('  ' + ln)
    if 'model' in sheet:
        print('model      ' + sheet['model'])
    if 'open_mail' in sheet:
        print('open mail  %d%s' % (len(sheet['open_mail']), ('  (' + sheet['mail_note'] + ')') if sheet.get('mail_note') else ''))
        for m in sheet['open_mail']:
            print('  %s · %s · %s · %s · %s · %s' % (m['number'], m['kind'], m['sender'], m['time'], m['topic'][:70], m['file']))
        if sheet['after_start_statement']:
            print('after start statement (proposals only)')
            for m in sheet['after_start_statement']:
                print('  %s · %s' % (m['number'], m['topic'][:70]))


def main(argv=None):
    ap = argparse.ArgumentParser(prog='start.py')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('open', 'close'):
        p = sub.add_parser(name)
        p.add_argument('--agent', required=True)
        p.add_argument('--instance', required=True)
        p.add_argument('--repo', default=L.k4_root_default())
        p.add_argument('--old-repos', default=','.join(L.DEFAULT_OLD_REPOS))
        p.add_argument('--commit-text')
        p.add_argument('--format', choices=('text', 'json'), default='text')
        if name == 'open':
            p.add_argument('--kind', choices=('chat', 'run'), required=True)
            p.add_argument('--model', default='unknown')
            p.add_argument('--effort', default='unknown')
            p.add_argument('--run-id')
            p.add_argument('--until')
            p.add_argument('--check-only', action='store_true')
    a = ap.parse_args(argv)
    a.repo = os.path.abspath(a.repo)
    a.old_repos = [os.path.abspath(x) for x in a.old_repos.split(',') if x]
    try:
        if a.agent not in L.names(a.repo):
            raise L.UsageError('unknown agent %r (K4 agents/README.md, List of names)' % a.agent)
        # 0.1.5 (operator 25.11. 20:51 „Warum "Measure the time" und nicht den entsprechenden Skill?“): a run measures its
        # start time here and gets its IDs from it – <Role>_Lauf_<YYYYMMDD-HHMMSS> and AgencyRun-<YYYYMMDD-HHMM>
        if a.cmd == 'open' and (a.instance == 'auto' or getattr(a, 'run_id', None) == 'auto'):
            if a.kind != 'run':
                raise L.UsageError('--instance auto / --run-id auto only with --kind run')
            t0 = L.now()
            if a.instance == 'auto':
                a.instance = '%s_Lauf_%s' % ('_'.join(x.capitalize() for x in a.agent.split('-')),
                                             t0.strftime('%Y%m%d-%H%M%S'))
            if a.run_id == 'auto':
                a.run_id = 'AgencyRun-' + t0.strftime('%Y%m%d-%H%M')
        if not L.id_matches_agent(a.instance, a.agent):
            raise L.UsageError('instance ID %r does not match agent %r' % (a.instance, a.agent))
        return cmd_open(a) if a.cmd == 'open' else cmd_close(a)
    except L.UsageError as e:
        print(L.dumps(dict(fehler=str(e))))
        return 2
    except Exception as e:  # noqa: BLE001
        print(L.dumps(dict(fehler=str(e))))
        return 1


if __name__ == '__main__':
    sys.exit(main())
