---
name: build-tool
description: Have a new program built or an existing one checked by the tech stack of the Agency – the core rules that hold for every program (this file), the toolset for the kind of program and the tools it names (references/). Use it whenever an AI builds a program in a folder of its own or checks one; the toolsets local_python, local_powershell and web name the tools, among them the optional SFTP tool local_python_sftp for a program that fetches files from an SFTP server.
maintainer: tech-stack           # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows; tech-stack writes references/, tool-master this file (operator 25.11.2026 21:06 „A, A, A“)
metadata:
  definition: "tool-master"
  version: "0.2, 2026-12-01 – names the SFTP tool local_python_sftp, state of packages 2 and 3 (operator order 01.12. 11:38, ops/mail/tool-master/170); 0.1, 2026-11-26 – package 1: core from docs/tech-stack/build-tool/core.md draft 0.1 (K4 87fa599); history: CHANGELOG.md"
---

# build-tool

A program that an AI builds answers the same questions every time – where it may write, where settings and secrets go, how
its version counts, what it must deliver. This skill answers them once: the core below holds for every program, a toolset
names the tools for one kind of program, and each tool applies in full. What stays your own to see: the state you report
for each tool – proven, built and open are not mixed (rule 10); a delivery that says proven without the human on the target
system gives the operator a program he believes has run.

What to load: this file in full, then the toolset of step 1 and every tool it names, each in full (`references/toolsets/`,
`references/tools/`). No scripts; the text of the core is tech-stack's translation (draft K4 `docs/tech-stack/build-tool/core.md`,
87fa599), taken over word for word below.

## Core

### Terms

The English words below are used in all ten files of package 1 (nine files in `references/` and this draft). One English word per German term; file names, folder names inside a program and contract names stay as they are.

```text
TERMS:        Repo = the storage of the program: code, order, required files, contracts. It need not be a GitHub repo;
              rule 13 (tool storage_base) governs the choice. Where these tools write "repo", the chosen storage is meant.
              Program = a program with its own folder (German Werkzeug). Toolset = list of the tools for one kind of
              program, with steps (German Rezept). Tool = one file under references/tools/ that governs one task completely;
              it always applies in full (German Kapsel).
              Target system = where the program runs (Windows computer or web space). Build environment = the
              environment of the building AI, mostly Linux, without Windows and often without network.
              Company data = cash register, price, rate, stock, quantity, turnover, store and personal data as well as
              real server, database, mailbox and recipient names. Personal data = names, results, photos and texts of
              the users. Secrets = access keys, passwords, session tokens.
              State: proven = has run on the target system with the human · built = tested only in the build
              environment · open = not built anywhere yet. "Recommendation (unevidenced)" = no precedent yet; follow it
              like a rule.
              Placeholders: <program> = folder name in lower case (e.g. muster) · <Name> = the same name with a
              capital first letter (Muster) · <port> = port of the program.
```

Words of package 1, one English word per German term (the list is binding for all files of the package):

```text
German                          English
Werkzeug                        program (the built thing; the operator has not yet named it, ops/mail/tech-stack/013)
Kapsel                          tool (a file under references/tools/)
Rezept                          toolset (a file under references/toolsets/)
Ablage                          storage
Repo                            repo
Zielsystem, Zielrechner         target system, target computer
Bauumgebung                     build environment
bauende KI                      building AI
Firmendaten                     company data
persönliche Daten               personal data
Geheimnisse                     secrets
erprobt                         proven
gebaut                          built
offen                           open
Empfehlung (unbelegt)           recommendation (unevidenced)
Beleg, Belege                   evidence
Vorbild                         precedent
Stand (line, state)             State
Lehre, Lehren                   Lesson, Lessons
Grund                           Reason
Fallen                          Pitfalls
Wahl, WAHL                      choice, CHOICES
Regel, REGELN                   rule, RULES
Pflichtdateien                  required files
Pflicht, wahlweise              required, optional
Einstellungen, Einstellungsdatei settings, settings file
Auftrag (the commission)        order
Auftrag (long work in server)   job
Lieferung                       delivery
Prüfbericht                     test report
Sperrpunkt                      stop point
Steuerpult                      control panel
Sitzungstoken                   session token
Sperre                          lock
Schreiber                       writer
Rückgabecode, Rückgabe          return code, return
Manifest, Update-Art            manifest, update type
Rückweg                         way back
Attrappe                        dummy
Mensch                          the human
pflegende Rolle                 maintaining role (README TERMS: the role that leads this folder; which one is named in the
                                role file of the project; if there is none, the human who is responsible for it)
```

Names that stay as they are (file and folder names, and names of a contract between programs): `ANNAHMEN.md`, `ARCHITEKTUR.md`, `EINSCHRAENKUNGEN.md`, `PORTS.md`, `LAUFZEIT.md`, `PRUEFBERICHT.md`, `README.md`, `Config/`, `Data/`, `Logs/`, `Backup/`, `Web/`, `Tools/`, `tests/`, `Sql/`, `laufzeit/`, `components.manifest.json` with its keys `produkt`, `stand`, `erzeugt`, `hinweis`, `komponenten`, `dateien`, `pfad`, `sha256`, `nur_wenn_fehlt`, `nur_pruefen`, the fields `produkt`, `version`, `build`, `pid`, `port`, `state_key`, `sitzungstoken`, `kommandozeile` of `GET /api/status` and of `instance.json`, the marker `{{SITZUNGSTOKEN}}`, the file names `Hole-<Name>.ps1` and `Update-<Name>.ps1`, and the folder name `belege/` (legacy-rules-repo tech-stack/belege/, not public).

### Rules

Rules 1 to 12 of the capsule kern 0.5.0. Rule 13 is the tool `storage_base`.

- 1 Tools: The toolset names the tools that apply. A tool applies in full; "optional" means the program builds it only if it has the task, and then in full. Whoever does not follow a rule writes that in `ANNAHMEN.md` with tool and number, never silently. References in tools and orders always name a whole tool.
- 2 One program = one folder. The building AI writes only there (and in the workflows of the program) and checks before every commit with `git status` that nothing else is in it.
- 3 Company data, personal data and secrets are never in the repo, in issues, logs, examples or chats; only invented values stand there. From existing code take only cleaned technical patterns, because it too can contain such values. The order may demand real values – then only in the settings on the target system.
- 4 Paths, addresses and personal values stand in a settings file, never in the code. Relative paths refer to the program folder; other users can have other paths.
- 5 At run time nothing is installed and nothing is loaded from foreign sources (no CDN files, foreign fonts, telemetry). Every delivered dependency stands with version, origin, licence and checksum in the required files. "Without installation" does not mean "without prerequisites"; the prerequisites are named by the README.
- 6 Version: starts at 0.1.0; the third digit counts fixes, the second new functions; every change raises one of the two. It stands in exactly one place in the code (where, the runtime tool says) and in the heading of the README. Versions of formats and contracts count separately.
- 7 Required files of every program: `README.md` in the Two-Channel Format (version 1.3, template `readme-vorlage.md` from `zwei-kanal-format/` in public-mirror-repo): Block A for the AI, Block B for humans; Block A must be executable on its own · `ANNAHMEN.md`: every decision with ID, occasion, solution, consequence and test state; no silent decisions · `ARCHITEKTUR.md` · `EINSCHRAENKUNGEN.md` · `tests/`. Further required files are named by the toolset.
- 8 Build the riskiest package first. Only when the human sees it on the target system (stop point) does the build go on.
- 9 Every change in behaviour gets a test that fails without it. The test folder is called `tests/`, always in lower case.
- 10 State honestly: proven, built and open are not mixed; "precedent exists" is no state, "statically checked" closes nothing. Without a target system you do not report a successful run but deliver the test steps for the human. "Proven" applies to the named version and environment.
- 11 FAIL-MODE: If a rule is "open", decide yourself, write it in `ANNAHMEN.md` and name it in the delivery. If a rule does not work on the target system, build the next best solution, write it in `ANNAHMEN.md` and report the finding to the role that maintains this tool. If a rule does not fit the order, the order applies; you report that place likewise.
- 12 Delivery: list of the tools with the state of each tool · deviations with ID from `ANNAHMEN.md` · results of the steps of the toolset · files that run only on the target system as "unchecked on the target system" until the human has seen them · every place where a tool was not enough, with quote.
- Reason: Every program otherwise answered these questions anew, and the same errors happened more than once.
- Lessons: The version stayed unchanged after a package (rule 6). `Tests/` and `tests/` are the same folder under Windows (rule 9).
- State: proven.

### Evidence

Rule 2 of the capsule arbeitsweise 0.4.0 (the capsule itself is dropped in K4, analysis 2.1).

- 2 Evidence: Every rule of a tool and every acceptance has evidence with file, line and commit of the precedent. Evidence that carries internal names stands in a file of its own that is not public.

### Steps

Steps 1 to 4 of README 0.4.1. Step 1 or 2, depending on the case; step 3 if something stands out; step 4 only for the maintaining role.

1. Have a new program built. Choose the toolset: `references/toolsets/local_python.md` for a program on the own computer with Python, `references/toolsets/local_powershell.md` for one with only Windows built-in means (optionally with Outlook), `references/toolsets/web.md` for a web program. Each toolset lists its optional tools, e.g. `references/tools/local_python_sftp.md` in local_python for a program that fetches files from an SFTP server (download only; read its Gotcha for the interim `ssh-rsa`). Give the building AI the toolset, the folder `references/tools/` and the order, nothing else from this folder.
   Result: The build names the toolset and the chosen tools and begins with the first step of the toolset.
2. Have an existing program checked. Give a checking AI the fitting toolset, `references/tools/` and the program.
   Result: The check names per tool whether the program follows it.
3. Report findings. An error in the program goes to the AI that builds it, or as an issue to its repo. Only a rule that is not enough or does not fit the target system goes to the maintaining role: a human tells it in the chat, an AI writes a message into its inbox. Name tool and number of the rule (e.g. tool local_server, rule 5) and what happened. Until the answer the valid version applies; the deviation stands in the `ANNAHMEN.md` of the program.
   Result: The finding lies with the maintaining role. It answers with a new version of the tool or with a refusal with the reason.
4. Maintain. Every tool has its own version (third digit correction, second new rule); a toolset names only tools. A new capability becomes a new tool with purpose, prerequisites, input and output, effect to the outside, error path, test and origin; it gets a higher state only after a check. References always name a whole tool, never a part of another document. Every new rule needs evidence in `belege/` (legacy-rules-repo tech-stack/belege/, not public) in the same commit.
   Result: Tool, toolset and evidence fit together; the version is raised.

## Gotchas

### Gotcha 1 – Rule 7 names the old place of the README template.
The core translates kern 0.5.0 as it stood on 2026-11-20: „version 1.3, template `readme-vorlage.md` from `zwei-kanal-format/` in
public-mirror-repo“. In K4 the template is skill `two-channel`, `references/template-guide.md`, format 1.4 (renamed from
`readme-vorlage.md`, `skills/two-channel/references/README.md`). Use that; the public 1.3 stays until the operator approves a new
public text. Source: delivery ops/mail/tool-master/133, moved place M1.

### Gotcha 2 – Step 1 says „nothing else from this folder“ – this file is read too.
Step 1 comes from the README of the old folder, where the core was a tool of its own. Here the core is this file: give the
building AI this skill's `SKILL.md`, the toolset, the tools it names and the order. Source: ops/mail/tool-master/133, finding F2
and question Q2 (tech-stack's recommended wording).

### Gotcha 3 – The tool arbeitsweise is gone, the toolset still names it.
`references/toolsets/local_python.md` names arbeitsweise in its TOOLS list and in steps 1 and 9 (a role with an ID, a review by a
second AI). There is no such file in K4: its rule 2 is the section Evidence above, the rest was dropped (analysis K4
`docs/tool-master/tech-stack/analyse.md` 2.1). It was optional: leave those parts out and say so in `ANNAHMEN.md` (rule 1). The
toolset's wording follows with package 2. Source: ops/mail/tool-master/133, M5 and Q3.

### Gotcha 4 – Packages 2 and 3 are in K4 since 26.11. (settled in 0.2; text of 0.1 in CHANGELOG.md).
The toolsets web and local_powershell and the optional tools of the toolsets lie in `references/` under their new names
(package 2: 409fe26, f1dd2e1; package 3: c44187e, a59357b; deliveries ops/mail/tool-master/141 and 145). A build that needs one
reads it there, not in legacy-rules-repo `tech-stack/`. Source: ops/mail/secretary/242 (finding of Tech_Stack_3), checked against
`references/` on 2026-12-01.

### Gotcha 5 – „program“ is a provisional word.
The operator has not named the thing that is built (chat IDD_Paket_1, 20.11.2026 06:53, Nachrichtenzeit, nicht gemessen;
übernommen aus ops/mail/tech-stack/013: „Programme könnten nur ein mögliches Ergebnis sein.“). „Tool“ is taken by the files in `references/tools/`, so the core and the references say „program“. If he names it, it is
one replace in this file and in `references/`. Source: ops/mail/tool-master/133, F1 and Q1.

### Gotcha 6 – A toolset is checked only for the cases a test task touched.
In the blind tests of the German versions every new test task touched areas no task had touched before and found new real gaps
there (6 · 3 · 3 · 1 · 9 · 12; legacy-rules-repo `tech-stack/blindtest/README.md` lines 23–25). The English text of package 1 is a
translation and was not blind-tested: „ungeprüft (Blindtest offen)“. A gap you find is a finding for tech-stack (step 3). Source:
ops/mail/tool-master/133, deviation 4; analysis 2.5 item 15.

### Gotcha 7 – The SFTP tool is optional, and its interim for `ssh-rsa` is a Gotcha in the tool.
`references/tools/local_python_sftp.md` is reached only through the list of optional tools of the toolset local_python; a building
AI that does not choose it never reads it. Choose it whenever the program itself fetches files from an SFTP server, and read it in
full: rule 5 and its Gotcha say how the interim for a server that offers only `ssh-rsa` is built (a private-attribute subclass of
the library, to be rechecked at every version change of paramiko), rule 4 demands a pinned host-key fingerprint. State of the tool
at 0.2.1: built and tested against a substitute server, unchecked against a real provider server; not blind-tested (Gotcha 6).
Source: operator 01.12.2026 11:38 and 10:14 (K4 ops/state/tech-stack-decisions.md), tool sheet 0.2.1 (K4 a1e276e).

## More

- `references/toolsets/` – the toolsets: `local_python` (a program on the own computer with Python), `local_powershell` (Windows built-in means), `web` (web space)
- `references/tools/` – `storage_base` (kern rule 13) and the tools of packages 1 to 3 and of tech-stack's later sheets (`local_*`, `base_*`, `web_*`, `storage_github`),
  among them `local_python_sftp` (SFTP pull, optional in local_python); each names its source or its history in its head
- `CHANGELOG.md` – versions, who wrote what on which order, open points
- K4 `docs/tool-master/tech-stack/analyse.md` – the concept: layout, name table 2.2, packages 1 to 4
- legacy-rules-repo `tech-stack/belege/` – the evidence (not public, not in K4)
