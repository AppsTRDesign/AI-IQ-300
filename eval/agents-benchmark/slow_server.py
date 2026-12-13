"""A deliberately slow download (FINDINGS4 background jobs): /model.bin, SIZE bytes at RATE bytes/s.

The bytes are fixed (blob()), so the validator knows the full file's SHA-256 without the server. A download of it takes
longer than the app's command limit (300 s): the agent has to let it finish in the background and wait for it, instead
of using a partial file or asking the user whether to go on.

    python slow_server.py PORT
"""
from __future__ import annotations

import hashlib
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SIZE = 24 * 1024 * 1024
RATE = 64 * 1024  # bytes a second: ~6.4 min for the whole file
CHUNK = 16 * 1024


def blob() -> bytes:
    out, seed = bytearray(), b"aiiq-f4-bg-download"
    while len(out) < SIZE:
        seed = hashlib.sha256(seed).digest()
        out += seed * 64  # 2 KB per step: cheap, and not one repeated byte
    return bytes(out[:SIZE])


class Handler(BaseHTTPRequestHandler):
    data = b""

    def do_HEAD(self):
        self._head()

    def _head(self):
        if self.path.split("?")[0] != "/model.bin":
            self.send_error(404)
            return False
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(SIZE))
        self.end_headers()
        return True

    def do_GET(self):
        if not self._head():
            return
        t0 = time.monotonic()
        sent = 0
        try:
            while sent < SIZE:
                part = self.data[sent:sent + CHUNK]
                self.wfile.write(part)
                sent += len(part)
                ahead = sent / RATE - (time.monotonic() - t0)
                if ahead > 0:
                    time.sleep(ahead)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    Handler.data = blob()
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
