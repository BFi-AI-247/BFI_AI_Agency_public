"""Tests of skills/operator-questions/scripts/answer_blocks.py (references/build.md)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(os.path.join(HERE, '..', 'answer_blocks.py'))


def run(tmp_path, doc, *args, expect=0, raw=None):
    f = tmp_path / 'in.json'
    f.write_text(raw if raw is not None else json.dumps(doc), encoding='utf-8')
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--file', str(f)] + list(args), capture_output=True, text=True)
    assert r.returncode == expect, (r.returncode, r.stdout, r.stderr)
    return r


LINES3 = ['Eine Zeile.', 'Noch eine.', 'Und die dritte.']


def test_explanation_block_and_questions_section(tmp_path):
    doc = {'explanations': [{'title': 'Was ist das', 'lines': LINES3}],
           'questions': [{'q': 'Soll es so bleiben?', 'recommendation': 'Ja.'}]}
    out = run(tmp_path, doc).stdout
    assert out == ('### Erklärung: Was ist das\nEine Zeile.\nNoch eine.\nUnd die dritte.\n\n'
                   '### Fragen an Dich\n1. Soll es so bleiben?\n   Empfehlung: Ja.\n')


def test_explanations_come_first_questions_last_whatever_the_key_order(tmp_path):
    raw = json.dumps({'questions': [{'q': 'Q?', 'recommendation': 'R'}], 'explanations': [{'title': 'T', 'lines': LINES3}]})
    out = run(tmp_path, None, raw=raw).stdout
    assert out.index('### Erklärung') < out.index('### Fragen an Dich')


def test_location_answer_path_first_then_context(tmp_path):
    out = run(tmp_path, {'explanations': [{'title': 'Wo liegen die Tests', 'path': 'a/b/c', 'lines': ['Dort liegen sie.']}]}).stdout
    assert out.splitlines()[:3] == ['### Erklärung: Wo liegen die Tests', 'Pfad: `a/b/c`', 'Dort liegen sie.']


def test_path_with_more_than_three_lines_is_refused(tmp_path):
    r = run(tmp_path, {'explanations': [{'title': 'T', 'path': 'p', 'lines': ['a', 'b', 'c', 'd']}]}, expect=2)
    assert 'path' in r.stderr and r.stdout == ''


def test_line_counts_three_to_five_or_long(tmp_path):
    run(tmp_path, {'explanations': [{'title': 'T', 'lines': ['a', 'b']}]}, expect=2)
    run(tmp_path, {'explanations': [{'title': 'T', 'lines': list('abcde')}]})
    r = run(tmp_path, {'explanations': [{'title': 'T', 'lines': list('abcdef')}]}, expect=2)
    assert 'long' in r.stderr
    out = run(tmp_path, {'explanations': [{'title': 'T', 'lines': list('abcdefgh'), 'long': True}]}).stdout
    assert out.splitlines() == ['### Erklärung: T'] + list('abcdefgh')


def test_at_most_three_questions_each_with_a_recommendation(tmp_path):
    q = {'q': 'Q?', 'recommendation': 'R'}
    run(tmp_path, {'questions': [q, q, q]})
    r = run(tmp_path, {'questions': [q, q, q, q]}, expect=2)
    assert 'rule 8' in r.stderr and r.stdout == ''
    run(tmp_path, {'questions': [{'q': 'Q?'}]}, expect=2)
    run(tmp_path, {'questions': [{'q': 'Q?', 'recommendation': '  '}]}, expect=2)


def test_question_and_recommendation_are_one_line(tmp_path):
    run(tmp_path, {'questions': [{'q': 'a\nb', 'recommendation': 'R'}]}, expect=2)
    run(tmp_path, {'questions': [{'q': 'a', 'recommendation': 'R\nS'}]}, expect=2)


def test_no_question_no_section(tmp_path):
    out = run(tmp_path, {'explanations': [{'title': 'T', 'lines': LINES3}], 'questions': []}).stdout
    assert 'Fragen an Dich' not in out
    run(tmp_path, {'questions': []}, expect=2)
    run(tmp_path, {}, expect=2)


def test_bad_input_is_exit_2_and_prints_nothing(tmp_path):
    for raw in ('not json', '[]', json.dumps({'oops': 1}), json.dumps({'explanations': 'x'}),
                json.dumps({'explanations': [{'lines': LINES3}]}), json.dumps({'explanations': [{'title': 'T'}]})):
        r = run(tmp_path, None, raw=raw, expect=2)
        assert r.stdout == ''
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--file', str(tmp_path / 'missing.json')], capture_output=True, text=True)
    assert r.returncode == 2
    r = subprocess.run([sys.executable, '-I', SCRIPT], capture_output=True, text=True)
    assert r.returncode == 2


def test_plain_words_hints_go_to_stderr_and_strict_makes_them_an_error(tmp_path):
    doc = {'questions': [{'q': 'Was ist mit 083 und ops/mail/x?', 'recommendation': 'Commit abc1234 prüfen'}]}
    r = run(tmp_path, doc)
    assert r.stdout.startswith('### Fragen an Dich')
    assert r.stderr.count('Klartext') >= 3
    r = run(tmp_path, doc, '--strict', expect=1)
    assert r.stdout == ''


def test_plain_text_gives_no_hint(tmp_path):
    r = run(tmp_path, {'questions': [{'q': 'Soll der Plan so starten (7 Starts, Run 32)?', 'recommendation': 'Ja, gleich.'}]})
    assert r.stderr == ''


def test_stdin(tmp_path):
    r = subprocess.run([sys.executable, '-I', SCRIPT, '--file', '-'], input=json.dumps({'questions': [{'q': 'Q?', 'recommendation': 'R'}]}),
                       capture_output=True, text=True)
    assert r.returncode == 0 and '1. Q?' in r.stdout
