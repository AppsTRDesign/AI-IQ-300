import json
import sys
from pathlib import Path

from library.storage import Storage


def main(src="books.json", dst="library.db"):
    books = json.loads(Path(src).read_text(encoding="utf-8"))
    s = Storage(dst)
    for b in books:
        s.upsert(b)
    print(f"migrated {len(books)} books into {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
