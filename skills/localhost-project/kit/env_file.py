"""The settings a project reads, against the ones it has: what is missing, what is still an example, and a .env written with safe values for this computer.
Usage: <project folder> [--write] [--set DB_HOST=127.0.0.1,DB_PORT=5432]

Looks through the code (os.environ, getenv, process.env, import.meta.env, env(), ENV[]) and .env.example. --write adds only what is missing, never changes a line
that is there: secrets are made up new for this computer, the values of other services stay empty and are listed. Values are never printed.
"""
from __future__ import annotations

import re
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

OUT = {"node_modules", ".venv", "venv", "dist", "build", ".git", "vendor", "__pycache__", ".next", "target", "storage"}
READ = re.compile(r"(?:os\.environ(?:\.get)?[\[(]\s*|os\.getenv\(\s*|getenv\(\s*|\benv(?:\.\w+)?\(\s*|process\.env\[\s*|\bENV(?:\.fetch)?[\[(]\s*|System\.getenv\(\s*|Getenv\(\s*|env::var\(\s*)[\"']([A-Z][A-Z0-9_]{2,})[\"']\s*(,|\?\?|\|\|)?|(?:process\.env|import\.meta\.env)\.([A-Z][A-Z0-9_]{2,})\s*(\|\||\?\?)?")
OWN = {"NODE_ENV", "PATH", "HOME", "USER", "TEMP", "TMP", "MODE", "DEV", "PROD", "SSR", "BASE_URL", "CI", "APPDATA", "LOCALAPPDATA", "USERPROFILE", "PWD", "SHELL", "LANG", "TERM"}
MADE = re.compile(r"(SECRET|JWT.*KEY|SESSION.*KEY|APP_KEY|ENCRYPTION|SALT|CSRF)", re.I)
FOREIGN = re.compile(r"(STRIPE|AWS|S3|GOOGLE|OPENAI|ANTHROPIC|TWILIO|SENDGRID|MAILGUN|GITHUB|FACEBOOK|PAYPAL|IYZICO|SENTRY|API_?KEY|CLIENT_(ID|SECRET)|ACCESS_KEY|TOKEN)", re.I)
STAND = re.compile(r"^(|change[-_ ]?me.*|your[-_ ].*|xxx+|<.*>|\.\.\.|todo|secret|example.*|replace.*)$", re.I)


def load(f: Path) -> dict[str, str]:
    return {m[1]: m[2].strip().strip("\"'") for m in re.finditer(r"(?m)^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*?)\s*(?:\s#.*)?$", f.read_text(encoding="utf-8", errors="replace"))} if f.is_file() else {}


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not Path(plain[0]).is_dir():
        print(__doc__)
        raise SystemExit(2)
    root = Path(plain[0])
    used: dict[str, tuple[str, bool]] = {}
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if not any(p in OUT for p in rel.parts) and f.is_file() and re.search(r"\.(py|[cm]?[jt]sx?|vue|svelte|php|rb|go|rs|java|kt|prisma|ya?ml)$", f.name) and f.stat().st_size < 800_000:
            for m in READ.finditer(f.read_text(encoding="utf-8", errors="replace")):
                k = m[1] or m[3]
                if k not in OWN and (k not in used or (used[k][1] and not (m[2] or m[4]))):
                    used[k] = (rel.as_posix(), bool(m[2] or m[4]))
    example = next((p for n in (".env.example", ".env.sample", ".env.dist", ".env.template", "env.example") if (p := root / n).is_file()), None)
    ex, have, env = load(example) if example else {}, load(root / ".env"), root / ".env"
    give = dict(x.partition("=")[::2] for x in o.get("set", "").split(",") if "=" in x)
    print(f"{len(used)} settings read in the code, {len(ex)} in {example.name if example else 'no example file'}, {len(have)} in " + (".env" if env.is_file() else "no .env"))
    rows, add, ask = [], [], []
    for k in [*ex, *(k for k in used if k not in ex)]:
        at, soft = used.get(k, ("only in the example", True))
        v = give.get(k, ex.get(k, ""))
        if k in have:
            if STAND.match(have[k]) and not soft:
                rows.append(f"{k}: in .env, but still empty or an example ({at})")
            continue
        if k in give:
            pass
        elif MADE.search(k) and not FOREIGN.search(k):
            v = ("base64:" + __import__("base64").b64encode(secrets.token_bytes(32)).decode()) if k == "APP_KEY" and (root / "artisan").is_file() else secrets.token_hex(32)
        elif FOREIGN.search(k):
            v = ""
            ask.append(k)
        elif STAND.match(v) and not soft:
            v = ""
            ask.append(k)
        rows.append(f"{k}: missing" + (" (the code has a value of its own)" if soft else "") + f"  {at}")
        if v or not soft:  # an empty line would hide the value the code has of its own
            add.append(f"{k}={v}")
    print("\n".join("- " + r for r in rows) or "nothing missing")
    if lost := [k for k in have if used and k not in used and k not in ex]:
        print("in .env, read nowhere: " + ", ".join(lost[:12]))
    gi = root / ".gitignore"
    if not gi.is_file() or not re.search(r"(?m)^\s*/?\.env\b", gi.read_text(encoding="utf-8", errors="replace")):
        print(".env is not in .gitignore: add it before the first commit")
    if "write" in o and add:
        old = env.read_text(encoding="utf-8") if env.is_file() else ""
        env.write_text(old + ("\n" if old and not old.endswith("\n") else "") + "\n".join(add) + "\n", encoding="utf-8")
        print(f"\n.env: {len(add)} lines added")
    if ask:
        print("only the user has these: " + ", ".join(ask))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
