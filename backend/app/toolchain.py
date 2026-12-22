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


async def _phpstan() -> str:
    if not shutil.which("php"):
        return "no-php"
    phar = BIN / "phpstan.phar"
    if phar.is_file():
        return "phpstan.phar"
    version, want = PHPSTAN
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


async def _kotlinc() -> str:
    from .tools.mobile import java_home
    home = BIN / "kotlinc"
    if (home / "lib" / "kotlin-compiler.jar").is_file():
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


CHECKERS = {"php": _phpstan, "kotlin": _kotlinc}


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
    log.info("toolchain: %s", STATUS)
    return STATUS
