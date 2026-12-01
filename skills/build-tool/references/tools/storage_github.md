formerly capsule github-backend 0.4.1 (legacy-rules-repo tech-stack/kapseln/github-backend.md at 6c432f5)

# tool storage_github 0.4.1

GitHub as storage of a local program: send logs, exchange without company data, check access. Optional.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs what a local program itself does with GitHub, except updates (tool local_updates) and
              feedback (tool base_feedback).
APPLIES TO:   toolsets local_python and local_powershell, if the program sends logs or exchanges through GitHub.
NEEDS:        the core (SKILL.md) · tool local_windows_secrets · tool local_log
```

### RULES
- 1 This tool applies only if the storage is GitHub (choice of the storage: tool storage_base). Company data never go to GitHub. Build only what the program needs.
- 2 Logs: On a button press the program puts logs without company data as one commit into a log repo, folder `protokolle/<program>/<YYYY-MM-DD_HHMM>/`. The log repo is a repo of its own, not that of the program; owner, repo, branch and folder have a default in the code (the order names it) and can be changed in the settings (section `protokolle`). A positive list of files and fields applies, no search filter. Before sending, a preview shows every file with its content. The key for it has write right only on the log repo and a target of its own without fallback (tool local_windows_secrets). It is sent through the Git Data API: tree with `base_tree`, commit, advance the ref without `force`.
- 3 Technical record: `Logs/technik_YYYYMMDD.log` (UTF-8 without BOM, LF), one line per event: time, then `ereignis=<name>` and `schluessel=wert` pairs. Fixed events with fixed fields: `start` (format, version, build, port, runtime, PID) · `ende` (version, build, duration) · `job` (job, result `ok`, `nicht_ok` or `fehler`, duration, optionally number of files found/read/skipped/faulty, number of rows, kind of error, source `server` or `kommandozeile`). Numbers of files and rows are technical counts, no quantity data. Never: paths, file or server names, message texts or company data; every value is checked against a pattern, what does not fit gives a line `ereignis=defekt`. A file with such a line or a line outside the pattern is faulty and is not sent. The daily log never belongs to the sent files.
- 4 Exchange through GitHub only without company data: settings, templates, messages between AIs. Company data programs exchange locally (tool local_exchange).
- 5 "Check access": `GET /repos/{owner}/{repo}`; the message separates token missing · token wrong or expired · no access to the repo · rate limit · network. The header reads `Authorization: Bearer <token>`; on a redirect to another host it is dropped.
- Reason: Logs without company data let an AI check errors without anything leaving the computer.
- Test: replica of GitHub; a line with a path gives `ereignis=defekt`, the file is not sent.
- State: logs proven (Python) · Knowledge, SharePoint and local files as storage open · PowerShell open.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICE
- W1 Header to GitHub: `Authorization: Bearer` (recommendation) or `Authorization: token`. GitHub accepts both.

## BLOCK B – für Menschen

Auf Knopfdruck schickt das Werkzeug ein technisches Protokoll ohne Firmendaten nach GitHub; du siehst vorher jede Datei.
So kann eine KI einen Fehler prüfen, ohne an deine Daten zu kommen.
