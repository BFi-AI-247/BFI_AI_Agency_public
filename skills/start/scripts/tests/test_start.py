"""Tests of skills/start/scripts/start.py – the cases of references/build.md "Tests the script must pass" (until SKILL.md 0.4.1: SKILL.md)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'mail', 'scripts', 'tests')))
from conftest import sh, world  # noqa: E402,F401  (fixture)

START = os.path.abspath(os.path.join(HERE, '..', 'start.py'))


def start(w, *args):
    r = subprocess.run([sys.executable, '-I', START] + list(args) + ['--repo', w['k4'], '--old-repos', w['old'],
                                                                      '--format', 'json'],
                       capture_output=True, text=True, env=dict(os.environ, TZ='UTC'))
    return r.returncode, json.loads(r.stdout.strip().split('\n')[-1])


def test_id_and_agent(world):
    code, _ = start(world, 'open', '--agent', 'project-agent-a', '--instance', 'ProjectAgentA_Lauf_20261125-130042',
                    '--kind', 'run', '--check-only')
    assert code == 0
    code, _ = start(world, 'open', '--agent', 'token-meter', '--instance', 'Tool_Master_1', '--kind', 'chat', '--check-only')
    assert code == 2
    code, _ = start(world, 'open', '--agent', 'nobody', '--instance', 'Nobody_1', '--kind', 'chat', '--check-only')
    assert code == 2


def test_sheet_before_go(world):
    code, s = start(world, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat',
                    '--model', 'opus', '--effort', 'high', '--check-only')
    assert code == 0
    assert s['versions'] == dict(rules='kanon_01 3.4', log='L-084', lessons='E-007')
    assert [m['number'] for m in s['open_mail']] == ['051']
    assert 'DIENST' in s['active']
    assert 'CET' in s['time'] or 'CEST' in s['time']            # Europe/Berlin although TZ=UTC


def test_open_mail_closed_by_short_numbers(world):
    w = world
    d = os.path.join(w['c1'], 'post')
    for n in ('052', '053', '054'):
        open(os.path.join(d, 'tool_master', '%s_von_x.md' % n), 'w').write('Nummer: %s\nArt: Auftrag\nThema: t\n' % n)
    open(os.path.join(d, 'tool_master', '055_von_x_befund.md'), 'w').write('Nummer: 055\nArt: Befund\nThema: t\n')
    os.makedirs(os.path.join(d, 'secretary'), exist_ok=True)
    open(os.path.join(d, 'secretary', '001_a.md'), 'w').write('Von: Tool_Master_1\nArt: Lieferung\nAntwort auf: post/tool_master/051, 052\n')
    open(os.path.join(d, 'secretary', '002_b.md'), 'w').write('Von: Tool_Master_1\nArt: Quittung\nAntwort auf: tool_master/053–054\n')
    code, s = start(w, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat', '--check-only')
    assert [m['number'] for m in s['open_mail']] == ['055']


def test_until_lists_later_mail_separately(world):
    w = world
    p = os.path.join(w['c1'], 'post', 'tool_master')
    open(os.path.join(p, '052_a.md'), 'w').write('Art: Auftrag\nDatum/Uhrzeit: 2026-11-25 12:53:00 CET (gemessen)\nThema: a\n')
    open(os.path.join(p, '053_b.md'), 'w').write('Art: Auftrag\nDatum/Uhrzeit: 2026-11-25 12:54:00 CET (gemessen)\nThema: b\n')
    code, s = start(w, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat', '--check-only',
                    '--until', '2026-11-25 12:53:30')
    assert [m['number'] for m in s['after_start_statement']] == ['053']
    assert '052' in [m['number'] for m in s['open_mail']]


def since(hours):
    """A „since“ time relative to the wall clock, Europe/Berlin as start.py writes it (order ops/mail/tool-builder/007
    item 2: the fixed „2026-11-25 10:00:00 CET“ was older than 24 hours from 2026-11-26 10:00 on and the test failed)."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    dt = datetime.now(ZoneInfo('Europe/Berlin')) - timedelta(hours=hours)
    return '%s %s' % (dt.strftime('%Y-%m-%d %H:%M:%S'), dt.tzname())


def test_register_and_rule_15(world):
    w = world
    state = os.path.join(w['k4'], 'ops', 'state', 'runner.md')
    # a chat of the runner (hypothetical) is active, a run registers anyway with a warning
    # (since 2026-11-26: the chat entry is one hour old, relative to now – order ops/mail/tool-builder/007 item 2)
    open(state, 'a').write('\n## Active\n\n- Runner_1 · chat · since %s (measured) · model x · effort y · run –\n' % since(1))
    sh('git', 'commit', '-qam', 'chat active', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-130000', '--kind', 'run',
                    '--run-id', 'AgencyRun-20261125-1300')
    assert code == 0 and s['active'].startswith('registered') and any('must not write' in n for n in s['notes'])
    # a second chat while the run is active -> 3
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_2', '--kind', 'chat')
    assert code == 3
    # close changes only the own line
    before = open(state).read()
    code, s = start(w, 'close', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-130000')
    after = open(state).read()
    assert code == 0 and after.count('– ended') == 1 and 'Runner_1 · chat' in after
    assert [ln for ln in after.split('\n') if 'Runner_1' in ln] == [ln for ln in before.split('\n') if 'Runner_1' in ln]
    log = sh('git', 'log', '--format=%B', '-2', cwd=w['k4'])
    assert 'Instanz: Runner_Lauf_20261125-130000' in log


def test_entry_older_than_24_hours_is_reported_as_ended(world):
    """Order ops/mail/tool-builder/007 item 2: a chat entry 25 hours old (relative to now) without sign-out counts as ended
    (rule 15) – the run registers without the warning „must not write“ and the sheet names the entry as stale/ended."""
    w = world
    state = os.path.join(w['k4'], 'ops', 'state', 'runner.md')
    open(state, 'a').write('\n## Active\n\n- Runner_1 · chat · since %s (measured) · model x · effort y · run –\n' % since(25))
    sh('git', 'commit', '-qam', 'old chat', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-130000', '--kind', 'run',
                    '--run-id', 'AgencyRun-20261125-1300')
    assert code == 0 and s['active'].startswith('registered')
    assert not any('must not write' in n for n in s['notes'])
    assert any(n.startswith('stale, ended by the 24-hour rule: Runner_1 since') for n in s['notes'])
    # a new chat is not blocked by the old chat entry, only by the active run
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_2', '--kind', 'chat', '--check-only')
    assert code == 3 and 'Runner_Lauf_20261125-130000' in s['active']


def test_stale_entry_does_not_block(world):
    w = world
    state = os.path.join(w['k4'], 'ops', 'state', 'runner.md')
    open(state, 'a').write('\n## Active\n\n- Runner_Lauf_20261120-100000 · run · since 2026-11-20 10:00:00 CET (measured) · model x · effort y · run R\n')
    sh('git', 'commit', '-qam', 'old run', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-140000', '--kind', 'run')
    assert code == 0 and any('stale' in n for n in s['notes'])


def test_lessons_file_not_named_in_staende(world):
    """STÄNDE says „E-000, solange die Datei fehlt“, the file betrieb/<role>-erfahrungen.md exists by now."""
    w = world
    open(os.path.join(w['c1'], 'betrieb/rollen/token-meter.md'), 'w').write(
        'ROLLE: x\nSTÄNDE:        Erfahrungsstand: E-000, solange die Datei fehlt\nPOSTFACH:      '
        'owner/archive_repo/post/token_meter/\nDIENST: –\n')
    open(os.path.join(w['c1'], 'betrieb/token-meter-erfahrungen.md'), 'w').write('## E-001 a\n## E-003 c\n')
    code, s = start(w, 'open', '--agent', 'token-meter', '--instance', 'Token_Meter_1', '--kind', 'chat', '--check-only')
    assert code == 0 and s['versions']['lessons'] == 'E-003'


def test_models_note_and_read_list(world):
    """B2: haiku/max is not free although MODELS.md names it; B3: no path twice under read."""
    code, s = start(world, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat',
                    '--model', 'haiku', '--effort', 'max', '--check-only')
    assert code == 0 and 'needs approval' in s['model']
    code, s = start(world, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat',
                    '--model', 'claude-opus-5-5', '--effort', 'high', '--check-only')
    assert 'free (MODELS.md)' in s['model'] and len(s['read']) == len(set(s['read']))


def test_free_form_active_lines_are_shown(world):
    """Rule_Keeper 108 S1: older free-form lines under "## Active instances" are listed for a check by hand."""
    w = world
    state = os.path.join(w['k4'], 'ops', 'state', 'runner.md')
    open(state, 'a').write('\n## Active instances\n- Chat Runner_1: registered since 2026-11-20 09:47:19 CET (measured)\n'
                           '  continuation line\n- Runner_Lauf_20261125-100000 (Run 016, this move)\n\n## Other\n- not active\n')
    sh('git', 'commit', '-qam', 'free form', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-140000', '--kind', 'run',
                    '--check-only')
    assert code == 0 and len(s['active_unparsed']) == 2 and any('free-form' in n for n in s['notes'])


def test_after_go_log_is_k_number(world):
    """0.1.3 (Rule_Keeper 113): after the go the sheet names the newest K-NNN of CHANGELOG.md, not „L-083“ of its head."""
    w = world
    open(os.path.join(w['k4'], 'AGENTS.md'), 'w').write('# AGENTS.md\n\nVersion: 4.0 (in force)\n')
    open(os.path.join(w['k4'], 'CHANGELOG.md'), 'w').write('# log\n\nVorgeschichte (L-001 bis L-083).\n\nK-008 go\nK-007 x\n')
    open(os.path.join(w['k4'], 'agents', 'tool-master.md'), 'a').write('\nIN FORCE\n')
    os.makedirs(os.path.join(w['k4'], 'ops', 'state'), exist_ok=True)
    open(os.path.join(w['k4'], 'ops', 'state', 'tool-master.md'), 'w').write('# state\n')
    sh('git', 'add', '-A', cwd=w['k4'])
    sh('git', 'commit', '-qm', 'go', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat', '--check-only')
    assert code == 0 and s['versions']['log'] == 'K-008' and s['versions']['rules'].startswith('4.0')


def test_after_go_not_moved_uses_old_role_file(world):
    """0.1.3 (umzug.md 4.3): after the go an agent without IN FORCE file and state file keeps its old role file as definition
    and registers by hand; its inbox is ops/mail/<name>/."""
    w = world
    open(os.path.join(w['k4'], 'AGENTS.md'), 'w').write('# AGENTS.md\n\nVersion: 4.0 (in force)\n')
    sh('git', 'add', '-A', cwd=w['k4'])
    sh('git', 'commit', '-qm', 'go', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'token-meter', '--instance', 'Token_Meter_1', '--kind', 'chat', '--check-only')
    assert code == 0 and 'not moved yet' in s['active'] and s['read'][2].endswith('betrieb/rollen/token-meter.md') and 'ops/mail/token-meter' in s['active']
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-210000', '--kind', 'run',
                    '--check-only')
    assert code == 0 and 'not moved' not in s['active'] and s['read'][2].endswith('agents/runner.md')


def test_free_form_lines_in_text_output(world):
    """0.1.4 (Tool_Master 118 B2): the text sheet prints the free-form lines themselves."""
    w = world
    state = os.path.join(w['k4'], 'ops', 'state', 'runner.md')
    open(state, 'a').write('\n## Active instances\n- Chat Runner_1: registered since 2026-11-20 09:47:19\n- old line two\n')
    sh('git', 'commit', '-qam', 'free form', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    r = subprocess.run([sys.executable, '-I', START, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261125-140000',
                        '--kind', 'run', '--check-only', '--repo', w['k4'], '--old-repos', w['old']],
                       capture_output=True, text=True)
    assert r.returncode == 0 and '- Chat Runner_1: registered since' in r.stdout and '- old line two' in r.stdout


def test_auto_instance_and_run_id_for_a_run(world):
    """0.1.5 (operator 20:51): start measures the start time of a run and builds its IDs."""
    code, s = start(world, 'open', '--agent', 'runner', '--instance', 'auto', '--kind', 'run', '--run-id', 'auto',
                    '--check-only')
    import re
    assert code == 0 and re.fullmatch(r'Runner_Lauf_\d{8}-\d{6}', s['start'])
    code, s = start(world, 'open', '--agent', 'runner', '--instance', 'auto', '--kind', 'chat', '--check-only')
    assert code == 2


def go_world(w, extra=None):
    open(os.path.join(w['k4'], 'AGENTS.md'), 'w').write('# AGENTS.md\n\nVersion: 4.1 (in force)\n')
    open(os.path.join(w['k4'], 'CHANGELOG.md'), 'w').write('# log\n\nK-011 x\n')
    for rel, text in (extra or {}).items():
        os.makedirs(os.path.dirname(os.path.join(w['k4'], rel)), exist_ok=True)
        open(os.path.join(w['k4'], rel), 'w').write(text)
    sh('git', 'add', '-A', cwd=w['k4'])
    sh('git', 'commit', '-qm', 'go', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])


def test_active_anchor_ignores_wrapped_text_line(world):
    """0.1.6 (item 2a; Gotcha 18, ops/mail/tool-master/089 C): a wrapped text line that begins with „## Active“ is not the
    heading – the registration lands under the real „## Active“ section, and the text block is not read as that section."""
    w = world
    state = os.path.join(w['k4'], 'ops', 'state', 'runner.md')
    open(state, 'a').write('\nSome text that wraps so that the next line starts with the heading word:\n'
                           '## Active entries are written by skill start, never by hand.\n- not an entry\n\n'
                           '## Active\n\n- Runner_Lauf_20261125-100000 · run · since 2026-11-25 10:00:00 CET (measured) · '
                           'model x · effort y · run R – ended 2026-11-25 10:05:00 CET (measured)\n\n## Later\n- other\n')
    sh('git', 'commit', '-qam', 'wrapped line', cwd=w['k4'])
    sh('git', 'push', '-q', 'origin', 'main', cwd=w['k4'])
    code, s = start(w, 'open', '--agent', 'runner', '--instance', 'Runner_Lauf_20261126-070000', '--kind', 'run')
    assert code == 0 and s['active'].startswith('registered') and 'active_unparsed' not in s
    lines = open(state).read().split('\n')
    mine = next(i for i, ln in enumerate(lines) if ln.startswith('- Runner_Lauf_20261126-070000'))
    assert lines[mine - 1].startswith('- Runner_Lauf_20261125-100000') and lines.index('## Active') < mine < lines.index('## Later')


def test_unknown_effort_is_recorded_not_refused(world):
    """0.1.6 (item 2b; Gotcha 19, ops/mail/tool-master/073 item 4): effort „unknown“ reads as recorded, not as not free."""
    code, s = start(world, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat',
                    '--model', 'opus', '--check-only')
    assert code == 0 and s['model'] == 'opus / unknown (not named in the start text) – recorded (rule 14)'
    code, s = start(world, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat',
                    '--model', 'haiku', '--effort', 'unknown', '--check-only')
    assert 'recorded (rule 14)' in s['model'] and 'model haiku not free' in s['model']
    code, s = start(world, 'open', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--kind', 'chat',
                    '--model', 'opus', '--effort', 'max', '--check-only')
    assert s['model'].endswith('not free – needs approval (rule 14)')


def test_new_agent_gets_state_file(world):
    """0.1.6 (item 2c; Gotcha 20): after the go an agent whose agents/<name>.md is IN FORCE, without old role file and without
    state file, gets ops/state/<name>.md with its „## Active“ line, committed with its Instanz line; close works."""
    w = world
    open(os.path.join(w['k4'], 'agents', 'README.md'), 'a').write('| tool-builder | 0 council | K4 `agents/` | written | – |\n')
    go_world(w, {'agents/tool-builder.md': '---\nname: tool-builder\n---\n\n**Status of this file:** IN FORCE since 2026-11-26.\n'})
    code, s = start(w, 'open', '--agent', 'tool-builder', '--instance', 'Tool_Builder_Lauf_20261126-070000', '--kind', 'run',
                    '--check-only')
    assert code == 0 and 'open creates' in s['active']
    assert not os.path.exists(os.path.join(w['k4'], 'ops', 'state', 'tool-builder.md'))
    code, s = start(w, 'open', '--agent', 'tool-builder', '--instance', 'Tool_Builder_Lauf_20261126-070000', '--kind', 'run',
                    '--model', 'opus', '--effort', 'high', '--run-id', 'AgencyRun-20261126-0700')
    assert code == 0 and s['active'].startswith('registered') and any('state file created' in n for n in s['notes'])
    txt = open(os.path.join(w['k4'], 'ops', 'state', 'tool-builder.md')).read()
    assert '## Active' in txt and '- Tool_Builder_Lauf_20261126-070000 · run · since ' in txt
    log = sh('git', '--git-dir', w['k4b'], 'log', '-1', '--name-only', '--format=%B', 'main')
    assert 'Instanz: Tool_Builder_Lauf_20261126-070000' in log and 'ops/state/tool-builder.md' in log
    code, s = start(w, 'open', '--agent', 'tool-builder', '--instance', 'Tool_Builder_2', '--kind', 'chat')
    assert code == 3
    code, s = start(w, 'close', '--agent', 'tool-builder', '--instance', 'Tool_Builder_Lauf_20261126-070000')
    assert code == 0 and s['active'] == 'signed out'
    # an agent file that is NOT IN FORCE gets no state file (exit 1 as before)
    open(os.path.join(w['k4'], 'agents', 'README.md'), 'a').write('| new-one | 0 council | K4 `agents/` | written | – |\n')
    go_world(w, {'agents/new-one.md': '---\nname: new-one\n---\n\n**Status of this file:** NOT IN FORCE.\n'})
    code, s = start(w, 'open', '--agent', 'new-one', '--instance', 'New_One_Lauf_20261126-070100', '--kind', 'run')
    assert code == 1 and not os.path.exists(os.path.join(w['k4'], 'ops', 'state', 'new-one.md'))



def test_installed_copy_knows_its_agents(world):
    """B2 (agencylib 0.2.6; ops/mail/tool-master/103 item 2, order ops/mail/tool-builder/005 item 4): in an installed copy
    (agency-install.json) start --check-only finds the agent of the copy's agents/ and lists its inbox; was exit 2
    „unknown agent“ (3-column agents/README.md of Project_Repo)."""
    sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'mail', 'scripts', 'tests')))
    from test_mail import installed_copy
    cp = installed_copy(world)
    r = subprocess.run([sys.executable, '-I', START, 'open', '--check-only', '--agent', 'project-secretary', '--kind', 'run',
                        '--instance', 'project_secretary_Lauf_20261126-092500', '--repo', cp, '--old-repos', '',
                        '--format', 'json'], capture_output=True, text=True, env=dict(os.environ, TZ='UTC'))
    assert r.returncode == 0, r.stdout + r.stderr
    s = json.loads(r.stdout.strip().split('\n')[-1])
    assert s['versions']['rules'] == '4.1 (test)' and s['versions']['log'] == 'K-014'
    assert [m['number'] for m in s['open_mail']] == ['001']
    assert s['read'][2] == os.path.join(cp, 'agents', 'project-secretary.md')
