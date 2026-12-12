import datetime
import re
from collections.abc import Mapping


class Registry(Mapping):
    """A read-only mapping of name -> value."""

    def __init__(self, **items):
        self._items = dict(items)

    def __getitem__(self, key):
        return self._items[key]

    def __iter__(self):
        return iter(sorted(self._items))

    def __len__(self):
        return len(self._items)


def parse_version(text):
    """'1.10.2' -> (1, 10, 2); compares numerically ('1.10' > '1.9')."""
    return tuple(int(p) if p.isdigit() else p for p in re.findall(r"\d+|[a-zA-Z]+", text))


def stamp(moment=None):
    """UTC time as 'YYYY-MM-DDTHH:MM:SSZ'."""
    moment = moment or datetime.datetime.now(datetime.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_info(name, version):
    return {"name": name, "version": parse_version(version), "built": stamp(datetime.datetime(2026, 1, 2, 3, 4, 5))}
