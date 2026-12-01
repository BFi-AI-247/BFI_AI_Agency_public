#!/usr/bin/env python3
"""Skill mail: send a message into another agent's inbox, commit own files safely, list open mail.

Maintainer: tool-master since 2026-11-25 (operator 21:36 „übergib an tool master“; K4 ops/mail/tool-master/081 item 1, agents/tool-master.md writes); before: secretary. Version 0.1, 2026-11-25, Secretary_1, built after skills/mail/SKILL.md 0.1 (Tool_Master) from
legacy-rules-repo secretary/council-run/post_senden.py 0.6 and push.py 0.1. Not in force before the go.

Version 0.2.7, 2026-11-26, Tool_Builder_Lauf_20261126-134346 (order ops/mail/tool-builder/007 item 1, build item B3): after
the go, send refuses a draft that checks/message-header.py would block – it calls that check's problems_of() on the filled
header and the file name, before anything is written; exit 2 with the check's lines.
Version 0.2.6, 2026-11-26, Tool_Builder_Lauf_20261126-092842 (order ops/mail/tool-builder/005 item 4, B2): without --k4,
a --repo that is an installed copy (agency-install.json) is also the source of names and inboxes; open mail rule B1 in
agencylib 0.2.6.
Version 0.2.5, 2026-11-26, Tool_Builder_Lauf_20261126-065307 (maintainer tool-builder): send builds the file name
von_<instance in lower case>_<--name> (ops/mail/tool-builder/001 item 2d).

  mail.py send   --repo <clone> --instance <ID> --to <agent> --name <topic> --draft <file> --commit-text <file>
                 [--signature "<line>" | --sign-args "<args>"] [--tries N] [--k4 <K4 clone>] [--old-repos a,b]
  mail.py commit --repo <clone> --instance <ID> --path <p> [--path <p> …] --commit-text <file> [--tries N]
  mail.py open   --repo <clone> --inbox <agent> [--since YYYY-MM-DD] [--format text|json] [--k4 …] [--old-repos …]

One line of JSON (send, commit); exit 0 only with "on_server": "ja", 1 not on the server, 2 wrong usage (nothing done).
"""
import argparse
import fcntl
import hashlib
import importlib.util
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agencylib as L  # noqa: E402
import migrate as M  # noqa: E402


def check_common(a):
    if not os.path.isfile(a.commit_text):
        raise L.UsageError('commit text file missing: ' + a.commit_text)
    inst = L.instance_line(a.commit_text)
    if not inst:
        raise L.UsageError('commit text has no line "Instanz: <ID>"')
    if inst != a.instance:
        raise L.UsageError('--instance %s differs from the commit text line "Instanz: %s"' % (a.instance, inst))
    if not L.on_branch_main(a.repo):
        raise L.UsageError('not on branch main (detached HEAD?) – fix: git -C %s checkout -B main origin/main' % a.repo)


class HeaderBlocked(L.UsageError):
    """0.2.7 (B3): the draft would be blocked by checks/message-header.py – exit 2, nothing written."""

    def __init__(self, check, lines):
        super().__init__('message-header would block this message – nothing written, nothing committed (check %s): %s'
                         % (check, '; '.join(lines)))
        self.lines = lines


def header_check(*roots):
    """0.2.7 (B3, order ops/mail/tool-builder/007 item 1): (path, module) of checks/message-header.py – the check of the
    first root that has one: the repo that receives the message (the check its run-all runs), then --k4, then the K4 clone
    (or installed copy) that holds this script. The check's own problems_of() is used, its rules are not copied (one rule
    set; maintainer integrity-keeper). No check found or not loadable -> RuntimeError (exit 1), nothing written."""
    for root in roots:
        p = os.path.join(root or '', 'checks', 'message-header.py')
        if root and os.path.isfile(p):
            keep = sys.dont_write_bytecode
            sys.dont_write_bytecode = True       # no checks/__pycache__/ in a folder of another writer (rule 5)
            try:
                spec = importlib.util.spec_from_file_location('agency_check_message_header', p)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            except Exception as e:  # noqa: BLE001
                raise RuntimeError('cannot load %s (%s) – nothing written' % (p, e))
            finally:
                sys.dont_write_bytecode = keep
            if not callable(getattr(mod, 'problems_of', None)):
                raise RuntimeError('%s has no problems_of() – nothing written' % p)
            return p, mod
    raise RuntimeError('checks/message-header.py not found in %s – nothing written' % ', '.join(r for r in roots if r))


def header_problems(check, path, text):
    """The lines checks/message-header.py would print for this message: '<inbox>/<file>: <problem>' (relative to the mail
    folder, as the check prints them). path: where the file would be written (its folder is the inbox)."""
    rel = os.path.join(os.path.basename(os.path.dirname(path)), os.path.basename(path))
    return ['%s: %s' % (rel, x) for x in check[1].problems_of(path, text)]


def numbers_in(folder_abs):
    return [int(f[:3]) for f in os.listdir(folder_abs) if re.match(r'\d{3}_.*\.md$', f)] if os.path.isdir(folder_abs) else []


def inbox_state(folder_abs, floor=0):
    """(next number, predecessor hash, predecessor file). floor: highest number of the old inbox in archive_repo/post – after the
    go the numbers go on from there, so that migrated messages and new ones form one sequence (Rule_Keeper 113)."""
    nums = sorted(f for f in os.listdir(folder_abs) if re.match(r'\d{3}_.*\.md$', f)) if os.path.isdir(folder_abs) else []
    if not nums:
        return floor + 1, '– (erste Nachricht)', None
    last = nums[-1]
    h = hashlib.sha256(open(os.path.join(folder_abs, last), 'rb').read()).hexdigest()
    if h == L.EMPTY_SHA:
        raise RuntimeError('predecessor hash is the hash of an empty file – stop (L-054): ' + last)
    return max(max(int(f[:3]) for f in nums), floor) + 1, 'sha256 ' + h, last


def fill(draft, nnn, vh, sig):
    """<NNN> and <ZEIT> (measured send time, Europe/Berlin) are replaced in the draft and in the signature line.
    The head line Datum/Uhrzeit with any placeholder (<DATUM>, <ZEIT>) or empty becomes '<time> (gemessen)' (0.1.1:
    with <ZEIT> the suffix was lost, Run 018)."""
    now = L.stamp()
    sig = sig.replace('<NNN>', nnn).replace('<ZEIT>', now)
    lines = draft.rstrip().split('\n')
    for i, ln in enumerate(lines):
        if ln.startswith('Datum/Uhrzeit:') and ('<' in ln or ln.strip() == 'Datum/Uhrzeit:'):
            lines[i] = 'Datum/Uhrzeit: %s (gemessen)' % now
            break
        if ln.strip() == '':
            break
    text = '\n'.join(lines)
    text = text.replace('<NNN>', nnn).replace('<ZEIT>', now).replace('sha256 <VORGAENGER-HASH>', '<VORGAENGER-HASH>', 1)
    text = text.replace('<VORGAENGER-HASH>', vh, 1)
    lines = text.split('\n')
    lines[-1] = lines[-1].replace('<SIGNATUR>', sig)
    return '\n'.join(lines) + '\n'


def signature(a):
    if a.signature:
        return a.signature
    if a.sign_args is None:
        raise RuntimeError('no signature: pass --signature "<line>" or --sign-args for skills/sign/scripts/sign.py')
    sign = os.path.join(a.k4, 'skills', 'sign', 'scripts', 'sign.py')
    if not os.path.isfile(sign):
        raise RuntimeError('skills/sign/scripts/sign.py not found – pass --signature')
    r = subprocess.run([sys.executable, '-I', sign] + shlex.split(a.sign_args), capture_output=True, text=True)
    line = (r.stdout.strip().split('\n') or [''])[0].strip()
    if r.returncode != 0 or not line:
        raise RuntimeError('sign.py gave no signature: ' + (r.stderr or r.stdout).strip()[:200])
    return line


def push_loop(repo, tries, before_push=None):
    """Push branch main; on refusal sync and try again (never force). before_push(attempt) may (re)create the commit
    and returns False when it had to undo it. Returns (pushed, attempts)."""
    for attempt in range(1, tries + 1):
        if before_push:
            before_push(attempt)
        if L.git(repo, 'push', '-q', 'origin', 'main', check=False).returncode == 0:
            return True, attempt
        L.sync(repo)
    return False, tries


def cmd_send(a):
    check_common(a)
    draft = open(a.draft, encoding='utf-8').read()
    go = L.after_go(a.k4)
    notes = []
    if go:
        # 0.2.1: no predecessor hash in ops/mail (ops/mail/README.md, operator 24.11.); a line from an old draft is dropped
        if re.search(r'^Vorgänger-Hash:.*$', draft, re.M):
            draft = re.sub(r'^Vorgänger-Hash:.*\n', '', draft, flags=re.M)
            notes.append('after the go: line "Vorgänger-Hash" left out (ops/mail/README.md)')
        if '<NNN>' not in draft:
            raise L.UsageError('draft needs "Nummer: <NNN>"')
    elif '<NNN>' not in draft or '<VORGAENGER-HASH>' not in draft:
        raise L.UsageError('draft needs "Nummer: <NNN>" and "Vorgänger-Hash: <VORGAENGER-HASH>"')
    if draft.rstrip().split('\n')[-1].strip() != '<SIGNATUR>':
        raise L.UsageError('the last line of the draft must be exactly <SIGNATUR>')
    if not re.fullmatch(r'[A-Za-z0-9_\-.]+', a.name):
        raise L.UsageError('--name with characters outside [A-Za-z0-9_-.]')
    # 0.2.5 (ops/mail/tool-builder/001 item 2d; skill mail Gotcha 26, ops/mail/tool-master/092): the file name is
    # von_<instance in lower case>_<topic>; --name is the topic. A --name that already carries this prefix is taken as it is.
    prefix = 'von_%s_' % a.instance.lower()
    if not a.name.startswith(prefix):
        notes.append('file name built as %s<--name> (Gotcha 26)' % prefix)
        a.name = prefix + a.name
    target_repo, rel_folder = L.mailbox(a.to, a.k4, a.old_repos)
    floor = 0
    if go:
        # 0.2.1: after the go the inbox lives in K4 (or the work project repo) – not in the clone named by --repo
        if os.path.realpath(target_repo) != os.path.realpath(a.repo):
            notes.append('after the go the inbox of %s is in %s – used that clone instead of --repo %s'
                         % (a.to, target_repo, a.repo))
            a.repo = target_repo
            check_common(a)
        try:
            od, orel = L.old_inbox(a.to, a.k4, a.old_repos)
            floor = max(numbers_in(os.path.join(od, orel)) or [0])
        except L.UsageError:
            pass
    folder_abs = os.path.join(a.repo, rel_folder)
    check = None
    if go:
        # 0.2.7 (B3): refuse what checks/message-header.py would block – before signature, lock, fetch or any file
        check = header_check(a.repo, a.k4, L.k4_root_default())
        nnn0 = '%03d' % inbox_state(folder_abs, floor)[0]
        path0 = os.path.join(folder_abs, '%s_%s.md' % (nnn0, a.name))
        lines = header_problems(check, path0, fill(draft, nnn0, '–', ''))
        if lines:
            raise HeaderBlocked(check[0], lines)
    sig = signature(a)  # before anything is written
    ct_template = open(a.commit_text, encoding='utf-8').read()
    lock = open('/tmp/agency-mail-%s.lock' % os.path.basename(rel_folder), 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    st = dict(created=None)
    try:
        def create(_attempt):
            if st['created']:
                nnn = st['created']['nummer']
                clash = [f for f in os.listdir(folder_abs) if f.startswith(nnn + '_') and f != st['created']['file']]
                if not clash:
                    return
                # someone else took the number: take back the own message commit (it is HEAD) and create it again
                L.git(a.repo, 'reset', '-q', '--soft', 'HEAD~1')
                L.git(a.repo, 'restore', '--staged', '--', st['created']['rel'], check=False)
                os.remove(os.path.join(a.repo, st['created']['rel']))
                st['created'] = None
            L.sync(a.repo)
            nr, vh, prev = inbox_state(folder_abs, floor)
            nnn = '%03d' % nr
            fname = '%s_%s.md' % (nnn, a.name)
            rel = os.path.join(rel_folder, fname)
            if os.path.exists(os.path.join(a.repo, rel)):
                raise RuntimeError('file exists already: ' + rel)
            text = fill(draft, nnn, vh, sig)
            if check:
                # 0.2.7 (B3): again with the number after sync – still before the file is written
                lines = header_problems(check, os.path.join(a.repo, rel), text)
                if lines:
                    raise HeaderBlocked(check[0], lines)
            os.makedirs(folder_abs, exist_ok=True)
            open(os.path.join(a.repo, rel), 'w', encoding='utf-8').write(text)
            ct = '/tmp/agency-mail-commit-%d.txt' % os.getpid()
            open(ct, 'w', encoding='utf-8').write(ct_template.replace('<NNN>', nnn))
            try:
                L.git(a.repo, 'add', '--', rel)
                L.git(a.repo, 'commit', '-q', '-F', ct, '--', rel)
            except Exception:
                L.git(a.repo, 'reset', '-q', '--', rel, check=False)
                os.remove(os.path.join(a.repo, rel))
                raise
            st['created'] = dict(nummer=nnn, file=fname, rel=rel, vorgaenger=prev, vorgaenger_hash=vh)
        pushed, attempts = push_loop(a.repo, a.tries, create)
        c = st['created']
        head = L.git(a.repo, 'rev-parse', '--short', 'HEAD').stdout.strip()
        ok = pushed and L.on_server(a.repo, [head])
        print(L.dumps(dict(datei=c['rel'], repo=a.repo, nummer=c['nummer'], vorgaenger=c['vorgaenger'],
                           vorgaenger_hash=c['vorgaenger_hash'], commit=head, commits=[head], versuche=attempts,
                           on_server='ja' if ok else 'nein', hinweise=notes)))
        return 0 if ok else 1
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)


def commit_paths(repo, instance, commit_text, paths, tries=5):
    """Stage exactly these paths (no caches), commit with the commit text, push with the loop; dict for the JSON line."""
    check_common(argparse.Namespace(repo=repo, instance=instance, commit_text=commit_text))
    L.sync(repo)
    # 0.1.1 (B1, Run 018): two exclude pathspecs together left a new file in a new folder unstaged -> add, then unstage
    L.git(repo, 'add', '--', *paths)
    L.git(repo, 'reset', '-q', '--', ':(glob)**/__pycache__/**', ':(glob)**/*.pyc', check=False)
    if L.git(repo, 'diff', '--cached', '--quiet', '--', *paths, check=False).returncode == 0:
        left = [x for x in L.git(repo, 'status', '--porcelain', '--', *paths).stdout.splitlines()
                if not re.search(r'(__pycache__/|\.pyc$)', x)]
        if left:
            raise RuntimeError('nothing staged but changes left in the given paths: %s' % '; '.join(left[:5]))
        return dict(commits=[], versuche=0, on_server='ja', hinweis='nothing to commit in the given paths')
    L.git(repo, 'commit', '-q', '-F', commit_text, '--', *paths)
    pushed, attempts = push_loop(repo, tries)
    head = L.git(repo, 'rev-parse', '--short', 'HEAD').stdout.strip()
    ok = pushed and L.on_server(repo, [head])
    return dict(commit=head, commits=[head], versuche=attempts, on_server='ja' if ok else 'nein')


def cmd_commit(a):
    if not (a.path or []):
        raise L.UsageError('commit needs at least one --path')
    res = commit_paths(a.repo, a.instance, a.commit_text, a.path, a.tries)
    print(L.dumps(res))
    return 0 if res.get('on_server') == 'ja' else 1


def cmd_open(a):
    repo_dir, rel_folder = L.mailbox(a.inbox, a.k4, a.old_repos)
    root = os.path.join(a.repo or repo_dir, os.path.dirname(rel_folder))
    extra = L.mail_roots(a.k4, a.old_repos) if L.after_go(a.k4) else ()
    msgs = L.open_mail(root, os.path.basename(rel_folder), a.since, owners=L.folder_owners(a.k4, a.old_repos), extra_roots=extra)
    if a.format == 'json':
        print(L.dumps(dict(inbox=rel_folder, open=msgs)))
    else:
        print('open mail %s · %d' % (rel_folder, len(msgs)))
        for m in msgs:
            print('  %s · %s · %s · %s · %s · %s/%s' % (m['number'], m['kind'], m['sender'], m['time'][:19], m['topic'][:70],
                                                       rel_folder, m['file']))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='mail.py')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('send', 'commit', 'open'):
        p = sub.add_parser(name)
        p.add_argument('--repo', required=(name != 'open'))
        p.add_argument('--k4')          # 0.2.6: default below – the installed copy given in --repo, else the K4 clone of this script
        p.add_argument('--old-repos', default=','.join(L.DEFAULT_OLD_REPOS))
        if name in ('send', 'commit'):
            p.add_argument('--instance', required=True)
            p.add_argument('--commit-text', required=True)
            p.add_argument('--tries', type=int, default=5)
        if name == 'send':
            p.add_argument('--to', required=True)
            p.add_argument('--name', required=True)
            p.add_argument('--draft', required=True)
            p.add_argument('--signature')
            p.add_argument('--sign-args')
        if name == 'commit':
            p.add_argument('--path', action='append')
        if name == 'open':
            p.add_argument('--inbox', required=True)
            p.add_argument('--since')
            p.add_argument('--format', choices=('text', 'json'), default='text')
    M.add_parser(sub)
    a = ap.parse_args(argv)
    a.old_repos = [os.path.abspath(x) for x in a.old_repos.split(',') if x]
    for k in ('repo', 'commit_text', 'draft', 'source', 'project_repo', 'k4'):
        if getattr(a, k, None):
            setattr(a, k, os.path.abspath(getattr(a, k)))
    if not getattr(a, 'k4', None):
        # 0.2.6 (B2, ops/mail/tool-master/103 item 2): in an installed copy the copy itself holds rules, names and inboxes
        a.k4 = a.repo if L.installed(getattr(a, 'repo', None)) else L.k4_root_default()
    try:
        if a.cmd == 'migrate':
            return M.cmd_migrate(a, commit_paths)
        return dict(send=cmd_send, commit=cmd_commit, open=cmd_open)[a.cmd](a)
    except L.UsageError as e:
        out = dict(fehler=str(e), on_server='nein')
        if getattr(e, 'lines', None):
            out['message_header'] = e.lines      # 0.2.7 (B3): the check's lines, one per problem
        print(L.dumps(out))
        return 2
    except Exception as e:  # noqa: BLE001 – one line of JSON, exit 1
        print(L.dumps(dict(fehler=str(e), on_server='nein')))
        return 1


if __name__ == '__main__':
    sys.exit(main())
