formerly capsule lokal-updates 0.4.0 (legacy-rules-repo tech-stack/kapseln/lokal-updates.md at 6c432f5)

# tool local_updates 0.4.0

Package, manifest, first installation and update of a local program, with backup and way back.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs how a program gets onto the computer and is updated, without a mixed or half state.
APPLIES TO:   toolsets local_python and local_powershell.
NEEDS:        the core (SKILL.md) · tool local_server; for the source through GitHub additionally tool local_windows_secrets (key)
TERMS:        Installation folder = the folder of the program on the target computer. Manifest = `components.manifest.json`.
              Update type mirror = the whole folder of a branch · update type manifest = the files from the manifest.
```

### RULES
- 1 Manifest: at the top `produkt`, `stand`, `erzeugt`, `hinweis` and `komponenten`; per component (e.g. `programm`, `laufzeit`, `doku`) a list `dateien`; per file `pfad` (relative to the program folder, with `/`) and `sha256`, optionally `nur_wenn_fehlt: true` (templates in `Config/`) or `nur_pruefen: true` (is never loaded, only compared). Not into the manifest: the manifest itself, `tests/`, `Tools/`, dot files, `Data/`, `Logs/`, `Backup/`.
- 2 A script in `Tools/` creates the manifest, with a check for equality, never the hand. The checksums apply to exactly the bytes that are delivered: in the repo over the version in the Git index (`git show :<path>`), not over the checked-out file; in a ZIP after the final encoding and the line endings. Files and manifest go into the same commit; after that the package does not change any more without new checksums.
- 3 Sources: a local package (ZIP with program folder and manifest) is the basic way; GitHub, SharePoint or a control panel are optional. Every way fixes an immutable state before loading. With GitHub: `GET /repos/{owner}/{repo}/branches/{branch}` delivers `commit.sha`; every file of the run comes from exactly this commit (`raw.githubusercontent.com/{owner}/{repo}/{sha}/…`, fallback contents API with `ref={sha}`), never through the branch name. A checksum shows equality, not trust; the source must be fixed.
- 4 Plan: Before every change show a plan per file: new, changed, same, keep, clear-out, warning. A plan applies once and for 1 h at most.
- 5 Sequence: check the product · stop the program in an orderly way, not during a job (tool local_server) · load or unpack all files into `Backup/<stamp>.neu/` and check them · back up the files to be replaced into `Backup/<stamp>/` · replace, note every action in a journal beforehand and on an error roll back in reverse order · start the program and wait until the expected version answers in the status. An abort during loading leaves everything as it was. Reject absolute paths, `..`, duplicate targets, links and, under Windows, colliding names; limit size and number of files.
- 6 `Config/` is created by the update only if it is missing. `Data/`, `Logs/` and `Backup/` it never touches. Only what stood in the old manifest and is missing in the new one is cleared out; the update type mirror deletes nothing (list and Git blob SHA per file from `GET /repos/{owner}/{repo}/git/trees/{sha}?recursive=1`). A new data format is backed up and transferred separately; a way back in the code is no way back of the data.
- 7 Self-update: Whoever updates (control panel or update script) processes its own file first. A control panel replaces it and restarts itself as a new process without a window; an update script ends after its renewal with the request to start it again. Never go on with a mixed state.
- 8 With a control panel: The program is entered following the instructions of the control panel (typically name, installation folder, port, source, update type); the access key for the updates is held by the control panel, not by the program. If the control panel cannot take the program in, you report that and until then build rule 9.
- 9 Without a control panel: A fetch script in PowerShell (`Hole-<Name>.ps1`) for the first installation – the human puts it into an empty installation folder and calls there `powershell -ExecutionPolicy Bypass -File .\Hole-<Name>.ps1`; it works like a mirror, keeps `Config/` and asks for the key hidden only for its own run (tool local_windows_secrets). In addition an update script `Update-<Name>.ps1` in the root of the program folder after the update type manifest (rules 4–7). It stores the applied manifest as `components.manifest.json` in the program folder; the next update clears out from it, without this copy it clears out nothing. It aborts as long as the program listens on its port or its lock is held (return 2); the human stops the program beforehand and starts it afterwards. Recommendation (unevidenced): For its duration it holds the lock itself with `kommandozeile: true`, so that no daily run starts in between.
- Reason: A fixed state prevents mixed or old files (addresses over the branch name can deliver old files cached for a while); backup and journal prevent a half update.
- Pitfalls: An updater that does not process its own file never renews itself and cannot bring a new runtime. Reporting "restarted" without waiting for an answer deceives. The short call `.\<script>.ps1` fails on the execution policy.
- Test: simulated source with disturbances (checksum wrong, file missing, abort, target locked, error when replacing) · installation from the manifest into an empty folder · a second "check" finds nothing to do · self-update · settings stay unchanged. Scripts for Windows the human checks on the target computer.
- State: control panel with backup, abort and self-update proven; update script without control panel proven (earlier version); manifest with generator proven (Python, PowerShell); local ZIP as basic way and size limits open.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- W1 Update way: one control panel for all programs (recommendation, if one exists) or an update script of its own per program (rule 9).
- Lesson: An updater did not process its own file and therefore did not renew itself (rule 7).
- Lesson: "Restarted" was reported without checking whether the program answers (rule 5).
- Lesson: The short call `.\<script>.ps1` failed on the execution policy (rule 9).
- Precaution, no lesson: Addresses over the branch name can deliver old files for a while (rule 3).

Changed 2026-11-26 (order ops/mail/tech-stack/025, Tool_Master-050): removed the package-3 note ("not yet" in K4) in NEEDS, because the tool local_windows_secrets now exists.

## BLOCK B – für Menschen

Ein Update zeigt dir erst, was sich ändert, sichert den alten Stand und nimmt ihn bei einem Fehler zurück. Deine
Einstellungen und Daten fasst es nicht an.
