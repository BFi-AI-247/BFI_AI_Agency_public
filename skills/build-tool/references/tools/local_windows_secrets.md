formerly capsule windows-zugang 0.4.0 (legacy-rules-repo tech-stack/kapseln/windows-zugang.md at 6c432f5)

# tool local_windows_secrets 0.4.0

Access keys (e.g. for GitHub) in the Windows Credential Manager. Optional.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs where a local program stores access keys and how it never gives them away.
APPLIES TO:   toolsets local_python and local_powershell, if the program itself talks to a foreign service.
NEEDS:        the core (SKILL.md) · tool local_server
```

### RULES
- 1 Store the key in the Windows Credential Manager: `advapi32` with `CredWriteW`, `CredReadW` and `CredDeleteW`, type generic, persistence local (only this user on this computer), target `<Name>/GitHub`, content as UTF-16LE. Overwrite the buffer with zeros after writing. The access is a separate, encapsulated part of the program (how, the runtime tool says).
- 2 Fallback: the environment variable `GITHUB_TOKEN`. It holds only in the window in which it was set. A key with write right has a target of its own (e.g. `<Name>/GitHub-Protokolle`) and no fallback.
- 3 Storing: The human pastes the key in the interface into a field "Zugang zu GitHub" (access to GitHub) and clicks "In Windows speichern" (save in Windows) (`POST /api/zugang/token`); deleting goes through `POST /api/zugang/loeschen`. After that the interface shows only "present yes/no" and the source, never the key. A key with a target of its own has a field of its own and routes of its own (e.g. `POST /api/protokolle/token` and `POST /api/protokolle/token/loeschen`). A program builds only the fields whose keys it needs.
- 4 A key never stands in a file, an answer, a log, a chat or on the command line. A script asks for it hidden (`Read-Host -AsSecureString`), does not store it, has no parameter for it and empties its variables at the end.
- Reason: Windows PowerShell 5.1 writes every typed command line in plain text into a history file. An environment variable is not seen by a start with a double click.
- Test: In the build environment a test checks the size of the structures for x64; on the target computer the human searches the installation folder for the key (0 hits).
- State: Python proven · PowerShell open (no precedent).
- Lesson: A script took the access key as a parameter; PowerShell 5.1 stored it in the history (rule 4).
- Lesson: An installation ran with 404 because the key was missing in the console window (rules 1, 2).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Den Schlüssel gibst du einmal in der Oberfläche ein; Windows verwahrt ihn für dein Konto. Danach steht er nirgends im
Klartext.
