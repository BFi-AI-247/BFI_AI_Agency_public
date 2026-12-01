moved from SKILL.md 0.2.3 draft (K4 68e3857)

## Not yet in this version

- `count` is `open_mail()` in `skills/mail/scripts/agencylib.py` (one implementation for `mail open`, `start` and count;
  Secretary, post/tool_master/056 F1); `zaehlen.py` 0.4 stays a copy until the Go and imports the module afterwards. The
  runner's command for the count JSON after the Go is not fixed yet (`--zaehlung` reads the zaehlen.py format).
- Rule 5.4 (write areas) waits for `writes:` in K4 `agents/*.md` – these exist since 2026-11-24 (cc5ea85, not in force);
  plan.py does not read them yet.
- Estimates per size: not derived yet (spec 9); `--schaetzung <file>` takes values once Token_Planner or the run
  analysis provides them.
- ~~Place of the journal and its state in K4~~ – set: K4 `ops/queue/` (Rule_Keeper, 2faafc5, K-006); plan.py 0.2.1 fits.
