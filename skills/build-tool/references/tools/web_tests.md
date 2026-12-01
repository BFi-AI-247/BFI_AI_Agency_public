formerly capsule web-tests 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-tests.md at 6c432f5)

# tool web_tests 0.4.0

Tests for web programs.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs local server, run-through in the browser, smoke test and check scripts.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md)
```

### RULES
- 1 `tests/lokal.sh <folder>` starts `php -S 127.0.0.1:<port>` with a private temp folder and dummies (AI, GitHub); `tests/e2e.py` clicks through the sequence in Chromium (Playwright) and stores pictures.
- 2 `tests/smoke.py` checks the built page: loads without console errors, core function works. The workflow runs it before every upload (tool web_deploy).
- 3 Check scripts for data and contents (word lists, card files, source lists) run before the build; an error stops the build.
- 4 For games and rules: a simulator plays random games and checks fixed rules; every run appends a line to a journal.
- Test: All three run without a network.
- State: proven (rules 1–3) · built (rule 4).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Vor jedem Hochladen läuft das Werkzeug lokal mit Testdaten und einmal im echten Browser durch.
