formerly recipe lokal-python 0.4.1 (legacy-rules-repo tech-stack/rezepte/lokal-python.md at 6c432f5)

# toolset local_python 0.4.1

A local program with Python 3.14 in the program folder and an interface in the browser.

## BLOCK A – order to the building AI

```text
PURPOSE:      You build a new local program in Python and do not decide the basics anew; they stand in the tools below.
              The goal is reached when the steps with their results are fulfilled and every deviation stands in
              ANNAHMEN.md.
STORAGE:      "Repo" in this toolset means the storage of the program. GitHub is recommended but not required;
              SharePoint, the project knowledge of the AI or a local folder work too. The choice is step 1 (core, rule 13:
              tool storage_base).
APPLIES TO:   a program on a Windows computer with an interface in the browser · checking whether an existing program
              follows this toolset.
DOES NOT APPLY TO: web programs on a web space (toolset web) · programs without Python (toolset local_powershell) · the
              domain logic (stands in the order).
PREREQUISITES: Windows 11 without administrator rights; nothing is installed on the computer; one user per computer;
              other users take the program over later. Build environment: Python 3.13 or 3.14 with pytest, Node.js,
              Chrome or Chromium, git.
TOOLS:        Required: the core (SKILL.md) · local_server · local_python_runtime · local_ui · local_commands · local_log ·
              local_updates · local_tests
              Optional, depending on the task: local_python_sqlite · local_json · local_sqlserver · local_exchange ·
              local_windows_secrets · storage_github · base_feedback · base_publish · local_python_sftp
              Read every named tool in full before you build.
```

### STEPS (in this order; every step has a checkable result)

1. Storage and order. Fix the storage (core, rule 13: tool storage_base). Have intent, order and limits written into the repo as a file. Choose the tools from the list above and write the choice into `ANNAHMEN.md`.
   *Result:* Storage, order and choice of tools stand in the repo.
2. Folder and port. Create the folder after the tools local_server and local_python_runtime; choose the port.
   *Result:* The port stands in `PORTS.md` of the repo and as default in the code.
3. Runtime and start after tool local_python_runtime. This is the first stop point: the human puts archive and start files by hand into an empty installation folder; a smallest package only prints the version.
   *Result:* The human reports from the target computer the output of the start test without error.
4. Server after the tools local_server and local_commands.
   *Result:* Tests for foreign host, foreign `Origin`, wrong session token, OPTIONS, wrong Content-Type and 409 when stopping during a job are green.
5. Interface after tool local_ui.
   *Result:* A click sequence in headless Chrome runs without error in the console.
6. Data and log after the chosen data tools and tool local_log.
   *Result:* A test writes an invented token into the log, and the log file does not contain it.
7. Distribution and access after tool local_updates; tool local_windows_secrets only if the program itself talks to a foreign service.
   *Result:* The check of the manifest reports equality; an installation from the manifest alone starts in an empty folder.
8. Trial on the target computer. The human installs, starts, stops and updates.
   *Result:* The human confirms start, stop and update; every tool stands as proven, built or open in the README or `ANNAHMEN.md`.
9. Required files after the core (SKILL.md, rule 7) and tool local_python_runtime.
   *Result:* README in the Two-Channel Format; the test report names per case expected, actual and environment.

```text
CHECK:        The results of steps 1 to 9 apply together.
FAIL-MODE:    per the core (SKILL.md), rule 11.
DO NOT:       Company data, secrets and personal data in repo, issues, logs or examples · install at run time or load from
              foreign sources · deviate silently from a tool.
DELIVERY:     per the core (SKILL.md), rule 12, plus the port.
REFERENCE:    references/tools/ of this skill · evidence per tool in a list that is not public.
MAINTENANCE:  see README of this folder.
Evidence: legacy-rules-repo tech-stack/belege/ (not public)
```

Changed 2026-11-26 (order ops/mail/tech-stack/024, Tool_Master-049): removed the tool arbeitsweise (list of optional tools, steps 1 and 9) and shortened the note on package 2/3 to the names still missing.

Changed 2026-11-26 (order ops/mail/tech-stack/025, Tool_Master-050): removed the package-3 note ("not yet" in K4) after the fence, because all tools and toolsets it named now exist.

Changed 2026-11-30 (order ops/mail/tech-stack/027, need 20261130-sec-39): added the optional tool local_python_sftp (fetching files from an SFTP server) to the list of optional tools; no step changed.

## BLOCK B – für Menschen

Dieses Rezept ist der bewährte Weg für kleine Werkzeuge auf dem eigenen Windows-Rechner: Python kommt im Werkzeugordner
mit, ein kleiner Webserver antwortet nur dem eigenen Rechner, die Oberfläche läuft im Browser. Gib dem Bau-Chat dieses
Rezept mit; er liest die Kapseln, die es nennt. Prüfen musst du nur die Proben am eigenen Rechner: Start, Stopp und
Aktualisierung.
