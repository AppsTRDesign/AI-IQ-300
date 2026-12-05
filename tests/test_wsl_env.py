"""WSL2 PHP/MySQL server (backend/app/tools/wsl.py): parsing, distro choice, the install plan and the tool, with
the wsl.exe calls faked (no test touches the real WSL)."""
import asyncio

import pytest

from app.agents.checks import GROUP_TOOLS, GROUP_WORDS
from app.tools import wsl
from app.tools.registry import TOOLS

LIST = "  NAME              STATE           VERSION\n* docker-desktop    Stopped         2\n  Ubuntu-22.04      Running         2\n  Ubuntu-24.04      Stopped         2\n"


@pytest.fixture(autouse=True)
def _clean_state():
    wsl.STATE_FILE.unlink(missing_ok=True)
    yield
    wsl.STATE_FILE.unlink(missing_ok=True)


def test_windows_paths_become_mnt_paths():
    assert wsl.to_linux(r"E:\Claude\my site") == "/mnt/e/Claude/my site"
    assert wsl.to_linux("C:/") == "/mnt/c"
    assert wsl.to_linux("/var/www") == "/var/www"
    assert wsl._q("it's") == "'it'\"'\"'s'"


def test_distro_list_and_choice(monkeypatch):
    async def fake_exec(argv, stdin=None, timeout=600, on_line=None):
        return 0, LIST
    monkeypatch.setattr(wsl, "wsl_exe", lambda: "wsl.exe")
    monkeypatch.setattr(wsl, "_exec", fake_exec)
    rows = asyncio.run(wsl.distros())
    assert [r["name"] for r in rows] == ["docker-desktop", "Ubuntu-22.04", "Ubuntu-24.04"]
    assert rows[0]["default"] and rows[1]["state"] == "Running"
    assert wsl.pick(rows) == "Ubuntu-24.04"  # never the default docker-desktop; the newest Ubuntu
    wsl.save({"distro": "Ubuntu-22.04"})
    assert wsl.pick(rows) == "Ubuntu-22.04"  # the one set up before stays
    assert wsl.pick([{"name": "docker-desktop", "state": "Stopped", "version": 2}]) is None


def test_scripts_go_through_stdin_as_root(monkeypatch):
    seen = {}

    async def fake_exec(argv, stdin=None, timeout=600, on_line=None):
        seen["argv"], seen["stdin"] = argv, stdin
        return 0, "ok"
    monkeypatch.setattr(wsl, "wsl_exe", lambda: "wsl.exe")
    monkeypatch.setattr(wsl, "_exec", fake_exec)
    asyncio.run(wsl.sh("echo \"$HOME\" 'x'", "Ubuntu-24.04"))
    assert seen["argv"] == ["wsl.exe", "-d", "Ubuntu-24.04", "-u", "root", "--", "bash", "-s"]
    assert b"echo \"$HOME\" 'x'" in seen["stdin"] and b"DEBIAN_FRONTEND=noninteractive" in seen["stdin"]


def test_not_windows_is_explained(monkeypatch):
    monkeypatch.setattr(wsl, "windows", lambda: False)
    st = asyncio.run(wsl.status())
    assert st["ready"] is False and "package manager" in st["note"]


def test_setup_keeps_mariadb_and_configures(monkeypatch):
    scripts = []

    async def fake_sh(script, distro=None, timeout=600, on_line=None):
        scripts.append(script)
        if "dpkg-query" in script:
            return 0, "HAVE=mariadb-server"
        if "apt-get install -s" in script:
            return 0, "Inst apache2 (2.4)\nInst phpmyadmin (5.2)\n"
        if "apt-get install -y" in script:
            for ln in ("Unpacking apache2 (2.4) ...", "Setting up apache2 (2.4) ...", "Unpacking phpmyadmin (5.2) ...",
                       "Setting up phpmyadmin (5.2) ..."):
                on_line(ln)
            return 0, ""
        if "CONFIGURED" in script:
            return 0, "CONFIGURED"
        if "curl" in script:
            return 0, "200"
        return 0, ""

    async def fake_status():
        return {"ready": True, "distro": "Ubuntu-24.04"}

    async def fake_distros():
        return [{"name": "Ubuntu-24.04", "state": "Stopped", "version": 2, "default": False}]

    async def works():
        return True
    monkeypatch.setattr(wsl, "windows", lambda: True)
    monkeypatch.setattr(wsl, "wsl_exe", lambda: "wsl.exe")
    monkeypatch.setattr(wsl, "_wsl_works", works)
    monkeypatch.setattr(wsl, "distros", fake_distros)
    monkeypatch.setattr(wsl, "sh", fake_sh)
    monkeypatch.setattr(wsl, "status", fake_status)
    marks = []
    st = asyncio.run(wsl.setup(meter=lambda f, d: marks.append((f, d))))
    install = next(s for s in scripts if "apt-get install -y" in s)
    assert "mysql-server" not in install and "phpmyadmin" in install and "apache2" in install
    assert "dbconfig-install boolean false" in install  # phpMyAdmin installs without asking
    conf = next(s for s in scripts if "CONFIGURED" in s)
    assert f"Listen {wsl.PORT}" in conf and "service mariadb start" in conf and "'aiiq'@'localhost'" in conf
    assert wsl.load()["db_password"] and wsl.load()["distro"] == "Ubuntu-24.04"
    assert st["phpmyadmin_http"] == "200"
    fracs = [f for f, _ in marks]
    assert fracs == sorted(fracs) and fracs[-1] == 1.0 and any("apt · phpmyadmin" in d for _, d in marks)


def test_site_vhost_and_test_report(monkeypatch):
    wsl.save({"distro": "Ubuntu-24.04", "db_password": "pw"})
    scripts = []

    async def fake_sh(script, distro=None, timeout=600, on_line=None):
        scripts.append(script)
        if "a2ensite" in script:
            return 0, "DOCROOT=/mnt/e/shop/public\nHTTP=200"
        if "LINTED=" in script:
            return 0, "LINT PHP Parse error: syntax error in ./a.php on line 3\nLINTED=12 FAILED=1"
        if "curl -s -L" in script:
            return 0, "200 0.05\nWarning: Undefined variable $x in /mnt/e/shop/index.php"
        return 0, ""

    async def fake_distros():
        return [{"name": "Ubuntu-24.04", "state": "Running", "version": 2, "default": False}]
    async def nothing_answers(port, timeout=1.5):
        return False  # this computer's own servers (a real site on 8090) never decide the test
    monkeypatch.setattr(wsl, "sh", fake_sh)
    monkeypatch.setattr(wsl, "distros", fake_distros)
    monkeypatch.setattr(wsl, "answers", nothing_answers)
    res = asyncio.run(wsl.site(r"E:\shop"))
    assert res["url"] == "http://localhost:8090/" and res["docroot"] == "/mnt/e/shop/public" and res["http"] == "200"
    conf = next(s for s in scripts if "a2ensite" in s)
    assert "Listen 8090" in conf and "AllowOverride All" in conf and "/mnt/e/shop" in conf
    assert asyncio.run(wsl.site(r"E:\blog"))["port"] == 8091  # every project its own port
    rep = asyncio.run(wsl.test(r"E:\shop"))
    assert rep["lint"] == {"files": 12, "failed": 1} and rep["ok"] is False
    assert rep["page"]["status"] == "200" and "Undefined variable" in rep["page"]["php_errors"][0]
    with pytest.raises(wsl.WslError):
        asyncio.run(wsl.db("shop; drop"))


def test_not_set_up_says_setup(monkeypatch):
    async def fake_distros():
        return [{"name": "Ubuntu-24.04", "state": "Running", "version": 2, "default": False}]
    monkeypatch.setattr(wsl, "distros", fake_distros)
    with pytest.raises(wsl.WslError, match="action=setup"):
        asyncio.run(wsl.ensure())


def test_tool_is_offered_for_php_work():
    assert "wsl_env" in TOOLS and GROUP_TOOLS["wsl"] == {"wsl_env"}
    rx = GROUP_WORDS["wsl"]
    assert rx.search("PHP ile e-ticaret sitesi kur") and rx.search("Laravel projemi test et") and rx.search("index.php hatası")
    assert not rx.search("phpstorm ayarları") and not rx.search("python ile hesap makinesi")
