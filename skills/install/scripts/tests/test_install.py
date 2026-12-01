"""Tests of skills/install/scripts/install.py – the 12 cases of SKILL.md „Tests the script must pass“ (0.1 draft)."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'mail', 'scripts', 'tests')))
from conftest import make_repo, sh  # noqa: E402

INSTALL = os.path.abspath(os.path.join(HERE, '..', 'install.py'))
SOURCE_FILES = {
    'AGENTS.md': 'Kanon\n\nVersion: 4.1 (test)\n\nRule 1 – x.\n',
    'CHANGELOG.md': '# log\n\nK-001 · first\n',
    'RATIONALE.md': '# Warum\n',
    'CLAUDE.md': '# not copied\n',
    'agents/MODELS.md': '---\nfree: []\n---\n',
    'skills/alpha/SKILL.md': '# alpha\n',
    'skills/alpha/scripts/a.py': 'print("a")\n',
    'skills/alpha/scripts/__pycache__/x.pyc': 'compiled\n',
    'skills/beta/SKILL.md': '# beta\n',
    'skills/beta/scripts/b.py': 'print("b")\n',
}
COPIED = ['AGENTS.md', 'skills/alpha/SKILL.md', 'skills/alpha/scripts/a.py', 'skills/beta/SKILL.md',
          'skills/beta/scripts/b.py']


@pytest.fixture
def w(tmp_path, monkeypatch):
    monkeypatch.setenv('TZ', 'UTC')
    tmp = str(tmp_path)
    sb, src = make_repo(tmp, 'k4', SOURCE_FILES)
    tb, tgt = make_repo(tmp, 'target', {'README.md': '# target\n'})
    return dict(tmp=tmp, src=src, srcb=sb, tgt=tgt, tgtb=tb)


def run(w, cmd, *args, target=None, source=None):
    r = subprocess.run([sys.executable, '-I', INSTALL, cmd, '--source', source or w['src'], '--target', target or w['tgt']]
                       + list(args), capture_output=True, text=True, env=dict(os.environ, TZ='UTC'))
    assert r.stdout.strip(), r.stderr
    return r.returncode, json.loads(r.stdout.strip().split('\n')[-1])


def head(repo):
    return sh('git', 'rev-parse', 'HEAD', cwd=repo).strip()


def commit_all(repo, msg='change'):
    sh('git', 'add', '-A', cwd=repo)
    sh('git', 'commit', '-qm', msg, cwd=repo)
    sh('git', 'push', '-q', 'origin', 'main', cwd=repo)


def version(w):
    return json.load(open(os.path.join(w['tgt'], 'agency-install.json'), encoding='utf-8'))


def status(repo):
    return sh('git', 'status', '--porcelain', '--untracked-files=all', cwd=repo)


def test_01_dry_run_writes_nothing(w):
    code, r = run(w, 'apply', '--dry-run')
    assert code == 0 and r['would_write'] == COPIED and r['conflicts'] == [] and r['unchanged'] == []
    assert status(w['tgt']) == ''


def test_02_apply_into_empty_target(w):
    code, r = run(w, 'apply')
    assert code == 0 and r['written'] == COPIED and r['committed'] == 'not asked'
    for p in COPIED:
        assert open(os.path.join(w['tgt'], p), 'rb').read() == open(os.path.join(w['src'], p), 'rb').read()
    assert not os.path.exists(os.path.join(w['tgt'], 'skills/alpha/scripts/__pycache__'))
    assert not os.path.exists(os.path.join(w['tgt'], 'RATIONALE.md'))
    assert not os.path.exists(os.path.join(w['tgt'], 'CLAUDE.md'))
    v = version(w)
    assert v['commit'] == head(w['src']) and v['rules_version'] == '4.1 (test)' and v['log_state'] == 'K-001'
    assert sorted(v['files']) == COPIED and all(len(h) == 64 for h in v['files'].values())
    assert v['installed'].endswith(('CET', 'CEST')) and v['commit_time'].endswith(('CET', 'CEST'))  # TZ=UTC in the test
    assert v['options'] == dict(with_rationale=False, include=[]) and v['removed_in_source'] == []


def test_03_with_rationale(w):
    code, r = run(w, 'apply', '--with-rationale')
    assert code == 0 and 'RATIONALE.md' in r['written']
    assert os.path.isfile(os.path.join(w['tgt'], 'RATIONALE.md')) and version(w)['options']['with_rationale'] is True


def test_04_second_apply_changes_nothing(w):
    run(w, 'apply')
    before = open(os.path.join(w['tgt'], 'agency-install.json'), 'rb').read()
    code, r = run(w, 'apply')
    assert code == 0 and r['written'] == [] and r['unchanged'] == COPIED and r['version_file'] == 'unchanged'
    assert open(os.path.join(w['tgt'], 'agency-install.json'), 'rb').read() == before


def test_05_change_in_source_check_and_update(w):
    run(w, 'apply')
    old = head(w['src'])
    open(os.path.join(w['src'], 'skills/beta/scripts/b.py'), 'w').write('print("b2")\n')
    commit_all(w['src'])
    code, r = run(w, 'check')
    assert code == 1 and r['changed_in_source'] == ['skills/beta/scripts/b.py']
    assert r['installed_commit'] == old and r['source_commit'] == head(w['src'])
    code, r = run(w, 'apply')
    assert code == 0 and r['written'] == ['skills/beta/scripts/b.py']
    assert open(os.path.join(w['tgt'], 'skills/beta/scripts/b.py')).read() == 'print("b2")\n'
    code, r = run(w, 'check')
    assert code == 0 and r['installed_commit'] == r['source_commit']


def test_06_uncommitted_source_change_not_copied(w):
    open(os.path.join(w['src'], 'skills/alpha/SKILL.md'), 'w').write('# dirty\n')
    open(os.path.join(w['src'], 'skills/alpha/new.md'), 'w').write('untracked\n')
    code, r = run(w, 'apply')
    assert code == 0
    assert open(os.path.join(w['tgt'], 'skills/alpha/SKILL.md')).read() == '# alpha\n'
    assert not os.path.exists(os.path.join(w['tgt'], 'skills/alpha/new.md'))
    code, r = run(w, 'check')
    assert code == 0


def test_07_existing_file_not_brought_is_conflict(w):
    os.makedirs(os.path.join(w['tgt'], 'skills/x'))
    open(os.path.join(w['tgt'], 'skills/x/SKILL.md'), 'w').write('# theirs\n')
    open(os.path.join(w['tgt'], 'AGENTS.md'), 'w').write('# their own rules\n')
    commit_all(w['tgt'])
    code, r = run(w, 'apply')
    assert code == 1 and r['conflicts'] == [dict(path='AGENTS.md', reason='not brought by install')]
    assert r['written'] == [] and status(w['tgt']) == ''
    assert not os.path.exists(os.path.join(w['tgt'], 'agency-install.json'))
    # the case as SKILL.md names it: skills/x/SKILL.md that the source also has
    os.makedirs(os.path.join(w['src'], 'skills/x'))
    open(os.path.join(w['src'], 'skills/x/SKILL.md'), 'w').write('# ours\n')
    commit_all(w['src'])
    code, r = run(w, 'apply')
    assert code == 1 and dict(path='skills/x/SKILL.md', reason='not brought by install') in r['conflicts']
    assert open(os.path.join(w['tgt'], 'skills/x/SKILL.md')).read() == '# theirs\n' and status(w['tgt']) == ''


def test_08_edited_in_target(w):
    run(w, 'apply')
    p = os.path.join(w['tgt'], 'skills/alpha/SKILL.md')
    open(p, 'w').write('# edited in target\n')
    code, r = run(w, 'check')
    assert code == 1 and r['changed_in_target'] == ['skills/alpha/SKILL.md']
    open(os.path.join(w['src'], 'skills/beta/SKILL.md'), 'w').write('# beta 2\n')
    commit_all(w['src'])
    before = open(os.path.join(w['tgt'], 'agency-install.json'), 'rb').read()
    code, r = run(w, 'apply')
    assert code == 1 and r['conflicts'] == [dict(path='skills/alpha/SKILL.md', reason='changed in target')]
    assert r['written'] == [] and open(os.path.join(w['tgt'], 'skills/beta/SKILL.md')).read() == '# beta\n'
    assert open(p).read() == '# edited in target\n'
    assert open(os.path.join(w['tgt'], 'agency-install.json'), 'rb').read() == before


def test_09_removed_in_source_stays(w):
    run(w, 'apply')
    sh('git', 'rm', '-rq', 'skills/beta', cwd=w['src'])
    sh('git', 'commit', '-qm', 'remove beta', cwd=w['src'])
    code, r = run(w, 'apply')
    assert code == 0 and r['removed_in_source'] == ['skills/beta/SKILL.md', 'skills/beta/scripts/b.py']
    assert os.path.isfile(os.path.join(w['tgt'], 'skills/beta/scripts/b.py'))
    assert version(w)['removed_in_source'] == ['skills/beta/SKILL.md', 'skills/beta/scripts/b.py']
    code, r = run(w, 'check')
    assert code == 1 and r['removed_in_source'] == ['skills/beta/SKILL.md', 'skills/beta/scripts/b.py']


def test_10_wrong_target_and_missing_include(w):
    code, r = run(w, 'apply', target=w['src'])
    assert code == 2
    inside = os.path.join(w['src'], 'sub')
    os.makedirs(inside)
    code, r = run(w, 'apply', target=inside)
    assert code == 2
    code, r = run(w, 'apply', '--include', 'agents/NOPE.md')
    assert code == 2 and status(w['tgt']) == ''
    code, r = run(w, 'apply', '--include', 'agents/MODELS.md')      # an existing path is copied
    assert code == 0 and 'agents/MODELS.md' in r['written'] and version(w)['options']['include'] == ['agents/MODELS.md']


def write_ct(w, inst):
    p = os.path.join(w['tmp'], 'ct.txt')
    open(p, 'w', encoding='utf-8').write('install: agency copy\n\nInstanz: %s\n' % inst)
    return p


def test_11_commit_text_and_instance(w):
    code, r = run(w, 'apply', '--instance', 'Tool_Master_1', '--commit-text', write_ct(w, 'Tool_Master_2'))
    assert code == 2 and status(w['tgt']) == ''
    code, r = run(w, 'apply', '--instance', 'Tool_Master_1')
    assert code == 2
    before = int(sh('git', '--git-dir', w['tgtb'], 'rev-list', '--count', 'main').strip())
    code, r = run(w, 'apply', '--instance', 'Tool_Master_1', '--commit-text', write_ct(w, 'Tool_Master_1'))
    assert code == 0 and r['on_server'] == 'ja' and r['committed'] == 'ja' and len(r['commits']) == 1
    after = int(sh('git', '--git-dir', w['tgtb'], 'rev-list', '--count', 'main').strip())
    assert after == before + 1
    files = sh('git', '--git-dir', w['tgtb'], 'show', '--name-only', '--format=%B', 'main')
    assert 'Instanz: Tool_Master_1' in files and 'agency-install.json' in files and 'skills/beta/scripts/b.py' in files
    assert version(w)['instance'] == 'Tool_Master_1' and status(w['tgt']) == ''


def test_12_check_without_version_file(w):
    code, r = run(w, 'check')
    assert code == 1 and r['installed_commit'] is None and r['source_commit'] == head(w['src'])
