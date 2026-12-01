moved from SKILL.md 0.3.2 (K4 68e3857)

## Interface of `scripts/mail.py`

```text
python3 -I skills/mail/scripts/mail.py send   --repo <clone> --instance <ID> --to <agent> --name von_<id>_<topic>
        --draft <file> --commit-text <file> [--signature "<line>" | --sign-args "<args for sign.py>"] [--tries N]
        [--k4 <K4 clone>] [--old-repos <archive_repo>,<legacy-rules-repo>]
python3 -I skills/mail/scripts/mail.py commit --repo <clone> --instance <ID> --path <p> [--path <p> …]
        --commit-text <file> [--tries N]
python3 -I skills/mail/scripts/mail.py open   [--repo <clone>] --inbox <agent> [--since YYYY-MM-DD] [--format text|json]
        [--k4 …] [--old-repos …]
```

| Argument | Meaning |
|---|---|
| `--instance` | required, no default (post_senden.py up to 0.5 defaulted to Secretary_1). Must equal the line `Instanz:` of the commit text, else exit 2. |
| `--to` / `--inbox` | the agent name (`tool-master`). Until the Go the folder is `archive_repo` `post/<mailbox>/`, resolved from the POSTFACH line of the recipient's old role file (`rule-keeper` → `post/regeln/`, `tool-master` → `post/tool_master/`); not resolvable → exit 2, never guessed. After the Go: K4 `ops/mail/<agent>/` (switch: `AGENTS.md` exists, as in `checks/`); for an agent whose file lives in Project_Repo (column „File“ of `agents/README.md`) that repo's `ops/mail/<agent>/` – its clone must be in `--old-repos`, else exit 2 (0.2.1). |
| `--repo` after the Go | `send` writes into the clone that holds the inbox (K4 or Project_Repo), also when `--repo` names `archive_repo`, and says so in `hinweise` (0.2.1) |
| `--name` | file name without number and `.md`; the file becomes `<NNN>_<name>.md` |
| `--signature` | the whole signature line (a chat passes the line from `sign`); otherwise the script calls `skills/sign/scripts/sign.py run|chat` with `--sign-args` and takes its first line. No signature obtainable → exit 1 before anything is written. |
| `--path` | `commit` only: paths relative to the repo; only these are added and committed (`git commit -- <paths>`), everything else in the work tree stays as it is |
| `--tries` | push attempts, default 5 (Gotcha 3) |
| `--k4` | the K4 clone with `agents/README.md` (list of names, old role files). No fixed default since 0.2.6 (build item B2): without `--k4`, a `--repo` that is an installed copy (it holds `agency-install.json`, skill `install`) is used; otherwise the K4 clone that holds the script – so a `mail.py` copied into an installed copy defaults to that copy. Replaced 2026-11-26 (Tool_Builder_Lauf_20261126-123440, order ops/mail/tool-builder/006; deviation 3 of ops/mail/tool-master/113): „default: the clone that holds the script“ |
| `--old-repos` | until the Go: the clones of `archive_repo` and `legacy-rules-repo`, comma-separated; default `/work/archive_repo,/work/legacy-rules-repo`. Clones elsewhere (a wave's work folder) must be passed, else the inbox does not resolve (exit 2) |
| `--repo` | `send`, `commit`: the clone written to. `open`: optional – default is the clone the inbox resolves to |
| `--repo` an installed copy | since 0.2.6 (B2): a `--repo` with `agency-install.json` (skill `install`, e.g. Project_Repo) is also the source of names and inboxes when `--k4` is not given: the names are the front matter `name:` of the copy's `agents/<name>.md` (equal to the file name) and the first column of its `agents/README.md` (any number of columns); the inbox is the copy's `ops/mail/<agent>/`; no old role file is read and `--old-repos` is not needed. `send` writes into the copy's inbox, `open` lists it. Added 2026-11-26 (Tool_Builder_Lauf_20261126-123440, order ops/mail/tool-builder/006; deviation 3 of ops/mail/tool-master/113) |

**What `send` does** – under a lock per inbox (`/tmp/agency-mail-<inbox>.lock`; all agents of a run share the container):

1. Check: draft has `Nummer: <NNN>`, until the Go `Vorgänger-Hash: <VORGAENGER-HASH>`, `<SIGNATUR>` as last line; commit text has
   `Instanz: <ID>`. The current branch is `main` (not a detached HEAD); otherwise exit 2 with the fix (Gotcha 6).
   After the Go also (0.2.7, build item B3): the filled header and the file name pass `problems_of()` of
   `checks/message-header.py` (the receiving repo's, else `--k4`'s, else the script's clone's); otherwise exit 2 with the
   check's lines in `message_header` – before the signature, the lock, the fetch and any file. Added 2026-11-26
   (Tool_Builder_Lauf_20261126-134346, order ops/mail/tool-builder/007 item 1).
2. `git fetch` (never `--depth`), rebase own unpushed commits onto `origin/main` with `--autostash` (unrelated changes in
   the work tree must not stop it – Gotcha 8); a conflict → abort the rebase, leave everything as it was, exit 1.
3. Number = highest `NNN` in the inbox + 1 (a doubled number stays, the next is still highest + 1). After the Go the
   highest number of the agent's old inbox in `archive_repo` `post/` counts too, so that migrated and new messages form one
   sequence (0.2.1; Rule_Keeper ops/mail/secretary/113) – an empty K4 inbox of tool-master starts after 064, not at 001.
   Until the Go: predecessor hash = SHA-256 of the file with the highest number, measured before the own file exists; the
   hash of the empty input (`e3b0c442…b855`) → exit 1 (L-054); empty inbox: number 001, hash `– (erste Nachricht)`.
   After the Go: no hash; the draft needs only `Nummer: <NNN>` and `<SIGNATUR>`.
4. Fill `<NNN>` and `<ZEIT>` (send time, Europe/Berlin, measured) everywhere in the text, in the commit subject (`<NNN>`)
   and in the signature line (A4, post/tool_master/056); the first `<VORGAENGER-HASH>` (written as `sha256 <hex>`; a
   `sha256` already in front is dropped); `Datum/Uhrzeit` only when the header line still holds a placeholder or is
   empty; `<SIGNATUR>` in the last line only. Every other placeholder stays as it is (Gotcha 18).
5. Create the file, commit only it with the commit text.
6. Push. Refused → fetch, rebase all own unpushed commits (never `rebase --onto origin/main HEAD~1`), check the number:
   if someone took it meanwhile, take back the own message commit and create it again with new number, hash and time.
   Up to `--tries` attempts, never force.
7. Verify on the server: `git fetch`, then every own commit must be in `origin/main` and `git diff --stat HEAD
   origin/main` is empty.

`commit` does steps 1, 2, 5 (with `--path`), 6 and 7. It never adds `__pycache__/` or `*.pyc`, also when a `--path` is a
folder (A3, Gotcha 16). Since 0.1.1 it first runs `git add -- <paths>` and then unstages the caches; „nothing to commit“
(exit 0, `"commits": []`, `"hinweis": "nothing to commit in the given paths"`) only when `git status --porcelain --
<paths>` without caches is empty, otherwise exit 1 with the remaining lines (post/tool_master/060 B1; Gotcha 19).

**Output** – one line of JSON:
`{"datei": "post/x/052_….md", "nummer": "052", "vorgaenger": "051_….md", "vorgaenger_hash": "sha256 …", "commit": "<hash>",
"commits": ["…"], "versuche": 2, "on_server": "ja"}` – for `commit` without the message fields. Exit codes: 0 only with
`"on_server": "ja"` · 1 not on the server (the JSON says what is local and why) · 2 wrong usage, nothing done. A draft the
check would block (0.2.7, B3): `{"fehler": "message-header would block this message – nothing written, nothing committed
(check <path>): …", "on_server": "nein", "message_header": ["tool-master/052_von_….md: Art: must start with one of …"]}`,
exit 2.

`open` prints the open messages of the inbox (number, kind, sender, time, topic, file), the same logic as `start` and
`count` (one implementation: `agencylib.open_mail()`). Open = kind Auftrag, Anfrage or Befund that no message of a
**party** names in „Antwort auf“ or „Thema“ (as `<folder>/<NNN>`, with short numbers and ranges, or the file name).
A party is (offene Post 0.2, A2): the owner of the inbox; the sender of the message itself in the same inbox ~~(a
„Nachtrag“ that replaces it)~~ – replaced by agencylib 0.2.6 (build item B1, references/build.md): only when its later
message names the message in „Antwort auf“ AND its „Thema“ says that it replaces or withdraws it (replaces, replaced,
withdraws, withdrawn, ersetzt, zurückgezogen); a Nachtrag, a Berichtigung of single fields and a new Anfrage close
nothing, also when they name it; Secretary or project_secretary when „An:“ names the Betreiber. Anyone else naming the message (a
delivery that mentions the order it gave, a finding „… ohne Antwort“) closes nothing (Gotcha 17). After the Go `open` reads
K4 `ops/mail/` only – messages still in the archive `archive_repo/post/` appear only after `migrate` (Gotcha 24).

The head is read the way `checks/message-header.py` reads it (0.2.7, build item B4, finding ops/mail/tool-master/137): an
indented line (space or tab) directly below a field continues its value, so a „Antwort auf“ wrapped over several lines
closes every message it names; a blank line or a line that is not indented ends the value.

## migrate – moving the mail on the Go day (umzug.md 4.2, Go condition G6)

| Field | Value |
|---|---|
| Purpose | Copy, per inbox, every message of the last N days without receipt or answer from `archive_repo` `post/<folder>/` to `ops/mail/<agent>/`, and leave a list for the operator to review |
| Used by | secretary, once, on the Go day (umzug.md 4.2); a second call later only adds what is new (idempotent) |
| Script | `scripts/migrate.py` through `mail.py migrate` (0.2, K4 49292b1); commits with `commit_paths()`, the same function as `mail.py commit` |
| Tests | `scripts/tests/test_migrate.py` – dry run selects and writes nothing; `--apply` copies byte for byte, commits with `Instanz:`, second run moves nothing; conflict not overwritten; `--apply` without matching `Instanz:` → exit 2 |

**Procedure on the Go day**

1. Pull all clones (K4, archive_repo, Project_Repo). Measure the time (`TZ=Europe/Berlin date`).
2. **Dry run first**, with `--format json`: read `counted`, `moves` per repo, `unmapped`, `conflicts`, `duplicates`. Without
   `--format json` the line has only counts (Gotcha 20).
3. Choose `--kinds` (Gotcha 21) and name the choice in the commit text and in your message. umzug.md 4.2 as written is
   `all`; `open` leaves out the kinds that need no answer.
4. Check `unmapped`: each folder there has no agent in K4 `agents/README.md` (or its old role file has no POSTFACH line);
   project folders are listed there as „(no --project-repo)“ unless `--project-repo` is given (Gotcha 25). Decide each; nothing is
   guessed.
5. `--apply --instance <ID> --commit-text <file>` – one commit per target repo (copies plus the review list), pushed and
   read back. Only `"on_server": "ja"` counts.
6. By hand afterwards (the script does not do it, its JSON says so in `next`): `archive_repo` `post/README.md` „Archiv,
   umgezogen nach K4“ (writer of that file); the review list to the operator.

**Interface**

```text
python3 -I skills/mail/scripts/mail.py migrate --source <archive_repo clone> --k4 <K4 clone> [--project-repo <Project_Repo clone>]
        [--old-repos <archive_repo>,<legacy-rules-repo>] [--days 14] [--kinds all|open] [--now "YYYY-MM-DD HH:MM:SS"]
        [--apply --instance <ID> --commit-text <file>] [--list-k4 docs/secretary/umzug-post.md]
        [--list-project ops/mail/umzug-post.md] [--tries N] [--format text|json]
```

| Argument | Meaning |
|---|---|
| `--source` | the archive_repo clone (holds `post/`); missing `post/` → exit 2 |
| `--k4`, `--old-repos` | as for `send`; the old inbox of each agent comes from the POSTFACH line of its old role file |
| `--project-repo` | the Project_Repo clone for the agents whose file lives there (column „File“ of `agents/README.md`); without it their folders stay in `unmapped` |
| `--days` | window, default 14 (umzug.md 4.2); a message counts by its `Datum/Uhrzeit`, else by the date of its last commit |
| `--kinds` | `all` (default): every unanswered message · `open`: leave out Quittung, Lieferung, Information, Antwort, Berichtigung, Werkzeug-Erfahrung … (`agencylib.QUIET`); unknown kinds are moved |
| `--now` | fixed time for tests (Europe/Berlin) |
| `--apply` | write and commit; needs `--instance` and `--commit-text` with the same `Instanz:` line, else exit 2. Without it: dry run, nothing written |
| `--list-k4`, `--list-project` | where the German review list goes (front matter `publish: no`) – in K4 the secretary's `docs/` |

**Rules the script keeps** – copies byte for byte under the old file name (the number stays, a message is never changed);
„without receipt or answer“ = no later message of a **party** names it (`agencylib.answered_map`, the same rule as `open`);
a file already in place with the same bytes counts as `already`, a different file under the same name is a `conflict` and is
not overwritten; doubled numbers in the archive are listed, both files move.

**Output** – one line of JSON. Dry run: `trockenlauf: ja`, `now`, `since`, `counted` (messages, recent, answered_recent,
move, with `--kinds open` also quiet_skipped), `moves` (count per repo; with `--format json` also `moves_detail`),
`unmapped`, `conflicts`, `already`, `duplicates`. Apply: `trockenlauf: nein`, `results` per repo (moved, commit,
on_server), `on_server`, `next`. Exit 0 / 1 (not on the server) / 2 (wrong usage).

Dry run on the clones of run AgencyRun-20261125-2005 (archive_repo 06044d5, K4 b1e99fb, 20:11 CET, without `--project-repo`):
940 messages, 701 in 14 days, 412 of them answered; `--kinds all` moves 195 to K4 (tool-master 33, secretary 58),
`--kinds open` 33 (tool-master 5); 14 folders unmapped (7 of them project), 11 doubled numbers. Numbers only for orientation.
