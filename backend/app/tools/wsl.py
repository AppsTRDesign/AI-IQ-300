"""PHP / MySQL test server in WSL2 (Windows): Ubuntu + Apache + PHP + MySQL + phpMyAdmin + Composer.

The installer (install.bat > installer.py > backend/wsl_setup.py) and the model's wsl_env tool share this module:
status() says what is there, setup() installs only what is missing (WSL itself, an Ubuntu distro, the packages),
site() serves a project folder on its own port, run() runs a bash command, sql()/db() talk to MySQL, test()
lints, runs PHPUnit and requests the page. Every command goes into the distro as root through stdin
(`wsl -d <distro> -u root -- bash -s`), so no quoting reaches the Windows command line and no password is asked.
The default WSL distro is never assumed (Docker Desktop makes its own distro the default)."""
from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
import shutil
import sys
import time
from pathlib import Path

from ..config import DATA_DIR

STATE_FILE = DATA_DIR / "wsl_env.json"
PORT = int(os.environ.get("AIIQ_WSL_PORT") or 8088)  # Apache's own page and phpMyAdmin
SITE_PORTS = range(8090, 8190)  # one port per served project
DISTRO = "Ubuntu-24.04"  # installed when no Ubuntu distro is there
PACKAGES = ["apache2", "libapache2-mod-php", "php", "php-cli", "php-mysql", "php-mbstring", "php-xml", "php-curl",
            "php-zip", "php-gd", "php-intl", "php-sqlite3", "php-bcmath", "mysql-server", "phpmyadmin", "composer",
            "unzip", "curl", "git", "rsync"]
RULES = (
    "PHP/MySQL work goes to this WSL server, not to a PHP on Windows. Order: wsl_env action=status -> if ready is "
    "false: action=setup (installs once, 5-20 min; WSL itself may need a restart of Windows, then say so and stop) -> "
    "action=site path=<project folder> (serves it with Apache + PHP; Laravel/Symfony 'public' is found by itself; "
    "copy=true copies it inside Linux: faster and writable, run site again after changes) -> open the returned url with "
    "the browser tools -> action=test path=<folder> (php -l on every file, PHPUnit when the project has it, the page "
    "requested and PHP errors in it and in the Apache log reported). Databases: action=db name=shop creates one and "
    "returns host/port/user/password for the project's config; action=sql db=shop with the SQL as body, or path=dump.sql "
    "to import. phpMyAdmin: the phpmyadmin url with the same user. Any other Linux command (composer install, php "
    "artisan migrate, npm, apt): action=run cwd=<folder> with the command as body. Windows paths (E:\\x) are /mnt/e/x "
    "inside Linux (either form works for path= and cwd=). The run tool (shell=bash) is Git Bash on Windows, where php, "
    "mysql and composer do not exist: Linux commands go through wsl_env action=run. The app keeps WSL running while "
    "sites are served; a refused connection to a site port wakes it again. A page that fails: action=logs name=<site> "
    "(its own Apache / PHP error log) and action=test. Restart Apache / MySQL yourself (action=stop then action=start, "
    "or action=run with 'service apache2 restart'); never ask the user to run a command you can run. Use this instead of 'php -S' or XAMPP on Windows; 'php -S' only when WSL cannot be set up "
    "(no WSL and the user did not restart, or setup failed).")


class WslError(Exception):
    pass


class NeedsRestart(WslError):
    """WSL was switched on; Windows must restart before a distro can run."""


def windows() -> bool:
    return sys.platform == "win32"


def wsl_exe() -> str | None:
    if not windows():
        return None
    found = shutil.which("wsl")
    sysdir = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "wsl.exe"
    return found or (str(sysdir) if sysdir.exists() else None)


def _decode(b: bytes) -> str:
    """wsl.exe's own messages are UTF-16 (unless WSL_UTF8=1 is honoured); Linux output is UTF-8."""
    if b.count(b"\x00") > len(b) // 4:
        return b.decode("utf-16-le", "replace").replace("\x00", "")
    return b.decode("utf-8", "replace")


def load() -> dict:
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(st: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")


def _inside(path: str | Path | None, root: str | Path | None) -> bool:
    """`path` is `root` or a folder under it (Windows paths; case and slashes ignored)."""
    if not path or not root:
        return False
    try:
        p, r = Path(str(path)).resolve(), Path(str(root)).resolve()
    except OSError:
        return False
    return p == r or r in p.parents


def mine(site: dict, owner: str = "", root: str | Path | None = None) -> bool:
    """A site record belongs to the chat (or project) `owner`. The state file is shared by every chat: the sites of
    one chat were listed by wsl_env status in another, and that chat then worked on the other chat's folder (user
    report 2026-12-08). A record from before owners were kept belongs to the chat whose folder holds it. No owner
    asked (the installer, the Servers panel): every site."""
    if not owner:
        return True
    if site.get("owner"):
        return site["owner"] == owner
    return _inside(site.get("windows_path"), root)


def sites_for(owner: str = "", root: str | Path | None = None, st: dict | None = None) -> dict:
    """The sites one chat may see and act on (see mine)."""
    return {n: s for n, s in ((st if st is not None else load()).get("sites") or {}).items() if mine(s, owner, root)}


def own_site(name: str, owner: str = "", root: str | Path | None = None) -> None:
    """A site named by the model must be one of this chat's: unsite / test / logs never reach another chat's site."""
    if not name or not owner:
        return
    visible = sites_for(owner, root)
    if name not in visible:
        raise WslError(f"no site named {name} in this chat" + (f"; this chat's sites: {', '.join(sorted(visible))}"
                                                                 if visible else "; serve the project with action=site"))


def to_linux(path: str | Path) -> str:
    """E:\\Claude\\x -> /mnt/e/Claude/x; a Linux path stays as it is."""
    s = str(path).replace("\\", "/")
    if m := re.match(r"^([A-Za-z]):/?(.*)$", s):
        return f"/mnt/{m.group(1).lower()}/{m.group(2)}".rstrip("/") or "/"
    return s


def _q(s: str) -> str:
    """A bash single-quoted word."""
    return "'" + str(s).replace("'", "'\"'\"'") + "'"


async def _exec(argv: list[str], stdin: bytes | None = None, timeout: float = 600, on_line=None) -> tuple[int, str]:
    env = {**os.environ, "WSL_UTF8": "1"}
    try:
        p = await asyncio.create_subprocess_exec(*argv, env=env, stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,
                                                 stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    except OSError as e:
        return 127, str(e)
    if stdin is not None:
        p.stdin.write(stdin)
        await p.stdin.drain()
        p.stdin.close()
    tail: list[str] = []
    buf = b""

    async def pump() -> None:
        nonlocal buf
        while chunk := await p.stdout.read(4096):
            buf += chunk
            text = _decode(buf)
            if "\n" not in text and "\r" not in text:
                continue
            *parts, rest = re.split(r"[\r\n]", text)
            buf = rest.encode("utf-8")
            for part in parts:
                if part.strip():
                    tail.append(part)
                    del tail[:-400]
                    if on_line:
                        on_line(part.strip())
        if buf.strip():
            tail.append(_decode(buf))
    try:
        await asyncio.wait_for(asyncio.gather(pump(), p.wait()), timeout)
    except asyncio.TimeoutError:
        p.kill()
        return -1, "\n".join(tail[-80:]) + f"\n(timed out after {int(timeout)} s)"
    return p.returncode or 0, "\n".join(tail)


async def distros() -> list[dict]:
    exe = wsl_exe()
    if not exe:
        return []
    code, out = await _exec([exe, "-l", "-v"], timeout=60)
    if code != 0:
        return []
    rows = []
    for line in out.splitlines()[1:]:
        m = re.match(r"^\s*(\*?)\s*(\S+)\s+(.+?)\s+(\d)\s*$", line)
        if m:
            rows.append({"name": m.group(2), "state": m.group(3), "version": int(m.group(4)), "default": bool(m.group(1))})
    return rows


def pick(rows: list[dict]) -> str | None:
    """The saved distro, else an Ubuntu on WSL 2 (newest first)."""
    names = {r["name"]: r for r in rows}
    saved = load().get("distro")
    if saved in names:
        return saved
    ubuntus = sorted((r for r in rows if r["name"].lower().startswith("ubuntu") and r["version"] == 2),
                     key=lambda r: r["name"], reverse=True)
    return ubuntus[0]["name"] if ubuntus else None


async def sh(script: str, distro: str | None = None, timeout: float = 600, on_line=None) -> tuple[int, str]:
    """Runs a bash script as root in the distro (through stdin: no Windows quoting)."""
    exe = wsl_exe()
    if not exe:
        raise WslError("WSL is only available on Windows")
    distro = distro or pick(await distros())
    if not distro:
        raise WslError("no Ubuntu distro in WSL yet: call wsl_env action=setup")
    body = ("export DEBIAN_FRONTEND=noninteractive COMPOSER_ALLOW_SUPERUSER=1 LC_ALL=C.UTF-8\n" + script + "\n")
    return await _exec([exe, "-d", distro, "-u", "root", "--", "bash", "-s"], body.encode("utf-8"), timeout, on_line)


PROBE = r"""
echo "php=$(php -r 'echo PHP_VERSION;' 2>/dev/null)"
echo "mysql=$(mysql --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
echo "apache=$(apache2 -v 2>/dev/null | grep -oE 'Apache/[0-9.]+' | cut -d/ -f2)"
echo "phpmyadmin=$([ -f /usr/share/phpmyadmin/index.php ] && echo yes)"
echo "composer=$(composer --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
echo "apache_on=$(pgrep -x apache2 >/dev/null && echo yes)"
echo "mysql_on=$(pgrep -x 'mysqld|mariadbd' >/dev/null && echo yes)"
echo "db_engine=$(mysql --version 2>/dev/null | grep -qi mariadb && echo MariaDB || (command -v mysql >/dev/null && echo MySQL))"
echo "os=$(. /etc/os-release 2>/dev/null; echo $PRETTY_NAME)"
"""


def _kv(out: str) -> dict:
    return {k: v.strip() for k, _, v in (ln.partition("=") for ln in out.splitlines()) if k and _}


def urls(st: dict | None = None) -> dict:
    return {"url": f"http://localhost:{PORT}/", "phpmyadmin": f"http://localhost:{PORT}/phpmyadmin/"}


async def status(owner: str = "", root: str | Path | None = None) -> dict:
    """The server's state. With `owner` (a chat asking) only that chat's sites are listed: the install itself (WSL,
    packages, the database user) is the machine's, the served project folders are each chat's own."""
    out = {"platform": sys.platform, "windows": windows(), "port": PORT, **urls()}
    if not windows():
        return {**out, "ready": False, "note": "WSL is a Windows feature; on Linux/macOS install PHP and MySQL with "
                                               "the system package manager through the run tool."}
    exe = wsl_exe()
    rows = await distros() if exe else []
    distro = pick(rows)
    st = load()
    out.update({"wsl": bool(exe), "distros": rows, "distro": distro})
    if not distro:
        return {**out, "ready": False, "missing": ["wsl"] if not exe else ["ubuntu"], "rules": RULES}
    if st.get("sites") and st.get("db_password"):
        keep_alive(distro)  # served sites stay reachable after this probe started the distro
    code, txt = await sh(PROBE, distro, timeout=120)
    info = _kv(txt) if code == 0 else {}
    stack = {k: info.get(k) or None for k in ("php", "mysql", "apache", "phpmyadmin", "composer")}
    missing = [k for k, v in stack.items() if not v]
    stack["db_engine"] = info.get("db_engine") or None
    out.update({"os": info.get("os"), "stack": stack, "services": {"apache": info.get("apache_on") == "yes",
                                                                  "mysql": info.get("mysql_on") == "yes"},
                "missing": missing, "ready": not missing and bool(st.get("db_password")),
                "db": db_info(st), "sites": sites_for(owner, root, st), "rules": RULES})
    if code != 0:
        out["error"] = txt[-400:]
    return out


def db_info(st: dict | None = None) -> dict:
    st = st or load()
    return {"host": "127.0.0.1", "port": 3306, "user": "aiiq", "password": st.get("db_password", ""),
            "note": "from Windows and from PHP inside WSL alike; root has socket login only (sql action uses it)"}


# --- setup ------------------------------------------------------------------------------------------------------
async def _install_wsl(note) -> None:
    """WSL itself (Windows feature + kernel): needs admin (a UAC prompt) and then a restart of Windows."""
    note("WSL is not installed: switching it on (Windows asks for administrator permission)")
    ps = ("$ErrorActionPreference='Stop'; try { $p = Start-Process -FilePath wsl.exe -ArgumentList '--install','--no-distribution' -Verb RunAs -Wait "
          "-PassThru; exit $p.ExitCode } catch { Write-Output $_.Exception.Message; exit 1 }")
    code, out = await _exec(["powershell", "-NoProfile", "-Command", ps], timeout=1800, on_line=note)
    if code not in (0, 3010):
        raise WslError(f"WSL could not be switched on (code {code}). {out[-600:]}")
    raise NeedsRestart("WSL was switched on. Restart Windows, then run the setup again (install.bat or wsl_env action=setup).")


async def _install_distro(meter, note) -> str:
    exe = wsl_exe()
    note(f"installing {DISTRO} (about 400 MB download)")

    def line(s: str) -> None:
        if m := re.search(r"(\d{1,3}(?:\.\d)?)\s*%", s):
            meter(0.05 + 0.15 * min(100.0, float(m.group(1))) / 100, f"{DISTRO} · {m.group(1)}%")
        else:
            note(s)
    code, out = await _exec([exe, "--install", "-d", DISTRO, "--no-launch", "--web-download"], timeout=3600, on_line=line)
    if code != 0 and "already" not in out.lower():
        raise WslError(f"{DISTRO} could not be installed: {out[-300:]}")
    # the first start registers the distro; as root no Linux user is asked for
    code, out = await _exec([exe, "-d", DISTRO, "-u", "root", "--", "true"], timeout=600)
    if code != 0:
        raise WslError(f"{DISTRO} does not start: {out[-300:]}")
    return DISTRO


# MariaDB already in the distro is used as it is: installing mysql-server next to it would remove it (and its data)
DB_START = "service mariadb start >/dev/null 2>&1 || service mysql start >/dev/null 2>&1 || service mysql restart >/dev/null 2>&1"
HAS_DB = ("for p in mariadb-server mysql-server; do dpkg-query -W -f='${Status}' $p 2>/dev/null | grep -q 'install ok installed' "
          "&& echo HAVE=$p; done; true")


PRESEED = """
echo 'phpmyadmin phpmyadmin/dbconfig-install boolean false' | debconf-set-selections
echo 'phpmyadmin phpmyadmin/reconfigure-webserver multiselect apache2' | debconf-set-selections
"""


def configure_script(password: str) -> str:
    """Apache on PORT (mod_rewrite, .htaccess), MySQL user aiiq, services started. Run again it changes nothing."""
    return f"""
set -e
sed -i -E 's/^Listen 80$/Listen {PORT}/' /etc/apache2/ports.conf
grep -q '^Listen {PORT}$' /etc/apache2/ports.conf || echo 'Listen {PORT}' >> /etc/apache2/ports.conf
sed -i -E 's/<VirtualHost \\*:80>/<VirtualHost *:{PORT}>/' /etc/apache2/sites-available/000-default.conf
a2enmod rewrite headers >/dev/null
[ -f /etc/apache2/conf-available/phpmyadmin.conf ] || ln -sf /etc/phpmyadmin/apache.conf /etc/apache2/conf-available/phpmyadmin.conf
a2enconf phpmyadmin >/dev/null 2>&1 || true
echo 'ServerName localhost' > /etc/apache2/conf-available/aiiq-servername.conf
a2enconf aiiq-servername >/dev/null
{DB_START}
for i in $(seq 1 30); do mysqladmin ping >/dev/null 2>&1 && break; sleep 1; done
mysql <<'AIIQSQL'
CREATE USER IF NOT EXISTS 'aiiq'@'localhost' IDENTIFIED BY '{password}';
CREATE USER IF NOT EXISTS 'aiiq'@'%' IDENTIFIED BY '{password}';
ALTER USER 'aiiq'@'localhost' IDENTIFIED BY '{password}';
ALTER USER 'aiiq'@'%' IDENTIFIED BY '{password}';
GRANT ALL PRIVILEGES ON *.* TO 'aiiq'@'localhost' WITH GRANT OPTION;
GRANT ALL PRIVILEGES ON *.* TO 'aiiq'@'%' WITH GRANT OPTION;
FLUSH PRIVILEGES;
AIIQSQL
{pma_autologin_script(password)}
apache2ctl configtest
service apache2 restart >/dev/null 2>&1 || service apache2 start
echo CONFIGURED
"""


def pma_autologin_script(password: str) -> str:
    """phpMyAdmin signs in as the app's local user by itself (2026-12-16 user request: the App Factory's Database
    button met a login page and no one said the password). Only this computer's WSL test database; Debian's
    config.inc.php reads conf.d/*.php."""
    return f"""mkdir -p /etc/phpmyadmin/conf.d
cat > /etc/phpmyadmin/conf.d/aiiq-autologin.php <<'AIIQPMA'
<?php
// AI IQ 300: the local WSL test database opens without a login page (user aiiq)
$cfg['Servers'][1]['auth_type'] = 'config';
$cfg['Servers'][1]['host'] = 'localhost';
$cfg['Servers'][1]['user'] = 'aiiq';
$cfg['Servers'][1]['password'] = '{password}';
AIIQPMA
chmod 644 /etc/phpmyadmin/conf.d/aiiq-autologin.php"""


async def ensure_pma_autologin() -> bool:
    """Writes the autologin file once into a WSL set up before it existed."""
    st = load()
    if st.get("pma_auto"):
        return True
    if not st.get("installed") or not st.get("db_password"):
        return False
    distro = await ensure()
    code, out = await sh(pma_autologin_script(st["db_password"]) + " && echo PMA_OK", distro, timeout=60)
    if code == 0 and "PMA_OK" in out:
        st = load()
        st["pma_auto"] = True
        save(st)
        return True
    return False


async def setup(meter=None, progress=None) -> dict:
    """Installs what is missing. meter(frac, detail): live progress; progress(text): one line of what happens."""
    meter = meter or (lambda f, d: None)
    note = progress or (lambda s: None)
    if not windows():
        raise WslError("WSL is a Windows feature")
    meter(0.01, "checking WSL")
    rows = await distros()
    if not rows and not await _wsl_works():
        await _install_wsl(note)
    distro = pick(rows)
    if not distro:
        distro = await _install_distro(meter, note)
    st = load()
    st["distro"] = distro
    save(st)
    meter(0.2, f"{distro}: package check")
    check = HAS_DB.replace("mariadb-server mysql-server", "mariadb-server " + " ".join(PACKAGES))
    code, have = await sh(check, distro, timeout=120)
    if code:
        raise WslError(f"dpkg-query failed: {have[-400:]}")
    installed = set(re.findall(r"^HAVE=(\S+)", have, re.M))
    pkgs = [p for p in PACKAGES if p not in installed and not (p == "mysql-server" and "mariadb-server" in installed)]
    if pkgs:
        code, out = await sh("apt-get update -q", distro, timeout=1800, on_line=note)
        if code != 0:
            raise WslError(f"apt-get update failed: {out[-400:]}")
    if "HAVE=mariadb-server" in have:
        note("MariaDB is already installed: it is used, MySQL is not installed next to it")
    # how many packages the install brings: 'Unpacking' + 'Setting up' of each one are the progress
    code, sim = (await sh(PRESEED + "apt-get install -s -y " + " ".join(pkgs), distro, timeout=600)) if pkgs else (0, "")
    if code != 0:
        raise WslError(f"apt cannot plan the install: {sim[-400:]}")
    total = max(1, len(re.findall(r"^Inst ", sim, re.M)))
    done = [0]

    def apt_line(s: str) -> None:
        if s.startswith(("Unpacking ", "Setting up ")):
            done[0] += 1
            name = s.split()[2 if s.startswith("Setting") else 1].split(":")[0]
            meter(0.25 + 0.6 * min(1.0, done[0] / (2 * total)), f"apt · {name} · {done[0] // 2}/{total}")
        elif s.startswith("Get:"):
            note(s[:120])
    meter(0.25, f"{total} packages")
    if total > 1 or "Inst " in sim:
        code, out = await sh(PRESEED + "apt-get install -y -q -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold "
                             + " ".join(pkgs), distro, timeout=5400, on_line=apt_line)
        if code != 0:
            raise WslError(f"package install failed: {out[-600:]}")
    meter(0.88, "Apache, MySQL, phpMyAdmin settings")
    st["db_password"] = st.get("db_password") or secrets.token_urlsafe(12).replace("-", "x").replace("_", "y")
    save(st)
    code, out = await sh(configure_script(st["db_password"]), distro, timeout=600, on_line=note)
    if code != 0 or "CONFIGURED" not in out:
        raise WslError(f"configuration failed: {out[-600:]}")
    for name, site in (st.get("sites") or {}).items():  # sites served before keep working after a new setup
        try:
            await site_up(name, site, distro)
        except WslError:
            pass
    meter(0.95, "checking the pages")
    code, out = await sh(f"curl -s -o /dev/null -w '%{{http_code}}' http://localhost:{PORT}/phpmyadmin/", distro, timeout=60)
    meter(1.0, "ready")
    result = await status()
    result["phpmyadmin_http"] = out.strip()[-3:]
    st["installed"] = time.strftime("%Y-%m-%d %H:%M")
    save(st)
    return result


async def _wsl_works() -> bool:
    exe = wsl_exe()
    if not exe:
        return False
    code, out = await _exec([exe, "--status"], timeout=60)
    if code == 0:
        return True
    import winreg
    def exists(path):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path):
                return True
        except OSError:
            return False
    if "WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED" in out:
        if exists(r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending"):
            raise NeedsRestart("Windows restart pending. WSL setup skipped.")
        if not any(exists("SYSTEM\\CurrentControlSet\\Services\\" + s) for s in ("WslService", "LxssManager")):
            return False
    raise WslError(f"WSL status failed ({code}). No reinstall attempted. {out[:500]}")


async def ensure(distro: str | None = None) -> str:
    """The distro, with Apache and MySQL running (a stopped WSL VM starts here). Not set up: a clear error."""
    st = load()
    distro = distro or pick(await distros())
    if not distro or not st.get("db_password"):
        raise WslError("the PHP/MySQL server is not set up yet: call wsl_env action=setup (once, 5-20 min)")
    if st.pop("stopped", None):  # started again (by a task, a page or the user): the watch keeps it up again
        save(st)
    keep_alive(distro)
    await sh("pgrep -x 'mysqld|mariadbd' >/dev/null || { " + DB_START + "; }; "
             "pgrep -x apache2 >/dev/null || service apache2 start >/dev/null 2>&1; true", distro, timeout=120)
    return distro


# --- keeping the distro up ----------------------------------------------------------------------------------------
# WSL shuts a distro down a few seconds after its last wsl.exe client exits, Apache and MySQL with it: a site answered
# for a moment after "site", then every browser / curl / screenshot got "connection refused" and the model restarted
# it again and again (live, 2026-12-04). One idle client per distro keeps it running while the app runs. It reads
# stdin: when the app exits the pipe closes and the client ends by itself, so nothing is left behind.
_KEEP: dict[str, object] = {}


def keep_alive(distro: str) -> None:
    import subprocess
    exe = wsl_exe()
    if not exe or not distro:
        return
    p = _KEEP.get(distro)
    if p is not None and p.poll() is None:  # type: ignore[attr-defined]
        return
    try:
        _KEEP[distro] = subprocess.Popen(
            [exe, "-d", distro, "-u", "root", "--", "sh", "-c", "exec cat >/dev/null"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        pass


def release() -> None:
    """Lets WSL stop the distros again (services stopped, app shutting down)."""
    for p in list(_KEEP.values()):
        try:
            p.stdin.close()  # type: ignore[attr-defined]
            p.terminate()  # type: ignore[attr-defined]
        except (OSError, AttributeError):
            pass
    _KEEP.clear()


def site_ports() -> set[int]:
    """Ports that should answer: the server's own and every site not paused by the user."""
    return {int(s.get("port")) for s in (load().get("sites") or {}).values()
            if s.get("port") and not s.get("stopped")} | {PORT}


async def answers(port: int, timeout: float = 1.5) -> bool:
    """Something accepts connections on localhost:port (from Windows, the way a browser reaches the site)."""
    try:
        _, w = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), timeout)
        w.close()
        return True
    except (OSError, asyncio.TimeoutError):
        return False


async def watch(interval: float = 30.0) -> None:
    """Served sites stay up while the app runs, like a dev server: WSL stops its VM a few seconds after the last
    client exits, so every restart of the app (or of a test instance) took Apache and MySQL down with it and the
    page in the browser said "connection refused" until a task touched wsl_env again (live, 2026-12-04, twice).
    Every `interval` seconds: a site port that does not answer, or no keep-alive client, starts the distro and its
    services again. Stopped on purpose (Stop in the Servers list, action=stop): left stopped until started again."""
    if not windows():
        return
    await asyncio.sleep(3)
    while True:
        try:
            st = load()
            if st.get("sites") and st.get("db_password") and not st.get("stopped"):
                ports = sorted(site_ports())
                down = [p for p, ok in zip(ports, await asyncio.gather(*(answers(p) for p in ports))) if not ok]
                kept = any(p.poll() is None for p in _KEEP.values())  # type: ignore[attr-defined]
                if down or not kept:
                    distro = await ensure()
                    # A site whose Apache config went missing (removed elsewhere, a reset distro) is set up again
                    # from what the app recorded, instead of staying "connection refused" for good.
                    for name, s in (st.get("sites") or {}).items():
                        if s.get("port") in down and not s.get("stopped") and not await answers(int(s["port"]), 3):
                            try:
                                await site_up(name, s, distro)
                            except WslError:
                                pass
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - WSL missing / busy: tried again next round
            pass
        await asyncio.sleep(interval)


async def wake_for(url: str) -> bool:
    """A local URL on a port this server serves that refused the connection: WSL had stopped the distro. Starts it
    (Apache and MySQL come back with it) and waits until the port answers. False: not ours or not reachable."""
    m = re.match(r"^https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::(\d+))?", url or "", re.I)
    if not windows() or not m or int(m.group(1) or 80) not in site_ports():
        return False
    port = int(m.group(1) or 80)
    if await answers(port, 1.0):
        return True
    try:
        await ensure()
    except WslError:
        return False
    for _ in range(40):
        try:
            _, w = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), 2)
            w.close()
            return True
        except (OSError, asyncio.TimeoutError):
            await asyncio.sleep(0.5)
    return False


# --- sites ------------------------------------------------------------------------------------------------------
def _site_name(path: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", Path(str(path).rstrip("\\/")).name.lower()).strip("-")
    return base[:40] or "site"


def _free_port(st: dict, name: str, taken: set | None = None) -> int:
    used = {s.get("port") for n, s in (st.get("sites") or {}).items() if n != name} | set(taken or ())
    own = (st.get("sites") or {}).get(name, {}).get("port")
    if own and own not in used:
        return own
    return next(p for p in SITE_PORTS if p not in used)


async def _apache_ports(distro: str, name: str) -> set[int]:
    """Ports Apache already listens on by any config but this site's own. Another AI IQ 300 (a second copy, a test
    instance) or a hand-made vhost has sites this state file does not know: a second 'Listen 8090' made Apache refuse
    every config ("Cannot define multiple Listeners on the same IP:port", live 2026-12-05)."""
    own = f"/etc/apache2/sites-available/aiiq-{name}.conf"
    script = ("for f in /etc/apache2/ports.conf /etc/apache2/sites-available/*.conf /etc/apache2/sites-enabled/*.conf; "
              f"do [ -f \"$f\" ] || continue; [ \"$(readlink -f \"$f\")\" = {_q(own)} ] && continue; "
              "grep -hoE '^[[:space:]]*Listen[[:space:]]+[0-9.:]*[0-9]+' \"$f\"; done 2>/dev/null; true")
    try:
        _, out = await sh(script, distro, timeout=30)
    except WslError:
        return set()
    return {int(m) for m in re.findall(r"(\d+)\s*$", out, re.M) if m.isdigit()}


def _vhost(name: str, port: int, root: str) -> str:
    return f"""Listen {port}
<VirtualHost *:{port}>
    ServerName localhost
    DocumentRoot "{root}"
    <Directory "{root}">
        Options Indexes FollowSymLinks
        AllowOverride All
        Require all granted
        DirectoryIndex index.php index.html
    </Directory>
    ErrorLog ${{APACHE_LOG_DIR}}/aiiq-{name}-error.log
    CustomLog ${{APACHE_LOG_DIR}}/aiiq-{name}-access.log combined
</VirtualHost>
"""


async def site_up(name: str, site: dict, distro: str) -> tuple[int, str]:
    src, port, copy = site["src"], site["port"], site.get("copy")
    root = f"/var/www/aiiq/{name}" if copy else src
    script = "set -e\n"
    if copy:  # inside Linux: fast, and the site can write (uploads, cache); vendor / node_modules come along
        script += (f"mkdir -p {_q(root)}\nrsync -a --delete --exclude .git {_q(src.rstrip('/') + '/')} {_q(root + '/')}\n"
                   f"chown -R www-data:www-data {_q(root)}\n")
    script += (f"DOC={_q(root)}\nif [ -f \"$DOC/public/index.php\" ] && [ ! -f \"$DOC/index.php\" ]; then DOC=\"$DOC/public\"; fi\n"
               f"echo \"DOCROOT=$DOC\"\n")
    vhost = _vhost(name, port, "__DOC__")
    script += (f"cat > /etc/apache2/sites-available/aiiq-{name}.conf <<'AIIQCONF'\n{vhost}AIIQCONF\n"
               f"sed -i \"s#__DOC__#$DOC#g\" /etc/apache2/sites-available/aiiq-{name}.conf\n"
               f"a2ensite aiiq-{name} >/dev/null\napache2ctl configtest\n"
               "if pgrep -x apache2 >/dev/null; then service apache2 reload >/dev/null; else service apache2 start >/dev/null; fi\n"
               f"sleep 1\necho \"HTTP=$(curl -s -o /dev/null -w '%{{http_code}}' http://localhost:{port}/)\"\n")
    return await sh(script, distro, timeout=900)


def _changed(name: str, what: str) -> None:
    """The Servers list in the Environment panel refreshes at once (a site served, paused, started or removed)."""
    try:
        from ..events import bus
        bus.publish("servers", "changed", {"site": name, "action": what})
    except Exception:  # noqa: BLE001
        pass


async def sync_copy(url: str = "", name: str = "") -> str:
    """A site served as a copy (copy=true) gets the project folder's current files before its page is opened or
    tested. The model edited the Windows files and then copied them over by hand with cp, ten times, failing for every
    new folder (Nemotron 3 Ultra 550B, live 2026-12-04); the page showed old code in between. Returns the site name
    when it synced, "" otherwise (not a copy site, not ours)."""
    if not windows():
        return ""
    sites = load().get("sites") or {}
    if not name and (m := re.match(r"^https?://(?:localhost|127\.0\.0\.1|\[::1\]):(\d+)", url or "", re.I)):
        name = next((n for n, s in sites.items() if int(s.get("port") or 0) == int(m.group(1))), "")
    s = sites.get(name) if name else None
    if not s or not s.get("copy") or not s.get("src"):
        return ""
    root = f"/var/www/aiiq/{name}"
    try:
        distro = await ensure()
        code, _ = await sh(f"mkdir -p {_q(root)} && rsync -a --delete --exclude .git {_q(s['src'].rstrip('/') + '/')} "
                           f"{_q(root + '/')} && chown -R www-data:www-data {_q(root)}", distro, timeout=300)
    except WslError:
        return ""
    return name if code == 0 else ""


def _unique_name(st: dict, name: str, src: str, owner: str) -> str:
    """The site name for this chat: its own site of the same folder keeps its name; a name another chat's site has
    gets a number (two chats with a 'shop' folder overwrote each other's record and Apache config)."""
    sites = st.get("sites") or {}
    for n, s in sites.items():
        if s.get("src") == src and (not owner or s.get("owner", owner) == owner):
            return n
    base, i = name, 2
    while name in sites and owner and sites[name].get("owner") != owner:  # another chat's (or an older, unowned one)
        name, i = f"{base}-{i}"[:48], i + 1
    return name


async def site(path: str, copy: bool = False, name: str | None = None, owner: str = "") -> dict:
    distro = await ensure()
    st = load()
    name = re.sub(r"[^a-z0-9-]+", "-", (name or _site_name(path)).lower()).strip("-") or "site"
    src = to_linux(path)
    name = _unique_name(st, name, src, owner)
    taken = await _apache_ports(distro, name)
    own = (st.get("sites") or {}).get(name, {}).get("port")
    port = _free_port(st, name, taken)
    for _ in range(20):  # a port some other program (or another app's site) already answers on is skipped too
        if port == own or not await answers(port, 0.4):
            break
        taken.add(port)
        port = _free_port(st, name, taken)
    entry = {"src": src, "port": port, "copy": bool(copy), "windows_path": str(path),
             **({"owner": owner} if owner else {})}
    code, out = await site_up(name, entry, distro)
    if code != 0:
        raise WslError(f"the site could not be served: {out[-600:]}")
    info = _kv(out)
    entry.update({"docroot": info.get("DOCROOT"), "url": f"http://localhost:{port}/"})
    st.setdefault("sites", {})[name] = entry
    save(st)
    _changed(name, "site")
    return {**entry, "name": name, "http": info.get("HTTP"), "db": db_info(st),
            "error_log": f"/var/log/apache2/aiiq-{name}-error.log (read it with wsl_env action=logs name={name})",
            "note": ("copy=true: the copy is refreshed from the project folder by itself before every browser visit and "
                     "test - edit the project's files, never the copy under /var/www/aiiq (no cp needed)")
                    if copy else "files are served from the project folder live"}


async def site_stop(name: str) -> dict:
    """Pause a site (Stop in the Servers list): Apache stops serving it, its record, port, files and database stay,
    and Start serves it again. Removing it for good (site_down) took the user's own site off Apache and another
    site was given its port (live 2026-12-05)."""
    st = load()
    s = (st.get("sites") or {}).get(name)
    if not s:
        raise WslError(f"no site named {name}")
    distro = await ensure()
    await sh(f"a2dissite aiiq-{name} >/dev/null 2>&1; service apache2 reload >/dev/null 2>&1; true", distro)
    s["stopped"] = True
    save(st)
    _changed(name, "stop")
    return {"stopped": name}


async def site_start(name: str) -> dict:
    st = load()
    s = (st.get("sites") or {}).get(name)
    if not s:
        raise WslError(f"no site named {name}")
    distro = await ensure()
    s.pop("stopped", None)
    code, out = await site_up(name, s, distro)
    if code != 0:
        raise WslError(f"the site could not be served: {out[-400:]}")
    save(st)
    _changed(name, "start")
    return {"started": name, "url": s.get("url") or f"http://localhost:{s['port']}/"}


async def site_down(name: str) -> dict:
    distro = await ensure()
    st = load()
    code, out = await sh(f"a2dissite aiiq-{name} >/dev/null 2>&1; rm -f /etc/apache2/sites-available/aiiq-{name}.conf; "
                         f"rm -rf /var/www/aiiq/{_q(name)}; service apache2 reload >/dev/null 2>&1; true", distro)
    (st.get("sites") or {}).pop(name, None)
    save(st)
    _changed(name, "removed")
    return {"removed": name}


def _forget(name: str) -> None:
    st = load()
    if (st.get("sites") or {}).pop(name, None) is not None:
        save(st)
        _changed(name, "removed")


def orphans(alive: set[str]) -> list[str]:
    """Sites whose chat or project no longer exists (owner "p:<project>" / "s:<chat>" not in `alive`). They stayed
    under Servers after the chat history was deleted (user report 2026-12-17: "görevden kalan sunucular silinmiyor").
    A record without an owner (made by hand, or before 2026-12-08) is left alone: a copied site keeps serving even when
    its source folder is gone, and the user stops it from Servers."""
    return [n for n, s in (load().get("sites") or {}).items()
            if (own := s.get("owner") or "")[:2] in ("p:", "s:") and own not in alive]


async def release_sites(names: list[str]) -> None:
    """Take sites off Apache for good (their chat / project was deleted). Files in the project folder and the database
    stay. Without a working WSL the record alone goes, so the list never keeps a dead entry."""
    for n in names:
        try:
            await site_down(n)
        except Exception:  # noqa: BLE001 - WSL missing, stopped for good, or a vhost already gone
            _forget(n)


# --- commands, database, tests ----------------------------------------------------------------------------------
async def run(command: str, cwd: str | None = None, timeout: float = 900, on_line=None) -> tuple[int, str]:
    distro = await ensure()
    prefix = f"cd {_q(to_linux(cwd))} || exit 1\n" if cwd else ""
    return await sh(prefix + command, distro, timeout=timeout, on_line=on_line)


def _ident(name: str) -> str:
    name = str(name or "").strip().strip("`'\"")
    if not name:
        # The model sent the name in another shape (a JSON body): "letters, digits and _ only" for "gorev" sent it
        # through four renames before it gave up on the tool (live).
        raise WslError("no database name received: give it as the name argument, e.g. wsl_env action=db name=shop")
    if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", name):
        raise WslError(f"database name {name[:80]!r}: letters, digits and _ only (1-64 characters)")
    return name


async def db(name: str) -> dict:
    distro = await ensure()
    name = _ident(name)
    code, out = await sh(f"mysql -e 'CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'",
                         distro, timeout=120)
    if code != 0:
        raise WslError(out[-400:])
    info = db_info()
    return {**info, "database": name,
            "dsn": f"mysql:host={info['host']};port={info['port']};dbname={name};charset=utf8mb4"}


async def sql(statements: str = "", db_name: str = "", path: str = "") -> tuple[int, str]:
    distro = await ensure()
    target = _ident(db_name) if db_name else ""  # checked name, no quotes: backticks would be bash command substitution
    if path:
        return await sh(f"mysql --default-character-set=utf8mb4 {target} < {_q(to_linux(path))} && echo IMPORTED", distro, timeout=1800)
    if "AIIQSQL" in statements:
        raise WslError("the SQL may not contain the word AIIQSQL")
    run_sql = f"mysql --default-character-set=utf8mb4 --table {target} <<'AIIQSQL'\n{statements}\nAIIQSQL"
    code, out = await sh(run_sql, distro, timeout=600)
    if code and target and "Unknown database" in out:
        # The database was never created (the model's create step had failed): create it and run the SQL again,
        # instead of "ERROR 1049 Unknown database" and another round of guessing (Nemotron 3.5 30B, live).
        await db(target)
        code, out = await sh(run_sql, distro, timeout=600)
        out = f"(database {target} did not exist: created it first)\n{out}"
    return code, out


TEST = r"""
cd {src} || exit 1
n=0; bad=0
while IFS= read -r -d '' f; do
  n=$((n+1)); r=$(php -l "$f" 2>&1) || {{ bad=$((bad+1)); echo "LINT $r"; }}
done < <(find . -name '*.php' -not -path './vendor/*' -not -path './node_modules/*' -not -path './.git/*' -print0 | head -z -n 3000)
echo "LINTED=$n FAILED=$bad"
if [ -x vendor/bin/phpunit ]; then echo "PHPUNIT"; timeout 600 php vendor/bin/phpunit --colors=never 2>&1 | tail -n 40;
elif [ -x vendor/bin/pest ]; then echo "PEST"; timeout 600 php vendor/bin/pest --colors=never 2>&1 | tail -n 40; fi
"""


async def test(path: str = "", url: str = "", name: str = "", owner: str = "", root: str | Path | None = None) -> dict:
    distro = await ensure()
    st = load()
    sites = sites_for(owner, root, st)  # a chat tests its own sites only
    if not name and path:
        src = to_linux(path)
        name = next((n for n, s in sites.items() if s.get("src") == src), "")
    s = sites.get(name) if name else None
    if s and s.get("copy"):
        await sync_copy(name=name)
    elif url and not s:
        await sync_copy(url=url)
    out: dict = {}
    if path or s:
        code, txt = await sh(TEST.format(src=_q((s or {}).get("src") or to_linux(path))), distro, timeout=1200)
        m = re.search(r"LINTED=(\d+) FAILED=(\d+)", txt)
        out["lint"] = {"files": int(m.group(1)), "failed": int(m.group(2))} if m else {"error": txt[-300:]}
        out["lint_errors"] = [ln[5:] for ln in txt.splitlines() if ln.startswith("LINT ")][:20]
        if "PHPUNIT" in txt or "PEST" in txt:
            out["unit_tests"] = txt.split("PHPUNIT" if "PHPUNIT" in txt else "PEST", 1)[1].strip()[-2500:]
    url = url or (s or {}).get("url") or ""
    if url:
        local = re.sub(r"^https?://(localhost|127\.0\.0\.1)", "http://localhost", url)
        code, txt = await sh(f"curl -s -L -m 60 -o /tmp/aiiq_page.html -w '%{{http_code}} %{{time_total}}' {_q(local)}; echo; "
                             "grep -oE '(Fatal error|Parse error|Warning|Notice|Deprecated|Uncaught [A-Za-z]+)[^<]{0,200}' /tmp/aiiq_page.html | head -n 10",
                             distro, timeout=120)
        first, *rest = (txt.strip().splitlines() or [""])
        parts = first.split()
        out["page"] = {"url": url, "status": parts[0] if parts else "", "seconds": parts[1] if len(parts) > 1 else "",
                       "php_errors": rest}
    if name:
        code, txt = await sh(f"tail -n 25 /var/log/apache2/aiiq-{name}-error.log 2>/dev/null", distro, timeout=60)
        out["apache_errors"] = [ln for ln in txt.splitlines() if ln.strip()][-15:]
    # a lint that could not run at all ("cd: no such folder") is not a pass: it reported ok and the model moved on
    out["ok"] = (out.get("lint", {}).get("failed", 0) == 0 and "error" not in out.get("lint", {})
                 and not out.get("page", {}).get("php_errors")
                 and str(out.get("page", {}).get("status", "200")).startswith(("2", "3"))
                 and not re.search(r"FAILURES!|ERRORS!|Tests:.*Failed", out.get("unit_tests", "")))
    return out


async def logs(name: str = "", lines: int = 60) -> str:
    distro = await ensure()
    f = f"/var/log/apache2/aiiq-{name}-error.log" if name else "/var/log/apache2/error.log"
    _, txt = await sh(f"tail -n {int(lines)} {f} 2>&1; echo '--- mysql'; tail -n 15 /var/log/mysql/error.log 2>&1", distro, timeout=60)
    return txt


async def services(start: bool) -> str:
    if start:
        await ensure()
        return "Apache and MySQL running"
    distro = pick(await distros())
    release()
    st = load()
    st["stopped"] = True  # the watch leaves it stopped until something starts it again
    save(st)
    if distro:
        await sh("service apache2 stop >/dev/null 2>&1; service mariadb stop >/dev/null 2>&1 || service mysql stop >/dev/null 2>&1; true",
                 distro, timeout=120)
    return "Apache and MySQL stopped"
