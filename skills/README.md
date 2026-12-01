# skills/

One folder per skill: `skills/<name>/` with `SKILL.md` (front matter, instructions, section **Gotchas**), and optionally
`scripts/` and `references/`. Language: English.

**Writers** (one writer per file): `SKILL.md` including Gotchas → tool-master. `scripts/` and `references/` → the agent
that maintains the skill, named in the front matter of `SKILL.md` (`maintainer:`).
`CHANGELOG.md` of a skill → tool-master (K4 `CLAUDE.md` table since 3d28190).

A lesson about a skill goes as a message to tool-master and ends up in that skill's Gotchas (skill `lessons`).

Whether Claude Code loads skills from here or needs a link from `.claude/skills/` is being tested by tool-master in the
pilot skill (agency-push); until then nothing is placed in `.claude/`.

## Blueprint – one reader per file (since 2026-11-26)

Proposed by idd-paket (K4 `docs/idd-paket/skill-blueprint.md` 0.1, finding ops/mail/tool-master/101), tried on `start` 0.5, then
`sign` 0.5 and `mail` 0.4 (run AgencyRun-20261126-0901), and applied to the other six skills in run AgencyRun-20261126-1233
(`install` 0.3, `council-run` 0.3, `run-cost` 0.3, `handover` 0.2, `lessons` 0.2, `two-channel` 0.3); `agency-docs` 0.1 was
written in this form. Draft of this section: K4 `docs/tool-master/entwuerfe/skills-README.md`.

```text
skills/<name>/
  SKILL.md        for the agent that uses the skill: purpose (one paragraph, with the one fact that stays your own to
                  see after the script has run), Procedure, Call (with exit codes in one line), Gotchas that hold today, More
  references/
    interface.md  every argument, where the script reads and writes, the output in full – to look up    (maintainer)
    build.md      what the script must do, tests, open points – for the builder                         (maintainer)
  scripts/        code and tests                                                                         (maintainer)
  CHANGELOG.md    versions: when, who, which order; script state; settled Gotchas and open points        (tool-master)
```

- `SKILL.md` about 120 lines at most; front matter values one line each; `maintainer:` stays a top-level key (`checks/maintainers.py`
  reads it there – a chosen deviation from agentskills.io, which puts own keys under `metadata`).
- Gotchas are headings `### Gotcha N – Title.` with the text below (skill `agency-docs`, F2) and keep their numbers (other files
  point to „start Gotcha 20“). A settled Gotcha keeps its heading and one stub line in `SKILL.md`; its text moves to `CHANGELOG.md`.
- Nothing is deleted (rule 6): rebuilding moves text word for word into another file of the same folder, and the target names
  the commit it came from.
- Load `references/` and `CHANGELOG.md` only when you need them; reading a skill means reading its `SKILL.md` in full.
- How a split is done: the maintainer moves the named line ranges word for word into `references/` (line 1 „moved from SKILL.md
  `<version>` (K4 `<commit>`)“) and commits that alone; then tool-master writes `SKILL.md` and `CHANGELOG.md`. Check that nothing is
  lost with integrity-keeper's `text_moved.py` (annex of ops/mail/tool-master/112) against the old `SKILL.md`; a skill without
  `scripts/` keeps no `references/` of its own, and its moved text goes to `CHANGELOG.md`.
- The guide of 120 lines may be exceeded when the user needs the text: `mail` keeps the message format (175 lines), `council-run`
  its 22 Gotchas (168 lines), `handover` its three procedures (124 lines).

## Skill with a tests/ folder of its own

`repo-sync`: `SKILL.md` and `CHANGELOG.md` by tool-master (0.1, 2026-11-30), script, `tests/` and `references/` by its maintainer, the agent
`repo-sync` (script planned, M3 of `ops/mail/secretary/225`). The blueprint above puts tests under `scripts/`; the order of the agent
(`ops/mail/role-master/090`) puts them in `skills/repo-sync/tests/`, and `agents/repo-sync.md` `writes:` follows that. For this skill the folder
`tests/` is used; a skill without a `tests/` folder keeps its tests under `scripts/`.

## Skills of the public package

`public-package` and `experience-report` (SKILL.md and CHANGELOG.md 0.1 by tool-master, 2026-12-01; scripts, tests and `references/` by their maintainer,
the agent `tool-builder`; the tests lie under `scripts/tests/`, as in the blueprint). `public-package` builds the public version of the Agency from a commit
and stays in the private repo (the build leaves this folder out); `experience-report` is the way back for people who use the public version and goes into
the public tree. The folder `scripts/` of both holds `blocklist_scan.py` twice, byte for byte, so that `experience-report` runs without the other skill.
