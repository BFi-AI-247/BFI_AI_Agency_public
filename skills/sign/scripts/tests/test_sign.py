"""Tests of skills/sign/scripts/sign.py and weights.py – the cases of skills/sign/references/build.md "Tests the script must pass" plus the cases
of orders post/token_meter/014 and 016 (--from). Run: python3 -I -m unittest discover -s skills/sign/scripts/tests
Nothing outside a temporary folder is written."""
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from unittest import mock

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, SCRIPTS)
import sign as S  # noqa: E402
import weights as W  # noqa: E402

SID = 'sess-1'


def answer(i, model='claude-sonnet-5-5', inp=2, c5=1000, c1=0, cr=10000, out=100, split=True, t=None):
    u = {'input_tokens': inp, 'cache_creation_input_tokens': c5 + c1, 'cache_read_input_tokens': cr, 'output_tokens': out}
    if split:
        u['cache_creation'] = {'ephemeral_5m_input_tokens': c5, 'ephemeral_1h_input_tokens': c1}
    return json.dumps({'timestamp': t or '2026-11-25T10:00:%02d.000Z' % i, 'uuid': 'u%d' % i,
                       'message': {'id': 'm%d' % i, 'role': 'assistant', 'model': model, 'usage': u, 'content': []}})


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


class World(unittest.TestCase):
    """A K4 clone after the go (AGENTS.md exists) and a projects folder with one session file."""
    go = True

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.k4 = os.path.join(self.tmp.name, 'private-source-repo')
        os.makedirs(os.path.join(self.k4, 'agents'))
        if self.go:
            write(os.path.join(self.k4, 'AGENTS.md'), ['# Kanon 4.0'])
        self.projects = os.path.join(self.tmp.name, 'projects')
        self.session = os.path.join(self.projects, '-home', SID + '.jsonl')
        patches = [mock.patch.object(S, 'PROJECTS', self.projects),
                   mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': SID})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def sign(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = S.main(list(argv) + ['--repo', self.k4])
        return code, out.getvalue() + err.getvalue()

    def cost(self, agent, instance):
        return os.path.join(self.k4, 'ops', 'runs', agent, instance + '.md')


class Counter(World):
    def test_three_chat_calls_then_a_second_instance_starts_at_001(self):
        lines = [answer(1)]
        signs = []
        for i in range(3):
            write(self.session, lines)
            code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--k', '0')
            self.assertEqual(code, 0, out)
            signs.append(out.splitlines()[0])
            lines.append(answer(len(lines) + 1))
        self.assertEqual([s.split(' · ')[1] for s in signs], ['#001', '#002', '#003'])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_2')
        self.assertTrue(out.startswith('Rule_Keeper_2 · #001 · '), out)
        rows = S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))
        self.assertEqual([r['Kind'] for r in rows], ['answer', 'answer', 'answer'])

    def test_run_counter_from_the_signatures_in_ops_mail_of_k4_and_old_repos_no_file(self):
        """S2: a run whose ID signs two messages (one in a repo of --old-repos) gets #003; no row, no file."""
        rid = 'Rule_Keeper_Lauf_20261125-130042'
        write(os.path.join(self.k4, 'ops', 'mail', 'secretary', '001_x.md'), ['Nummer: 1', '', '%s · #001 · K0 · 2026-11-25 13:01:00 CET (gemessen)' % rid])
        ny = os.path.join(self.tmp.name, 'Project_Repo')
        write(os.path.join(ny, 'ops', 'mail', 'project-secretary', '004_x.md'), ['%s · #002 · K0 · x' % rid, 'Rule_Keeper_Lauf_20261125-130043 · #009 · K0 · x'])
        code, out = self.sign('run', '--agent', 'rule-keeper', '--instance', rid, '--old-repos', ny)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#003')
        self.assertIn('Tokens: am Ende des Laufs (run-cost)', out.splitlines()[0])
        self.assertIn('K? (nicht prüfbar)', out.splitlines()[0])
        self.assertFalse(os.path.exists(os.path.join(self.k4, 'ops', 'runs')))
        code, out = self.sign('run', '--agent', 'rule-keeper', '--instance', rid)       # without the clone: only K4 counts
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#002')
        code, out = self.sign('run', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_Lauf_20261126-000000')
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#001')                   # another run starts at #001

    def test_dry_run_writes_nothing(self):
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--dry-run')
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(self.cost('rule-keeper', 'Rule_Keeper_1')))


class From(World):
    """--from N (post/token_meter/016, SKILL.md 0.2): the first signature of an instance gets #N, the count goes on."""

    def test_from_412_without_cost_file_then_413(self):
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--k', '0', '--from', '412')
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#412')
        write(self.session, [answer(1), answer(2)])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--k', '0')
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#413')
        rows = S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))
        self.assertEqual([r['#'] for r in rows], ['412', '413'])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#414')

    def test_from_when_the_file_has_a_signature_row_exit_1_file_unchanged(self):
        write(self.session, [answer(1)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        before = read(self.cost('rule-keeper', 'Rule_Keeper_1'))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = S.main(['chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--from', '50', '--repo', self.k4])
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), '')                       # nothing printed, like "wrong usage"
        self.assertIn('--from', err.getvalue())
        self.assertEqual(read(self.cost('rule-keeper', 'Rule_Keeper_1')), before)

    def test_from_for_a_run_that_has_signed_in_ops_mail_is_refused(self):
        rid = 'Rule_Keeper_Lauf_20261125-130042'
        write(os.path.join(self.k4, 'ops', 'mail', 'secretary', '001_x.md'), ['%s · #004 · K0 · x' % rid])
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = S.main(['run', '--agent', 'rule-keeper', '--instance', rid, '--from', '9', '--repo', self.k4])
        self.assertEqual((code, out.getvalue()), (1, ''))

    def test_all_three_modes(self):
        code, out = self.sign('run', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_Lauf_20261125-130042', '--from', '5')
        self.assertEqual((code, out.splitlines()[0].split(' · ')[1]), (0, '#005'))
        self.assertFalse(os.path.exists(self.cost('rule-keeper', 'Rule_Keeper_Lauf_20261125-130042')))
        code, out = self.sign('app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 's',
                              '--requests', '1', '--input', '1', '--cache-write', '1', '--cache-read', '1', '--output', '1',
                              '--from', '30')
        self.assertEqual((code, out.splitlines()[0].split(' · ')[1]), (0, '#030'))
        code, out = self.sign('app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 's',
                              '--requests', '2', '--input', '2', '--cache-write', '2', '--cache-read', '2', '--output', '2')
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#031')

    def test_from_must_be_a_whole_number_from_1(self):
        for bad in ('0', '-3', 'x', '1.5'):
            code, out = self.sign('run', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--from', bad)
            self.assertEqual(code, 1, bad)
        self.assertFalse(os.path.exists(self.cost('rule-keeper', 'Rule_Keeper_1')))

    def test_from_with_dry_run_prints_and_writes_nothing(self):
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--from', '412', '--dry-run')
        self.assertEqual((code, out.splitlines()[0].split(' · ')[1]), (0, '#412'))
        self.assertFalse(os.path.exists(self.cost('rule-keeper', 'Rule_Keeper_1')))


class Weighting(unittest.TestCase):
    """The hand-computed cases of token-meter 0.3 (test_messen.py), now through weights.py."""

    def w(self, lines):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'a.jsonl')
            write(p, lines)
            return W.weigh(W.read_answers(p)[0])

    def test_opus_with_one_hour_cache(self):
        r = self.w([answer(1, 'claude-opus-5-5', c5=0, c1=2000)])
        self.assertEqual(r['weighted'], round(2 + 2000 * 2 + 10000 * 0.05 + 100 * 5))   # 5002
        self.assertEqual(r['usd'], round(5002 * 4 / 1e6, 4))
        self.assertFalse(r['upper'])

    def test_sonnet_five_minutes_and_fable_in_one_file(self):
        r = self.w([answer(1, 'claude-sonnet-5-5', c5=1000), answer(2, 'claude-fable-5-2', c5=1000, cr=40000)])
        sonnet = 2 + 1000 * 1.25 + 10000 * 0.05 + 100 * 5        # 2252
        fable = 2 + 1000 * 1.25 + 40000 * 0.025 + 100 * 5      # 2752
        self.assertEqual(r['weighted'], round(sonnet + fable))

    def test_without_cache_creation_upper_bound(self):
        r = self.w([answer(1, split=False)])
        self.assertTrue(r['upper'])
        self.assertEqual(r['weighted'], round(2 + 1000 * 2 + 10000 * 0.05 + 100 * 5))
        self.assertEqual(r['low'], round(2 + 1000 * 1.25 + 10000 * 0.05 + 100 * 5))

    def test_unknown_model_no_number_answers_without_tokens_block_nothing(self):
        r = self.w([answer(1, 'claude-opus-4-8')])
        self.assertIsNone(r['weighted'])
        self.assertEqual(r['unknown'], {'claude-opus-4-8': 1})
        r = self.w([answer(1, 'claude-opus-5-5', c5=0), answer(2, 'claude-sonnet-4-6', inp=0, c5=0, cr=0, out=0)])
        self.assertEqual(r['weighted'], 1002)                    # 2 + 10000·0,05 + 100·5 (E-006)
        self.assertEqual(r['empty'], {'claude-sonnet-4-6': 1})

    def test_fallback_model_is_not_opus_5_5(self):
        self.assertEqual(W.model_key('claude-opus-5')[0], 'opus-5')
        self.assertEqual(W.model_key('claude-opus-5-5')[0], 'opus-5-5')
        self.assertEqual(W.model_key('claude-opus-5-20261001')[0], 'opus-5')      # date suffix is not another version
        self.assertEqual(W.model_key('claude-opus-5-6'), (None, None))            # a later version without a row stays unknown
        self.assertEqual(W.model_key('claude-opus-5-5-20261001')[0], 'opus-5-5')

    def test_opus_5_weighted_with_price_list_factors(self):
        # price list 2026-11-25 20:09 CET: Claude Opus 5 = input 5, 5 min 6.25, 1 h 10, read 0.50, output 25 USD/MTok
        self.assertEqual({k: W.FACTORS['opus-5'][k] for k in ('input_usd', 'cw5', 'cw1h', 'cr', 'out')},
                         {'input_usd': 5, 'cw5': 6.25 / 5, 'cw1h': 10 / 5, 'cr': 0.5 / 5, 'out': 25 / 5})
        r = self.w([answer(1, 'claude-opus-5', inp=2, c5=1000, c1=500, cr=10000, out=100)])
        self.assertEqual(r['weighted'], round(2 + 1000 * 1.25 + 500 * 2 + 10000 * 0.1 + 100 * 5))      # 3752
        self.assertEqual(r['usd'], round(3752 * 5 / 1e6, 4))
        self.assertEqual(r['unknown'], {})


class App(World):
    def app(self, *sums, extra=()):
        keys = ('--requests', '--input', '--cache-write', '--cache-read', '--output')
        argv = ['app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 'system text']
        for k, v in zip(keys, sums):
            argv += [k, str(v)]
        return self.sign(*(argv + list(extra)))

    def test_smaller_sums_without_continued_exit_2_with_continued_gap(self):
        code, out = self.app(10, 20, 1000, 20000, 500)
        self.assertEqual(code, 0, out)
        self.assertIn('Aufruf ≤', out)
        code, out = self.app(3, 6, 900, 5000, 50)
        self.assertEqual(code, 2, out)
        self.assertIn('Tokens: nicht gemessen', out.splitlines()[0])
        self.assertIn('--continued', out)
        code, out = self.app(3, 6, 900, 5000, 50, extra=('--continued', '--no-usage', '1'))
        self.assertEqual(code, 0, out)
        want = round(6 + 900 * 2 + 5000 * 0.025 + 50 * 5)
        self.assertIn('Aufruf ≤ %s + Lücke' % W.dots(want), out.splitlines()[0])
        self.assertIn('+ Lücke (gemessen', out.splitlines()[0])
        self.assertIn('#003', out.splitlines()[0])

    def test_difference_to_previous_row(self):
        self.app(10, 20, 1000, 20000, 500)
        code, out = self.app(12, 26, 3000, 60000, 700)
        want = round(6 + 2000 * 2 + 40000 * 0.025 + 200 * 5)
        self.assertIn('Aufruf ≤ %s' % W.dots(want), out.splitlines()[0])

    def test_no_usage_only_with_continued(self):
        code, out = self.app(1, 1, 1, 1, 1, extra=('--no-usage', '1'))
        self.assertEqual(code, 1)


class Pause(World):
    def test_gap_over_60_minutes_before_large_cache_write(self):
        lines = [answer(1, t='2026-11-25T08:00:00.000Z'), answer(2, c5=0, c1=346000, t='2026-11-25T09:31:00.000Z')]
        write(self.session, lines)
        code, out = self.sign('chat', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2')
        self.assertEqual(code, 0, out)
        row = S.read_rows(self.cost('idd-paket', 'IDD_Paket_2'))[-1]
        self.assertIn('after pause 91 min', row['Note'])

    def test_no_note_after_short_gap_or_small_write(self):
        write(self.session, [answer(1, t='2026-11-25T08:00:00.000Z'), answer(2, c1=346000, t='2026-11-25T08:40:00.000Z'),
                             answer(3, t='2026-11-25T10:40:00.000Z')])
        self.sign('chat', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2')
        self.assertNotIn('after pause', S.read_rows(self.cost('idd-paket', 'IDD_Paket_2'))[-1]['Note'])


class Compaction(World):
    def test_session_no_longer_continues(self):
        write(self.session, [answer(1), answer(2)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        write(self.session, [answer(7, cr=999)])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        self.assertEqual(code, 2, out)
        self.assertIn('--continued', out)
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--continued')
        self.assertEqual(code, 0, out)
        self.assertIn('+ Lücke', out.splitlines()[0])
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#003')   # the unmeasured answer counted too
        self.assertIn('+ gap', read(self.cost('rule-keeper', 'Rule_Keeper_1')))

    def test_continued_on_a_continuing_file_is_wrong_usage(self):
        write(self.session, [answer(1)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        write(self.session, [answer(1), answer(2)])
        code, _ = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--continued')
        self.assertEqual(code, 1)


class AgentTotal(World):
    def test_two_instance_files_summed_other_agent_not(self):
        write(self.session, [answer(1)])
        one = round(2 + 1000 * 1.25 + 10000 * 0.05 + 100 * 5)     # 2252
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        self.sign('chat', '--agent', 'tool-master', '--instance', 'Tool_Master_1')
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_2')
        self.assertIn('Rolle gesamt ≈ %s' % W.dots(2 * one), out.splitlines()[0])
        text = read(self.cost('rule-keeper', 'Rule_Keeper_2'))
        self.assertIn('Tokens: call ≈ %d · agent total ≈ %d (measured, weighted;' % (one, 2 * one), text)
        self.assertEqual(text.count('\nTokens:'), 1)

    def test_tokens_line_is_kept_for_the_last_row_and_passes_the_check_pattern(self):
        write(self.session, [answer(1)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        write(self.session, [answer(1), answer(2)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        text = read(self.cost('rule-keeper', 'Rule_Keeper_1'))
        self.assertEqual(text.count('\nTokens:'), 1)
        self.assertEqual(len(S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))), 2)
        self.assertIn('Tokens: call ≈ 2252 · agent total ≈ 4504 (measured, weighted;', text)


class Time(unittest.TestCase):
    def test_europe_berlin_with_tz_utc(self):
        old = os.environ.get('TZ')
        os.environ['TZ'] = 'UTC'
        time.tzset()
        try:
            winter = S.berlin(datetime(2026, 11, 25, 14, 0, 0, tzinfo=timezone.utc))
            summer = S.berlin(datetime(2026, 7, 1, 10, 0, 0, tzinfo=timezone.utc))
            self.assertEqual(S.stamp(winter), '2026-11-25 15:00:00 CET')
            self.assertEqual(S.stamp(summer), '2026-07-01 12:00:00 CEST')
            self.assertIn(S.stamp(S.berlin())[-4:].strip(), ('CET', 'CEST'))
        finally:
            if old is None:
                del os.environ['TZ']
            else:
                os.environ['TZ'] = old
            time.tzset()


class Names(World):
    def test_id_and_agent(self):
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'project-agent-a', '--instance', 'ProjectAgentA_1')
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(self.cost('project-agent-a', 'ProjectAgentA_1')))
        code, out = self.sign('run', '--agent', 'project-agent-a', '--instance', 'ProjectAgentA_Lauf_20261125-130042')
        self.assertEqual(code, 0, out)
        code, out = self.sign('chat', '--agent', 'token-meter', '--instance', 'Tool_Master_1')
        self.assertEqual((code, out.count('#')), (1, 0))

    def test_no_session_no_number_but_signature(self):
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': ''}):
            code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        self.assertEqual(code, 2)
        self.assertIn('Rule_Keeper_1 · #001 · ', out)
        # replaced in 0.5 (order 20261126-sec-12): no session known = no usage source → the line has no Tokens clause (class NoUsageSource)
        self.assertNotIn('Tokens: nicht gemessen', out.splitlines()[0])


class NoUsageSource(World):
    """sign.py 0.5, order 20261126-sec-12: an instance with no usage source at all (Mistral under fair use: no session file, no
    CLAUDE_CODE_SESSION_ID) gets a signature line without the "Tokens: …" clause; exit 2 stays, the cost row stays (rule 12).
    Every other "nicht gemessen" keeps the clause – it is a failure there."""

    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop('CLAUDE_CODE_SESSION_ID', None)

    def mistral(self, *extra, instance='Secretary_2'):
        return self.sign('chat', '--agent', 'secretary', '--instance', instance, *extra)

    def test_the_line_has_time_and_counter_but_no_tokens_clause(self):
        code, out = self.mistral()
        self.assertEqual(code, 2, out)
        first = out.splitlines()[0]
        self.assertRegex(first, r'^Secretary_2 · #001 · K\? \(nicht prüfbar\) · \d{4}-\d\d-\d\d \d\d:\d\d:\d\d CES?T \(gemessen\)$')
        self.assertNotIn('Tokens', first)
        self.assertNotIn('Rolle gesamt', first)

    def test_a_hint_line_says_why_the_clause_is_missing(self):
        code, out = self.mistral()
        hints = [l for l in out.splitlines() if l.startswith('Hinweis: Tokens-Klausel entfällt')]
        self.assertEqual(len(hints), 1, out)
        self.assertIn('keine Verbrauchsquelle', hints[0])
        self.assertIn('keine Sitzung bekannt', hints[0])

    def test_the_cost_row_and_the_tokens_line_are_still_written(self):
        self.mistral('--k', '0')
        text = read(self.cost('secretary', 'Secretary_2'))
        row = [l for l in text.splitlines() if l.startswith('| 001 ')][0]
        cells = [c.strip() for c in row.strip('|').split('|')]
        self.assertEqual(len(cells), 15)
        self.assertEqual(cells[2], 'answer')
        self.assertTrue(all(c == '–' for c in cells[3:13]), cells)
        self.assertTrue(cells[14].startswith('not measured – no usage source'), cells[14])
        self.assertTrue(cells[14].endswith('; K0'), cells[14])
        self.assertIn('Tokens: not measured – no usage source', text)
        self.assertIn('format: 1', text)

    def test_the_counter_goes_on_and_the_signature_stays_short(self):
        self.mistral()
        code, out = self.mistral()
        self.assertEqual(code, 2, out)
        self.assertIn('Secretary_2 · #002 · ', out.splitlines()[0])
        self.assertNotIn('Tokens', out.splitlines()[0])
        self.assertEqual(read(self.cost('secretary', 'Secretary_2')).count('\n| 00'), 2)

    def test_dry_run_prints_the_short_line_and_writes_nothing(self):
        code, out = self.mistral('--dry-run')
        self.assertEqual(code, 2, out)
        self.assertNotIn('Tokens', out.splitlines()[0])
        self.assertIn('dry run, nothing written', out)
        self.assertFalse(os.path.exists(self.cost('secretary', 'Secretary_2')))

    def test_a_named_session_whose_file_is_missing_keeps_the_clause(self):
        code, out = self.mistral('--session', 'no-such-session')
        self.assertEqual(code, 2, out)
        self.assertIn('Tokens: nicht gemessen – Sitzung no-such-session', out.splitlines()[0])
        self.assertNotIn('Tokens-Klausel entfällt', out)
        self.assertIn('not measured – Sitzung no-such-session', read(self.cost('secretary', 'Secretary_2')))

    def test_a_session_file_without_answers_keeps_the_clause(self):
        write(self.session, ['{}'])
        code, out = self.mistral('--session', SID)
        self.assertEqual(code, 2, out)
        self.assertIn('Tokens: nicht gemessen – keine Antwort mit usage', out.splitlines()[0])
        self.assertNotIn('Tokens-Klausel entfällt', out)

    def test_a_measured_instance_keeps_the_full_signature(self):
        write(self.session, [answer(1)])
        os.environ['CLAUDE_CODE_SESSION_ID'] = SID
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--k', '0')
        self.assertEqual(code, 0, out)
        self.assertIn(' · Tokens Aufruf ≈ ', out.splitlines()[0])
        self.assertIn('Rolle gesamt ≈ ', out.splitlines()[0])
        self.assertNotIn('Tokens-Klausel entfällt', out)

    def test_a_run_message_is_unchanged(self):
        code, out = self.sign('run', '--agent', 'secretary', '--instance', 'Secretary_Lauf_20261126-225823', '--run-id', 'AgencyRun-20261126-2256')
        self.assertEqual(code, 0, out)
        self.assertIn('Tokens: am Ende des Laufs (run-cost)', out.splitlines()[0])


class UntilTheGo(World):
    """No AGENTS.md: tokens through messen.py (stub here) into the old table, counter from archive_repo post signatures,
    nothing in K4. A pilot (agents/<name>.md IN FORCE) writes its K4 file."""
    go = False

    def setUp(self):
        super().setUp()
        root = self.tmp.name
        self.c1 = os.path.join(root, 'archive_repo')
        write(os.path.join(self.c1, 'post', 'regeln', '101_x.md'), ['Nummer: 101', '', 'Rule_Keeper_1 · #041 · K0 · 2026-11-25 10:00 CET (gemessen)'])
        write(os.path.join(self.c1, 'post', 'secretary', '090_x.md'), ['Rule_Keeper_1 · #043 · K0 · x', 'Rule_Keeper_10 · #200 · K0 · x'])
        self.dig = os.path.join(root, 'legacy-rules-repo')
        self.log = os.path.join(root, 'argv.json')
        write(os.path.join(self.dig, 'token-meter', 'messen.py'), [
            'import json',
            'def main(argv):',
            '    json.dump(argv, open(%r, "w"))' % self.log,
            '    print("Zeit: x")',
            '    print("Fußzeile: Tokens Aufruf ≈ 5 · Rolle gesamt ≈ 7 (gemessen, gewichtet, Quelle Sitzungsprotokoll)")',
            '    print("Tabellenzeile: | 1 | … |")',
            '    return 0'])

    def test_chat_through_messen_counter_from_post(self):
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--run-id', 'R-1', '--task', 'T')
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith('Rule_Keeper_1 · #044 · K? (nicht prüfbar) · '), out)
        self.assertIn('Tokens Aufruf ≈ 5 · Rolle gesamt ≈ 7', out.splitlines()[0])
        with open(self.log, encoding='utf-8') as f:
            argv = json.load(f)
        self.assertEqual(argv[:6], ['chat', '--rolle', 'rule-keeper', '--kennung', 'Rule_Keeper_1', '--neu'])
        for x in ('--anhaengen', '--run-id', '--vorhaben'):
            self.assertIn(x, argv)
        self.assertFalse(os.path.exists(os.path.join(self.k4, 'ops')))

    def test_app_and_dry_run(self):
        code, out = self.sign('app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 's',
                              '--requests', '1', '--input', '1', '--cache-write', '1', '--cache-read', '1', '--output', '1',
                              '--continued', '--dry-run')
        self.assertEqual(code, 0, out)
        with open(self.log, encoding='utf-8') as f:
            argv = json.load(f)
        self.assertEqual(argv[0], 'summen')
        self.assertIn('--fortsetzung', argv)
        self.assertNotIn('--anhaengen', argv)

    def test_from_7_for_an_id_without_signature_in_post(self):
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_2', '--from', '7')
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith('Rule_Keeper_2 · #007 · '), out)
        code, out = self.sign('run', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_Lauf_20261125-130042', '--from', '12')
        self.assertTrue(out.startswith('Rule_Keeper_Lauf_20261125-130042 · #012 · '), out)

    def test_from_with_a_signature_in_post_exit_1_nothing_called(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = S.main(['chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--from', '7', '--repo', self.k4])
        self.assertEqual((code, out.getvalue()), (1, ''))
        self.assertIn('#044', err.getvalue())                       # the highest in post is #043
        self.assertFalse(os.path.exists(self.log))                  # messen.py was not called
        self.assertFalse(os.path.exists(os.path.join(self.k4, 'ops')))

    def test_pilot_with_from_counts_in_its_k4_file(self):
        write(os.path.join(self.k4, 'agents', 'integrity-keeper.md'), ['**Status of this file:** IN FORCE for this agent since Run 016'])
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'integrity-keeper', '--instance', 'Integrity_Keeper_1', '--from', '20')
        self.assertEqual((code, out.splitlines()[0].split(' · ')[1]), (0, '#020'))
        code, out = self.sign('chat', '--agent', 'integrity-keeper', '--instance', 'Integrity_Keeper_1', '--from', '30')
        self.assertEqual(code, 1)

    def test_pilot_writes_k4(self):
        write(os.path.join(self.k4, 'agents', 'integrity-keeper.md'), ['**Status of this file:** IN FORCE for this agent since Run 016'])
        write(os.path.join(self.k4, 'agents', 'rule-keeper.md'), ['**Status of this file:** NOT IN FORCE before the go'])
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'integrity-keeper', '--instance', 'Integrity_Keeper_1')
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(self.cost('integrity-keeper', 'Integrity_Keeper_1')))
        self.assertTrue(S.k4_writes(self.k4, 'integrity-keeper'))
        self.assertFalse(S.k4_writes(self.k4, 'rule-keeper'))


def mark(ts):
    """A compaction mark line of a session file (assumed format, weights.compaction_marks)."""
    return json.dumps({'type': 'system', 'subtype': 'compact_boundary', 'timestamp': ts, 'uuid': 'c-' + ts})


def numbers_only(text):
    """The number cells of every format-1 row: digits only (S3), apart from the allowed `≤ ` prefix and ` + gap` suffix."""
    bad = []
    for line in text.split('\n'):
        c = S.cells(line) if line.startswith('|') else []
        if len(c) != 15 or c == S.COLS or S.is_sep(c):
            continue
        r = dict(zip(S.COLS, c))
        for k in ('Requests', 'Input', 'Cache write 5m', 'Cache write 1h', 'Cache read', 'Output'):
            if r[k] != '–' and not r[k].isdigit():
                bad.append((k, r[k]))
        for k in ('Tokens call (weighted)', 'Tokens agent total (weighted)'):
            v = r[k].replace('≤ ', '').replace(' + gap', '')
            if v != '–' and not v.isdigit():
                bad.append((k, r[k]))
    return bad


FIXED = datetime(2026, 11, 26, 5, 30, 0, tzinfo=timezone.utc)      # 06:30:00 CET


def format_check(testcase, path):
    """S8: the file passes checks/cost-format.py --file (integrity-keeper, request ops/mail/integrity-keeper/024), once it exists."""
    import subprocess
    k4 = os.path.abspath(os.path.join(SCRIPTS, '..', '..', '..'))
    check = os.path.join(k4, 'checks', 'cost-format.py')
    if not os.path.isfile(check):
        testcase.skipTest('checks/cost-format.py does not exist yet (integrity-keeper, request ops/mail/integrity-keeper/024)')
    r = subprocess.run([sys.executable, '-I', check, '--file', path], capture_output=True, text=True)
    testcase.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class Format1(World):
    """Skill sign 0.4, section „Cost file – format 1“ (order ops/mail/token-meter/019, S1–S5)."""

    def active(self, agent, line):
        write(os.path.join(self.k4, 'ops', 'state', agent + '.md'), ['# state', '', '## Active', line])

    def test_head_from_the_active_line_else_arguments_else_unknown_never_dash(self):
        write(self.session, [answer(1)])
        self.active('rule-keeper', '- Rule_Keeper_1 · chat · since 2026-11-25 20:00:41 CET (measured) · model claude-opus-5-5 · effort high · run –')
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--model', 'ignored', '--effort', 'ignored')
        self.assertEqual(read(self.cost('rule-keeper', 'Rule_Keeper_1')).split('\n')[:2],
                         ['# Rule_Keeper_1 – cost', 'Agent: rule-keeper · kind: chat · model: claude-opus-5-5 · effort: high · run: – · format: 1'])
        self.sign('chat', '--agent', 'tool-master', '--instance', 'Tool_Master_1', '--model', 'opus', '--effort', 'medium')
        self.assertEqual(read(self.cost('tool-master', 'Tool_Master_1')).split('\n')[1],
                         'Agent: tool-master · kind: chat · model: opus · effort: medium · run: – · format: 1')
        self.sign('chat', '--agent', 'role-master', '--instance', 'Role_Master_1')
        self.assertEqual(read(self.cost('role-master', 'Role_Master_1')).split('\n')[1],
                         'Agent: role-master · kind: chat · model: unknown · effort: unknown · run: – · format: 1')
        self.assertEqual(read(self.cost('role-master', 'Role_Master_1')).split('\n')[2], '')
        self.assertTrue(read(self.cost('role-master', 'Role_Master_1')).split('\n')[3].startswith('| # | Time (measured) | Kind | Model |'))

    def test_head_of_a_run_takes_run_id_from_the_active_line_or_argument_else_exit_1(self):
        write(self.session, [answer(1)])
        rid = 'Token_Meter_Lauf_20261126-062722'
        code, out = self.sign('chat', '--agent', 'token-meter', '--instance', rid)
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(self.cost('token-meter', rid)))
        code, out = self.sign('chat', '--agent', 'token-meter', '--instance', rid, '--run-id', 'AgencyRun-20261126-0625')
        self.assertEqual(code, 0, out)
        self.assertEqual(read(self.cost('token-meter', rid)).split('\n')[1],
                         'Agent: token-meter · kind: run · model: unknown · effort: unknown · run: AgencyRun-20261126-0625 · format: 1')

    def test_the_row_has_15_cells_and_every_number_cell_is_digits_only(self):
        write(self.session, [answer(1, c5=1000, c1=500), answer(2)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        write(self.session, [answer(1, c5=1000, c1=500), answer(2), answer(3, 'claude-opus-4-8')])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        text = read(self.cost('rule-keeper', 'Rule_Keeper_1'))
        for line in text.split('\n'):
            if line.startswith('|'):
                self.assertEqual(len(S.cells(line)), 15, line)
        self.assertEqual(numbers_only(text), [])
        self.assertNotIn('.', ''.join(r['Tokens call (weighted)'] + r['Tokens agent total (weighted)'] for r in S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))))
        self.assertRegex(S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))[0]['Cost USD (computed)'], r'^\d+\.\d{4}$')
        format_check(self, self.cost('rule-keeper', 'Rule_Keeper_1'))

    def test_an_unsplit_cache_write_goes_into_cache_write_1h_and_the_note_names_it(self):
        write(self.session, [answer(1, split=False)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        row = S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))[0]
        self.assertEqual((row['Cache write 5m'], row['Cache write 1h']), ('0', '1000'))
        self.assertIn('upper bound: 1000 cache write without split counted as 1 hour (in Cache write 1h)', row['Note'])
        self.assertTrue(row['Tokens call (weighted)'].startswith('≤ '))
        self.assertEqual(numbers_only(read(self.cost('rule-keeper', 'Rule_Keeper_1'))), [])
        self.assertIn('Tokens: call ≤ %d · agent total ≤ %d' % (2 + 2000 + 500 + 500, 3002), read(self.cost('rule-keeper', 'Rule_Keeper_1')))

    def test_app_unsplit_cache_write_in_1h_digits_only(self):
        code, out = self.sign('app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 's',
                              '--requests', '1', '--input', '1', '--cache-write', '700', '--cache-read', '1', '--output', '1')
        row = S.read_rows(self.cost('idd-paket', 'IDD_Paket_2'))[0]
        self.assertEqual((row['Cache write 5m'], row['Cache write 1h']), ('0', '700'))
        self.assertIn('(in Cache write 1h)', row['Note'])
        self.assertEqual(row['Model'], 'fable-5-2 (from s)')
        self.assertEqual(numbers_only(read(self.cost('idd-paket', 'IDD_Paket_2'))), [])

    def test_no_new_answer_gives_call_0_and_the_note_never_a_copy_of_the_previous_row(self):
        """S4: case Rule_Keeper_1 rows 403, 404 (a copy of row 402 with `–`)."""
        write(self.session, [answer(1), answer(2)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--from', '402')
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        self.assertEqual(code, 0, out)
        self.assertIn('Tokens Aufruf ≈ 0 ·', out.splitlines()[0])
        rows = S.read_rows(self.cost('rule-keeper', 'Rule_Keeper_1'))
        self.assertEqual([r['#'] for r in rows], ['402', '403'])
        self.assertEqual(rows[1]['Tokens call (weighted)'], '0')
        self.assertEqual(rows[1]['Tokens agent total (weighted)'], rows[0]['Tokens agent total (weighted)'])
        self.assertEqual(rows[1]['Note'], 'no new answer since #402; K0')      # 0.4: the row records K (order 023)
        self.assertEqual(rows[1]['Cost USD (computed)'], '0.0000')
        for k in ('Requests', 'Input', 'Cache write 5m', 'Cache write 1h', 'Cache read', 'Output'):
            self.assertEqual(rows[1][k], rows[0][k])           # the cumulative raw values of the source
        self.assertEqual(numbers_only(read(self.cost('rule-keeper', 'Rule_Keeper_1'))), [])

    def test_app_without_new_sums_gives_0_and_the_note(self):
        args = ['app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 's',
                '--requests', '3', '--input', '3', '--cache-write', '3', '--cache-read', '3', '--output', '3']
        self.sign(*args)
        code, out = self.sign(*args)
        row = S.read_rows(self.cost('idd-paket', 'IDD_Paket_2'))[1]
        self.assertEqual((row['Tokens call (weighted)'], row['Note'].split(';')[0]), ('≤ 0', 'no new answer since #001'))

    def test_a_chat_goes_on_below_an_old_file_old_text_byte_for_byte_totals_count_only_format_1(self):
        """S5 (Secretary_1.md, Rule_Keeper_1.md): empty line, head line, empty line, new table; the old text stays; the counter goes on."""
        old = ('# Secretary_1 – cost\n\nChat with the operator. One row per answer.\n\n| # | Time (measured) | Tokens call (weighted) | Tokens role total (weighted) | Source |\n'
               '|---|---|---|---|---|\n| 157 | 2026-11-26 06:05:19 CET | 1058419 | 56482893 | x |\n| 158 | 2026-11-26 06:16:19 CET | 187231 | 56670124 | y |\n')
        p = self.cost('secretary', 'Secretary_1')
        os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8') as f:
            f.write(old)
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual((code, out.splitlines()[0].split(' · ')[1]), (0, '#159'), out)
        text = read(p)
        self.assertTrue(text.startswith(old))
        rest = text[len(old):].split('\n')
        self.assertEqual(rest[0], '')
        self.assertEqual(rest[1], 'Agent: secretary · kind: chat · model: unknown · effort: unknown · run: – · format: 1')
        self.assertEqual((rest[2], rest[3].startswith('| # | Time (measured) | Kind |')), ('', True))
        rows = S.read_rows(p)
        self.assertEqual([r['#'] for r in rows], ['159'])
        self.assertIn('first row of format 1', rows[0]['Note'])
        self.assertEqual(rows[0]['Tokens agent total (weighted)'], rows[0]['Tokens call (weighted)'])      # 1058419 etc. of the old rows do not count
        write(self.session, [answer(1), answer(2)])
        self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        text = read(p)
        self.assertTrue(text.startswith(old))
        self.assertEqual(text.count('format: 1'), 1)
        self.assertEqual([r['#'] for r in S.read_rows(p)], ['159', '160'])
        self.assertEqual(text.count('\nTokens:'), 1)
        self.assertEqual(S.agent_total(self.k4, 'secretary')[0], 2 * 2252)

    def test_old_file_with_a_cols_table_and_tokens_line_keeps_both(self):
        """Rule_Keeper_1.md: a COLS table without a format-1 head and a Tokens line – both stay, the new part comes below."""
        old = ('# Rule_Keeper_1 – cost\nAgent: rule-keeper · kind: chat · model: claude-opus-5-5 · effort: unknown · run: –\n\n'
               + '| ' + ' | '.join(S.COLS) + ' |\n|' + '---|' * 15 + '\n| 417 | 2026-11-26 06:23:50 CET | answer | claude-opus-5-5 (4) | 199 | 420 | 0 | 1645163 | 56936628 | 193945 | 116325 | 7107302 | 0.4653 | – | – |\n\n'
               'Tokens: call ≈ 116.325 · agent total ≈ 7.107.302 (measured, weighted)\n')
        p = self.cost('rule-keeper', 'Rule_Keeper_1')
        os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8') as f:
            f.write(old)
        write(self.session, [answer(1)])
        code, out = self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')
        self.assertEqual(out.splitlines()[0].split(' · ')[1], '#418', out)
        text = read(p)
        self.assertTrue(text.startswith(old))
        self.assertEqual([r['#'] for r in S.read_rows(p)], ['418'])                  # row 417 is not format 1
        self.assertEqual(len(S.read_rows(p, all_parts=True)), 2)
        self.assertEqual(S.agent_total(self.k4, 'rule-keeper')[0], 2252)

    def fixture(self, name, text):
        """The committed copy in tests/fixtures/ must equal what the script writes (fixed clock); UPDATE_FIXTURES=1 rewrites it."""
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', name)
        if os.environ.get('UPDATE_FIXTURES') or not os.path.isfile(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        self.assertEqual(read(p), text, 'fixture %s differs from what sign.py writes – UPDATE_FIXTURES=1 rewrites it' % name)

    def frozen(self):
        orig = S.berlin
        p = mock.patch.object(S, 'berlin', lambda now=None: orig(FIXED if now is None else now))
        p.start()
        self.addCleanup(p.stop)

    def test_fixture_chat(self):
        self.frozen()
        self.active('rule-keeper', '- Rule_Keeper_1 · chat · since 2026-11-26 06:00:00 CET (measured) · model claude-opus-5-5 · effort high · run –')
        write(self.session, [answer(1, 'claude-opus-5-5', c5=0, c1=2000), answer(2, 'claude-opus-5-5', c5=0, c1=500)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1', '--from', '402', '--task', 'fixture')
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')               # no new answer: call 0
        write(self.session, [answer(1, 'claude-opus-5-5', c5=0, c1=2000), answer(2, 'claude-opus-5-5', c5=0, c1=500), answer(3, split=False)])
        self.sign('chat', '--agent', 'rule-keeper', '--instance', 'Rule_Keeper_1')               # another model, unsplit cache write
        path = self.cost('rule-keeper', 'Rule_Keeper_1')
        self.fixture('chat.md', read(path))
        format_check(self, path)

    def test_fixture_chat_continued_below_an_old_file(self):
        self.frozen()
        old = ('# Secretary_1 – cost\n\nChat with the operator (older layout).\n\n| # | Time (measured) | Tokens call (weighted) | Source |\n'
               '|---|---|---|---|\n| 157 | 2026-11-26 06:05:19 CET | 1058419 | x |\n| 158 | 2026-11-26 06:16:19 CET | 187231 | y |\n')
        p = self.cost('secretary', 'Secretary_1')
        os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8') as f:
            f.write(old)
        write(self.session, [answer(1), answer(2)])
        self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1', '--model', 'claude-opus-5-5')
        write(self.session, [answer(1), answer(2), answer(3)])
        self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.fixture('chat_continued_below_old_file.md', read(p))
        format_check(self, p)


class CompactionRestart(World):
    """Secretary_1 finding (ops/mail/token-meter/021): after a compaction the session file holds only the lines from the
    compaction on; the difference against the measurement before it was −19,350,323. sign.py 0.3 recognises the restart."""

    def first_measurement(self, n=6):
        write(self.session, [answer(i) for i in range(1, n + 1)])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1', '--from', '155')
        self.assertEqual(code, 0, out)

    def test_restarted_file_with_a_mark_gives_a_positive_call_marked_gap_without_continued(self):
        self.first_measurement()
        write(self.session, [mark('2026-11-25T20:29:30.000Z')] + [answer(i, cr=777, t='2026-11-25T20:35:%02d.000Z' % i) for i in (1, 2)])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(code, 0, out)
        two = round(2 + 1000 * 1.25 + 777 * 0.05 + 100 * 5) * 2
        self.assertIn('Aufruf ≈ %s + Lücke' % W.dots(two), out.splitlines()[0])
        self.assertTrue(out.splitlines()[0].startswith('Secretary_1 · #156 · '))
        rows = S.read_rows(self.cost('secretary', 'Secretary_1'))
        self.assertEqual(rows[1]['Tokens call (weighted)'], '%d + gap' % two)
        self.assertGreater(int(rows[1]['Tokens call (weighted)'].split()[0]), 0)
        self.assertIn('gap: file restarted at a compaction (2026-11-25T20:29:30.000Z); requests between #155 and the compaction not measured', rows[1]['Note'])
        self.assertEqual(rows[1]['Requests'], '2')
        self.assertEqual(rows[1]['Tokens agent total (weighted)'], '%d + gap' % (round(2 + 1000 * 1.25 + 10000 * 0.05 + 100 * 5) * 6 + two))
        self.assertEqual(numbers_only(read(self.cost('secretary', 'Secretary_1'))), [])
        self.assertIn('call ≈ %d + gap' % two, read(self.cost('secretary', 'Secretary_1')))

    def test_the_next_call_continues_normally_after_a_gap_row(self):
        self.first_measurement()
        new = [mark('2026-11-25T20:29:30.000Z'), answer(1, cr=777, t='2026-11-25T20:35:01.000Z')]
        write(self.session, new)
        self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        write(self.session, new + [answer(2, cr=777, t='2026-11-25T20:35:02.000Z')])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(code, 0, out)
        self.assertNotIn('Lücke', out.splitlines()[0].split('Aufruf')[1].split('·')[0])
        row = S.read_rows(self.cost('secretary', 'Secretary_1'))[2]
        self.assertEqual(row['Tokens call (weighted)'], str(round(2 + 1000 * 1.25 + 777 * 0.05 + 100 * 5)))

    def test_restart_without_a_mark_and_without_continued_is_still_not_measured(self):
        self.first_measurement()
        write(self.session, [answer(1, cr=777, t='2026-11-25T20:35:01.000Z')])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(code, 2, out)
        self.assertIn('--continued', out)

    def test_a_file_that_starts_after_the_previous_measurement_is_a_restart_even_when_the_raw_values_match(self):
        self.first_measurement(2)
        write(self.session, [mark('2099-01-01T00:00:00.000Z')] + [answer(i, t='2099-01-01T00:00:%02d.000Z' % i) for i in (1, 2, 3)])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(code, 0, out)
        self.assertIn('+ Lücke', out.splitlines()[0])
        self.assertIn('die Datei beginnt (2099-01-01T00:00:00.000Z) nach der vorigen Messung', out)

    def test_a_mark_in_a_file_that_still_continues_changes_nothing(self):
        self.first_measurement(2)
        write(self.session, [answer(1), answer(2), mark('2026-11-25T10:05:00.000Z'), answer(3, t='2026-11-25T10:06:00.000Z')])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(code, 0, out)
        self.assertNotIn('Lücke', out)
        self.assertEqual(S.read_rows(self.cost('secretary', 'Secretary_1'))[1]['Tokens call (weighted)'], '2252')

    def test_compaction_info_of_weights(self):
        write(self.session, [mark('2026-11-25T20:29:30.000Z'), answer(1, t='2026-11-25T20:35:01.000Z')])
        info = W.compaction_info(self.session)
        self.assertEqual((info['marks'], info['at_start'], info['first_ts'], info['last']), (1, True, '2026-11-25T20:29:30.000Z', '2026-11-25T20:29:30.000Z'))
        write(self.session, [answer(1), mark('2026-11-25T10:05:00.000Z')])
        self.assertEqual(W.compaction_info(self.session)['at_start'], False)


def boundary(ts):
    """A compaction in a session file as the finding (ops/mail/token-meter/021) describes it: a `compact_boundary` record, then the
    summary record of the same compaction. ASSUMPTION: no compacted session file was available when this was built (order 023
    FAIL-MODE) – the field names are those of the finding."""
    return [json.dumps({'type': 'system', 'subtype': 'compact_boundary', 'timestamp': ts, 'uuid': 'b-' + ts}),
            json.dumps({'type': 'user', 'isCompactSummary': True, 'timestamp': ts, 'uuid': 's-' + ts,
                        'message': {'role': 'user', 'content': 'summary'}})]


class KFromSessionFile(World):
    """Order 023 (tool-master 073 items 1-3): K in mode chat = compact_boundary records of the session file + --k-base."""

    def first(self, *extra, lines=None):
        write(self.session, lines if lines is not None else [answer(1), answer(2)])
        return self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1', '--from', '10', *extra)

    def k_of(self, out):
        return out.splitlines()[0].split(' · ')[2]

    def note_of(self):
        return S.read_rows(self.cost('secretary', 'Secretary_1'))[-1]['Note']

    def test_zero_one_and_two_compactions_with_their_summary_records_give_k0_k1_k2(self):
        for n, lines in ((0, [answer(1)]),
                         (1, boundary('2026-11-25T09:00:00.000Z') + [answer(1)]),
                         (2, boundary('2026-11-24T09:00:00.000Z') + [answer(1)] + boundary('2026-11-25T09:00:00.000Z') + [answer(2)])):
            with self.subTest(compactions=n):
                shutil.rmtree(os.path.join(self.k4, 'ops'), ignore_errors=True)
                code, out = self.first(lines=lines)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.k_of(out), 'K%d' % n)
                self.assertIn('K: K%d from the session file: %d compact_boundary record(s)' % (n, n), out.splitlines()[1])
                self.assertTrue(self.note_of().endswith('K%d' % n), self.note_of())

    def test_k_base_is_added(self):
        code, out = self.first('--k-base', '1', lines=boundary('2026-11-24T09:00:00.000Z') + [answer(1)] + boundary('2026-11-25T09:00:00.000Z') + [answer(2)])
        self.assertEqual((code, self.k_of(out)), (0, 'K3'))
        self.assertIn('2 compact_boundary record(s) in the session file + --k-base 1', out.splitlines()[1])

    def test_k_given_wins_and_the_output_says_so_and_what_the_file_would_give(self):
        code, out = self.first('--k', '5', lines=boundary('2026-11-25T09:00:00.000Z') + [answer(1)])
        self.assertEqual((code, self.k_of(out)), (0, 'K5'))
        self.assertEqual(out.splitlines()[1], 'K: K5 from --k (override); the session file would give K1 (1 compact_boundary record(s) in the session file + --k-base 0)')
        self.assertTrue(self.note_of().endswith('K5'))

    def test_a_file_without_records_and_k_question_mark_stays_k_unknown(self):
        code, out = self.first('--k', '?', lines=[answer(1)])
        self.assertEqual((code, self.k_of(out)), (0, 'K? (nicht prüfbar)'))
        self.assertIn('from --k (override); the session file would give K0', out.splitlines()[1])
        self.assertTrue(self.note_of().endswith('K?'))

    def test_no_session_file_without_k_is_k_unknown_and_the_signature_is_still_printed(self):
        os.environ.pop('CLAUDE_CODE_SESSION_ID', None)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('CLAUDE_CODE_SESSION_ID', None)
            code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(code, 2, out)
        self.assertIn('K? (nicht prüfbar)', out.splitlines()[0])
        self.assertIn('K: K? (nicht prüfbar) – keine Sitzung bekannt', out)
        self.assertTrue(self.note_of().endswith('K?'), self.note_of())

    def test_the_next_call_counts_again_and_a_new_compaction_raises_k(self):
        self.first(lines=[answer(1), answer(2)])
        write(self.session, [answer(1), answer(2)] + boundary('2026-11-25T11:00:00.000Z') + [answer(3, t='2026-11-25T11:01:00.000Z')])
        code, out = self.sign('chat', '--agent', 'secretary', '--instance', 'Secretary_1')
        self.assertEqual(self.k_of(out), 'K1')

    def test_modes_app_and_run_are_unchanged_k_from_k_else_unknown_no_k_line(self):
        app = ['app', '--agent', 'idd-paket', '--instance', 'IDD_Paket_2', '--model', 'fable-5-2', '--model-source', 's',
               '--requests', '3', '--input', '3', '--cache-write', '3', '--cache-read', '3', '--output', '3']
        code, out = self.sign(*app)
        self.assertEqual(self.k_of(out), 'K? (nicht prüfbar)')
        self.assertFalse(out.splitlines()[1].startswith('K:'), out)
        code, out = self.sign(*app, '--k', '2')
        self.assertEqual(self.k_of(out), 'K2')
        code, out = self.sign('run', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20260101-0000', '--run-id', 'AgencyRun-20260101-0000')
        self.assertEqual(self.k_of(out), 'K? (nicht prüfbar)')
        self.assertFalse(out.splitlines()[1].startswith('K:'), out)

    def test_k_base_wrong_usage_exit_1_nothing_written(self):
        write(self.session, [answer(1)])
        for argv in (['chat', '--k-base', '-1'], ['chat', '--k-base', 'x'], ['chat', '--k-base', '1.5']):
            code, out = self.sign(*argv[:1], '--agent', 'secretary', '--instance', 'Secretary_1', *argv[1:])
            self.assertEqual(code, 1, argv)
        code, out = self.sign('run', '--agent', 'token-meter', '--instance', 'Token_Meter_Lauf_20260101-0000', '--run-id', 'x', '--k-base', '1')
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(os.path.join(self.k4, 'ops', 'runs')))

    def test_weights_boundaries_count_only_the_boundary_records_not_their_summaries(self):
        write(self.session, boundary('2026-11-24T09:00:00.000Z') + [answer(1)] + boundary('2026-11-25T09:00:00.000Z'))
        info = W.compaction_info(self.session)
        self.assertEqual((info['boundaries'], info['marks']), (2, 4))


if __name__ == '__main__':
    unittest.main()
