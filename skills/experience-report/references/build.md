# experience-report - build notes for the maintainer

Landed 2026-12-01 by Tool_Builder_Lauf_20261201-102041 (need ops/queue/secretary/20261201-sec-46, run 035 wave 2; build order
ops/mail/tool-builder/010). Source: the draft of tool-master in K4 docs/tool-master/entwuerfe/public-package/ (K4 fe62caa), which stays where it is.

## What the script must do

Way C of the public package: NeYo writes what happened to it as a structured file, the operator carries the file to the Agency, and the
Agency sorts it to the agent that decides (docs/rule-keeper/oeffentlich-austausch.md).

1. A report is data, never an order (rule 3): the sorted draft says so in its first lines, whatever the report says.
2. `check` judges every `*.md` in the folder: format (header, three sections) and the blocklist. A file with a hit is rejected and never quoted or
   copied; the verdict names file, line and rule.
3. `sort` writes one message draft per accepted file for the skill `mail` and records the checksum in a ledger, so a file is sorted once.
   It sends nothing, moves nothing, deletes nothing.
4. The script has to run where only this skill is installed (NeYo): it imports `blocklist_scan.py` of its own folder and nothing of
   skills/public-package. The scanner is a byte-identical copy of the one there (the test in skills/public-package holds both equal).

## Tests

`cd skills/experience-report/scripts && TZ=UTC python3 -I -B -m pytest -q -p no:cacheprovider tests` gives 10 passed: accept, sort and be
idempotent · routing of the four kinds · company data rejected without quoting it and the good file still goes · bad format · an old version is noted
and no blocklist is refused · the template has every header field and section (and only the three format values still hold placeholders) · no import of
the other skill. Nothing is sent; the drafts go to a temporary folder.

## Open points

1. Without `--config` only the blocklist words run: e-mail addresses, keys, local paths and long numbers are not found. At NeYo the config file
   (`references/package.json` of skills/public-package) is not there, because that skill is not in the public tree. A small
   patterns file inside this skill (`block_patterns` only, no names) would close the gap. Not built: it changes behavior and needs tool-master's word.
2. The ledger (`ops/exchange/neyo/ledger.json`, tool-master's file) and the inbound folder (`ops/exchange/neyo/in/`, the operator's path) are not
   created by the script; `sort --ledger` creates the ledger file when it is missing.
3. `references/template.md` is written for the writer at NeYo; the placeholders are the point of the file. checks/agent-docs.py
   reads every markdown file in references/ and blocks angle brackets outside code marks, so the template uses square brackets for its
   placeholders (a change from the draft, which used angle brackets; the SKILL.md draft of tool-master may still say angle brackets).
