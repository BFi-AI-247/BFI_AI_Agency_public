moved from SKILL.md 0.2.3 draft (K4 68e3857)

## Inputs

**Need (spec 4.1)** – one small file per need in `<journal>/<announcer>/`, written only by its announcer. Place: until the
Go `run-journal/` in legacy-rules-repo (folder per ID, e.g. `secretary_1/`); from the Go K4 `ops/queue/<agent>/`
(`ops/queue/secretary/`, `ops/queue/project-secretary/`; Rule_Keeper, K4 2faafc5, K-006, `ops/queue/README.md`); project the same
structure in Project_Repo. Announcers: Secretary_1, project_secretary; others only on the
operator's word. Agents never announce – they write messages, and the count turns them into mailbox needs.

```text
id: 20261125-ny-03            # date, announcer, running number – unique
von: project_secretary_1           # the folder is the agent part (project-secretary) or, before the Go, the ID itself (case-insensitive)
rolle: Project-Agent-A          # who shall run
was: Korrekturen Block 1 aus Test 6   # one sentence; details live in the message
nachrichten: post/project_agent_a/041   # the need points to the message, it does not replace it
needs: [20261125-ny-02]       # what must be delivered first (empty = nothing)
spur: project                    # project | council | privat
modell: opus high             # optional; otherwise the rule of thumb below
frist: 2026-11-26 vor Demo    # optional; YYYY-MM-DD first, then text (spec 0.3, F3); DD.MM. is still read, with a hint
groesse: mittel               # klein | mittel | groß
zurueckgezogen: ja            # only while the need is open; the announcer sets it in their own file
```

**State (spec 4.2)** – only the runner writes `<journal>/runner/stand.json` (K4: `ops/queue/runner/stand.json`, the default
of `plan.py --journal ops/queue`):
`{"bedarfe": {"<id>": {"status": "offen|geplant|fertig", "run": "AgencyRun-…", "welle": 1, "grund": "…"}}}`.
A need without an entry is open. At the end of every run – also on abort – the runner sets each planned need to
`fertig` or back to `offen` with a reason.

**Count (spec 4.3)** – the JSON of `count`. For each mailbox with fresh orders, requests or findings that no open need
lists in `nachrichten`, `plan` adds one need `postfach:<mailbox>` and shows the kind of every message (0.2, F1; switch off
findings with `--ohne-befunde`). Never for: regeln, the chat roles secretary, project_secretary, test_guide, idd_paket, roles
with Mistral or NYGPT, roles with their own scheduled run (integrity_keeper, projectc), verbrauch, mailboxes without a role
file, mailboxes with mail only from Integrity_Keeper. projectmate_doku is planned again (A5: Claude agent since R-025). The
list is `EXCLUDED_MAILBOXES` in plan.py. A need that the announcer names explicitly is planned even for an excluded
role, with a hint (A6).
