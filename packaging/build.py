"""AI IQ 300 installer packages, one command (standard library only):

    python packaging/build.py            # every package this computer can build
    python packaging/build.py windows    # AI-IQ-300-Setup-<v>.exe   (Inno Setup 6: ISCC.exe)
    python packaging/build.py linux      # ai-iq-300_<v>_all.deb (dpkg-deb, here or in WSL) + AI-IQ-300-<v>-linux.run
    python packaging/build.py macos      # AI-IQ-300-<v>.pkg + AI-IQ-300-<v>.dmg   (pkgbuild / hdiutil: macOS only)

Every package holds exactly the clean release zip (docs/make_clean_zip.py): no chats, keys or user data. Packages go
to packages/ (never part of the zip). They copy the app and open the same setup wizard as install.bat / install.sh
(installer.py --wizard), so Python 3.12, Git, Node.js and the modules are set up the same way everywhere.
GitHub Actions builds Windows and Linux on every release tag (.github/workflows/packages.yml); macOS is built on a Mac."""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "packages"
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
NAME = "AI IQ 300"
EXEC = (".sh", ".command")  # files that keep the executable bit in the Linux / macOS packages


def log(msg: str) -> None:
    print(msg, flush=True)


def stage(work: Path) -> Path:
    """The clean release zip, unpacked: <work>/stage/AI IQ 300/."""
    zpath = work / "clean.zip"
    subprocess.run([sys.executable, str(ROOT / "docs" / "make_clean_zip.py"), str(zpath)], check=True)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(work / "stage")
    src = work / "stage" / NAME
    # nothing of this computer's data/ (keys, the WSL database password) ever goes into an installer
    shutil.rmtree(src / "data", ignore_errors=True)
    if not (src / "installer.py").is_file():
        raise SystemExit(f"stage failed: {src}")
    return src


# --- Windows ----------------------------------------------------------------------------------------------------------
def iscc() -> str:
    cands = [shutil.which("ISCC"), shutil.which("iscc")]
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if base:
            cands += [str(Path(base) / "Inno Setup 6" / "ISCC.exe"), str(Path(base) / "Programs" / "Inno Setup 6" / "ISCC.exe")]
    return next((c for c in cands if c and Path(c).is_file()), "")


def windows(src: Path, work: Path) -> Path | None:
    exe = iscc()
    if not exe:
        log("[skip] windows: Inno Setup 6 not found (winget install JRSoftware.InnoSetup)")
        return None
    subprocess.run([exe, "/Q", f"/DAppVersion={VERSION}", f"/DSrc={src}", f"/DOut={OUT}",
                    str(HERE / "windows" / "aiiq300.iss")], check=True)
    out = OUT / f"AI-IQ-300-Setup-{VERSION}.exe"
    log(f"[OK] {out.name} ({out.stat().st_size / 1e6:.1f} MB)")
    return out


# --- Linux ------------------------------------------------------------------------------------------------------------
def _mode(name: str, is_dir: bool) -> int:
    return 0o755 if is_dir or name.endswith(EXEC) or name.rsplit("/", 1)[-1] == "ai-iq-300" else 0o644


def _launcher(src_dir: str) -> bytes:
    return (HERE / "linux" / "ai-iq-300").read_text(encoding="utf-8").replace("@SRC@", src_dir).encode()


def _tar_tree(tar: tarfile.TarFile, folder: Path, arc: str) -> None:
    for p in sorted([folder, *folder.rglob("*")]):
        rel = arc if p == folder else f"{arc}/{p.relative_to(folder).as_posix()}"
        info = tar.gettarinfo(str(p), rel)
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        info.mode = _mode(rel, p.is_dir())
        if p.is_file():
            with p.open("rb") as f:
                tar.addfile(info, f)
        else:
            tar.addfile(info)


def _add_bytes(tar: tarfile.TarFile, name: str, data: bytes, mode: int = 0o644) -> None:
    info = tarfile.TarInfo(name)
    info.size, info.mode = len(data), mode
    tar.addfile(info, io.BytesIO(data))


def linux_run(src: Path) -> Path:
    """A self-extracting .run for any distribution: installs into ~/.local/share/ai-iq-300 (no root), adds the
    launcher, the menu entry and the icon, then opens the setup wizard."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        _tar_tree(tar, src, "app")
        _add_bytes(tar, "ai-iq-300", _launcher(""), 0o755)
        _add_bytes(tar, "ai-iq-300.desktop", (HERE / "linux" / "ai-iq-300.desktop").read_bytes())
        _add_bytes(tar, "ai-iq-300.png", (HERE / "assets" / "icon-256.png").read_bytes())
    head = f"""#!/bin/sh
# AI IQ 300 {VERSION} - self-extracting installer for Linux (no root needed).
#   sh AI-IQ-300-{VERSION}-linux.run          install or update, then open the setup wizard
set -e
DATA="${{XDG_DATA_HOME:-$HOME/.local/share}}"
APP="$DATA/ai-iq-300"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
LINE=$(awk '/^__ARCHIVE_BELOW__$/ {{print NR + 1; exit 0}}' "$0")
tail -n +"$LINE" "$0" | tar -xz -C "$TMP"
echo "AI IQ 300 {VERSION} -> $APP"
mkdir -p "$APP" "$HOME/.local/bin" "$DATA/applications" "$DATA/icons/hicolor/256x256/apps"
cp -a "$TMP/app/." "$APP/"
install -m 755 "$TMP/ai-iq-300" "$HOME/.local/bin/ai-iq-300"
install -m 644 "$TMP/ai-iq-300.desktop" "$DATA/applications/ai-iq-300.desktop"
install -m 644 "$TMP/ai-iq-300.png" "$DATA/icons/hicolor/256x256/apps/ai-iq-300.png"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DATA/applications" || true
echo "Start: ai-iq-300 (menu: AI IQ 300). Setup wizard now..."
exec "$HOME/.local/bin/ai-iq-300" --setup
exit 1
__ARCHIVE_BELOW__
""".encode()
    out = OUT / f"AI-IQ-300-{VERSION}-linux.run"
    out.write_bytes(head + buf.getvalue())
    os.chmod(out, 0o755)
    log(f"[OK] {out.name} ({out.stat().st_size / 1e6:.1f} MB)")
    return out


def _wsl_path(p: Path) -> str:
    r = subprocess.run(["wsl.exe", "-e", "wslpath", "-a", str(p).replace("\\", "/")], capture_output=True)
    return r.stdout.decode("utf-8", "replace").replace("\x00", "").strip()


def linux_deb(src: Path, work: Path) -> Path | None:
    """ai-iq-300_<v>_all.deb: the app in /opt/ai-iq-300 (read-only), /usr/bin/ai-iq-300, menu entry, icons."""
    root = work / "deb"
    opt = root / "opt" / "ai-iq-300"
    shutil.copytree(src, opt)
    (root / "usr" / "bin").mkdir(parents=True)
    (root / "usr" / "bin" / "ai-iq-300").write_bytes(_launcher("/opt/ai-iq-300"))
    apps = root / "usr" / "share" / "applications"
    apps.mkdir(parents=True)
    shutil.copy(HERE / "linux" / "ai-iq-300.desktop", apps)
    for size, f in (("256x256", "icon-256.png"), ("1024x1024", "icon.png")):
        d = root / "usr" / "share" / "icons" / "hicolor" / size / "apps"
        d.mkdir(parents=True)
        shutil.copy(HERE / "assets" / f, d / "ai-iq-300.png")
    kb = sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) // 1024
    (root / "DEBIAN").mkdir()
    (root / "DEBIAN" / "control").write_text(
        f"Package: ai-iq-300\nVersion: {VERSION}\nSection: devel\nPriority: optional\nArchitecture: all\n"
        f"Installed-Size: {kb}\nDepends: bash, coreutils, libnotify-bin, xdg-utils\nRecommends: python3, git, curl, nodejs, npm\n"
        "Maintainer: AppsTRDesign <74766936+AppsTRDesign@users.noreply.github.com>\n"
        "Homepage: https://github.com/AppsTRDesign/AI-IQ-300\n"
        "Description: Autonomous AI command center with local and cloud models\n"
        " AI IQ 300 writes, tests and runs code with local (Ollama, llama.cpp) and cloud models.\n"
        " Start it from the menu or with ai-iq-300; the first start opens the setup wizard,\n"
        " which installs Python 3.12, Node.js and the modules you pick into your home folder.\n",
        encoding="utf-8", newline="\n")
    (root / "DEBIAN" / "postinst").write_text(
        "#!/bin/sh\nset -e\ncommand -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q || true\n"
        "command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t /usr/share/icons/hicolor || true\n"
        "exit 0\n", encoding="utf-8", newline="\n")
    out = OUT / f"ai-iq-300_{VERSION}_all.deb"
    if shutil.which("dpkg-deb") and os.name != "nt":
        for p in [root, *root.rglob("*")]:
            rel = p.relative_to(root).as_posix()
            os.chmod(p, 0o755 if rel in ("DEBIAN/postinst",) else _mode(rel, p.is_dir()))
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(root), str(out)], check=True)
    elif os.name == "nt" and shutil.which("wsl.exe"):
        w_root, w_out = _wsl_path(root), _wsl_path(out)
        script = (f"set -e; T=$(mktemp -d); cp -r '{w_root}' \"$T/r\"; cd \"$T/r\"; "
                  "find . -type d -exec chmod 755 {} +; find . -type f -exec chmod 644 {} +; "
                  "find . -type f \\( -name '*.sh' -o -name '*.command' \\) -exec chmod 755 {} +; "
                  "chmod 755 usr/bin/ai-iq-300 DEBIAN/postinst; "
                  f"dpkg-deb --root-owner-group -Zxz --build \"$T/r\" \"$T/o.deb\" >/dev/null; cp \"$T/o.deb\" '{w_out}'; rm -rf \"$T\"")
        r = subprocess.run(["wsl.exe", "-e", "bash", "-c", script], capture_output=True)
        if r.returncode:
            log("[skip] linux .deb: " + (r.stderr or r.stdout).decode("utf-8", "replace").replace("\x00", "")[-400:])
            return None
    else:
        log("[skip] linux .deb: dpkg-deb not found")
        return None
    log(f"[OK] {out.name} ({out.stat().st_size / 1e6:.1f} MB)")
    return out


# --- macOS ------------------------------------------------------------------------------------------------------------
def macos(src: Path, work: Path) -> list[Path]:
    if sys.platform != "darwin":
        log("[skip] macos: pkgbuild / hdiutil run only on macOS (build it on a Mac)")
        return []
    app = work / "mac" / f"{NAME}.app"
    res = app / "Contents" / "Resources"
    shutil.copytree(src, res / "app")
    (app / "Contents" / "MacOS").mkdir(parents=True)
    exe = app / "Contents" / "MacOS" / NAME
    shutil.copy(HERE / "macos" / "launch.sh", exe)
    os.chmod(exe, 0o755)
    shutil.copy(HERE / "assets" / "icon.icns", res / "icon.icns")
    (app / "Contents" / "Info.plist").write_text(
        (HERE / "macos" / "Info.plist").read_text(encoding="utf-8").replace("@VERSION@", VERSION), encoding="utf-8")
    for p in (res / "app").rglob("*"):
        if p.suffix in EXEC:
            os.chmod(p, 0o755)
    pkg = OUT / f"AI-IQ-300-{VERSION}.pkg"
    subprocess.run(["pkgbuild", "--component", str(app), "--install-location", "/Applications",
                    "--identifier", "com.appstrdesign.aiiq300", "--version", VERSION, str(pkg)], check=True)
    dmg_dir = work / "dmg"
    dmg_dir.mkdir()
    shutil.copytree(app, dmg_dir / app.name, symlinks=True)
    os.symlink("/Applications", dmg_dir / "Applications")
    dmg = OUT / f"AI-IQ-300-{VERSION}.dmg"
    subprocess.run(["hdiutil", "create", "-volname", f"{NAME} {VERSION}", "-srcfolder", str(dmg_dir), "-ov",
                    "-format", "UDZO", str(dmg)], check=True)
    for p in (pkg, dmg):
        log(f"[OK] {p.name} ({p.stat().st_size / 1e6:.1f} MB)")
    return [pkg, dmg]


def main() -> int:
    want = set(sys.argv[1:]) or {"windows", "linux", "macos"}
    bad = want - {"windows", "linux", "macos"}
    if bad:
        print(__doc__)
        return 2
    OUT.mkdir(exist_ok=True)
    made: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="aiiq-pkg-") as tmp:
        work = Path(tmp)
        log(f"AI IQ 300 {VERSION}: staging the clean release")
        src = stage(work)
        if "windows" in want:
            made += [p for p in [windows(src, work)] if p]
        if "linux" in want:
            made += [p for p in [linux_deb(src, work), linux_run(src)] if p]
        if "macos" in want:
            made += macos(src, work)
    log(f"\n{len(made)} package(s) in {OUT}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
