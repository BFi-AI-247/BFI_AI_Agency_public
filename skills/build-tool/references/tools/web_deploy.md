formerly capsule web-auslieferung 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-auslieferung.md at 6c432f5)

# tool web_deploy 0.4.0

Delivery to the web space: live and preview.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs build, check and upload by workflow, with a preview before going live.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_base · tool web_tests
```

### RULES
- 1 One workflow per program, triggered by a push to `main` (live) and to the preview branch (preview), only for paths of the program. Sequence: build → smoke test in the browser (tool web_tests) → create the access file → upload.
- 2 Upload by SFTP with `lftp`; the key of the server is fixed (`known_hosts` from a secret, `StrictHostKeyChecking=yes`). Single files are uploaded with `put`, no mirroring with deletion.
- 3 The preview has an address of its own, a yellow sign and data of its own (a copy or a prefix of its own); entries there do not count; with server data the preview has a private folder of its own. Search engines do not see the preview.
- 4 A static page without a server part can lie on GitHub Pages (W3).
- Reason: No human uploads by hand; every state is a commit.
- Pitfalls: If the smoke test fails, nothing may be uploaded – the step aborts the run.
- Test: a push to the preview branch; the preview shows the new version.
- State: proven.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- W3 Web space with PHP or GitHub Pages (rule 4; for pages with a schedule tool web_schedule).
- Lesson: The preview needs data of its own, otherwise test entries count (rule 3).

## BLOCK B – für Menschen

Jede Änderung erscheint erst in einer Vorschau mit gelbem Schild; live geht sie nach Freigabe.
