"""What a running site tells and protects: security headers, cookies, https, certificate, files that should not be open. A few plain requests, no attack.
Usage: <http://address> [--write nginx|apache|php|express]

Only for sites the user owns or may check. Rates each header for this very page (scripts and styles it really uses), looks at sign-in cookies, asks for
well-known private files (.env, .git/config, backups) by their status and first bytes. --write prints the settings that put it right.
"""
from __future__ import annotations

import re
import socket
import ssl
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

FILES = {"/.env": r"(?m)^[A-Z_]+=", "/.git/config": r"\[core\]", "/.git/HEAD": r"^ref: ", "/composer.lock": r"\"packages\"", "/phpinfo.php": r"phpinfo\(\)|PHP Version", "/backup.sql": r"(?i)insert into|create table",
         "/db.sql": r"(?i)insert into|create table", "/.DS_Store": r"Bud1", "/wp-config.php.bak": r"DB_PASSWORD", "/server-status": r"Apache Server Status", "/storage/logs/laravel.log": r"\[\d{4}-"}


def want(p: wk.Page) -> dict[str, str]:
    host = urlsplit(p.final).netloc
    src: dict[str, set] = {"script": set(), "style": set(), "img": set(), "font": set(), "frame": set()}
    for kind, pat in (("script", r"<script[^>]+src=[\"']([^\"']+)"), ("style", r"<link[^>]+stylesheet[^>]+href=[\"']([^\"']+)"), ("img", r"<img[^>]+src=[\"']([^\"']+)"), ("frame", r"<iframe[^>]+src=[\"']([^\"']+)")):
        for u in re.findall(pat, p.html):
            h = urlsplit(urljoin(p.final, u)).netloc
            if h and h != host:
                src[kind].add("https://" + h)
    if any("fonts.googleapis" in x for x in src["style"]):
        src["font"].add("https://fonts.gstatic.com")
    inline = re.search(r"<script(?![^>]+src=)(?![^>]*ld\+json)[^>]*>\s*\S", p.html, re.I) or re.search(r"\son\w+=[\"']", p.html, re.I)
    csp = ["default-src 'self'", "script-src 'self'" + "".join(" " + x for x in sorted(src["script"])), "style-src 'self' 'unsafe-inline'" + "".join(" " + x for x in sorted(src["style"])),
           "img-src 'self' data: https:", "font-src 'self'" + "".join(" " + x for x in sorted(src["font"])), "frame-src " + (" ".join(sorted(src["frame"])) or "'none'"), "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'self'"]
    out = {"Content-Security-Policy": "; ".join(csp), "X-Content-Type-Options": "nosniff", "Referrer-Policy": "strict-origin-when-cross-origin", "Permissions-Policy": "camera=(), microphone=(), geolocation=()"}
    if p.final.startswith("https"):
        out["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if inline:
        out["_note"] = "the page has scripts inside its HTML: move them into a file (or give each a nonce), else the policy stops them. Try it first as Content-Security-Policy-Report-Only."
    return out


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not wk.is_url(plain[0]):
        print(__doc__)
        raise SystemExit(2)
    rows = []
    with wk.client() as c:
        p = wk.get(c, plain[0])
        if not p.status:
            raise SystemExit(f"no answer: {p.error}")
        need, u = want(p), urlsplit(p.final)
        base = f"{u.scheme}://{u.netloc}"
        for k, v in need.items():
            if k == "_note":
                continue
            have = p.headers.get(k.lower(), "")
            if not have:
                rows.append((2 if k in ("Content-Security-Policy", "Strict-Transport-Security") else 3, f"{k} is missing", "site", v))
            elif k == "Content-Security-Policy" and re.search(r"script-src[^;]*('unsafe-inline'|\*(\s|;|$))", have) and "nonce-" not in have:
                rows.append((2, "the policy lets any script run", "site", "script-src without 'unsafe-inline' and *"))
        if "frame-ancestors" not in p.headers.get("content-security-policy", "") and not p.headers.get("x-frame-options"):
            rows.append((2, "other sites may frame this page (clicks can be stolen)", "site", "frame-ancestors 'self'"))
        for h in ("server", "x-powered-by", "x-aspnet-version"):
            if re.search(r"\d", p.headers.get(h, "")):
                rows.append((3, f"{h} tells the version: {p.headers[h]}", "site", "server_tokens off / ServerTokens Prod / expose_php Off"))
        for ck in c.get(p.final).headers.get_list("set-cookie"):
            name, low = ck.split("=")[0], ck.lower()
            miss = [x for x, gone in (("HttpOnly", "httponly" not in low), ("Secure", "secure" not in low and u.scheme == "https"), ("SameSite", "samesite" not in low)) if gone]
            if miss:
                rows.append((1 if re.search(r"sess|auth|token|remember|login", name, re.I) and "HttpOnly" in miss and not re.search("xsrf|csrf", name, re.I) else 3, f"cookie {name} without {', '.join(miss)}", "site", "HttpOnly; Secure; SameSite=Lax"))
        for path, sign in FILES.items():
            try:
                r = c.get(base + path)
                if r.status_code == 200 and re.search(sign, r.text[:4000]):
                    rows.append((1, f"{path} is open to everyone", base, "close it now, make every key in it new"))
            except Exception:  # noqa: BLE001
                continue
        for d in ("/uploads/", "/images/", "/storage/", "/backup/"):
            try:
                if "Index of /" in c.get(base + d).text[:600]:
                    rows.append((2, f"{d} lists its files", base, "autoindex off / Options -Indexes"))
            except Exception:  # noqa: BLE001
                continue
        if u.scheme == "http" and not wk.is_local(base):
            rows.append((1, "no https: passwords travel readable", base, "a certificate (Let's Encrypt), 301 from http"))
        elif u.scheme == "https":
            try:
                with socket.create_connection((u.hostname, u.port or 443), 8) as s, ssl.create_default_context().wrap_socket(s, server_hostname=u.hostname) as t:
                    left = (ssl.cert_time_to_seconds(t.getpeercert()["notAfter"]) - time.time()) / 86400
                    print(f"certificate: {left:.0f} days left, {t.version()}")
                    if left < 15:
                        rows.append((1 if left < 5 else 2, f"the certificate ends in {left:.0f} days", base, "renew it, let it renew itself (certbot renew)"))
            except (OSError, ssl.SSLError) as e:
                rows.append((1, f"the certificate is not accepted: {str(e)[:80]}", base, "the whole chain, the right name"))
    print(f"{p.final}: {p.status}")
    wk.report(rows)
    if not rows:
        print("nothing missing")
    if need.get("_note"):
        print("\nNOTE: " + need["_note"])
    kind = o.get("write")
    if kind:
        h = {k: v for k, v in need.items() if k != "_note"}
        print("\n" + "\n".join({"nginx": lambda k, v: f'add_header {k} "{v}" always;', "apache": lambda k, v: f'Header always set {k} "{v}"', "php": lambda k, v: f'header("{k}: {v}");',
                                "express": lambda k, v: f'res.setHeader("{k}", "{v}");'}.get(kind, lambda k, v: f"{k}: {v}")(k, v) for k, v in h.items()))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
