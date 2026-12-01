"""Tests of skills/operator-questions/scripts/plan_display.py (references/build.md). Made-up needs only.

The world is a temporary K4: ops/queue/secretary/ with need files and a start statement, and the real plan.py of
skills/council-run (the script runs it as a subprocess, so the tests prove the two fit together).
"""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(os.path.join(HERE, '..', 'plan_display.py'))
PLAN_PY = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'council-run', 'scripts', 'plan.py'))
sys.path.insert(0, os.path.join(HERE, '..'))
import plan_display as P  # noqa: E402


def need(folder, nid, rolle, was, needs='[]', spur='privat', modell='sonnet high', groesse='mittel', extra=''):
    text = ('id: %s\nvon: Secretary_3\nrolle: %s\nwas: %s\nneeds: %s\nspur: %s\nmodell: %s\ngroesse: %s\n%s'
            % (nid, rolle, was, needs, spur, modell, groesse, extra))
    with open(os.path.join(folder, nid + '.md'), 'w', encoding='utf-8') as fh:
        fh.write(text)


@pytest.fixture
def world(tmp_path):
    q = tmp_path / 'ops' / 'queue' / 'secretary'
    q.mkdir(parents=True)
    need(q, '20300101-a1', 'projectd', 'Build the first thing (extra words in brackets): and a long tail of text that goes on')
    need(q, '20300101-a2', 'role-master', 'Add the entry for one skill - with details', groesse='klein')
    need(q, '20300101-a3', 'role-master', 'Create one more agent file', groesse='klein')
    need(q, '20300101-n1', 'project-agent-a', 'N1 - carried from project_secretary_1 (K4 ops/mail/secretary/206): P99 on a branch, NO merge - findings',
         spur='project', modell='opus high', groesse='groß')
    need(q, '20300101-n2', 'projectmate-py', 'Second project part of the work', needs='[20300101-n1]', spur='project',
         modell='opus high', groesse='groß')
    (q / 'start-001.md').write_text('# Run 001\nPlan: PARALLEL 4, LIMIT 10, checksum sha256:%s\n' % ('0' * 64), encoding='utf-8')
    return tmp_path


def run(world, *args, expect=0):
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--repo', str(world), '--plan-py', PLAN_PY] + list(args),
                       capture_output=True, text=True)
    assert r.returncode == expect, (r.returncode, r.stdout, r.stderr)
    return r


def test_header_and_waves_in_the_fixed_format(world):
    out = run(world).stdout.splitlines()
    assert out[0].startswith('Plan ') and out[0].endswith(' · PARALLEL 4 · LIMIT 10')
    assert len(out[0].split(' ')[1]) == 12
    assert 'Welle 1' in out and 'Welle 2' in out
    assert out.index('Welle 1') < out.index('Welle 2')


def test_one_line_per_start_none_longer_than_width(world):
    for width in (100, 60, 45):
        out = run(world, '--width', str(width)).stdout.splitlines()
        starts = [l for l in out if l.startswith('  ')]
        assert len(starts) == 4                    # projectd, role-master, project-agent-a | projectmate-py (wave 2)
        assert all(len(l) <= width for l in out), [l for l in out if len(l) > width]
        assert all('\n' not in l for l in starts)


def test_no_padding_no_double_spaces(world):
    out = run(world).stdout
    assert '  ·' not in out and '·  ' not in out
    for l in out.splitlines():
        assert l == l.rstrip()


def test_line_form_role_model_project_ids_task(world):
    out = run(world).stdout.splitlines()
    project = [l for l in out if l.startswith('  project-agent-a')][0]
    assert project.startswith('  project-agent-a · opus high · project · 20300101-n1 · ')
    assert 'P99 on a branch, NO merge' in project          # the provenance clause is dropped, the brackets too
    projectd = [l for l in out if l.startswith('  projectd')][0]
    assert projectd.startswith('  projectd · sonnet high · 20300101-a1 · Build the first thing')
    assert 'extra words' not in projectd


def test_second_project_start_waits_in_wave_two(world):
    out = run(world).stdout.splitlines()
    assert out.index('  projectmate-py · opus high · project · 20300101-n2 · Second project part of the work') > out.index('Welle 2')


def test_merged_needs_share_the_date_part_and_show_the_count(world):
    out = run(world).stdout.splitlines()
    rm = [l for l in out if l.startswith('  role-master')][0]
    assert ' · 20300101-a2, a3 · ' in rm
    assert rm.endswith('(+1)')


def test_many_ids_on_a_narrow_line_become_first_plus_count(world):
    out = run(world, '--width', '55').stdout.splitlines()
    rm = [l for l in out if l.startswith('  role-master')][0]
    assert '20300101-a2 +1' in rm
    assert len(rm) <= 55


def test_size_only_with_the_flag(world):
    assert 'groß' not in run(world).stdout
    out = run(world, '--size').stdout
    assert '  project-agent-a · opus high · groß · project · ' in out


def test_long_task_is_cut_at_a_word_boundary_with_ellipsis(world):
    need(world / 'ops' / 'queue' / 'secretary', '20300101-a9', 'tech-stack',
         'Write the complete reference files for every single tool of the web toolset including the feedback base')
    out = run(world, '--width', '70').stdout.splitlines()
    line = [l for l in out if l.startswith('  tech-stack')][0]
    assert len(line) <= 70 and line.endswith('…')
    kept = line[:-1].split(' · ')[-1]
    assert 'Write the complete reference files for every single tool of the web toolset including the feedback base'.startswith(kept)
    assert not kept.endswith(' ')
    # the same line at 100 characters is cut later, and at 200 not at all
    assert len([l for l in run(world, '--width', '200').stdout.splitlines() if l.startswith('  tech-stack')][0]) < 200


def test_parameters_come_from_the_start_statement_and_flags_override(world):
    assert 'PARALLEL 4 · LIMIT 10' in run(world).stdout
    out = run(world, '--parallel', '1', '--limit', '2').stdout
    assert 'PARALLEL 1 · LIMIT 2' in out
    assert 'Offen' in out                                    # what does not fit stays open, and is shown


def test_no_start_statement_and_no_flags_is_exit_2(world):
    os.remove(world / 'ops' / 'queue' / 'secretary' / 'start-001.md')
    r = run(world, expect=2)
    assert 'PARALLEL and LIMIT' in r.stderr and r.stdout == ''
    assert 'PARALLEL 2 · LIMIT 5' in run(world, '--parallel', '2', '--limit', '5').stdout


def test_start_statements_are_not_journal_errors(world):
    assert 'Fehler im Journal' not in run(world).stdout
    (world / 'ops' / 'queue' / 'secretary' / 'broken.md').write_text('no fields here\n', encoding='utf-8')
    out = run(world).stdout
    errors = out.split('Fehler im Journal')[1].split('Hinweis')[0]
    assert 'broken.md' in errors and 'start-001.md' not in errors


def test_note_when_the_plan_differs_from_the_start_statement(world):
    out = run(world).stdout.splitlines()
    assert out[-1].startswith('Hinweis: start-001.md nennt 000000000000')
    sha = [l for l in out if l.startswith('Plan ')][0].split(' ')[1]
    # a statement that names the right checksum gets no note: read the full checksum from plan.py
    full = json.loads(subprocess.run([sys.executable, '-I', PLAN_PY, '--journal', str(world / 'ops' / 'queue'),
                                      '--parallel', '4', '--limit', '10', '--format', 'json'],
                                     capture_output=True, text=True).stdout)['checksum'][7:]
    assert full.startswith(sha)
    (world / 'ops' / 'queue' / 'secretary' / 'start-001.md').write_text(
        'PARALLEL 4, LIMIT 10, checksum sha256:%s\n' % full, encoding='utf-8')
    assert 'Hinweis' not in run(world).stdout


def test_same_checksum_as_plan_py(world):
    full = json.loads(subprocess.run([sys.executable, '-I', PLAN_PY, '--journal', str(world / 'ops' / 'queue'),
                                      '--parallel', '4', '--limit', '10', '--format', 'json'],
                                     capture_output=True, text=True).stdout)['checksum']
    assert run(world).stdout.startswith('Plan %s · PARALLEL 4 · LIMIT 10' % full[7:19])


def test_empty_plan(world):
    for f in (world / 'ops' / 'queue' / 'secretary').glob('2030*'):
        f.unlink()
    out = run(world).stdout
    assert 'Keine Starts geplant.' in out and 'Welle' not in out


def test_plan_py_missing_or_failing_is_exit_1(world):
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--repo', str(world), '--plan-py', str(world / 'nope.py')],
                       capture_output=True, text=True)
    assert r.returncode == 1 and 'plan.py not found' in r.stderr
    bad = world / 'bad.py'
    bad.write_text('import sys; sys.exit(3)\n', encoding='utf-8')
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--repo', str(world), '--plan-py', str(bad)],
                       capture_output=True, text=True)
    assert r.returncode == 1 and 'plan.py failed (exit 3)' in r.stderr


def test_usage_errors_are_exit_2(world):
    run(world, '--width', '10', expect=2)
    run(world, '--bogus', expect=2)


def test_nothing_is_written(world):
    before = sorted(str(p) for p in world.rglob('*'))
    run(world)
    assert sorted(str(p) for p in world.rglob('*')) == before


def test_short_task_unit():
    assert P.short_task('N1 - carried from project_secretary_1 (K4 x): P23 on branch, NO merge - more') == 'P23 on branch, NO merge'
    assert P.short_task('Short - and then the second clause is longer') == 'Short – and then the second clause is longer'
    assert P.short_task('Do it (a (b) c): now with words') == 'Do it – now with words'
    assert P.fit('abc def ghi', 8) == 'abc def…'
    assert P.fit('abc', 8) == 'abc' and P.fit('abcdef', 1) == '…' and P.fit('abc', 0) == ''


def test_short_ids_unit():
    assert P.short_ids(['20261126-sec-24', '20261126-sec-27']) == '20261126-sec-24, sec-27'
    assert P.short_ids(['20261126-sec-24', '20261127-n1']) == '20261126-sec-24, 20261127-n1'
    assert P.short_ids(['one']) == 'one'


def test_fit_line_guard():
    assert len(P.fit_line('x' * 300, 100)) == 100 and P.fit_line('x' * 300, 100).endswith('…')
