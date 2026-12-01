formerly capsule laufzeit-python 0.4.0 (legacy-rules-repo tech-stack/kapseln/laufzeit-python.md at 6c432f5)

# tool local_python_runtime 0.4.0

Python 3.14 in the program folder, without installation, and how the common tools are built in Python.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs runtime, start, server frame and build environment of a local program in Python.
APPLIES TO:   toolset local_python.
NEEDS:        the core (SKILL.md) · tool local_server
TERMS:        <package> = Python package of the program, equal to <program> · <pyversion> = Python version (e.g. 3.14.7).
```

### RULES
- 1 Put the runtime as one archive into the program folder: `laufzeit/python-<pyversion>-win64.zip`, a complete Python runtime with all packages in `Lib/site-packages`. Nothing is installed on the computer. Every program has its own copy; do not share a runtime between programs.
- 2 Origin: If a program with the reference archive of rule 7 already exists, copy its archive byte-identical (same SHA-256). If not, the human obtains once a portable Python distribution with all packages (proven: WinPython, 64 bit); you pack its content unchanged into the zip, files sorted, with a fixed time stamp. SHA-256, size, origin and package list stand in `LAUFZEIT.md`.
- 3 Basic equipment: fastapi, starlette, uvicorn, pydantic, pyodbc; from the standard library sqlite3 and tkinter.
- 4 `<Name>.cmd` starts with a console. It first changes into its own folder (`cd /d "%~dp0"`) and looks for `laufzeit\python-*-win64.zip`. If the folder `python-<pyversion>-win64\` is missing in the program folder, it unpacks to `python-<pyversion>-win64.tmp\` (first `tar`, else `Expand-Archive`) and renames only after success. Then it calls `python-<pyversion>-win64\python.exe -E -s -X utf8 -m <package>` and passes switches on. `<Name>.vbs` sets its folder as working folder and starts without a console `python-<pyversion>-win64\pythonw.exe -E -s -X utf8 -m <package>`; if the runtime is not yet unpacked, it starts the `.cmd` with a visible console. Both stay pure ASCII, without jump labels.
- 5 A new version brings an archive with a new name. The update type manifest clears the old archive; the old unpacked folder stays as a way back. The update type mirror deletes nothing, then two archives would lie in `laufzeit\`; therefore give programs with a runtime the update type manifest (tool local_updates).
- 6 Start test on the target computer: `python.exe -c "import sys,sqlite3,fastapi,uvicorn,pyodbc,tkinter"` in the unpacked folder and `Get-FileHash .\laufzeit\python-<pyversion>-win64.zip -Algorithm SHA256` against `LAUFZEIT.md`.
- 7 Reference runtime (state of this tool):
  · Archive `python-3.14.7-win64.zip`, SHA-256 `c1364d10327ae129121d9485f043303e17a6eb5f41cec99f9ff463e25164dfed`, 17,416,341 bytes; unpacked 49,726,397 bytes in 1,369 files; top level `python.exe`, `pythonw.exe`, `Lib/`, `DLLs/` etc. Python 3.14.7, 64 bit, from WinPython WPy64-31470, packed unchanged.
  · 18 packages in `Lib/site-packages`: annotated-doc 0.0.5 · annotated-types 0.8.0 · anyio 4.15.1 · click 8.5.0 · colorama 0.4.6 · et_xmlfile 2.0.0 · fastapi 0.142.2 · h11 0.16.0 · idna 3.20 · openpyxl 3.1.5 · opentelemetry-api 1.45.1 · pydantic 2.13.5 · pydantic_core 2.46.5 (compiled for Windows) · pyodbc 5.3.0 (compiled for Windows) · starlette 1.7.0 · typing_extensions 4.16.0 · typing-inspection 0.4.4 · uvicorn 0.54.0. Packages that a program does not need stay in; an unchanged archive is easier to check.
  · SQLite is inside the runtime (`sqlite3` with `DLLs/sqlite3.dll`, SQLite 3.53.1); there is no SQLite of its own. tkinter likewise (Tcl/Tk 9.0).
  · The archive does not lie with this tool: every program keeps its own copy, and an archive would stay in the Git history for ever. Which program delivers it byte-identical, the order names. A newer version only on instruction; then this tool gets a new reference.
  · Not to be enclosed: the ODBC driver for SQL Server (belongs to the computer, tool local_sqlserver) · Node.js and Chrome (build environment only).
- 8 Folders in addition to tool local_server: `<package>/`, `laufzeit/`, `.gitattributes` (`.cmd`, `.vbs`, `.ps1` with `text eol=crlf`, the archive `binary`). Version as constant `VERSION` in `<package>/__init__.py`, the default port likewise. `build` over `VERSION`, `<package>/`, `Web/` and `Sql/` (sorted, without `__pycache__`).
- 9 Server: FastAPI with uvicorn, `host="127.0.0.1"`, `access_log=False`, `log_config=None`, `lifespan="off"`, without documentation routes (`docs_url=None`, `redoc_url=None`, `openapi_url=None`). The checks of tool local_server stand in a middleware before the routing. Session token with `secrets.token_hex(16)`, compared as bytes with `hmac.compare_digest`. The browser opens `http://localhost:<port>/`. Blocking work (files, network, database) does not run in the event loop but through `run_in_threadpool` or a reader pool of its own.
- 10 One instance, until the lock of the operating system is built: lock file `Data/<program>.lock` (UTF-8 without BOM) with `pid`, `port`, `started_at`, `version` and `build`. At start in this order: If the PID does not live, the lock is orphaned (replace, warning, start) · if it carries `kommandozeile`, do not start, report · if its port is free, the PID belongs to a foreign process (replace, warning, start) · same `build`: only open the browser · other `build`: replace after tool local_server. Recommendation (unevidenced): If the process with this PID was started later than `started_at`, the lock is orphaned. Way to the lock of the operating system (unevidenced): open the file through `ctypes` with `CreateFileW` without sharing and hold the handle to the end.
- 11 Log with one writer: All threads hand over through a `QueueHandler`, a `QueueListener` writes (tool local_log). JSON files you replace with `os.replace` (tool local_json). Windows credentials through `ctypes` (tool local_windows_secrets). Without a console (`pythonw.exe`) outputs go to the log, errors additionally into a message window (tool local_commands).
- 12 Manifest: `Tools/erzeuge_manifest.py` after `git add`, with `--pruefen` (tool local_updates).
- 13 Build environment: Pure Python packages that it lacks (e.g. fastapi and annotated_doc) you take from the runtime archive (unpack into a folder outside the repo, into `sys.path`), not from the internet. Compiled packages in the archive (pydantic_core, pyodbc) do not run under Linux; for them you take the versions of the build environment or a dummy and call the part "checked only under Windows". If the archive is missing, the human obtains it first (rule 2). Tests with pytest against a real uvicorn on 127.0.0.1 at a free port (`urllib`); SQL Server through a pyodbc dummy on SQLite.
- 14 Required file in addition to the core (SKILL.md, rule 7): `LAUFZEIT.md`.
- Reason: Without administrator rights there is no installation. `-E -s` excludes Python environment variables and packages of the user; `-X utf8` keeps umlauts stable.
- Pitfalls: The first start unpacks about 50 MB and takes longer. Git stores the start files with LF despite `eol=crlf`, and update and fetch script deliver exactly this version; with LF they run (proven). That jump labels can fail with LF is expert knowledge, not evidenced. Without a host check uvicorn accepts any host.
- Test: In the build environment a test checks the text of the start files; they can be run only on the target computer (rule 6).
- State: proven, except rule 10 sentences 3 and 4 (unevidenced).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICE
- W1 Server frame: FastAPI (recommendation) or plain Starlette.
- W2 FastAPI in the build environment: from the runtime archive (recommendation) or from a package store (wheelhouse).

Changed 2026-11-26 (order ops/mail/tech-stack/025, Tool_Master-050): removed the package-3 note ("not yet" in K4) after rule 14, because the tools local_sqlserver, local_json and local_windows_secrets now exist.

## BLOCK B – für Menschen

Python kommt als Archiv im Werkzeugordner mit und wird beim ersten Start ausgepackt; auf dem Rechner wird nichts
installiert. Jedes Werkzeug hat seine eigene Kopie.
