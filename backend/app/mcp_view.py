"""How a delivered file looks outside the app: the card inside the chat (MCP Apps, SEP-1865: a program that supports it
shows the HTML of ui://aiiq/files-<hash> next to the tool's answer) and the page a download link opens in a browser.

Neither runs anything from the file: pictures and the pages of a PDF are shown as images, everything else as plain text
or a plain table."""
from __future__ import annotations

import base64
import functools
import html
import io
import json
from pathlib import Path

from .mcp_office import LEAF_CSS, TABLE_CSS

MIME = "text/html;profile=mcp-app"
# tools whose whole point is a finished file; write_file, run and the test screenshots would put a card under every step
TOOLS = {"send_file", "make_doc", "generate_image", "render_diagram", "edit_video", "animate_image", "generate_video",
         "text_to_speech", "sound_effect"}
PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
INLINE = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
          ".webp": "image/webp", ".gif": "image/gif", ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg",
          ".wav": "audio/wav", ".ogg": "audio/ogg", ".m4a": "audio/mp4"}
TEXT = {".txt", ".md", ".csv", ".json", ".py", ".js", ".ts", ".jsx", ".tsx", ".css", ".html", ".htm", ".php", ".sql",
        ".xml", ".yml", ".yaml", ".svg", ".sh", ".ps1", ".java", ".kt", ".c", ".cpp", ".cs", ".go", ".rs", ".log", ".srt"}


def words() -> dict[str, str]:
    from .agents.checks import ui_text
    from .config import ui_lang
    lang = ui_lang()
    return {"lang": lang, **{k: ui_text(lang, f"mcpf_{k}", d) for k, d in (
        ("download", "Download"), ("open", "Open"), ("on_pc", "On the computer"), ("preparing", "Preparing files…"),
        ("none", "No file in this answer"), ("expires", "The link works for 24 hours while AI IQ 300 is open."),
        ("pages", "{n} pages"), ("lines", "{n} lines"), ("more", "Only the beginning is shown here; the download has all of it."),
        ("gone", "This link no longer works"),
        ("gone_hint", "Links end after 24 hours or when the connection is switched off. Ask for the file again in the chat."),
        ("close", "Close"), ("open_page", "Open in the browser"), ("view_none", "This file cannot be shown here; download it."),
        ("live_busy", "Working"), ("live_wait", "Thinking"), ("live_done", "Finished"), ("live_none", "Waiting for the first step…"),
        ("thinking", "Preparing the next step…"), ("follow", "Follow live in the browser"), ("side", "Follow beside the chat"), ("pip", "Keep in a small window"),
        ("thoughts", "Thoughts"), ("pip_no", "The small window did not open here. Press once more, or open this page in your own browser."), ("snapshot", "State when the card came"),
        ("preview", "Preview"), ("code", "Code"), ("find", "Find"), ("next", "Next"), ("prev", "Previous"), ("wrap", "Wrap lines"),
        ("copy", "Copy"), ("copied", "Copied"), ("copy_no", "Copying is not allowed here"), ("edit", "Edit"), ("save", "Save"),
        ("saving", "Saving…"), ("saved", "Saved"), ("changed", "Not saved yet"),
        ("unsaved", "There are unsaved changes. Press again to drop them."),
        ("save_changed", "The file was changed meanwhile. Close and open it again."), ("save_no", "The file could not be saved."),
        ("line", "Line {l}, column {c}"), ("zoom_in", "Zoom in"), ("zoom_out", "Zoom out"), ("page_prev", "Previous page"),
        ("page_next", "Next page"),
        ("waits", "Starts when {list} is done"), ("reporting", "Work done, writing its report"), ("messages", "{n} team messages"),
        ("tasks", "{n} shared tasks"), ("all", "everyone"), ("tokens", "{n} tokens"),
        ("sources", "{n} pages found"), ("read", "read"),
        ("steps", "{n} steps"), ("show_all", "Show all"), ("less", "Show less"), ("more_files", "{n} more files"), ("earlier", "{n} earlier steps"), ("sec", "s"), ("min", "min"))}}


def facts(p: Path) -> str:
    """What the size alone does not say: pages, picture size, lines. "" when there is nothing quick to tell."""
    from . import mcp_code, mcp_office
    ext, w = p.suffix.lower(), words()
    try:
        if ext == ".pdf" or mcp_office.ready(p):
            with mcp_office.open_pages(p) as d:
                return w["pages"].replace("{n}", str(len(d))) if len(d) > 1 else ""
        if ext in PICTURES:
            from PIL import Image
            with Image.open(p) as im:
                return f"{im.width} × {im.height}"
        if p.stat().st_size < 2_000_000 and mcp_code.is_text(p):
            n = mcp_code.line_count(p)
            return w["lines"].replace("{n}", str(n)) if n > 1 else ""
    except Exception:  # noqa: BLE001 - the size is enough
        pass
    return ""


def excerpt(p: Path, chars: int = 420) -> str:
    """The first lines of a text file for its card."""
    from . import mcp_code
    if not mcp_code.is_text(p):
        return ""
    try:
        with p.open("rb") as f:
            return "\n".join(f.read(4000).decode("utf-8", "ignore").lstrip("\ufeff").splitlines()[:7])[:chars]
    except OSError:
        return ""


def paper(p: Path, chars: int = 900) -> str:
    """The beginning of a Markdown file as it reads, for its card (the raw signs stood there). Escaped by the renderer."""
    from . import mcp_code
    if mcp_code.PREVIEW.get(p.suffix.lower()) != "md" or not mcp_code.is_text(p):
        return ""
    try:
        return str(mcp_code.preview(p, chars).get("html") or "")[:6000]
    except Exception:  # noqa: BLE001 - the plain excerpt stays
        return ""


def thumb(p: Path, side: int = 320, limit: int = 45_000, page: int = 0, kind: str = "JPEG") -> str:
    """A small JPEG (or WEBP, smaller for text) as data: address for a picture or a page of a PDF; "" for everything else."""
    from PIL import Image
    try:
        if p.suffix.lower() in (".pdf", ".docx", ".pptx"):
            import pymupdf

            from . import mcp_office
            with mcp_office.open_pages(p) as d:
                pg = d[page]
                z = min(4.0, side * 1.3 / max(pg.rect.width, pg.rect.height, 1))
                pm = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
                im = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
        elif p.suffix.lower() in PICTURES:
            with Image.open(p) as src:
                src.draft("RGB", (side * 2, side * 2))
                rgba = src.convert("RGBA")
            im = Image.new("RGB", rgba.size, "white")
            im.paste(rgba, mask=rgba.split()[3])
        else:
            return ""
        for s, q in ((side, 80), (side, 60), (side, 42), (side * 3 // 4, 50), (side // 2, 60)):
            im.thumbnail((s, s))
            buf = io.BytesIO()
            im.save(buf, kind, quality=q)
            if buf.tell() <= limit:
                return f"data:image/{kind.lower()};base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:  # noqa: BLE001 - a broken or huge file has no picture, its card stays
        pass
    return ""


CSS = """
*{box-sizing:border-box}
:root{--bg:#fff;--card:#fff;--fg:#1b1b1f;--mut:#6b6b76;--line:#e4e4ea;--soft:#f5f5f8;--acc:#2563eb;--accfg:#fff;--good:#15803d;--bad:#dc2626}
:root.dark{--bg:#1c1c20;--card:#25252b;--fg:#f2f2f5;--mut:#a3a3b0;--line:#393942;--soft:#2e2e36;--acc:#5b8cff;--accfg:#0c1226;--good:#34d399;--bad:#f87171}
body{margin:0;color:var(--fg);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;-webkit-text-size-adjust:100%}
a,button{font:inherit}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:40px;padding:0 16px;border-radius:11px;border:1px solid var(--line);
 background:transparent;color:var(--fg);font-weight:600;text-decoration:none;cursor:pointer;white-space:nowrap}
.btn:hover{background:var(--soft)}.btn.main{background:var(--acc);border-color:var(--acc);color:var(--accfg)}.btn.main:hover{filter:brightness(1.07)}
.btn:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.badge{display:grid;place-items:center;border-radius:10px;color:#fff;font-weight:700;font-size:11px}
.badge svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}.badge b{font-size:8.5px;line-height:1;letter-spacing:.2px;max-width:100%;overflow:hidden}.badge{align-content:center;gap:3px}
.name{font-weight:600;overflow-wrap:anywhere}.mut{color:var(--mut);font-size:12.5px;overflow-wrap:anywhere}
"""
CODE_CSS = """
:root{--k:#0000ff;--s:#a31515;--c:#008000;--n:#098658;--f:#795e26;--t:#267f99;--v:#001080;--g:#800000;--h:#0b5cad;--e:#b35900;--r:#b91c1c;--no:#8b95a1;--hit:#ffe08a;--here:#ff9d2e}
:root.dark{--k:#569cd6;--s:#ce9178;--c:#6a9955;--n:#b5cea8;--f:#dcdcaa;--t:#4ec9b0;--v:#9cdcfe;--g:#569cd6;--h:#6cb6ff;--e:#d7ba7d;--r:#f48771;--no:#6e7681;--hit:#5c4a12;--here:#9a5b00}
.code{position:relative;direction:ltr;text-align:left;width:max-content;min-width:100%;padding:10px 0 14px;font:13px/1.6 ui-monospace,"Cascadia Code",Consolas,Menlo,monospace;tab-size:4;counter-reset:n;background:var(--card);outline:0}
.ln{white-space:pre;padding:0 20px 0 calc(var(--nw,4ch) + 30px);position:relative;counter-increment:n;unicode-bidi:plaintext}
.ln::before{content:counter(n);position:absolute;left:0;width:calc(var(--nw,4ch) + 14px);text-align:right;color:var(--no);font-variant-numeric:tabular-nums;user-select:none}
.ln:hover,.ln.at{background:color-mix(in srgb,var(--fg) 5%,transparent)}.ln.at::before{color:var(--fg)}
.ln i{font-style:normal}.ln .k{color:var(--k)}.ln .s{color:var(--s)}.ln .c{color:var(--c)}.ln .n{color:var(--n)}.ln .f{color:var(--f)}.ln .t{color:var(--t)}.ln .v{color:var(--v)}.ln .g{color:var(--g)}.ln .e{color:var(--e)}.ln .r{color:var(--r)}.ln .h{color:var(--h);font-weight:700}.ln .b{font-weight:700}.ln .i{font-style:italic}
.md{line-height:1.65;font-size:15px}.md>:first-child{margin-top:0}.md>:last-child{margin-bottom:0}.md h1{font-size:26px;line-height:1.25;margin:0 0 .6em;padding-bottom:.3em;border-bottom:1px solid var(--line)}.md h2{font-size:20px;line-height:1.3;margin:1.5em 0 .5em}.md h3{font-size:16.5px;margin:1.3em 0 .4em}.md h4,.md h5,.md h6{font-size:15px;margin:1.2em 0 .3em}
.md p,.md ul,.md ol{margin:0 0 .85em}.md ul,.md ol{padding-inline-start:1.5em}.md li{margin:.25em 0}.md a{color:var(--acc);text-decoration:none;overflow-wrap:anywhere}.md a:hover{text-decoration:underline}.md hr{border:0;border-top:1px solid var(--line);margin:1.6em 0}
.md blockquote{margin:0 0 1em;padding:.2em 1em;border-inline-start:3px solid var(--acc);color:var(--mut)}.md code{padding:.15em .4em;border-radius:6px;background:var(--soft);font:.88em ui-monospace,Consolas,monospace}.md .code{width:auto;min-width:0;overflow:auto;margin:0 0 1em;border:1px solid var(--line);border-radius:10px;font-size:12.5px}.md .ln{width:max-content;min-width:100%}
.md .sheet{margin:0 0 1em;overflow-x:auto}.md .sheet th,.md .sheet td{overflow-wrap:break-word;word-break:normal}.md .sheet tbody tr:first-child td{background:none;font-weight:400;position:static}.md th,.md td{padding:8px 12px;border-bottom:1px solid var(--line);text-align:start}.md th{background:var(--soft);font-weight:600}.md tr:last-child td{border-bottom:0}.md .sheet td{font-weight:400;background:none}.md p,.md li,.md h1,.md h2,.md h3,.md h4{unicode-bidi:plaintext}
"""


CARD_CSS = CSS + CODE_CSS + TABLE_CSS + LEAF_CSS + """
.vbody.leaves_{display:block;padding:16px}.vbody.leaves_ .pg{width:calc(100% * var(--z,1));max-width:calc(var(--w,880px) * var(--z,1));margin:0 auto 16px;display:block}.vbody.leaves_ .pg.wait{min-height:0}.leaf.wait{display:grid;place-items:center}
.pager{display:flex;align-items:center;gap:2px;margin:auto}.pager .num{min-width:64px;direction:ltr;text-align:center;font-size:13px;font-variant-numeric:tabular-nums}.pager i{width:1px;height:20px;margin:0 10px;background:var(--line)}
.vbody:has(.book){padding:0;gap:0;overflow:hidden;align-content:stretch;grid-template-rows:minmax(0,1fr)}.pg.whole:has(.book){grid-template-rows:minmax(0,1fr)}.pg.whole:has(.book)>.mut{margin:0;padding:7px 14px;border-top:1px solid var(--line);width:100%}
.look.grid{height:auto;max-height:230px;padding:16px 0 0 16px}.look.grid table{border-collapse:separate;border-spacing:0;background:var(--card);border-radius:8px 0 0 0;box-shadow:0 3px 16px #0002;font-size:12px;overflow:hidden;width:max-content;min-width:100%}
.look.grid td{max-width:170px;padding:7px 12px;border-right:1px solid var(--line);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.look.grid tr:first-child td{background:var(--soft);font-weight:600}
[hidden]{display:none!important}#r{padding:2px}.card{border:1px solid var(--line);background:var(--card);overflow:hidden}
.card:first-child{border-radius:16px 16px 0 0}.card:nth-last-child(2),.card:last-child{border-radius:0 0 16px 16px}.card+.card{border-top:0}
.card:first-child:nth-last-child(-n+2){border-radius:16px}
.row{display:flex;align-items:center;gap:12px;padding:12px}.txt{flex:1;min-width:0}.acts{display:flex;gap:8px}
.look{display:block;width:100%;height:210px;padding:16px 16px 0;border:0;border-bottom:1px solid var(--line);background:var(--soft);overflow:hidden;color:inherit;text-align:start}
button.look{cursor:pointer}button.look:hover img,button.look:hover pre{transform:translateY(-3px)}button.look:focus-visible{outline:2px solid var(--acc);outline-offset:-2px}
.look img{display:block;margin:auto;width:min(100%,400px);min-height:194px;object-fit:cover;object-position:top;border-radius:8px 8px 0 0;box-shadow:0 3px 16px #0003;background:#fff;transition:transform .15s}
.look pre{margin:0;min-height:200px;padding:14px 16px;border-radius:8px 8px 0 0;background:var(--card);box-shadow:0 3px 16px #0002;font:12px/1.65 ui-monospace,Consolas,monospace;white-space:pre-wrap;unicode-bidi:plaintext;overflow-wrap:anywhere;transition:transform .15s}
.look.words{height:auto;max-height:210px}.look.words pre{min-height:0;padding-bottom:18px}
.btn svg{width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.pic{flex:none;width:44px;height:44px;border-radius:10px;overflow:hidden;background:var(--soft);display:grid;place-items:center}
.pic img{width:100%;height:100%;object-fit:cover;object-position:top}.pic .badge{width:44px;height:44px}.note{padding:8px 4px 4px}
.pick{flex:1;display:flex;align-items:center;gap:12px;min-width:0;padding:0;border:0;background:none;color:inherit;text-align:start}button.pick{cursor:pointer}button.pick:hover .name{color:var(--acc)}button.pick:focus-visible{outline:2px solid var(--acc);outline-offset:3px;border-radius:10px}
.pick .name,.pick .mut{display:block}.many .pick .name{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.acts{flex:none}
.look.paper{height:auto;max-height:210px}.mini{padding:16px 18px 4px;border-radius:8px 8px 0 0;background:var(--card);box-shadow:0 3px 16px #0002;pointer-events:none}.mini .md{padding:0;font-size:12.5px;line-height:1.55;background:none}.mini .md h1{font-size:17px}.mini .md h2{font-size:14.5px;margin:.9em 0 .35em}.mini .md h3{font-size:13px}
@media(max-width:480px){.row{flex-wrap:wrap;gap:10px}.pick{flex-basis:100%}.acts{width:100%}.acts .btn{flex:1}.look{padding:12px 12px 0}
 .many .row{flex-wrap:nowrap;padding:10px 12px}.many .pick{flex-basis:0;gap:10px}.many .acts{width:auto;gap:6px}.many .btn{flex:none;width:40px;padding:0}.many .btn span{display:none}}
@media(max-width:340px){.many .eye{display:none}}
@media(prefers-reduced-motion:reduce){.look *{transition:none!important}}
.btn.sq{width:40px;padding:0}.btn.sq span{display:none}
#v{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:16px;background:var(--card);overflow:hidden}#v.full{height:100vh;height:100dvh;border:0;border-radius:0;padding:var(--st,0) var(--sr,0) var(--sb,0) var(--sl,0)}
.vhead{display:flex;align-items:center;gap:12px;padding:10px 12px;border-bottom:1px solid var(--line)}.vhead .badge{width:40px;height:40px;flex:none}
.vhead .name{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.vbody{flex:1;min-height:0;overflow:auto;background:var(--soft);padding:16px;display:grid;gap:14px;align-content:start;justify-items:center;-webkit-overflow-scrolling:touch}
.pg{width:100%;max-width:860px;display:grid;justify-items:center}.pg.wait{min-height:320px;align-items:center}
.pg>img{display:block;max-width:100%;border-radius:8px;background:#fff;box-shadow:0 2px 14px #0002}
.pg pre{width:100%;margin:0;padding:16px 18px;border-radius:10px;background:var(--card);font:12.5px/1.6 ui-monospace,Consolas,monospace;white-space:pre-wrap;unicode-bidi:plaintext;overflow-wrap:anywhere}
.sheet{width:100%;overflow:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}table{border-collapse:collapse;width:100%;font-size:13px}
td{padding:7px 11px;border-bottom:1px solid var(--line);vertical-align:top;max-width:380px;overflow-wrap:anywhere;unicode-bidi:plaintext}tr:last-child td{border-bottom:0}
.sheet:not(.plain) tr:first-child td{background:var(--soft);font-weight:600}
.doc{width:100%;padding:clamp(16px,4vw,40px);border-radius:10px;background:var(--card);overflow-wrap:anywhere}.doc h3{margin:1.1em 0 .4em;font-size:16.5px}.doc h3:first-child{margin-top:0}.doc p{margin:0 0 .7em}.doc p,.doc h3{unicode-bidi:plaintext}
.slide{margin-bottom:14px;border:1px solid var(--line)}.deck{width:100%}iframe.web{width:100%;height:100%;min-height:420px;border:1px solid var(--line);border-radius:10px;background:#fff}.pg.whole{height:100%;max-width:none}
.ebar{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px;padding:4px 10px;border-bottom:1px solid var(--line);background:var(--card)}.tabs{display:flex;gap:2px;padding:3px;border-radius:10px;background:var(--soft)}.tabs:empty{display:none}
.tab{display:inline-flex;align-items:center;gap:6px;min-height:30px;padding:0 12px;border:0;border-radius:8px;background:none;color:var(--mut);font-size:13px;font-weight:600;cursor:pointer}.tab[aria-selected=true]{background:var(--card);color:var(--fg);box-shadow:0 1px 3px #0002}
.tools{display:flex;align-items:center;gap:2px;margin-inline-start:auto;min-width:0}.tools.off>*{display:none}.tool{display:inline-flex;align-items:center;justify-content:center;gap:6px;width:34px;height:34px;border:0;border-radius:8px;background:none;color:var(--mut);cursor:pointer;flex:none}
.tool:hover,.tool.on{background:var(--soft);color:var(--fg)}.tool span{display:none}.tool.word{width:auto;padding:0 12px;font-size:13px;font-weight:600;color:var(--fg)}.tool.word span{display:inline}.tool.main{background:var(--acc);color:var(--accfg)}.tool:disabled{opacity:.6}
.tab svg,.tool svg{width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.tab:focus-visible,.tool:focus-visible{outline:2px solid var(--acc);outline-offset:-2px}
.enote{padding:0 8px}.enote.warn{color:var(--bad);font-weight:600}.seek{display:flex;align-items:center;gap:4px;padding:6px 10px;border-bottom:1px solid var(--line)}.find{flex:1;min-width:0;max-width:320px;height:34px;padding:0 11px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg);font:inherit;font-size:13px}.find:focus{outline:2px solid var(--acc);outline-offset:-1px}.cnt{min-width:58px;text-align:center}
.efoot{display:flex;gap:14px;padding:5px 14px;border-top:1px solid var(--line);color:var(--mut);font-size:12px;font-variant-numeric:tabular-nums}.gap{flex:1}.vbody.src{display:block;justify-items:normal;padding:0;background:var(--card)}.pend{display:grid;place-items:center;padding:16px}
#v .code{min-width:100%}#v .vbody.src .code{content-visibility:auto}#v .code.wrap{width:100%}#v .code.wrap .ln{white-space:pre-wrap;overflow-wrap:anywhere}#v .code.edit .ln:hover{background:none}
.code textarea{position:absolute;inset:0;width:100%;height:100%;margin:0;padding:10px 20px 14px calc(var(--nw,4ch) + 30px);border:0;outline:0;resize:none;overflow:hidden;background:transparent;color:transparent;caret-color:var(--fg);font:inherit;tab-size:4;white-space:pre}.code textarea::selection{background:color-mix(in srgb,var(--acc) 35%,transparent)}
::highlight(hit){background:var(--hit)}::highlight(here){background:var(--here);color:#000}
.spin{width:26px;height:26px;border-radius:50%;border:3px solid var(--line);border-top-color:var(--acc);animation:t 1s linear infinite}@keyframes t{to{transform:rotate(360deg)}}
.strip{flex:none;display:flex;gap:6px;padding:8px 12px;border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:thin}.strip .chip{flex:none;max-width:200px;margin:0}.strip .chip[aria-selected=true]{border-color:var(--acc);background:color-mix(in srgb,var(--acc) 10%,transparent);font-weight:600}
.lhead{display:flex;align-items:center;gap:12px;padding:14px 14px 12px;border-bottom:1px solid var(--line);position:relative}.lhead.only{border-bottom:0}.lhead .name{font-size:15px;line-height:1.35;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.logo{flex:none;position:relative;width:32px;height:32px}.logo img{width:32px;height:32px;border-radius:8px;display:block}.logo .dot{position:absolute;inset-inline-end:-3px;bottom:-3px;width:11px;height:11px;border:2px solid var(--card);box-sizing:content-box}
.live.busy .lhead::after,.live.wait .lhead::after{content:"";position:absolute;inset-inline:0;bottom:-1px;height:2px;background:linear-gradient(90deg,transparent,var(--acc),transparent) 0/40% 100% no-repeat;animation:go 1.8s ease-in-out infinite}@keyframes go{from{background-position:-70% 0}to{background-position:170% 0}}
.meta{margin-top:1px;font-variant-numeric:tabular-nums}.sw{display:none;margin-inline-end:7px;font-weight:600}.sw.busy,.sw.wait{color:var(--acc)}.sw.done{color:var(--good)}
.dot{flex:none;width:10px;height:10px;border-radius:50%;background:var(--mut)}.dot.busy,.dot.wait{background:var(--acc);animation:p 1.6s ease-out infinite}.dot.done{background:var(--good)}
@keyframes p{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--acc) 45%,transparent)}100%{box-shadow:0 0 0 9px transparent}}
.pill{flex:none;padding:4px 11px;border-radius:99px;background:var(--soft);font-size:12px;font-weight:600;color:var(--mut)}.pill.busy,.pill.wait{color:var(--acc)}.pill.done{color:var(--good)}
.steps{list-style:none;margin:0;padding:8px 14px}.steps>li{display:flex;align-items:flex-start;gap:10px;padding:6px 0;position:relative}.steps>li:not(:last-child)::before{content:"";position:absolute;inset-inline-start:8.5px;top:29px;bottom:-5px;width:1px;background:var(--line)}.steps b{font-weight:600;font-size:13.5px}
.st{display:flex;column-gap:8px;align-items:baseline;min-width:0}.st>b{flex:none;max-width:100%}.kd{width:14px;height:14px;margin-inline-end:6px;vertical-align:-2px;fill:none;stroke:var(--mut);stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}.busy>.txt>.st .kd{stroke:var(--acc)}.st .x{margin-inline-start:6px;font-weight:600}.what{text-align:-webkit-match-parent;text-align:match-parent;flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;unicode-bidi:plaintext}
.steps .t{flex:none;margin-inline-start:auto;font-variant-numeric:tabular-nums;padding-top:1px;white-space:nowrap}.sub{position:relative;display:flex;gap:8px;margin-top:8px;padding:10px;border-radius:12px;background:var(--soft)}.sub b{font-size:12.5px}.sites{display:inline-flex;align-items:center;gap:8px;margin-top:6px;padding:3px 10px 3px 4px;border:1px solid var(--line);border-radius:99px;background:none;color:var(--mut);font-size:12.5px;cursor:pointer}.sites:hover{background:var(--soft)}.sites svg{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.sites span{white-space:nowrap}.sm{display:none}.site{display:grid;place-items:center;flex:none;width:20px;height:20px;border-radius:50%;color:#fff;font-size:10.5px;font-weight:700}.sites .site+.site{margin-inline-start:-13px;box-shadow:0 0 0 2px var(--card)}.found{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px;margin-top:8px}
.src{display:flex;flex-direction:column;gap:4px;min-width:0;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--fg);text-align:start;cursor:pointer}.src:hover{border-color:var(--acc)}.src b{font-size:13px;line-height:1.35;overflow-wrap:anywhere}.sh{display:flex;align-items:center;gap:7px;min-width:0}.sh .mut{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.read{flex:none;padding:2px 8px;border-radius:7px;background:color-mix(in srgb,var(--good) 14%,transparent);color:var(--good);font-size:11px;font-weight:600}.two{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.sites:focus-visible,.src:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
.sub>.txt{min-width:0}.sh2{display:flex;align-items:baseline;gap:8px}.sh2 b{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.sh2 .one{flex:1 1 0;min-width:0}.sh2 .t{margin-inline-start:auto;font-size:12px;padding:0}.trail{list-style:none;margin:7px 0 0;padding:0;display:grid;gap:4px}.trail li{display:flex;align-items:center;gap:7px;min-width:0;font-size:12.5px}.trail b{flex:none;font-size:12.5px;font-weight:500}.trail .one{min-width:0}.trail .mk{width:14px;height:14px;margin:0}.trail .mk svg{width:9px;height:9px}.trail .mk.busy svg{width:14px;height:14px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.chips .web{display:inline-flex}.chips .sites{margin:0;background:var(--card)}.chip{display:inline-flex;align-items:center;gap:6px;max-width:230px;min-height:28px;padding:3px 11px;border:1px solid var(--line);border-radius:99px;background:var(--card);color:var(--mut);font-size:12.5px;cursor:pointer}.chip:hover{border-color:var(--acc)}.chip svg{width:13px;height:13px;flex:none;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}.chip.file{color:var(--fg);padding-inline-start:4px}.chip .badge{width:22px;height:22px;border-radius:7px}.chip .badge b{display:none}.chip .badge svg{width:13px;height:13px}.chip:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
.one{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.steps>li{animation:in .25s ease-out}@keyframes in{from{opacity:0;transform:translateY(4px)}}
.mk{flex:none;width:18px;height:18px;margin-top:2px;border-radius:50%;display:grid;place-items:center;color:#fff;background:var(--good)}.mk.bad{background:var(--bad)}.mk svg{width:11px;height:11px;fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.mk.wait,.mk.skip{background:transparent;color:var(--mut)}.mk.wait svg{width:16px;height:16px;stroke-width:2}.mk.skip{border:1px solid var(--line)}.sub.wait{background:none;box-shadow:inset 0 0 0 1px var(--line)}.sub.wait b,.sub.skip b{color:var(--mut)}.sub>.txt>.one{display:block}
.tags{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin-top:4px}.tag{padding:1px 8px;border-radius:7px;background:color-mix(in srgb,var(--acc) 12%,transparent);color:var(--acc);font-size:11.5px;font-weight:600}.tag.hot{background:color-mix(in srgb,var(--good) 14%,transparent);color:var(--good)}
.mind{display:block;width:100%;margin-top:7px;padding:0;border:0;padding-inline-start:9px;border-inline-start:2px solid color-mix(in srgb,var(--acc) 45%,transparent);background:none;color:var(--mut);font:inherit;font-size:12.5px;line-height:1.45;text-align:start;cursor:pointer}.mind>b{display:flex;align-items:center;gap:5px;font-size:11.5px;font-weight:600;color:var(--acc)}.mind>b svg{width:12px;height:12px;flex:none;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.mind>.flow{display:flex;flex-direction:column;justify-content:flex-end;max-height:calc(var(--n,3)*1.45em);overflow:hidden}.mind>.flow>span{white-space:pre-wrap;overflow-wrap:anywhere;unicode-bidi:plaintext}.mind[aria-expanded=true]>.flow{max-height:260px;overflow:auto;flex-direction:column-reverse;justify-content:flex-start;scrollbar-width:thin}.mind:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.hint{flex:1 1 100%;display:flex;align-items:center;gap:10px}.hint .mut{flex:1;min-width:0}
.talk{margin-top:8px}.msg{margin-top:6px;padding:8px 10px;border:1px solid var(--line);border-radius:10px}.msg b{display:block;font-size:12.5px;overflow-wrap:anywhere}.msg .mut{display:block;unicode-bidi:plaintext}.job{display:flex;align-items:flex-start;gap:8px;margin-top:6px;font-size:12.5px}.job>span:nth-child(2){flex:1;min-width:0;overflow-wrap:anywhere}
.mk.busy{background:transparent;color:var(--acc)}.mk.busy svg{width:17px;height:17px;stroke-width:2.6;animation:t 1s linear infinite}.mk.still svg{animation:none}
.more{display:inline-flex;align-items:center;flex-wrap:wrap;gap:2px 6px;border:0;background:none;padding:0;padding-inline-start:28px;color:var(--acc);font-size:12.5px;font-weight:600;cursor:pointer}.more svg{flex:none;width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}.older{padding-inline-start:28px}.steps li.fold{position:sticky;bottom:0;z-index:3;background:var(--card)}.more.all{display:flex;width:100%;min-height:38px;padding:0 14px;border-top:1px solid var(--line);text-align:start}.more:hover{text-decoration:underline}.lfiles{border-top:1px solid var(--line)}.lfiles .many+.many{border-top:1px solid var(--line)}.lfoot{display:flex;flex-wrap:wrap;gap:8px;padding:0 14px 14px}
:root.side #r{height:100vh;height:100dvh;overflow:auto;padding:var(--st,0) var(--sr,0) var(--sb,0) var(--sl,0);max-width:none}:root.side .card.live{min-height:100%;border:0;border-radius:0;overflow:visible}:root.side .lhead{position:sticky;top:0;z-index:2;background:var(--card)}:root.side body{padding:0;min-height:0}
.probe{position:fixed;top:0;inset-inline-start:0;padding:2px;visibility:hidden;pointer-events:none}#r.cap{max-height:var(--cap);overflow:auto;scrollbar-width:thin}#r.cap .lhead{position:sticky;top:-2px;z-index:2;background:var(--card)}#r.cap .card.live{overflow:visible}
@media(pointer:coarse){.btn,.many .btn,.btn.sq{min-height:44px}.many .btn,.btn.sq{width:44px}.chip,.sites{min-height:36px}.tool{width:40px;height:40px}.tab{min-height:36px}.more{min-height:36px}}
.touch .btn{min-height:44px}.touch .many .btn,.touch .btn.sq{width:44px}.touch .chip,.touch .sites,.touch .more{min-height:36px}
@media(max-width:560px){:root:not(.side) .found{display:flex;overflow-x:auto;scroll-snap-type:x proximity;scrollbar-width:thin;padding-bottom:4px}:root:not(.side) .found .src{flex:0 0 min(230px,82%);scroll-snap-align:start}}
@media(max-width:480px){.lhead{gap:10px;padding:12px}.lhead .pill{display:none}.sw{display:inline}.steps{padding:6px 12px}.st{display:grid;grid-template-columns:minmax(0,1fr) auto}.st>.t{grid-column:2;grid-row:1}.what{grid-column:1/-1;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;white-space:normal;overflow-wrap:anywhere;margin-top:1px}
 .sub{margin-inline-start:-28px;z-index:1}.steps li:has(.sub){padding-bottom:8px}.st>.t{font-size:12px}.lg{display:none}.sm{display:inline}.sites .site:nth-of-type(n+4){display:none}.chips .chip{max-width:100%}.chip .one{max-width:150px}.trail .one{flex:1}.lfoot{padding:0 12px 12px}.lfoot .btn{flex:1 1 auto;padding:0 12px}}
@media(max-width:480px){.vhead{gap:8px;padding:8px 10px}.vhead .badge{width:34px;height:34px}.vhead .badge b{display:none}.vhead .acts{width:auto;gap:6px}.vhead .acts .btn{flex:none;width:40px;padding:0}.vhead .acts .btn span{display:none}.vhead .name{font-size:13.5px;line-height:1.3}.vhead .mut{font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vbody{padding:10px}.vbody.leaves_{padding:10px}.tab{padding:0 10px}.tool.word{padding:0 9px}.enote{max-width:38vw;font-size:11.5px;line-height:1.2}.code{font-size:12.5px}.md{font-size:14.5px}.md h1{font-size:21px}.md h2{font-size:17.5px}.pager i{margin:0 4px}.pager .num{min-width:52px}.efoot{gap:8px;padding:5px 10px}}
@media(max-width:340px){.vhead .badge{display:none}}
.gt{display:flex;width:100%;padding:0;border:0;background:none;color:inherit;font:inherit;text-align:start;cursor:pointer;border-radius:8px}.gt:hover b>span:first-of-type{color:var(--acc)}.gt:focus-visible{outline:2px solid var(--acc);outline-offset:2px}.gt .chev{flex:none;width:14px;height:14px;margin-inline-start:4px;align-self:center;fill:none;stroke:var(--mut);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.steps.inner{margin:8px 0 2px;padding:2px 0 2px 12px;padding-inline:12px 0;border-inline-start:2px solid var(--line)}.steps.inner>li{padding:4px 0}.steps.inner>li::before{display:none}.steps.inner .mk{width:15px;height:15px}.steps.inner .mk svg{width:9px;height:9px}
@media(prefers-reduced-motion:reduce){.spin,.mk svg,.dot,.steps>li,.lhead::after{animation:none!important}}
"""

KINDS = ("files", "live")
# Read once with the rest of this module: after an update the running app went on with its old half and the new file
# (2026-12-20: the card in VS Code showed a broken picture in place of the logo until the app was restarted).
CARD_JS = Path(__file__).with_name("mcp_card.js").read_text(encoding="utf-8")


def _icon() -> str:
    from . import mcp_icons
    return f'<link rel="icon" href="{mcp_icons.LOGO[0]["src"]}">'


def html_of(kind: str, state: dict | None = None, nonce: str = "", ver: str | None = None) -> str:
    """The card in the chat: "files" shows what a tool delivered, "live" what a task is doing now. It speaks the MCP Apps
    messages itself (no library to load, nothing from the network). state, nonce: the same live view as a page in a browser."""
    from . import mcp_icons
    w = words()
    data = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")  # noqa: E731
    js = CARD_JS.replace("__V__", version(kind) if ver is None else ver).replace("__W__", data(w)).replace("__C__", data({"kinds": mcp_icons.KINDS, "none": mcp_icons.NONE, "signs": mcp_icons.SIGNS, "logo": mcp_icons.LOGO[0]["src"]})).replace("__K__", kind).replace("__P__", data(state))
    css = CARD_CSS + (LIVE_PAGE_CSS if state else "")
    title = f"<title>{html.escape(state['title'])} · AI IQ 300</title>{_icon()}" if state else ""
    return (f'<!doctype html><html lang="{html.escape(w["lang"])}" dir="{"rtl" if w["lang"] == "ar" else "ltr"}"><head>'
            f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" '
            f'content="noindex">{title}<style id="aiiq-css">{css}</style></head><body><div id="r"><div class="mut">{html.escape(w["preparing"])}'
            f'</div></div><div id="v" hidden></div><script id="aiiq-js"{f' nonce="{nonce}"' if nonce else ""}>{js}</script></body></html>')


def display(kind: str) -> dict:
    """A card's _meta: how the program may show it. The card belongs in the chat, its buttons put it beside the chat or into a
    small window. 2026-12-23: with preferredDisplayMode "fullscreen" (since 2026-12-20) Claude took the live card out of
    the chat ("why did you remove it?"). ChatGPT reads its modes from a key of its own."""
    modes = ["inline", "fullscreen", *(["pip"] if kind == "live" else [])]
    return {"ui": {"prefersBorder": False, "availableDisplayModes": modes, "preferredDisplayMode": "inline"},
            "openai/ui": {"availableDisplayModes": modes}}


def link(kind: str) -> dict:
    """Which card a tool, or one answer of it, is shown with. Codex loses its list of tools at times and then draws the card
    only when the answer names it too (2026-12-23); "openai/outputTemplate" is ChatGPT's older name of the same thing."""
    return {"ui": {"resourceUri": uri(kind)}, "openai/outputTemplate": uri(kind)}


def uri(kind: str) -> str:
    """The card's address holds a hash of the card: Claude keeps the copy of an address it knows."""
    return f"ui://aiiq/{kind}-{version(kind)}"


def version(kind: str) -> str:
    """Told with every answer: a card that is older than this fetches the new one and takes its place (mcp_card.js renew).
    2026-12-20: Claude kept the list of tools with the old address after an update, so the chat showed last week's card."""
    from .config import ui_lang
    return _version(kind, ui_lang())


@functools.lru_cache(maxsize=32)
def _version(kind: str, lang: str) -> str:
    import hashlib
    return hashlib.sha256(html_of(kind, ver="").encode()).hexdigest()[:12]


PIECE = 40_000  # characters: a program may cut a long answer


def card_piece(kind: str, n: int) -> dict:
    text = html_of(kind)
    return {"text": text[n * PIECE:(n + 1) * PIECE], "pieces": -(-len(text) // PIECE), "card": version(kind)}


def live_page(state: dict, nonce: str) -> bytes:
    return html_of("live", state, nonce).encode()


LIVE_PAGE_CSS = """
body{background:var(--soft);min-height:100vh;padding:clamp(12px,4vw,40px) 12px}#r{max-width:760px;margin:auto}
@media(prefers-color-scheme:dark){:root{--bg:#1c1c20;--card:#25252b;--fg:#f2f2f5;--mut:#a3a3b0;--line:#393942;--soft:#18181b;--acc:#5b8cff;--accfg:#0c1226;--good:#34d399;--bad:#f87171;--k:#569cd6;--s:#ce9178;--c:#6a9955;--n:#b5cea8;--f:#dcdcaa;--t:#4ec9b0;--v:#9cdcfe;--g:#569cd6;--h:#6cb6ff;--e:#d7ba7d;--r:#f48771;--no:#6e7681;--hit:#5c4a12;--here:#9a5b00}}
"""


PAGE_CSS = CSS + CODE_CSS + TABLE_CSS + LEAF_CSS + """
main>.leaf{max-width:940px}main:has(.book){max-width:1500px}.book{height:auto;max-height:calc(100vh - 190px);border:1px solid var(--line);border-radius:12px;overflow:hidden}.book .sheet{flex:0 1 auto}
body{background:var(--soft);min-height:100vh;display:flex;flex-direction:column}
@media(prefers-color-scheme:dark){:root{--bg:#1c1c20;--card:#25252b;--fg:#f2f2f5;--mut:#a3a3b0;--line:#393942;--soft:#18181b;--acc:#5b8cff;--accfg:#0c1226;--k:#569cd6;--s:#ce9178;--c:#6a9955;--n:#b5cea8;--f:#dcdcaa;--t:#4ec9b0;--v:#9cdcfe;--g:#569cd6;--h:#6cb6ff;--e:#d7ba7d;--r:#f48771;--no:#6e7681;--hit:#5c4a12;--here:#9a5b00}}
header{position:sticky;top:0;z-index:1;background:var(--card);border-bottom:1px solid var(--line);padding:12px max(16px,env(safe-area-inset-left))}
.bar{max-width:980px;margin:auto;display:flex;align-items:center;gap:12px}.bar .badge{width:40px;height:40px;flex:none}.bar .txt{flex:1;min-width:0}
main{flex:1;width:100%;max-width:980px;margin:0 auto;padding:20px 16px;display:grid;gap:16px;align-content:start;justify-items:center}
main img,main video{max-width:100%;max-height:76vh;border-radius:12px;box-shadow:0 2px 18px #0002;background:#fff}main audio{width:min(560px,100%)}
pre{width:100%;margin:0;padding:18px 20px;overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--card);font:12.5px/1.6 ui-monospace,Consolas,monospace;white-space:pre-wrap;unicode-bidi:plaintext;overflow-wrap:anywhere}
.sheet{width:100%;overflow:auto;border:1px solid var(--line);border-radius:12px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:13px}td{padding:8px 12px;border-bottom:1px solid var(--line);vertical-align:top;max-width:420px;overflow-wrap:anywhere}
tr:last-child td{border-bottom:0}.sheet:not(.plain) tr:first-child td{position:sticky;top:0;background:var(--soft);font-weight:600}td:empty::after{content:"\\00a0"}
.doc{width:100%;max-width:820px;padding:clamp(18px,5vw,48px);border:1px solid var(--line);border-radius:12px;background:var(--card);overflow-wrap:anywhere}
.doc p,.doc h3,td{unicode-bidi:plaintext}
.doc h3{margin:1.2em 0 .4em;font-size:17px}.doc h3:first-child{margin-top:0}.doc p{margin:0 0 .7em}
.empty{align-self:center;text-align:center;padding:40px 16px}.empty .badge{width:84px;height:84px;font-size:18px;margin:0 auto 16px;border-radius:20px}
main>input{position:absolute;opacity:0;pointer-events:none}.tabs{display:flex;gap:2px;padding:3px;border-radius:10px;background:var(--card);border:1px solid var(--line)}.tab{padding:6px 18px;border-radius:8px;color:var(--mut);font-size:13.5px;font-weight:600;cursor:pointer}
#t1:checked~.tabs [for=t1],#t2:checked~.tabs [for=t2]{background:var(--acc);color:var(--accfg)}#t1:focus-visible~.tabs [for=t1],#t2:focus-visible~.tabs [for=t2]{outline:2px solid var(--acc);outline-offset:2px}#t1:checked~.p2,#t2:checked~.p1{display:none}.p1,.p2,.src{width:100%;min-width:0}.p1{display:grid;justify-items:center}
.src{border:1px solid var(--line);border-radius:12px;background:var(--card);overflow:auto}iframe.web{width:100%;height:72vh;border:1px solid var(--line);border-radius:12px;background:#fff}.deck{width:100%;display:grid;gap:14px;justify-items:center}
footer{padding:12px 16px 20px;text-align:center}.acts{display:flex;gap:8px}
@media(max-width:560px){.bar{flex-wrap:wrap}.acts{width:100%}.acts .btn{flex:1}}
"""


def _page(title: str, body: str, w: dict) -> bytes:
    return (f'<!doctype html><html lang="{html.escape(w["lang"])}" dir="{"rtl" if w["lang"] == "ar" else "ltr"}"><head>'
            '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>{html.escape(title)}'
            f'</title>{_icon()}<style>{PAGE_CSS}</style></head><body>{body}</body></html>').encode()


MAX_ROWS = 200


def _table(rows: list, more: bool, head: bool = True) -> tuple[str, bool]:
    cells = "".join("<tr>" + "".join(f"<td>{html.escape('' if c is None else str(c))[:600]}</td>" for c in r[:30]) + "</tr>" for r in rows)
    return f'<div class="sheet{'' if head else ' plain'}"><table>{cells}</table></div>', more


def _look(p: Path, limit: int = 1_500_000) -> tuple[str, bool]:
    """(the file as HTML, only its beginning). Everything that comes from the file is escaped text or a picture."""
    from itertools import islice
    ext, e = p.suffix.lower(), html.escape
    if ext in PICTURES and ext in INLINE:
        return f'<img src="?raw=1" alt="{e(p.name)}">', False
    from . import mcp_office
    if mcp_office.paged(p):
        return mcp_office.leaves(p, p.name)
    if INLINE.get(ext, "").startswith("video/"):
        return '<video src="?raw=1" controls playsinline preload="metadata"></video>', False
    if INLINE.get(ext, "").startswith("audio/"):
        return '<audio src="?raw=1" controls preload="metadata"></audio>', False
    if ext in (".csv", ".tsv"):
        return mcp_office.csv_table(p, limit)
    if ext in (".xlsx", ".xlsm") and p.stat().st_size < 12_000_000:
        return mcp_office.xlsx_table(p, limit)
    if ext == ".docx" and p.stat().st_size < 8_000_000:
        import docx
        out = []
        cut = False
        for n, x in enumerate(docx.Document(str(p)).iter_inner_content()):
            if n >= 400:
                cut = True
                break
            if hasattr(x, "rows"):
                cut = cut or len(x.rows) > MAX_ROWS
                out.append(_table([[c.text for c in r.cells] for r in x.rows][:MAX_ROWS], False)[0])
            elif x.text.strip():
                tag = "h3" if (x.style.name or "").startswith(("Heading", "Title")) else "p"
                out.append(f"<{tag}>{e(x.text)}</{tag}>")
        return f'<div class="doc">{"".join(out)}</div>', cut
    if ext == ".zip":
        import zipfile
        with zipfile.ZipFile(p) as z:
            items = [i for i in z.infolist() if not i.is_dir()]
        from .mcp_files import _size
        return _table([(i.filename, _size(i.file_size)) for i in items[:MAX_ROWS]], len(items) > MAX_ROWS, head=False)
    if ext == ".pptx" and p.stat().st_size < 20_000_000:
        from pptx import Presentation
        out = []
        slides = Presentation(str(p)).slides
        for i, s in enumerate(islice(slides, 60), 1):
            words_ = [t for sh in s.shapes if sh.has_text_frame and (t := sh.text_frame.text.strip())]
            out.append(f'<div class="doc slide"><div class="mut">{i}</div>' + "".join(
                f"<{'h3' if not k else 'p'}>{e(t)}</{'h3' if not k else 'p'}>" for k, t in enumerate(words_)) + "</div>")
        return f'<div class="deck">{"".join(out)}</div>', len(slides) > 60
    return "", False


VIEW_CHARS = 90_000  # one answer to the card


def view(p: Path, page: int = 0, part: str = "") -> dict:
    """What the card shows when a file is opened in it: {src} a picture or one page of a PDF, {html} everything else as
    escaped text and tables; pages: how many there are to ask for. A text file gives its coloured code (mcp_code.py); one
    that also has a look of its own gives that first, both: the card then shows Preview | Code (part="code")."""
    from . import mcp_code, mcp_office
    ext = p.suffix.lower()
    if mcp_code.is_text(p):
        if part != "code" and ext in mcp_code.PREVIEW:
            if seen := _table_view(p) if mcp_code.PREVIEW[ext] == "table" else mcp_code.preview(p):
                return {**seen, "both": True, "pages": 1}
        return mcp_code.code(p, page)
    if mcp_office.paged(p):
        if part.startswith("leaf"):
            return mcp_office.leaf_view(p, page, int(part[4:] or 0))
        with mcp_office.open_pages(p) as d:
            n = min(len(d), 100)
        return {"src": thumb(p, 1100, 66_000, page, "WEBP") if page < n else "", "pages": n}
    if ext in PICTURES:
        return {"src": thumb(p, 1400, 66_000, kind="WEBP"), "pages": 1}
    if ext in INLINE:
        return {"html": "", "pages": 1}  # sound and video play on the page behind the link
    return _table_view(p)


def _table_view(p: Path) -> dict:
    look, more = _look(p, VIEW_CHARS - 4000)
    if len(look) > VIEW_CHARS and not look.startswith('<div class="book'):
        end = {"<pre": "</pre>", "<div class=\"sheet": "</table></div>", "<div class=\"doc": "</div>", "<div class=\"deck": "</div>"}
        stop = {"<pre": "\n", "<div class=\"sheet": "</tr>", "<div class=\"doc": "</p>", "<div class=\"deck": "</div>"}
        k = next((k for k in end if look.startswith(k)), "")
        cut = look.rfind(stop[k], 0, VIEW_CHARS) if k else -1
        look, more = (look[:cut + len(stop[k])] + end[k] if cut > 0 else ""), True
    return {"html": look, "more": more, "pages": 1}


def file_page(p: Path, size: str) -> bytes:
    """The page a download link opens in a browser: what the file is, a look at it, and the button."""
    w, ext = words(), p.suffix.lower()
    e, kind = html.escape, ext.lstrip(".")
    from . import mcp_code, mcp_icons
    badge = mcp_icons.badge(kind or p.name.lower()[:10])
    tabs = ""
    try:
        if mcp_code.is_text(p):  # Preview | Code without a script: two radio buttons and CSS
            look, part = mcp_code.code_html(p)
            look = f'<div class="src" style="--nw:{len(str(look.count('class="ln"')))}ch">{look}</div>'
            seen = mcp_code.preview(p, 200_000) if mcp_code.PREVIEW.get(ext) != "table" else {"html": _look(p)[0]}
            pre = seen.get("html") or (f'<img src="{seen["src"]}" alt="{e(p.name)}">' if "src" in seen else
                                       f'<iframe class="web" sandbox srcdoc="{e(seen["page"], quote=True)}" title="{e(p.name)}"></iframe>' if "page" in seen else "")
            if pre:
                tabs = ('<input type="radio" name="t" id="t1" checked><input type="radio" name="t" id="t2"><div class="tabs">'
                        f'<label class="tab" for="t1">{e(w["preview"])}</label><label class="tab" for="t2">{e(w["code"])}</label></div>')
                look = f'<div class="p1">{pre}</div><div class="p2">{look}</div>'
        else:
            look, part = _look(p)
    except Exception:  # noqa: BLE001 - a broken file or one the readers refuse: its card and the download stay
        look, part = "", False
    if not look:
        look = f'<div class="empty">{badge}<div class="name">{e(p.name)}</div><div class="mut">{size}</div></div>'
    if part:
        look += f'<p class="mut">{e(w["more"])}</p>'
    opens = f'<a class="btn" href="?raw=1">{e(w["open"])}</a>' if ext in INLINE else ""
    about = " · ".join(x for x in (size, facts(p), "AI IQ 300") if x)
    return _page(p.name, f'<header><div class="bar">{badge}<div class="txt"><div class="name">{e(p.name)}</div>'
                         f'<div class="mut">{e(about)}</div></div><div class="acts">{opens}<a class="btn main" '
                         f'href="?dl=1" download>{e(w["download"])}</a></div></div></header><main>{tabs}{look}</main>'
                         f'<footer class="mut">{e(w["expires"])}</footer>', w)


def gone_page() -> bytes:
    w = words()
    return _page(w["gone"], f'<main><div class="empty"><span class="badge" style="background:#475569">404</span><div class="name">'
                            f'{html.escape(w["gone"])}</div><p class="mut">{html.escape(w["gone_hint"])}</p></div></main>', w)
