# =============================================================================
# Run-Tests.ps1 - tests of Sync-Repo.ps1 against a SIMULATED source (skill repo-sync).
#
# Runs on the target kind of computer: Windows PowerShell 5.1, no extra install, no Python, no network.
# It starts a local HTTP server on 127.0.0.1 that plays the GitHub API (branch head, ZIP of a commit),
# builds invented repo versions as ZIP files, installs and updates them into temp folders and checks the
# result. Only invented names and values are used; no token is needed (a local source needs none).
#
# NOT RUN in the build environment of the Agency (no Windows, no PowerShell there) - K4 skills/repo-sync/
# references/build.md, "State". The human runs it once on a Windows computer:
#     powershell -NoProfile -ExecutionPolicy Bypass -File .\Run-Tests.ps1
# Exit 0 = every case passed, 1 = a case failed. Result list on the console and in <temp>\sync-repo-tests\result.txt.
#
# Plain ASCII on purpose (Windows PowerShell 5.1 reads a script without BOM as ANSI).
# =============================================================================
[CmdletBinding()]
param(
    [string]$ScriptsDir = '',
    [int]$Port = 18931,
    [switch]$Keep
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if ($ScriptsDir -eq '') { $ScriptsDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'scripts' }
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$script:Root = Join-Path ([IO.Path]::GetTempPath()) 'sync-repo-tests'
if (Test-Path -LiteralPath $script:Root) { Remove-Item -LiteralPath $script:Root -Recurse -Force }
New-Item -ItemType Directory -Path $script:Root | Out-Null
$script:Results = New-Object System.Collections.ArrayList
$script:PsExe = (Get-Process -Id $PID).Path
$script:Ps1Bytes = [IO.File]::ReadAllBytes((Join-Path $ScriptsDir 'Sync-Repo.ps1'))
$script:CmdBytes = [IO.File]::ReadAllBytes((Join-Path $ScriptsDir 'Sync-Repo.cmd'))

# ---------------------------------------------------------------------------
# check functions
# ---------------------------------------------------------------------------
function Add-Result {
    param([string]$Case, [string]$Name, [bool]$Ok, [string]$Detail)
    [void]$script:Results.Add([pscustomobject]@{ Case = $Case; Name = $Name; Ok = $Ok; Detail = $Detail })
    $mark = 'FAIL'
    if ($Ok) { $mark = 'ok  ' }
    Write-Host ('{0} {1} - {2} {3}' -f $mark, $Case, $Name, $(if ($Ok) { '' } else { '[' + $Detail + ']' }))
}

function Assert-Equal {
    param([string]$Case, [string]$Name, $Expected, $Actual)
    Add-Result $Case $Name ([string]$Expected -ceq [string]$Actual) ('expected "{0}", got "{1}"' -f $Expected, $Actual)
}

function Assert-True {
    param([string]$Case, [string]$Name, [bool]$Cond, [string]$Detail = '')
    Add-Result $Case $Name $Cond $Detail
}

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    return [IO.File]::ReadAllText($Path)
}

# ---------------------------------------------------------------------------
# fixtures: invented repo versions as ZIP files (top folder like GitHub makes it)
# ---------------------------------------------------------------------------
function ConvertTo-Bytes {
    param($Value)
    if ($Value -is [byte[]]) { return ,$Value }
    return ,([Text.Encoding]::UTF8.GetBytes([string]$Value))
}

function New-Zip {
    param([string]$Path, [string]$Top, [hashtable]$Files)
    if (Test-Path -LiteralPath $Path) { Remove-Item -LiteralPath $Path -Force }
    $zip = [IO.Compression.ZipFile]::Open($Path, 'Create')
    try {
        foreach ($k in $Files.Keys) {
            $entry = $zip.CreateEntry($Top + '/' + $k)
            $bytes = ConvertTo-Bytes $Files[$k]
            $s = $entry.Open()
            try { $s.Write($bytes, 0, $bytes.Length) } finally { $s.Dispose() }
        }
    } finally { $zip.Dispose() }
}

function Get-VersionFiles {
    param([int]$V)
    $sha7 = ([string]$V) * 7
    $f = @{}
    $f['Sync-Repo.ps1'] = $script:Ps1Bytes
    $f['Sync-Repo.cmd'] = $script:CmdBytes
    $f['app/version.txt'] = $sha7
    $f['app/Start-Example.cmd'] = (@('@echo off', 'copy /y "%~dp0version.txt" "%~dp0..\run.flag" >nul') -join "`r`n") + "`r`n"
    $f['app/Stop-Example.cmd'] = (@('@echo off', 'del "%~dp0..\run.flag" >nul 2>&1') -join "`r`n") + "`r`n"
    $f['app/main.txt'] = ('main v{0}' -f $V)
    $f['Config/app.config'] = ('default={0}' -f $V)
    $f['docs/readme.txt'] = 'readme'
    $f['Data/seed.txt'] = 'repo seed, must never be applied'
    if ($V -eq 1) { $f['app/old.txt'] = 'old file' }
    if ($V -ge 2) { $f['app/new.txt'] = 'new in v2' }
    if ($V -eq 3) { $f['Sync-Repo.ps1'] = (ConvertTo-Bytes ([Text.Encoding]::UTF8.GetString($script:Ps1Bytes) + "`n# v3 marker`n")) }
    if ($V -eq 4) { $f['app/Start-Example.cmd'] = "@echo off`r`nrem this version does not start anything`r`n" }
    if ($V -eq 6) { $f.Remove('app/version.txt') }
    if ($V -eq 7) { $f['../evil.txt'] = 'must not be written' }
    return $f
}

$script:Sim = [hashtable]::Synchronized(@{ Run = $true; Ready = $false; Head = ('1' * 40); Zips = @{}; ZipMode = 'normal'; InstallDir = '' })
foreach ($v in 1..7) {
    $sha = ([string]$v) * 40
    $zipPath = Join-Path $script:Root ('repo-v{0}.zip' -f $v)
    New-Zip -Path $zipPath -Top ('example-owner-example-repo-' + $sha.Substring(0, 7)) -Files (Get-VersionFiles $v)
    $script:Sim.Zips[$sha] = $zipPath
}

# the simulated source: branch head, ZIP of a commit, and the status of the program of the current case
$serverBlock = {
    param($sim, $port)
    $l = New-Object System.Net.HttpListener
    $l.Prefixes.Add('http://127.0.0.1:' + $port + '/')
    $l.Start()
    $sim.Ready = $true
    try {
        while ($sim.Run) {
            $ar = $l.BeginGetContext($null, $null)
            while (-not $ar.AsyncWaitHandle.WaitOne(200)) { if (-not $sim.Run) { break } }
            if (-not $sim.Run) { break }
            $ctx = $l.EndGetContext($ar)
            $res = $ctx.Response
            $path = $ctx.Request.Url.AbsolutePath
            try {
                $body = $null
                $status = 200
                $type = 'text/plain'
                if ($path -eq '/repos/example-owner/example-repo/branches/main') {
                    $h = [string]$sim.Head
                    $json = '{"commit":{"sha":"' + $h + '","commit":{"message":"subject of ' + $h.Substring(0, 7) + '","committer":{"date":"2026-01-01T00:00:00Z"}}}}'
                    $body = [Text.Encoding]::UTF8.GetBytes($json)
                    $type = 'application/json'
                } elseif ($path -like '/repos/example-owner/example-repo/zipball/*') {
                    $sha = $path.Substring($path.LastIndexOf('/') + 1)
                    if ($sim.ZipMode -eq '404' -or -not $sim.Zips.ContainsKey($sha)) { $status = 404 }
                    else { $body = [IO.File]::ReadAllBytes([string]$sim.Zips[$sha]); $type = 'application/zip' }
                } elseif ($path -eq '/status') {
                    $flag = Join-Path ([string]$sim.InstallDir) 'run.flag'
                    if (Test-Path -LiteralPath $flag) { $body = [IO.File]::ReadAllBytes($flag) }
                    else { $res.Abort(); continue }
                } else { $status = 404 }
                $res.StatusCode = $status
                $res.ContentType = $type
                if ($null -ne $body) { $res.ContentLength64 = $body.Length; $res.OutputStream.Write($body, 0, $body.Length) }
                $res.Close()
            } catch { try { $res.Abort() } catch { } }
        }
    } finally { $l.Stop(); $l.Close() }
}
$script:ServerPs = [powershell]::Create()
[void]$script:ServerPs.AddScript($serverBlock).AddArgument($script:Sim).AddArgument($Port)
$script:ServerHandle = $script:ServerPs.BeginInvoke()
$waited = 0
while (-not $script:Sim.Ready -and $waited -lt 50) { Start-Sleep -Milliseconds 100; $waited++ }
if (-not $script:Sim.Ready) { throw 'The simulated source did not start (port in use?). Use -Port.' }

function Set-Head {
    param([int]$V)
    $script:Sim.Head = ([string]$V) * 40
}

# ---------------------------------------------------------------------------
# cases: one folder per case; install folder = the folder of the script (as the human puts it there)
# ---------------------------------------------------------------------------
function New-Case {
    param([string]$Name, [hashtable]$Override = @{})
    $dir = Join-Path $script:Root $Name
    $inst = Join-Path $dir 'inst'
    $state = Join-Path $dir 'state'
    New-Item -ItemType Directory -Path $inst -Force | Out-Null
    New-Item -ItemType Directory -Path $state -Force | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $inst 'Sync-Repo.ps1'), $script:Ps1Bytes)
    [IO.File]::WriteAllBytes((Join-Path $inst 'Sync-Repo.cmd'), $script:CmdBytes)
    $s = [ordered]@{
        format        = 1
        program       = 'example-app'
        repo          = 'example-owner/example-repo'
        branch        = 'main'
        apiBase       = ('http://127.0.0.1:{0}' -f $Port)
        installDir    = '.'
        requiredFiles = @('app/Start-Example.cmd', 'app/version.txt')
        excludeFiles  = @('*.dat', '*.log')
        stop          = [ordered]@{ file = 'app/Stop-Example.cmd'; timeoutSec = 20 }
        start         = [ordered]@{ file = 'app/Start-Example.cmd'; healthUrl = ('http://127.0.0.1:{0}/status' -f $Port); expect = '{commit7}'; timeoutSec = 12 }
        stateDir      = $state
        keepBackups   = 3
    }
    foreach ($k in $Override.Keys) { $s[$k] = $Override[$k] }
    [IO.File]::WriteAllText((Join-Path $inst 'sync-repo.settings.json'), (ConvertTo-Json $s -Depth 6), (New-Object Text.UTF8Encoding($false)))
    return [pscustomobject]@{ Name = $Name; Dir = $dir; Inst = $inst; State = $state }
}

function Invoke-Sync {
    param($Case, [string[]]$Extra = @())
    $script:Sim.InstallDir = $Case.Inst
    $list = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $Case.Inst 'Sync-Repo.ps1'), '-Settings', (Join-Path $Case.Inst 'sync-repo.settings.json'), '-Yes') + $Extra
    $saved = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = & $script:PsExe @list 2>&1 | Out-String
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $saved }
    return [pscustomobject]@{ Code = $code; Output = $out }
}

function Get-Tree {
    param([string]$Dir)
    $h = @{}
    foreach ($f in (Get-ChildItem -LiteralPath $Dir -Recurse -File)) {
        $rel = $f.FullName.Substring($Dir.Length).TrimStart('\', '/')
        if ($rel -like 'Backup*' -or $rel -eq 'run.flag') { continue }
        $h[$rel] = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
    }
    return $h
}

function ConvertTo-TreeText {
    param($Tree)
    return (($Tree.GetEnumerator() | Sort-Object Name | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value }) -join "`n")
}

function Get-PlanAction {
    param($Case, [string]$Path)
    $plan = ConvertFrom-Json (Read-Text (Join-Path $Case.State 'last-plan.json'))
    foreach ($e in @($plan.entries)) { if ($e.path -eq $Path) { return [string]$e.action } }
    return '(not in plan)'
}

function Get-Installed {
    param($Case)
    $t = Read-Text (Join-Path $Case.Inst 'sync-repo.installed.json')
    if ($null -eq $t) { return $null }
    return (ConvertFrom-Json $t)
}

# a case with version 1 installed
function Install-Base {
    param([string]$Name, [hashtable]$Override = @{})
    $c = New-Case $Name $Override
    Set-Head 1
    $r = Invoke-Sync $c
    if ($r.Code -ne 0) { throw ('Base install of case {0} failed: {1}' -f $Name, $r.Output) }
    return $c
}

function Get-TextOrEmpty {
    param([string]$Path)
    $t = Read-Text $Path
    if ($null -eq $t) { return '(missing)' }
    return $t
}

try {
    # -----------------------------------------------------------------------
    # unit checks: the functions of the script, loaded by dot-sourcing
    # -----------------------------------------------------------------------
    . (Join-Path $ScriptsDir 'Sync-Repo.ps1')
    $u = 'unit'
    $tok1 = 'gh' + 'p_' + 'AbCdEfGhIjKlMnOpQrStUvWx0123456789'
    $tok2 = 'git' + 'hub_pat_' + 'AbCdEfGhIjKlMnOpQrStUvWx_0123456789'
    $script:Secrets = @('invented-secret-value-42')
    $redacted = Protect-LogText ('x {0} y {1} z invented-secret-value-42 Authorization: Bearer abc123 "token": "zzz999" https://user:pw@host/p password=hunter2' -f $tok1, $tok2)
    Assert-True $u 'log redaction removes token patterns' (-not $redacted.Contains($tok1) -and -not $redacted.Contains($tok2)) $redacted
    Assert-True $u 'log redaction removes literal secret, header, json token, url credentials, password' (-not ($redacted -match 'invented-secret|abc123|zzz999|user:pw|hunter2')) $redacted
    $script:Secrets = @()
    Assert-True $u 'safe path: plain' (Test-SafeRelPath 'app/main.txt')
    Assert-True $u 'safe path: dotdot refused' (-not (Test-SafeRelPath '../evil.txt'))
    Assert-True $u 'safe path: dotdot inside refused' (-not (Test-SafeRelPath 'a/../../b'))
    Assert-True $u 'safe path: absolute refused' (-not (Test-SafeRelPath '/etc/x'))
    Assert-True $u 'safe path: drive refused' (-not (Test-SafeRelPath 'C:\x'))
    Assert-True $u 'safe path: empty refused' (-not (Test-SafeRelPath ''))
    Assert-True $u 'loopback: 127.0.0.1 yes' (Test-Loopback 'http://127.0.0.1:1234')
    Assert-True $u 'loopback: https host no' (-not (Test-Loopback 'https://example.org'))
    Assert-True $u 'loopback: http foreign host no' (-not (Test-Loopback 'http://example.org'))
    $tokPath = Join-Path $script:Root 'unit-token.dat'
    $ent = [Text.Encoding]::UTF8.GetBytes('sync-repo/unit')
    Save-Token -Path $tokPath -Token $tok1 -Entropy $ent
    $raw = [IO.File]::ReadAllBytes($tokPath)
    Assert-True $u 'DPAPI file does not hold the token in plain text' (-not ([Text.Encoding]::UTF8.GetString($raw)).Contains($tok1) -and -not ([Text.Encoding]::Unicode.GetString($raw)).Contains($tok1))
    Assert-Equal $u 'DPAPI round trip' $tok1 (Read-StoredToken -Path $tokPath -Entropy $ent)
    Assert-True $u 'DPAPI with other entropy does not open' ($null -eq $(try { Read-StoredToken -Path $tokPath -Entropy ([Text.Encoding]::UTF8.GetBytes('other')) } catch { $null }))

    # -----------------------------------------------------------------------
    # T01 first installation into a folder that holds only the script and the settings
    # -----------------------------------------------------------------------
    $c = New-Case 't01'
    Set-Head 1
    $r = Invoke-Sync $c
    Assert-Equal 't01' 'exit code' 0 $r.Code
    Assert-Equal 't01' 'app/main.txt written' 'main v1' (Get-TextOrEmpty (Join-Path $c.Inst 'app\main.txt'))
    Assert-Equal 't01' 'Config created because it was missing' 'default=1' (Get-TextOrEmpty (Join-Path $c.Inst 'Config\app.config'))
    Assert-True 't01' 'Data/ from the repo is never created' (-not (Test-Path -LiteralPath (Join-Path $c.Inst 'Data')))
    Assert-Equal 't01' 'installed commit recorded' (('1') * 40) ([string](Get-Installed $c).commit)
    Assert-Equal 't01' 'program answers with the new version' '1111111' (Get-TextOrEmpty (Join-Path $c.Inst 'run.flag'))
    Assert-True 't01' 'output says it answers (not only started)' ($r.Output -match 'antwortet') $r.Output
    Assert-True 't01' 'plan file written' (Test-Path -LiteralPath (Join-Path $c.State 'last-plan.json'))

    # T02 a second run finds nothing to do
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c
    Assert-Equal 't02' 'exit code' 0 $r.Code
    Assert-True 't02' 'says current' ($r.Output -match 'aktuell') $r.Output
    Assert-Equal 't02' 'nothing changed' $before (ConvertTo-TreeText (Get-Tree $c.Inst))

    # T03 check mode on an update: plan per file, nothing changed
    Set-Content -LiteralPath (Join-Path $c.Inst 'Config\app.config') -Value 'user=1' -NoNewline
    New-Item -ItemType Directory -Path (Join-Path $c.Inst 'Data') -Force | Out-Null
    Set-Content -LiteralPath (Join-Path $c.Inst 'Data\user.db') -Value 'user data' -NoNewline
    Set-Head 2
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c @('-CheckOnly')
    Assert-Equal 't03' 'exit code' 0 $r.Code
    Assert-Equal 't03' 'check mode changed nothing' $before (ConvertTo-TreeText (Get-Tree $c.Inst))
    Assert-Equal 't03' 'plan: changed file' 'changed' (Get-PlanAction $c 'app/main.txt')
    Assert-Equal 't03' 'plan: new file' 'new' (Get-PlanAction $c 'app/new.txt')
    Assert-Equal 't03' 'plan: same file' 'same' (Get-PlanAction $c 'docs/readme.txt')
    Assert-Equal 't03' 'plan: Config kept (exists)' 'keep' (Get-PlanAction $c 'Config/app.config')
    Assert-Equal 't03' 'plan: Data kept' 'keep' (Get-PlanAction $c 'Data/seed.txt')
    Assert-Equal 't03' 'plan: gone in repo is reported' 'clearout' (Get-PlanAction $c 'app/old.txt')

    # T04 the real update
    $settingsHash = (Get-FileHash -LiteralPath (Join-Path $c.Inst 'sync-repo.settings.json')).Hash
    $r = Invoke-Sync $c
    Assert-Equal 't04' 'exit code' 0 $r.Code
    Assert-Equal 't04' 'changed file replaced' 'main v2' (Get-TextOrEmpty (Join-Path $c.Inst 'app\main.txt'))
    Assert-Equal 't04' 'new file added' 'new in v2' (Get-TextOrEmpty (Join-Path $c.Inst 'app\new.txt'))
    Assert-Equal 't04' 'file gone in repo stays (mirror deletes nothing)' 'old file' (Get-TextOrEmpty (Join-Path $c.Inst 'app\old.txt'))
    Assert-Equal 't04' 'Config of the user untouched' 'user=1' (Get-TextOrEmpty (Join-Path $c.Inst 'Config\app.config'))
    Assert-Equal 't04' 'Data untouched' 'user data' (Get-TextOrEmpty (Join-Path $c.Inst 'Data\user.db'))
    Assert-Equal 't04' 'settings file unchanged' $settingsHash (Get-FileHash -LiteralPath (Join-Path $c.Inst 'sync-repo.settings.json')).Hash
    Assert-Equal 't04' 'installed commit recorded' (('2') * 40) ([string](Get-Installed $c).commit)
    Assert-Equal 't04' 'program answers with the new version' '2222222' (Get-TextOrEmpty (Join-Path $c.Inst 'run.flag'))
    $stamp = ''
    if ($r.Output -match 'Backup\\(\d{8}-\d{6})') { $stamp = $Matches[1] }
    Assert-True 't04' 'backup stamp named in the output' ($stamp -ne '') $r.Output
    Assert-Equal 't04' 'backup holds the old file' 'main v1' (Get-TextOrEmpty (Join-Path $c.Inst ('Backup\' + $stamp + '\app\main.txt')))
    Assert-True 't04' 'journal written' (Test-Path -LiteralPath (Join-Path $c.Inst ('Backup\' + $stamp + '.journal.json')))
    Assert-True 't04' 'staging folder removed' (-not (Test-Path -LiteralPath (Join-Path $c.Inst ('Backup\' + $stamp + '.neu'))))

    # T05 after the update the check finds nothing
    $r = Invoke-Sync $c @('-CheckOnly')
    Assert-True 't05' 'check after the update says current' ($r.Code -eq 0 -and $r.Output -match 'aktuell') $r.Output

    # T06 self-update: the script renews itself first and ends with exit 4
    Set-Head 3
    $before = Get-Tree $c.Inst
    $r = Invoke-Sync $c
    Assert-Equal 't06' 'exit code 4 (start again)' 4 $r.Code
    $after = Get-Tree $c.Inst
    $v3ps1 = (Get-VersionFiles 3)['Sync-Repo.ps1']
    Assert-True 't06' 'own file renewed' ((Get-FileHash -LiteralPath (Join-Path $c.Inst 'Sync-Repo.ps1')).Hash -eq ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($v3ps1)) -replace '-', ''))
    $before.Remove('Sync-Repo.ps1'); $after.Remove('Sync-Repo.ps1')
    Assert-Equal 't06' 'nothing else changed' (ConvertTo-TreeText $before) (ConvertTo-TreeText $after)
    Assert-Equal 't06' 'installed commit not advanced yet' (('2') * 40) ([string](Get-Installed $c).commit)
    $r = Invoke-Sync $c
    Assert-Equal 't06' 'second start: exit code' 0 $r.Code
    Assert-Equal 't06' 'second start: installed commit' (('3') * 40) ([string](Get-Installed $c).commit)

    # T07 a required file is missing in the source: nothing changes
    $c = Install-Base 't07'
    Set-Head 6
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c
    Assert-Equal 't07' 'exit code' 1 $r.Code
    Assert-True 't07' 'names the required file' ($r.Output -match 'Pflichtdatei') $r.Output
    Assert-Equal 't07' 'nothing changed' $before (ConvertTo-TreeText (Get-Tree $c.Inst))

    # T08 the source cannot be loaded (404 on the ZIP): nothing changes, clear message
    $c = Install-Base 't08'
    Set-Head 2
    $script:Sim.ZipMode = '404'
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c
    $script:Sim.ZipMode = 'normal'
    Assert-Equal 't08' 'exit code' 1 $r.Code
    Assert-True 't08' 'message names 404' ($r.Output -match '404') $r.Output
    Assert-Equal 't08' 'nothing changed' $before (ConvertTo-TreeText (Get-Tree $c.Inst))

    # T09 the program cannot be stopped: exit 2, nothing changes
    $c = Install-Base 't09'
    Set-Content -LiteralPath (Join-Path $c.Inst 'app\Stop-Example.cmd') -Value '@echo off'
    Set-Head 2
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c
    Assert-Equal 't09' 'exit code 2' 2 $r.Code
    Assert-Equal 't09' 'nothing changed' $before (ConvertTo-TreeText (Get-Tree $c.Inst))

    # T10 an error while replacing (a target file is held by another process): everything is put back
    $c = Install-Base 't10'
    Set-Head 2
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $lock = New-Object IO.FileStream((Join-Path $c.Inst 'app\version.txt'), [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try { $r = Invoke-Sync $c } finally { $lock.Dispose() }
    Assert-Equal 't10' 'exit code' 1 $r.Code
    Assert-True 't10' 'says the old state is back' ($r.Output -match 'wiederhergestellt') $r.Output
    Assert-Equal 't10' 'tree as before the update' $before (ConvertTo-TreeText (Get-Tree $c.Inst))
    Assert-Equal 't10' 'installed commit still the old one' (('1') * 40) ([string](Get-Installed $c).commit)

    # T11 the program does not answer after the start: exit 3, not reported as started; way back with -Restore
    $c = Install-Base 't11'
    Set-Head 4
    $r = Invoke-Sync $c
    Assert-Equal 't11' 'exit code 3' 3 $r.Code
    Assert-True 't11' 'says it did not answer' ($r.Output -match 'antwortet aber nicht') $r.Output
    $stamp = ''
    if ($r.Output -match 'Backup\\(\d{8}-\d{6})') { $stamp = $Matches[1] }
    $r = Invoke-Sync $c @('-Restore', $stamp)
    Assert-Equal 't11' 'restore: exit code' 0 $r.Code
    Assert-Equal 't11' 'restore: changed file back' 'main v1' (Get-TextOrEmpty (Join-Path $c.Inst 'app\main.txt'))
    Assert-True 't11' 'restore: new file removed' (-not (Test-Path -LiteralPath (Join-Path $c.Inst 'app\new.txt')))
    Assert-Equal 't11' 'restore: installed commit back' (('1') * 40) ([string](Get-Installed $c).commit)
    Assert-Equal 't11' 'restore: old program answers again' '1111111' (Get-TextOrEmpty (Join-Path $c.Inst 'run.flag'))

    # T12 a ZIP with a path that leaves the folder is refused
    $c = Install-Base 't12'
    Set-Head 7
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c
    Assert-Equal 't12' 'exit code' 1 $r.Code
    Assert-True 't12' 'says unsafe path' ($r.Output -match 'Unsicherer Pfad') $r.Output
    Assert-Equal 't12' 'nothing changed' $before (ConvertTo-TreeText (Get-Tree $c.Inst))
    Assert-True 't12' 'nothing written outside' (-not (Test-Path -LiteralPath (Join-Path $c.Inst 'Backup\evil.txt')) -and -not (Test-Path -LiteralPath (Join-Path $c.Inst 'evil.txt')))

    # T13 a second start while a run is active
    $c = New-Case 't13'
    Set-Head 1
    $lockFile = New-Object IO.FileStream((Join-Path $c.State 'sync-repo.lock'), [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try { $r = Invoke-Sync $c } finally { $lockFile.Dispose() }
    Assert-Equal 't13' 'exit code' 1 $r.Code
    Assert-True 't13' 'says another run is active' ($r.Output -match 'anderer Lauf') $r.Output
    Assert-True 't13' 'nothing installed' (-not (Test-Path -LiteralPath (Join-Path $c.Inst 'app')))

    # T14 an apiBase that is neither GitHub nor local is refused (the token would go to a foreign server)
    $c = New-Case 't14' @{ apiBase = 'http://example.invalid' }
    $r = Invoke-Sync $c
    Assert-Equal 't14' 'exit code' 1 $r.Code
    Assert-True 't14' 'names apiBase' ($r.Output -match 'apiBase') $r.Output

    # T15 check mode on a first installation changes nothing
    $c = New-Case 't15'
    Set-Head 1
    $before = ConvertTo-TreeText (Get-Tree $c.Inst)
    $r = Invoke-Sync $c @('-CheckOnly')
    Assert-Equal 't15' 'exit code' 0 $r.Code
    Assert-Equal 't15' 'folder unchanged' $before (ConvertTo-TreeText (Get-Tree $c.Inst))
    Assert-Equal 't15' 'plan: everything new' 'new' (Get-PlanAction $c 'app/main.txt')

    # T16 -NoStart
    $c = New-Case 't16'
    Set-Head 1
    $r = Invoke-Sync $c @('-NoStart')
    Assert-Equal 't16' 'exit code' 0 $r.Code
    Assert-True 't16' 'program not started' (-not (Test-Path -LiteralPath (Join-Path $c.Inst 'run.flag')))
    Assert-Equal 't16' 'files installed' 'main v1' (Get-TextOrEmpty (Join-Path $c.Inst 'app\main.txt'))

    # T17 no token pattern in any log of any case
    $bad = 0
    foreach ($log in (Get-ChildItem -LiteralPath $script:Root -Recurse -Filter 'update.log')) {
        $t = [IO.File]::ReadAllText($log.FullName)
        if ($t -match ('gh' + '[pousr]_[A-Za-z0-9]{8,}') -or $t -match ('git' + 'hub_pat_')) { $bad++ }
    }
    Assert-Equal 't17' 'logs without token patterns' 0 $bad
} finally {
    $script:Sim.Run = $false
    try { [void]$script:ServerPs.EndInvoke($script:ServerHandle) } catch { }
    $script:ServerPs.Dispose()
}

$failed = @($script:Results | Where-Object { -not $_.Ok })
$summary = '{0} checks, {1} failed' -f $script:Results.Count, $failed.Count
Write-Host $summary
$lines = @($script:Results | ForEach-Object { '{0} {1} - {2} {3}' -f $(if ($_.Ok) { 'ok  ' } else { 'FAIL' }), $_.Case, $_.Name, $_.Detail })
$lines += $summary
[IO.File]::WriteAllLines((Join-Path $script:Root 'result.txt'), $lines)
Write-Host ('Result list and case folders: {0}' -f $script:Root)
if (-not $Keep -and $failed.Count -eq 0) {
    foreach ($d in (Get-ChildItem -LiteralPath $script:Root -Directory)) { try { Remove-Item -LiteralPath $d.FullName -Recurse -Force } catch { } }
}
if ($failed.Count -gt 0) { exit 1 }
exit 0
