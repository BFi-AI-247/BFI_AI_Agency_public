moved from the draft of tool-master (K4 fe62caa, docs/tool-master/entwuerfe/public-package/skills-draft/experience-report/references-interface.md); the commands and the exit codes are added from the script by tool-builder

# Interface of neyo_inbound.py 0.1

```text
python3 -I skills/experience-report/scripts/neyo_inbound.py check --in <folder> [--blocklist <file> ...] [--config <package.json>]
        [--current-version V] [--allow-no-blocklist]
python3 -I skills/experience-report/scripts/neyo_inbound.py sort --in <folder> --out <folder> --instance <ID> --run-id <ID> --versions "<text>"
        [--ledger <file>] [same options as check]
```

Exit codes: 0 every file accepted · 1 at least one file rejected · 2 wrong usage (also: no blocklist file and no `--allow-no-blocklist`).

Header fields (all required, `Key: value`, then an empty line): `Package-Version` (digits and dots), `Kind` (`skill`, `agent`, `rule`,
`other`), `Name`, `Date` (YYYY-MM-DD), `Title`. Sections (all required, not empty): `## What happened`, `## What follows`, `## Proposal`.
The file `references/template.md` has all of them.

Verdicts: `ACCEPTED` · `REJECTED format` (problems listed) · `REJECTED company data` (file, line, rule, never the text) · `ALREADY SORTED`
(sha256 is in the ledger). `README.md` in the folder is skipped. Links are not checked in a report (only addresses, keys, paths,
numbers, private repo names and the words of the blocklist).

Routing of `sort` (Kind to recipient, message kind Information, the report quoted as data): `skill` to tool-master, `agent` to role-master,
`rule` to rule-keeper, `other` to secretary. It writes drafts for the skill `mail` (`<out>/<agent>/von_<id>_neyo-<name>.md`, header with
`Nummer: <NNN>` and a last line `<SIGNATUR>`), records the sha256 in the ledger and sends nothing, moves nothing, deletes nothing.

`--current-version`: a report about an older version is accepted with a note. `--config` is a JSON file with `block_patterns`, `allow_urls` and
`warn_patterns`; it adds the generic patterns (secrets, paths, addresses, numbers) to the blocklist words. The file `references/package.json` of
skills/public-package has them, but that skill is not in the public tree: where it is missing, only the blocklist words run (open point 1 in build.md).

The script imports only `blocklist_scan.py` of its own folder. That file is a byte-identical copy of the one in `skills/public-package/scripts/`.
