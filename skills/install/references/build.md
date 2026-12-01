moved from SKILL.md 0.2 draft (K4 07a6af2)

## Tests the script must pass

Fixtures: a bare remote and a clone as source (with `AGENTS.md` with a `Version:` line, `CHANGELOG.md` with `K-001`,
`RATIONALE.md`, two skills with a script each and a `__pycache__/x.pyc`), and a bare remote and a clone as target – as the
tests of `mail` build them. All under `TZ=UTC`.

1. `apply --dry-run` into an empty target: lists `AGENTS.md` and the skill files in `would_write`, writes nothing (status of
   the target clean).
2. `apply` into an empty target: copies byte for byte, no `__pycache__`/`*.pyc`, no `RATIONALE.md`; `agency-install.json`
   with `commit` = source HEAD, `rules_version`, `log_state` `K-001`, one SHA-256 per file, `installed` in Europe/Berlin.
3. The same with `--with-rationale` → `RATIONALE.md` is copied and `options.with_rationale` is true.
4. Second `apply` without a change in the source → `written` empty, all in `unchanged`, exit 0.
5. A skill file changes in a new source commit → `check` exit 1 with that path in `changed_in_source` and both commits;
   `apply` updates it; `check` exit 0.
6. An uncommitted change in the source work tree → not copied; the copy equals the commit.
7. A file `skills/x/SKILL.md` exists in the target and was not brought → conflict `not brought by install`, nothing written,
   exit 1.
8. A brought file was edited in the target → `check` names it in `changed_in_target`; `apply` → conflict `changed in
   target`, nothing written, exit 1.
9. A skill is removed in the source → the target file stays, its path is in `removed_in_source` (version file and output);
   `check` exit 1.
10. `--target` equal to `--source` or inside it → exit 2; `--include` of a missing path → exit 2.
11. `--commit-text` whose `Instanz:` differs from `--instance` → exit 2; with matching ones → one commit in the target
    remote, `"on_server": "ja"`.
12. `check` on a target without `agency-install.json` → exit 1, `installed_commit` null.

**Report, not a pass condition** (for the first real use on Fri 27.11.): copy the Project_Repo clone to a temporary folder
(never into the clone), install into the copy, run the copied `skills/start/scripts/start.py open --check-only --agent
project-secretary --kind run --repo <copy>` and `skills/mail/scripts/mail.py open --inbox project-secretary --repo <copy>`, and report
what they print. Whether the copied skills run inside the target is a question for their maintainers, not for install.
Also `skills/sign/scripts/sign.py run --agent project-secretary --instance <ID> --run-id <RUN-ID> --repo <copy> --dry-run` and
`checks/run-all --range HEAD~3..HEAD` inside the copy (ops/mail/tool-master/103 item 2, 3).
First trial, 2026-11-26 09:22 CET (measured), Tool_Master_Lauf_20261126-091637, install from K4 5f50bbd with `--with-rationale
--include agents/MODELS.md --include CHANGELOG.md --include checks` into a copy of Project_Repo 336b4f0: 70 files, no conflict;
start and mail → exit 2 „unknown agent 'project-secretary'“ (Gotcha 1); sign → `#001 … Tokens: am Ende des Laufs (run-cost)`;
checks/run-all → all five passed.

## Open points

2. **Write paths of tool-master in the target.** Running the install into Project_Repo writes `AGENTS.md`, `RATIONALE.md`,
   `skills/**` and `agency-install.json` there; `agents/tool-master.md` does not name these paths yet – requested from
   role-master in the same message. The first install into Project_Repo (needed Fri 27.11.) follows the acceptance and that
   entry. – Done in part: K4 d3dcd37 enters these paths and `Project_Repo:agents/MODELS.md`, `:CHANGELOG.md`
   (ops/mail/tool-master/109); `Project_Repo:checks/**` requested from role-master in run AgencyRun-20261126-0901.
3. **Root entry.** K4 `install` and `adapters/` (tool-master, K4 CLAUDE.md table): a short entry that calls this script,
   written after the acceptance.
   – Done: K4 `install` since 41b82a5 (tool-master), a POSIX shell file that runs skills/install/scripts/install.py with every
   argument unchanged; checked by tool-master with `./install check …` (exit 1) and `./install` without arguments (exit 2,
   usage) (ops/mail/tool-builder/008 item 2). Checked again 2026-11-26 between 15:04:16 and 15:06:22 CET (measured) by Tool_Builder_Lauf_20261126-150225 at K4
   6616c4e: `./install` → exit 2 (usage); `./install check --source <K4 clone> --target <Project_Repo clone>` → exit 1
   (2 paths in changed_in_source). Marked by Tool_Builder_Lauf_20261126-150225 (order ops/mail/tool-builder/008 item 2).
4. **Migration to NeYo** (052 item 2): requirements only, delivered to secretary in run AgencyRun-20261126-0625; a script
   later, when the target git and the NeYo environment are known.
