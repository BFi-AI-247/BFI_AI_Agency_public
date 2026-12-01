formerly recipe lokal-powershell 0.4.1 (legacy-rules-repo tech-stack/rezepte/lokal-powershell.md at 6c432f5)

# toolset local_powershell 0.4.1

A local program in Windows PowerShell 5.1, without Python, with an interface in the browser; optionally with Outlook.

## BLOCK A – order to the building AI

```text
PURPOSE:      You build a new local program in Windows PowerShell 5.1 and do not decide the basics anew;
              they stand in the tools below. The goal is reached when the steps with their results are fulfilled and every
              deviation stands in ANNAHMEN.md.
STORAGE:      "Repo" in this toolset means the storage of the program. GitHub is recommended but not required;
              SharePoint, the project knowledge of the AI or a local folder work too. The choice is step 1 (tool storage_base).
APPLIES TO:   a program on a Windows computer on which nothing may be brought along that Windows itself does not
              contain · checking whether an existing PowerShell program follows this toolset.
DOES NOT APPLY TO: programs with a database or large amounts of data (toolset local_python) · web programs (toolset web) · the
              domain logic (stands in the order).
PREREQUISITES: Windows 10 or 11 with Windows PowerShell 5.1, without administrator rights; nothing is installed.
              For tool local_powershell_outlook: classic Outlook with a profile. Build environment without Windows: static
              check, the human checks the execution.
TOOLS:        Required: the core (SKILL.md) · local_server · local_powershell_runtime · local_ui · local_commands · local_log ·
              local_json · local_updates · local_tests
              Optional, depending on the task: local_powershell_outlook · local_sqlserver · local_exchange ·
              local_windows_secrets · storage_github · base_feedback · base_publish
              Read every named tool in full before you build.
```

### STEPS (in this order; every step has a checkable result)

1. Storage and order. Fix the storage (tool storage_base). Write need, wanted result and limits into `AUFTRAG.md`; choose the tools and write the choice
   into `ANNAHMEN.md`. Missing details stand there as open points.
   *Result:* Storage, `AUFTRAG.md` and choice of tools stand in the repo.
2. Target environment and riskiest part. A small pre-test checks version, edition, 64 bit and language mode
   (tool local_powershell_runtime), the start of the server without administrator rights and – with tool local_powershell_outlook – the
   reachability of Outlook. This is the first stop point.
   *Result:* The human reports the output of the pre-test from the target computer.
3. Folder and port after the tools local_server and local_powershell_runtime.
   *Result:* The port stands in `PORTS.md` of the repo and as default in `App/Version.psd1` or the template of the
   settings.
4. Start, server and protection after tool local_server, first with invented data.
   *Result:* Tests for foreign host, foreign `Origin`, wrong token, OPTIONS, wrong Content-Type, too large body
   and 409 when stopping during a job are described and, where Windows is there, green.
5. Interface, data and jobs after the tools local_ui, local_json, local_commands and local_log; then
   the chosen tools (e.g. local_powershell_outlook).
   *Result:* A run from start to result works; an invented token stands in no output file.
6. Package and update after tool local_updates.
   *Result:* `Tools/Erzeuge-Manifest.ps1` reports equality; an installation from the ZIP into an empty folder
   starts.
7. Required files and acceptance after the core (SKILL.md) and the tools local_powershell_runtime and local_tests.
   *Result:* `PRUEFBERICHT.md` names per case expected, actual and environment; Block A of the README can be executed without Block B.

### FURTHER CAPABILITIES (still without a tool)
- Reading Excel files: only with a supplied, checked library (version, licence, limits in
  `ABHAENGIGKEITEN.md`), never from the net, never with macros.
- Choosing files: through the file picker of the browser; a path on the computer does not come along that way. A choice on
  the server is a capability of its own with a path check.
- PDF and text recognition: none; if a program needs them, that is a new tool.
- New capabilities become a tool following the README of this folder (maintenance).

```text
CHECK:        The results of steps 1 to 7 apply together. Without Windows: static results and
              test steps, no reported execution.
FAIL-MODE:    per the core (SKILL.md), rule 11.
DO NOT:       Company data, real recipients and mailboxes, secrets in repo, examples or log · load modules at run
              time · end processes by name · send mails without an order · deviate silently from a tool.
DELIVERY:     per the core (SKILL.md), rule 12, plus port and ZIP with manifest.
REFERENCE:    references/tools/ of this skill · evidence per tool in a list that is not public.
MAINTENANCE:  see README of this folder.
Evidence: legacy-rules-repo tech-stack/belege/ (not public)
```

## BLOCK B – für Menschen

Dieses Rezept ist für Rechner gedacht, auf die man nichts mitbringen darf: PowerShell ist auf jedem Windows schon da.
Das Werkzeug läuft wie die Python-Werkzeuge im Browser und nach demselben Vertrag, kann aber zusätzlich Mail-Entwürfe in
Outlook anlegen. Senden tust du immer selbst.
