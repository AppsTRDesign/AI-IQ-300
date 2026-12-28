"""Weak places in the project's own code, found by the way data flows into them: injection, scripts in pages, files, commands, sessions, tokens, settings.
Usage: <folder or file> [--only injection,xss,files,commands,auth,crypto,config,access] [--max 60] [--json report.json]

Reads PHP, Python, JavaScript / TypeScript, HTML templates, Java / Kotlin, C# and settings; runs nothing. A finding is a place to read, with why it can
be used and what to write instead; "sure" means the request's own value stands in the dangerous call, "look" that it may. Code in tests and
example folders is left out. Secrets: security/leaks. Packages with known holes: security/deps. Who may do what: security/access.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

SKIP = wk.SKIP | {"tests", "test", "__tests__", "fixtures", "examples", "example", "docs", "migrations", "coverage", "target", "bin", "obj", "Pods"}
KINDS = {".php": "php", ".blade.php": "php", ".py": "py", ".js": "js", ".mjs": "js", ".cjs": "js", ".ts": "js", ".tsx": "js", ".jsx": "js", ".vue": "js", ".svelte": "js", ".html": "html", ".twig": "html",
         ".ejs": "html", ".java": "java", ".kt": "java", ".cs": "cs", ".yml": "conf", ".yaml": "conf", ".env": "conf", ".ini": "conf", ".conf": "conf", ".htaccess": "conf"}
IN = {"php": r"(?:\$_(?:GET|POST|REQUEST|COOKIE|SERVER|FILES)\b|\$request->|request\(\))", "py": r"(?:request\.(?:args|form|values|json|data|GET|POST|query_params|cookies|headers|files)|self\.request\b)",
      "js": r"(?:req(?:uest)?\.(?:query|body|params|headers|cookies)|searchParams\.get|location\.(?:hash|search|href)|event\.data)", "java": r"(?:getParameter|getHeader|@RequestParam)", "cs": r"(?:Request\.(?:Query|Form)|Request\[)"}
# (topic, languages, pattern, what, instead, always sure)
RULES = [
    ("injection", "php py js java cs", r"""(?:query|execute|executemany|exec|raw|prepare|createStatement\(\)\.\w+|\$wpdb->\w+|FromSqlRaw|DB::(?:select|statement|raw))\s*\(\s*(?:f["']|["'`][^"'`]*(?:SELECT|INSERT|UPDATE|DELETE|WHERE)\b[^\n]*(?:["']\s*[.+%]\s*\$?\w|\$\{|\{\$|\$\w+|%\s*\())""", "a value is glued into an SQL sentence", "placeholders: prepare(\"... WHERE id = ?\") and the value as a parameter; names of columns only from a fixed list"),
    ("injection", "js py", r"\.(?:find|findOne|updateOne|deleteOne|aggregate)\(\s*(?:req\.(?:body|query)|request\.json)\b", "the request's object goes whole into a database query ({\"$ne\": null} signs in)", "take single fields and check their type: String(req.body.email)"),
    ("commands", "php", r"\b(?:shell_exec|exec|system|passthru|popen|proc_open)\s*\([^)\n]*\$", "a value goes into a shell command", "no shell; else escapeshellarg() and a fixed list of programs"),
    ("commands", "py", r"(?:os\.system|os\.popen)\s*\([^)\n]*(?:f[\"']|\+|%|format)|subprocess\.\w+\([^\n]*shell\s*=\s*True", "a shell reads the text", "subprocess.run([program, argument]) without shell=True"),
    ("commands", "js", r"(?:child_process\.)?\bexec(?:Sync)?\(\s*(?:`[^`]*\$\{|[^)\n]*\+)", "a value goes into a shell command", "execFile(program, [argument])"),
    ("commands", "php py js", r"(?<![.\w])eval\s*\(\s*(?!\s*[\"'`][^\"'`$]*[\"'`]\s*\))|\bnew Function\s*\([^)]*\w+[^)]*\)|\bassert\s*\(\s*\$", "text is run as code", "JSON.parse / json.loads, a table of allowed actions"),
    ("commands", "py", r"\bpickle\.loads?\(|\byaml\.load\((?![^)]*Safe)|\bmarshal\.loads", "loading can run code when the data comes from outside", "json, or yaml.safe_load"),
    ("commands", "php", r"\bunserialize\s*\([^)]*\$(?![^)]*allowed_classes)", "loading objects from outside can run code", "json_decode, or allowed_classes => false"),
    ("xss", "php", r"(?:echo|print|<\?=)\s*[^;\n]*\$_(?:GET|POST|REQUEST|COOKIE)(?![^;\n]*(?:htmlspecialchars|htmlentities|esc_html|esc_attr|intval|\(int\)))", "the request's text is written into the page as it is", "htmlspecialchars($x, ENT_QUOTES, 'UTF-8')"),
    ("xss", "php html", r"\{!!\s*(?!\s*(?:csrf|json|vite|Js::))[^!]*\$[^!]*!!\}|\|\s*(?:raw|safe)\b|<%-\s*(?!include)\w", "the template writes without escaping", "{{ }} (escaped); real HTML only after a cleaner with a list of allowed tags"),
    ("xss", "js html", r"\.(?:innerHTML|outerHTML)\s*\+?=\s*(?![\"'`][^\"'`$]*[\"'`]\s*;?)|insertAdjacentHTML\([^,]+,\s*(?![\"'`][^$]*$)|document\.write\(|dangerouslySetInnerHTML|v-html=|\{@html\b", "text becomes HTML", "textContent, or build elements; HTML from people only through DOMPurify"),
    ("xss", "py", r"\bmark_safe\(|\bMarkup\((?![\"'])|render_template_string\([^)]*(?:\+|%|f[\"'])|autoescape\s*=\s*False", "text becomes HTML without escaping", "let the template escape it; never build a template from input"),
    ("files", "php", r"\b(?:include|require)(?:_once)?\s*\(?[^;\n]*\$_(?:GET|POST|REQUEST|COOKIE)|\b(?:file_get_contents|fopen|readfile|unlink|file_put_contents)\s*\([^;\n]*\$_(?:GET|POST|REQUEST)", "the visitor names the file", "a list of allowed names; compare realpath() with the folder"),
    ("files", "py", r"\b(?:open|send_file|os\.remove|shutil\.\w+)\([^)\n]*request\.", "the visitor names the file", "send_from_directory / a list of names; resolve() must stay inside the folder"),
    ("files", "js", r"(?:readFile|createReadStream|sendFile|unlink|writeFile)(?:Sync)?\([^)\n]*req\.", "the visitor names the file", "path.basename, then check that path.resolve() stays inside the folder"),
    ("files", "php", r"move_uploaded_file\([^;\n]*\[['\"]name['\"]\]", "an upload keeps its own name: shell.php lands on the server", "a new random name, the kind read from the content (finfo), a folder that runs no scripts"),
    ("files", "py js php java", r"(?:requests\.(?:get|post)|httpx\.\w+|urlopen|axios(?:\.\w+)?|fetch|curl_init|file_get_contents)\(\s*(?:request\.|req\.|\$_(?:GET|POST|REQUEST))", "the server opens an address the visitor names (inner addresses too)", "a list of allowed hosts; refuse private addresses after the name is resolved"),
    ("files", "php js py", r"(?:header\(\s*[\"']Location:\s*[\"']\s*\.\s*\$_|res\.redirect\(\s*req\.|redirect\(\s*request\.)", "sends the visitor to any address (used in phishing)", "only own paths: must begin with / and not with //"),
    ("auth", "php py js java cs", r"(?<![\w])(?:md5|sha1|sha256|createHash\([\"'](?:md5|sha1|sha256)[\"']\)|hashlib\.(?:md5|sha1|sha256))\s*\(?[^;\n]*(?:pass|pwd|sifre|parola)", "a password is kept with a fast hash", "password_hash() / argon2id / bcrypt"),
    ("auth", "php", r"\$(?:pass\w*|sifre|parola)\s*={2,3}\s*\$|={2,3}\s*\$\w+\[['\"](?:password|sifre|parola)['\"]\]", "a password is compared as plain text", "password_verify($given, $hash)"),
    ("auth", "js py", r"jwt\.decode\((?![^)]*(?:key|secret|algorithms))|verify\s*=\s*False|[\"']?verify_signature[\"']?\s*:\s*False|algorithms?\s*[=:]\s*\[?\s*[\"']none", "a token is believed without checking its signature", "jwt.verify(token, key, {algorithms: [\"HS256\"]})"),
    ("auth", "js", r"localStorage\.setItem\([\"'][^\"']*(?:token|jwt|session)", "the session token lies where every script of the page can read it", "a cookie with HttpOnly, Secure, SameSite"),
    ("auth", "php", r"setcookie\((?![^;]*(?:httponly|true\s*,\s*true))[^;]*(?:sess|token|user|remember)", "a sign-in cookie without HttpOnly / Secure", "setcookie(name, value, ['httponly'=>true,'secure'=>true,'samesite'=>'Lax'])"),
    ("crypto", "php js py java", r"(?:\brand\(|mt_rand\(|Math\.random\(|random\.(?:random|randint|choice)\()[^;\n]*(?:token|code|secret|password|key|kod)|(?:token|code|secret|reset|otp)\w*\s*=\s*[^;\n]*(?:\brand\(|mt_rand\(|Math\.random\(|random\.(?:random|randint|choice)\(|uniqid\()", "a secret value that can be guessed", "random_bytes / random_int, secrets.token_urlsafe, crypto.randomUUID"),
    ("crypto", "php js py java cs", r"\bverify\s*=\s*False|rejectUnauthorized\s*:\s*false|CURLOPT_SSL_VERIFY(?:PEER|HOST)\s*,\s*(?:false|0)|NODE_TLS_REJECT_UNAUTHORIZED", "any server is believed over https", "leave the check on; add the right certificate"),
    ("crypto", "php js py java cs", r"(?:DES|RC4|aes-\d+-ecb|MODE_ECB|AES/ECB)\b", "broken encryption", "AES-256-GCM, or the language's ready box (sodium, Fernet)"),
    ("config", "conf", r"(?im)^\s*(?:APP_DEBUG|DEBUG)\s*[=:]\s*(?:true|1)\s*$", "error pages show the code and the settings", "false on the server"),
    ("config", "py", r"(?m)^\s*DEBUG\s*=\s*True|app\.run\([^)]*debug\s*=\s*True|ALLOWED_HOSTS\s*=\s*\[\s*[\"']\*", "debug mode or any host on the server", "from the environment, off by default"),
    ("config", "php", r"display_errors[\"']?\s*,\s*[\"']?(?:1|on|true)|\bphpinfo\s*\(", "errors or settings are shown to visitors", "display_errors 0, log_errors 1; no phpinfo()"),
    ("config", "js py php", r"(?:Access-Control-Allow-Origin[\"']?\s*[,:=]\s*[\"']?\*|allow_origins\s*=\s*\[\s*[\"']\*|cors\(\s*\)|origin\s*:\s*true)", "every site may call this address", "a list of own origins; never * together with credentials"),
    ("access", "py", r"@csrf_exempt", "a form without a check of where it comes from", "keep the CSRF check; for a machine's call a signature"),
    ("access", "php js py", r"(?:create|update|fill|assign|insertOne)\(\s*(?:\$request->all\(\)|req\.body|\*\*request\.(?:json|form)|\$_POST)\s*[,)]", "the visitor may set any column (is_admin=1)", "name the fields: $request->only([...])"),
    ("access", "html php", r"target=[\"']_blank[\"'](?![^>]*rel=)(?=[^>]*href=[\"']https?:)", "", ""),
]


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    root = Path(plain[0])
    if not root.exists():
        raise SystemExit(f"{root} is not there")
    only = {x.strip() for x in o.get("only", "").split(",") if x.strip()}
    files = [root] if root.is_file() else [f for f in root.rglob("*") if f.is_file() and not SKIP & {x for x in f.relative_to(root).parts[:-1]} and not f.name.endswith((".min.js", ".d.ts", ".map"))]
    found, read = [], 0
    ready = [(t, set(ls.split()), re.compile(p), w, d) for t, ls, p, w, d in RULES if w and (not only or t in only)]
    for f in files:
        kind = "conf" if f.name.startswith(".env") or f.name == ".htaccess" else KINDS.get(f.suffix.lower())
        if not kind or f.stat().st_size > 800_000:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        read += 1
        rel = f.name if root.is_file() else f.relative_to(root).as_posix()
        lines = text.split("\n")
        kinds = {kind} | ({"js"} if kind in ("html", "php") else set()) | ({"html"} if kind == "php" else set())
        tainted = set()
        if kind in IN:  # one step of the flow: a variable that takes the request's value
            for m in re.finditer(r"(?:\$(\w+)|(?:const|let|var)\s+(\w+)|^\s*(\w+))\s*=\s*[^=\n;]*" + IN[kind], text, re.M):
                tainted.add(m[1] or m[2] or m[3])
        for topic, langs, pat, what, do in ready:
            if not langs & kinds or topic == "config" and kind == "conf" and re.search(r"example|sample|dist", f.name):
                continue
            for m in pat.finditer(text):
                n = text.count("\n", 0, m.start() + (len(m[0]) - len(m[0].lstrip()))) + 1
                line = lines[n - 1].strip()
                if re.match(r"(//|#|\*|/\*|<!--)", line) or "nosec" in line:
                    continue
                if topic == "xss" and re.search(r"htmlspecialchars|htmlentities|esc_\w+\(|DOMPurify|intval|escapeHtml", line):
                    continue
                near = m[0] + line
                sure = kind in IN and re.search(IN[kind], near) or any(re.search(rf"\$?\b{re.escape(v)}\b", near) for v in tainted) or topic in ("auth", "crypto", "config", "access")
                found.append({"sure": bool(sure), "topic": topic, "file": rel, "line": n, "what": what, "do": do, "code": line[:150]})
    seen, rows = set(), []
    for x in sorted(found, key=lambda x: (not x["sure"], x["topic"], x["file"], x["line"])):
        if (k := (x["file"], x["line"], x["topic"])) not in seen:
            seen.add(k)
            rows.append(x)
    print(f"{read} files read, {len(rows)} places" + (": " + ", ".join(f"{k} {v}" for k, v in Counter(x["topic"] for x in rows).most_common()) if rows else ""))
    most, last = int(o.get("max", 60)), None
    for x in rows[:most]:
        if (key := (x["sure"], x["topic"], x["what"])) != last:
            print(f"\n{'SURE' if x['sure'] else 'LOOK'} [{x['topic']}] {x['what']}\n    -> {x['do']}")
            last = key
        print(f"  {x['file']}:{x['line']}  {x['code']}")
    if len(rows) > most:
        print(f"\n... {len(rows) - most} more (--max, --only)")
    print("\nRead each place in its context before calling it a hole: is the value really from outside, is it checked earlier? What no pattern sees: whose record it is (security/access), prices and steps the server believes.")
    if o.get("json"):
        Path(o["json"]).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
