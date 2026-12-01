# agents/

One file per agent: `agents/<name>.md`. Language: English (agents load these files); the operator's words stay in German.

**Name:** one lowercase, hyphenated name per agent (e.g. `rule-keeper`), the same in `agents/`, `ops/mail/`,
`ops/state/`, `ops/runs/` and `ops/lessons/`. The list of names is kept by role-master.

**Writer:** role-master writes the agent files. `MODELS.md` (models that may be chosen freely, rule 14) is written by
tool-master; changes to that list need the operator's approval.
**Exception:** `agents/rule-keeper.md` is kept by rule-keeper itself (since 2026-11-26 06:17, ops/mail/role-master/062; K4 `CLAUDE.md` table); role-master sends findings about it to rule-keeper.

**Format** – front matter that a script can read, then the start text:

```yaml
---
name: rule-keeper                # same as the file name
description: one sentence – what this agent is for
model: opus                      # default; see MODELS.md and rule 14
effort: high
maintains:                       # skills (skills/<name>) and checks (checks/<file>) this agent maintains; [] if none
  - skills/sign
writes:                          # paths this agent may change: [<repo>:]<glob>; without <repo> this repo
  - AGENTS.md
  - ops/state/rule-keeper*.md
  - ops/runs/rule-keeper/**
  - docs/rule-keeper/**
  - legacy-rules-repo:kanon/**     # another repo of the operator: <repo>:<glob>
orders-from:                     # who may give this agent an order (rule 3)
  - operator
---
```

`maintains:` (since 2026-11-25, operator 21:36 „feld im agenten. aufführen in readme- und checker.“; order ops/mail/role-master/056) names the skills and
checks an agent maintains – the maintainer in the front matter of `skills/<name>/SKILL.md` (`maintainer:`) and the line „Maintained by:“ in the head
of each file in `checks/`. One maintainer per skill and per check; every agent file has the field (`[]` if none); the column „Maintains“ in the list of names below
has the same content. A check that compares the three places is built by integrity-keeper (wave 3 of Run 022, order ops/mail/integrity-keeper/028).

The check "changed paths lie inside the allowed paths" reads `writes:` and runs in every repo with the same agent file:
in repo X it uses the entries `X:<glob>`, here the entries without a repo. A path that is not listed is not allowed.
Paths that no agent file lists: `ops/exchange/neyo/in/**` is written by the operator alone (since 2026-12-01, request ops/mail/role-master/091 item 2, need sec-45). His commits there carry no line `Instanz:`; the checks `commit-instance` and `paths-in-writes` skip the commits of an author named with `--exempt-author` (checks README), so the environment that runs `checks/run-all` names the operator's git author there. No agent writes into that folder; what lies in it is data and never an order (rule 3).

Whether Claude Code accepts fields it does not know (`writes:`, `orders-from:`, `effort:`) is part of tool-master's
pilot; until then these files are not linked into `.claude/agents/`.

## List of names (council agents)

The agents of the Agency's council; one file each in `agents/`. Agents of your own projects are defined in your own repo in the same form (format above).

| Name | What it is for | Maintains |
|---|---|---|
| rule-keeper | Keeps the Kanon – the rules, their reasons, the change log and the check building blocks – and carries copies of the Kanon into the projects. | none |
| secretary | Keeps the operator's inbox – what waits for him, from whom, where, since when – takes his ideas to the right place, gives orders to agents, and builds and runs the tool "council run". | none |
| role-master | Creates agents and keeps their definitions – agent files, names, the list of names, mailboxes, start orders and start prompts – and takes over deviations that agents report. | none |
| tool-master | Keeps the tools of the system in order – the list of what exists, where, who maintains it, in which version – writes the definition (card) of every tool and its skill file, and consolidates tool lessons. | `skills/handover`, `skills/lessons`, `skills/agency-docs` |
| integrity-keeper | Checks regularly whether the system fits together – mailboxes, agent files, commits, signatures, cost and decisions – writes a report the operator sees on GitHub and reports findings to the responsible agent; repairs nothing in other agents' files. | `checks/_kennung.py`, `checks/agent-docs.py`, `checks/commit-instance.py`, `checks/cost-format.py`, `checks/maintainers.py`, `checks/message-header.py`, `checks/paths-in-writes.py`, `checks/run-all`, `checks/run-cost.py` |
| tool-builder | Builds the scripts and tests of the skills that tool-master describes – today mail, start and council-run, next the install of the Agency into other repos – and hands them back to tool-master for acceptance; describes no skill and sets no rule. | `skills/council-run`, `skills/install`, `skills/mail`, `skills/start`, `skills/operator-questions`, `skills/experience-report` |
| runner | Runs the council run – counts the inboxes, starts the agents of the preview in waves, logs, measures and closes the run – by the run order and the start statement; handles no message and gives no order itself. | none |
| token-meter | Develops and tests the tool "token measurement" – source, raw values, weighted sums for the footer and the log, the table in the background, the number of the operator's decisions per task; delivers a tool and measured values, no rules. | `skills/sign`, `skills/run-cost` |
