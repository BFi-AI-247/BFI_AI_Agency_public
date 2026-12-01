formerly capsule lokal-tests 0.4.0 (legacy-rules-repo tech-stack/kapseln/lokal-tests.md at 6c432f5)

# tool local_tests 0.4.0

Build environment and tests of local programs when the building AI has no Windows.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs what is tested in the build environment, what works only on the target computer and what the
              test report looks like.
APPLIES TO:   toolsets local_python and local_powershell; the tools for the tests are named by the runtime tool.
NEEDS:        the core (SKILL.md)
```

### RULES
- 1 The build environment mostly has no Windows and no network. Test there against the real server on 127.0.0.1 at a free port and with real files in the temp folder.
- 2 Replace Windows APIs and foreign programs by dummies: sizes of the structures for x64 · database server by a dummy · other programs by replica processes · Outlook by an adapter with fixed answers. A dummy does not evidence operation with the real program.
- 3 Click sequences run with Node in headless Chrome through the DevTools protocol and wait at most 15 s for a new state. The headless browser belongs to the build environment, never to the installation.
- 4 `.cmd`, `.vbs` and `.ps1` do not run without Windows. Their test checks the text (for PowerShell additionally with the parser, where there is one); the delivery calls them "unchecked under Windows". A check only with PowerShell 7 does not evidence suitability for 5.1.
- 5 A test checks the manifest against the Git index (tool local_updates).
- 6 Minimum cases across all tools: start without administrator rights · foreign working directory · path with spaces and umlauts · second start · host, `Origin`, token, Content-Type · path limits · sizes · character set · zero, one and many records · lock · abort · repetition · rolling back an update · redaction. Domain tests add to them, without only rewriting the code.
- 7 Test report (`PRUEFBERICHT.md` or a section of the README): per case expected, actual, environment (Windows, runtime and browser version), date and result. Without Windows you deliver the static results and the test steps for the human.
- Reason: What is green under Linux has not yet run on Windows; the report keeps both apart.
- State: rules 1–5 proven (Python); rules 6 and 7 recommendation (unevidenced).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Die KI testet, so weit es ohne Windows geht, und sagt dir genau, was du auf deinem Rechner selbst prüfen musst.
