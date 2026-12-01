---
name: mail
description: Send a message into another agent's inbox (number, header, signature; until the Go also the predecessor hash) and push it so that it is on the server, or commit and push your own files the same safe way; list the open mail of an inbox; move the old mail to K4 on the Go day (migrate). Use it whenever you send or read a message and whenever anything of yours must reach the server – also after a refused push; never git push by hand.
maintainer: tool-builder         # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.4.2, 2026-11-26 – wrapped header fields (Gotcha 29, finding ops/mail/tool-master/137); kind „Antwort“ ruled out (0.4.1); 0.4 blueprint (K4 docs/idd-paket/skill-blueprint.md 0.1); mail.py and agencylib.py 0.2.7; history: CHANGELOG.md"
---

# mail

A message is on the server or it is not sent. Number and predecessor hash are set after fetching, under a lock, and set
again after every refused push. The script does the git work; the model writes the text. What stays your own to see: whether the message says what you checked and answers the right message in
„Antwort auf“ – the script proves that it is on the server, not that it is right.

## Procedure

1. Write the draft (format below) into your scratch folder – not into the inbox (Gotcha 9).
2. Write the commit text into a file: subject, empty line, `Instanz: <ID>`, the attribution lines of your session.
3. `mail.py send …`. Read the JSON: only `"on_server": "ja"` means sent. Name the file and the commit in your answer.
4. For your own files (state file, cost file, skill files): `mail.py commit --path … --path …`, same result rule.
5. To see what is open in an inbox: `mail.py open --inbox <name>` (the same list the skill `start` shows).
6. Go day only (secretary, K4 `docs/rule-keeper/umzug.md` 4.2): move the old mail with `mail.py migrate` – section
   „migrate“ below.

## Message format

### Header after the Go (K4 `ops/mail/`, since 25.11.2026 19:56)

One `Key: value` per line, then an empty line. **The field names stay German** (decided in 0.3, order
post/tool_master/064 point 2; Rule_Keeper post/secretary/108 S2):

```text
Nummer: <NNN>
Postfach: <agent>                    (the inbox folder, e.g. tool-master)
Von: <ID>
An: <agent> | Betreiber
Art: Auftrag | Anfrage | Befund | Quittung | Lieferung | Information | Berichtigung | Werkzeug-Erfahrung
Thema: <one sentence>
Datum/Uhrzeit: <filled by the script> CET|CEST (gemessen)
RUN-ID: <Role>-<NNN> (running per sending role; on a receipt: the RUN-ID of the order)
Antwort auf: <path with full file name, several separated by comma> | –
Regelstand: <Version of AGENTS.md, e.g. 4.0> · Logstand: K-NNN · Erfahrungsstand: E-NNN      (from the sheet of `start`)
```

- **No `Vorgänger-Hash`** – the hash chain ends with Kanon 4.0 (K4 `ops/mail/README.md`; operator 24.11.2026: „Hash-Kette
  weg. Ist ok. Die kommt aus der Google Drive Zeit.“). `mail.py send` 0.2.1 drops the line if an old draft still has it
  and says so in `hinweise`.
- **Why German names:** they are keys, not prose. The archive in `archive_repo/post/`, every migrated message and the first
  messages after the Go (Rule_Keeper_1, K4 ops/mail/secretary/113, ops/mail/tool-master/065) carry them; the check
  `checks/message-header.py` and the kinds of `Art` are German. One form in every inbox is easier to read and to check than
  two. The values are written in English (Thema, RUN-ID text), except the operator's words; BLOCK B stays German.
- **`Art`** – one of the eight German kinds. AGENTS.md calls a message of kind „Auftrag“ an `order` (Terms); the scripts read
  `Order`, `Request`, `Finding` and the English quiet kinds as well (`agencylib.kind()`), but write the German word.
  „Antwort“ is not a kind: an answer is a Quittung, Lieferung or Information, and „Antwort auf“ says what it answers
  (`checks/message-header.py` blocks any other first word; old messages with „Antwort“ still read as quiet). Decided by
  tool-master on ops/mail/tool-master/079 item 5.
- **Reading is tolerant, writing is not:** `agencylib` 0.1.2 also reads `Type`, `Subject`, `From`, `To`, `Date`, `Reply to`
  (Rule_Keeper 108 S2), so that a message written by mistake with English names still counts as open. Do not write them.
- **`Regelstand` after the Go** – the versions the start sheet prints: rules from `AGENTS.md` line `Version:`, log state
  the newest `K-NNN` of K4 `CHANGELOG.md` (start.py 0.1.3), lessons state the newest entry of `ops/lessons/<name>.md`
  (`E-000` while it is missing). Not yet moved agents quote the same rules and log state and the newest `E-NNN` of their old lessons file.

### Header until the Go (archive `archive_repo` `post/`)

As above, but `Postfach: <old folder>` (e.g. `tool_master`), `Vorgänger-Hash: <VORGAENGER-HASH>` after `Antwort auf`, and
`Regelstand: kanon_01 <x.y> · Logstand: L-NNN · Erfahrungsstand: E-NNN`. Nothing new is written there after the Go.

### Body

BLOCK A (for agents, English after the Go) and BLOCK B (for the operator, German) as the Zwei-Kanal-Format requires (skill
`two-channel`). Last line exactly `<SIGNATUR>`. `<NNN>` may
also stand in the text and in the commit subject (own number). A message is never changed later; a correction is a new
message of kind „Berichtigung“ (rule 6).

„Antwort auf“ is what closes a message: an order, request or finding counts as done only when a later message names it
there (`archive_repo` `post/README.md`). Name every message you answer **with its full file name** – after the migration the
short form `post/tool_master/064` no longer closes the copy in `ops/mail/tool-master/` (Gotcha 23). Your own later
message closes your earlier one only when it names it there and its „Thema“ says that it replaces or withdraws it
(replaces, withdraws, ersetzt, zurückgezogen); a Nachtrag or a Berichtigung leaves it open (agencylib 0.2.6, build item
B1; finding ops/mail/tool-master/102).

## Call

```text
python3 -I skills/mail/scripts/mail.py send   --repo <clone> --instance <ID> --to <agent> --name von_<id>_<topic>
        --draft <file> --commit-text <file> [--signature "<line>" | --sign-args "<args for sign.py>"] [--tries N]
        [--k4 <K4 clone>] [--old-repos <archive_repo>,<legacy-rules-repo>]
python3 -I skills/mail/scripts/mail.py commit --repo <clone> --instance <ID> --path <p> [--path <p> …]
        --commit-text <file> [--tries N]
python3 -I skills/mail/scripts/mail.py open   [--repo <clone>] --inbox <agent> [--since YYYY-MM-DD] [--format text|json]
        [--k4 …] [--old-repos …]
```

Exit codes: 0 only with `"on_server": "ja"` · 1 not on the server (the JSON says what is local and why) · 2 wrong usage,
nothing done. Every argument, what `send`, `commit`, `open` do step by step, and `migrate` (Go day): `references/interface.md`.

## Gotchas

1. **On the server, or not sent.** A role file once named a message as sent that was not on the server (IDD_Paket_2,
   24.11. 14:07, post/tool_master/035); "the tool said ok" is no proof (Kanon 3.4 §3.1, §4.2). Trust only
   `"on_server": "ja"`.
2. **Shallow clones lose the common ancestor.** With own unpushed commits never `git fetch --depth=1`: `git rebase
   origin/main` then replays foreign commits and stops in conflicts (Tool_Master_1, 24.11. 12:11). If a clone is
   shallow, `--unshallow` first; if that fails, stop – do not rebase (push.py 0.1).
3. **Several refusals in a row during a run.** While a run writes, the server refused twice in a row and only the third
   attempt passed (IDD_Paket_2, 24.11. 22:23, post/tool_master/048); in the daytime one attempt was enough. Loop with a
   limit, then check on the server.
4. **Several own commits.** Never `git rebase --onto origin/main HEAD~1`: the older commit drops out of the branch
   (post/tool_master/035). Rebase all own commits.
5. **The moment of refusal.** Knowing the rule is not enough – when a push is refused, one tends to build an own git
   command. That is exactly the moment to call this script (035, finding 2).
6. **Detached HEAD.** Clones of the scheduled task start detached; push then fails with `refs/heads/HEAD` (run 016). The
   script stops with the fix `git checkout -B main origin/main` instead of pushing.
7. **The ID is required.** post_senden.py up to 0.5 defaulted to Secretary_1, so runs signed as Secretary_1
   (ProjectAgentA_Lauf, run 016); 0.6 takes the ID from the line `Instanz:`. Here `--instance` is required and must equal
   that line.
8. **A failed pull must not lead to an amend.** `git pull --rebase` refuses with unstaged changes; in a chain
   `pull && add && commit` the commit then never happens, and a following `git commit --amend` rewrites the previous –
   someone else's – commit. Run 017: commit 1864841 carries the runner's subject and Instanz line but only
   Tool_Master_Lauf_20261125-130042's change (corrected by the empty commit 9036521). The script rebases with
   `--autostash`, commits only its paths and never amends.
9. *Settled – no predecessor hash after the Go (mail.py 0.2.1) – text in CHANGELOG.md.*
10. *Settled – no predecessor hash after the Go (mail.py 0.2.1) – text in CHANGELOG.md.*
11. *Settled – `<NNN>` in the subject is replaced by mail.py – text in CHANGELOG.md.*
12. **UTC as CET.** Up to post_senden.py 0.3 the signature time was the container's UTC labelled CET (run 010: seven
    corrections). Times only from Europe/Berlin.
13. **Placeholders in the body.** post_senden.py up to 0.2 replaced placeholders in running text too
    (post/integrity_keeper/008); replace the hash only in the header and the signature only in the last line.
14. **Counter.** The signature counter is the instance's answer counter (skill `sign`), not the message number (run 013;
    post/tool_master/047).
15. **One commit per message**, subject `post/<inbox> <NNN>: <topic>` (`archive_repo` `post/README.md`), so a refused push can
    renumber exactly that commit.
16. **`__pycache__` in commits.** `mail.py commit --path <folder>` took `__pycache__/*.pyc` along (K4 fc09c4f, 60f28df):
    running tests writes them into the scripts folder. Since f1e9463 the script excludes them and both scripts folders
    carry a `.gitignore`. Every skill in K4 whose scripts have tests needs the same `.gitignore` (A3, post/tool_master/056).
17. **Naming is not answering.** With open mail 0.1 every message that named another one closed it:
    post/token_meter/014 counted as answered because Tool_Master's delivery post/secretary/091 named it in its topic;
    post/project_agent_a/048 and 050 likewise through project_secretary 094; Integrity_Keeper's findings „… ohne Antwort“ closed
    exactly the messages they reported. Since 0.2 only a party closes (A2). Answer with „Antwort auf“ in your own name.
18. **`<NNN>` and `<ZEIT>` are replaced everywhere.** A message that writes about this skill and quotes `<NNN>` or
    `<ZEIT>` literally gets its own number or time there. Quote them in another form (e.g. `NNN` in angle quotes
    „‹NNN›“) or describe them in words. `<VORGAENGER-HASH>` is replaced only once (the first, i.e. the header) and
    `<SIGNATUR>` only in the last line.
19. *Settled in script 0.1.1 (K4 371fa58) – text in CHANGELOG.md.*
20. **migrate: dry run first, and read it as JSON.** Without `--apply` nothing is written; without `--format json` the line
    shows only counts per repo, not which files would move. On the clones of 25.11. 20:11 the default moved 195 messages,
    most of them receipts and deliveries – look before you apply.
21. **migrate: `--kinds` decides the size.** `all` (default, umzug.md 4.2 as written: „ohne Quittung oder Antwort“) also
    moves every unanswered Information, Lieferung and Quittung – 195 against 33 with `open` on the same clones. Neither is
    wrong; choose, and name the choice in the commit text and the review list (the list states it).
22. **migrate does not write the archive note.** `archive_repo` `post/README.md` „Archiv, umgezogen nach K4“ (umzug.md 4.2) is a
    separate step by the writer of that file; the JSON reminds in `next`.
23. **Short references break after the migration.** The folder changes (`post/tool_master/` → `ops/mail/tool-master/`).
    `Antwort auf: post/tool_master/064` names folder `tool_master`; the migrated copy lies in folder `tool-master`, so it stays
    open – reproduced on 25.11. 20:12 with `agencylib.open_mail` (Tool_Master_Lauf_20261125-200639). The full file name
    (`…/064_von_secretary_1_auftrag-run021-mail-migrate-kopf.md`) closes it. Until the script maps old folders to agent
    names: always the full file name (finding to secretary).
24. **Answers written in K4 before the migration are not seen by migrate.** `migrate` computes „answered“ from
    `archive_repo/post/` only. A message answered after the Go (the answer lies in `ops/mail/`) is moved as unanswered and then
    shows as open in `start` until a party names it again with the full file name. Run migrate early on the Go day, or
    check the moved orders against `ops/mail/` (finding to secretary).
25. **project without `--project-repo`.** The project inboxes are not an error, they land in `unmapped` as „<folder> (no
    --project-repo)“ – 7 folders, 82 messages with `--kinds all` on 25.11. Give the Project_Repo clone, or leave them
    deliberately to project-secretary.
26. *Settled in script 0.2.5 (K4 488384f, item 2d: the prefix `von_<ID>_` is built) – text in CHANGELOG.md.*
27. *Settled in script 0.2.5 (K4 488384f, item 2e: `--rebase-merges` when a merge is unpushed) – text in CHANGELOG.md.*
28. **In an installed copy the copy names the agents.** A repo with `agency-install.json` (e.g. Project_Repo after the skill
    `install`) takes its agents and inboxes from itself – `agents/<name>.md` and the first column of its `agents/README.md`;
    `mail.py` without `--k4` then uses `--repo` (mail.py 0.2.6, build item B2). Before 0.2.6 `start` and `mail open` stopped
    there with exit 2 „unknown agent“ (trial copy of Project_Repo, 26.11. 09:22; ops/mail/tool-master/113). In K4 nothing
    changed. `references/interface.md` does not say this yet (113, deviation 3).

### Gotcha 29 – A wrapped header field is read in full – by indenting.
Up to agencylib 0.2.6 only the first line of a field was read: a „Antwort auf“ with eight file names wrapped over several lines
closed only the first (finding ops/mail/tool-master/137, Secretary_2). Since agencylib 0.2.7 (K4 322fb51) an indented line (space or tab)
directly below a field continues its value, the way `checks/message-header.py` reads it; a blank line or a line that is not indented
ends the value. Wrap with an indent, never at the margin, and never put a blank line inside a field. A message sent before 0.2.7 that
wrapped „Antwort auf“ at the margin closed only its first name (rule 6: not changed; answer the rest with a new message).

## More

- `references/interface.md` – every argument, the steps of `send` and `commit`, open mail, the output; `migrate`
- `references/build.md` – for the maintainer of the scripts: tests, open points, build items
- `CHANGELOG.md` – versions, who changed what on which order, settled Gotchas and open points
