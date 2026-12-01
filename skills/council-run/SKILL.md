---
name: council-run
description: Plan and run a Council run of the Agency – read the run journal and the mailboxes, compute waves with the plan script, show the plan in a Secretary chat for the operator's approval, then start exactly the approved agents wave by wave and keep the run log. Use it as the runner agent, and in a Secretary chat whenever the operator asks what the next run would do.
maintainer: tool-builder     # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.3, 2026-11-26 – blueprint (K4 docs/idd-paket/skill-blueprint.md 0.1); plan.py 0.2.1; history: CHANGELOG.md"
---

# council-run

The runner is an agent (rights, paths, traces); this skill is its procedure. The operator starts every run and approves
every plan. Everything that can be computed without a model is a script. What stays your own to see after the script has run: that the
agents you start are exactly the approved plan, and that each wave's results are on `main` before the next wave starts – the
script computes the plan, it does not see what a wave delivered; if nobody looks, the operator approves one run and gets another.

## Procedure

1. **Plan (any time, no model, seconds).** Pull both repos, run `count`, then
   `python3 -I scripts/plan.py --journal <run-journal> --zaehlung <count.json> --parallel <n> --limit <n> --format text`
   (`--format json` for the file). The script applies spec 5 in order:
   1. one start per role and wave, holding all its ready points;
   2. a point enters a wave only when each of its `needs` is `fertig` or planned in an earlier wave;
   3. at most PARALLEL starts per wave, never two instances of a role, at most one project role per wave (the others fill
      the remaining places);
   4. write areas: not checked before the Go (3.4 role files are prose); after the Go from `writes:` in `agents/*.md`;
   5. order within a layer: deadline, then project before the others, then the oldest point;
   6. LIMIT counts agents of the whole run; whatever does not fit stays open, with its reason.

   Model: the need's wish (highest wins when merged); without a wish `groß` → opus high, otherwise sonnet high
   (effort never below high, Lauf-Auftrag 0.6 section 6). Anything but sonnet/opus with low–high is marked
   `approval_needed` (Kanon §6.5) and must be named when the plan is shown.
2. **Show (Secretary chat).** Give the operator the text form: one line per agent, mailbox needs marked `[Postfach]`
   with number and kind of each message (`[Postfach] 043 Auftrag 044 Befund`), open points with reason, the first 12 hex
   digits of the checksum.
3. **Approve (same chat).** The operator's word („go“, also with strikes) applies to exactly this plan. The Secretary
   writes the approval file with checksum, time (measured) and the operator's words (today `start.md`). Strikes change
   the plan – recompute with the struck needs withdrawn, or record them in the approval file, and show again.
4. **Start (operator).** The scheduled task starts the runner. The runner recomputes the plan. Same checksum → run it.
   Different (new mail since the approval) → run only the approved part and log the rest as a proposal for the next
   plan. No approval file → mode „plan only“: log the plan, start nobody.
5. **Per wave.** Give each agent its own work folder with fresh clones and its own scratch folder, and put into its
   start order that it registers itself at its start (skill `start`; until the Go: DIENST of its role file) and signs out
   at its end. The runner writes no other agent's state file and keeps no list of active instances (spec 0.3 section 6,
   F4: `aktiv.json` is dropped; K4 rule 15). Start all agents of the wave in one answer. Wait for all of them.
6. **Between waves.** Pull, check each agent's commits (`git log --grep "Instanz: <ID>"`), measure tokens per agent file,
   set state. A point whose `needs` did not report „delivered“ (request, abort, no reply) stays open with a reason –
   its wave is not started for it. New needs during the run are not taken in (the plan is binding).
7. **End.** Count again, set every planned need to `fertig` or `offen`, check that every agent of the run signed out
   (an agent that did not: name it in the log – do not sign it out for it), write the run log and the run's cost (skill
   `run-cost`, runner form: `run_cost.py runner --agents "<ID>=<agent-id>@<wave>,…"` – one file
   `ops/runs/runner/<Runner ID>.md` in format 1 with the run summary; no table, total or prose typed by hand), push, read
   back. In each start order pass model, effort and RUN-ID, so the agent's own cost file gets its head from them.

## Call

```text
python3 -I skills/council-run/scripts/plan.py --journal <run-journal> --zaehlung <count.json> --parallel <n> --limit <n>
        --format text|json
```

Count: `mail.py open` (skill `mail`; `open_mail()` in `skills/mail/scripts/agencylib.py`). Tests: `cd skills/council-run &&
TZ=UTC python3 -I -m unittest discover -s tests` (25). The inputs – need, state, count, approval – in full:
`references/interface.md`.

## Gotchas

From runs 001–013 (secretary/council-run/log/, fields `erfahrungen` and `abweichungen`) and tool experiences sent to
Tool_Master.

### Gotcha 1 – Detached HEAD in the clones of the scheduled task.
The scheduled task clones with a detached HEAD and a local `main` without shared history: before the first agent
`git checkout -B main origin/main` in every clone, otherwise the agents' pull and push fail (runs 003, 004). K4 too:
`git push --dry-run` from the detached HEAD was refused (`refs/heads/HEAD`), after `git checkout main` it passed
(run 016).

### Gotcha 2 – A run cannot add repos.
A run cannot add repos. Every repo an agent must read or write has to be in the scheduled task's repo set; check
it when the plan is approved, not in the run. Name unreachable repos in the start order so the agent ends with a
request instead of guessing (nowhere runs 002–004, public-mirror-repo run 008, K4 runs 013 and 014).

### Gotcha 3 – One scratch folder per agent.
Agents share the runner session's scratchpad: give each agent its own scratch folder under its work folder and keep
the runner's helper files elsewhere (run 011: an agent wrote 3.4 GB there and overwrote a runner script).

### Gotcha 4 – No `run_in_background`.
The agent tool has no `run_in_background` field in some sessions: a wave is several agent calls in one answer
(run 004).

### Gotcha 5 – The usage limit ends a wave without a report.
Hitting the usage limit (HTTP 429) ends every agent of the wave without a report. Find them by `description` in
`subagents/*.meta.json`, continue with SendMessage, or restart with the same ID and a note on the first attempt
(run 006).

### Gotcha 6 – `subagent_tokens` is not consumption.
`subagent_tokens` from the agent tool is the context size at the end, not consumption. Measure from
`subagents/agent-<agentId>.jsonl` with token-meter (runs 001–003, E-004).

### Gotcha 7 – Fallback model.
The agent tool can fall back to another model (claude-opus-5 instead of sonnet): read the model field of the agent
file before logging model and cost (run 005).

### Gotcha 8 – Never below effort high.
Effort medium skipped duties (reading the change log in full, measuring tokens): never below high (runs 002, 005).

### Gotcha 9 – The runner's session gets compacted.
The runner's own session gets compacted during long waves; its measurement is then too low – say so in the log
(runs 009, 010).

### Gotcha 10 – Agent name vs. table slug.
token-meter wants the role part of the ID to match the table slug (`ProjectAgentA_Lauf_…` vs `project-agent-a`) and
`--beschreibung "<Role> Lauf"` in parallel waves (runs 004, 006, 007, 011).

### Gotcha 11 – MODELL UND AUFWAND and IDs with seconds.
Every start order carries MODELL UND AUFWAND with a reason (Kanon §6.5) and IDs with seconds
(`<Role>_Lauf_<YYYYMMDD-HHMMSS>`, §6.1); RUN-ID and log file names stay at HHMM (runs 002, 006).

### Gotcha 12 – Mail during the run goes under VORSCHLÄGE.
Mail that arrives in a planned mailbox during the run is read by the agent: say in the start order that newer
messages go under VORSCHLÄGE only (run 005). The same holds for mail that arrived between the approval and the start:
post/project_agent_a/048 came three minutes after start statement 017 and was not handed on (run 017).

### Gotcha 13 – Spelling of a role created in the same run.
When a role is created in the same run, take its spelling from the new role file, not from the plan (run 008).

### Gotcha 14 – Check the earlier wave on main.
A wave that depends on an earlier one: check on `main` that the earlier result is there before starting it
(run 008 went well this way); if it is not, drop the wave and log why (run 013 – now spec 6).

### Gotcha 15 – Chats of running roles.
Chats of running roles – including the Secretary chat while the runner is a Secretary run – wrote during runs
(runs 003, 008, 012). Since spec 0.3 (F4) each instance registers in its own state file and every chat checks its
own state file before writing (rule 15); the runner only logs any write it sees, it locks nobody.

### Gotcha 16 – Short numbers and ranges in the count.
Answers with short numbers or ranges in „Antwort auf“ („003 bis 010“), answers via other mailboxes and kinds like
„Review mit Auftrag“ were not recognised up to zaehlen.py 0.3 – mailbox needs were stale or missing (runs 002, 004,
016). 0.4 reads „post/x/041, 042“, „041–043“, „041 mit 042“ and „Review mit Auftrag“; other forms may still slip
through. That is why mailbox needs are shown separately and the operator can strike them.

### Gotcha 17 – `Vorgänger-Hash` without `sha256`.
Settled with the Go (K4 CHANGELOG K-008, 2026-11-25 19:56): a run sends its messages with the skill `mail` and signs with `sign`; post_senden.py and push.py are pre-Go tools – text in CHANGELOG.md.

### Gotcha 18 – `<NNN>` in the commit text.
Settled with the Go (K4 CHANGELOG K-008, 2026-11-25 19:56): a run sends its messages with the skill `mail` and signs with `sign`; post_senden.py and push.py are pre-Go tools – text in CHANGELOG.md.

### Gotcha 19 – Signature time in UTC.
Settled with the Go (K4 CHANGELOG K-008, 2026-11-25 19:56): a run sends its messages with the skill `mail` and signs with `sign`; post_senden.py and push.py are pre-Go tools – text in CHANGELOG.md.

### Gotcha 20 – `--kennung` and the signature counter.
Settled with the Go (K4 CHANGELOG K-008, 2026-11-25 19:56): a run sends its messages with the skill `mail` and signs with `sign`; post_senden.py and push.py are pre-Go tools – text in CHANGELOG.md.

### Gotcha 21 – `checks/run-all --force`.
`checks/run-all --force` crashed in run 016 because commit-instance, message-header and paths-in-writes did not know
`--force` (Integrity_Keeper_Lauf_20261125-103708; maintainer integrity-keeper). Before relying on `--force`, run it
once and read the output.

### Gotcha 22 – Folder name vs. von in the journal.
In K4 folders carry the agent name (CLAUDE.md: the same name in every folder), a need writes the instance (`von:
project_secretary_1`). plan.py up to 0.2 compared `von` with the folder name and default `--anmelder Secretary_1,
project_secretary_1`, so every need in `ops/queue/project-secretary/` would have been flagged (Rule_Keeper_1, post/tool_master/054).
0.2.1 compares the folder with the agent part of `von`; default `--anmelder secretary,project-secretary` (IDs still accepted).

## More

- `references/interface.md` – the inputs: need, state, count, approval file
- `references/build.md` – for the maintainer of the script: what is not yet in this version
- `CHANGELOG.md` – versions, who changed what on which order, settled Gotchas
