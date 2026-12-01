moved from SKILL.md 0.2.1 (K4 4c782f6, lines 109–126: Tests the script must pass; lines 155–163: Open points)

## Tests the script must pass

- Three agent files in one session, two finished: without `--description` the unfinished one is taken; with two
  unfinished and no `--description` → exit 2, a "not measured" line written.
- `--expect-model sonnet` against an agent file answering with claude-opus-5 → number for the known model, warning line.
- Unknown model in the file → that part not weighted, "Rolle gesamt" unchanged, hint.
- `runner` with three agents → rows, agents total, run total add up; a missing agent file → its row says "not measured".
- The written file passes `checks/run-cost.py --force` for that instance.
- `ProjectAgentA_Lauf_20261125-130042` with `--agent project-agent-a` passes (and the check finds the file – Gotcha 4).
- Format 1: `agent` for a not-moved agent with `--expect-model sonnet --effort high --run-id AgencyRun-20261125-2044`
  writes the head `model: sonnet · effort: high · run: AgencyRun-20261125-2044 · format: 1`; with an `## Active` line in
  `ops/state/<agent>.md` the head takes that line's values; without `--run-id` and without such a line → exit 1. The
  file has exactly one row (`run-end`) and a `Tokens:` line with plain integers.
- `runner` with `--agents "A=x@1,B=y@2"` → the summary has the waves, the model / effort of each instance's cost-file head,
  totals that add up (tokens, requests, USD to four decimals); the runner's row equals its own `run-end` row.
- Every file `agent` and `runner` write passes the format check of integrity-keeper (`--file`, once it exists; until then
  skipped with that reason).

## Open points

- ~~Gotcha 4 is a defect of `checks/run-cost.py` (maintainer integrity-keeper); not changed here.~~ Fixed (K4 214f747,
  5d39be0); the test marker was removed in run 020 (K4 e354835).
- The runner's table of run 016 shows "Cost USD" per instance; `weights.py` computes it from the input price per model
  (token-meter §2: computed, not an invoice amount).
- Runs of scheduled tasks (Gotcha 9): `agent` needs a mode or option that measures the own session file of a scheduled
  run (one session, one part or several parts of a worker one after the other). Order to token-meter: next run of
  tool-master.

## Tests added after the move

Added in this file by Token_Meter_Lauf_20261126-123440 (run 025 wave 1, order ops/mail/token-meter/026) from `scripts/tests/test_run_cost.py` of run_cost.py 0.2 (built in run 023, K4 471ec47, delivery ops/mail/tool-master/095);
`cd skills/run-cost/scripts && TZ=UTC python3 -B -m unittest discover -s tests` → Ran 32, OK, 0 skipped (2026-11-26 12:39 CET, measured). The list above stays as written; this is what the 32 tests cover:

- `Choice` (3): the unfinished file is taken, two unfinished → exit 2 with a `not measured` line; `--description` picks in a wave; `--agent-id`.
- `Models` (2): `--expect-model sonnet` against an answer of another model; an unknown model leaves the agent total unchanged.
- `Runner` (8): the run-end row, summary with waves, head values and computed totals; a missing agent file → row `not measured`, in no total; the runner's own session not measured → exit 2, row without numbers;
  a second call refused, file unchanged; the runner goes below an old file with `message` rows; head from the `## Active` line; the ID must be a runner's; `tests/fixtures/runner.md` equals the output.
- `Format1` (8): head from the arguments, head from the `## Active` line (wins; `effort` unknown is not `–`); no `--run-id` and no line → exit 1, nothing written; exactly one `run-end` row, digits only, `Tokens:` line with
  `decisions`; unsplit cache write in `Cache write 1h` with the note; a second call for the same instance refused; the agent total counts the format-1 rows of all files of the agent; `tests/fixtures/run.md` equals the output.
- `OwnSession` (5): an own session file is measured and written like an agent file; without a session id → `nicht gemessen`, never estimated; `--session` picks the file and names the agent files that are not counted;
  a session file that starts with a compaction mark → `gap`; `--own-session` excludes `--agent-id`, `--session` needs `--own-session` (exit 1).
- `Check` (3): the written file passes `checks/run-cost.py`; `ProjectAgentA_Lauf_…` with `--agent project-agent-a` passes and is found by the check. The format-check call `checks/cost-format.py --file` (`format_check`) is made in the
  tests that write a file; it exists in the clone now (`checks/cost-format.py`), so the 3 tests that were skipped in the delivery 095 now run and pass.
- `Usage` (1): no mode and a wrong ID → exit 1. `UntilTheGo` (2): without `AGENTS.md` `agent` goes through `messen.py lauf` and writes nothing in K4 (the test uses a stub `messen.py`); `runner` is a pilot only when `agents/runner.md` says IN FORCE.

## Open points – state of run_cost.py 0.2 (run 025 wave 1)

The list under „Open points“ above stays as written; what holds now:

- Replaced: the open point „Runs of scheduled tasks (Gotcha 9)“ – done in 0.2 as `agent --own-session [--session]` (K4 471ec47, delivery 095; tests `OwnSession`). The tool-master order text „next run of tool-master“ is overtaken;
  SKILL.md Gotcha 9 and the Open points section of SKILL.md are tool-master's (wave 2).
- Replaced: „Gotcha 4 is a defect of `checks/run-cost.py`“ – fixed (struck in the list above).
- Open: `--own-session` has not been used by a real scheduled run yet (state item 9); the Digifil-Worker's run order and the task texts must name the call – not part of this skill.
- Open: the format of a real compaction record (`gap_note`, `weights.compaction_info`) is taken from Secretary_1's finding (ops/mail/token-meter/021); no compacted session or agent file was available – only fixtures.
- Open, cosmetic: the `Hinweis:` line about compaction marks counts boundary and summary records, so its number can be twice the number of compactions (the same point as in `sign`).
