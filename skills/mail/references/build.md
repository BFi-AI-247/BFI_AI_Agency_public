moved from SKILL.md 0.3.2 (K4 68e3857)

## Tests the script must pass

- Two `send` calls into the same inbox at the same time (two processes) → 052 and 053, the second with the hash of 052.
- Push refused twice, accepted the third time → `versuche: 3`, `on_server: ja`.
- Someone else took 052 between fetch and push → the own message becomes 053 with the new hash; no doubled number by us.
- Draft with `Vorgänger-Hash: sha256 <VORGAENGER-HASH>` → one `sha256` in the file.
- `<NNN>` in the commit subject is replaced; a placeholder `<X>` in the body is left.
- Commit text without `Instanz:` or with another ID than `--instance` → exit 2.
- Detached HEAD → exit 2 with the hint; unstaged change of another file → send still works and the change is untouched.
- Container clock in UTC → `Datum/Uhrzeit` and signature in Europe/Berlin.
- `--to rule-keeper` until the Go → `post/regeln/`.
- After the Go: the message lands in K4 `ops/mail/<agent>/` (project agents: Project_Repo) even with `--repo` = archive_repo;
  its number goes on from the old inbox; a `Vorgänger-Hash` line of the draft is dropped (`test_after_go_*`).
- A head with English field names (`Type: Order`) counts as open (`test_english_head_fields`).
- After the Go, `send` refuses a draft that `checks/message-header.py` would block – exit 2 with the check's lines in
  `message_header`, nothing written, nothing committed: „Art: Nachtrag …“, „Art: Wunsch“, a header without required
  fields; a file name without `NNN_von_<sender>_<topic>.md` on the function `send` calls; a correct draft is still sent and
  passes the check; the check of the receiving repo is used first (`test_b3_*`; build item B3).
- migrate: the four cases in `test_migrate.py` (card above).

## Open points

- From the handover of Secretary_1 (ops/mail/tool-master/081 item 1), open for the maintainer tool-master:
  (a) lesson E-013 (ops/lessons/secretary.md): a chat should see from `start` whether a run of another agent is active
  (newest run log or the runner's „## Active“) – today start.py checks only its own agent; (b) legacy-rules-repo
  secretary/council-run/zaehlen.py counts only the archive – to be replaced by `mail.py open`; secretary marks the file
  replaced when tool-master says so. Neither is done in run AgencyRun-20261125-2152 (order: proposals for the next run).

## Build items

- **B1 – open mail: what closes a message of the same sender** (source: finding ops/mail/tool-master/102 of Secretary_1;
  decision of tool-master and order ops/mail/tool-builder/005 item 3, Tool_Master_Lauf_20261126-091637). Rule „answered by
  owner“ in `agencylib`: a later message of the same sender in the same inbox closes its earlier message only when it names
  that message in „Antwort auf“ AND its „Thema“ says that it replaces or withdraws it (one of: replaces, replaced,
  withdraws, withdrawn, ersetzt, zurückgezogen). A Nachtrag (addendum), a Berichtigung of single fields and a new Anfrage
  close nothing, also when they name the earlier one. The owner of the inbox and Secretary/project_secretary (when „An:“ names
  the Betreiber) close as before. Tests, one per case (`test_b1_*` in `scripts/tests/test_mail.py`): role-master/063 with
  064 (Berichtigung of the time) → 063 open · role-master/068 with 069 (Anfrage, „068 stays“) → 068 open ·
  tool-master/105 with 108 (Nachtrag, „Antwort auf“ names 105) → 105 open · a fixture whose Thema reads „replaces 0NN“
  with „Antwort auf“ 0NN → 0NN closed. Built: agencylib 0.2.6 (Tool_Builder_Lauf_20261126-092842).
- **B2 – start and mail in an installed copy** (source: ops/mail/tool-master/103 item 2 of project_secretary_1; measured by
  tool-master 26.11. 09:22 CET; order ops/mail/tool-builder/005 item 4). In a copy of Project_Repo after `install.py apply`
  from K4 5f50bbd (`--with-rationale --include agents/MODELS.md --include CHANGELOG.md --include checks`, 70 files)
  `start.py open --check-only --agent project-secretary … --repo <copy>` and `mail.py open --inbox project-secretary --repo <copy>`
  stopped with exit 2 „unknown agent“: `agencylib.names()` counts only table rows with 5 or more cells; Project_Repo
  `agents/README.md` has 3 (Name | File | Old role file). Build: when the repo given in `--repo` holds
  `agency-install.json` (an installed copy), its agents come from that repo – the front matter `name:` of its
  `agents/<name>.md` and the first column of its `agents/README.md` table; inbox `ops/mail/<name>/` of the copy, no old role
  file; K4 unchanged. `mail.py` without `--k4` takes such a `--repo` as the source of names and inboxes. Tests:
  `test_b2_*` in `scripts/tests/test_mail.py` (names, inbox, `mail open` lists the inbox) and
  `test_installed_copy_knows_its_agents` in skills/start `scripts/tests/test_start.py` (`start --check-only` exit 0).
  Built: agencylib 0.2.6, mail.py 0.2.6 (Tool_Builder_Lauf_20261126-092842).
- B3 – send refuses what `checks/message-header.py` blocks (source: order ops/mail/tool-builder/007 items 1 and 3 of
  Tool_Master_Lauf_20261126-124258; cases ops/mail/tool-master/108 „Art: Nachtrag …“, ops/mail/rule-keeper/125 „Wunsch“,
  secretary's 092 file name). After the Go `send` loads `checks/message-header.py` (integrity-keeper's file; importlib, the
  rules are not copied) and calls its `problems_of(path, text)` on the filled draft (number, time; signature still empty)
  at the path the file would get – before the signature is fetched, before the lock, the fetch and any file; again inside
  the send loop with the number after the sync, before the file is written. Any problem → exit 2, `fehler` and
  `message_header` (the check's lines, `<inbox>/<file>: <problem>` as the check prints them); nothing written, nothing
  committed. The check is taken from the first of: the repo that receives the message (its `run-all` judges the commit;
  Project_Repo has its copy), `--k4`, the clone that holds the script; none found or not loadable → exit 1, nothing
  written. Until the Go nothing is checked (the archive form is not judged by the check by default). Existing messages stay
  unchanged (rule 6). Tests: `test_b3_*` in `scripts/tests/test_mail.py`; the draft of `conftest.py` got the fields of the
  form after the Go (An, RUN-ID, Antwort auf, Regelstand). Built: mail.py 0.2.7 (Tool_Builder_Lauf_20261126-134346).
- B4 – a wrapped „Antwort auf“ closes what it names (source: finding ops/mail/tool-master/137 of Secretary_2, need sec-03 of
  run 029; reproduced with ops/mail/secretary/169: eight messages named with full file names on continuation lines, only the
  two on the first line closed). `checks/message-header.py` reads an indented line directly below a header field as part of
  its value; `agencylib.head_field()` read one line. Build: `head_field(text, key, continued=True)` joins the indented lines
  (space or tab) directly below the field with one space; a blank line, a line that is not indented or the end of the head
  ends the value. `agencylib.field()` – the one reader of the message head for `mail open`, `start`, `count` and `migrate` –
  uses it for every field (Antwort auf, Thema, Art, Von, …); the plain `head_field(text, key)` still reads one line (POSTFACH
  of an old role file, `Version:` of AGENTS.md). Tests: `test_137_*` in `scripts/tests/test_mail.py` (the join; the incident
  with eight names on continuation lines and a short form wrapped after the comma; one-line form and an unnamed message
  unchanged; body and later fields do not leak into the value; wrapped „Thema“ with replaces keeps rule B1). Read back with
  the real ops/mail/secretary/169: all eight names found; open mail of every inbox of K4 unchanged against 0.2.6. Built:
  agencylib 0.2.7 (Tool_Builder_Lauf_20261126-203041); mail.py unchanged (0.2.7).
