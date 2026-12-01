---
name: repo-sync
description: Bring one branch of a GitHub repo onto a Windows computer and keep it current – a generic PowerShell 5.1 script with a settings file per program, a check mode, a plan per file, a backup with a way back, a self-update and a log. Use it when a program must be installed or updated on a Windows computer from a repo and the update script per program (choice W1 of tool local_updates) is the way; not for a program that has a control panel of its own.
maintainer: repo-sync            # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows; scripts, tests and references/ are written by this agent (agents/repo-sync.md)
metadata:
  definition: "tool-master"
  version: "0.1, 2026-11-30 – SKILL.md before the script: planned interface from the analysis, script and references/ follow with M3; history: CHANGELOG.md"
---

# repo-sync

A program on a Windows computer must reach the state of a branch of its repo without a mixed or half state, and the person at the
computer must be able to see first what will change. The script does that for any program: it is the finished tool for choice W1 of
`skills/build-tool/references/tools/local_updates.md` and applies its rules 3 to 7 and 9. What stays your own to see: whether the human
has run it on the target computer and the program answers – built in K4 and tested with a simulated source is not proven (core of
`build-tool`); and whether the token stays out of every file – the analysed original carried one in plain text in its comment block.

State today: planned. The script does not exist (M3 of `ops/mail/secretary/225`, a later run of the agent `repo-sync`); this file
describes what it will be and what to do around it. The call below is the proposal of the analysis, not yet fixed in `references/interface.md`.

## Procedure

1. Use it only where it fits: source is a GitHub repo and one branch of it, target is a Windows computer with Windows PowerShell 5.1
   (no extra install), the program has no control panel that updates it (`local_updates` rule 8; otherwise report that).
2. Write the settings file for the program, one per program: repo, branch, install folder, required files, excluded folders and files,
   the way to stop and to start the program. Examples in K4 use made-up names and values; real values stay in the repo of the program.
3. Give the human the call and say what comes first: check mode, read the plan per file, then the real run. The first real run asks for the
   token hidden and stores it for this Windows user only; `-ResetToken` asks again. The token has no parameter and stands in no file.
4. The run ends with a log and exit 0 (done) or 1 (error); on a copy error the backup is put back. The human reports the result.
5. Call a program „updated“ only after the human says it answers with the expected version (Gotcha 4). Installing on the computer of the
   operator or of a project is the operator's decision, not part of this skill (`ops/mail/secretary/225`, „NOT PART“).
6. A lesson about the skill goes as a message to tool-master (skill `lessons`); a change of the script or of the settings goes to `repo-sync`
   as an order from the operator, tool-master or secretary.

## Call

Planned (analysis 0.1, section 2; the names may change when `references/interface.md` is written):

```text
powershell -ExecutionPolicy Bypass -File .\Sync-Repo.ps1 [-Settings <file>] [-CheckOnly] [-Force] [-ResetToken] [-NoStart]
Sync-Repo.cmd                       caller with the same switches; ends with pause
```

Exit codes: 0 done or already current · 1 error (the original had no more; a code for „program still running“ is local_updates rule 9: 2). Folder
of the skill when built: `scripts/` (Sync-Repo.ps1, Sync-Repo.cmd), `tests/` (simulated source), `references/` (interface.md, build.md).

## Gotchas

### Gotcha 1 – A token in a file is a leak.
The original script held a GitHub token in plain text in its comment block; anyone with the file could read the repo. The token is asked
for hidden, stored with DPAPI for one Windows user outside the program folder, and appears in no file, message, log or commit (analysis 1;
`local_windows_secrets` rule 4). This is the incident behind the planned token-pattern check (M5 of 225).

### Gotcha 2 – The short call fails on the execution policy.
`.\Sync-Repo.ps1` is refused by the default policy of Windows. The human calls it through the `.cmd` or with
`-ExecutionPolicy Bypass -File` (`local_updates` rule 9, lesson).

### Gotcha 3 – Load from a fixed commit, never from the branch name.
The script fixes the newest commit SHA first and loads exactly that commit; a branch address can deliver old cached files for a while
(`local_updates` rule 3). The original does this; keep it.

### Gotcha 4 – „Started“ is not „answers“.
The original starts the program again and reports it without waiting for an answer (`local_updates` rule 5, lesson). Report „restarted“
only after the program has answered with the expected version.

### Gotcha 5 – An updater must renew itself first.
A script that copies itself with the rest but goes on running in the old version never renews itself (`local_updates` rule 7, lesson).
It replaces its own file first and ends with the request to start it again; never go on in a mixed state.

### Gotcha 6 – The original is a model, not a copy.
It meets rules 3, 6 (mirror deletes nothing) and 9, and misses four points the new script must close: a plan per file before any change
(rule 4), `Config/` only if it is missing (rule 6), self-update first (rule 7), „started“ only after an answer (rule 5). Name, repo, branch,
required files, stop and start way and exclusions were fixed in it; here they are the settings file (analysis 4).

### Gotcha 7 – No project names, no company data in K4.
The analysed files belong to a program of a project; neither they nor its names are in K4. Examples, tests and messages use made-up values
(K4 `CLAUDE.md`; `agents/repo-sync.md`, „Limits“).

## More

- `references/interface.md`, `references/build.md` – not written yet; the maintainer `repo-sync` writes them with the script (who writes them: CHANGELOG.md 0.1)
- `CHANGELOG.md` – versions, sources, what is not checked, open points for M3 and M4
- `docs/tool-master/repo-sync/analyse.md` – the analysis of the original (without project names)
- `skills/build-tool/references/tools/local_updates.md`, `local_windows_secrets.md` – the rules the script applies
- `agents/repo-sync.md` – the maintaining agent
