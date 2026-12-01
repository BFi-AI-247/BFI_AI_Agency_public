formerly capsule veroeffentlichung 0.4.0 (legacy-rules-repo tech-stack/kapseln/veroeffentlichung.md at 6c432f5)

# tool base_publish 0.4.0

A public version of the program by mirroring into a public repo. Optional.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs how a public version is made from the private repo.
APPLIES TO:   every toolset, optional, if there is to be a public version.
NEEDS:        the core (SKILL.md)
```

### RULES
- 1 A public version is made by mirroring into a public repo. The mirror checks a list of banned terms (names, places, addresses) and aborts on a hit; personal values therefore stand only in settings (the core, SKILL.md).
- 2 Code that is the same in both versions is maintained in the private repo and mirrored, never changed in the public one.
- 3 Files with internal names (e.g. evidence) do not belong in the public version; the mirror excludes them.
- Reason: One version is maintained, the other follows; a hit stops everything instead of showing something private.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Was öffentlich sein soll, wird aus dem privaten Repo gespiegelt. Steht ein Name oder eine Adresse darin, dann bricht der
Spiegel ab, statt sie zu zeigen.
