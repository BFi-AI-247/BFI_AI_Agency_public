# operator-questions – interface of the two scripts, version 0.1

Written 2026-11-27 by Tool_Builder_Lauf_20261127-124757 (need `ops/queue/secretary/20261126-sec-28`, run 032 wave 2). Maintainer: tool-builder.
Both scripts only read and print. They write no file, no message and do not pull.

## plan_display.py – the run plan for the operator

```text
python3 -I skills/operator-questions/scripts/plan_display.py [--repo <K4 clone>] [--journal <dir>] [--parallel <n>] [--limit <n>]
        [--width <n>] [--size] [--plan-py <file>]
```

| Argument | Meaning |
|---|---|
| `--repo` | the K4 clone (default: the clone that holds the script). In a wave's work folder pass it. |
| `--journal` | the run journal, default `<repo>/ops/queue` (plan.py reads one sub-folder per announcer, so the argument is `ops/queue`, not `ops/queue/secretary`). |
| `--parallel`, `--limit` | the plan parameters. Without them: the line `PARALLEL <n>, LIMIT <n>` of the newest `start-<NNN>.md` in the journal (the start statement of the run). No statement and no argument → exit 2: the parameters are never guessed. |
| `--width` | longest line, default 100, at least 40. |
| `--size` | also print the size of each start (klein, mittel, groß) after model and effort. Not in the default form: the operator's graphic of 27.11. 12:0x has none. |
| `--plan-py` | default `<repo>/skills/council-run/scripts/plan.py`. |

It runs `plan.py --journal <dir> --parallel <n> --limit <n> --format json` as a subprocess (same defaults as the start statement, no mailbox
count, `ops/queue/runner/stand.json` if present) and prints the result. The checksum is the one plan.py computes, so it equals the
checksum a start statement names for the same journal.

### Output

```text
Plan <first 12 characters of the checksum> · PARALLEL <n> · LIMIT <n>
Welle <N>
  <role> · <model> <effort> · [<size> · ][project · ]<need ids> · <one-line task>
Offen                                          (only when plan.py leaves something open)
  <id> · <role> · <reason>
Fehler im Journal                              (only when a need file cannot be read)
  <file> – <error>
Hinweis: <start statement> nennt <checksum> – dieser Plan ist ein anderer.     (only when the parameters came from the statement and its checksum differs)
```

- One line per start. No column padding, one space around each separator `·`. No line is longer than `--width`; the last guard cuts a
  line at the width with `…`.
- Need ids: ids of one start that share the part before the first `-` (the date) print it once: `20261126-sec-24, sec-27`. When
  that does not leave room for a task, the ids become `<first id> +<n>`.
- Task: the first clause of the `was:` text of the first need of the start. Parenthesised groups and a leading provenance clause
  (`N1 - carried from <x>:`) are dropped; a clause ends at ` - `, ` (`, `: `, `; ` or `. `; a clause shorter than about 20 characters
  is continued with the next one (joined by ` – `). A start with several needs gets `(+<n>)` behind the task when it fits. A task that
  does not fit is cut at a word boundary and ends with `…`; room for less than 12 characters means the task is left out.
- The files `start-<NNN>.md` in the journal are start statements, not needs: plan.py lists them as errors, this script does not.
  Any other unreadable file is shown.
- The note at the end compares with the checksum in the newest start statement only when `--parallel` and `--limit` were not given
  (with other parameters another plan is expected).

Exit codes: 0 printed · 1 plan.py missing, failed or printed no JSON (the reason is on stderr, nothing on stdout) · 2 wrong usage, or
PARALLEL and LIMIT not known.

## answer_blocks.py – the fixed blocks of an answer

```text
python3 -I skills/operator-questions/scripts/answer_blocks.py --file <json file | -> [--strict]
```

Input, one JSON object; both keys optional, at least one filled:

```text
{"explanations": [{"title": "<short title>", "path": "<optional: location questions>", "lines": ["<line>", "…"], "long": false}],
 "questions":    [{"q": "<one line, plain words>", "recommendation": "<one line>"}]}
```

Output (German, Markdown the chat renders), explanations first in the given order, then one question section:

```text
### Erklärung: <title>
Pfad: `<path>`                          (only with "path")
<line 1>
…

### Fragen an Dich
1. <question>
   Empfehlung: <recommendation>
```

Refused with exit 2, nothing printed:

| Case | Why |
|---|---|
| more than 3 questions | rule 8: at most three, each with a recommendation |
| a question without a recommendation, or either text empty or on more than one line | rule 8; one line each |
| `questions` empty and no explanation | no question, no section; nothing to print |
| an explanation without title or lines | the block needs both |
| fewer than 3 or more than 5 lines without a path | the operator, 27.11. 06:3x: 3 to 5 lines; more only with `"long": true` |
| more than 3 lines after a path | path first, then a sentence of context (lesson E-019) |
| unknown keys, input that is not a JSON object, unreadable file | usage |

Plain-words hints go to stderr and leave exit code 0: a bare three-digit number, a repository path (`ops/`, `skills/`, `agents/`,
`checks/`, `docs/`), a hash or `sha256`, the word `K4`. Prefix `Klartext:`; the line says where it found it. With `--strict` any hint
gives exit 1 and nothing is printed. The hints do not judge whether the text is plain – the model still reads the text as the operator
would (the operator, 27.11. 06:3x: „Du bist etwa zu "techy"“).

The signature (rule 13, skill `sign`) is not added; it is the last line of the answer.

Exit codes: 0 printed · 1 `--strict` and a hint · 2 refused or wrong usage.
