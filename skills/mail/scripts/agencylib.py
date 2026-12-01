"""Shared code of the skills mail and start (and of count): names, inboxes, open mail, time, git.

Version 0.2.7, 2026-11-26, Tool_Builder_Lauf_20261126-203041 (finding ops/mail/tool-master/137, need sec-03 of run 029): the
fields of a message head are read with their continuation lines (indented lines directly below the field continue its
value, as checks/message-header.py reads them) – a wrapped „Antwort auf“ now closes every message it names, not only the
ones on its first line. head_field(..., continued=True); the plain call (POSTFACH, Version) still reads one line.
Version 0.2.6, 2026-11-26, Tool_Builder_Lauf_20261126-092842 (order ops/mail/tool-builder/005 items 3 and 4): B1 – a later
message of the same sender closes its earlier one only when it names it in „Antwort auf“ AND its „Thema“ says replaces or
withdraws (finding ops/mail/tool-master/102); B2 – in an installed copy (agency-install.json in the repo) the names come
from that repo's agents/ (ops/mail/tool-master/103 item 2).
Version 0.2.5, 2026-11-26, Tool_Builder_Lauf_20261126-065307 (maintainer tool-builder since 2026-11-26): sync() keeps own
unpushed merge commits (--rebase-merges; ops/mail/tool-builder/001 item 2e).
Before: maintainer tool-master since 2026-11-25 (operator 21:36 „übergib an tool master“; K4 ops/mail/tool-master/081 item 1, agents/tool-master.md writes); before: secretary. Version 0.1, 2026-11-25, Secretary_1, after
skills/mail/SKILL.md 0.1 and skills/start/SKILL.md 0.1 (Tool_Master). The open-mail logic is the one of
legacy-rules-repo secretary/council-run/zaehlen.py 0.4 – one implementation for mail open, start and count.

Switch before/after the go: the go has happened when AGENTS.md exists in the K4 clone (same switch as checks/).
"""
import collections
import json
import os
import re
import subprocess
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo('Europe/Berlin')
EMPTY_SHA = 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
DEFAULT_OLD_REPOS = ['/work/archive_repo', '/work/legacy-rules-repo', '/work/Project_Repo']


class UsageError(Exception):
    """Wrong usage – exit code 2, nothing done."""


# ---------------------------------------------------------------- time

def now():
    return datetime.now(BERLIN)


def stamp(dt=None):
    """'2026-11-25 14:40:00 CET' – Europe/Berlin, also when the container clock runs in UTC (Gotcha: time)."""
    dt = dt or now()
    return '%s %s' % (dt.strftime('%Y-%m-%d %H:%M:%S'), dt.tzname())


def parse_stamp(s):
    m = re.search(r'(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})(?::(\d{2}))?', s or '')
    if not m:
        return None
    return datetime.strptime('%s %s:%s' % (m.group(1), m.group(2), m.group(3) or '00'),
                             '%Y-%m-%d %H:%M:%S').replace(tzinfo=BERLIN)


# ---------------------------------------------------------------- repos and names

def k4_root_default():
    """The K4 clone that holds this script: skills/<skill>/scripts/agencylib.py -> three levels up."""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def after_go(k4):
    return os.path.isfile(os.path.join(k4, 'AGENTS.md'))


INSTALL_FILE = 'agency-install.json'   # version file of skills/install (install.py VERSION_FILE)


def installed(repo):
    """0.2.6 (B2): True when repo is an installed copy of the Agency (skills/install wrote agency-install.json there)."""
    return bool(repo) and os.path.isfile(os.path.join(repo, INSTALL_FILE))


def installed_names(repo):
    """0.2.6 (B2, ops/mail/tool-master/103 item 2): names of an installed copy from its own agents/ – the front matter
    `name:` of agents/<name>.md and the first column of the table in agents/README.md (any number of columns; Project_Repo
    has 3: Name | File | Old role file). The inbox is the copy's ops/mail/<name>/; no old role file (the copy needs
    nothing from K4, umzug.md 5a)."""
    d = os.path.join(repo, 'agents')
    found = []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if not f.endswith('.md') or f in ('README.md', 'MODELS.md'):
                continue
            text = open(os.path.join(d, f), encoding='utf-8', errors='replace').read()
            m = re.match(r'---\s*\n(.*?)\n---', text, re.S)
            n = re.search(r'^name:\s*([a-z0-9][a-z0-9\-]*)\s*(?:#.*)?$', m.group(1), re.M) if m else None
            if n and n.group(1) == f[:-3]:
                found.append(n.group(1))
        p = os.path.join(d, 'README.md')
        if os.path.isfile(p):
            for line in open(p, encoding='utf-8', errors='replace'):
                if not line.startswith('| ') or line.startswith('| Name') or line.startswith('|---'):
                    continue
                cell = line.strip().strip('|').split('|')[0].strip().strip('`')
                if re.fullmatch(r'[a-z0-9][a-z0-9\-]*', cell):
                    found.append(cell)
    return {n: dict(group='installed copy', file='agents/%s.md' % n, status='', old_repo=None, old_file=None)
            for n in dict.fromkeys(found)}


def names(k4):
    """List of names from K4 agents/README.md: {name: dict(group, file, status, old_repo, old_file)}.
    0.2.6 (B2): an installed copy (agency-install.json) takes its names from its own agents/ (installed_names)."""
    if installed(k4):
        return installed_names(k4)
    p = os.path.join(k4, 'agents', 'README.md')
    out = {}
    if not os.path.isfile(p):
        return out
    for line in open(p, encoding='utf-8'):
        if not line.startswith('| ') or line.startswith('| Name') or line.startswith('|---'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 5 or not re.fullmatch(r'[a-z0-9][a-z0-9\-]*', cells[0]):
            continue
        old = re.findall(r'`([^`]+)`', cells[4])
        out[cells[0]] = dict(group=cells[1], file=cells[2], status=cells[3],
                             old_repo=old[0] if len(old) >= 2 else None, old_file=old[1] if len(old) >= 2 else None)
    return out


def repo_dir(repo_name, old_repos):
    """Find the local clone for a repo name ('archive_repo', 'legacy-rules-repo') among old_repos."""
    want = repo_name.lower().replace('_', '').replace('-', '')
    for d in old_repos:
        if os.path.basename(os.path.normpath(d)).lower().replace('_', '').replace('-', '') == want and os.path.isdir(d):
            return d
    return None


def old_role_file(agent, k4, old_repos):
    n = names(k4).get(agent)
    if not n or not n['old_repo'] or not n['old_file']:
        return None
    d = repo_dir(n['old_repo'], old_repos)
    if not d:
        return None
    p = os.path.join(d, 'betrieb', 'rollen', n['old_file'])
    return p if os.path.isfile(p) else None


def head_field(text, key, continued=False):
    """Value of the first line `<key>: <value>`. continued=True (0.2.7, finding ops/mail/tool-master/137): the indented
    lines directly below it (space or tab, no blank line between) belong to the value and are joined with one space, the
    way checks/message-header.py reads a wrapped header field; a blank line, a line that is not indented or the end ends it."""
    if not continued:
        m = re.search(r'^' + re.escape(key) + r':\s*(.*)$', text, re.M)
        return m.group(1).strip() if m else ''
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r'^' + re.escape(key) + r':[ \t]*(.*?)[ \t]*$', line)
        if not m:
            continue
        parts = [m.group(1)] if m.group(1) else []
        for nxt in lines[i + 1:]:
            if not nxt.strip() or nxt[0] not in ' \t':
                break
            parts.append(nxt.strip())
        return ' '.join(parts)
    return ''


# 0.1.2 (Rule_Keeper 108 S2): the head is read with the German field names of skills/mail/SKILL.md and with English
# ones, so that a message with „Type:“ instead of „Art:“ still counts as open. The first name found wins.
FIELDS = dict(kind=('Art', 'Type', 'Kind'), time=('Datum/Uhrzeit', 'Datum', 'Date/Time', 'Date'),
              answer_to=('Antwort auf', 'Reply to', 'In reply to', 'Answer to'), topic=('Thema', 'Subject', 'Topic'),
              sender=('Von', 'From'), to=('An', 'To'))


def field(head, name):
    for key in FIELDS[name]:
        v = head_field(head, key, continued=True)     # 0.2.7 (finding 137): wrapped values are read in full
        if v:
            return v
    return ''


def mailbox(agent, k4, old_repos):
    """(repo_dir, relative folder) of an agent's inbox. Until the go from the POSTFACH line of the old role file
    (rule-keeper -> post/regeln/); after the go K4 ops/mail/<agent>/. Not resolvable -> UsageError (never guessed)."""
    if after_go(k4):
        # 0.2.1: agents whose file lives in the work project repo (column "File" of agents/README.md) have their inbox
        # there (umzug.md 5a); all others in K4
        info = names(k4).get(agent)
        if info is None:
            raise UsageError('agent %r not in the list of names (K4 agents/README.md)' % agent)
        if 'Project_Repo' in info.get('file', ''):
            d = repo_dir('Project_Repo', old_repos)
            if not d:
                raise UsageError('after the go the inbox of %s is in Project_Repo ops/mail/ – give its clone in --old-repos'
                                 % agent)
            return d, os.path.join('ops', 'mail', agent)
        return k4, os.path.join('ops', 'mail', agent)
    return old_inbox(agent, k4, old_repos)


def old_inbox(agent, k4, old_repos):
    """(repo_dir, 'post/<folder>') from the POSTFACH line of the old role file – also after the go (mail migrate)."""
    rf = old_role_file(agent, k4, old_repos)
    if not rf:
        raise UsageError('no old role file found for agent %r (K4 agents/README.md, --old-repos)' % agent)
    line = head_field(open(rf, encoding='utf-8').read(), 'POSTFACH')
    m = re.search(r'([A-Za-z0-9_\-]+)/post/([A-Za-z0-9_\-]+)/', line)
    if not m:
        raise UsageError('agent %r has no inbox (POSTFACH: %s)' % (agent, line[:60]))
    d = repo_dir(m.group(1), old_repos)
    if not d:
        raise UsageError('clone of %s not given in --old-repos' % m.group(1))
    return d, os.path.join('post', m.group(2))


def id_matches_agent(instance, agent):
    """Role part of the ID, lowercased without '_' and '-', equals the agent name without '-' (Gotcha: name vs. ID)."""
    m = re.match(r'^(.+?)_(?:Lauf_\d{8}-\d{4,6}|\d+)$', instance)
    if not m:
        return False
    return m.group(1).lower().replace('_', '').replace('-', '') == agent.replace('-', '')


# ---------------------------------------------------------------- open mail (zaehlen.py 0.4)

QUIET = ('quittung', 'lieferung', 'information', 'antwort', 'übergabe', 'berichtigung', 'nachtrag',
         'werkzeug-erfahrung', 'info',
         'receipt', 'acknowledg', 'delivery', 'answer', 'reply', 'handover', 'correction', 'addendum', 'tool experience',
         'wish')
OPEN_KINDS = (('auftrag', 'auftrag'), ('anfrage', 'anfrage'), ('befund', 'befund'),
              ('order', 'auftrag'), ('request', 'anfrage'), ('question', 'anfrage'), ('finding', 'befund'))
REF = re.compile(r'(?<![A-Za-z_])([a-z0-9_\-]+)[/ ]+(\d{3})(?![0-9])((?:\s*(?:,|und|and|mit|bis|to|–|-)\s*\d{3}(?![0-9]))*)')


def kind(art):
    """auftrag | anfrage | befund (open until answered) or None; German and English kinds (Order, Request, Finding)."""
    s = (art or '').strip().lower()
    for word, k in OPEN_KINDS:
        if s.startswith(word):
            return k
    if s.startswith(QUIET):
        return None
    for word, k in OPEN_KINDS:
        if re.search(r'\b' + word + r'\b', s):
            return k
    return None


def references(s):
    """(folder, number) named in 'Antwort auf'/'Thema', with short numbers and ranges after '<folder>/<NNN>'."""
    out = set()
    for m in REF.finditer(s or ''):
        folder, n0, rest = m.group(1), int(m.group(2)), m.group(3)
        out.add((folder, '%03d' % n0))
        prev = n0
        for sep, n in re.findall(r'\s*(,|und|and|mit|bis|to|–|-)\s*(\d{3})', rest):
            n = int(n)
            if sep in ('bis', 'to', '–', '-') and prev < n <= prev + 20:
                out.update((folder, '%03d' % k) for k in range(prev, n + 1))
            else:
                out.add((folder, '%03d' % n))
            prev = n
    return out


def read_messages(mail_root):
    msgs = []
    if not os.path.isdir(mail_root):
        return msgs
    for folder in sorted(os.listdir(mail_root)):
        d = os.path.join(mail_root, folder)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            m = re.match(r'(\d{3})_.*\.md$', f)
            if not m:
                continue
            head = open(os.path.join(d, f), encoding='utf-8', errors='replace').read().split('```')[0]
            msgs.append(dict(folder=folder, number=m.group(1), file=f, kind_raw=field(head, 'kind'),
                             time=field(head, 'time'), answer_to=field(head, 'answer_to'), topic=field(head, 'topic'),
                             sender=field(head, 'sender'), to=field(head, 'to')))
    return msgs


def _norm(s):
    return (s or '').lower().replace('_', '').replace('-', '')


def sender_role(sender):
    """Role part of the 'Von:' value: 'Tool_Master_Lauf_20261125-130042 (Run 017)' -> 'toolmaster'."""
    tok = (sender or '').split()[0] if (sender or '').split() else ''
    m = re.match(r'^(.+?)_(?:Lauf_\d{8}-\d{4,6}|\d+)$', tok)
    return _norm(m.group(1) if m else tok)


def folder_owners(k4, old_repos):
    """{inbox folder name: agent}: the old folder in archive_repo/post (POSTFACH line) and, from the go, the agent's own folder in
    ops/mail/ (= its name) – both, so that „post/tool_master/064“ and „ops/mail/tool-master/064“ are the same message
    (0.2.2, Tool_Master ops/mail/secretary/118 B3)."""
    out = {}
    for agent in names(k4):
        out[agent] = agent
        try:
            out[os.path.basename(old_inbox(agent, k4, old_repos)[1])] = agent
        except UsageError:
            pass
    return out


BETREIBER_DESK = ('secretary', 'nysecretary')


def answered_by_owner(x, y, owners):
    """0.2: x closes y only if x comes from a party of y – the owner of y's inbox; y's own sender in the same inbox
    (since 0.2.6 only with y in „Antwort auf“ and replaces/withdraws in „Thema“; before: superseded "Nachtrag",
    "vollständig"); Secretary or project_secretary when y is addressed to the Betreiber (§5.6).
    A message of anyone else that names y (a Befund "008 ohne Antwort", a delivery that mentions an order it gave, a
    plan that lists orders of a run) does not close y. owners None -> 0.1 (every message closes)."""
    if owners is None:
        return True
    who = sender_role(x['sender'])
    if not who:
        return False
    if who in (_norm(y['folder']), _norm(owners.get(y['folder']))):
        return True
    if x['folder'] == y['folder'] and who == sender_role(y['sender']):
        # 0.2.6 (B1; finding ops/mail/tool-master/102, decision of tool-master in ops/mail/tool-builder/005 item 3): the
        # sender's own later message closes y only when it names y in „Antwort auf“ AND its „Thema“ says that it replaces or
        # withdraws y. A Nachtrag, a Berichtigung of single fields and a new Anfrage close nothing, also when they name y
        # (role-master/063 with 064, 068 with 069). Replaced 0.2.4: „closes if it is itself an order/request/finding or a
        # correction or withdrawal“.
        if REPLACES.search(x.get('topic') or '') and names_message(x.get('answer_to'), y, owners):
            return True
    return who in BETREIBER_DESK and 'betreiber' in (y.get('to') or '').lower()


REPLACES = re.compile(r'\b(replaces|replaced|withdraws|withdrawn|ersetzt|zurückgezogen)\b', re.I)


def names_message(text, y, owners=None):
    """True when text names message y – as <folder>/<NNN> (short numbers, ranges; old and new folder name) or its file name."""
    canon = (lambda f: owners.get(f, f)) if owners else (lambda f: f)
    refs = {(canon(f), n) for f, n in references(text or '')}
    return (canon(y['folder']), y['number']) in refs or y['file'][:-3] in (text or '')


def answered_map(msgs, owners=None):
    """{(folder, number): [closing messages]} – a message is closed by a later one of a party (answered_by_owner) that
    names it in 'Antwort auf' or 'Thema' (as <folder>/<NNN>, short numbers and ranges, or the file name)."""
    canon = (lambda f: owners.get(f, f)) if owners else (lambda f: f)
    answered = collections.defaultdict(list)
    for x in msgs:
        s = x['answer_to'] + ' ' + x['topic']
        refs = {(canon(f), n) for f, n in references(s)}
        for y in msgs:
            if y is x or not answered_by_owner(x, y, owners):
                continue
            if (canon(y['folder']), y['number']) in refs or y['file'][:-3] in s:
                answered[(y['folder'], y['number'])].append(x['folder'] + '/' + x['file'])
    return answered


def mail_roots(k4, old_repos):
    """0.2.3: after the go every ops/mail/ that can hold answers – K4 and the work project repo (if its clone is given)."""
    roots = [os.path.join(k4, 'ops', 'mail')]
    d = repo_dir('Project_Repo', old_repos)
    if d:
        roots.append(os.path.join(d, 'ops', 'mail'))
    return roots


def open_mail(mail_root, folder, since=None, owners=None, extra_roots=()):
    """Open messages of one inbox: kind Auftrag, Anfrage or Befund that no message of the inbox owner names in
    'Antwort auf' or 'Thema' (as <folder>/<NNN>, with short numbers and ranges, or with the file name)."""
    msgs = read_messages(mail_root)
    others = []
    for r in extra_roots:                      # answers that lie in another repo (e.g. to a work-project agent)
        if os.path.realpath(r) != os.path.realpath(mail_root):
            others += read_messages(r)
    answered = answered_map(msgs + others, owners)
    out = []
    for x in msgs:
        if x['folder'] != folder or not kind(x['kind_raw']) or answered[(x['folder'], x['number'])]:
            continue
        if since and (x['time'] or '')[:10] < since:
            continue
        x = dict(x, kind=kind(x['kind_raw']).capitalize())
        out.append(x)
    return out


# ---------------------------------------------------------------- git

def git(repo, *args, check=True):
    r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args), (r.stderr or r.stdout).strip()[:400]))
    return r


def on_branch_main(repo):
    r = git(repo, 'symbolic-ref', '--quiet', '--short', 'HEAD', check=False)
    return r.returncode == 0 and r.stdout.strip() == 'main'


def instance_line(commit_text_path):
    m = re.search(r'^Instanz:\s*(\S+)\s*$', open(commit_text_path, encoding='utf-8', errors='replace').read(), re.M)
    return m.group(1) if m else None


def own_unpushed(repo):
    r = git(repo, 'rev-list', 'origin/main..HEAD', check=False)
    return [c for c in r.stdout.split() if c]


def sync(repo):
    """fetch (never --depth) and put own unpushed commits on top of origin/main with --autostash. A conflict aborts the
    rebase and raises (nothing changed). Shallow clone with own commits: --unshallow first, else stop (Gotcha 2)."""
    git(repo, 'fetch', '-q', 'origin', 'main')
    if own_unpushed(repo) and git(repo, 'rev-parse', '--is-shallow-repository').stdout.strip() == 'true':
        if git(repo, 'fetch', '-q', '--unshallow', 'origin', 'main', check=False).returncode != 0:
            raise RuntimeError('shallow clone with own unpushed commits and --unshallow failed – stop, do not rebase')
    # 0.2.5 (ops/mail/tool-builder/001 item 2e; skill mail Gotcha 27, ops/mail/tool-master/087): an own unpushed merge
    # commit (e.g. a --no-ff merge with its Instanz: line) is kept with --rebase-merges instead of being linearised
    merges = git(repo, 'rev-list', '--merges', 'origin/main..HEAD', check=False).stdout.split()
    r = git(repo, 'rebase', '-q', '--autostash', *(['--rebase-merges'] if merges else []), 'origin/main', check=False)
    if r.returncode != 0:
        git(repo, 'rebase', '--abort', check=False)
        raise RuntimeError('rebase onto origin/main failed (conflict) – nothing changed: ' + (r.stderr or r.stdout).strip()[:300])


def on_server(repo, commits):
    git(repo, 'fetch', '-q', 'origin', 'main')
    for c in commits:
        if git(repo, 'merge-base', '--is-ancestor', c, 'origin/main', check=False).returncode != 0:
            return False
    return git(repo, 'diff', '--stat', 'HEAD', 'origin/main').stdout.strip() == ''


def dumps(d):
    return json.dumps(d, ensure_ascii=False)


def older_than(dt, hours):
    return dt is not None and now() - dt > timedelta(hours=hours)
