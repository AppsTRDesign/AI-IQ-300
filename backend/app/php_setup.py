"""The Windows PHP's bundled extensions, switched on (standard library only: the installer uses it before the venv).

The winget / zip build of PHP ships openssl, curl, zip, intl, gd ... as DLLs in ext/ but loads few of them: with no
php.ini almost none, with the php.ini-development copy only the ones uncommented there (this computer: mbstring,
pdo_mysql, pdo_sqlite, sqlite3). Composer then cannot download anything and a task's `php -r "mb_strlen(..)"` or
`curl_init()` fails. The user's own php.ini is never changed: the missing extensions go into an extra .ini in the app's
data folder that PHP reads after its own (PHP_INI_SCAN_DIR); a PHP without any php.ini gets a whole php.ini there
(PHPRC). Each extension is tried on its own first, so one DLL that cannot load (a missing system library) never stops
PHP from starting."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

# The usual set for web work (Composer, Laravel, WordPress, tests). exif needs mbstring, so it comes after it.
PHP_EXTS = ("openssl", "curl", "mbstring", "zip", "fileinfo", "intl", "gd", "sodium", "pdo_sqlite", "sqlite3",
            "pdo_mysql", "mysqli", "pdo_pgsql", "exif", "sockets", "bz2", "gettext", "bcmath", "xsl")
INI_NAME = "aiiq-extensions.ini"


def _run(args: list[str], env: dict) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=20, env=env, encoding="utf-8",
                           errors="replace")
        return r.stdout + "\n" + r.stderr
    except (OSError, subprocess.SubprocessError):
        return ""


def _modules(out: str) -> set[str]:
    return {ln.strip().lower() for ln in out.split("[Zend Modules]")[0].splitlines()
            if ln.strip() and not ln.startswith("[")}


def ensure_extensions(php: str, bin_dir: Path) -> tuple[str, dict[str, str]]:
    """(status, environment variables to set for every php the app and its agents run)."""
    env = {k: v for k, v in os.environ.items() if k not in ("PHPRC", "PHP_INI_SCAN_DIR")}  # PHP's own config
    ini_out = _run([php, "--ini"], env)
    if not ini_out.strip():
        return "php-error", {}
    ext = Path(php).resolve().parent / "ext"
    if not ext.is_dir():
        return "no-ext-dir", {}
    loaded = _modules(_run([php, "-m"], env))
    bundled = [e for e in PHP_EXTS if (ext / f"php_{e}.dll").exists() or (ext / f"{e}.so").exists()]
    missing = [e for e in bundled if e not in loaded]
    own_ini = ("Loaded Configuration File:" in ini_out
               and "(none)" not in ini_out.split("Loaded Configuration File:")[1].splitlines()[0])
    good = []
    for e in missing:  # one at a time: a DLL that does not load is left out, the others still work
        dll = ext / f"php_{e}.dll"
        spec = str(dll) if dll.exists() else e
        pre = [f"-dextension={str(ext / f'php_{g}.dll') if (ext / f'php_{g}.dll').exists() else g}" for g in good]
        out = _run([php, f"-dextension_dir={ext}", *pre, f"-dextension={spec}", "-m"], env)
        if e in _modules(out) and "Unable to load" not in out:
            good.append(e)
    if own_ini:
        stale = Path(bin_dir) / "php.ini"  # ours from a PHP that had no php.ini: PHPRC would hide the user's one
        if stale.exists() and stale.read_text(encoding="utf-8", errors="replace").startswith("; written by AI IQ 300"):
            stale.unlink()
            os.environ.pop("PHPRC", None)
        scan = Path(bin_dir) / "php.d"
        ini = scan / INI_NAME
        if not good:
            if ini.exists():  # an earlier list is still read: keep it in use
                return "own-ini", {"PHP_INI_SCAN_DIR": _scan_value(scan)}
            return "own-ini", {}
        scan.mkdir(parents=True, exist_ok=True)
        ini.write_text("; written by AI IQ 300 (php_setup.py): extensions bundled with this PHP that its own "
                       "php.ini leaves off\n" + "".join(f'extension="{ext / f"php_{e}.dll"}"\n'
                                                       if (ext / f"php_{e}.dll").exists() else f"extension={e}\n"
                                                       for e in good), encoding="utf-8")
        return f"own-ini+{len(good)}", {"PHP_INI_SCAN_DIR": _scan_value(scan)}
    ini = Path(bin_dir) / "php.ini"
    Path(bin_dir).mkdir(parents=True, exist_ok=True)
    have = [e for e in PHP_EXTS if e in loaded or e in good]
    ini.write_text(f'; written by AI IQ 300 (php_setup.py): extensions of {php}\nextension_dir = "{ext}"\n'
                   + "".join(f"extension={e}\n" for e in have if e in good) + "memory_limit = 1G\n", encoding="utf-8")
    return f"ini:{len(have)}", {"PHPRC": str(bin_dir)}


def _scan_value(scan: Path) -> str:
    """PHP_INI_SCAN_DIR with ours added; a folder the user set stays first."""
    cur = [p for p in os.environ.get("PHP_INI_SCAN_DIR", "").split(os.pathsep) if p and Path(p) != scan]
    return os.pathsep.join([*cur, str(scan)])
