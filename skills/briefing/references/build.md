# briefing – build notes for the maintainer

Written 2026-11-26 by Briefing_Lauf_20261126-230808 (order `ops/queue/secretary/20261126-sec-10`, run 030 wave 2).

## What the script must do

One text for an instance that has to get up to date, so that it interprets one text instead of asking many times (operator
26.11.2026 21:2x, chat Secretary_3: „Ich möchte Deine Geschwindigkeit erhöhen ohne Präzision einzubüßen.“; lesson E-013 of
secretary, rule 10). Versions, own `## Active`, active runs, open mail of all inboxes, own Open section – in this order, text or json.
It reads; it never writes (limits in K4 `agents/briefing.md`).

## One reader, not a second parser

- Versions and Active lines come from `skills/start/scripts/start.py` (`sources`, `active_entries`, `active_unparsed`) – imported, not
  copied; the numbers are those of the start sheet.
- Open mail uses `agencylib.read_messages`, `answered_map`, `kind`, `folder_owners`, `mail_roots`. `open_mail()` itself is called
  once per inbox by `mail open` and `start`; `brief.py` calls the parts once over all roots (a call per inbox re-reads and re-compares
  every message: about 0.25 s each, 8 s for 30 inboxes; once over all roots 0.4 s in total). `test_same_as_open_mail` holds both
  to the same result. If `agencylib` changes how a message is closed, that test is the alarm; the maintainer of agencylib
  (tool-builder) is told through tool-master.
- Interface used from other skills (read-only; changing them is not ours): `start.sources(a)` needs `a.agent`, `a.repo`, `a.old_repos`;
  `start.ACTIVE`/`LINE`; `agencylib` 0.2.7 names above.

## Tests the script must pass (`scripts/tests/test_brief.py`, 15)

Versions and own Active (you / other instance / stale / free-form line) · Open section with heading variant, wrapped lines, limit
and missing section · no run active · run active from log and from the runner's `## Active` (count files and start orders ignored) ·
old log place until the move (K4 wins a tie, a newer old log counts) · no log is named · open mail of all inboxes incl. the work project repo
and an answer from another root · same result as `agencylib.open_mail` · `--until` split · the whole tree unchanged after a run ·
usage errors (exit 2) · a missing source names the part and gives exit 1 while the other parts come · log without end older than
24 hours is stale. Run: `cd skills/briefing/scripts && python3 -m pytest tests -q` (made-up data, no git).

## Open points

- A log is „active“ by its own entry; a run that broke off leaves `läuft` – shown as STALE after 24 hours, never closed here (the runner
  writes the log).
- Other agents' `## Active` lines are not shown (the order asks for the own lines and the runner's). Proposal for the next version: a
  line per agent with an unended entry, so that a chat sees a worker before it writes.
- The Open section is printed as it stands; long ones (tool-master about 190 lines) are the reader's choice: `--open-lines`.
- `agents/briefing.md` names `SKILL.md` and `CHANGELOG.md` in `skills/briefing/**` while the K4 `CLAUDE.md` table gives them to tool-master:
  the run read it narrowly (not written; draft files in this folder, see below).

## Drafts for tool-master (rule 5)

`references/draft-SKILL.md.txt` and `references/draft-CHANGELOG.md.txt` hold the text meant for `SKILL.md` and `CHANGELOG.md`, in the
form of the blueprint. Once tool-master has written both files they are history (kept, rule 6).
