"""Installs the Colibri engine into data/bin/colibri (Settings > Modules, installer.py step "colibri").

Colibri (github.com/JustVugg/colibri, Apache-2.0) runs huge mixture-of-experts models by streaming experts from the
SSD (backend/app/llm/colibri.py starts it). This script brings only the engine, never a model (hundreds of GB; the
user's own `coli setup` / `coli convert`). Prints "PROGRESS <0..1> <detail>" lines for the installer's live bar.
Exit 0 = installed (or already there), 1 = failed.

The packages are the project's own GitHub releases; the size and SHA-256 are compared with SHA256SUMS.txt of the same
release before anything is unpacked. --variant cuda picks the NVIDIA build on Windows (default: by nvidia-smi).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("AIIQ_DATA") or ROOT / "data")
DEST = DATA / "bin" / "colibri"
API = "https://api.github.com/repos/JustVugg/colibri/releases/latest"


def progress(p: float, detail: str = "") -> None:
    print(f"PROGRESS {max(0.0, min(1.0, p)):.3f} {detail}", flush=True)


def suffix(variant: str) -> str:
    arm = platform.machine().lower() in ("arm64", "aarch64")
    if sys.platform == "win32":
        return "windows-x86_64-cuda.zip" if variant == "cuda" else "windows-x86_64.zip"
    if sys.platform == "darwin":
        return "macos-arm64.tar.gz"
    return f"linux-{'aarch64' if arm else 'x86_64'}.tar.gz"


def installed() -> dict:
    try:
        return json.loads((DEST / "install.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=("auto", "cpu", "cuda"), default="auto")
    a = ap.parse_args()
    variant = a.variant
    if variant == "auto":
        variant = "cuda" if sys.platform == "win32" and shutil.which("nvidia-smi") else "cpu"
    progress(0.02, "releases")
    tmp = Path(tempfile.mkdtemp(prefix="aiiq-colibri-"))
    try:
        with httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": "aiiq-setup"}) as c:
            rel = c.get(API).raise_for_status().json()
            tag, files = rel["tag_name"], {x["name"]: x for x in rel.get("assets") or []}
            asset = next((x for n, x in files.items() if n.endswith(suffix(variant))), None)
            if not asset or "SHA256SUMS.txt" not in files:
                print(f"no Colibri package for this platform ({suffix(variant)})", file=sys.stderr)
                return 1
            have = installed()
            if have.get("tag") == tag and have.get("variant") == variant and (DEST / "coli").is_file():
                progress(1.0, f"{tag} already installed")
                return 0
            sums = c.get(files["SHA256SUMS.txt"]["browser_download_url"]).raise_for_status().text
            want = next((ln.split()[0].lower() for ln in sums.splitlines()
                         if ln.split()[1:] and ln.split()[-1].lstrip("*") == asset["name"]), "")
            arch, h, got, total = tmp / asset["name"], hashlib.sha256(), 0, int(asset.get("size") or 0)
            with c.stream("GET", asset["browser_download_url"]) as r, open(arch, "wb") as f:
                r.raise_for_status()
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)
                    h.update(chunk)
                    got += len(chunk)
                    if total:
                        progress(0.05 + 0.8 * got / total, f"{got >> 20}/{total >> 20} MB")
        if not want or h.hexdigest() != want:
            print(f"checksum mismatch: {asset['name']}", file=sys.stderr)
            return 1
        progress(0.9, "unpacking")
        new = DEST.with_name("colibri.new")
        shutil.rmtree(new, ignore_errors=True)
        new.mkdir(parents=True)
        if arch.suffix == ".zip":
            with zipfile.ZipFile(arch) as z:
                z.extractall(new)
        else:
            with tarfile.open(arch) as t:
                t.extractall(new, filter="data")
        coli = next(iter(sorted(new.rglob("coli"), key=lambda p: len(p.parts))), None)
        if not coli:
            print(f"the coli launcher is not in {asset['name']}", file=sys.stderr)
            shutil.rmtree(new, ignore_errors=True)
            return 1
        old = DEST.with_name("colibri.old")
        shutil.rmtree(old, ignore_errors=True)
        if DEST.exists():
            try:
                DEST.rename(old)
            except OSError:
                print(f"{DEST} is in use (Colibri running?): stop it and run again", file=sys.stderr)
                shutil.rmtree(new, ignore_errors=True)
                return 1
        coli.parent.rename(DEST)  # some packages have one folder around the files
        shutil.rmtree(new, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
        (DEST / "install.json").write_text(json.dumps({"tag": tag, "variant": variant, "asset": asset["name"]}), encoding="utf-8")
        progress(1.0, f"{tag} ({variant})")
        print(f"Colibri {tag} ({variant}) installed: {DEST}")
        return 0
    except (httpx.HTTPError, KeyError, ValueError, OSError) as e:
        print(f"Colibri was not installed: {e}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
