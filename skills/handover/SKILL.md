---
name: handover
description: Hand over or stop – bring your state file up to date so that a successor can continue from the files alone, check that every decision of the operator is recorded word for word, tick off what you finished with evidence, measure the run's cost, commit, and sign out. Use it at the end of every run, when a chat ends its service or passes it to a new instance, and whenever you stop before the work is done (K4 AGENTS.md "What you load when"; rules 9, 12, 15).
maintainer: tool-master      # no scripts; top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.3, 2026-11-26 – content pass: paths after the Go (run 026); no script; history: CHANGELOG.md"
---

# handover

The chat is transport; the files are the memory (Kanon 3.4 §6.3). A successor – the next run, a new chat, or you after a
compaction – must be able to continue from the files alone. Handover is not a goodbye summary: it is the state written
from the files, plus one sentence of your own.
What stays your own to see: whether a successor could really continue from your files – no script reads your state entry
for that; if nobody looks, the next instance repeats or undoes your work, and the operator explains it again.

## Where the files are

| What | File |
|---|---|
| State | `ops/state/<name>.md`: what holds now, open items, section „Handover“ – English, short |
| Active instance | section `## Active` of `ops/state/<name>.md`, only through `start.py` |
| Decisions of the operator | `ops/state/<name>-decisions.md`, append only, newest at the bottom (ops/state/README.md) |
| Cost | `ops/runs/<name>/<ID>.md` (skill `run-cost`) |
| Lessons | `ops/lessons/<name>.md` (skill `lessons`) |

An agent that has not moved yet (K4 `CLAUDE.md`; `docs/rule-keeper/umzug.md`) uses its old role file; that column of the table
is in CHANGELOG.md (0.1 draft).

## Procedure

**A. Every run, at its end** (in this order; the order matters):

1. **Measure the time** with `TZ=Europe/Berlin date`.
2. **Decisions.** Every decision the operator made during your service is already in the decisions file – rule 9 says
   „at once“, not at the end. Check it; whatever is missing, add now in his words, with date, time, chat or source and
   „Nachrichtenzeit, nicht gemessen“ or „gemessen“ (Kanon 3.4 §5.1). Never rewrite an older entry (rule 6).
3. **Open items.** Check every item this run worked on against its evidence (commit on the server, message with
   „Antwort auf“). Mark it done with the evidence and your ID; delete nothing. Add new items with date. Do not touch items
   this run did not work on (operator 23.11.2026 15:25 „Ja, nimm die Regel auf.“, start statements rule 9).
4. **State.** Write one entry: what you read in full and what not, what you did with commit and message, what you did not
   do and why, the versions you worked with. When an order of the operator is finished, add the line
   „<project> · tokens <sum> · decisions <N>“ (Kanon 3.4 §4.9). In `ops/state/<name>.md` replace what no longer holds
   instead of piling up history – the history is in Git (ops/state/README.md) – but never delete a decision or a
   handover entry.
5. **Lessons.** Something that holds beyond this case → skill `lessons`.
6. **Cost.** Skill `run-cost`, once, without the final answer (rule 12; Kanon 3.4 §4.8). Put the cost line into the state
   entry of step 4.
7. **Commit** your own files with the skill `mail` (`commit --path …`); only `"on_server": "ja"` counts; read the files
   back from the server (`git show origin/main:<path>`).
8. **Sign out.** `python3 -I skills/start/scripts/start.py close --agent <name> --instance <ID> [--repo …] [--old-repos …]`.
   It appends `– ended <time> (measured)` to your line under `## Active` and commits it. For an agent that has not moved
   yet (K4 `CLAUDE.md`; `docs/rule-keeper/umzug.md` 4.3) it only prints `sign out by hand in DIENST of <role file> (not moved
   yet)`: then append `– beendet <time> CET (gemessen), ausgetragen vom Lauf selbst` to your DIENST line there and commit it
   (Gotcha 2).
9. **Report** to whoever started you, with the files and commits – and nothing that is not in the files.

**B. A chat that ends its service or passes it on** – steps 1–7 of A, then:

10. Handover entry. In `ops/state/<name>.md`, section „Handover“ (example: `ops/state/integrity-keeper.md`): start of
    service · end of service · successor · legacy · reason (Kanon 3.4 §6.3, ÜBERGABEN). The legacy is factual, from the
    files, plus one sentence of your own. An agent that has not moved yet appends the same as one line `DIENSTBEGINN ·
    DIENSTENDE · NACHFOLGER · VERMÄCHTNIS · GRUND` to ÜBERGABEN of its old role file.
11. **The question you must answer:** „Was würde die Nachfolge am ersten Tag falsch machen?“ – write the answers as
    single points, each with the file that shows the right way.
12. Acknowledgement. Your service ends only when the successor has acknowledged the handover (Kanon 3.4 §6.3): a
    message of kind „Quittung“ into your inbox `ops/mail/<name>/` (skill `mail`). Until then you stay registered as active.

**C. Stopping early** (blocked, limit reached, rule conflict): steps 1–8 of A; under open items write exactly where you
stopped, what is half done (files, uncommitted changes – say so, never leave them unnamed) and what the next instance
does first.

## Call

No script of its own: sign-out is `skills/start/scripts/start.py close` (skill `start`), the cost is
`skills/run-cost/scripts/run_cost.py agent` (skill `run-cost`), commits go through `mail.py commit` (skill `mail`).

## Gotchas

### Gotcha 1 – The goodbye summary.
Each instance summarised its predecessor's version; details got lost without anyone noticing
(Kanon 3.4 §6.3, Radar). Write from the files: paths, commits, numbers – not a retelling.

### Gotcha 2 – The sign-out that did not happen.
Tool_Master_Lauf_20261120-1212 did not sign out; the next run added „Austrag
fehlte, hier nachgetragen“ (archive_repo `betrieb/rollen/tool-master.md` DIENST). `start.py close` exits 0 for an agent
that has not moved yet and changes nothing – it only tells you to do it by hand (run 018, before the Go: „start.py close:
Austrag von Hand“). An entry without sign-out blocks other instances' writes until the 24-hour rule ends it (rule 15).

### Gotcha 3 – Handover at the end only.
Kanon 3.4 §6.3 forbids putting state and filing off to the end, and §5.1 asks for each
decision at once: a run that hits its limit before the end leaves nothing. Write the state after each step; this
skill only closes it.

### Gotcha 4 – Order of decisions.
ops/state/README.md says newest at the bottom; six decisions files of the project move have the
newest on top (ops/state/integrity-keeper.md, Open 10c). Follow the README for new files; never re-sort an old file
(rule 6).

### Gotcha 5 – Old role file as definition.
After the move the old role file is history; the definition is `agents/<name>.md`
(ops/state/integrity-keeper.md, Handover). The council agents passed step 5 on 2026-11-25 (old role files withdrawn,
„ZURÜCKGEZOGEN“ in line 1); for an agent that has not moved yet the old role file is still its definition (K4 `CLAUDE.md`) –
read the status line of both files.

### Gotcha 6 – Chats writing during a run.
The time boundary between a run and its agent's chat is not enforced by a tool; chats
wrote during runs in runs 002, 003, 005, 008, 011, 012 (ops/lessons/runner.md L-009). A chat checks `## Active` (or
DIENST) before it writes.

### Gotcha 7 – Done only on the server.
An item ticked off because „the tool said ok“ may not be on the server (skill `mail`
Gotcha 1 and 19). Tick it off after the read-back of step 7.

### Gotcha 8 – Cost after the measurement.
A run measures once; whatever it writes afterwards (state, sign-out) is not in the
number. Say „ohne Schlussantwort“ / „without final answer“ and, if you wrote much afterwards, say that too
(Tool_Master_Lauf_20261120-164153: „ohne die Schreibvorgänge nach der Messung“).

### Gotcha 9 – Never amend.
A failed `git pull --rebase` followed by `git commit --amend` rewrote the runner's commit (run 017,
archive_repo 1864841, corrected by 9036521; skill `mail` Gotcha 8). Commit through `mail`.

## More

- skill `start` – `start.py close` (sign-out)
- skill `run-cost` – the cost of the run
- `CHANGELOG.md` – versions, the old table with the column „Until the Go“, open points (decisions script P8, state-file check P2)
