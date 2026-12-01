"""mail migrate – Go day step 2 (K4 docs/rule-keeper/umzug.md 4.2; Go condition G6).

Moves, per inbox, every message of the last N days (default 14) without receipt or answer from
archive_repo/post/<folder>/ to ops/mail/<agent>/ – K4 for most agents, the repo of the work project (option --project-repo) for
the agents whose file lives there (column "File" of K4 agents/README.md). The rest stays readable in archive_repo/post.
"Without receipt or answer" = no later message of a party names it (agencylib.answered_map, rule 0.2) – of any kind,
because whether a message is still open cannot be read reliably (umzug.md 4.2).

Files are copied byte for byte under their old name (number kept, so "Antwort auf: post/<folder>/<NNN>" still finds
them by number); a message is never changed afterwards. A list for review (German, for the operator) goes with each
target repo. Without --apply nothing is written (dry run). Idempotent: a file already in place with the same content
counts as "already there"; a different file under the same name is a conflict and is not overwritten.

Maintainer: tool-master since 2026-11-25 (operator 21:36 „übergib an tool master“; K4 ops/mail/tool-master/081 item 1, agents/tool-master.md writes); before: secretary.
"""
import os
import subprocess
from datetime import timedelta

import agencylib as L

LIST_DEFAULT = 'docs/secretary/umzug-post.md'


def git_date(repo, rel):
    r = subprocess.run(['git', '-C', repo, 'log', '-1', '--format=%cI', '--', rel], capture_output=True, text=True)
    s = r.stdout.strip()
    return L.parse_stamp(s.replace('T', ' ')) if s else None


def plan(a):
    """The dry run: dict with targets (repo -> list of moves), unmapped folders, conflicts, duplicates, counts."""
    k4, source = a.k4, a.source
    post = os.path.join(source, 'post')
    if not os.path.isdir(post):
        raise L.UsageError('no post/ in --source %s' % source)
    names = L.names(k4)
    owners = L.folder_owners(k4, a.old_repos)      # old folder -> agent and agent -> agent (0.2.2)
    now = L.parse_stamp(a.now) if a.now else L.now()
    since = now - timedelta(days=a.days)
    msgs = L.read_messages(post)
    # 0.2.2 (Tool_Master 118 B4): answers written after the go lie in ops/mail/ of K4 and of the work project repo – they
    # close archive messages too, so they are read into the same map (only archive messages are candidates)
    after = []
    for repo in [k4] + ([a.project_repo] if a.project_repo else []):
        after += L.read_messages(os.path.join(repo, 'ops', 'mail'))
    answered = L.answered_map(msgs + after, owners)
    res = dict(now=L.stamp(now), since=L.stamp(since), days=a.days, kinds=a.kinds, moves={}, unmapped={}, conflicts=[], already=[],
               duplicates=[], counted=dict(messages=len(msgs), read_after_go=len(after), recent=0, answered_recent=0, move=0))
    seen = {}
    for m in msgs:
        key = (m['folder'], m['number'])
        if key in seen:
            res['duplicates'].append('post/%s/%s and %s' % (m['folder'], seen[key], m['file']))
        seen.setdefault(key, m['file'])
        when = L.parse_stamp(m['time']) or git_date(source, os.path.join('post', m['folder'], m['file']))
        if not when or when < since:
            continue
        res['counted']['recent'] += 1
        if answered.get(key):
            res['counted']['answered_recent'] += 1
            continue
        if a.kinds == 'open' and not L.kind(m['kind_raw']) and m['kind_raw'].strip().lower().startswith(L.QUIET):
            res['counted']['quiet_skipped'] = res['counted'].get('quiet_skipped', 0) + 1
            continue
        agent = owners.get(m['folder'])
        if not agent:
            res['unmapped'].setdefault(m['folder'], []).append(m['file'])
            continue
        project = 'Project_Repo' in names[agent].get('file', '')
        if project and not a.project_repo:
            res['unmapped'].setdefault(m['folder'] + ' (no --project-repo)', []).append(m['file'])
            continue
        repo = a.project_repo if project else k4
        rel_to = os.path.join('ops', 'mail', agent, m['file'])
        src = os.path.join(post, m['folder'], m['file'])
        dst = os.path.join(repo, rel_to)
        if os.path.exists(dst):
            if open(src, 'rb').read() == open(dst, 'rb').read():
                res['already'].append(rel_to)
            else:
                res['conflicts'].append(rel_to)
            continue
        res['moves'].setdefault(repo, []).append(dict(src=os.path.join('post', m['folder'], m['file']), dst=rel_to,
                                                      agent=agent, number=m['number'], kind=m['kind_raw'][:40],
                                                      sender=m['sender'][:40], time=(m['time'] or L.stamp(when))[:19],
                                                      topic=m['topic'][:110]))
        res['counted']['move'] += 1
    return res


def review_list(res, repo, moves, instance):
    """German list for the operator (one per target repo)."""
    out = ['---', 'publish: no', '---', '',
           '# Umzug der Post – Liste zur Durchsicht (Go-Tag, Schritt 4.2)', '',
           'Erstellt %s von %s mit `skills/mail/scripts/mail.py migrate`. Übertragen wurden je Postfach die Nachrichten '
           'seit %s (%d Tage) ohne Quittung oder Antwort (Auswahl: %s), unverändert und unter ihrem alten Namen. Alles '
           'andere bleibt in `archive_repo/post/` lesbar.' % (res['now'], instance or '(Trockenlauf)', res['since'], res['days'],
                                                         res['kinds']), '',
           'Gezählt: %(messages)d Nachrichten in archive_repo/post, davon %(recent)d im Zeitraum, davon %(answered_recent)d '
           'beantwortet; übertragen in alle Ziele: %(move)d.' % res['counted'], '']
    by_agent = {}
    for mv in moves:
        by_agent.setdefault(mv['agent'], []).append(mv)
    for agent in sorted(by_agent):
        out += ['## %s (%d)' % (agent, len(by_agent[agent])), '', '| Nr | Art | Von | Datum | Thema |', '|---|---|---|---|---|']
        for mv in by_agent[agent]:
            out.append('| %s | %s | %s | %s | %s |' % (mv['number'], mv['kind'], mv['sender'], mv['time'],
                                                      mv['topic'].replace('|', '/')))
        out.append('')
    if repo == 'k4':
        for title, items in (('Nicht zugeordnet (kein Agent mit diesem Postfach)', sorted(res['unmapped'].items())),):
            if items:
                out += ['## ' + title, ''] + ['- post/%s: %d Nachricht(en)' % (f, len(v)) for f, v in items] + ['']
        for title, items in (('Konflikte (andere Datei unter gleichem Namen – nicht überschrieben)', res['conflicts']),
                             ('Doppelte Nummern in archive_repo/post', res['duplicates'])):
            if items:
                out += ['## ' + title, ''] + ['- ' + x for x in items] + ['']
    return '\n'.join(out) + '\n'


def cmd_migrate(a, commit_paths):
    res = plan(a)
    if not a.apply:
        summary = dict(trockenlauf='ja', **{k: res[k] for k in ('now', 'since', 'counted', 'conflicts', 'already',
                                                                  'duplicates')})
        summary['unmapped'] = {k: len(v) for k, v in res['unmapped'].items()}
        summary['moves'] = {os.path.basename(r): len(v) for r, v in res['moves'].items()}
        if a.format == 'json':
            summary['moves_detail'] = {os.path.basename(r): v for r, v in res['moves'].items()}
        print(L.dumps(summary))
        return 0
    if not a.instance or not a.commit_text:
        raise L.UsageError('--apply needs --instance and --commit-text')
    results = {}
    repos = [a.k4] + ([a.project_repo] if a.project_repo else [])
    for repo in repos:
        moves = res['moves'].get(repo, [])
        L.sync(repo)
        paths = []
        for mv in moves:
            dst = os.path.join(repo, mv['dst'])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(os.path.join(a.source, mv['src']), 'rb') as f, open(dst, 'wb') as g:
                g.write(f.read())
            paths.append(mv['dst'])
        list_rel = a.list_k4 if repo == a.k4 else a.list_project
        lp = os.path.join(repo, list_rel)
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        open(lp, 'w', encoding='utf-8').write(review_list(res, 'k4' if repo == a.k4 else 'project', moves, a.instance))
        paths.append(list_rel)
        results[os.path.basename(repo)] = dict(moved=len(moves), **commit_paths(repo, a.instance, a.commit_text, paths))
    ok = all(r.get('on_server') == 'ja' for r in results.values())
    print(L.dumps(dict(trockenlauf='nein', counted=res['counted'], conflicts=res['conflicts'], results=results,
                       on_server='ja' if ok else 'nein',
                       next='archive_repo post/README.md: „Archiv, umgezogen nach K4“ (umzug.md 4.2) – not done by the script')))
    return 0 if ok else 1


def add_parser(sub):
    p = sub.add_parser('migrate', help='Go day 4.2: unanswered messages of the last N days to ops/mail/<agent>/')
    p.add_argument('--source', required=True, help='clone of archive_repo (contains post/)')
    p.add_argument('--k4', default=L.k4_root_default())
    p.add_argument('--old-repos', default=','.join(L.DEFAULT_OLD_REPOS))
    p.add_argument('--project-repo', help='clone of the work project repo for agents whose file lives there')
    p.add_argument('--days', type=int, default=14)
    p.add_argument('--kinds', choices=('all', 'open'), default='all',
                   help='all: every unanswered message (umzug.md 4.2 as written); open: leave out kinds that need no '
                        'answer (Quittung, Lieferung, Information, Antwort …); unknown kinds are moved')
    p.add_argument('--now', help='"YYYY-MM-DD HH:MM:SS" Europe/Berlin (tests); default: now')
    p.add_argument('--apply', action='store_true', help='write and commit; without it: dry run')
    p.add_argument('--instance')
    p.add_argument('--commit-text')
    p.add_argument('--list-k4', default=LIST_DEFAULT)
    p.add_argument('--list-project', default='ops/mail/umzug-post.md')
    p.add_argument('--tries', type=int, default=5)
    p.add_argument('--format', choices=('text', 'json'), default='text')
    return p
