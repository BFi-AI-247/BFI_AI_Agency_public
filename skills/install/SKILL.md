---
name: install
description: Copy the rules and skills of the Agency (AGENTS.md, optionally RATIONALE.md, skills/**) from a commit of this repo into another repo – first Project_Repo – with a version file that names the source commit and the SHA-256 of every copied file; overwrite only what the install itself brought and nobody changed since; and check without a model whether the copy lies behind. Use it whenever rules or skills changed in K4 and a repo that runs on a copy must follow (K4 docs/rule-keeper/umzug.md 5a and 6), and to check such a copy.
maintainer: tool-builder         # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows
metadata:
  definition: "tool-master"
  version: "0.5, 2026-11-30 – source may also be a clone of the public package (tested, no script change); 0.4.1: install.py 0.1 (df1a3fa) accepted with deviations 1–10, interface.md accepted (16ae970), root entry K4 `install`; history: CHANGELOG.md"
---

# install

A repo that works on a copy of the Agency must be able to say which copy it has, and must learn when it is behind. The
script copies from a git commit, never from a work tree, and writes nothing over a file it did not bring. What stays your
own to see after the script has run: whether the copy is loaded at all – the target's `CLAUDE.md` must point to the copied
`AGENTS.md`; if nobody looks, the agents of the target keep working by old rules while the copy says it is current.

## What is copied

| Source path in K4 | Target path | When |
|---|---|---|
| `AGENTS.md` | `AGENTS.md` | always |
| `skills/**` (every file git tracks at the source commit, without `__pycache__/` and `*.pyc`) | `skills/**` | always |
| `RATIONALE.md` | `RATIONALE.md` | only with `--with-rationale` (052: „wenn gewünscht“) |
| `agents/MODELS.md`, `CHANGELOG.md` | same path | Project_Repo: always, with `--include agents/MODELS.md --include CHANGELOG.md` (operator 26.11.2026 09:00 „2. Ja, beides kann auch an Project_Repo“, Nachrichtenzeit, nicht gemessen; übernommen aus ops/mail/tool-master/108) |
| `checks/**` | `checks/**` | Project_Repo: always, with `--include checks` (tool-master on ops/mail/tool-master/103 item 3: K4 `AGENTS.md` „run `checks/run-all` yourself“ needs the scripts in the copy; write path `Project_Repo:checks/**` in agents/tool-master.md since K4 dc8a8f1) |
| any further tracked file or folder | same path | only with `--include <path>` (repeatable) |
| – | `agency-install.json` | always; written by the script, never by hand (keys: `references/interface.md`) |

Not copied: `CLAUDE.md`, `agents/` (except `agents/MODELS.md`), `ops/`, `docs/` of K4 – the target has its own or does not
need them (umzug.md 5a: the project agent files and their operation live in Project_Repo). The target's `CLAUDE.md` is not
touched; pointing it at `AGENTS.md` is a job of its writer (Project_Repo: project-secretary, operator 26.11.2026 12:31 „NY_Sec“).

For Project_Repo the options are always `--with-rationale --include agents/MODELS.md --include CHANGELOG.md --include checks`.

## Source: K4 or the public package

`--source` is any git clone that holds `AGENTS.md` and `skills/`: K4, or a clone of the public package repo
(`BFi-AI-247/BFI_AI_Agency_public`, ops/mail/tool-master/162; built by skill `public-package`). The script reads the commit, not the
work tree, so it needs no change (tested on a built tree in run AgencyRun-20261130-2227, 137 files, check exit 0). For a copy from the
public package use `--include public-package.json --include checks` (add `--with-rationale` when the package has `RATIONALE.md`): the
version file of the package then lies in the copy next to `agency-install.json`. `check` exit 1 after a newer commit of the public repo
is the message „your copy is behind“; the change list of that version says what changed. `rules_version` comes from the line `Version:`
of `AGENTS.md`; `log_state` is `null` when the source `CHANGELOG.md` has no line that starts with `K-` and three digits.

## Procedure

1. **Pull both clones** (K4 and the target) and measure the time (`TZ=Europe/Berlin date`).
2. **Dry run first:** `install.py apply --source <K4> --target <repo> --dry-run` – read `would_write`, `unchanged`,
   `conflicts`, `removed_in_source`.
3. A conflict is a file in the target that the install did not bring, or that someone changed after it brought it. Do not
   force it: name it to the writer of that file (finding) or to the operator through secretary. The script writes nothing
   while there is a conflict.
4. **Apply** with `--instance <ID> --commit-text <file>` (subject, empty line, `Instanz: <ID>`, attribution lines). Only
   `"on_server": "ja"` counts (skill `mail`, Gotcha 1). Without `--commit-text` the files are written and not committed –
   then commit them with `mail.py commit --path …`.
5. **Your own look** (the script reports facts, not a verdict): open `agency-install.json` in the target and compare
   `commit` and `rules_version` with the K4 commit you meant to copy; read one copied file against its source. If the
   target's `CLAUDE.md` does not point to `AGENTS.md`, the copy is not loaded – tell its writer. Nobody else looks at this.
6. **Check later** with `install.py check --source <K4> --target <repo>`: exit 0 = no copied file differs from the source
   commit (also when the two commits differ), exit 1 = it differs (the output lists how; `references/interface.md` „What `check`
   compares“). A behind copy is brought up to date with step 2–4, by tool-master.

## Call

```text
python3 -I skills/install/scripts/install.py apply --source <K4 clone> --target <repo clone> [--rev <rev>]
        [--with-rationale] [--include <path> …] [--dry-run] [--instance <ID> --commit-text <file>] [--tries N]
python3 -I skills/install/scripts/install.py check --source <K4 clone> --target <repo clone> [--rev <rev>]
./install apply|check …        # root entry of K4 (tool-master): the same script, every argument passed on unchanged
```

Exit codes: 0 done (apply: written or nothing to do, and on the server when a commit was asked; check: copy equals the
source) · 1 conflict, not on the server, or (check) the copy differs or is missing · 2 wrong usage, nothing done. Every
argument, the overwrite rule, the output and the version file `agency-install.json`: `references/interface.md`.

## Gotchas

### Gotcha 1 – start and mail do not know the target's agents.
Settled with agencylib and mail.py 0.2.6 (build item B2, K4 aef1a71, delivery ops/mail/tool-master/113 item 4; checked again on
a temporary install of c8dd724, ops/mail/tool-master/115 item 2, and on the real copy in run 025) – text in CHANGELOG.md. Today: in an installed copy run the copied scripts or the K4 scripts with `--repo <copy>`;
names, definitions, state and inboxes are then read from the copy (`skills/start/references/interface.md`,
`skills/mail/references/interface.md`, row „`--repo` an installed copy“).

### Gotcha 2 – The copy is not loaded while the target's CLAUDE.md points elsewhere.
Project_Repo `CLAUDE.md` named Kanon 01 3.1 at the first install (ops/mail/tool-master/103 item 1). Its writer is project-secretary
since 2026-11-26 (Project_Repo 61b55f0; operator 12:31 „NY_Sec“; finding Project_Repo ops/mail/project-secretary/028). install does
not touch it (step 5): after every install, check it and name it to its writer.

### Gotcha 3 – A copy taken during a wave can be behind at once.
Other agents change `checks/` and `skills/*/references/` in the same council run (run 025: integrity-keeper builds
checks/agent-docs.py while tool-master installs). Install from the newest `origin/main`, run `check` again after the last
push of the wave, and name in your delivery which commit the copy carries; a behind copy is brought up to date with
step 2–4.

## More

- `references/interface.md` – every argument, the overwrite rule, the output in full, the version file
- `references/build.md` – for the maintainer of the script: tests, the report for the first real use, open points
- `CHANGELOG.md` – versions, who changed what on which order, settled Gotchas and open points
