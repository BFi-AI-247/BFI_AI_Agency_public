"""Tests for council-run scripts/plan.py (skill council-run 0.2).

Run: python3 -I -m unittest discover -s <skill>/tests -v
Each case in post/tool_master/046 point 2 has its own test (names start with test_046_); the answers of
specification 0.3 (post/tool_master/050: F1, F3, A5) have tests named test_050_; the gotcha of Rule_Keeper_1
(post/tool_master/054: K4 ops/queue/<agent>/ against von: <ID>) has tests named test_054_.
"""
import importlib.util, io, json, os, shutil, sys, tempfile, unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('plan', os.path.join(HERE, '..', 'scripts', 'plan.py'))
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)


def need(id_, rolle, von='Secretary_1', **kw):
    lines = ['id: %s' % id_, 'von: %s' % von, 'rolle: %s' % rolle, 'was: %s' % kw.pop('was', 'point ' + id_)]
    for k, v in kw.items():
        lines.append('%s: %s' % (k, v))
    return '\n'.join(lines) + '\n'


def count(**boxes):
    """count(project_agent_a=('Project-Agent-A', [('041', 'Auftrag', 'Secretary_1')]))"""
    out = {'postfaecher': {}}
    for box, (rolle, msgs) in boxes.items():
        out['postfaecher'][box] = {
            'zuordnung': {'rolle': rolle, 'rollendatei': 'x'} if rolle else None, 'instanz': None,
            'nachrichten': [{'datei': '%s_von_x_thema.md' % nr, 'nummer': nr, 'art': art,
                             'datum': '2026-11-2%d 10:00:00 CET (gemessen)' % (i % 4), 'von': von, 'thema': 't'}
                            for i, (nr, art, von) in enumerate(msgs)]}
    return out


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.journal = os.path.join(self.dir, 'run-journal')
        os.makedirs(os.path.join(self.journal, 'runner'))

    def tearDown(self):
        shutil.rmtree(self.dir)

    def put(self, announcer, name, text):
        d = os.path.join(self.journal, announcer)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), 'w', encoding='utf-8') as f:
            f.write(text)

    def run_plan(self, state=None, cnt=None, parallel=1, limit=10, **kw):
        needs, errors = plan.read_journal(self.journal, {'secretary_1', 'project_secretary_1'})
        return plan.make_plan(needs, errors, state or {}, cnt, parallel, limit, **kw)

    @staticmethod
    def waves(p):
        return [[(s['role'], [x['id'] for x in s['points']]) for s in w['starts']] for w in p['waves']]

    @staticmethod
    def open_ids(p):
        return {o['id']: o['reason'] for o in p['open']}


class Test046(Base):
    def test_046_merge_same_role(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Project-Agent-A'))
        self.put('project_secretary_1', 'b.md', need('20261125-ny-01', 'ProjectAgentA', von='project_secretary_1'))
        p = self.run_plan(parallel=2)
        self.assertEqual(len(p['waves']), 1)
        self.assertEqual(len(p['waves'][0]['starts']), 1)
        self.assertEqual(sorted(self.waves(p)[0][0][1]), ['20261125-ny-01', '20261125-s-01'])

    def test_046_layers_from_needs(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master', needs='[20261125-s-01]'))
        self.put('secretary_1', 'c.md', need('20261125-s-03', 'Token_Meter', needs='[20261125-s-02]'))
        p = self.run_plan(parallel=3)
        self.assertEqual(self.waves(p), [[('Role_Master', ['20261125-s-01'])], [('Tool_Master', ['20261125-s-02'])],
                                         [('Token_Meter', ['20261125-s-03'])]])

    def test_046_same_role_with_needs_between_is_not_merged(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Role_Master', needs='20261125-s-01'))
        p = self.run_plan(parallel=2)
        self.assertEqual(self.waves(p), [[('Role_Master', ['20261125-s-01'])], [('Role_Master', ['20261125-s-02'])]])

    def test_046_parallel(self):
        for i, r in enumerate(['Role_Master', 'Tool_Master', 'Token_Meter', 'Blog', 'Website']):
            self.put('secretary_1', '%d.md' % i, need('20261125-s-0%d' % i, r))
        p = self.run_plan(parallel=2)
        self.assertEqual([len(w['starts']) for w in p['waves']], [2, 2, 1])

    def test_046_never_two_instances_of_a_role_in_a_wave(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Project-Agent-A'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Project-Agent-A'))
        p = self.run_plan(parallel=3, cnt=count(project_agent_a=('Project-Agent-A', [('041', 'Auftrag', 'Secretary_1')])))
        for w in p['waves']:
            roles = [plan.role_key(s['role']) for s in w['starts']]
            self.assertEqual(len(roles), len(set(roles)))
        self.assertEqual(len(p['waves']), 1)
        self.assertEqual(len(p['waves'][0]['starts'][0]['points']), 3)

    def test_046_at_most_one_project_role_per_wave(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'ProjectMate_Py'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Project-Agent-A'))
        self.put('secretary_1', 'c.md', need('20261125-s-03', 'Role_Master'))
        self.put('secretary_1', 'd.md', need('20261125-s-04', 'Blog', spur='project'))
        p = self.run_plan(parallel=3)
        for w in p['waves']:
            self.assertLessEqual(sum(1 for s in w['starts'] if s['project']), 1)
        self.assertEqual(len(p['waves']), 3)
        self.assertIn('Role_Master', [s['role'] for s in p['waves'][0]['starts']])   # others fill the places

    def test_046_limit_rest_stays_open(self):
        for i, r in enumerate(['Role_Master', 'Tool_Master', 'Token_Meter']):
            self.put('secretary_1', '%d.md' % i, need('20261125-s-0%d' % i, r))
        p = self.run_plan(parallel=1, limit=2)
        self.assertEqual(sum(len(w['starts']) for w in p['waves']), 2)
        self.assertEqual(self.open_ids(p), {'20261125-s-02': 'LIMIT 2 reached'})

    def test_046_needs_on_undelivered_need_stays_open(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master', needs='[20261125-s-01]'))
        state = {'bedarfe': {'20261125-s-01': {'status': 'geplant', 'run': 'AgencyRun-20261125-0900', 'welle': 1}}}
        p = self.run_plan(state=state, parallel=2)
        self.assertEqual(p['waves'], [])
        o = self.open_ids(p)
        self.assertIn('geplant', o['20261125-s-01'])
        self.assertEqual(o['20261125-s-02'], 'needs not delivered: 20261125-s-01')

    def test_046_needs_cut_by_limit_stays_open(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master', needs='[20261125-s-01]'))
        self.put('secretary_1', 'c.md', need('20261125-s-00', 'Blog', frist='2026-11-25'))
        p = self.run_plan(parallel=1, limit=1)
        self.assertEqual(self.waves(p), [[('Blog', ['20261125-s-00'])]])
        o = self.open_ids(p)
        self.assertEqual(o['20261125-s-01'], 'LIMIT 1 reached')
        self.assertEqual(o['20261125-s-02'], 'needs not delivered: 20261125-s-01')

    def test_046_mailbox_exclusions(self):
        cnt = count(
            regeln=('Rule_Keeper', [('101', 'Auftrag', 'Tool_Master_1')]),
            secretary=('Secretary', [('070', 'Anfrage', 'Role_Master_1')]),
            project_secretary=('project_secretary', [('002', 'Auftrag', 'Secretary_1')]),
            mistral_project=('Mistral_project', [('030', 'Auftrag', 'Secretary_1')]),
            integrity_keeper=('Integrity_Keeper', [('012', 'Auftrag', 'Secretary_1')]),
            projectc=('Projectc', [('005', 'Auftrag', 'Secretary_1')]),
            techstack=('TechStack', [('020', 'Befund', 'Integrity_Keeper_Lauf_1'),
                                     ('021', 'Auftrag', 'Integrity_Keeper_2')]),
            ohne=(None, [('001', 'Auftrag', 'Secretary_1')]),
            role_master=('Role_Master', [('043', 'Auftrag', 'Secretary_1'), ('044', 'Befund', 'Tool_Master_1')]),
            spiel=('Spiel', [('060', 'Befund', 'Tool_Master_1')]),
        )
        p = self.run_plan(cnt=cnt, parallel=5, with_findings=False)
        self.assertEqual(self.waves(p), [[('Role_Master', ['postfach:role_master'])]])
        self.assertEqual(p['waves'][0]['starts'][0]['points'][0]['nachrichten'],
                         ['post/role_master/043_von_x_thema.md'])       # finding not taken when switched off
        p2 = self.run_plan(cnt=cnt, parallel=5)                         # 0.2 default: findings count (F1)
        self.assertEqual(sorted(s['role'] for s in p2['waves'][0]['starts']), ['Role_Master', 'Spiel'])

    def test_046_checksum_stable_for_same_input(self):
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master'))
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master', needs='[]'))
        cnt = count(blog=('Blog', [('009', 'Auftrag', 'Secretary_1')]))
        p1, p2 = self.run_plan(cnt=cnt, parallel=2), self.run_plan(cnt=cnt, parallel=2)
        self.assertEqual(p1['checksum'], p2['checksum'])
        self.assertTrue(p1['checksum'].startswith('sha256:'))
        # same content in other files/order -> same checksum
        other = Base('run')
        other.setUp()
        try:
            other.put('secretary_1', 'z.md', need('20261125-s-01', 'Role_Master', needs='[]'))
            other.put('secretary_1', 'y.md', need('20261125-s-02', 'Tool_Master'))
            self.assertEqual(other.run_plan(cnt=cnt, parallel=2)['checksum'], p1['checksum'])
        finally:
            other.tearDown()
        # a different parameter or need -> different checksum
        self.assertNotEqual(self.run_plan(cnt=cnt, parallel=1)['checksum'], p1['checksum'])
        self.put('secretary_1', 'c.md', need('20261125-s-03', 'Blog'))
        self.assertNotEqual(self.run_plan(cnt=cnt, parallel=2)['checksum'], p1['checksum'])


class TestMore(Base):
    def test_order_deadline_then_project_then_oldest(self):
        self.put('secretary_1', 'a.md', need('20261120-s-01', 'Role_Master'))
        self.put('secretary_1', 'b.md', need('20261124-s-01', 'ProjectMate_Py'))
        self.put('secretary_1', 'c.md', need('20261125-s-01', 'Blog', frist='vor Demo Do 26.11.'))
        self.put('secretary_1', 'd.md', need('20261125-s-02', 'Website', frist='bald'))
        p = self.run_plan(parallel=1)
        self.assertEqual([w[0][0] for w in self.waves(p)], ['Blog', 'Website', 'ProjectMate_Py', 'Role_Master'])

    def test_delivered_need_satisfies_needs(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master', needs='20261125-s-01'))
        p = self.run_plan(state={'bedarfe': {'20261125-s-01': {'status': 'fertig'}}})
        self.assertEqual(self.waves(p), [[('Tool_Master', ['20261125-s-02'])]])
        self.assertEqual(p['done'], ['20261125-s-01'])

    def test_withdrawn_unknown_cycle_invalid(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master', zurueckgezogen='ja'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master', needs='20261125-x-99'))
        self.put('secretary_1', 'c.md', need('20261125-s-03', 'Blog', needs='20261125-s-04'))
        self.put('secretary_1', 'd.md', need('20261125-s-04', 'Website', needs='20261125-s-03'))
        self.put('secretary_1', 'e.md', need('20261125-s-05', 'Spiel', von='project_secretary_1'))
        self.put('wer_anders', 'f.md', need('20261125-w-01', 'Spiel', von='Wer_Anders'))
        self.put('secretary_1', 'g.md', 'id: 20261125-s-07\nvon: Secretary_1\n')
        p = self.run_plan(parallel=3)
        self.assertEqual(p['waves'], [])
        self.assertEqual(p['withdrawn'], ['20261125-s-01'])
        o = self.open_ids(p)
        self.assertEqual(o['20261125-s-02'], 'needs unknown: 20261125-x-99')
        self.assertEqual(o['20261125-s-03'], 'needs-cycle')
        self.assertEqual(o['20261125-s-04'], 'needs-cycle')
        self.assertIn('does not match the announcer folder', o['20261125-s-05'])
        self.assertIn('announcer not allowed', o['20261125-w-01'])
        self.assertEqual(p['errors'], [{'file': os.path.join('secretary_1', 'g.md'),
                                        'error': 'missing fields: rolle, was'}])

    def test_mailbox_messages_covered_by_journal_need(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Project-Agent-A', nachrichten='post/project_agent_a/041'))
        cnt = count(project_agent_a=('Project-Agent-A', [('041', 'Auftrag', 'Secretary_1')]))
        p = self.run_plan(cnt=cnt)
        self.assertEqual(self.waves(p), [[('Project-Agent-A', ['20261125-s-01'])]])

    def test_model_rules(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Role_Master', groesse='groß'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Tool_Master', modell='sonnet medium'))
        self.put('secretary_1', 'c.md', need('20261125-s-03', 'Tool_Master', modell='opus high'))
        self.put('secretary_1', 'd.md', need('20261125-s-04', 'Blog', modell='fable high', groesse='klein'))
        p = self.run_plan(parallel=3, estimate={'klein': 400000, 'mittel': 1000000, 'groß': 1800000})
        s = {x['role']: x for x in p['waves'][0]['starts']}
        self.assertEqual((s['Role_Master']['model'], s['Role_Master']['effort']), ('opus', 'high'))
        self.assertEqual((s['Tool_Master']['model'], s['Tool_Master']['effort']), ('opus', 'high'))
        self.assertTrue(s['Blog']['approval_needed'])
        self.assertEqual(p['estimate_total'], 1800000 + 1000000 + 400000)

    def test_cli_text_and_json(self):
        self.put('secretary_1', 'a.md', '```text\n' + need('20261125-s-01', 'Role_Master') +
                 'needs: []    # nothing before\n```\n')
        with open(os.path.join(self.dir, 'count.json'), 'w') as f:
            json.dump(count(blog=('Blog', [('009', 'Auftrag', 'Secretary_1')])), f)
        buf = io.StringIO()
        with redirect_stdout(buf):
            plan.main(['--journal', self.journal, '--zaehlung', os.path.join(self.dir, 'count.json'),
                       '--parallel', '2', '--format', 'text'])
        text = buf.getvalue()
        self.assertIn('Welle 1', text)
        self.assertIn('[Postfach] 009', text)
        buf = io.StringIO()
        with redirect_stdout(buf):
            plan.main(['--journal', self.journal, '--parallel', '2'])
        self.assertEqual(json.loads(buf.getvalue())['waves'][0]['starts'][0]['role'], 'Role_Master')


class Test050(Base):
    def test_050_f1_findings_default_and_kind_shown(self):
        cnt = count(role_master=('Role_Master', [('043', 'Auftrag (Secretary gibt Aufträge)', 'Secretary_1'),
                                                 ('044', 'Befund', 'Tool_Master_1')]))
        p = self.run_plan(cnt=cnt)
        pt = p['waves'][0]['starts'][0]['points'][0]
        self.assertEqual(pt['arten'], ['Auftrag', 'Befund'])
        self.assertIn('[Postfach] 043 Auftrag 044 Befund', plan.as_text(p))

    def test_050_f1_cli_switch(self):
        with open(os.path.join(self.dir, 'count.json'), 'w') as f:
            json.dump(count(spiel=('Spiel', [('060', 'Befund', 'Tool_Master_1')])), f)
        for args, planned in (([], True), (['--ohne-befunde'], False), (['--mit-befunden'], True)):
            buf = io.StringIO()
            with redirect_stdout(buf):
                plan.main(['--journal', self.journal, '--zaehlung', os.path.join(self.dir, 'count.json')] + args)
            self.assertEqual(bool(json.loads(buf.getvalue())['waves']), planned, args)

    def test_050_f3_deadline_iso_first(self):
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Blog', frist='2026-11-26 vor Demo'))
        self.put('secretary_1', 'b.md', need('20261125-s-02', 'Website', frist='vor Demo 27.11.'))
        p = self.run_plan(parallel=1)
        self.assertEqual([w[0][0] for w in self.waves(p)], ['Blog', 'Website'])
        self.assertTrue(any('20261125-s-02: frist should start with YYYY-MM-DD' in h for h in p['hints']))
        self.assertFalse(any('20261125-s-01: frist' in h for h in p['hints']))

    def test_050_a5_exclusions(self):
        cnt = count(projectmate_doku=('ProjectMate_Doku', [('010', 'Auftrag', 'Secretary_1')]),
                    test_guide=('Test_Guide', [('003', 'Auftrag', 'project_secretary_1')]),
                    idd_paket=('IDD_Paket', [('014', 'Anfrage', 'Tool_Master_1')]))
        p = self.run_plan(cnt=cnt, parallel=3)
        self.assertEqual(self.waves(p), [[('ProjectMate_Doku', ['postfach:projectmate_doku'])]])
        self.assertTrue(any('mailbox test_guide not planned' in h for h in p['hints']))
        self.assertTrue(any('mailbox idd_paket not planned' in h for h in p['hints']))
        self.put('secretary_1', 'a.md', need('20261125-s-01', 'Test_Guide'))     # A6: explicit need still planned
        p2 = self.run_plan(parallel=1)
        self.assertEqual(self.waves(p2), [[('Test_Guide', ['20261125-s-01'])]])
        self.assertTrue(any('otherwise never started' in h for h in p2['hints']))


class Test054(Base):
    """post/tool_master/054: in K4 the journal is ops/queue/ (K-006), folders carry the agent name, needs the ID."""

    def test_054_agent_folder_passes_with_default_announcers(self):
        self.put('secretary', 'a.md', need('20261125-s-01', 'Blog', von='Secretary_1'))
        self.put('project-secretary', 'b.md', need('20261125-ny-01', 'Project-Agent-A', von='project_secretary_1'))
        needs, errors = plan.read_journal(self.journal, {'secretary', 'project-secretary'})
        self.assertEqual(errors, [])
        self.assertEqual({n['id']: n['problems'] for n in needs}, {'20261125-s-01': [], '20261125-ny-01': []})

    def test_054_wrong_agent_folder_and_unknown_announcer_still_flagged(self):
        self.put('secretary', 'a.md', need('20261125-s-01', 'Blog', von='project_secretary_1'))
        self.put('wer-anders', 'b.md', need('20261125-w-01', 'Blog', von='Wer_Anders_1'))
        needs, _ = plan.read_journal(self.journal, {'secretary', 'project-secretary'})
        p = {n['id']: ' '.join(n['problems']) for n in needs}
        self.assertIn('does not match the announcer folder', p['20261125-s-01'])
        self.assertIn('announcer not allowed', p['20261125-w-01'])

    def test_054_agent_of(self):
        self.assertEqual(plan.agent_of('project_secretary_1'), 'project-secretary')
        self.assertEqual(plan.agent_of('Secretary_Lauf_20261125-150217'), 'secretary')
        self.assertTrue(plan.announcer_allowed('Secretary_1', {'secretary_1'}))   # IDs in --anmelder still work

    def test_054_main_on_ops_queue_defaults(self):
        q = os.path.join(self.dir, 'ops', 'queue')
        os.makedirs(os.path.join(q, 'runner'))
        os.makedirs(os.path.join(q, 'project-secretary'))
        with open(os.path.join(q, 'project-secretary', 'n.md'), 'w', encoding='utf-8') as f:
            f.write(need('20261125-ny-01', 'Project-Agent-A', von='project_secretary_1'))
        with open(os.path.join(q, 'runner', 'stand.json'), 'w', encoding='utf-8') as f:
            json.dump({'bedarfe': {}}, f)
        buf = io.StringIO()
        with redirect_stdout(buf):
            plan.main(['--journal', q])
        out = json.loads(buf.getvalue())
        self.assertEqual([[s['role'] for s in w['starts']] for w in out['waves']], [['Project-Agent-A']])
        self.assertEqual(out['open'], [])


if __name__ == '__main__':
    unittest.main()
