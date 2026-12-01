# Kanon – Änderungslog (CHANGELOG.md), öffentliche Fassung

Neueste oben. Form: `K-NNN · Datum · 1–2 Sätze · Datei`. Bereinigt: interne Belege (Nachrichten, Commits, Pfade privater Repos) sind
entfernt; der Inhalt jeder Änderung bleibt. Vorgeschichte: Kanon 3.4 (Vorgänger, öffentlich im früheren Spiegel).

K-014 · 2026-11-26 · Die 16 Regeltitel stehen als Überschrift „### Rule N – Titel“ über ihrem Text (statt Titelzeile mit zwei Leerzeichen am Ende, die Editoren entfernen). Kein Wort geändert, Fassung 4.1. · AGENTS.md
K-013 · 2026-11-26 · Änderung des Betreibers: zwei Leerzeichen am Ende jeder Titelzeile (Zeilenumbruch auch in der gerenderten Ansicht). Kein Wort geändert. · AGENTS.md
K-012 · 2026-11-26 · Änderung des Betreibers: je Regel der Titel in einer eigenen Zeile, der Text darunter; Regel 5 heißt jetzt „One file has one writer.“, der Satz „Write only where your agent definition allows.“ steht im Text (gleiche Wörter). · AGENTS.md, RATIONALE.md
K-011 · 2026-11-26 · Neuer Abschnitt „Grundsatz – Kein Fast-Path im Repo“ vor Regel 1 (Hinweis von Gemini, vom Betreiber eingebracht). AGENTS.md unverändert. · RATIONALE.md
K-010 · 2026-11-26 · AGENTS.md als einfacher Text, Wortlaut unverändert: keine Fettschrift und kein HTML, Regeln mit Ziffer im Text (die Ziffern einer Markdown-Liste gehen beim Kopieren der gerenderten Ansicht verloren). · AGENTS.md
K-009 · 2026-11-25 · Neue Regel 16 „Be on the ball when you answer the operator“ (Vorschlag des Beraters, freigegeben vom Betreiber); Grund „Überwachen“ zu Regel 10. Fassung 4.1. · AGENTS.md, RATIONALE.md
K-008 · 2026-11-25 · Go des Betreibers: Kanon 4.0 in Kraft, löst Kanon 3.4 ab; Postfächer je Agent in `ops/mail/<name>/`. · AGENTS.md, RATIONALE.md
K-007 · 2026-11-25 · Endfassung nach Blindtest freigegeben (vier frische Agenten, vier Fälle bestanden; Regeln 3 und 15 präzisiert). · AGENTS.md
K-006 · 2026-11-25 · Ort des Run-Journals (`ops/queue/`); Piloten schreiben vor dem Go ihre eigenen Dateien; Umzugsplan. Kein Regeltext geändert. · Aufbau des Repos
K-005 · 2026-11-24 · `writes:` kennt andere Repos (`<repo>:<glob>`); Regel 15 „One active instance per agent“ in den Entwurf; Dokumente je Agent mit Vermerk `publish: no|yes`. · AGENTS.md, RATIONALE.md, Aufbau des Repos
K-004 · 2026-11-24 · Gerüst des Repos: agents/, skills/, checks/, adapters/, docs/, ops/ je mit README; ein Name je Agent, klein mit Bindestrich; Schreibpfade als `writes:` im Kopf der Agent-Datei; alles, was Maschinen laden, auf Englisch. · Aufbau des Repos
K-003 · 2026-11-24 · Kanon 3.4 wird nicht mehr geändert; Einträge nur noch hier; RATIONALE.md wird bereinigt veröffentlicht. · CHANGELOG.md
K-002 · 2026-11-24 · Regel 14 im Wortlaut des Betreibers (frei wählbare Modelle in `agents/MODELS.md`); eine Erfahrung mit einem Skill landet in dessen Gotchas. · AGENTS.md, RATIONALE.md
K-001 · 2026-11-24 · Kanon 4.0 als Entwurf angelegt: AGENTS.md (Regeln, die Urteil brauchen), RATIONALE.md (Gründe aller Regeln aus Kanon 3.4, je neuer Regel zugeordnet). · AGENTS.md, RATIONALE.md
