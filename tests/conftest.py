"""Loaded by pytest before any test module: every test works in a throw-away data dir, never in the real data/
(keys, usage counters and settings there belong to the user)."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["AIIQ_DATA"] = tempfile.mkdtemp(prefix="aiiq-test-data-")
# Mock providers raise network-like errors on purpose: the real connection is not probed (tests set netwatch.probe)
os.environ.setdefault("AIIQ_NETWATCH", "0")
# Scripted answers cite made-up URLs: the delivery link check (agents/linkcheck.py) never goes to the network in tests
os.environ.setdefault("AIIQ_LINKCHECK", "0")
# A provider's switch starts / stops its server: never a program of this computer in a test
os.environ.setdefault("AIIQ_LOCAL_POWER", "0")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))


def pytest_sessionstart(session):
    from app import config
    real = (Path(__file__).resolve().parents[1] / "data").resolve()
    if Path(config.DATA_DIR).resolve() == real:
        raise SystemExit("tests must not run on the real data/ folder (AIIQ_DATA was not honoured)")
    # Local model servers of this machine are never reached by a test: a test that called the real Ollama loaded a
    # big model on the CPU (a 21.8 GB model with 17 GB free ended in a blue screen). Port 9 (discard) refuses at once.
    config.save_settings({"providers": {"ollama": {"base_url": "http://127.0.0.1:9"},
                                        "lmstudio": {"base_url": "http://127.0.0.1:9/v1"}},
                          # no real toast / push / message from a test's notify step
                          "notify": {"channels": []}})


import pytest  # noqa: E402
from starlette import testclient as _testclient  # noqa: E402

# The app answers only under this computer's own names; the test client's default name is "testserver"
_init = _testclient.TestClient.__init__
_init.__defaults__ = tuple(
    "http://127.0.0.1" if d == "http://testserver" else d for d in _init.__defaults__ or ())


@pytest.fixture(autouse=True)
def _no_real_port_state(request, monkeypatch):
    """No test depends on what listens on this machine: a live test's app on port 8000 (python -m http.server)
    failed test_round_1205 round after round. "Is the port taken?" answers "no" unless a test sets its own answer
    or is marked real_ports (then it opens its own server on free_port and closes it)."""
    import sys as _sys
    for _name in ("backend.app.tools.web", "app.tools.web"):  # a page one test fetched through a mock is never
        if (_web := _sys.modules.get(_name)) is not None:   # another test's "copy read a moment ago"
            _web._PAGES.clear()
    if request.node.get_closest_marker("real_ports"):
        return
    try:
        from app.tools import shell_tools
    except Exception:  # noqa: BLE001 - a test run without the backend importable
        return
    monkeypatch.setattr(shell_tools, "_port_busy", lambda port: False)


@pytest.fixture
def free_port():
    """A port nothing listens on right now (the OS picks it); the test opens its server there and closes it."""
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pytest_configure(config):
    config.addinivalue_line("markers", "real_ports: the test checks real port state (uses free_port, closes it)")
