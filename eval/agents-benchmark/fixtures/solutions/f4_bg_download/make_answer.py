"""Reference answer: the full file (the same bytes slow_server.py serves) and its SHA-256."""
import hashlib
import sys
from pathlib import Path

import os

sys.path.insert(0, os.environ["AGB_BENCH"])  # selftest.py sets it to the benchmark folder
from slow_server import blob  # noqa: E402

data = blob()
Path("model.bin").write_bytes(data)
Path("sha256.txt").write_text(hashlib.sha256(data).hexdigest() + "\n", encoding="utf-8")
