"""A Windows machine as a place (OpenSSH Server of Windows, directly or through a dev tunnel).

There is no bash there: every step runs in Windows PowerShell 5.1, which every Windows 10/11 and Server 2016+ has. The
command line stays short and the same for cmd.exe and PowerShell as the server's shell: a fixed starter reads the script
and the data from standard input (a length line, the script, then the bytes), so nothing long or quoted travels on the
command line. Files go as zip (.NET has it in every version; Windows' tar cannot read names that are not ASCII).

places.py asks look() first; whatever a Windows machine says is kept as facts["system"] = "windows", and every step of
places.py takes the form here for it."""
from __future__ import annotations

import base64
import contextlib
import html
import io
import re
import uuid
import zipfile
from pathlib import Path

from . import places
from .places import PlaceError

# cmd.exe prints Windows_NT, PowerShell its version table; bash and zsh print nothing after the dash.
WHO = "echo aiiq-%OS%-$PSVersionTable"
RUN = "powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass"
_BOOT = ("$i=[Console]::OpenStandardInput();$m=New-Object IO.MemoryStream;$i.CopyTo($m);$b=$m.ToArray();"
         "$n=[Array]::IndexOf($b,[byte]10);$k=[int][Text.Encoding]::ASCII.GetString($b,0,$n);"
         "$s=[Text.Encoding]::UTF8.GetString($b,$n+1,$k);$o=$n+1+$k;$d=New-Object byte[] ($b.Length-$o);"
         "[Array]::Copy($b,$o,$d,0,$d.Length);[Console]::OutputEncoding=New-Object Text.UTF8Encoding $false;"
         "$ProgressPreference='SilentlyContinue';$ErrorActionPreference='Stop';"
         "try{& ([ScriptBlock]::Create($s)) $d}catch{[Console]::Error.WriteLine($_.Exception.Message);exit 1}")


def said_windows(text: str) -> bool:
    return any(w in text for w in ("Windows_NT", "System.Management", "Hashtable"))


def is_windows(p: dict | None) -> bool:
    return bool(p) and places.known_facts(p).get("system") == "windows"


def line(script: str) -> str:
    """A PowerShell script as one short command line for cmd.exe or PowerShell."""
    return f"{RUN} -EncodedCommand {base64.b64encode(script.encode('utf-16-le')).decode()}"


def lit(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def pq(path: str) -> str:
    """A path for PowerShell; a leading ~ still means the home folder."""
    if path == "~":
        return "$HOME"
    if path.startswith("~/"):
        return f"(Join-Path $HOME {lit(path[2:])})"
    return lit(path)


def _err(err: str) -> str:
    """PowerShell writes its errors as CLIXML when its output goes to a pipe."""
    if "#< CLIXML" in err:
        err = " ".join(html.unescape(m).replace("_x000D__x000A_", " ") for m in re.findall(r'<S S="Error">(.*?)</S>', err, re.S)) or err
    return " ".join(err.split())[-300:]


async def ps(p: dict, script: str, data: bytes | None = None, timeout: float = 120, trust: bool = False) -> bytes:
    """Runs a PowerShell script at the machine; what it prints. data reaches the script as $args[0] (bytes)."""
    body = script.encode("utf-8")
    argv = await places._ssh(p, trust=trust)
    code, out, err = await places._call([*argv, line(_BOOT)], str(len(body)).encode() + b"\n" + body + (data or b""), timeout)
    if code in (255, -1):
        raise await places._why(p, code, err)
    if code:
        raise PlaceError(f"{p['name']}: {_err(err) or f'ended with {code}'}")
    return out


PROBE = r"""
$ErrorActionPreference='Continue'
$os=Get-CimInstance Win32_OperatingSystem
"os=$($os.Caption) ($($os.Version))"
"arch=$env:PROCESSOR_ARCHITECTURE"; "user=$env:USERNAME"; "home=$($HOME -replace '\\','/')"; "host=$env:COMPUTERNAME"
"cpu=$env:NUMBER_OF_PROCESSORS"; "ram=$([math]::Round($os.TotalVisibleMemorySize/1MB))"
$a=([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
"sudo=$(if($a){'yes'}else{'no'})"
foreach($t in 'python','py','node','npm','php','composer','git','docker','java','go','cargo','gcc','dotnet','ruby','ffmpeg','uv','winget','choco'){
  $c=Get-Command $t -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if(-not $c -or ($t -like 'py*' -and $c.Source -match '\\WindowsApps\\')){continue}
  $w=switch($t){'java'{'-version'} 'go'{'version'} default{'--version'}}
  $v=try{ & $c.Source $w 2>&1 | Out-String }catch{''}
  if($v -match '(\d+(\.\d+)+)'){ "t:$t=$($Matches[1])" } else { "t:$t=" }
}
"""


async def look(p: dict, trust: bool, limit: float) -> str:
    return (await ps(p, PROBE, timeout=limit, trust=trust)).decode("utf-8", "replace")


# --- folders --------------------------------------------------------------------------------------------------------
_LIST_DIR = r"""Set-Location -LiteralPath @P
((Get-Location).ProviderPath -replace '\\','/')
foreach($k in 'd','f'){ Get-ChildItem -LiteralPath . -Force -ErrorAction SilentlyContinue |
  Where-Object { ($_.PSIsContainer -eq ($k -eq 'd')) -and -not $_.Name.StartsWith('.') -and -not ($_.Attributes -band [IO.FileAttributes]::Hidden) } |
  Sort-Object Name | Select-Object -First 300 | ForEach-Object { "$k./" + $_.Name } }"""


async def folders(p: dict, want: str) -> dict:
    out = (await ps(p, _LIST_DIR.replace("@P", pq(want)), timeout=60)).decode("utf-8", "replace").splitlines()
    here = (out[0].strip() if out else want) or want
    if re.fullmatch(r"[A-Za-z]:/?", here):
        parent = None
    else:
        parent = here.rsplit("/", 1)[0] or "/"
        parent += "/" if re.fullmatch(r"[A-Za-z]:", parent) else ""
    rows = [x.rstrip("\r") for x in out[1:]]
    return {"path": here, "parent": parent, "dirs": [x[3:] for x in rows if x[:1] == "d"], "files": [x[3:] for x in rows if x[:1] == "f"]}


def bad_name(name: str) -> bool:
    return bool(re.search(r'[\\:*?"<>|]|[ .]$', name)) or name.split(".")[0].upper() in (
        "CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10)))


async def new_folder(p: dict, full: str) -> str:
    return (await ps(p, f"$f={pq(full)}; if(Test-Path -LiteralPath $f){{'there'}}else{{[void][IO.Directory]::CreateDirectory($f)}}",
                     timeout=60)).decode("utf-8", "replace").strip()


# --- keeping the folders equal ------------------------------------------------------------------------------------
_THERE = r"""$r=@F; [void][IO.Directory]::CreateDirectory($r); $r=(Resolve-Path -LiteralPath $r).ProviderPath
$skip=@(@SKIP); $lim=@LIM; $o=New-Object Text.StringBuilder
function W($dir,$pre){ foreach($i in ([IO.DirectoryInfo]$dir).EnumerateFileSystemInfos()){
  if($i.Attributes -band [IO.FileAttributes]::ReparsePoint){continue}
  if($i -is [IO.DirectoryInfo]){ if($skip -notcontains $i.Name){ W $i.FullName ($pre+$i.Name+'/') } }
  elseif($i.Length -lt $lim){ [void]$o.Append(([DateTimeOffset]$i.LastWriteTimeUtc).ToUnixTimeSeconds()).Append("`t").Append($i.Length).Append("`t644`t").Append($pre+$i.Name).Append([char]0) } } }
W $r ''
$b=[Text.Encoding]::UTF8.GetBytes($o.ToString()); $s=[Console]::OpenStandardOutput(); $s.Write($b,0,$b.Length); $s.Flush()"""


async def there(p: dict, folder: str) -> bytes:
    script = (_THERE.replace("@SKIP", ",".join(lit(n) for n in sorted(places.SKIP))).replace("@LIM", str(places.MAX_FILE))
              .replace("@F", pq(folder)))
    return await ps(p, script, timeout=120)


_FETCH = r"""Add-Type -AssemblyName System.IO.Compression
$r=(Resolve-Path -LiteralPath @F).ProviderPath; $m=New-Object IO.MemoryStream
$z=New-Object IO.Compression.ZipArchive($m,[IO.Compression.ZipArchiveMode]::Create,$true)
foreach($n in [Text.Encoding]::UTF8.GetString($args[0]).Split([char]0)){ if(-not $n){continue}; $src=Join-Path $r $n.Substring(2)
  if([IO.File]::Exists($src)){ $e=$z.CreateEntry($n.Substring(2)); $w=$e.Open(); $i=[IO.File]::OpenRead($src); $i.CopyTo($w); $i.Close(); $w.Close() } }
$z.Dispose(); $b=$m.ToArray(); $s=[Console]::OpenStandardOutput(); $s.Write($b,0,$b.Length); $s.Flush()"""


async def fetch(p: dict, folder: str, names: bytes) -> list[tuple[str, bytes]]:
    blob = await ps(p, _FETCH.replace("@F", pq(folder)), names, timeout=600)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return [(i.filename, z.read(i)) for i in z.infolist() if not i.is_dir()]


def pack(root: Path, rels: list[str], run: dict[str, str]) -> bytes:
    buf, meta = io.BytesIO(), []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for rel in rels:
            with contextlib.suppress(OSError):
                f = root / rel
                z.writestr(f"files/{rel}", f.read_bytes())
                meta.append(f"{int(f.stat().st_mtime)}\tfiles/{rel}")
        for name, text in run.items():
            z.writestr(f"run/{name}", text.encode("utf-8"))
        z.writestr("meta", "\n".join(meta))
    return buf.getvalue()


_PUT = r"""Add-Type -AssemblyName System.IO.Compression
$dst=@F; $run=Join-Path $HOME '.cache/aiiq'; [void][IO.Directory]::CreateDirectory($dst); [void][IO.Directory]::CreateDirectory($run)
Get-ChildItem -LiteralPath $run -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-1) } | Remove-Item -Force -ErrorAction SilentlyContinue
$z=New-Object IO.Compression.ZipArchive((New-Object IO.MemoryStream(,$args[0])),[IO.Compression.ZipArchiveMode]::Read)
$meta=@{}; $me=$z.GetEntry('meta')
if($me){ $sr=New-Object IO.StreamReader($me.Open(),[Text.Encoding]::UTF8); while($null -ne ($l=$sr.ReadLine())){ $q=$l.Split("`t",2); if($q.Count -eq 2){ $meta[$q[1]]=[long]$q[0] } }; $sr.Close() }
foreach($e in $z.Entries){ $n=$e.FullName
  if($n.StartsWith('files/')){ $t=Join-Path $dst $n.Substring(6) } elseif($n.StartsWith('run/')){ $t=Join-Path $run $n.Substring(4) } else { continue }
  [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($t)); $i=$e.Open(); $f=[IO.File]::Create($t); $i.CopyTo($f); $f.Close(); $i.Close()
  if($meta.ContainsKey($n)){ [IO.File]::SetLastWriteTimeUtc($t,[DateTimeOffset]::FromUnixTimeSeconds($meta[$n]).UtcDateTime) } }
$z.Dispose()"""


async def put(p: dict, folder: str, blob: bytes) -> None:
    await ps(p, _PUT.replace("@F", pq(folder)), blob, timeout=900)


async def delete(p: dict, folder: str, names: bytes) -> None:
    await ps(p, f"$r={pq(folder)}; foreach($n in [Text.Encoding]::UTF8.GetString($args[0]).Split([char]0)){{ if($n){{ "
                "Remove-Item -LiteralPath (Join-Path $r $n.Substring(2)) -Force -ErrorAction SilentlyContinue } }", names)


# --- a command ----------------------------------------------------------------------------------------------------
async def command(ctx, p: dict, shell: str, text: str, root: Path, rel: str | None, env: dict[str, str]) -> dict:
    if shell in ("bash", "sh", "zsh"):
        raise PlaceError(f"{p['name']} is a Windows machine: commands run there in PowerShell; write this one for PowerShell (or shell=cmd)")
    folder = places.remote_dir(p, root)
    where = pq(folder if rel in (None, "", ".") else f"{folder.rstrip('/')}/{rel}")
    rid = uuid.uuid4().hex[:10]
    text = text.replace("\r\n", "\n")
    tools = places.known_facts(p).get("tools") or {}
    py = "python" if "python" in tools or "py" not in tools else "py -3"
    if shell == "python" and "\n" not in text.strip():  # a command line sent with shell=python, as on this computer
        if m := places.PY_FILE.fullmatch(text.strip()):
            shell, text = "powershell", f"{py} {m[1]}{m[2]}"
        elif re.match(r"\s*(?:python3?|py|pip3?)\s+\S", text):
            shell = "powershell"
        elif re.match(r"\s*-{1,2}[A-Za-z]", text):
            shell, text = "powershell", f"{py} {text.strip()}"
    files: dict[str, str] = {}
    pre = ""
    if shell in places.INTERP:
        prog, ext = {"python": (py, "py"), "node": ("node", "mjs"), "php": ("php", "php")}[shell]
        files[f"{rid}.{ext}"] = text + "\n"
        line_ = f"& {prog} (Join-Path $__b '{rid}.{ext}')"
        if shell == "node":  # imports are looked up from the script's own folder
            pre = "$env:NODE_PATH=Join-Path (Get-Location).Path 'node_modules'\n"
        if shell == "python":
            pre = "$env:PYTHONPATH=(Get-Location).Path+$(if($env:PYTHONPATH){';'+$env:PYTHONPATH})\n"
    elif shell == "cmd":
        files[f"{rid}.cmd"] = "@echo off\r\nchcp 65001 >nul\r\n" + text.replace("\n", "\r\n") + "\r\n"
        line_ = f"& cmd.exe /d /c ([IO.Path]::GetFullPath((Join-Path $__b '{rid}.cmd')))"
    else:
        line_ = text
    exports = "".join(f"[Environment]::SetEnvironmentVariable({lit(k)},{lit(v)})\n" for k, v in env.items())
    # The script (it may hold the project's variables) is removed as soon as PowerShell has read it.
    files[f"{rid}.ps1"] = ("\ufeff$ErrorActionPreference='Continue'; $ProgressPreference='SilentlyContinue'\n"
                           "$__b=Join-Path $HOME '.cache/aiiq'\n"
                           "Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue\n"
                           f"Set-Content -LiteralPath (Join-Path $__b '{rid}.pid') -Value $PID\n"
                           "[Console]::OutputEncoding=New-Object Text.UTF8Encoding $false; $OutputEncoding=[Console]::OutputEncoding\n"
                           "$env:PYTHONUNBUFFERED='1'; $env:PYTHONIOENCODING='utf-8'; $env:PYTHONUTF8='1'\n"
                           "$env:AIIQ_TASK_TEMP=Join-Path $env:TEMP 'aiiq'; [void][IO.Directory]::CreateDirectory($env:AIIQ_TASK_TEMP)\n"
                           f"{exports}"
                           f"try {{ Set-Location -LiteralPath {where} -ErrorAction Stop }} catch {{ [Console]::Error.WriteLine('no such folder there'); exit 97 }}\n"
                           "if (-not $env:VIRTUAL_ENV -and (Test-Path .venv/Scripts/Activate.ps1)) { . ./.venv/Scripts/Activate.ps1 }\n"
                           f"{pre}try {{\n{line_}\n$__ok=$?; if ($LASTEXITCODE) {{ exit $LASTEXITCODE }}; if (-not $__ok) {{ exit 1 }}\n"
                           f"}} finally {{ Remove-Item (Join-Path $__b '{rid}.*') -Force -ErrorAction SilentlyContinue }}\n")
    await places.equal(p, root, files)
    argv = [*(await places._ssh(p)), f"{RUN} -File .cache/aiiq/{rid}.ps1"]

    async def kill() -> None:  # the command and everything it started
        with contextlib.suppress(PlaceError):
            await ps(p, f"$ErrorActionPreference='Continue'; $f=Join-Path $HOME '.cache/aiiq/{rid}.pid'; if(Test-Path $f){{ $g=[int](Get-Content $f); "
                        f"Remove-Item (Join-Path $HOME '.cache/aiiq/{rid}.*') -Force; if($g -gt 0){{ & taskkill.exe /T /F /PID $g 2>&1 | Out-Null }} }}",
                     timeout=20)
    return {"argv": argv, "kill": kill}


async def listens(p: dict, port: int, limit: float) -> bool:
    got = await ps(p, f"$e=(Get-Date).AddSeconds({limit}); do {{ $c=New-Object Net.Sockets.TcpClient; try {{ $c.Connect('127.0.0.1',{int(port)}); "
                      "'up'; $c.Close(); return } catch { $c.Close() }; Start-Sleep -Milliseconds 500 } while((Get-Date) -lt $e); 'no'",
                   timeout=limit + 30)
    return got.strip() == b"up"


# --- the app's key ------------------------------------------------------------------------------------------------
def add_key(pub: str) -> str:
    """PowerShell that puts the public key where Windows' OpenSSH reads it: for an administrator with the default setup
    the shared administrators_authorized_keys file (only Administrators and SYSTEM may read it), else ~/.ssh."""
    return (f"$ErrorActionPreference='Stop'; $k={lit(pub)}\n"
            "$a=@(whoami.exe /groups) -match 'S-1-5-32-544'; $c=Join-Path $env:ProgramData 'ssh\\sshd_config'\n"
            "$g=$a -and (Test-Path -LiteralPath $c) -and @(@(Get-Content -LiteralPath $c) -match '^\\s*Match\\s+Group\\s+administrators').Count\n"
            "if($g){ $f=Join-Path $env:ProgramData 'ssh\\administrators_authorized_keys' } else { $d=Join-Path $HOME '.ssh'; "
            "[void][IO.Directory]::CreateDirectory($d); $f=Join-Path $d 'authorized_keys' }\n"
            "$t=if(Test-Path -LiteralPath $f){[IO.File]::ReadAllText($f)}else{''}\n"
            "if(-not (($t -split \"`r?`n\") -contains $k)){ $pre=if($t -and -not $t.EndsWith(\"`n\")){\"`r`n\"}else{''}; "
            "[IO.File]::AppendAllText($f,$pre+$k+\"`r`n\",(New-Object Text.UTF8Encoding $false)) }\n"
            "if($g){ & icacls.exe $f /inheritance:r /grant '*S-1-5-32-544:F' /grant '*S-1-5-18:F' | Out-Null }\n")


# --- what the models are told -------------------------------------------------------------------------------------
def section_bits(f: dict) -> dict:
    return {"shell": "PowerShell (Windows PowerShell 5.1; shell=cmd for cmd.exe)",
            "write": ". Write commands for that system: PowerShell and Windows paths; no bash, no Linux commands",
            "install": "install it there first" if f.get("sudo") == "yes" else
            "this account is not an administrator: install per user (a .venv, npm in the folder, winget --scope user) or tell the "
            "user the exact command to run there as administrator",
            "venv": ". Python packages go into a .venv in the folder (python -m venv .venv; every command uses it by itself)"}
