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
    "inside Linux. Use this instead of 'php -S' or XAMPP on Windows; 'php -S' only when WSL cannot be set up "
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
        m = re.match(r"^\s*(\*?)\s*(\S+)\s+(\S+)\s+(\d)\s*$", line)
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


async def status() -> dict:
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
    code, txt = await sh(PROBE, distro, timeout=120)
    info = _kv(txt) if code == 0 else {}
    stack = {k: info.get(k) or None for k in ("php", "mysql", "apache", "phpmyadmin", "composer")}
    missing = [k for k, v in stack.items() if not v]
    stack["db_engine"] = info.get("db_engine") or None
    out.update({"os": info.get("os"), "stack": stack, "services": {"apache": info.get("apache_on") == "yes",
                                                                  "mysql": info.get("mysql_on") == "yes"},
                "missing": missing, "ready": not missing and bool(st.get("db_password")),
                "db": db_info(st), "sites": st.get("sites", {}), "rules": RULES})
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
    ps = ("$p = Start-Process -FilePath wsl.exe -ArgumentList '--install','--no-distribution' -Verb RunAs -Wait "
          "-PassThru; exit $p.ExitCode")
    code, out = await _exec(["powershell", "-NoProfile", "-Command", ps], timeout=1800, on_line=note)
    if code != 0:
        raise WslError(f"WSL could not be switched on (code {code}). {out[-300:]}")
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
apache2ctl configtest
service apache2 restart >/dev/null 2>&1 || service apache2 start
echo CONFIGURED
"""


async def setup(meter=None, progress=None) -> dict:
    """Installs what is missing. meter(frac, detail): live progress; progress(text): one line of what happens."""
    meter = meter or (lambda f, d: None)
    note = progress or (lambda s: None)
    if not windows():
        raise WslError("WSL is a Windows feature")
    meter(0.01, "checking WSL")
    if not wsl_exe() or not await _wsl_works():
        await _install_wsl(note)
    rows = await distros()
    distro = pick(rows)
    if not distro:
        distro = await _install_distro(meter, note)
    st = load()
    st["distro"] = distro
    save(st)
    meter(0.2, f"{distro}: package lists")
    code, out = await sh("apt-get update -q", distro, timeout=1800, on_line=note)
    if code != 0:
        raise WslError(f"apt-get update failed: {out[-400:]}")
    _, have = await sh(HAS_DB, distro, timeout=120)
    pkgs = [p for p in PACKAGES if not (p == "mysql-server" and "HAVE=" in have)]
    if "HAVE=mariadb-server" in have:
        note("MariaDB is already installed: it is used, MySQL is not installed next to it")
    # how many packages the install brings: 'Unpacking' + 'Setting up' of each one are the progress
    code, sim = await sh(PRESEED + "apt-get install -s -y " + " ".join(pkgs), distro, timeout=600)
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
    code, _ = await _exec([wsl_exe(), "--status"], timeout=60)
    return code == 0


async def ensure(distro: str | None = None) -> str:
    """The distro, with Apache and MySQL running (a stopped WSL VM starts here). Not set up: a clear error."""
    st = load()
    distro = distro or pick(await distros())
    if not distro or not st.get("db_password"):
        raise WslError("the PHP/MySQL server is not set up yet: call wsl_env action=setup (once, 5-20 min)")
    await sh("pgrep -x 'mysqld|mariadbd' >/dev/null || { " + DB_START + "; }; "
             "pgrep -x apache2 >/dev/null || service apache2 start >/dev/null 2>&1; true", distro, timeout=120)
    return distro


# --- sites ------------------------------------------------------------------------------------------------------
def _site_name(path: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", Path(str(path).rstrip("\\/")).name.lower()).strip("-")
    return base[:40] or "site"


def _free_port(st: dict, name: str) -> int:
    used = {s.get("port") for n, s in (st.get("sites") or {}).items() if n != name}
    own = (st.get("sites") or {}).get(name, {}).get("port")
    if own and own not in used:
        return own
    return next(p for p in SITE_PORTS if p not in used)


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


async def site(path: str, copy: bool = False, name: str | None = None) -> dict:
    distro = await ensure()
    st = load()
    name = re.sub(r"[^a-z0-9-]+", "-", (name or _site_name(path)).lower()).strip("-") or "site"
    src = to_linux(path)
    port = _free_port(st, name)
    entry = {"src": src, "port": port, "copy": bool(copy), "windows_path": str(path)}
    code, out = await site_up(name, entry, distro)
    if code != 0:
        raise WslError(f"the site could not be served: {out[-600:]}")
    info = _kv(out)
    entry.update({"docroot": info.get("DOCROOT"), "url": f"http://localhost:{port}/"})
    st.setdefault("sites", {})[name] = entry
    save(st)
    return {**entry, "name": name, "http": info.get("HTTP"), "db": db_info(st),
            "note": "copy=true: run site again after changing files" if copy else "files are served from the project folder live"}


async def site_down(name: str) -> dict:
    distro = await ensure()
    st = load()
    code, out = await sh(f"a2dissite aiiq-{name} >/dev/null 2>&1; rm -f /etc/apache2/sites-available/aiiq-{name}.conf; "
                         f"rm -rf /var/www/aiiq/{_q(name)}; service apache2 reload >/dev/null 2>&1; true", distro)
    (st.get("sites") or {}).pop(name, None)
    save(st)
    return {"removed": name}


# --- commands, database, tests ----------------------------------------------------------------------------------
async def run(command: str, cwd: str | None = None, timeout: float = 900, on_line=None) -> tuple[int, str]:
    distro = await ensure()
    prefix = f"cd {_q(to_linux(cwd))} || exit 1\n" if cwd else ""
    return await sh(prefix + command, distro, timeout=timeout, on_line=on_line)


def _ident(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", name or ""):
        raise WslError("database names: letters, digits and _ only")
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
    return await sh(f"mysql --default-character-set=utf8mb4 --table {target} <<'AIIQSQL'\n{statements}\nAIIQSQL", distro, timeout=600)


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


async def test(path: str = "", url: str = "", name: str = "") -> dict:
    distro = await ensure()
    st = load()
    sites = st.get("sites") or {}
    if not name and path:
        src = to_linux(path)
        name = next((n for n, s in sites.items() if s.get("src") == src), "")
    s = sites.get(name) if name else None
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
    out["ok"] = (out.get("lint", {}).get("failed", 0) == 0 and not out.get("page", {}).get("php_errors")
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
    if distro:
        await sh("service apache2 stop >/dev/null 2>&1; service mariadb stop >/dev/null 2>&1 || service mysql stop >/dev/null 2>&1; true",
                 distro, timeout=120)
    return "Apache and MySQL stopped"
