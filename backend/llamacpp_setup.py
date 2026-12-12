"""Installs llama.cpp's llama-server into data/bin/llama.cpp (KV plan layer 3: chat KV caches saved to disk).

Run by installer.py (step "llamacpp") and by the app (Settings). Prints "PROGRESS <0..1> <detail>" lines for the
installer's live bar. Exit 0 = installed (or already there), 1 = failed (the app works without it: Ollama stays).

The builds are llama.cpp's own GitHub releases (tags bNNNNN; the "latest" tag is not a build). The variant follows the
platform: Windows cpu-x64 / cpu-arm64, Linux ubuntu-x64 / ubuntu-arm64, macOS arm64 / x64. --variant vulkan picks the
Vulkan build instead (AMD / Intel GPUs that Ollama cannot use).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("AIIQ_DATA") or ROOT / "data")
DEST = DATA / "bin" / "llama.cpp"
API = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10"
EXE = "llama-server.exe" if os.name == "nt" else "llama-server"


def progress(p: float, detail: str = "") -> None:
    print(f"PROGRESS {max(0.0, min(1.0, p)):.3f} {detail}", flush=True)


def asset_pattern(variant: str) -> re.Pattern:
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    if sys.platform == "win32":
        kind = "vulkan" if variant == "vulkan" else "cpu"
        return re.compile(rf"^llama-b\d+-bin-win-{kind}-{arch}\.zip$")
    if sys.platform == "darwin":
        return re.compile(rf"^llama-b\d+-bin-macos-{arch}\.tar\.gz$")
    kind = "vulkan-" if variant == "vulkan" else ""
    return re.compile(rf"^llama-b\d+-bin-ubuntu-{kind}{arch}\.tar\.gz$")


def installed() -> dict:
    try:
        return json.loads((DEST / "install.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def server_path() -> Path | None:
    hits = sorted(DEST.rglob(EXE)) if DEST.is_dir() else []
    return hits[0] if hits else None


def version(exe: Path) -> str:
    try:
        out = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=30)
        text = (out.stdout or "") + (out.stderr or "")
        m = re.search(r"version:\s*(\S+)(?:\s*\(build\s*(\d+))?", text)  # "version: 1.1.1-dev (build 13145, ...)"
        if m:
            return f"{m.group(1)} b{m.group(2)}" if m.group(2) else m.group(1)
        return text.strip().splitlines()[-1][:80] if text.strip() else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=("cpu", "vulkan"), default="cpu")
    ap.add_argument("--force", action="store_true", help="download again even when the same build is there")
    a = ap.parse_args()
    progress(0.02, "releases")
    headers = {"User-Agent": "aiiq-setup", "Accept": "application/vnd.github+json"}
    try:
        with httpx.Client(timeout=60, follow_redirects=True, headers=headers) as c:
            releases = c.get(API).raise_for_status().json()
            pat = asset_pattern(a.variant)
            pick = next(((r["tag_name"], x) for r in releases if re.fullmatch(r"b\d+", r.get("tag_name") or "")
                         for x in r.get("assets") or [] if pat.match(x["name"])), None)
            if not pick:
                print(f"no llama.cpp build for this platform ({pat.pattern})", file=sys.stderr)
                return 1
            tag, asset = pick
            have = installed()
            if not a.force and have.get("tag") == tag and have.get("variant") == a.variant and server_path():
                progress(1.0, f"{tag} already installed")
                print(f"llama-server {tag} ({a.variant}) already installed: {server_path()}")
                return 0
            tmp = Path(tempfile.mkdtemp(prefix="aiiq-llamacpp-"))
            arch_file = tmp / asset["name"]
            total = int(asset.get("size") or 0)
            got = 0
            with c.stream("GET", asset["browser_download_url"]) as r, open(arch_file, "wb") as f:
                r.raise_for_status()
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        progress(0.05 + 0.8 * got / total, f"{got >> 20}/{total >> 20} MB")
    except httpx.HTTPError as e:
        print(f"download failed: {e}", file=sys.stderr)
        return 1
    progress(0.88, "unpacking")
    new = DEST.with_name("llama.cpp.new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    if arch_file.suffix == ".zip":
        with zipfile.ZipFile(arch_file) as z:
            z.extractall(new)
    else:
        with tarfile.open(arch_file) as t:
            t.extractall(new, filter="data")
    shutil.rmtree(tmp, ignore_errors=True)
    exe = next(iter(sorted(new.rglob(EXE))), None)
    if not exe:
        print(f"{EXE} not found in {asset['name']}", file=sys.stderr)
        shutil.rmtree(new, ignore_errors=True)
        return 1
    if os.name != "nt":
        exe.chmod(0o755)
    ver = version(exe)
    if not ver:
        print(f"{EXE} does not start (missing runtime libraries?)", file=sys.stderr)
        shutil.rmtree(new, ignore_errors=True)
        return 1
    # The new build replaces the old one only once it starts: a server still running keeps its files until then.
    old = DEST.with_name("llama.cpp.old")
    shutil.rmtree(old, ignore_errors=True)
    if DEST.exists():
        try:
            DEST.rename(old)
        except OSError:
            print(f"{DEST} is in use (llama-server running?): stop it and run again", file=sys.stderr)
            shutil.rmtree(new, ignore_errors=True)
            return 1
    new.rename(DEST)
    shutil.rmtree(old, ignore_errors=True)
    (DEST / "install.json").write_text(json.dumps({"tag": tag, "variant": a.variant, "asset": asset["name"],
                                                   "version": ver}), encoding="utf-8")
    progress(1.0, f"{tag} ({a.variant})")
    print(f"llama-server {tag} ({a.variant}) installed: {server_path()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
