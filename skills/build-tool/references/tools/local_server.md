formerly capsule lokal-server 0.4.0 (legacy-rules-repo tech-stack/kapseln/lokal-server.md at 6c432f5)

# tool local_server 0.4.0

The small web server of a local program: port, folder, one instance, protection, status, stop. The same for every runtime; how it is built in Python or PowerShell is said by the runtime tool.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs the contract of the local server that every local program and every control panel knows.
APPLIES TO:   toolsets local_python and local_powershell.
NEEDS:        the core (SKILL.md) · tool local_python_runtime or tool local_powershell_runtime
TERMS:        Session token = key of the interface for POST requests, new at every start; never an access key.
              Job = a longer processing in the background, e.g. an import. Control panel = a program that shows other
              programs, starts, stops and updates them.
```

### RULES
- 1 Port: Every program has a fixed port. Order: switch at start, else the setting, else the default in the code. Recommendation (unevidenced): All programs take ports from a range of their own, e.g. 8700–8799, every port only once; `PORTS.md` in the root of the repo keeps one line per program and port, if it is missing, create it. Frequently used ports such as 8000 and 8080 you avoid.
- 2 The server listens only on 127.0.0.1, never on `+`, `*` or a host name from outside. The browser opens an address that the host check (rule 7) accepts; which one, the runtime tool says.
- 3 Folder: The program finds its program folder from the place of its start file, never from the working directory. In it `Config/` (settings in `Config/<program>.config.json`, UTF-8 without BOM; if it is missing, the program creates it from a template; an update creates only what is missing) · `Data/` (data; no update touches it) · `Logs/` · `Backup/` (from the update) · `Web/` · `Tools/` · `tests/`. The program creates `Data/` and `Logs/` at start; in the repo there are at most empty placeholders. Network drives and synchronised folders are no place for the active data.
- 4 Second start: Check with a connection probe on 127.0.0.1 whether the port is taken, then with a time-limited query of `GET /api/status`. If the own program answers there (`produkt`) with the same `build`, then only open the browser; return 0. If something else answers or the identity is unclear, then report "Port belegt" (port taken) with the suggestion to take another port; return 1. A start error does not mean "already running".
- 5 One instance: A program that writes data holds, during the whole writing run time, an exclusive lock of the operating system on `Data/instance.lock` (the file is opened without sharing for others). Next to it stands `Data/instance.json` with `pid`, start time of the process, `port`, `version`, `build` and, for a run without interface, `kommandozeile: true` with port 0; never a token. The held lock decides, not a file or a PID. If the lock cannot be obtained, a second writing instance never starts: a run without interface is reported ("arbeitet gerade ohne Oberfläche" – is working without interface right now –, return 2), otherwise rule 4 or 6 applies. After a crash the program replaces `instance.json` under the newly acquired lock and writes a warning to the log.
- 6 Replacing another version (other `build`): only through its API (`sitzungstoken` from `/api/status`, then `POST /api/shutdown`), wait for its end, then start. If a job runs there (409), then you do not replace but report it; return 2. Never end processes by name or by a similar command line. If the identity cannot be checked safely, report the conflict and leave the running instance alone.
- 7 Check every request before the routing, in this order: host header is `localhost`, `127.0.0.1` or `[::1]` with the own port, else 400 · peer is loopback (resolve an IPv4 address inside IPv6 first; `X-Forwarded-*` does not count), else 403 · method is GET or POST, else 405; OPTIONS gets no CORS release · an existing `Origin` is exactly the own address, else 403 (calls without `Origin` are allowed with a token) · for POST the header `X-<Name>-Token` carries the session token, compared after checking format and length as bytes with constant run time, else 403 · for POST `Content-Type` begins with `application/json` (an addition such as `; charset=utf-8` is allowed), else 415. No character in a header may cause an unhandled exception.
- 8 Session token: new at every start from a cryptographic random generator, at least 16 bytes (recommendation 32); never a random number or GUID. It lives only in memory. The interface gets it when `index.html` is served (placeholder `{{SITZUNGSTOKEN}}`) or through `GET /api/status`. `/api/status` may name it, because a foreign web page cannot read the answer as long as rule 7 holds; a local program needs it to stop. It stands in no file, no log, no command line and no chat; if it got into a chat, restart the program. It protects against web pages, not against programs in the same user account.
- 9 Set on every own answer, also on errors: `Cache-Control: no-store` · `X-Content-Type-Options: nosniff` · `X-Frame-Options: DENY` · `Referrer-Policy: no-referrer` · `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`. A loosening stands concretely in `ANNAHMEN.md`. Errors that the system itself produces in front of the program, the test report enters separately.
- 10 Static files only from `Web/`: allowed characters, no `%`, no `\`, no null byte, no segments `.` or `..`, no hidden files and no links, only fixed extensions; the resolved path lies under `Web/` (or a list of allowed paths made at start). `Config/`, `Data/`, `Logs/` and scripts are never reachable; an export goes through a route of its own.
- 11 Sizes: Every route has a fixed limit for the body (default 16 KiB for control commands, 10 MiB for JSON imports; other values in `ANNAHMEN.md`); the bytes read are counted, not only `Content-Length`. Too large: 413; invalid JSON or schema: 400. UTF-8 is read strictly, nesting and number of records are limited; no input is executed as code.
- 12 Status: `GET /api/status` names `produkt`, `version`, `build`, `pid`, `port`, `state_key`, the running jobs and `sitzungstoken`. `state_key` is `ready`, `processing` (a job runs), `stopping` or `error`. The status reads only the existing state; it starts no long check and no foreign program. A long action answers with 202 and a job ID; its state is named by a route of its own.
- 13 `build` is a fingerprint: SHA-256, the first 12 characters, over the version and the program files (sorted, relative path and content), without data, logs, settings and intermediate files.
- 14 Stop: `POST /api/shutdown`, protected like every POST request. If no job runs, it answers `{"ok":true}` and the server ends after about 0.3 s. If a job runs, it answers with 409. The human can then request a controlled stop: no new jobs, wait until the next safe boundary, then end (`state_key` `stopping`). An emergency shutdown is a separate, clearly named action. Without a control panel the human stops through a button "Beenden" (stop) or the switch `--stop`; both go through `POST /api/shutdown` and ask on 409.
- 15 After a normal end the data are written, the log is closed, the connections are closed and the lock is free. An error at start without a console shows a note without secrets; scheduled runs never show a window, they write to the log.
- 16 Return codes: 0 = in order · 1 = error · 2 = blocked right now (a job runs, another instance is working) or a decision of the human is needed. Other codes stand in `ANNAHMEN.md`.
- 17 Control panel: Every program brings a start file without a console, `/api/status` and `/api/shutdown`. A control panel reads `/api/status` before stopping; if a job runs, it asks the human, and an update starts only after the job. An answer 409 it treats as "not yet", not as an error.
- Reason: Two instances write against each other; a foreign web page in the same browser can send requests to localhost through DNS rebinding – host check, Origin, session token and Content-Type rule that out; a control panel needs fixed ways for start, state and stop.
- Pitfalls: Windows reassigns process numbers; a file with a foreign live PID must not block the start – the held lock decides. A bind probe still reports a just ended server as taken for seconds. Without a host check a server accepts any host. A comparison of the token as text raises an error for non-ASCII; the answer becomes 500 and loses the security headers. A stop in the middle of an import leaves data up to the last safe boundary.
- Test: second start while the program runs · foreign process on the port · crash and restart · raw requests with foreign host, foreign `Origin`, token with an umlaut, OPTIONS, wrong Content-Type, too large and piecewise sent body and paths with `%2e%2e` · status and `POST /api/shutdown` during a simulated job.
- State: Python: port, replacing, start, stop and host check proven; connection probe, other checks, `processing` and security headers (without `object-src 'none'`) built; lock of the operating system, `Origin`, 409, controlled stop, 413, 202 and return code 2 open – until then the proven lock file from tool local_python_runtime applies. PowerShell: server, lock and return code 2 have precedents (evidence); the contract as a whole is open.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

### CHOICES AND LESSONS
- W1 Protection of the POST requests: session token per start (recommendation) or a fixed header such as `X-<Name>: 1` that protects only through the preflight of the browser.
- W2 Security headers: the full set on every answer (rule 9, recommendation) or only `no-store` and `nosniff` on static files.
- W3 Second start: connection probe (recommendation) or bind probe. The lock is no choice (rule 5).
- W4 Field name of the session token in `/api/status`: `sitzungstoken` (recommendation) or `token`.
- Lesson: The server did not check the host header; a foreign web page could have read the session token and triggered commands (rule 7).
- Lesson: The session token was compared as text; an umlaut gave 500 without security headers (rules 7, 9).
- Lesson: A lock file with a reused process number blocked the start (rule 5).
- Lesson: A bind probe reported a just ended server as taken for over 10 s (rule 4).
- Lesson: A stop from outside would have aborted a 33-minute import in the middle (rule 14).
- Lesson: A session token got into a chat; the program had to restart (rule 8).

Changed 2026-11-26 (order ops/mail/tech-stack/025, Tool_Master-050): removed the package-3 note ("not yet" in K4) in NEEDS, because the tool local_powershell_runtime now exists.

## BLOCK B – für Menschen

Jedes lokale Werkzeug hat einen eigenen kleinen Webserver, der nur auf deinem Rechner antwortet. Er läuft nur einmal,
nimmt nur Anfragen der eigenen Oberfläche an und lässt sich nicht mitten in einer Verarbeitung beenden, ohne dass du
gefragt wirst.
