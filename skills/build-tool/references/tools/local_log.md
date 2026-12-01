formerly capsule lokal-log 0.4.0 (legacy-rules-repo tech-stack/kapseln/lokal-log.md at 6c432f5)

# tool local_log 0.4.0

The daily log of a local program, with redaction of secrets.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs log, redaction and error messages; the log stays on the computer.
APPLIES TO:   toolsets local_python and local_powershell.
NEEDS:        the core (SKILL.md)
```

### RULES
- 1 One day file `Logs/<program>_YYYYMMDD.log`, UTF-8 without BOM, one line per message with time (ISO), level, event and, where there is one, job ID; line breaks of a message become " | " in the same line.
- 2 Exactly one writer: All parts hand their messages to it (how, the runtime tool says).
- 3 Redact before writing the whole line including error details: known secrets literally (session token, access keys) and patterns (`Authorization`, `X-…-Token`, `"token":`, `ghp_…`, `github_pat_…`, credentials in addresses, `password=` and similar). The same holds for error answers: they name an understandable reason and an ID; the details stay redacted in the log.
- 4 Regular queries go into the log only on errors; every error of a job goes in.
- 5 No recording of the console and no unfiltered debugging as the default log. Contents of messages and lists of recipients do not go into the log across the board; if the program needs such a history, it is a data set of its own with its own rule for access and retention.
- 6 An error when writing the log never disappears silently (no empty `catch`); a log folder that cannot be written gives a visible message.
- 7 Separate from it stands the technical record for sending (tool storage_github); the daily log is never sent.
- Reason: The log is the first way to see an error on the target computer; it must reveal nothing.
- Test: an invented token in message, error details and header; the log file does not contain it · log folder that cannot be written.
- State: Python: rules 1–4 and 7 proven; rules 5 and 6 recommendation (unevidenced). PowerShell: open.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

Changed 2026-11-26 (order ops/mail/tech-stack/025, Tool_Master-050): removed the package-3 note ("not yet" in K4) in rule 7, because the tool storage_github now exists.

## BLOCK B – für Menschen

Das Werkzeug schreibt jeden Tag eine Logdatei auf deinem Rechner. Schlüssel und Passwörter werden vorher unkenntlich
gemacht, damit du die Datei gefahrlos weitergeben kannst.
