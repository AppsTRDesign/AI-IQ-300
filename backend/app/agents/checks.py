"""How a request and a reply are read: reply language, intents (small talk, work, web, browser...), tool groups,
and the checks that keep weak models honest (code printed instead of run, promises, false file claims,
missing deliverables). Moved out of orchestrator.py; it re-exports every name."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .. import workspace
from ..tools.browser_tools import BROWSER_TOOLS
from .prompts import *  # noqa: F401,F403


# Language names for the reply-language rule.
LANG_NAMES = {"tr": "Turkish (Türkçe)", "en": "English", "de": "German (Deutsch)", "fr": "French (Français)",
              "es": "Spanish (Español)", "it": "Italian (Italiano)", "pt": "Portuguese (Português)",
              "nl": "Dutch (Nederlands)", "ar": "Arabic (العربية)", "fa": "Persian (فارسی)", "ru": "Russian (Русский)",
              "uk": "Ukrainian (Українська)", "zh": "Chinese (中文)", "ja": "Japanese (日本語)", "ko": "Korean (한국어)",
              "el": "Greek (Ελληνικά)", "he": "Hebrew (עברית)", "hi": "Hindi (हिन्दी)", "th": "Thai (ไทย)"}
# Writing systems that identify a language on their own (checked before the Latin-script heuristics).
SCRIPTS = [("ja", r"[\u3040-\u30ff]"), ("ko", r"[\uac00-\ud7af]"), ("zh", r"[\u4e00-\u9fff]"),
           ("ar", r"[\u0600-\u06ff]"), ("ru", r"[\u0400-\u04ff]"), ("el", r"[\u0370-\u03ff]"),
           ("he", r"[\u0590-\u05ff]"), ("th", r"[\u0e00-\u0e7f]"), ("hi", r"[\u0900-\u097f]")]
# Case-sensitive on purpose: with re.I, "İ" would match every "i"/"I" and English would look Turkish.
TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
TR_WORDS = re.compile(r"\b(merhaba|selam|nasıl|nasılsın|bana|bir|ve|ile|için|mısın|misin|musun|yap|yaz|oluştur|kur|"
                      r"neden|nedir|lütfen|teşekkür|evet|hayır|şunu|bunu|dosya|klasör|araştır|ben|sen|bu|şu|ne|var|"
                      r"yok|gibi|daha|çok|olarak|olan|sana|size|kodu|kod)\b", re.I)
EN_WORDS = re.compile(r"\b(the|and|you|your|with|this|that|there|here|is|are|was|be|to|of|in|on|for|please|what|how|"
                      r"why|who|create|write|make|build|can|could|would|should|thanks|hello|hi|i|i'm|am|it|my|me)\b", re.I)


# Intent words of every other language (agents/intents.json, plus "ai_intents" in any languages/<code>.json). They
# tell the language of a message and read what the MODEL says about its own work (announce, failure); no word of the user's
# message opens a tool, adds an instruction or closes a check (docs/MODEL_KARAR_SISTEMI.md). A new language file can bring its own words.
_CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")


def _load_intents() -> dict[str, dict[str, list[str]]]:
    from ..config import LANG_DIR
    out: dict[str, dict[str, list[str]]] = {}
    sources = [Path(__file__).with_name("intents.json")] + sorted(LANG_DIR.glob("*.json"))
    for f in sources:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if f.parent == LANG_DIR:
            data = {k: {f.stem: v} for k, v in (data.get("ai_intents") or {}).items() if isinstance(v, list)}
        for intent, langs in data.items():
            if intent.startswith("_") or not isinstance(langs, dict):
                continue
            for code, words in langs.items():
                out.setdefault(intent, {}).setdefault(code, [])
                out[intent][code] += [w for w in words if isinstance(w, str) and w.strip()]
    return out


INTENTS = _load_intents()


def intent_alt(intent: str, skip: tuple = ("tr", "en")) -> str:
    """One regex alternation of an intent's words in all languages except `skip` (word starts; CJK anywhere)."""
    parts = []
    for code, words in (INTENTS.get(intent) or {}).items():
        if code in skip:
            continue
        for w in words:
            w = re.escape(w.lower()).replace(r"\ ", r"\s+")
            parts.append(w if _CJK.search(w) else r"(?<!\w)" + w)
    return "|".join(sorted(set(parts), key=len, reverse=True))


class _LangRx:
    """A Turkish / English pattern plus the same intent's words of other languages, which are tried only when the
    text is not Turkish or English: their word starts hit our own words ("bild" = picture in German matched
    "bildiren" in a Turkish request and the app asked for a chart nobody wanted)."""

    def __init__(self, base: re.Pattern, foreign: re.Pattern):
        self.base, self.foreign = base, foreign
        self.pattern, self.flags = f"(?:{base.pattern})|{foreign.pattern}", base.flags

    @staticmethod
    def _native(text: str) -> bool:
        """The text is Turkish or English (the app's own language detector)."""
        s = (text or "")[:3000]
        lang = reply_language(s, "xx")
        if lang == "tr":
            return True
        return lang == "en" and _lang_counts(s)[1] > 0  # really English words, not a short foreign greeting

    def _pick(self, text: str) -> re.Pattern:
        return self.base if self._native(text) else re.compile(self.pattern, self.flags)

    def search(self, text, *a):
        return self.base.search(text, *a) or (None if self._native(text) else self.foreign.search(text, *a))

    def finditer(self, text, *a):
        return self._pick(text).finditer(text, *a)

    def findall(self, text, *a):
        return self._pick(text).findall(text, *a)

    def sub(self, repl, text, *a, **k):
        return self._pick(text).sub(repl, text, *a, **k)

    def match(self, text, *a):
        return self._pick(text).match(text, *a)


def _extend(rx: re.Pattern, intent: str, wrap: str = "{}"):
    alt = intent_alt(intent)
    return _LangRx(rx, re.compile(wrap.format("(?:" + alt + ")"), rx.flags)) if alt else rx


def _lang_rx(code: str, words: list[str]) -> re.Pattern:
    """Common words (whole) plus the language's intent stems (word starts) - a short greeting still counts."""
    stems = {w.lower() for i, langs in INTENTS.items() if i != "lang_words" for w in langs.get(code, [])}
    alt = "|".join(sorted({re.escape(w) for w in words}, key=len, reverse=True))
    stem_alt = "|".join(sorted({re.escape(s).replace(r"\ ", r"\s+") for s in stems}, key=len, reverse=True))
    return re.compile(r"(?<!\w)(?:(?:" + alt + r")(?!\w)" + (f"|(?:{stem_alt})" if stem_alt else "") + ")", re.I)


LANG_WORD_RX = {code: _lang_rx(code, words) for code, words in (INTENTS.get("lang_words") or {}).items()}


def _lang_counts(text: str) -> tuple[int, int]:
    sample = re.sub(r"```.*?```|`[^`]*`|https?://\S+|[\w./\\-]+\.\w{1,5}\b", " ", text or "", flags=re.S)
    tr = len(TR_CHARS.findall(sample)) + 2 * len(TR_WORDS.findall(sample))
    return tr, len(EN_WORDS.findall(sample))


def reply_language(text: str, ui_lang: str | None) -> str:
    """The language of the user's latest message (fallback: the UI language)."""
    sample = re.sub(r"```.*?```|`[^`]*`", " ", text or "", flags=re.S)
    letters = max(1, len(re.findall(r"\w", sample)))
    for code, pattern in SCRIPTS:
        if len(re.findall(pattern, sample)) / letters > 0.3:
            if code == "ru" and ui_lang == "uk":
                return "uk"
            if code == "ar" and ui_lang == "fa":
                return "fa"
            return code
    tr, en = _lang_counts(text)
    # Other Latin-script languages (German, French, Spanish, Italian, Portuguese, Dutch) by their common words.
    clean = re.sub(r"```.*?```|`[^`]*`|https?://\S+", " ", text or "", flags=re.S)
    others = {code: len(rx.findall(clean)) for code, rx in LANG_WORD_RX.items()}
    if others:
        best = max(others, key=others.get)
        if others[best] >= 2 and others[best] > 1.3 * max(tr, en) and list(others.values()).count(others[best]) == 1:
            return best
    if tr > en:
        return "tr"
    if en > tr:
        return "en"
    return ui_lang or "tr"


# The browser_* tools add ~2500 tokens of definitions to every prompt (14 tools): offered only when the task looks
# like it needs them, so an ordinary file/code/chat task - especially on a small local model's tight context window -
# is not crowded out by tools it will never call. See CODE_NOT_RUN above for the failure this also guards against.
# Dynamic tool offer: the core set always, each group only when the conversation is about it (or the model asks for
# it with need_tools). Group names are what need_tools accepts.
CORE_TOOLS = {"read_file", "list_dir", "search_code", "write_file", "edit_file", "delete_file", "run", "start", "stop",
              "todo", "use_skill", "need_tools", "browser_check", "remember"}
# A local model also always has the document tool: named only in the list of further groups, it was passed over and the
# model installed packages and wrote its own Word / PDF script (glm4.7-flash, 2026-12-22). The same for every request.
LOCAL_CORE_TOOLS = CORE_TOOLS | {"make_doc"}
GROUP_TOOLS = {
    "web": {"web_search", "research", "fetch_url", "web_screenshot", "read_document"},
    "design": {"stock_photo", "web_screenshot", "generate_image", "render_diagram"},
    "browser": set(BROWSER_TOOLS),
    "places": {"places", "my_location"},
    "docs": {"make_doc", "read_document", "render_diagram"},
    # Sorun 8 (2026-12-09): the template tool only when a template is asked for (the word, the template chip, the
    # Template Creator skill): offered with every document it made models pick or build templates nobody asked for.
    "templates": {"doc_template"},
    "memory": {"save_catalog", "recall"},  # remember is a core tool (always offered): kept in one place
    "project": {"impact", "symbols"},
    "team": {"team", "ask_model", "list_models"},  # list_models: the pool's live quota and performance
    "external": {"external_agent", "list_models"},
    "mcp": {"mcp"},
    "google": {"google"},
    "mcp_setup": {"mcp_add", "mcp_search"},
    # "foto" opens this group, so the photo search must be offered with it (it was missing: the model then claimed
    # downloads that never happened)
    "media": {"inspect_media", "speech_to_text", "text_to_speech", "generate_image", "edit_video", "stock_photo",
              "animate_image", "generate_video", "render_diagram"},
    "system": {"health_check", "app_settings", "system_info", "hardware_info", "software_info", "mobile_info"},
    "mobile": {"mobile_env"},
    "wsl": {"wsl_env"},
}
# Offered by live state, not by a group: `process` only while the chat has a background process (orchestrator)
STATE_TOOLS = {"process"}
GROUPED = set().union(*GROUP_TOOLS.values()) | STATE_TOOLS
# A tool a skill / agent lists brings the tools it is used together with.
SKILL_COMPANIONS = {"make_doc": {"read_document"}, "doc_template": {"make_doc", "read_document", "inspect_media"},
                    "write_file": {"edit_file"}, "read_file": {"read_document"}}


def groups_of(names) -> set[str]:
    """The tool groups that hold these tools (with the tools they are used together with). A skill loaded with
    use_skill, a tool hint and an app note that names a tool open them, so every tool the model is pointed to can
    really be called (P0-1/2, 2026-12-09: the docs skill said "call make_doc" while make_doc was not offered, and a
    native-calling model ran `python -c "import make_doc"` four times instead)."""
    want = set(names or ())
    for t in list(want):
        want |= SKILL_COMPANIONS.get(t, set())
    return {g for g, tools in GROUP_TOOLS.items() if tools & want}


# A URL or "take a screenshot" alone opens the web group (fetch_url, web_screenshot). The 14 browser tools (~2K tokens
# of definitions) come with words about acting on a page, or when the model opens the group with need_tools.


# The answer itself says a step failed / was not finished: an honest report, not a false "done". The guards that
# stop a final answer for "the last command failed" let it stand (the user saw a finished answer erased and rewritten).
ADMITS_FAILURE = re.compile(
    r"ba[şs]ar[ıi]s[ıi]z|tamamlan(ma)?mad[ıi]|tamamlanamad[ıi]|[çc]al[ıi][şs]mad[ıi]|[çc]al[ıi][şs]m[ıi]yor|yap[ıi]lamad[ıi]|"
    r"olu[şs]turulamad[ıi]|ger[çc]ekle[şs](me|e)med[ıi]|hata (ver|al)d[ıi]|bitmedi|ilerlemedi|tak[ıi]l[ıi] ?kald[ıi]|"
    r"\bfail(ed|s|ure)?\b|did(n'?t| not) (work|run|finish|complete)|could(n'?t| not)|not (completed?|finished|done)|"
    r"\bstuck\b|\bunable to\b|❌", re.I)


# Phrases that contain a failure word but report success ("12 passed, 0 failed", "no failures", "could not find any
# issues"): removed before the check, or a test summary counted as an honest failure report and let a false
# "done" through the guards.
_NOT_FAILURE = re.compile(
    r"\b0\s+(?:failed|failures?|errors?)\b|\bfailed[:=]\s*0\b|\b(?:no|zero|without(?: any)?)\s+(?:test\s+)?"
    r"(?:failures?|failed tests?|errors?)\b|could(?:n'?t| not) (?:find|see|spot|detect) (?:any|a single)\s+"
    r"(?:issues?|problems?|errors?|bugs?|failures?)|never fail(?:s|ed)?\b|0 başarısız|başarısız(?: test)? yok|"
    r"hiç(?:bir)? (?:hata|başarısız)", re.I)


def admits_failure(answer: str) -> bool:
    return bool(ADMITS_FAILURE.search(_NOT_FAILURE.sub(" ", answer or "")))


FENCE = re.compile(r"```[ \t]*([\w+-]*)[^\n]*\n(.*?)```", re.S)
CMD_START = re.compile(r"^\s*(?:\$\s*)?(ffmpeg|ffprobe|yt-dlp|youtube-dl|python3?|py|pip3?|npm|npx|node|git|curl|wget|"
                       r"magick|convert|pandoc|mkdir|cp|mv|copy|move|ren|rename|del|rm|ls|dir|cd|tar|zip|unzip|7z|"
                       r"choco|winget|dotnet|cargo|go|java|javac|gcc|g\+\+|make|cmake|docker|php|composer|"
                       r"Get-|Set-|New-|Remove-|Copy-|Move-|Invoke-|Start-|Expand-|Compress-)", re.I)


FILE_NAME = re.compile(r"(?<![\w/\\.-])([\w./\\-]+\.(?:txt|md|csv|json|ya?ml|xml|html?|css|js|jsx|ts|tsx|py|php|java|go|rs|"
                       r"c|cpp|h|cs|rb|sh|ps1|bat|ini|cfg|toml|log|sql))\b", re.I)


# Common failures and the other routes that fix them (any OS). A weak model retried the same command with small
# changes; these lines name the real alternatives so the next try is a different one.
ERROR_PLAYBOOK = [
    # type C:\Users\John Doe\x.json: the path was split at the space ("cannot find a positional parameter that
    # accepts argument 'GamePC\...'"; cmd: "The system cannot find the path specified").
    (re.compile(r"positional parameter cannot be found that accepts argument '[^']*[\\/]|"
                r"A positional parameter cannot be found that accepts argument", re.I),
     "The path contains a space and was split into two arguments. Quote it: Get-Content -LiteralPath "
     "'C:\\Users\\Some Name\\file.json' (or read it with read_file, which needs no quoting)."),
    # npm uninstall -g pkg@latest: "Remove arguments must only contain package names"
    (re.compile(r"ERMARGS|Remove arguments must only contain package names", re.I),
     "npm uninstall takes the bare package name without a version: npm uninstall -g <name> (no @latest / @1.2)."),
    # create-expo-app --template typescript takes the npm package "typescript" as the template: the folder holds the
    # TypeScript compiler's own package.json ("author": "Microsoft Corp.", bin tsgo), not an app.
    (re.compile(r"declare exactly one bin entry named tsgo|Microsoft Corp\.", re.I),
     "This folder is not an app: it was scaffolded from the npm package 'typescript' (create-expo-app --template "
     "typescript). Delete the folder and scaffold again with `npx create-expo-app@latest <name> --template "
     "blank-typescript --yes` (expo-router tabs: --template tabs), then run commands with cwd=<name>."),
    # Windows Installer is busy (another MSI install / update runs): winget exits 1618 and every retry fails the same.
    (re.compile(r"exit code:? 1618|another installation is (already )?in progress|0x80070652|ERROR_INSTALL_ALREADY_RUNNING",
                re.I),
     "Windows Installer is locked by another installation (MSI 1618), so any MSI-based install fails until it ends. Do "
     "not retry the same winget line. Use an install that needs no MSI: Java -> mobile_env action=java (portable JDK); "
     "other tools -> their portable ZIP (winget's portable/zip package, the vendor's .zip, `npm i` / `pip install` "
     "inside the project, scoop) unpacked into the project or the user's folder and called by full path. Only if "
     "the MSI is required: wait in one command until it is free (PowerShell: while (Get-Process msiexec -EA 0 | "
     "Where-Object {$_.SessionId -ne 0}) {Start-Sleep 10}) then run winget once more."),
    # Get-ChildItem -Recurse / dir /s through node_modules hits Windows' 260-character path limit and fails.
    (re.compile(r"DirIOError|PathTooLongException|path is too long|exceeds the maximum path length", re.I),
     "A recursive listing went into node_modules and hit the Windows path-length limit. Use list_dir (it skips "
     "node_modules / .git) or search_code to find files; in a shell exclude node_modules, e.g. "
     "`git ls-files` or `Get-ChildItem -Recurse -File -Exclude node_modules` on the source folders only."),
    (re.compile(r"npm (error|ERR!) (code )?E404.*@types/", re.I | re.S),
     "That @types package does not exist: the library ships its own types (zustand, axios, expo-* ...). Install it "
     "without the @types/ package."),
    (re.compile(r"sqlite3?\b.*(ParserError|Unexpected token|missing (the )?terminator|unrecognized token|"
                r"is not recognized|syntax error)|ParserError.*sqlite", re.I | re.S),
     "SQL inside a shell command breaks on quotes, and the sqlite3 program is often not installed. Write the schema "
     "into a script and run it with its interpreter instead: write_file create_db.py (import sqlite3; con = "
     "sqlite3.connect('db.sqlite'); con.executescript('''CREATE TABLE ...'''); con.commit()) then run `python "
     "create_db.py`, or the same with PHP (new PDO('sqlite:db.sqlite'); $db->exec(...)) and `php create_db.php`."),
    (re.compile(r"is not recognized as (the name of )?a cmdlet|not recognized as an internal or external command|"
                r"command not found|: not found$|CommandNotFoundException|tanınmıyor", re.I | re.M),
     "The program is not installed or not on this shell's PATH. Check it (`Get-Command x` / `where x` / `which x`), "
     "then: install it (winget / brew / apt / pip / npm), call it by its full path, or use a built-in alternative: "
     "unzip -> `tar -xf file.zip` or Expand-Archive; wget / curl -> fetch_url url=... save=...; git clone -> fetch_url "
     "the repository ZIP (https://github.com/<owner>/<repo>/archive/HEAD.zip) with save=...; make -> run its steps."),
    (re.compile(r"cannot find path|No such file or directory|can'?t open file|does not exist|ENOENT|FileNotFoundError|"
                r"ItemNotFoundException|PathNotFound|bulunamıyor|bulunamadı", re.I),
     "A path is wrong or the file was never created. list_dir the folder and copy the exact path it shows (paths are "
     "from the working folder; a ZIP unpacks into <repo>-<branch>/). If the file is missing, create or download it "
     "first (fetch_url ... save=... really writes the file; reading a URL does not)."),
    (re.compile(r"Access is denied|Permission denied|EACCES|EPERM|UnauthorizedAccess|requires elevation|"
                r"run as administrator|erişim engellendi", re.I),
     "A permission problem: stay inside the project folder, use a user-level install (pip --user, winget --scope user, "
     "npm without -g), for a blocked PowerShell script run `powershell -ExecutionPolicy Bypass -File x.ps1`; admin "
     "rights only after asking the user."),
    (re.compile(r"gh auth login|GH_TOKEN|GITHUB_TOKEN environment variable", re.I),
     "GitHub CLI is not signed in. Do not wait for a login: search with fetch_url "
     "https://api.github.com/search/repositories?q=<words>+language:<lang>&sort=stars&per_page=10 (no key needed), "
     "and download a repository with fetch_url url=https://github.com/<owner>/<repo>/archive/HEAD.zip save=<repo>.zip."),
    (re.compile(r"unknown (flag|option|command)|unrecognized (argument|option)|invalid (option|argument)|Usage:", re.I),
     "Wrong flags for this program: read the usage text in the output (it lists the real flags) or run "
     "`<program> --help` once, then use exactly those flags; do not guess another variant."),
    (re.compile(r"EADDRINUSE|address already in use|Only one usage of each socket|port \d+ (is )?(already )?in use", re.I),
     "The port is busy: start it on another free port (or stop only the process this task started)."),
    (re.compile(r"Input redirection is not supported", re.I),
     "Windows `timeout /t N` needs a console window and fails here. To wait use `Start-Sleep -Seconds N` (PowerShell) "
     "- or better, no wait at all: the start tool already waits until a server answers, then open it with the browser "
     "tool."),
    (re.compile(r"ERR_EMPTY_RESPONSE|connection was closed unexpectedly|Bağlantı beklenmedik bir şekilde kapatıldı|"
                r"ECONNRESET|Connection reset by peer", re.I),
     "Something answers on that port but closes every connection - usually an old, broken server left from an earlier "
     "task. Do not kill processes by name: start your server on another free port and open that one."),
    (re.compile(r"ModuleNotFoundError|No module named|Cannot find module|could not find driver|Class \"?[\w\\]+\"? not "
                r"found|Call to undefined function|extension .* (missing|not loaded)", re.I),
     "A package or extension is missing: install it with the project's package manager (pip / npm / composer) inside "
     "the project, or enable the PHP extension in php.ini (`php --ini` shows the file), then run it again."),
    (re.compile(r"certificate verify failed|SSL: |CERT_|self[- ]signed certificate", re.I),
     "A TLS / certificate error: retry with the tool's own trusted source, update the CA bundle (pip install certifi), "
     "or download the file with fetch_url save=... instead."),
    # FINDINGS2 E3b (2026-12-11): curl -d "{\"title\": ...}" on Windows - the shell breaks the quotes inside the
    # JSON, curl takes the pieces for URLs (exit code 3 / 6), and a weak model ran the same batch 13 times.
    (re.compile(r"curl: \((?:3|6)\)|unmatched (?:close )?brace in URL|URL (?:using bad/illegal format|rejected)", re.I),
     "curl split the JSON body: on Windows the shell drops or breaks the quotes inside -d \"{...}\", so curl read "
     "parts of it as URLs. Write the body to a file and send it with -d @body.json (and -H \"Content-Type: "
     "application/json\"), or make the request from a short Python script (urllib.request)."),
    (re.compile(r"timed out|timeout|took too long", re.I),
     "It ran out of time: a server or watcher must use `start`, not `run`; a long install needs a longer timeout or "
     "a smaller step; check the network once."),
]


def error_playbook(failure: str) -> str:
    """The other routes for a failed command (up to two matching kinds), or ''."""
    tail = failure[-2500:]
    hits = [tip for rx, tip in ERROR_PLAYBOOK if rx.search(tail)][:2]
    return " ".join(hits)


def input_files(text: str, root: Path, before: float) -> dict[str, Path]:
    """Files the request names that were already there when the task started (its inputs), name -> path. A file
    the task creates is not an input: its content is the model's own."""
    out = {}
    for name in dict.fromkeys(FILE_NAME.findall(text or "")):
        try:
            f = (root / name).resolve()
            if f.is_file() and root.resolve() in f.parents and f.stat().st_mtime < before and f.stat().st_size > 0:
                out[name] = f
        except OSError:
            continue
    return dict(list(out.items())[:5])


def content_lines(path: Path, n: int = 5) -> list[str]:
    """A few distinctive lines of a text file: one of them in a tool result or message means its content reached the
    model (FINDINGS2 E2: file access - a command that only names the file - is not content exposure)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(20_000)
    except OSError:
        return []
    lines = [ln.strip() for ln in head.splitlines() if len(ln.strip()) >= 12]
    return lines[:n]


def shows_content(text: str, lines: list[str]) -> bool:
    return bool(text) and any(ln in text for ln in lines)


# A reply that only announces the next step ("Now I'll create the routes.") means the model stopped mid-task.
ANNOUNCE = re.compile(r"(şimdi|ardından|sonra|sıradaki|devam|now|next|then|let me|i'?ll|i will|i'm going to)\b.{0,160}"
                      r"(\w+(uyorum|üyorum|ıyorum|iyorum|ayım|eyim|acağım|eceğim)\b|let me|i'?ll|i will|going to)|"
                      # oku/incele/bak/çalıştır/test et (2026-12-10: Cyber Coder on llama.cpp ended a task with only
                      # "`notes.txt` dosyasını okuyorum." and no tool call)
                      r"(oluştur|yaz|ekl|kur|başl|geç|düzenl|devam ed|ok|incel|bak|kontrol ed|çalıştır|test ed|"
                      r"güncell|indir|ara)\w*(uyorum|üyorum|ıyorum|iyorum|ayım|eyim|acağım|"
                      r"eceğim)\W*$|:\s*$|(^|[.!]\s+)(now,? |next,? )?(let me|i'?ll|i will|i'm going to)\b[^.!?]*[.!]?\s*$",
                      re.I | re.S)


# "It is being created... / I'll start now / please wait": words that promise work. Written in a turn where no tool
# ran, nothing is happening at all - the task would end with a promise the user waits on forever.
PROMISE = _extend(re.compile(
    r"olu[şs]turuluyor|haz[ıi]rlan[ıi]yor|ekleniyor|[üu]retiliyor|ba[şs]lat[ıi]yorum|ba[şs]l[ıi]yorum|olu[şs]turuyorum|"
    # "-dayım" / "-inizdeyim" is where someone is ("yardımcı olmak için buradayım"), not what they will do: a plain
    # greeting was sent back twice as work only announced (glm4.7-flash, 2026-12-22)
    r"haz[ıi]rl[ıi]yorum|\w+(aca[ğg][ıi]m|ece[ğg]im|(?<!d)ay[ıi]m|(?<!izd)eyim)\b|birka[çc]\s+(saniye|dakika)|l[üu]tfen\s+bekle|"
    r"please\s+wait|\b(is|are)\s+being\s+(created|generated|prepared|added)|\bi\s*(am|'m)\s+(now\s+)?(creating|generating|"
    r"preparing|starting|working|reading|checking|opening|running|looking\s+at)\b|\bi\s*('ll|\s+will)\b|this\s+(may|might|will)\s+take|working\s+on\s+it", re.I), "announce")


# A plan drawn or listed in a fence (a mermaid sketch of the steps, a to-do list) is not a result: an announcement with
# one still only announces (evren:auto ended agent_team in 3 s on "the researcher is researching..." + a mermaid
# graph, and storefront in 8 s on "now I'll create the files" + a ```todo list; big test 2026-12-08).
PLAN_FENCE = re.compile(r"```[ \t]*(?:mermaid|todos?|plan)\b[^\n]*\n.*?(?:```|$)", re.S | re.I)


def _prose(text: str) -> str:
    return PLAN_FENCE.sub("", text or "").strip()


def is_promise(text: str) -> bool:
    """A short reply that only says work will be / is being done (no result, no code, no question to the user)."""
    t = _prose(text)
    return 0 < len(t) <= 700 and "```" not in t and not t.endswith("?") and bool(PROMISE.search(t))


def is_announcement(text: str) -> bool:
    t = _prose(text)
    return 0 < len(t) <= 500 and "```" not in t and bool(ANNOUNCE.search(t))


# The note _history adds to earlier answers; a model that copies it into its reply is pretending to have acted.
# The whole line: its content holds JSON with its own brackets (`"photos": ["a.jpg"]`), so "up to the first ]" left
# the rest of the line visible in the chat.
ACTION_ECHO = re.compile(r"[ \t]*\[Tool actions in this turn[^\n]*(?:\n|$)")


# Output files named in the answer's prose ("open donanim_raporu.pdf"): each must exist on disk.
# Not followed by another extension: ".doc-sources/X.pdf.partial.md" (make_doc's source text) is no claim of a
# ".doc-sources/X.pdf"; reading it as one told a model its real PDF did not exist (2026-12-09).
CLAIMED_FILE = re.compile(r"(?<![\w/\\.-])([\w./\\-]*\w\.(?:pdf|docx|xlsx|pptx|png|jpe?g|gif|webp|svg|mp4|mp3|wav|"
                          r"zip|csv|html?))\b(?![\w-]|\.\w)", re.I | re.U)


_NAMED_EXTS = (".pdf", ".docx", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".mp4", ".mp3", ".wav",
               ".zip", ".csv", ".html", ".htm")


def _unquote(s: str) -> str:
    from urllib.parse import unquote
    return unquote(s)


def _shown_files(missing: list[str]) -> str:
    """'*.pdf' (a requested kind) reads as 'PDF' for the user; file names stay as they are."""
    return ", ".join(m[2:].upper() if m.startswith("*.") else m for m in missing)


def request_core(text: str) -> str:
    """The user's own words of a request, for to-do items: without the app's instructions in front of them
    ("/docs PDF: [Şablon: ... make_doc template=...]" became the to-do items "/docs PDF" and "[Şablon: ..."), the
    Markdown stars and the "1.)" style of numbering."""
    t = text or ""
    t = re.sub(r"\[(?:[^\[\]]{0,40}:\s*)?[^\[\]]*(?:make_doc|doc_template|generate_video|generate_image|template=)[^\[\]]*\]", " ", t)
    t = re.sub(r"^\s*(?:/[\w-]+\s+)+", "", t)  # /docs /web-research ...
    t = re.sub(r"^\s*(?:Word|PDF|Excel|PowerPoint|HTML)\s*:\s*", "", t, flags=re.I)
    t = re.sub(r"\*\*|__", "", t)
    t = re.sub(r"(?m)(^|\s)(\d{1,2})\.\)", r"\1\2)", t)  # "1.)" -> "1)"
    return t.strip()


INLINE_CODE = re.compile(r"`([^`\n]+)`")
PLACEHOLDER = re.compile(r"<[^<>\s/=\"']{1,60}\.[A-Za-z0-9]{1,8}>|\[[^\[\]\s]{1,60}\.[A-Za-z0-9]{1,8}\]"
                         r"|\{[^{}\s]{1,60}\.[A-Za-z0-9]{1,8}\}")  # <file.csv>, [file.csv], {file.csv}


# A full path with spaces (C:/Users/John Doe/x.js), and a place in a file ("extension.js:12:3").
_WIN_PATH = re.compile(r"""(?:file:/{2,3})?[A-Za-z](?::|%3A)[\\/](?:[^\\/:*?"'<>|`\r\n]+[\\/])*"""
                       r"""(?:[^\\/:*?"'<>|`\r\n]*?\.\w{1,8}(?![\w.])|[^\s"'`<>|]*)""")
_NIX_PATH = re.compile(r"(?:file://)?(?<![\w.:/])/(?:home|Users|usr|opt|tmp|var|etc|mnt|root|Applications)/[^\s\"'`<>|]+")
_AT_LINE = re.compile(r"[\w./\\%-]+\.\w{1,8}:\d+(?::\d+)?")


def own_paths(text: str, root: Path) -> str:
    """Sorun 42 (2026-12-19): text with the paths that are no promise taken out. Paths from a pasted VS Code log were
    cut at their spaces ("Microsoft VS Code/x.html" -> "Code/x.html") and the model was told to create them. A full
    path inside the task folder becomes its relative path; one outside it is never asked for."""
    from urllib.parse import unquote
    base = Path(root).resolve()

    def one(m):
        raw = re.sub(r"^file:/{2,3}(?=[A-Za-z]:)|^file://", "", unquote(m.group(0))).strip()
        try:
            return " " + Path(raw).resolve().relative_to(base).as_posix() + " "
        except (OSError, ValueError):
            return " "
    return _AT_LINE.sub(" ", _NIX_PATH.sub(one, _WIN_PATH.sub(one, text or "")))


def missing_deliverables(answer: str, root: Path, since: float) -> list[str]:
    """Files the answer presents as made in this task that are not on disk. Read from the answer and the disk only,
    and only for a task that wrote something (a how-to answer names files nobody promised)."""
    if not workspace.files_since(root, (), since - 2):
        return []
    # F4-10: a page the request gives to READ (http://127.0.0.1:25888/.../release-notes.html) is no file to make: its
    # path was taken for a requested source file, the model was told "not created" and the answer got a false warning
    url_rx = r"(?:https?://|\b(?:\d{1,3}\.){3}\d{1,3}:?\d*/|\blocalhost:\d+/)\S+"
    from_urls = {Path(re.sub(r"[?#].*", "", u)).name for u in re.findall(url_rx, answer)}
    prose = own_paths(re.sub(url_rx, " ", FENCE.sub(" ", PLACEHOLDER.sub(" ", answer))), root)
    # A name with spaces ("Adı Kahve.docx", "Ad%C4%B1%20Kahve.docx" in a link) was read from its last word on:
    # "Kahve.docx is not on disk" over a finished document, two needless rounds and a false warning (2026-12-20)
    prose = re.sub(r"(?:%[0-9A-Fa-f]{2})+", lambda m: _unquote(m.group(0)), prose)
    spaced = {Path(f).name for f in workspace.files_since(root, _NAMED_EXTS, since - 2) if " " in Path(f).name}
    for n in sorted(spaced, key=len, reverse=True):
        prose = re.sub(r"[\w./\\-]*" + re.escape(n), " ", prose, flags=re.I)
        low, at = fold_name(n), 0
        if len(fold_name(prose)) == len(prose):
            while (at := fold_name(prose).find(low, at)) >= 0:
                prose = prose[:at] + " " * len(n) + prose[at + len(n):]
    prose = re.sub(r"\b\d{2,5}/\S+", " ", prose)  # a URL's path written without its host (25888/site/x.html)
    # A command shown in `code` (usage: `python export.py source.json target.csv`) names arguments, not files the
    # answer says it made: without brackets the placeholder was a "missing" file and a correct task ended as not
    # finished, all 8 checks passing (benchmark 2026-12-10, l1_json_csv, 120B).
    prose = INLINE_CODE.sub(lambda m: " " if CMD_START.match(m.group(1)) else m.group(0), prose)
    # A file the answer says was NOT made ("sahne2 ve sahne3 oluşturulamadı", "failed: x.mp4") is an honest report,
    # not a claim: the lines that say so are left out (the model was told "your answer is false" for telling the truth).
    # By clause, not by line: "tests: failed=0; rapor.pdf hazır" dropped the whole line and missed a false claim.
    prose = "\n".join(" ".join(c for c in CLAUSE.split(ln) if not NOT_MADE.search(c)) for ln in prose.splitlines())
    # A file outside the project (a smoke test's `$env:TEMP/ettest/out.csv`, /tmp/x.json, C:\...) is no deliverable:
    # 120B was held with "not created: TEMP/ettest/out.csv" over a temp file its own test had removed (2026-12-11).
    names = {Path(n.replace("\\", "/")).name: n for n in CLAIMED_FILE.findall(prose)
             if not re.match(r"(?i)(?:\$env:|%)?(?:temp|tmp)%?[\\/]|[a-z]:[\\/]|[\\/]|~[\\/]", n.strip("`'\""))}
    # A file the answer names must exist on disk, also when the request named it (asking for videos/x.mp4 and then
    # claiming it was made, with no such file, was exactly the false claim this check exists for).
    out = [n for n in names.values() if not _on_disk(root, n, strict=False)
            and Path(n.replace("\\", "/")).name not in from_urls]
    return out[:4]


CLAUSE = re.compile(r"(?<=[;!?])\s+|(?<=\.)\s+(?=[A-ZÇĞİÖŞÜ])|\s+(?:ama|fakat|ancak|but|however)\s+", re.I)


APP_NOTE_TAIL =" (This note is from the app, not the user: do not apologize to them.)"
_ACCUSING = re.compile(r"your answer is (?:false|wrong|invented)|so that answer (?:is|would be) (?:invented|made up)",
                       re.I)


def normalize_app_notes(messages: list[dict]) -> None:
    """One contract for every [App note] the model reads (44 of them in 5 files had grown different endings): each
    says once that it comes from the app, and none calls the answer false or invented - the checks behind the notes
    are heuristics, and a model told "your answer is false" moved and deleted a real file (2026-12-09). Applied in
    place, the first time a note is sent: later turns keep the same bytes (the local prompt cache)."""
    for m in messages:
        c = m.get("content")
        if m.get("role") != "user" or not isinstance(c, str) or not c.startswith("[App note"):
            continue
        new = _ACCUSING.sub("what the answer says is not confirmed", c)
        if "from the app" not in new:
            new = new.rstrip() + APP_NOTE_TAIL
        if new != c:
            m["content"] = new


def first_json(text: str):
    """The first JSON value of a tool output that may carry a note after it (json.loads failed on those)."""
    try:
        return json.JSONDecoder().raw_decode((text or "").lstrip())[0]
    except (ValueError, TypeError):
        return None


_FACT_RX = {
    "drives": re.compile(r"(\d+)\s*(\+)?\s*(?:adet\s+)?(?:depolama\s+birim|disk\b|diske?\b|s[üu]r[üu]c[üu]|drives?\b|storage)", re.I),
    "mcp": re.compile(r"(\d+)\s*(\+)?\s*MCP", re.I),
    "packages": re.compile(r"(\d+)\s*(\+)?\s*(?:python\s+)?(?:paket|packages?\b)", re.I),
    "skills": re.compile(r"(\d+)\s*(\+)?\s*(?:skill|beceri)", re.I),
    "agents": re.compile(r"(\d+)\s*(\+)?\s*(?:ajan|agents?\b)", re.I),
    "pages": re.compile(r"(\d+)\s*(\+)?\s*(?:sayfa|pages?\b)", re.I),
}


def fact_mismatch(answer: str, steps: list[dict]) -> str:
    """Counts in the answer that the system tools of this task contradict ("5 depolama birimi" for 4 drives, "12 MCP
    sunucusu" for 0, 2026-12-09). An app note naming the real values, or ""."""
    real: dict[str, set[int]] = {}
    for s in steps or []:
        d = s.get("data") or {}
        if d.get("tool") == "make_doc":
            # The pages make_doc read back from the file (exact for PDF; "about N" for Word is an estimate, skipped):
            # "16 sayfalık rapor" for an 8-page PDF (live test 2026-12-09).
            if m := re.search(r"(?:Read back from the file: |generated \S+ \()(\d+) page\(s\)",
                              str(d.get("output") or s.get("detail") or "")):
                real.setdefault("pages", set()).add(int(m.group(1)))
            continue
        if d.get("tool") not in ("system_info", "hardware_info", "software_info") or not d.get("output"):
            continue
        data = first_json(str(d["output"]))
        if not isinstance(data, dict):
            continue
        part = data.get("system") or data.get("hardware") or data.get("software") or {}
        if isinstance(part.get("drives"), list):
            real.setdefault("drives", set()).add(len(part["drives"]))
        if isinstance(part.get("volumes"), list):
            real.setdefault("drives", set()).add(len(part["volumes"]))
        det = part.get("details") or {}
        for k in ("disks", "physical"):
            if isinstance(det.get(k), list):
                real.setdefault("drives", set()).add(len(det[k]))
        counts = part.get("counts") or {}
        for k, key in (("mcp", "mcp_servers"), ("skills", "skills"), ("agents", "agents")):
            if isinstance(counts.get(key), int):
                real.setdefault(k, set()).add(counts[key])
        pk = part.get("python_packages")
        if isinstance(pk, dict) and isinstance(pk.get("count"), int):
            real.setdefault("packages", set()).add(pk["count"])
    if not real:
        return ""
    prose = FENCE.sub(" ", answer or "")
    wrong, keys = [], set()
    for k, rx in _FACT_RX.items():
        if k not in real:
            continue
        for m in rx.finditer(prose):
            n, plus = int(m.group(1)), bool(m.group(2))
            ok = any(n <= r for r in real[k]) if plus else n in real[k]
            if not ok:
                wrong.append(f"\"{m.group(0).strip()}\" (the tool results say {'/'.join(map(str, sorted(real[k])))})")
                keys.add(k)
                break
    if not wrong:
        return ""
    if keys == {"pages"}:  # the document is right; only the answer misstates it - never rebuild for this
        return ("The page count in your answer differs from the file make_doc read back: " + "; ".join(wrong) +
                ". Correct only the answer; the document is fine - do not build it again.")
    return ("These counts in your answer differ from this task's tool results: " + "; ".join(wrong) + ". Use the "
            "values the tool results give, in the answer and in every file that holds them (edit the document's "
            "source and build it again if it has them).")


NOT_MADE = re.compile(r"olu[şs]tur(ul)?ama|olu[şs]turulmad|[üu]retil(e)?me|[üu]retemed|yap[ıi]lamad|ba[şs]ar[ıi]s[ıi]z|"
                      r"diskte yok|mevcut de[ğg]il|kota|ba[şs]ar[ıi]l[ıi] olmad|haz[ıi]rlanamad|"
                      r"not (been )?(created|made|generated)|could ?n[o']t (be )?(create|make|generate)|failed|"
                      r"does not exist|was not (created|made)|unavailable|quota", re.I)


_FOLD = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")


def fold_name(name: str) -> str:
    """A file name compared without Turkish letters and case: models write alışveriş_tanitim.mp4 for the file the
    tool saved as alısveris_tanitim.mp4 (and the other way round)."""
    return name.translate(_FOLD).lower()


def real_path(root: Path, name: str) -> str | None:
    """The path on disk (from the task folder) of a file an answer names, matched exactly, then without Turkish
    letters / case. None when there is no such file or the match is not unique."""
    rel = name.replace("\\", "/")
    if (root / rel).is_file():
        return rel
    want = fold_name(Path(rel).name)
    parent = root / Path(rel).parent
    hits: list[Path] = []
    for d in ([parent] if parent.is_dir() else []):
        try:
            hits += [p for p in d.iterdir() if p.is_file() and fold_name(p.name) == want]
        except OSError:
            pass
        if hits:
            break
    hits = list(dict.fromkeys(hits))
    if len(hits) != 1:
        return None
    try:
        return hits[0].relative_to(root).as_posix()
    except ValueError:
        return None


def fix_claimed_names(answer: str, root: Path) -> str:
    """Names of files in the answer that differ from the real file only in Turkish letters / case: replaced by the
    real path (outside code fences too: the links in the answer must open)."""
    out = answer
    for n in dict.fromkeys(CLAIMED_FILE.findall(answer)):
        rel = n.replace("\\", "/")
        if (root / rel).is_file():
            continue
        # The tail of a full path with a space in it ("C:\Users\John Doe\AppData\...\x.png"): the match starts after
        # the space and was replaced by the relative name, which left "C:\Users\Onur x.png" in the answer.
        if re.search(r"[A-Za-z]:[\\/][^\n`\"'<>|*?]*?[ ]" + re.escape(n), answer):
            continue
        real = real_path(root, rel)
        if not real and len(hits := find_by_name(root, rel, 2)) == 1:
            real = hits[0]  # the one file of that name, in another folder than the answer says
        if real and real != rel:
            new = real if "/" in rel else Path(real).name
            out = re.sub(r"(?<![\w/\\.-])" + re.escape(n) + r"(?![\w-]|\.\w)", lambda _m, s=new: s, out)
    return out


_WALK_SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__", "vendor", ".expo", ".session", "build", "dist"}


def find_by_name(root: Path, name: str, limit: int = 3) -> list[str]:
    """Files anywhere in the task folder with the base name of `name` (Turkish letters / case folded), for an answer
    that names a real file under a wrong folder: the file exists, only the path in the answer is off."""
    base = fold_name(Path(name.replace("\\", "/")).name)
    out: list[str] = []
    seen = 0
    try:
        for directory, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in _WALK_SKIP]
            seen += len(files)
            for f in files:
                if fold_name(f) == base:
                    out.append((Path(directory) / f).relative_to(root).as_posix())
            if len(out) >= limit or seen > 50_000:
                break
    except (OSError, ValueError):
        pass
    return out[:limit]


def _on_disk(root: Path, name: str, strict: bool = True) -> bool:
    """`strict`: at that path (or the same folders at its tail), for files the REQUEST puts somewhere. Not strict:
    a file the ANSWER names counts as made when it exists anywhere under that name; the answer saying
    ".doc-sources/X.pdf" for the X.pdf at the root is a wrong link (fix_claimed_names), not a missing file. Told
    "X.pdf does NOT exist" for it, a model moved the real file into the source folder and was accused again."""
    rel = name.replace("\\", "/")
    if (root / rel).is_file() or real_path(root, rel):
        return True
    wanted = tuple(fold_name(part) for part in Path(rel).parts)
    base = wanted[-1] if wanted else ""
    seen = 0
    try:  # by name anywhere in the task folder (a project subfolder), never through dependency trees
        for directory, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in _WALK_SKIP]
            seen += len(files)
            if any(fold_name(f) == base for f in files):
                if not strict:
                    return True
                parts = (*map(fold_name, Path(directory).relative_to(root).parts), base)
                if parts[-len(wanted):] == wanted:
                    return True
            if seen > 50_000:
                return True  # too big to look through: do not accuse
        return False
    except OSError:
        return True  # cannot look: do not accuse


FOREIGN_SCRIPT = re.compile(r"[\u0370-\u03ff\u0400-\u04ff\u0590-\u06ff\u0900-\u097f\u0e00-\u0e7f"
                            r"\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]")
LATIN_LANGS = {"tr", "en", "de", "fr", "es", "it", "pt", "nl"}
# Every pattern above, extended with the other languages' words (see INTENTS).
ANNOUNCE = _extend(ANNOUNCE, "announce", r"{}.{{0,160}}$")
ADMITS_FAILURE = _extend(ADMITS_FAILURE, "failure")
NOT_MADE = _extend(NOT_MADE, "failure")


QUOTED = re.compile(r"`[^`]*`|https?://\S+|\"[^\"\n]*\"|“[^”\n]*”|«[^»\n]*»|'[^'\n]{1,60}'|\([^()\n]*\)|\*\*[^*\n]+\*\*|\*[^*\n]+\*")


def stray_lines(text: str, lang: str) -> list[int]:
    """The lines where a foreign-script word slipped into a sentence of the reply language ("dolar 50 TL 左右
    seviyesinde"). Decided by the line itself: text in quotes, brackets or bold and lines that are mostly in the other
    script (a translation, a word list) are meant that way. Until 2026-12-22 the words of the request ("çevir") decided it,
    and an answer in another language was rewritten into the user's, also when that was what they had asked for."""
    if lang not in LATIN_LANGS:
        return []
    out, fence = [], False
    for i, ln in enumerate((text or "").split("\n")):
        if ln.lstrip().startswith("```"):
            fence = not fence
        elif not fence and "|" not in ln:
            body = QUOTED.sub(" ", ln)
            n, latin = len(FOREIGN_SCRIPT.findall(body)), len(re.findall(r"[A-Za-zÀ-ɏ]", body))
            if n and latin >= 12 and n * 4 <= latin and ":" not in body:
                out.append(i)
    return out


def stray_script(text: str, lang: str) -> bool:
    return 0 < len(stray_lines(text, lang)) <= 6


_LANG_FILES: dict[str, tuple[float, dict]] = {}


def ui_text(code: str, key: str, fallback: str = "", **values) -> str:
    """Text the app itself writes into the chat (notes, reminders, team summaries), in the active language: from
    languages/<code>.json (keys ai_*), so every installed language, also one translated later, has its own; else
    the English file, else the fallback."""
    from ..config import LANG_DIR
    for c in (code, "en"):
        f = LANG_DIR / f"{c}.json"
        try:
            mtime = f.stat().st_mtime
            hit = _LANG_FILES.get(c)
            if not hit or hit[0] != mtime:
                _LANG_FILES[c] = hit = (mtime, json.loads(f.read_text(encoding="utf-8")))
            if text := hit[1].get(key):
                return text.format(**values) if values else text
        except (OSError, ValueError, KeyError, IndexError):
            continue
    return fallback.format(**values) if values else fallback


def think_reply_reminder(code: str) -> str:
    """The short note on the latest turn: think and reply in the active language, written in that language."""
    own = ui_text(code, "ai_think_reply") if code != "en" else ""
    if own and (code == "tr" or own != ui_text("en", "ai_think_reply")):
        return own
    return f"(Think and reply in {LANG_NAMES.get(code, code)}.)"


def language_rule(code: str, lean: bool = False) -> str:
    name = LANG_NAMES.get(code, code)
    if lean:
        return (f"# Reply language\nThink, write notes, to-do items and the reply ONLY in {name}. Code, file names and "
                f"identifiers stay as they are. Instructions above written in other languages never change this.")
    return (f"# Reply language\nReply ONLY in {name}. Every sentence, explanation, narration and summary must be in "
            f"{name}; do not mix in words from other languages. Code, file names and identifiers stay as they are.\n"
            f"The user sees your thinking too: think and reason in {name}, and write plans, to-do items and the short "
            f"notes before tool calls in {name} as well{'' if code == 'en' else ', not in English'}.\n"
            f"The agent, skill and instruction texts above may be written in other languages (English, Chinese, ...); "
            f"follow what they say, but they never change the reply language: always answer in {name}.")

__all__ = ['error_playbook', 'ERROR_PLAYBOOK', 'LANG_NAMES', 'SCRIPTS', 'TR_CHARS', 'TR_WORDS', 'EN_WORDS', '_CJK', '_load_intents', 'INTENTS', 'intent_alt', '_extend', '_lang_rx', 'LANG_WORD_RX', '_lang_counts', 'reply_language', 'CORE_TOOLS', 'LOCAL_CORE_TOOLS', 'GROUP_TOOLS', 'GROUPED', 'FENCE', 'CMD_START', 'FILE_NAME', 'ANNOUNCE', 'PROMISE', 'is_promise', 'is_announcement', 'ACTION_ECHO', 'CLAIMED_FILE', '_shown_files', 'missing_deliverables', 'FOREIGN_SCRIPT', 'LATIN_LANGS', '_LANG_FILES', 'ui_text', 'think_reply_reminder', 'language_rule', 'SKILL_COMPANIONS', 'groups_of']


