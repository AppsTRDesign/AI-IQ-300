"""wsl_env.json is shared by every chat: one chat's served folders are never listed to, used by or overwritten from
another chat (user report 2026-12-08: a path left in wsl_env.json was read and worked on in another chat)."""
import asyncio
from pathlib import Path

import pytest

from backend.app import policy
from backend.app.tools import wsl


@pytest.fixture
def fake_wsl(monkeypatch):
    wsl.save({"distro": "Ubuntu-24.04", "db_password": "pw"})

    async def fake_sh(script, distro=None, timeout=600, on_line=None):
        if "a2ensite" in script:
            return 0, "DOCROOT=/x\nHTTP=200"
        return 0, ""

    async def fake_distros():
        return [{"name": "Ubuntu-24.04", "state": "Running", "version": 2, "default": False}]

    async def nothing_answers(port, timeout=1.5):
        return False
    monkeypatch.setattr(wsl, "sh", fake_sh)
    monkeypatch.setattr(wsl, "distros", fake_distros)
    monkeypatch.setattr(wsl, "answers", nothing_answers)


def test_each_chat_sees_only_its_own_sites(tmp_path, fake_wsl):
    a, b = tmp_path / "chatA", tmp_path / "chatB"
    (a / "shop").mkdir(parents=True)
    (b / "shop").mkdir(parents=True)
    ra = asyncio.run(wsl.site(str(a / "shop"), owner="s:A"))
    rb = asyncio.run(wsl.site(str(b / "shop"), owner="s:B"))
    # same folder name: two records, two ports, the first chat's record not overwritten
    assert ra["name"] == "shop" and rb["name"] == "shop-2" and ra["port"] != rb["port"]
    assert set(wsl.sites_for("s:A", a)) == {"shop"}
    assert set(wsl.sites_for("s:B", b)) == {"shop-2"}
    assert str(a) not in str(wsl.sites_for("s:B", b))  # chat A's path never shows in chat B
    # serving its own folder again keeps the chat's own name
    assert asyncio.run(wsl.site(str(b / "shop"), owner="s:B"))["name"] == "shop-2"
    # the Servers panel / installer (no owner) still see every site
    assert set(wsl.sites_for()) == {"shop", "shop-2"}


def test_another_chats_site_cannot_be_named(tmp_path, fake_wsl):
    a, b = tmp_path / "chatA", tmp_path / "chatB"
    (a / "shop").mkdir(parents=True)
    b.mkdir()
    asyncio.run(wsl.site(str(a / "shop"), owner="s:A"))
    with pytest.raises(wsl.WslError, match="no site named shop in this chat"):
        wsl.own_site("shop", "s:B", b)
    wsl.own_site("shop", "s:A", a)  # its own chat may


def test_unowned_old_record_belongs_to_the_chat_whose_folder_holds_it(tmp_path):
    a, b = tmp_path / "chatA", tmp_path / "chatB"
    (a / "blog").mkdir(parents=True)
    b.mkdir()
    wsl.save({"sites": {"blog": {"src": "/mnt/x/blog", "port": 8090, "windows_path": str(a / "blog")}}})
    assert set(wsl.sites_for("s:A", a)) == {"blog"}
    assert wsl.sites_for("s:B", b) == {}


def test_served_copy_path_of_another_chat_is_not_written(tmp_path, monkeypatch):
    if not policy.os.name == "nt":
        pytest.skip("the /var/www/aiiq mapping is Windows only")
    a, b = tmp_path / "chatA", tmp_path / "chatB"
    (a / "shop").mkdir(parents=True)
    b.mkdir()
    wsl.save({"sites": {"shop": {"src": "/mnt/x/shop", "port": 8090, "copy": True, "owner": "s:A",
                                 "windows_path": str(a / "shop")}}})
    assert Path(policy.resolve_in(a, "/var/www/aiiq/shop/x.php", allow_outside=True)) == (a / "shop" / "x.php").resolve()
    with pytest.raises(PermissionError, match="another chat"):
        policy.resolve_in(b, "/var/www/aiiq/shop/x.php", allow_outside=True)
