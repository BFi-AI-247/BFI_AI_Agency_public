formerly capsule web-daten 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-daten.md at 6c432f5)

# tool web_data 0.4.0

Data of a web program: in the browser or in the private folder.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs where and how a web program keeps data, without a database.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_base
```

### RULES
- 1 Two ways (W1): in the browser or in the private folder on the server.
- 2 In the browser: `localStorage` with a prefix per program (the preview with a prefix of its own) for small states, IndexedDB for documents. Every access stands in `try/catch`. The user can save everything as a file and load it again; for a change of device there is a transfer code without a server.
- 3 On the server: JSON files in the private folder. Write under a lock (`flock`), first into a `.tmp`, then `rename`. A journal as `.jsonl`, one line per change, append only. Deleting means trash, restorable.
- 4 A delivery (workflow after tool web_deploy) never uploads data into the private folder, except the access file (tool web_secrets); it never overwrites existing data. Restoring from the backup (tool web_backup) is a step of its own that a human triggers.
- 6 Every saving counts a state (`stand` + 1). If two people change at the same time, the last one wins; the journal shows both. Recommendation (unevidenced): The interface sends the state it has read; if it differs, the server answers with 409 and the interface reloads.
- 5 A new format goes on reading old data. You never change the order of a list that something hangs on (e.g. a daily plan); you replace at the same place or append at the end.
- Reason: No database server; files can be backed up and checked by hand.
- Pitfalls: Two simultaneous saves without a lock delete one of them.
- Test: two simultaneous writes in the local test; loading an old file from `tests/attrappe/`.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- W1 Data in the browser (no server, no account, backup by the user) or in the private folder (several users share data, backup after tool web_backup). Recommendation: in the browser, if only one person needs the data.
- Lesson: The order of a solution list is the daily plan; re-sorting would have changed all earlier days (rule 5).
- Lesson: A new import never overwrites what someone has edited in the editor; edited contents become a version of their own.

## BLOCK B – für Menschen

Daten bleiben beim Nutzer im Browser oder in einem geschützten Ordner auf dem Webspace, nie im Repo.
