"""A folder brought onto a server (or back) by SFTP or FTP: shows first what would change, keeps the old files, sends only what differs, checks what arrived.
Usage: <local folder> <sftp://user@host[:22]/path | ftps://user@host/path | ftp://...> [--go] [--back] [--delete] [--skip "*.log,cache/"]

Without --go it only shows the plan. Password or key from the environment: SERVER_PASSWORD, or SERVER_KEY (a key file), else the user's own SSH keys. Files that would be
replaced are first fetched into .server-backup/<time>/. --back: from the server to here. --delete also removes what is only on the other side (shown first).
.git, node_modules, .env, .venv and *.log never go along.
"""
from __future__ import annotations

import fnmatch
import ftplib
import hashlib
import os
import posixpath
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

NEVER = [".git/", "node_modules/", ".venv/", "venv/", "__pycache__/", ".env", ".env.*", "*.log", ".server-backup/", ".DS_Store", "Thumbs.db", ".idea/", ".vscode/", ".aiiq/"]


def skipped(rel: str, rules: list[str]) -> bool:
    parts = rel.split("/")
    return any((r.rstrip("/") in parts[:-1] or fnmatch.fnmatch(rel, r + "*")) if r.endswith("/") else fnmatch.fnmatch(parts[-1], r) or fnmatch.fnmatch(rel, r) for r in rules)


class Sftp:
    def __init__(self, u):
        import paramiko
        c = paramiko.SSHClient()
        c.load_system_host_keys()
        host, port = u.hostname, u.port or 22
        known = c.get_host_keys().lookup(host if port == 22 else f"[{host}]:{port}")
        if not known:
            t = paramiko.Transport((host, port))
            t.start_client(timeout=15)
            k = t.get_remote_server_key()
            t.close()
            import base64
            fp = base64.b64encode(hashlib.sha256(k.asbytes()).digest()).decode().rstrip("=")
            if os.environ.get("SERVER_FINGERPRINT", "").strip().removeprefix("SHA256:") != fp:
                raise SystemExit(f"this server is not known yet: {k.get_name()} SHA256:{fp}\nWhen the user confirms that it is theirs: set SERVER_FINGERPRINT=SHA256:{fp} and run again")
            c.get_host_keys().add(host if port == 22 else f"[{host}]:{port}", k.get_name(), k)
        try:
            c.connect(host, port, unquote(u.username or ""), os.environ.get("SERVER_PASSWORD") or None, key_filename=os.environ.get("SERVER_KEY") or None, timeout=15)
        except paramiko.AuthenticationException:
            raise SystemExit("the server refused the sign-in: SERVER_PASSWORD or SERVER_KEY") from None
        self.c, self.s = c, c.open_sftp()

    def tree(self, root: str) -> dict:
        out = {}

        def walk(d, pre):
            for e in self.s.listdir_attr(d):
                rel = pre + e.filename
                if stat.S_ISDIR(e.st_mode):
                    if not skipped(rel + "/x", NEVER):
                        walk(posixpath.join(d, e.filename), rel + "/")
                elif stat.S_ISREG(e.st_mode):
                    out[rel] = (e.st_size, e.st_mtime)
        try:
            walk(root, "")
        except FileNotFoundError:
            pass
        return out

    def mkdirs(self, d: str) -> None:
        if d in ("", "/"):
            return
        try:
            self.s.stat(d)
        except FileNotFoundError:
            self.mkdirs(posixpath.dirname(d))
            self.s.mkdir(d)

    def put(self, f: Path, to: str) -> None:
        self.mkdirs(posixpath.dirname(to))
        self.s.put(str(f), to + ".part")  # the size is checked by put
        self.s.posix_rename(to + ".part", to)
        t = f.stat().st_mtime
        self.s.utime(to, (t, t))

    def get(self, frm: str, f: Path) -> None:
        f.parent.mkdir(parents=True, exist_ok=True)
        self.s.get(frm, str(f))
        t = self.s.stat(frm).st_mtime
        os.utime(f, (t, t))

    def rm(self, p: str) -> None:
        self.s.remove(p)


class Ftp:
    def __init__(self, u):
        self.f = ftplib.FTP_TLS(timeout=20) if u.scheme == "ftps" else ftplib.FTP(timeout=20)
        self.f.encoding = "utf-8"
        self.f.connect(u.hostname, u.port or 21)
        try:
            self.f.login(unquote(u.username or ""), os.environ.get("SERVER_PASSWORD", ""))
        except ftplib.error_perm as e:
            raise SystemExit(f"the server refused the sign-in: {e}") from None
        if u.scheme == "ftps":
            self.f.prot_p()

    def tree(self, root: str) -> dict:
        out = {}

        def walk(d, pre):
            for n, a in list(self.f.mlsd(d or "/")):
                if n in (".", ".."):
                    continue
                if a["type"] == "dir" and not skipped(pre + n + "/x", NEVER):
                    walk(posixpath.join(d, n), pre + n + "/")
                elif a["type"] == "file":
                    out[pre + n] = (int(a["size"]), datetime.strptime(a["modify"][:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).timestamp())
        try:
            walk(root, "")
        except ftplib.error_perm:
            pass
        return out

    def put(self, f: Path, to: str) -> None:
        d = ""
        for p in posixpath.dirname(to).strip("/").split("/"):
            d += "/" + p
            try:
                self.f.mkd(d)
            except ftplib.error_perm:
                pass
        with open(f, "rb") as h:
            self.f.storbinary(f"STOR {to}", h)
        self.f.voidcmd("TYPE I")
        if self.f.size(to) != f.stat().st_size:
            raise SystemExit(f"{to} did not arrive whole")
        try:
            self.f.voidcmd(f"MFMT {datetime.fromtimestamp(f.stat().st_mtime, timezone.utc):%Y%m%d%H%M%S} {to}")
        except ftplib.error_perm:
            pass

    def get(self, frm: str, f: Path) -> None:
        f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "wb") as h:
            self.f.retrbinary(f"RETR {frm}", h.write)

    def rm(self, p: str) -> None:
        self.f.delete(p)


def main(argv: list[str]) -> None:
    flags = {k for k in ("--go", "--back", "--delete") if k in argv}
    plain, o = wk.args([a for a in argv if a not in flags])
    if len(plain) < 2 or "://" not in plain[1]:
        print(__doc__)
        raise SystemExit(2)
    here, u = Path(plain[0]), urlsplit(plain[1])
    root = unquote(u.path) or "/"
    if u.password:
        raise SystemExit("no password in the address: SERVER_PASSWORD in the environment")
    if root.rstrip("/") in ("", "/etc", "/usr", "/var", "/home", "/root", "/bin", "/lib", "/boot"):
        raise SystemExit(f"{root} is no project folder: name the exact one")
    if u.scheme not in ("sftp", "ftp", "ftps"):
        raise SystemExit("sftp://, ftps:// or ftp://")
    try:
        far = Sftp(u) if u.scheme == "sftp" else Ftp(u)
    except Exception as e:  # noqa: BLE001 - paramiko, ftplib and the net each have their own
        raise SystemExit(f"no connection to {u.hostname}: {e}") from None
    if u.scheme == "ftp":
        print("ftp is not encrypted: the password can be read on the way; ftps or sftp when the server has it")
    rules = NEVER + [x.strip() for x in o.get("skip", "").split(",") if x.strip()]
    mine = {r: (f.stat().st_size, f.stat().st_mtime) for f in here.rglob("*") if f.is_file() and not skipped(r := f.relative_to(here).as_posix(), rules)} if here.is_dir() else {}
    theirs = {k: v for k, v in far.tree(root).items() if not skipped(k, rules)}
    src, dst = (theirs, mine) if "--back" in flags else (mine, theirs)
    if not src:
        raise SystemExit("nothing to send: is the folder right?")
    new = [k for k in src if k not in dst]
    chg = [k for k in src if k in dst and (src[k][0] != dst[k][0] or src[k][1] > dst[k][1] + 2)]
    newer = [k for k in chg if dst[k][1] > src[k][1] + 2]
    only = [k for k in dst if k not in src]
    way = f"{u.hostname}:{root} -> {here}" if "--back" in flags else f"{here} -> {u.hostname}:{root}"
    print(f"{way}\nnew {len(new)}, changed {len(chg)}, the same {len(src) - len(new) - len(chg)}, only on the other side {len(only)}; {sum(src[k][0] for k in new + chg) / 1e6:.1f} MB")
    for say, ks in (("new", new), ("changed", chg), ("only there" + (", WILL BE DELETED" if "--delete" in flags else ", stays"), only)):
        if ks:
            print(f"{say}: " + ", ".join(ks[:15]) + (f" ... {len(ks) - 15} more" if len(ks) > 15 else ""))
    if newer:
        print("NEWER on the other side, somebody changed it there: " + ", ".join(newer[:10]))
    if "--go" not in flags:
        print("\nnothing was sent. With --go it happens" + ("; look at the newer ones first" if newer else ""))
        return
    kept = here / ".server-backup" / f"{datetime.now():%Y%m%d-%H%M%S}"
    for k in chg + (only if "--delete" in flags else []):
        if "--back" in flags:
            (kept / k).parent.mkdir(parents=True, exist_ok=True)
            (kept / k).write_bytes((here / k).read_bytes())
        else:
            far.get(posixpath.join(root, k), kept / k)
    for k in new + chg:
        far.get(posixpath.join(root, k), here / k) if "--back" in flags else far.put(here / k, posixpath.join(root, k))
    if "--delete" in flags:
        for k in only:
            (here / k).unlink() if "--back" in flags else far.rm(posixpath.join(root, k))
    print(f"\ndone: {len(new) + len(chg)} files" + (f", {len(only)} deleted" if "--delete" in flags else "") + (f"; the old ones are in {kept}" if kept.exists() else ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
