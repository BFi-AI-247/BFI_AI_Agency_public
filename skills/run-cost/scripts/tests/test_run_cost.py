"""Tests of skills/run-cost/scripts/run_cost.py – the cases of SKILL.md "Tests the script must pass" plus the cases of
order post/token_meter/014. Run: python3 -I -m unittest discover -s skills/run-cost/scripts/tests
Nothing outside a temporary folder is written; checks/run-cost.py is only read."""
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from contextlib import redirect_stdout, redirect_stderr
from unittest import mock

sys.dont_write_bytecode = True      # checks/ belongs to integrity-keeper: leave no cache there
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(HERE, '..'))
K4 = os.path.abspath(os.path.join(SCRIPTS, '..', '..', '..'))
sys.path.insert(0, SCRIPTS)
import run_cost as R  # noqa: E402
S, W = R.S, R.W

SID = 'runner-session'
RUN = 'AgencyRun-20261125-1501'
FIXED = datetime(2026, 11, 26, 5, 30, 0, tzinfo=timezone.utc)      # 06:30:00 CET


def format_check(testcase, path):
    """S8: the file passes checks/cost-format.py --file (integrity-keeper, request ops/mail/integrity-keeper/024), once it exists."""
    import subprocess
    check = os.path.join(K4, 'checks', 'cost-format.py')
    if not os.path.isfile(check):
        testcase.skipTest('checks/cost-format.py does not exist yet (integrity-keeper, request ops/mail/integrity-keeper/024)')
    r = subprocess.run([sys.executable, '-I', check, '--file', path], capture_output=True, text=True)
    testcase.assertEqual(r.returncode, 0, r.stdout + r.stderr)


def load_check():
    spec = importlib.util.spec_from_file_location('check_run_cost', os.path.join(K4, 'checks', 'run-cost.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def answer(i, model='claude-sonnet-5-5', inp=2, c5=1000, c1=0, cr=10000, out=100):
    u = {'input_tokens': inp, 'cache_creation_input_tokens': c5 + c1, 'cache_read_input_tokens': cr, 'output_tokens': out,
         'cache_creation': {'ephemeral_5m_input_tokens': c5, 'ephemeral_1h_input_tokens': c1}}
    return json.dumps({'timestamp': '2026-11-25T10:00:%02d.000Z' % i, 'uuid': 'u%d' % i,
                       'message': {'id': 'm%d' % i, 'role': 'assistant', 'model': model, 'usage': u, 'content': []}})


ONE = round(2 + 1000 * 1.25 + 10000 * 0.05 + 100 * 5)    # one Sonnet answer: 2252


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


class World(unittest.TestCase):
    go = True

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.k4 = os.path.join(self.tmp.name, 'private-source-repo')
        os.makedirs(os.path.join(self.k4, 'agents'))
        if self.go:
            write(os.path.join(self.k4, 'AGENTS.md'), ['# Kanon 4.0'])
        self.projects = os.path.join(self.tmp.name, 'projects')
        for p in (mock.patch.object(S, 'PROJECTS', self.projects), mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': SID})):
            p.start()
            self.addCleanup(p.stop)

    def agent_file(self, aid, lines, description='X Lauf', finished=False, model='sonnet'):
        p = os.path.join(self.projects, '-home', SID, 'subagents', 'agent-%s.jsonl' % aid)
        write(p, lines)
        meta = {'description': description, 'model': model, 'effort': 'high'}
        if finished:
            meta['finished'] = True
        write(p[:-len('.jsonl')] + '.meta.json', [json.dumps(meta)])
        return p

    def rc(self, *argv, run=True):
        """run=True: `agent` calls get --run-id (format 1: a run needs its RUN-ID, S6) unless the test passes it itself."""
        argv = list(argv)
        if run and argv[:1] == ['agent'] and '--run-id' not in argv:
            argv += ['--run-id', RUN]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = R.main(argv + ['--repo', self.k4])
        return code, out.getvalue() + err.getvalue()

    def cost(self, agent, instance):
        return os.path.join(self.k4, 'ops', 'runs', agent, instance + '.md')

    def frozen(self):
        orig = S.berlin
        p = mock.patch.object(S, 'berlin', lambda now=None: orig(FIXED if now is None else now))
        p.start()
        self.addCleanup(p.stop)

    def fixture(self, name, text):
        """The committed copy in tests/fixtures/ must equal what the script writes (fixed clock); UPDATE_FIXTURES=1 rewrites it."""
        p = os.path.join(HERE, 'fixtures', name)
        if os.environ.get('UPDATE_FIXTURES') or not os.path.isfile(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        self.assertEqual(read(p), text, 'fixture %s differs from what run_cost.py writes – UPDATE_FIXTURES=1 rewrites it' % name)


IK = 'Integrity_Keeper_Lauf_20261125-150217'


class Choice(World):
    def test_unfinished_one_taken_two_unfinished_exit_2_with_line(self):
        self.agent_file('a1', [answer(1)], 'Tool_Master Lauf', finished=True)
        self.agent_file('a2', [answer(1), answer(2)], 'Role_Master Lauf', finished=True)
        self.agent_file('a3', [answer(1)], 'Integrity_Keeper Lauf')
        code, out = self.rc('agent', '--agent', 'integrity-keeper', '--instance', IK, '--decisions', '0')
        self.assertEqual(code, 0, out)
        self.assertIn('agent-a3.jsonl', out.splitlines()[0])
        self.assertIn('Tokens Aufruf ≈ %s' % W.dots(ONE), out.splitlines()[0])
        self.assertIn('Entscheidungen 0', out.splitlines()[0])
        self.agent_file('a4', [answer(1)], 'Project-Agent-A Lauf')
        inst = 'Integrity_Keeper_Lauf_20261125-160000'
        code, out = self.rc('agent', '--agent', 'integrity-keeper', '--instance', inst)
        self.assertEqual(code, 2, out)
        self.assertIn('Tokens: nicht gemessen', out)
        text = read(self.cost('integrity-keeper', inst))
        self.assertIn('Tokens: not measured – 2 nicht beendete Agentendateien', text)
        self.assertTrue(load_check().has_cost_line(text))

    def test_description_picks_in_a_wave(self):
        self.agent_file('a3', [answer(1)], 'Integrity_Keeper Lauf')
        self.agent_file('a4', [answer(1), answer(2)], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-150217',
                            '--description', 'Token_Meter Lauf')
        self.assertEqual(code, 0, out)
        self.assertIn('agent-a4.jsonl', out)
        self.assertIn('Tokens Aufruf ≈ %s' % W.dots(2 * ONE), out)
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-150218',
                            '--description', 'Nobody Lauf')
        self.assertEqual(code, 2, out)

    def test_agent_id(self):
        self.agent_file('a3', [answer(1)], 'A Lauf')
        self.agent_file('a4', [answer(1)], 'B Lauf')
        code, out = self.rc('agent', '--agent', 'integrity-keeper', '--instance', IK, '--agent-id', 'a4')
        self.assertEqual(code, 0, out)
        self.assertIn('agent-a4.jsonl', out)


class Models(World):
    def test_expect_sonnet_against_other_model_without_factors(self):
        self.agent_file('a1', [answer(1), answer(2, 'claude-opus-4-8')], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-150217', '--expect-model', 'sonnet')
        self.assertEqual(code, 0, out)
        self.assertIn('Tokens Aufruf ≈ %s' % W.dots(ONE), out.splitlines()[0])        # number for the known model
        self.assertIn('Hinweis: Modell: neben „sonnet“ auch', out)
        self.assertIn('claude-opus-4-8 (1)', out)
        self.assertIn('nicht gewichtet – Modell unbekannt: claude-opus-4-8: 1', out)

    def test_unknown_model_only_agent_total_unchanged(self):
        self.agent_file('a1', [answer(1)], 'Token_Meter Lauf', finished=True)
        self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-150217', '--agent-id', 'a1')
        self.agent_file('a2', [answer(1, 'claude-opus-4-8')], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-160000',
                            '--agent-id', 'a2', '--expect-model', 'sonnet')
        self.assertEqual(code, 0, out)
        first = out.splitlines()[0]
        self.assertIn('Aufruf: nicht gewichtet – Modell unbekannt (claude-opus-4-8: 1)', first)
        self.assertIn('Rolle gesamt ≈ %s' % W.dots(ONE), first)
        self.assertIn('Abweichung', out)
        self.assertIn('Tokens: call not weighted – model unknown', read(self.cost('token-meter', 'Token_Meter_Lauf_20261125-160000')))


class Runner(World):
    RUN = 'Runner_Lauf_20261125-150106'
    RUNID = 'AgencyRun-20261125-1501'

    def cost_head(self, agent, instance, model, effort, run=RUNID):
        write(self.cost(agent, instance), ['# %s – cost' % instance,
               'Agent: %s · kind: run · model: %s · effort: %s · run: %s · format: 1' % (agent, model, effort, run), ''])

    def setup_three(self):
        self.agent_file('a1', [answer(1)], finished=True)
        self.agent_file('a2', [answer(1), answer(2)], finished=True)
        self.agent_file('a3', [answer(1), answer(2), answer(3)], finished=True)
        write(os.path.join(self.projects, '-home', SID + '.jsonl'), [answer(1, 'claude-opus-5-5', c5=0)])
        self.cost_head('tool-master', 'Tool_Master_Lauf_20261125-150217', 'opus', 'high')
        self.cost_head('role-master', 'Role_Master_Lauf_20261125-150217', 'sonnet', 'high')
        write(os.path.join(self.k4, 'agents', 'tool-master.md'), ['# x'])
        write(os.path.join(self.k4, 'agents', 'role-master.md'), ['# x'])

    AGENTS = ('Tool_Master_Lauf_20261125-150217=a1@1,Role_Master_Lauf_20261125-150217=a2@1,'
              'Token_Meter_Lauf_20261125-150217=a3@2')

    def test_run_end_row_summary_with_waves_head_values_and_computed_totals(self):
        """S7: own run-end row, then `## Run <RUN-ID>` and the 9-column summary; the sums are computed."""
        self.setup_three()
        code, out = self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID, '--agents', self.AGENTS)
        self.assertEqual(code, 0, out)
        runner = 1002
        self.assertIn('Tokens Lauf gesamt ≈ %s · Agenten ≈ %s · Runner ≈ %s' % (W.dots(6 * ONE + runner), W.dots(6 * ONE), W.dots(runner)), out)
        text = read(self.cost('runner', self.RUN))
        lines = text.split('\n')
        self.assertEqual(lines[:2], ['# %s – cost' % self.RUN, 'Agent: runner · kind: run · model: unknown · effort: unknown · run: %s · format: 1' % self.RUNID])
        rows = S.read_rows(self.cost('runner', self.RUN))
        self.assertEqual([r['Kind'] for r in rows], ['run-end'])
        self.assertEqual((rows[0]['#'], rows[0]['Tokens call (weighted)'], rows[0]['Cost USD (computed)']), ('–', str(runner), '0.0040'))
        self.assertEqual(text.count('## Run '), 1)
        self.assertIn('\n## Run %s\n\n| Agent | Instance | Wave | Model / effort (start text) | Model (answers) | Requests | Tokens (weighted) | Cost USD (computed) | Note |\n' % self.RUNID, text)
        self.assertIn('| tool-master | Tool_Master_Lauf_20261125-150217 | 1 | opus / high | claude-sonnet-5-5 (1) | 1 | %d | 0.0045 | – |' % ONE, text)
        self.assertIn('| role-master | Role_Master_Lauf_20261125-150217 | 1 | sonnet / high | claude-sonnet-5-5 (2) | 2 | %d | 0.0090 | – |' % (2 * ONE), text)
        self.assertIn('| token-meter | Token_Meter_Lauf_20261125-150217 | 2 | – | claude-sonnet-5-5 (3) | 3 | %d | 0.0135 | – |' % (3 * ONE), text)
        self.assertIn('| agents total | – | – | – | – | 6 | %d | 0.0270 | – |' % (6 * ONE), text)
        self.assertIn('| runner | %s | – | unknown / unknown | claude-opus-5-5 (1) | 1 | %d | 0.0040 | without final answer |' % (self.RUN, runner), text)
        self.assertIn('| run total | – | – | – | – | 7 | %d | 0.0310 | – |' % (6 * ONE + runner), text)
        self.assertRegex(text, r'\nTokens: run total ≈ %d · agents ≈ %d · runner ≈ %d \(measured, weighted; \d\d:\d\d:\d\d\)\n$' % (6 * ONE + runner, 6 * ONE, runner))
        self.assertTrue(load_check().has_cost_line(text))
        self.assertNotRegex(text, r'(?<![\d.])\d{1,3}\.\d{3}(?![\d.])')       # no German thousands dots

    def test_missing_agent_file_row_not_measured_and_in_no_total(self):
        self.setup_three()
        code, out = self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID,
                            '--agents', 'Tool_Master_Lauf_20261125-150217=a1@1,Projectd_Lauf_20261125-150217=zz@2')
        self.assertEqual(code, 0, out)
        text = read(self.cost('runner', self.RUN))
        self.assertIn('| projectd | Projectd_Lauf_20261125-150217 | 2 | – | – | – | – | – | not measured – Agentendatei agent-zz.jsonl: 0 gefunden (erwartet 1) |', text)
        self.assertIn('| agents total | – | – | – | – | 1 | %d | 0.0045 | 1 instance(s) not measured, not in the total |' % ONE, text)
        self.assertIn('Hinweis: 1 Instanz(en) nicht gemessen', out)

    def test_runner_session_not_measured_exit_2_row_without_numbers(self):
        self.agent_file('a1', [answer(1)], finished=True)
        code, out = self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID, '--agents', 'A_Lauf_20261125-150217=a1')
        self.assertEqual(code, 2, out)
        text = read(self.cost('runner', self.RUN))
        row = S.read_rows(self.cost('runner', self.RUN))[0]
        self.assertTrue(row['Note'].startswith('not measured – Sitzung runner-session'))
        self.assertEqual(row['Tokens call (weighted)'], '–')
        self.assertIn('| run total | – | – | – | – | 1 | %d | 0.0045 | runner not measured, not in the total |' % ONE, text)

    def test_a_second_call_is_refused_the_file_stays(self):
        self.setup_three()
        self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID, '--agents', self.AGENTS)
        before = read(self.cost('runner', self.RUN))
        code, out = self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID, '--agents', self.AGENTS)
        self.assertEqual(code, 1, out)
        self.assertEqual(read(self.cost('runner', self.RUN)), before)

    def test_runner_goes_below_an_old_file_with_message_rows(self):
        """An older sign.py wrote `message` rows into the runner's file: their text stays, format 1 comes below it."""
        self.setup_three()
        old = '# %s – cost\nAgent: runner · kind: run · model: –\n\n| # | Kind |\n|---|---|\n| 001 | message |\n' % self.RUN
        os.makedirs(os.path.dirname(self.cost('runner', self.RUN)), exist_ok=True)
        with open(self.cost('runner', self.RUN), 'w', encoding='utf-8') as f:
            f.write(old)
        code, out = self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID, '--agents', self.AGENTS)
        self.assertEqual(code, 0, out)
        text = read(self.cost('runner', self.RUN))
        self.assertTrue(text.startswith(old + '\nAgent: runner · kind: run · model: unknown · effort: unknown · run: %s · format: 1\n\n| # |' % self.RUNID))

    def test_runner_head_from_the_active_line(self):
        self.setup_three()
        write(os.path.join(self.k4, 'ops', 'state', 'runner.md'), ['## Active', '- %s · run · since 2026-11-25 15:01:06 CET (measured) · model claude-opus-5-5 · effort unknown · run %s' % (self.RUN, self.RUNID)])
        code, out = self.rc('runner', '--instance', self.RUN, '--agents', self.AGENTS)           # no --run-id: the line has it
        self.assertEqual(code, 0, out)
        text = read(self.cost('runner', self.RUN))
        self.assertEqual(text.split('\n')[1], 'Agent: runner · kind: run · model: claude-opus-5-5 · effort: unknown · run: %s · format: 1' % self.RUNID)
        self.assertIn('| runner | %s | – | claude-opus-5-5 / unknown |' % self.RUN, text)

    def test_runner_id_must_be_runner(self):
        code, _ = self.rc('runner', '--instance', 'Token_Meter_1', '--run-id', 'x', '--agents', 'a=b')
        self.assertEqual(code, 1)

    def test_fixture_runner(self):
        self.frozen()
        self.setup_three()
        self.rc('runner', '--instance', self.RUN, '--run-id', self.RUNID, '--agents', self.AGENTS)
        self.fixture('runner.md', read(self.cost('runner', self.RUN)))
        format_check(self, self.cost('runner', self.RUN))


class Format1(World):
    """Skill run-cost 0.2 and sign 0.4 „Cost file – format 1“ (order ops/mail/token-meter/019, S1, S6)."""
    ID = 'Token_Meter_Lauf_20261125-150217'

    def test_head_from_arguments_when_there_is_no_active_line(self):
        self.agent_file('a1', [answer(1)], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', self.ID, '--expect-model', 'sonnet', '--effort', 'high',
                            '--run-id', 'AgencyRun-20261125-2044')
        self.assertEqual(code, 0, out)
        text = read(self.cost('token-meter', self.ID))
        self.assertEqual(text.split('\n')[:2], ['# %s – cost' % self.ID,
                         'Agent: token-meter · kind: run · model: sonnet · effort: high · run: AgencyRun-20261125-2044 · format: 1'])

    def test_head_from_the_active_line_wins_and_unknown_effort_is_not_a_dash(self):
        write(os.path.join(self.k4, 'ops', 'state', 'token-meter.md'), ['# s', '## Active',
              '- %s · run · since 2026-11-25 15:02:17 CET (measured) · model sonnet · effort unknown · run AgencyRun-20261125-2044' % self.ID])
        self.agent_file('a1', [answer(1)], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', self.ID, '--expect-model', 'opus', '--effort', 'high', run=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(read(self.cost('token-meter', self.ID)).split('\n')[1],
                         'Agent: token-meter · kind: run · model: sonnet · effort: unknown · run: AgencyRun-20261125-2044 · format: 1')
        inst2 = 'Token_Meter_Lauf_20261125-160000'
        self.agent_file('a2', [answer(1)], 'Token_Meter Lauf2')
        self.rc('agent', '--agent', 'token-meter', '--instance', inst2, '--agent-id', 'a2')
        self.assertIn('model: unknown · effort: unknown · run: %s' % RUN, read(self.cost('token-meter', inst2)))

    def test_without_run_id_and_without_an_active_line_exit_1_nothing_written(self):
        self.agent_file('a1', [answer(1)], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', self.ID, '--expect-model', 'sonnet', run=False)
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(self.cost('token-meter', self.ID)))

    def test_exactly_one_run_end_row_digits_only_tokens_line_with_decisions(self):
        self.agent_file('a1', [answer(1), answer(2, c5=0, c1=0, cr=3000)], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', self.ID, '--decisions', '2', '--task', 'wave 1')
        self.assertEqual(code, 0, out)
        path = self.cost('token-meter', self.ID)
        rows = S.read_rows(path)
        self.assertEqual([(r['Kind'], r['#']) for r in rows], [('run-end', '–')])
        r = rows[0]
        self.assertEqual((r['Requests'], r['Cache write 5m'], r['Cache write 1h'], r['Run / task']), ('2', '1000', '0', RUN + ' · wave 1'))
        self.assertEqual(r['Tokens call (weighted)'], str(ONE + round(2 + 3000 * 0.05 + 100 * 5)))
        self.assertTrue(r['Note'].endswith('without final answer'))
        text = read(path)
        self.assertRegex(text, r'\nTokens: call ≈ %d · agent total ≈ %d \(measured, weighted, without final answer; source agent file agent-a1.jsonl, \d\d:\d\d:\d\d\) · decisions 2\n$' % (
            int(r['Tokens call (weighted)']), int(r['Tokens call (weighted)'])))
        self.assertNotRegex(text, r'(?<![\d.])\d{1,3}\.\d{3}(?![\d.])')
        self.assertEqual(text.count('\nTokens:'), 1)
        self.assertNotIn('message', text)
        format_check(self, path)

    def test_unsplit_cache_write_lands_in_1h_with_the_note(self):
        lines = [json.loads(answer(1))]
        del lines[0]['message']['usage']['cache_creation']
        self.agent_file('a1', [json.dumps(lines[0])], 'Token_Meter Lauf')
        self.rc('agent', '--agent', 'token-meter', '--instance', self.ID)
        r = S.read_rows(self.cost('token-meter', self.ID))[0]
        self.assertEqual((r['Cache write 5m'], r['Cache write 1h']), ('0', '1000'))
        self.assertIn('upper bound: 1000 cache write without split counted as 1 hour (in Cache write 1h)', r['Note'])
        self.assertEqual(r['Tokens call (weighted)'], '≤ %d' % round(2 + 1000 * 2 + 10000 * 0.05 + 100 * 5))

    def test_a_second_call_for_the_same_instance_is_refused(self):
        self.agent_file('a1', [answer(1)], 'Token_Meter Lauf')
        self.rc('agent', '--agent', 'token-meter', '--instance', self.ID)
        before = read(self.cost('token-meter', self.ID))
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', self.ID)
        self.assertEqual(code, 1, out)
        self.assertEqual(read(self.cost('token-meter', self.ID)), before)

    def test_agent_total_counts_the_format_1_rows_of_all_files_of_the_agent(self):
        self.agent_file('a1', [answer(1)], 'Token_Meter Lauf', finished=True)
        self.agent_file('a2', [answer(1), answer(2)], 'Token_Meter Lauf2')
        old = self.cost('token-meter', 'Token_Meter_Lauf_20261125-100000')       # before format 1: counts in no total
        write(old, ['# x', 'Agent: token-meter · kind: run · model: sonnet', '', '| ' + ' | '.join(S.COLS) + ' |', '|' + '---|' * 15,
                    '| – | t | run-end | m | 1 | 1 | 1 | 1 | 1 | 1 | 999999 | 999999 | 1 | – | – |'])
        self.rc('agent', '--agent', 'token-meter', '--instance', self.ID, '--agent-id', 'a1')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-160000', '--agent-id', 'a2')
        r = S.read_rows(self.cost('token-meter', 'Token_Meter_Lauf_20261125-160000'))[0]
        self.assertEqual(r['Tokens agent total (weighted)'], str(3 * ONE))
        self.assertIn('Rolle gesamt ≈ %s' % W.dots(3 * ONE), out.splitlines()[0])

    def test_fixture_run(self):
        self.frozen()
        self.agent_file('a1', [answer(1), answer(2, c5=0, c1=500)], 'Token_Meter Lauf')
        self.rc('agent', '--agent', 'token-meter', '--instance', self.ID, '--expect-model', 'sonnet', '--effort', 'high', '--decisions', '0',
                '--task', 'fixture')
        self.fixture('run.md', read(self.cost('token-meter', self.ID)))
        format_check(self, self.cost('token-meter', self.ID))


class OwnSession(World):
    """022 item 3 / SKILL Gotcha 9: the run of a scheduled task has no agent file – its own session file is the source."""
    ID = 'Blog_Lauf_20261125-220459'

    def session_path(self):
        return os.path.join(self.projects, '-home', SID + '.jsonl')

    def test_own_session_is_measured_and_written_like_an_agent_file(self):
        write(self.session_path(), [answer(1), answer(2)])
        code, out = self.rc('agent', '--agent', 'blog', '--instance', self.ID, '--own-session', '--expect-model', 'sonnet', '--effort', 'high')
        self.assertEqual(code, 0, out)
        self.assertIn('Aufruf ≈ %s' % W.dots(2 * ONE), out.splitlines()[0])
        self.assertIn('Sitzungsdatei runner-session.jsonl', out.splitlines()[0])
        path = self.cost('blog', self.ID)
        r = S.read_rows(path)[0]
        self.assertEqual((r['Kind'], r['Requests'], r['Tokens call (weighted)']), ('run-end', '2', str(2 * ONE)))
        self.assertIn('own session file of a scheduled run', r['Note'])
        self.assertIn('source session file runner-session.jsonl,', read(path))
        self.assertEqual(read(path).split('\n')[1], 'Agent: blog · kind: run · model: sonnet · effort: high · run: %s · format: 1' % RUN)

    def test_own_session_without_a_session_id_is_not_measured_with_the_reason_never_estimated(self):
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': ''}):
            code, out = self.rc('agent', '--agent', 'blog', '--instance', self.ID, '--own-session')
        self.assertEqual(code, 2, out)
        self.assertIn('Tokens: nicht gemessen – keine Sitzung bekannt', out)
        r = S.read_rows(self.cost('blog', self.ID))[0]
        self.assertEqual((r['Tokens call (weighted)'], r['Cost USD (computed)']), ('–', '–'))
        self.assertTrue(r['Note'].startswith('not measured – keine Sitzung'))

    def test_session_option_picks_the_file_and_names_the_subagent_files_not_counted(self):
        write(self.session_path(), [answer(1)])
        sub = os.path.join(self.projects, '-home', SID, 'subagents', 'agent-x.jsonl')
        write(sub, [answer(1), answer(2)])
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': ''}):
            code, out = self.rc('agent', '--agent', 'blog', '--instance', self.ID, '--own-session', '--session', SID)
        self.assertEqual(code, 0, out)
        self.assertIn('Aufruf ≈ %s' % W.dots(ONE), out.splitlines()[0])                      # the agent file is not in the number
        self.assertIn('Hinweis: 1 Agentendatei(en) unter %s/subagents gehören den Instanzen' % SID, out)

    def test_a_session_file_that_starts_with_a_compaction_mark_is_marked_gap(self):
        mark = json.dumps({'type': 'system', 'subtype': 'compact_boundary', 'timestamp': '2026-11-25T09:59:00.000Z'})
        write(self.session_path(), [mark, answer(1)])
        code, out = self.rc('agent', '--agent', 'blog', '--instance', self.ID, '--own-session')
        self.assertEqual(code, 0, out)
        r = S.read_rows(self.cost('blog', self.ID))[0]
        self.assertEqual(r['Tokens call (weighted)'], '%d + gap' % ONE)
        self.assertIn('gap: file restarts at a compaction (2026-11-25T09:59:00.000Z); the part before it is not measured', r['Note'])
        self.assertIn('Aufruf ≈ %s + Lücke' % W.dots(ONE), out.splitlines()[0])
        self.assertIn('call ≈ %d + gap' % ONE, read(self.cost('blog', self.ID)))

    def test_own_session_excludes_agent_file_options_and_session_needs_it(self):
        self.assertEqual(self.rc('agent', '--agent', 'blog', '--instance', self.ID, '--own-session', '--agent-id', 'a')[0], 1)
        self.assertEqual(self.rc('agent', '--agent', 'blog', '--instance', self.ID, '--session', SID)[0], 1)


class Check(World):
    """The written file passes checks/run-cost.py --force for that instance."""

    def test_written_file_passes_the_check(self):
        self.agent_file('a1', [answer(1)], 'Integrity_Keeper Lauf')
        self.rc('agent', '--agent', 'integrity-keeper', '--instance', IK, '--decisions', '1')
        check = load_check()
        inst = check.instances_of('x\n\nInstanz: ' + IK)
        self.assertEqual(check.problems_for(self.k4, inst), [])
        self.assertIn('· decisions 1', read(self.cost('integrity-keeper', IK)))

    def test_project_agent_a_passes_run_cost(self):
        self.agent_file('a1', [answer(1)], 'ProjectAgentA Lauf')
        code, out = self.rc('agent', '--agent', 'project-agent-a', '--instance', 'ProjectAgentA_Lauf_20261125-130042')
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(self.cost('project-agent-a', 'ProjectAgentA_Lauf_20261125-130042')))

    def test_project_agent_a_found_by_the_check(self):
        """Gotcha 4: checks/run-cost.py once derived "projectagenta" from the ID and looked in ops/runs/projectagenta/ – a defect
        of the check (maintainer integrity-keeper), fixed in Run 018 (post/secretary/099); the marker "expected failure" was
        removed in Run 020 (post/token_meter/015)."""
        self.agent_file('a1', [answer(1)], 'ProjectAgentA Lauf')
        self.rc('agent', '--agent', 'project-agent-a', '--instance', 'ProjectAgentA_Lauf_20261125-130042')
        check = load_check()
        self.assertEqual(check.problems_for(self.k4, check.instances_of('x\n\nInstanz: ProjectAgentA_Lauf_20261125-130042')), [])


class Usage(World):
    def test_mode_missing_and_wrong_id(self):
        self.assertEqual(self.rc()[0], 1)
        self.assertEqual(self.rc('agent', '--agent', 'token-meter', '--instance', 'Tool_Master_1')[0], 1)
        self.assertEqual(self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_1', '--agent-id', 'a', '--description', 'b')[0], 1)


class UntilTheGo(World):
    go = False

    def setUp(self):
        super().setUp()
        self.dig = os.path.join(self.tmp.name, 'legacy-rules-repo')
        self.log = os.path.join(self.tmp.name, 'argv.json')
        write(os.path.join(self.dig, 'token-meter', 'messen.py'), [
            'import json',
            'def main(argv):',
            '    json.dump(argv, open(%r, "w"))' % self.log,
            '    print("Fußzeile: Tokens Aufruf ≈ 9 · Rolle gesamt ≈ 9 (gemessen, gewichtet, ohne Schlussantwort; Quelle Sitzungsprotokoll, Agentendatei)")',
            '    return 0'])

    def test_agent_through_messen_lauf_nothing_in_k4(self):
        self.agent_file('a7', [answer(1)], 'Token_Meter Lauf')
        code, out = self.rc('agent', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20261125-150217',
                            '--description', 'Token_Meter Lauf', '--run-id', 'R', '--decisions', '0')
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith('Tokens Aufruf ≈ 9 · Rolle gesamt ≈ 9'), out)
        self.assertIn('Entscheidungen 0', out.splitlines()[0])
        with open(self.log, encoding='utf-8') as f:
            argv = json.load(f)
        self.assertEqual(argv[:7], ['lauf', '--rolle', 'token-meter', '--kennung', 'Token_Meter_Lauf_20261125-150217', '--agent', 'a7'])
        self.assertIn('--anhaengen', argv)
        self.assertFalse(os.path.exists(os.path.join(self.k4, 'ops')))

    def test_runner_is_a_pilot(self):
        write(os.path.join(self.k4, 'agents', 'runner.md'), ['**Status of this file:** IN FORCE for this agent since Run 016'])
        self.agent_file('a1', [answer(1)], finished=True)
        write(os.path.join(self.projects, '-home', SID + '.jsonl'), [answer(1)])
        code, out = self.rc('runner', '--instance', 'Runner_Lauf_20261125-150106', '--run-id', 'R', '--agents', 'A_1=a1')
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(self.cost('runner', 'Runner_Lauf_20261125-150106')))


if __name__ == '__main__':
    unittest.main()
