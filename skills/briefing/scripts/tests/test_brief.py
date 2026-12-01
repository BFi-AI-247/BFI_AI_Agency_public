"""Tests of skills/briefing/scripts/brief.py (references/build.md "Tests the script must pass"). Made-up names and numbers only.

The world is a temporary K4 after the go (AGENTS.md present), a made-up work project repo and an old repo with a run log.
No git needed: the script reads files; the clone line is left out when the folder is no git clone.
"""
import hashlib
import json
import os
import subprocess
import sys
from datetime import timedelta

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BRIEF = os.path.abspath(os.path.join(HERE, '..', 'brief.py'))
SKILLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(SKILLS, 'mail', 'scripts'))
sys.path.insert(0, os.path.join(HERE, '..'))
import agencylib as L  # noqa: E402
import brief as B      # noqa: E402

README = """# agents

## List of names

| Name | Group | File | Status | Old role file |
|---|---|---|---|---|
| briefing | 0 council | K4 `agents/` | written | – |
| runner | 0 council | K4 `agents/` | written | – |
| tool-master | 0 council | K4 `agents/` | written | – |
| old-one | 1 other | K4 `agents/` | written | `archive_repo` `old-one.md` |
| project-agent-a | 2 project | `Project_Repo` `agents/` | – | – |
"""


def ago(**kw):
    t = L.now() - timedelta(**kw)
    return t.strftime('%Y-%m-%d %H:%M:%S')


def put(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(text)
    return p


def msg(root, folder, nr, sender, art, topic, answer='–', when='2026-11-26 10:00:00'):
    put(root, 'ops/mail/%s/%s_von_%s_x.md' % (folder, nr, sender.lower()),
        'Nummer: %s\nPostfach: %s\nVon: %s\nAn: x\nArt: %s\nThema: %s\nDatum/Uhrzeit: %s CET (gemessen)\nRUN-ID: R-1\n'
        'Antwort auf: %s\n\n```text\nBLOCK A\n```\n' % (nr, folder, sender, art, topic, when, answer))


def runlog(root, day, hhmm, status, ende='', agents=()):
    put(root, '%s/%s.json' % (day, hhmm), json.dumps(dict(
        run_id='AgencyRun-%s-%s' % (day.replace('-', ''), hhmm), runner='Runner_Lauf_x', start='%s %s:%s CET' % (day, hhmm[:2], hhmm[2:]),
        ende=ende, status=status, agenten=list(agents))))


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv('TZ', 'UTC')
    t = str(tmp_path)
    k4, ny, ds = (os.path.join(t, n) for n in ('k4', 'Project_Repo', 'legacy-rules-repo'))
    put(k4, 'AGENTS.md', 'Kanon\n\nVersion: 4.1 (made up)\n')
    put(k4, 'CHANGELOG.md', 'K-003 · c\nK-002 · b\nK-001 · a\n')
    put(k4, 'agents/README.md', README)
    for n in ('briefing', 'runner', 'tool-master'):
        put(k4, 'agents/%s.md' % n, '---\nname: %s\n---\nStatus of this file: IN FORCE.\n' % n)
    put(ny, 'agency-install.json', '{}')
    put(k4, 'ops/lessons/briefing.md', '## E-001 · a\n## E-002 · b\n')
    put(k4, 'ops/state/briefing.md', '# briefing – state\n\n## What applies now\n- x\n\n## Open (numbers)\n\n1. first item\n'
        '2. second item\n   wrapped line\n3. third\n\n## Active\n\n- Briefing_Lauf_20261126-100000 · run · since %s CET (measured) · model sonnet '
        '· effort high · run AgencyRun-20261126-1000\n' % ago(minutes=30))
    put(k4, 'ops/state/runner.md', '# runner\n\n## Active\n\n- Runner_Lauf_20261125-100000 · run · since 2026-11-25 10:00:00 CET (measured) '
        '· model m · effort e · run AgencyRun-20261125-1000 – ended 2026-11-25 11:00:00 CET (measured)\n')
    # mail: tool-master has an open order (own sender answers nothing), an answered request, a receipt
    msg(k4, 'tool-master', '001', 'Secretary_1', 'Auftrag', 'open order')
    msg(k4, 'tool-master', '002', 'Secretary_1', 'Anfrage', 'answered request')
    msg(k4, 'secretary', '010', 'Tool_Master_1', 'Quittung', 'answer', answer='ops/mail/tool-master/002_von_secretary_1_x.md')
    msg(k4, 'secretary', '011', 'Tool_Master_1', 'Quittung', 'receipt only')
    msg(k4, 'briefing', '001', 'Secretary_1', 'Befund', 'finding for briefing', when='2026-11-26 23:30:00')
    msg(k4, 'briefing', '002', 'Secretary_1', 'Auftrag', 'order for briefing')
    msg(ny, 'project-agent-a', '005', 'project_secretary_1', 'Auftrag', 'order in the work project')
    msg(ny, 'project-agent-a', '006', 'project_secretary_1', 'Auftrag', 'answered from K4')
    msg(k4, 'secretary', '012', 'Project_Agent_A_1', 'Quittung', 'receipt', answer='ops/mail/project-agent-a/006_von_project_secretary_1_x.md')
    return dict(k4=k4, ny=ny, ds=ds, old=','.join([ds, ny]), tmp=t)


def run(w, *args, fmt='json'):
    r = subprocess.run([sys.executable, '-I', BRIEF, '--repo', w['k4'], '--old-repos', w['old'], '--format', fmt] + list(args),
                       capture_output=True, text=True, env=dict(os.environ, TZ='UTC'))
    return r.returncode, (json.loads(r.stdout.strip().split('\n')[-1]) if fmt == 'json' else r.stdout)


def tree_hash(root):
    h = hashlib.sha256()
    for d, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            p = os.path.join(d, f)
            h.update(p.encode() + open(p, 'rb').read())
    return h.hexdigest()


def test_versions_and_own_active(world):
    code, b = run(world, '--agent', 'briefing', '--instance', 'Briefing_Lauf_20261126-100000')
    assert code == 0 and b['failed'] == []
    assert b['versions'] == dict(rules='4.1 (made up)', log='K-003', lessons='E-002')
    assert [e['id'] for e in b['own_active']['entries']] == ['Briefing_Lauf_20261126-100000']
    assert b['own_active']['entries'][0]['you'] is True and b['own_active']['entries'][0]['stale'] is False
    assert 'CET' in b['time'] or 'CEST' in b['time']           # Europe/Berlin although TZ=UTC


def test_other_active_instance_and_stale(world):
    put(world['k4'], 'ops/state/tool-master.md', '## Active\n\n'
        '- Tool_Master_1 · chat · since %s CET (measured) · model m · effort e · run –\n'
        '- Tool_Master_Lauf_20250101-000000 · run · since 2025-01-01 00:00:00 CET (measured) · model m · effort e · run R\n'
        '- Chat Tool_Master_9: registered since 2026-11-12 (free form)\n' % ago(hours=1))
    put(world['k4'], 'ops/lessons/tool-master.md', '## E-005 · x\n')
    code, b = run(world, '--agent', 'tool-master', '--instance', 'Tool_Master_2')
    e = {x['id']: x for x in b['own_active']['entries']}
    assert code == 0
    assert e['Tool_Master_1']['other'] is True and e['Tool_Master_Lauf_20250101-000000']['stale'] is True
    assert e['Tool_Master_Lauf_20250101-000000']['other'] is False
    assert len(b['own_active']['unparsed']) == 1
    code, text = run(world, '--agent', 'tool-master', '--instance', 'Tool_Master_2', fmt='text')
    assert 'ANOTHER INSTANCE ACTIVE' in text and 'STALE, ended by the 24-hour rule' in text and 'free-form' in text


def test_open_section_and_limit(world):
    code, b = run(world, '--agent', 'briefing')
    assert b['open_section']['heading'] == '## Open (numbers)'
    assert b['open_section']['lines'] == ['1. first item', '2. second item', '   wrapped line', '3. third']
    code, text = run(world, '--agent', 'briefing', '--open-lines', '2', fmt='text')
    assert '1. first item' in text and '3. third' not in text and 'first 2 shown' in text
    put(world['k4'], 'ops/state/tool-master.md', '## What\n- x\n')
    code, b = run(world, '--agent', 'tool-master')
    assert b['open_section']['lines'] == [] and 'no section' in b['open_section']['note']


def test_no_run_active(world):
    runlog(os.path.join(world['k4'], 'ops/runs/runner/log'), '2026-11-26', '0900', 'fertig', ende='2026-11-26 09:50')
    code, b = run(world, '--agent', 'briefing')
    assert b['runs']['runner_active'] == [] and b['runs']['log']['active'] is False
    assert b['runs']['log']['path'] == 'ops/runs/runner/log/2026-11-26/0900.json'
    code, text = run(world, '--agent', 'briefing', fmt='text')
    assert 'runs       none active' in text


def test_run_active_from_log_and_runner_active(world):
    root = os.path.join(world['k4'], 'ops/runs/runner/log')
    runlog(root, '2026-11-26', '0900', 'fertig', ende='x')
    runlog(root, '2026-11-26', '2256', 'läuft', agents=[dict(nr=1, welle=1, agent='tool-master', kennung='Tool_Master_Lauf_1', ende=''),
                                                        dict(nr=2, welle=1, agent='briefing', kennung='Briefing_Lauf_1', ende='23:03')])
    put(root, '2026-11-26/2256-vorher.json', '{"status": "fertig"}')             # a count, not the log
    put(root, '2026-11-26/2256-1-x-startauftrag.md', 'text')
    put(world['k4'], 'ops/state/runner.md', '## Active\n\n- Runner_Lauf_20261126-225632 · run · since %s CET (measured) · model m · effort e '
        '· run AgencyRun-20261126-2256\n' % ago(minutes=10))
    code, b = run(world, '--agent', 'briefing')
    assert b['runs']['log']['active'] is True and b['runs']['log']['path'].endswith('2256.json')
    assert [x['id'] for x in b['runs']['runner_active']] == ['Runner_Lauf_20261126-225632']
    assert [x['ende'] for x in b['runs']['log']['agents']] == ['', '23:03']
    code, text = run(world, '--agent', 'briefing', fmt='text')
    assert 'runs       ACTIVE' in text and 'no end entry' in text


def test_old_log_until_the_move(world):
    runlog(os.path.join(world['ds'], 'secretary/council-run/log'), '2026-11-25', '2005', 'läuft')
    code, b = run(world, '--agent', 'briefing')
    assert b['runs']['log']['source'] == 'legacy-rules-repo' and b['runs']['log']['active'] is True
    runlog(os.path.join(world['k4'], 'ops/runs/runner/log'), '2026-11-25', '2005', 'fertig', ende='x')
    code, b = run(world, '--agent', 'briefing')                                  # same key: K4 wins
    assert b['runs']['log']['source'] == 'K4' and b['runs']['log']['active'] is False
    runlog(os.path.join(world['ds'], 'secretary/council-run/log'), '2026-11-26', '0100', 'läuft')
    code, b = run(world, '--agent', 'briefing')                                  # newer in the old place counts
    assert b['runs']['log']['source'] == 'legacy-rules-repo'


def test_no_log_is_named(world):
    code, b = run(world, '--agent', 'briefing')
    assert code == 0 and b['runs']['log'] is None and 'no run log' in b['runs']['log_error']


def test_open_mail_of_all_inboxes(world):
    code, b = run(world, '--agent', 'briefing')
    m = b['mail']
    assert m['own_inbox'] == 'briefing'
    assert {k: [x['number'] for x in v] for k, v in m['by_inbox'].items()} == {
        'briefing': ['001', '002'], 'project-agent-a': ['005'], 'tool-master': ['001']}
    assert m['by_inbox']['project-agent-a'][0]['file'].startswith(os.path.basename(world['ny']) + '/ops/mail/project-agent-a/')
    assert m['inboxes_total'] == 4                                                # briefing, secretary, tool-master, project-agent-a
    code, text = run(world, '--agent', 'briefing', fmt='text')
    assert 'open mail  4 in 3 of' in text and 'briefing (2)  ← own' in text


def test_same_as_open_mail(world):
    """One answer map over all roots must give what agencylib.open_mail gives inbox by inbox (the rule of mail, start, count)."""
    roots = L.mail_roots(world['k4'], [world['ny']])
    owners = L.folder_owners(world['k4'], [world['ny']])
    got, _ = B.all_open_mail(world['k4'], [world['ny']])
    want = {}
    for r in roots:
        for f in sorted(os.listdir(r)):
            o = L.open_mail(r, f, owners=owners, extra_roots=roots)
            if o:
                want[f] = [x['number'] for x in o]
    assert {k: [x['number'] for x in v] for k, v in got.items()} == want and want


def test_until_splits(world):
    code, b = run(world, '--agent', 'briefing', '--until', '2026-11-26 23:00:00')
    assert [x['number'] for x in b['mail']['by_inbox']['briefing']] == ['002']
    assert [x['number'] for x in b['mail']['after_until']['briefing']] == ['001']
    code, text = run(world, '--agent', 'briefing', '--until', '2026-11-26 23:00:00', fmt='text')
    assert 'proposals only' in text


def test_reads_only(world):
    before = tree_hash(world['tmp'])
    for fmt in ('text', 'json'):
        run(world, '--agent', 'briefing', '--instance', 'Briefing_Lauf_20261126-100000', fmt=fmt)
    assert tree_hash(world['tmp']) == before


def test_usage_errors(world):
    for args in (['--agent', 'nobody'], ['--agent', 'briefing', '--instance', 'Tool_Master_1'],
                 ['--agent', 'briefing', '--until', 'yesterday'], ['--agent', 'briefing', '--open-lines', '-1']):
        code, out = run(world, *args)
        assert code == 2 and 'fehler' in out


def test_failed_part_is_named_and_exit_1(world):
    os.remove(os.path.join(world['k4'], 'AGENTS.md'))                            # sources of the start sheet are gone
    os.remove(os.path.join(world['k4'], 'ops/state/briefing.md'))
    code, b = run(world, '--agent', 'briefing')
    assert code == 1 and b['failed'] and b['versions'] is None and b['runs'] is not None
    code, text = run(world, '--agent', 'briefing', fmt='text')
    assert code == 1 and 'FAILED' in text and 'runs ' in text


def test_agent_without_sources_still_gets_runs_and_names_the_gap(world):
    code, b = run(world, '--agent', 'old-one')                                   # listed, but no old role file in the clones
    assert code == 1 and b['versions'] is None and b['runs'] is not None and any('versions' in f for f in b['failed'])


def test_log_without_end_older_than_24_hours_is_stale(world):
    root = os.path.join(world['k4'], 'ops/runs/runner/log')
    runlog(root, '2026-11-26', '2256', 'läuft')
    put(root, '2026-11-26/2256.json', json.dumps(dict(run_id='R', runner='x', start=ago(hours=30) + ' CET', ende='', status='läuft')))
    code, b = run(world, '--agent', 'briefing')
    assert b['runs']['log']['active'] is True and b['runs']['log']['stale'] is True
    code, text = run(world, '--agent', 'briefing', fmt='text')
    assert 'STALE: no end' in text
