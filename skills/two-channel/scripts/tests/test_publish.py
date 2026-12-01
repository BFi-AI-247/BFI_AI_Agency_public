"""Tests of skills/two-channel/scripts/publish.py (order ops/mail/zwei-kanal-format/008): the public folder from references/.

Run: TZ=UTC python3 -m pytest skills/two-channel/scripts/tests -q   (every test sets TZ=UTC itself).
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLISH = os.path.abspath(os.path.join(HERE, '..', 'publish.py'))
K4 = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
REFS = 'skills/two-channel/references'
FOLDER = 'kanon/Zwei-Kanal-Format'
CONFIG = {
    'ziel': 'x/public',
    'eintraege': [{'von': FOLDER, 'nach': 'zwei-kanal-format', 'ordner': ['.'], 'ohne': [], 'geschlossen': True,
                   'beispiele': ['beispiel-*.md']}],
    'verboten': ['Tool_Master', 'Strato'],
    'intern_muster': [r'\bL-\d{3}\b'],
}
SMALL = {
    'README.md': '# Two-Channel Format 9.9\n\nA public text.\n',
    'example-order.md': 'Example\n\n```text\nFROM: Editor_2\nTO: Build_1\n```\n',
}


def sh(*args, cwd=None):
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def make_repo(path, files, branch='main'):
    os.makedirs(path)
    sh('git', 'init', '-q', '-b', branch, path)
    for k, v in (('user.email', 't@t'), ('user.name', 't'), ('commit.gpgsign', 'false')):
        sh('git', 'config', k, v, cwd=path)
    write(path, files)
    sh('git', 'add', '-A', cwd=path)
    sh('git', 'commit', '-q', '-m', 'init', cwd=path)
    return path


def write(path, files):
    for rel, text in files.items():
        p = os.path.join(path, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)


def commit(repo, msg='change'):
    sh('git', 'add', '-A', cwd=repo)
    sh('git', 'commit', '-q', '-m', msg, cwd=repo)
    return sh('git', 'rev-parse', 'HEAD', cwd=repo)


def tree_state(path):
    out = {}
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d != '.git']
        for f in files:
            p = os.path.join(root, f)
            out[os.path.relpath(p, path)] = open(p, 'rb').read()
        for d in dirs:
            out[os.path.relpath(os.path.join(root, d), path) + '/'] = b''
    return out


def refs(files):
    return {'%s/%s' % (REFS, k): v for k, v in files.items()}


AGENTS = {'agents/tool-master.md': '---\nname: tool-master\n---\n', 'agents/role-master.md': '---\nname: role-master\n---\n',
          'agents/secretary.md': '---\nname: secretary\n---\n', 'agents/zwei-kanal-format.md': '---\nname: zwei-kanal-format\n---\n',
          'agents/README.md': '# agents\n'}


@pytest.fixture
def w(tmp_path, monkeypatch):
    monkeypatch.setenv('TZ', 'UTC')
    tmp = str(tmp_path)
    src = make_repo(os.path.join(tmp, 'k4'), dict(refs(SMALL), **AGENTS))
    tgt = make_repo(os.path.join(tmp, 'ds'), {'.github/oeffentlich.json': json.dumps(CONFIG), 'kanon/README.md': 'x\n'})
    sh('git', 'checkout', '-q', '-b', 'work', cwd=tgt)
    return dict(tmp=tmp, src=src, tgt=tgt)


def publish(w, *args, source=None, target=None):
    extra = [] if '--edits' in args else ['--edits', edits_file(w, {})]
    r = subprocess.run([sys.executable, '-I', PUBLISH, '--source', source or w['src'], '--target', target or w['tgt']] + extra + list(args),
                       capture_output=True, text=True, env=dict(os.environ, TZ='UTC'))
    return r.returncode, r.stdout, r.stderr


def folder(w):
    return os.path.join(w['tgt'], FOLDER)


def test_01_writes_the_files_and_the_version_line(w):
    code, out, err = publish(w)
    assert code == 0, out + err
    assert open(os.path.join(folder(w), 'README.md')).read() == SMALL['README.md']
    assert open(os.path.join(folder(w), 'example-order.md')).read() == SMALL['example-order.md']
    last = sh('git', 'log', '-1', '--format=%H', '--', REFS, cwd=w['src'])
    assert open(os.path.join(folder(w), 'VERSION')).read() == 'Two-Channel Format 9.9 – generated from source commit %s\n' % last
    assert '2 new' not in out and '3 new' in out


def test_02_second_run_changes_nothing_and_an_unrelated_k4_commit_neither(w):
    assert publish(w)[0] == 0
    write(w['src'], {'ops/state/x.md': 'other\n'})
    commit(w['src'])
    before = tree_state(w['tgt'])
    code, out, _ = publish(w)
    assert code == 0 and '0 new · 0 changed · 3 unchanged' in out
    assert tree_state(w['tgt']) == before


def test_03_internal_path_stops_the_run(w):
    write(w['src'], refs({'concept.md': 'Line one\nSee `ops/mail/x/001.md` for it.\n'}))
    commit(w['src'])
    before = tree_state(w['tgt'])
    code, out, _ = publish(w)
    assert code == 1
    assert 'concept.md:2: internal path „ops/'in out
    assert tree_state(w['tgt']) == before


def test_04_agent_name_stops_the_run(w):
    write(w['src'], refs({'concept.md': 'Ask role-master.\n', 'template-order.md': 'From Secretary_1 to us.\n'}))
    commit(w['src'])
    code, out, _ = publish(w)
    assert code == 1
    assert 'concept.md:1: agent name „role-master“' in out
    assert 'template-order.md:1: agent instance „Secretary_1“' in out
    assert not os.path.exists(folder(w))


def test_05_the_name_of_the_tool_is_not_an_agent_name(w):
    write(w['src'], refs({'concept.md': 'The Zwei-Kanal-Format is a tool.\n'}))
    commit(w['src'])
    assert publish(w)[0] == 0
    write(w['src'], refs({'concept.md': 'Written by Zwei_Kanal_Format_Lauf_20261126-064026.\n'}))
    commit(w['src'])
    code, out, _ = publish(w)
    assert code == 1 and 'agent instance' in out


def test_06_words_and_patterns_of_the_config_stop_the_run(w):
    write(w['src'], refs({'concept.md': 'Hosted at strato, see L-012.\n'}))
    commit(w['src'])
    code, out, _ = publish(w)
    assert code == 1
    assert 'forbidden word „strato“' in out and 'internal pattern of the config „L-012“' in out


def test_07_dry_run_writes_nothing(w):
    before = tree_state(w['tgt'])
    code, out, _ = publish(w, '--dry-run')
    assert code == 0 and 'dry run' in out and 'new       README.md' in out
    assert tree_state(w['tgt']) == before
    assert not os.path.exists(folder(w))


def test_08_reads_the_commit_not_the_work_tree(w):
    write(w['src'], refs({'README.md': '# Two-Channel Format 9.9\n\nSee ops/x here.\n'}))  # uncommitted
    code, out, _ = publish(w)
    assert code == 0, out
    assert open(os.path.join(folder(w), 'README.md')).read() == SMALL['README.md']


def test_09_rev_picks_an_older_commit(w):
    first = sh('git', 'rev-parse', 'HEAD', cwd=w['src'])
    write(w['src'], refs({'README.md': '# Two-Channel Format 9.10\n'}))
    commit(w['src'])
    code, out, _ = publish(w, '--rev', first)
    assert code == 0
    assert open(os.path.join(folder(w), 'README.md')).read() == SMALL['README.md']
    assert publish(w, '--rev', 'nonexistent')[0] == 2


def edits_file(w, data):
    p = os.path.join(w['tmp'], 'edits.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    return p


def test_10_edits_make_the_public_text(w):
    write(w['src'], refs({'README.md': '# Two-Channel Format 9.9\n\nKeep. Drop (ops/x). Keep too.\n\nWhole paragraph.\nline two\n\nEnd.\n'}))
    commit(w['src'])
    p = edits_file(w, {'README.md': [{'find': ' Drop (ops/x).', 'replace': ''},
                                     {'find': 'Whole paragraph.\nline two', 'replace': 'Public instead.'}]})
    code, out, _ = publish(w, '--edits', p)
    assert code == 0, out
    assert open(os.path.join(folder(w), 'README.md')).read() == '# Two-Channel Format 9.9\n\nKeep. Keep too.\n\nPublic instead.\n\nEnd.\n'


def test_11_an_edit_that_does_not_find_its_text_once_stops_the_run(w):
    write(w['src'], refs({'README.md': '# Two-Channel Format 9.9\n\nSame. Same.\n'}))
    commit(w['src'])
    for find, msg in (('Not there', 'found 0 times'), ('Same.', 'found 2 times')):
        code, out, _ = publish(w, '--edits', edits_file(w, {'README.md': [{'find': find, 'replace': 'x'}]}))
        assert code == 1 and msg in out
        assert not os.path.exists(folder(w))
    assert publish(w, '--edits', os.path.join(w['tmp'], 'missing.json'))[0] == 2


def test_12_refuses_to_write_on_main_but_lists_on_main(w):
    sh('git', 'checkout', '-q', 'main', cwd=w['tgt'])
    code, out, err = publish(w)
    assert code == 2 and 'work branch' in err
    assert not os.path.exists(folder(w))
    code, out, _ = publish(w, '--dry-run')
    assert code == 0 and 'on branch main' in out


def test_20_main_switch_allows_writing_on_main(w):
    sh('git', 'checkout', '-q', 'main', cwd=w['tgt'])
    code, out, err = publish(w, '--main')
    assert code == 0 and 'on branch main' in out, out + err
    assert sorted(os.listdir(folder(w))) == ['README.md', 'VERSION', 'example-order.md']
    # a second run with the switch changes nothing
    before = tree_state(w['tgt'])
    assert publish(w, '--main')[0] == 0
    assert tree_state(w['tgt']) == before
    # the switch changes nothing else: no commit, the config stays
    assert sh('git', 'rev-list', '--count', 'HEAD', cwd=w['tgt']) == '1'


def test_21_main_switch_does_not_allow_a_detached_head(w):
    sh('git', 'checkout', '-q', '--detach', 'main', cwd=w['tgt'])
    code, out, err = publish(w, '--main')
    assert code == 2 and 'detached HEAD' in err
    assert not os.path.exists(folder(w))
    code, out, err = publish(w)
    assert code == 2 and 'detached HEAD' in err
    assert publish(w, '--main', '--dry-run')[0] == 0


def test_22_without_the_switch_master_is_refused_too_and_the_switch_opens_it(w):
    sh('git', 'checkout', '-q', '-b', 'master', cwd=w['tgt'])
    code, out, err = publish(w)
    assert code == 2 and 'work branch' in err and '--main' in err
    assert not os.path.exists(folder(w))
    assert publish(w, '--main')[0] == 0 and os.path.isfile(os.path.join(folder(w), 'VERSION'))


def test_13_folder_not_in_the_config_is_refused(w):
    code, out, err = publish(w, '--folder', 'kanon/other')
    assert code == 2 and 'not mirrored' in err


def test_14_the_config_is_never_changed(w):
    cfg = os.path.join(w['tgt'], '.github', 'oeffentlich.json')
    before = open(cfg, 'rb').read()
    assert publish(w)[0] == 0
    assert open(cfg, 'rb').read() == before
    assert sh('git', 'status', '--short', '--', '.github', cwd=w['tgt']) == ''


def test_15_old_files_are_listed_and_removed_only_on_request(w):
    write(w['tgt'], {FOLDER + '/konzept.md': 'old\n', FOLDER + '/notes.txt': 'mine\n'})
    commit(w['tgt'])
    code, out, _ = publish(w)
    assert code == 0 and 'stale     konzept.md  (version 1.3, replaced)' in out and 'not in the list' in out
    assert os.path.exists(os.path.join(folder(w), 'konzept.md'))
    code, out, _ = publish(w, '--retire-old')
    assert code == 0 and 'retired   konzept.md' in out
    assert not os.path.exists(os.path.join(folder(w), 'konzept.md'))
    assert os.path.exists(os.path.join(folder(w), 'notes.txt'))


def test_16_no_version_heading_stops_the_run(w):
    write(w['src'], refs({'README.md': 'No heading here.\n'}))
    commit(w['src'])
    code, out, _ = publish(w)
    assert code == 1 and 'version is unknown' in out


def test_17_same_output_under_another_time_zone(w):
    assert publish(w)[0] == 0
    a = tree_state(w['tgt'])
    shutil.rmtree(folder(w))
    r = subprocess.run([sys.executable, '-I', PUBLISH, '--source', w['src'], '--target', w['tgt'], '--edits', edits_file(w, {})],
                       capture_output=True, text=True, env=dict(os.environ, TZ='Pacific/Auckland'))
    assert r.returncode == 0
    assert tree_state(w['tgt']) == a


def test_18_mirror_check_runs_first_and_stops_the_run(w, tmp_path):
    stub = str(tmp_path / 'spiegel.py')
    open(stub, 'w').write('import sys\nprint("NICHT veröffentlicht")\nprint("  zwei-kanal-format/README.md:1: Befund")\nsys.exit(1)\n')
    code, out, _ = publish(w, '--spiegel', stub)
    assert code == 1 and 'mirror check: zwei-kanal-format/README.md:1: Befund' in out
    assert not os.path.exists(folder(w))
    ok = str(tmp_path / 'ok.py')
    open(ok, 'w').write('print("Prüfung OK")\n')
    assert publish(w, '--spiegel', ok)[0] == 0


# ---- the real references of this repo (work tree copied into a temp repo): the examples produce the public files

@pytest.fixture
def real(tmp_path, monkeypatch):
    monkeypatch.setenv('TZ', 'UTC')
    tmp = str(tmp_path)
    files = {}
    refdir = os.path.join(K4, REFS)
    for n in os.listdir(refdir):
        files['%s/%s' % (REFS, n)] = open(os.path.join(refdir, n), encoding='utf-8').read()
    for n in os.listdir(os.path.join(K4, 'agents')):
        if n.endswith('.md'):
            files['agents/' + n] = '---\nname: x\n---\n'
    src = make_repo(os.path.join(tmp, 'k4'), files)
    tgt = make_repo(os.path.join(tmp, 'ds'), {'.github/oeffentlich.json': json.dumps(CONFIG)})
    sh('git', 'checkout', '-q', '-b', 'work', cwd=tgt)
    return dict(tmp=tmp, src=src, tgt=tgt)


def test_19_real_references_produce_the_public_folder(real):
    code, out, err = publish(real, '--edits', os.path.join(HERE, '..', 'public-edits.json'))
    assert code == 0, out + err
    names = sorted(os.listdir(folder(real)))
    assert names == ['README.md', 'VERSION', 'concept.md', 'example-guide.md', 'example-order.md', 'example-test-report.md',
                     'template-guide.md', 'template-order.md', 'template-test-report.md']
    for n in names:
        text = open(os.path.join(folder(real), n), encoding='utf-8').read()
        assert '<!-- internal' not in text and 'ops/' not in text and 'K4' not in text and 'Tool_Master' not in text, n
    # the examples stay word for word
    for n in ('example-guide.md', 'example-order.md', 'example-test-report.md', 'template-guide.md', 'template-order.md',
              'template-test-report.md'):
        assert open(os.path.join(folder(real), n), encoding='utf-8').read() == open(os.path.join(K4, REFS, n), encoding='utf-8').read()
    assert open(os.path.join(folder(real), 'VERSION')).read().startswith('Two-Channel Format 1.4 – generated from source commit ')
