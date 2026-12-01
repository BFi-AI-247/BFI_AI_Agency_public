# checks/

Checks run without a model: each is a standalone script that passes or blocks; `run-all` starts them all.
Language: English.

**Writers:** each check names its maintaining agent in its header; that agent writes it. tool-master steers which checks
exist (like skills).

`_kennung.py` is a helper of the checks (agent name from the role part of a Kennung: `ProjectAgentA_Lauf_…` → `project-agent-a`), not a
check; `run-all` skips files that start with `_`. Every check accepts all options of `run-all` (also `--force`); one test guards it.

**Another repo** (e.g. `Project_Repo`, whose agents are defined in its own `agents/`): `--agents-dir DIR` names the folder with the
agent files (repeatable; the first folder that has `agents/<name>.md` counts, the names of all folders are known). Unprefixed
entries of `writes:` mean the repo that holds the agent file, so one call checks one family of agents:

```text
checks/run-all --dir <Project_Repo clone> --range <rev-range> --agents-dir <Project_Repo clone>/agents      # the project agents
checks/paths-in-writes.py --dir <Project_Repo clone> --range <rev-range> --repo Project_Repo --agents-dir <K4>/agents   # role-master there
```

A Kennung may have a role segment that starts with a digit (`ProjectMate_1C_Lauf_20261125-164140` -> `projectmate-1c`); the pattern is
`_kennung.KENNUNG`, used by commit-instance, paths-in-writes and run-cost (post/integrity_keeper/021, lesson E-004).

**`maintainers.py`** (since 2026-11-25, operator 21:36 „feld im agenten. aufführen in readme- und checker.“; order ops/mail/integrity-keeper/028): every skill and
every check has exactly one maintainer, and `maintains:` in `agents/<name>.md`, `maintainer:` in `skills/<name>/SKILL.md` / the line `Maintained by:` in the head of
each check, and the column „Maintains“ of `agents/README.md` agree (rules M1–M4 in the head of the script; the README cell must name entries in backticks, `none`, or
`checks/` (all <n> files) – the count is compared). It reads the state of the repo, not commits. It has the line `In run-all: no (…)` in its head, so `run-all` skips it
and names it in the summary; run it by hand (`checks/maintainers.py`). Reason: it names itself as a check that `agents/integrity-keeper.md` `maintains:` (role-master) and
the README cell do not list yet. When role-master has added them the line is set to `In run-all: yes`. Another repo's agents: `--agents-dir` as above.
Replaced 2026-11-26 (Integrity_Keeper_Lauf_20261126-092842, order `ops/mail/integrity-keeper/032` item 3): role-master listed `checks/maintainers.py` and `checks/cost-format.py` (K4 d3dcd37, receipt `ops/mail/integrity-keeper/033`); the line in the head is now `In run-all: yes`, so `run-all` starts the check. A new file in `checks/` blocks it until `maintains:` and the README cell name the file (lesson E-008): ask role-master before you add one.

**`cost-format.py`** (since 2026-11-26, request `ops/mail/integrity-keeper/024` of Tool_Master, operator 25.11.2026 20:24 „Lass das bitte Tool_Master aufnehmen und gerade ziehen.“;
Integrity_Keeper_Lauf_20261126-065307, run 023 wave 3): every cost file `ops/runs/<agent>/<ID>.md` that the checked range adds or changes (or `--all`, or `--file PATH`) has
format 1 (skill `sign` 0.4 „Cost file – format 1“, skill `run-cost` 0.2 „Run summary – format 1“): head with model, effort and run, the 15 fixed columns, plain integers, a `0` row instead of
a copy, the Tokens line and – for the runner – the summary with recomputed totals (rules C1–C10 in the head of the script). Files whose first commit is `FORMAT1_SINCE` (K4 471ec47, the commit in which
sign.py 0.3 / run_cost.py 0.2 first write format 1) or older are old and pass; a head line `Agent: … · format: 1` that is not line 2 starts the checked part of an old chat file (rule 6: old text is
not judged). It is part of `run-all`. It needs no second check list: `checks/run-cost.py` still answers „has every instance a cost line“. Another repo: `--since REV`; without that commit in its
history the check passes and says so.

`agent-docs.py` (since 2026-11-26, request `ops/mail/integrity-keeper/034` of Tool_Master on the operator's word 26.11. 08:59 in chat Rule_Keeper_1, order 035 item 1;
Integrity_Keeper_Lauf_20261126-124258, run 025 wave 2): the mechanical part of skill `agency-docs` (rules F1–F7). It reads only the lines a commit ADDS in the files of its
scope (`AGENTS.md`, `CLAUDE.md`, `agents/*.md`, `skills/*/SKILL.md`, `skills/*/references/`, the `README.md` of a folder but not the root one, `ops/state/*.md`; not `ops/mail/`, not `docs/`),
never inside the YAML front matter, a fenced code block or code marks (also a code span over several lines of one paragraph). Blocks D1 trailing space or tab (F3), D2 `<!--` (F4), D3 `**` (F4, F5),
D4 `<…>` outside code marks (F4, F5), D5 a line that starts with a list number, in `AGENTS.md` only (F2). `~~…~~`, the German quotes „…“, a single `*`, arrows and comparisons are not blocked.
The message names file, line, rule and „write it in the form of skill agency-docs F<n>“. Ranges: `A..B` is the net change (a line fixed inside the range is not read), a single revision judges each commit;
`--all` is the audit of whole files (63 files of K4 hold the old form on 2026-11-26; they block only there). `--exclude GLOB` removes product READMEs of another repo (`--exclude 'datamart/*'`).
Two exemptions found on the real files of this wave (same run, K4 commit of this README note): a line that the same change removes elsewhere is moved old text and not read (a split of a SKILL.md into `references/`, word for word as the run orders – text from another repository counts as new), and the operator's quote „…“ may hold `<name>`, `**` or `<!--` (rule 4: his words stay; K-010 quotes a `<name>`); trailing spaces are never exempt. So „…“ is the one place where D2 to D4 do not look, besides code marks.
It is part of `run-all` from the start (`In run-all: yes`), because old lines are not read. `checks/maintainers.py` M3 and M4 name the file until role-master lists it in `maintains:` and in the README cell (finding to role-master of this run).

What `run-all` does with files that were already on main (decision of Integrity_Keeper_Lauf_20261126-124258, order 035 item 2, P3 of secretary/144; rule 6, lesson E-006): a file is judged when a commit adds or
changes it, by the rules of that time; a later rule or a tightened check does not reach back. So `run-all` without a range checks what the commits not yet pushed add or change – `commit-instance`, `paths-in-writes`,
`run-cost` and `cost-format` already did; `message-header` (0.3) and `agent-docs` now do too (before, `message-header` read every message file under `ops/mail/` and blocked on the old „Antwort“, „Nachtrag“ and
header-less messages of others that stay unchanged). `maintainers` reads the state of the repo, as before. The audit of everything is explicit: `run-all --all` (whole history, every message file, every line of the scope);
what it finds in old files is a backlog for the writer of the file (a finding), never a block for the next commit of someone else. A sent message is never changed (rule 6): a defect in an old message is named once,
to its sender, and stays. Messages of the K4 archive (`archive_repo` `post/`) have `--mail-dir` and `--archive` as before.

Run 026 wave 1 (Integrity_Keeper_Lauf_20261126-134346, order `ops/mail/integrity-keeper/036` of Secretary_1 on tool-master's proposal P1, `ops/mail/secretary/150`; K4 e3e1c16):

Where an agent file lies. An entry of `writes:` without a repo prefix means the repo that holds the agent file; `paths-in-writes` knows that repo from the clone (name of its `origin` URL and its
folder name; `--agents-dir DIR=NAME` names it for a loose folder) and the checked repo from `--repo` or from `--dir`. One call over Project_Repo therefore reads the project agents with their
unprefixed entries and Tool_Master or Role_Master with their `Project_Repo:` entries (before, `--repo Project_Repo` ignored every unprefixed entry of the project agents). An agent file that lies in no given folder is looked for in a clone of
K4 or Project_Repo next to the checked clone (folder names `private-source-repo` or `private-source-repo`, `Project_Repo`, case and `_` or `-` do not matter): `commit-instance`, `paths-in-writes` and `run-cost` read a message of project_secretary_1
in K4 against `agents/project-secretary.md` of the clone beside it. Without such a clone the message says how to name it (`--agents-dir <clone>/agents`).
`run-cost` looks for the cost file of an instance in the repo that holds its agent file (Tool_Master installing into Project_Repo: K4 `ops/runs/tool-master/`) and in the checked repo.

Installed copy. A repo with `agency-install.json` (the copy of the Agency, skill install) is not judged by `maintainers`: its skills and checks are K4's files, their maintainers and the README column
are checked in K4, and `install.py check` compares the files by SHA-256. The other checks run in the copy as in K4 (`checks/run-all` there reads the commits not yet pushed; `--all` is the audit and
finds the old form in the copied READMEs and agent files of Project_Repo, a backlog for their writers). The copy gets these changes when tool-master installs K4 again.

Announced before it lands. `maintainers` M1: an entry of `maintains:` whose comment says `planned` may name a file that does not exist yet (role-master's proposal 1, `ops/mail/secretary/147`: a new skill or check needs its
entry before it lands, M3, and an existing file for it, M1; M1 gives). The check names the announced entries. Order of a new file: role-master lists it with `# planned` and names it in the README cell, then its maintainer lands it.

Run 027 wave 1 (Integrity_Keeper_Lauf_20261126-150225, order `ops/mail/integrity-keeper/038` of Secretary_1 on `ops/mail/secretary/155` proposal (a) and role-master's proposal 3 in `ops/mail/secretary/154`):
an edited line that keeps an old beginning. `agent-docs.py` used to read a changed line as wholly added, so `**Start:** old text` changed to `**Start:** new text` blocked on the bold of the old `**Start:**`.
Now the beginning that the new line has in common with the old line it replaces is old text and is not read again (rule 6: the check judges what a commit writes, not what it leaves). Which old line a new line replaces: inside one hunk of the diff
the removed line with the longest common beginning, each old line used once; a line without an old line to replace, a line in a hunk with no removed line, and a second new line from one old line are new. D2, D3 and D4 block only when the new line
holds more of the offence than the unchanged beginning does (more `**`, more tags, more `<!--`), D5 when the list number is not in the unchanged beginning, D1 (trailing space) always, because the end of the line is always new. Text appended to
an old line and a bold word added behind the old beginning are told apart by that count: the first passes, the second blocks. A change at the start of a line (the same bold stays at the end) is still read as new; the beginning is what
git leaves recognisable in a short edit, a common ending is not exempted (not ordered). Effect on the real history of K4 (`--range HEAD`, 26.11. 15:0x): 539 findings before, 489 after; the 50 that no longer block are edits that keep an old bold beginning
(`**Start:**`, `**Status of this file:**`, `**Output**`), among them tool-builder.md line 57 of K4 9e2b8a1 and b2dc3b6. A writer who edits such a line needs no workaround any more (before: drop the bold in the line or leave the line and add a note below).

Run 028 wave 1 (Integrity_Keeper_Lauf_20261126-172504, order `ops/mail/integrity-keeper/041` item 2 on the request `ops/mail/integrity-keeper/039` of Tool_Master; pipeline P1, P3, P5 of `docs/rule-keeper/regeln-mechanik.md` 0.1):
three checks for the mechanical parts of rules 6, 14 and 3 are built and tested (73 new tests, 289 in all), but they lie in `checks/planned/`, not in `checks/`, and `run-all` does not start them.
Reason: `maintainers.py` M3 and M4 block every file in `checks/` that no agent lists in `maintains:` (lesson E-008). Landing the files in `checks/` before role-master has listed them would block main for every agent.
The folder `checks/planned/` is not read by `maintainers.py` (it reads the files of `checks/`, not sub-folders) and not by `run-all` (it starts `checks/*.py`). Each script runs by hand from there:
`checks/planned/no-delete.py`, `checks/planned/model-allowed.py`, `checks/planned/order-sender.py` (each with `--help`; the options of `run-all` are accepted; the scope is that of `message-header` 0.3: what the commits not yet pushed add or change, `--all` audits everything).
- `no-delete.py` (rule 6, P1): a commit deletes no file; a rename (also with edits, similarity at least 50 percent) and generated caches (`__pycache__`, `*.pyc`) are no deletions; `--allow GLOB` names an exception in the call. Over the whole shallow history of K4: passed (only the five caches of K4 f1e9463); of legacy-rules-repo: blocked on two real removals (the 1.3 files of Zwei-Kanal-Format, the nowhere folder).
- `model-allowed.py` (rule 14, P3): `model:` and `effort:` of every agent file against the front matter `free:` of `agents/MODELS.md`; outside the list the agent must be listed in `approved:` of `agents/MODELS.md` 0.2 (one agent, one model) or the comment of the `model:` line must name the operator, a word of approval and a date; `unknown` is a value of rule 14. `--all` over K4 and over the Project_Repo copy: passed, 16 and 7 agent files.
- `order-sender.py` (rule 3, P5): a message of kind Auftrag in `ops/mail/NAME/` needs a sender named in `orders-from:` of `agents/NAME.md`; the sender comes from `Von:` like a Kennung, the operator counts as `operator`, secretary counts as secretary. `--all` over K4: 58 orders passed, 34 archive messages before the go not checked; with `--archive` one old order of ProjectAgentA_1 into the inbox `mistral-project` (no agent file) blocks. Project_Repo: 8 orders passed.
When role-master has listed the three entries in `maintains:` of `agents/integrity-keeper.md` (with `# planned`) and in the README cell, the maintainer moves them with `git mv` into `checks/`, sets `In run-all: yes` in the head of each check that passes on main after its last `pull --rebase`, and runs `checks/run-all`.
`plan.py` of council-run (tool-builder) can share one function with `model-allowed.py` once the file is in `checks/` (Tool_Master's wish in `ops/mail/integrity-keeper/039`).

Run 035 wave 1 (Integrity_Keeper_Lauf_20261201-100032, AgencyRun-20261201-0959; need `ops/queue/secretary/20261201-sec-48.md`, M5 of `ops/mail/secretary/225`, maintainer named in `ops/mail/secretary/229`):
`token-patterns.py` is built and tested (28 tests) and lies in `checks/planned/`, not in `checks/`, so `run-all` does not start it yet. Reason as for the three checks above: `maintainers.py` M3 blocks a file in `checks/`
that no agent lists in `maintains:` (run by hand with the file copied into `checks/`: "M3 maintainer is integrity-keeper but integrity-keeper lists it in no maintains:"), and the entry in `agents/integrity-keeper.md` is role-master's file.
What it does: it blocks a commit that ADDS a GitHub token (prefixes `github_pat_`, `ghp_`, `gho_`, `gpo_`, `ghu_`, `ghs_`, `ghr_`, each with a body of at least 20 characters that looks random) or a private key header (`-----BEGIN`, optional capital words, `PRIVATE KEY`),
in any text file and in the commit message; each commit alone (a token added and removed again inside a range still blocks, it is in the pushed history); old lines are not read again, `--all` audits the whole history. The bare prefix in prose, the form with dots or an ellipsis
for the key header, a row of `x` and a snake_case name pass, so documents may name the prefixes. The message names file, line, rule and commit, never the match. No author, file or `--force` excuses a secret. The head of the script has the scope, the limits and the fix.
Over the whole K4 history (`--all`, shallow since 16.11.): passed, no hit. When role-master has listed `checks/token-patterns.py` in `maintains:` of `agents/integrity-keeper.md` (with `# planned`) and in the README cell of `agents/README.md`, the maintainer does `git mv checks/planned/token-patterns.py checks/`,
sets `In run-all: yes` in its head, changes `load("planned/token-patterns.py")` and the `SCRIPT` path in `checks/tests/test_token_patterns.py` to `checks/`, and runs `checks/run-all --tests`.
