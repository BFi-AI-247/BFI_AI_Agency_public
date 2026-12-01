# repo-sync – build notes (script 0.1.0)

For the maintainer of the script (agent `repo-sync`) and for whoever reviews it (M4, tech-stack). What the script must do, how it was
tested, what is not proven, open points. Written with the first build: M3 of `ops/mail/secretary/225`, need `20261201-sec-47`,
run `AgencyRun-20261201-0959`, instance `Repo_Sync_Lauf_20261201-100032`.

## Sources

`docs/tool-master/repo-sync/analyse.md` 0.1 (the analysis of the original; the original files are not in K4) · tool `local_updates` 0.4.0 ·
`local_windows_secrets` 0.4.0 · `local_powershell_runtime` 0.4.0 · `local_tests` 0.4.0 · `local_log` 0.4.0 (all under `skills/build-tool/references/tools/`) ·
`agents/repo-sync.md`. Cleaned technical patterns (TLS 1.2, progress output off, hidden token input, SHA-256 compare) were taken from an update script of the
Agency's own tools; no names, paths or values.

## State (tool local_tests rule 4, local_updates "State")

| Part | State | Evidence |
|---|---|---|
| `Sync-Repo.ps1`, `Sync-Repo.cmd` | **built, not run anywhere** | the build environment has no Windows and no PowerShell (`pwsh` and `powershell` are missing); not even a syntax parse ran |
| `tests/test_static.py` | run, 96 checks passed | text checks only: ASCII, brackets and strings balanced, no PowerShell-7 syntax, every called function exists, parameter names of own functions exist, no token pattern in any file, the four gaps are present in the code, order of the steps by position in the text |
| `tests/Run-Tests.ps1` | **not run** | needs Windows PowerShell 5.1; the human runs it once (see below) |
| token storage by DPAPI | **open** | no precedent in PowerShell (`local_windows_secrets` State: "PowerShell open"); `Run-Tests.ps1` has a unit check of the round trip, not run |
| download of the ZIP with the token header and the redirect to the file host | **open** | the original did the same (analysis 2, step 6); not seen again here |
| restart of the program and wait for the answer | built, not run | only against a dummy program in `Run-Tests.ps1` |

What the human does on a Windows computer, in this order: (1) `tests\Run-Tests.ps1` (needs no token, no network; a few cases wait for time-outs, so it takes a few minutes – estimate, not measured); send the result list. (2) With a real token on a **copy** of a program: `-CheckOnly`, read the plan, then the
real run, and say whether the program answers with the expected version. Only after that the skill may be called proven (`build-tool` rule 10).

## What the script keeps of `local_updates` 0.4.0

| Rule | How |
|---|---|
| 3 fixed state | newest commit SHA by `GET /repos/{o}/{r}/branches/{b}`; the ZIP is `GET .../zipball/{sha}` of that SHA, never by branch name |
| 4 plan per file | `New-Plan`: new, changed, same, keep, clear-out, warning; shown before any change; applies once and for 1 h at most (checked after the question) |
| 5 sequence | check the product (required files, paths, size) in staging → stop → back up → replace → state → start and wait for the answer. Staging is `Backup\<stamp>.neu\`. An abort while loading leaves everything as it was. Absolute paths, `..`, drives, links, duplicate targets (also by case) refused; number and size limited |
| 5 "started" | the start is reported only after `healthUrl` answers 200 with the expected text; else exit 3 |
| 6 `Config/` | folder-level: created only if it does not exist (`configDirs`); `Data/`, `Logs/`, `Backup/` are always excluded; nothing is cleared out (type mirror, W1) – a file gone from the repo is listed as `clearout` and stays |
| 7 self-update | files of `selfFiles` are replaced first, before stop/backup of the rest; then exit 4 "start again"; never goes on in a mixed state |
| 9 without a control panel | call through `.cmd` with `-ExecutionPolicy Bypass`; aborts with 2 while the program answers |
| journal and rollback | `Backup\<stamp>.journal.json` is written before the first replacement; on an error the journal is undone (created files out, replaced files from the backup, state file back) |

## Decisions (no silent decisions, build-tool rule 11)

1. **Messages German, code and comments English.** The human at the computer reads the messages; `agents` and skills are English (K4 `AGENTS.md`, Language).
2. **ASCII, no BOM.** `local_powershell_runtime` rule 9 wants UTF-8 with BOM, or pure ASCII as a deliberate exception: the script is pure ASCII (ae/oe/ue/ss),
   so that no tool can lose a BOM. `tests/test_static.py` checks it.
3. **Token by DPAPI file, as ordered in 225 M3** ("token per DPAPI as in the example"), not by the Windows Credential Manager that `local_windows_secrets`
   rule 1 names for a program. The tool says rule 4: "does not store it" for a script that only asks. M4 decides which holds for an update script.
   Until then: DPAPI with `ProtectedData`, scope current user, entropy per program, file outside the program folder. Open point 1.
4. **No environment-variable fallback `GITHUB_TOKEN`** (`local_windows_secrets` rule 2): not asked for in 225 and it would invite a token in a profile or a batch file.
5. **A local source needs no token.** `apiBase` may be `http://127.0.0.1:...` (tests); then no token is asked. Every other `apiBase` except GitHub is refused,
   so that a settings file cannot send the token to a foreign server. `healthUrl` must be local for the same reason (a program's answer is never sent a token anyway).
6. **Self-update after the plan, before the rest.** Rule 4 says "before every change show a plan"; rule 7 says the updater processes its own file first. So: plan
   (the own files marked), question, then the own files, then exit 4; the second run shows a new plan and asks again. The plan of the first run does not carry over.
7. **`Sync-Repo.cmd` is a self file, too.** It is written so that cmd.exe reads nothing from it after the script returns (one line with `& exit /b`). Its exit
   code is therefore not the script's.
8. **Backup inside the install folder** (`Backup\<stamp>\`, rule 5), not in `%LOCALAPPDATA%` as the original did. The script prunes only folders named by a stamp, and only
   beyond `keepBackups`; this is the one place where the script deletes (its own backups). Rule 6 of `local_updates` says the update never touches `Backup/` for the program's
   files – that is kept.
9. **No manifest.** The type is mirror (W1): the whole branch, or `repoPath` of it; the SHA-256 of every file is computed from the loaded ZIP and the applied state is
   stored in `sync-repo.installed.json` (that is what makes `clearout` possible). Manifest with checksums per file (rules 1, 2) is the type manifest and not built.
10. **`last-plan.json` and the log live in the state folder**, not in the install folder (`Logs/` belongs to the program).
11. **Run lock** by an exclusive file in the state folder; a second start ends with exit 1 (`local_tests` rule 6, "second start").

## Open points

1. **Token storage** (decision 3): DPAPI file against Credential Manager; the `local_windows_secrets` note on PowerShell should follow M4. For tech-stack/tool-master.
2. **Not done from `local_updates` rule 5:** "not during a job" – the script cannot know a job; the program's `stop` script has to wait for it. Windows-specific colliding names
   beyond case (reserved device names, trailing dots) are not checked. A crash in the middle (power off) leaves a journal with status `applying`; there is no automatic
   recovery, `-Restore <stamp>` is the manual way.
3. **Rule 9 recommendation (unevidenced):** holding the program's lock during the update is not built; the program is stopped by its own script.
4. **Proxy:** `healthUrl` requests go through the system proxy settings of Windows PowerShell like any `Invoke-WebRequest`; a proxy that does not bypass local addresses would break the wait.
5. **Rate limit and large repos:** one API call for the head, one for the ZIP; no retry. A repo with a large history is no problem (ZIP of one commit); large files in the repo hit `limits`.
6. **SKILL.md 0.1 differs** from this build: switches `-Yes`, `-Restore <stamp>`, settings file name, exit codes 2 to 4, "plan before self-update". tool-master changes `SKILL.md`
   (message with the delivery); `agents/repo-sync.md` stays as it is.
7. **Parsing check:** a PowerShell parser in the build environment (for example `pwsh -NoProfile -Command` with `[System.Management.Automation.Language.Parser]::ParseFile`) would
   turn "built, not run" into "parsed". It is not installed; installing it is not part of an agent run.

## Tests

`tests/test_static.py` runs everywhere with Python 3 (`python3 -I skills/repo-sync/tests/test_static.py`, exit 0/1) – text checks, see State.
`tests/Run-Tests.ps1` (Windows PowerShell 5.1) plays a source: an HTTP listener on 127.0.0.1 answers the branch head and the ZIP of invented repo versions and the status of an
invented program (start and stop scripts that write and delete a flag file). Cases: T01 first installation (Config created, Data never, program answers) · T02 second run finds nothing ·
T03 check mode on an update (plan entries, nothing changed) · T04 update (changed, new, file gone stays, Config and Data and settings untouched, backup and journal) · T05 check after the update ·
T06 self-update (exit 4, only the script changed, second run completes) · T07 required file missing · T08 source cannot be loaded (404) · T09 program cannot be stopped (exit 2) ·
T10 error while replacing → everything back and the old program started again · T11 program does not answer after the start (exit 3) and `-Restore` · T12 ZIP with a path leaving the folder ·
T13 second start · T14 foreign `apiBase` refused · T15 check mode on a first installation · T16 `-NoStart` · T17 no token pattern in any log · unit checks: log redaction, path checks, loopback check,
DPAPI round trip. Not covered: the question "Plan umsetzen?" and the 1 h limit (interactive), the hidden token input, the real GitHub answer, a PowerShell 7 run.
Test data: only invented names (`example-owner`, `example-repo`, `example-app`) and invented values; token-like test strings are assembled at run time so that no file holds a pattern.
