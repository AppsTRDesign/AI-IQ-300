"""Private SearXNG search engine for web research (installer.py calls this when the module is chosen): in Docker when
its engine runs, else as a service inside the WSL2 Ubuntu (no Docker, no administrator permission). The app's
Settings > Web research gets its address; the app starts it again when it is down (backend/app/tools/searx_local.py).

    python backend/searxng_setup.py                    # set up ("PROGRESS <0..1> <detail>" lines feed the installer)
    python backend/searxng_setup.py --backend wsl      # docker | wsl | auto (default)
    python backend/searxng_setup.py --check            # only report what is there (JSON), install nothing
    python backend/searxng_setup.py --remove           # remove what this app set up (container / its WSL folder)"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.tools import searx_local  # noqa: E402


async def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if "--check" in sys.argv:
        print(json.dumps({"url": searx_local.URL, "ready": searx_local.answers(4), **searx_local.load(),
                          "docker": bool(searx_local.docker_exe()), "docker_up": searx_local.docker_up()}))
        return 0
    if "--remove" in sys.argv:  # the module manager: what this app set up goes, the distro / Docker stay
        try:
            print("[OK] SearXNG:", await searx_local.uninstall(), flush=True)
            return 0
        except Exception as e:  # noqa: BLE001
            print("[WARN] SearXNG removal failed:", e, flush=True)
            return 1
    backend = sys.argv[sys.argv.index("--backend") + 1] if "--backend" in sys.argv else "auto"
    last = [-1.0, ""]

    def meter(frac: float, detail: str) -> None:
        if frac - last[0] >= 0.002 or detail != last[1] or frac >= 1:
            last[0], last[1] = frac, detail
            print(f"PROGRESS {frac:.4f} {detail}", flush=True)
    try:
        st = await searx_local.setup(backend, meter=meter, progress=lambda m: print("  -", m, flush=True))
    except Exception as e:  # noqa: BLE001
        print("[WARN] SearXNG setup failed:", e, flush=True)
        return 1
    print("RESULT " + json.dumps(st, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
