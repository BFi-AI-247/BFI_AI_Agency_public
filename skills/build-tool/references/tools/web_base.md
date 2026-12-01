formerly capsule web-aufbau 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-aufbau.md at 6c432f5)

# tool web_base 0.4.0

Structure of a web program: folder, version, settings file.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs folder, version and settings of a web program, so that every AI creates it the same way.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md)
```

### RULES
- 1 A program = one folder `<program>/` with `src/`, `server/`, `tools/`, `tests/`, `betrieb/`, `wissen/`, `log/` and README.md. What is not uploaded (templates, notes for the server) lies in a folder of its own and is marked in the README as "never uploaded".
- 2 The version stands in `src/VERSION` (e.g. 0.3.5) and is inserted into the interface at build.
- 3 Personal values (names of a group, colours, addresses) stand in a settings file, not in the code; so the code stays the same for the public version (tool base_publish).
- Reason: In every program every AI finds the same places.
- Test: The folder has all subfolders from rule 1; `src/VERSION` exists.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- Lesson: Fix the target device early (e.g. tablet with touch); the operation depends on it more than on the code.

## BLOCK B – für Menschen

Jedes Web-Werkzeug hat denselben Aufbau. Wer eines kennt, findet sich in allen zurecht.
