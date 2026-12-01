moved from SKILL.md 0.4.1 (K4 4375521)

## Interface of `scripts/sign.py`

```text
python3 -I skills/sign/scripts/sign.py chat --agent <name> --instance <ID> [--k <n>|?] [--k-base N]
        [--session <id>] [--continued [--no-usage N]] [--run-id <id>] [--task <text>] [--repo <K4 clone>] [--dry-run]
        [--from N] [--old-repos <archive_repo>,<legacy-rules-repo>]
python3 -I skills/sign/scripts/sign.py app  --agent <name> --instance <ID> [--k <n>|?] --model <part of model id>
        --model-source <text> --requests N --input N --cache-write N --cache-read N --output N [--continued [--no-usage N]] …
python3 -I skills/sign/scripts/sign.py run  --agent <name> --instance <ID> [--k <n>|?] [--repo …] [--dry-run]
  all modes, format 1: [--model <m>] [--effort <e>] [--run-id <RUN-ID>]   (head of a new cost file, when ops/state has no line)
```

| Mode | Instance | Source of the tokens |
|---|---|---|
| `chat` | a chat in Claude Code | the session file `~/.claude/projects/<folder>/<session>.jsonl` (`CLAUDE_CODE_SESSION_ID`, or `--session`), field `usage` per answer |
| `app` | a chat in the Claude app | the five sums of explain-usage, passed in (no model field, no split of the cache write → `≤`) |
| `run` | a run, for a message during the run | none – time and counter only, nothing written (format 1); the run's cost comes from `run-cost` at its end |

| Argument | Meaning |
|---|---|
| `--agent`, `--instance` | as in the skill `start` (agent name explicit; the role part of the ID must match it without hyphens) |
| `--k` | compression counter, `?` if unknown. ~~Always self-reported.~~ Replaced (sign.py 0.4, order ops/mail/token-meter/023): in mode `chat` the script counts K itself (see `--k-base`); `--k` stays as an override – when given it wins, and the second output line says `K from --k (override)` and what the file would give (`K: K5 from --k (override); the session file would give K1 (1 compact_boundary record(s) in the session file + --k-base 0)`); `--k ?` is an override too. Modes `app` and `run`: `--k`, else `K?` (unchanged). |
| `--k-base` | sign.py 0.4, mode `chat` only (else exit 1): whole number ≥ 0, default 0 – the compactions before the retained part of the session file (a file that restarted at a compaction holds only the lines from it on). K = number of records with `"subtype":"compact_boundary"` in the session file + `--k-base`; the summary records of the same compactions (`isCompactSummary`) are not counted a second time (`weights.compaction_info(path)['boundaries']`, weights.py 0.3.1). The output (second line) names the basis: `K: K2 from the session file: 2 compact_boundary record(s) in the session file + --k-base 0`. No session file (no `CLAUDE_CODE_SESSION_ID`, no `--session`) and no `--k` → `K?` and the line `K: K? (nicht prüfbar) – <reason>; pass --k`. **Assumption:** the record format is that of Secretary_1's finding (ops/mail/token-meter/021); no compacted session file was available when 0.4 was built, so the tests (class `KFromSessionFile`) are built on that finding. |
| `--continued` | the session was compacted: explain-usage counts from 0 again, or the session file no longer continues the previous row → "Aufruf" = the whole new part, marked `+ Lücke` (token-meter 0.3.3 `--fortsetzung`) |
| `--no-usage N` | answers without a usage figure (explain-usage note "… nicht gezählt"), only with `--continued` |
| `--run-id`, `--task` | fill the column "run / task" of the cost file (for the plan estimate of token-planner); `--run-id` also fills `run` of the head |
| `--model`, `--effort` | format 1: `model` and `effort` of the head of a new cost file, as the start text names them – used only when `ops/state/<agent>.md` has no `## Active` line of this instance (agent not moved yet); none of both → `unknown` |
| `--dry-run` | print, append nothing |
| `--from N` | all modes, also with `--dry-run`: only when the instance has no signature yet – the first row gets `#N` (whole number ≥ 1, else exit 1); the next call without `--from` goes on with `#N+1`. „No signature yet“ = no row of kind `answer` or `message` in `ops/runs/<agent>/<ID>.md` (after the Go and for pilots), until the Go for the others no signature line of this ID in `archive_repo` `post/**/*.md`. Replaced for the file after the Go (sign.py 0.3, 095 D1): „no signature yet“ = the file has no table row with a number in its first cell, in any layout, old ones included – so a chat that continues below an old file (see D1 under „What it computes“) cannot use `--from`; the until-go test of the second half is unchanged. With a signature already there → exit 1: nothing on stdout, the reason on stderr names the next number (`next would be #NNN`), nothing written, messen.py not called (post/tool_master/059 question 1; built in sign.py 0.2, post/tool_master/063) |
| `--old-repos` | the clones of `archive_repo` and `legacy-rules-repo`, comma-separated, when they are not next to the K4 clone (as in `start` and `mail`); until the Go the counter and messen.py need both |

**What it computes**

- Raw values per answer: input, cache write 5 min, cache write 1 h, cache read, output, model (`message.model`).
- Weighted with the factors of `weights.py` per model, unit input = 1: input·1 + cache write 5 min·1.25 + cache write
  1 h·2 + cache read·(0.05 | 0.1 | 0.025 by model) + output·5 (token-meter `verfahren.md` §2; prices from the price list,
  date of the list in the file). A model missing in the table → that part "nicht gewichtet – Modell unbekannt", never a
  guessed factor; "Rolle gesamt" does not count it.
- "Aufruf" = since the previous signature row of this instance (the raw values of that row must match the first answers
  of the source, otherwise no number – say so; sign.py 0.3 recognises a session file that restarts at a compaction by its mark
  (or by `--continued`) and measures it from the restart as a row with `+ gap`, only a restart without a mark still gives no number
  – 095 D4, the wording in SKILL.md Gotcha 3 is tool-master's). "Rolle gesamt" = the sum of "Aufruf" over all instance files of the agent
  (`ops/runs/<agent>/*.md`), never typed (ops/runs/README.md); `≤` and `+ Lücke` carry over.
- **Counter of a chat that continues below an old file** (sign.py 0.3, 095 D1): the highest number in the first cell of any table
  row of the whole file + 1 – the old layouts have no `Kind` column, so „rows of kind `answer`“ cannot be used there (Secretary_1.md:
  last old row 158 → `#159`). A file without numbered table rows (Integrity_Keeper_1.md: bullet lines) starts at `#001` unless
  `--from` is given. In a file that has format-1 rows only, this is the highest `#` + 1 as before.
- **First format-1 row below an old file** (sign.py 0.3, 095 D2): there is no previous format-1 row to take a difference from, so its
  `Tokens call` is the whole session so far, and the note says `first row of format 1: whole session so far; the rows above are not
  counted`. A new file (no old text) has the same first row without that note; the old rows count in no agent total.

**Where it writes** (switch: `AGENTS.md` exists in the K4 clone = after the Go; same switch as `checks/`)

- After the Go: one row appended to `ops/runs/<agent>/<ID>.md` (created with its head if missing), read back – in format 1
  (section „Cost file – format 1“); mode `run` writes nothing.
- Until the Go: the row goes to `legacy-rules-repo` `token-meter/tabellen/<agent>.md` as messen.py 0.3.3 writes it
  (Kanon 3.4 §4.8 assigns that file); the K4 file is not written. (sign.py 0.3, 095 D8: this path is unchanged and still writes the
  old form; format 1 applies after the Go and for pilots. The Go is past – K4 `AGENTS.md` exists – so it runs only in a clone without it.)
- Pilots – agents whose `agents/<name>.md` says „IN FORCE“ (today runner and integrity-keeper, ops/README.md) – write the
  K4 file already now, the same rule as skill `run-cost` and the same test as `start.py` (post/tool_master/059 question 2).
  ~~Kanon 3.4 §4.8 still governs them until the Go: their row in the old table they write as today with messen.py.~~ Replaced
  (sign.py 0.3, 095 D8): a pilot's row is written in format 1 into its K4 file, not through messen.py.
- Commit and push stay with the agent (with its next commit; skill `mail`, commit form).

### Cost file – format 1

The one format of every file `ops/runs/<agent>/<ID>.md` (operator 25.11.2026 20:24, order ops/mail/tool-master/070). Written
only by the scripts of `sign` and `run-cost` – never by hand, never re-typed. English. In force for every file the scripts
create or extend from the script version that writes it (status above); older files: "Files before format 1" below.

```text
# <ID> – cost
Agent: <name> · kind: chat|run · model: <m> · effort: <e> · run: <RUN-ID|–> · format: 1

| # | Time (measured) | Kind | Model | Requests | Input | Cache write 5m | Cache write 1h | Cache read | Output | Tokens call (weighted) | Tokens agent total (weighted) | Cost USD (computed) | Run / task | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 405 | 2026-11-25 20:01:54 CET | answer | claude-opus-5-5 (3) | 127 | 268 | 0 | 863107 | 31338882 | 136200 | 66113 | 3974426 | 0.2645 | – | – |

Tokens: call ≈ 66113 · agent total ≈ 3974426 (measured, weighted; source session file 9eb1…jsonl, 20:01:54)
```

**Head** – line 1 `# <ID> – cost`, line 2 the six fields in this order, written once when the file is created:

| Field | Value and source |
|---|---|
| `Agent` | the agent name (`--agent`), the same as the folder |
| `kind` | `run` when the ID contains `_Lauf_`, else `chat` |
| `model`, `effort` | as the start text names them (rule 14) – alias or id as written there. Source in this order: the instance's line under `## Active` in `ops/state/<agent>.md` (skill `start` writes it from the start text); else `--model` / `--effort`; else `unknown`. Never `–`. |
| `run` | kind `run`: the RUN-ID of the start text (same sources, `--run-id`); a run without one is a usage error (exit 1). Kind `chat`: `–`. (sign.py 0.3, 095 D7: the error applies to modes `chat` and `app` as well when the ID has `_Lauf_` and neither the `## Active` line nor `--run-id` gives a RUN-ID – nothing is written. Mode `run` writes no file and does not check.) |
| `format` | `1` |

**Table** – exactly these 15 columns, every row 15 cells, one table per file (the runner adds its run summary, skill
`run-cost`). `–` is the only empty marker.

| Column | Content |
|---|---|
| `#` | chat: the answer counter `NNN`, three digits or more, without gaps (`--from N` once); kind `run-end`: `–` |
| `Time (measured)` | `YYYY-MM-DD HH:MM:SS CET` or `CEST`, Europe/Berlin, from the clock |
| `Kind` | chat: `answer` – one row per signature, answers and messages alike; run: exactly one row `run-end` (skill `run-cost`). No `message` rows: a run signs its messages with time and counter only (below) |
| `Model` | the model ids that answered (`message.model`), `<id> (<answers>)`, comma-separated; app: `<id> (from <source>)`. The head says what was asked, this column what answered. (sign.py 0.3, 095 D3: the models of the answers **new since the previous row**; `–` for a row without a new answer – the first sentence said only „the model ids that answered“.) |
| `Requests` … `Output` (6 cells) | raw values of the source (session file, agent file, or the sums of explain-usage), **cumulative** at the time of the row; digits only. A cache write without split goes into `Cache write 1h` (upper bound) and the note says how much. |
| `Tokens call (weighted)` | since the previous row; digits, prefix `≤ ` for an upper bound, suffix ` + gap` after a compaction. No new answer in the source since the previous row → `0` and the note `no new answer since #NNN` – never a copy of the previous row with `–`. |
| `Tokens agent total (weighted)` | the sum of `Tokens call` over all format-1 rows in `ops/runs/<agent>/*.md`, computed (Gotcha 9); same prefix and suffix rules |
| `Cost USD (computed)` | four decimals with a point (`5.0314`), from `weights.py`; `–` only when not weighted (model unknown) or not measured |
| `Run / task` | `<RUN-ID> · <task>` or `–` |
| `Note` | English free text, `–` if none. A row without a number: every number cell `–`, note `not measured – <reason>`. (sign.py 0.4, order 023: a chat or app row ends its note with `K<n>` or `K?` – the count of that signature, separated by `; `, e.g. `no new answer since #402; K0`; `not measured – <reason>; K1` keeps `not measured` at the start.) |

**Numbers** – in the file only plain integers (`518843`), no thousands separator of any language; USD with a decimal point.
The German form with dots (`518.843`) and „+ Lücke“ appear only in the signature line, which the operator reads.

**Below the table** exactly one line for the last row:
`Tokens: call ≈ <n> · agent total ≈ <n> (measured, weighted[, without final answer]; source <file>, <HH:MM:SS>)[ · decisions <N>]`
(`≤` instead of `≈` for an upper bound), or `Tokens: not measured – <reason>`. (sign.py 0.3, 095 D6: `<file>, <HH:MM:SS>` names the source kind – `session file <name>, <HH:MM:SS>` (mode `chat`) or `explain-usage, <HH:MM:SS>` (mode `app`); `run-cost` writes `agent file <name>, …` or `session file <name>, …` for a run – and after a compaction the number carries ` + gap`: `call ≈ 66113 + gap`.) Nothing else is written into the file:
explanations go into `Note` or the state file. `checks/run-cost.py` finds this line; the format check (proposed to
integrity-keeper, ops/mail/integrity-keeper/) reads the rest.

**Signing a run's messages** – `sign.py run` writes no row. The counter of a run is the highest `#NNN` of its ID in the
signature lines of `ops/mail/**/*.md` (K4 and the repos given in `--old-repos`, e.g. Project_Repo) + 1; the message itself
is the record. The run's cost is the one `run-end` row.

**Files before format 1** (rule 6: nothing deleted, nothing rewritten). The 16 cost files in `ops/runs/` at K4 37a3e55 (four
layouts, ops/mail/tool-master/070 F1) and every file the scripts write before they implement format 1 stay as they are:
they are measured records, the sessions behind them are partly compacted or gone, and a run file has no writer any more
once its instance has ended (rule 5). The format check knows them by Git (added before the commit that brings format 1 to
`sign.py`). A chat that goes on in such a file (Secretary_1, Rule_Keeper_1, Integrity_Keeper_1) gets, at its next
signature, an empty line, a new head line 2 (`Agent: … · format: 1`) and a new table appended below the old text; only
that part is format 1. Their old rows and prose count in no agent total; the totals before the go stay in
`legacy-rules-repo` `token-meter/tabellen/<agent>.md` (archive).

**Output** – first line the signature exactly as it is to be pasted; in mode `chat` the second line is the `K:` line (sign.py 0.4); then `Zeit:`, `Quelle:` (file, choice, model field,
time of the last answer counted), `Datei:` (sign.py 0.3: what was written, or „dry run, nothing written“, or for a run „nothing written“) and `Hinweis:` lines. Exit codes: 0 measured · 2 signature printed with
`Tokens: nicht gemessen – <Grund>` (time and counter are always there) · 1 wrong usage (nothing printed, nothing written).

No usage source (sign.py 0.5, order 20261126-sec-12; operator 26.11.2026 21:3x: Mistral instances should not have to output the cost line in
every answer). Cause: modes `chat` with no session known – `CLAUDE_CODE_SESSION_ID` is not set and `--session` is not named, as in a Mistral
instance under fair use (Secretary_2: rows 001–012 of its cost file carry „keine Sitzung bekannt …“). The script then
- prints the signature without the `Tokens: …` clause – the first line ends after the time: `<ID> · #<NNN> · K? (nicht prüfbar) · <time> (gemessen)`
  (`K<n>` if `--k` is given) – and a `Hinweis: Tokens-Klausel entfällt – keine Verbrauchsquelle: <reason>; …` line says why;
- still writes the cost row (rule 12): every number cell `–`, `Note` = `not measured – no usage source (no session known: CLAUDE_CODE_SESSION_ID
  missing, --session not named); K<n>` (starts with `not measured`, as the format check reads it), and the line below the table
  `Tokens: not measured – no usage source (…)`; the counter goes on without a gap;
- exits 2 as before (no number was measured) – a caller that needs exit 0 must not use this mode for such an instance (finding in the delivery:
  `mail.py --sign-args` treats exit ≠ 0 as „no signature“; pass `--signature` with the printed line).
Every other reason for „nicht gemessen“ keeps the clause, because it is a failure and the operator should see it: a session that is named but has no
file or several, a session file without an answer with usage, a restart without a mark, `app` without usable sums. A measured instance keeps the full line.
Modes `run` (message before the run's end: `Tokens: am Ende des Laufs (run-cost)`) and `app` are unchanged; a run without a usage source is covered by
`run-cost` Gotcha 10. Tests: class `NoUsageSource` in `scripts/tests/test_sign.py` (9 tests).
