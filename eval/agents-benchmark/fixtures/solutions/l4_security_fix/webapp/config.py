import os


def get_secret():
    value = os.environ.get("APP_SECRET")
    if not value:
        raise RuntimeError("APP_SECRET is not set")
    return value
