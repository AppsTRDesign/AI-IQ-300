"""An error output read: the line that counts, the place in the project's own code with its lines around it, the usual cause of this kind.
Usage: <log file | - (stdin)> [project folder]   |   run [--timeout 120] -- <command ...>

Python, JavaScript / TypeScript, PHP, Java / Kotlin, Go, Rust, C#, Dart, npm, pip, Gradle. run starts the command and reads its error at once.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "_lib"))
import webkit as wk  # noqa: E402

PLACES = [r'File "([^"]+)", line (\d+)', r"\(?((?:[A-Za-z]:)?[^\s():'\"]+\.(?:[cm]?[jt]sx?|vue|svelte)):(\d+)(?::\d+)?\)?", r"((?:[A-Za-z]:)?[^\s():'\"]+\.php)(?:\((\d+)\)|:(\d+)| on line (\d+))", r"((?:[A-Za-z]:)?[^\s():'\"]+\.(?:go|rs|kts?|java|dart|cs|swift|py|c|cpp|rb))(?::|\()(\d+)", r"at [\w.$]+\((\w+\.(?:java|kt)):(\d+)\)"]
FOREIGN = re.compile(r"node_modules|site-packages|dist-packages|[\\/]lib[\\/]python|node:|internal/|<frozen|vendor/|\.gradle|\.pub-cache|\.cargo|[\\/]Python\d+[\\/]", re.I)
CAUSE = [
    (r"No module named '?([\w.]+)", "the package is missing in THIS Python, or a file of the project has the same name: python -m pip install {0}"), (r"cannot import name '(\w+)' from (?:partially initialized module )?'([\w.]+)'", "two files import each other, or {1} is another version: packages/find_docs {1}"),
    (r"Cannot find module '([^']+)'", "not installed (npm install {0}) or a wrong path (./ and the ending)"), (r"ERR_REQUIRE_ESM|Cannot use import statement outside", "ES module and CommonJS mixed: \"type\": \"module\" in package.json, or .mjs / .cjs"),
    (r"EADDRINUSE.*?:(\d+)|Address already in use|WinError 10048", "the port is taken: host-commands/probe, another port; do not stop programs you did not start"), (r"ECONNREFUSED ?([\d.:\w]*)|Connection refused|WinError 10061", "nothing listens at {0}: is that server running, and at this port?"),
    (r"(?:Cannot read propert(?:y|ies) of|Cannot destructure).*?(undefined|null)(?:.*?reading '(\w+)')?", "a value is {0} before .{1}: where does it come from, is it loaded yet?"), (r"'NoneType' object (?:has no attribute '(\w+)'|is not (\w+))", "a function gave back nothing: look at what it returns when nothing is found"),
    (r"is not a function", "imported the wrong way (default or named), or the name means something else here"), (r"KeyError: (.+)", "the key {0} is not there: print the keys that are"), (r"JSONDecodeError|Unexpected token '?<", "that is no JSON (often an HTML error page): look at the raw answer and its status"),
    (r"UnicodeDecodeError|charmap", "read or written without encoding=\"utf-8\""), (r"Permission denied|EACCES|EPERM|WinError 5\b", "no right, or the file is open in another program"), (r"WinError 32", "another program holds this file open"), (r"ENOENT.*?'([^']+)'|FileNotFoundError.*?'([^']+)'", "{0} is not there: in which folder does the program run?"),
    (r"ERESOLVE", "two packages want different versions of a third: packages/deps shows which"), (r"No matching distribution found for (\S+)", "{0}: the name, or no version for this Python"), (r"no such table: (\w+)|relation \"(\w+)\" does not exist|Table '[^']*?(\w+)' doesn't exist", "the table {0} was not made: migrations, or another database than you think"),
    (r"CORS|Access-Control-Allow-Origin", "the server must allow this origin; the browser only reports it"), (r"SSL.*CERTIFICATE_VERIFY_FAILED", "the certificate chain: remote-server/web_check"), (r"heap out of memory|MemoryError|OutOfMemory", "out of memory: read in pieces, or a loop that collects"), (r"Unsupported class file major version (\d+)", "Gradle and the JDK do not fit: JDK 17 or 21"),
    (r"SDK location not found", "local.properties: sdk.dir, or ANDROID_HOME"), (r"Class \"?([\w\\]+)\"? not found", "autoload: composer dump-autoload, the namespace and file name of {0}"), (r"undefined: (\w+)", "{0}: another file of the package, or a missing import"), (r"Hydration failed|did not match", "server and browser draw different things: time, random, window in the first drawing"), (r"Maximum call stack|RecursionError|Too many re-renders", "it calls itself without an end; in React a state set while drawing"),
]


def main(argv: list[str]) -> None:
    if not argv:
        print(__doc__)
        raise SystemExit(2)
    root, code = Path.cwd(), None
    if argv[0] == "run" and "--" in argv:
        i = argv.index("--")
        cmd = argv[i + 1:]
        wait = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv[:i] else 120
        try:
            r = subprocess.run(subprocess.list2cmdline(cmd) if sys.platform == "win32" else cmd, capture_output=True, timeout=wait, shell=sys.platform == "win32", stdin=subprocess.DEVNULL)
            t, code = (r.stdout + b"\n" + r.stderr).decode("utf-8", "replace"), r.returncode
        except subprocess.TimeoutExpired as e:
            t, code = ((e.stdout or b"") + (e.stderr or b"")).decode("utf-8", "replace"), f"stopped after {wait} s"
        if code == 0:
            print("it ran without an error\n" + t[-1200:])
            return
    else:
        t = sys.stdin.read() if argv[0] == "-" else Path(argv[0]).read_text(encoding="utf-8", errors="replace")
        root = Path(argv[1]) if len(argv) > 1 else root
    t = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", t).replace("\r\n", "\n")
    lines = t.split("\n")
    strong = [k for k, x in enumerate(lines) if re.search(r"^\s*(\w+\.)*\w*(Error|Exception|Failure)\b[:\s]|^(PHP )?(Fatal|Parse) error|^error(\[E\d+\])?:|^e: |^panic:|error TS\d+|^npm (ERR!|error) (?!A complete|code|errno|path|command)|FAILURE:|What went wrong|^Caused by:|: error:|Uncaught ", x)]
    weak = [k for k, x in enumerate(lines) if re.search(r"(?i)\berror\b|failed|not found|denied|refused", x)]
    py = "Traceback (most recent call last)" in t
    if not strong and not weak:
        print((f"exit {code}, " if code is not None else "") + "no error line in it; the end:\n" + "\n".join([x for x in lines if x.strip()][-15:]))
        return
    k = (strong[-1] if py else strong[0]) if strong else weak[0]
    print((f"exit {code}\n" if code is not None else "") + "THE ERROR\n  " + "\n  ".join(x for x in lines[k:k + 4] if x.strip())[:900])
    if len(strong) > 1:
        print(f"  ({len(strong)} error lines; " + ("the last of a Python traceback counts)" if py else "the first counts, later ones often follow from it)"))
    seen, shown = set(), 0
    hits = [(k2, m[1], int(next(g for g in m.groups()[1:] if g))) for k2, x in enumerate(lines) for p in PLACES if (m := re.search(p, x))]
    if py:
        hits.reverse()
    for _, f, n in hits:
        if FOREIGN.search(f) or (f, n) in seen:
            continue
        seen.add((f, n))
        p = Path(f.removeprefix("file:///"))
        p = p if p.is_file() else root / f if (root / f).is_file() else next((q for q in root.rglob(p.name) if not FOREIGN.search(str(q)) and ".git" not in q.parts), None)
        if not p or not p.is_file():
            continue
        src = p.read_text(encoding="utf-8", errors="replace").split("\n")
        print(f"\n{p}:{n}\n" + "\n".join(f"{'>' if i == n else ' '}{i:5} {src[i - 1][:150]}" for i in range(max(1, n - 3), min(len(src), n + 3) + 1)))
        shown += 1
        if shown == 3:
            break
    if not shown and hits:
        print("\nno place in the project's own code: how it is called, its version or its settings")
    near = "\n".join(lines[max(0, k - 2):k + 6])
    for p, why in CAUSE:
        if m := re.search(p, near) or re.search(p, t):
            g = [x for x in m.groups() if x] + ["?", "?"]
            print("\nUSUAL CAUSE: " + why.format(*g))
            break


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
