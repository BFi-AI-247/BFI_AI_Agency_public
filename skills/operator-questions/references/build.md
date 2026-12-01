# operator-questions – build notes for the maintainer

Written 2026-11-27 by Tool_Builder_Lauf_20261127-124757 (need `ops/queue/secretary/20261126-sec-28`, run 032 wave 2).

## What the scripts must do

The secretary chats answer the operator in a fixed form, so that he does not have to learn a new layout every time (operator, chat
Secretary_3, 27.11.2026 06:3x: „Wir brauchen bitte eine andere Art, wie Du mir Fragen stellst. Du bist etwa zu "techy" … Ggf. lass Dir
einen Skill anlesen "Issue_2_Operator" oder so, damit das immer gleich formatiert und strukturiert ist.“).

1. `answer_blocks.py`: explanations as their own short block (3 to 5 lines; path first for a location question, lesson E-019), questions
   as the section „Fragen an Dich“ (at most 3, each with a one-line recommendation, rule 8). The script refuses what the formats forbid;
   whether the words are plain stays the model's to see.
2. `plan_display.py`: the run plan in the text form the operator approved on 27.11.2026 11:5x and corrected at 12:0x (one line per start,
   no wrapping). It runs plan.py and does not copy its rules: one reader of the journal.

## Why plan.py is a subprocess

plan.py is council-run's script (tool-builder maintains both). Its `make_plan` could be imported, but the checksum the operator sees
must be the one the start statement binds; calling the same command line as the runner makes a second set of defaults impossible.
`test_same_checksum_as_plan_py` holds both to the same number. If plan.py changes its JSON (`checksum`, `parameters`, `waves[].starts[]`
with `role`, `model`, `effort`, `size`, `project`, `points[].id`, `points[].was`, `open`, `errors`), the tests of this script are the alarm.

## Choices the order left open (the order text of sec-28 and the operator's word of 12:0x differ)

- Size: sec-28 names `role · model effort · size · [project ·] ids · task`; the operator's graphic of 12:0x has no size. Default without size,
  `--size` adds it.
- Task text: the need file has only `was:`, long and in English. The script derives the first clause (rules in `interface.md`). A short
  German task line per need would be better; that is a field in the need format (council-run, secretary's files) and not decided here.
- Width: 100 characters, the figure of the secretary's message `ops/mail/tool-master/152` (rule 2 there); a parameter.
- Section names: `Erklärung: <title>` is a choice of this build; „Fragen an Dich“ is the operator's wording (sec-28).

## Tests (`scripts/tests/`, 33)

`test_plan_display.py` (21): header form and 12-character checksum · one line per start, none longer than 100, 60 or 45 characters · no padding ·
line form with project marker, provenance clause and brackets dropped · project start in wave 2 · merged needs (shared date part, `(+1)`) · narrow
line gives `<first id> +<n>` · `--size` · cut at a word boundary with `…` · parameters from the start statement, flags override, `Offen` shown ·
no statement and no flags is exit 2 · start statements are no errors, other broken files are · note on a different checksum, none on the same ·
same checksum as plan.py · empty plan · plan.py missing or failing is exit 1 · usage errors · nothing written · units of `short_task`,
`fit`, `short_ids`, `fit_line`.
`test_answer_blocks.py` (12): the two blocks in order · location answer · path with too many lines · line counts and `long` · 3 questions,
recommendation required · one line each · no question no section · bad input exit 2 · hints and `--strict` · plain text without hint · stdin.

Run: `cd skills/operator-questions/scripts && TZ=UTC python3 -I -m pytest -q tests` (made-up needs in a temporary folder; the real
plan.py of the same clone runs inside the tests).

## Open points

- Blind test (K4 `AGENTS.md`, order sec-28: „checks/run-all + blind test before publishing“): not done in the run that built the scripts, because
  a run starts no other agent (run rule 6). To do: a fresh instance that has only `SKILL.md` and this folder produces an answer with
  one explanation and two questions and the plan display; compare with the formats above.
- The plan display shows no mailbox needs (plan.py without `--zaehlung`), like the start statements of the runs so far.
- A table form of the plan (Markdown table, columns Welle, Rolle, Modell und Aufwand, Need(s), Aufgabe) is asked for by the secretary's message
  `ops/mail/tool-master/154` (12:49, after the start of run 032, addressed to tool-master); not built. `render()` is separate from the plan
  reading, so a second output form is one function.
- Wording of the task per need: see above.
