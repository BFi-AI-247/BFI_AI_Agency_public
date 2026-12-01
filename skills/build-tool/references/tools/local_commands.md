formerly capsule lokal-befehle 0.4.0 (legacy-rules-repo tech-stack/kapseln/lokal-befehle.md at 6c432f5)

# tool local_commands 0.4.0

Jobs in the background, commands without an interface and daily runs of a local program.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs how long work runs next to the server and how every function also works without the interface.
APPLIES TO:   toolsets local_python and local_powershell.
NEEDS:        the core (SKILL.md) · tool local_server · tool local_log
```

### RULES
- 1 Long work runs apart from the acceptance of requests; the server stays able to answer meanwhile. There is exactly one writer for data with a limited queue of jobs (e.g. 32 to 64); if it is full, the route answers 503. If the same job already runs, the route reports that. A job has ID, kind, key against repetition, start, end, progress and state (`queued`, `running`, `succeeded`, `failed`, `cancelled`, `uncertain`). Every error of a job stands in the log.
- 2 Between execution contexts only checked data objects pass, never connections of the request or COM objects.
- 3 After a restart, jobs that ran before are reconciled or reported as `uncertain`; they do not count as finished or failed by themselves. A time-out on an effect to the outside can mean "unclear"; such a thing is never repeated blindly.
- 4 Every function also exists as a switch at the same entry, e.g. `<Name>.cmd --status`. The return follows tool local_server (0, 1, 2). The output is a result as JSON; diagnostics go separately to stderr or into the log. No switch takes access keys or mail contents; larger inputs come through a file.
- 5 If an instance runs, the command goes through its API, because it is the one writer: through the same routes with which the interface starts the job and queries its state. Otherwise the command works itself and holds the lock with `kommandozeile: true` and port 0 meanwhile (tool local_server). A program whose commands write therefore always keeps the lock.
- 6 When started by double click without a console, outputs go into a log file and errors additionally into a message window. A run with the switch of a daily run never shows one: the entry evaluates these switches before it sets up the start without a console.
- 7 Daily runs are started by the Windows Task Scheduler in the account of the user. Recommendation (unevidenced): The task calls `<Name>.cmd --<command>`, "Start in" is the installation folder, so that the start file finds the current runtime also after an update; a fixed path to a runtime goes stale. On an error the run writes the reason into the log and ends with return 1. The console window of the `.cmd` is to be accepted. The human creates the task following the README; the program never changes the Task Scheduler without an order.
- Reason: What also works without the interface can be scheduled and checked by an AI; one writer prevents conflicts.
- Test: status during a job · full queue · command next to a running interface · restart with an unclear job.
- State: Python: queue and check commands proven, commands for daily runs built, Task Scheduler open, states `cancelled`/`uncertain` and rule 3 recommendation (unevidenced). PowerShell: background work in runspaces has a precedent (evidence); the rest is open.
- Lesson: Errors of a job stood only in the job record, not in the log (rule 1).
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Lange Verarbeitungen laufen im Hintergrund, und die Oberfläche bleibt bedienbar. Alles, was die Oberfläche kann, geht
auch als Befehl – so lässt es sich jeden Morgen von Windows starten.
