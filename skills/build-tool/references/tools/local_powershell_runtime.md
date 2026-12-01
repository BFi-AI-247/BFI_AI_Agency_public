formerly capsule laufzeit-powershell 0.4.0 (legacy-rules-repo tech-stack/kapseln/laufzeit-powershell.md at 6c432f5)

# tool local_powershell_runtime 0.4.0

Windows PowerShell 5.1 as runtime, without Python, and how the common tools are built in PowerShell.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs runtime, start, server, character encoding, background work and tests of a local program in
              Windows PowerShell 5.1.
APPLIES TO:   toolset local_powershell.
NEEDS:        the core (SKILL.md) · tool local_server
```

### RULES
- 1 Take `powershell.exe` from Windows PowerShell 5.1, not silently `pwsh.exe`, and no syntax or parameters that only PowerShell 7 knows (e.g. no `ForEach-Object -Parallel`, no presupposed ThreadJob module). At start check `$PSVersionTable.PSVersion`, `$PSVersionTable.PSEdition`, `[Environment]::Is64BitProcess` and `$ExecutionContext.SessionState.LanguageMode`; the target is Desktop/5.1/x64/FullLanguage. You report a deviation before any processing.
- 2 Take the classes of the .NET Framework that Windows brings along. At run time no module, package manager or browser is loaded; an additional library lies in the program and stands with version, origin, licence and checksum in `ABHAENGIGKEITEN.md`. A database such as SQLite does not belong to this runtime; if a program needs one, that is a tool of its own or the toolset local_python.
- 3 Folders in addition to tool local_server: `<Name>.cmd` (start with a console) · `<Name>.vbs` (optional, without a console) · `App/<Name>.ps1` (entry, parameters) · `App/Version.psd1` (product and version; read with `Import-PowerShellDataFile`) · `App/Modules/` (one module per task: server, data, jobs, log, optionally more). The script takes the program folder from `$PSScriptRoot`; paths with `Join-Path`, file names from outside with `-LiteralPath`.
- 4 `<Name>.cmd` changes into its folder with `cd /d "%~dp0"` and starts the fixed path of Windows PowerShell with `-NoProfile -STA -File App\<Name>.ps1` and passes the arguments on. `-ExecutionPolicy Bypass` only for this process and only if the environment allows the way; never change a policy permanently. Group policies, AppLocker, WDAC and the restricted language mode are not lifted by it.
- 5 `<Name>.vbs` is only a convenience: VBScript is deprecated and can be missing or blocked. The `.cmd` stays always usable; the README promises no invisible start.
- 6 Server: `System.Net.HttpListener` with exactly the prefix `http://127.0.0.1:<port>/`; the browser opens exactly this address (`localhost` does not match the prefix). You check the start without administrator rights. If the registration fails for lack of rights, you report error code and step; you never change URL reservations, firewall and rights yourself. A self-built HTTP parser as a way out is not intended.
- 7 Session token: 32 bytes from `System.Security.Cryptography.RandomNumberGenerator`, never `Get-Random` or a GUID. After checking format and length, compare byte by byte in constant time (own loop), never a text comparison that depends on culture or upper and lower case.
- 8 One instance: `[IO.File]::Open('Data\instance.lock', 'OpenOrCreate', 'ReadWrite', 'None')` and hold the handle to the end (tool local_server).
- 9 Character encoding: `.ps1`, `.psm1` and `.psd1` are UTF-8 with BOM (pure ASCII only as a deliberate exception in `ANNAHMEN.md`); `.cmd` and `.vbs` stay ASCII with CRLF; Markdown, web files, JSON and logs are UTF-8 without BOM. Machine-readable files you read and write with .NET methods and a fixed encoding, never through the changing defaults of `Out-File`, `Set-Content`, `>` or `Export-Csv`. HTTP sends UTF-8 bytes with the right Content-Type and the number of bytes, not of characters.
- 10 JSON through `ConvertTo-Json` with a deliberately set depth, from objects with fixed fields (never COM objects or arbitrary .NET objects). Lists stay an array with zero, one or many elements. Times in ISO 8601 with time zone, inside UTC; only the interface shows local time. A way through ASCII JSON with numeric HTML entities is an exception on evidenced need, not a default. Existing files you replace with `[IO.File]::Replace` and a backup file, the first creation with `[IO.File]::Move` (tool local_json).
- 11 Background work: in a limited runspace pool; between runspaces only checked data goes, never `HttpListenerContext` or COM objects (tool local_commands).
- 12 Commands as parameters of the entry, e.g. `-Status`, `-Import -SourcePath <folder>`, `-Export`, `-Stop`, `-SelfTest`; the `.cmd` passes them on (tool local_commands).
- 13 Manifest: `Tools/Erzeuge-Manifest.ps1` creates and checks it; neither for this nor for the program is Python presupposed (tool local_updates).
- 14 Tests: `tests/Run-Tests.ps1` for Windows PowerShell 5.1 with simple check functions of its own or a supplied, fixed Pester version; no unknown Pester installation, no Python runtime on the target computer. Programs of the build environment are separate from it (tool local_tests).
- 15 Required files in addition to the core (SKILL.md, rule 7): `AUFTRAG.md` · `ABHAENGIGKEITEN.md` (Windows runtime and optional parts) · `PRUEFBERICHT.md` · `components.manifest.json`. A runtime archive does not exist in this toolset.
- Reason: Windows PowerShell 5.1 is present on every Windows computer; without Python the program stays able to run where nothing may be brought along.
- Pitfalls (expert knowledge, not evidenced, except BOM): Without BOM Windows PowerShell 5.1 reads umlauts in the script wrongly. `ConvertTo-Json` silently cuts off from depth 2 and turns a list with one element into a single object. `HttpListener` accepts only requests whose host matches the prefix; errors that HTTP.sys itself produces do not carry the own security headers.
- Test: start from a foreign working directory, with spaces and umlauts in the path, from a moved folder; checksums unchanged after unpacking; parser check of all scripts under 5.1.
- State: precedents in existing PowerShell programs for rules 3, 6, 8, 9, 11 and 13 (evidence); the tool as a whole is open until the first build after it. Rule 7 recommendation (unevidenced).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

PowerShell ist auf jedem Windows-Rechner schon da. Ein Werkzeug nach dieser Kapsel braucht deshalb nichts Zusätzliches
und startet über eine `.cmd`-Datei im Werkzeugordner.
