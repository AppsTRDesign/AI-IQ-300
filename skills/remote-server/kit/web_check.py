"""A domain seen from outside: name servers' answers, certificate and its days left, redirects, status, time, compression, mail records.
Usage: <domain or https://address> [more ...]

One ordinary visit each, nothing is tried. For the page itself: seo/audit, site-test/crawl; for its protection: security/headers.
"""
from __future__ import annotations

import socket
import ssl
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402


def dns(name: str, kind: str) -> list[str]:
    import httpx
    try:
        r = httpx.get("https://cloudflare-dns.com/dns-query", params={"name": name, "type": kind}, headers={"accept": "application/dns-json"}, timeout=10).json()
        return [a["data"].strip('"') for a in r.get("Answer", []) if a["type"] == {"A": 1, "AAAA": 28, "CNAME": 5, "MX": 15, "TXT": 16, "NS": 2, "CAA": 257}[kind]]
    except (httpx.HTTPError, ValueError):
        return []


def main(argv: list[str]) -> None:
    plain, _ = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    import httpx
    for x in plain:
        host = urlsplit(x if "://" in x else "https://" + x).hostname or x
        warn = []
        print(f"\n{host}")
        a, six = dns(host, "A"), dns(host, "AAAA")
        print("address: " + (", ".join(a + six) or "none"))
        if not a and not six:
            print("LOOK AT\n- the name leads nowhere: A or CNAME record at the domain's provider")
            continue
        root = ".".join(host.split(".")[-2:]) if not host.endswith((".com.tr", ".co.uk", ".org.tr", ".net.tr", ".com.br", ".gov.tr", ".edu.tr")) else ".".join(host.split(".")[-3:])
        txt = dns(root, "TXT")
        mx = dns(root, "MX")
        print(f"name servers: {', '.join(sorted(dns(root, 'NS'))) or '-'}\nmail: {', '.join(mx) or 'none'}")
        if mx:
            if not any(t.startswith("v=spf1") for t in txt):
                warn.append("mail without SPF record: letters land in spam")
            if not any("v=DMARC1" in t for t in dns("_dmarc." + root, "TXT")):
                warn.append("mail without DMARC record")
        try:
            with socket.create_connection((host, 443), 10) as s, ssl.create_default_context().wrap_socket(s, server_hostname=host) as t:
                c = t.getpeercert()
                left = (datetime.fromtimestamp(ssl.cert_time_to_seconds(c["notAfter"]), timezone.utc) - datetime.now(timezone.utc)).days
                print(f"certificate: {dict(y[0] for y in c['issuer']).get('organizationName', '?')}, {left} days left, {t.version()}; for {', '.join(v for _, v in c.get('subjectAltName', ())[:5])}")
                if left < 20:
                    warn.append(f"the certificate ends in {left} days: does its renewal run?")
        except ssl.SSLCertVerificationError as e:
            warn.append(f"certificate not valid: {e.verify_message}")
        except OSError as e:
            warn.append(f"no https: {e}")
        for start in (f"http://{host}/", f"https://{'www.' + host if not host.startswith('www.') else host[4:]}/", x if "://" in x else f"https://{host}/"):
            try:
                t0 = time.time()
                r = httpx.get(start, follow_redirects=True, timeout=20, headers={"User-Agent": "Mozilla/5.0 (site check)", "Accept-Encoding": "gzip, br"})
                way = [f"{h.status_code} {h.headers.get('location', '')}" for h in r.history]
                print(f"{start} -> {' -> '.join(way + [f'{r.status_code} {r.url}'])}, {(time.time() - t0) * 1000:.0f} ms, {r.http_version}, {r.headers.get('content-encoding', 'not compressed')}, {r.headers.get('server', '')}")
                if start.startswith("http://") and r.url.scheme != "https":
                    warn.append("http does not lead to https")
                if len(r.history) > 2:
                    warn.append(f"{start}: {len(r.history)} redirects, one is enough")
                if r.status_code >= 400:
                    warn.append(f"{start} answers {r.status_code}")
                if "content-encoding" not in r.headers and len(r.content) > 20_000 and start.startswith("https://" + host):
                    warn.append("pages are sent uncompressed: gzip or brotli in the web server")
            except httpx.HTTPError as e:
                print(f"{start}: {type(e).__name__}")
        if warn:
            print("LOOK AT\n- " + "\n- ".join(dict.fromkeys(warn)))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
