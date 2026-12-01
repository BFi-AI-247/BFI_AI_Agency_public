formerly capsule sqlserver 0.4.0 (legacy-rules-repo tech-stack/kapseln/sqlserver.md at 6c432f5)

# tool local_sqlserver 0.4.0

Read access to a SQL Server with the Windows login. Optional.

## BLOCK A – for the building AI

```text
PURPOSE:      Governs how a local program reads data from a SQL Server without a password in a file.
APPLIES TO:   toolsets local_python and local_powershell, if the program needs data from a SQL Server.
NEEDS:        the core (SKILL.md) · tool local_commands
```

### RULES
- 1 Read only, with the Windows login; no password in a file. Server and database name stand only in the settings on the target computer.
- 2 Python: `pyodbc` with `Trusted_Connection=yes`. Drivers in this order: "ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server Native Client 11.0", "SQL Server". If a driver is missing or TLS fails, take the next. Set `TrustServerCertificate=yes`, with driver 18 additionally `Encrypt=no`. The driver belongs to the computer, not to the program.
- 3 PowerShell: `System.Data.SqlClient` from the .NET Framework with `Integrated Security=SSPI`; no additional driver.
- 4 Set time limits for login and query; the query runs next to the server (tool local_commands), never in the acceptance of requests.
- Reason: The Windows login keeps passwords out of files.
- Pitfalls: The driver "SQL Server" returns date columns as text.
- Test: through a dummy (Python: pyodbc dummy on SQLite); the human checks the real connection.
- State: Python proven · PowerShell: precedents exist (evidence), state open.
- Evidence: legacy-rules-repo tech-stack/belege/ (not public)

## BLOCK B – für Menschen

Das Werkzeug liest Daten aus einer Firmendatenbank mit deinem Windows-Konto. Ein Kennwort steht nirgends, und der Name
des Servers bleibt auf deinem Rechner.
