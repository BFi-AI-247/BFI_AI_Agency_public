formerly capsule daten-sqlite 0.4.0 (legacy-rules-repo tech-stack/kapseln/daten-sqlite.md at 6c432f5)

# tool local_python_sqlite 0.4.0

Data of a local program in SQLite: one writer, schema versions, imports that continue after an abort.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs SQLite as the data storage of a local program.
APPLIES TO:   toolset local_python, if the program has more data than JSON files carry (tool local_json).
NEEDS:        the core (SKILL.md) · tool local_commands · tool local_python_runtime
```

### RULES
- 1 SQLite through `sqlite3`: The writer sets `PRAGMA journal_mode=WAL`, `busy_timeout=5000` and `foreign_keys=ON`. Readers open with `?mode=ro` and never create a file.
- 2 Exactly one write thread with a limited queue (tool local_commands); routes read in parallel. An import is a job and runs in it from start to end.
- 3 Schema versions as files `NNN_beschreibung.sql`, in name order, one transaction per file with an entry in the table `schema_version`. Before a change of the schema a backup is made; the program does not read an unknown newer schema.
- 4 The status query runs without `PRAGMA integrity_check`; this check exists only on a button press. In idle time `PRAGMA wal_checkpoint(PASSIVE)` runs.
- 5 An import over many files sets one `SAVEPOINT` per file; an error then costs only this file. Commit happens only between two files, as soon as the running group is about 1 s old. The SHA-256 of a file stands in the same transaction as its rows; the import recognizes files already read by it and skips them. So a new run after an abort (stop, crash) continues where the last commit was; the end of a file is the safe boundary for a controlled stop (tool local_server). An abort on a button press is not provided by this tool (open).
- Reason: SQLite needs no service; one writer prevents lock conflicts.
- Pitfalls: A status query that executed `integrity_check` on every call answered with error 500 after 28 s (cause derived from the code).
- Test: real SQLite files in the temp folder; abort in the middle of the import and continuing.
- State: proven; backup before a schema change and safe boundary for the stop recommendation (unevidenced).
- Lesson: `integrity_check` ran on every status query (rule 4).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Für größere Datenmengen nimmt ein Python-Werkzeug SQLite, eine Datenbank in einer einzigen Datei. Ein abgebrochener
Import macht beim nächsten Mal dort weiter, wo er stand.
