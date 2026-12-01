formerly capsule web-zugang 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-zugang.md at 6c432f5)

# tool web_secrets 0.4.0

Access and secrets of a web program.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs keys for foreign services and personal links without an account.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_php
```

### RULES
- 1 Keys for foreign services (GitHub, AI providers) stand only in GitHub Secrets. On delivery `tools/make_zugang.py` writes `zugang.php` from them and uploads it into the private folder. If a key is missing, the function is off and the program says so.
- 2 Personal access without an account: everybody gets a link `…/<Name>/#k=<key>`. The key stands after `#` and so does not go into server logs; in the repo stands only its SHA-256 (`server/zugaenge.json`). The device remembers the key until the user logs out.
- 3 No key of a service lies in the interface; calls of foreign services go through the server.
- 4 New link: a script in `tools/` creates a key, enters its checksum into `server/zugaenge.json` and prints the link once; the human distributes it, the next delivery makes it valid. Withdrawing: delete the entry and deliver.
- Reason: A public or mirrored repo must contain nothing secret.
- Pitfalls: A key as a parameter in the address (`?k=`) ends up in logs and history.
- Test: A search in the repo for key patterns finds nothing; a call without a valid key gives 403.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Schlüssel liegen nur in den Geheimnissen von GitHub; Nutzer bekommen einen persönlichen Link statt eines Kontos.
