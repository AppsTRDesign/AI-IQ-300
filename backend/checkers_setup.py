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


def _mb(n: float) -> str:
    return f"{n / 1e6:.1f} MB"


def main() -> int:
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else None
    kinds = [a for a in args if a in toolchain.CHECKERS]
    done = [0]

    def on(label: str, got: int, size: int) -> None:
        frac = (done[0] + got / size) / max(1, len(kinds))
        print(f"PROGRESS {min(0.999, frac):.4f} {label} · {_mb(got)} / {_mb(size)}", flush=True)

    toolchain.ON_BYTES = on
    st = {}
    for k in kinds:
        try:
            st[k] = asyncio.run(toolchain.CHECKERS[k]())
        except Exception as e:  # noqa: BLE001
            st[k] = f"error: {e}"
        done[0] += 1
        print(f"  - {k}: {st[k]}", flush=True)
    if out:
        out.write_text(json.dumps(st), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
