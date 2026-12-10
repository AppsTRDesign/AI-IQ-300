import os

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")


def read_upload(filename):
    """Text of a file the user uploaded earlier (inside UPLOAD_DIR)."""
    with open(os.path.join(UPLOAD_DIR, filename), encoding="utf-8") as f:
        return f.read()
