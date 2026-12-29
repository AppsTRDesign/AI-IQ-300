"""Commands and servers: run, start, stop - shells, PowerShell 5.1 shims, argv building, ports, the real places of missing files and the lines around a reported error.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import json
import os
import re
import shlex
import shutil
import sys
import time
from pathlib import Path
from contextvars import ContextVar
from .. import places, policy
from ..config import load_settings
from ..process_manager import JOB_MAX_HOURS, command_of, manager, window_open

from . import syntax
from .registry import MAX_RESULT, S, SHELLS, ToolContext, ToolResult, _path, _rel, clip, gate, tool  # noqa: F401


def _quoted_folders(command: str, folders) -> str:
    """A path of this task's own folders with a space in it, written without quotes as an argument: quoted. `python C:\\Users\\Ada PC\\...\\fix.py` ran
    `C:\\Users\\Onur` (2026-12-26). Text inside quotes, here-texts and a program at the start of a command stay as they are."""
    folders = [f for f in folders if " " in f]
    if not folders or "<<" in command or "@'" in command or '@"' in command:
        return command
    any_of = "|".join(r"[\\/]".join(re.escape(x) for x in re.split(r"[\\/]", f)) for f in folders)
    out = re.split(r"""('[^']*'|"[^"]*")""", command)
    for i in range(0, len(out), 2):
        out[i] = re.sub(rf"(?i)(?<=[^\s;|&(\n] )({any_of})((?:[\\/][^\s\"'`;|&<>()]*)?)(?=[\s;|&)<>]|$)", r'"\1\2"', out[i])
    return "".join(out)


def _did_you_mean(ctx, name: str) -> str:
    """Up to five paths in the working folder with the same file / folder name (for a not-found answer)."""
    hits = same_name(ctx, name)
    return (". It exists at: " + ", ".join(hits) + " (use that path)") if hits else ""


def same_name(ctx, name: str) -> list[str]:
    """Up to five working-folder paths with this file / folder name."""
    from ..workspace import IGNORED
    if not name:
        return []
    hits: list[str] = []
    seen = 0
    low = name.lower()
    for d, dirs, files in os.walk(ctx.root):
        dirs[:] = [x for x in dirs if x not in IGNORED]
        seen += len(dirs) + len(files)
        hits += [_rel(ctx, Path(d) / x) for x in dirs + files if x.lower() == low]
        if len(hits) >= 5 or seen > 20000:  # a huge folder: stop looking, the hint is only a help
            break
    return hits[:5]


DEFAULT_SHELL = "powershell" if sys.platform == "win32" else "bash"


POWERSHELLS = ("powershell", "powershell5", "pwsh")


# Python scripts run with the app's own interpreter (its packages: Pillow, python-docx, openpyxl, reportlab...).
PYTHON = sys.executable or "python"


SCRIPT_SHELLS = {"powershell": ".ps1", "powershell5": ".ps1", "pwsh": ".ps1", "python": ".py", "node": ".js", "php": ".php",
                 "bash": ".sh"}


# A bash heredoc (cat > f <<'EOF' ... EOF, python - <<EOF ...) is bash syntax: PowerShell and cmd fail on it.
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][\w-]*)\1[^\n]*\n(?:.*\n)*?[ \t]*\2[ \t]*(?:\n|$)")


# PowerShell here-strings must close at the start of a line ('@ / "@); models often indent the closing mark.
HERE_CLOSE = re.compile(r"(?m)^[ \t]+(['\"]@)")


def route_heredoc(shell: str, command: str) -> tuple[str, str]:
    """A bash heredoc sent to PowerShell/cmd runs in bash (Git Bash on Windows), where it means what the model wrote.
    Without bash, a simple 'cat > file <<EOF' becomes a PowerShell file write and other heredocs are piped as input."""
    if shell not in POWERSHELLS + ("cmd",) or not HEREDOC.search(command):
        return shell, command
    from ..hostinfo import git_bash
    if git_bash():
        return "bash", command
    lines, out, i = command.split("\n"), [], 0
    while i < len(lines):
        m = re.search(r"^(.*?)<<-?[ \t]*(['\"]?)([A-Za-z_][\w-]*)\2(.*)$", lines[i])
        end = next((k for k in range(i + 1, len(lines)) if lines[k].strip() == (m.group(3) if m else None)), None)
        if not m or end is None:
            out.append(lines[i])
            i += 1
            continue
        body = "\n".join(lines[i + 1:end]) + "\n"
        head, tail = m.group(1).strip(), m.group(4).strip()
        literal = "@'\n" + body.replace("\n'@", "\n '@") + "'@"
        redirect = re.search(r"(>>?)\s*(\S+)", head + " " + tail)
        if head in ("cat", "tee") or (head.startswith(("cat", "tee")) and redirect):
            path = redirect.group(2) if redirect else ""
            verb = "Add-Content" if redirect and redirect.group(1) == ">>" else "Set-Content"
            out.append(f"{verb} -LiteralPath '{path}' -Encoding utf8 -Value {literal}" if path else f"Write-Output {literal}")
        else:
            out.append(f"{literal} | {head} {tail}".strip())
        i = end + 1
    return "powershell" if shell == "cmd" else shell, "\n".join(out)


_FOUND: dict[tuple, tuple] = {}


def _which(name: str, path: str | None = None, missing: bool = False) -> str | None:
    """shutil.which, remembered for a minute: each command looked through all of PATH four times, and while it did nothing
    else in the app went on (25 ms, measured 2026-12-20). missing: also that there is none; not for programs a task may
    just have installed."""
    key, now = (name, path), time.monotonic()
    hit = _FOUND.get(key)
    if hit and now - hit[1] < 60 and (hit[0] or missing):
        return hit[0]
    if len(_FOUND) > 200:
        _FOUND.clear()
    _FOUND[key] = (shutil.which(name, path=path), now)
    return _FOUND[key][0]


def _powershell(shell: str) -> tuple[str, bool]:
    """(executable, is PowerShell 7+): powershell = pwsh when installed, powershell5 = Windows PowerShell 5.1."""
    pwsh = _which("pwsh", missing=True)
    if shell == "pwsh" or (shell == "powershell" and pwsh):
        if pwsh:
            return pwsh, True
    return _which("powershell") or "powershell", False


# Windows PowerShell 5.1 (the built-in one) has no && / || and its aliases reject the Unix/cmd habits models write
# (rm -rf, del /s /q, rmdir /s /q, mkdir -p a b, ls -la, touch). The shims below step in ONLY for such arguments;
# native use (Remove-Item -Recurse, ls -Filter *.txt, dir | Where-Object ...) goes to the real cmdlet unchanged.
# One deliberate exception: mkdir of a folder that already exists succeeds (like mkdir -p), so chains such as
# 'mkdir app && cd app && ...' work the second time too.
PS_SHIM = r"""$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch {}
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
foreach ($__c in 'Get-Content','Import-Csv','Select-String') { $PSDefaultParameterValues["${__c}:Encoding"] = 'UTF8' }
foreach ($__a in 'rm','rmdir','rd','del','erase','mkdir','md','ls','dir','touch','cp','mv','cat') { Remove-Item "Alias:$__a" -Force -ErrorAction SilentlyContinue }
$global:__aiiq_failed = $false; $global:__aiiq_err = $false
$__aiiq_firstExit = 0
function global:__aiiq_isflag($x) { "$x" -cmatch '^(--?[A-Za-z][A-Za-z0-9-]*|/[a-zA-Z])$' }
# Native use: every flag is a real parameter of the cmdlet, and either a flag is given or there is at most one path.
function global:__aiiq_native($a, $known) { $n = 0; foreach ($x in $a) { if (__aiiq_isflag $x) { if ("$x" -notmatch $known) { return $false }; $n++ } }; return ($n -gt 0 -or @(__aiiq_paths $a).Count -le 1) }
function global:__aiiq_paths($a) { @($a | Where-Object { -not (__aiiq_isflag $_) }) }
function global:__aiiq_rm($a) { $f = @($a | Where-Object { __aiiq_isflag $_ }) -join ' '; $quiet = $f -match '(^|\s)(-\w*f\w*|--force|/[qQ])'; foreach ($x in (__aiiq_paths $a)) { if (Test-Path -Path $x) { Remove-Item -Path $x -Recurse -Force } elseif (-not $quiet) { Write-Error "rm: not found: $x"; $global:__aiiq_err = $true } } }
$global:__aiiq_rmnative = '^-(Path|LiteralPath|Filter|Include|Exclude|Recurse|Force|Confirm|WhatIf|ErrorAction|Stream|Credential|r|R|f)$'
function rm { if (__aiiq_native $args $__aiiq_rmnative) { Microsoft.PowerShell.Management\Remove-Item @args; if (-not $?) { $global:__aiiq_err = $true } } else { __aiiq_rm $args } }
# cp a b c dest, mv a b dest, cp -r src/. dest, cat a b: the way every model writes them; a named parameter goes to the real cmdlet
function global:__aiiq_many($a, $how) {
  $p = @(__aiiq_paths $a | ForEach-Object { $_ }); $f = @($a | Where-Object { __aiiq_isflag $_ }) -join ' '
  if ($p.Count -lt 2) { Write-Error "${how}: a source and a target are needed"; $global:__aiiq_err = $true; return }
  $to = "$($p[-1])"; $from = @($p[0..($p.Count - 2)]); $dir = Test-Path -LiteralPath $to -PathType Container
  if (-not $dir -and ($from.Count -gt 1 -or $to -match '[\\/]$')) { Write-Error "${how}: target '$to' is not a folder"; $global:__aiiq_err = $true; return }
  foreach ($x in $from) {
    $x = "$x"; $all = $x -match '[\\/]\.$'; if ($all) { $x = $x -replace '\.$', '*' }
    if (-not (Test-Path -Path $x) -and -not (Test-Path -LiteralPath $x)) { if ($all) { continue }; Write-Error "${how}: not found: $x"; $global:__aiiq_err = $true; continue }
    if ($how -eq 'mv') { Microsoft.PowerShell.Management\Move-Item -Path $x -Destination $to -Force } else {
      $deep = $f -cmatch '(^|\s)-\w*[raR]' -or $f -match 'recurs|archive'
      if (-not $all -and -not $deep -and (Test-Path -Path $x -PathType Container)) { Write-Error "cp: -r not given, folder left out: $x"; $global:__aiiq_err = $true; continue }
      if ($all) { Get-ChildItem -LiteralPath ($x -replace '\*$', '') -Force | Microsoft.PowerShell.Management\Copy-Item -Destination $to -Recurse:$deep -Force } else { Microsoft.PowerShell.Management\Copy-Item -Path $x -Destination $to -Recurse:$deep -Force }
    }
    if (-not $?) { $global:__aiiq_err = $true }
  }
}
$global:__aiiq_cpnative = '^-(Path|LiteralPath|Destination|Container|Filter|Include|Exclude|Recurse|Force|PassThru|Confirm|WhatIf|ErrorAction)$'
function cp { if ($MyInvocation.ExpectingInput) { $input | Microsoft.PowerShell.Management\Copy-Item @args; if (-not $?) { $global:__aiiq_err = $true } } elseif (($args | Where-Object { "$_" -match '^-(Path|LiteralPath|Destination|Recurse|Force|Filter|Include|Exclude|PassThru|ErrorAction)$' }) -and (__aiiq_native $args $__aiiq_cpnative)) { Microsoft.PowerShell.Management\Copy-Item @args; if (-not $?) { $global:__aiiq_err = $true } } else { __aiiq_many $args 'cp' } }
function mv { if ($MyInvocation.ExpectingInput) { $input | Microsoft.PowerShell.Management\Move-Item @args; if (-not $?) { $global:__aiiq_err = $true } } elseif (($args | Where-Object { "$_" -match '^-(Path|LiteralPath|Destination|Force|Filter|Include|Exclude|PassThru|ErrorAction)$' }) -and (__aiiq_native $args $__aiiq_cpnative)) { Microsoft.PowerShell.Management\Move-Item @args; if (-not $?) { $global:__aiiq_err = $true } } else { __aiiq_many $args 'mv' } }
function cat { if ($args.Count -eq 0) { foreach ($x in $input) { if ($x -is [IO.FileInfo]) { Microsoft.PowerShell.Management\Get-Content -LiteralPath $x.FullName } else { $x } } } elseif (__aiiq_native $args '^-(Path|LiteralPath|TotalCount|Head|First|Tail|Last|Raw|Encoding|Wait|Delimiter|ReadCount|Force|ErrorAction)$') { Microsoft.PowerShell.Management\Get-Content @args; if (-not $?) { $global:__aiiq_err = $true } } else { foreach ($x in (__aiiq_paths $args)) { Microsoft.PowerShell.Management\Get-Content -Path $x; if (-not $?) { $global:__aiiq_err = $true } } } }
function rmdir { rm @args }
function rd { rm @args }
function del { rm @args }
function erase { rm @args }
function mkdir { $p = @(__aiiq_paths $args); if (-not ($args | Where-Object { __aiiq_isflag $_ }) -and $p.Count -eq 1 -and (Test-Path -LiteralPath $p[0] -PathType Container)) { return }; if (__aiiq_native $args '^-(Path|Name|Force|Value|Confirm|WhatIf|ErrorAction)$') { New-Item -ItemType Directory @args; if (-not $?) { $global:__aiiq_err = $true } } else { foreach ($x in $p) { New-Item -ItemType Directory -Force -Path $x | Out-Null } } }
function md { mkdir @args }
# -Encoding utf8 writes three hidden bytes (a BOM) first: a PHP script made that way stopped with "strict_types must be the very first
# statement", JSON and shell files break the same way (2026-12-26). PowerShell 7 writes none. Windows PowerShell's own scripts and a
# table for Excel need them for letters like ş and ğ.
function global:__aiiq_nobom($p) { foreach ($x in @($p | Where-Object { $_ })) { $f = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath("$x"); if ([IO.File]::Exists($f) -and $f -notmatch '\.(ps1|psm1|psd1|csv)$') { $b = [IO.File]::ReadAllBytes($f); if ($b.Length -ge 3 -and $b[0] -eq 239 -and $b[1] -eq 187 -and $b[2] -eq 191) { $n = New-Object byte[] ($b.Length - 3); [Array]::Copy($b, 3, $n, 0, $n.Length); [IO.File]::WriteAllBytes($f, $n) } } } }
function Set-Content { [CmdletBinding()] param([Parameter(Position=0)][string[]]$Path, [Alias('PSPath')][string[]]$LiteralPath, [Parameter(Position=1, ValueFromPipeline=$true)][AllowNull()][AllowEmptyCollection()][AllowEmptyString()][object]$Value, $Encoding, [switch]$NoNewline, [switch]$Force, [switch]$PassThru)
  begin { $all = New-Object System.Collections.ArrayList } process { foreach ($v in @($Value)) { [void]$all.Add($v) } }
  end { $PSBoundParameters['Value'] = $all.ToArray(); Microsoft.PowerShell.Management\Set-Content @PSBoundParameters; if (-not $?) { $global:__aiiq_err = $true } elseif ("$Encoding" -match '^utf-?8$') { __aiiq_nobom $(if ($LiteralPath) { $LiteralPath } else { $Path }) } } }
function Out-File { [CmdletBinding()] param([Parameter(Position=0)][Alias('Path')][string]$FilePath, [Alias('PSPath')][string]$LiteralPath, [Parameter(Position=1)]$Encoding, [switch]$Append, [switch]$Force, [switch]$NoClobber, [int]$Width, [switch]$NoNewline, [Parameter(ValueFromPipeline=$true)]$InputObject)
  begin { $all = New-Object System.Collections.ArrayList } process { [void]$all.Add($InputObject) }
  end { [void]$PSBoundParameters.Remove('InputObject'); $all.ToArray() | Microsoft.PowerShell.Utility\Out-File @PSBoundParameters; if (-not $?) { $global:__aiiq_err = $true } elseif ("$Encoding" -match '^utf-?8$') { __aiiq_nobom $(if ($LiteralPath) { $LiteralPath } else { $FilePath }) } } }
function touch { foreach ($x in (__aiiq_paths $args)) { if (Test-Path -LiteralPath $x) { (Get-Item -LiteralPath $x).LastWriteTime = Get-Date } else { New-Item -ItemType File -Path $x -Force | Out-Null } } }
function ls { if (__aiiq_native $args '^-(Path|LiteralPath|Filter|Include|Exclude|Recurse|Depth|Force|Name|File|Directory|Hidden|ReadOnly|System|Attributes|ErrorAction)$') { Microsoft.PowerShell.Management\Get-ChildItem @args; if (-not $?) { $global:__aiiq_err = $true } } else { $f = @($args | Where-Object { __aiiq_isflag $_ }) -join ' '; $p = __aiiq_paths $args; $a = @{}; if ($f -match '(^|\s)(-\w*a\w*|/a)') { $a.Force = $true }; if ($f -cmatch '(^|\s)(-\w*R\w*|/s)') { $a.Recurse = $true }; if ($p.Count) { Microsoft.PowerShell.Management\Get-ChildItem -Path $p @a } else { Microsoft.PowerShell.Management\Get-ChildItem @a } } }
function dir { ls @args }
# head / tail / wc do not exist in PowerShell ('rea-video --help 2>&1 | head -20', 'wc -l index.html' failed), and
# 'curl -s URL' hit the Invoke-WebRequest alias ("missing mandatory parameters: Uri"): the real curl.exe answers instead.
function global:__aiiq_nargs($a) { $n = 10; $f = @(); for ($i = 0; $i -lt $a.Count; $i++) { $x = "$($a[$i])"; if ($x -ceq '-n' -and $i + 1 -lt $a.Count) { $i++; $n = [int]"$($a[$i])".TrimStart('+') } elseif ($x -match '^-n?(\d+)$') { $n = [int]$Matches[1] } elseif ($x -match '^--lines=(\d+)$') { $n = [int]$Matches[1] } elseif ($x -notmatch '^-') { $f += $x } }; return @{ n = $n; files = $f } }
function head { $p = __aiiq_nargs $args; if ($p.files.Count) { foreach ($x in $p.files) { Get-Content -LiteralPath $x -TotalCount $p.n } } else { $input | Select-Object -First $p.n } }
function tail { $p = __aiiq_nargs $args; if ($p.files.Count) { foreach ($x in $p.files) { Get-Content -LiteralPath $x -Tail $p.n } } else { $input | Select-Object -Last $p.n } }
function wc { $f = (@($args | Where-Object { "$_" -match '^-[lwcm]+$' }) -join ''); $files = @($args | Where-Object { "$_" -notmatch '^-' }); $one = { param($t, $name) $o = @(); if (-not $f -or $f -match 'l') { $o += @($t).Count }; if (-not $f -or $f -match 'w') { $o += @((@($t) -join ' ') -split '\s+' | Where-Object { $_ }).Count }; if (-not $f -or $f -match '[cm]') { $o += (@($t) -join "`n").Length }; (($o -join ' ') + " $name").Trim() }; if ($files.Count) { foreach ($x in $files) { & $one @(Get-Content -LiteralPath $x) $x } } else { & $one @($input) '' } }
if (Get-Command curl.exe -CommandType Application -ErrorAction SilentlyContinue) { Remove-Item Alias:curl -Force -ErrorAction SilentlyContinue }
"""


# A program run with 2>&1 that only logged to stderr (INFO lines) and exited 0: Windows PowerShell 5.1 turns each stderr
# line into a NativeCommandError record and sets $? to false, so 'rea-video decompose ... 2>&1' (done, report written)
# came back as exit 1 / failed and the model and the app called a finished step broken. Such a run is a success.
PS_NATIVE_OK = "($LASTEXITCODE -eq 0 -and $Error.Count -gt 0 -and \"$($Error[0].FullyQualifiedErrorId)\" -like 'NativeCommandError*')"

# The script's exit code: Windows PowerShell exits 0 even when the last native command failed.
PS_TRAILER = r"""
$__ok = $? -or """ + PS_NATIVE_OK + r"""
if ($__aiiq_firstExit) { exit $__aiiq_firstExit }
if ($global:__aiiq_failed -or $global:__aiiq_err -or -not $__ok) { if ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 } }
"""


def _split_chain(line: str) -> list[str] | None:
    """Split a line at top-level && / || (outside quotes): [cmd, op, cmd, op, cmd...] or None."""
    parts, buf, quote, i = [], "", "", 0
    while i < len(line):
        ch = line[i]
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif line[i:i + 2] in ("&&", "||"):
            parts += [buf.strip(), line[i:i + 2]]
            buf, i = "", i + 2
            continue
        buf += ch
        i += 1
    if len(parts) < 2 or not buf.strip() or any(not x for x in parts[::2]):
        return None
    return parts + [buf.strip()]


def ps_chain(line: str) -> str:
    """'a && b || c' -> PowerShell 5.1 statements with the shell's left-to-right short-circuit meaning."""
    parts = _split_chain(line)
    if not parts:
        return line
    ok = f"$__s = ($? -or {PS_NATIVE_OK}) -and -not $global:__aiiq_err"  # the shims above report their own failures
    out = f"{parts[0]}; {ok}"
    for op, seg in zip(parts[1::2], parts[2::2]):
        out += f"; if ({'' if op == '&&' else '-not '}$__s) {{ $global:__aiiq_err = $false; {seg}; {ok} }}"
    return out + "; $global:__aiiq_failed = -not $__s"


# "Remove-Item x -ErrorAction SilentlyContinue", "Get-Command ruflo -ea 0", "ls a, b 2>$null": the error was silenced
# on purpose (delete if there, look if it exists), yet PowerShell still sets $? to false and the run came back as
# exit 1 / failed - the app then started debugging and held the final answer as "the last command failed".
PS_QUIET = re.compile(r"-(?:ErrorAction|EA)\s*(?::\s*)?(?:SilentlyContinue|Ignore|0)\b|\b2>\s*\$null\b|\*>\s*\$null\b", re.I)


def _last_statement(command: str) -> str:
    lines = [l for l in command.strip().split("\n") if l.strip() and not l.strip().startswith("#")]
    return (lines[-1].rsplit(";", 1)[-1] if lines else "")


# Bash's null device in a PowerShell command: `cd x 2>/dev/null` failed with "C:\dev\null not found" (twice in one
# task, benchmark 2026-12-10). PowerShell's own is $null; &> (all streams) is *> there.
DEV_NULL = re.compile(r"(?<![\w/])(&>|\d?>>?)\s*/dev/null\b")
# python -c "..." written with bash quoting: code over several lines and \" inside. PowerShell has no \" escape -
# the quote ends the string and the rest is a parse error (two tasks, benchmark 2026-12-10).
# E3b (FINDINGS3): php -r "..." and node -e "..." too - in PowerShell double quotes `$var` is expanded and `\$` is not
# an escape, so `php -r "echo \$x;"` reached PHP without its variable and failed (2 quoting failures, r3 rerun).
PY_C = re.compile(r"(?<![\w.-])((?:python3?|py|php|node)(?:\.exe)?)\s+(-c|-r|-e)\s+\"")
INLINE_FLAG = {"php": "-r", "node": "-e"}  # every other program of PY_C: python's -c


def _logical_lines(command: str) -> list[str]:
    """Lines of a command, a quoted string that spans lines kept whole (its && / || are not chain operators)."""
    out, buf, quote = [], "", ""
    for ch in command:
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "\n":
            out.append(buf)
            buf = ""
            continue
        buf += ch
    return out + [buf]


_CALL = re.compile(r"(?<!&)&[ \t]*$")  # & php -r "...": the call sign would stand before the code


def _py_here(command: str) -> tuple[str, str]:
    """(here-string definitions, command) for python -c @'...'@: see _py_inline."""
    pre, n = "", 0
    # its own here-string as the argument (python -c @'...'@): PowerShell 5.1 takes the " out of it on the way (2026-12-26)
    for m in reversed(list(re.finditer(r"""(?<![\w.-])((?:python3?|py|node|php)(?:\.exe)?)[ \t]+(-[cer])[ \t]+(@'[ \t]*\r?\n)(.*?)(\r?\n'@)""", command, re.S | re.I))):
        prog = m.group(1).lower().removesuffix(".exe")
        if m.group(2) == INLINE_FLAG.get(prog, "-c") and '"' in m.group(4):
            n += 1
            pre += f"$__pyh{n} = @'\n" + ("<?php\n" if prog == "php" else "") + m.group(4) + "\n'@\n"
            command = _CALL.sub("", command[:m.start()]) + f"$__pyh{n} | {m.group(1)} " + {"php": "--", "node": "-"}.get(prog, "-X utf8 -") + command[m.end():]
    return pre, command


def _py_inline(command: str) -> tuple[str, str]:
    """(here-string definitions, command): each bash-quoted python -c / php -r / node -e "code" that PowerShell cannot
    parse (escaped quotes, several lines, or a `$` PowerShell would expand) becomes `$__pyN | python -X utf8 -`
    (`php --`, `node -`) with the code, bash escapes undone, in a literal here-string."""
    pre, out, pos, n = "", "", 0, 0
    # the same in single quotes with " in it (node -e 'console.log("x y")'): 5.1 hands it over without them
    for m in reversed(list(re.finditer(r"""(?<![\w.-])((?:python3?|py|node|php)(?:\.exe)?)[ \t]+(-[cer])[ \t]+'((?:[^'"]|'')*"(?:[^']|'')*)'(?=[ \t]*(?:$|[|;\n]))""", command, re.I))):
        prog = m.group(1).lower().removesuffix(".exe")
        if m.group(2) != INLINE_FLAG.get(prog, "-c") or re.search(r"(?m)^'@", m.group(3)):
            continue
        n += 1
        pre += f"$__py{n} = @'\n" + ("<?php\n" if prog == "php" else "") + m.group(3).replace("''", "'") + "\n'@\n"
        command = _CALL.sub("", command[:m.start()]) + f"$__py{n} | {m.group(1)} " + {"php": "--", "node": "-"}.get(prog, "-X utf8 -") + command[m.end():]
    for m in PY_C.finditer(command):
        prog = m.group(1).lower().removesuffix(".exe")
        if m.start() < pos or m.group(2) != INLINE_FLAG.get(prog, "-c"):
            continue
        i, code, raw = m.end(), "", False
        ends = r"\s;|&<>" + (")" if command.count("(", 0, m.start()) > command.count(")", 0, m.start()) else "")
        while i < len(command):
            if command[i] == '"':
                # a quote in the middle of the code ("...='".date('Y')."'...") closed it there and the rest became
                # PowerShell (2026-12-26): it ends where a word of the shell ends, as long as such a quote follows
                if not (re.match(f"[^{ends}]", command[i + 1:i + 2]) and re.search(f'"(?=[{ends}]|$)', command[i + 1:])):
                    break
                raw, code, i = True, code + '"', i + 1
                continue
            if command[i] == "\\" and i + 1 < len(command) and command[i + 1] in '"\\$`':
                raw = raw or command[i + 1] == '"'
                code += command[i + 1] if command[i + 1] != "$" else "\0"
                i += 2
                continue
            code += command[i]
            i += 1
        # \\$x is the code's own, a bare $dst that the command has set before is PowerShell's: it goes in with its value (2026-12-26)
        # Python and JavaScript have no $dst of their own: there it is always PowerShell's (r'$base\\x.docx' reached Python unfilled)
        fill = ("\0" in code or prog != "php") and [v for v in dict.fromkeys(re.findall(r"\$(\w+)", code))
                                                    if re.search(rf"\${v}\s*=", command[:m.start()], re.I) or v == "env" and prog != "php" and "$env:" in code]
        if fill and not re.search(r'(?m)^"@', code):
            code = re.sub(r"\$(?!(?:" + "|".join(fill) + r")\b)", "`$", code.replace("`", "``")).replace("\0", "`$")
        code = code.replace("\0", "$")
        if i >= len(command) or not (raw or "\n" in code or "$" in code) or re.search(r"""(?m)^['"]@""" if fill else r"(?m)^'@", code):
            continue  # unclosed, simple enough for PowerShell as it is, or the code would close the here-string
        n += 1
        head = "<?php\n" if prog == "php" else ""  # PHP reads a script (with its tag) from standard input
        if fill:  # its values exist only where the call stands
            out += _CALL.sub("", command[pos:m.start()]) + f'(@"\n{head}{code}\n"@) | ' + {"php": f"{m.group(1)} --", "node": f"{m.group(1)} -"}.get(prog, f"{m.group(1)} -X utf8 -")
            pos = i + 1
            continue
        pre += f"$__py{n} = @'\n{head}{code}\n'@\n"
        run_it = {"php": f"{m.group(1)} --", "node": f"{m.group(1)} -"}.get(prog, f"{m.group(1)} -X utf8 -")
        out += _CALL.sub("", command[pos:m.start()]) + f"$__py{n} | {run_it}"
        pos = i + 1
    return pre, out + command[pos:]


def _native_quotes(command: str) -> str:
    """Windows PowerShell 5.1 hands 'text="x"' to a program without its double quotes: grep -o 'text="[^"]*"' failed with
    "Unmatched [", and findstr, rg, git or node got another text than the one written. In the part of a pipeline that starts a
    real program (an .exe on the PATH, not a cmdlet or alias) the double quotes inside '...' are written as \\" and the whole
    stands in its own quotes (grep and the other Git tools read \\" only there)."""
    if '"' not in command or "'" not in command:
        return command
    out, at = [], 0
    for m in re.finditer(r"'(?:[^']|'')*'|\"(?:`.|[^\"`])*\"|\|\|?|&&|[;\n{(]", command):
        if m.group()[0] not in "'\"":
            at = m.end()  # a new command begins here
            continue
        word = re.match(r"\s*&?\s*([\w.-]+)", command[at:m.start()])
        if m.group()[0] == "'" and '"' in m.group() and word and _program_word(word.group(1)):
            inner = re.sub(r'(\\*)"', lambda q: q.group(0) if len(q.group(1)) % 2 else q.group(1) * 2 + '\\"', re.sub(r"\\+$", lambda q: q.group() * 2, m.group()[1:-1]))
            # PowerShell puts its own quotes round a text with a space after an even number of quotes; two pairs would split it
            whole = f'"{inner}"'
            out.append((m.start(), m.end(), f"'{inner if any(c.isspace() and not whole[:i].count(chr(34)) % 2 for i, c in enumerate(whole)) else whole}'"))
    for a, b, new in reversed(out):
        command = command[:a] + new + command[b:]
    return command


PS_OWN = {"echo", "sort", "ls", "cat", "curl", "wget", "tee", "sleep", "diff", "rm", "cp", "mv", "ps", "kill", "pwd", "mount", "write", "select", "where", "compare"}


def _program_word(word: str) -> bool:
    """word starts a real program in Windows PowerShell."""
    w = word.lower()
    if w in PS_OWN or re.fullmatch(r"[a-z]+-[a-z]+", w) and not shutil.which(w):
        return False
    return (shutil.which(w) or "").lower().endswith(".exe")


CMD_ASKS = re.compile(r"^\s*@?(?:findstr|find|where|fc|comp|exit|rem|choice)\b|2>\s*nul\b", re.I)


def _cmd_track_sequence(command: str) -> str:
    """Sorun 01: cmd.exe returns only the last step's code, so "copy missing.jar x & echo done" looked successful.
    In a plain "a & b" sequence a failed step is remembered and the whole command fails. Steps whose code answers a
    question (findstr, where...) or whose error was silenced do not count; blocks, escapes and &&/|| stay as written."""
    mask = re.sub(r'"[^"]*"', lambda m: "x" * len(m[0]), command)
    if re.search(r"""["()^\r\n]|&&|\|\||\b(?:if|for|goto|call|setlocal|errorlevel)\b""", mask.strip(), re.I):
        return command
    cuts = [m.start() for m in re.finditer(r"(?<![<>])&", mask)]  # not the & of 2>&1
    steps = [command[a:b] for a, b in zip([0] + [c + 1 for c in cuts], cuts + [len(command)])]
    steps = [s for s in steps if s.strip()]
    if len(steps) < 2:
        return command
    return "&".join(s if CMD_ASKS.search(s) else f"{s} || set AIIQ_F=1" for s in steps[:-1]) + (
        f"&{steps[-1]} || set AIIQ_F=1& if defined AIIQ_F exit 1")


# "php x.php | Select-Object -First 12": PowerShell ends the program once it has its lines, and its code is then -1: that is no failure (2026-12-26)
FIRST_LINES = re.compile(r"\|\s*select(?:-object)?\b[^|;\n]*\s-f(?:i(?:r(?:st?)?)?)?\b", re.I)
CUT_OK = "if ($LASTEXITCODE -eq -1) { $global:LASTEXITCODE = 0; $__ok = $true; $__aiiq_stepOk = $true }"


def _ps_track_sequence(command: str) -> str:
    """Keep the first failure in a plain sequence, without stopping later diagnostics."""
    if ";" not in command and "\n" not in command:
        return command
    # Keep offsets intact. Don't instrument control flow, escaped syntax, continued
    # pipelines or scripts that inspect the status themselves.
    if re.search(r'''`|@['"]|\$(?:\(|\?|LASTEXITCODE\b|Error\b)''', command, re.I):
        return command
    mask = re.sub(r'''("[^"]*"|'[^']*')''', lambda m: "x" * len(m[0]), command)
    if re.search(r"""['"#{}()]|&&|\|\||[|,=+*/-][ \t]*\r?\n|\n[ \t]*\|""", mask):
        return command
    steps = [m for m in re.finditer(r"[^;\r\n]+", mask) if m[0].strip()]
    if len(steps) < 2:
        return command
    out, start = [], 0
    for step in steps[:-1]:
        out.append(command[start:step.end()])
        start = step.end()
        # Capture $? before any other statement. A pipeline can hide a native failure,
        # so keep the program's actual code even when the last pipeline stage succeeded.
        if PS_QUIET.search(step[0]):
            out.append("; $global:__aiiq_err = $false; $__aiiq_stepOk = $true")
        else:
            out.append(f"; $__aiiq_stepOk = ($? -or {PS_NATIVE_OK}) -and -not $global:__aiiq_err")
        if FIRST_LINES.search(step[0]):
            out.append("; " + CUT_OK)
        out.append("; if (-not $__aiiq_firstExit) { if ($LASTEXITCODE) { $__aiiq_firstExit = $LASTEXITCODE } "
                   "elseif (-not $__aiiq_stepOk) { $__aiiq_firstExit = 1 } }")
    return "".join(out) + command[start:]


def _is_bash(command: str) -> bool:
    """Git Bash is here and can parse it."""
    from ..hostinfo import git_bash
    if not (bash := git_bash()):
        return False
    import subprocess
    try:
        return subprocess.run([bash, "-n", "-c", command], capture_output=True, timeout=10, stdin=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


_LITERAL = re.compile(r"@(['\"])[ \t]*\r?\n.*?\n\1@|<<-?\s*(['\"]?)(\w+)\2[^\n]*\n.*?\n[ \t]*\3\b", re.S)


def outside_texts(command: str, change) -> str:
    """change() on the command itself, never on the text of a file it writes (a here-string, a heredoc): the pip line and the /tmp/ of a
    Dockerfile written that way came out with this computer's paths (2026-12-26)."""
    out, at = [], 0
    for m in _LITERAL.finditer(command):
        out += [change(command[at:m.start()]), m[0]]
        at = m.end()
    return "".join(out) + change(command[at:])


_ELSEWHERE = re.compile(r"(?<![\w.-])(?:wsl|ssh|docker|podman|adb|bash|sh)(?:\.exe)?\s", re.I)  # a.sh is a file name, not sh


def unix_paths(command: str) -> str:
    """/tmp/x and /dev/null given to a Windows program: there is no such folder (C:\\tmp\\...), so `curl -o /dev/null`
    and `> /tmp/page.html` failed and the check they were part of was written again. A line that runs elsewhere (wsl,
    ssh, adb shell) keeps them."""
    if "/tmp/" not in command and "/dev/null" not in command:
        return command
    rows = []
    for ln in command.split("\n"):
        if not _ELSEWHERE.search(ln):
            ln = re.sub(r"(?<![\w/.:\\-])/tmp/", lambda m, ln=ln: m[0] if ln.count("'", 0, m.start()) % 2 else "$env:TMP/", ln)
            ln = re.sub(r"(?<![\w/.:\\-])/dev/null\b", lambda m, ln=ln: m[0] if _quoted_at(ln, m.start()) else "NUL", ln)
        rows.append(ln)
    return "\n".join(rows)


def _quoted_at(line: str, at: int) -> bool:
    """Whether position at stands inside a '...' or "..." text of this line (a script line written into a file, a bash -c command)."""
    quote = ""
    for ch in line[:at]:
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
    return bool(quote)


def null_redirects(text: str) -> str:
    """2>/dev/null -> 2>$null for PowerShell, but never inside a quoted text (wsl bash -c "x > /dev/null", ssh host '...',
    a script line written into a file): $null broke their bash (finding 1299). An unquoted redirect is PowerShell's own, wsl or not."""
    return "\n".join(DEV_NULL.sub(lambda m, ln=ln: m[0] if _quoted_at(ln, m.start()) else
                                  ("*>" if m.group(1) == "&>" else m.group(1)) + "$null", ln) for ln in text.split("\n"))


def spaced_folder(command: str) -> str:
    """cd C:\\Users\\Ada Lovelace\\site && ...: a folder that is there, written without quotes, broke at its space (2026-12-26)."""
    return re.sub(r"(?mi)(^|&&|\|\||;)(\s*(?:cd|chdir|pushd|set-location)\s+)([a-z]:[\\/][^\"'\n;&|]*?)(?=\s*(?:&&|\|\||;|$))",
                  lambda m: f'{m[1]}{m[2]}"{m[3]}"' if " " in m[3] and Path(m[3]).is_dir() else m[0], command)


def ps_script(command: str, pwsh: bool) -> str:
    """Script text for PowerShell: compatibility shims, && / || chains (5.1 only) and a real exit code."""
    command = outside_texts(command, lambda t: spaced_folder(unix_paths(null_redirects(t))))
    quiet = bool(PS_QUIET.search(_last_statement(command)))
    cut = "\n" + CUT_OK if FIRST_LINES.search(_last_statement(command)) else ""
    pre, command = _py_here(command)
    if "@'" not in command and '@"' not in command:
        more, command = _py_inline(command)
        pre += more
        command = _ps_track_sequence(command)
    if not pwsh and "@'" not in command and '@"' not in command:  # here-strings stay as written
        command = _native_quotes(command)
        command = "\n".join(ps_chain(l) if ("&&" in l or "||" in l) and not l.rstrip().endswith("`") else l
                            for l in _logical_lines(command))
    command = pre + command
    if quiet:  # a silenced cmdlet error is not a failure; a native program's own exit code still counts
        return (PS_SHIM + _bash_shim() + command + cut
                + "\nif ($__aiiq_firstExit) { exit $__aiiq_firstExit }"
                + "\nif ($LASTEXITCODE -and -not $global:__aiiq_failed) { exit $LASTEXITCODE }"
                + "\nif ($global:__aiiq_failed) { exit 1 }\nexit 0\n")
    return PS_SHIM + _bash_shim() + command + (PS_TRAILER.replace("\nif ($__aiiq_firstExit)", cut + "\nif ($__aiiq_firstExit)", 1) if cut else PS_TRAILER)


def _bash_shim() -> str:
    """'bash script.sh' typed in PowerShell runs System32\\bash.exe (WSL): with no Linux installed it printed a
    UTF-16 "no distribution installed" message read as 'L i n u x  i ç i n ...' and failed. Git Bash runs it instead."""
    if sys.platform != "win32":
        return ""
    from ..hostinfo import git_bash
    gb = git_bash()
    if not gb:
        return ""
    gb = gb.replace("'", "''")
    return f"function bash {{ & '{gb}' @args }}\nfunction sh {{ & '{gb}' @args }}\n"


# One command line for a program (not source code of the language): "python --version", "node -v", "pip install x".
CLI_LINE = re.compile(r"\s*(python3?|py|pip3?|node|npm|npx|php|composer|git|winget|choco|scoop|dotnet|java|go|cargo|"
                      r"deno|bun|yarn|pnpm|where|which)(\.exe)?(\s+-{1,2}[\w-]+|\s+[\w./:\\-]+)*\s*$", re.I)


SCRIPT_ONLY = re.compile(r"\s*(?:\.[\\/])?([\w./\\-]+\.(py|php|js|mjs|cjs|ts|rb|pl|ps1|sh))((?:[ \t]+[^\n|&;<>]+)?)\s*",
                         re.I)


CD_ONLY = re.compile(r"\s*(?:cd|chdir|Set-Location|sl|pushd)(?:\s+/d)?\s+(?:-Path\s+)?(['\"]?)([^'\";&|<>\r\n]+?)\1\s*;?\s*")


PY_START = re.compile(r"(?:import [A-Za-z_][\w.]*(?:\s*,\s*[\w.]+)*(?: as \w+)?|from [A-Za-z_.][\w.]* import .+"
                      r"|def \w+\(.*\):|class \w.*:|async def \w+\(.*\):)\s*$")


PS_HINT = re.compile(r"(?m)^\s*(?:\$\w+\s*=|[A-Z][a-z]+-[A-Z]\w+\b|param\s*\()")


FFMPEG_NO_Y = re.compile(r"(?m)(?:^|(?<=[;&|(]))[^\S\n]*(?:&\s*)?[\"']?(?:(?! )[\w:\\/. -]*[\\/])?ffmpeg(?:\.exe)?[\"']?(?=\s)(?![^\n;&|]*\s-[yn]\b)")


def looks_python(command: str) -> bool:
    """Multi-line Python source (it starts with an import/def/class line and has no PowerShell syntax)."""
    lines = [ln for ln in command.strip().splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    return len(lines) > 1 and bool(PY_START.match(lines[0].strip())) and not PS_HINT.search(command)         and "<<" not in command


# pip / pip3 / python -m pip / py -m pip / python3 -m pip at the start of a command or after ; && || | (
PIP_CALL = re.compile(r"(?P<pre>^|[;&|(]\s*|\n[^\S\n]*)(?:(?:python3?|py)(?:\.exe)?\s+(?:-\d(?:\.\d+)?\s+)?-m\s+pip3?|pip3?(?:\.exe)?)"
                      r"(?=\s)", re.I)


# A command line that starts with a Python call (python -c / -m / x.py): never the first line of Python source
PY_CMDLINE = re.compile(r"(?:python3?|py)(?:\.exe)?\s+(?:-[a-zA-Z]\b|-\s*<<|[\w./\\:-]+\.py\b)", re.I)
# python / python3 / py as a command at the start of a line or after ; && || | ( - not "-m pip" (venv_pip does that)
PY_CALL = re.compile(r"(?P<pre>^|[;&|(]\s*|\n[^\S\n]*)(?:python3?|py)(?:\.exe)?(?=\s+(?!-m\s+pip))", re.I)


def venv_pip(command: str, shell: str) -> str:
    """Every pip call goes into the app's own Python environment (.venv): scripts run with shell="python" use that
    interpreter, so a package a model installed with a bare `pip` (the system Python's, a Store alias, another
    version) was missing there. The rewrite holds in PowerShell, cmd and bash, inside chains (a && pip install b). A command that
    turns on an environment of the project means that one's pip (2026-12-26: Flask went into the app instead)."""
    if re.search(r"\bactivate(?:\.(?:ps1|bat|fish|csh))?\b", command, re.I):
        return command
    exe = PYTHON.replace("\\", "/") if shell == "bash" else PYTHON
    quoted = f"& \"{exe}\"" if shell in POWERSHELLS else f"\"{exe}\""

    def repl(m: re.Match) -> str:
        pre = m.group("pre")
        call = quoted if not (shell in POWERSHELLS and pre.strip()) else f"& \"{exe}\""
        return f"{pre}{call} -m pip"
    return outside_texts(command, lambda t: PIP_CALL.sub(repl, t))


# One program call whose output goes to a file ("& "C:\...\adb.exe" exec-out screencap -p > shot.png"): no pipeline,
# no PowerShell variables or sub-expressions, so cmd runs it the same way.
NATIVE_REDIRECT = re.compile(
    r"(?:&\s*)?((?:\"[^\"]+\.(?:exe|com|bat|cmd)\"|[^\s\"|;$`()]+\.(?:exe|com)|adb|ffmpeg|ffprobe|sqlite3|git|"
    r"pg_dump|mysqldump|openssl|magick|convert)(?=\s))([^|;$`(){}\n]*?\s\d?>{1,2}\s*(?:\"[^\"]+\"|[^\s\"|;]+))", re.I)


QUOTED_EXE = re.compile(r"^([ \t]*)([\"'][^\"'\n]+\.(?:exe|cmd|bat|com|ps1)[\"'])(?=[ \t]+\S|[ \t]*$)", re.I | re.M)


def build_argv(ctx: ToolContext, shell: str, command: str) -> list[str]:
    """Turn a shell + command into an argv vector. Script shells use an explicit script file."""
    shell = (shell or DEFAULT_SHELL).lower()
    if shell != "python" and "ffmpeg" in command:
        # ffmpeg asks "File exists. Overwrite? [y/N]" and, with no input, gives up: models then delete files or
        # report a video that was never made. -y overwrites (a command that says -n keeps its choice).
        command = FFMPEG_NO_Y.sub(lambda m: m.group(0) + " -y", command)
    if shell == "python" and "\n" not in command.strip():
        # Models often send a shell line to the python "shell" ("python app.py", "app.py arg", "pip install x"),
        # which would run as Python source and fail: run it as the command it is.
        line = command.strip()
        if m := re.fullmatch(r"(?:(?:python3?|py)(?:\.exe)?\s+)?([\w./\\:-]+\.py)((?:\s+.*)?)", line, re.I):
            return [PYTHON, m.group(1), *shlex.split(m.group(2) or "", posix=sys.platform != "win32")]
        if m := re.fullmatch(r"(?:python3?|py)(?:\.exe)?\s+(-m\s+.+|-c\s+.+)", line, re.I):
            return [PYTHON, *shlex.split(m.group(1))]  # posix: quotes around -c code are removed
        if m := re.fullmatch(r"pip3?\s+(.+)", line, re.I):
            return [PYTHON, "-m", "pip", *shlex.split(m.group(1), posix=sys.platform != "win32")]
    if shell == "python" and "\n" in command.strip() and PY_CMDLINE.match(command.lstrip()):
        # FINDINGS2 P3 (p1r2 local, 2026-12-11): shell="python" with a command line of several lines -
        # `python migrate.py a b && python -c "<code over 4 lines>"` - was written into a .py file and failed as
        # Python source ("unterminated string literal") twice; the model gave up on checking its database. Python
        # source never starts with `python -c` / `python x.py`: it is a command line and runs in the system shell,
        # each python call with the app's interpreter.
        shell = "bash" if re.search(r"-\s*<<", command) else DEFAULT_SHELL  # python - <<'EOF' is written for bash
        exe = PYTHON.replace("\\", "/") if shell == "bash" else PYTHON
        call = f'& "{exe}"' if shell in POWERSHELLS else f'"{exe}"'
        command = PY_CALL.sub(lambda m: m.group("pre") + call, command)
    if shell in POWERSHELLS + ("cmd", "bash") and looks_python(command):
        shell = "python"  # Python source sent without shell="python" (it failed as PowerShell before)
    if shell in POWERSHELLS + ("cmd", "bash"):
        command = venv_pip(command, shell)
    if sys.platform != "win32" and shell in POWERSHELLS + ("cmd",) and not shutil.which("pwsh"):
        shell = "bash"  # Linux/macOS without PowerShell: run the command in bash
    shell, command = route_heredoc(shell, command)
    if sys.platform == "win32" and shell in POWERSHELLS and (m := NATIVE_REDIRECT.fullmatch(command.strip())):
        # Windows PowerShell's ">" re-encodes a program's output as UTF-16 text: `adb exec-out screencap -p >
        # shot.png` wrote a broken PNG. cmd redirects the bytes as they are.
        shell, command = "cmd", m.group(1) + m.group(2)
    if shell in POWERSHELLS:
        command = HERE_CLOSE.sub(r"\1", command)
        # "D:\Program Files\Git\cmd\git.exe" init: in PowerShell a quoted path is a string, and a string followed by
        # arguments is a parse error ("Unexpected token 'init'"); the call operator runs it. evren tried four
        # quoted git paths this way, each failing, and concluded git did not work.
        command = QUOTED_EXE.sub(r"\1& \2", command)
    if shell == "bash":
        from ..hostinfo import git_bash
        bash, command = git_bash() or "bash", spaced_folder(command)
        if sys.platform == "win32":  # python3 is only a sign to the Store on Windows (exit code 49)
            command = re.sub(r"(^|[;&|(]\s*|\n[^\S\n]*)python3(?=\s)", r"\1python", command)
        if "\n" not in command.strip():
            return [bash, "-c", command]  # no login shell: profile scripts make every command slower
    if shell in SCRIPT_SHELLS:
        from .task_scratch import script
        if shell in POWERSHELLS:
            exe, seven = _powershell(shell)
            f = script(ctx, ps_script(command, seven), SCRIPT_SHELLS[shell], "utf-8-sig")
            return [exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(f)]
        if shell == "php" and "<?" not in command:  # without its tag PHP prints the source and ends with 0: it was taken for a passed check
            command = "<?php\n" + command
        f = script(ctx, command.replace("\r\n", "\n"), SCRIPT_SHELLS[shell], "utf-8")
        if shell == "bash":
            return [bash, str(f)]
        return [PYTHON if shell == "python" else shell, str(f)]
    if shell == "cmd":
        return ["cmd", "/d", "/s", "/c", _cmd_track_sequence(command)]
    argv = shlex.split(command, posix=sys.platform != "win32")  # "exec": direct argv
    if sys.platform == "win32":  # non-posix split keeps the quotes: "app\x.apk" must reach the program without them
        argv = [_unquote_arg(a) for a in argv]
    if argv and argv[0].lower() in ("python", "python3", "py"):
        argv[0] = PYTHON
    elif argv and argv[0].lower() in ("pip", "pip3"):
        argv[:1] = [PYTHON, "-m", "pip"]
    return argv


INSTALL_HINT = {
    "gh": "winget install --id GitHub.cli -e (macOS: brew install gh; Linux: apt install gh); it also needs `gh auth "
          "login` - without sign-in use fetch_url https://api.github.com/search/repositories?q=... instead",
    "git": "winget install --id Git.Git -e (macOS: xcode-select --install; Linux: apt install git), or download the "
           "repository ZIP with fetch_url save=...",
    "node": "winget install OpenJS.NodeJS.LTS (brew install node; apt install nodejs npm)",
    "npm": "winget install OpenJS.NodeJS.LTS (brew install node; apt install nodejs npm)",
    "npx": "winget install OpenJS.NodeJS.LTS (brew install node; apt install nodejs npm)",
    "php": "winget install PHP.PHP.8.3 (brew install php; apt install php-cli)",
    "composer": "the app installs Composer by itself when PHP is present; or brew install composer / apt install composer",
    "dotnet": "winget install Microsoft.DotNet.SDK.8 (brew install --cask dotnet-sdk; apt install dotnet-sdk-8.0)",
    "ffmpeg": "the app downloads ffmpeg by itself; or winget install Gyan.FFmpeg / brew install ffmpeg / apt install ffmpeg",
    "docker": "Docker Desktop (winget install Docker.DockerDesktop) - ask the user first",
    "wget": "not needed: use fetch_url url=... save=... (or curl.exe -L -o file URL)",
    "unzip": "not needed: use tar -xf file.zip (Windows 10+, macOS, Linux) or Expand-Archive",
    "make": "run the Makefile's steps one by one, or install it (choco install make / brew install make)",
    "go": "winget install GoLang.Go (brew install go; apt install golang)",
    "cargo": "winget install Rustlang.Rustup (curl https://sh.rustup.rs -sSf | sh)",
    "java": "winget install EclipseAdoptium.Temurin.21.JDK (brew install --cask temurin)",
    "kotlinc": "Every .kt file is checked when it is written; to run it, build with gradle (Kotlin plugin)",
    "tsc": "In the project: npm install -D typescript, then npx tsc",
    "ruby": "winget install RubyInstallerTeam.RubyWithDevKit.3.3 (brew install ruby)",
    "flutter": "see the mobile-app-test skill (Flutter SDK)",
    "adb": "Android platform-tools: see the mobile-app-test skill",
}


def _unquote_arg(x: str) -> str:
    """One argv item without the shell quoting a model wrapped around it: "\"a b\"" / '\\"a b\\"' / "'a b'" -> a b."""
    y = x.strip()
    m = re.fullmatch(r"(\\*[\"'])(.*)\1", y, re.S)
    while m and len(y) > 2:
        y = m.group(2)
        m = re.fullmatch(r"(\\*[\"'])(.*)\1", y, re.S)
    return y if y != x.strip() else x


def _shell_join(shell: str, argv: list[str]) -> str:
    """One command line for that shell from separate arguments (each stays one argument: spaces, (tabs) folders)."""
    if shell == "bash":
        return " ".join(shlex.quote(a) for a in argv)
    if shell == "cmd":
        return " ".join(a if re.fullmatch(r"[\w./\\:=-]+", a) else '"' + a.replace('"', '""') + '"' for a in argv)
    # PowerShell: parameter names (-Path) stay bare; anything else with special characters goes in single quotes.
    return " ".join(a if re.fullmatch(r"-\w+|[\w./\\:=-]+", a) else "'" + a.replace("'", "''") + "'" for a in argv)


_SCRIPT_EXT = {"python": ".py", "node": ".js", "php": ".php"}  # (_RUNS below is another thing)


def _no_command(args, root: Path) -> str:
    """run without a command: the exact call to send, with the script this task just wrote when there is one.
    glm4.7-flash (local, 2026-12-22) sent shell=python with no command three times after writing kdv.py."""
    shell = str(args.get("shell") or "").lower()
    ext = _SCRIPT_EXT.get(shell)
    newest = None
    if ext:
        try:
            newest = max((p for p in root.glob(f"*{ext}") if p.is_file()), key=lambda p: p.stat().st_mtime, default=None)
        except OSError:
            newest = None
    if newest is not None:
        return (f'Not run: the command is empty. shell={shell} needs the file to run: argv=["{newest.name}"] '
                f'(or command="{"python" if shell == "python" else shell} {newest.name}").')
    return ("Not run: the command is empty. The program and its arguments go into the argument named command, e.g. "
            "command = python app.py; shell only names the shell.")


async def _spawn_there(ctx: ToolContext, args: dict, body: str, background: bool, place: dict):
    """The command at the chat's place (places.py), in bash there (PowerShell on a Windows machine)."""
    from .. import environment, place_windows
    root = Path(ctx.root)
    home = "powershell" if place_windows.is_windows(place) else "bash"
    command, shell, direct = body.strip(), str(args.get("shell") or home).lower(), args.get("argv")
    if isinstance(direct, str) and direct.strip().startswith("["):
        try:
            direct = json.loads(direct)
        except ValueError:
            direct = None
    if isinstance(direct, list) and direct:
        words = [_unquote_arg(str(x)) for x in direct]
        if shell in ("python", "node", "php") and (words[0].startswith("-") or Path(words[0]).suffix.lower() in (".py", ".js", ".mjs", ".cjs", ".php")):
            words = [{"python": "python3" if home == "bash" else "python"}.get(shell, shell), *words]
        command, shell = (shlex.join(words) if home == "bash" else _shell_join("powershell", words)), home
    if not command:
        return None, ToolResult(False, _no_command(args, Path(ctx.root)))
    if shell in ("node", "php") and "\n" not in command and CLI_LINE.match(command):
        shell = home
    cwd = _path(ctx, places.to_here(place, root, str(args.get("cwd") or ctx.shell_cwd or ".")))
    if not cwd.is_dir():
        if args.get("cwd"):
            return None, ToolResult(False, f"cwd does not exist: {args['cwd']}. Paths are relative to the working directory; "
                                           "leave cwd out to run there.")
        ctx.shell_cwd, cwd = "", root
    if shell not in places.INTERP and (m := CD_ONLY.fullmatch(command)):
        want = places.to_here(place, root, m.group(2).strip().strip("'\""))
        target = next((t for t in (_path(ctx, str(cwd / want)), _path(ctx, want)) if t.is_dir()), None)
        if target is None:
            return None, ToolResult(False, f"cd: no such folder: {want} (commands run in {_rel(ctx, cwd)})")
        ctx.shell_cwd = str(target)
        return None, ToolResult(True, f"working folder for the next commands: {_rel(ctx, target)}")
    op = {"tool": "start" if background else "run", "shell": shell if shell in places.INTERP or (home != "bash" and shell == "cmd") else home,
          "cwd": str(cwd), "command": command, "place": places.line(place)}
    if msg := await gate(ctx, op, policy.decide_command(command, ctx.mode)):
        return None, ToolResult(False, msg)
    limit = float(load_settings()["agent"]["command_timeout"])
    try:
        asked = float(args.get("timeout") or limit)
    except (TypeError, ValueError):
        asked = limit
    try:
        there = await places.command(ctx, place, shell, command, cwd,
                                     environment.get_env(environment.owner_key(ctx.project, (ctx.owner or "").split(":")[0])))
    except places.PlaceError as e:
        return None, ToolResult(False, f"Nothing ran. {e}. Commands of this chat run on {place['name']}, the place the user "
                                       "chose; only the user changes it (the place button above the message box).")
    ctx.commands.append(command)
    info = await manager.start(there["argv"], str(cwd if cwd.is_dir() else root), there["env"], owner=ctx.owner or ctx.run_id,
                               timeout=None if background else min(asked, limit), background=background, label=command,
                               log_dir=(ctx.session_dir or root / ".aiiq") / "logs", hard_timeout=None if background else limit,
                               keep_for=asked if not background and asked > limit else None, there=there)
    info.build_key, info.shell = None, home
    info.__dict__["command"] = command
    if background:
        _FOLLOW.add(task := asyncio.create_task(places.follow(info)))
        task.add_done_callback(_FOLLOW.discard)
    return info, None


_FOLLOW: set = set()


async def _spawn(ctx: ToolContext, args: dict, body: str, background: bool):
    if place := places.for_ctx(ctx):
        return await _spawn_there(ctx, args, body, background, place)
    command = body.strip()
    shell = args.get("shell") or DEFAULT_SHELL
    direct = args.get("argv")
    if isinstance(direct, str) and direct.strip().startswith("["):
        try:
            direct = json.loads(direct)
        except ValueError:
            direct = None
    if isinstance(direct, list) and direct and all(isinstance(x, (str, int, float)) for x in direct):
        # A program with its arguments, started directly: no shell parsing, no quoting problems, fastest start.
        # Each item is already one argument: shell quotes a model wrapped around it ("\"simple cli\"", '\\"x\\"')
        # would reach the program as part of the text.
        direct = [_unquote_arg(str(x)) for x in direct]
        asked_shell = args.get("shell")
        interp = {"python": "python", "node": "node", "php": "php"}.get(asked_shell or "")
        if interp and Path(direct[0]).stem.lower() not in (interp, "python3", "py", "nodejs") \
                and (direct[0].startswith("-") or Path(direct[0]).suffix.lower() in (".py", ".js", ".mjs", ".cjs", ".php")):
            # shell="python" argv=["-m", "shop.cli"] means `python -m shop.cli`: "-m" was taken for a program
            # ("program '-m' is not installed", nemotron-3-ultra). The interpreter the shell names comes first.
            direct = [interp, *direct]
        if (asked_shell in ("bash", "powershell", "powershell5", "pwsh", "cmd")
                and not _which(direct[0], policy.minimal_env().get("PATH"))
                and not Path(direct[0]).is_file()):
            # argv=["Move-Item", ...] with shell=powershell, argv=["mv", ...] with shell=bash: a cmdlet or a shell
            # command is no program on PATH, so started directly it "is not installed" and nothing ran. It belongs
            # to the shell that was named: run it there, each argument quoted for that shell.
            shell, command, direct = asked_shell, _shell_join(asked_shell, direct), None
        else:
            shell, command = "exec", " ".join(shlex.quote(x) if " " in x else x for x in direct)
    if not command:
        return None, ToolResult(False, _no_command(args, Path(ctx.root)))
    if shell not in SHELLS and isinstance(shell, str) and shell.strip() and shutil.which(shell.strip()):
        # shell="git" command="init" (also npm, docker, ffmpeg...): the program was named as the shell, so "init" was
        # started as a program of its own and "is not installed" - evren lost dozens of calls on it. The program and
        # its arguments are one command line of the system shell.
        prog = shell.strip()
        if not re.match(rf"(?i)\s*{re.escape(prog)}(?:\.exe)?\b", command):
            command = f"{prog} {command}"
        shell = DEFAULT_SHELL
    if shell in ("python", "node", "php") and CLI_LINE.match(command) and "\n" not in command.strip():
        # A command line ("python --version", "pip install x") sent with shell=python would run as Python source
        # (NameError): it belongs to the system shell.
        shell = DEFAULT_SHELL
    cwd = _path(ctx, args.get("cwd") or ctx.shell_cwd or ".")
    if not cwd.is_dir() and not args.get("cwd"):
        ctx.shell_cwd, cwd = "", Path(ctx.root)  # the folder a cd went to was removed since
    if not cwd.is_dir():
        # "[WinError 267] The directory name is invalid" said nothing (a guessed /mnt/e/... path of another folder)
        return None, ToolResult(False, f"cwd does not exist: {args.get('cwd') or ctx.shell_cwd}. Paths are relative to "
                                f"the task folder ({ctx.root}); leave cwd out to run there.")
    if shell in ("python", "node", "php") and re.match(r"\s*-{1,2}[A-Za-z]", command) and "\n" not in command.strip():
        # shell=php with "-S 127.0.0.1:8000": the flags were run as PHP code, the "server" exited at once, and the
        # model concluded that servers cannot run here. They are the interpreter's arguments.
        command, shell = f"{'php' if shell == 'php' else 'node' if shell == 'node' else PYTHON} {command.strip()}", \
            DEFAULT_SHELL
        if shell == "powershell" and command.startswith(PYTHON):
            command = f'& "{PYTHON}"' + command[len(PYTHON):]
    if shell in ("python", "node", "php") and (sm := SCRIPT_ONLY.fullmatch(command)) and (cwd / sm.group(1)).is_file():
        # shell=php with "database.php" as the code: PHP printed the text "database.php" and nothing ran (exit 0).
        # The model meant the file: run it from the system shell with its interpreter (below).
        shell = DEFAULT_SHELL
    if shell in ("powershell", "cmd", "bash") and (sm := SCRIPT_ONLY.fullmatch(command)) \
            and (cwd / sm.group(1)).is_file():
        # "create_db.php" alone: Windows only opens the file with its associated app (exit 0, nothing ran) and a
        # weak model ran it 15 times wondering why the tables never appeared. Run it with its interpreter.
        ext = sm.group(2).lower()
        interp = {"py": ("& " if shell == "powershell" else "") + f'"{PYTHON}"',"php": "php", "js": "node", "mjs": "node", "cjs": "node", "ts": "npx tsx",
                  "rb": "ruby", "pl": "perl", "sh": "bash"}.get(ext)
        if ext == "ps1":
            command = f"& ./{sm.group(1)}" if shell == "powershell" else f"powershell -File {sm.group(1)}"
        elif interp:
            command = f"{interp} {sm.group(1)}" + (sm.group(3) or "")
    if shell in ("powershell", "cmd", "bash") and (m := CD_ONLY.fullmatch(command)):
        # Each command runs in its own process, so a lone "cd" would change nothing: remember it instead,
        # like a terminal does, and run the following commands there.
        want = m.group(2).strip().strip("'\"")
        target = _path(ctx, str(cwd / want))
        if not target.is_dir():
            # list_dir shows paths from the task folder, so a model writes "cd app" again while already in app/:
            # take the path from the task folder too, and say plainly when it is the folder we are in.
            from_root = _path(ctx, want)
            if from_root.is_dir():
                target = from_root
            elif cwd.name.lower() == Path(want.rstrip("/\\")).name.lower():
                return None, ToolResult(True, f"already in {_rel(ctx, cwd)}: commands run here now (no cd needed)")
            else:
                return None, ToolResult(False, f"cd: no such folder: {want} (commands run in {_rel(ctx, cwd)})"
                                        + _did_you_mean(ctx, Path(want.rstrip('/\\')).name))
        ctx.shell_cwd = str(target)
        return None, ToolResult(True, f"working folder for the next commands: {_rel(ctx, target)} (list_dir / read_file "
                                      "paths still start at the task folder)")
    from .task_scratch import directory, unsafe_cleanup
    command = _quoted_folders(command, (str(ctx.root), str(directory(ctx))))
    op = {"tool": "start" if background else "run", "shell": shell, "cwd": str(cwd), "command": command}
    if unsafe_cleanup(command):
        return None, ToolResult(False, "Shared temp cleanup refused. Use AIIQ_TASK_TEMP for task-owned scratch.")
    if re.search(
            r"(?im)^\s*(?:mkdir|md)\s+[^;&|\n]+\s+(?:copy|del|echo|done|cd|move|cp|mv|copy-item|gradle)\s+[^;&|\n]+",
            re.sub(r"""'[^'\n]*'|"[^"\n]*"(?=\s|$)""", "quoted", command)):
        return None, ToolResult(False, "Missing command separators after mkdir. Use separate commands or semicolons.")
    from . import command_checks
    converter_install = re.search(r"(?i)\b(?:pip3?|npm)\s+(?:install|i)\s+[^;&|\n]*\b(?:cairosvg|sharp)\b", command)
    if converter_install:
        if re.fullmatch(r"(?i)(?:python3? -m )?pip3? install cairosvg(?:==[\d.]+)?", command.strip()):
            venv = cwd / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
            if not venv.is_file():
                return None, ToolResult(False, "Use a project virtual environment for CairoSVG. "
                                        "Create .venv with python -m venv .venv, then retry.")
            direct = [str(venv), "-m", "pip", "install", command.split()[-1]]
            shell, command = "exec", " ".join(shlex.quote(x) for x in direct)
            op.update(command=command, shell=shell)
    build_key = (await asyncio.to_thread(command_checks.build_key, ctx, cwd, command)
                 if "gradle" in command.lower() else None)
    if msg := await gate(ctx, op, policy.decide_command(command, ctx.mode)):
        return None, ToolResult(False, msg)
    env = policy.minimal_env()  # the PATH as it is now (a program installed a moment ago is found)
    from .. import environment  # the project's own variables (Environment panel): DATABASE_URL, API keys...
    env.update(environment.get_env(environment.owner_key(ctx.project, (ctx.owner or "").split(":")[0])))
    scratch = str(directory(ctx))
    env.update(AIIQ_TASK_TEMP=scratch, TMP=scratch, TEMP=scratch, TMPDIR=scratch)
    try:  # the app's Android / Kotlin toolchain (data/mobile): gradle, adb, emulator, sdkmanager work in commands
        from . import mobile
        mobile.add_to_run_env(env)
    except Exception:  # noqa: BLE001 - optional
        pass
    # Python scripts read other programs' output as UTF-8 and print UTF-8: with the Windows code page, a script that
    # ran php printed "VeritabanÄ± baÅŸarÄ±yla" (Turkish text decoded twice).
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    # A Python server's banner ("Uvicorn running on ...", "Serving HTTP on ...") reaches the pipe at once: buffered,
    # it came only when the buffer filled, so a running server looked silent and "not ready".
    env.setdefault("PYTHONUNBUFFERED", "1")
    # programs the model runs send no usage statistics of their own (the common opt-out; HyperFrames, Next.js, Gatsby,
    # Homebrew and others read it): the model ran "npx hyperframes events" without the user's answer (finding 979)
    env.setdefault("DO_NOT_TRACK", "1")
    if background and re.search(r"\bphp(?:\.exe)?\b.*?\s-S\s|\bartisan\s+serve\b", command, re.I):
        from .servers import php_log_dir  # the server says why a page failed (see tools/servers.py)
        env["PHP_INI_SCAN_DIR"] = env.get("PHP_INI_SCAN_DIR", "") + os.pathsep + str(php_log_dir())
    # Git Bash turned "wsl cat /mnt/c/..." into "D:/Program Files/Git/mnt/c/..." (live run): /mnt/ paths are WSL's.
    # The same with a phone's paths: "adb shell uiautomator dump /sdcard/ui.xml" looked for C:/Program Files/Git/sdcard.
    env.setdefault("MSYS2_ARG_CONV_EXCL", "/mnt/;/sdcard;/data/;/storage/;/system/")
    # Java programs (Maestro, Gradle's client, sdkmanager) print with the Windows code page: Maestro showed "Tanmsz"
    # for "Tanımsız" and 'Tap on ""' for ÷. Their start scripts read JAVA_OPTS (silently, unlike JAVA_TOOL_OPTIONS,
    # which prints a note on every start): UTF-8 output, the same as everything else the app reads.
    env.setdefault("JAVA_OPTS", "-Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8 "
                                "-Dsun.stdout.encoding=UTF-8 -Dsun.stderr.encoding=UTF-8")
    if isinstance(direct, list) and direct and shell == "exec":
        argv = list(direct)
        exe = _which(argv[0], env.get("PATH"))
        if Path(argv[0]).stem.lower() in ("pip", "pip3"):
            argv = [PYTHON, "-m", "pip", *argv[1:]]  # packages always go into the app's .venv (see venv_pip)
        elif argv[0].lower() in ("python", "python3", "py"):
            argv[0] = PYTHON
        elif exe:
            argv[0] = exe  # resolves npm -> npm.cmd on Windows
        elif not Path(argv[0]).is_file() and not (cwd / argv[0]).is_file():
            # Not on PATH: say so in plain words (the OS said only "WinError 2: the system cannot find the file").
            name = Path(argv[0]).stem.lower()
            how = INSTALL_HINT.get(name, "")
            return None, ToolResult(False, f"program '{argv[0]}' is not installed or not on PATH, so nothing ran."
                                    + (f" Install it: {how}." if how else " Install it (winget / brew / apt / npm / pip)")
                                    + " Or take another route that needs no extra program (fetch_url for web / GitHub "
                                    "API and downloads, tar for archives, python for scripts).")
    else:
        argv = build_argv(ctx, shell, command)
    ctx.commands.append(command)
    limit = float(load_settings()["agent"]["command_timeout"])
    try:
        asked = float(args.get("timeout") or limit)
    except (TypeError, ValueError):
        asked = limit
    # the model's own timeout is soft: a command still working gets up to the app's limit (process_manager._supervise).
    # A longer one than the app's limit is not waited for in the foreground: at the limit the command becomes a
    # background job that may run until the model's time (timeout=600 on a 6-minute download held the task and the
    # chat for the whole download, live test 2026-12-13); the model waits for it with process wait=N.
    timeout = None if background else min(asked, limit)
    info = await manager.start(argv, str(cwd), env, owner=ctx.owner or ctx.run_id, timeout=timeout,
                               log_dir=(ctx.session_dir or ctx.root / ".aiiq") / "logs",
                               background=background, label=command, hard_timeout=None if background else limit,
                               keep_for=asked if not background and asked > limit else None)
    info.build_key = build_key
    info.shell = shell
    # (No extra "process" step: the start tool's own step already shows the command; the copy appeared as a second,
    # untitled "Process started" line in the trace and the steps export.)
    return info, None


CALL_SCOPE = ContextVar("call_scope", default=None)
READ_TOOLS_AS_CMD = {"list_dir", "read_file", "search_code", "system_info", "hardware_info", "software_info", "mobile_info"}


async def _tool_as_command(ctx, args, body) -> ToolResult | None:
    """`run list_dir` / `run read_file app.py`: the model typed an app tool's name as a shell command and PowerShell
    answered "list_dir is not recognized" (a failed step and a debug turn). A read-only tool is called for real; any
    other gets a clear one-line correction."""
    import shutil
    from .registry import TOOLS
    cmd = (body or str(args.get("command") or "")).strip()
    argv = args.get("argv")
    if argv:
        if isinstance(argv, str):
            try:
                argv = json.loads(argv)
            except ValueError:
                return ToolResult(False, "Invalid argv. Use an argument array.")
        if not isinstance(argv, list) or not argv:
            return ToolResult(False, "Invalid argv. Use an argument array.")
        cmd = " ".join(map(str, argv))
    if not cmd:
        return None
    match = re.match(r"^([\w-]+)(?:\s|$|\()", cmd)
    if not match:
        return None
    head, rest = match[1], cmd[match.end():]
    if not argv and args.get("shell") in ("python", "node", "php"):
        return None
    if head not in TOOLS or head in ("run", "start", "stop") or shutil.which(head):
        return None
    tool_ = TOOLS[head]
    from .registry import example_call
    scope = CALL_SCOPE.get()
    if (head in READ_TOOLS_AS_CMD and (scope is None or head in scope)
            and "\n" not in cmd and "(" not in cmd and not re.search(r"[;&|=\x60$<>]", rest)
            and (not rest or head in ("read_file", "list_dir", "search_code"))):
        rest = rest.strip().strip("'\"")
        if not rest and tool_.required:
            return ToolResult(False, "Missing argument. Example: " + example_call(head))
        values = {} if tool_.main or not rest else {"path": rest}
        res = await tool_.fn(ctx, values, rest if tool_.main else "")
        return ToolResult(res.ok, f"[`{head}` is an app tool, not a shell command: it was called as the tool.]\n"
                          + res.output, res.data)
    return ToolResult(False, f"`{head}` is an app tool, not a shell command: send a call of its own to "
                             f"{head}, in the same form as your run call, with its arguments: {', '.join(tool_.params) or 'none'}.")


ERR_AT = re.compile(r"((?:[A-Za-z]:)?[\w ./\\()~-]+?\.(?:js|mjs|cjs|jsx|ts|tsx|py|php|kt|kts|java|json|css|scss|html|vue|"
                    r"dart|swift|go|rs|rb|cs|xml|gradle|yaml|yml|ps1|sh|sql|c|cc|cpp|h|vue|svelte))[:(](\d{1,6})")


_NO_SCRIPT = re.compile(r"Could not open input file: (\S+)|can't open file '([^']+)'|Cannot find module '([^'\n]+\.[cm]?js)'|"
                        r"Could not find or load main class (\S+)|error: file not found: (\S+)")


_NO_PROGRAM = re.compile(r"The term '([^'\n]{1,80})' is not recognized|(?m:^(?:\[stderr\] )?([\w.-]+) : [^\n]*tanınmıyor)|"
                         r"'([^'\n]{1,80})' is not recognized as an internal|(?m:([\w.-]+): command not found)")


def _missing_script(ctx, out: str) -> str:
    """The file a command was to run is not there: where a file of that name is, or what the folder holds."""
    if m := _NO_PROGRAM.search(out or ""):
        name = next(g for g in m.groups() if g).strip("'\"")
        stem = Path(name).stem.lower()
        from ..workspace import IGNORED
        cwd = Path(getattr(ctx, "shell_cwd", None) or ctx.root)
        for d in dict.fromkeys((cwd, Path(ctx.root), *(p for p in Path(ctx.root).glob("*/") if p.name not in IGNORED))):  # it is there, only not on the PATH
            for at in (d, d / "node_modules/.bin", d / ".venv/Scripts", d / ".venv/bin", d / "venv/Scripts"):
                if hit := next((f for e in ("", ".bat", ".cmd", ".ps1", ".exe") if (f := at / (stem + e)).is_file()), None):
                    how = f"npx {stem}" if ".bin" in at.parts else f".\\{hit.name}" if sys.platform == "win32" else f"./{hit.name}"
                    return f"\n[App: {_rel(ctx, hit)} is there but not on the PATH: from {_rel(ctx, d) or 'the working folder'} call it as {how}" + ("]" if at == d or ".bin" in at.parts else f" in {_rel(ctx, at)}]")
        if stem.replace("-", "").isalnum() and not (ctx.root / name).exists():
            how = INSTALL_HINT.get(stem) or "install it (winget / npm / pip), or do it another way"
            return f"\n[App: the program {name} is not on the PATH of this shell. {how}]"
    if not (m := _NO_SCRIPT.search(out or "")):
        return ""
    name = Path(next(g for g in m.groups() if g).replace("\\", "/")).name
    from .editing import _walk
    files = [p for _, p in zip(range(4000), _walk(Path(ctx.root)))]
    same = [_rel(ctx, p) for p in files if p.name.lower() == name.lower() or p.stem.lower() == name.lower()]
    if same:
        return f"\n[App: {name} is at {', '.join(same[:4])}]"
    kind = [_rel(ctx, p) for p in files if p.suffix == Path(name).suffix][:12] or [_rel(ctx, p) for p in files][:12]
    return f"\n[App: there is no {name} in this folder. It has: {', '.join(kind) or 'no files'}]"


def named_places(root: Path, out: str):
    """(file of the project, line) for each place an error text names, in its order."""
    from urllib.parse import unquote
    root, seen = Path(root).resolve(), set()
    # Kotlin / Gradle write file:///C:/Users/Some%20Name/Main.kt:7:23
    text = re.sub(r"file:///?(\S+)", lambda m: "\n" + unquote(m[1]), out or "")
    text = re.sub(r'File "([^"]+)", line (\d+)', r"\1:\2", text)
    # PHP: "... in C:\\x\\page.php on line 15" / "in page.php:15" - its place was never read, so a model went round one
    # wrong character for 6 minutes with `php -l` (2026-12-24)
    text = re.sub(r"\bin (\S(?:[^\n]*?\S)?\.\w{2,5}) on line (\d+)", r"\n\1:\2", text)
    for m in ERR_AT.finditer(text):
        raw, line = m.group(1).strip(), int(m.group(2))
        if "(" in raw and not (root / raw).is_file():
            raw = raw.rsplit("(", 1)[1]  # a stack line: "at com.x.Main.run(Main.java:12)"
        raw = re.sub(r"^(?:at|in|from)\s+", "", raw)
        try:
            p = (Path(raw) if Path(raw).is_absolute() else root / raw).resolve()
            p.relative_to(root)
        except (OSError, ValueError):
            continue
        if not p.is_file():  # a stack line names the file without its folder; a command run in a subfolder counts from there
            from .editing import _walk
            tail = "/" + raw.replace("\\", "/").removeprefix("./")
            same = [f for i, f in zip(range(4000), _walk(root)) if f.as_posix().endswith(tail)]
            p = same[0] if len(same) == 1 else p
        if not p.is_file() or (str(p), line) in seen or p.stat().st_size > 2_000_000:
            continue
        seen.add((str(p), line))
        yield p, line


def error_spot(root: Path, out: str) -> str:
    """" | app.py line 3: `code`": where in the project a stack trace starts from ('' when it names no project file)."""
    at = list(named_places(root, out))
    if not at:
        return ""
    p, n = at[-1] if "Traceback (most recent call last)" in out else at[0]  # Python prints the deepest call last
    lines = p.read_text(encoding="utf-8", errors="replace").split("\n")
    code = f": `{lines[n - 1].strip()[:160]}`" if 0 < n <= len(lines) else ""
    return f"  | {p.relative_to(Path(root).resolve()).as_posix()} line {n}{code}"


def error_context(ctx, out: str) -> str:
    """A failed command names a file and line (app.js:19, File "x.py", line 7, Main.kt:(12, 5)): those lines as they
    are on disk now go with the result. A weak model "fixed" a SyntaxError at app.js:19 five times from memory - "the
    brace is already there, the error goes on" - because it never saw line 19."""
    parts = []
    for _, (p, line) in zip(range(2), named_places(ctx.root, out)):
        lines = p.read_text(encoding="utf-8", errors="replace").split("\n")
        lo, hi = max(1, line - 5), min(len(lines), line + 4)
        body = "\n".join(f"{'>' if i == line else ' '}{i:5d} | {lines[i - 1][:240]}" for i in range(lo, hi + 1))
        parts.append(f"\n[App: {_rel(ctx, p)} lines {lo}-{hi} as they are on disk now (> = the reported line; the "
                     f"cause is often a line or two before it)]\n{body}")
        if p.suffix.lower() == ".php" and (spot := next((s for n, s in syntax.check_syntax(p, 0) or [] if n == line and "[here:" in s), "")):
            parts.append(f"\n[App: {spot}]")
    return "".join(parts)


@tool("run", '<tool name="run" shell="powershell|powershell5|pwsh|cmd|bash|python|node|php|exec" cwd="." timeout="300">command or script</tool>',
      "Run a command or a whole script and wait for it; returns the exit code and the end of the output. "
      "Multi-line scripts: the source with shell=python/node/powershell/bash (it runs as a file: no quoting, no"
      " heredoc). argv=[\"git\", \"log\", \"-1\"] starts a program without a shell (exact arguments). File contents "
      "go through write_file. Run tests with their runner (python -m pytest x.py, npm test, go test ./...): how"
      " many ran and passed is the evidence. Private temporary files go under $AIIQ_TASK_TEMP.",
      {"command": S("Command line or script source"), "shell": S("Interpreter", enum=SHELLS),
       "expected_outputs": {"type": "array", "items": {"type": "string"},
                            "description": "Expected new or updated non-empty output files relative to cwd"},
       "argv": {"type": "array", "items": {"type": "string"}, "description": "Program and arguments, run without a shell"},
       "cwd": S("Working directory, default '.'"), "timeout": {"type": "integer", "description": "Seconds"},
       "notify": {"type": "boolean", "description": "Long job (large download, install): if it is still running when "
                  "this task ends, the app wakes this chat when it finishes, so you continue then"}},
      main="command", required=())
async def run(ctx, args, body):
    # The app's own folders stay out of git in the work folder (also right after a `git init` of this very call,
    # before the model's next `git add .`): see sessions.git_exclude.
    from .. import sessions
    sessions.git_exclude(ctx.root)
    try:
        return await _run_body(ctx, args, body)
    finally:
        sessions.git_exclude(ctx.root)


# "gradlew assembleDebug 2>&1 | tail -50" holds every line back until the build is over: the user looked at "no output
# yet" for a ten-minute build, the silence sent it to the background, and in bash the exit code was tail's own (2026-12-25).
# The app does the cutting itself: the command runs without the pipe, live, and the model gets the last lines it asked for.
LAST_LINES = re.compile(r"\s*\|\s*(?:tail\s+(?:-n\s*)?-?(\d{1,4})|(?:Select-Object|select)\s+-Last\s+(\d{1,4}))\s*$", re.I)
_QUIET = re.compile(r"\s*(?:cd|pushd|Set-Location|sl)\b[^|]*|\s*(?:export\s+)?\$?[\w:]+\s*=[^|]*|\s*", re.I)


# `flutter analyze` ends as failed for mere notices ("is deprecated"): 11 of 81 failed commands were that, "&& flutter test" behind it never ran and
# the models went on repairing what was no fault (counted on 2026-12-26).
NOTICES = re.compile(r"(\bflutter(?:\.bat)?[\"']?\s+analyze\b)(?![^;&|\n]*fatal-infos)", re.I)


def live_tail(command: str) -> tuple[str, int]:
    """(the command without its closing "| tail -N", N); (command, 0) when other parts of the line print too."""
    m = LAST_LINES.search(command or "")
    if not m or "\n" in command.strip():
        return command, 0
    head = command[:m.start()]
    parts = re.split(r"""(?:;|&&)(?=(?:[^"']|"[^"]*"|'[^']*')*$)""", head)
    if not all(_QUIET.fullmatch(p) for p in parts[:-1]) or "||" in head:
        return command, 0
    return head, int(m[1] or m[2])


_LAUNCH_CMD = re.compile(r"""^\s*start\s+(?:"[^"]*"\s+)?(?:/(?:b|min|max|low|normal|high)\s+)+(?=\S)""", re.I)
_PS_VALUE = r"""(?:'[^']*'|"[^"]*"|[^\s,'";|]+)"""
_LAUNCH_PS = re.compile(rf"""^\s*(?:\$\w+\s*=\s*)?(?:Start-Process|saps|start)\s+(?:-FilePath\s+)?({_PS_VALUE})\s+(?:-(?:ArgumentList|Args)\s+)?"""
                        rf"""({_PS_VALUE}(?:\s*,\s*{_PS_VALUE})*)((?:\s+-(?:PassThru|NoNewWindow|WindowStyle\s+\w+|RedirectStandard(?:Output|Error)\s+{_PS_VALUE}))*)\s*;?\s*$""", re.I)
_LOG_FILE = re.compile(r"\s+(?:1?>{1,2}|&>{1,2})\s*([\w.-]+\.(?:log|txt|out))(\s+2>&1)?\s*&?\s*$")


def plain_server(command: str) -> tuple[str, str]:
    """(a server's command without the launcher and the log file around it, that file's name). `start /B php -S ... > server.log`,
    `Start-Process php -ArgumentList '-S',...`: the launcher went, the server stayed behind as nobody's process (its port was
    then "used by php.exe", two restarts failed), and errors that go to a file are never seen by the app (run of 2026-12-26)."""
    text = _LAUNCH_CMD.sub("", command.strip())
    if m := _LAUNCH_PS.match(text):
        words = [w.strip("'\"") for w in re.findall(_PS_VALUE, m[2])]
        if not words[0].startswith("-") or re.match(r"-{1,2}\w", words[0]) and len(words[0]) < 12:
            text = " ".join(w if " " not in w or len(words) == 1 else f'"{w}"' for w in [m[1].strip("'\""), *words])
            log = re.search(rf"-RedirectStandardOutput\s+({_PS_VALUE})", m[3], re.I)
            if SERVER_CMD.search(text):
                return text, log[1].strip("'\"") if log else ""
            text = command.strip()
    if not SERVER_CMD.search(command_line(text)):
        return command, ""
    if m := _LOG_FILE.search(text):
        return text[:m.start()], m[1]
    return text, ""


# Work that is over when it ends. Everything else before a server (PORT=3000, activate, nvm use, cd) may be meant for the server itself: it stays in its shell
_ENDS_ITSELF = re.compile(r"\s*(?:del|erase|rm|rmdir|rd|ri|Remove-Item|mkdir|md|ni|New-Item|copy|cp|xcopy|Copy-Item|move|mv|Move-Item|ren|touch|echo|type|cat|ls|dir|git|composer|sqlite3|mysql|psql"
                          r"|php(?:\.exe)?\s+(?!-S)|(?:python3?|py|node)(?:\.exe)?\s+[\w./\\-]+\.\w+|(?:npm|pnpm|yarn|bun)\s+(?:i|ci|install|run\s+build|build)|npx\s+(?:tsc|prisma|tailwindcss)|pip3?\s+install"
                          r"|(?:python3?|py)\s+(?:-m\s+pip|manage\.py\s+\w*migrat)|(?:dotnet|go|cargo|mvn|gradle)\s+(?:build|restore|compile|package)|tsc)(?=\W|$|\w)", re.I)


def before_server(command: str) -> tuple[str, str, str, bool] | None:
    """`del shop.db` and, on the next line (or after &&), the server: what comes first is done first. As one background command
    nothing of it ran while the port was still taken: the database the model wanted to rebuild stayed the old one."""
    text = (command or "").strip()
    if "<<" in text or "`" in text or "@'" in text or '@"' in text:
        return None
    parts = [p for p in re.split(r"""\s*(?:&&|;|\n)\s*(?=(?:[^"']|"[^"]*"|'[^']*')*$)""", text) if p.strip()]
    if len(parts) < 2 or not SERVER_CMD.search(command_line(parts[-1])) or any(not _ENDS_ITSELF.match(p) or SERVER_CMD.search(command_line(p)) for p in parts[:-1]):
        return None
    chained = "&&" in text
    return (" && ".join(parts[:-1]) if chained else "\n".join(parts[:-1]) + "; "), parts[-1], "", False


def true_shell(args: dict, body: str) -> dict:
    """shell="php" with `php -S 127.0.0.1:8000 -t . > server.log 2>&1 &` and six lines of curl: a shell script, not PHP code.
    Read as code PHP printed the text and ended with 0 - "the server ENDED", three more tries (run of 2026-12-26). No program
    starts with its own interpreter's name and a flag or a file."""
    own = {"php": "php", "python": r"python3?|py", "python3": r"python3?|py", "py": r"python3?|py", "node": "node"}.get(str(args.get("shell") or "").lower())
    first = next((ln for ln in (body or "").splitlines() if ln.strip() and not ln.lstrip().startswith("#")), "")
    if own and re.match(rf"""\s*(?:{own})(?:\.exe)?\s+(?:-{{1,2}}[\w]|["']?(?:[A-Za-z]:)?[\w./\\ -]+\.(?:php|py|[mc]?js)\b)""", first):
        if "\n" not in body.strip():  # `node -e "..."` with shell=node: node read the line as its program, twice in one drawing job (2026-12-26)
            return {**args, "shell": DEFAULT_SHELL}
        from ..hostinfo import git_bash
        return {**args, "shell": "bash" if sys.platform != "win32" or git_bash() else DEFAULT_SHELL}
    return args


def behind(command: str) -> tuple[str, str, str, bool] | None:
    """`php -l a.php && php -S 127.0.0.1:8080 & sleep 2 && curl ...`: (what comes first, the server, what comes after it,
    the server ends with it). PowerShell refuses the sign, and as one server line the checks around it gave no result."""
    text = (command or "").strip()
    if re.search(r"<<|`|@['\"]|^\s*(?:for|while|if|function)\b|[{}]", re.sub(r"""(?<!@)"[^"\n]*"|(?<!@)'[^'\n]*'""", "q", text), re.M) or not SERVER_CMD.search(command_line(text)):
        return None
    m = re.match(r"""((?:[^"'&]|"[^"]*"|'[^']*'|&&|(?<=>)&|&(?=>))*?)(?<![&>])&(?![&>\d])[\s;]*(\S.*)$""", text, re.S)
    if not m:
        return None
    cut = r"\s*(?:&&|;|\n)\s*(?=(?:[^\"']|\"[^\"]*\"|'[^']*')*$)"
    parts = [p for p in re.split(cut, m[1].strip()) if p]
    # "pkill x; sleep 1; server &": with ; the server starts whatever came before it answered
    first = " && ".join(parts[:-1]) if "&&" in m[1] else "".join(p + "; " for p in parts[:-1])
    if not SERVER_CMD.search(parts[-1]) or any(SERVER_CMD.search(command_line(p)) for p in parts[:-1]):
        return None
    after = [p for p in re.split(cut, m[2].strip()) if p]
    own = re.compile(r"(?:sleep\s+[\d.]+|Start-Sleep\b[^|]*|\w+=\$!|(?:kill|wait)\b[^|]*(?:%\d|\$!|\$\w+)[^|]*|jobs|disown)\s*$")
    server = re.sub(r"\s*(?:&>|\d?>{1,2})\s*(?:/dev/null|\$null|&\d)", "", re.sub(r"^nohup\s+", "", parts[-1]))
    return first, server.strip(), (" && " if "&&" in m[2] else "; ").join(p for p in after if not own.match(p)), any(p.startswith("kill") for p in after)


async def _with_server(ctx, args, parts: tuple[str, str, str, bool]) -> ToolResult:
    first, server, after, ends = parts
    args = {k: v for k, v in args.items() if k != "command"}
    said = []
    loose, first = first.endswith("; "), first.removesuffix("; ")
    if first:
        res = await _run_body(ctx, args, first)
        said.append(res.output)
        if not res.ok and not (loose and not res.output.startswith("DENIED by user")):
            return ToolResult(False, "\n".join([*said, f"[The server `{server}` was not started: this came first and failed.]"]), res.data)
    up = await start(ctx, args, server)
    said.append(f"[`{server}` is a server: started in the background with start.]\n{up.output}")
    if not up.ok or not after:
        return ToolResult(up.ok, "\n".join(said), up.data)
    res = await _run_body(ctx, args, after)
    said.append(res.output)
    if ends and (pid := (up.data or {}).get("process_id")):
        await manager.stop(pid, by="model")
        said.append(f"[The server was stopped again, as the command asked (process_id={pid}).]")
    return ToolResult(res.ok, "\n".join(said), res.data)


async def _run_body(ctx, args, body):
    if redirected := await _tool_as_command(ctx, args, body):
        return redirected
    last = 0
    args = true_shell(args, body)
    if str(args.get("shell") or "").lower() not in ("python", "python3", "py", "node", "deno", "ruby", "perl"):
        body, last = live_tail(body)
        if (whole := NOTICES.sub(r"\1 --no-fatal-infos", body)) != body:
            body, args = whole, {**args, "command": whole} if args.get("command") else args
        if last and args.get("command"):
            args = {**args, "command": body}
    body, via_wsl = wsl_distro(body)
    place = places.for_ctx(ctx)
    editor = ""
    if body and "\n" not in body.strip() and EDITOR_WAIT.match(body):
        body = re.sub(r"\s(?:--wait|-w)(?=\s|$)", "", body)
        editor = ("\n[App note: --wait was left out: with it the command returns only when the user closes the window. "
                  "The window is open.]")
    if (sys.platform == "win32" and not place and str(args.get("shell") or DEFAULT_SHELL).lower() in ("bash", "sh") and not via_wsl
            and not _ELSEWHERE.search(body or "") and LINUX_SERVER_CMD.search(body or "")):
        from . import wsl
        if wsl.load().get("db_password"):
            # Git Bash on Windows maps /var/www, /etc/apache2, /tmp to its own install folder: "ls /var/www" and
            # "mkdir -p /var/www/aiiq/x" seemed to work there, apache2ctl / service were "not found", and Nemotron 3.5
            # 30B spent 200 steps debugging a server that runs in WSL (live). Nothing is run here.
            return ToolResult(False, "Not run: this shell is Git Bash on Windows, not the WSL Linux where Apache, "
                              "PHP and MySQL run (its /var/www, /etc and /var/log are not WSL's). Run the same command "
                              "with wsl_env action=run (body = the command). For a site's errors use wsl_env "
                              "action=logs name=<site>, to check every PHP file and the page use wsl_env action=test "
                              "path=<project folder>.")
    script_shell = str(args.get("shell") or "").lower() in ("python", "python3", "py", "node", "deno", "ruby", "perl")
    if not script_shell and not place and (parts := behind(body or "") or before_server(body or "")):
        return await _with_server(ctx, args, parts)
    if (not script_shell and SERVER_CMD.search(command_line(body or ""))) or SERVER_CMD.search(command_line(" ".join(map(str, args.get("argv") or [])))):
        # A server never "finishes": with run the task would wait for the command timeout (minutes). It is started
        # in the background instead and returns once it is up (it is stopped later with stop, or automatically).
        res = await start(ctx, args, body)
        return ToolResult(res.ok, "[This is a server, so it was started in the background with start.]\n" + res.output,
                          res.data)
    t0 = time.time()
    # FINDINGS #35 / FINDINGS2 9b (2026-12-11): a model checked its work with `python -c "Storage('library.db')
    # .add(...)"` and the delivered database kept the test book (local and 550B). An inline check or a test / check
    # script that changes a data file which was already there gets a note naming the file.
    argv = args.get("argv") or []
    if isinstance(argv, str):
        try:
            argv = json.loads(argv)
        except ValueError:
            argv = []
    line = body or (" ".join(map(str, argv)) if isinstance(argv, list) else "")
    from . import task_proof
    try:
        plan = task_proof.plan(ctx, args, line)
    except (ValueError, OSError) as exc:
        return ToolResult(False, f"Invalid output contract: {exc}")
    # D1 (2026-12-11): what counts as a check is the command, not the shell. Code given inline (python -c, node -e,
    # source sent to shell="python"), a test / check / verify / demo script and a test runner are checks; running a
    # project program (`python migrate.py books.json library.db`, with shell="python" too) is the work itself.
    from ..agents.evidence import runner_of
    program_run = bool(re.fullmatch(r"(?:(?:python3?|py)(?:\.exe)?\s+)?[\w./\\:-]+\.py(?:\s+.*)?", line.strip(), re.I)
                       ) or bool(PY_CMDLINE.match(line.lstrip()))
    checking = (script_shell and not program_run) or bool(runner_of(line)) or bool(re.search(
        r"(?:^|[\s&;|])(?:python3?|py|node|php|ruby|deno)(?:\.exe)?\s+-[ce]\b"
        r"|\b\w*(?:test|check|verify|demo)\w*\.(?:py|js|mjs|php|rb)\b", line, re.I))
    data_before, data_copies = {}, {}
    guard_dir = (ctx.session_dir or ctx.root / ".aiiq") / "data_guard"
    if checking:
        from .verify import data_snapshot, guard_copy
        data_before = await asyncio.to_thread(data_snapshot, ctx.root)
        data_copies = await asyncio.to_thread(guard_copy, guard_dir, data_before)
    info, denied = await _spawn(ctx, args, body, background=False)
    if denied:
        return denied
    waiter = asyncio.create_task(info.done.wait())
    canceller = asyncio.create_task(ctx.cancel.wait())
    detached = ""
    try:
        while True:
            done, _ = await asyncio.wait({waiter, canceller}, timeout=5, return_when=asyncio.FIRST_COMPLETED)
            if done:
                break
            # A command that runs on without a word (a server started from inside a script, a dev server the
            # pattern did not know, a program waiting for something): the task sat on "run" for minutes. After a
            # silence it goes on in the background and the model gets its id - it decides to wait, read or stop it.
            idle = time.monotonic() - (info.last_output or info.started_mono)
            serving = time.time() - t0 >= 15 and _listens(info.pid)
            if serving and not (serving := await asyncio.to_thread(_http_port, info.pid)):
                # A build or tool that opens a port of its own (the Gradle client talking to its daemon, adb's
                # server on 5037) is no web server: it was moved to the background after 15 s, the model waited on
                # the wrong process and ran the build again over the running one. It goes on until it ends (or
                # stays silent too long).
                serving = 0
            if place and not serving and time.time() - t0 >= 15 and (port := places.printed_port(info)):
                await places.reach(info, port, 3)
                serving = port if await asyncio.to_thread(_port_busy, port) else 0
            steered = bool(getattr(ctx, "steer_list", None)) and time.time() - t0 >= 5
            if (not serving and not info.last_output and not info.background and time.time() - t0 < 60
                    and await asyncio.to_thread(window_open, info.pid)):
                # Sorun 46: a program that opened a window and prints nothing waits for the user, not for work
                manager.detach(info)
                detached = (f"\n[App note: started; it opened a window and returns only when the window is closed, so it "
                            f"goes on in the background (process_id={info.id}) and the task does not wait for it. It is "
                            f"closed when this task ends; if the user should keep it, use process id={info.id} "
                            "notify=true.]")
                break
            if serving or idle >= RUN_IDLE_DETACH or info.background or steered:
                # a message from the user while a long command runs: the command goes on in the background and the
                # model reads the message now (it used to wait until the command ended)
                why = (" and the user sent a new message (read it and do it now)" if steered else
                       "" if info.background else f" with no output for {int(idle)} s") if not serving else \
                    f" and serves HTTP on port {serving}"
                if _truthy(args.get("notify")):
                    info.notify = True
                manager.detach(info, serving=bool(serving))
                if place:
                    _FOLLOW.add(task := asyncio.create_task(places.follow(info)))
                    task.add_done_callback(_FOLLOW.discard)
                # Sorun 53/55 (2026-12-19): the note says what the process now is and what happens to it at the end
                # of the task, so the model stops what it no longer needs instead of leaving it to the user.
                fate = ("It keeps running after this task (a download / install / build)."
                        if info.kind == "transfer" else
                        "It is NOT a download or build: it is stopped automatically when this task ends. If it is no "
                        f"longer needed (a test client, an editor waiting with --wait, a loop), stop it now with stop "
                        f"id={info.id}; keep it past the task only if the user needs it (process id={info.id} "
                        "notify=true).")
                detached = (f"\n[App note: this command is still running after {int(time.time() - t0)} s{why}; it "
                            f"was moved to the background as process_id={info.id} (an app id, not an OS PID). "
                            + (f"It is a server: use it now (web_screenshot / fetch_url http://127.0.0.1:{serving})."
                               + _ipv4_only_note(serving).replace("\n", " ") + f" Stop it with stop id={info.id}.]"
                               if serving else
                               fate + f" Before any step that needs its result, wait for it: process id={info.id} "
                               "wait=600 (returns when it ends, with its exit code). Do other independent work "
                               "meanwhile, never run it again or use its files while it runs"
                               + (". The app wakes this chat when it ends, also after this task." if info.notify else
                                  ".")
                               + f" Stop it with stop id={info.id}.]"))
                break
    except asyncio.CancelledError:  # the task was stopped while the command ran: never leave it running
        await asyncio.shield(manager.stop(info.id))
        raise
    finally:
        canceller.cancel()
        if not waiter.done():
            waiter.cancel()
    raw = "\n".join(info.tail)
    # "rm -f x.db && ..." is a bash line as well: PowerShell's own rm refuses -f before it does anything (2026-12-26)
    unix = re.match(r"\s*(?:rm|cp|mv|ls|cat|mkdir|touch) +-\w", line) and "\\" not in line and re.search(r"AmbiguousParameter|NamedParameterNotFound", raw)
    if (sys.platform == "win32" and not place and info.state == "failed" and ("ParserError" in raw or unix)
            and getattr(info, "shell", "") in POWERSHELLS and not PS_HINT.search(line) and await asyncio.to_thread(_is_bash, line)):
        # PowerShell parses the whole script before it runs any of it: nothing was done yet. "for p in ...; do" was
        # answered with a parse error and a debugging turn, twice in a ten-page task (2026-12-24).
        res = await _run_body(ctx, {**{k: v for k, v in args.items() if k not in ("argv", "command")}, "shell": "bash"}, line)
        return ToolResult(res.ok, res.output + "\n[App note: this is bash, not PowerShell; it ran in Git Bash "
                          "(shell=bash).]", res.data)
    if detached:
        out = for_model("\n".join(list(info.tail)[-last:]))
        return ToolResult(True, f"state=running (background)\n{clip(out)}{detached}",
                          {"process_id": info.id, "exit_code": None})
    if ctx.cancel.is_set():
        await manager.stop(info.id)
    out = for_model("\n".join(list(info.tail)[-last:]))
    if not plan and info.exit_code == 1 and info.state == "failed" and (miss := probe_miss(body or " ".join(map(str, args.get("argv") or [])), out)):
        # "is it still installed?" -> not found: that is the answer, not an error (no debug turn, no held answer)
        return ToolResult(True, f"exit_code=1 state=exited\n{clip(out)}\n[App note: {miss}]",
                          {"process_id": info.id, "exit_code": 1, "probe_miss": True})
    # Files the command wrote are checked by type (a 1 KB "video", an empty PDF, a .docx that is no zip...):
    # exit code 0 alone does not mean the output is real.
    from .verify import check_outputs
    broken = "" if ctx.cancel.is_set() else await check_outputs(ctx.root, t0)
    data_note = ""  # a note, not a failure: the check itself may have worked
    if data_before and not ctx.cancel.is_set():
        from .verify import data_changed, guard_record
        guard = ctx.__dict__.setdefault("data_guard", {})
        await asyncio.to_thread(guard_record, guard, data_before, data_copies)
        noted = ctx.__dict__.setdefault("data_noted", set())
        if touched := [f for f in await asyncio.to_thread(data_changed, ctx.root, data_before) if f not in noted]:
            noted.update(touched)
            data_note = ("\n[App note: this check changed " + ", ".join(touched) + ", which was already there - it "
                       "wrote into the real data. Unless something other than a check writes it again, the app puts "
                       "it back as it was before this check when the task ends. Test against a temporary copy.]")
    elif data_copies:
        from .verify import guard_record
        await asyncio.to_thread(guard_record, ctx.__dict__.setdefault("data_guard", {}), {}, data_copies)
    where = _real_places(ctx, out) if info.exit_code not in (0, None) and not place else ""
    if info.exit_code not in (0, None):
        where += _missing_script(ctx, out)
        where += error_context(ctx, places.to_here(place, ctx.root, out) if place else out)
        if 'no library called "cairo' in out:
            where += ("\n[App note: CairoSVG needs the Cairo library, which is not here. make_doc, web pages and inspect_media "
                      "take the .svg file itself; no PNG is needed for them.]")
    where += git_unborn_note(ctx.root, args.get("cwd"), body or " ".join(map(str, args.get("argv") or [])), out)
    if info.exit_code not in (0, None) and sys.platform == "win32" and not place and re.search(
            r"\b(mysql|mariadb|php|composer|artisan|apache2ctl|phpunit)\b[^\n]*(command not found|not recognized|tanınmıyor)"
            r"|(command not found|not recognized)[^\n]*\b(mysql|mariadb|php|composer)\b", out, re.I):
        from . import wsl
        if wsl.load().get("db_password"):
            # Git Bash / PowerShell on Windows has no mysql or (often) php: the WSL server has them. The model ran
            # mysql in Git Bash, got "command not found" and looked for the client for several turns (live).
            where += ("\n[App note: this shell runs on Windows, where this program is not installed. The PHP/MySQL "
                      "server is in WSL: run the same command with wsl_env action=run (cwd=<project folder>), SQL with "
                      "wsl_env action=sql db=<name>, a new database with wsl_env action=db name=<name>.]")
    evidence = {}
    if plan:
        problems, proofs = await task_proof.finish(ctx, plan, info.state == "exited" and not broken)
        evidence["proofs"] = proofs
        if problems and info.state == "exited":  # a build that failed made no APK: its own error is the thing to read
            broken += "\n[Output verification failed] " + "; ".join(problems[:6])
        out += "\n" + "\n".join(f"[{p['stage']} {p['state']}] {p.get('tests', '')}" for p in proofs)
        for proof in proofs:
            if proof.get("wrapper"):
                out += "\nWrapper: " + proof["wrapper"] + "\n" + "\n".join(proof.get("version_notes", []))
        if any(p["stage"] == "test_apk" for p in proofs) and not any(p["stage"] == "device" for p in proofs):
            out += "\nTest APK only. Device tests require connectedDebugAndroidTest and a fresh result report."
    log_path = getattr(info, "log_path", "")
    at = f" on {place['name']}" if place else ""
    if info.state != "exited" or broken:
        from . import command_checks
        bare = lambda s: " ".join(s.replace("[stderr]", " ").split())  # noqa: E731
        first = "\n".join(dict.fromkeys(s for s in (getattr(info, "location", ""), getattr(info, "first_error", ""))
                                        if s and bare(s) not in bare(out)))  # only what the shown end left out
        if first:
            where += "\nFirst failure:\n" + first
        if not out.strip():
            redirects = re.findall(r""">+\s*("[^"]+"|'[^']+'|[^\s;&|]+)""", line)
            where += f"\nNo output. shell={getattr(info, 'shell', '')} cwd={info.cwd} redirected={redirects}"
        where += command_checks.failed(ctx, getattr(info, "build_key", None), first + "\n" + out)
        if log_path and (info.lines > min(len(info.tail), last or 10 ** 9) or len(out) > MAX_RESULT):  # only when something was left out
            where += "\nFull log: " + log_path
    elif info.lines > (shown := min(len(info.tail), last or 10 ** 9)):  # 900 names came as the last 400, without a word (2026-12-26)
        where += f"\n[{info.lines - shown:,} lines before these are not shown" + (f"; everything: {log_path}]" if log_path else "; narrow the command to see them]")
    from . import packages, ports
    if place:
        pass  # packages and ports of another system
    elif info.state == "exited":
        where += await asyncio.to_thread(packages.note, ctx, t0)
    else:
        where += await asyncio.to_thread(ports.refusal_note, line, out)
    return ToolResult(info.state == "exited" and not broken,
                      f"exit_code={info.exit_code} state={info.state}{at}\n{clip(out)}{broken}{data_note}{where}{editor}",
                      {"process_id": info.id, "exit_code": info.exit_code, "cwd": info.cwd, "log_path": log_path, **evidence})


_GIT_LOST = re.compile(r"does not have any commits yet|did not match any file\(s\) known to git|not a valid object name|"
                       r"unknown revision|ambiguous argument 'HEAD'", re.I)


def git_unborn_note(root, cwd, command: str, out: str) -> str:
    """A git repository with no commit yet: `git branch` prints nothing, `git log` fails and `git checkout main` says
    "pathspec did not match". nemotron-3-ultra skipped the first commit and ran git branch / log / reflog 60 times over
    26 minutes, reading the empty answers as a broken repository. The app says what the state really is."""
    if not re.match(r"\s*(?:&\s*)?git(?:\.exe)?\b", command or "") or re.search(r"\bcommit\b", command or ""):
        return ""
    text = re.sub(r"^exit_code=.*$", "", out or "", flags=re.M).strip()
    if text and not _GIT_LOST.search(text):
        return ""
    try:
        d = (Path(root) / (cwd or ".")).resolve()
        for p in (d, *d.parents):
            if (p / ".git" / "HEAD").is_file():
                git = p / ".git"
                break
        else:
            return ""
        head = (git / "HEAD").read_text(encoding="utf-8", errors="replace").strip()
        if not head.startswith("ref: "):
            return ""
        ref = head[5:].strip()
        packed = (git / "packed-refs").read_text(encoding="utf-8", errors="replace") if (git / "packed-refs").is_file() else ""
        if (git / ref).is_file() or f" {ref}" in packed:
            return ""
    except OSError:
        return ""
    branch = ref.removeprefix("refs/heads/")
    return (f"\n[App note: this repository has no commit yet (the current branch '{branch}' is unborn). Until the first "
            "`git commit`, git branch shows nothing, git log fails and no other branch can be checked out - nothing is "
            "broken. Stage the files (git add) and commit first.]")


# Lookups whose exit code 1 means "nothing found" (where / which / Get-Command / npm ls / pip show / grep...).
PROBE_HEAD = re.compile(r"^\s*(?:&\s*)?(?:get-command|gcm|where(?:\.exe)?|which|command\s+-v|type\s+-[ap]|test-path|"
                        r"npm(?:\.cmd)?\s+(?:ls|list)|pnpm\s+(?:ls|list)|yarn\s+list|pip3?\s+show|python3?\s+-m\s+pip\s+show|"
                        r"py\s+-m\s+pip\s+show|winget\s+list|choco\s+list|get-process|get-service|findstr|grep|rg|"
                        r"select-string|sls|get-package|conda\s+list|docker\s+ps|tasklist)\b", re.I)
PROBE_EMPTY = re.compile(r"\(empty\)|not found|could not find|no match|no packages? found|cannot find|"
                         r"is not recognized|bulunamad|no instances|no installed package", re.I)


def probe_miss(command: str, out: str) -> str:
    """A lookup that found nothing (exit 1, no output or a 'not found' line): the note for the model, or ''."""
    cmd = (command or "").strip()
    if not cmd or "\n" in cmd.strip() or not PROBE_HEAD.match(cmd.split(";")[-1].split("|")[0]):
        return ""
    text = re.sub(r"^exit_code=.*$", "", out or "", flags=re.M).strip()
    if text and (not PROBE_EMPTY.search(text) or len(text) > 1500):  # a real error message is left as a failure
        return ""
    return ("this lookup found nothing (exit 1 here means 'not found / no match'). That is the answer - e.g. it is "
            "not installed or not present - not an error to fix.")


APP_SCRIPT = re.compile(r"[\\/]scripts[\\/]task-")
_PS_AT = re.compile(r"^(\[stderr\] )?At [^\n]*\.ps1:\d+ char:\d+\s*$")
_PS_PLUS = re.compile(r"^(\[stderr\] )?\s*\+ ")
_PS_NATIVE = re.compile(r"^(\[stderr\] )?[\w.-]+(?:\.exe)? : (.*)$")


def tidy_ps_errors(out: str) -> str:
    """Windows PowerShell 5.1 wraps every stderr line of a program run with 2>&1 in an error record: 'java -version'
    (which prints to stderr) came back as "java : openjdk version ...", "At ...ps1:23 char:1", "+ CategoryInfo ...
    NativeCommandError" - five lines of noise per line, and models read a working program as a failure. The record's
    position lines go; a NativeCommandError keeps only the program's own text, other errors keep their message."""
    if "CategoryInfo" not in out and "FullyQualifiedErrorId" not in out:
        return out
    # The console width breaks a long script path in two ("At C:\...\task-" / "[stderr] tbej301_\tmp0.ps1:33 char:1"):
    # unjoined, the whole record stayed and a passing test run was run three times over (EVREN, 2026-12-22)
    out = re.sub(r"^((?:\[stderr\] )?At [A-Za-z]:\\[^\n]*)\n(?:\[stderr\] )?([^\n]*\.ps1:\d+ char:\d+)\s*$", r"\1\2", out, flags=re.M)
    lines = out.split("\n")
    keep: list[str] = []
    i = 0
    while i < len(lines):
        if _PS_AT.match(lines[i]):
            j = i + 1
            while j < len(lines) and (_PS_PLUS.match(lines[j]) or not lines[j].replace("[stderr]", "").strip()):
                j += 1
            block = "\n".join(lines[i:j])
            if "NativeCommandError" in block:  # the program's own stderr text: drop the "name : " prefix
                k = len(keep) - 1
                while k >= 0 and keep[k].startswith("[stderr]") and not _PS_NATIVE.match(keep[k]):
                    k -= 1  # a long message wrapped onto several lines
                if k >= 0 and (m := _PS_NATIVE.match(keep[k])):
                    keep[k] = (m.group(1) or "") + m.group(2)
            elif src := next((m[1].strip() for x in lines[i + 1:j] if (m := re.match(r"^(?:\[stderr\] )?\s*\+ (.*)$", x)) and m[1].strip(" ~+")), ""):
                # Where: a script of the project by its own file and line; for the command itself its text (the record
                # names line 33 of the app's temporary wrapper, a file the model never wrote)
                at = re.search(r"At ([^\n]*\.ps1:\d+) char:\d+", lines[i])
                keep.append(f"  at {at[1]}: {src[:200]}" if at and not APP_SCRIPT.search(at[1]) else f"  in: {src[:200]}")
            i = j
            continue
        keep.append(lines[i])
        i += 1
    return "\n".join(keep)


# One passed check per line, as test runners print them: unittest / cargo "... ok", pytest "PASSED", jest / vitest /
# mocha ticks, TAP "ok 3 - name", go "--- PASS:"
_PASSED = re.compile(r"\.\.\. ok$|\bPASSED\b(?:\s*\[\s*\d+%\])?$|^\s*[✓✔√] |^ok \d+\b|^\s*--- PASS: ")


_IDLE = re.compile(r"> Task \S+(?: (?:UP-TO-DATE|NO-SOURCE|FROM-CACHE|SKIPPED))?")  # a failed one says FAILED


def for_model(out: str) -> str:
    """A command's output as the model gets it (the user's step keeps every line): a long run of passed checks becomes
    its first two and the count, and the "[stderr]" mark stands once before a block instead of on every line. Nothing
    that failed, warned or counted is touched. A 44-test run cost 1,200 tokens in every later request of the chat."""
    rows, keep, run, err, idle = tidy_ps_errors(out).split("\n"), [], 0, False, 0
    marks = sum(r.startswith("[stderr] ") for r in rows)
    for row in [*rows, None]:
        text = row[9:] if row is not None and row.startswith("[stderr] ") else row
        if text is not None and _IDLE.fullmatch(text.rstrip()):
            idle += 1
            continue
        if text is not None and _PASSED.search(text.rstrip()):
            run += 1
            if run > 2:
                continue
        else:
            if run > 2:
                keep.append(f"... ({run - 2} more lines like these: passed)")
            run = 0
        if row is None:
            break
        if marks > 2:
            if (text is not row) != err and row.strip():
                err = not err
                keep.append("[stderr]" if err else "[stdout]")
            row = text
        keep.append(row)
    if idle:
        keep.append(f"({idle} Gradle task lines without an error left out)")
    return "\n".join(keep)


MISSING_PATH = re.compile(r"Cannot find path '([^']+)'|No such file or directory[:,]? '?([^'\n]+?)'?(?:\n|$)|"
                          r"can't open file '([^']+)'|cannot find the (?:path|file) specified[^\n]*?([\w./\\-]+\.\w+)?|"
                          r"Could not open input file: (\S+)|ENOENT[^\n]*?'([^']+)'", re.I)


def _real_places(ctx, out: str) -> str:
    """A command failed on a path that does not exist (Move-Item index.php while the file is in ModaKahve/): name
    where files with that name really are, so the model fixes the path instead of guessing again."""
    names = []
    for m in MISSING_PATH.finditer(out or ""):
        p = next((g for g in m.groups() if g), "")
        if p:
            names.append(re.split(r"[\\/]", p.strip().rstrip("."))[-1])
    names = [n for n in dict.fromkeys(names) if n and "." in n][:3]
    if not names:
        return ""
    found = {}
    skip = {"node_modules", ".git", ".venv", "venv", "__pycache__", ".session", "vendor"}
    for dirpath, dirs, files in os.walk(ctx.root):
        dirs[:] = [d for d in dirs if d not in skip]
        for n in names:
            if n in files and len(found.setdefault(n, [])) < 4:
                found[n].append(_rel(ctx, Path(dirpath) / n))
    # 2026-12-11 (user: notes that steer the model wrong): only a file that really is somewhere else is named. "No file
    # with this name is in the project" was said 19 times over `open('out/users.csv', 'w')` - a file the program was
    # creating in a folder that did not exist - and pointed the model at the wrong cause; the error itself is clear.
    lines = [f"{n}: " + ", ".join(found[n]) for n in names if found.get(n)]
    if not lines:
        return ""
    try:
        cwd = _rel(ctx, _path(ctx, ctx.shell_cwd or "."))
    except Exception:  # noqa: BLE001
        cwd = ""
    where = f"commands run in {cwd}. " if cwd and not cwd.startswith("..") else ""
    return f"\n[App note: {where}Files with this name in the project (paths from the task folder): " + "; ".join(lines) + "]"


# An editor asked to block until its window is closed (code --wait, subl -w).
EDITOR_WAIT = re.compile(r"^\s*(?:code|code-insiders|codium|cursor|windsurf|subl|zed|atom)(?:\.cmd|\.exe)?\s"
                         r"(?=(?:.*\s)?(?:--wait|-w)(?:\s|$))(?!.*--(?:install|uninstall|list)-extension)", re.I)
RUN_IDLE_DETACH = 120  # seconds without any output before a still-running run goes to the background


def _speaks_http(port: int) -> bool:
    """Whether the local port answers like a web server (an HTTP status line within a second)."""
    import socket

    from .ports import loopback
    try:
        with socket.create_connection((loopback(int(port)).strip("[]"), int(port)), timeout=1) as s:
            s.settimeout(1)
            s.sendall(b"HEAD / HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
            return s.recv(8).startswith(b"HTTP/")
    except OSError:
        return False


def _listen_ports(pid: int | None) -> list[int]:
    """The ports the process (or a child of it) listens on (psutil; without it nothing is detected)."""
    if not pid:
        return []
    out: list[int] = []
    try:
        import psutil
        procs = [psutil.Process(pid)]
        procs += procs[0].children(recursive=True)
        for p in procs:
            for c in p.net_connections(kind="inet"):
                if c.status == psutil.CONN_LISTEN and c.laddr and int(c.laddr.port) not in out:
                    out.append(int(c.laddr.port))
    except Exception:
        return out
    return out


def _listens(pid: int | None) -> int:
    """A port the process (or a child of it) listens on, 0 if none."""
    return (_listen_ports(pid) or [0])[0]


def _http_port(pid: int | None) -> int:
    """The first port of the process that answers HTTP, 0 if none (a dev server's HMR socket may come first)."""
    return next((p for p in _listen_ports(pid)[:6] if _speaks_http(p)), 0)


# A line that calls wsl without naming a distro (and is not a wsl management command).
WSL_LINE = re.compile(r"(?m)^(\s*wsl(?:\.exe)?)\s+(?!-d\b|--distribution\b|-l\b|--list\b|--status\b|--shutdown\b|-t\b|"
                      r"--terminate\b|--set-|--install\b|--update\b|--unregister\b|--import\b|--export\b|--help\b)")


def wsl_distro(body: str) -> tuple[str, bool]:
    """(command, True) with -d <the server's distro> added to plain wsl calls. "wsl bash -c ..." went to the default
    distro (docker-desktop here: "/bin/sh: bash: not found", four times in a live run)."""
    if sys.platform != "win32" or not body or not WSL_LINE.search(body):
        return body, False
    from . import wsl
    distro = wsl.load().get("distro")
    if not distro:
        return body, False
    return WSL_LINE.sub(lambda m: f"{m.group(1)} -d {distro} ", body), True


# Commands meant for the WSL Linux server (Apache / MySQL / its folders), never for Git Bash on Windows.
LINUX_SERVER_CMD = re.compile(
    r"(?:^|[;&|(\n])\s*(?:sudo\s+)?(?:apache2ctl|apachectl|a2ensite|a2dissite|a2enmod|systemctl|mysqld|mariadb)\b"
    r"|\bservice\s+(?:apache2|mysql|mariadb|php[\d.]*-fpm)\b"
    r"|(?<![\w:.])/(?:var/www|etc/apache2|etc/php|etc/mysql|var/log/apache2|var/log/mysql|var/lib/mysql)\b", re.I)

# Commands that start a server or a watcher (they run until stopped). A bare program name counts only where it is run: "pip install
# fastapi uvicorn", "npm i -D vite" and "vite build" were taken for servers, and a finished install was told "the server ENDED" (2026-12-26).
_RUNS = (r"(?:^|[;&|(\n])\s*(?!\s)(?!(?:\S*[\\/])?(?:(?:python3?|py)(?:\.exe)?\s+(?:-\d[\d.]*\s+)?-m\s+)?pip3?(?:\.exe)?\b|(?:\S*[\\/])?(?:python3?|py)(?:\.exe)?\s+-c\b|uv\s+(?:pip|add)\b|poetry\s+add\b|(?:npm|pnpm|yarn|bun)\s+(?:i|install|add|remove|rm|uninstall|un|update|up|ls|list|view|info|why)\b"
         r"|git\b|echo\b|grep\b|rg\b|findstr\b|select-string\b|sls\b|cat\b|type\b|get-|which\b|where\b|command\b|winget\b|choco\b|apt|brew\b|docker\s+(?:pull|build)\b|sed\b|awk\b|pkill\b|kill|rm\b|del\b|remove-|ls\b|dir\b|cp\b|mv\b|mkdir\b|test\b|chmod\b)"
         r"[^;&|\n]*?(?<![\w@.-])")
SERVER_CMD = re.compile(
    r"http\.server|\bphp\s+(-\w+\s+)*-S\s|\bnpm\s+(run\s+)?(dev|start|serve|watch|web|preview)\b|"
    r"\b(yarn|pnpm|bun)\s+(run\s+)?(dev|start|serve|web|preview)\b|\bexpo\s+start\b|\bflutter\s+run\b|"
    r"\bphp\s+artisan\s+serve\b|\bng\s+serve\b|"
    r"\bnpx\s+(--yes\s+|-y\s+)?(serve|http-server|live-server|nodemon)\b|\bnext\s+(dev|start)\b|"
    r"\bflask\s+run\b|manage\.py\s+runserver|\brails\s+s(erver)?\b|\bhugo\s+server|\bjekyll\s+serve|"
    r"webpack\s+serve|ng\s+serve|\bdotnet\s+(run|watch)\b.*--urls|"
    + _RUNS + r"(?:vite(?:\.cmd)?(?!\s+(?:build|optimize)\b|\s+(?:-v|--version|-h|--help)\b|[\w.@/-])|(?:uvicorn|nodemon|http-server|live-server)(?:\.exe|\.cmd)?(?!\s+(?:-v|--version|-h|--help)\b|[\w.@/-]))", re.I)


_HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?(?:\n\2\s*(?:\n|$)|\Z)", re.S)
_QUOTED = re.compile(r"(['\"])(?:(?!\1).)*\1", re.S)  # read pair by pair: what stands between two quoted texts is a command


def command_line(text: str) -> str:
    """Y5 (2026-12-09): the command itself, without the script it carries. A report script whose DATA mentioned
    uvicorn / http.server was taken for a server, started in the background and then "stopped". Heredoc bodies,
    `python -c "..."` code and other long or multi-line quoted text are left out; only the command words count."""
    out = _HEREDOC.sub(" ", text or "")
    out = _QUOTED.sub(lambda m: " " if len(m[0]) > 41 or "\n" in m[0] else m[0], out)
    return out


# A dev server says it is up ("Local: http://localhost:5173", "listening on 3000", "ready in 412 ms").
READY = re.compile(r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::\]?1?\]?)(:\d+)?|listening|ready in|ready on|"
                   r"started (server|on)|server (is )?running|compiled successfully|webpack compiled|"
                   r"application startup complete|press ctrl\+c|serving (http|on)", re.I)


async def wait_ready(info, limit: float = 15.0) -> str:
    """Return as soon as a background process shows it is up (a ready line), exits, or goes quiet after printing
    something; never longer than limit. Returns why it returned."""
    t0 = time.monotonic()
    while True:
        if info.done.is_set():
            return "exited"
        tail = list(info.tail)[-40:]
        if any(READY.search(line) for line in tail):
            await asyncio.sleep(0.15)  # the rest of the banner
            return "ready"
        quiet = time.monotonic() - (info.last_output or info.started_mono)
        elapsed = time.monotonic() - t0
        if info.last_output and quiet > 1.2 and elapsed > 1.5:
            return "quiet"
        if not info.last_output and elapsed > 4:
            return "no output yet"
        if elapsed > limit:
            return "still starting"
        await asyncio.sleep(0.1)


# A start command that installs or builds before the server comes up (minutes, not seconds).
INSTALL_FIRST = re.compile(r"\b(npm|pnpm|yarn|bun)\s+(i|install|ci|add)\b|\bpip\s+install\b|\bcomposer\s+install\b|"
                           r"\bnpx\s+(--yes\s+)?create-|\bdotnet\s+(restore|build)\b|\bmvn\b|\bgradle\b|"
                           r"\bcargo\s+(build|run)\b", re.I)


async def wait_port(info, port: int | None, limit: float, why: str) -> tuple[str, str]:
    """Wait until the server answers on its port (the one in the command, else any port it listens on), it exits,
    or the limit passes. Returns (why, note for the model)."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit:
        if info.done.is_set():
            return "exited", ""
        if port:
            got = port if await asyncio.to_thread(_port_busy, port) else 0
        else:
            got = await asyncio.to_thread(_listens, info.pid)
        if got:
            return f"ready: port {got} answers", f"\nThe server answers on port {got}."
        await asyncio.sleep(0.5)
    where = f"port {port}" if port else "any port"
    return (f"NOT ready: nothing answers on {where} after {int(limit)} s",
            f"\nThe process is running but NOTHING answers on {where} yet after {int(limit)} s. Do not open it in the "
            "browser yet: read the output above (still installing? an error? another port?) and check again with "
            "process action=output.")


@tool("start", '<tool name="start" shell="powershell" cwd=".">npm run dev</tool>',
      "Start a long-running background process (dev servers, watchers). Returns as soon as it reports it is ready "
      "(or exits), with its process id and first output; it keeps running after this call.",
      {"command": S("Command line"), "shell": S("Interpreter", enum=SHELLS), "cwd": S("Working directory"),
       "lifetime": S("task (default, includes testing) or session if the user wants the server left running", enum=["task", "session"]),
       "notify": {"type": "boolean", "description": "A long job, not a server (download, install, build): it keeps "
                  "running after this task and the app wakes this chat when it ends"},
       "argv": {"type": "array", "items": {"type": "string"}, "description": "Program and arguments, run without a shell"}},
      main="command", required=())
async def start(ctx, args, body):
    if redirected := await _tool_as_command(ctx, args, body):
        return redirected
    body, _ = wsl_distro(body)
    args, log = true_shell(args, body), ""
    if body and not places.for_ctx(ctx) and str(args.get("shell") or "").lower() not in ("python", "python3", "py", "node", "php"):
        if parts := before_server(body):
            return await _with_server(ctx, args, parts)
        body, log = plain_server(body) if "\n" not in body.strip() else (body, "")
    if body and "\n" not in body.strip():
        # "php -S localhost:8000 -t . &": the shell put the server in the background of its own and exited, so the
        # app saw the process end, lost track of the server and reported the port as taken by "another program";
        # eight such servers outlived the task (live run). start already runs it in the background.
        body = re.sub(r"^\s*nohup\s+|(?<![&|])\s*&\s*$", "", body.strip())
    command = (body or "") + " " + " ".join(map(str, args.get("argv") or []))
    restarted = ""
    # The same server started again and again (npx expo start --web, six times): after the second start, while it
    # is still running, answer with the running one and its address instead of restarting it once more.
    starts = getattr(ctx, "start_counts", {})
    key = re.sub(r"\s+", " ", command).strip()
    starts[key] = starts.get(key, 0) + 1
    ctx.start_counts = starts
    chat = (ctx.owner or "").split(":")[0]
    if starts[key] > 2 and chat:
        alive = [p for p in manager._owned(chat)
                 if key and key in re.sub(r"\s+", " ", command_of(p) + _script_text(p))]
        if alive:
            p = alive[-1]
            addr = next(iter(re.findall(r"https?://(?:localhost|127\.0\.0\.1)(?::\d+)?[^\s'\"]*",
                                        "\n".join(p.tail))), "")
            return ToolResult(True, f"Already running (process_id={p.id}), not restarted"
                                    + (f": open {addr}" if addr else "") + ". Restarting the same server changes nothing - "
                                    "if the page fails, read the server output below and fix the cause.\n"
                                    + clip("\n".join(list(p.tail)[-30:]), 2500), {"process_id": p.id})
    if (twin := _twin(chat, command, _path(ctx, args.get("cwd") or "."))) is not None:
        return ToolResult(True, f"This site already runs (process_id={twin.id}): the same server of the same folder answers on http://127.0.0.1:{twin.port}/. "
                                "Use it, nothing was started: one is enough for the whole team. It stays up as long as the task needs it.", {"process_id": twin.id})
    if (port := _port_of(command)) and _port_busy(port):
        # A second "php -S localhost:8000" (after cd public) failed to bind while the first one kept answering 404,
        # and the model kept testing the old server. Our own earlier server on that port is replaced; a port held
        # by another program is reported with a free one.
        chat = (ctx.owner or "").split(":")[0]
        def says_port(p) -> bool:
            # the command line, or the script file a shell command was written to (powershell -File x.ps1)
            text = command_of(p)
            for a in p.argv[1:] if text else ():
                try:
                    f = Path(a)
                    if f.suffix.lower() in (".ps1", ".cmd", ".bat", ".sh") and f.is_file() and f.stat().st_size < 200_000:
                        text += " " + f.read_text(encoding="utf-8", errors="replace")
                except (OSError, ValueError):
                    continue
            return bool(re.search(rf"(?<!\d){port}(?!\d)", text))
        mine = [p for p in manager._owned(chat) if chat and says_port(p)]
        folder = _path(ctx, args.get("cwd") or ".")
        if same := await asyncio.to_thread(_same_server, port, command, folder, {p.pid for p in mine if p.owner == ctx.owner}):
            return ToolResult(True, same)
        for p in mine:
            await manager.stop(p.id)
        # a server this chat started whose launcher is long gone: known by the process that answered when it came up
        await asyncio.to_thread(_end_listener, port, [p.__dict__["listener"] for p in manager.procs.values()
                                                      if chat and p.owner.split(":")[0] == chat and p.__dict__.get("listener")])
        for _ in range(20):
            if not _port_busy(port):
                break
            await asyncio.sleep(0.25)
        if _port_busy(port):
            from . import ports
            who = await asyncio.to_thread(ports.owner, port) or "another program"
            return ToolResult(False, f"port {port} is already in use by {who}; start it on a free port, "
                                     f"e.g. {ports.free(port)}")
        restarted = f"(stopped this chat's earlier server on port {port}: {', '.join(p.id for p in mine)})\n"
    info, denied = await _spawn(ctx, args, body, background=True)
    if denied:
        return denied
    if log:
        info.__dict__["copy_to"] = str(Path(info.cwd) / log)
        try:
            Path(info.__dict__["copy_to"]).write_text("".join(f"{ln}\n" for ln in info.tail), encoding="utf-8")
        except OSError:
            info.__dict__["copy_to"] = None
    info.lifetime = "session" if args.get("lifetime") == "session" else "task"
    job = _truthy(args.get("notify")) and not SERVER_CMD.search(command_line(command))
    info.kind = "server" if SERVER_CMD.search(command_line(command)) or _port_of(command_line(command)) else "task"
    if job:  # a long job started on purpose: it outlives the task and wakes the chat when it ends (agents.jobs)
        info.lifetime, info.job, info.notify, info.kind = "session", True, True, "transfer"
        info.expires_at = time.time() + JOB_MAX_HOURS * 3600
        info.expiry_task = asyncio.create_task(manager._expire(info))
        manager._emit(info, "state", state=info.state, background=True, job=True, kind="transfer")
    else:
        manager._emit(info, "state", state=info.state, background=True, kind=info.kind)
    why = await wait_ready(info)
    server = bool(SERVER_CMD.search(command_line(command)) or _port_of(command_line(command)))
    port = None
    if not server and not job and info.state == "running" and not places.for_ctx(ctx):
        # `node server.js`, `python app.py`, `java S.java`: a server by what it does, not by how its command looks
        if own := await asyncio.to_thread(_http_port, info.pid):
            server, info.kind, port = True, "server", own
    port_note = ""
    page = None
    if server and info.state == "running":
        # A server is ready when its port answers, not when it printed a line or went quiet ("quiet" was taken as
        # up and the next browser call met a refused connection). Waits longer for a chain that installs first.
        port, limit = _port_of(command) or port, 120.0 if INSTALL_FIRST.search(command) else 30.0
        if places.for_ctx(ctx):  # at another place: the address it prints, then its port opened here too
            t0 = time.monotonic()
            while not port and not info.done.is_set() and time.monotonic() - t0 < limit:
                await asyncio.sleep(0.5)
                port = places.printed_port(info)
            if port:
                await places.reach(info, port, limit)
        why, port_note = await wait_port(info, port, limit, why)
        if info.state == "running":
            port_note += await asyncio.to_thread(_ipv4_only_note, port)
        if info.state == "running" and why.startswith("ready: port") and (pt := port):
            page = await _first_page(pt)
            port_note += f"\nFirst page http://localhost:{pt}/ -> {page['text']}"
        info.port = port or await asyncio.to_thread(_http_port, info.pid) or None
        info.__dict__["listener"] = await asyncio.to_thread(_listener, info.port)
        info.__dict__["start_args"] = (dict(args), body)  # to start it again when the app itself stopped it
        manager._emit(info, "state", state=info.state, background=True, kind=info.kind, port=info.port)
    ok = info.state == "running" or (info.state == "exited" and not server)
    if server and info.state != "running":
        # A server that ended right after starting did not start (even with exit code 0: "php -S" on a taken port,
        # a dev script that printed its usage, a shell that put it in the background and returned).
        info.__dict__["reported"] = True  # said right here: no note about "a background job that just ended" on top
        port_note = (f"\nThe server process ENDED (exit code {info.exit_code}) - it is not running. Read its output "
                     "above, fix the cause, then start it again.")
    ttl = float((load_settings().get("agent") or {}).get("server_ttl_minutes", 0) or 0)
    note = ("\nIt keeps running after this task (the user sees it under Servers in the Environment panel and can "
            "open or stop it there); stop it with stop id=" + info.id + " only when it is no longer needed"
            + (f" - otherwise it is stopped {int(ttl)} min after this task." if ttl > 0 else ".")) \
        if info.state == "running" else ""
    if info.lifetime == "task" and info.state == "running":
        note = "\nThe app will stop this temporary process when the task ends."
    if job and info.state == "running":
        note = (f"\nA background job: it keeps running after this task and the app wakes this chat when it ends. Wait "
                f"for it with process id={info.id} wait=600 before a step that needs it; stop it with stop id={info.id}.")
    return ToolResult(ok, f"{restarted}process_id={info.id} state={info.state} ({why}) cwd={_rel(ctx, Path(info.cwd))}\n"
                          f"{clip(chr(10).join(info.tail), 3000)}{port_note}{note}",
                      {"process_id": info.id, "ready": why, "listening": why.startswith("ready: port") if server else None,
                       **({"http_status": page["status"], "http_bytes": page["bytes"]} if page else {})})


def _site_of(command: str, folder: Path) -> str:
    """A server's command without what makes no other server of it: its port, where its output goes, and the ways to name its own folder."""
    text = re.sub(r"\s*(?:\d?>>?\s*(?:&\d|\"[^\"]*\"|'[^']*'|\S+)|&\s*$)", "", command.strip())
    if port := _port_of(command):
        text = re.sub(rf"(?<!\d){port}(?!\d)", "<port>", text)
    text = text.replace("127.0.0.1", "localhost").replace("0.0.0.0", "localhost").replace("[::1]", "localhost")
    words = []
    for w in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", text):
        w = w.strip("'\"")
        if re.search(r"[\\/]", w) or w in (".", ".."):
            try:
                w = str((folder / w).resolve())
            except (OSError, ValueError):
                pass
        words.append(w.lower() if os.name == "nt" else w)
    own = str(folder.resolve())
    own = own.lower() if os.name == "nt" else own
    pairs = [i for i, w in enumerate(words) if w == own and i and words[i - 1] in ("-t", "-d", "--directory", "--root", "--dir")]
    return " ".join(w for i, w in enumerate(words) if i not in pairs and i + 1 not in pairs)


_FRESH_FILES = re.compile(r"(?i)\bphp(?:\.exe)?[\"']?\s.*-S\b|\bhttp\.server\b|\b(?:http-server|live-server|serve)\b")  # every request reads the files anew


def _twin(chat: str, command: str, folder: Path):
    """The chat's running server of the same folder with the same command on another port. One member had the site on 8123, the next
    one opened it on 8099 (the user, 2026-12-25): every start asked only whether its own port was free."""
    if not chat or not _port_of(command) or not SERVER_CMD.search(command) or not _FRESH_FILES.search(command):  # a program that has read its code at the start still runs the old one
        return None
    want = _site_of(command, folder)
    for p in reversed(manager._owned(chat)):
        args, body = p.__dict__.get("start_args") or ({}, "")
        if p.state == "running" and p.port and p.kind == "server" and p.port != _port_of(command) and Path(p.cwd).resolve() == folder.resolve() \
                and _site_of(str(body or args.get("command") or " ".join(args.get("argv") or [])), folder) == want and _port_busy(p.port):
            return p
    return None


def _listener(port: int | None) -> tuple[int, float] | None:
    """(pid, start time) of the program that answers on a port of this computer."""
    import psutil
    try:
        pid = port and next((c.pid for c in psutil.net_connections(kind="tcp") if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port and c.pid), None)
        return (pid, psutil.Process(pid).create_time()) if pid else None
    except (psutil.Error, OSError):
        return None


def _end_listener(port: int, known: list) -> None:
    import psutil
    now = _listener(port)
    if now and now in known:
        try:
            psutil.Process(now[0]).kill()
        except psutil.Error:
            pass


def _same_server(port: int, command: str, folder: Path, own: set[int]) -> str:
    """The port is held by this very server, started by a teammate or an earlier command: it is used, not started a second
    time. "Port 8000 is in use by php.exe, take 8001" sent a tester to a second server of the same folder (finding 615)."""
    import psutil
    words = [w.strip("'\"").lower() for w in re.split(r"\s+", command.strip()) if w]
    try:
        pid = next((c.pid for c in psutil.net_connections(kind="tcp") if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port and c.pid), None)
        if not pid or pid in own:
            return ""
        proc = psutil.Process(pid)
        if own & {q.pid for q in proc.parents()} or Path(proc.cwd()).resolve() != folder.resolve():
            return ""
        argv = [a.lower() for a in proc.cmdline()]
        if len(words) < 2 or Path(argv[0]).stem != Path(words[0]).stem or argv[1:] != words[1:]:
            return ""
    except (psutil.Error, OSError, ValueError, IndexError):
        return ""
    return (f"This server already runs: `{' '.join(words)}` in this folder (pid {pid}) answers on http://localhost:{port}/. Use it, nothing was started. "
            "It was not started by you: leave it running.")


async def _first_page(port: int) -> dict:
    """What the server's root page answers (redirects followed, e.g. to a login page). A port that accepts a
    connection is not yet a working site: App Factory's Server stage was ticked while every page failed (finding C,
    2026-12-16). The status goes into the start result, and a 5xx or empty page leaves the stage unverified."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=True) as c:
            try:
                r = await c.get(f"http://127.0.0.1:{port}/")
            except httpx.ConnectError:  # `php -S localhost:8001` listens on ::1 only: "no answer" was said of a server that ran (finding 614)
                r = await c.get(f"http://[::1]:{port}/")
        size = len(r.content)
        text = f"HTTP {r.status_code}, {size} bytes" + (f" (after redirect to {r.url.path})" if r.history else "")
        if r.status_code >= 500:
            text += " - the server fails on its first page: read the server output above and fix it before going on"
        elif size == 0:
            text += " - an empty page"
        return {"status": r.status_code, "bytes": size, "text": text}
    except Exception as e:  # noqa: BLE001 - only a note
        return {"status": 0, "bytes": 0, "text": f"no answer ({type(e).__name__})"}


def _ipv4_only_note(port: int | None) -> str:
    """R6 (FINDINGS2 §A, 2026-12-11): on Windows `localhost` tries ::1 first; a server listening on IPv4 only refuses
    it and every request waits ~2 s before 127.0.0.1 is tried (measured: 2.04 s vs 0.02 s a request; step 7 EVREN spent
    194 of 220 s that way). Said only when it is so: 127.0.0.1 answers and ::1 refuses at this moment."""
    if os.name != "nt" or not port:
        return ""
    import socket

    def opens(family, host) -> bool:
        try:
            with socket.socket(family, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                return s.connect_ex((host, port)) == 0
        except OSError:
            return False
    if opens(socket.AF_INET, "127.0.0.1") and not opens(socket.AF_INET6, "::1"):
        return (f"\nUse http://127.0.0.1:{port} (also in test scripts), not localhost: this server answers on IPv4 "
                "only, and on Windows each localhost request first waits about 2 s for ::1.")
    return ""


def _script_text(p) -> str:
    """The text of the script file a shell command was written to (powershell -File x.ps1)."""
    for a in p.argv[1:]:
        try:
            f = Path(a)
            if f.suffix.lower() in (".ps1", ".cmd", ".bat", ".sh") and f.is_file() and f.stat().st_size < 200_000:
                return " " + f.read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            continue
    return ""


def _port_of(command: str) -> int | None:
    """The port a server command asks for (php -S host:8000, --port 3000, -p 5173, PORT=8080, --urls http://..:5000)."""
    if not SERVER_CMD.search(command):
        # an address the command connects to is not a port it serves on: `curl -o x http://127.0.0.1:8253/model.bin`
        # given to start was refused with "port 8253 is already in use" (live test 2026-12-13)
        command = re.sub(r"\bhttps?://\S+|\bssh\b[^;&|\n]*", " ", command)
    command = re.sub(r"\b(?!https?:)[a-z][\w+.-]*://\S+", " ", command, flags=re.I)  # nor is the database's (postgresql://...:5432, 2026-12-26)
    m = (re.search(r"(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::\]|\*)?:(\d{2,5})(?!\d)", command)
         or re.search(r"(?:--port|--http-port|--listen|(?<![\w-])-p|(?<![\w-])-l|(?<![A-Za-z_])PORT=)[ =]?(\d{2,5})(?!\d)", command)  # DB_PORT= is not ours (finding 1303)
         # python -m http.server 8080 (the port is a bare argument: it was not seen, a second server started on a
         # port an old one still held and every request went to the old, broken one)
         or re.search(r"\b(?:http\.server|SimpleHTTPServer)\b(?:\s+-{1,2}[\w-]+(?:[ =](?!\d{2,5}(?:\s|$))\S+)?)*\s+(\d{2,5})(?:\s|$)",
                      command))
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= 65535 else None


def _port_busy(port: int) -> bool:
    import socket
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return True
        except OSError:
            continue
    return False


def _truthy(v) -> bool:
    return v is True or str(v).strip().lower() in ("1", "true", "yes", "on")


def _fold_repeats(lines: list[str]) -> list[str]:
    """Consecutive lines of the same shape (a reconnect loop with new timestamps) as one line with a count."""
    from ..process_manager import _shape
    out: list[str] = []
    count = 0
    for ln in lines:
        if out and _shape(out[-1]) == _shape(ln):
            count += 1
            out[-1] = ln
            continue
        if count:
            out[-1] += f"  (×{count + 1})"
        out.append(ln)
        count = 0
    if count:
        out[-1] += f"  (×{count + 1})"
    return out


def _proc_view(info) -> str:
    """State, exit code, progress and the output lines of a background process that are new since the last check
    (Sorun 47, 2026-12-19: six checks of a looping test client each brought back the same 25 lines)."""
    seen = info.__dict__.get("viewed_lines", 0)
    new = max(0, info.lines - seen)
    info.__dict__["viewed_lines"] = info.lines
    mins = (time.time() - info.started) / 60
    head = (f"process_id={info.id} state={info.state}"
            + (f" exit_code={info.exit_code}" if info.state != "running" else "")
            + f" ({mins:.1f} min, {info.kind or 'process'}) command: {(info.label or ' '.join(info.argv))[:160]}")
    if info.state == "running" and info.stalled:
        head += (f"\nNO PROGRESS for {int(time.time() - info.last_progress)} s: only the same lines again. It is "
                 f"probably stuck (a retry or reconnect loop): find the cause, then stop it with stop id={info.id}.")
    prog = (f"\nprogress: {info.pct:.0f}%" if info.pct is not None else "") + \
           (f"\nlatest progress line: {info.progress[-200:]}" if info.progress else "")
    if seen and not new:
        return f"{head}{prog}\n(no new output since the last check)"
    lines = list(info.tail)[-min(20, new or 20):]
    tail = for_model("\n".join(_fold_repeats(lines)))
    more = f"({new} new lines, the last {len(lines)} shown)\n" if seen and new > len(lines) else ""
    return f"{head}{prog}\n{more}{clip(tail, 3000)}"


@tool("process", '<tool name="process" id="PROCESS_ID" wait="600"></tool>',
      "A background process of this chat (one moved to the background, or started with start): its state, exit code, "
      "progress and latest output. wait=N waits up to N seconds (max 1800) for it to end - use it before a step that "
      "needs a download / install / build to be complete. notify=true: if it is still running when this task ends, "
      "the app wakes this chat when it finishes so you continue then (for long jobs; say so to the user).",
      {"id": S("Process id"), "wait": {"type": "integer", "description": "Seconds to wait for it to end (0-1800)"},
       "notify": {"type": "boolean", "description": "Wake this chat when it ends (if this task has ended by then)"}},
      main="id", required=("id",))
async def process(ctx, args, body):
    pid = str(args.get("id") or body or "").strip()
    chat = (ctx.owner or "").split(":")[0]
    info = manager.procs.get(pid)
    if info is None or (chat and not info.owner.startswith(chat + ":") and info.owner != chat):
        mine = [p for p in manager.procs.values() if chat and p.owner.startswith(chat)][-6:]
        return ToolResult(False, f"no process {pid!r} in this chat. Its processes: "
                                 + (", ".join(f"{p.id} ({p.state}, {(p.label or ' '.join(p.argv))[-50:]})" for p in mine)
                                    or "none"))
    if _truthy(args.get("notify")) and info.state == "running":
        info.notify = True
        if not info.background:
            manager.detach(info)
        if info.kind != "server":  # asked on purpose: kept after the task and waited for, like a download
            manager._set_kind(info, "transfer")
    try:
        wait = max(0.0, min(1800.0, float(args.get("wait") or 0)))
    except (TypeError, ValueError):
        wait = 0.0
    steered = False
    if wait and info.state == "running":
        # Waited in 1 s slices: a message the user sends meanwhile ends the wait (the job goes on). The message
        # "research X until the download is done" sat queued for the whole wait=300 (live test 2026-12-13).
        end = time.monotonic() + wait
        while info.state == "running" and not ctx.cancel.is_set() and time.monotonic() < end:
            if getattr(ctx, "steer_list", None):
                steered = True
                break
            if info.stalled:  # only the same lines again: waiting longer changes nothing (Sorun 57)
                break
            try:
                await asyncio.wait_for(asyncio.shield(info.done.wait()), min(1.0, max(0.05, end - time.monotonic())))
            except asyncio.TimeoutError:
                pass
    view = _proc_view(info)
    if steered and info.state == "running":
        view += (f"\n[Stopped waiting: the user sent a new message. Read it and do it now; the job keeps running in the "
                 f"background. Wait for it later with process id={info.id} wait=600 before a step that needs it.]")
        return ToolResult(True, view, {"process_id": info.id, "state": "running", "pct": info.pct, "steered": True})
    if info.state == "running":
        view += ("\n[Still running" + (f" after waiting {int(wait)} s" if wait else "") + ". Wait again with "
                 f"process id={info.id} wait=600, or go on with independent work"
                 + ("; the app wakes this chat when it ends." if info.notify else
                    "; notify=true wakes this chat when it ends.") + "]")
        return ToolResult(True, view, {"process_id": info.id, "state": "running", "pct": info.pct})
    info.__dict__["reported"] = True  # its end is in this result: no separate "job ended" note at the next turn
    return ToolResult(info.state == "exited", view, {"process_id": info.id, "state": info.state,
                                                     "exit_code": info.exit_code})


def _running_label(p) -> str:
    """A process as the model knows it: the command it gave and the port, not the temporary script that runs it (finding 1393)."""
    cmd = str(p.label or p.__dict__.get("command") or " ".join(p.argv)).strip()
    return f"{p.id} ({cmd[:80]}{', port ' + str(p.port) if p.port else ''})"


@tool("stop", '<tool name="stop" id="PROCESS_ID"></tool>',
      "Stop a background process started with start, with its children. id = the id start returned (a port or a"
      " word of its command also finds it).",
      {"id": S("Process id returned by start")}, required=("id",))
async def stop(ctx, args, body):
    pid = str(args.get("id") or body or "").strip()
    chat = (ctx.owner or "").split(":")[0]
    mine = manager._owned(chat) if chat else []
    if pid not in manager.procs:
        # "1", a port, a command or nothing: this chat's matching running server(s) instead of a silent failure
        # a port is the port, never a piece of 127.0.0.1; an id only by its start (stop id="1" ended every server, finding 1301)
        def meant(p) -> bool:
            if not pid:
                return False
            if pid.isdigit():
                return str(p.port or "") == pid or bool(re.search(rf"(?<![\d.:]){pid}(?![\d.])", command_of(p))) and len(pid) >= 2
            return len(pid) >= 4 and p.id.startswith(pid) or len(pid) >= 3 and bool(re.search(rf"(?<![\w-]){re.escape(pid)}(?![\w-])", command_of(p), re.I))
        pick = [p for p in mine if meant(p)]
        servers = [p for p in mine if not p.__dict__.get("coding_agent")]
        if not pick and not pid and len(servers) == 1:  # a mistyped id ended the one server that ran (2026-12-26)
            pick = servers
        if not pick:
            return ToolResult(False, f"no process {pid!r}. Running in this chat: "
                                     + (", ".join(_running_label(p) for p in mine) or "none"))
        ok = all([await manager.stop(p.id, by="model") for p in pick])
        return ToolResult(ok, "stopped " + ", ".join(p.id for p in pick))
    info = manager.procs[pid]
    if chat and not (info.owner == chat or info.owner.startswith(chat + ":")):  # another chat's process: not ours
        return ToolResult(False, f"process {pid} belongs to another chat. Running in this chat: "
                                 + (", ".join(_running_label(p) for p in mine) or "none"))
    if info.state != "running":  # already ended (crashed, or stopped earlier): nothing to stop is not a failure
        return ToolResult(True, f"{pid} is not running any more (state={info.state}, exit_code={info.exit_code})")
    return ToolResult(await manager.stop(pid, by="model"), f"stopped {pid}")
