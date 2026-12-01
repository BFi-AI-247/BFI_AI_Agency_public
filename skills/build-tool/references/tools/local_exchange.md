formerly capsule austausch 0.4.0 (legacy-rules-repo tech-stack/kapseln/austausch.md at 6c432f5)

# tool local_exchange 0.4.0

Data between local programs through files with a version; files from outside and for the human.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs exchange files, inbound files and exports, so that a half or mixed state is never read and
              company data stay on the computer.
APPLIES TO:   toolsets local_python and local_powershell, if the program delivers, reads or exports data.
NEEDS:        the core (SKILL.md) · tool local_json
```

### RULES
- 1 Programs exchange data locally through JSON files. The contract stands as a Markdown file of its own with the number of the version in the repo of the delivering program: `format`, integer `version`, data types, required fields, time representation, keys and error behaviour.
- 2 Every file carries `format`, `version`, `table`, `exported_at`, `filter`, `columns`, `rows` and `row_count`; it is named `<kind>_<YYYYMMDD-hhmmss>.json`.
- 3 One export run: All files carry the same time stamp and the same `exported_at`. First all are created as `.tmp`, then all are renamed. If the run aborts, no `.json` arises, and the `.tmp` files are removed. Recommendation (unevidenced): With several files a manifest file with checksums closes the set; only it releases it.
- 4 The reader takes the youngest complete set and checks `format`, `version`, `table`, `row_count` and the same `exported_at` (and the manifest, if there is one). An unknown version it does not interpret: It does not read the set in, reports read and expected version in log and interface, and its data stay at the state read last. `.tmp` does not count. It only reads.
- 5 A new field means a new version of the contract; it counts apart from the version of the program (the core, SKILL.md). The contract is agreed with the reader beforehand: in writing in the repo, with the role or the human who builds the reader. Recommendation (unevidenced): First the reader learns the new version and goes on reading the old one, then the deliverer writes the new one; so nobody drops out at the update. At the deliverer the second digit of the version also rises.
- 6 The storage place is a setting of both programs; the deliverer writes there, the reader reads there. The folder is named by the order or the human. How long old sets stay lying is open.
- 7 Files from outside (e.g. a CSV inbox) the program only reads, from a folder that the human chooses in the interface or that stands in the settings; they stay on the target computer. A file that is still being written it processes only after an agreed ready signal or after successful exclusive reading; in doubt put it back and report (recommendation, unevidenced). "Original backed up" means only that the bytes are backed up.
- 8 Files for the human (e.g. a table on a button press) the program puts into a subfolder of its own under `Data/`, one folder with a time stamp per run (e.g. `Data/Export/<kind>-YYYYMMDD-hhmmss/`). It never overwrites an existing file. The order names the format.
- 9 CSV for Excel: documented separator, correct escaping, UTF-8 with BOM. Values that begin with `=`, `+`, `-` or `@` are protected in the export for humans against execution as a formula; the stored raw values stay unchanged. For the exchange between programs rule 2 applies, not CSV.
- Reason: So two programs never read a half or mixed state, and company data stay on the computer.
- Test: incomplete set · wrong number of rows · new version · export and import at the same time · umlauts, Cyrillic, `&`, `<`, quotation marks and an emoji survive the way.
- State: export proven; reader built (Python); manifest of the set, ready signal and formula protection recommendation (unevidenced); PowerShell open.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Werkzeuge reichen Daten über Dateien weiter, die eine Version tragen. Ein Werkzeug liest nur vollständige Sätze, und
alles bleibt auf deinem Rechner.
