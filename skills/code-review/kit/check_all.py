"""Every certain fault of a project in one go, each language with its own checker: syntax and undefined names, type errors, broken JSON / YAML, missing local files, secrets.
Usage: <project folder> [--deep] [--only py,js,ts,php,go,json,html,secrets]

Python: ruff F + E9 (undefined names, unused imports, syntax), else py_compile. JavaScript: node --check. TypeScript: tsc --noEmit
when the project has typescript. PHP: php -l. Go: go vet. JSON and YAML: parsed. HTML: src / href to local files that do not exist.
Secrets: keys and private keys written into files. --deep adds cargo check and eslint when the project has them. Only faults are
printed (file:line: what), then one line per checker; exit code 1 when there is any.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKIP = {"node_modules", ".git", ".venv", "venv", "env", "dist", "build", "__pycache__", ".next", "target", "vendor", ".aiiq", ".tmp",
        ".mypy_cache", ".ruff_cache", ".pytest_cache", "coverage", ".gradle", "Pods", ".dart_tool", "out"}
SECRET = re.compile(r"(AKIA[0-9A-Z]{16}|sk-(?:proj-|ant-)?[A-Za-z0-9_\-]{24,}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|AIza[0-9A-Za-z_\-]{35}"
                    r"|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|nvapi-[A-Za-z0-9_\-]{30,})")


def files(root: Path, *exts: str) -> list[Path]:
    out = []
    for p in root.rglob("*"):
        if p.suffix.lower() in exts and p.is_file() and not (set(p.relative_to(root).parts[:-1]) & SKIP):
            out.append(p)
    return out


def run(cmd: list[str], cwd: Path, timeout: int = 600) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           shell=sys.platform == "win32" and not Path(cmd[0]).suffix)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, f"{type(e).__name__}: {e}"


def main(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        raise SystemExit(2)
    root = Path(argv[0]).resolve()
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    deep = "--deep" in argv
    found: list[str] = []
    done: list[str] = []

    def want(k):
        return only is None or k in only

    def rel(p: Path) -> str:
        return str(p.relative_to(root)) if p.is_absolute() and p.is_relative_to(root) else str(p)
    py = files(root, ".py")
    if py and want("py"):
        code, out = run([sys.executable, "-m", "ruff", "check", "--select", "F,E9", "--output-format", "concise", "--no-cache", "."], root)
        if "No module named ruff" in out or code == -1:
            import py_compile
            bad = 0
            for f in py:
                try:
                    py_compile.compile(str(f), doraise=True)
                except py_compile.PyCompileError as e:
                    found.append(f"{rel(f)}: {str(e.exc_value).splitlines()[-1]}")
                    bad += 1
            done.append(f"python: {len(py)} files compiled, {bad} with syntax errors (ruff is not installed: undefined names are not checked)")
        else:
            rows = [x for x in out.splitlines() if re.match(r".+:\d+:\d+: [A-Z]+\d+", x)]
            found += rows
            done.append(f"python (ruff F,E9): {len(py)} files, {len(rows)} faults")
    js = [f for f in files(root, ".js", ".mjs", ".cjs") if not f.name.endswith(".min.js")]
    if js and want("js") and shutil.which("node"):
        bad = 0
        for f in js[:400]:
            code, out = run(["node", "--check", str(f)], root, 60)
            if code:
                line = next((x for x in out.splitlines() if re.search(r"Error", x)), out.splitlines()[-1] if out else "")
                at = re.search(r":(\d+)", out.splitlines()[0]) if out else None
                found.append(f"{rel(f)}:{at[1] if at else '?'}: {line.strip()}")
                bad += 1
        done.append(f"javascript (node --check): {min(len(js), 400)} files, {bad} with syntax errors")
    if want("ts") and (root / "tsconfig.json").is_file() and (root / "node_modules/typescript").is_dir():
        code, out = run([str(root / "node_modules/.bin/tsc") + (".cmd" if sys.platform == "win32" else ""), "--noEmit", "-p", "."], root)
        rows = [x for x in out.splitlines() if re.search(r"error TS\d+", x)]
        found += rows
        done.append(f"typescript (tsc --noEmit): {len(rows)} errors")
    php = files(root, ".php")
    if php and want("php") and shutil.which("php"):
        bad = 0
        for f in php[:400]:
            code, out = run(["php", "-l", str(f)], root, 60)
            if code:
                found.append(f"{rel(f)}: " + next((x for x in out.splitlines() if "error" in x.lower()), out)[:200])
                bad += 1
        done.append(f"php (php -l): {min(len(php), 400)} files, {bad} with errors")
    if want("go") and (root / "go.mod").is_file() and shutil.which("go"):
        code, out = run(["go", "vet", "./..."], root)
        rows = [x for x in out.splitlines() if re.match(r".+\.go:\d+", x)]
        found += rows
        done.append(f"go vet: {len(rows)} faults")
    if want("json") or want("yaml"):
        bad = 0
        js_files = [f for f in files(root, ".json") if f.name not in ("package-lock.json",) and "tsconfig" not in f.name]
        for f in js_files:
            try:
                json.loads(f.read_text(encoding="utf-8-sig"))
            except (ValueError, UnicodeDecodeError) as e:
                found.append(f"{rel(f)}:{getattr(e, 'lineno', '?')}: broken JSON - {str(e).split(':')[0]}")
                bad += 1
        ym = files(root, ".yml", ".yaml")
        try:
            import yaml
            for f in ym:
                try:
                    list(yaml.safe_load_all(f.read_text(encoding="utf-8")))
                except yaml.YAMLError as e:
                    mark = getattr(e, "problem_mark", None)
                    found.append(f"{rel(f)}:{mark.line + 1 if mark else '?'}: broken YAML - {getattr(e, 'problem', e)}")
                    bad += 1
        except ImportError:
            ym = []
        if js_files or ym:
            done.append(f"json / yaml: {len(js_files) + len(ym)} files, {bad} broken")
    html = files(root, ".html", ".htm")
    if html and want("html"):
        bad = 0
        for f in html:
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for ref in re.findall(r"""(?:src|href)\s*=\s*["']([^"'#?]+)""", line):
                    if re.match(r"^(?:[a-z]+:|//|\{|\$|<)", ref, re.I) or "{{" in ref:
                        continue
                    target = (root / ref.lstrip("/")) if ref.startswith("/") else (f.parent / ref)
                    if not target.exists():
                        found.append(f"{rel(f)}:{n}: {ref} does not exist")
                        bad += 1
        done.append(f"html: {len(html)} pages, {bad} links to missing local files")
    if want("secrets"):
        hits = 0
        for f in files(root, ".py", ".js", ".ts", ".tsx", ".jsx", ".php", ".go", ".java", ".kt", ".json", ".yml", ".yaml", ".env", ".ini",
                       ".toml", ".cfg", ".html", ".sh", ".ps1", ".rb", ".cs", ".swift", ".dart", ".txt", ".md"):
            if f.name == ".env.example":
                continue
            try:
                for n, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    if m := SECRET.search(line):
                        found.append(f"{rel(f)}:{n}: a secret is written here ({m[0][:6]}...): move it to an environment variable")
                        hits += 1
            except OSError:
                pass
        envs = [p for p in root.glob(".env*") if p.name not in (".env.example", ".env.sample")]
        ign = (root / ".gitignore").read_text(encoding="utf-8", errors="ignore") if (root / ".gitignore").is_file() else ""
        if envs and ".env" not in ign:
            found.append(f"{envs[0].name}: not in .gitignore, it would be published with the code")
            hits += 1
        done.append(f"secrets: {hits} found")
    if deep:
        if (root / "Cargo.toml").is_file() and shutil.which("cargo"):
            code, out = run(["cargo", "check", "--quiet", "--message-format", "short"], root, 1200)
            rows = [x for x in out.splitlines() if re.search(r"^.+:\d+:\d+: error", x)]
            found += rows
            done.append(f"cargo check: {len(rows)} errors")
        if any((root / n).exists() for n in ("eslint.config.js", "eslint.config.mjs", ".eslintrc.json", ".eslintrc.js", ".eslintrc.cjs")) \
                and (root / "node_modules/.bin").is_dir():
            code, out = run([str(root / "node_modules/.bin/eslint") + (".cmd" if sys.platform == "win32" else ""), ".", "--quiet", "-f", "unix"], root)
            rows = [x for x in out.splitlines() if re.match(r".+:\d+:\d+:", x)]
            found += rows
            done.append(f"eslint (errors only): {len(rows)}")
    print(f"{len(found)} faults in {root.name}" + (":" if found else ""))
    for x in found[:300]:
        print("  " + x.replace(str(root) + "\\", "").replace(str(root) + "/", ""))
    if len(found) > 300:
        print(f"  ... and {len(found) - 300} more")
    print("checked: " + ("; ".join(done) if done else "nothing this tool knows was found"))
    raise SystemExit(1 if found else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
