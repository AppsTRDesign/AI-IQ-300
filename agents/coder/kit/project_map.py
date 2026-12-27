"""A project understood in one look: languages, frameworks, how to run, build and test it, where it starts, the folder tree, the biggest files and the settings it reads.
Usage: <project folder> [--depth 3]

Reads package.json, pyproject / requirements, composer.json, go.mod, Cargo.toml, pubspec.yaml, Gradle, .csproj, Dockerfile and
docker-compose, Makefile; finds entry points (main.py, app.py, manage.py, server.js, src/main.*, index.html ...) and the environment
variables the code reads (os.environ / getenv / process.env / import.meta.env). node_modules, .venv, dist, build and such are left out.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

SKIP = {"node_modules", ".git", ".venv", "venv", "env", "dist", "build", "__pycache__", ".next", "target", "vendor", ".aiiq", ".tmp",
        ".mypy_cache", ".ruff_cache", ".pytest_cache", "coverage", ".gradle", "Pods", ".dart_tool", ".idea", ".vscode", "out", ".nuxt"}
LANG = {".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".jsx": "React JSX", ".ts": "TypeScript", ".tsx": "React TSX",
        ".vue": "Vue", ".svelte": "Svelte", ".php": "PHP", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
        ".dart": "Dart", ".cs": "C#", ".cpp": "C++", ".c": "C", ".rb": "Ruby", ".html": "HTML", ".css": "CSS", ".scss": "SCSS", ".sql": "SQL",
        ".sh": "Shell", ".ps1": "PowerShell", ".blade.php": "Blade"}
FRAMEWORKS = {"react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt", "svelte": "Svelte", "@angular/core": "Angular", "vite": "Vite",
              "express": "Express", "fastify": "Fastify", "@nestjs/core": "NestJS", "electron": "Electron", "react-native": "React Native",
              "expo": "Expo", "tailwindcss": "Tailwind", "prisma": "Prisma", "vitest": "Vitest", "jest": "Jest", "playwright": "Playwright",
              "fastapi": "FastAPI", "django": "Django", "flask": "Flask", "sqlalchemy": "SQLAlchemy", "pytest": "pytest", "streamlit": "Streamlit",
              "laravel/framework": "Laravel", "symfony/": "Symfony", "gin-gonic": "Gin", "actix-web": "Actix", "axum": "Axum", "flutter": "Flutter"}
ENTRY = ["main.py", "app.py", "manage.py", "run.py", "server.py", "wsgi.py", "asgi.py", "server.js", "index.js", "app.js", "main.go",
         "src/main.ts", "src/main.tsx", "src/main.js", "src/index.ts", "src/index.tsx", "src/index.js", "src/App.tsx", "src/App.jsx", "src/App.vue",
         "index.html", "index.php", "artisan", "src/main.rs", "lib/main.dart", "Program.cs", "public/index.php"]


def walk(root: Path):
    for p in root.iterdir():
        if p.name in SKIP or (p.name.startswith(".") and p.name not in (".env.example", ".github")):
            continue
        if p.is_dir():
            yield from walk(p)
        elif p.is_file():
            yield p


def main(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        raise SystemExit(2)
    root = Path(argv[0]).resolve()
    depth = int(argv[argv.index("--depth") + 1]) if "--depth" in argv else 3
    all_files = list(walk(root))
    langs, lines, sizes, envs, deps_found = Counter(), Counter(), [], set(), set()
    for f in all_files:
        lang = LANG.get(f.suffix.lower())
        size = f.stat().st_size
        sizes.append((size, f))
        if lang and size < 2_000_000:
            text = f.read_text(encoding="utf-8", errors="ignore")
            langs[lang] += 1
            lines[lang] += text.count("\n") + 1
            envs.update(re.findall(r"""(?:os\.environ(?:\.get)?\(?\[?|getenv\(|process\.env\.|import\.meta\.env\.|env\()["']?([A-Z][A-Z0-9_]{2,})""", text))
    print(f"{root.name}: {len(all_files)} files")
    print("languages: " + ", ".join(f"{k} {langs[k]} files / {lines[k]:,} lines" for k, _ in langs.most_common(8)))
    run_lines = []
    for pj in [p for p in all_files if p.name == "package.json"][:4]:
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
        except ValueError:
            continue
        deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
        deps_found.update(v for k, v in FRAMEWORKS.items() if k in deps)
        where = pj.parent.relative_to(root).as_posix()
        for name, cmd in (data.get("scripts") or {}).items():
            if name in ("dev", "start", "build", "test", "lint", "preview", "serve", "typecheck"):
                run_lines.append(f"{'' if where == '.' else f'(in {where}) '}npm run {name}  ->  {cmd}")
        print(f"package.json{'' if where == '.' else f' in {where}'}: {data.get('name', '')} {data.get('version', '')}, {len(deps)} packages"
              + (f", node {data['engines']['node']}" if (data.get("engines") or {}).get("node") else ""))
    for name in ("pyproject.toml", "requirements.txt", "composer.json", "go.mod", "Cargo.toml", "pubspec.yaml", "build.gradle", "build.gradle.kts"):
        for f in [p for p in all_files if p.name == name][:3]:
            text = f.read_text(encoding="utf-8", errors="ignore").lower()
            deps_found.update(v for k, v in FRAMEWORKS.items() if re.search(r"(^|[\"'\s/=])" + re.escape(k) + r"\b", text))
            print(f"{f.relative_to(root).as_posix()}: {text.count(chr(10)) + 1} lines")
            if name == "build.gradle" or name == "build.gradle.kts":
                if "com.android.application" in text:
                    deps_found.add("Android app")
    if deps_found:
        print("frameworks: " + ", ".join(sorted(deps_found)))
    for f in all_files:
        if f.name in ("Makefile", "justfile"):
            targets = re.findall(r"^([a-zA-Z][\w-]*):", f.read_text(encoding="utf-8", errors="ignore"), re.M)
            run_lines.append(f"{f.name}: " + ", ".join(targets[:12]))
        elif f.name in ("Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yaml", "Procfile"):
            run_lines.append(f"{f.relative_to(root).as_posix()} is there")
    if run_lines:
        print("run / build / test:\n  " + "\n  ".join(run_lines[:20]))
    entries = [e for e in ENTRY if (root / e).is_file()] + [f"{d.name}/{e}" for d in root.iterdir() if d.is_dir() and d.name not in SKIP
                                                             for e in ENTRY[:12] if (d / e).is_file()]
    if entries:
        print("entry points: " + ", ".join(entries[:12]))
    if envs:
        example = root / ".env.example"
        known = set(re.findall(r"^([A-Z][A-Z0-9_]+)=", example.read_text(encoding="utf-8", errors="ignore"), re.M)) if example.is_file() else set()
        print("settings the code reads: " + ", ".join(sorted(envs)[:30]) + (f" (not in .env.example: {', '.join(sorted(envs - known)[:12])})" if known else ""))
    tests = [f for f in all_files if re.search(r"(^test_.*\.py$|_test\.py$|\.test\.[jt]sx?$|\.spec\.[jt]sx?$|_test\.go$|Test\.java$)", f.name)]
    print(f"tests: {len(tests)} files" + (f" (e.g. {tests[0].relative_to(root).as_posix()})" if tests else ""))
    big = [(s, f) for s, f in sorted(sizes, key=lambda x: -x[0])[:8] if s >= 20_000]
    if big:
        print("biggest: " + ", ".join(f"{f.relative_to(root).as_posix()} {s // 1024} KB" for s, f in big))
    print("tree:")
    counts = Counter()
    for f in all_files:
        parts = f.relative_to(root).parts
        for i in range(1, min(len(parts), depth + 1)):
            counts["/".join(parts[:i])] += 1
    shown = 0
    for d in sorted(counts):
        if shown >= 70:
            print("  ...")
            break
        lvl = d.count("/")
        print("  " + "  " * lvl + d.split("/")[-1] + f"/ ({counts[d]})")
        shown += 1
    top = [f.name for f in all_files if f.parent == root]
    print("  " + ", ".join(sorted(top)[:25]))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
