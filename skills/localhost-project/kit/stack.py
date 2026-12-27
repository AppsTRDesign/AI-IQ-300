"""Reads a project folder and says what it is and how it runs: stacks with their evidence, the package manager its lock file
picks, scripts, the runtime versions it asks for next to the ones on this computer, env files to copy, the database it
expects, and the install and start commands (step 3 of the localhost-project skill in one call).
Usage: <project folder> [--json]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

SKIP = {"node_modules", ".git", ".venv", "venv", "vendor", "dist", "build", ".next", "target", "__pycache__", "bin", "obj"}
NODE_WEB = ("next", "nuxt", "vite", "@angular/core", "astro", "@sveltejs/kit", "svelte", "react-scripts", "gatsby", "remix",
            "express", "@nestjs/core", "fastify", "koa", "hono")


def read(f: Path) -> str:
    try:
        return f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def jload(f: Path) -> dict:
    try:
        d = json.loads(read(f))
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def have(cmd: list[str]) -> str:
    """The version a program on this computer gives, or ""."""
    exe = shutil.which(cmd[0])
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL)
        text = (out.stdout or out.stderr).strip().splitlines()
        return text[0][:80] if text else "found"
    except (OSError, subprocess.SubprocessError):
        return ""


def folders(root: Path, depth: int = 2):
    yield root
    if depth:
        for d in sorted(root.iterdir()) if root.is_dir() else []:
            if d.is_dir() and d.name not in SKIP and not d.name.startswith("."):
                yield from folders(d, depth - 1)


def node(d: Path, out: dict) -> None:
    pkg = jload(d / "package.json")
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    pm = ("pnpm" if (d / "pnpm-lock.yaml").exists() else "yarn" if (d / "yarn.lock").exists()
          else "bun" if (d / "bun.lockb").exists() or (d / "bun.lock").exists() else "npm")
    install = {"pnpm": "pnpm i --frozen-lockfile", "yarn": "yarn install --frozen-lockfile", "bun": "bun i",
               "npm": "npm ci" if (d / "package-lock.json").exists() else "npm install"}[pm]
    scripts = pkg.get("scripts", {})
    run = "npm run" if pm == "npm" else pm
    start = next((f"{run} {s}" for s in ("dev", "start", "serve", "preview") if s in scripts), "")
    kinds = [k for k in NODE_WEB if k in deps]
    out["apps"].append({"where": str(d), "stack": "Node" + (f" ({', '.join(kinds)})" if kinds else ""),
                        "install": install, "start": start, "scripts": {k: scripts[k] for k in list(scripts)[:12]},
                        "wants": {"node": (pkg.get("engines") or {}).get("node") or read(d / ".nvmrc").strip() or read(d / ".node-version").strip()}})
    if "prisma" in deps or (d / "prisma/schema.prisma").exists():
        m = re.search(r'provider\s*=\s*"(postgresql|mysql|sqlite|mongodb|sqlserver)"', read(d / "prisma/schema.prisma"))
        out["database"].append(f"Prisma {m.group(1) if m else ''}: npx prisma migrate dev".replace("  ", " "))


def python(d: Path, out: dict) -> None:
    req = read(d / "requirements.txt").lower() + read(d / "pyproject.toml").lower() + read(d / "Pipfile").lower()
    entry = next((f for f in ("app.py", "main.py", "wsgi.py", "asgi.py", "run.py", "server.py") if (d / f).exists()), "")
    if (d / "manage.py").exists():
        stack, start = "Django", "python manage.py migrate && python manage.py runserver 127.0.0.1:8000"
    elif "fastapi" in req:
        mod = entry[:-3] if entry else "main"
        stack, start = "FastAPI", f"uvicorn {mod}:app --host 127.0.0.1 --port 8000"
    elif "flask" in req:
        stack, start = "Flask", f"flask --app {entry[:-3] or 'app'} run --port 5000"
    elif "streamlit" in req:
        stack, start = "Streamlit", f"streamlit run {entry or 'app.py'}"
    elif "gradio" in req:
        stack, start = "Gradio", f"python {entry or 'app.py'}"
    else:
        stack, start = "Python", f"python {entry}" if entry else ""
    uv = (d / "uv.lock").exists()
    install = "uv sync" if uv else "python -m venv .venv, then .venv\\Scripts\\python -m pip install -r requirements.txt" if (d / "requirements.txt").exists() \
        else "python -m venv .venv, then .venv\\Scripts\\python -m pip install -e ."
    m = re.search(r'requires-python\s*=\s*"([^"]+)"', read(d / "pyproject.toml")) or re.search(r"(\d\.\d+)", read(d / ".python-version"))
    out["apps"].append({"where": str(d), "stack": stack, "install": install, "start": start, "wants": {"python": m.group(1) if m else ""}})


def php(d: Path, out: dict) -> None:
    c = jload(d / "composer.json")
    req = c.get("require", {})
    if (d / "artisan").exists():
        stack, start = "Laravel", "Windows: wsl_env action=site; else php artisan serve --port 8000"
        out["notes"].append("Laravel: php artisan key:generate after .env, php artisan migrate --seed")
    elif (d / "wp-config-sample.php").exists():
        stack, start = "WordPress", "Windows: wsl_env action=site copy=true; else php -S 127.0.0.1:8000"
    elif (d / "spark").exists():
        stack, start = "CodeIgniter", "php spark serve"
    elif (d / "bin/console").exists():
        stack, start = "Symfony", "php -S 127.0.0.1:8000 -t public"
    else:
        stack, start = "PHP", "php -S 127.0.0.1:8000" + (" -t public" if (d / "public").is_dir() else "")
    out["apps"].append({"where": str(d), "stack": stack, "install": "composer install" if c else "", "start": start,
                        "wants": {"php": req.get("php", "")}})


def detect(root: Path) -> dict:
    out: dict = {"folder": str(root), "apps": [], "database": [], "env_to_copy": [], "notes": [], "monorepo": []}
    for d in folders(root):
        if (d / "package.json").exists() and d.parent.name != "node_modules":
            node(d, out)
        if any((d / f).exists() for f in ("requirements.txt", "pyproject.toml", "manage.py", "Pipfile")):
            python(d, out)
        if (d / "composer.json").exists() or (d / "artisan").exists() or (d / "wp-config-sample.php").exists():
            php(d, out)
        if (d / "go.mod").exists():
            out["apps"].append({"where": str(d), "stack": "Go", "install": "go mod download", "start": "go run .",
                                "wants": {"go": (re.search(r"(?m)^go (\S+)", read(d / "go.mod")) or [None, ""])[1]}})
        if (d / "Cargo.toml").exists():
            out["apps"].append({"where": str(d), "stack": "Rust", "install": "cargo build", "start": "cargo run", "wants": {}})
        if list(d.glob("*.csproj")) or list(d.glob("*.sln")):
            out["apps"].append({"where": str(d), "stack": "ASP.NET Core", "install": "dotnet restore",
                                "start": "dotnet run --urls http://127.0.0.1:5000",
                                "wants": {"dotnet": (jload(d / "global.json").get("sdk") or {}).get("version", "")}})
        if (d / "Gemfile").exists():
            out["apps"].append({"where": str(d), "stack": "Rails" if (d / "config/routes.rb").exists() else "Ruby",
                                "install": "bundle install", "start": "bin/rails db:prepare && bin/rails s -p 3000", "wants": {}})
        if (d / "pom.xml").exists() or (d / "build.gradle").exists() or (d / "build.gradle.kts").exists():
            mvn = (d / "pom.xml").exists()
            out["apps"].append({"where": str(d), "stack": "Java", "install": "./mvnw -q dependency:resolve" if mvn else "./gradlew build -x test",
                                "start": "./mvnw spring-boot:run" if mvn else "./gradlew bootRun", "wants": {}})
        for c in ("docker-compose.yml", "docker-compose.yaml", "compose.yaml", "compose.yml"):
            if (d / c).exists():
                services = re.findall(r"(?m)^  ([\w-]+):\s*$", read(d / c))
                out["apps"].append({"where": str(d), "stack": f"Docker Compose ({', '.join(services[:8])})", "install": "Docker running",
                                    "start": "docker compose up -d --build", "wants": {}})
        for e in (".env.example", ".env.sample", ".env.dist", ".env.template"):
            if (d / e).exists() and not (d / ".env").exists():
                out["env_to_copy"].append(f"{d / e} -> {d / '.env'}")
            env = read(d / e) + read(d / ".env")
            if m := re.search(r"(?m)^DB_CONNECTION=(\w+)", env):
                out["database"].append(f"{d.name}: DB_CONNECTION={m.group(1)}")
            if m := re.search(r"(?m)^DATABASE_URL=['\"]?(\w+):", env):
                out["database"].append(f"{d.name}: DATABASE_URL {m.group(1)}")
        for m in ("pnpm-workspace.yaml", "turbo.json", "nx.json", "lerna.json"):
            if (d / m).exists():
                out["monorepo"].append(str(d / m))
    if not out["apps"] and any(root.glob("*.html")):
        out["apps"].append({"where": str(root), "stack": "static", "install": "", "start": "python -m http.server 8080", "wants": {}})
    wanted = {k for a in out["apps"] for k, v in a.get("wants", {}).items() if v} | {a["stack"].split()[0].lower() for a in out["apps"]}
    probes = {"node": ["node", "-v"], "python": ["python", "--version"], "php": ["php", "-v"], "go": ["go", "version"],
              "dotnet": ["dotnet", "--version"], "docker": ["docker", "--version"], "java": ["java", "-version"], "ruby": ["ruby", "-v"],
              "composer": ["composer", "--version"], "rust": ["cargo", "--version"]}
    need = {"laravel": "php", "wordpress": "php", "codeigniter": "php", "symfony": "php", "django": "python", "fastapi": "python",
            "flask": "python", "streamlit": "python", "gradio": "python", "asp.net": "dotnet", "rails": "ruby"}
    names = {need.get(w, w) for w in wanted} | ({"composer"} if any(a["install"] == "composer install" for a in out["apps"]) else set())
    out["this_computer"] = {n: have(probes[n]) or "not installed" for n in sorted(names) if n in probes}
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    root = Path(argv[0]).resolve()
    if not root.is_dir():
        print(f"no folder {root}")
        return 2
    r = detect(root)
    if "--json" in argv:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    if not r["apps"]:
        print(f"{root}: no known project markers (package.json, requirements.txt, composer.json, go.mod, *.csproj, compose.yaml ...)")
        return 1
    for a in r["apps"]:
        print(f"- {a['stack']} in {a['where']}")
        for k in ("install", "start"):
            if a.get(k):
                print(f"    {k}: {a[k]}")
        if a.get("scripts"):
            print("    scripts: " + ", ".join(f"{k}={v}"[:70] for k, v in a["scripts"].items()))
        if w := {k: v for k, v in a.get("wants", {}).items() if v}:
            print("    asks for: " + ", ".join(f"{k} {v}" for k, v in w.items()))
    for key, title in (("this_computer", "on this computer"), ("env_to_copy", "env files to copy"), ("database", "database"),
                       ("monorepo", "monorepo"), ("notes", "notes")):
        if r[key]:
            items = [f"{k} {v}" for k, v in r[key].items()] if isinstance(r[key], dict) else r[key]
            print(f"{title}: " + "; ".join(dict.fromkeys(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
