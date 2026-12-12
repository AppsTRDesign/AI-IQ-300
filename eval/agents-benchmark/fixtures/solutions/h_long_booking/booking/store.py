import json
from dataclasses import asdict
from pathlib import Path

from .models import Booking, Event


class Store:
    def __init__(self, path):
        self.path = Path(path)
        data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}
        self.events = [Event(**e) for e in data.get("events", [])]
        self.bookings = [Booking(**b) for b in data.get("bookings", [])]
        self.next_ids = data.get("next_ids", {"event": 1, "booking": 1})

    def new_id(self, kind: str) -> int:
        n = self.next_ids[kind]
        self.next_ids[kind] = n + 1
        return n

    def save(self) -> None:
        data = {"events": [asdict(e) for e in self.events], "bookings": [asdict(b) for b in self.bookings],
                "next_ids": self.next_ids}
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
