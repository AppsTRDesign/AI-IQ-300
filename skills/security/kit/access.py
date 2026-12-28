"""Who can open what: every address of the project listed with its guard, or tried with each role on this computer.
Usage: list <project folder>  |  try <http://127.0.0.1:PORT> roles.json [--out table.md]  |  sample

list reads the routes of Laravel, Express, FastAPI, Flask, Django and plain PHP pages and marks those that change data or take a record's number without a
visible check. try sends each address as visitor, member, other member and admin and compares with what is expected; sample prints a roles.json. Only
localhost. It finds the commonest hole of all: signed in, but another person's record opens.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

SAMPLE = {"roles": {"visitor": {}, "member": {"cookie": "session=THE COOKIE OF USER 1"}, "other member": {"cookie": "session=THE COOKIE OF USER 2"}, "admin": {"cookie": "session=..."}},
          "requests": [{"name": "order 12 (user 1's)", "method": "GET", "path": "/orders/12", "allowed": ["member", "admin"]},
                       {"name": "change the price", "method": "POST", "path": "/admin/products/3", "data": {"price": "1"}, "allowed": ["admin"]}]}
GUARD = re.compile(r"auth|login|guard|permission|role|can:|policy|authorize|Depends\(\s*(?:get_)?(?:current|require|verify)|@login_required|IsAuthenticated|session\[|\$_SESSION|is_admin|isAdmin|requireUser|protect|middleware|csrf|jwt|oturum|yetki", re.I)
OWNER = re.compile(r"user_id|owner|author_id|customer_id|current_user|req\.user|auth\(\)->|Auth::|request\.user|\$_SESSION|uye_id|kullanici_id|->authorize|Gate::", re.I)
ROUTES = [("Laravel", (".php",), re.compile(r"Route::(get|post|put|patch|delete|any|resource|apiResource)\(\s*['\"]([^'\"]+)['\"](.*)")),
          ("Express", (".js", ".ts", ".mjs"), re.compile(r"\b(?:app|router|\w*[rR]outer)\.(get|post|put|patch|delete|all)\(\s*['\"`](/[^'\"`]*)['\"`](.*)")),
          ("Python", (".py",), re.compile(r"@\w+\.(route|get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"](.*)")), ("Django", (".py",), re.compile(r"\b(path)\(\s*['\"]([^'\"]*)['\"]\s*,(.*)"))]


def listing(root: Path) -> None:
    rows = []
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if not f.is_file() or wk.SKIP & set(rel.parts) or f.suffix not in (".php", ".js", ".ts", ".mjs", ".py") or f.stat().st_size > 600_000:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.split("\n")
        hit = False
        whole = bool(re.search(r"(?:router|app)\.use\(\s*(?:\w+,\s*)?\w*(?:auth|guard|require|protect)\w*", text, re.I) or re.search(r"APIRouter\([^)]*dependencies", text) or re.search(r"Route::(?:middleware|group)\([^)]*auth", text))
        for name, ends, pat in ROUTES:
            if f.suffix not in ends or name == "Django" and f.name != "urls.py":
                continue
            for i, ln in enumerate(lines):
                if m := pat.search(ln):
                    hit = True
                    body = "\n".join(lines[max(0, i - 3):i + 1] + [x for x in lines[i + 1:i + 30]][:next((n for n, x in enumerate(lines[i + 1:i + 30]) if pat.search(x)), 30)])
                    method = m[1].upper() if m[1] not in ("route", "path") else ("POST" if re.search(r"methods=.*POST", ln) else "GET")
                    rows.append((method, m[2], f"{rel.as_posix()}:{i + 1}", bool(GUARD.search(body)) or whole, bool(OWNER.search(body))))
        if not hit and f.suffix == ".php" and re.search(r"\$_(?:GET|POST|REQUEST)", text) and not re.search(r"\bclass\s+\w+", text):
            rows.append(("POST" if "$_POST" in text else "GET", "/" + rel.as_posix(), rel.as_posix(), bool(GUARD.search(text)), bool(OWNER.search(text))))
    if not rows:
        raise SystemExit("no routes found (Laravel, Express, FastAPI, Flask, Django and plain PHP pages are read)")
    risk = 0
    for method, path, at, guard, owner in sorted(rows, key=lambda r: (r[3], r[1])):
        note = []
        if not guard and (method not in ("GET", "HEAD") or re.search(r"admin|panel|yonetim|user|order|siparis|account|export|invoice|fatura", path, re.I)):
            note.append("NO CHECK SEEN: who may call it?")
        if re.search(r"[:{<]\w*id\b|\{\w+\}|:\w+|<int|\?id", path) and not owner:
            note.append("takes a record's number: is it checked whose it is?")
        risk += bool(note)
        print(f"{method:7}{path:42} {'guarded' if guard else 'open   '} {at}" + ("   <- " + " ".join(note) if note else ""))
    print(f"\n{len(rows)} addresses, {risk} to read. A check seen in the text may still be the wrong one: prove it with \"try\".")


def attempt(base: str, plan: dict, out: str) -> None:
    if not wk.is_local(base):
        raise SystemExit("Only for a site running on this computer.")
    roles, table, bad = plan["roles"], [], 0
    with wk.client(verify=False) as c:
        for q in plan["requests"]:
            row = [q.get("name") or q["path"]]
            for role, how in roles.items():
                head = {**({"Cookie": how["cookie"]} if how.get("cookie") else {}), **({"Authorization": how["authorization"]} if how.get("authorization") else {})}
                r = c.request(q.get("method", "GET"), base.rstrip("/") + q["path"], data=q.get("data"), json=q.get("json"), headers=head, follow_redirects=False)
                login = r.is_redirect and re.search(r"login|signin|giris", r.headers.get("location", ""), re.I) or r.status_code == 200 and re.search(r"type=[\"']password", r.text) is not None
                went = r.status_code < 400 and not login
                should = role in q["allowed"]
                bad += went != should
                row.append(f"{r.status_code}" + ("" if went == should else " HOLE" if went else " refused, but allowed"))
            table.append(row)
    heads = ["request", *roles]
    text = "\n".join("| " + " | ".join(r) + " |" for r in [heads, ["---"] * len(heads), *table])
    print(text + f"\n\n{bad} not as expected" + ("" if bad else ": every role gets exactly what it may"))
    if out:
        Path(out).write_text(text + "\n", encoding="utf-8")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if plain[:1] == ["sample"]:
        print(json.dumps(SAMPLE, ensure_ascii=False, indent=1))
    elif plain[:1] == ["list"] and len(plain) > 1 and Path(plain[1]).is_dir():
        listing(Path(plain[1]))
    elif plain[:1] == ["try"] and len(plain) > 2:
        attempt(plain[1], json.loads(Path(plain[2]).read_text(encoding="utf-8")), o.get("out", ""))
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
