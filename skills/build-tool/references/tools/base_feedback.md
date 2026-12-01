formerly capsule rueckmeldungen 0.4.0 (legacy-rules-repo tech-stack/kapseln/rueckmeldungen.md at 6c432f5)

# tool base_feedback 0.4.0

Feedback from the program as issues in the repo. Optional.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs the button "Rückmeldung" (feedback) and what happens with the feedback.
APPLIES TO:   every toolset, optional; rule 1 for local programs, rules 2–4 for web programs, rule 5 for both.
NEEDS:        the core (SKILL.md); on the web additionally tool web_secrets
```

### RULES
- 1 Local: A button "Rückmeldung" opens in the browser the page `https://github.com/{owner}/{repo}/issues/new` with prefilled title, label and text (version, browser, state, kind of error). The human adds to it and sends it himself; the program needs no key for that. Only technical details are prefilled; message texts that can contain paths, file or server names or company data do not belong there. With a private repo the human needs access there; the README says so.
- 2 Web: The button "Rückmeldung" is on every page and sends kind, text and technical details (version, browser) to `server/rueckmeldung.php`; with the key from `zugang.php` the server creates an issue, with the labels `<program>`, `rueckmeldung` and the kind. Personal data come in only if the user writes them himself. A public program accepts feedback without a personal link; one with access only with a valid key.
- 3 Contents that users create in the program (posts, results) do not go through Git; only changes to the program.
- 4 Optionally a workflow (issue assistant) reacts to issues with the label of the program, sorts them and answers from the code.
- 5 A feedback is no diagnostic package. Technical details beyond that the program assembles only through a positive list without company data and shows them in full before sending; there is no upload without the human's doing.
- Reason: Feedback lands where the building is done.
- Test: locally a test checks the prefilled address; on the web the feedback from the preview against a dummy of the GitHub API (an environment variable `…_GITHUB_API` points to the test).
- State: web proven · local built · rule 5 recommendation (unevidenced).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Mit einem Klick auf „Rückmeldung“ wird aus einem Fehler oder Wunsch eine Aufgabe im Repo. Lokal schickst du sie selbst
ab; im Web legt der Server sie an.
