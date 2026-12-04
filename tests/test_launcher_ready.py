"""run.bat / run.sh: the browser opens only when the app answers, not after a fixed delay."""
import http.server
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import launcher  # noqa: E402


class Health(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(200 if self.path == "/api/health" else 404)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


def test_opens_only_after_the_server_answers(monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    opened = []
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: opened.append((url, time.time())))
    started = {}

    def serve_later():
        time.sleep(1.2)
        srv = http.server.HTTPServer(("127.0.0.1", port), Health)
        started["at"] = time.time()
        started["srv"] = srv
        srv.serve_forever()

    threading.Thread(target=serve_later, daemon=True).start()
    launcher.open_when_ready(f"http://127.0.0.1:{port}", port, limit=15)
    started["srv"].shutdown()
    assert len(opened) == 1 and opened[0][1] >= started["at"]
