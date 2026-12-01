---
name: start
description: Start a session of an agent of the Agency – read the agent definition, the state file and the open mail, check that no other instance of the agent is active, register this instance, and print the start sheet with the versions to quote. Use it as the first step of every chat and every run of an agent (K4 AGENTS.md, "What you load when"; rule 15).
maintainer: tool-builder         # top-level, not under metadata: checks/maintainers.py reads it there (line 95) – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.5, 2026-11-26 – blueprint pilot (K4 docs/idd-paket/skill-blueprint.md 0.1); history: CHANGELOG.md"
---

# start

The first thing an instance does. The script reads and checks; the model then reads the named files in full. The sheet
replaces no reading (read in full, not as an outline) – it says what to read and what is open. What stays your own to see
after the script has run: whether you have really read those files in full – if nobody does, the operator gets answers
built on an outline and on stale versions.

## Procedure

1. **Measure the time** with `TZ=Europe/Berlin date` – never from memory; run containers run in UTC.
2. **Run the script** (call below) with your agent name, your instance ID, its kind, model and effort from your
   start text. Exit code 3: another instance is active – do not write anything; a run reports it in its answer, a chat
   tells the operator.
3. **Read in full**, in this order (the order matters, Gotcha 5): the rules file the sheet names, the change log entries
   newer than your last known state, your agent definition, your state file, your lessons file, then each open message.
4. **Quote the versions** the sheet prints (rules version, change log state, lessons state) in the head of every
   message you write.
5. **Work.** At the end, use the skill `handover`; it signs out with `start.py close`.

## Call

```text
python3 -I skills/start/scripts/start.py open  --agent <name> --instance <ID>|auto --kind chat|run
        [--model <id or alias>] [--effort low|medium|high|xhigh|max] [--run-id AgencyRun-<YYYYMMDD-HHMM>|auto]
        [--until "<YYYY-MM-DD HH:MM:SS>"] [--repo <K4 clone>] [--old-repos <archive_repo>,<legacy-rules-repo>]
        [--check-only] [--format text|json] [--commit-text <file>]
python3 -I skills/start/scripts/start.py close --agent <name> --instance <ID> [--repo <K4 clone>] [--old-repos …]
        [--commit-text <file>]
```

Exit codes: 0 done · 1 cannot read a source, or the registration is not on the server · 2 unknown agent name or bad
arguments · 3 another instance of the agent is active – write nothing. All arguments, read paths and the sheet in full:
`references/interface.md`.

## Gotchas

1. **Detached HEAD.** Clones of the scheduled task start on a detached HEAD; `git pull` and `git push` then fail
   (`refs/heads/HEAD`). Run `git checkout main` (or `git checkout -B main origin/main`) before the first pull
   (runs 003, 004, 016).
2. **Time.** Run containers run in UTC: every time comes from `TZ=Europe/Berlin date` or the script, never from memory and
   never with a fixed offset (post_senden.py before 0.4 wrote UTC as CET; seven corrections in run 010).
3. **Agent name vs. ID.** Do not derive the agent name from the ID: `ProjectAgentA_Lauf_…` lowercased is `projectagenta`,
   the agent is `project-agent-a`. token-meter refused such IDs again in run 016 (post/tool_master/050 point 3), and
   `checks/run-cost.py` derives the agent the same way. Pass `--agent` explicitly; the script compares without hyphens.
4. **One parser for open mail.** Short numbers and ranges in „Antwort auf“ („060 a/b“, „041–042“) and kinds such as
   „Review mit Auftrag“ were missed by zaehlen.py up to 0.3 (runs 002, 004, 016). A second parser in start would drift
   from count; share the code.
5. **Reading order.** Read the lessons file before the first message, not after: one run quoted a stale lessons state in
   four messages because it read the file late (Tool_Master E-006, 20.11.).
6. **Mail after the start statement.** A message that reaches the mailbox after the approval is not part of the order
   (Lauf-Auftrag 5.0); list it only as a proposal. Run 017: post/project_agent_a/048 came three minutes after start
   statement 017 and was rightly not handed on.
7. **Model of a run.** The agent tool can fall back to another model; the start text and the agent's own
   `subagents/agent-<id>.meta.json` (`model`, `effort`, `pickedEffortModel`) can differ – record what the start text says
   and name a difference (run 005).
8. **Register before working, and commit the registration on its own.** If the first pull fails (unstaged changes), a
   chained `pull && add && commit` stops before the commit, and a later `git commit --amend` changes someone else's
   commit (Tool_Master_Lauf_20261125-130042: commit 1864841 carries the runner's subject and Instanz line; corrected by
   the empty commit 9036521). Let the script commit through `mail`; never `--amend` in shared repos.
9. **A sheet is not a reading.** "Gelesen" means read in full (Kanon 3.4 §1.1, §1.6). Say what you did not read.
10. **Clones outside /work/.** In a wave every agent has its own work folder; without `--old-repos` the script reads
    the default clones under /work/ – another state than the one you write to. Pass `--repo` and `--old-repos`
    (start statement 018).
11. *Settled in script 0.1.1 (K4 371fa58) – text in CHANGELOG.md.*
12. **Pilot means the file says IN FORCE.** Order 056 named idd-paket as a pilot; its `agents/idd-paket.md` says „NOT IN
    FORCE“ (run 018), so the script does not register it. The file decides, not a list in a message.

13. *Settled – script 0.1.5 gives a not yet moved agent a sheet (status of 0.4: checked for blog, projecte, projectd, projectf) – text in CHANGELOG.md.*
14. **Free-form lines under „## Active“ are counted, not shown.** Since 0.1.2 the text sheet says „<n> free-form line(s) …
    check them by hand“; the lines themselves are only in `--format json` (`active_unparsed`). Read them there or in the
    state file – an old entry without „ended“ may be an active instance (rule 15).

15. **`--instance auto`: the ID comes from the sheet.** The script measures its own start time; a model that writes the ID
    from its own `date` call gets other seconds and its commits no longer match the `## Active` line (rule 15). Take the
    ID from the first line of the sheet (`start · <ID> · …`) or from the JSON field `start`. One call per part: a worker with
    four parts (Digifil-Worker: projectf, projecte, projectd, blog) gets four IDs and four start times (run order
    legacy-rules-repo `betrieb/lauf-auftrag.md`, 2026-11-25; ops/mail/tool-master/077 item 3).
16. **The old role file of a project agent lies in its project repo.** projectf's old role file is in ProjectRepo2
    (`betrieb/rollen/projectf.md`); without that clone in `--old-repos` the script stops with exit 1 „cannot read:
    definition (None), state (None)“ (`--check-only`, Tool_Master_Lauf_20261125-215340, 2026-11-25 22:00 CET). Pass every
    repo that holds an old role file: `--old-repos /work/legacy-rules-repo,/work/projectrepo2` works for blog,
    projecte, projectd and projectf without `archive_repo` (checked in the same run).
17. **Open mail on the sheet is not the run's order.** A scheduled run (Digifil-Worker) sees the open mail of its agent – in
    run 022 the move orders of secretary (ops/mail/blog/006 and others). Its order is its start text and run order (rule
    3); it names the open mail in its report and does not carry it out, unless the operator's start addition says so.
18. *Settled in script 0.1.6 (K4 488384f, item 2a) – text in CHANGELOG.md.*
19. *Settled in script 0.1.6 (K4 488384f, item 2b) – text in CHANGELOG.md.*
20. *Settled in script 0.1.6 (K4 488384f, item 2c: `open` creates the state file) – text in CHANGELOG.md.*

## More

- `references/interface.md` – every argument, where the script reads, the sheet and the registration in full
- `references/build.md` – for the maintainer of the script: what it must do, tests, open points
- `CHANGELOG.md` – versions, who changed what on which order, settled Gotchas
