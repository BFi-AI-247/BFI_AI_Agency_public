# repo-sync – interface (script 0.1.0)

To look up. What to do and in which order: `SKILL.md`. What the script must do and what is not proven: `build.md`.
`SKILL.md` still shows the planned call of version 0.1; where it differs, this file is right and tool-master changes `SKILL.md`
(finding in the delivery of M3).

## Call

```text
powershell -NoProfile -ExecutionPolicy Bypass -File .\Sync-Repo.ps1 [-Settings <file>] [-CheckOnly] [-Force] [-ResetToken]
                                                                    [-NoStart] [-Yes] [-Restore <stamp>]
Sync-Repo.cmd [same switches]       caller; ends with pause
```

`Sync-Repo.cmd` calls Windows PowerShell at its fixed path with `-NoProfile -ExecutionPolicy Bypass` and passes every switch on. It prints
"Ende mit Code <n>" through the script and waits at `pause`; its own exit code is not the script's (the call stands on one line with
`& exit /b`, so that cmd.exe reads nothing more from the file while the script may renew it). For the exit code call the `.ps1` directly.

| Switch | Meaning |
|---|---|
| `-Settings <file>` | settings file; default `sync-repo.settings.json` next to the script |
| `-CheckOnly` | load the source into a temp folder, show the plan per file, write `last-plan.json`, end; nothing in the install folder changes |
| `-Force` | run although the installed commit is the newest (repairs a changed file: the plan then shows it as changed) |
| `-ResetToken` | ask for the token again and store it anew (DPAPI) |
| `-NoStart` | do not start the program after the update |
| `-Yes` | carry out the plan without the question "Plan umsetzen? (j/N)" |
| `-Restore <stamp>` | put an earlier state back: `<stamp>` is a folder name `yyyyMMdd-HHmmss` under `Backup\` (the run printed it) |

There is no parameter for the token, on purpose (a command line lands in the PowerShell history in plain text).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | done, already current, cancelled by the human at the question, or check mode done |
| 1 | error; nothing was changed, or the old state was put back (the message says which) |
| 2 | the program still runs (answers at `healthUrl`) or the stop script did not finish in time; nothing changed |
| 3 | updated (or restored), the program was started but did not answer in time – do not report it as started; way back: `-Restore <stamp>` |
| 4 | the script renewed its own files; start it again – the program is updated only in that second run |

## Settings file (JSON, UTF-8, format 1)

Example with invented values: `references/settings.example.json`. Paths are relative to the install folder and use `/`. Every
path is checked: no `..`, no drive, not absolute.

| Key | Required | Meaning |
|---|---|---|
| `format` | no | 1 (the only one known) |
| `program` | yes | short name of the program (letters, digits, `.`, `_`, `-`); names the state folder |
| `repo` | yes | `<owner>/<name>` |
| `branch` | yes | branch to follow |
| `repoPath` | no | only this folder of the repo is installed, without the folder name (default: whole repo) |
| `installDir` | no | install folder; relative = relative to the script folder; default `.` |
| `requiredFiles` | no | files that must be in the loaded source; if one is missing nothing is changed |
| `excludeDirs` | no | folders of the install folder the update never touches; `Data`, `Logs`, `Backup` are always added |
| `excludeFiles` | no | wildcard patterns (`*.dat`) for files never touched; matched on the file name and on the path |
| `configDirs` | no | folders created only if missing (default `Config`); if the folder exists nothing in it is written |
| `selfFiles` | no | files of the repo that are the updater itself, renewed first (default `Sync-Repo.ps1`, `Sync-Repo.cmd`) |
| `stop` | no | `{file, args, timeoutSec}` – script in the install folder that ends the program (waited for, hidden window) |
| `start` | no | `{file, args, healthUrl, expect, timeoutSec}` – script that starts the program; after it the script waits until `healthUrl` answers 200 and the body contains `expect`; `{commit}` and `{commit7}` stand for the new commit; `healthUrl` must be local (`http://127.0.0.1:...`) |
| `keepBackups` | no | newest backups kept (default 3; 0 keeps all) |
| `limits` | no | `{maxFiles, maxTotalMB}` of the unpacked source (defaults 5000 and 300) |
| `apiBase` | no | only `https://api.github.com` (default) or a local address `http://127.0.0.1:...` (tests); anything else is refused, because the token would go there |
| `stateDir` | no | folder of token, log and plan; default `%LOCALAPPDATA%\sync-repo\<program>` |

## Where the script reads and writes

| What | Where |
|---|---|
| settings file | read only; never overwritten (a file of the same name in the repo is kept as "local settings file") |
| token | `<stateDir>\github-token.dat`, DPAPI for the current Windows user, entropy `sync-repo/<program>`; not in the install folder, not in any other file |
| log | `<stateDir>\update.log`, UTF-8, one line per message `time level text`; token patterns and literal secrets are removed before writing |
| last plan | `<stateDir>\last-plan.json` (program, commit, entries with path, action, reason) |
| lock | `<stateDir>\sync-repo.lock`, held for the run; a second start ends with exit 1 |
| download | `<stateDir>\download-<stamp>.zip`, removed at the end |
| staging | check mode: temp folder; real run: `<installDir>\Backup\<stamp>.neu\`; removed at the end |
| backup | `<installDir>\Backup\<stamp>\` (the replaced files with their path) and `<installDir>\Backup\<stamp>.journal.json`; the self-update backs up under `Backup\<stamp>\_self\` |
| state of the install | `<installDir>\sync-repo.installed.json`: commit, date, subject, time, tool version, every file of the source with SHA-256 |

## Order of a real run

1. read and check the settings; open the lock; token (asked hidden on the first run); newest commit SHA of the branch.
2. same as installed and no `-Force`: "aktuell", exit 0.
3. load the ZIP of exactly that commit, check every entry (path, link, duplicate, limits) and unpack into the staging folder; required files.
4. plan per file; show; write `last-plan.json`. `-CheckOnly` ends here.
5. question (unless `-Yes`); a plan older than 1 h is refused.
6. a changed file of `selfFiles`: replace it (old one backed up), exit 4.
7. stop the program (`stop`, then check that nothing answers at `healthUrl`; else exit 2).
8. back up every file to be replaced (checked by SHA-256); write the journal; replace; check every written file by SHA-256; write the state file.
   On any error: put everything back from the journal in reverse order, start the old state again, exit 1.
9. start the program (`start`) and wait for the answer: exit 0 only if it answers; exit 3 if not; without `healthUrl` the message says "Antwort NICHT geprueft".
10. remove backups beyond `keepBackups`, remove staging and download.

## Plan actions

`new` (not there yet) · `changed` (differs by SHA-256) · `same` · `keep` (never touched: excluded folder or file, `Config/` that exists, the settings file, the state file) ·
`clearout` (was in the earlier state, is gone from the repo: reported, stays – the type mirror deletes nothing) · `warning`.

## Messages

German, plain ASCII (ae, oe, ue, ss), because the human at the computer reads them and Windows PowerShell 5.1 reads a script without BOM as ANSI.
