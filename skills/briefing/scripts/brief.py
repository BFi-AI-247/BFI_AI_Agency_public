#!/usr/bin/env python3
"""brief.py – ONE text for an instance that has to get up to date (skill briefing).

Version 0.1, 2026-11-26, Briefing_Lauf_20261126-230808 (order ops/queue/secretary/20261126-sec-10, run 030 wave 2; lesson E-013
of secretary, rule 10). Prints, in this order:
  1. versions (rules, change log, lessons) – the numbers of the start sheet (start.py `sources`, not a second reader);
  2. the own `## Active` lines of the state file (rule 15), stale ones marked;
  3. active runs – the runner's `## Active` (K4 ops/state/runner.md) and the newest run log (K4 ops/runs/runner/log/, until the
     move legacy-rules-repo secretary/council-run/log/); a run is active when its log has no end;
  4. the open mail of ALL inboxes – the same rule as `mail open`, `start` and the runner's count (agencylib.read_messages,
     answered_map, kind – one answer map over every mail root, so that it is also fast: one pass instead of one per inbox);
  5. the `## Open…` section of the own state file.
Format text or json. The script only reads: no state file, no message, no pull, no mail root is written. Exit codes: 0 done;
1 a part could not be read (the text still shows the other parts and names the failed one); 2 wrong usage.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(SKILLS, 'mail', 'scripts'))
sys.path.insert(0, os.path.join(SKILLS, 'start', 'scripts'))
import agencylib as L  # noqa: E402
import start as S      # noqa: E402  (read only: sources, active_entries, active_unparsed, ACTIVE, LINE)

VERSION = '0.1'
OPEN_HEADING = re.compile(r'^## Open\b.*$')
FINISHED = ('fertig', 'abgebrochen', 'beendet', 'finished', 'done', 'aborted', 'ended')
RUNNING = ('läuft', 'laeuft', 'running')


# ---------------------------------------------------------------- 1. versions

def part_versions(a):
    s = S.sources(a)
    return s, dict(rules=s['rules_version'], log=s['log_state'], lessons=s['lessons_state'])


# ---------------------------------------------------------------- 2. own Active

def part_own_active(a, s):
    if s['register'] == 'dienst':
        return dict(note='not moved yet (umzug.md 4.3): the state is the old role file – see DIENST there: %s'
                         % (s['state'] or '–'), entries=[], unparsed=[])
    entries = S.active_entries(s['state'])
    for e in entries:
        e['you'] = bool(a.instance) and e['id'] == a.instance
        e['other'] = bool(a.instance) and e['id'] != a.instance and not e['stale']
    return dict(note='', entries=entries, unparsed=S.active_unparsed(s['state']))


# ---------------------------------------------------------------- 3. active runs

def log_candidates(k4, old_repos):
    """(sortkey, path, source) of every run log '<root>/<YYYY-MM-DD>/<HHMM>.json' – K4 first, then (until the move) the
    legacy-rules-repo log; the files with a suffix (-vorher, -nach-1, -plan, …) are counts and start orders, not the log."""
    out = []
    roots = [('K4', os.path.join(k4, 'ops', 'runs', 'runner', 'log'))]
    ds = L.repo_dir('legacy-rules-repo', old_repos)
    if ds:
        roots.append(('legacy-rules-repo', os.path.join(ds, 'secretary', 'council-run', 'log')))
    for prio, (src, root) in enumerate(roots):
        if not os.path.isdir(root):
            continue
        for day in os.listdir(root):
            d = os.path.join(root, day)
            if not (os.path.isdir(d) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', day)):
                continue
            for f in os.listdir(d):
                if re.fullmatch(r'\d{4}\.json', f):
                    out.append(((day, f[:4], -prio), os.path.join(d, f), src))
    return sorted(out)


def run_is_active(log):
    status = str(log.get('status') or '').strip().lower()
    if status.startswith(RUNNING):
        return True
    if status.startswith(FINISHED):
        return False
    return not str(log.get('ende') or '').strip()


def part_runs(a):
    out = dict(runner_active=[], runner_unparsed=[], log=None, log_error='')
    state = os.path.join(a.repo, 'ops', 'state', 'runner.md')
    if os.path.isfile(state):
        out['runner_active'] = S.active_entries(state)
        out['runner_unparsed'] = S.active_unparsed(state)
    else:
        out['log_error'] = 'no K4 ops/state/runner.md'
    cands = log_candidates(a.repo, a.old_repos)
    if not cands:
        out['log_error'] = (out['log_error'] + '; ' if out['log_error'] else '') + 'no run log found'
        return out
    key, path, src = cands[-1]
    rel = os.path.relpath(path, a.repo) if src == 'K4' else '%s:%s' % (src, os.path.relpath(path, os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(path))))))
    try:
        log = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError) as e:
        out['log_error'] = (out['log_error'] + '; ' if out['log_error'] else '') + 'cannot read %s: %s' % (rel, e)
        out['log'] = dict(path=rel, source=src)
        return out
    agents = []
    for x in log.get('agenten') or []:
        if isinstance(x, dict):
            agents.append(dict(nr=x.get('nr'), welle=x.get('welle'), agent=x.get('agent') or x.get('rolle'),
                               kennung=x.get('kennung'), ende=x.get('ende') or ''))
    out['log'] = dict(path=rel, source=src, run_id=log.get('run_id', ''), runner=log.get('runner', ''),
                      start=log.get('start', ''), ende=log.get('ende', ''), status=log.get('status', ''),
                      active=run_is_active(log), agents=agents)
    out['log']['stale'] = bool(out['log']['active'] and L.older_than(L.parse_stamp(out['log']['start']), 24))
    return out


# ---------------------------------------------------------------- 4. open mail of all inboxes

def all_open_mail(k4, old_repos, since=None):
    """{(root_label, inbox): [message dict]} for every inbox of every mail root. The same decision as
    agencylib.open_mail (kind() set, no closing message in answered_map), computed once over all roots; the test
    test_same_as_open_mail holds the two together."""
    roots = L.mail_roots(k4, old_repos)
    owners = L.folder_owners(k4, old_repos)
    msgs = []
    for i, r in enumerate(roots):
        for m in L.read_messages(r):
            m['root_i'] = i
            msgs.append(m)
    answered = L.answered_map(msgs, owners)
    out = {}
    for m in msgs:
        k = L.kind(m['kind_raw'])
        if not k or answered[(m['folder'], m['number'])]:
            continue
        if since and (m['time'] or '')[:10] < since:
            continue
        rel = '%s/ops/mail/%s/%s' % (os.path.basename(os.path.dirname(os.path.dirname(roots[m['root_i']]))), m['folder'], m['file'])
        if m['root_i'] == 0:
            rel = 'ops/mail/%s/%s' % (m['folder'], m['file'])
        out.setdefault(m['folder'], []).append(dict(
            number=m['number'], kind=k.capitalize(), sender=m['sender'], time=(m['time'] or '')[:19], topic=m['topic'], file=rel))
    inboxes = sum(1 for r in roots if os.path.isdir(r) for f in os.listdir(r) if os.path.isdir(os.path.join(r, f)))
    return out, inboxes


def part_mail(a, s):
    by_inbox, n_inboxes = all_open_mail(a.repo, a.old_repos)
    own = None
    try:
        own = os.path.basename(L.mailbox(a.agent, a.repo, a.old_repos)[1])
    except L.UsageError:
        pass
    until = L.parse_stamp(a.until) if a.until else None
    result = dict(own_inbox=own, inboxes_total=n_inboxes, by_inbox={}, after_until={})
    for folder, msgs in sorted(by_inbox.items()):
        before, after = [], []
        for m in msgs:
            t = L.parse_stamp(m['time'])
            (after if until and t and t > until else before).append(m)
        if before:
            result['by_inbox'][folder] = before
        if after:
            result['after_until'][folder] = after
    return result


# ---------------------------------------------------------------- 5. Open section of the own state file

def part_open_section(a, s):
    if s['register'] == 'dienst':
        return dict(heading='', lines=[], note='not moved yet: read OFFEN in the old role file %s' % (s['state'] or '–'))
    if not os.path.isfile(s['state']):
        return dict(heading='', lines=[], note='no state file %s' % s['state'])
    lines, inside, heading = [], False, ''
    for ln in open(s['state'], encoding='utf-8', errors='replace').read().split('\n'):
        if ln.startswith('## '):
            if inside:
                break
            if OPEN_HEADING.match(ln):
                inside, heading = True, ln
            continue
        if inside:
            lines.append(ln)
    while lines and not lines[-1].strip():
        lines.pop()
    while lines and not lines[0].strip():
        lines.pop(0)
    return dict(heading=heading, lines=lines,
                note='' if heading else 'no section "## Open" in %s' % os.path.relpath(s['state'], a.repo))


# ---------------------------------------------------------------- build and print

def build(a):
    t = L.stamp()
    brief = dict(brief=VERSION, agent=a.agent, instance=a.instance or '', time=t + ' (measured)', failed=[])
    try:
        h = L.git(a.repo, 'log', '-1', '--format=%h %cd', '--date=format:%Y-%m-%d %H:%M')
        brief['clone'] = h.stdout.strip()
    except Exception:  # noqa: BLE001 – not a git clone (or git missing): the line is left out
        brief['clone'] = ''
    s = None
    for name, fn in (('versions', lambda: part_versions(a)),):
        try:
            s, brief['versions'] = fn()
        except Exception as e:  # noqa: BLE001
            brief['versions'] = None
            brief['failed'].append('%s: %s' % (name, e))
    steps = (('own_active', lambda: part_own_active(a, s)), ('runs', lambda: part_runs(a)),
             ('mail', lambda: part_mail(a, s)), ('open_section', lambda: part_open_section(a, s)))
    for name, fn in steps:
        if s is None and name in ('own_active', 'mail', 'open_section'):
            brief[name] = None
            brief['failed'].append('%s: needs the sources of the start sheet (versions failed)' % name)
            continue
        try:
            brief[name] = fn()
        except Exception as e:  # noqa: BLE001
            brief[name] = None
            brief['failed'].append('%s: %s' % (name, e))
    return brief


def trunc(text, n):
    text = (text or '').replace('\n', ' ')
    return text if len(text) <= n else text[:n - 1] + '…'


def render(b, a):
    o = []
    o.append('briefing · %s%s · %s' % (b['agent'], ' · ' + b['instance'] if b['instance'] else '', b['time']))
    if b.get('clone'):
        o.append('clone      K4 %s – read as it is, no pull (pull first if the clone may be behind)' % b['clone'])
    v = b.get('versions')
    o.append('versions   rules %s · log %s · lessons %s' % (v['rules'], v['log'], v['lessons']) if v else 'versions   not available')
    # own Active
    x = b.get('own_active')
    if x is None:
        o.append('own active not available')
    elif x['note']:
        o.append('own active ' + x['note'])
    else:
        o.append('own active %d open' % len(x['entries']) + ('' if x['entries'] else ' – no registered instance of %s' % b['agent']))
        for e in x['entries']:
            tag = (' ← you' if e['you'] else '') + (' · STALE, ended by the 24-hour rule' if e['stale'] else '') + \
                  (' · ANOTHER INSTANCE ACTIVE (rule 15)' if e['other'] else '')
            o.append('  ' + e['line'] + tag)
        if x['unparsed']:
            o.append('  %d free-form line(s) under "## Active" – check by hand (rule 15):' % len(x['unparsed']))
            o += ['    ' + ln for ln in x['unparsed']]
    # runs
    r = b.get('runs')
    if r is None:
        o.append('runs       not available')
    else:
        lg = r['log']
        act = lg is not None and lg.get('active')
        n = len(r['runner_active'])
        head = 'ACTIVE' if (act or n) else 'none active'
        o.append('runs       %s – runner "## Active": %d open · newest log: %s' % (
            head, n, ('%s %s' % (lg['path'], lg.get('status', '')) if lg else 'none')))
        for e in r['runner_active']:
            o.append('  ' + e['line'] + (' · STALE, ended by the 24-hour rule' if e['stale'] else ''))
        for ln in r['runner_unparsed']:
            o.append('  free-form under runner "## Active": ' + ln)
        if lg and lg.get('run_id'):
            o.append('  log: %s · %s · start %s · end %s · status %s%s' % (
                lg['run_id'], lg['runner'], trunc(lg['start'], 45), trunc(lg['ende'], 45) or '–', lg['status'],
                (' · source ' + lg['source'] if lg['source'] != 'K4' else '')
                + (' · STALE: no end for more than 24 hours – a run that broke off?' if lg.get('stale') else '')))
            if act:
                for g in lg['agents']:
                    o.append('    wave %s · %s · %s · %s' % (g['welle'], g['agent'], g['kennung'],
                                                            ('ended ' + trunc(g['ende'], 40)) if g['ende'] else 'no end entry'))
        if r['log_error']:
            o.append('  note: ' + r['log_error'])
    # mail
    m = b.get('mail')
    if m is None:
        o.append('open mail  not available')
    else:
        total = sum(len(v) for v in m['by_inbox'].values())
        own = m['own_inbox']
        o.append('open mail  %d in %d of %d inboxes · own inbox %s: %d' % (
            total, len(m['by_inbox']), m['inboxes_total'], own or '–', len(m['by_inbox'].get(own, []))))
        order = ([own] if own in m['by_inbox'] else []) + [k for k in m['by_inbox'] if k != own]
        for folder in order:
            msgs = m['by_inbox'][folder]
            o.append('  %s (%d)%s' % (folder, len(msgs), '  ← own' if folder == own else ''))
            for g in msgs:
                o.append('    %s · %s · %s · %s · %s · %s' % (g['number'], g['kind'], g['sender'], g['time'], trunc(g['topic'], 90), g['file']))
        if m['after_until']:
            o.append('  arrived after %s – proposals only:' % a.until)
            for folder, msgs in m['after_until'].items():
                for g in msgs:
                    o.append('    %s/%s · %s · %s' % (folder, g['number'], g['kind'], trunc(g['topic'], 90)))
    # Open section
    s = b.get('open_section')
    if s is None:
        o.append('open items not available')
    elif s['note']:
        o.append('open items ' + s['note'])
    else:
        shown = s['lines'] if not a.open_lines else s['lines'][:a.open_lines]
        o.append('open items %s (%d lines of the own state file%s)%s' % (
            s['heading'], len(s['lines']), '' if len(shown) == len(s['lines']) else ', first %d shown – --open-lines 0 for all' % len(shown),
            '' if s['lines'] else ' – empty: nothing recorded yet'))
        o += ['  ' + ln if ln.strip() else '' for ln in shown]
    for f in b['failed']:
        o.append('FAILED     ' + f)
    return '\n'.join(o)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='brief.py', description='One text to get up to date (skill briefing). Reads only.')
    ap.add_argument('--agent', required=True)
    ap.add_argument('--instance', help='your instance ID – marks your own Active line and names other active instances')
    ap.add_argument('--repo', default=L.k4_root_default())
    ap.add_argument('--old-repos', default=','.join(L.DEFAULT_OLD_REPOS))
    ap.add_argument('--format', choices=('text', 'json'), default='text')
    ap.add_argument('--until', help='"YYYY-MM-DD HH:MM:SS": open messages newer than this are listed apart (proposals only)')
    ap.add_argument('--open-lines', type=int, default=0, help='show only the first N lines of the Open section (0 = all)')
    a = ap.parse_args(argv)
    a.repo = os.path.abspath(a.repo)
    a.old_repos = [os.path.abspath(x) for x in a.old_repos.split(',') if x]
    try:
        if a.agent not in L.names(a.repo):
            raise L.UsageError('unknown agent %r (K4 agents/README.md, List of names)' % a.agent)
        if a.instance and not L.id_matches_agent(a.instance, a.agent):
            raise L.UsageError('instance ID %r does not match agent %r' % (a.instance, a.agent))
        if a.until and not L.parse_stamp(a.until):
            raise L.UsageError('--until %r is not "YYYY-MM-DD HH:MM:SS"' % a.until)
        if a.open_lines < 0:
            raise L.UsageError('--open-lines must be 0 or more')
    except L.UsageError as e:
        print(L.dumps(dict(fehler=str(e))))
        return 2
    b = build(a)
    if a.format == 'json':
        print(L.dumps(b))
    else:
        print(render(b, a))
    return 1 if b['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
