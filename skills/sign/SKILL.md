---
name: sign
description: Sign an answer or a message – measure the time, count the answer, measure the token cost since the last signature, append the cost line to the instance's own cost file, and print the finished signature line. Use it before every chat answer and for every message a run writes (rule 13; K4 AGENTS.md "What you load when").
maintainer: token-meter          # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.5, 2026-11-26 – blueprint (K4 docs/idd-paket/skill-blueprint.md 0.1); sign.py 0.4, weights.py 0.3.1; history: CHANGELOG.md"
---

# sign

One call gives the whole signature: time, counter, compression count, tokens. The model never types a number of the
signature itself (rule 1: source before memory; Kanon 3.4 §5.3, §4.8). What stays your own to see: that the
line you paste is the line the script printed for this answer – a typed or copied number gives the operator a cost that
nobody measured.

## The signature line

German, because the operator reads it (K4 AGENTS.md "Language"); the form of Kanon 3.4 §5.3 with the tokens of
token-meter `verfahren.md` §4:

```text
<ID> · #<NNN> · K<n> · <YYYY-MM-DD HH:MM:SS> CET|CEST (gemessen) · Tokens Aufruf ≈ <n> · Rolle gesamt ≈ <n> (gemessen, gewichtet)
```

- `#<NNN>` – the instance's answer counter from #001, without gaps: the highest `#NNN` of the signature rows (kind
  `answer` or `message`) in the instance's cost file + 1 (`next_counter`, sign.py 0.2). Without `--from` and without gaps
  that is the number of signature rows + 1; with `--from` the first row carries `#N`, so the count of rows would be wrong
  (Token_Meter post/tool_master/063, deviation 1). A signature row whose number cannot be read → fallback: number of
  signature rows + 1. Every signed answer and every signed message counts (Integrity_Keeper finding P7, post/tool_master/047:
  two messages without `#NNN`). Never the message number.
  **Format 1 (cost file):** a run writes no `message` rows; its counter is the highest `#NNN` of its ID in the signature
  lines of `ops/mail/**/*.md` (K4 and the repos of `--old-repos`) + 1 – the messages are the record. A chat counts its
  `answer` rows as above (section „Cost file – format 1“, since 0.5 in `references/interface.md`).
  Until the Go (no K4 file for non-pilots): the highest `#NNN` of this ID in the signature lines of `archive_repo`
  `post/**/*.md` + 1 – exact for runs; chat answers that are no message are not counted, and the script says so.
  An instance that has counted before its cost file exists (a chat at the Go, e.g. Rule_Keeper_1, who signed
  post/tool_master/053 with #395) passes its next number once with `--from N`: the first row gets `#N`, and the count
  goes on without a gap (Kanon 3.4 §5.3; post/tool_master/059 question 1).
- `K<n>` – compressions of this instance's context. Since sign.py 0.4 (order ops/mail/tool-master/073, ops/mail/token-meter/023)
  in mode `chat` K = the number of records with `"subtype":"compact_boundary"` in the session file, plus `--k-base N` for
  compactions before the file's retained part (a file that restarted at a compaction holds only the lines from it on);
  the summary records (`"isCompactSummary":true`) are not counted a second time. `--k` stays as an override and the output
  says so. The row of the cost file records K. Modes `app` and `run`: `--k`, unsure → `K?` with „(nicht prüfbar)“.
- Tokens – as token-meter §4: `≈` measured; `≤` when part of the number is an upper bound (app chat, cache write without
  split); `+ Lücke` after a compaction; `Tokens: nicht gemessen – <Grund>` when there is no source. Run messages before
  the end: `Tokens: am Ende des Laufs (run-cost)` – a run measures once at its end (Kanon 3.4 §4.8). The `Tokens:` line of
  the cost file names its source: `session file <name>, <HH:MM:SS>` (chat), `explain-usage, <HH:MM:SS>` (app); `run-cost`
  writes `agent file …` or `session file …` (sign.py 0.3, ops/mail/tool-master/095 D6).
- Numbers with a dot as thousands separator (German, as today); the cost file keeps raw integers.

## Procedure

1. **Chat:** before every answer `sign.py chat --agent <name> --instance <ID>`; the first line of the output is the last line
   of the answer, unchanged. The second line (`K: …`) says where K comes from – read it (Gotcha 11). The script appends the
   cost row to `ops/runs/<agent>/<ID>.md`; commit it with your next commit.
2. **Run:** for every message `sign.py run --agent <name> --instance <ID>` – or let `mail.py send --sign-args` call it. It
   writes nothing; the run's cost comes once at its end from the skill `run-cost`.
3. **App chat:** `sign.py app` with the five sums of explain-usage (`≤`, Gotcha 7).
4. **Exit code 2:** the line says „Tokens: nicht gemessen – <Grund>“; paste it as printed, never fill a number in.

## Call

```text
python3 -I skills/sign/scripts/sign.py chat --agent <name> --instance <ID> [--k <n>|?] [--k-base N]
        [--session <id>] [--continued [--no-usage N]] [--run-id <id>] [--task <text>] [--repo <K4 clone>] [--dry-run]
        [--from N] [--old-repos <archive_repo>,<legacy-rules-repo>]
python3 -I skills/sign/scripts/sign.py app  --agent <name> --instance <ID> [--k <n>|?] --model <part of model id>
        --model-source <text> --requests N --input N --cache-write N --cache-read N --output N [--continued [--no-usage N]] …
python3 -I skills/sign/scripts/sign.py run  --agent <name> --instance <ID> [--k <n>|?] [--repo …] [--dry-run]
  all modes, format 1: [--model <m>] [--effort <e>] [--run-id <RUN-ID>]   (head of a new cost file, when ops/state has no line)
```

Exit codes: 0 measured · 2 signature printed with `Tokens: nicht gemessen – <Grund>` · 1 wrong usage, nothing printed or
written. Every argument, where it writes, the cost file (format 1) and the output in full: `references/interface.md`.

## Gotchas

1. **Counter = answer counter.** Signatures without `#NNN` (post/idd_paket/012 and post/secretary/063, Tool_Master_1,
   24.11.; Integrity_Keeper finding P7, post/tool_master/047) and the message number used as counter (post_senden.py up
   to 0.6, run 013) both break §5.3. Take the line from this script.
2. **After a pause the cost lands on the wrong row.** After more than about an hour without an answer, the environment
   rewrites the whole context into the cache at the next answer; because a row measures the previous answer plus the
   measuring call, the load shows one row later (IDD_Paket_2, post/tool_master/048: 1 h 29 → ≤ 429.125, 3 h 04 →
   ≤ 596.238, 8 h 10 → ≤ 835.688; after 51 and 33 minutes nothing). Mark such rows "after pause"; whether the 1-hour
   assumption holds there is not known.
3. **Compaction.** After a compaction explain-usage counts from 0 and may report an answer without a figure;
   `--continued --no-usage 1` was tried on real numbers and works (IDD_Paket_2, 048, row 14, 24.11. 14:52). Since sign.py
   0.3 a session file that restarted at a compaction is recognised by its mark (or by `--continued`) and measured from the
   restart as a row with `+ Lücke`; only a restart without a mark still stops the script (exit 2) instead of guessing
   (ops/mail/tool-master/095 D4). The form of the mark is taken from Secretary_1's finding ops/mail/token-meter/021; no
   compacted session file has been tried yet (ops/mail/tool-master/111) – the first one decides.
4. **Agent name vs. ID.** messen.py refused `ProjectAgentA_Lauf_…` for the table `project-agent-a` (runs 004, 006, 007, 011,
   016). Compare without hyphens and underscores; take the agent name from `--agent`.
5. **Fallback models.** The agent tool can answer with another model than asked (claude-opus-5 instead of sonnet, run 005);
   `weights.py` needs factors for every model that can appear, otherwise the row is not weighted (050 point 3).
   Since weights.py 0.2 (K4 0caf784) claude-opus-5 has its factors from the price list; a model still missing gives
   „nicht gewichtet – Modell unbekannt“, and the row does not count in „Rolle gesamt“. Never put in a guessed factor; a
   fetch of the price list needs the operator's approval in the run.
6. **`subagent_tokens` is not consumption.** The agent tool reports the context of the last request plus output (E-004);
   never use it as a cost figure.
7. **App chats have no model field and no cache split.** The model comes from the system text (`--model-source`), the
   number is `≤` (cache write counted as 1 hour).
8. **Time.** Europe/Berlin from the clock, never from memory or a fixed offset (post_senden.py before 0.4: UTC as CET).
9. **No sum by hand.** "Rolle gesamt" is computed from the files; a typed total drifts (ops/runs/README.md).
10. **Four layouts in one folder.** By 25.11. 20:24 `ops/runs/` held four layouts side by side – prose with a free
   „Tokens:“ line, the script table, per-run summary tables with typed totals, bullet lists – and three number formats
   (`1.401.215`, `836,944`, `518843`); heads with `model: –` and `run: –` although the start text named both; rows of kind
   `message` with every value `–`; two rows that copied the row before with no call value (operator 20:24: „Ihr schreibt
   da alle ziemlich unterschiedlich“; ops/mail/tool-master/070 F1–F5). Hence format 1, written only by the scripts and
   checked without a model. Never write or repair a cost file by hand; a wrong file is a finding to token-meter.
11. **K counts compactions of the context, not of the conversation shown to the operator.** Secretary_1 signed „K0“ in every
    answer although its context was compacted at least three times (23.11., 24.11. about 19:15, 25.11. 14:45); the session file
    held two `compact_boundary` records (2026-11-24T18:16:05Z, 2026-11-25T13:45:01Z) and its token table even said „ab
    Verdichtung“ (operator 25.11.2026 20:55, chat Secretary_1, Nachrichtenzeit, nicht gemessen, übernommen aus
    ops/mail/tool-master/073: „Was mir übrigens auffällt. Du hast noch keine einzige Kompression notiert.“). Check K at every
    answer; a chat that does not know its count writes `K?`, never `K0`.

## More

- `references/interface.md` – every argument, what it computes, where it writes, the cost file format 1, the output
- `references/build.md` – for the maintainer of the script: tests, open points
- `CHANGELOG.md` – versions, who changed what on which order, settled open points
