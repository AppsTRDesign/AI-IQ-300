"""Keys, passwords and private files that lie in the project or in its git history, shown shortened.
Usage: <folder> [--history] [--staged]

Looks for the known shapes of keys (cloud, payment, mail, bot, AI services), private keys, passwords in addresses and settings, and for files that must
not be public (.env, dumps, backups) inside a web folder. --history reads every commit; --staged only what is about to be committed. A key that was
ever pushed is lost: it must be made new at its service; deleting the line is not enough.
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

SHAPES = [("AWS key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), ("Google key", r"\bAIza[0-9A-Za-z_\-]{35}\b"), ("GitHub token", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b"),
          ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), ("Stripe key", r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b"), ("AI service key", r"\bsk-(?:ant-|proj-|or-)?[A-Za-z0-9_\-]{24,}\b|\bnvapi-[A-Za-z0-9_\-]{40,}|\bhf_[A-Za-z0-9]{30,}\b"),
          ("Telegram bot", r"\b\d{8,10}:AA[A-Za-z0-9_\-]{33}\b"), ("SendGrid key", r"\bSG\.[\w\-]{20,}\.[\w\-]{30,}"), ("private key", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY"),
          ("password in an address", r"\b(?:mysql|postgres(?:ql)?|mongodb(?:\+srv)?|redis|amqp|ftp|https?)://[^\s:/@\"']{1,60}:(?!password|pass|\*|<|\$|\{)([^\s@\"']{4,})@(?!localhost|127\.)"),
          ("signed token", r"\beyJ[A-Za-z0-9_\-]{15,}\.eyJ[A-Za-z0-9_\-]{15,}\.[A-Za-z0-9_\-]{15,}")]
NAMED = re.compile(r"""(?i)["']?\b[\w.-]*(?:passw(?:or)?d|secret|api_?key|access_?key|auth_?token|private_?key|sifre|parola)\b["']?\s*(?:=>|[:=])\s*["']([^"'\s]{8,})["']""")
DUMMY = re.compile(r"(?i)example|change|your|xxx|test|demo|sample|placeholder|dummy|password|secret|\*{3}|^<|\$\{|\{\{|process\.env|getenv|^env\(|^[a-z_.\- ]+$|^[A-Z_]+$|^/|^https?:")
BAD_FILES = re.compile(r"(?i)(^|/)(\.env(\.(?!example|sample|dist).+)?|.*\.(?:sql|sqlite3?|bak|old|pem|key|p12|pfx|jks|keystore)|id_(?:rsa|ed25519)|wp-config\.php\.\w+|backup.*\.(?:zip|tar\.gz|rar))$")
WEB = {"public", "htdocs", "www", "public_html", "static", "wwwroot", "dist"}


def mix(s: str) -> float:
    return -sum(p * math.log2(p) for p in (s.count(c) / len(s) for c in set(s)))


def hide(s: str) -> str:
    return s[:4] + "..." + s[-2:] + f" ({len(s)} characters)" if len(s) > 10 else s[:1] + "***"


def look(text: str):
    for name, pat in SHAPES:
        for m in re.finditer(pat, text):
            yield m.start(), name, hide(m[1] if m.lastindex else m[0])
    for m in NAMED.finditer(text):
        if not DUMMY.search(m[1]) and mix(m[1]) > 2.8:
            yield m.start(), "a password or key written into the code", hide(m[1])


def git(root: Path, *a: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, timeout=170, creationflags=0x08000000 if sys.platform == "win32" else 0).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not Path(plain[0]).is_dir():
        print(__doc__)
        raise SystemExit(2)
    root, rows = Path(plain[0]), []
    tracked = set(git(root, "ls-files").splitlines())
    if "staged" in o or "history" in o:
        log = git(root, "diff", "--cached", "-U0") if "staged" in o else git(root, "log", "-p", "--all", "-U0", "--no-color", "--format=commit %h %ad", "--date=short", "--", ".", ":!*.lock", ":!package-lock.json")
        if not log:
            raise SystemExit("git shows nothing (no repository, or nothing staged)")
        at, file, seen = "staged", "", set()
        for ln in log.splitlines():
            if ln.startswith("commit "):
                at = ln[7:]
            elif ln.startswith("+++ b/"):
                file = ln[6:]
                if BAD_FILES.search(file) and (file, "f") not in seen:
                    seen.add((file, "f"))
                    rows.append((f"{at} {file}", "a private file", ""))
            elif ln.startswith("+") and len(ln) < 3000:
                for _, what, short in look(ln[1:]):
                    if (file, short) not in seen:
                        seen.add((file, short))
                        rows.append((f"{at} {file}", what, short))
    else:
        for f in root.rglob("*"):
            rel = f.relative_to(root)
            if not f.is_file() or (wk.SKIP - {"dist"}) & set(rel.parts):
                continue
            name = rel.as_posix()
            if BAD_FILES.search(name):
                if name in tracked:
                    rows.append((name, "a private file is in git", "git rm --cached, .gitignore, new keys"))
                elif WEB & set(rel.parts[:-1]):
                    rows.append((name, "a private file lies in the public folder", "anyone can open it: move it out"))
                if ".env" in f.name and name not in tracked:
                    continue  # its own place for secrets
            if f.stat().st_size > 1_000_000 or f.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".woff2", ".zip", ".pdf", ".mp4", ".exe", ".lock"):
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            for pos, what, short in look(text):
                rows.append((f"{name}:{text.count(chr(10), 0, pos) + 1}", what, short))
        if (root / ".git").exists() and (root / ".env").is_file() and not git(root, "check-ignore", ".env").strip():
            rows.append((".env", "is not in .gitignore", "add it before the next commit"))
    for where, what, more in rows[:80]:
        print(f"- {where}: {what}" + (f"  {more}" if more else ""))
    print(f"\n{len(rows)} found" + (": make each key new at its service, then keep it in .env or the server's settings; in the code only its name" if rows else "")
          + ("" if "history" in o or not tracked else ". Older commits: --history"))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
