formerly capsule web-oberflaeche 0.4.0 (legacy-rules-repo tech-stack/kapseln/web-oberflaeche.md at 6c432f5)

# tool web_ui 0.4.0

Interface of a web program.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs the interface in the browser: one file or classic scripts, optionally as an installable web app.
APPLIES TO:   toolset web
NEEDS:        the core (SKILL.md) · tool web_base
```

### RULES
- 1 If the program is small, the interface is a single HTML file with CSS and JavaScript; a build script `tools/build.py` inserts placeholders (e.g. `__VERSION__`) and writes `dist/`.
- 2 If it is larger, classic scripts without a build chain that share a namespace. The load order stands in `index.html` and is binding: code that runs at once on loading uses only files loaded earlier.
- 3 Optionally as an installable web app: `manifest.webmanifest`, icons of 180, 192 and 512 pixels, a service worker with a constant `VERSION`. If a file of the shell changes, you raise `VERSION`; on activation the service worker deletes all caches with another version. It fetches data from the network first.
- 4 Texts of the interface are kept together (one table per language); you set contents with `textContent`, never as HTML from user data.
- 5 A button "Rückmeldung" (feedback) is on every page (tool base_feedback). The preview shows a yellow sign.
- Reason: Without a build chain every AI and every human can read and change the files directly.
- Pitfalls: A service worker without a new `VERSION` goes on delivering the old shell – the user never sees the change.
- Test: A run-through in the browser (tool web_tests) loads the page without console errors.
- State: proven (single HTML file, classic scripts, service worker with `VERSION`).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- W2 Single HTML file with build script or classic scripts without a build (rules 1, 2).
- Lesson: A service worker without a new `VERSION` holds on to old files (rule 3).

## BLOCK B – für Menschen

Die Oberfläche braucht keine Build-Kette und läuft auch als App auf dem Tablet.
