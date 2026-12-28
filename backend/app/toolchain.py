"""Command-line tools the agent relies on, made available without manual setup.

At app start (in the background, never blocking):
  - ffmpeg / ffprobe: when not on PATH, the static-ffmpeg package downloads a build for this OS (Windows, macOS,
    Linux) once and its folder is added to PATH, so `run` commands, subtitles and file checks find them.
  - composer (PHP): when PHP is installed but Composer is not, composer.phar is downloaded from getcomposer.org
    (checked against its published SHA-256) into data/bin with a `composer` launcher.
  - data/bin and the app's Node packages (frontend/node_modules: sharp, @resvg/resvg-js, opentype.js...) are put on
    PATH / NODE_PATH for every command the agent runs.
The installers (install.bat / install.sh) also install ffmpeg, git, GitHub CLI and PHP with winget / brew / apt
when they are missing; this module is the fallback for an existing install.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import shutil
import sys
from pathlib import Path

import httpx

from . import aside
from .config import DATA_DIR, ROOT as ROOT_DIR

log = logging.getLogger(__name__)
BIN = DATA_DIR / "bin"
NODE_MODULES = ROOT_DIR / "frontend" / "node_modules"
STATUS: dict[str, str] = {}


def _add_path(folder: str | Path) -> None:
    folder = str(folder)
    parts = os.environ.get("PATH", "").split(os.pathsep)
    if folder not in parts:
        os.environ["PATH"] = os.pathsep.join([folder, *parts])


def setup_paths() -> None:
    BIN.mkdir(parents=True, exist_ok=True)
    _add_path(BIN)
    # any dotnet a command runs, the C# module's or one installed on the computer: its first-run welcome, telemetry and
    # certificate text went to the model as the command's output (finding 1350)
    os.environ.setdefault("DOTNET_CLI_TELEMETRY_OPTOUT", "1")
    os.environ.setdefault("DOTNET_NOLOGO", "1")
    if (DOTNET_HOME / ("dotnet.exe" if sys.platform == "win32" else "dotnet")).is_file():  # the C# module (toolchain._dotnet)
        _add_path(DOTNET_HOME)
        os.environ.setdefault("DOTNET_ROOT", str(DOTNET_HOME))
    if (BIN / "php.ini").exists():  # written by an earlier start (see _php_ini); refreshed by ensure()
        os.environ["PHPRC"] = str(BIN)
    if (BIN / "php.d" / "aiiq-extensions.ini").exists():  # the extensions a PHP's own php.ini leaves off
        from .php_setup import _scan_value
        os.environ["PHP_INI_SCAN_DIR"] = _scan_value(BIN / "php.d")
    if NODE_MODULES.is_dir():
        cur = [p for p in os.environ.get("NODE_PATH", "").split(os.pathsep) if p]
        if str(NODE_MODULES) not in cur:
            os.environ["NODE_PATH"] = os.pathsep.join([*cur, str(NODE_MODULES)])


def _ffmpeg() -> str:
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return "system"
    try:
        import static_ffmpeg
        from static_ffmpeg import run as sf_run
    except ImportError:
        return "missing"
    ffmpeg, _ffprobe = sf_run.get_or_fetch_platform_executables_else_raise()
    _add_path(Path(ffmpeg).parent)
    del static_ffmpeg
    return "static-ffmpeg"


def _php_ini(php: str) -> str:
    """The bundled extensions (openssl, curl, mbstring, zip, intl, gd ...) switched on for every php the app or the
    agent runs - also when PHP has its own php.ini that leaves them off (the winget build: only mbstring and the
    sqlite / mysql PDO drivers were on, so curl, zip and openssl failed). See php_setup.py; the user's php.ini is
    never changed."""
    from .php_setup import ensure_extensions
    status, env = ensure_extensions(php, BIN)
    os.environ.update(env)
    return status


async def _composer() -> str:
    php = shutil.which("php")
    if php:
        STATUS["php"] = await asyncio.to_thread(_php_ini, php)
    if shutil.which("composer"):
        return "system"
    if not php:
        return "no-php"
    phar = BIN / "composer.phar"
    if not phar.exists():
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as c:
            data = (await c.get("https://getcomposer.org/download/latest-stable/composer.phar")).content
            want = (await c.get("https://getcomposer.org/download/latest-stable/composer.phar.sha256")).text.split()[0]
        if hashlib.sha256(data).hexdigest() != want.strip().lower():
            return "checksum-mismatch"
        phar.write_bytes(data)
    if sys.platform == "win32":
        (BIN / "composer.bat").write_text(f'@"{php}" "%~dp0composer.phar" %*\r\n', encoding="utf-8")
    else:
        sh = BIN / "composer"
        sh.write_text(f'#!/bin/sh\nexec "{php}" "$(dirname "$0")/composer.phar" "$@"\n', encoding="utf-8")
        sh.chmod(0o755)
    return "composer.phar"


# who wants the bytes of a checker download as they come (the installer's live bar, mobile setup's meter):
# ON_BYTES(label, received, size)
ON_BYTES = None


async def _download(url: str, label: str, sink=None) -> bytes:
    """GET with the bytes reported to ON_BYTES; chunks go to sink(chunk), or are returned when there is no sink."""
    parts: list[bytes] = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(30, read=300), follow_redirects=True) as c:
        async with c.stream("GET", url) as r:
            r.raise_for_status()
            size, got, shown = int(r.headers.get("content-length") or 0), 0, 0
            async for chunk in r.aiter_bytes(1 << 16):
                (sink or parts.append)(chunk)
                got += len(chunk)
                if ON_BYTES and size and (got - shown >= 1 << 20 or got >= size):
                    shown = got
                    ON_BYTES(label, got, size)
    return b"".join(parts)


# PHPStan for the code check of PHP files (tools/langserver.py): a fixed release, checked against the SHA-256 GitHub
# publishes for it. Phpactor would be a real language server but needs PHP's posix extension, which Windows lacks.
PHPSTAN = ("2.4.0", "1c11abdb3f030d51decea6c533be6d1f7145c672a06bb1213e466857c2a57b76")


async def _phpstan(pick: tuple[str, str] | None = None) -> str:
    """pick: (version, SHA-256) of a newer release (updates.py): it replaces the one that is here."""
    if not shutil.which("php"):
        return "no-php"
    phar = BIN / "phpstan.phar"
    if phar.is_file() and not pick:
        return "phpstan.phar"
    version, want = pick or PHPSTAN
    data = await _download(f"https://github.com/phpstan/phpstan/releases/download/{version}/phpstan.phar",
                           f"PHPStan {version}")
    if hashlib.sha256(data).hexdigest() != want:
        return "checksum-mismatch"
    BIN.mkdir(parents=True, exist_ok=True)
    part = phar.with_suffix(".part")
    part.write_bytes(data)
    part.replace(phar)
    return "phpstan.phar"


# The Kotlin compiler for the code check of .kt files (tools/langserver.py), with the app's JDK: JetBrains' release
# zip, checked against the SHA-256 GitHub publishes. Installed with the mobile module (Android = Kotlin).
KOTLINC = ("2.5.0", "eed3e0c994d7588d27f74e80c5623a97118006d78ed2c5bb756af97903815a27")


def kotlin_home() -> Path | None:
    """The app's own Kotlin compiler, else one that is already on this computer."""
    from . import find_tools
    own = BIN / "kotlinc"
    return own if (own / "lib" / "kotlin-compiler.jar").is_file() else find_tools.first("kotlin")


async def _kotlinc() -> str:
    from .tools.mobile import java_home
    home = BIN / "kotlinc"
    if kotlin_home():
        return "kotlinc"
    if not java_home():
        return "no-jdk"
    import tempfile
    import zipfile
    version, want = KOTLINC
    BIN.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BIN, prefix="kotlinc-") as tmp:
        zpath, sha = Path(tmp) / "kotlinc.zip", hashlib.sha256()
        with open(zpath, "wb") as f:
            await _download(f"https://github.com/JetBrains/kotlin/releases/download/v{version}/"
                            f"kotlin-compiler-{version}.zip", f"Kotlin compiler {version}",
                            lambda chunk: (f.write(chunk), sha.update(chunk)))
        if sha.hexdigest() != want:
            return "checksum-mismatch"
        await asyncio.to_thread(lambda: zipfile.ZipFile(zpath).extractall(tmp))
        await aside.remove(home)
        (Path(tmp) / "kotlinc").replace(home)
    if sys.platform != "win32":
        for x in (home / "bin").iterdir():
            x.chmod(0o755)
    return "kotlinc"


# The .NET SDK for the code check of .cs files (tools/langserver.py: Roslyn's csc, no package restore) and for the
# model's own dotnet commands: Microsoft's zip / tar.gz of a fixed LTS release, checked against the SHA-512 of
# Microsoft's release list (builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json). A dotnet with an
# SDK that is already on this computer is used as it is.
DOTNET = ("10.0.405", {
    "win-x64": "0f6f74b00a3a610520f722ae54ef00fdd5039df797eae23f42ed705a0d7d156759ca4aedbf888f5039d60d75e9a547e330e03e3f73a567a06c519fb09237c282",
    "win-arm64": "a96be4113967276934d3824b673339ed64eb1ec5420b101540453b7d47a235597885541de1cd0aba92d6b7ddb287d98681dbc9fa017cf431a66ec7dd20e6b8be",
    "linux-x64": "04194d97c08e371b9a91fa0617ad23dc6b228d3f7c776201c01af1433d569f95f3f30c88c6617c3bbc70f54eb8b4c4333a8b02bdb3ec80fb684dce54e2a37da5",
    "linux-arm64": "edd11c67120c01ca567547f5eaf018fbff6dad7f3bf09b2528b81f4e52c99aec931be3a486552578b988937ef3fabf7a097e9d9fdc91473c79503ae3cee8d7bb",
    "osx-x64": "7bfabbb3225bf94932bbc22e2bd736b4198c4411845de25e0f20c890acc018d3748932e243110a378d328e4fef46869e484d74078b180fbf596f5ded22db77e5",
    "osx-arm64": "4930fde3d05c805ea811953d18fdad639dc5b06d865a24a5cbfa19552ec136b5cd30795d73c9cac5df4ec7e3f8c9236df154d2edb3ee3adbee0156f674cf4543",
})
DOTNET_HOME = BIN / "dotnet"


def dotnet_exe() -> str | None:
    """The dotnet program with an SDK in it: the app's own, else one on PATH (a dotnet with only a runtime cannot build)."""
    name = "dotnet.exe" if sys.platform == "win32" else "dotnet"
    for exe in (DOTNET_HOME / name, Path(shutil.which("dotnet") or "")):
        if exe.name and exe.is_file() and any((Path(os.path.realpath(exe)).parent / "sdk").glob("*/Roslyn/bincore/csc.dll")):
            return str(exe)
    return None


def _rid() -> str:
    import platform
    arm = platform.machine().lower() in ("arm64", "aarch64")
    osname = "win" if sys.platform == "win32" else "osx" if sys.platform == "darwin" else "linux"
    return f"{osname}-{'arm64' if arm else 'x64'}"


async def _dotnet(pick: tuple[str, dict[str, str]] | None = None) -> str:
    """pick: (version, {rid: SHA-512}) of a newer SDK (updates.py): it replaces the app's own."""
    if dotnet_exe() and not pick:
        return "dotnet"
    import tarfile
    import tempfile
    import zipfile
    version, hashes = pick or DOTNET
    rid = _rid()
    if rid not in hashes:
        return f"no-build-for-{rid}"
    ext = "zip" if rid.startswith("win") else "tar.gz"
    BIN.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BIN, prefix="dotnet-") as tmp:
        apath, sha = Path(tmp) / f"sdk.{ext}", hashlib.sha512()
        with open(apath, "wb") as f:
            await _download(f"https://builds.dotnet.microsoft.com/dotnet/Sdk/{version}/dotnet-sdk-{version}-{rid}.{ext}",
                            f".NET SDK {version}", lambda chunk: (f.write(chunk), sha.update(chunk)))
        if sha.hexdigest() != hashes[rid]:
            return "checksum-mismatch"
        out = Path(tmp) / "dotnet"

        def unpack() -> None:
            if ext == "zip":
                zipfile.ZipFile(apath).extractall(out)
            else:
                with tarfile.open(apath) as t:
                    t.extractall(out, filter="data")
        await asyncio.to_thread(unpack)
        await aside.remove(DOTNET_HOME)
        out.replace(DOTNET_HOME)
    if sys.platform != "win32":
        (DOTNET_HOME / "dotnet").chmod(0o755)
    return "dotnet"


# The free local image engine: stable-diffusion.cpp (its CPU build: runs on any computer, no GPU driver needed) with
# Stability AI's SD-Turbo (one step, 512 px). The program's zip and the model are checked against the SHA-256 that
# GitHub and Hugging Face publish for them. tools/imagegen.py uses it after the keyed and free web services.
SDCPP = ("master-1307-0a45f1e", {
    "win-x64": ("sd-master-0a45f1e-bin-win-cpu-x64.zip", "c607a9bff99c0c654561e666a26d95d266e559fca16b997b6eae28b244c137d8"),
    "linux-x64": ("sd-master-0a45f1e-bin-Linux-Ubuntu-24.04-x86_64.zip", "f260e334c67355a7b40f97121d188c55a683cdb94571ff79c7d8b64293bf99d1"),
    "osx-arm64": ("sd-master-0a45f1e-bin-Darwin-macOS-26.7.3-arm64.zip", "01c76ce533a1b1071a6e9c790de6a48f0cbdf254b19f039948e4b94caa6b3b11"),
})
SD_MODEL = ("https://huggingface.co/stabilityai/sd-turbo/resolve/main/sd_turbo.safetensors",
            "3f067a1b943cf162f2b8f8588f6cf5824bd5b4c7d1d88d87164b9ca123616549")
SD_HOME = BIN / "sdcpp"


def sd_exe() -> str | None:
    """The engine's program; its models: image_models.py."""
    for name in ("sd-cli", "sd"):
        exe = SD_HOME / (name + (".exe" if sys.platform == "win32" else ""))
        if exe.is_file():
            return str(exe)
    return None


def sd_program() -> tuple[str, str] | None:
    """(program, model) of the local image engine when both are here."""
    model = SD_HOME / "sd_turbo.safetensors"
    exe = sd_exe()
    return (exe, str(model)) if exe and model.is_file() else None


async def _sdcpp(pick: tuple[str, dict[str, tuple[str, str]]] | None = None) -> str:
    """pick: (tag, {rid: (zip, SHA-256)}) of a newer program (updates.py): it replaces the program, the model stays."""
    if sd_program() and not pick:
        return "sdcpp"
    import tempfile
    import zipfile
    tag, builds = pick or SDCPP
    rid = _rid()
    if rid not in builds:
        return f"no-build-for-{rid}"
    name, want = builds[rid]
    SD_HOME.mkdir(parents=True, exist_ok=True)
    if pick or not any((SD_HOME / (n + (".exe" if sys.platform == "win32" else ""))).is_file() for n in ("sd-cli", "sd")):
        with tempfile.TemporaryDirectory(dir=BIN, prefix="sdcpp-") as tmp:
            zpath, sha = Path(tmp) / name, hashlib.sha256()
            with open(zpath, "wb") as f:
                await _download(f"https://github.com/leejet/stable-diffusion.cpp/releases/download/{tag}/{name}",
                                "stable-diffusion.cpp", lambda chunk: (f.write(chunk), sha.update(chunk)))
            if sha.hexdigest() != want:
                return "checksum-mismatch"

            def unpack() -> None:
                with zipfile.ZipFile(zpath) as z:
                    for m in z.infolist():
                        if m.is_dir():
                            continue
                        dst = SD_HOME / Path(m.filename).name  # the zip may hold a folder: its files go side by side
                        with z.open(m) as src, open(dst, "wb") as out:
                            shutil.copyfileobj(src, out)
                        if sys.platform != "win32":
                            dst.chmod(0o755)
            await asyncio.to_thread(unpack)
        (SD_HOME / "install.json").write_text(json.dumps({"tag": tag}), encoding="utf-8")
    model = SD_HOME / "sd_turbo.safetensors"
    if not model.is_file():
        url, want = SD_MODEL
        part, sha = model.with_suffix(".part"), hashlib.sha256()
        with open(part, "wb") as f:
            await _download(url, "SD-Turbo", lambda chunk: (f.write(chunk), sha.update(chunk)))
        if sha.hexdigest() != want:
            part.unlink(missing_ok=True)
            return "checksum-mismatch"
        part.replace(model)
    return "sdcpp" if sd_program() else "no-program-in-zip"


CHECKERS = {"php": _phpstan, "kotlin": _kotlinc, "csharp": _dotnet, "image": _sdcpp}


def install_checkers(kinds: list[str]) -> dict[str, str]:
    """For the installer (a module chosen there brings its checkers): {kind: status}. Never raises."""
    out = {}
    for k in kinds:
        try:
            out[k] = asyncio.run(CHECKERS[k]())
        except Exception as e:  # noqa: BLE001
            out[k] = f"error: {e}"
    return out


async def ensure() -> dict[str, str]:
    """Run once at start in the background; failures only leave a note (the tool stays unavailable)."""
    setup_paths()
    try:
        STATUS["ffmpeg"] = await asyncio.to_thread(_ffmpeg)
    except Exception as e:  # noqa: BLE001
        STATUS["ffmpeg"] = f"error: {e}"
    try:
        STATUS["composer"] = await _composer()
    except Exception as e:  # noqa: BLE001
        STATUS["composer"] = f"error: {e}"
    try:
        STATUS["phpstan"] = await _phpstan()
    except Exception as e:  # noqa: BLE001
        STATUS["phpstan"] = f"error: {e}"
    if (DATA_DIR / "mobile" / "paths.json").is_file():  # the mobile module is installed: its Kotlin checker too
        try:
            STATUS["kotlinc"] = await _kotlinc()
        except Exception as e:  # noqa: BLE001
            STATUS["kotlinc"] = f"error: {e}"
    try:  # AIQ_ANDROID_HOME, AIQ_JAVA_HOME, AIQ_NODE...: the user's environment follows what is installed now
        from . import tool_homes
        STATUS["paths"] = f"{len(await asyncio.to_thread(tool_homes.publish))} AIQ_*"
    except Exception as e:  # noqa: BLE001
        STATUS["paths"] = f"error: {e}"
    log.info("toolchain: %s", STATUS)
    return STATUS
