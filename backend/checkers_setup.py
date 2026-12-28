"""The code checkers a module brings (PHPStan with PHP, the Kotlin compiler with the mobile SDK), for installer.py:

    python backend/checkers_setup.py --out <file.json> php kotlin

Prints "PROGRESS <0..1> <label> · <x MB> / <y MB>" while downloading (the installer's live bar and byte counter) and
writes {kind: status} to the --out file. The download code is the app's own (app/toolchain.py, SHA-256 checked)."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import toolchain  # noqa: E402


# What each kind downloads in all, in MB: a kind may be several files (the image engine: a small program, then 5.2 GB)
KIND_MB = {"php": 32, "kotlin": 91, "csharp": 304, "image": 5240}


def _mb(n: float) -> str:
    return f"{n / 1e6:.1f} MB"


def main() -> int:
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else None
    kinds = [a for a in args if a in toolchain.CHECKERS]
    total = sum(KIND_MB.get(k, 50) for k in kinds) or 1
    done = 0.0  # MB of the kinds that are finished
    files: dict[str, tuple[int, int]] = {}  # this kind's downloads: label -> (received, size)
    kind = [""]

    def on(label: str, got: int, size: int) -> None:
        # Each file counted as the whole kind: the 20 MB program put the bar at 100 % and SD-Turbo's 5.2 GB came down
        # under a full bar (2026-12-28). Now by bytes, over all files of the kind; the last 2 % is the unpacking
        files[label] = (got, size)
        mine = KIND_MB.get(kind[0], 50)
        whole = max(mine, sum(s for _, s in files.values()) / 1e6)
        frac = (done + mine * 0.98 * sum(g for g, _ in files.values()) / 1e6 / whole) / total
        print(f"PROGRESS {min(0.999, frac):.4f} {label} · {_mb(got)} / {_mb(size)}", flush=True)

    toolchain.ON_BYTES = on
    st = {}
    for k in kinds:
        kind[0] = k
        files.clear()
        try:
            st[k] = asyncio.run(toolchain.CHECKERS[k]())
        except Exception as e:  # noqa: BLE001
            st[k] = f"error: {e}"
        done += KIND_MB.get(k, 50)
        print(f"  - {k}: {st[k]}", flush=True)
    if out:
        out.write_text(json.dumps(st), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
