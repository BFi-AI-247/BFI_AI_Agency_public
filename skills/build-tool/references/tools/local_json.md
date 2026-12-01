formerly capsule daten-json 0.4.0 (legacy-rules-repo tech-stack/kapseln/daten-json.md at 6c432f5)

# tool local_json 0.4.0

Data of a local program as JSON files: replace safely, append histories, detect simultaneous changes.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs JSON files as data storage for manageable stocks.
APPLIES TO:   toolsets local_python and local_powershell (there the default).
NEEDS:        the core (SKILL.md) · tool local_commands
```

### RULES
- 1 JSON files for manageable stocks, UTF-8 without BOM; histories as JSON lines (`.jsonl`), append only. Every record carries a format ID, the version of the schema and a revision.
- 2 All changes go through one writer; reading, changing and writing of the same file stand under a lock. A simultaneous change with an outdated revision is rejected (409).
- 3 Replacing: Write the new version completely into a clearly named `.tmp` in the same folder, close and check it, then replace the old one atomically (how, the runtime tool says); for the first creation rename without overwriting. On an error the old version stays valid.
- 4 Several files do not become one unit by renaming one after the other. If they belong together, write them into a new, complete generation folder with manifest and checksums and release it only through an atomically replaced pointer; readers take only released generations. Or a single snapshot holds everything that is changed together.
- 5 Imports: Before the import a SHA-256 of the input, together with kind of import and version of the reader; this ID stands in the same snapshot as the data. A repetition returns the existing state; a new version of the reader is a deliberate reprocessing. The order names domain keys.
- 6 Faulty files and records get a traceable error status. A change of the schema needs backup, check and way back; an unknown newer format is never interpreted silently. Raw data, current state, history and exports for humans lie apart.
- Reason: Files need no service and can be checked by hand; atomic replacing never leaves a half file behind.
- Pitfalls: Under Windows replacing fails if another thread has the file open at that moment. A shared `.tmp` for several writers loses entries.
- Test: abort before and after replacing · locked file · two writers · broken JSON · repetition of an import · change of the schema; the file operations are actually checked under Windows.
- State: rules 1–3 built (Python); rules 4–6 recommendation (unevidenced); PowerShell open.
- Lesson: A file was read, changed and replaced without a lock, with a shared `.tmp`; entries can get lost, and replacing fails under Windows (rules 2, 3).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Kleinere Datenbestände liegen als lesbare Dateien im Werkzeugordner. Eine neue Fassung ersetzt die alte erst, wenn sie
vollständig geschrieben ist.
