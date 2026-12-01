#!/usr/bin/env python3
"""Skill two-channel: write the public folder of the Two-Channel Format from skills/two-channel/references/.

Maintainer: zwei-kanal-format. Version 0.2, 2026-11-26, Zwei_Kanal_Format_Lauf_20261126-140938 (run AgencyRun-20261126-1342): the
switch --main (order ops/mail/zwei-kanal-format/010 item 2, Tool_Master-041; operator 26.11.2026 13:38 "3. Für das brauchen wir keinen
Nebenzweig.", chat Secretary_1, Nachrichtenzeit, nicht gemessen). Version 0.1, 2026-11-26, Zwei_Kanal_Format_Lauf_20261126-124258
(run AgencyRun-20261126-1233), built on order ops/mail/zwei-kanal-format/008 (Tool_Master_Lauf_20261126-091637, RUN-ID Tool_Master-031;
operator 26.11.2026 09:00: "1. Ja die öffentliche FAssung wird aus der neuen Fassung erzeugt.").

  publish.py --source <K4 clone> --target <legacy-rules-repo clone> [--rev <rev>] [--folder <path>] [--config <file>]
             [--dry-run] [--retire-old] [--main] [--spiegel <spiegel.py> [--beispiele <glob>]]

What it does
  1. Reads every *.md file of skills/two-channel/references/ at the git commit --rev (default HEAD) of the K4 clone – from the
     commit, never from the work tree.
  2. Makes the public text of each file: the edits of public-edits.json (next to the script, or --edits) are applied in order. An edit
     is {"find": text, "replace": text}; "find" must occur exactly once in the file, else the run stops (the source changed and the
     edits are stale). references/ itself carries no markers: one source, text unchanged; the public differences are in one file.
  3. Checks every public text (see "Stops" below). One finding stops the run: exit 1, nothing is written.
  4. Writes the texts, unchanged names, into <target>/<folder> (default kanon/Zwei-Kanal-Format, the entry of
     .github/oeffentlich.json with "von" = folder – the file is read, never changed), plus the file VERSION, one line:
     "Two-Channel Format <version> – generated from source commit <sha>". <sha> is the last commit that touched references/,
     so a K4 commit elsewhere changes nothing in the target.
  --dry-run   writes nothing (no file, no folder) and lists what would be new, changed, unchanged or stale.
  --retire-old  removes from the folder the seven files of version 1.3 that have German names (RETIRED below) after the new ones are
     written. Without it they stay and are listed as stale; nothing else is ever removed (rule 6).
  --main      allows writing when the target clone is on main or master (without it the script refuses, as in 0.1). A detached
     HEAD stays refused with or without --main. The switch only lifts the guard: no commit, no push; the public repo changes
     only when the operator merges the mirror's pull request (rule 7).
  --spiegel   runs the mirror tool of the public repo (werkzeug/spiegel.py, E-001 of ops/lessons/zwei-kanal-format.md) on a temporary
     copy of the generated folder before anything is written; a finding stops the run. --beispiele adds a glob (e.g.
     "example-*.md") to the "beispiele" of the entry in the temporary copy of the config – to try a change the operator has not
     made yet; the real config stays as it is.

Stops (exit 1, one line per finding "<file>:<line>: <kind> „<match>“"): a word of "verboten" of the config · a pattern of "intern_muster"
of the config · an internal path or name (INTERN below) · the name of an agent (agents/*.md of the source at --rev) · an edit that does
not find its text exactly once · a missing version heading in README.md · a mirror finding. (Lines are those of the public text.)
Exit codes: 0 done (also: nothing to change) · 1 a check stopped the run, nothing written · 2 wrong usage or unreadable source,
nothing written. Writing is refused (exit 2) when the target is on a detached HEAD, and when it is on main or master unless --main is given
(0.1: refused on main without a switch – REPLACED in 0.2); without --main a trial goes to a work branch. The operator approves
the new public text when he merges the mirror's pull request in the public repo (K4 AGENTS.md rule 7). No git commit, no push.
No clock is read: the output is the same under every TZ.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REFS = 'skills/two-channel/references'
DEFAULT_FOLDER = 'kanon/Zwei-Kanal-Format'
VERSION_FILE = 'VERSION'
# Files of version 1.3 (German names) that the eight files of 1.4 replace (README.md keeps its name and is overwritten).
RETIRED = ['auftrag-vorlage.md', 'readme-vorlage.md', 'testprotokoll-vorlage.md', 'konzept.md',
           'beispiel-auftrag.md', 'beispiel-readme.md', 'beispiel-testprotokoll.md']
# Internal paths and names that never belong into the public text (in addition to "verboten" and "intern_muster" of the config).
INTERN = [
    (r'\b(?:ops|agents|skills|checks|docs|adapters)/', 'internal path'),
    (r'archive_repo|\bkanon/|legacy-rules-repo|BFi-AI', 'internal name'),
    (r'\bK4\b|\bKanon\b', 'internal term'),
    (r'\b(?:AGENTS(?:\.draft)?|RATIONALE|CLAUDE|CHANGELOG)\.md\b', 'internal file'),
    (r'AgencyRun-|_Lauf_', 'internal run name'),
]
EDITS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'public-edits.json')
AGENT_SKIP = {'README', 'MODELS'}
TOOL_NAMES = {'zwei-kanal-format'}  # agent names that are also the public name of the tool


class Usage(Exception):
    """Wrong usage or unreadable input: exit 2, nothing written."""


def git(repo, *args, check=True):
    r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True)
    if check and r.returncode != 0:
        raise Usage('git %s in %s: %s' % (' '.join(args), repo, r.stderr.decode('utf-8', 'replace').strip()[:300]))
    return r


# ---------------------------------------------------------------- source: a git commit, never the work tree

def read_source(source, rev):
    """(commit, {name: text}, [agent names], last commit that touched references/)."""
    r = git(source, 'rev-parse', '--verify', '--quiet', rev + '^{commit}', check=False)
    if r.returncode != 0:
        raise Usage('--rev %r is not a commit in %s' % (rev, source))
    commit = r.stdout.decode().strip()

    def listing(path):
        out = git(source, 'ls-tree', '-r', '--name-only', '-z', commit, '--', path).stdout.decode('utf-8')
        return [p for p in out.split('\0') if p]

    texts = {}
    for p in listing(REFS):
        name = p[len(REFS) + 1:]
        if name.endswith('.md'):
            texts[name] = git(source, 'show', '%s:%s' % (commit, p)).stdout.decode('utf-8')
    if not texts:
        raise Usage('no *.md file under %s at %s' % (REFS, commit[:7]))
    agents = sorted(os.path.splitext(p[len('agents/'):])[0] for p in listing('agents')
                    if p.count('/') == 1 and p.endswith('.md') and os.path.splitext(p[len('agents/'):])[0] not in AGENT_SKIP)
    last = git(source, 'log', '-1', '--format=%H', commit, '--', REFS).stdout.decode().strip() or commit
    return commit, texts, agents, last


# ---------------------------------------------------------------- the public text

def load_edits(path):
    """{file name: [{"find": text, "replace": text}, …]} from the edits file; exit 2 when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        assert isinstance(data, dict) and all(isinstance(v, list) and all(
            isinstance(e, dict) and isinstance(e.get('find'), str) and isinstance(e.get('replace'), str) and e['find'] for e in v)
            for v in data.values())
    except (OSError, ValueError, AssertionError):
        raise Usage('cannot read the edits file %s (JSON {"<file>": [{"find": "...", "replace": "..."}]})' % path)
    return data


def public_text(name, text, edits):
    """(public text, [findings]): every edit of the file applied in order; its "find" must occur exactly once."""
    findings = []
    for n, e in enumerate(edits, 1):
        c = text.count(e['find'])
        if c != 1:
            findings.append('%s: edit %d (%r…) found %d times, must be once – the source changed, the edits file is stale' % (
                name, n, e['find'][:40], c))
            continue
        text = text.replace(e['find'], e['replace'])
    if edits:
        text = re.sub(r'[ \t]+\n', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
    return text, findings


# ---------------------------------------------------------------- checks on the public text

def agent_patterns(agents):
    pats = []
    for a in agents:
        if a in TOOL_NAMES:  # the agent shares its name with the public tool: only the instance form is internal
            pats.append((re.compile(r'(?<![A-Za-z])' + re.escape(a.title().replace('-', '_')) + r'_(?:\d|Lauf_)'), 'agent instance'))
        elif '-' in a:
            pats.append((re.compile(r'(?<![A-Za-z])' + r'[-_]'.join(map(re.escape, a.split('-'))) + r'(?![A-Za-z])', re.I), 'agent name'))
        else:
            pats.append((re.compile(r'(?<![A-Za-z])' + re.escape(a.capitalize()) + r'_(?:\d|Lauf_)'), 'agent instance'))
    return pats


def check_text(name, text, config, agents):
    pats = [(re.compile(r'(?<![\w])' + re.escape(w) + r'(?![\w])', re.I), 'forbidden word') for w in config.get('verboten', []) if w.strip()]
    pats += [(re.compile(m), 'internal pattern of the config') for m in config.get('intern_muster', [])]
    pats += [(re.compile(p), kind) for p, kind in INTERN]
    pats += agent_patterns(agents)
    findings = []
    for nr, line in enumerate(text.split('\n'), 1):
        for rx, kind in pats:
            m = rx.search(line)
            if m:
                findings.append('%s:%d: %s „%s“' % (name, nr, kind, m.group(0)))
    return findings


def mirror_check(spiegel, folder, files, config, entry, beispiele):
    """Run the mirror tool on a temporary copy of the generated folder; (exit code, output)."""
    with tempfile.TemporaryDirectory() as tmp:
        privat, oeff = os.path.join(tmp, 'privat'), os.path.join(tmp, 'oeffentlich')
        os.makedirs(os.path.join(privat, folder))
        os.makedirs(oeff)
        for name, data in files.items():
            with open(os.path.join(privat, folder, name), 'w', encoding='utf-8', newline='') as f:
                f.write(data)
        e = dict(entry)
        e['beispiele'] = list(entry.get('beispiele', [])) + list(beispiele)
        cfg = dict(config, eintraege=[e])
        cfg_path = os.path.join(tmp, 'oeffentlich.json')
        with open(cfg_path, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False)
        r = subprocess.run([sys.executable, '-I', spiegel, cfg_path, privat, oeff], capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr).strip()


# ---------------------------------------------------------------- target

def target_branch(target):
    r = git(target, 'rev-parse', '--abbrev-ref', 'HEAD', check=False)
    if r.returncode != 0:
        raise Usage('%s is not a git clone' % target)
    return r.stdout.decode().strip()


def read_text(path):
    try:
        with open(path, encoding='utf-8', newline='') as f:
            return f.read()
    except FileNotFoundError:
        return None


def run(args):
    source, target = os.path.abspath(args.source), os.path.abspath(args.target)
    cfg_path = args.config or os.path.join(target, '.github', 'oeffentlich.json')
    try:
        with open(cfg_path, encoding='utf-8') as f:
            config = json.load(f)
    except (OSError, ValueError) as e:
        raise Usage('cannot read the config %s: %s' % (cfg_path, e))
    entry = next((e for e in config.get('eintraege', []) if e.get('von') == args.folder), None)
    if entry is None:
        raise Usage('%s has no entry with "von": "%s" – this folder is not mirrored' % (cfg_path, args.folder))
    branch = target_branch(target)
    if not args.dry_run and branch == 'HEAD':
        raise Usage('the target is on a detached HEAD: check out a branch, or use --dry-run')
    if not args.dry_run and branch in ('main', 'master') and not args.main:
        raise Usage('the target is on %s: the trial goes to a work branch (rule 7); check out one, use --main to write on %s, or use --dry-run' % (branch, branch))

    edits = load_edits(args.edits)
    commit, texts, agents, last = read_source(source, args.rev)
    findings, files = [], {}
    for name in sorted(texts):
        text, f = public_text(name, texts[name], edits.get(name, []))
        findings += f
        files[name] = text
    m = re.search(r'^# Two-Channel Format (\d+\.\d+)\s*$', files.get('README.md', ''), re.M)
    if not m:
        findings.append('README.md:1: no heading "# Two-Channel Format <n>.<n>" – the version is unknown')
    else:
        files[VERSION_FILE] = 'Two-Channel Format %s – generated from source commit %s\n' % (m.group(1), last)
    for name in sorted(files):
        if name != VERSION_FILE:
            findings += check_text(name, files[name], config, agents)
    if args.spiegel and not findings:
        code, out = mirror_check(args.spiegel, args.folder, files, config, entry, args.beispiele)
        if code != 0:
            findings += ['mirror check: ' + ln.strip() for ln in out.splitlines() if ln.strip()]
    if findings:
        print('publish: STOPPED – %d finding(s), nothing written (source %s)' % (len(findings), commit[:7]))
        for f in findings:
            print('  ' + f)
        return 1

    dest = os.path.join(target, args.folder)
    plan = []  # (state, name)
    for name in sorted(files):
        old = read_text(os.path.join(dest, name))
        plan.append(('new' if old is None else 'unchanged' if old == files[name] else 'changed', name))
    present = sorted(os.listdir(dest)) if os.path.isdir(dest) else []
    stale = [n for n in present if n not in files and os.path.isfile(os.path.join(dest, n))]
    retire = [n for n in stale if n in RETIRED] if args.retire_old else []
    print('publish: source %s (references last changed in %s) -> %s/%s on branch %s%s' % (
        commit[:7], last[:7], target, args.folder, branch, ' (dry run, nothing written)' if args.dry_run else ''))
    for state, name in plan:
        print('  %-9s %s' % (state, name))
    for n in stale:
        print('  %-9s %s' % ('retired' if n in retire else 'stale', n) + ('' if n in retire else
              '  (version 1.3, replaced%s)' % ('' if n in RETIRED else ' by nothing – not in the list, left alone')))
    if not args.dry_run:
        os.makedirs(dest, exist_ok=True)
        for state, name in plan:
            if state != 'unchanged':
                with open(os.path.join(dest, name), 'w', encoding='utf-8', newline='') as f:
                    f.write(files[name])
        for n in retire:
            os.remove(os.path.join(dest, n))
    counts = {s: sum(1 for st, _ in plan if st == s) for s in ('new', 'changed', 'unchanged')}
    print('publish: %d new · %d changed · %d unchanged · %d stale%s' % (
        counts['new'], counts['changed'], counts['unchanged'], len(stale) - len(retire),
        (' · %d retired' % len(retire)) if retire else ''))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='publish.py', description=__doc__.split('\n')[0])
    ap.add_argument('--source', required=True, help='K4 clone (read at --rev, not the work tree)')
    ap.add_argument('--target', required=True, help='legacy-rules-repo clone, on a work branch')
    ap.add_argument('--rev', default='HEAD', help='commit of the source (default HEAD)')
    ap.add_argument('--folder', default=DEFAULT_FOLDER, help='public folder in the target (default %s)' % DEFAULT_FOLDER)
    ap.add_argument('--config', help='oeffentlich.json (default <target>/.github/oeffentlich.json; read only)')
    ap.add_argument('--edits', default=EDITS_FILE, help='public-edits.json: where the public text differs from references/ (default: next to this script)')
    ap.add_argument('--dry-run', action='store_true', help='write nothing, list what would change')
    ap.add_argument('--retire-old', action='store_true', help='remove the files of version 1.3 after writing the new ones')
    ap.add_argument('--main', action='store_true', help='allow writing when the target is on main or master (a detached HEAD stays refused)')
    ap.add_argument('--spiegel', help='werkzeug/spiegel.py of the public repo: run it on a temporary copy first')
    ap.add_argument('--beispiele', action='append', default=[], help='extra "beispiele" glob for the mirror check only (repeatable)')
    args = ap.parse_args(argv)
    try:
        return run(args)
    except Usage as e:
        print('publish: %s' % e, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
