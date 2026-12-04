"""PHP / MySQL test server in WSL2 for the agent (install.bat > installer.py calls this when asked; Windows only):
Ubuntu + Apache + PHP + MySQL (or the MariaDB already there) + phpMyAdmin + Composer. What is there is kept; only
missing parts are installed. The model's wsl_env tool uses the same code (backend/app/tools/wsl.py).

    python backend/wsl_setup.py            # set up ("PROGRESS <0..1> <detail>" lines feed the installer's bar)
    python backend/wsl_setup.py --check    # only report what is there (JSON), install nothing
Exit code 3: WSL was switched on and Windows must restart first."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.tools import wsl  # noqa: E402


async def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if "--check" in sys.argv:
        st = await wsl.status()
        st.pop("rules", None)
        print(json.dumps(st, ensure_ascii=False))
        return 0
    last = [-1.0, ""]

    def meter(frac: float, detail: str) -> None:
        if frac - last[0] >= 0.002 or detail.split(" · ")[0] != last[1] or frac >= 1:
            last[0], last[1] = frac, detail.split(" · ")[0]
            print(f"PROGRESS {frac:.4f} {detail}", flush=True)
    try:
        st = await wsl.setup(meter=meter, progress=lambda m: print("  -", m, flush=True))
    except wsl.NeedsRestart as e:
        print("[RESTART]", e, flush=True)
        return 3
    except Exception as e:  # noqa: BLE001
        print("[WARN] WSL PHP/MySQL setup failed:", e, flush=True)
        return 1
    print("RESULT " + json.dumps({"distro": st.get("distro"), "stack": st.get("stack"), "url": st.get("url"),
                                  "phpmyadmin": st.get("phpmyadmin"), "db_user": st.get("db", {}).get("user")},
                                 ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
