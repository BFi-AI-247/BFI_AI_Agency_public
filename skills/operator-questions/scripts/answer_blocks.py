#!/usr/bin/env python3
"""operator-questions / answer_blocks – check and print the fixed blocks of an answer to the operator.

Skill operator-questions 0.1 (built by Tool_Builder_Lauf_20261127-124757, run AgencyRun-20261127-1211, need
ops/queue/secretary/20261126-sec-28; operator, chat Secretary_3, 27.11.2026 06:3x: "Wir brauchen bitte eine andere Art,
wie Du mir Fragen stellst. Du bist etwa zu "techy" … So etwas als eigenen Abschnitt, wenn möglich mit 3-5 Zeilen
beschreiben. Wenn nötig länger."; rule 8; lesson E-019 of secretary: path first for location questions).

Input: one JSON file (or - for stdin), keys all optional, at least one given:

  {"explanations": [{"title": "...", "path": "optional, location questions", "lines": ["...", "..."], "long": false}],
   "questions":    [{"q": "one line, plain words", "recommendation": "one line"}]}

Output (German, Markdown that renders in the chat): each explanation as its own block, the questions last as one section
"Fragen an Dich". The script refuses what the formats forbid (exit 2, nothing printed): more than 3 questions, a question
without a recommendation, a question or recommendation of more than one line, an explanation without a title or lines,
an explanation of fewer than 3 or more than 5 lines (without a path; with "long": true any length from 3 lines) or, with
a path, of more than 3 lines. Plain-words hints (message numbers, paths, hashes in the text) go to stderr and do not
change the exit code, except with --strict (exit 1, nothing printed). The signature (rule 13, skill sign) is not added here.
"""
import argparse
import json
import re
import sys

VERSION = '0.1'
MAX_QUESTIONS = 3
MIN_LINES, MAX_LINES = 3, 5
MAX_LINES_WITH_PATH = 3          # path first, then one to three lines of context (E-019: "ein Satz Kontext")
TECH = [
    (re.compile(r'(?<![\w./-])\d{3}(?![\w./:-])'), 'a bare three-digit number (a message number?)'),
    (re.compile(r'\b(?:ops|skills|agents|checks|docs)/'), 'a repository path'),
    (re.compile(r'\bsha256\b|\b[0-9a-f]{7,40}\b'), 'a hash'),
    (re.compile(r'\bK4\b'), '"K4"'),
]


class Bad(Exception):
    pass


def one_line(value, what):
    if not isinstance(value, str) or not value.strip():
        raise Bad('%s is empty' % what)
    if '\n' in value or '\r' in value:
        raise Bad('%s must be one line' % what)
    return value.strip()


def hints_for(text, where):
    out = []
    for rx, name in TECH:
        m = rx.search(text)
        if m:
            out.append('Klartext: %s contains %s ("%s") – say it in words the operator uses' % (where, name, m.group(0)))
    return out


def explanation(e, n):
    where = 'explanation %d' % n
    if not isinstance(e, dict):
        raise Bad('%s is not an object' % where)
    title = one_line(e.get('title'), where + ' title')
    lines = e.get('lines')
    if not isinstance(lines, list) or not lines:
        raise Bad('%s has no lines' % where)
    lines = [one_line(x, '%s line %d' % (where, i + 1)) for i, x in enumerate(lines)]
    path = e.get('path')
    path = one_line(path, where + ' path') if path is not None else None
    if path is not None:
        if len(lines) > MAX_LINES_WITH_PATH:
            raise Bad('%s: with a path at most %d lines of context follow it (path first, then a sentence)'
                      % (where, MAX_LINES_WITH_PATH))
    else:
        if len(lines) < MIN_LINES:
            raise Bad('%s has %d lines; an explanation has %d to %d' % (where, len(lines), MIN_LINES, MAX_LINES))
        if len(lines) > MAX_LINES and not e.get('long'):
            raise Bad('%s has %d lines; more than %d only with "long": true (operator: "Wenn nötig länger")'
                      % (where, len(lines), MAX_LINES))
    out = ['### Erklärung: ' + title]
    if path is not None:
        out.append('Pfad: `%s`' % path)
    out += lines
    hints = []
    for i, x in enumerate(lines):
        hints += hints_for(x, '%s line %d' % (where, i + 1))
    return '\n'.join(out), hints


def questions_section(qs):
    if not isinstance(qs, list) or not qs:
        raise Bad('"questions" is empty – no question, no section')
    if len(qs) > MAX_QUESTIONS:
        raise Bad('%d questions; rule 8 allows at most %d, each with a recommendation' % (len(qs), MAX_QUESTIONS))
    out, hints = ['### Fragen an Dich'], []
    for i, q in enumerate(qs, 1):
        where = 'question %d' % i
        if not isinstance(q, dict):
            raise Bad('%s is not an object' % where)
        text = one_line(q.get('q'), where)
        rec = one_line(q.get('recommendation'), where + ' recommendation')
        out.append('%d. %s' % (i, text))
        out.append('   Empfehlung: %s' % rec)
        hints += hints_for(text, where) + hints_for(rec, where + ' recommendation')
    return '\n'.join(out), hints


def render(doc):
    if not isinstance(doc, dict):
        raise Bad('the input is not a JSON object')
    unknown = sorted(set(doc) - {'explanations', 'questions'})
    if unknown:
        raise Bad('unknown keys: %s' % ', '.join(unknown))
    if not doc.get('explanations') and not doc.get('questions'):
        raise Bad('nothing to print: give "explanations" and/or "questions"')
    blocks, hints = [], []
    exps = doc.get('explanations') or []
    if not isinstance(exps, list):
        raise Bad('"explanations" must be a list')
    for n, e in enumerate(exps, 1):
        b, h = explanation(e, n)
        blocks.append(b)
        hints += h
    if doc.get('questions') is not None and doc.get('questions') != []:
        b, h = questions_section(doc['questions'])
        blocks.append(b)
        hints += h
    return '\n\n'.join(blocks), hints


def main(argv=None):
    ap = argparse.ArgumentParser(description='operator-questions answer_blocks: the fixed blocks of an answer')
    ap.add_argument('--file', required=True, help='JSON input, or - for stdin')
    ap.add_argument('--strict', action='store_true', help='plain-words hints become an error (exit 1)')
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        raw = sys.stdin.read() if a.file == '-' else open(a.file, encoding='utf-8').read()
        doc = json.loads(raw)
    except (OSError, ValueError) as e:
        print('answer_blocks: cannot read the input: %s' % e, file=sys.stderr)
        return 2
    try:
        text, hints = render(doc)
    except Bad as e:
        print('answer_blocks: %s' % e, file=sys.stderr)
        return 2
    for h in hints:
        print(h, file=sys.stderr)
    if hints and a.strict:
        return 1
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
