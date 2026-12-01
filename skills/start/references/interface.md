moved from SKILL.md 0.4.1 (K4 68e3857)

## Interface of `scripts/start.py`

```text
python3 -I skills/start/scripts/start.py open  --agent <name> --instance <ID>|auto --kind chat|run
        [--model <id or alias>] [--effort low|medium|high|xhigh|max] [--run-id AgencyRun-<YYYYMMDD-HHMM>|auto]
        [--until "<YYYY-MM-DD HH:MM:SS>"] [--repo <K4 clone>] [--old-repos <archive_repo>,<legacy-rules-repo>]
        [--check-only] [--format text|json] [--commit-text <file>]
python3 -I skills/start/scripts/start.py close --agent <name> --instance <ID> [--repo <K4 clone>] [--old-repos …]
        [--commit-text <file>]
```

**Inputs**

| Argument | Meaning |
|---|---|
| `--agent` | the agent name, lowercase and hyphenated (`project-agent-a`), as in K4 `agents/README.md` "List of names". Never derived from the ID (Gotcha 3). Unknown name → exit 2. |
| `--instance` | `<Role>_<n>` for a chat, `<Role>_Lauf_<YYYYMMDD-HHMMSS>` for a run (start time, Europe/Berlin, with seconds). The role part, lowercased with `_` and `-` removed, must equal the agent name with `-` removed (`ProjectAgentA_Lauf_…` ↔ `project-agent-a` passes); otherwise exit 2. |
| `--instance auto` | runs only (0.1.5; operator 25.11. 20:51 „Warum "Measure the time" und nicht den entsprechenden Skill?“): the script measures the start time and builds `<Role>_Lauf_<YYYYMMDD-HHMMSS>` from the agent name (`blog` → `Blog_Lauf_…`, `project-agent-a` → `Project_Agent_A_Lauf_…`); the sheet's first line (JSON: field `start`) is the ID – take it from there (Gotcha 15). With `--kind chat` → exit 2. |
| `--kind` | `chat` or `run` – rule 15: a run goes first. |
| `--model`, `--effort` | as named in the start text (rule 14); missing → recorded as `unknown`. Since 0.1.1 the script compares each with the front matter `free:` of `agents/MODELS.md` (models, efforts) and prints `free (MODELS.md)` or `not free – needs approval (rule 14)` (post/tool_master/060 B2; Gotcha 11). |
| `--run-id` | the RUN-ID of the council run that started this instance; `–` for a chat. `auto` (runs only, 0.1.5): `AgencyRun-<YYYYMMDD-HHMM>` of the measured start – for a run that no council run started (a scheduled task such as the Digifil-Worker). |
| `--until` | time of the start statement / approval (runs). Messages newer than this are listed separately as "arrived after the start statement – proposals only" (Gotcha 6). |
| `--repo` | K4 clone (default: the repository that holds `skills/`). |
| `--repo` an installed copy | since agencylib 0.2.6 (skill `mail`, references/build.md item B2): `--repo` may be an installed copy (it holds `agency-install.json`, skill `install`, e.g. Project_Repo). Then everything is read from the copy: rules `AGENTS.md`, change log `CHANGELOG.md`, the names (front matter `name:` of `agents/<name>.md` and the first column of `agents/README.md`), definition `agents/<name>.md`, state file `ops/state/<name>.md`, lessons `ops/lessons/<name>.md`, inbox `ops/mail/<name>/`; no old role file, no `--old-repos` needed; `open` registers in the copy's state file. A `start.py` copied into the copy has the copy as its default `--repo`. Added 2026-11-26 (Tool_Builder_Lauf_20261126-123440, order ops/mail/tool-builder/006; deviation 3 of ops/mail/tool-master/113; checked: K4 start.py and the copied start.py `open --check-only --agent project-secretary` on a temporary install into a copy of Project_Repo – sources all from the copy, exit 0) |
| `--old-repos` | until the Go: the clones of `archive_repo` and `legacy-rules-repo` (role files, `post/`, `kanon/`); default `/work/archive_repo,/work/legacy-rules-repo` – in a wave's work folder pass them (Gotcha 10). |
| `--commit-text` | optional commit text for the registration commit (subject, `Instanz: <ID>`, attribution lines); default: a generated subject with the line `Instanz: <ID>` only. |
| `--check-only` | read and check, register nothing (for a dry look, e.g. by the secretary). |

**Where it reads (switch: `AGENTS.md` exists in the K4 clone = after the Go; same switch as `checks/`)**

| What | Until the Go | After the Go |
|---|---|---|
| Rules and version | `legacy-rules-repo` `kanon/kanon_01_single_agent/regeln.md`, line 1 (`Regelstand: kanon_01 x.y`) | K4 `AGENTS.md`, line `Version:` |
| Change log state | `legacy-rules-repo` `kanon/AENDERUNGEN.md`, newest `L-NNN` | K4 `CHANGELOG.md`, newest entry |
| Agent definition | old role file (`archive_repo` or `legacy-rules-repo` `betrieb/rollen/<file>.md`, file named in K4 `agents/README.md` column "Old role file"); K4 `agents/<name>.md` only where it is IN FORCE (status paragraph) | K4 `agents/<name>.md` – script 0.1.3; but an agent that has not moved yet takes its old role file until its move (K4 `CLAUDE.md`, umzug.md 4.3) – Gotcha 13 |
| State file, register | **pilots** (K4 `agents/<name>.md` says „IN FORCE“, not „NOT IN FORCE“ – today runner and integrity-keeper, since Run 016): K4 `ops/state/<name>.md`, registered by the script · **every other agent**: the script registers nothing; the sheet says „register by hand in DIENST“ of the old role file (Kanon 3.4 §6.2) (A1) | K4 `ops/state/<name>.md`; missing (agent not moved yet) → script 0.1.3 stops with exit 1, register by hand in DIENST (Gotcha 13) |
| Lessons | the role's `…-erfahrungen.md` as named in STÄNDE of the role file; newest `E-NNN` | K4 `ops/lessons/<name>.md` |
| Mail | `archive_repo` `post/<mailbox>/`, mailbox from the POSTFACH line of the role file | K4 `ops/mail/<name>/` |

**Open mail** – a message of kind Auftrag, Anfrage or Befund in the agent's own mailbox that no message of a party (owner
of the mailbox; its own sender in the same mailbox; Secretary or project_secretary when „An:“ names the Betreiber – A2) names
in „Antwort auf“ or „Thema“ – since agencylib 0.2.6 (skill `mail`, references/build.md item B1) its own sender closes it
only when the later message names it in „Antwort auf“ AND its „Thema“ says that it replaces or withdraws it (replaces,
replaced, withdraws, withdrawn, ersetzt, zurückgezogen); a Nachtrag, a Berichtigung of single fields and a new Anfrage
close nothing; Quittung, Lieferung, Information, Berichtigung, Werkzeug-Erfahrung open nothing (`archive_repo`
`post/README.md` step 1). One implementation with `mail open` and `count`: `agencylib.open_mail()` (skill `mail`,
Gotcha 17 there) – not a second parser (Gotcha 4).

**Register (`open`, not with `--check-only`; only where the state file is K4 `ops/state/<name>.md` – after the Go every
agent, before it the pilots)** – under a lock per agent (`/tmp/agency-start-<name>.lock`), after a sync of the K4 clone:
1. Read the active entries of the state file. An entry without sign-out older than 24 hours counts as ended (rule 15;
   Kanon 3.4 §6.2) – list it as "stale, ended by the 24-hour rule", do not change it. A list item under `## Active…`
   that is not in the line format of step 3 (older free-form entries, e.g. „Chat Integrity_Keeper_1: registered since
   …“) cannot be judged by the script: since 0.1.2 it is collected as `active_unparsed` and the sheet says how many there
   are – the instance checks them by hand against rule 15 before it writes (Rule_Keeper post/secretary/108 S1; Gotcha 14).
2. Another active entry and this is a **chat** → exit 3, register nothing. Another active **chat** and this is a
   **run** → register (the run goes first) and print "chat <ID> must not write until this run signs out". Another
   active **run** → exit 3 in both cases.
3. This instance already has an open line → print „already registered: <line>“, change nothing. Otherwise append one line
   to section `## Active` of `ops/state/<name>.md` (the script creates the section at the end of the file when it is
   missing – F3):
   `- <ID> · <chat|run> · since <YYYY-MM-DD HH:MM:SS> CET (measured) · model <m> · effort <e> · run <RUN-ID|–>`
4. Commit only that file with `Instanz: <ID>` through the skill `mail` (commit form), so the entry is on the server
   before the first real step. Not on the server → exit 1.

**Sign out (`close`)** – append ` – ended <YYYY-MM-DD HH:MM:SS> CET (measured)` to this instance's open line; never delete or
rewrite other lines (rule 6). Commit and push as above. No open line → „no open entry of this instance – nothing
changed“, exit 0. Before the Go for a non-pilot: „until the go: sign out by hand in DIENST of <role file>“, exit 0.

**Output** (text; `--format json` gives the same fields, and in addition the free-form lines themselves as `active_unparsed` – the text sheet shows only their number, Gotcha 14)

```text
start · <ID> · <agent> · <kind> · <time> CET (measured)
versions   rules kanon_01 3.4 · log L-084 · lessons E-007        ← quote these in message heads
           (after the Go: rules 4.0 · log K-008 · lessons E-NNN of ops/lessons/<name>.md, E-000 while it is missing)
read       <path of rules> · <change log> · <agent definition> · <state file> · <lessons>   (before the Go for a non-pilot
           definition and state file are the same role file – since 0.1.1 it is listed once)
active     registered <line> | already registered: <line> | another instance active: <ID> (<kind>) since <time> – write
           nothing (exit 3) | until the go: register by hand in DIENST of <role file> (Kanon 3.4 §6.2) | check only
note       stale, ended by the 24-hour rule: <ID> since <time> | chat <ID> must not write until this run signs out
           | <n> free-form line(s) under "## Active" not read by the script – check them by hand (Rule_Keeper 108 S1)
model      opus / high (from start text) · free (MODELS.md) | not free – needs approval (rule 14)
open mail  <n>
  051 · Auftrag · Secretary_1 · 2026-11-25 12:53:33 · <topic> · post/tool_master/051_….md
after start statement (proposals only)
  052 · …
```

**Exit codes** – 0 sheet printed and registered (or `--check-only`) · 1 a file could not be read or the entry did not
reach the server (message names it) · 2 wrong usage (unknown agent, ID does not match the agent) · 3 another instance
is active – write nothing.
