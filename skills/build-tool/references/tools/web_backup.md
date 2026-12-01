formerly capsule web-sicherung 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-sicherung.md at 6c432f5)

# tool web_backup 0.4.0

Daily backup of the data in the private folder.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs the nightly backup into a branch of its own and the restore.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_data
```

### RULES
- 1 If data lie in the private folder, a workflow fetches them daily by SFTP and stores them in the orphan branch `<program>-sicherung` of the same private repo (photos and large files only if the order says so).
- 2 Before storing, the workflow checks the file (readable JSON, expected fields). Then it writes a status file into the private folder; the interface shows the state of the last backup.
- 3 Restore: upload the file from the branch into the private folder. That stands in the README.
- Reason: The web space is the only storage of the data.
- Test: the first run creates the branch; a second run without a change creates no new commit.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Ein Programm auf GitHub holt die Daten jede Nacht und legt sie geprüft in einem eigenen Branch ab.
