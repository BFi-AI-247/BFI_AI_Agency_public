formerly capsule web-ki 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-ki.md at 6c432f5)

# tool web_ai 0.4.0

AI connection through the server.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs AI calls from a web program: only through the server, only as a proposal.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_php · tool web_secrets
```

### RULES
- 1 AI calls go only through the server; the keys stand in `zugang.php`. If several providers are possible, the user chooses; if a key is missing, the server says "not set up" (503).
- 2 The AI makes proposals only. Something is carried out only when the human presses "Übernehmen" (accept).
- 3 The program reads answers of the AI tolerantly: it looks for the expected JSON also in surrounding text and reports what it could not read instead of aborting (State: built, as a collection of its own readers for PHP, JavaScript and Python).
- 4 In the test a dummy replaces the AI (environment variable that points to a folder with fixed answers).
- 5 Without a key of its own no AI function for strangers; only the order gives an exception.
- Reason: Costs and errors of the AI stay visible and reversible for the human.
- Test: run-through with a dummy; a request without a key gives 503.
- State: proven (rules 1, 2, 4) · built (rule 3).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- W4 AI provider: Claude or Mistral, selectable (rule 1).

## BLOCK B – für Menschen

Die KI macht Vorschläge; übernommen wird erst, was der Mensch bestätigt.
