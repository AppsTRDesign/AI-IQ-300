"""A Linux server looked over in one connection: system, load, memory, disks, services that failed, what listens outside, updates, certificates, last errors.
Usage: <user@host[:port]> [--place name]   |   script   (prints the script, to run with the app's own connection: run ... | bash)

Reads only. Signs in with the user's own SSH (keys, agent, ~/.ssh/config); with a password: SERVER_PASSWORD. Things that need root are left out and named.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

SCRIPT = r"""
s() { printf '\n## %s\n' "$1"; }
s system; . /etc/os-release 2>/dev/null; echo "$PRETTY_NAME, $(uname -r), $(nproc) cores, $(uptime -p 2>/dev/null), user $(whoami)"
s load; cat /proc/loadavg; free -m | awk '/Mem|Swap/{print $1, $3 " of " $2 " MB used, " $7 " MB available"}'
s disk; df -hP -x tmpfs -x devtmpfs -x overlay -x squashfs 2>/dev/null | tail -n +2 | grep -vE ' /(snap|usr/src|usr/lib/wsl|mnt/wsl|init)' | awk '{print $6, $5, "used,", $4, "free"}'; df -iP -x tmpfs 2>/dev/null | awk 'NR>1 && $5+0>85 && $6 !~ /^\/(snap|usr\/src|mnt\/wsl)/{print "inodes:", $6, $5}'
s failed; systemctl --failed --no-legend --plain 2>/dev/null | awk '{print $1, $4}' | head -15
s services; systemctl list-units --type=service --state=running --no-legend --plain 2>/dev/null | awk '{print $1}' | grep -Ei 'nginx|apache|httpd|caddy|php|mysql|maria|postgres|redis|mongo|docker|node|pm2|gunicorn|uvicorn|supervisor|cron|fail2ban|ufw|firewalld' | tr '\n' ' '
s listening; (ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null) | awk 'NR>1{print $4, $6}' | sort -u | head -40
s firewall; (ufw status 2>/dev/null || sudo -n ufw status 2>/dev/null || sudo -n nft list ruleset 2>/dev/null | head -5 || echo "not readable without root") | head -12
s containers; docker ps --format '{{.Names}} {{.Status}} {{.Ports}}' 2>/dev/null | head -20
s updates; if command -v apt >/dev/null; then apt list --upgradable 2>/dev/null | grep -c upgradable; ls /var/run/reboot-required 2>/dev/null; elif command -v dnf >/dev/null; then dnf -q check-update 2>/dev/null | grep -c .; fi
s ssh; (sshd -T 2>/dev/null || sudo -n sshd -T 2>/dev/null || grep -hE '^(PermitRootLogin|PasswordAuthentication|Port)' /etc/ssh/sshd_config /etc/ssh/sshd_config.d/* 2>/dev/null) | grep -iE '^(permitrootlogin|passwordauthentication|port) '
s certificates; for f in /etc/letsencrypt/live/*/cert.pem; do [ -r "$f" ] && echo "$f $(openssl x509 -enddate -noout -in "$f")"; done
s web; for t in nginx apache2ctl; do command -v $t >/dev/null && ($t -t 2>&1 || sudo -n $t -t 2>&1) | tail -1; done; grep -rhoE '^\s*(server_name|ServerName)\s+[^;]+' /etc/nginx/sites-enabled /etc/nginx/conf.d /etc/apache2/sites-enabled 2>/dev/null | sort -u | head -15
s errors; journalctl -p err -n 12 --no-pager -o short-iso 2>/dev/null | cut -c1-200; tail -n 5 /var/log/nginx/error.log 2>/dev/null | cut -c1-200
s most; ps -eo pcpu,pmem,comm --sort=-pcpu 2>/dev/null | head -6
"""


def read(text: str) -> None:
    parts = {k: v.strip() for k, v in re.findall(r"## (\w+)\n(.*?)(?=\n## |\Z)", text, re.S)}
    print("\n".join(f"{k}: {v}" if "\n" not in v else f"{k}:\n  " + v.replace("\n", "\n  ") for k, v in parts.items() if v))
    warn = []
    cores = int(m[1]) if (m := re.search(r"(\d+) cores", parts.get("system", ""))) else 1
    if (m := re.match(r"[\d.]+ ([\d.]+)", parts.get("load", ""))) and float(m[1]) > cores:
        warn.append(f"load {m[1]} on {cores} cores")
    if (m := re.search(r"Mem: (\d+) of (\d+) MB used, (\d+)", parts.get("load", ""))) and int(m[3]) < int(m[2]) * 0.1:
        warn.append(f"only {m[3]} MB memory left")
    warn += [f"disk {a} is {b} % full" for a, b in re.findall(r"(\S+) (\d+)% used", parts.get("disk", "")) if int(b) > 85]
    if parts.get("failed"):
        warn.append("services that failed: " + ", ".join(x.split()[0] for x in parts["failed"].splitlines()))
    for ln in parts.get("listening", "").splitlines():
        if (m := re.match(r"(0\.0\.0\.0|\*|\[?::\]?):(\d+)", ln)) and m[2] in ("3306", "5432", "6379", "27017", "9200", "11211", "2375", "5984"):
            warn.append(f"port {m[2]} listens to the whole world (a database or Docker): bind it to 127.0.0.1")
    if re.search(r"(?i)permitrootlogin yes", parts.get("ssh", "")):
        warn.append("root may sign in over SSH with a password")
    elif re.search(r"(?i)passwordauthentication yes", parts.get("ssh", "")):
        warn.append("SSH accepts passwords: keys only is safer (keep a second session open while changing it)")
    if "reboot-required" in parts.get("updates", ""):
        warn.append("a restart is waiting after updates")
    if (m := re.match(r"(\d+)", parts.get("updates", ""))) and int(m[1]) > 20:
        warn.append(f"{m[1]} updates waiting")
    if warn:
        print("\nLOOK AT\n- " + "\n- ".join(dict.fromkeys(warn)))


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "script":
        sys.stdout.reconfigure(newline="\n")  # a \r would break it in bash
        print(SCRIPT.strip())
        return
    if plain[0] == "read":
        read(sys.stdin.read())
        return
    who, _, port = plain[0].partition(":")
    if who.startswith("-"):
        raise SystemExit("user@host")
    if pw := os.environ.get("SERVER_PASSWORD"):
        import paramiko
        c = paramiko.SSHClient()
        c.load_system_host_keys()  # an unknown server is refused: connect once with ssh and compare its fingerprint
        try:
            c.connect(who.split("@")[-1], int(port or 22), who.split("@")[0], pw, timeout=15)
            i, out, _ = c.exec_command("bash -s", timeout=60)
            i.write(SCRIPT)
            i.channel.shutdown_write()
            read(out.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            raise SystemExit(f"no connection: {e}") from None
        return
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=12", *(["-p", port] if port else []), who, "bash -s"], input=SCRIPT.encode(), capture_output=True, timeout=90)
    if not r.stdout:
        raise SystemExit("no connection: " + r.stderr.decode("utf-8", "replace").strip()[-400:])
    read(r.stdout.decode("utf-8", "replace"))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
