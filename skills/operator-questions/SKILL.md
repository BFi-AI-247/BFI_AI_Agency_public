---
name: operator-questions
description: Give an answer to the operator its fixed form – explanations as their own short block, questions as the section "Fragen an Dich" (at most three, each with a one-line recommendation), and the run plan as a Markdown table with one row per start. Use it whenever a secretary chat answers the operator with an explanation or a question, before every run start, and whenever he asks for the plan ("zeig den Plan").
maintainer: tool-builder         # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.1, 2026-11-27 – new skill (need ops/queue/secretary/20261126-sec-28, run 032; plan display as table per ops/mail/tool-master/154, need sec-36, run 033); scripts plan_display.py 0.1, answer_blocks.py 0.1; not blind-tested; history: CHANGELOG.md"
---

# operator-questions

The operator reads the answers of the secretary chats on a phone or a narrow window and decides little things between other work. The
same layout every time lets him find the question and answer it without learning the text first (operator, 27.11.2026 06:3x:
„Wir brauchen bitte eine andere Art, wie Du mir Fragen stellst. Du bist etwa zu "techy" …“). The scripts keep the form; what stays your
own to see is whether the words are plain – a block can have the right shape and still talk in message numbers and paths.

## Procedure

1. Explain first, ask second (rule 8). A question the operator cannot answer without an explanation gets the explanation as its own
   block above the section.
2. Write the answer as a JSON file in your scratch folder: `explanations` (title, 3 to 5 lines; for a location question `path` and
   one sentence) and `questions` (at most 3; `q` and `recommendation`, one line each, in words the operator uses – no message
   numbers, no repository paths, no hashes).
3. `answer_blocks.py --file <json>`; paste what it prints. Read the `Klartext:` hints on stderr and rewrite the line they name.
   Exit 2 means the form is wrong (the message says which rule); nothing is printed then.
4. The plan, before every run start and whenever the operator asks: a Markdown table, one row per start, never a text block
   (message 154 of Secretary_3 replaces 152; Gotcha 1). Header line, then the table, columns exactly as here:

   ```text
   Plan <short checksum> · PARALLEL n · LIMIT n · <starts> Starts in <waves> Wellen

   | Welle | Rolle | Modell, Aufwand | Need(s) | Aufgabe |
   |---|---|---|---|---|
   | 1 | project-agent-a (project) | opus, high | 20261127-sec-31 | one short task |
   ```

   The marker `project` stands in the Rolle column, behind the role. The Aufgabe cell stays short; it wraps inside the cell, which
   the table allows. Lines `Offen`, `Fehler im Journal` and `Hinweis` of `plan_display.py` stand unchanged below the table.
   Take every value from `plan_display.py` (it runs plan.py over `ops/queue`, the same parameters as the start statement); do not
   compute a plan by hand. Today the script prints the text block and not the table (Gotcha 4): turn each of its lines into one
   row, cell by cell, and change nothing else.
5. Sign the answer (rule 13, skill `sign`) as the last line.

## Call

```text
python3 -I skills/operator-questions/scripts/answer_blocks.py --file <json file | -> [--strict]
python3 -I skills/operator-questions/scripts/plan_display.py [--repo <K4 clone>] [--parallel <n>] [--limit <n>] [--width <n>] [--size]
```

Exit codes: answer_blocks 0 printed · 1 `--strict` and a hint · 2 refused or wrong usage; plan_display 0 printed · 1 plan.py missing
or failed · 2 wrong usage or PARALLEL and LIMIT not known. Every argument, the output and the refusals: `references/interface.md`.

## Gotchas

### Gotcha 1 – The plan is a table, not a text block.
The first plan wrapped in the operator's window (27.11.2026 12:0x: „Das ist nicht das richtige Format. Das bricht total um.“); the text
block with one line per start still did (12:1x: „Es ist immernoch nicht so tabellerisch anmutend wie dein erster Wurf. Nochmal drüber
nachdenken, bitte.“). A Markdown table renders as a table in the chat and wraps inside its cells. Columns, header line and the project
marker as in Procedure 4; no padding, no extra columns, no size (`--size` is not part of the table).

### Gotcha 2 – The task is the first clause of the need text.
A need file has only `was:`, long and English; the script shows its first clause, cut with „…“. A better cell needs a short task per
need (proposal in the delivery ops/mail/tool-master/156 of Tool_Builder_Lauf_20261127-124757). Do not rewrite the task by hand: keep the
text as the script printed it, including its „…“.

### Gotcha 3 – The note about another plan.
When the parameters come from the newest start statement and its checksum differs from the plan just computed, the last line of the
script says so. After a run start the plan is bound to that checksum; a difference then means the journal changed after the start.
Keep that line below the table.

### Gotcha 4 – The script does not print the table yet.
`plan_display.py` 0.1 prints the text block (header, `Welle N`, one line per start); the table of message 154 asks for a second output
function (`render()` is separate from the plan reading, `references/build.md`). The build order to tool-builder is not sent (not in the
writes of the run that wrote this text; proposal in the delivery of need sec-36). Until it is built, Procedure 4 applies as written:
one row per script line, nothing computed by hand. When the script prints the table, paste it unchanged and settle this Gotcha.

## More

- `references/interface.md` – every argument, the output in full, what is refused
- `references/build.md` – for the maintainer: why plan.py is called as a subprocess, choices, tests, open points
- `CHANGELOG.md` – versions, who changed what on which order
