#!/usr/bin/env python3
"""Skill install: copy the rules and skills of the Agency (AGENTS.md, optionally RATIONALE.md, skills/**) from a commit of
K4 into another repo, with the version file agency-install.json; check without a model whether such a copy lies behind.

Maintainer: tool-builder. Version 0.1, 2026-11-26, Tool_Builder_Lauf_20261126-065307 (run AgencyRun-20261126-0625), built
after skills/install/SKILL.md 0.1 draft (Tool_Master_Lauf_20261126-064026; build order ops/mail/tool-builder/001 item 1).

  install.py apply --source <K4 clone> --target <repo clone> [--rev <rev>] [--with-rationale] [--include <path> …]
                   [--dry-run] [--instance <ID> --commit-text <file>] [--tries N]
  install.py check --source <K4 clone> --target <repo clone> [--rev <rev>]

One line of JSON. Exit codes: 0 done / copy equals the source · 1 conflict, not on the server, or (check) the copy differs
or is missing · 2 wrong usage, nothing done.

The files are read from the git commit (git ls-tree / git cat-file), never from the work tree. A target path is written
only if it does not exist, or if agency-install.json lists it and its current SHA-256 equals the listed one; every other
existing path is a conflict, and one conflict means nothing is written. Nothing is ever deleted (rule 6).
Commit and push in the target through commit_paths() of skills/mail/scripts/mail.py (no second git implementation).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'mail', 'scripts'))
import agencylib as L  # noqa: E402

VERSION_FILE = 'agency-install.json'
ALWAYS = ('AGENTS.md', 'skills')
EXCLUDE = re.compile(r'(^|/)__pycache__/|\.pyc$')


# ---------------------------------------------------------------- source (git commit only)

def git_bytes(repo, *args):
    r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args), r.stderr.decode('utf-8', 'replace').strip()[:300]))
    return r.stdout


def resolve(source, rev):
    r = L.git(source, 'rev-parse', '--verify', '--quiet', rev + '^{commit}', check=False)
    if r.returncode != 0:
        raise L.UsageError('--rev %r is not a commit in %s' % (rev, source))
    return r.stdout.strip()


def tree(source, commit, paths):
    """{path: (mode, blob)} of every tracked file under paths at commit, without __pycache__/ and *.pyc."""
    out = {}
    raw = git_bytes(source, 'ls-tree', '-r', '-z', '--full-tree', commit, '--', *paths).decode('utf-8')
    for entry in raw.split('\0'):
        if not entry:
            continue
        meta, path = entry.split('\t', 1)
        mode, typ, blob = meta.split()
        if typ != 'blob' or EXCLUDE.search(path):
            continue
        out[path] = (mode, blob)
    return out


def blob(source, sha):
    return git_bytes(source, 'cat-file', 'blob', sha)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with open(path, 'rb') as f:
        return sha256(f.read())


def source_name(source):
    r = L.git(source, 'remote', 'get-url', 'origin', check=False)
    url = r.stdout.strip()
    if r.returncode != 0 or not url:
        return '–'
    url = re.sub(r'\.git/?$', '', url.rstrip('/'))
    parts = re.split(r'[/:]', url)
    return '/'.join(parts[-2:]) if len(parts) >= 2 else url


def facts(source, commit):
    """commit_time, rules_version (line Version: of AGENTS.md), log_state (newest K-NNN of CHANGELOG.md) at the commit."""
    ct = int(L.git(source, 'log', '-1', '--format=%ct', commit).stdout.strip())
    agents = L.git(source, 'show', '%s:AGENTS.md' % commit, check=False).stdout
    log = L.git(source, 'show', '%s:CHANGELOG.md' % commit, check=False)
    ks = re.findall(r'^(K-\d{3})\b', log.stdout, re.M) if log.returncode == 0 else []
    return dict(commit_time=L.stamp(datetime.fromtimestamp(ct, L.BERLIN)),
                rules_version=L.head_field(agents, 'Version') or None,
                log_state=max(ks, key=lambda s: int(s[2:])) if ks else None)


def origin_main(source, commit):
    r = L.git(source, 'rev-parse', '--verify', '--quiet', 'origin/main', check=False)
    return (r.stdout.strip() == commit) if r.returncode == 0 else None


def wanted(source, commit, with_rationale, include, strict=True):
    paths = list(ALWAYS) + (['RATIONALE.md'] if with_rationale else [])
    files = tree(source, commit, paths)
    for p in include:
        got = tree(source, commit, [p])
        if not got and strict:
            raise L.UsageError('--include %s does not exist at %s' % (p, commit[:7]))
        files.update(got)
    files.pop(VERSION_FILE, None)
    return files


# ---------------------------------------------------------------- target

def read_version(target):
    p = os.path.join(target, VERSION_FILE)
    if not os.path.isfile(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def check_paths(source, target):
    for d, what in ((source, '--source'), (target, '--target')):
        if not os.path.isdir(d):
            raise L.UsageError('%s %s is not a folder' % (what, d))
    r = L.git(target, 'rev-parse', '--show-toplevel', check=False)
    if r.returncode != 0:
        raise L.UsageError('--target %s is not a git work tree' % target)
    s, t = os.path.realpath(source), os.path.realpath(target)
    if t == s or t.startswith(s + os.sep):
        raise L.UsageError('--target equals --source or lies inside it')
    if L.git(source, 'rev-parse', '--show-toplevel', check=False).returncode != 0:
        raise L.UsageError('--source %s is not a git clone' % source)


def norm_include(include):
    out = []
    for p in include or []:
        q = os.path.normpath(p).replace(os.sep, '/')
        if os.path.isabs(p) or q.startswith('..') or q in ('.', ''):
            raise L.UsageError('--include %r: a path inside the source repo is needed' % p)
        out.append(q)
    return out


def plan(target, files, prev, src_sha):
    """would_write, unchanged, conflicts per the overwrite rule."""
    prev_files = (prev or {}).get('files', {})
    write, unchanged, conflicts = [], [], []
    for path in sorted(files):
        tp = os.path.join(target, path)
        if not os.path.lexists(tp):
            write.append(path)
            continue
        if not os.path.isfile(tp) or os.path.islink(tp):
            conflicts.append(dict(path=path, reason='not brought by install'))
            continue
        cur = file_sha(tp)
        if path not in prev_files:
            conflicts.append(dict(path=path, reason='not brought by install'))
        elif cur != prev_files[path]:
            conflicts.append(dict(path=path, reason='changed in target'))
        elif cur == src_sha[path]:
            unchanged.append(path)
        else:
            write.append(path)
    return write, unchanged, conflicts


def removed(prev, files):
    if not prev:
        return []
    old = set(prev.get('files', {})) | set(prev.get('removed_in_source', []))
    return sorted(p for p in old if p not in files)


def cmd_apply(a):
    check_paths(a.source, a.target)
    include = norm_include(a.include)
    if bool(a.instance) != bool(a.commit_text):
        raise L.UsageError('--instance and --commit-text: both or none')
    if a.commit_text:
        if not os.path.isfile(a.commit_text):
            raise L.UsageError('commit text file missing: ' + a.commit_text)
        if L.instance_line(a.commit_text) != a.instance:
            raise L.UsageError('--instance %s differs from the commit text line "Instanz: %s"'
                               % (a.instance, L.instance_line(a.commit_text)))
        if not L.on_branch_main(a.target):
            raise L.UsageError('target not on branch main (detached HEAD?) – fix: git -C %s checkout -B main origin/main'
                               % a.target)
    commit = resolve(a.source, a.rev)
    files = wanted(a.source, commit, a.with_rationale, include)
    if 'AGENTS.md' not in files or not any(p.startswith('skills/') for p in files):
        raise L.UsageError('source has no AGENTS.md or no skills/ at %s' % commit[:7])
    if a.commit_text and not a.dry_run:
        L.sync(a.target)              # the overwrite rule is judged on the state of origin/main of the target
    prev = read_version(a.target)
    data = {p: blob(a.source, b) for p, (m, b) in files.items()}
    src_sha = {p: sha256(d) for p, d in data.items()}
    write, unchanged, conflicts = plan(a.target, files, prev, src_sha)
    rem = removed(prev, files)
    f = facts(a.source, commit)
    res = dict(source=source_name(a.source), commit=commit, commit_is_origin_main=origin_main(a.source, commit),
               rules_version=f['rules_version'], log_state=f['log_state'])
    version = dict(source=res['source'], commit=commit, commit_time=f['commit_time'], rules_version=f['rules_version'],
                   log_state=f['log_state'], installed=None, instance=a.instance or '–',
                   options=dict(with_rationale=bool(a.with_rationale), include=include),
                   files={p: src_sha[p] for p in sorted(files)}, removed_in_source=rem)
    same_version = bool(prev) and all(prev.get(k) == version[k] for k in
                                      ('source', 'commit', 'options', 'files', 'removed_in_source'))
    key = 'would_write' if a.dry_run else 'written'
    res.update({key: [] if conflicts else write, 'unchanged': unchanged, 'conflicts': conflicts, 'removed_in_source': rem})
    if conflicts:
        res.update(version_file='not written (conflict)', committed='nein' if a.commit_text else 'not asked', commits=[],
                   on_server='nein' if a.commit_text else 'not asked')
        print(L.dumps(res))
        return 1
    if a.dry_run:
        res.update(version_file='would stay' if same_version else 'would write', committed='not asked', commits=[],
                   on_server='not asked')
        print(L.dumps(res))
        return 0
    for p in write:
        tp = os.path.join(a.target, p)
        os.makedirs(os.path.dirname(tp) or a.target, exist_ok=True)
        with open(tp, 'wb') as fh:
            fh.write(data[p])
        os.chmod(tp, 0o755 if files[p][0] == '100755' else 0o644)
    if same_version and not write:
        res['version_file'] = 'unchanged'
        touched = []
    else:
        version['installed'] = L.stamp()
        with open(os.path.join(a.target, VERSION_FILE), 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(version, ensure_ascii=False, indent=2) + '\n')
        res['version_file'] = 'written'
        touched = write + [VERSION_FILE]
    if not a.commit_text:
        res.update(committed='not asked', commits=[], on_server='not asked')
        print(L.dumps(res))
        return 0
    if not touched:
        res.update(committed='nein', commits=[], on_server='ja' if L.on_server(a.target, []) else 'nein',
                   hinweis='nothing to commit')
        print(L.dumps(res))
        return 0 if res['on_server'] == 'ja' else 1
    import mail as MAIL  # noqa: E402 – commit_paths() is the function of mail.py commit
    c = MAIL.commit_paths(a.target, a.instance, a.commit_text, touched, a.tries)
    res.update(committed='ja' if c.get('commits') else 'nein', commits=c.get('commits', []), on_server=c.get('on_server'))
    if c.get('hinweis'):
        res['hinweis'] = c['hinweis']
    print(L.dumps(res))
    return 0 if res['on_server'] == 'ja' else 1


def cmd_check(a):
    check_paths(a.source, a.target)
    commit = resolve(a.source, a.rev)
    prev = read_version(a.target)
    res = dict(installed_commit=None, source_commit=commit)
    keys = ('changed_in_source', 'new_in_source', 'removed_in_source', 'changed_in_target', 'missing_in_target')
    if prev is None:
        res.update({k: [] for k in keys})
        res['hinweis'] = 'no %s in the target' % VERSION_FILE
        print(L.dumps(res))
        return 1
    opts = prev.get('options', {})
    files = wanted(a.source, commit, opts.get('with_rationale'), opts.get('include', []), strict=False)
    src_sha = {p: sha256(blob(a.source, b)) for p, (m, b) in files.items()}
    inst = prev.get('files', {})
    res['installed_commit'] = prev.get('commit')
    res['changed_in_source'] = sorted(p for p in inst if p in src_sha and src_sha[p] != inst[p])
    res['new_in_source'] = sorted(p for p in src_sha if p not in inst)
    res['removed_in_source'] = removed(prev, files)
    res['changed_in_target'], res['missing_in_target'] = [], []
    for p in sorted(inst):
        tp = os.path.join(a.target, p)
        if not os.path.isfile(tp):
            res['missing_in_target'].append(p)
        elif file_sha(tp) != inst[p]:
            res['changed_in_target'].append(p)
    print(L.dumps(res))
    return 1 if any(res[k] for k in keys) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='install.py')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('apply', 'check'):
        p = sub.add_parser(name)
        p.add_argument('--source', required=True)
        p.add_argument('--target', required=True)
        p.add_argument('--rev', default='HEAD')
        if name == 'apply':
            p.add_argument('--with-rationale', action='store_true')
            p.add_argument('--include', action='append', default=[])
            p.add_argument('--dry-run', action='store_true')
            p.add_argument('--instance')
            p.add_argument('--commit-text')
            p.add_argument('--tries', type=int, default=5)
    a = ap.parse_args(argv)
    a.source, a.target = os.path.abspath(a.source), os.path.abspath(a.target)
    if getattr(a, 'commit_text', None):
        a.commit_text = os.path.abspath(a.commit_text)
    try:
        return cmd_apply(a) if a.cmd == 'apply' else cmd_check(a)
    except L.UsageError as e:
        print(L.dumps(dict(fehler=str(e), on_server='nein')))
        return 2
    except Exception as e:  # noqa: BLE001 – one line of JSON, exit 1
        print(L.dumps(dict(fehler=str(e), on_server='nein')))
        return 1


if __name__ == '__main__':
    sys.exit(main())
