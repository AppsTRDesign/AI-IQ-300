"""Web and place tools: web_search, fetch_url (downloads, GitHub), research, my_location, system_info, places, browser_check, web_screenshot.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import hashlib
import os
import tempfile
import time
import zipfile
from contextvars import ContextVar
import json
import re
from pathlib import Path
from .. import policy
from ..process_manager import manager

from . import info_fields, registry
from .registry import S, ToolResult, _network_gate, _path, _rel, clip, gate, keep_shot, shown, tool  # noqa: F401
from .shell_tools import _port_busy


def clean_query(args: dict, body: str) -> str:
    """The search words of a call, never pieces of the protocol: a query that ran into the next tag
    (tahmini">\\n<tool name="todo), a todo list given as the body ([{"content": ...}]) or stray quotes and '>'.
    Empty when nothing usable is left (the caller refuses the call instead of searching for garbage)."""
    for cand in (body or "", str(args.get("query") or ""), str(args.get("q") or "")):
        q = re.split(r'["\']?\s*/?>?\s*</?tools?\b', cand, maxsplit=1)[0]
        q = q.strip()
        # 'query="konu"' as the value itself (a native call's argument or a body the parser could not lift): the words
        if (m := re.fullmatch(r'(?:query|q|search|keywords?)\s*[=:]\s*(["\']?)(.+?)\1\s*(?:,?\s*\w+\s*=\s*\S+\s*)*', q, re.I)):
            q = m.group(2)
        if q[:1] == "{":
            # Y8 (2026-12-09): {"query": "...", "language": "tr"} - the arguments as JSON: the words are its query
            try:
                obj = json.loads(q)
            except ValueError:
                obj = None
            if isinstance(obj, dict):
                words = next((obj[k] for k in ("query", "q", "search", "keywords", "keyword", "text")
                              if isinstance(obj.get(k), (str, list)) and obj.get(k)), "")
                q = " ".join(map(str, words)) if isinstance(words, list) else str(words)
        if not q or q[:1] in "[{" and re.search(r'"\w+"\s*:', q[:200]):
            continue  # a JSON value (a todo list, the arguments object) is not a query
        q = re.sub(r"^[>\s]+|[>\s/]+$", "", q)
        if q.count('"') % 2:  # a lone quote is the tag's, "exact phrase" quotes stay
            q = q[:-1] if q.endswith('"') else q[1:] if q.startswith('"') else q.replace('"', "")
        q = re.sub(r"\s+", " ", q)[:300].strip()
        if len(q) >= 2:
            return q
    return ""


def read_urls(ctx) -> set:
    """F4-4: the addresses this task has read (web_search, research, fetch_url), in one spelling."""
    s = ctx.__dict__.get("read_urls")
    if s is None:
        s = ctx.__dict__["read_urls"] = set()
    return s


NO_QUERY = ("Not searched: the call has no search words (its value was a piece of another call or a JSON list). "
            "Call it again with only the words to search between the tags, and close every call with </tool>.")


def _engine_line(engines: list, states: dict) -> str:
    """Which engines answered, and that the backups were used when SearXNG did not (Sorun 62: the caller saw neither)."""
    line = f"Engines: {', '.join(dict.fromkeys(engines)) or 'none answered'}"
    sx = str(states.get("searxng") or "")
    if sx and not sx.startswith("ok"):
        line += f" (SearXNG: {sx[:90]}; the backup engines were asked instead)"
    if not engines:
        line += " - " + "; ".join(f"{k}: {str(v)[:60]}" for k, v in list(states.items())[:10])
    return line


_YEAR = re.compile(r"(?<![\w./-])(20\d\d)(?:\s*[-/]\s*20\d\d)?(?![\w./-])")
WEB_NAMES = ("web_search", "research", "fetch_url", "web_screenshot", "browser_")


# a product name that carries its version (Qwen2.5-Coder, StarCoder2, gpt-4o, RTX4090) and a bare version (V2, 3.1, 405B);
# an error or part number (TS2307, CVE-2026) is neither
_GLUED = re.compile(r"(?![A-Z]+-?\d{3,}$)(?=[^\d]*[A-Za-z]{2})[A-Za-z][\w.+-]*\d[\w.+-]*$")
_BARE = re.compile(r"[vV]?\d+(?:\.\d+)*[A-Za-z]?$")


def _talked(ctx) -> tuple[str, str] | None:
    """(what the user, the files and the programs said here, what the web said here). None: the conversation is not here
    to look at (another program's call)."""
    talk = getattr(ctx, "talk", None)
    if talk is None:
        return None
    text, web, web_calls = [str(ctx.goal or "")], [], set()
    for m in talk():
        for c in m.get("tool_calls") or []:
            if str((c.get("function") or c).get("name") or "").startswith(WEB_NAMES):
                web_calls.add(c.get("id"))
        if m.get("role") in ("user", "tool"):
            c = m.get("content")
            (web if m.get("role") == "tool" and m.get("tool_call_id") in web_calls else text).append(
                c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)[:20000])
    # the app's own line about the names it left out does not count as a page that names them
    return "\n".join(text), re.sub(r"\n(?:Searched|The pages of the search) without [^\n]*", "", "\n".join(web))


def _own_names(words: list[str], said: str) -> list[int]:
    """Places of the versions in a query that only the model's memory gave: a program with its version behind it ("Gradle 8.5") loses
    the version nobody named. A name itself is never taken out ("base64 decode javascript" was searched without base64, 2026-12-26);
    a list of names from memory gets a second search without them (_name_list)."""
    said = said.lower()

    def known(w: str) -> bool:
        return re.search(r"(?<![\w.])" + re.escape(w.lower()) + r"(?!\w|\.\d)", said) is not None
    out: list[int] = []
    i = 0
    while i < len(words):
        j = i
        while j < len(words) and re.match(r"[A-Z(]|[vV]?\d", words[j]) or j < len(words) and _GLUED.match(words[j]):
            j += 1
        run = [(k, words[k].strip("(),;:")) for k in range(i, j)]
        # a bare number is a version only behind a name: "Gradle 8.5", never "top 10" or an error's number
        out += [k for n, (k, w) in enumerate(run) if k not in out and n and _BARE.fullmatch(w) and ("." in w or w[0] in "vV")
                and not known(w)]
        i = max(j, i + 1)
    return sorted(out)


def _name_list(words: list[str], said: str) -> list[int]:
    """Places of the names nobody here and no page has named, two or more of them in a row of three or more names
    ("DeepSeek Coder Qwen CodeLlama")."""
    said, out, run = said.lower(), [], []
    for i, w in enumerate([*words, ""]):
        bare = w.strip("(),;:")
        if re.match(r"[A-Z][\w.+-]*[a-z]", bare) or run and re.fullmatch(r"[vV]\d+", bare) or _GLUED.match(bare) and re.search(r"[A-Z]|\d[.-]|-\w*\d", bare):
            run.append((i, not re.search(r"(?<!\w)" + re.escape(bare.lower()) + r"(?!\w)", said)))
            continue
        new = [k for k, unknown in run if unknown]
        out += new if len(run) > 2 and len(new) > 1 else []
        run = []
    return out if len(words) - len(out) > 3 else []


def todays_query(ctx, q: str) -> tuple[str, str, str]:
    """(the query, what to tell the model, the query that is searched first or ""). A past year nobody named comes from the model's memory: DeepSeek knew that it
    was December 2026 and searched "best open source coding AI models 2025", so it read last year's lists (2026-12-25).
    The same goes for product names with a version (_own_names), until a page of today has named them."""
    if (talked := _talked(ctx)) is None:
        return q, "", ""
    now, gone = time.localtime().tm_year, []
    named = set(re.findall(r"(?<!\d)20\d\d(?!\d)", talked[0]))
    if str(now) in q:  # "2025 2026": it knows where it stands and compares
        named |= set(re.findall(r"20\d\d", q))

    def drop(m):
        years = re.findall(r"20\d\d", m[0])
        if any(y in named or int(y) >= now for y in years):
            return m[0]
        gone.extend(years)
        return " "
    parts = re.split(r'("[^"]*")', q)  # an exact phrase stays as it is
    parts = [p if p[:1] == '"' else _YEAR.sub(drop, p) for p in parts]
    names: list[str] = []
    for n, p in enumerate(parts):
        words = p.split() if p[:1] != '"' else []
        if out := _own_names(words, "\n".join(talked)):
            names += [words[k] for k in out]
            parts[n] = f" {' '.join(w for k, w in enumerate(words) if k not in out)} "
    new = re.sub(r"\s+", " ", "".join(parts)).strip()
    gone += names
    if not gone or len(new.split()) < 3:
        new, gone = q, []
    # names without a version may be what the search is about: both searches run, the one without them leads
    words = new.split()
    if '"' not in new and (out := _name_list(words, "\n".join(talked))):
        names = [words[k] for k in out]
        return new, (f"\nThe pages of the search without {' '.join(dict.fromkeys([*gone, *names]))} come first: nobody here and no page "
                     "named that, it came from your memory, which is older than today. Take the names and versions from these "
                     "results."), " ".join(w for k, w in enumerate(words) if k not in out)
    if not gone:
        return q, "", ""
    return new, (f"\nSearched without {' '.join(dict.fromkeys(gone))}: nobody here and no page named that, it came from your memory, which is "
                 "older than today. Take the names and versions from these results; to search an exact name, put it in quotes."), ""


def _today_line() -> str:
    """At the head of every search result: what the ages of its sources are counted from."""
    return (f"Today is {time.strftime('%Y-%m-%d')}. A source's own date stands beside it when known; for versions, settings, prices and "
            "error fixes go by the newest or the official one.")


def _when(x: dict) -> str:
    from . import web
    return f" ({d})" if (d := web.dated(x.get("dates") or x.get("date"))) else ""


@tool("web_search", '<tool name="web_search">query</tool>',
      "Search the web (several engines merged). Returns titles, URLs and snippets, and the text of the top two "
      "sources (read for you). Use research for more sources, fetch_url for one page.",
      {"query": S("Topic words; no year, version or product name from your memory. What you know is older than today: find the current ones first.")}, main="query", required=("query",))
async def web_search(ctx, args, body):
    from . import web
    if not (q := clean_query(args, body)):
        return ToolResult(False, NO_QUERY)
    q, told, first = todays_query(ctx, q)
    if msg := await registry._network_gate(ctx, {"tool": "web_search", "query": q}):
        return ToolResult(False, msg)
    # The top two results are read as well: models answered from the snippets alone (web_search only, no page read,
    # in the user's chats), so facts and dates came from 200-character fragments and nothing on the cards was "read".
    claimed = read_urls(ctx)
    before = set(claimed)
    # a quick search stays quick: slow pages are left as snippets
    states: dict = {}
    r = await web.research(q, sources=2, deadline=8, claimed=claimed, report=states, first=first)
    results, engines, pages = r["results"], r["engines"], r["pages"]
    read = {p["url"] for p in pages}
    text = "\n".join(f"- {x['title']} <{x['url']}>{_when(x)}" + (" (already read in this task)" if web._canon(x["url"]) in before
                                                        else "") + f"\n  {x['snippet']}" for x in results)
    if pages:
        text += "\n\nRead for you (the top sources):\n\n" + "\n\n".join(
            f"## {p['title']}\nURL: {p['url']}{_when(p)}\n{p['excerpt'][:2500]}" for p in pages)
    cards = [{"title": x["title"], "url": x["url"], "snippet": _card_text(x.get("snippet", "")),
              **({"read": True} if x["url"] in read else {})} for x in results[:12]]
    text = text and _today_line() + told + "\n\n" + clip(text, 9000) + "\n\n" + _engine_line(engines, states)
    return ToolResult(bool(results), text or "no results. " + _engine_line(engines, states),
                      {"results": cards, "engines": engines, "sources": [p["url"] for p in pages]})


@tool("fetch_url", '<tool name="fetch_url" url="https://..." query="optional: what to look for"></tool>',
      "Read a web page as plain text (JS pages too), or an online document with page numbers (PDF, Word, Excel,"
      " PowerPoint, CSV, Markdown); query gets the matching passages of a long one. save= writes a local file "
      "instead. If the result says BLOCKED, do not retry it.",
      {"url": S("https:// URL"), "query": S("Optional: what to look for in a long document"),
       "start_index": {"type": "integer", "minimum": 0, "description": "Read the next portion of plain text using its reported offset"},
       "expected_member": S("Required exact ZIP entry. Set save to require an archive even if Gradle is installed."),
       "save": S("Optional: download the file to this path in the working folder instead of reading it (zip, "
                 "installer, image, any binary). Archives and binaries are saved automatically. At most 500 MB: a "
                 "bigger file (a model .gguf / .safetensors, a disk image) goes with run: curl.exe -L --fail -o "
                 "<file> <url>, notify=true, which shows its progress")}, required=("url",))
async def fetch_url(ctx, args, body):
    from . import web
    url = args.get("url") or body.strip()
    try:
        start_index = max(0, int(args.get("start_index") or 0))
    except (TypeError, ValueError):
        return ToolResult(False, "start_index must be a nonnegative integer.")
    save = str(args.get("save") or "").strip()
    name = re.sub(r"[?#].*", "", url).rstrip("/").rsplit("/", 1)[-1]
    if not save and DOWNLOAD_EXT.search(name):
        # A zip / installer / package read as text is useless, and a weak model then said "downloaded" and tried to
        # unzip a file that was never written. Save it and say where.
        save = name if not re.fullmatch(r"(main|master|[\w.-]*\d[\w.-]*)\.(zip|tar\.gz|tgz)", name) else \
            "-".join(p for p in re.findall(r"github\.com/[^/]+/([^/]+)", url)[:1] + [name])
    required = str(args.get("expected_member") or "").strip()
    gradle = re.fullmatch(r"https://(?:services|downloads)\.gradle\.org/distributions/gradle-([\d.]+)-(bin|all)\.zip", url)
    if gradle and save:
        version = gradle[1]
        if not required and not args.get("save") and gradle[2] == "bin":
            from . import mobile
            status = await mobile.build_status()
            if status.get("gradle") == version and status.get("gradle_path"):
                return ToolResult(True, f"Gradle {version} installed: {status['gradle_path']}. No ZIP downloaded. "
                                  f"Use mobile_env action=wrapper gradle_version={version} or specify save for the archive.",
                                  {"local_tool": True})
            if exe := mobile.cached_gradle(version):
                return ToolResult(True, f"Gradle {version} cached at {exe}. Specify save to download a ZIP.",
                                  {"local_tool": True})
        required = required or f"gradle-{version}/bin/gradle"
    if required and not save:
        return ToolResult(False, "Specify save for an archive URL without a known extension.")
    if save and ctx.grant is not None and "write_file" not in ctx.grant:
        return ToolResult(False, "This connection may only read, so nothing is saved on the computer. Read a page instead, "
                          "or the user raises the access level in Settings > MCP.")
    if msg := await registry._network_gate(ctx, {"tool": "fetch_url", "url": url}):
        return ToolResult(False, msg)
    if save:
        if required:
            return await _download(ctx, url, save, required)
        return await _download(ctx, url, save)
    whole = ""
    if not start_index and (repo := _github_repo(url)):
        # A model read a repository file by file through the API / blob pages (rate limited, slow, it looped): from
        # the third read of one repository, point it at the one-step download instead.
        reads = getattr(ctx, "gh_reads", None)
        if reads is None:
            reads = ctx.gh_reads = {}
        reads[repo] = reads.get(repo, 0) + 1
        if reads[repo] == 4:  # said once with the file, not instead of it (2026-12-26)
            whole = f"\n\n[Many files of {repo}? One step brings them all: git clone --depth 1 https://github.com/{repo}.git]"
    query = str(args.get("query") or "") if args.get("url") else ""
    r = await web.fetch(url, 8000, query, start_index=start_index) if start_index else await web.fetch(url, 8000, query)
    if not r.get("ok"):
        return ToolResult(False, r.get("error") or f"failed (HTTP {r.get('status') or '?'}, nothing readable)",
                          {"blocked": r.get("blocked", False)})
    next_index = r.get("next_index")
    continuation = f"\n\n[More text: call fetch_url with the same URL and start_index={next_index}.]" if next_index else ""
    read_urls(ctx).add(web._canon(url))
    return ToolResult(True, f"# {r.get('title') or url}\n(source: {url}, via {r['via']}; {web.dated(r.get('dates')) or 'the page states no date'}; read as text)\n\n"
                      f"{r['text']}{continuation}{whole}", {"url": url, "saved": False, "next_index": next_index})


DOWNLOAD_EXT = re.compile(r"\.(zip|7z|rar|tar|tgz|tar\.gz|tar\.bz2|tar\.xz|gz|bz2|xz|exe|msi|msix|dmg|pkg|deb|rpm|"
                          r"appimage|apk|jar|war|whl|nupkg|phar|iso|img|bin|so|dll)$", re.I)


def _github_repo(url: str) -> str:
    """owner/repo when the URL reads one file or folder of a GitHub repository (API contents, blob, tree, raw)."""
    m = (re.match(r"https?://api\.github\.com/repos/([\w.-]+/[\w.-]+)/(contents|git/trees|readme)", url)
         or re.match(r"https?://github\.com/([\w.-]+/[\w.-]+)/(blob|tree|raw)/", url)
         or re.match(r"https?://raw\.githubusercontent\.com/([\w.-]+/[\w.-]+)/", url))
    return m.group(1) if m else ""


BINARY_SAVE = re.compile(r"\.(pdf|zip|7z|rar|gz|tgz|tar|exe|msi|dmg|apk|whl|jar|png|jpe?g|gif|webp|mp[34]|wav|"
                         r"ogg|webm|mov|docx|xlsx|pptx|onnx|gguf|bin|safetensors|ttf|otf|woff2?)$", re.I)


SAVE_MAX = 500 * 1024 * 1024


def _too_large(url: str, target, size: int = 0) -> ToolResult:
    """The way on for a file over fetch_url's limit. The size the server reports is checked before anything is read:
    a 5.5 GB model file used to be read for a minute, 500 MB thrown away, with only "larger than 500 MB" to go on."""
    what = f"{size / 1024 ** 3:.1f} GB" if size >= 1024 ** 3 else f"{size / 1024 ** 2:.0f} MB" if size else "over 500 MB"
    return ToolResult(False, f"download failed: too large for fetch_url ({what}; it saves at most 500 MB) - nothing "
                             f"was saved. Download it as a background job instead: run with notify=true, command "
                             f"curl.exe -L --fail -o \"{target.name}\" \"{url}\" (the progress bar shows size, speed "
                             f"and time left; the task goes on meanwhile).", {"too_large": True, "size": size})


DOWNLOAD_STEP = ContextVar("download_step", default=None)


def download_request(args, body):
    name = re.split(r"[?#]", args.get("url") or body or "")[0].rstrip("/").split("/")[-1]
    return bool(args.get("save") or DOWNLOAD_EXT.search(name))


def check_member(path, expected):
    with zipfile.ZipFile(path) as archive:
        entry = archive.getinfo(expected)
        if entry.is_dir():
            raise ValueError(f"Expected a file: {expected}")


async def _download(ctx, url: str, save: str, expected="") -> ToolResult:
    """fetch_url save=...: the file at the URL into the working folder (streamed, SAVE_MAX at most)."""
    import httpx
    target = _path(ctx, save)
    if msg := await gate(ctx, {"tool": "write_file", "path": str(target), "sha": hashlib.sha256(url.encode()).hexdigest()[:16]},
                         policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    target.parent.mkdir(parents=True, exist_ok=True)
    if expected and target.is_file() and not ctx.cancel.is_set():
        try:
            await asyncio.to_thread(check_member, target, expected)
        except (zipfile.BadZipFile, KeyError, ValueError, OSError):
            pass
        else:
            return ToolResult(True, f"Existing archive contains {expected}: {save}. No transfer.",
                              {"path": _rel(ctx, target), "reused": True})
    fd, name = tempfile.mkstemp(dir=target.parent, suffix=".part")
    os.close(fd)
    tmp = Path(name)
    size = total = 0
    sid = DOWNLOAD_STEP.get() if getattr(ctx, "live", None) else None
    last = 0.0

    def progress(force=False):
        nonlocal last
        if sid and (force or time.monotonic() - last >= 0.3):
            last = time.monotonic()
            ctx.live("fetch", target.name, "running", {"tool": "fetch_url", "downloading": True,
                                                      "bytes": size, "total": total or None}, sid)
    try:
        progress()
        async with httpx.AsyncClient(follow_redirects=True, timeout=httpx.Timeout(30, read=120),
                                     headers={"User-Agent": "Mozilla/5.0 (AI IQ 300 downloader)"}) as c:
            async with c.stream("GET", url) as r:
                if r.status_code >= 400:
                    return ToolResult(False, f"download failed: HTTP {r.status_code} for {url}")
                try:
                    total = int(r.headers.get("content-length") or 0)
                except ValueError:
                    total = 0
                if r.headers.get("content-encoding") or total < 0:
                    total = 0
                if total > SAVE_MAX:
                    return _too_large(url, target, total)
                ctype = r.headers.get("content-type", "").lower()
                if (ctype.startswith(("text/html", "application/json")) and BINARY_SAVE.search(target.name)):
                    # a sign-in / error page saved under a .pdf / .zip name would replace a good file with junk
                    head = (await r.aread())[:400].decode("utf-8", "replace")
                    return ToolResult(False, f"download failed: {url} answered a web page ({ctype.split(';')[0]}), not "
                                             f"the {target.suffix} file - nothing was saved. Start of the answer: {head}")
                with open(tmp, "wb") as f:
                    async for chunk in r.aiter_bytes(1 << 16):
                        size += len(chunk)
                        if size > SAVE_MAX:
                            raise OverflowError
                        if ctx.cancel.is_set():
                            raise InterruptedError
                        f.write(chunk)
                        progress()
        progress(True)
        if total and size != total:
            raise ValueError(f"Incomplete transfer {size}/{total}")
        if expected:
            await asyncio.to_thread(check_member, tmp, expected)
        if ctx.cancel.is_set():
            raise InterruptedError
        tmp.replace(target)
    except asyncio.CancelledError:
        if sid:
            ctx.live("fetch", target.name, "error", {"tool": "fetch_url", "cancelled": True,
                                                    "bytes": size, "total": total or None}, sid)
        raise
    except InterruptedError:
        tmp.unlink(missing_ok=True)
        return ToolResult(False, "download stopped: the task was stopped - nothing was saved.",
                          {"bytes": size, "total": total or None, "cancelled": True})
    except OverflowError:  # no size given by the server: found out while reading
        tmp.unlink(missing_ok=True)
        return _too_large(url, target)
    except Exception as e:  # noqa: BLE001
        tmp.unlink(missing_ok=True)
        return ToolResult(False, f"download failed: {type(e).__name__}: {str(e)[:200]}",
                          {"download_failed": True, "bytes": size, "total": total or None})
    finally:
        tmp.unlink(missing_ok=True)
    rel = _rel(ctx, target)
    ctx.files_changed.append(rel)
    hint = ""
    if re.search(r"\.zip$", rel, re.I):
        hint = (f" Unpack: PowerShell `Expand-Archive -Path '{rel}' -DestinationPath . -Force`, or `tar -xf {rel}` "
                "(Windows 10+, macOS, Linux). A GitHub ZIP unpacks into <repo>-<branch>/.")
    elif re.search(r"\.(tar\.gz|tgz|tar\.\w+|tar)$", rel, re.I):
        hint = f" Unpack: `tar -xf {rel}`."
    return ToolResult(True, f"downloaded {url} -> {rel} ({size:,} bytes; a file on disk, not text).{hint}",
                      {"path": rel, "created": True, "saved": True, "url": url, "bytes": size, "total": total or None})


@tool("research", '<tool name="research">question or topic</tool>',
      "Web research: searches several engines and reads the best sources in parallel. Returns excerpts with URLs. "
      "Prefer this for factual or current questions; cite the URLs in your answer.",
      {"query": S("Topic words; no year, version or product name from your memory. What you know is older than today: find the current ones first.")}, main="query", required=("query",))
async def research(ctx, args, body):
    from . import web
    if not (q := clean_query(args, body)):
        return ToolResult(False, NO_QUERY)
    q, told, first = todays_query(ctx, q)
    if msg := await registry._network_gate(ctx, {"tool": "research", "query": q}):
        return ToolResult(False, msg)
    states: dict = {}
    r = await web.research(q, claimed=read_urls(ctx), report=states, first=first)
    parts = [f"{_today_line()} {_engine_line(r['engines'], states)}{told}"]
    parts += [f"## {p['title']}\nURL: {p['url']}{_when(p)}\n{p['excerpt']}" for p in r["pages"]]
    if r["blocked"]:
        parts.append("Blocked by site protection (not readable): " + ", ".join(r["blocked"]))
    if len(r["pages"]) < 2 and r["results"]:  # few readable sources: the other results' snippets help too
        read = {p["url"] for p in r["pages"]}
        parts.append(("No source could be read. " if not r["pages"] else "") + "Search snippets:\n" +
                     "\n".join(f"- {x['title']} <{x['url']}>{_when(x)}: {x['snippet']}" for x in r["results"] if x["url"] not in read))
    # the result cards of the step (title, site, a short excerpt; the sources it read first)
    read_now = {p["url"] for p in r["pages"]}
    cards = [{"title": p["title"], "url": p["url"], "snippet": _card_text(p["excerpt"]), "read": True} for p in r["pages"]]
    cards += [{"title": x["title"], "url": x["url"], "snippet": _card_text(x.get("snippet", ""))}
              for x in r["results"] if x["url"] not in read_now]
    return ToolResult(bool(r["pages"] or r["results"]), clip("\n\n".join(parts), 14000),
                      {"sources": [p["url"] for p in r["pages"]], "results": cards[:12], "engines": r["engines"]})


def _card_text(text: str) -> str:
    """A result card's excerpt: the first readable sentences, no Markdown / structured-data lines."""
    lines = [ln.strip() for ln in str(text or "").split("\n")
             if ln.strip() and not re.match(r"^(\[Structured data\]|[A-Z][A-Za-z]+:\s|#+\s*$|URL:)", ln.strip())]
    return re.sub(r"\s+", " ", re.sub(r"[#*`>|]+", " ", " ".join(lines)))[:260].strip()


@tool("my_location", '<tool name="my_location"></tool>',
      "The user's current location (this device's Wi-Fi/GPS through the app, else approximate from the internet "
      "address) with its street address and accuracy. Use it when the user says near me / here / around me / "
      "yakınımda / buralarda, then search places around it (places near=\"me\" does this by itself).",
      {"fresh": {"type": "boolean", "description": "Ask again instead of the location of the last minutes"}})
async def my_location(ctx, args, body):
    from .. import location
    if msg := await registry._network_gate(ctx, {"tool": "my_location"}):
        return ToolResult(False, msg)
    loc = await location.current("tr" if ctx.lang == "tr" else "en", str(args.get("fresh", "")).lower() in ("true", "1"))
    return ToolResult("error" not in loc, location.describe(loc), {k: loc.get(k) for k in ("lat", "lon", "accuracy_m", "source")})


async def _sysinfo(ctx, args, part: str, name: str, query: str = "") -> ToolResult:
    from . import sysinfo
    from .. import places
    at = places.for_ctx(ctx) if part != "now" else None
    if at and str(args.get("machine") or "").strip().lower() != "user_pc":  # was "local", which models read as "the machine here" (2026-12-22)
        # While the chat works at a place, "this machine" is that one: with the report of the user's own PC first and a
        # warning on top, 120B still answered with the PC's name and drives twice (codespace, 2026-12-22).
        f = places.known_facts(at)
        shell = "PowerShell" if f.get("system") == "windows" else "bash"
        seen = time.strftime("%Y-%m-%d %H:%M", time.localtime(f["at"])) if f.get("at") else "not yet"
        rows = "\n".join(f"{k}: {f[k]}" for k in ("host", "os", "arch", "user", "cpu", "ram", "sudo") if f.get(k))
        tools = ", ".join(f"{k} {v}".strip() for k, v in (f.get("tools") or {}).items())
        return ToolResult(True, f"This chat works on {places.line(at)}; this report is about that machine, as last read there ({seen}):\n"
                                f"{rows or '(nothing read yet)'}\ninstalled: {tools or 'no common tool'}\n"
                                f"For live numbers (free disk, memory in use, load, processes, other programs) run a command there in {shell}. "
                                f"The user's own computer (where the app runs) is another machine: {name} with machine=user_pc.")
    if name == "hardware_info" and args.get("fields") is None and ctx.__dict__.get("sysinfo_overview"):
        # system_info already gave OS, RAM, drives and VRAM in this task (or in this same reply): only the details
        # it lacks come here - the donanım report carried the same ~1.5K tokens twice (2026-12-09).
        part = "hardware-extra"
    try:
        text = await asyncio.to_thread(sysinfo.selected_report, name, args, part, ctx.root, query)
    except Exception as e:  # noqa: BLE001 - a missing source must not break the task
        return ToolResult(False, f"{name} failed: {e}")
    if at:
        text = f"[The user's own computer, not {places.line(at)} where this chat's commands run.]\n\n" + text
    return ToolResult(True, text)


MACHINE = {"machine": {"type": "string", "description": "Only when the chat works at another machine (WSL, SSH, codespace, tunnel): "
                                                          "left out, the tool describes that machine; user_pc describes the user's own computer instead"}}


NOW_NOTE = "The default answer starts with now: today's date, time, weekday and time zone of this computer."


@tool("system_info", '<tool name="system_info"></tool>',
      "Quick overview of this computer and this app (instant): OS, CPU, cores, RAM total/free, GPU and VRAM, drives "
      "with free space and disk type (SSD/HDD), the app's name, version, GitHub repo, folders and active model. "
      + NOW_NOTE + " part=now: date and time only. For details call hardware_info, software_info or mobile_info "
      "instead of this; never systeminfo/wmic/findstr/pip list commands." + info_fields.description(info_fields.SYSTEM),
      {**info_fields.params(info_fields.SYSTEM), "part": {"type": "string", "description": "summary (default) | now (date and time only) | all (everything, slow)"}, **MACHINE})
async def system_info(ctx, args, body):
    return await _sysinfo(ctx, args, str(args.get("part") or body or "summary").strip(), "system_info")


@tool("hardware_info", '<tool name="hardware_info"></tool>',
      "Every hardware detail of this computer: CPU (cores, cache, base clock), RAM modules (maker, speed, slot), GPU, "
      "driver and VRAM, motherboard, BIOS, physical disks with health, each drive letter's disk and type (SSD/HDD), "
      "network adapters, monitors, battery, OS install / boot time. After system_info in the same task it leaves out "
      "what system_info already gave (OS, RAM totals, drives, VRAM)."
      + info_fields.description(info_fields.HARDWARE), {**info_fields.params(info_fields.HARDWARE), **MACHINE})
async def hardware_info(ctx, args, body):
    return await _sysinfo(ctx, args, "hardware", "hardware_info")


@tool("software_info", '<tool name="software_info"></tool>',
      "The software side: the working folder of this chat and its dependency files, shells, CLI tools on PATH (node, "
      "npm, git, gh, php, java, docker, ffmpeg...), the app Python and every package in it, global npm packages, "
      "connected MCP servers and their tools, active web search engines, usable stock-photo / image services, how to "
      "find and download a GitHub project, skills, agents, commands and model providers, with their real counts. "
      "Python packages and MCP tools come as counts: query=<name> lists the matching packages / tools (query=<mcp "
      "server> all its tools). Use it before installing something." + info_fields.description(info_fields.SOFTWARE),
      {**info_fields.params(info_fields.SOFTWARE), "query": {"type": "string", "description": "Optional: a package, MCP server or tool name to list in full"}, **MACHINE})
async def software_info(ctx, args, body):
    res = await _sysinfo(ctx, args, "software", "software_info", str(args.get("query") or body or "").strip())
    if res.ok and args.get("fields") is None:
        from . import sysinfo
        # kept for the figure check of documents made from this result (make_doc: "29 skill" when there are 30)
        ctx.__dict__["app_counts"] = sysinfo.app_counts()
    return res


@tool("mobile_info", '<tool name="mobile_info"></tool>',
      "The mobile toolchain the app keeps in its data folder: Android SDK, platforms, build tools, emulator and AVDs, "
      "Gradle, JDK, Kotlin set, Maestro (iOS simulator on macOS). For setting up or running devices use mobile_env."
      + info_fields.description(info_fields.MOBILE), info_fields.params(info_fields.MOBILE))
async def mobile_info(ctx, args, body):
    return await _sysinfo(ctx, args, "mobile", "mobile_info")


@tool("app_settings", '<tool name="app_settings"></tool>',
      "The user's own settings in AI IQ 300 that matter for the work: their language and standing rules, access level, working "
      "folder, main model, model pool, coding agents, the services set up for search, images, video, photos and voices, "
      "connected MCP servers, limits. Read it once before larger work and go by it. Keys and passwords are never in it.", {})
async def app_settings(ctx, args, body):
    from .. import mcp_prefs
    return ToolResult(True, await asyncio.to_thread(mcp_prefs.text, _granted(ctx), ctx.root))


def _granted(ctx) -> str:
    """The access level of the MCP connection a call came over; "" in the app itself."""
    return ("read" if "write_file" not in ctx.grant else ctx.mode) if ctx.grant is not None else ""


@tool("health_check", '<tool name="health_check"></tool>',
      "AI IQ 300 version, MCP access, workspace free space, AI providers and quota (5 h / 7 d), local server "
      "reachability, model pool, connected MCP servers and coding agents."
      + info_fields.description(info_fields.HEALTH), info_fields.params(info_fields.HEALTH))
async def health_check(ctx, args, body):
    from .. import mcp_server
    return ToolResult(True, await mcp_server.health_check(
        **{k: args[k] for k in ("fields", "compact") if k in args}, access=_granted(ctx)))


@tool("places", '<tool name="places" near="Kadıköy, İstanbul" radius="1500" map="true">kahve dükkanı</tool>',
      "Find places on a map (venues, shops, restaurants, hotels, pharmacies, competitors...) near a district, address "
      "or 'lat,lon': name, category, address, distance, phone, website, opening hours, and rating/review count when "
      "Google or Yandex Places is set up (else OpenStreetMap, free). map=true also writes an interactive map page "
      "(maps/<name>.html) the user can open. For comparing places or market research call it per place/area, then "
      "use research for reviews and details.",
      {"query": S("What to find (a kind of place or a name)"), "near": S("District, address, city or 'lat,lon'"),
       "radius": {"type": "integer", "description": "Search radius in metres (100-30000, default 1500)"},
       "limit": {"type": "integer", "description": "Max results (default 10)"},
       "map": {"type": "boolean", "description": "Also write an interactive map page"},
       "provider": S("Optional: google, yandex or osm", enum=["google", "yandex", "osm"])},
      main="query", required=("query",))
async def places(ctx, args, body):
    from . import maps
    q = (body.strip() or args.get("query", "")).strip()
    if not q:
        return ToolResult(False, "Say what to find (query) and where (near).")
    near = str(args.get("near") or "")
    if msg := await registry._network_gate(ctx, {"tool": "places", "query": q, "near": near}):
        return ToolResult(False, msg)
    from .. import location
    here = None
    if location.means_here(near):  # "near me": the user's real location (device, else approximate)
        here = await location.current("tr" if ctx.lang == "tr" else "en")
        if "error" in here:
            return ToolResult(False, location.describe(here))
        near = f"{here['lat']:.6f},{here['lon']:.6f}"
    try:
        res = await maps.find_places(q, near, int(args.get("radius") or 1500), int(args.get("limit") or 10),
                                     "tr" if ctx.lang == "tr" else "en", str(args.get("provider") or ""))
        if here and res.get("center"):
            res["center"].update(name=here.get("address") or res["center"]["name"], you=True,
                                 accuracy_m=here.get("accuracy_m"), source=here.get("source"))
    except Exception as e:  # network or provider failure: say it, the model can still use research
        return ToolResult(False, f"Map search failed: {type(e).__name__}: {str(e)[:300]}")
    text = (location.describe(here) + "\n" if here else "") + maps.format_places(res, ctx.lang)
    data = {"provider": res["provider"], "count": len(res["results"])}
    if str(args.get("map", "")).lower() in ("true", "1", "yes") and res["results"]:
        slug = re.sub(r"[^\w-]+", "-", f"{q}-{'here' if here else near}".lower(), flags=re.U).strip("-")[:60] or "map"
        target = _path(ctx, f"maps/{slug}.html")
        if msg := await gate(ctx, {"tool": "write_file", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
            return ToolResult(True, text + f"\n\n(Map page not written: {msg})", data)
        maps.write_map(target, f"{q} · {near}".strip(" ·"), res, ctx.lang)
        rel = _rel(ctx, target)
        ctx.files_changed.append(rel)
        text += f"\n\nInteractive map written: {rel} (the user can open it)."
        data["path"] = rel
    return ToolResult(bool(res["results"]), clip(text, 9000), data)


@tool("browser_check", '<tool name="browser_check" url="http://localhost:5173">what to verify</tool>',
      "Opens one page in a browser of its own: console and network errors, what is cut off or overlaps on a computer, a tablet and a phone, a "
      "picture and what a vision model sees wrong on it. For a page that is already there or an address the user names. "
      "What you build in this task the app opens and looks at by itself.",
      {"url": S("Page URL"), "criteria": S("What to verify"), "device": S("Size of the picture: desktop (default), tablet or mobile")}, main="criteria", required=("url",))
async def browser_check(ctx, args, body):
    from .visual import capture_and_review
    if doc := document_instead(ctx, str(args["url"])):
        return doc
    url, local_note = local_page_instead(ctx, str(args["url"]).strip())
    try:
        from .browser_tools import looked_at
        looked_at(ctx, url)
        shot, review, console = await capture_and_review(url, body.strip(), ctx.session_dir or ctx.root, ctx.model or "", str(args.get("device") or ""), ctx)
    except Exception as e:  # noqa: BLE001 - no browser, an address nobody answers: one line instead of a framed text
        from .browser import start_problem
        return ToolResult(False, start_problem(e) or f"the page did not open: {str(e).splitlines()[0][:300]}")
    if shot and ctx.owner == "mcp-server":  # its own folder is hidden there: the program and its user get the picture
        import shutil
        seen = ctx.root / "screenshots" / Path(shot).name
        seen.parent.mkdir(parents=True, exist_ok=True)
        shot = str(shutil.copy2(shot, seen))
        ctx.files_changed.append(_rel(ctx, seen))
    from .browser import is_local
    if console and "://" in url and not is_local(url):
        # someone else's site: its console is not the task's code (a Mixed Content warning on a public site became a
        # "fix the page" blocker; big test 2026-12-08, B8)
        fix = "\n[Page check: this is a third-party site, not the task's project - nothing to fix there; go on.]"
    else:
        fix = ("\n[Page check: these console / network errors are in the project's own page: fix them.]" if console else "")
    return ToolResult(True, f"{local_note}screenshot: {shot}\nconsole + network errors: {console or 'none'}{fix}\n"
                            f"visual review:\n{review}",
                      {"screenshot": shot})


DOC_FILE = re.compile(r"\.(docx?|pdf|pptx?|xlsx?|odt|ods|odp|rtf|epub)$", re.I)


def document_instead(ctx, url: str) -> ToolResult | None:
    """A browser given a document file (file:///.../report.docx, docs/report.pdf) only downloads it: evren "opened
    both documents to verify them", got "Download is starting" twice and told the user to check the files by hand.
    For a local document the tool answers with what the file really contains (read back), which is the check the model
    wanted. None for anything else (web pages, .html files, remote URLs)."""
    raw = (url or "").strip()
    if raw.lower().startswith("file:"):
        from urllib.parse import unquote, urlsplit
        from urllib.request import url2pathname
        raw = url2pathname(unquote(urlsplit(raw).path))
    elif re.match(r"[a-z][a-z0-9+.-]*://", raw, re.I):
        return None
    if not DOC_FILE.search(raw.split("?")[0]):
        return None
    try:
        path = _path(ctx, raw)
    except Exception:  # noqa: BLE001 - outside the working folder: let the browser tool answer as before
        return None
    if not path.is_file():
        return ToolResult(False, f"{_rel(ctx, path)} does not exist.")
    from .doc_check import read_back, summary
    kind = path.suffix.lower().lstrip(".")
    back = read_back(path, kind) if kind in ("docx", "pptx", "xlsx", "pdf") else {}
    if not back or back.get("error"):
        return ToolResult(False, f"{_rel(ctx, path)} is a document, not a web page: a browser only downloads it. Read "
                                 "it with read_document" + (f" (read back failed: {back['error']})" if back else "") + ".")
    text = back.get("text", "")
    return ToolResult(True, f"[{_rel(ctx, path)} is a document, not a web page: a browser only downloads it, so it was "
                            f"read back instead.]\n{summary(back, kind)}\n---\n{clip(text, 4000)}",
                      {"path": _rel(ctx, path), "words": back.get("words", 0), "headings": back.get("headings") or []})


def _home_instead(ctx, url: str, port: int) -> str:
    """PHP's own server answers a page that does not exist with index.php and 200: a mistyped or unwritten page passed as "opens fine"."""
    from .pagewalk import _not_there
    from .servers import of_chat
    p = next((p for p in reversed(of_chat(ctx.owner or "")) if p.port == port), None)
    m = p and re.search(r"\bphp(?:\.exe)?\b.*?\s-S\s+\S+([^\n;|&]*)", p.label or " ".join(p.argv), re.I)
    if not m:
        return ""
    argv = ["php", "-S", "", *(x.strip("'\"") for x in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", m[1]))]
    if not _not_there(Path(p.cwd or ctx.root), {"argv": argv, "cwd": "."})(url):
        return ""
    from urllib.parse import unquote, urlsplit
    return (f"[THIS PAGE DOES NOT EXIST: there is no {unquote(urlsplit(url).path).lstrip('/')} in the project. PHP's own server answers every missing page with "
            "index.php and 200, so what you see below is the home page. Check the file name or write the page.]\n")


def local_page_instead(ctx, url: str) -> tuple[str, str]:
    """(url to open, note). A localhost address nothing listens on (a weak model screenshot localhost:5173 four times
    for a plain HTML site that never had a server): the page's own file in the project, when there is one."""
    if url and (not re.match(r"[a-z][a-z0-9+.-]+:", url, re.I) or re.match(r"[a-z]:[\\/]", url, re.I)):  # a page of the folder: "index.html" was an invalid URL to browser_check (finding 1403)
        f = Path(url) if Path(url).is_absolute() else Path(ctx.root) / url
        if f.is_file():
            return f.resolve().as_uri(), ""
    m = re.match(r"https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::(\d+))?(/[^?#]*)?", url or "", re.I)
    if not m:
        return url, ""
    port = int(m.group(1) or 80)
    if _port_busy(port):
        return url, _home_instead(ctx, url, port)
    # A server of this chat is up on another port (Expo web on 8081 while the model looks at 19002): go there.
    chat = (ctx.owner or "").split(":")[0]
    urls = []
    for p in manager._owned(chat) if chat else []:
        for line in list(p.tail)[-80:]:
            for u in re.findall(r"https?://(?:localhost|127\.0\.0\.1):(\d+)", line):
                if int(u) != port and int(u) not in urls and _port_busy(int(u)):
                    urls.append(int(u))
    if len(urls) == 1:
        # R6: 127.0.0.1, not localhost - on Windows localhost tries ::1 first and an IPv4-only server costs ~2 s a request
        new = f"http://127.0.0.1:{urls[0]}{m.group(2) or '/'}"
        return new, (f"[Nothing is running on port {port}; this chat's server answers on port {urls[0]}, so {new} "
                     "was opened. Use the address the start output prints.]\n")
    page = (m.group(2) or "/").lstrip("/") or "index.html"
    bases = [ctx.root] + ([_path(ctx, ctx.shell_cwd)] if ctx.shell_cwd else [])
    for base in bases:
        for cand in (base / page, base / page / "index.html"):
            if cand.is_file() and cand.suffix.lower() in (".html", ".htm"):
                return cand.resolve().as_uri(), (f"[Nothing is running on port {port}, so the page's file "
                                                 f"{_rel(ctx, cand)} was opened directly. For PHP / Node / anything "
                                                 "that needs a server, start it first with start.]\n")
    return url, ""


@tool("web_screenshot", '<tool name="web_screenshot" url="https://example.com" device="desktop|laptop|tablet|mobile" full_page="true"></tool>',
      "Take a screenshot of a web page (or an .html file in the working folder) with a real browser; it shows "
      "in the chat, with the page's JavaScript errors and broken images. An .svg file becomes a PNG of the drawing (path=logo.png width=1024). Other files with "
      "read_document (text) or inspect_media (look).",
      {"url": S("https:// URL or a .html / .svg path in the working folder"),
       "device": S("Viewport preset", enum=["desktop", "laptop", "tablet", "mobile"]),
       "width": S("Viewport width in px (optional)"), "height": S("Viewport height in px (optional)"),
       "full_page": S("true: whole page, false: first screen", enum=["true", "false"]),
       "selector": S("CSS selector of one element to capture (optional)"),
       "dark": S("true: prefers-color-scheme dark", enum=["true", "false"]),
       "wait_ms": S("Extra wait before capture, ms (optional)"),
       "hide": S("CSS selectors to hide before capture (optional)"),
       "path": S("Output path, default screenshots/<site>-<time>.png")}, main="url", required=("url",))
async def web_screenshot(ctx, args, body):
    from . import shot
    url = (args.get("url") or body).strip()
    if doc := document_instead(ctx, url):
        return doc
    url, local_note = local_page_instead(ctx, url)
    if url.lower().startswith("file:"):  # file:///C:/... of a page in the working folder: check it as a path
        from urllib.parse import urlsplit
        from urllib.request import url2pathname
        url = url2pathname(urlsplit(url).path)
    if not re.match(r"https?://", url):
        local = _path(ctx, url)
        if not local.is_file():
            return ToolResult(False, f"Not a http(s) URL or a file in the working folder: {url}")
        url = local.resolve().as_uri()
    elif msg := await registry._network_gate(ctx, {"tool": "web_screenshot", "url": url}):
        return ToolResult(False, msg)
    rel = shot.place(ctx, (args.get("path") or "").strip() or shot.default_name(url, "png"))
    if Path(rel).suffix.lower() not in (".png", ".jpg", ".jpeg", ".pdf"):
        rel += ".png"
    target = _path(ctx, rel)
    if msg := await gate(ctx, {"tool": "web_screenshot", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    flag = lambda k, d=False: str(args.get(k, d)).lower() in ("true", "1", "yes")  # noqa: E731
    num = lambda k: int(re.sub(r"\D", "", str(args.get(k) or "")) or 0) or None  # noqa: E731
    async def take():
        return await shot.capture(url, target, device=args.get("device") or "desktop", width=num("width"),
                                  height=num("height"), full_page=flag("full_page", True), selector=args.get("selector") or "",
                                  dark=flag("dark"), wait_ms=num("wait_ms") or 0, hide=args.get("hide") or "", lang=ctx.lang)
    try:
        try:
            info = await take()
        except Exception as e0:  # noqa: BLE001 - a WSL site whose distro WSL stopped: woken, then taken again
            from . import wsl
            if "ERR_CONNECTION_REFUSED" not in str(e0) or not await wsl.wake_for(url):
                raise
            info = await take()
    except ImportError:
        return ToolResult(False, "Playwright is not installed (run install.bat / install.sh).")
    except Exception as e:  # navigation errors, missing browser, bad selector
        from .browser import start_problem
        msg = start_problem(e) or str(e).splitlines()[0][:300]
        return ToolResult(False, f"screenshot failed: {msg}")
    out = _rel(ctx, target)
    from .browser import is_local
    from .task_scratch import holds
    from .visual import look_once
    if not (trial := holds(ctx, target)):
        ctx.files_changed.append(out)
    from .browser_tools import looked_at
    looked_at(ctx, url)
    own = url.startswith("file:") or is_local(url)  # a page of this task is checked, someone else's is described
    seen = await look_once(ctx, url, target, f"one page of this: {ctx.goal[:400]}" if own else ctx.goal, faults=own) if target.suffix.lower() != ".pdf" else None
    look = ((f"The vision model {seen[0]} looked at the screenshot:\n" if seen[0] else "") + f"{seen[1]}\n\n" if seen else
            "If you describe the page, use ONLY the page content below (you may not be able to see the image); never "
            "guess colors, layout or elements that are not listed.\n")
    return ToolResult(True, local_note + f"saved {out} ({info['width']}x{info['height']}px) - {info['title'] or info['final_url']}\n"
                            + shown(ctx) + look +
                            f"Headings: {' | '.join(info.get('headings') or []) or '-'}\n"
                            f"Buttons/links: {' | '.join(info.get('buttons') or []) or '-'}\n"
                            f"Images on the page: {info.get('images', 0)}; page background: {info.get('background', '?')}\n"
                            + (("Problems found while the page ran (fix them, then take the screenshot again):\n- "
                                + "\n- ".join(info["problems"]) + "\n") if info.get("problems")
                               else "The page's JavaScript ran without errors; every image loaded.\n") +
                            f"Visible text:\n{info.get('text') or '(none)'}",
                      {"path": out, **({"trial": True} if trial else {}), "screenshot": keep_shot(ctx, target) if target.suffix.lower() != ".pdf" else out,
                       "url": info["final_url"], "title": info["title"],
                       "size": [info["width"], info["height"]]})
