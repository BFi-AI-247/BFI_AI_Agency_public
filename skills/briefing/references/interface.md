# briefing – interface of `scripts/brief.py` 0.1

Written 2026-11-26 by Briefing_Lauf_20261126-230808 (order `ops/queue/secretary/20261126-sec-10`). Maintainer: briefing.

```text
python3 -I skills/briefing/scripts/brief.py --agent <name> [--instance <ID>] [--repo <K4 clone>] [--old-repos <a>,<b>,…]
        [--format text|json] [--until "<YYYY-MM-DD HH:MM:SS>"] [--open-lines <N>]
```

Reads only. It writes no state file, no message, no mail root and does not pull; the clone is read as it is (the first
line after the head names its HEAD, so you see how old it is).

## Arguments

| Argument | Meaning |
|---|---|
| `--agent` | your agent name as in K4 `agents/README.md` (never derived from the ID). Unknown → exit 2. |
| `--instance` | optional. Your ID: your own `## Active` line gets `← you`; any other unended, not stale line gets `ANOTHER INSTANCE ACTIVE (rule 15)`. An ID that does not match the agent → exit 2. |
| `--repo` | the K4 clone (default: the clone that holds the script). |
| `--old-repos` | the clones of `Project_Repo` (the second mail root) and `legacy-rules-repo` (run log until the move); default `/work/archive_repo,/work/legacy-rules-repo,/work/Project_Repo`. In a wave's work folder pass them (start Gotcha 10). |
| `--format` | `text` (default) or `json` – the same facts; json also holds every free-form line in full. |
| `--until` | message time of the start statement. Open messages newer than this are listed apart, "proposals only" (start Gotcha 6). |
| `--open-lines` | show only the first N lines of the Open section (0 = all, default). |

## Where it reads

| Part | Source | Reused code |
|---|---|---|
| versions | K4 `AGENTS.md` (`Version:`), newest `K-NNN` of `CHANGELOG.md`, newest entry of `ops/lessons/<agent>.md` – exactly the numbers of the start sheet | `start.sources()` |
| own Active | `## Active` of `ops/state/<agent>.md`; line form of skill start; free-form lines listed apart; older than 24 hours = stale (rule 15) | `start.active_entries()`, `start.active_unparsed()` |
| active runs | K4 `ops/state/runner.md` `## Active` (unended lines) and the newest run log: K4 `ops/runs/runner/log/<YYYY-MM-DD>/<HHMM>.json`, until the move also `legacy-rules-repo` `secretary/council-run/log/` (newest by day and time; K4 wins a tie). Files with a suffix (`-vorher`, `-nach-1`, `-plan`, start orders) are not the log. A log is active when its `status` is `läuft`, or when it has no `ende` and no finished status; no end for more than 24 hours = stale | – |
| open mail | every inbox of every mail root (`L.mail_roots`: K4 and the work project repo): kind Auftrag, Anfrage, Befund that no message of a party closes – one answer map over all roots | `agencylib.read_messages`, `answered_map`, `kind`, `folder_owners`; same result as `mail open` and the runner's count (test `test_same_as_open_mail`) |
| open items | the section from `## Open…` up to the next `## ` heading of the own state file, as it stands | – |

An agent that has not moved yet (its state is the old role file) gets a note instead of Active and Open (read DIENST and OFFEN there).

## Output (text)

```text
briefing · <agent> · <ID> · <time> CET (measured)
clone      K4 <hash> <date> – read as it is, no pull …
versions   rules <v> · log K-NNN · lessons E-NNN
own active <n> open
  <line> ← you | · STALE … | · ANOTHER INSTANCE ACTIVE (rule 15)
runs       ACTIVE | none active – runner "## Active": <n> open · newest log: <path> <status>
  <runner line> · log: <run id> · <runner> · start … · end … · status …
    wave <w> · <agent> · <ID> · ended … | no end entry          (only while the log is active)
open mail  <total> in <k> of <n> inboxes · own inbox <folder>: <m>
  <folder> (<n>)  ← own
    <NNN> · <kind> · <sender> · <time> · <topic> · <path>
open items ## Open… (<n> lines of the own state file)
  <the section>
FAILED     <part>: <reason>                                      (only when a part could not be read)
```

JSON keys: `brief` (version), `agent`, `instance`, `time`, `clone`, `versions`, `own_active` (`entries`, `unparsed`, `note`),
`runs` (`runner_active`, `runner_unparsed`, `log`, `log_error`), `mail` (`own_inbox`, `inboxes_total`, `by_inbox`,
`after_until`), `open_section` (`heading`, `lines`, `note`), `failed`.

## Exit codes

0 done · 1 a part could not be read – the other parts are still printed and `FAILED` names the part · 2 wrong usage (unknown agent, ID does not match, bad `--until`, negative `--open-lines`; one JSON line `{"fehler": …}`).
