formerly capsule lokal-oberflaeche 0.4.0 (legacy-rules-repo tech-stack/kapseln/lokal-oberflaeche.md at 6c432f5)

# tool local_ui 0.4.0

The interface of a local program in the browser: HTML, CSS, JavaScript, without internet.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs structure and behaviour of the interface under `Web/`.
APPLIES TO:   toolsets local_python and local_powershell.
NEEDS:        the core (SKILL.md) · tool local_server
```

### RULES
- 1 Write the interface in HTML, CSS and JavaScript in the folder `Web/`, separate files, without a build step on the target system and without a file from the internet; all libraries lie in the program. Several scripts you include as ES modules (`<script type="module">`), a single one with `defer`; no scripts in the HTML itself.
- 2 Insert texts from the server or from outside only with `textContent`. Where HTML is needed, you build it from fixed elements and escaped values; freely entered HTML goes through a cleaning with a positive list. A character encoding such as `&#...;` does not replace a cleaning.
- 3 Poll the state at a steady pace, in idle every 5 s, during a long action every second; never two queries on top of each other.
- 4 Every POST request sends the session token and `Content-Type: application/json` (tool local_server). During a request the button is locked; the server protects the same action additionally against repetition. The interface shows "accepted" and "done" separately; a broken connection does not mean that nothing happened.
- 5 Show state, progress, last successful processing and understandable errors. Search and filter change only the display, never silently stored data.
- 6 Optional: styles as CSS files of their own to switch between; languages as one text file per language; a button "Rückmeldung" (feedback) (tool base_feedback); a button "Beenden" (stop) (tool local_server).
- Reason: Without a build step and without internet the interface runs on every target computer and stays checkable.
- Pitfalls: An error message with HTML in it, set through `innerHTML`, is executed. A double click otherwise starts two jobs.
- Test: pure logic with `node --test` (files `*.test.mjs`); click sequences in headless Chrome (tool local_tests); console without errors; operation without internet; HTML as input value; double click; reload during a job.
- State: rules 1–3 and 6 proven (Python) · rules 4 and 5 recommendation (unevidenced) except session token and Content-Type (proven).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICE
- W1 Foreign texts: `textContent` (recommendation) or `innerHTML` with an escape function.

Changed 2026-11-26 (order ops/mail/tech-stack/024, Tool_Master-049): removed the note "package 2, not yet in K4" after tool base_feedback in rule 6.

## BLOCK B – für Menschen

Die Oberfläche ist eine Webseite, die nur aus dem Werkzeugordner kommt. Sie läuft ohne Internet und zeigt immer, was
gerade passiert.
