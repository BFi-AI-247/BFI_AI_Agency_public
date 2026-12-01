moved from SKILL.md 0.4.1 (K4 68e3857)

## Tests the script must pass

- ID ↔ agent: `ProjectAgentA_Lauf_20261125-130042` with `project-agent-a` passes; `Tool_Master_1` with `token-meter` → 2.
- Open mail: an Auftrag answered by a later message in another mailbox is not open; „Antwort auf: post/x/041, 042“ and
  „041–043“ close all named numbers (zaehlen.py 0.4 cases); a Befund without answer is open.
- Registration: chat while a run is active → 3; run while a chat is active → registered with the warning; entry older
  than 24 hours without sign-out → listed as stale, not blocking; `close` changes only the own line.
  The times of these entries are relative to the wall clock (one hour old for active, 25 hours for ended), not fixed
  dates; a chat entry older than 24 hours is reported as „stale, ended by the 24-hour rule“ and gives no „must not write“
  warning (`test_entry_older_than_24_hours_is_reported_as_ended`; build item S1).
- `--until`: a message one minute after the start statement is listed under "after start statement".
- Times are Europe/Berlin even when the container clock is UTC (`TZ=UTC` in the test environment).

## Open points

- The form of the `## Active` section in `ops/state/<name>.md` is set here and in start.py (F3, post/tool_master/056);
  `ops/state/README.md` does not name it yet – Secretary sends the hint to Rule_Keeper (056 F3). To be aligned before
  the Go.

## Build items

- S1 – the registration test does not depend on the date (source: finding and order ops/mail/tool-builder/007 item 2
  of Tool_Master_Lauf_20261126-124258: `test_register_and_rule_15` failed from 2026-11-26 10:00 on, because its fixed
  chat entry „since 2026-11-25 10:00:00 CET“ became older than 24 hours). The active chat entry gets a time one hour
  before now (Europe/Berlin, helper `since()` in `scripts/tests/test_start.py`); the assertion stays. New test
  `test_entry_older_than_24_hours_is_reported_as_ended` (25 hours old: stale note, no warning, a later chat is blocked only
  by the run). start.py unchanged (0.1.6). Built: Tool_Builder_Lauf_20261126-134346.
