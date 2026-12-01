---
name: lessons
description: Record something you learned that holds beyond the case at hand – a lesson about a skill or tool goes as a message of kind „Werkzeug-Erfahrung“ to tool-master, who puts it into that skill's Gotchas; any other lesson is appended to your own lessons file (K4 ops/lessons/<name>.md). Use it when you learned something that holds beyond this case (K4 AGENTS.md "What you load when"), and as tool-master when such a message arrives.
maintainer: tool-master      # no scripts; top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.3, 2026-11-26 – content pass: paths after the Go (run 026); no script; history: CHANGELOG.md"
---

# lessons

A lesson only works when the next instance applies it (Kanon 3.4 §1.5). Lessons about tools gather in one place – the
Gotchas of the skill – so that it is not up to each user what goes into the tool's experience. Everything else stays with
the agent that learned it.
What stays your own to see: whether it is really a lesson, and whether it already stands somewhere – no check judges that; if
nobody looks, the Gotchas fill up with single cases and the one that matters is not read.

Operator 23.11.2026 16:00 (Nachrichtenzeit, nicht gemessen; Kanon 3.4 §4.6): „Wäre dann nicht eine Erfahrung eine
Nachricht an den Pfleger und der konsolidiert die Erfahrungen? So liegt es nicht im Ermessen des Nutzer, was in die
Werkzeugerfahrung geht.“ · 24.11.2026 14:56 (Nachrichtenzeit, nicht gemessen; K4 RATIONALE.md): „Ich habe es so
verstanden, dass es im Skill einen Abschnitt Gotchas gibt. Keine Erfahrungsdatei mehr.“ (L-084)

## Procedure

**For every agent:**

1. **Is it a lesson?** It holds beyond this case, and you can say what to do and why with evidence. A summary, a single
   case or a guess is not a lesson (Kanon 3.4 §4.6). If it already stands in the skill's Gotchas or in your lessons
   file, write nothing.
2. About a skill or tool – even partly? Send it with the skill `mail` to tool-master, kind „Werkzeug-Erfahrung“,
   into `ops/mail/tool-master/` (`archive_repo` `post/` is the archive since the Go, K4 CHANGELOG K-008). BLOCK A (skill `two-channel`):
   the skill or tool and its version · what happened, with date and evidence (file, commit, output) · what to do instead ·
   why. Then write only a pointer into your own lessons file: number, date, „Werkzeug-Erfahrung“, the message file.
3. Otherwise append one entry to your own lessons file (`ops/lessons/<name>.md`, writer: you; an agent that has not
   moved yet: the file its old role file names in STÄNDE, e.g. `archive_repo` `betrieb/<role>-erfahrungen.md`):

   ```text
   E-<NNN> · <YYYY-MM-DD> · <ID> · Kind: process | format | error avoidance
   What: <one sentence – what you do from now on>
   Why: <one sentence – the incident with date and evidence>
   ```

   NNN continues the highest number in the file. Old text stays unchanged (rule 6).
4. **Apply.** Read your lessons file at the start (skill `start` lists it) and the Gotchas of a skill before its first
   use in a task. When a lesson guides you, name it („nach E-012“, „Gotcha 8 of mail“).

**For tool-master, when a „Werkzeug-Erfahrung“ arrives:**

5. Check it at the source (the output, the commit). Put it into the Gotchas of the skill's `SKILL.md`: an entry
   `### Gotcha N – Title.` with the text below it (skill `agency-docs`, F2) – the incident with date, ID and file, and what to
   do. Raise the version and name the message in the skill's `CHANGELOG.md`.
6. If the script must change, send an order to the skill's `maintainer` (skill `two-channel`); until the fix, the Gotcha
   says how to work around it and is marked fixed afterwards (as Gotcha 19 of `mail`).
7. A „Werkzeug-Erfahrung“ opens nothing in the inbox (skill `start`, open mail); name it in the delivery of the run that
   consolidated it.

## Gotchas

### Gotcha 1 – Scattered tool lessons.
On 23.11.2026 lessons about the same tools stood in 14 of 17 lessons files (Kanon 3.4
§4.6, finding of tool-master); nobody using a tool saw the others'. Therefore: a message to tool-master, not your own
file.

### Gotcha 2 – Only a pointer in your own file.
Tool_Master E-008 and E-009 (`ops/lessons/tool-master.md`, carried over from
`archive_repo` `betrieb/tool-master-erfahrungen.md` in move step 3) are pointers to Gotcha 8 of `mail`/`start` and Gotcha 19 of `mail`; the lesson itself stands once, in the skill
(Kanon 3.4 §4.3).

### Gotcha 3 – „L-“ is taken.
`ops/lessons/runner.md` numbers its entries L-001 to L-014; message heads quote the change log
state as „Logstand L-084“. In a head or a reference „L-009“ is ambiguous. New lessons files use E-NNN; existing
numbers stay (rule 6). `start.py` reads both forms for the lessons state.

### Gotcha 4 – Agents without mail.
The runner sends no mail (agents/runner.md); its tool lessons wait in the field `erfahrungen`
of its run log for Secretary to pass on (ops/state/runner.md, Open 3). An agent that may not send mail lists the
lesson in its log and names who passes it on – it does not write it into its own file instead.

### Gotcha 5 – Read before you work.
A run read its lessons file only after four messages and quoted a stale lessons state in all
four (Tool_Master E-006, 20.11.2026). The order is: rules, change log, definition, state, lessons, then mail (skill
`start`, Gotcha 5).

### Gotcha 6 – A lesson is no order.
A „Werkzeug-Erfahrung“ reports; it does not oblige the maintainer to change the script.
tool-master decides and gives the order (Kanon 3.4 §7.1; agents/tool-master.md).

### Gotcha 7 – Workers checked by a program.
Workers checked by a program return the lesson in the field „erfahrung“ of their answer (else null); the program
appends it (Kanon 3.4 §4.6).

## More

- skill `mail` – sending the „Werkzeug-Erfahrung“
- skill `agency-docs` – the form of a Gotcha (F2)
- `CHANGELOG.md` – versions and the open points of 0.1
