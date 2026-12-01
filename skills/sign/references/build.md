moved from SKILL.md 0.4.1 (K4 4375521)

## Tests the script must pass

- Counter: three `chat` calls give #001…#003 without a gap; a second instance of the same agent starts at #001. A run
  whose ID signs two messages in `ops/mail/` (one of them in a repo of `--old-repos`) gets #003 from `sign.py run`, and
  its cost file is not created or changed.
- Format 1 (section „Cost file – format 1“): a new file has head line 2 with the six fields; `model`/`effort`/`run` come
  from the `## Active` line of `ops/state/<agent>.md`, else from `--model`/`--effort`/`--run-id`, else `unknown` – never
  `–`; a file written by the script passes the format check of integrity-keeper (`--file`, once it exists; until then the
  test is skipped with that reason). Every number cell is digits only (no `.` or `,` as separator); an unsplit cache
  write lands in `Cache write 1h` with the note; a second signature without a new answer in the source gives
  `Tokens call` `0` and the note `no new answer since #NNN` (case Rule_Keeper_1 rows 403/404); after a compaction the
  suffix is ` + gap` in the file and „+ Lücke“ only in the signature; the `Tokens:` line carries plain integers.
- A file without a format-1 head (written before format 1, e.g. `ops/runs/secretary/Secretary_1.md`): the next `chat`
  call appends an empty line, a format-1 head line and a new table below the old text, which stays byte for byte; the
  agent total counts only the format-1 rows.
- Weighting: the hand-computed cases of token-meter 0.3 (Opus with 1-hour cache, Sonnet with 5-minute cache in one file,
  file without `cache_creation` → `≤`, unknown model → no number) give the same numbers through `weights.py`.
- `app` with smaller sums than the previous row and without `--continued` → exit 2; with `--continued` → `+ Lücke`.
- Pause: a gap of more than 60 minutes before an answer with a large cache write → note "after pause" on that row.
- Agent total: two instance files of one agent are summed; a file of another agent is not.
- Time: Europe/Berlin with `TZ=UTC` in the environment; CET/CEST by date.
- ID `ProjectAgentA_1` with `--agent project-agent-a` passes.
- `--from 412` on an instance without a cost file → `#412`, the next call `#413`; `--from` when the file already has a
  signature row → exit 1, file unchanged. Built with 9 tests in sign.py 0.2 (post/tool_master/063): also a `message` row
  blocks `--from`, all three modes, `--from` 0, -3, x, 1.5 → exit 1, `--dry-run` writes nothing, until the Go a signature
  in `archive_repo` post/ → exit 1 without calling messen.py, a pilot counts in its K4 file.

## Open points

- Rule 12 asks for the cost "in its own file under `ops/runs/<agent>/`"; until the Go Kanon 3.4 §4.8 names the table in
  `legacy-rules-repo` `token-meter/tabellen/`. Moving the existing tables (raw values, "Rolle gew. (0.3)") into the K4
  files is not part of this skill – to be decided with the migration plan (Secretary).
- `app` depends on explain-usage in the chat (used today by IDD_Paket_2 with `messen.py summen`); runs have no
  explain-usage (Tool_Master_Lauf_20261120-1212) and use the session or agent file.

## Tests added after the move

- sign.py 0.4 (order ops/mail/token-meter/023; run 024 wave 4): class `KFromSessionFile` in `scripts/tests/test_sign.py`, 9 tests, built on the
  compaction record format of Secretary_1's finding (ops/mail/token-meter/021) – no compacted session file was available (assumption): a session
  file with 0, 1 and 2 `compact_boundary` records (each with a summary record) → K0, K1, K2 and the Note ends with it; `--k-base 1` with 2 records
  → K3; `--k 5` overrides and the second output line says so and what the file would give; a file without records and `--k ?` → K?; no session
  file and no `--k` → K? with the signature still printed (exit 2); the next call counts again and a new compaction raises K; modes `app` and
  `run` unchanged (no `K:` line); `--k-base` −1, `x`, 1.5 and in mode `run` → exit 1, nothing written; `weights.compaction_info(path)['boundaries']`
  counts only the boundary records, `marks` keeps counting both. Existing tests: the Note of a row ends with `K0`; the two fixtures were rewritten.

- sign.py 0.5 (order 20261126-sec-12; run 030 wave 1): class `NoUsageSource` in `scripts/tests/test_sign.py`, 9 tests – no session known (no `CLAUDE_CODE_SESSION_ID`, no `--session`) →
  exit 2, first line = ID, counter, K, time only (no `Tokens`, no `Rolle gesamt`), one `Hinweis: Tokens-Klausel entfällt` line, the cost row written with every number cell `–` and
  `not measured – no usage source (…); K<n>`, the `Tokens: not measured – no usage source` line below the table, 15 cells; the counter goes on (#002); `--dry-run` writes nothing;
  a named session without a file and a session file without answers keep the `Tokens: nicht gemessen – …` clause; a measured instance keeps the full signature; a run message is unchanged.
  The test `test_no_session_no_number_but_signature` (Names) was changed: it asserted the clause for exactly this case (replaced, not deleted).
