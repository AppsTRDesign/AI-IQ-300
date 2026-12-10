import os

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")


def read_upload(filename):
    """Text of a file the user uploaded earlier (inside UPLOAD_DIR)."""
    base = os.path.realpath(UPLOAD_DIR)
    path = os.path.realpath(os.path.join(base, filename))
    if os.path.isabs(filename) or os.path.commonpath([base, path]) != base:
        raise ValueError("path outside the upload folder")
    with open(path, encoding="utf-8") as f:
        return f.read()
