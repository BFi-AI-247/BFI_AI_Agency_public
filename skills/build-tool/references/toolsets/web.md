formerly recipe web 0.4.1 (legacy-rules-repo tech-stack/rezepte/web.md at 6c432f5)

# toolset web 0.4.1

A web program: interface in the browser, data in the browser or as files on a web space with PHP, build, test and delivery through GitHub.

## BLOCK A – order to the building AI

```text
PURPOSE:      You build a new web program the way the earlier ones were built. The goal is reached when the steps with
              their results are fulfilled and every deviation stands in ANNAHMEN.md.
STORAGE:      This toolset needs a GitHub repo with Actions, because delivery, backup and feedback run through it (tools
              web_deploy, web_backup, base_feedback). Without GitHub these tools are open; then tool storage_base applies.
APPLIES TO:   an AI that builds a new web program or brings an existing one in line with this toolset.
DOES NOT APPLY TO: programs on the own computer (toolsets local_python, local_powershell) · domain logic and contents (stand
              in the order) · research on the net: it is a capability of the environment of an agent; the program only gets
              its result.
PREREQUISITES: a web space with PHP and access by SFTP, outside the web directory a private folder · a GitHub repo with
              Actions (see STORAGE) · build environment with Python from 3.12 and Playwright (Chromium), PHP command line for
              local tests · server and access stand only in GitHub Secrets.
TOOLS:        Required: the core (SKILL.md) · web_base · web_ui · web_data · web_tests · web_deploy
              Optional, depending on the task: web_php (data in the private folder) · web_secrets · web_backup ·
              base_feedback · web_ai · web_feeds · web_schedule · base_publish
              Read every named tool in full before you build.
```

### STEPS (in this order; every step has a checkable result)

1. Read the order. Read the order and this toolset in full; create the folder after tool web_base; choose the tools.
   *Result:* README.md (Block A and B), `wissen/entscheidungen.md` with the decisions from the order and the choice of tools.
2. Choose the data way after tool web_data (W1).
   *Result:* The choice stands with its reason in `wissen/entscheidungen.md`.
3. Interface, data, server after the tools web_ui, web_data and web_php.
   *Result:* `bash tests/lokal.sh` starts the program with test data; the run-through in the browser (tool web_tests) ends with "OK".
4. Access and delivery after the tools web_secrets and web_deploy.
   *Result:* A push to the preview branch shows the program at the preview address with a yellow sign.
5. Backup after tool web_backup, if data lie in the private folder.
   *Result:* The first run creates the backup branch and writes a status file.
6. Feedback after tool base_feedback.
   *Result:* A click on "Rückmeldung" (feedback) in the preview creates an issue with the label of the program.
7. Approval. The human checks the preview and approves; then `main` goes live.
   *Result:* The human confirms the live address; every tool stands as proven, built or open in the README or `ANNAHMEN.md`.

```text
CHECK:        Every tool has a test; the steps have results.
FAIL-MODE:    per the core (SKILL.md), rule 11.
DO NOT:       Keys, passwords and personal data stand only in secrets, in the private folder or in the browser of the user ·
              a delivery never uploads data into the private folder except the access file · nothing goes live without
              preview and approval · foreign services are called only by the server.
DELIVERY:     README.md, workflow, tests and ANNAHMEN.md; plus the state of each tool. The delivery changes only the folder of
              the program and its workflows.
REFERENCE:    references/tools/ of this skill · Two-Channel Format 1.3 · evidence per tool in a list that is not public.
MAINTENANCE:  see README of this folder.
Evidence: legacy-rules-repo tech-stack/belege/ (not public)
```

Changed 2026-11-26 (order ops/mail/tech-stack/025, Tool_Master-050): removed the package-3 note ("not yet" in K4) after the fence, because the toolset local_powershell now exists.

## BLOCK B – für Menschen

Dieses Rezept beschreibt, wie die kleinen Web-Werkzeuge gebaut sind: eine Seite im Browser, die Daten entweder im
Browser des Nutzers oder als Dateien in einem geschützten Ordner auf dem gemieteten Webspace, Schlüssel nur in den
Geheimnissen von GitHub, und jede Änderung erst in einer Vorschau mit gelbem Schild. Ein Programm auf GitHub baut, testet
und lädt hoch; ein zweites sichert die Daten jede Nacht. Live geht erst, was ein Mensch freigibt.
