# =============================================================================
# Sync-Repo.ps1 - brings one branch of a GitHub repo into a local folder and
# keeps it current (skill repo-sync, K4 skills/repo-sync/).
#
# Windows PowerShell 5.1, no extra install. One settings file per program
# (see references/settings.example.json and references/interface.md).
#
# What it does, in this order (rules 3 to 7 and 9 of tool local_updates):
#   1. fix the newest commit of the branch (SHA), never load by branch name
#   2. load the ZIP of exactly that commit, unpack into a staging folder, check
#      it (paths, size, required files)
#   3. show the PLAN per file: new, changed, same, keep, clear-out, warning
#   4. -CheckOnly ends here and changes nothing in the install folder
#   5. renew its own files first (self-update), then end: start it again
#   6. stop the program, back up what is replaced, replace, write the state
#      (on an error everything is rolled back)
#   7. start the program and wait until it answers; only then it is "started"
#
# The access token is asked for hidden, stored with Windows DPAPI for this
# Windows user outside the program folder, and is in no file of the repo, no
# parameter, no log. -ResetToken asks again.
#
# Exit codes: 0 done or already current - 1 error - 2 program still running -
#             3 updated, but the program did not answer - 4 script renewed,
#             start it again.
#
# This file is plain ASCII on purpose (Windows PowerShell 5.1 reads a script
# without BOM as ANSI); messages use ae/oe/ue/ss.
# =============================================================================
[CmdletBinding()]
param(
    # settings file; default: sync-repo.settings.json next to this script
    [string]$Settings = '',
    # show the plan and end; changes nothing in the install folder
    [switch]$CheckOnly,
    # run although the installed commit is the newest
    [switch]$Force,
    # ask for the token again and store it anew
    [switch]$ResetToken,
    # do not start the program after the update
    [switch]$NoStart,
    # carry out the plan without asking
    [switch]$Yes,
    # put the state of an earlier run back (stamp yyyyMMdd-HHmmss of a folder under Backup)
    [string]$Restore = ''
)

$script:ToolVersion = '0.1.0'
$script:ScriptPath = $PSCommandPath
$script:ScriptDir = Split-Path -Parent $PSCommandPath
$script:LibraryMode = ($MyInvocation.InvocationName -eq '.')
$script:ExitCode = 0
$script:LogFile = $null
$script:Secrets = @()
$script:LockStream = $null

# ---------------------------------------------------------------------------
# helpers: errors, log, output
# ---------------------------------------------------------------------------

function New-RunError {
    param([int]$Code, [string]$Message)
    $ex = New-Object System.Exception($Message)
    $ex.Data['code'] = $Code
    return $ex
}

# Removes secrets from a text: the literal secrets of this run and known token patterns.
function Protect-LogText {
    param([string]$Text)
    if ($null -eq $Text) { return '' }
    $t = $Text
    foreach ($s in $script:Secrets) {
        if ($s -and $s.Length -ge 4) { $t = $t.Replace($s, '***') }
    }
    # patterns are assembled so that this file itself holds no token-like text
    $p1 = 'git' + 'hub_pat_[A-Za-z0-9_]{8,}'
    $p2 = 'gh' + '[pousr]_[A-Za-z0-9]{8,}'
    $t = [regex]::Replace($t, $p1, '***')
    $t = [regex]::Replace($t, $p2, '***')
    $t = [regex]::Replace($t, '(?i)(authorization\s*[:=]\s*)(bearer\s+|token\s+|basic\s+)?\S+', '$1***')
    $t = [regex]::Replace($t, '(?i)("?token"?\s*[:=]\s*)"?[^\s",;]+"?', '$1***')
    $t = [regex]::Replace($t, '(?i)(password\s*=\s*)\S+', '$1***')
    $t = [regex]::Replace($t, '(?i)(https?://)[^/@\s]+@', '$1***@')
    return $t
}

function Write-Log {
    param([string]$Level, [string]$Message)
    if (-not $script:LogFile) { return }
    $text = Protect-LogText (([string]$Message) -replace '[\r\n]+', ' | ')
    $line = '{0} {1} {2}' -f (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz'), $Level, $text
    try {
        [IO.File]::AppendAllText($script:LogFile, $line + [Environment]::NewLine, (New-Object Text.UTF8Encoding($false)))
    } catch {
        Write-Host ('WARNUNG: Protokoll nicht schreibbar: {0}' -f (Protect-LogText $_.Exception.Message))
    }
}

function Show {
    param([string]$Text)
    Write-Host (Protect-LogText $Text)
    Write-Log 'INFO' $Text
}

# ---------------------------------------------------------------------------
# helpers: paths and settings
# ---------------------------------------------------------------------------

# A path from the repo or from the settings must be relative, without "..", without a drive.
function Test-SafeRelPath {
    param([string]$Rel)
    if ([string]::IsNullOrWhiteSpace($Rel)) { return $false }
    if ($Rel.StartsWith('/') -or $Rel.StartsWith('\') -or $Rel.Contains(':')) { return $false }
    foreach ($ch in $Rel.ToCharArray()) { if ([int]$ch -lt 32) { return $false } }
    foreach ($seg in ($Rel -split '[\\/]')) {
        if ($seg -eq '..') { return $false }
    }
    return $true
}

function ConvertTo-LocalPath {
    param([string]$Base, [string]$Rel)
    $sep = [string][IO.Path]::DirectorySeparatorChar
    return (Join-Path $Base ($Rel -replace '/', $sep))
}

function Test-Loopback {
    param([string]$Url)
    try { $u = [Uri]$Url } catch { return $false }
    return ($u.Scheme -eq 'http' -and ($u.Host -eq '127.0.0.1' -or $u.Host -eq 'localhost' -or $u.Host -eq '[::1]'))
}

function ConvertTo-UrlPath {
    param([string]$Path)
    $parts = @()
    foreach ($p in ($Path -split '/')) { $parts += [Uri]::EscapeDataString($p) }
    return ($parts -join '/')
}

function Get-OptValue {
    param($Obj, [string]$Name, $Default)
    if ($null -eq $Obj) { return $Default }
    $prop = $Obj.PSObject.Properties[$Name]
    if ($null -eq $prop -or $null -eq $prop.Value) { return $Default }
    if (($prop.Value -is [string]) -and $prop.Value -eq '') { return $Default }
    return $prop.Value
}

function ConvertTo-StringList {
    param($Value)
    $list = New-Object System.Collections.ArrayList
    if ($null -ne $Value) {
        foreach ($v in @($Value)) { if ($null -ne $v -and ([string]$v) -ne '') { [void]$list.Add([string]$v) } }
    }
    return ,$list.ToArray()
}

function ConvertTo-CommandConfig {
    param($Obj, [string]$What)
    if ($null -eq $Obj) { return $null }
    $file = [string](Get-OptValue $Obj 'file' '')
    if ($file -eq '') { return $null }
    if (-not (Test-SafeRelPath $file)) { throw (New-RunError 1 ('Einstellungen: {0}.file ist kein sicherer relativer Pfad.' -f $What)) }
    $cmd = @{
        File       = $file
        Args       = [string](Get-OptValue $Obj 'args' '')
        TimeoutSec = [int](Get-OptValue $Obj 'timeoutSec' 60)
        HealthUrl  = [string](Get-OptValue $Obj 'healthUrl' '')
        Expect     = [string](Get-OptValue $Obj 'expect' '')
    }
    if ($cmd.HealthUrl -ne '' -and -not (Test-Loopback $cmd.HealthUrl)) {
        throw (New-RunError 1 ('Einstellungen: {0}.healthUrl muss eine lokale Adresse sein (http://127.0.0.1:...).' -f $What))
    }
    return $cmd
}

# Reads and checks the settings file; returns a hashtable with every value the run needs.
function Get-SyncConfig {
    param([string]$SettingsPath)
    if (-not (Test-Path -LiteralPath $SettingsPath -PathType Leaf)) {
        throw (New-RunError 1 ('Einstellungsdatei nicht gefunden: {0}' -f $SettingsPath))
    }
    try {
        $text = [IO.File]::ReadAllText($SettingsPath, (New-Object Text.UTF8Encoding($false)))
        $s = ConvertFrom-Json $text
    } catch {
        throw (New-RunError 1 ('Einstellungsdatei nicht lesbar (kein gueltiges JSON?): {0}' -f $_.Exception.Message))
    }
    $formatNo = [int](Get-OptValue $s 'format' 1)
    if ($formatNo -ne 1) { throw (New-RunError 1 ('Einstellungen: format {0} ist unbekannt (dieses Skript kennt format 1).' -f $formatNo)) }
    $program = [string](Get-OptValue $s 'program' '')
    if ($program -notmatch '^[A-Za-z0-9._-]+$') { throw (New-RunError 1 'Einstellungen: program fehlt oder hat unerlaubte Zeichen (erlaubt: Buchstaben, Ziffern, . _ -).') }
    $repoText = [string](Get-OptValue $s 'repo' '')
    if ($repoText -notmatch '^([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)$') { throw (New-RunError 1 'Einstellungen: repo muss die Form <besitzer>/<name> haben.') }
    $owner = $Matches[1]; $repoName = $Matches[2]
    $branch = [string](Get-OptValue $s 'branch' '')
    if ($branch -eq '' -or $branch -match '[\s\\]' -or $branch.Contains('..')) { throw (New-RunError 1 'Einstellungen: branch fehlt oder ist ungueltig.') }

    $apiBase = ([string](Get-OptValue $s 'apiBase' 'https://api.github.com')).TrimEnd('/')
    if ($apiBase -ne 'https://api.github.com' -and -not (Test-Loopback $apiBase)) {
        throw (New-RunError 1 'Einstellungen: apiBase darf nur https://api.github.com oder eine lokale Adresse (http://127.0.0.1:...) sein; der Token geht sonst an einen fremden Server.')
    }

    $repoPath = ([string](Get-OptValue $s 'repoPath' '')).Trim('/', '\')
    if ($repoPath -ne '' -and -not (Test-SafeRelPath $repoPath)) { throw (New-RunError 1 'Einstellungen: repoPath ist kein sicherer relativer Pfad.') }

    $installRaw = [string](Get-OptValue $s 'installDir' '.')
    if ([IO.Path]::IsPathRooted($installRaw)) { $installDir = $installRaw } else { $installDir = Join-Path $script:ScriptDir $installRaw }
    $installDir = [IO.Path]::GetFullPath($installDir).TrimEnd('\', '/')

    $stateRaw = [string](Get-OptValue $s 'stateDir' '')
    if ($stateRaw -ne '') {
        $stateDir = [IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables($stateRaw))
    } else {
        $local = [Environment]::GetFolderPath('LocalApplicationData')
        if ([string]::IsNullOrEmpty($local)) { $local = [IO.Path]::GetTempPath() }
        $stateDir = Join-Path (Join-Path $local 'sync-repo') $program
    }

    $required = ConvertTo-StringList (Get-OptValue $s 'requiredFiles' @())
    foreach ($r in $required) { if (-not (Test-SafeRelPath $r)) { throw (New-RunError 1 ('Einstellungen: requiredFiles enthaelt einen unsicheren Pfad: {0}' -f $r)) } }
    $exDirs = ConvertTo-StringList (Get-OptValue $s 'excludeDirs' @('Data', 'Logs', 'Backup'))
    $exFiles = ConvertTo-StringList (Get-OptValue $s 'excludeFiles' @())
    $cfgDirs = ConvertTo-StringList (Get-OptValue $s 'configDirs' @('Config'))
    $selfFiles = ConvertTo-StringList (Get-OptValue $s 'selfFiles' @('Sync-Repo.ps1', 'Sync-Repo.cmd'))
    foreach ($d in ($exDirs + $cfgDirs + $selfFiles)) { if (-not (Test-SafeRelPath $d)) { throw (New-RunError 1 ('Einstellungen: unsicherer Pfad: {0}' -f $d)) } }
    # Data, Logs and Backup are never touched, whatever the settings say (rule 6)
    foreach ($must in @('Data', 'Logs', 'Backup')) {
        if (-not ($exDirs | Where-Object { $_ -ieq $must })) { $exDirs = @($exDirs) + $must }
    }

    $limits = Get-OptValue $s 'limits' $null
    $cfg = @{
        SettingsPath = [IO.Path]::GetFullPath($SettingsPath)
        Program      = $program
        Owner        = $owner
        RepoName     = $repoName
        Branch       = $branch
        ApiBase      = $apiBase
        RepoPath     = $repoPath
        InstallDir   = $installDir
        StateDir     = $stateDir
        Required     = $required
        ExcludeDirs  = $exDirs
        ExcludeFiles = $exFiles
        ConfigDirs   = $cfgDirs
        SelfFiles    = $selfFiles
        Stop         = (ConvertTo-CommandConfig (Get-OptValue $s 'stop' $null) 'stop')
        Start        = (ConvertTo-CommandConfig (Get-OptValue $s 'start' $null) 'start')
        KeepBackups  = [int](Get-OptValue $s 'keepBackups' 3)
        MaxFiles     = [int](Get-OptValue $limits 'maxFiles' 5000)
        MaxBytes     = [int64](Get-OptValue $limits 'maxTotalMB' 300) * 1MB
        BackupRoot   = (Join-Path $installDir 'Backup')
        StatePath    = (Join-Path $installDir 'sync-repo.installed.json')
        Entropy      = [Text.Encoding]::UTF8.GetBytes('sync-repo/' + $program)
    }
    return $cfg
}

# ---------------------------------------------------------------------------
# helpers: token (DPAPI) and GitHub access
# ---------------------------------------------------------------------------

function Read-StoredToken {
    param([string]$Path, [byte[]]$Entropy)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    Add-Type -AssemblyName System.Security
    $bytes = [IO.File]::ReadAllBytes($Path)
    try {
        $plain = [Security.Cryptography.ProtectedData]::Unprotect($bytes, $Entropy, 'CurrentUser')
    } catch {
        throw (New-RunError 1 'Der gespeicherte Token ist nicht lesbar (anderer Windows-Benutzer oder anderer Rechner). Mit -ResetToken neu eingeben.')
    }
    try { return [Text.Encoding]::UTF8.GetString($plain) }
    finally { [Array]::Clear($plain, 0, $plain.Length) }
}

function Save-Token {
    param([string]$Path, [string]$Token, [byte[]]$Entropy)
    Add-Type -AssemblyName System.Security
    $plain = [Text.Encoding]::UTF8.GetBytes($Token)
    try {
        $enc = [Security.Cryptography.ProtectedData]::Protect($plain, $Entropy, 'CurrentUser')
        $dir = Split-Path -Parent $Path
        if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
        [IO.File]::WriteAllBytes($Path, $enc)
    } finally { [Array]::Clear($plain, 0, $plain.Length) }
}

function Request-Token {
    $secure = Read-Host 'GitHub-Token mit Leserecht fuer das Repo (Eingabe bleibt verdeckt)' -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $t = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    return ([string]$t).Trim()
}

# Returns the token or $null. A local source (test) needs none.
function Get-Token {
    param($Cfg, [bool]$Reset)
    if (Test-Loopback $Cfg.ApiBase) { return $null }
    $path = Join-Path $Cfg.StateDir 'github-token.dat'
    $token = $null
    if (-not $Reset) { $token = Read-StoredToken -Path $path -Entropy $Cfg.Entropy }
    if ([string]::IsNullOrWhiteSpace($token)) {
        Show 'Es ist noch kein Token gespeichert (oder -ResetToken). Er wird nur fuer diesen Windows-Benutzer verschluesselt gespeichert.'
        $token = Request-Token
        if ([string]::IsNullOrWhiteSpace($token)) { throw (New-RunError 1 'Kein Token eingegeben.') }
        Save-Token -Path $path -Token $token -Entropy $Cfg.Entropy
        Show 'Token gespeichert (DPAPI, nur dieser Windows-Benutzer).'
    }
    $script:Secrets += $token
    return $token
}

function New-Headers {
    param([string]$Token)
    $h = @{ 'Accept' = 'application/vnd.github+json' }
    if (-not [string]::IsNullOrWhiteSpace($Token)) { $h['Authorization'] = ('Bearer {0}' -f $Token) }
    return $h
}

function Invoke-Api {
    param([string]$Url, [hashtable]$Headers, [string]$OutFile = '', [int]$TimeoutSec = 60)
    try {
        if ($OutFile -ne '') {
            Invoke-WebRequest -Uri $Url -Headers $Headers -UseBasicParsing -UserAgent 'Sync-Repo' -TimeoutSec $TimeoutSec -OutFile $OutFile | Out-Null
            return ''
        }
        $r = Invoke-WebRequest -Uri $Url -Headers $Headers -UseBasicParsing -UserAgent 'Sync-Repo' -TimeoutSec $TimeoutSec
        return [string]$r.Content
    } catch {
        $code = 0
        $err = $_.Exception.Message
        if ($_.Exception.Response) { try { $code = [int]$_.Exception.Response.StatusCode } catch { $code = 0 } }
        switch ($code) {
            401 { $msg = 'GitHub lehnt den Token ab (401): abgelaufen oder widerrufen. Mit -ResetToken neu eingeben.' }
            403 { $msg = 'GitHub verweigert den Zugriff (403): Token ohne Leserecht, gesperrt oder Abruf-Limit erreicht.' }
            404 { $msg = 'Repo oder Zweig nicht gefunden (404) - oder der Token hat keinen Zugriff (GitHub meldet das auch als 404).' }
            0   { $msg = ('Keine Verbindung zur Quelle: {0}' -f $err) }
            default { $msg = ('GitHub-Fehler {0}: {1}' -f $code, $err) }
        }
        throw (New-RunError 1 $msg)
    }
}

function Get-BranchHead {
    param($Cfg, [hashtable]$Headers)
    $url = '{0}/repos/{1}/{2}/branches/{3}' -f $Cfg.ApiBase, $Cfg.Owner, $Cfg.RepoName, (ConvertTo-UrlPath $Cfg.Branch)
    $json = ConvertFrom-Json (Invoke-Api -Url $url -Headers $Headers)
    $sha = [string]$json.commit.sha
    if ($sha -notmatch '^[0-9a-f]{40}$') { throw (New-RunError 1 'Die Antwort der Quelle enthaelt keinen gueltigen Commit.') }
    $subject = (([string]$json.commit.commit.message) -split '[\r\n]+')[0]
    $date = $json.commit.commit.committer.date
    if ($date -is [DateTime]) { $date = $date.ToString('yyyy-MM-ddTHH:mm:ssK') }
    return [pscustomobject]@{ Sha = $sha; Subject = $subject; Date = [string]$date }
}

# ---------------------------------------------------------------------------
# helpers: state, source files, plan
# ---------------------------------------------------------------------------

function Read-InstalledState {
    param($Cfg)
    if (-not (Test-Path -LiteralPath $Cfg.StatePath -PathType Leaf)) { return $null }
    try { return (ConvertFrom-Json ([IO.File]::ReadAllText($Cfg.StatePath, (New-Object Text.UTF8Encoding($false))))) }
    catch { return $null }
}

function Write-TextFile {
    param([string]$Path, [string]$Text)
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    [IO.File]::WriteAllText($Path, $Text, (New-Object Text.UTF8Encoding($false)))
}

function Get-Sha256 {
    param([string]$Path)
    return ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant())
}

# Checks the ZIP (every used entry) and unpacks it below $Dest without the top folder of the ZIP.
# Rejects: paths with "..", absolute paths, drives, links, duplicate targets (also by case), too many or too large files.
# Returns the list of @{ Path; Sha }.
function Expand-SourceZip {
    param([string]$ZipPath, [string]$Dest, $Cfg)
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($ZipPath)
    $result = New-Object System.Collections.ArrayList
    try {
        $used = New-Object System.Collections.ArrayList
        $seen = @{}
        $total = [int64]0
        $prefix = ''
        if ($Cfg.RepoPath -ne '') { $prefix = $Cfg.RepoPath.Replace('\', '/') + '/' }
        foreach ($e in $zip.Entries) {
            $name = [string]$e.FullName
            if ($name.EndsWith('/')) { continue }
            $slash = $name.IndexOf('/')
            if ($slash -lt 1) { throw (New-RunError 1 ('Unerwarteter Eintrag im ZIP (ohne Ordner): {0}' -f $name)) }
            $rel = $name.Substring($slash + 1)
            if ($prefix -ne '') {
                if (-not $rel.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { continue }
                $rel = $rel.Substring($prefix.Length)
            }
            if (-not (Test-SafeRelPath $rel)) { throw (New-RunError 1 ('Unsicherer Pfad im ZIP, Lauf abgebrochen: {0}' -f $rel)) }
            if ($null -ne $e.PSObject.Properties['ExternalAttributes']) {
                $mode = ([int]$e.ExternalAttributes -shr 16) -band 0xF000
                if ($mode -eq 0xA000) { throw (New-RunError 1 ('Verknuepfung (Link) im ZIP, Lauf abgebrochen: {0}' -f $rel)) }
            }
            $key = $rel.ToLowerInvariant()
            if ($seen.ContainsKey($key)) { throw (New-RunError 1 ('Doppelter Zielpfad im ZIP (auch Gross/Klein), Lauf abgebrochen: {0}' -f $rel)) }
            $seen[$key] = $true
            $total += [int64]$e.Length
            [void]$used.Add(@{ Entry = $e; Rel = $rel })
        }
        if ($used.Count -gt $Cfg.MaxFiles) { throw (New-RunError 1 ('Zu viele Dateien im ZIP ({0}, Grenze {1}).' -f $used.Count, $Cfg.MaxFiles)) }
        if ($total -gt $Cfg.MaxBytes) { throw (New-RunError 1 ('ZIP zu gross entpackt ({0} MB, Grenze {1} MB).' -f [int]($total / 1MB), [int]($Cfg.MaxBytes / 1MB))) }
        $destFull = [IO.Path]::GetFullPath($Dest).TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
        foreach ($u in $used) {
            $target = ConvertTo-LocalPath $Dest $u.Rel
            if (-not ([IO.Path]::GetFullPath($target)).StartsWith($destFull, [StringComparison]::OrdinalIgnoreCase)) {
                throw (New-RunError 1 ('Pfad verlaesst den Zielordner, Lauf abgebrochen: {0}' -f $u.Rel))
            }
            $dir = Split-Path -Parent $target
            if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
            $in = $u.Entry.Open()
            try {
                $out = [IO.File]::Create($target)
                try { $in.CopyTo($out) } finally { $out.Dispose() }
            } finally { $in.Dispose() }
            [void]$result.Add(@{ Path = $u.Rel; Sha = (Get-Sha256 $target) })
        }
    } finally { $zip.Dispose() }
    return ,$result.ToArray()
}

# Why a repo file must not be written by the update; '' if it may be.
function Get-KeepReason {
    param([string]$Rel, $Cfg, [hashtable]$ConfigPresent)
    $low = $Rel.ToLowerInvariant()
    foreach ($d in $Cfg.ExcludeDirs) {
        $dl = $d.Replace('\', '/').Trim('/').ToLowerInvariant()
        if ($low -eq $dl -or $low.StartsWith($dl + '/')) { return ('Ordner {0} wird nie angefasst' -f $d) }
    }
    $leaf = ($low -split '/')[-1]
    foreach ($p in $Cfg.ExcludeFiles) {
        $pl = $p.ToLowerInvariant()
        if ($leaf -like $pl -or $low -like $pl) { return ('ausgenommen ({0})' -f $p) }
    }
    $full = [IO.Path]::GetFullPath((ConvertTo-LocalPath $Cfg.InstallDir $Rel))
    if ($full -ieq $Cfg.SettingsPath) { return 'lokale Einstellungsdatei' }
    if ($full -ieq [IO.Path]::GetFullPath($Cfg.StatePath)) { return 'Stand dieses Werkzeugs' }
    foreach ($d in $Cfg.ConfigDirs) {
        $dl = $d.Replace('\', '/').Trim('/').ToLowerInvariant()
        if ($low -eq $dl -or $low.StartsWith($dl + '/')) {
            if ($ConfigPresent[$dl]) { return ('{0} ist schon da - wird nur angelegt, wenn es fehlt' -f $d) }
        }
    }
    return ''
}

# The plan per file (local_updates rule 4): new, changed, same, keep, clear-out, warning.
function New-Plan {
    param($Cfg, $NewFiles, $Installed, [bool]$SelfEnabled, $Head)
    $entries = New-Object System.Collections.ArrayList
    $configPresent = @{}
    foreach ($d in $Cfg.ConfigDirs) {
        $dl = $d.Replace('\', '/').Trim('/').ToLowerInvariant()
        $configPresent[$dl] = (Test-Path -LiteralPath (ConvertTo-LocalPath $Cfg.InstallDir $d) -PathType Container)
    }
    $selfSet = @{}
    if ($SelfEnabled) { foreach ($s in $Cfg.SelfFiles) { $selfSet[$s.ToLowerInvariant()] = $true } }
    $newSet = @{}
    foreach ($f in $NewFiles) {
        $rel = $f.Path
        $newSet[$rel.ToLowerInvariant()] = $true
        $isSelf = $selfSet.ContainsKey($rel.ToLowerInvariant())
        $local = ConvertTo-LocalPath $Cfg.InstallDir $rel
        $keep = Get-KeepReason -Rel $rel -Cfg $Cfg -ConfigPresent $configPresent
        if ($keep -ne '') { $action = 'keep'; $why = $keep }
        elseif (-not (Test-Path -LiteralPath $local -PathType Leaf)) { $action = 'new'; $why = '' }
        else {
            try {
                if ((Get-Sha256 $local) -eq $f.Sha) { $action = 'same'; $why = '' }
                else { $action = 'changed'; $why = '' }
            } catch { $action = 'changed'; $why = 'lokal nicht lesbar (gesperrt?)' }
        }
        if ($isSelf -and ($action -eq 'new' -or $action -eq 'changed')) { $why = ('Selbst-Update, wird zuerst erneuert' + $(if ($why) { ' - ' + $why } else { '' })) }
        [void]$entries.Add([pscustomobject]@{ Path = $rel; Action = $action; Reason = $why; Sha = $f.Sha; Self = ($isSelf -and ($action -eq 'new' -or $action -eq 'changed')) })
    }
    # files of the earlier run that the repo no longer has: reported, never deleted (type mirror)
    if ($null -ne $Installed -and $null -ne $Installed.files) {
        foreach ($old in @($Installed.files)) {
            $op = [string]$old.path
            if ($op -ne '' -and -not $newSet.ContainsKey($op.ToLowerInvariant())) {
                [void]$entries.Add([pscustomobject]@{ Path = $op; Action = 'clearout'; Reason = 'entfaellt im Repo - bleibt liegen (der Typ Spiegel loescht nichts)'; Sha = ''; Self = $false })
            }
        }
    }
    foreach ($r in $Cfg.Required) {
        if (-not $newSet.ContainsKey($r.ToLowerInvariant())) {
            [void]$entries.Add([pscustomobject]@{ Path = $r; Action = 'warning'; Reason = 'Pflichtdatei fehlt in der Quelle'; Sha = ''; Self = $false })
        }
    }
    if (-not $SelfEnabled) {
        [void]$entries.Add([pscustomobject]@{ Path = '(Skript)'; Action = 'warning'; Reason = 'Selbst-Update aus: das Skript liegt nicht im Installationsordner oder nicht in selfFiles'; Sha = ''; Self = $false })
    }
    $sorted = @($entries | Sort-Object Path)
    return [pscustomobject]@{
        Program   = $Cfg.Program
        Commit    = $Head.Sha
        Subject   = $Head.Subject
        CreatedAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
        Entries   = $sorted
    }
}

function Get-PlanCount {
    param($Plan, [string]$Action)
    return @($Plan.Entries | Where-Object { $_.Action -eq $Action }).Count
}

function Show-Plan {
    param($Plan)
    Show ('Plan fuer Stand {0} "{1}":' -f $Plan.Commit.Substring(0, 7), $Plan.Subject)
    Show ('  neu {0} - geaendert {1} - gleich {2} - bleibt {3} - entfaellt im Repo {4} - Warnungen {5}' -f (Get-PlanCount $Plan 'new'), (Get-PlanCount $Plan 'changed'), (Get-PlanCount $Plan 'same'), (Get-PlanCount $Plan 'keep'), (Get-PlanCount $Plan 'clearout'), (Get-PlanCount $Plan 'warning'))
    $names = @{ new = 'neu'; changed = 'geaendert'; keep = 'bleibt'; clearout = 'entfaellt'; warning = 'WARNUNG' }
    $shown = 0
    foreach ($e in $Plan.Entries) {
        if ($e.Action -eq 'same') { continue }
        $shown++
        if ($shown -le 200) {
            $line = '  {0,-10} {1}' -f $names[$e.Action], $e.Path
            if ($e.Reason) { $line += ('   [{0}]' -f $e.Reason) }
            Show $line
        }
    }
    if ($shown -gt 200) { Show ('  ... und {0} weitere (alle in last-plan.json)' -f ($shown - 200)) }
}

function Write-PlanFile {
    param($Cfg, $Plan)
    $obj = [ordered]@{
        program   = $Plan.Program
        commit    = $Plan.Commit
        subject   = $Plan.Subject
        createdAt = $Plan.CreatedAt
        entries   = @($Plan.Entries | ForEach-Object { [ordered]@{ path = $_.Path; action = $_.Action; reason = $_.Reason } })
    }
    Write-TextFile (Join-Path $Cfg.StateDir 'last-plan.json') (ConvertTo-Json $obj -Depth 5)
}

# ---------------------------------------------------------------------------
# helpers: program (stop, start, answer)
# ---------------------------------------------------------------------------

# True if anything answers at the address (any HTTP status counts: somebody listens).
function Test-Listening {
    param([string]$Url)
    try {
        Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 4 | Out-Null
        return $true
    } catch {
        if ($_.Exception.Response) { return $true }
        return $false
    }
}

# True if the program answers with status 200 and, if given, with the expected text.
function Test-ProgramAnswers {
    param([string]$Url, [string]$Expect)
    try {
        $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 4
        if ($r.StatusCode -ne 200) { return $false }
        if ($Expect -ne '' -and -not ([string]$r.Content).Contains($Expect)) { return $false }
        return $true
    } catch { return $false }
}

function Expand-Placeholders {
    param([string]$Text, [string]$Commit)
    return $Text.Replace('{commit}', $Commit).Replace('{commit7}', $Commit.Substring(0, 7))
}

function Invoke-ProgramCommand {
    param($Cfg, $Cmd, [string]$What, [bool]$Wait)
    $file = ConvertTo-LocalPath $Cfg.InstallDir $Cmd.File
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw (New-RunError 1 ('{0}: Datei nicht gefunden: {1}' -f $What, $Cmd.File)) }
    $sp = @{ FilePath = $file; WorkingDirectory = $Cfg.InstallDir; PassThru = $true }
    if ($Cmd.Args -ne '') { $sp['ArgumentList'] = $Cmd.Args }
    if ($Wait) { $sp['WindowStyle'] = 'Hidden' }
    $p = Start-Process @sp
    if ($Wait) {
        if (-not $p.WaitForExit($Cmd.TimeoutSec * 1000)) { throw (New-RunError 2 ('{0} ist nach {1} s nicht fertig.' -f $What, $Cmd.TimeoutSec)) }
    }
}

# Rule 5/9: the program must not run while files are replaced.
function Stop-Program {
    param($Cfg)
    $url = ''
    if ($null -ne $Cfg.Start) { $url = $Cfg.Start.HealthUrl }
    if ($url -eq '' -and $null -ne $Cfg.Stop) { $url = $Cfg.Stop.HealthUrl }
    $stopFile = ''
    if ($null -ne $Cfg.Stop) { $stopFile = ConvertTo-LocalPath $Cfg.InstallDir $Cfg.Stop.File }
    if ($stopFile -ne '' -and -not (Test-Path -LiteralPath $stopFile -PathType Leaf)) {
        Show 'Stopp-Skript noch nicht vorhanden (Erstinstallation) - es gibt nichts zu beenden.'
    } elseif ($stopFile -ne '') {
        Show 'Programm wird beendet ...'
        Invoke-ProgramCommand -Cfg $Cfg -Cmd $Cfg.Stop -What 'Stopp-Skript' -Wait $true
        if ($url -ne '') {
            $deadline = (Get-Date).AddSeconds($Cfg.Stop.TimeoutSec)
            while ((Test-Listening $url) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 1 }
        }
    }
    if ($url -ne '' -and (Test-Listening $url)) {
        throw (New-RunError 2 'Das Programm laeuft noch (es antwortet unter der healthUrl). Zuerst beenden, dann erneut starten. Nichts wurde geaendert.')
    }
    if ($url -eq '' -and $null -eq $Cfg.Stop) {
        Show 'Hinweis: weder Stopp-Skript noch healthUrl in den Einstellungen - ob das Programm laeuft, wird nicht geprueft.'
    }
}

# Rule 5: "started" only after the program answers.  Returns 'answers', 'silent' or 'unconfirmed'.
function Start-Program {
    param($Cfg, [string]$Commit)
    if ($null -eq $Cfg.Start) { return 'unconfirmed' }
    Show 'Programm wird gestartet ...'
    Invoke-ProgramCommand -Cfg $Cfg -Cmd $Cfg.Start -What 'Start-Skript' -Wait $false
    if ($Cfg.Start.HealthUrl -eq '') { return 'unconfirmed' }
    $expect = Expand-Placeholders $Cfg.Start.Expect $Commit
    $deadline = (Get-Date).AddSeconds($Cfg.Start.TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        if (Test-ProgramAnswers -Url $Cfg.Start.HealthUrl -Expect $expect) { return 'answers' }
        Start-Sleep -Seconds 2
    }
    return 'silent'
}

# ---------------------------------------------------------------------------
# helpers: journal, rollback, backups
# ---------------------------------------------------------------------------

function Write-Journal {
    param([string]$Path, $Journal)
    Write-TextFile $Path (ConvertTo-Json $Journal -Depth 5)
}

# Puts the state of a journal back: created files out, replaced files from the backup, state file as it was.
function Undo-Journal {
    param($Cfg, $Journal, [string]$BackupDir)
    $created = @($Journal.created)
    [array]::Reverse($created)
    foreach ($rel in $created) {
        if (-not $rel) { continue }
        $p = ConvertTo-LocalPath $Cfg.InstallDir $rel
        if (Test-Path -LiteralPath $p -PathType Leaf) { Remove-Item -LiteralPath $p -Force }
    }
    $replaced = @($Journal.replaced)
    [array]::Reverse($replaced)
    foreach ($rel in $replaced) {
        if (-not $rel) { continue }
        $src = ConvertTo-LocalPath $BackupDir $rel
        $dst = ConvertTo-LocalPath $Cfg.InstallDir $rel
        if (Test-Path -LiteralPath $src -PathType Leaf) { [IO.File]::Copy($src, $dst, $true) }
    }
    $stateBackup = Join-Path $BackupDir 'sync-repo.installed.json'
    if (Test-Path -LiteralPath $stateBackup -PathType Leaf) { [IO.File]::Copy($stateBackup, $Cfg.StatePath, $true) }
    elseif (-not [bool]$Journal.hadState -and (Test-Path -LiteralPath $Cfg.StatePath -PathType Leaf)) { Remove-Item -LiteralPath $Cfg.StatePath -Force }
}

# Keeps the newest $Keep backup folders (and their journals); 0 keeps all. Only folders named by a stamp.
function Remove-OldBackups {
    param([string]$Root, [int]$Keep)
    if ($Keep -le 0 -or -not (Test-Path -LiteralPath $Root -PathType Container)) { return }
    $dirs = @(Get-ChildItem -LiteralPath $Root -Directory | Where-Object { $_.Name -match '^\d{8}-\d{6}$' } | Sort-Object Name -Descending)
    if ($dirs.Count -le $Keep) { return }
    for ($i = $Keep; $i -lt $dirs.Count; $i++) {
        $d = $dirs[$i]
        Remove-Item -LiteralPath $d.FullName -Recurse -Force
        $j = Join-Path $Root ($d.Name + '.journal.json')
        if (Test-Path -LiteralPath $j) { Remove-Item -LiteralPath $j -Force }
        Write-Log 'INFO' ('alte Sicherung entfernt: {0}' -f $d.Name)
    }
}

function Enter-RunLock {
    param([string]$Path)
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    try { $script:LockStream = [IO.File]::Open($Path, 'OpenOrCreate', 'ReadWrite', 'None') }
    catch { throw (New-RunError 1 'Ein anderer Lauf dieses Programms ist noch aktiv (Sperrdatei belegt).') }
}

function Exit-RunLock {
    if ($null -ne $script:LockStream) { try { $script:LockStream.Dispose() } catch { } ; $script:LockStream = $null }
}

# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------

function Invoke-Restore {
    param($Cfg, [string]$Stamp, [bool]$NoStartOpt)
    if ($Stamp -notmatch '^\d{8}-\d{6}$') { throw (New-RunError 1 'Restore: erwartet wird ein Zeitstempel der Form yyyyMMdd-HHmmss (Ordner unter Backup).') }
    $journalPath = Join-Path $Cfg.BackupRoot ($Stamp + '.journal.json')
    $backupDir = Join-Path $Cfg.BackupRoot $Stamp
    if (-not (Test-Path -LiteralPath $journalPath -PathType Leaf)) { throw (New-RunError 1 ('Restore: kein Journal fuer {0}.' -f $Stamp)) }
    $journal = ConvertFrom-Json ([IO.File]::ReadAllText($journalPath, (New-Object Text.UTF8Encoding($false))))
    $url = ''
    if ($null -ne $Cfg.Start) { $url = $Cfg.Start.HealthUrl }
    if ($url -ne '' -and (Test-Listening $url)) { throw (New-RunError 2 'Das Programm laeuft noch. Zuerst beenden, dann -Restore erneut.') }
    Show ('Stand {0} wird zurueckgesetzt ...' -f $Stamp)
    Undo-Journal -Cfg $Cfg -Journal $journal -BackupDir $backupDir
    Show 'Dateien zurueckgesetzt.'
    if (-not $NoStartOpt -and $null -ne $Cfg.Start -and [string]$journal.previousCommit -match '^[0-9a-f]{40}$') {
        $res = Start-Program -Cfg $Cfg -Commit ([string]$journal.previousCommit)
        if ($res -eq 'answers') { Show 'Programm gestartet und antwortet.' }
        elseif ($res -eq 'silent') { Show 'WARNUNG: Programm gestartet, es antwortet aber nicht.'; $script:ExitCode = 3 }
        else { Show 'Programm gestartet (Antwort NICHT geprueft: keine healthUrl).' }
    }
}

function Invoke-Run {
    param([hashtable]$Opt)
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }

    $settingsPath = $Opt.Settings
    if ($settingsPath -eq '') { $settingsPath = Join-Path $script:ScriptDir 'sync-repo.settings.json' }
    $cfg = Get-SyncConfig -SettingsPath $settingsPath

    if (-not (Test-Path -LiteralPath $cfg.StateDir)) { New-Item -ItemType Directory -Path $cfg.StateDir -Force | Out-Null }
    $script:LogFile = Join-Path $cfg.StateDir 'update.log'
    Enter-RunLock (Join-Path $cfg.StateDir 'sync-repo.lock')
    Show ('Sync-Repo {0} - Programm {1} - Zweig {2} - Ziel {3}' -f $script:ToolVersion, $cfg.Program, $cfg.Branch, $cfg.InstallDir)

    if ($Opt.Restore -ne '') { Invoke-Restore -Cfg $cfg -Stamp $Opt.Restore -NoStartOpt $Opt.NoStart; return }

    if (-not (Test-Path -LiteralPath $cfg.InstallDir -PathType Container)) { New-Item -ItemType Directory -Path $cfg.InstallDir -Force | Out-Null }

    # 1. token and the fixed state of the source
    $token = Get-Token -Cfg $cfg -Reset $Opt.ResetToken
    $headers = New-Headers $token
    $head = Get-BranchHead -Cfg $cfg -Headers $headers
    $installed = Read-InstalledState $cfg
    Show ('Stand im Repo: {0} "{1}" ({2})' -f $head.Sha.Substring(0, 7), $head.Subject, $head.Date)
    if ($null -ne $installed -and [string]$installed.commit -eq $head.Sha -and -not $Opt.Force) {
        Show 'Das Programm ist aktuell. Nichts zu tun.'
        return
    }
    if ($null -ne $installed) { Show ('Installiert: {0}' -f ([string]$installed.commit).Substring(0, [Math]::Min(7, ([string]$installed.commit).Length))) }
    else { Show 'Installiert: noch nichts (Erstinstallation).' }

    $stamp = (Get-Date).ToString('yyyyMMdd-HHmmss')
    $stage = ''
    $zipPath = Join-Path $cfg.StateDir ('download-' + $stamp + '.zip')
    $stageIsTemp = $Opt.CheckOnly
    if ($stageIsTemp) { $stage = Join-Path ([IO.Path]::GetTempPath()) ('sync-repo-' + [guid]::NewGuid().ToString('N')) }
    else { $stage = Join-Path $cfg.BackupRoot ($stamp + '.neu') }
    try {
        # 2. load exactly that commit, unpack, check
        New-Item -ItemType Directory -Path $stage -Force | Out-Null
        Show 'Quelle wird geladen ...'
        $zipUrl = '{0}/repos/{1}/{2}/zipball/{3}' -f $cfg.ApiBase, $cfg.Owner, $cfg.RepoName, $head.Sha
        Invoke-Api -Url $zipUrl -Headers $headers -OutFile $zipPath -TimeoutSec 600 | Out-Null
        $newFiles = Expand-SourceZip -ZipPath $zipPath -Dest $stage -Cfg $cfg
        Show ('{0} Dateien geladen und geprueft.' -f @($newFiles).Count)
        $newIndex = @{}
        foreach ($f in $newFiles) { $newIndex[$f.Path.ToLowerInvariant()] = $f }
        foreach ($r in $cfg.Required) {
            if (-not $newIndex.ContainsKey($r.ToLowerInvariant())) { throw (New-RunError 1 ('Pflichtdatei fehlt in der Quelle: {0}. Nichts wurde geaendert.' -f $r)) }
        }

        # 3. plan per file
        $selfEnabled = $false
        foreach ($s in $cfg.SelfFiles) {
            if ($s -imatch '\.ps1$' -and ([IO.Path]::GetFullPath((ConvertTo-LocalPath $cfg.InstallDir $s)) -ieq [IO.Path]::GetFullPath($script:ScriptPath))) { $selfEnabled = $true }
        }
        $plan = New-Plan -Cfg $cfg -NewFiles $newFiles -Installed $installed -SelfEnabled $selfEnabled -Head $head
        $planTime = Get-Date
        Show-Plan $plan
        Write-PlanFile -Cfg $cfg -Plan $plan

        # 4. check mode ends here
        if ($Opt.CheckOnly) {
            Show 'Pruefmodus: nichts im Installationsordner geaendert.'
            return
        }

        $toApply = @($plan.Entries | Where-Object { ($_.Action -eq 'new' -or $_.Action -eq 'changed') -and -not $_.Self })
        $selfEntries = @($plan.Entries | Where-Object { $_.Self })
        $needStopStart = ($toApply.Count -gt 0)

        # 5. confirmation; a plan applies once and for 1 h at most
        if (-not $Opt.Yes) {
            $answer = Read-Host 'Plan umsetzen? (j/N)'
            if ($answer -notmatch '^(j|ja|y|yes)$') { Show 'Abgebrochen - nichts geaendert.'; return }
        }
        if (((Get-Date) - $planTime).TotalMinutes -gt 60) { throw (New-RunError 1 'Der Plan ist aelter als 1 Stunde und gilt nicht mehr. Bitte erneut starten.') }

        # 6. self-update first (rule 7), then end
        if ($selfEntries.Count -gt 0) {
            $selfBackup = Join-Path (Join-Path $cfg.BackupRoot $stamp) '_self'
            foreach ($e in $selfEntries) {
                $dst = ConvertTo-LocalPath $cfg.InstallDir $e.Path
                if (Test-Path -LiteralPath $dst -PathType Leaf) {
                    $bk = ConvertTo-LocalPath $selfBackup $e.Path
                    $bkDir = Split-Path -Parent $bk
                    if (-not (Test-Path -LiteralPath $bkDir)) { New-Item -ItemType Directory -Path $bkDir -Force | Out-Null }
                    [IO.File]::Copy($dst, $bk, $true)
                }
                [IO.File]::Copy((ConvertTo-LocalPath $stage $e.Path), $dst, $true)
                if ((Get-Sha256 $dst) -ne $e.Sha) { throw (New-RunError 1 ('Selbst-Update: Pruefsumme nach dem Schreiben stimmt nicht: {0}' -f $e.Path)) }
                Show ('Selbst-Update: {0} erneuert.' -f $e.Path)
            }
            Show 'Das Skript hat sich erneuert. Bitte Sync-Repo.cmd erneut starten; erst dann wird das Programm aktualisiert.'
            $script:ExitCode = 4
            return
        }

        $journalPath = Join-Path $cfg.BackupRoot ($stamp + '.journal.json')
        $backupDir = Join-Path $cfg.BackupRoot $stamp
        $journal = [ordered]@{
            stamp          = $stamp
            status         = 'planned'
            previousCommit = $(if ($null -ne $installed) { [string]$installed.commit } else { '' })
            newCommit      = $head.Sha
            hadState       = ($null -ne $installed)
            created        = @($toApply | Where-Object { $_.Action -eq 'new' } | ForEach-Object { $_.Path })
            replaced       = @($toApply | Where-Object { $_.Action -eq 'changed' } | ForEach-Object { $_.Path })
        }

        # 7. stop the program, back up, replace, write the state (rollback on every error)
        if ($needStopStart) { Stop-Program -Cfg $cfg }
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        Write-Journal $journalPath $journal
        try {
            foreach ($rel in $journal.replaced) {
                $src = ConvertTo-LocalPath $cfg.InstallDir $rel
                $bk = ConvertTo-LocalPath $backupDir $rel
                $bkDir = Split-Path -Parent $bk
                if (-not (Test-Path -LiteralPath $bkDir)) { New-Item -ItemType Directory -Path $bkDir -Force | Out-Null }
                [IO.File]::Copy($src, $bk, $true)
                if ((Get-Sha256 $bk) -ne (Get-Sha256 $src)) { throw ('Sicherung stimmt nicht: {0}' -f $rel) }
            }
            if ($null -ne $installed -and (Test-Path -LiteralPath $cfg.StatePath -PathType Leaf)) {
                [IO.File]::Copy($cfg.StatePath, (Join-Path $backupDir 'sync-repo.installed.json'), $true)
            }
            Show ('Sicherung angelegt: Backup\{0}' -f $stamp)
            $journal.status = 'applying'
            Write-Journal $journalPath $journal
            foreach ($e in $toApply) {
                $dst = ConvertTo-LocalPath $cfg.InstallDir $e.Path
                $dir = Split-Path -Parent $dst
                if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
                [IO.File]::Copy((ConvertTo-LocalPath $stage $e.Path), $dst, $true)
                if ((Get-Sha256 $dst) -ne $e.Sha) { throw ('Pruefsumme nach dem Schreiben stimmt nicht: {0}' -f $e.Path) }
            }
            $stateObj = [ordered]@{
                format     = 1
                commit     = $head.Sha
                date       = $head.Date
                subject    = $head.Subject
                appliedAt  = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
                toolVersion = $script:ToolVersion
                files      = @($newFiles | ForEach-Object { [ordered]@{ path = $_.Path; sha256 = $_.Sha } })
            }
            Write-TextFile $cfg.StatePath (ConvertTo-Json $stateObj -Depth 5)
            $journal.status = 'applied'
            Write-Journal $journalPath $journal
        } catch {
            $why = $_.Exception.Message
            Show ('FEHLER beim Ersetzen: {0}' -f $why)
            Show 'Alles wird zurueckgesetzt ...'
            try { Undo-Journal -Cfg $cfg -Journal (New-Object psobject -Property $journal) -BackupDir $backupDir; $journal.status = 'rolled-back' }
            catch { $journal.status = 'rollback-failed'; Show ('FEHLER beim Zuruecksetzen: {0}. Stand der Sicherung: Backup\{1}' -f $_.Exception.Message, $stamp) }
            Write-Journal $journalPath $journal
            if ($journal.status -eq 'rolled-back' -and $needStopStart -and -not $Opt.NoStart -and $null -ne $cfg.Start -and [string]$journal.previousCommit -match '^[0-9a-f]{40}$') {
                try {
                    $back = Start-Program -Cfg $cfg -Commit ([string]$journal.previousCommit)
                    if ($back -eq 'answers') { Show 'Der alte Stand laeuft wieder und antwortet.' }
                    else { Show 'WARNUNG: Der alte Stand wurde gestartet, Antwort nicht bestaetigt.' }
                } catch { Show ('WARNUNG: Der alte Stand konnte nicht gestartet werden: {0}' -f $_.Exception.Message) }
            }
            throw (New-RunError 1 ('Update abgebrochen: {0}. Der alte Stand ist {1}.' -f $why, $(if ($journal.status -eq 'rolled-back') { 'wiederhergestellt' } else { 'NICHT sicher wiederhergestellt' })))
        }
        Show ('Dateien ersetzt: {0} neu, {1} geaendert.' -f @($journal.created).Count, @($journal.replaced).Count)

        # 8. start and wait for the answer (rule 5)
        if ($Opt.NoStart) { Show 'Programm nicht gestartet (-NoStart).' }
        elseif (-not $needStopStart) { Show 'Keine Datei geaendert - das Programm wurde nicht angeruehrt.' }
        else {
            $res = Start-Program -Cfg $cfg -Commit $head.Sha
            if ($res -eq 'answers') { Show 'Programm gestartet und antwortet mit dem erwarteten Stand. Fertig.' }
            elseif ($res -eq 'silent') {
                Show ('WARNUNG: Das Programm wurde gestartet, antwortet aber nicht (healthUrl, erwarteter Text) innerhalb von {0} s. NICHT als gestartet melden. Rueckweg: -Restore {1}' -f $cfg.Start.TimeoutSec, $stamp)
                $script:ExitCode = 3
            }
            else { Show 'Programm gestartet - Antwort NICHT geprueft (keine healthUrl in den Einstellungen).' }
        }
        Remove-OldBackups -Root $cfg.BackupRoot -Keep $cfg.KeepBackups
    } finally {
        foreach ($p in @($zipPath)) { if ($p -and (Test-Path -LiteralPath $p)) { try { Remove-Item -LiteralPath $p -Force } catch { } } }
        if ($stage -ne '' -and (Test-Path -LiteralPath $stage)) { try { Remove-Item -LiteralPath $stage -Recurse -Force } catch { Write-Log 'WARN' ('Staging nicht entfernt: ' + $stage) } }
    }
}

function Invoke-Main {
    param([hashtable]$Opt)
    $script:ExitCode = 0
    try {
        Invoke-Run -Opt $Opt
    } catch {
        $code = 1
        if ($_.Exception.Data.Contains('code')) { $code = [int]$_.Exception.Data['code'] }
        $msg = $_.Exception.Message
        Write-Host ('FEHLER: {0}' -f (Protect-LogText $msg))
        Write-Log 'ERROR' $msg
        $script:ExitCode = $code
    } finally {
        Exit-RunLock
        $script:Secrets = @()
    }
    Write-Host ('Ende mit Code {0}.' -f $script:ExitCode)
    Write-Log 'INFO' ('Ende mit Code {0}' -f $script:ExitCode)
}

# Dot-sourcing (tests) loads the functions only.
if ($script:LibraryMode) { return }

Invoke-Main -Opt @{
    Settings   = $Settings
    CheckOnly  = [bool]$CheckOnly
    Force      = [bool]$Force
    ResetToken = [bool]$ResetToken
    NoStart    = [bool]$NoStart
    Yes        = [bool]$Yes
    Restore    = $Restore
}
exit $script:ExitCode
