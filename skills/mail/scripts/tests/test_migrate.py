"""Tests of mail.py migrate (Go day 4.2, G6)."""
import json
import os
import subprocess
import sys

from conftest import SCRIPTS, commit_text, make_repo, sh

MAIL = os.path.join(SCRIPTS, 'mail.py')
NOW = '2026-11-27 10:00:00'


def msg(folder_abs, name, kind, sender, date, topic='t', answer='–'):
    os.makedirs(folder_abs, exist_ok=True)
    open(os.path.join(folder_abs, name), 'w', encoding='utf-8').write(
        'Nummer: %s\nVon: %s\nArt: %s\nThema: %s\nDatum/Uhrzeit: %s CET (gemessen)\nAntwort auf: %s\n\nBody\n'
        % (name[:3], sender, kind, topic, date, answer))


def setup(w):
    p = os.path.join(w['c1'], 'post')
    tm, pm = os.path.join(p, 'tool_master'), os.path.join(p, 'project_agent_a')
    msg(tm, '052_von_s_auftrag.md', 'Auftrag', 'Secretary_1', '2026-11-25 10:00:00')            # open -> moves
    msg(tm, '053_von_s_info.md', 'Information', 'Secretary_1', '2026-11-25 11:00:00')          # quiet
    msg(tm, '054_von_s_alt.md', 'Auftrag', 'Secretary_1', '2026-11-01 11:00:00')               # older than 14 days
    msg(tm, '055_von_s_beantwortet.md', 'Anfrage', 'Secretary_1', '2026-11-25 12:00:00')       # answered below
    msg(os.path.join(p, 'secretary'), '001_von_tm_antwort.md', 'Antwort', 'Tool_Master_1', '2026-11-25 13:00:00',
        answer='post/tool_master/055')
    msg(pm, '001_von_ny_auftrag.md', 'Auftrag', 'project_secretary_1', '2026-11-26 09:00:00')     # project -> work repo
    msg(os.path.join(p, 'niemand'), '001_x.md', 'Auftrag', 'X_1', '2026-11-26 09:00:00')       # no agent
    open(os.path.join(w['c1'], 'betrieb/rollen/project-agent-a.md'), 'w').write(
        'ROLLE: x\nPOSTFACH:      owner/archive_repo/post/project_agent_a/\n')
    sh('git', 'add', '-A', cwd=w['c1'])
    sh('git', 'commit', '-qm', 'mail', cwd=w['c1'])
    _, project = make_repo(w['tmp'], 'Project_Repo', {'README.md': 'x\n'})
    return project


def run(w, project, *extra):
    r = subprocess.run([sys.executable, '-I', MAIL, 'migrate', '--source', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--project-repo', project, '--now', NOW, '--format', 'json'] + list(extra),
                       capture_output=True, text=True, env=dict(os.environ, TZ='UTC'))
    return r.returncode, json.loads(r.stdout.strip().split('\n')[-1])


def test_dry_run_selects_and_writes_nothing(world):
    w = world
    project = setup(w)
    code, out = run(w, project)
    assert code == 0 and out['trockenlauf'] == 'ja'
    k4 = [m['dst'] for m in out['moves_detail']['k4']]
    # 051 of the test world has no date line: the date of its commit counts (today)
    assert k4 == ['ops/mail/tool-master/051_von_x_auftrag.md', 'ops/mail/tool-master/052_von_s_auftrag.md',
                  'ops/mail/tool-master/053_von_s_info.md']
    assert [m['dst'] for m in out['moves_detail']['Project_Repo']] == ['ops/mail/project-agent-a/001_von_ny_auftrag.md']
    assert out['unmapped'] == {'niemand': 1, 'secretary': 1}      # no agent secretary in the test world
    assert not os.path.exists(os.path.join(w['k4'], 'ops', 'mail', 'tool-master'))
    code, out = run(w, project, '--kinds', 'open')
    assert [m['dst'] for m in out['moves_detail']['k4']] == ['ops/mail/tool-master/051_von_x_auftrag.md',
                                                              'ops/mail/tool-master/052_von_s_auftrag.md']


def test_apply_copies_unchanged_commits_and_is_idempotent(world, tmp_path):
    w = world
    project = setup(w)
    ct = commit_text(str(tmp_path / 'c.txt'), inst='Secretary_1', subject='Go-Tag 4.2: Post umgezogen')
    code, out = run(w, project, '--apply', '--instance', 'Secretary_1', '--commit-text', ct)
    assert code == 0 and out['on_server'] == 'ja' and out['results']['k4']['moved'] == 3
    src = open(os.path.join(w['c1'], 'post/tool_master/052_von_s_auftrag.md'), 'rb').read()
    assert open(os.path.join(w['k4'], 'ops/mail/tool-master/052_von_s_auftrag.md'), 'rb').read() == src
    assert os.path.isfile(os.path.join(project, 'ops/mail/project-agent-a/001_von_ny_auftrag.md'))
    lst = open(os.path.join(w['k4'], 'docs/secretary/umzug-post.md'), encoding='utf-8').read()
    assert 'publish: no' in lst and '## tool-master (3)' in lst and 'project-agent-a' not in lst and 'post/niemand' in lst
    assert 'Instanz: Secretary_1' in sh('git', 'log', '-1', '--format=%B', cwd=w['k4'])
    # second run: nothing new, files count as already there
    code, out = run(w, project)
    assert out['counted']['move'] == 0 and len(out['already']) == 4


def test_conflict_is_not_overwritten(world):
    w = world
    project = setup(w)
    d = os.path.join(w['k4'], 'ops/mail/tool-master')
    os.makedirs(d)
    open(os.path.join(d, '052_von_s_auftrag.md'), 'w').write('other\n')
    code, out = run(w, project)
    assert out['conflicts'] == ['ops/mail/tool-master/052_von_s_auftrag.md']


def test_apply_needs_instance_line(world, tmp_path):
    w = world
    project = setup(w)
    ct = commit_text(str(tmp_path / 'c.txt'), inst='Other_1')
    code, out = run(w, project, '--apply', '--instance', 'Secretary_1', '--commit-text', ct)
    assert code == 2


def test_answer_in_k4_after_go_closes_archive_message(world):
    """0.2.2 (Tool_Master 118 B4): an answer written after the go in K4 ops/mail closes the archive message – not moved."""
    w = world
    project = setup(w)
    d = os.path.join(w['k4'], 'ops', 'mail', 'secretary')
    os.makedirs(d)
    msg(d, '002_von_tm_lieferung.md', 'Lieferung', 'Tool_Master_Lauf_20261126-090000', '2026-11-26 09:30:00',
        answer='post/tool_master/052')                                   # short form with the old folder name
    code, out = run(w, project)
    k4 = [m['dst'] for m in out['moves_detail']['k4']]
    assert 'ops/mail/tool-master/052_von_s_auftrag.md' not in k4 and out['counted']['read_after_go'] == 1


def test_short_reference_closes_migrated_copy(world):
    """0.2.2 (Tool_Master 118 B3): „post/tool_master/064“ closes the copy in ops/mail/tool-master/064 (folder alias)."""
    import agencylib as L
    w = world
    root = os.path.join(w['tmp'], 'opsmail')
    msg(os.path.join(root, 'tool-master'), '064_von_s_auftrag.md', 'Auftrag', 'Secretary_1', '2026-11-25 13:00:00')
    msg(os.path.join(root, 'secretary'), '117_von_tm_lieferung.md', 'Lieferung', 'Tool_Master_Lauf_20261125-200639',
        '2026-11-25 20:20:00', answer='post/tool_master/064')
    owners = L.folder_owners(w['k4'], w['old'].split(','))
    assert owners['tool_master'] == 'tool-master' and owners['tool-master'] == 'tool-master'
    assert L.open_mail(root, 'tool-master', owners=owners) == []
