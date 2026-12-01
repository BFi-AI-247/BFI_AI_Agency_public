"""Tests of skills/mail/scripts/mail.py – the cases of references/build.md "Tests the script must pass" (until SKILL.md 0.3.2: SKILL.md)."""
import json
import os
import subprocess
import sys
import threading

from conftest import SCRIPTS, commit_text, draft, sh

MAIL = os.path.join(SCRIPTS, 'mail.py')


def send(w, d, ct, to='tool-master', name='von_test_1_t', inst='Test_1', extra=()):
    r = subprocess.run([sys.executable, '-I', MAIL, 'send', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--instance', inst, '--to', to, '--name', name, '--draft', d, '--commit-text', ct,
                        '--signature', 'Test_1 · #001 · K0 · sig'] + list(extra), capture_output=True, text=True,
                       env=dict(os.environ, TZ='UTC'))
    return r.returncode, json.loads(r.stdout.strip().split('\n')[-1])


def test_send_numbers_hash_and_placeholders(world, tmp_path):
    w = world
    d = draft(str(tmp_path / 'd.md'), body='Body <X> and own number <NNN>\nDATUM: <ZEIT>\n')
    open(d, 'a').close()
    txt = open(d).read().replace('Vorgänger-Hash: <VORGAENGER-HASH>', 'Vorgänger-Hash: sha256 <VORGAENGER-HASH>')
    open(d, 'w').write(txt)
    code, out = send(w, d, commit_text(str(tmp_path / 'c.txt')))
    assert code == 0 and out['on_server'] == 'ja' and out['nummer'] == '052'
    f = open(os.path.join(w['c1'], out['datei']), encoding='utf-8').read()
    assert f.count('sha256') == 1 and 'Body <X> and own number 052' in f
    assert f.rstrip().endswith('Test_1 · #001 · K0 · sig')
    assert '<ZEIT>' not in f and 'DATUM: 20' in f
    assert 'Datum/Uhrzeit: 20' in f and ('CET' in f or 'CEST' in f)            # Europe/Berlin although TZ=UTC
    subj = sh('git', 'log', '-1', '--format=%s', cwd=w['c1'])
    assert subj.strip() == 'post/tool_master 052: t'


def test_signature_placeholders(world, tmp_path):
    w = world
    r = subprocess.run([sys.executable, '-I', MAIL, 'send', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--instance', 'Test_1', '--to', 'tool-master', '--name', 's', '--draft', draft(str(tmp_path / 'd.md')),
                        '--commit-text', commit_text(str(tmp_path / 'c.txt')), '--signature', 'Test_1 · #<NNN> · K0 · <ZEIT>'],
                       capture_output=True, text=True)
    out = json.loads(r.stdout.strip().split('\n')[-1])
    last = open(os.path.join(w['c1'], out['datei']), encoding='utf-8').read().rstrip().split('\n')[-1]
    assert last.startswith('Test_1 · #052 · K0 · 20') and '<' not in last


def test_two_parallel_sends(world, tmp_path):
    w = world
    # a second clone so that the two processes do not share a work tree
    c2 = os.path.join(w['tmp'], 'second', 'archive_repo')  # same folder name, so the repo name resolves
    sh('git', 'clone', '-q', w['c1b'], c2)
    for k, v in (('user.email', 't@t'), ('user.name', 't')):
        sh('git', 'config', k, v, cwd=c2)
    res = {}

    def run(repo, key):
        r = subprocess.run([sys.executable, '-I', MAIL, 'send', '--repo', repo, '--k4', w['k4'], '--old-repos',
                            '%s,%s' % (repo, w['ds']), '--instance', 'Test_1', '--to', 'tool-master', '--name', 'p' + key,
                            '--draft', draft(str(tmp_path / ('d%s.md' % key))), '--commit-text',
                            commit_text(str(tmp_path / ('c%s.txt' % key))), '--signature', 's'],
                           capture_output=True, text=True)
        res[key] = json.loads(r.stdout.strip().split('\n')[-1])

    t = [threading.Thread(target=run, args=(w['c1'], 'a')), threading.Thread(target=run, args=(c2, 'b'))]
    [x.start() for x in t]
    [x.join() for x in t]
    nums = sorted(r['nummer'] for r in res.values())
    assert nums == ['052', '053'] and all(r['on_server'] == 'ja' for r in res.values())
    sh('git', 'pull', '-q', 'origin', 'main', cwd=w['c1'])
    import hashlib
    f52 = [f for f in os.listdir(os.path.join(w['c1'], 'post/tool_master')) if f.startswith('052_')][0]
    f53 = [f for f in os.listdir(os.path.join(w['c1'], 'post/tool_master')) if f.startswith('053_')][0]
    h = hashlib.sha256(open(os.path.join(w['c1'], 'post/tool_master', f52), 'rb').read()).hexdigest()
    assert ('sha256 ' + h) in open(os.path.join(w['c1'], 'post/tool_master', f53), encoding='utf-8').read()


def test_push_refused_twice(world, tmp_path):
    w = world
    hook = os.path.join(w['c1b'], 'hooks', 'pre-receive')
    cnt = os.path.join(w['tmp'], 'cnt')
    open(hook, 'w').write('#!/bin/sh\nn=$(cat %s 2>/dev/null || echo 0); n=$((n+1)); echo $n > %s\n'
                          '[ $n -le 2 ] && exit 1\nexit 0\n' % (cnt, cnt))
    os.chmod(hook, 0o755)
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')))
    assert code == 0 and out['versuche'] == 3 and out['on_server'] == 'ja'


def test_number_taken_between_fetch_and_push(world, tmp_path, monkeypatch):
    w = world
    import agencylib as L
    import mail as M
    other = os.path.join(w['tmp'], 'other')
    sh('git', 'clone', '-q', w['c1b'], other)
    for k, v in (('user.email', 'o@o'), ('user.name', 'o')):
        sh('git', 'config', k, v, cwd=other)
    real = L.git
    state = {'done': False}

    def git(repo, *args, check=True):
        if args[:1] == ('push',) and not state['done']:
            state['done'] = True
            p = os.path.join(other, 'post/tool_master/052_von_other.md')
            open(p, 'w').write('Nummer: 052\nArt: Information\n')
            sh('git', 'add', '-A', cwd=other)
            sh('git', 'commit', '-q', '-m', 'other 052', cwd=other)
            sh('git', 'push', '-q', 'origin', 'main', cwd=other)
        return real(repo, *args, check=check)
    monkeypatch.setattr(L, 'git', git)
    code = M.main(['send', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'], '--instance', 'Test_1',
                   '--to', 'tool-master', '--name', 'mine', '--draft', draft(str(tmp_path / 'd.md')),
                   '--commit-text', commit_text(str(tmp_path / 'c.txt')), '--signature', 's'])
    assert code == 0
    files = sorted(os.listdir(os.path.join(w['c1'], 'post/tool_master')))
    # 0.2.5 (item 2d): --name mine becomes von_test_1_mine
    assert '052_von_other.md' in files and '053_von_test_1_mine.md' in files and '052_von_test_1_mine.md' not in files


def test_instance_line_required(world, tmp_path):
    w = world
    ct = str(tmp_path / 'c.txt')
    open(ct, 'w').write('subject\n\nno line\n')
    code, out = send(w, draft(str(tmp_path / 'd.md')), ct)
    assert code == 2
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c2.txt'), inst='Other_1'))
    assert code == 2


def test_detached_head_and_unstaged_change(world, tmp_path):
    w = world
    sh('git', 'checkout', '-q', '--detach', cwd=w['c1'])
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')))
    assert code == 2 and 'checkout -B main' in out['fehler']
    sh('git', 'checkout', '-q', 'main', cwd=w['c1'])
    p = os.path.join(w['c1'], 'betrieb/rollen/token-meter.md')
    open(p, 'a').write('unstaged change\n')
    code, out = send(w, draft(str(tmp_path / 'd2.md')), commit_text(str(tmp_path / 'c2.txt')))
    assert code == 0 and 'unstaged change' in open(p).read()
    assert 'token-meter.md' in sh('git', 'status', '--short', cwd=w['c1'])


def test_rule_keeper_until_go(world, tmp_path):
    w = world
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')), to='rule-keeper')
    assert code == 0 and out['datei'].startswith('post/regeln/') and out['nummer'] == '001'


def test_runner_has_no_inbox(world, tmp_path):
    code, out = send(world, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')), to='runner')
    assert code == 2


def test_commit_own_files(world, tmp_path):
    w = world
    p = os.path.join(w['c1'], 'betrieb/rollen/token-meter.md')
    open(p, 'a').write('x\n')
    other = os.path.join(w['c1'], 'betrieb/rollen/project-agent-a.md')
    open(other, 'a').write('not mine\n')
    r = subprocess.run([sys.executable, '-I', MAIL, 'commit', '--repo', w['c1'], '--instance', 'Test_1', '--path',
                        'betrieb/rollen/token-meter.md', '--commit-text', commit_text(str(tmp_path / 'c.txt'))],
                       capture_output=True, text=True)
    out = json.loads(r.stdout.strip().split('\n')[-1])
    assert r.returncode == 0 and out['on_server'] == 'ja'
    assert 'project-agent-a.md' in sh('git', 'status', '--short', cwd=w['c1'])


def test_open_lists_only_open(world):
    w = world
    d = os.path.join(w['c1'], 'post')
    os.makedirs(os.path.join(d, 'secretary'), exist_ok=True)
    open(os.path.join(d, 'tool_master', '052_von_y_befund.md'), 'w').write('Nummer: 052\nArt: Befund\nThema: b\n')
    open(os.path.join(d, 'tool_master', '053_von_y_review.md'), 'w').write('Nummer: 053\nArt: Review mit Auftrag\nThema: r\n')
    open(os.path.join(d, 'secretary', '001_von_tm_lieferung.md'), 'w').write(
        'Nummer: 001\nVon: Tool_Master_Lauf_20261125-130042\nArt: Lieferung\nAntwort auf: post/tool_master/051, 053\nThema: l\n')
    r = subprocess.run([sys.executable, '-I', MAIL, 'open', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--inbox', 'tool-master', '--format', 'json'], capture_output=True, text=True)
    out = json.loads(r.stdout)
    assert [m['number'] for m in out['open']] == ['052']


def test_only_a_party_closes(world):
    """0.2: a Befund "052 ohne Antwort" or a delivery of another agent that names an order does not close it; the
    sender's own follow-up in the same inbox does (superseded); Secretary closes what is addressed to the Betreiber."""
    w = world
    d = os.path.join(w['c1'], 'post')
    tm = os.path.join(d, 'tool_master')
    os.makedirs(os.path.join(d, 'secretary'), exist_ok=True)
    open(os.path.join(tm, '052_a.md'), 'w').write('Nummer: 052\nVon: Secretary_1\nArt: Auftrag\nThema: build x\n')
    open(os.path.join(tm, '053_b.md'), 'w').write('Nummer: 053\nVon: Integrity_Keeper_2\nArt: Befund\n'
                                                  'Thema: Auftrag tool_master/052 ohne Quittung\n')
    open(os.path.join(d, 'secretary', '001_c.md'), 'w').write('Nummer: 001\nVon: Token_Meter_1\nArt: Lieferung\n'
                                                              'Thema: mentions tool_master/051 and 052\n')
    open(os.path.join(tm, '054_d.md'), 'w').write('Nummer: 054\nVon: Rule_Keeper_1\nArt: Anfrage\nThema: first\n')
    open(os.path.join(tm, '055_e.md'), 'w').write('Nummer: 055\nVon: Rule_Keeper_1\nArt: Anfrage\n'
                                                  'Antwort auf: tool_master/054\n'   # 0.2.6 (B1): replaces needs „Antwort auf“
                                                  'Thema: complete, replaces tool_master/054\n')
    open(os.path.join(tm, '056_f.md'), 'w').write('Nummer: 056\nVon: Tool_Master_Lauf_20261125-130042\nAn: Betreiber\n'
                                                  'Art: Anfrage\nThema: decide y\n')
    open(os.path.join(tm, '057_g.md'), 'w').write('Nummer: 057\nVon: Secretary_1\nArt: Antwort\n'
                                                  'Antwort auf: tool_master/056\nThema: Betreiber decided\n')
    r = subprocess.run([sys.executable, '-I', MAIL, 'open', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--inbox', 'tool-master', '--format', 'json'], capture_output=True, text=True)
    nums = [m['number'] for m in json.loads(r.stdout)['open']]
    assert nums == ['051', '052', '053', '055'], nums


def test_commit_new_file_in_new_folder(world, tmp_path):
    """B1 (Run 018): a first file in a new folder below a tracked folder must be committed, not 'nothing to commit'."""
    w = world
    p = os.path.join(w['c1'], 'betrieb', 'neu', 'tief', 'a.md')
    os.makedirs(os.path.dirname(p))
    open(p, 'w').write('x\n')
    os.makedirs(os.path.join(w['c1'], 'betrieb', 'neu', '__pycache__'))
    open(os.path.join(w['c1'], 'betrieb', 'neu', '__pycache__', 'x.pyc'), 'wb').write(b'\0')
    r = subprocess.run([sys.executable, '-I', MAIL, 'commit', '--repo', w['c1'], '--instance', 'Test_1', '--path', 'betrieb',
                        '--commit-text', commit_text(str(tmp_path / 'c.txt'))], capture_output=True, text=True)
    out = json.loads(r.stdout.strip().split('\n')[-1])
    assert r.returncode == 0 and len(out['commits']) == 1 and out['on_server'] == 'ja'
    files = sh('git', 'show', '--name-only', '--format=', 'HEAD', cwd=w['c1'])
    assert 'betrieb/neu/tief/a.md' in files and '.pyc' not in files


def test_head_time_with_zeit_keeps_gemessen(world, tmp_path):
    """Run 018: 'Datum/Uhrzeit: <ZEIT>' lost the suffix '(gemessen)'."""
    w = world
    d = str(tmp_path / 'd.md')
    draft(d)
    txt = open(d).read().replace('Datum/Uhrzeit: <DATUM>', 'Datum/Uhrzeit: <ZEIT>')
    open(d, 'w').write(txt)
    code, out = send(w, d, commit_text(str(tmp_path / 'c.txt')))
    assert 'datei' in out, out
    head = [ln for ln in open(os.path.join(w['c1'], out['datei']), encoding='utf-8') if ln.startswith('Datum/Uhrzeit:')][0]
    assert code == 0 and head.rstrip().endswith('(gemessen)') and '<' not in head


def test_english_head_fields(world):
    """Rule_Keeper 108 S2: a head with English field names (Type:, Subject:, From:, Reply to:) is read like a German one."""
    w = world
    tm = os.path.join(w['c1'], 'post', 'tool_master')
    open(os.path.join(tm, '052_a.md'), 'w').write('Number: 052\nFrom: Rule_Keeper_1\nType: Order\nSubject: english order\n')
    open(os.path.join(tm, '053_b.md'), 'w').write('Number: 053\nFrom: Rule_Keeper_1\nType: Request (blind test)\nSubject: q\n')
    open(os.path.join(tm, '054_c.md'), 'w').write('Number: 054\nFrom: Tool_Master_1\nType: Delivery\n'
                                                  'Reply to: tool_master/051 and 053\nSubject: d\n')
    r = subprocess.run([sys.executable, '-I', MAIL, 'open', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--inbox', 'tool-master', '--format', 'json'], capture_output=True, text=True)
    nums = [m['number'] for m in json.loads(r.stdout)['open']]
    assert nums == ['052'], nums


def go(w):
    """Bring the test world into the state after the go (AGENTS.md in K4)."""
    open(os.path.join(w['k4'], 'AGENTS.md'), 'w').write('# AGENTS.md\n\nVersion: 4.0 (in force)\n')
    open(os.path.join(w['k4'], 'CHANGELOG.md'), 'w').write('# log\n\nbis L-083\n\nK-008 go\nK-007 x\n')
    sh('git', 'add', '-A', cwd=w['k4'])
    sh('git', 'commit', '-qm', 'go', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])


def test_after_go_inbox_in_k4_numbers_go_on_no_hash(world, tmp_path):
    """0.2.1: after the go the message lands in K4 ops/mail/<agent>/ even with --repo archive_repo; the number goes on from the
    old inbox (051 -> 052); a Vorgänger-Hash line is left out."""
    w = world
    go(w)
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')))
    assert code == 0 and out['datei'] == 'ops/mail/tool-master/052_von_test_1_t.md' and out['on_server'] == 'ja'
    f = open(os.path.join(w['k4'], out['datei']), encoding='utf-8').read()
    assert 'Vorgänger-Hash' not in f and any('instead of --repo' in n for n in out['hinweise'])
    assert not os.path.exists(os.path.join(w['c1'], 'ops'))
    code, out = send(w, draft(str(tmp_path / 'd2.md')), commit_text(str(tmp_path / 'c2.txt')), name='zwei')
    assert out['nummer'] == '053'


def test_after_go_work_project_inbox(world, tmp_path):
    """0.2.1: an agent whose file lives in Project_Repo gets its mail there; without that clone: exit 2."""
    from conftest import make_repo
    w = world
    go(w)
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')), to='project-agent-a')
    assert code == 2 and 'Project_Repo' in out['fehler']
    _, nyp = make_repo(w['tmp'], 'Project_Repo', {'README.md': 'x\n'})
    r = subprocess.run([sys.executable, '-I', MAIL, 'send', '--repo', w['c1'], '--k4', w['k4'], '--old-repos',
                        w['old'] + ',' + nyp, '--instance', 'Test_1', '--to', 'project-agent-a', '--name', 'n',
                        '--draft', draft(str(tmp_path / 'd2.md'), postfach='project-agent-a'),   # 0.2.7 (B3): Postfach checked
                        '--commit-text', commit_text(str(tmp_path / 'c2.txt')),
                        '--signature', 's'], capture_output=True, text=True)
    out = json.loads(r.stdout.strip().split('\n')[-1])
    assert r.returncode == 0 and out['repo'] == nyp and out['datei'] == 'ops/mail/project-agent-a/001_von_test_1_n.md'  # 0.2.5 (item 2d)


def test_after_go_answer_in_work_project_repo_closes(world, tmp_path):
    """0.2.3: after the go an answer to a work-project agent lies in Project_Repo ops/mail; it closes the message in K4."""
    from conftest import make_repo
    w = world
    go(w)
    _, nyp = make_repo(w['tmp'], 'Project_Repo', {'README.md': 'x\n'})
    d = os.path.join(w['k4'], 'ops', 'mail', 'tool-master')
    os.makedirs(d)
    open(os.path.join(d, '060_von_pm.md'), 'w').write('Nummer: 060\nVon: ProjectAgentA_Lauf_20261125-130042\nArt: Anfrage\nThema: q\n')
    e = os.path.join(nyp, 'ops', 'mail', 'project-agent-a')
    os.makedirs(e)
    open(os.path.join(e, '070_von_tm.md'), 'w').write('Nummer: 070\nVon: Tool_Master_1\nArt: Antwort\n'
                                                     'Antwort auf: ops/mail/tool-master/060\nThema: a\n')
    r = subprocess.run([sys.executable, '-I', MAIL, 'open', '--repo', w['k4'], '--k4', w['k4'], '--old-repos',
                        w['old'] + ',' + nyp, '--inbox', 'tool-master', '--format', 'json'], capture_output=True, text=True)
    assert [m['number'] for m in json.loads(r.stdout)['open']] == []


def test_addendum_of_the_sender_leaves_the_order_open(world):
    """0.2.4: „Nachtrag“ of the same sender adds to the order – it stays open; a new order replaces the old one."""
    import agencylib as L
    w = world
    root = os.path.join(w['tmp'], 'm2')
    d = os.path.join(root, 'tool-master')
    os.makedirs(d)
    open(os.path.join(d, '077_a.md'), 'w').write('Nummer: 077\nVon: Secretary_1\nArt: Auftrag (Run 022)\nThema: t\n')
    open(os.path.join(d, '078_b.md'), 'w').write('Nummer: 078\nVon: Secretary_1\nArt: Nachtrag (addendum) to order 077\n'
                                                 'Antwort auf: ops/mail/tool-master/077_a.md\nThema: more\n')
    open(os.path.join(d, '079_c.md'), 'w').write('Nummer: 079\nVon: Rule_Keeper_1\nArt: Anfrage\nThema: first\n')
    open(os.path.join(d, '080_d.md'), 'w').write('Nummer: 080\nVon: Rule_Keeper_1\nArt: Anfrage\n'
                                                 'Antwort auf: ops/mail/tool-master/079\n'   # 0.2.6 (B1)
                                                 'Thema: replaces tool-master/079\n')
    owners = L.folder_owners(w['k4'], w['old'].split(','))
    assert [m['number'] for m in L.open_mail(root, 'tool-master', owners=owners)] == ['077', '080']


def test_file_name_built_from_instance(world, tmp_path):
    """0.2.5 (ops/mail/tool-builder/001 item 2d, Gotcha 26): --name is the topic, the prefix von_<instance lower>_ comes
    from --instance; a --name that already has the prefix is taken as it is (old callers)."""
    w = world
    go(w)
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')), name='build-order')
    assert code == 0 and out['datei'] == 'ops/mail/tool-master/052_von_test_1_build-order.md'
    code, out = send(w, draft(str(tmp_path / 'd2.md')), commit_text(str(tmp_path / 'c2.txt')), name='von_test_1_old-caller')
    assert code == 0 and out['datei'] == 'ops/mail/tool-master/053_von_test_1_old-caller.md'


def test_unpushed_merge_commit_survives_moved_main(world, tmp_path):
    """0.2.5 (ops/mail/tool-builder/001 item 2e, Gotcha 27): a --no-ff merge with an Instanz: line, not yet pushed, survives
    a moved origin/main with its message (rebase --rebase-merges)."""
    import mail as M
    w = world
    c1 = w['c1']
    sh('git', 'checkout', '-q', '-b', 'feature', cwd=c1)
    open(os.path.join(c1, 'feature.txt'), 'w').write('f\n')
    sh('git', 'add', 'feature.txt', cwd=c1)
    sh('git', 'commit', '-qm', 'feature work', cwd=c1)
    sh('git', 'checkout', '-q', 'main', cwd=c1)
    sh('git', 'merge', '-q', '--no-ff', 'feature', '-m', 'merge feature\n\nInstanz: Test_1', cwd=c1)
    other = os.path.join(w['tmp'], 'other')
    sh('git', 'clone', '-q', w['c1b'], other)
    for k, v in (('user.email', 'o@o'), ('user.name', 'o')):
        sh('git', 'config', k, v, cwd=other)
    open(os.path.join(other, 'other.txt'), 'w').write('o\n')
    sh('git', 'add', 'other.txt', cwd=other)
    sh('git', 'commit', '-qm', 'other moves main', cwd=other)
    sh('git', 'push', '-q', 'origin', 'main', cwd=other)
    open(os.path.join(c1, 'own.txt'), 'w').write('x\n')
    res = M.commit_paths(c1, 'Test_1', commit_text(str(tmp_path / 'c.txt'), subject='own file'), ['own.txt'])
    assert res['on_server'] == 'ja'
    merges = sh('git', '--git-dir', w['c1b'], 'log', '--merges', '--format=%B%x00', 'main')
    assert 'merge feature' in merges and 'Instanz: Test_1' in merges
    names = sh('git', '--git-dir', w['c1b'], 'log', '--format=%s', 'main')
    assert 'other moves main' in names and 'feature work' in names and 'own file' in names


# ---------------------------------------------------------------- 0.2.6 B1 (finding ops/mail/tool-master/102; order ops/mail/tool-builder/005 item 3)

def _b1_open(w, files, folder):
    """Write head-only fixtures (heads as in K4 on 2026-11-26) into a mail root and return the open numbers of folder."""
    import agencylib as L
    root = os.path.join(w['tmp'], 'b1')
    for rel, head in files.items():
        os.makedirs(os.path.join(root, os.path.dirname(rel)), exist_ok=True)
        open(os.path.join(root, rel), 'w', encoding='utf-8').write(head + '\n')
    owners = L.folder_owners(w['k4'], w['old'].split(','))
    return [m['number'] for m in L.open_mail(root, folder, owners=owners)]


def test_b1_correction_of_one_field_leaves_request_open(world):
    """role-master/063 (Anfrage) with 064 (Berichtigung of the time, names 063 in „Antwort auf“) -> 063 open."""
    f063 = '063_von_tool_master_lauf_20261126-064026_request-write-paths-install.md'
    nums = _b1_open(world, {
        'role-master/' + f063: 'Nummer: 063\nPostfach: role-master\nVon: Tool_Master_Lauf_20261126-064026\nAn: role-master\n'
                               'Art: Anfrage\nThema: Write paths for the install\nAntwort auf: –',
        'role-master/064_von_tool_master_lauf_20261126-064026_correction-063-time.md':
            'Nummer: 064\nPostfach: role-master\nVon: Tool_Master_Lauf_20261126-064026\nAn: role-master\nArt: Berichtigung\n'
            'Thema: Correction of ops/mail/role-master/%s: the time in CHECKED was not measured\n'
            'Antwort auf: ops/mail/role-master/%s' % (f063, f063),
    }, 'role-master')
    assert nums == ['063'], nums


def test_b1_new_request_that_keeps_the_earlier_leaves_it_open(world):
    """role-master/068 (Anfrage) with 069 (Anfrage, „addendum to 068“, „068 stays“) -> 068 and 069 open."""
    nums = _b1_open(world, {
        'role-master/068_von_tool_master_1_request-writes-skill-changelog.md':
            'Nummer: 068\nPostfach: role-master\nVon: Tool_Master_1\nAn: role-master\nArt: Anfrage\n'
            'Thema: writes for tool-master: skills/*/CHANGELOG.md (skill blueprint)\nAntwort auf: ops/mail/tool-master/101',
        'role-master/069_von_tool_master_1_request-writes-docs-tool-master.md':
            'Nummer: 069\nPostfach: role-master\nVon: Tool_Master_1\nAn: role-master\nArt: Anfrage\n'
            'Thema: writes for tool-master: docs/tool-master/** in K4 (addendum to 068)\nAntwort auf: ops/mail/role-master/068',
    }, 'role-master')
    assert nums == ['068', '069'], nums


def test_b1_addendum_naming_the_order_leaves_it_open(world):
    """tool-master/105 (Auftrag) with 108 (Nachtrag, „Antwort auf“ names 105) -> 105 open."""
    nums = _b1_open(world, {
        'tool-master/105_von_secretary_1_run024-blueprint-pilot-start.md':
            'Nummer: 105\nPostfach: tool-master\nVon: Secretary_1\nAn: tool-master\nArt: Auftrag (Run 024 – pass 1, wave 3)\n'
            'Thema: Run 024 wave 3: blueprint pilot start\nAntwort auf: ops/mail/tool-master/101',
        'tool-master/108_von_secretary_1_run024-addendum-operator-answers-137.md':
            'Nummer: 108\nPostfach: tool-master\nVon: Secretary_1\nAn: tool-master\nArt: Nachtrag (addendum) to order 105 – Run 024 wave 3\n'
            'Thema: The operator answered your two questions of 137\nAntwort auf: ops/mail/secretary/137; ops/mail/tool-master/105',
    }, 'tool-master')
    assert nums == ['105'], nums


def test_b1_explicit_replacement_closes(world):
    """Thema „replaces 0NN“ with „Antwort auf“ 0NN -> 0NN closed; the same words without „Antwort auf“, or „Antwort auf“
    without the words, close nothing; German „ersetzt“/„zurückgezogen“ and „withdraws“ close as well."""
    nums = _b1_open(world, {
        'tool-master/090_a.md': 'Nummer: 090\nVon: Rule_Keeper_1\nArt: Anfrage\nThema: first\nAntwort auf: –',
        'tool-master/091_b.md': 'Nummer: 091\nVon: Rule_Keeper_1\nArt: Anfrage\nThema: complete text, replaces 090\n'
                                'Antwort auf: ops/mail/tool-master/090',
        'tool-master/092_c.md': 'Nummer: 092\nVon: Rule_Keeper_1\nArt: Befund\nThema: x\nAntwort auf: –',
        'tool-master/093_d.md': 'Nummer: 093\nVon: Rule_Keeper_1\nArt: Information\nThema: replaces tool-master/092\nAntwort auf: –',
        'tool-master/094_e.md': 'Nummer: 094\nVon: Rule_Keeper_1\nArt: Auftrag\nThema: y\nAntwort auf: –',
        'tool-master/095_f.md': 'Nummer: 095\nVon: Rule_Keeper_1\nArt: Information\nThema: 094 zurückgezogen\n'
                                'Antwort auf: ops/mail/tool-master/094_e.md',
        'tool-master/096_g.md': 'Nummer: 096\nVon: Rule_Keeper_1\nArt: Anfrage\nThema: z\nAntwort auf: –',
        'tool-master/097_h.md': 'Nummer: 097\nVon: Rule_Keeper_1\nArt: Information\nThema: withdraws the request\n'
                                'Antwort auf: tool-master/096',
    }, 'tool-master')
    assert nums == ['091', '092'], nums


# ---------------------------------------------------------------- 0.2.6 B2 (ops/mail/tool-master/103 item 2; order 005 item 4)

def installed_copy(w):
    """A fixture copy of a work-project repo after install: AGENTS.md, CHANGELOG.md, agency-install.json, agents/ with a
    3-column README (as Project_Repo) and agents/project-secretary.md, ops/state and one open message."""
    from conftest import make_repo
    _, cp = make_repo(w['tmp'], 'copy', {
        'AGENTS.md': 'Kanon\n\nVersion: 4.1 (test)\n',
        'CHANGELOG.md': 'K-014 · x\nK-013 · y\n',
        'agency-install.json': '{"source": "private-source-repo", "commit": "5f50bbd"}\n',
        'agents/README.md': '# agents\n\n| Name | File | Old role file |\n|---|---|---|\n'
                            '| project-secretary | `agents/project-secretary.md` | `project-secretary.md` |\n',
        'agents/project-secretary.md': '---\nname: project-secretary\ndescription: x\n---\n\n**Status of this file:** IN FORCE.\n',
        'ops/state/project-secretary.md': '# project-secretary – state\n\n## What applies now\n\n## Active\n',
        'ops/mail/project-secretary/001_von_x_auftrag.md': 'Nummer: 001\nVon: Project_Agent_A_1\nArt: Auftrag\nThema: do t\n'
                                                     'Datum/Uhrzeit: 2026-11-26 09:00:00 CET (gemessen)\n',
    })
    return cp


def test_b2_installed_copy_names_from_its_agents(world):
    import agencylib as L
    cp = installed_copy(world)
    assert L.installed(cp) and not L.installed(world['k4'])
    assert list(L.names(cp)) == ['project-secretary']
    assert L.mailbox('project-secretary', cp, []) == (cp, os.path.join('ops', 'mail', 'project-secretary'))
    assert 'project-secretary' not in L.names(world['k4'])      # K4 unchanged: its README table (5 columns) as before


def test_b2_mail_open_in_installed_copy(world):
    cp = installed_copy(world)
    r = subprocess.run([sys.executable, '-I', MAIL, 'open', '--repo', cp, '--old-repos', '', '--inbox', 'project-secretary',
                        '--format', 'json'], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout)
    assert out['inbox'] == 'ops/mail/project-secretary' and [m['number'] for m in out['open']] == ['001']


# ---------------------------------------------------------------- B3 (order ops/mail/tool-builder/007 items 1 and 3)

def _nothing_written(w, head_before):
    """No message file in the K4 inbox, no new commit, nothing staged or untracked."""
    d = os.path.join(w['k4'], 'ops', 'mail', 'tool-master')
    assert not os.path.isdir(d) or [f for f in os.listdir(d) if f.endswith('.md')] == []
    assert sh('git', 'rev-parse', 'HEAD', cwd=w['k4']) == head_before
    assert sh('git', 'status', '--porcelain', cwd=w['k4']) == ''


def test_b3_art_nachtrag_refused(world, tmp_path):
    """Case ops/mail/tool-master/108: „Art: Nachtrag …“ is not one of the eight kinds -> exit 2 with the check's line."""
    w = world
    go(w)
    head = sh('git', 'rev-parse', 'HEAD', cwd=w['k4'])
    code, out = send(w, draft(str(tmp_path / 'd.md'), art='Nachtrag (addendum) to order 105'),
                     commit_text(str(tmp_path / 'c.txt')))
    assert code == 2 and out['on_server'] == 'nein'
    assert out['message_header'] == ['tool-master/052_von_test_1_t.md: Art: must start with one of Auftrag, Anfrage, '
                                     'Befund, Quittung, Lieferung, Information, Berichtigung, Werkzeug-Erfahrung '
                                     '(is \'Nachtrag (addendum) to order 105\')']
    assert 'nothing written' in out['fehler'] and 'message-header.py' in out['fehler']
    _nothing_written(w, head)


def test_b3_art_wunsch_refused(world, tmp_path):
    """Case ops/mail/rule-keeper/125: „Art: Wunsch“ -> exit 2, nothing written."""
    w = world
    go(w)
    head = sh('git', 'rev-parse', 'HEAD', cwd=w['k4'])
    code, out = send(w, draft(str(tmp_path / 'd.md'), art='Wunsch'), commit_text(str(tmp_path / 'c.txt')))
    assert code == 2 and len(out['message_header']) == 1 and "Art: must start with one of" in out['message_header'][0]
    _nothing_written(w, head)


def test_b3_file_name_refused(world, tmp_path):
    """Case secretary/092: a file name without NNN_von_<sender>_<topic>.md is blocked by the check. send builds
    von_<instance>_<--name> since 0.2.5 (Gotcha 26), so it cannot produce such a name; the guard is tested on the function
    send calls (header_problems with the check's problems_of)."""
    import mail as M
    import agencylib as L
    w = world
    check = M.header_check(w['k4'], L.k4_root_default())
    text = M.fill(open(draft(str(tmp_path / 'd.md')), encoding='utf-8').read().replace('Vorgänger-Hash: <VORGAENGER-HASH>\n', ''),
                  '092', '–', 's')
    good = os.path.join(w['k4'], 'ops', 'mail', 'tool-master', '092_von_secretary_1_t.md')
    bad = os.path.join(w['k4'], 'ops', 'mail', 'tool-master', '092_secretary_topic.md')
    assert M.header_problems(check, good, text) == []
    assert M.header_problems(check, bad, text) == ['tool-master/092_secretary_topic.md: file name is not '
                                                   'NNN_von_<sender>_<topic>.md']


def test_b3_incomplete_header_refused(world, tmp_path):
    """Every problem the check reports refuses the draft, not only Art: a header without „RUN-ID“ and „Regelstand“."""
    w = world
    go(w)
    head = sh('git', 'rev-parse', 'HEAD', cwd=w['k4'])
    d = draft(str(tmp_path / 'd.md'))
    t = open(d, encoding='utf-8').read()
    open(d, 'w', encoding='utf-8').write('\n'.join(ln for ln in t.split('\n')
                                                   if not ln.startswith(('RUN-ID:', 'Regelstand:'))))
    code, out = send(w, d, commit_text(str(tmp_path / 'c.txt')))
    assert code == 2 and sorted(out['message_header']) == [
        "tool-master/052_von_test_1_t.md: field 'RUN-ID' is missing",
        "tool-master/052_von_test_1_t.md: field 'Regelstand' is missing"]
    _nothing_written(w, head)


def test_b3_correct_draft_is_sent_and_passes_the_check(world, tmp_path):
    """A draft with a complete header is still sent; the sent file passes checks/message-header.py --all."""
    import agencylib as L
    w = world
    go(w)
    cache = os.path.join(L.k4_root_default(), 'checks', '__pycache__')
    cache_before = os.path.exists(cache)
    code, out = send(w, draft(str(tmp_path / 'd.md'), art='Auftrag (with the acceptance of 113)'),
                     commit_text(str(tmp_path / 'c.txt')))
    assert code == 0 and out['on_server'] == 'ja' and out['datei'] == 'ops/mail/tool-master/052_von_test_1_t.md'
    chk = os.path.join(L.k4_root_default(), 'checks', 'message-header.py')
    r = subprocess.run([sys.executable, '-I', chk, '--dir', w['k4'], '--all'], capture_output=True, text=True)
    assert r.returncode == 0 and 'passed, 1 message(s) checked' in r.stdout, r.stdout
    assert cache_before or not os.path.exists(cache)       # send leaves no checks/__pycache__/ (folder of integrity-keeper)


def test_b3_check_of_the_receiving_repo_first(world, tmp_path):
    """The check of the repo that receives the message is used first (its run-all judges the commit), then --k4, then
    the clone of the script; none found -> exit 1, nothing written."""
    import mail as M
    w = world
    os.makedirs(os.path.join(w['k4'], 'checks'))
    own = os.path.join(w['k4'], 'checks', 'message-header.py')
    open(own, 'w').write('def problems_of(path, text, optional=(), form=None, go=None):\n    return ["own rule"]\n')
    assert M.header_check(w['k4'], '/nonexistent')[0] == own
    go(w)
    code, out = send(w, draft(str(tmp_path / 'd.md')), commit_text(str(tmp_path / 'c.txt')))
    assert code == 2 and out['message_header'] == ['tool-master/052_von_test_1_t.md: own rule']
    try:
        M.header_check(str(tmp_path / 'none'))
        assert False, 'no check must raise'
    except RuntimeError as e:
        assert 'not found' in str(e)


# ---------------------------------------------------------------- finding ops/mail/tool-master/137 (order sec-03): wrapped „Antwort auf“

def _msg(root, folder, number, name, **head):
    """One message file with a head of `Key: value` lines (a value may contain newlines = continuation lines)."""
    d = os.path.join(root, folder)
    os.makedirs(d, exist_ok=True)
    lines = ['Nummer: %s' % number] + ['%s: %s' % (k.replace('_', ' '), v) for k, v in head.items()]
    open(os.path.join(d, '%s_%s.md' % (number, name)), 'w', encoding='utf-8').write('\n'.join(lines) + '\n\n```text\nBLOCK A\n```\n')


def test_137_head_field_joins_continuation_lines():
    import agencylib as L
    text = 'Nummer: 1\nAntwort auf: a/001_x.md,\n  a/002_y.md,\n\ta/003_z.md\nThema: t\n\nbody\n  indented body\n'
    assert L.head_field(text, 'Antwort auf', continued=True) == 'a/001_x.md, a/002_y.md, a/003_z.md'
    assert L.head_field(text, 'Antwort auf') == 'a/001_x.md,'          # default unchanged: first line only (POSTFACH, Version)
    assert L.head_field(text, 'Thema', continued=True) == 't'          # the blank line ends the head, the body is not joined
    # value on the following lines only
    assert L.head_field('Antwort auf:\n    a/001_x.md,\n    a/002_y.md\nThema: t\n', 'Antwort auf', continued=True) \
        == 'a/001_x.md, a/002_y.md'
    # a line that is not indented ends the value
    assert L.head_field('Antwort auf: a/001_x.md\nThema: t\n  more\n', 'Antwort auf', continued=True) == 'a/001_x.md'


def test_137_wrapped_antwort_auf_closes_every_message(tmp_path):
    """The incident: a Quittung of the inbox owner named eight messages on continuation lines; only the first line counted."""
    import agencylib as L
    root = str(tmp_path / 'mail')
    for n in ('152', '153', '156', '160'):
        _msg(root, 'secretary', n, 'von_x_befund', Von='Tool_Master_1', Art='Befund', Thema='b ' + n)
    _msg(root, 'secretary', '169', 'von_secretary_2_quittung', Von='Secretary_2', Art='Quittung', Thema='receipt',
         Antwort_auf='ops/mail/secretary/152_von_x_befund.md, ops/mail/secretary/153_von_x_befund.md,\n'
                     '  ops/mail/secretary/156_von_x_befund.md,\n'
                     '\tops/mail/secretary/160_von_x_befund.md')
    owners = {'secretary': 'secretary'}
    assert L.open_mail(root, 'secretary', owners=owners) == []
    # short form on two lines, the number list wrapped after the comma
    root2 = str(tmp_path / 'mail2')
    for n in ('152', '153', '156'):
        _msg(root2, 'secretary', n, 'von_x_befund', Von='Tool_Master_1', Art='Befund', Thema='b ' + n)
    _msg(root2, 'secretary', '169', 'von_secretary_2_quittung', Von='Secretary_2', Art='Quittung', Thema='receipt',
         Antwort_auf='secretary/152,\n  153,\n  156')
    assert L.open_mail(root2, 'secretary', owners=owners) == []


def test_137_one_line_and_unwrapped_unchanged(tmp_path):
    """Control: the one-line form closes as before, and a message that is not named stays open (nothing closes too much)."""
    import agencylib as L
    root = str(tmp_path / 'mail')
    for n in ('152', '153', '154'):
        _msg(root, 'secretary', n, 'von_x_befund', Von='Tool_Master_1', Art='Befund', Thema='b ' + n)
    _msg(root, 'secretary', '169', 'von_secretary_2_quittung', Von='Secretary_2', Art='Quittung', Thema='receipt',
         Antwort_auf='ops/mail/secretary/152_von_x_befund.md,\n  ops/mail/secretary/153_von_x_befund.md')
    got = [m['number'] for m in L.open_mail(root, 'secretary', owners={'secretary': 'secretary'})]
    assert got == ['154'], got


def test_137_body_and_other_fields_do_not_leak_into_antwort_auf(tmp_path):
    """The continuation ends at the next field, at the blank line and at the first line that is not indented: an indented
    body line or a reference in a following field must not close anything."""
    import agencylib as L
    root = str(tmp_path / 'mail')
    for n in ('152', '153', '154'):
        _msg(root, 'secretary', n, 'von_x_befund', Von='Tool_Master_1', Art='Befund', Thema='b ' + n)
    d = os.path.join(root, 'secretary')
    open(os.path.join(d, '169_von_secretary_2_quittung.md'), 'w', encoding='utf-8').write(
        'Nummer: 169\nVon: Secretary_2\nArt: Quittung\nAntwort auf: ops/mail/secretary/152_von_x_befund.md\n'
        'Regelstand: 4.1\n\n  ops/mail/secretary/153_von_x_befund.md\n```text\nBLOCK A\n```\n')
    got = [m['number'] for m in L.open_mail(root, 'secretary', owners={'secretary': 'secretary'})]
    assert got == ['153', '154'], got


def test_137_wrapped_thema_replaces_still_needs_the_reference(world):
    """B1 with wrapped fields: „Thema“ on two lines („replaces“ on the second) plus the earlier message in a wrapped
    „Antwort auf“ closes it; „replaces“ without the reference in „Antwort auf“ still closes nothing."""
    import agencylib as L
    w = world
    tm = os.path.join(w['c1'], 'post')
    _msg(tm, 'tool_master', '052', 'a', Von='Rule_Keeper_1', Art='Anfrage', Thema='first')
    _msg(tm, 'tool_master', '053', 'b', Von='Rule_Keeper_1', Art='Anfrage', Thema='complete version,\n  replaces tool_master/052',
         Antwort_auf='tool_master/051,\n  tool_master/052')
    _msg(tm, 'tool_master', '054', 'c', Von='Rule_Keeper_1', Art='Anfrage', Thema='other',)
    _msg(tm, 'tool_master', '055', 'd', Von='Rule_Keeper_1', Art='Anfrage', Thema='x,\n  replaces tool_master/054')
    r = subprocess.run([sys.executable, '-I', MAIL, 'open', '--repo', w['c1'], '--k4', w['k4'], '--old-repos', w['old'],
                        '--inbox', 'tool-master', '--format', 'json'], capture_output=True, text=True)
    nums = [m['number'] for m in json.loads(r.stdout)['open']]
    assert nums == ['051', '053', '054', '055'], nums
