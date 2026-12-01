formerly capsule web-server-php 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-server-php.md at 6c432f5)

# tool web_php 0.4.0

Server part in PHP without a database.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs the one PHP file for all calls, its protection and the way to the private folder.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_base · tool web_data
```

### RULES
- 1 One file `server/api.php` for all calls of the interface; answers as JSON with a status code. Every input is checked (type, length, allowed values) before it is saved.
- 2 `server/.htaccess`: `Options -Indexes`; private helper files with `Require all denied`; headers `X-Content-Type-Options: nosniff` and `Referrer-Policy: same-origin`; HTML with `Cache-Control: no-cache`, icons long in the cache; `AddType application/manifest+json .webmanifest`.
- 3 The path to the private folder comes from an environment variable or a helper file; in the test it points to a temp folder.
- Reason: PHP runs on every simple web space; one file is easy to check.
- Test: local PHP server (tool web_tests) with wrong inputs → 400, without access → 403.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Ein kleiner PHP-Teil auf dem Webspace nimmt die Aufrufe der Oberfläche an und schreibt in den privaten Ordner.
