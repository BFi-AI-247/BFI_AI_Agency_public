moved from SKILL.md 0.2.1 (K4 4c782f6, lines 39–108: Interface and Run summary)

## Interface of `scripts/run_cost.py`

**Call as of run_cost.py 0.2** (K4 471ec47, delivery ops/mail/tool-master/095; added in this file by Token_Meter_Lauf_20261126-123440, run 025 wave 1, order ops/mail/token-meter/026; read from `run_cost.py` `args()`):

```text
python3 -I skills/run-cost/scripts/run_cost.py agent  --agent <name> --instance <ID>
        [--agent-id <id> | --description "<text of the agent call>" | --own-session [--session <session id>]]   (the three are mutually exclusive)
        [--expect-model <part of id>] [--effort <e>] [--run-id <RUN-ID>] [--task <text>] [--decisions N]
        [--repo <K4 clone>] [--old-repos <archive_repo>,<legacy-rules-repo>] [--dry-run]
python3 -I skills/run-cost/scripts/run_cost.py runner --instance Runner_Lauf_<…> --run-id <RUN-ID>
        --agents "<ID>=<agent-id>[@<wave>][,<ID>=<agent-id>[@<wave>]…]" [--session <runner session id>]
        [--expect-model <m>] [--effort <e>] [--task <text>] [--repo …] [--old-repos …] [--dry-run]
```

The call block of SKILL.md 0.2.1 follows unchanged (rule 6); 0.2 added `--own-session`, `--session` for `agent`, `--old-repos`, and `--expect-model`, `--effort`, `--task` for `runner`.

```text
python3 -I skills/run-cost/scripts/run_cost.py agent  --agent <name> --instance <ID>
        [--agent-id <id> | --description "<text of the agent call>"] [--expect-model <part of id>]
        [--run-id <RUN-ID>] [--task <text>] [--decisions N] [--repo <K4 clone>] [--dry-run]
        [--effort <e>]                                   (format 1: head; --run-id required for a run)
python3 -I skills/run-cost/scripts/run_cost.py runner --instance Runner_Lauf_<…> --run-id <RUN-ID>
        --agents "<ID>=<agent-id>[@<wave>][,<ID>=<agent-id>[@<wave>]…]" [--session <runner session id>] [--repo …] [--dry-run]
```

| Argument | Meaning |
|---|---|
| `--agent`, `--instance` | as in `start` and `sign`: agent name explicit, the role part of the ID must match it without hyphens |
| `--agent-id` | the id of the own agent file `~/.claude/projects/<folder>/<session>/subagents/agent-<id>.jsonl` if known |
| `--description` | otherwise the text the runner gave the agent call (`"<Role> Lauf"`), matched against `description` in `agent-<id>.meta.json`; required in a wave with more than one agent (Gotcha 2) |
| `--expect-model` | the model of the start text (`opus`, `sonnet`); compared with `meta.json` (`model`, `pickedEffortModel`) and with `message.model` of the answers – a difference is printed, never hidden (Gotcha 3) |
| `--decisions N` | the number of the operator's decisions recorded in this task (Kanon 3.4 §4.9) – counted by the model from its ENTSCHEIDUNGEN entries, written as given |
| `--agents` | runner: each instance of the run with its agent id (the runner knows them from the agent calls) and, after `@`, its wave from the start statement (format 1; without it the cell is `–`) |
| `--expect-model`, `--effort`, `--run-id` | format 1: the head of the cost file (skill `sign`, „Cost file – format 1“) takes `model`, `effort`, `run` from the instance's `## Active` line in `ops/state/<agent>.md`; when there is none (agent not moved yet) from these arguments; `effort` missing → `unknown`; `--run-id` missing for a run → exit 1 |
| `--own-session` | run_cost.py 0.2, `agent`: measure the run's own session file instead of an agent file (a scheduled task has none; former Gotcha 9, order 022 item 3); excludes `--agent-id` and `--description` |
| `--session <id>` | run_cost.py 0.2: `agent` – only with `--own-session` (else exit 1), the session id when `CLAUDE_CODE_SESSION_ID` is not set or not the right one; `runner` – the runner's own session, also the first place where the agent files named in `--agents` are looked up |
| `--task <text>` | run_cost.py 0.2: free text after the RUN-ID in `Run / task` of the row (`<RUN-ID> · <task>`), `agent` and `runner`; a `|` in it becomes `/` |
| `--expect-model`, `--effort` (`runner`) | run_cost.py 0.2 (095 D5): as for `agent` – the runner's own head when `ops/state/runner.md` has no `## Active` line of the instance; shown as `<model> / <effort>` in its row of the run summary |
| `--old-repos` | run_cost.py 0.2: the clones of `archive_repo` and `legacy-rules-repo`, comma-separated, matched by folder name; used only on the path before the Go (`messen.py`), else next to the K4 clone |
| `--repo` | the K4 clone, default: the clone the script lies in (`skills/run-cost/scripts/../../..`); a work folder outside `/work/` needs it (as in `start`, Gotcha 10) |
| `--dry-run` | print the line and what would be written, write nothing (`agent`: `Datei: dry run, nothing written`; `runner`: the whole file is printed) |

**Choosing the file (`agent`)** – in this order: `--agent-id`; the agent files of the own session whose `meta.json`
matches `--description`; the only agent file without `"finished": true`. More than one candidate or none → no number,
exit 2 with `Tokens: nicht gemessen – <Grund>` (token-meter 0.3.1 did this correctly in a parallel wave; never pick one).

Added in 0.2 (read from `run_cost.py` `choose`, `agent_mode`):

- `--agent-id`, `--description` and `--own-session` exclude each other (argparse, exit 1 with two of them).
- `--description` is compared with `description` of `meta.json` ignoring case; one match is taken, several are narrowed to the unfinished ones; one left → taken, else no number (the message names up to four files).
  The candidates are the agent files of `CLAUDE_CODE_SESSION_ID`; where that session has none, those of every session of the project folders.
- `--own-session` (order ops/mail/token-meter/022 item 3, former Gotcha 9, a run of a scheduled task has no agent file): the source is the run's own session file
  `~/.claude/projects/<folder>/<session>.jsonl` – `--session <id>`, else `CLAUDE_CODE_SESSION_ID`; neither known, or not exactly one file → no number, `Tokens: nicht gemessen – <reason>`, exit 2 (never estimated).
  The agent files under `<session>/subagents/` of that session belong to the instances, not to this row, and are named in a `Hinweis:` line. `meta.json` is not read; the note of the row is
  `own session file of a scheduled run`.
- A session or agent file whose first record is a compaction mark holds only the part after the compaction: the row is measured from the restart, its `Tokens call` carries ` + gap`, the note says
  `gap: file restarts at a compaction (<first mark>); the part before it is not measured` (Gotcha 6; the mark format is Secretary_1's finding, ops/mail/token-meter/021 – not yet seen on a real file).

**What it computes** – as `sign`: raw values per answer, weighted per model with `weights.py`, `≤` where the cache write
is not split, an unknown model not weighted. "Rolle gesamt" = sum over all instance files of the agent.

**Where it writes** (switch: `AGENTS.md` exists in the K4 clone = after the Go)

- After the Go, `agent`: appends the `run-end` row (format 1: skill `sign`, „Cost file – format 1“ – the only row of a
  run's file) to `ops/runs/<agent>/<ID>.md` and the line below the table, plain integers:
  `Tokens: call ≈ <n> · agent total ≈ <n> (measured, weighted, without final answer; source agent file agent-<id>.jsonl, <time>) · decisions <N>`
  `checks/run-cost.py` looks for exactly such a line ("tokens" with a number, or "not measured").
- After the Go, `runner`: writes `ops/runs/runner/<ID>.md` in format 1 – head and cost table with the one `run-end` row of
  the runner's own session – and below it the run summary (next section); nothing typed.
- Added in 0.2 (order ops/mail/token-meter/019 S6, delivery 095 D5; read from `run_cost.py` `agent_mode`, `refuse_second_measurement`):
  - Exactly one `run-end` row per instance file: when `ops/runs/<agent>/<ID>.md` already has a format-1 part (`sign.has_format1`), `agent` and `runner` stop with exit 1 and write nothing – a second
    measurement would make a second row. A file before format 1 (old text) gets the new part appended below it, as `sign` does.
  - `Run / task` of the row: `<RUN-ID> · <task>` (`--task`), or the RUN-ID alone, or `–`. `Note`: `without final answer` at the end; before it, in this order: the gap note, `after pause <n> min`
    (a gap of more than 60 minutes before an answer with a cache write of 100000 or more, `weights.pauses`, as in `sign`), `own session file of a scheduled run`, `not weighted – model unknown: <ids>`, `<n> answer(s) without tokens`,
    `upper bound: <n> cache write without split counted as 1 hour (in Cache write 1h)`.
  - The `Tokens:` line below the table: `Tokens: call ≈ <n> · agent total ≈ <n> (measured, weighted, without final answer; source <agent file|session file> <name>, <HH:MM:SS>)`, ` · decisions <N>` only with
    `--decisions`; `≤` for an upper bound, ` + gap` after a compaction; a model without factors → `call not weighted – model unknown`. When nothing could be measured:
    `Tokens: not measured – <reason>` (then ` · decisions <N>` if given) and the row has every number cell `–`.
  - `agent total` = the format-1 rows of all `ops/runs/<agent>/*.md` plus this row, computed.

### Run summary – format 1 (runner only)

```text
## Run <RUN-ID>

| Agent | Instance | Wave | Model / effort (start text) | Model (answers) | Requests | Tokens (weighted) | Cost USD (computed) | Note |
|---|---|---|---|---|---|---|---|---|
| tool-master | Tool_Master_Lauf_20261125-200639 | 1 | opus / high | claude-opus-5-5 (75) | 75 | 1323714 | 5.2949 | – |
| agents total | – | – | – | – | 75 | 1323714 | 5.2949 | – |
| runner | Runner_Lauf_20261125-200508 | – | opus / unknown | claude-opus-5-5 (37) | 37 | 732949 | 2.9318 | without final answer |
| run total | – | – | – | – | 112 | 2056663 | 8.2267 | – |

Tokens: run total ≈ 2056663 · agents ≈ 1323714 · runner ≈ 732949 (measured, weighted; <HH:MM:SS>)
```

- One row per instance of the run, in the order of the start statement; `Agent` from the ID (as `start`), `Wave` from
  `--agents …@<wave>`, `Model / effort (start text)` from the head of the instance's own cost file (format 1; written from
  its start text), `Model (answers)` from `message.model` of its agent file.
- `Requests`, `Tokens`, `Cost USD`: measured by the runner from the agent file after the instance has finished (so they
  include its final answer and differ from the instance's own `run-end` row, which ends before it – say nothing else about
  the difference). A missing agent file → that row `–` and note `not measured – <reason>`; it counts in no total.
- `agents total` = the sum of the instance rows; `runner` = the runner's own `run-end` row; `run total` = both; computed by
  the script, never typed (ops/runs/README.md), digits only, USD four decimals.
- No further text in the file (start, end, sources of the run belong to the runner's state file and the run log).
- Until the Go: the row goes to `legacy-rules-repo` `token-meter/tabellen/<agent>.md` as `messen.py lauf --anhaengen`
  writes it today; nothing in K4 except where an agent is already in force in K4 (runner, integrity-keeper since Run 016:
  `ops/runs/<agent>/`).
- Replaced (run_cost.py 0.2, order ops/mail/token-meter/019 S7 and delivery 095 D5, D8): the K4 file is written after the Go and for an agent that is IN FORCE; the old path through
  `messen.py` stays in `agent` only for a clone without `AGENTS.md` (as in `sign`, D8). The runner never uses it: before the Go a runner that is not a pilot gets exit 1
  (`runner: until the go only a pilot (agents/runner.md IN FORCE) writes ops/runs/`).
- Added in 0.2 (read from `run_cost.py`, `agent_of_instance`, `head_model_effort`, `runner_mode`):
  - `Agent` is found as `start` does it: the role part of the instance ID, compared without hyphens and underscores, against the names in `agents/*.md` (`ProjectAgentA_Lauf_…` → `project-agent-a`);
    only when no agent file matches it is the role part lowercased with `_` → `-`.
  - `Model / effort (start text)` = `<model> / <effort>` from the format-1 head of the instance's own cost file (`ops/runs/<agent>/<ID>.md`); `–` when that file does not exist or has no format-1 head.
    The runner's own row takes it from its own head (`<model> / <effort>`, e.g. `unknown / unknown`).
  - Notes of an instance row: `gap: file restarts at a compaction (<first mark>); the part before it is not measured`, `not weighted – model unknown: <ids>`, `upper bound (cache write without split as 1 hour)`;
    several are joined with `; `, none → `–`. A `Tokens (weighted)` cell carries `≤ ` and ` + gap` as in the cost file.
  - The runner's own row: `without final answer`, plus the gap note when its session file restarts at a compaction. Its session is `--session`, else `CLAUDE_CODE_SESSION_ID`; the agent files of the instances
    are looked up under that session first (`<session>/subagents/agent-<id>.jsonl`) and, when it has none, under every session of the project folders; not exactly one file for an `agent-id` → that row not measured.
  - `agents total` note: `<n> instance(s) not measured, not in the total` when any; `run total` note `runner not measured, not in the total` when the runner has no number.
  - The runner's own `run-end` row (above the summary) has the notes `session <file>.jsonl` and `without final answer`; `--task` goes into its `Run / task` cell after the RUN-ID.
  - The runner's head takes `model`, `effort`, `run` as for `agent` (`## Active` line, else `--expect-model`, `--effort`, `--run-id`, else `unknown`).

**Output** – first line the cost line for state and log (German, token-meter §4 "Lauf"):
`Tokens Aufruf ≈ <n> · Rolle gesamt ≈ <n> (gemessen, gewichtet, ohne Schlussantwort; Quelle Sitzungsprotokoll, Agentendatei agent-<id>.jsonl, <HH:MM:SS>)`,
then `Quelle:` (file, how it was chosen, model fields) and `Hinweis:` lines. Exit codes: 0 measured · 2 not measured
(line `Tokens: nicht gemessen – <Grund>` is still written, so the check sees the reason) · 1 wrong usage.

**Output as of run_cost.py 0.2** (added in run 025 wave 1; read from `run_cost.py`; the paragraph above stays as written):

- `agent`, line 1: `Tokens Aufruf ≈ <n> · Rolle gesamt ≈ <n> (gemessen, gewichtet, ohne Schlussantwort; Quelle Sitzungsprotokoll, Agentendatei agent-<id>.jsonl, <HH:MM:SS>)`;
  with `--own-session` the source reads `Sitzungsdatei <name>.jsonl`; `≤` and ` + Lücke` carry over; with `--decisions N` the line ends ` · Entscheidungen N`;
  a model without factors gives `Aufruf: nicht gewichtet – Modell unbekannt (<ids>)` instead of the number. Then `Quelle:` (path · `Wahl:` how the file was chosen ·
  `meta:` the fields of `meta.json` or `–` · `Modellfeld:` · `letzte Antwort:` time), `Datei:` (what was written and read back, or `dry run, nothing written`) and
  `Hinweis:` lines (model difference, unknown model, compaction marks, the agent files of an own session that are not counted).
- `runner`, line 1: `Tokens Lauf gesamt <n> · Agenten <n> · Runner <n> (gemessen, gewichtet, ohne Schlussantwort)` (`Runner nicht gemessen` when its own session has no number); then `Datei:`
  (`run-end row and run summary written to <path> and read back (not committed)` – the committing stays with the runner) and `Hinweis:` lines for instances not measured.
- Exit codes `agent`: 0 measured · 2 not measured (the `Tokens: nicht gemessen – <Grund>` line is printed and, after the Go, written to the cost file with the note `not measured – <reason>`) · 1 wrong usage.
  Exit codes `runner`: 0 when the runner's own session was measured, else 2 (instances that are not measured are named in `Hinweis:` and do not change the code) · 1 wrong usage.
  Exit 1 (nothing written, reason on stderr) also: the ID is not a run ID (`<Role>_Lauf_<YYYYMMDD-HHMMSS>`), the role part of the ID does not belong to `--agent`, a run without a RUN-ID,
  `--session` without `--own-session`, a negative `--decisions`, no mode, a second measurement (above).

