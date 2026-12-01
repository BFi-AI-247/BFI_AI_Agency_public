---
name: two-channel
description: Write a text that another agent acts on in the two-channel format – BLOCK A with everything the receiver needs to act, BLOCK B in plain German for the operator. Use it whenever you write an order for another agent (K4 AGENTS.md "What you load when"), a guide that an AI follows (README of a tool), or a test report that several agents write in the same form.
maintainer: zwei-kanal-format  # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.4, 2026-11-26 – Call: scripts/publish.py 0.1 (accepted, ops/mail/zwei-kanal-format/010); references/ = format 1.4; history: CHANGELOG.md"
---

# two-channel

One text, two readers. BLOCK A is for the agent that acts and must be enough on its own; BLOCK B tells a human in plain
German what it is for. The test: delete BLOCK B – the receiver must still act correctly.

The format is a tool. It says how such a text is built. What an agent may do, and whether a text must be in the format at
all, is said by the rules it works under (Kanon 3.4 until the Go, then AGENTS.md) – not here.

What stays your own to see: whether BLOCK A alone is enough – no script can tell; if nobody asks the two questions of step 4,
the receiver guesses, and the operator reads in BLOCK B what did not happen.

## Procedure

1. **Choose the template.** An order or request that makes another agent do something → `references/template-order.md`. A guide
   that stays in a repo → `references/template-guide.md`. A report on a test → `references/template-test-report.md`. Read the folder's
   `README.md` in full the first time in a task. Keep the names and order of the fields.
2. **Check before you order** (Kanon 3.4 §2.8, §2.9; K4 RATIONALE.md "Skill two-channel"). Check at the source what is
   there, what is missing and which rules bind the receiver, and write the result into the order. Check that the
   receiver's role file names you in AUFTRÄGE VON (after the Go: `orders-from:` of `agents/<name>.md`); if not, the
   message is a request (kind „Anfrage“), not an order.
3. **Fill BLOCK A.** Replace every placeholder; every field is filled. Write so:
   - whole sentences with a verb;
   - the condition before the action: „Wenn X, dann tu Y.“;
   - for every limit first what is right, then what the receiver leaves: „Schreib nur auf Branch X. Main fasst du nicht an.“;
   - in every step of a guide the file, the place and the value; also what otherwise stands only in the code;
   - the same word for the same thing everywhere;
   - list items separated by „·“ or one per line, each a complete statement;
   - the field names of format 1.4 in English (order: FROM · TO · DATE · RUN-ID · ORDER · PARAMETERS · GUARDRAILS · FAIL-MODE ·
     REQUIRE-ACK · ESCALATION; the full lists in `references/concept.md`, section „Language“); the header of the skill `mail` stays German;
   - DATE and RUN-ID always in BLOCK A, even though the header carries them (Gotcha 5);
   - the operator's words word for word, with date, time, the chat and „Nachrichtenzeit, nicht gemessen“ or „gemessen“
     (Gotcha 1);
   - a value you could not get: „offen: <what> – <what the receiver does with it>“.
   *Result:* `grep -n '<' <draft>` shows no placeholder except those the skill `mail` fills (Gotcha 4).
4. **Ask the two questions** (konzept.md, „Zwei Prüffragen“). For every sentence in BLOCK B: „Ist das eigentlich eine
   Anweisung?“ – if yes, move it to BLOCK A. Then: „Könnte der Empfänger ohne Block B richtig handeln?“ – if no, add the
   missing part to BLOCK A.
5. **Write BLOCK B.** German, for a person without special knowledge: whole sentences, no function, file or field names,
   no backticks, every abbreviation explained. Say what happens, why, and what the operator has to do or decide. Use the
   room you have (Gotcha 2): for an order up to three paragraphs; for a guide as long as a human needs and shorter than
   BLOCK A; for a test report at most eight lines in the four fixed lines of the template. Longer background goes into a
   file of its own that PARAMETER names.
6. **Blind test – guides only.** Give a fresh AI only BLOCK A and a small invented sample task; let it name every place
   where it had to guess; fix them; repeat until only trifles remain. Without a fresh AI: a new session of the same AI,
   and say so; without that: mark the guide „ungeprüft (Blindtest offen)“ in the delivery.
7. **Send** with the skill `mail`. Until the Go the body of a message in `archive_repo` `post/` is BLOCK A and BLOCK B in one
   ```` ```text ```` block after the header, the signature as the last line.
8. **Receipt.** The receiver's receipt begins with the RUN-ID of the order (the receipt in `references/template-order.md`: Receipt · Received · State · Deviations · Questions · Evidence):
   received, state, deviations, questions, evidence. Questions come with the receipt; ESKALATION is only for blockers
   that only the named person can solve.

## Call

The format itself is text; the one script writes the public folder of the format from `references/` (maintainer
zwei-kanal-format; operator 26.11.2026 09:00 „1. Ja die öffentliche FAssung wird aus der neuen Fassung erzeugt.“,
Nachrichtenzeit, nicht gemessen; übernommen aus ops/mail/tool-master/108):

```text
python3 -I skills/two-channel/scripts/publish.py --source <K4 clone> --target <legacy-rules-repo clone> [--rev <rev>]
        [--folder <path>] [--config <file>] [--edits <file>] [--dry-run] [--retire-old]
        [--spiegel <werkzeug/spiegel.py> [--beispiele <glob> …]]
```

Exit codes: 0 done (also: nothing to change) · 1 a check stopped the run, nothing written · 2 wrong usage or unreadable
source, nothing written – also when the target is on `main`, `master` or a detached HEAD without `--dry-run` (Gotcha 14).
It reads `references/` at a git commit, never the work tree; applies `scripts/public-edits.json`; stops on an internal path
or name, an agent name, a word or pattern of `.github/oeffentlich.json`, a stale edit or a mirror finding; writes the files
under their names plus `VERSION`; no commit, no push, no clock. Tests: `TZ=UTC python3 -m pytest skills/two-channel/scripts/tests -q`
(19 cases). Nothing becomes public before the operator merges the mirror's pull request in the public repo (rule 7).

## Gotchas

### Gotcha 1 – The operator's words, word for word, with time and source.
Kanon 3.4 §2.1: order post/projectc/003 passed off a
summary from issue #101 as the operator's words (31.10.2026); rule 4 of AGENTS.draft.md. Quote; name the chat, the
time and whether it is message time („Nachrichtenzeit, nicht gemessen“); when you pass a quote on from another file,
say „übernommen aus <file>“.

### Gotcha 2 – BLOCK B not too terse.
Operator 25.11.2026 16:35 (Nachrichtenzeit, nicht gemessen; übernommen aus
post/tool_master/061): „Im Zwei-Kanal-Format, bitte Block B nicht zu knapp. Der ist häufig echt überschaubar. ;)“ –
„at most three paragraphs“ is a limit, not a target; one sentence rarely tells him what happens and what he must do.
The opposite failure is older: a BLOCK B that was a table of rule abbreviations and function names („Kauderwelsch“,
konzept.md).

### Gotcha 3 – Signature counter is not the message number.
ProjectMate_1C_Lauf_20261125-164140 signed post/project_secretary/013 with
„#013“ – the message number; right was „#001“ (berichtigt in post/project_secretary/014). The counter is the instance's
answer counter (skill `sign`; skill `mail` Gotcha 14).

### Gotcha 4 – Placeholders of the skill `mail`.
`send` replaces `<NNN>` and `<ZEIT>` everywhere in the text, also where you only
meant to name them: post/tool_master/061 reads „Platzhalter des Skills mail (061, <DATUM>, 2026-11-25 17:27:35 CET,
<SIGNATUR>)“, post/tool_master/060 has „(gemessen)“ mit 2026-11-25 15:25:15 CET in its topic. `<DATUM>` is never
replaced: post/project_secretary/013 kept „DATUM: <DATUM> 2026-11-25 16:46:52 CET (gemessen)“ (014). Write
`DATE: <ZEIT> (gemessen)` in BLOCK A (format 1.4; before: `DATUM:`); to name a placeholder, write it in another form (‹NNN›) or in words
(skill `mail` Gotcha 18).

### Gotcha 5 – No „siehe Kopf“.
Format 1.3 dropped it: DATUM and RUN-ID stand in BLOCK A because BLOCK A was once passed on
without the header (blind test 16.11.2026, konzept.md). post/project_secretary/014 (25.11.) still wrote „DATUM: siehe Kopf“.

### Gotcha 6 – Times with an „x“ are not measured.
„15:1x“ (post/token_meter/007, post/role_master/019; Tool_Master E-004) and
„17:1x“ (BEFUND lines of post/tool_master/061 and post/token_meter/015) are not a measured time (Kanon 3.4 §3.2, §5.3).
Before sending: `grep -nE '[0-9]{1,2}:[0-9]x' <draft>`; take every time from `TZ=Europe/Berlin date`.

### Gotcha 7 – Check first, then order.
Order post/projectc/003 asked the receiver to fill in DIENST; it could not and had to
redirect the request (post/projectc/004; Kanon 3.4 §2.9). Write into the order what you checked and what you found.

### Gotcha 8 – BLOCK A wins.
If BLOCK B says something else than BLOCK A, BLOCK A applies and the sentence in BLOCK B is a fault
of the text (konzept.md). BLOCK B holds no instruction to the receiver; what the human does himself may stand there.

### Gotcha 9 – Questions with the receipt, ESKALATION for blockers.
In the blind test of 16.11.2026 an order put questions into
REQUIRE-ACK and an escalation to the operator side by side; the readers did not know where to turn (konzept.md).

### Gotcha 10 – An internal word in `references/` stops the public run.
`publish.py` stops (exit 1) on every internal path, agent or chat name in the public text; the first run stopped on 13
places of `README.md` and `concept.md` (ops/mail/tool-master/119 item 3). The public wording of such a place stands in
`scripts/public-edits.json`, not as a marker in `references/` – `checks/agent-docs.py` blocks `<!--` there (D2; correction
ops/mail/tool-master/121). Whoever edits `references/`: keep internal paths out of the open text, or ask the maintainer
for an edit.

### Gotcha 11 – A changed source makes an edit stale.
Each edit's `find` must occur exactly once in the source; when `references/` changes at that place, the run stops with
„edit n found 0|2 times … the edits file is stale“ (ops/mail/tool-master/121 item 2). Change the edit together with the
source, in the same commit of the maintainer.

### Gotcha 12 – The mirror replaces the whole public folder.
The mirror tool copies the private folder over the public one; a file left in `kanon/Zwei-Kanal-Format/` stays public.
Remove the seven 1.3 files with `--retire-old` (a removal in the history, rule 6) – never by hand
(ops/mail/tool-master/119 item 8).

### Gotcha 13 – `beispiele` must match the example files.
With `"beispiele": ["beispiel-*.md"]` in `.github/oeffentlich.json` the mirror tool reads `example-guide.md` and
`example-test-report.md` as real files and stops on three invented references (`settings.json`, a test report path).
`--spiegel <spiegel.py> --beispiele 'example-*.md'` tries it in a temporary copy; the config is the operator's – he answered
„2. Ja“ to „example-*.md“ (26.11.2026 13:38, Nachrichtenzeit, nicht gemessen; übernommen aus ops/mail/tool-master/123).
Reproduced by Tool_Master_Lauf_20261126-135649 (dry run at K4 5dfcfd2: without the glob 3 findings, with it exit 0).

### Gotcha 14 – The script refuses `main`.
`publish.py` 0.1 writes only on a work branch (order 008: trial). The operator decided 26.11.2026 13:38 „3. Für das
brauchen wir keinen Nebenzweig.“ (Nachrichtenzeit, nicht gemessen; übernommen aus ops/mail/tool-master/123) – writing on
`main` needs a change of the script by its maintainer (acceptance ops/mail/zwei-kanal-format/010 item 2), not a detour.
`VERSION` names the last K4 commit that touched `references/`, so an unrelated K4 commit changes nothing in the target.

## More

- `references/` – Two-Channel Format 1.4 (test report template 1.1), written by zwei-kanal-format (K4 740b7c5): `README.md`,
  `concept.md`, the three templates and three examples. Inside K4 `references/` applies. The public folder `legacy-rules-repo`
  `kanon/Zwei-Kanal-Format/` is generated from `references/` with `scripts/publish.py` (Call); it becomes public only when the
  operator merges the mirror's pull request (rule 7). Operator 26.11.2026 13:38 (Nachrichtenzeit, nicht gemessen; übernommen aus
  ops/mail/tool-master/123): „1. Block 1 Englisch. Ok / 2. Ja / 3. Für das brauchen wir keinen Nebenzweig.“ – public BLOCK A
  English; „example-*.md“ into the mirror config; 1.4 to `main` without a work branch.
- `scripts/` – `publish.py`, `public-edits.json`, `tests/` (zwei-kanal-format)
- skill `mail` – header, number, signature, push; this skill gives the body
- `CHANGELOG.md` – versions, the card of 0.2, open points (lint script, public folder)
