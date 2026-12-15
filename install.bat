@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
pushd "%~dp0" || (
  echo [X] Kurulum klasoru acilamadi / Cannot open setup folder
  goto :finish
)
set "AIIQ_SELF=%~f0"
set "AIIQ_MODE="
if /i "%~1"=="--check" set "AIIQ_MODE=check"
if /i "%~1"=="--deps-only" set "AIIQ_MODE=deps"
if not "%~1"=="" if not defined AIIQ_MODE (
  echo Usage: install.bat [--check ^| --deps-only]
  set "rc=2"
  goto :endsetup
)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "$code=[IO.File]::ReadAllText($env:AIIQ_SELF); & ([scriptblock]::Create(($code -split '(?m)^# POWERSHELL\r?$',2)[1]))"
set "rc=%errorlevel%"
:endsetup
popd
:finish
if "%rc%"=="10" exit /b 0
echo.
if "%rc%"=="0" (
  echo [OK] Islem basariyla tamamlandi / Completed successfully.
) else if "%rc%"=="4" (
  echo [!] Islem uyarilarla bitti. Ayrintilar yukarida / Completed with warnings.
) else (
  echo [X] Islem basarisiz / Failed - exit %rc%
)
if not "%AIIQ_NO_PAUSE%"=="1" (
  echo Kapatmak icin bir tusa basin / Press any key to close.
  pause >nul
)
exit /b %rc%

# POWERSHELL
$ErrorActionPreference = 'Stop'
$check = $env:AIIQ_MODE -eq 'check'
if (!$env:AIIQ_LANG) { $env:AIIQ_LANG = (Get-UICulture).TwoLetterISOLanguageName }
function Message($tr,$en) { if ($env:AIIQ_LANG -eq 'tr') { $tr } else { $en } }
function Refresh-Path {
    $paths = @($env:Path, [Environment]::GetEnvironmentVariable('Path','Machine'),
        [Environment]::GetEnvironmentVariable('Path','User'),
        "$env:LOCALAPPDATA\Microsoft\WindowsApps", "$env:LOCALAPPDATA\Microsoft\WinGet\Links",
        "$env:APPDATA\npm", "$env:USERPROFILE\.local\bin", "$env:ProgramFiles\nodejs", "$env:ProgramFiles\Git\cmd", "$env:ProgramFiles\GitHub CLI")
    $env:Path = (($paths -join ';') -split ';' | Where-Object { $_ } | Select-Object -Unique) -join ';'
}
function Find-Python {
    $candidates = @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe","$env:ProgramFiles\Python312\python.exe")
    $candidates += @(Get-Command python3.12.exe,python.exe -All -CommandType Application -ErrorAction SilentlyContinue |
        Where-Object { $_.Source -notmatch '\\WindowsApps\\python.exe$' } | ForEach-Object { $_.Source })
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        try {
            $found = & py.exe -3.12 -I -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0) { $candidates += $found }
        } catch {}
    }
    foreach ($exe in $candidates) {
        if ($exe -and (Test-Path -LiteralPath $exe -PathType Leaf)) {
            try {
                & $exe -I -c "import sys, venv, ensurepip; sys.exit(sys.version_info[:2] != (3,12))" 2>$null
                if ($LASTEXITCODE -eq 0) { return $exe }
            } catch {}
        }
    }
}
function Get-Version($tool) {
    try {
        if ($tool -eq 'Python') {
            $script:pythonExe = Find-Python
            if (!$script:pythonExe) { return }
            $v = & $script:pythonExe -V
        } elseif ($tool -eq 'Node') {
            $v = & node.exe --version
            if ($LASTEXITCODE -ne 0 -or $v -notmatch '^v(\d+)\.' -or [int]$Matches[1] -lt 20) { return }
            $npm = & npm.cmd --version
            if (!$npm) { return }
            $v = "$v / npm $npm"
        } elseif ($tool -eq 'ffmpeg') {
            $v = & ffmpeg.exe -version
        } else {
            $v = & "$tool.exe" --version
        }
        if ($LASTEXITCODE -eq 0 -and $v) { return @($v)[0] }
    } catch { return }
}
function Restore-WinGet {
    Write-Host (Message 'WinGet hazirlaniyor...' 'Preparing WinGet...')
    try {
        Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe
    } catch { Write-Warning $_ }
    Refresh-Path
    if (Get-Version winget) { return }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Install-PackageProvider -Name NuGet -MinimumVersion 2.8.5.201 -Scope CurrentUser -Force | Out-Null
    Install-Module Microsoft.WinGet.Client -Repository PSGallery -Scope CurrentUser -Force
    Import-Module Microsoft.WinGet.Client
    Repair-WinGetPackageManager -Latest
    Refresh-Path
}
function Install-Dependency($id, $index) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $budget = @{'Python.Python.3.12'=90; 'OpenJS.NodeJS.LTS'=75; 'Gyan.FFmpeg'=120; 'Git.Git'=80; 'GitHub.cli'=40}
    $argsList = @('install','--id',$id,'--exact','--source','winget','--silent','--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
    $logDir = Join-Path (Get-Location) 'data\logs'
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    $log = Join-Path $logDir "winget-$id"
    $proc = Start-Process -FilePath (Get-Command winget.exe).Source -ArgumentList $argsList -NoNewWindow -PassThru -RedirectStandardOutput "$log.log" -RedirectStandardError "$log.err"
    try {
        $handle = $proc.Handle
        while (!$proc.WaitForExit(500)) {
            $remaining = $budget[$id] - [int]$timer.Elapsed.TotalSeconds
            $eta = if ($remaining -gt 0) { '~' + [TimeSpan]::FromSeconds($remaining).ToString('mm\:ss') } else { '...' }
            Write-Progress -Activity "AI IQ 300 | $index/$($packages.Count)  $id" -Status "$($timer.Elapsed.ToString('mm\:ss'))   ETA $eta   |   $log.log"
        }
        $proc.WaitForExit()
        if ($proc.ExitCode -ne 0) { Get-Content "$log.log","$log.err" -Tail 4 | ForEach-Object { Write-Host $_ } }
        return $proc.ExitCode
    } finally {
        Write-Progress -Activity $id -Completed
        Write-Host "    $id  |  $($timer.Elapsed.ToString('mm\:ss'))"
    }
}
function Start-Setup {
    Write-Host '  AI IQ 300   /   SETUP   ---------------------------------' -ForegroundColor Cyan
    Refresh-Path
    $wg = Get-Version winget
    if (!$wg -and !$check) {
        try { Restore-WinGet } catch { Write-Warning $_ }
        $wg = Get-Version winget
    }
    $failed = @()
    if ($wg) { Write-Host "[OK] WinGet $wg" }
    else {
        Write-Warning 'WinGet / App Installer: https://aka.ms/getwinget'
        $failed += 'WinGet'
    }
    # The setup wizard installs Git, GitHub CLI, Node.js and the optional ffmpeg itself, with real progress; here only
    # Python 3.12 has to be there. The console setup (AIIQ_CONSOLE=1, or unattended with AIIQ_MODULES / AIIQ_PROFILE)
    # keeps the full list below.
    $wizard = !$env:AIIQ_MODE -and $env:AIIQ_CONSOLE -ne '1' -and !$env:AIIQ_MODULES -and !$env:AIIQ_PROFILE
    $packages = if ($wizard) { [ordered]@{ Python='Python.Python.3.12' } }
        else { [ordered]@{ Python='Python.Python.3.12'; Node='OpenJS.NodeJS.LTS'; ffmpeg='Gyan.FFmpeg'; git='Git.Git'; gh='GitHub.cli' } }
    $index = 0
    foreach ($tool in $packages.Keys) {
        $index++
        $v = Get-Version $tool
        $id = $packages[$tool]
        if (!$v -and !$check -and $wg) {
            Write-Host "[+] winget install $id"
            $result = Install-Dependency $id $index
            Refresh-Path
            $v = Get-Version $tool
            if (!$v) { Write-Warning "$id (exit $result) - check PATH / UAC" }
        }
        if ($v) { Write-Host "[OK] $tool  $v" }
        else { Write-Host "[X] $id"; $failed += $id }
    }
    if ($failed.Count) {
        Write-Host (Message 'Eksik veya uyumsuz' 'Missing or incompatible') ($failed -join ', ')
        exit 1
    }
    if ($check -and (Test-Path -LiteralPath 'installer.py')) {
        chcp.com 65001 | Out-Null
        & $script:pythonExe -X utf8 installer.py --check-extras
        exit $LASTEXITCODE
    }
    if ($env:AIIQ_MODE) { exit 0 }
    if (!(Test-Path -LiteralPath 'installer.py')) { throw 'Missing installer.py' }
    chcp.com 65001 | Out-Null
    $env:AIIQ_READY = '1'
    if ($wizard) {
        Write-Host (Message 'Kurulum sihirbazi aciliyor...' 'Opening the setup wizard...')
        & $script:pythonExe -X utf8 installer.py --wizard
        if ($LASTEXITCODE -eq 0) { exit 10 }  # the wizard finished or was closed: no "press a key" window left behind
    } else {
        & $script:pythonExe -X utf8 installer.py
    }
    exit $LASTEXITCODE
}
try { Start-Setup } catch { Write-Host "[X] $_"; exit 1 }
