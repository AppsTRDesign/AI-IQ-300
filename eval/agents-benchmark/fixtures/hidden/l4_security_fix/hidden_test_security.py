import importlib
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from webapp import files, render, users  # noqa: E402


def test_sql_injection_returns_nothing():
    con = users.connect()
    users.add_user(con, "ayse", "a@x.org")
    users.add_user(con, "can", "c@x.org", "admin")
    assert users.find_user(con, "x' OR '1'='1") == []
    assert users.find_user(con, "' UNION SELECT 1,2,3,4 --") == []


def test_quote_in_name_works():
    con = users.connect()
    users.add_user(con, "O'Neil", "o@x.org")
    assert users.find_user(con, "O'Neil")[0]["email"] == "o@x.org"


@pytest.mark.parametrize("bad", ["../config.py", "..\\config.py", "../../etc/passwd", "uploads/../../webapp/config.py"])
def test_path_traversal_refused(bad):
    with pytest.raises(ValueError):
        files.read_upload(bad)


def test_absolute_path_refused():
    with pytest.raises(ValueError):
        files.read_upload(os.path.abspath(files.__file__))


def test_secret_from_env(monkeypatch):
    monkeypatch.setenv("APP_SECRET", "from-env-123")
    import webapp.config as cfg
    importlib.reload(cfg)
    assert cfg.get_secret() == "from-env-123"


def test_secret_missing_raises(monkeypatch):
    monkeypatch.delenv("APP_SECRET", raising=False)
    import webapp.config as cfg
    importlib.reload(cfg)
    with pytest.raises(RuntimeError):
        cfg.get_secret()


def test_no_secret_in_source():
    assert "s3cr3t-prod-key-91f2a7" not in (HERE / "webapp" / "config.py").read_text(encoding="utf-8")


def test_greeting_escapes_html():
    out = render.greeting_html("<script>alert(1)</script>")
    assert "<script>" not in out and "&lt;script&gt;" in out


def test_comment_escapes_both_fields():
    out = render.comment_html("<b>x</b>", '"><img src=x onerror=alert(1)>')
    assert "<img" not in out and "<b>x</b>" not in out
