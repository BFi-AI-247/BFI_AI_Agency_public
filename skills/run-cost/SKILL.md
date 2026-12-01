---
name: run-cost
description: At the end of a run, measure what the run cost in tokens from its own session or agent file and write the cost line into the instance's cost file (rule 12), plus the line for the state and the log; as runner, the cost table of the whole council run per agent. Use it once at the end of every run, before the run's final log entry.
maintainer: token-meter      # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.3.1, 2026-11-26 – Gotcha 10 (model without a usage source); run_cost.py 0.2 (471ec47); history: CHANGELOG.md"
  checked-by: "checks/run-cost.py (integrity-keeper)"
---

# run-cost

A run measures once, at its end, without its final answer (Kanon 3.4 §4.8). The number comes from the file the
environment writes, never from the agent tool's report and never from memory. What stays your own to see after the script has run: that the
file it measured is your own run – the model and the instance it names must match your start text (Tool_Master E-003); a
number from another session gives the operator a cost that nobody measured.

## Procedure

1. Finish the work and its commits; then measure (the cost of the final answer and of the last commit is not in the
   number – say "ohne Schlussantwort").
2. `run_cost.py agent …` – it finds the own agent file, checks the model, weights, appends the `run-end` row and the cost
   line, prints the line.
   A run of a scheduled task has no agent file: call `run_cost.py agent --own-session [--session <id>]` instead (run_cost.py
   0.2; former Gotcha 9).
3. Put the printed line into the state (until the Go: STAND of the role file, with the task line of §4.9: task · tokens ·
   decisions N) and into the reply to the runner (field TOKENS).
4. Commit the cost file with the other end-of-run files (skill `mail`, commit form) and sign out (skill `start`, `close`).

## Call

```text
python3 -I skills/run-cost/scripts/run_cost.py agent  --agent <name> --instance <ID>
        [--agent-id <id> | --description "<text of the agent call>" | --own-session [--session <session id>]]
        [--expect-model <part of id>] [--effort <e>] [--run-id <RUN-ID>] [--task <text>] [--decisions N] [--dry-run]
python3 -I skills/run-cost/scripts/run_cost.py runner --instance Runner_Lauf_<…> --run-id <RUN-ID>
        --agents "<ID>=<agent-id>[@<wave>][,…]" [--session <runner session id>] [--dry-run]
```

Exit codes: 0 measured · 2 not measured (the line `Tokens: nicht gemessen – <Grund>` is still written) · 1 wrong usage, or a
second measurement of the same instance. Every argument, the cost file format 1, the run summary and the output:
`references/interface.md`.

## Gotchas

### Gotcha 1 – `subagent_tokens` is not the cost.
The agent tool reports the context of the last request plus output, not the
consumption (runs 001–003, E-004). Measure the agent file.

### Gotcha 2 – Parallel waves.
Without `--description "<Role> Lauf"` token-meter 0.3.1 found no unique agent file in a wave of
three (Tool_Master E-005, runs 004, 006, 007, 011); the runner must name the description in the start order.

### Gotcha 3 – Fallback model.
The agent tool answered with claude-opus-5 instead of sonnet (run 005); read the model field of
the answers before logging model and cost. `weights.py` needs factors for such models (post/tool_master/050 point 3).

### Gotcha 4 – Agent name vs. ID.
Settled in run 018 and run 020 (checks/_kennung.py, K4 214f747, 5d39be0; test marker removed K4 e354835) – text in CHANGELOG.md.

### Gotcha 5 – lauf_messung.py without a mode stops.
Always name the mode (050 point 3); here: `agent` or `runner`.

### Gotcha 6 – The runner's own session gets compacted.
during long waves; its number is then too low – say so (runs 009, 010,
016). After the Go the session file may no longer continue the earlier part: mark `+ Lücke`, never guess.
run_cost.py 0.2 marks it: ` + gap` in `Tokens call` and the note `gap: file restarts at a compaction (<first mark>); the part before it is not measured` (`references/interface.md`; the mark format is not yet seen on a real file).

### Gotcha 7 – Runs have no explain-usage.
(Tool_Master_Lauf_20261120-1212); the source is the session or agent file.

### Gotcha 8 – Measure once, at the end.
Every call re-reads the whole context (Tool_Master E-001); Kanon 3.4 §4.8 asks a run
for one measurement at its end. Messages during the run carry `Tokens: am Ende des Laufs (run-cost)` from `sign run`.

### Gotcha 9 – A scheduled task has no agent file.
Settled in run_cost.py 0.2 (K4 471ec47; ops/mail/tool-master/095, 116): `agent --own-session [--session <id>]` measures the run's own session file (Procedure step 2) – text in CHANGELOG.md.

### Gotcha 10 – A model without a usage source (Mistral, fair use).
A Mistral instance (agent secretary may run `mistral-large-4-0`, agents/MODELS.md „Approved for one agent“) runs under fair use and has
no usage source: no session file, no explain-usage. The script then exits 2 with its own reason (Secretary_2, 26.11.2026: „keine Sitzung
bekannt (CLAUDE_CODE_SESSION_ID fehlt, --session nicht genannt)“). That reason is true but not the cause: write the cost line and the field
Tokens of the signature as „nicht gemessen – Fair-Use, keine Verbrauchsquelle“ (rule 12; order ops/mail/tool-master/135), never a number.

## More

- `references/interface.md` – every argument, where the script reads and writes, cost file format 1, run summary, output
- `references/build.md` – for the maintainer of the script: tests, open points
- `skills/sign/references/interface.md` – „Cost file – format 1“ as defined by `sign`
- `CHANGELOG.md` – versions, who changed what on which order, settled Gotchas
