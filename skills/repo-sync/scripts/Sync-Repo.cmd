@echo off
rem Sync-Repo.cmd - caller of Sync-Repo.ps1 (skill repo-sync). Passes every switch on.
rem The call stands on ONE line with its end, so that cmd.exe reads nothing more from this file
rem after the script has run (the script may renew this file while it runs).
cd /d "%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0Sync-Repo.ps1" %* & echo. & pause & exit /b
