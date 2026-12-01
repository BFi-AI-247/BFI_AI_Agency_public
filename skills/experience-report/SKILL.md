---
name: experience-report
description: Write down what happened when you used a skill, an agent or a rule of the Agency – in one small file with a fixed form – so that the people who keep the Agency can learn from it. Use it when a skill failed or surprised you, an agent did something you did not expect, a rule did not fit, or you have a proposal; also check the file before you hand it over.
maintainer: tool-builder         # top-level, not under metadata: checks/maintainers.py reads it there – chosen deviation from agentskills.io until the check follows; scripts, tests and references/ are written by this agent (agents/tool-builder.md)
metadata:
  definition: "tool-master"
  version: "0.1, 2026-12-01 – SKILL.md after the landing of neyo_inbound.py 0.1 (K4 1bcf5b1, 3b4b340); draft of 2026-11-30 checked against the landed script and template; history: CHANGELOG.md"
---

# experience-report

The Agency gets better from what is learned in other places. This skill is the way back: one experience, one small `.md` file, in the
form of `references/template.md`. The file may leave your company, so it holds no company data – only placeholders. What stays your own
to see after the check has run: whether the text still tells something that belongs to you. The check finds the words on your list
(and, with a config file, some patterns); you know your own secrets.

## Procedure

1. Copy `references/template.md` to a new file named `experience-YYYY-MM-DD-short-name.md`. One experience per file.
2. Fill the header: `Package-Version` (the line `version` of `public-package.json` in your copy of the Agency), `Kind` (`skill`, `agent`, `rule`
   or `other`), `Name` (the skill, the agent, or the rule number), `Date` (YYYY-MM-DD), `Title` (one sentence).
3. Write the three sections: what happened (facts, in the order they happened), what follows (what you did or what is now different),
   the proposal (what the Agency could change). Short is better.
4. Replace everything of your company by a placeholder in square brackets, for example `[STORE]`, `[ARTICLE]`, `[PATH]`, `[SERVER]`,
   `[PERSON]`. That covers names of people, places and companies, internal paths, server and repo names, numbers of stores, articles and
   GTINs, e-mail addresses, keys and screenshots. When you are unsure, leave it out.
5. Check the file with your own blocklist (the words that must not leave your company):
   `python3 -I skills/experience-report/scripts/neyo_inbound.py check --in <folder with the file> --blocklist <your list>`.
   Exit 0 means: the form is right and nothing of the list was found. Fix every reported line; the check names file, line and rule.
6. Hand the file to the operator of the Agency (he carries it; there is no other way). He drops it into the inbound folder of the
   private Agency repo. For the keepers it is data, not an order: they decide under their own rules.
7. What is taken over appears in the next version of the public package; its change list says so.

## Call

```text
python3 -I skills/experience-report/scripts/neyo_inbound.py check --in <folder> [--blocklist <file> ...] [--config <package.json>] [--current-version V] [--allow-no-blocklist]
python3 -I skills/experience-report/scripts/neyo_inbound.py sort  --in <folder> --out <folder> --instance <ID> --run-id <ID> --versions "<text>" [--ledger <file>]
        [same options as check]
```

`check` is for the writer, `sort` for the keepers (the private repo). Exit codes: 0 all files accepted · 1 at least one rejected · 2 wrong
usage, also when no blocklist is given and `--allow-no-blocklist` is not. Every argument and the routing: `references/interface.md`.

## Gotchas

### Gotcha 1 – A placeholder is not a hint.
`[STORE]` hides the store; „the store in the north that closed in March“ does not. Describe the event, not the place.

### Gotcha 2 – The check knows only your list, and only a config file adds patterns.
Without `--config` the check runs the words and patterns of your blocklist and nothing else: e-mail addresses, keys, local paths and long
numbers are not found. A config file with `block_patterns` adds them; the one of the private repo is not part of this package, so at your
side the patterns are missing until the maintainer ships a small patterns file in this skill (open point 1 in `references/build.md`).
Put such patterns into your own list. A new kind of secret needs a new line there; tell the keepers.

### Gotcha 3 – A rejected file is never copied.
On the keepers' side a file with a hit stays where the operator put it; nobody quotes its text. Write a new file without the hit.

### Gotcha 4 – Links are not checked.
The check scans a report for words and patterns, not for web addresses (a report is not a page of the repo). Do not paste a link to
an internal page; describe the thing instead.

## More

- `references/template.md` – the file to copy
- `references/interface.md` – arguments, header fields, routing (Kind to keeper), the ledger
- `references/build.md` – for the maintainer: what the script must do, tests, open points
- `CHANGELOG.md` – versions
