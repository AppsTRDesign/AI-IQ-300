r"""Installs or checks the agents the benchmark compares with AI IQ 300 (Windows).

    ..\..\.venv\Scripts\python.exe setup_agents.py            # check, install what is missing
    ..\..\.venv\Scripts\python.exe setup_agents.py --check    # only check

- Cline CLI and Continue CLI: npm (`npm install -g cline`, `npm install -g @continuedev/cli`).
- OpenCode: the CLI that ships with the OpenCode desktop app (opencode.ai); not installed here.
- Roo Code CLI: the official build from GitHub (RooCodeInc/Roo-Code, release cli-v<version>). It ships for macOS and
  Linux only; the CLI is JavaScript + wasm, so the Linux build runs on Windows' Node with:
    * its npm dependencies (the official install script does the same `npm install`);
    * a Windows ripgrep (rg.exe, copied from VS Code or found on PATH) in bin/ and node_modules/@vscode/ripgrep/bin;
    * bin/roo-win.mjs, a launcher that imports lib/index.js by file URL (the shipped one uses a POSIX path);
    * one added line in lib/index.js: the provider settings come from ROO_PROVIDER_SETTINGS when it is set, because
      the CLI has no flag for an OpenAI-compatible server's address. Nothing else in the program is changed.
  The release's SHA-256 is checked before anything is unpacked.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import httpx

ROO_VERSION = os.environ.get("AGB_ROO_VERSION", "0.1.17")
ROO_DIR = Path(os.environ.get("AGB_ROO_DIR") or Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "roo-cli")
OPENCODE = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "ai.opencode.desktop" / "resources" / "opencode-cli.exe"
CLINE = (Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "cline" / "node_modules" / "@cline"
         / "cli-windows-x64" / "bin" / "cline.exe")
PATCH_OLD = "function getProviderSettings(provider, apiKey, model) {\n  const config = { apiProvider: provider };"
PATCH_NEW = ("function getProviderSettings(provider, apiKey, model) {\n"
             "  if (process.env.ROO_PROVIDER_SETTINGS) return JSON.parse(process.env.ROO_PROVIDER_SETTINGS); "
             "// agb: OpenAI-compatible base URL (no CLI flag for it)\n"
             "  const config = { apiProvider: provider };")
LAUNCHER = """#!/usr/bin/env node
// Windows launcher for the Roo Code CLI (the official build ships for macOS / Linux only; the CLI itself is
// JavaScript + wasm, only ripgrep is native: bin/rg.exe is a Windows ripgrep).
import { fileURLToPath, pathToFileURL } from 'url';
import { dirname, join } from 'path';

const here = dirname(fileURLToPath(import.meta.url));
process.env.ROO_CLI_ROOT = join(here, '..');
process.env.ROO_EXTENSION_PATH = join(here, '..', 'extension');
process.env.ROO_RIPGREP_PATH = join(here, 'rg.exe');
await import(pathToFileURL(join(here, '..', 'lib', 'index.js')).href);
"""


def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=os.name == "nt")
    return (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr).strip() else ""


def find_rg() -> Path | None:
    if p := shutil.which("rg"):
        return Path(p)
    for root in (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code",
                 Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code"):
        hits = sorted(root.glob("**/@vscode/ripgrep*/bin/**/rg.exe")) if root.is_dir() else []
        if hits:
            return hits[0]
    return None


def install_roo() -> None:
    base = f"https://github.com/RooCodeInc/Roo-Code/releases/download/cli-v{ROO_VERSION}/roo-cli-linux-x64.tar.gz"
    print(f"Roo Code CLI {ROO_VERSION}: downloading {base}")
    data = httpx.get(base, follow_redirects=True, timeout=300).content
    want = httpx.get(base + ".sha256", follow_redirects=True, timeout=60).text.split()[0].lower()
    if hashlib.sha256(data).hexdigest() != want:
        sys.exit("Roo Code CLI: SHA-256 does not match the release's; nothing installed")
    tmp = ROO_DIR.with_name("roo-cli.new")
    shutil.rmtree(tmp, ignore_errors=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        tf.extractall(tmp, filter="data")
    src = next(tmp.iterdir())
    shutil.rmtree(ROO_DIR, ignore_errors=True)
    shutil.move(str(src), ROO_DIR)
    shutil.rmtree(tmp, ignore_errors=True)
    subprocess.run(["npm", "install", "--omit=dev", "--no-audit", "--no-fund"], cwd=ROO_DIR, check=True,
                   shell=os.name == "nt")
    rg = find_rg()
    if not rg:
        sys.exit("no Windows ripgrep (rg.exe) found: install VS Code or ripgrep, then run again")
    for dst in (ROO_DIR / "bin" / "rg.exe", ROO_DIR / "node_modules" / "@vscode" / "ripgrep" / "bin" / "rg.exe"):
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rg, dst)
    (ROO_DIR / "bin" / "roo-win.mjs").write_text(LAUNCHER, encoding="utf-8")
    idx = ROO_DIR / "lib" / "index.js"
    text = idx.read_text(encoding="utf-8")
    if PATCH_OLD not in text:
        sys.exit("Roo Code CLI: getProviderSettings changed in this version; the provider line cannot be added")
    idx.write_text(text.replace(PATCH_OLD, PATCH_NEW, 1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    missing = []
    print("cline:   ", run([str(CLINE), "--version"]) if CLINE.is_file() else "missing (npm install -g cline)")
    if not CLINE.is_file():
        missing.append("cline")
    print("opencode:", run([str(OPENCODE), "--version"]) if OPENCODE.is_file() else
          (run(["opencode", "--version"]) if shutil.which("opencode") else "missing (OpenCode desktop app)"))
    cn = shutil.which("cn")
    print("continue:", run(["cn", "--version"]) if cn else "missing")
    if not cn:
        missing.append("continue")
    roo_ok = (ROO_DIR / "bin" / "roo-win.mjs").is_file() and "ROO_PROVIDER_SETTINGS" in (
        (ROO_DIR / "lib" / "index.js").read_text(encoding="utf-8") if (ROO_DIR / "lib" / "index.js").is_file() else "")
    print("roo:     ", run(["node", str(ROO_DIR / "bin" / "roo-win.mjs"), "--version"]) if roo_ok else "missing")
    if not roo_ok:
        missing.append("roo")
    if a.check or not missing:
        return 1 if missing else 0
    if "cline" in missing:
        subprocess.run(["npm", "install", "-g", "cline"], check=True, shell=os.name == "nt")
    if "continue" in missing:
        subprocess.run(["npm", "install", "-g", "@continuedev/cli"], check=True, shell=os.name == "nt")
    if "roo" in missing:
        install_roo()
    return main_check()


def main_check() -> int:
    sys.argv = [sys.argv[0], "--check"]
    return main()


if __name__ == "__main__":
    sys.exit(main())
