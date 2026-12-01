---
name: agency-docs
description: Write or change a file that agents load – AGENTS.md, CLAUDE.md, agents/*.md, skills/*/SKILL.md and references/, folder READMEs, ops/state files – in the form every agent can read and copy without loss. Use it before you write or change such a file; not for messages (skill two-channel) and not for German documents for the operator (docs/<name>/).
maintainer: tool-master          # no scripts; the check checks/agent-docs.py has its own maintainer (integrity-keeper, since K4 7f22537)
metadata:
  definition: "tool-master"
  version: "0.2, 2026-11-26 – Gotcha 3, the check exists (ops/mail/tool-master/130); history: CHANGELOG.md"
---

# agency-docs

Files that agents load are read again and again, by models and in a rendered view, and copied from that view. Their form
must survive all three: plain text first, Markdown only where it changes what a reader sees. The check finds the mechanical
part. What stays your own to see: whether the file has one reader and says only what holds now – a file that mixes use,
build and history makes every agent load what it does not need, at every start.

## Scope

In: `AGENTS.md`, `CLAUDE.md`, `agents/*.md`, `skills/*/SKILL.md`, `skills/*/references/*.md`, the `README.md` of a folder,
`ops/state/*.md`. Out: messages in `ops/mail/` (skill `two-channel`), German documents for the operator in `docs/<name>/`, the
operator's own files. A public version may have its own fine print (operator 26.11.2026 06:46: „Eine Schönschrift kann dann in eine öffentliche Version.“).

## Procedure

1. Check that you are the writer of the file (rule 5; K4 `CLAUDE.md` table and your `writes:`). Someone else's file: send
   its owner a finding with the line and the rule below; do not reformat it yourself.
2. Write or change the text by the format rules below.
3. History goes to the file's change log, not into the text (F4); what no longer holds is marked replaced (rule 6).
4. Run the checks before you commit (`checks/run-all --staged`); `checks/agent-docs.py` reports the mechanical part.

## Format rules

Each with its source; the numbers stay (F1–F7) and are never reused.

- F1 Plain text first. Markdown only where it changes the rendered view or survives copying: headings, `-` lists, code marks,
  tables, code blocks, and `~~…~~` for replaced text (rule 6). Source: operator 26.11.2026 06:46 „Wenn das Zeichen Spart und
  keinen Unterschied macht, kannst du sie einfach in plain schreiben.“ (K4 CHANGELOG K-010).
- F2 Items that other files cite by number (rules, Gotchas) are headings – `### Rule N – Title.`, `### Gotcha N – Title.` –
  with the text below, never a list `1.`: a renderer makes that a list, and the digits are lost when the rendered view is
  copied. Source: K-010 (the digits got lost, #418); operator 08:56 „Ja, stell das gern so um.“ (K-014). Procedure steps
  stay a short list `1.` as in the skill blueprint (Gotcha 1).
- F3 No line break made of two trailing spaces – they are invisible and editors remove them. Source: K4 fa78e6f (operator
  08:51) → K-013, replaced by K-014.
- F4 No bold, no HTML, no HTML comments. The history of a file goes to its change log (`CHANGELOG.md` of the repo or of the
  skill), not into a head comment. Source: K-010 (the head comment of AGENTS.md moved into K-010).
- F5 Code marks around paths, placeholders and names that contain `<…>`, `_` or `*` – otherwise the rendered view hides or
  styles them. Source: K-010 („Code-Zeichen um Pfade bleiben (schützen <name> in jeder Ansicht)“).
- F6 English for files that machines load; the operator's words stay in his language, quoted with „…“ and their time.
  Source: K4 `AGENTS.md` „Language“, rule 4.
- F7 One file, one reader where possible: what only the builder or the history needs goes out of the text agents load every
  time. For a skill this is the blueprint (`skills/README.md`; K4 `docs/idd-paket/skill-blueprint.md` 0.1 section 2).

## Check

`checks/agent-docs.py` (integrity-keeper, since K4 7f22537; rules: K4 `checks/README.md`) blocks in the files of the scope, on the lines a commit
adds: trailing spaces (F3), `<!--` and HTML tags (F4), `**` (F4), `<…>` outside code marks (F5); in `AGENTS.md` also a line that
starts with a list number (F2). It does not judge F1, F6, F7 – those stay yours.

## Gotchas

### Gotcha 1 – Procedure lists vs. F2.
The skill blueprint gives `## Procedure` as a list `1. …`, and „start Procedure step 2“ is cited by number. Rule-keeper's
request (107) says such items are headings. Until the blueprint changes, Procedure stays a list (FAIL-MODE of 107: keep the
blueprint's structure); Gotchas move to `### Gotcha N` at the next rebuild of each skill.

### Gotcha 2 – Old files carry the old form.
On 2026-11-26 09:45:15 CET (measured; K4 af11fb7) 64 files of the scope in K4 held `**`, trailing spaces or `<!--` (every SKILL.md: bold
Gotcha titles). Do not reformat a file only for this; change the form when you change the file, and the check looks only at
added lines. A file you do not write: finding to its writer.

### Gotcha 3 – An edited line keeps its old beginning.
The check pairs an edited line with the old line and reads only what is new in it: an old `**Start:**` at the start of the line may
stay (rule 6, nothing is deleted), text may be appended to it. Bold or a placeholder you add behind the old beginning, a second line
that copies the old beginning, a trailing space and a change at the start of the line still block; the fix is the form of F4, F5 in
the new part only. Source: K4 `checks/README.md` „Run 027 wave 1“, checks/agent-docs.py K4 929253e (order
ops/mail/integrity-keeper/038); tool experience ops/mail/tool-master/130. Gotcha 2 stays true (old lines are not read).

## More

- K4 `CHANGELOG.md` K-010 to K-014 – where the rules come from
- `skills/README.md` – the blueprint of a skill folder (F7)
- skill `two-channel` – messages and orders
