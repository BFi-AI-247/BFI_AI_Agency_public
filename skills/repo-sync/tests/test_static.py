#!/usr/bin/env python3
"""Static checks of the repo-sync script and its tests (skill repo-sync, K4 skills/repo-sync/).

Runs where there is no Windows and no PowerShell (the build environment of the Agency).  It reads the text of
Sync-Repo.ps1, Sync-Repo.cmd, tests/Run-Tests.ps1 and references/settings.example.json and checks what can be
checked from text alone.  It does NOT run the script: a pass here proves nothing about behaviour on Windows
(tool local_tests rule 4: .ps1 and .cmd do not run without Windows; the delivery calls them "unchecked under Windows").

Call:  python3 -I skills/repo-sync/tests/test_static.py
Exit:  0 all checks passed, 1 a check failed.
"""
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PS1 = SKILL / "scripts" / "Sync-Repo.ps1"
CMD = SKILL / "scripts" / "Sync-Repo.cmd"
TESTS = SKILL / "tests" / "Run-Tests.ps1"
EXAMPLE = SKILL / "references" / "settings.example.json"

failures = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
        print("ok   " + name)
    else:
        failures.append(name)
        print("FAIL " + name + (" - " + detail if detail else ""))


def strip_strings_and_comments(text):
    """Returns (code, problems): the text with string contents and comments blanked, and tokenizer problems.

    Handles '...' with '' escape, "..." with backtick escape and "" escape, here-strings @' '@ and @" "@,
    line comments and <# #> block comments.  Only enough PowerShell for the files of this skill."""
    out = []
    problems = []
    i = 0
    n = len(text)
    line = 1
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            out.append(c)
            i += 1
        elif text.startswith("<#", i):
            j = text.find("#>", i + 2)
            if j < 0:
                problems.append("unterminated block comment at line %d" % line)
                break
            line += text.count("\n", i, j)
            out.append("\n" * text.count("\n", i, j))
            i = j + 2
        elif c == "#":
            j = text.find("\n", i)
            if j < 0:
                j = n
            i = j
        elif text.startswith("@'", i) and re.match(r"@'[ \t]*\r?\n", text[i:]):
            j = text.find("\n'@", i)
            if j < 0:
                problems.append("unterminated here-string at line %d" % line)
                break
            line += text.count("\n", i, j + 1)
            out.append("''")
            i = j + 3
        elif text.startswith('@"', i) and re.match(r'@"[ \t]*\r?\n', text[i:]):
            j = text.find('\n"@', i)
            if j < 0:
                problems.append("unterminated here-string at line %d" % line)
                break
            line += text.count("\n", i, j + 1)
            out.append('""')
            i = j + 3
        elif c == "'":
            j = i + 1
            while True:
                if j >= n:
                    problems.append("unterminated ' string starting at line %d" % line)
                    i = n
                    break
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        j += 2
                        continue
                    break
                if text[j] == "\n":
                    line += 1
                j += 1
            else:
                pass
            if i < n:
                out.append("''")
                i = j + 1
        elif c == '"':
            j = i + 1
            while True:
                if j >= n:
                    problems.append('unterminated " string starting at line %d' % line)
                    i = n
                    break
                if text[j] == "`":
                    j += 2
                    continue
                if text[j] == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        j += 2
                        continue
                    break
                if text[j] == "\n":
                    line += 1
                j += 1
            if i < n:
                out.append('""')
                i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out), problems


def balanced(code):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    line = 1
    for ch in code:
        if ch == "\n":
            line += 1
        elif ch in "([{":
            stack.append((ch, line))
        elif ch in ")]}":
            if not stack or stack[-1][0] != pairs[ch]:
                return "unbalanced %s at line %d" % (ch, line)
            stack.pop()
    if stack:
        return "unclosed %s from line %d" % stack[-1]
    return ""


def functions_of(code):
    """name -> list of parameter names (without $)."""
    funcs = {}
    for m in re.finditer(r"(?m)^function\s+([A-Za-z][A-Za-z0-9-]*)\s*\{", code):
        name = m.group(1)
        rest = code[m.end():]
        pm = re.match(r"\s*param\s*\(", rest)
        params = []
        if pm:
            depth = 1
            k = pm.end()
            while depth and k < len(rest):
                if rest[k] == "(":
                    depth += 1
                elif rest[k] == ")":
                    depth -= 1
                k += 1
            params = re.findall(r"\$([A-Za-z][A-Za-z0-9]*)", rest[pm.end():k - 1])
        funcs[name] = params
    return funcs


BUILTINS = {
    "Get-Date", "Join-Path", "Split-Path", "Test-Path", "New-Item", "Remove-Item", "Get-ChildItem", "Get-FileHash",
    "Invoke-WebRequest", "ConvertFrom-Json", "ConvertTo-Json", "Start-Process", "Start-Sleep", "Write-Host",
    "Read-Host", "Add-Type", "New-Object", "Sort-Object", "Where-Object", "ForEach-Object", "Out-Null", "Out-String",
    "Get-Process", "Set-Content", "Get-Item", "Select-Object", "Set-StrictMode",
}


def main():
    for p in (PS1, CMD, TESTS, EXAMPLE):
        check("file exists: " + p.name, p.is_file())
    if failures:
        return finish()

    ps1_bytes = PS1.read_bytes()
    ps1 = ps1_bytes.decode("ascii", errors="replace")
    tests = TESTS.read_bytes().decode("ascii", errors="replace")
    cmd_bytes = CMD.read_bytes()

    # --- encoding rules (tool local_powershell_runtime rule 9: ASCII is the deliberate exception, named in build.md)
    check("Sync-Repo.ps1 is pure ASCII", all(b < 128 for b in ps1_bytes))
    check("Run-Tests.ps1 is pure ASCII", all(b < 128 for b in TESTS.read_bytes()))
    check("Sync-Repo.cmd is pure ASCII", all(b < 128 for b in cmd_bytes))
    check("Sync-Repo.cmd has CRLF line ends only", b"\r\n" in cmd_bytes and cmd_bytes.count(b"\n") == cmd_bytes.count(b"\r\n"))
    cmd_text = cmd_bytes.decode("ascii")
    last = [l for l in cmd_text.splitlines() if l.strip()][-1]
    check("cmd: the call and its end stand on one last line (file may be renewed while it runs)",
          "-File" in last and "pause" in last and last.rstrip().endswith("exit /b"))
    check("cmd: -ExecutionPolicy Bypass and fixed Windows PowerShell path",
          "-ExecutionPolicy Bypass" in last and "WindowsPowerShell\\v1.0\\powershell.exe" in last and "%*" in last)

    # --- tokenizer and balance
    for name, text in (("Sync-Repo.ps1", ps1), ("Run-Tests.ps1", tests)):
        code, problems = strip_strings_and_comments(text)
        check(name + ": strings and comments terminate", not problems, "; ".join(problems))
        check(name + ": brackets balance", balanced(code) == "", balanced(code))
    code, _ = strip_strings_and_comments(ps1)
    tcode, _ = strip_strings_and_comments(tests)

    # --- only syntax that Windows PowerShell 5.1 knows
    banned = [
        (r"\?\?", "null-coalescing ??"),
        (r"\?\.", "null-conditional ?."),
        (r"&&", "pipeline chain &&"),
        (r"\|\|", "pipeline chain ||"),
        (r"\s\?\s+[^\s].*\s:\s", "ternary ? :"),
        (r"-Parallel\b", "ForEach-Object -Parallel"),
        (r"-AsHashtable\b", "ConvertFrom-Json -AsHashtable"),
        (r"-SkipHttpErrorCheck\b", "Invoke-WebRequest -SkipHttpErrorCheck"),
        (r"-AsByteStream\b", "-AsByteStream"),
        (r"\$IsWindows\b|\$IsLinux\b|\$IsMacOS\b", "$IsWindows/$IsLinux"),
        (r"\bpwsh\b", "pwsh"),
        (r"Join-Path[ \t]+(?:\$\w+|'')[ \t]+(?:\$\w+|'')[ \t]+(?:\$\w+|'')", "Join-Path with three positional parts (PowerShell 6+)"),
        (r"ConvertFrom-Json[^\n]*-Depth", "ConvertFrom-Json -Depth (PowerShell 7)"),
        (r"-Encoding\s+utf8NoBOM", "-Encoding utf8NoBOM (PowerShell 6+)"),
    ]
    for name, c in (("Sync-Repo.ps1", code), ("Run-Tests.ps1", tcode)):
        for pat, label in banned:
            m = re.search(pat, c)
            check("%s: no %s" % (name, label), not m, c[max(0, m.start() - 30):m.end() + 30].replace("\n", " ") if m else "")

    # --- the script: functions, calls and parameter names
    funcs = functions_of(code)
    check("script defines functions", len(funcs) >= 30, str(len(funcs)))
    called = set(re.findall(r"\b((?:New|Get|Set|Write|Read|Test|Show|Invoke|Expand|Stop|Start|Remove|Enter|Exit|Undo|Save|Request|ConvertTo|Protect|Add|Update)-[A-Za-z0-9]+)\b", code))
    unknown = sorted(c for c in called if c not in funcs and c not in BUILTINS)
    check("every Verb-Noun call is a function of the script or a known built-in", not unknown, ", ".join(unknown))
    dup = [n for n in funcs if len(re.findall(r"(?m)^function\s+" + re.escape(n) + r"\s*\{", code)) > 1]
    check("no function defined twice", not dup, ", ".join(dup))
    ops = {"f", "and", "or", "not", "eq", "ne", "ceq", "ieq", "like", "match", "notmatch", "imatch", "replace", "split",
           "join", "is", "as", "contains", "notcontains", "in", "lt", "le", "gt", "ge", "shr", "shl", "band", "bor",
           "bxor", "notlike", "ilike", "cmatch", "creplace", "isnot", "xor", "ErrorAction"}
    bad_params = []
    for m in re.finditer(r"(?m)^[^\n]*$", code):
        ln = m.group(0)
        for fn, params in funcs.items():
            for cm in re.finditer(r"(?<![A-Za-z0-9-])" + re.escape(fn) + r"(?![A-Za-z0-9-])", ln):
                if ln.lstrip().startswith("function "):
                    continue
                tail = ln[cm.end():]
                # drop parenthesised sub-expressions (their parameters belong to other commands), then stop at a pipe
                prev = None
                while prev != tail:
                    prev = tail
                    tail = re.sub(r"\([^()]*\)", " ", tail)
                tail = re.split(r"[|;)]", tail)[0]
                for pn in re.findall(r"(?<![A-Za-z0-9$'\"])-([A-Za-z][A-Za-z0-9]*)\b", tail):
                    if pn in ops:
                        continue
                    if pn.lower() not in [p.lower() for p in params]:
                        bad_params.append("%s -%s" % (fn, pn))
    check("named parameters of own functions exist", not bad_params, ", ".join(sorted(set(bad_params))))

    # --- security rules of the skill (no token in a file or on the command line)
    pm = re.search(r"\[CmdletBinding\(\)\]\s*param\((.*?)\n\)", code, re.S)
    check("script has a param block", bool(pm))
    names = re.findall(r"\$([A-Za-z]+)", pm.group(1)) if pm else []
    expected = {"Settings", "CheckOnly", "Force", "ResetToken", "NoStart", "Yes", "Restore"}
    check("the parameters are exactly the documented ones; none can carry a secret (ResetToken is a switch)",
          set(names) == expected and re.search(r"\[switch\]\$ResetToken", pm.group(1)) is not None, ", ".join(names))
    pat1 = "git" + "hub_pat_"
    pat2 = "gh" + "[pousr]_"
    for p in (SKILL / "scripts", SKILL / "tests", SKILL / "references"):
        for f in sorted(p.rglob("*")):
            if not f.is_file():
                continue
            t = f.read_bytes().decode("latin-1")
            hit = (pat1 in t) or re.search(r"gh[pousr]_[A-Za-z0-9]{6,}", t) or re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY", t)
            check("no token pattern in %s/%s" % (p.name, f.name), not hit)
    check("DPAPI used for the token", "ProtectedData" in ps1 and "'CurrentUser'" in ps1)
    check("token is sent only as header, never in a URL", "Authorization" in ps1 and not re.search(r"\?[^'\"\n]*token=", ps1, re.I))
    check("apiBase restricted to GitHub or loopback", "https://api.github.com" in ps1 and "Test-Loopback $apiBase" in ps1)
    check("no Invoke-Expression / iex", not re.search(r"\bInvoke-Expression\b|\biex\b", code))
    check("no -ExecutionPolicy change inside the script", "Set-ExecutionPolicy" not in code)
    check("no Remove-Item on the install folder as a whole",
          not re.search(r"Remove-Item[^\n]*\$cfg\.InstallDir\b[^\\\n]*-Recurse", code, re.I))

    # --- the four gaps of the analysis, section 4: the pieces must be there
    check("gap rule 4: plan per file with the six actions",
          all(a in ps1 for a in ("'new'", "'changed'", "'same'", "'keep'", "'clearout'", "'warning'")) and "function New-Plan" in ps1)
    check("gap rule 4: plan applies at most 1 h", "TotalMinutes -gt 60" in ps1)
    check("gap rule 6: Config only if missing, Data/Logs/Backup never", "ConfigPresent" in ps1 and "'Data', 'Logs', 'Backup'" in ps1)
    check("gap rule 6: mirror deletes nothing (clearout is only reported)", "bleibt liegen" in ps1)
    check("gap rule 7: self-update before any other change, ends with code 4",
          "Selbst-Update" in ps1 and "$script:ExitCode = 4" in ps1 and ps1.index("$script:ExitCode = 4") < ps1.index("Stop-Program -Cfg $cfg"))
    check("gap rule 5: order check, stop, backup, replace, start (positions in the script)",
          ps1.index("Expand-SourceZip -ZipPath") < ps1.index("Stop-Program -Cfg $cfg") < ps1.index("Sicherung angelegt") < ps1.index("Start-Program -Cfg $cfg -Commit $head.Sha"))
    check("gap rule 5: started only after the program answers", "Test-ProgramAnswers" in ps1 and "'answers'" in ps1 and "'silent'" in ps1)
    check("rule 3: fixed state (commit SHA), ZIP of that commit, never by branch name",
          "/branches/" in ps1 and "/zipball/{3}' -f $cfg.ApiBase, $cfg.Owner, $cfg.RepoName, $head.Sha" in ps1)
    check("rule 5: ZIP checked for .., absolute paths, links, duplicates, limits",
          all(k in ps1 for k in ("Test-SafeRelPath $rel", "0xA000", "Doppelter Zielpfad", "MaxFiles", "MaxBytes")))
    check("rollback on error and a way back by -Restore", "Undo-Journal" in ps1 and "function Invoke-Restore" in ps1)
    check("check mode stages in a temp folder, not in the install folder", "$stageIsTemp = $Opt.CheckOnly" in ps1 and "GetTempPath()" in ps1)
    check("exit codes 0..4 documented in the header", all(("%d" % i) in ps1.split("# This file is plain ASCII")[0] for i in range(5)))
    check("version in exactly one place", len(re.findall(r"ToolVersion\s*=", ps1)) == 1)

    # --- the test script against the script
    tfuncs = functions_of(tcode)
    check("tests define their helpers", {"Assert-Equal", "Assert-True", "New-Case", "Invoke-Sync", "Get-Tree"} <= set(tfuncs))
    used = set(re.findall(r"\b((?:Protect-LogText|Test-SafeRelPath|Test-Loopback|Save-Token|Read-StoredToken))\b", tcode))
    check("tests call only functions that the script defines", all(u in funcs for u in used), ", ".join(sorted(used - set(funcs))))
    cases = sorted(set(re.findall(r"'(t\d\d)'", tests)))
    check("test cases t01..t17 present", cases == ["t%02d" % i for i in range(1, 18)], ", ".join(cases))
    tcalled = set(re.findall(r"\b((?:New|Get|Set|Write|Read|Test|Invoke|Install|Add|Assert|ConvertTo)-[A-Za-z0-9]+)\b", tcode))
    tknown = BUILTINS | set(funcs) | set(tfuncs) | {"Get-Process", "Add-Type", "New-Object", "Get-Content"}
    tunknown = sorted(c for c in tcalled if c not in tknown)
    check("tests: every Verb-Noun call is defined or a built-in", not tunknown, ", ".join(tunknown))
    tdup = [n for n in tfuncs if n in funcs]
    check("tests: helper names do not collide with the script", not tdup, ", ".join(tdup))

    # --- the example settings
    try:
        ex = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        check("settings example is valid JSON", True)
    except Exception as e:  # noqa
        check("settings example is valid JSON", False, str(e))
        return finish()
    known = {"format", "program", "repo", "branch", "repoPath", "installDir", "requiredFiles", "excludeDirs", "excludeFiles",
             "configDirs", "selfFiles", "stop", "start", "keepBackups", "limits", "apiBase", "stateDir"}
    check("settings example uses only known keys", set(ex) <= known, ", ".join(sorted(set(ex) - known)))
    for key in sorted(known):
        if key in ("apiBase", "stateDir"):
            continue
        check("script reads settings key: " + key, ("'%s'" % key) in ps1, key)
    check("settings example: invented values only",
          ex["repo"] == "example-owner/example-repo" and ex["program"] == "example-app" and "127.0.0.1" in ex["start"]["healthUrl"])
    check("settings example holds no token key", not re.search(r"token|password|secret", json.dumps(ex), re.I))
    return finish()


def finish():
    print("\n%d passed, %d failed" % (passed, len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
