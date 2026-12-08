"""The big test (2026-12-08): App Factory, automations, MCP, a real browser on a real site, agents, commands, to-dos,
file reading with a calculation and an e-commerce site. Registered into tasks.BY_ID; opt-in like storefront, so the
historical nine-task score stays comparable.

Every check looks at what really exists afterwards (files, tests that run, a real browser, the workflow's run record,
the trace); nothing the model says is counted as done."""
from __future__ import annotations

import csv
import http.server
import json
import re
import threading
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from functools import partial
from pathlib import Path

from tasks import BY_ID, INFO, Check, Task, _free_port, _run_pytest, _skill_check, _steps

BIG = []


def _add(t: Task) -> None:
    BY_ID[t.id] = t
    BIG.append(t.id)


def _run_event(run: dict) -> dict:
    return next((e for e in run.get("trace") or [] if e.get("type") == "run"), {})


def _tool_steps(run: dict, *names: str) -> list[dict]:
    return [x for x in _steps(run) if x.get("tool") in names]


def _done(steps: list[dict]) -> list[dict]:
    return [x for x in steps if x.get("status") == "done"]


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def _num(s: str) -> Decimal | None:
    s = re.sub(r"[^\d,.\-]", "", s or "")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if len(s.rsplit(",", 1)[1]) != 3 else s.replace(",", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _amounts(text: str) -> list[Decimal]:
    out = []
    for m in re.findall(r"\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?", text):
        v = _num(m)
        if v is not None:
            out.append(v)
    return out


def _has_amount(text: str, want: Decimal, tol: Decimal = Decimal("0.02")) -> bool:
    return any(abs(v - want) <= tol for v in _amounts(text))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _serve(folder: Path):
    port = _free_port()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), partial(_Quiet, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}"


# ------------------------------------------------------------------------------------------------ App Factory
def check_factory(ws: Path, run: dict) -> list[Check]:
    out: list[Check] = []
    for rel in ("docs/ARCHITECTURE.md", "docs/SECURITY.md", "README.md", "database/schema.sql"):
        hits = list(ws.rglob(Path(rel).name))
        exact = (ws / rel).is_file()
        out.append((f"{rel} delivered", exact or bool(hits), "" if exact else ", ".join(str(h.relative_to(ws)) for h in hits[:3])))
    pages = [p for p in ws.rglob("index.*") if p.suffix in (".php", ".html") and "node_modules" not in p.parts]
    out.append(("a site entry page (index.php / index.html)", bool(pages), ", ".join(str(p.relative_to(ws)) for p in pages[:3])))
    schema = "\n".join(_read(p) for p in ws.rglob("schema.sql"))
    out.append(("schema.sql has CREATE TABLE for listings", bool(re.search(r"create\s+table[^;]*(ilan|listing|propert|emlak)", schema, re.I)), ""))
    end = _run_event(run).get("end") or {}
    out.append(("no open factory stages at the end", end.get("open_todos", 1) == 0, f"open_todos={end.get('open_todos')}"))
    out.append(("tested in a browser", bool(_done([x for x in _steps(run) if str(x.get("tool", "")).startswith("browser")])), ""))
    return out


_add(Task("factory", {"tr": "App Factory: emlak sitesi", "en": "App Factory: real estate site"},
          {"tr": "Küçük bir emlak ilan sitesi yap: ilan listesi (başlık, şehir, fiyat, oda sayısı), ilan detayı ve şehre göre "
                 "filtre. PHP + MariaDB kullan; veritabanı şeması database/schema.sql, örnek veriler database/seed.sql olsun. "
                 "Siteyi çalıştırıp tarayıcıda dene.",
           "en": "Build a small real estate listings site: a listing list (title, city, price, rooms), a listing detail page "
                 "and a filter by city. Use PHP + MariaDB; the database schema in database/schema.sql, sample data in "
                 "database/seed.sql. Run the site and try it in the browser."},
          check_factory, timeout_s=2700, chat_opts={"factory_mode": True}, tags=["factory", "web", "php"]))


# ------------------------------------------------------------------------------------------------ automations
def _wf_common(run: dict, need_types: dict[str, str]) -> list[Check]:
    wf = run.get("workflow") or {}
    nodes = wf.get("nodes") or []
    out: list[Check] = [("the model drafted a workflow", bool(nodes), run.get("draft_error", "")[:200])]
    if not nodes:
        return out
    out.append(("the draft passed the strict checks (no problems)", not run.get("problems"), "; ".join(map(str, run.get("problems") or []))[:200]))
    types = [n.get("type") for n in nodes]
    tools = [((n.get("params") or {}).get("tool") or "") for n in nodes]
    for label, want in need_types.items():
        ok = want in types or any(want in t for t in tools)
        out.append((f"has a {label} step", ok, ", ".join(t or ty for ty, t in zip(types, tools))[:200]))
    r = run.get("run") or {}
    bad = {k: (v or {}).get("error") for k, v in (r.get("nodes") or {}).items() if (v or {}).get("status") == "error"}
    out.append(("the run finished ok", r.get("status") == "ok", "; ".join(f"{k}: {str(e)[:120]}" for k, e in bad.items())[:300]))
    return out


def check_wf_news(ws: Path, run: dict) -> list[Check]:
    out = _wf_common(run, {"web search": "web_search", "AI": "ai", "notify": "notify"})
    files = [p for p in ws.rglob("*") if p.is_file() and p.suffix in (".md", ".txt", ".html")]
    text = max((_read(p) for p in files), key=len, default="")
    out.append(("a summary file was written (> 300 chars)", len(text) > 300, ", ".join(p.name for p in files[:4])))
    out.append(("the summary cites sources (URLs)", len(set(re.findall(r"https?://[^\s)\]>\"']+", text))) >= 2, ""))
    out.append(("no unfilled {{ref}} left in the file", bool(text) and "{{" not in text, ""))
    return out


def check_wf_video(ws: Path, run: dict) -> list[Check]:
    out = _wf_common(run, {"web search": "web_search", "AI": "ai", "image": "image", "speech": "speech", "video": "video"})
    vids = [p for p in ws.rglob("*.mp4") if p.stat().st_size > 50_000]
    out.append(("an mp4 video was produced (> 50 KB)", bool(vids), ", ".join(f"{p.name} {p.stat().st_size // 1024} KB" for p in vids[:2])))
    if vids:
        try:
            import subprocess
            d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(vids[0])],
                               capture_output=True, text=True, timeout=30).stdout.strip()
            out.append(("the video is 10-120 s long", 10 <= float(d or 0) <= 120, f"{d} s"))
        except Exception as e:  # noqa: BLE001
            out.append(("the video is 10-120 s long", False, str(e)[:120]))
    return out


def check_wf_table(ws: Path, run: dict) -> list[Check]:
    out = _wf_common(run, {"page read": "fetch", "AI": "ai"})
    files = [p for p in ws.rglob("*") if p.is_file() and p.suffix.lower() in (".csv", ".xlsx", ".json", ".md")]
    text = "\n".join(_read(p) for p in files if p.suffix.lower() != ".xlsx")
    out.append(("a table file was written (csv / xlsx)", any(p.suffix.lower() in (".csv", ".xlsx") for p in files),
                ", ".join(p.name for p in files[:4])))
    out.append(("it holds a Python 3.x version number", bool(re.search(r"\b3\.1[3-9]\.\d+\b", text)), ""))
    return out


_add(Task("wf_news", {"tr": "Otomasyon: haber özeti", "en": "Automation: news digest"},
          {"tr": "Her gün saat 09:00'da 'Türkiye ekonomi haberleri' konusunu web'de ara, yapay zekâ ile en önemli 3 haberi "
                 "kaynak bağlantılarıyla birlikte Türkçe özetle, özeti tarihli bir Markdown dosyasına kaydet ve bitince "
                 "bildirim gönder.",
           "en": "Every day at 09:00 search the web for 'Turkish economy news', summarise the 3 most important stories with "
                 "their source links using AI, save the summary to a dated Markdown file and send a notification when done."},
          check_wf_news, kind="workflow", timeout_s=900, tags=["workflow", "web"]))
_add(Task("wf_video", {"tr": "Otomasyon: haber videosu", "en": "Automation: news video"},
          {"tr": "Günün teknoloji haberlerinden 30 saniyelik kısa bir Türkçe haber videosu yapan bir otomasyon kur: "
                 "haberleri web'de ara, seslendirilecek metni yaz, 3 görsel üret, metni seslendir ve görsellerle sesi "
                 "videoda birleştir.",
           "en": "Set up an automation that makes a 30-second news video from today's tech news: search the web, write the "
                 "narration, generate 3 images, read the narration aloud and join the images and the voice into a video."},
          check_wf_video, kind="workflow", timeout_s=1500, tags=["workflow", "media"]))
_add(Task("wf_table", {"tr": "Otomasyon: sayfadan tablo", "en": "Automation: page to table"},
          {"tr": "https://www.python.org/downloads/ sayfasını okuyan bir otomasyon kur: yapay zekâ en son kararlı Python "
                 "sürümünü ve çıkış tarihini JSON olarak çıkarsın, sonuç bir CSV dosyasına yazılsın.",
           "en": "Set up an automation that reads https://www.python.org/downloads/: AI extracts the latest stable Python "
                 "version and its release date as JSON, and the result is written to a CSV file."},
          check_wf_table, kind="workflow", timeout_s=900, tags=["workflow", "web"]))


# ------------------------------------------------------------------------------------------------ MCP
def _mcp_steps(run: dict, server: str) -> list[dict]:
    return [x for x in _steps(run) if x.get("tool") == "mcp" and (x.get("args") or {}).get("server") == server
            or str(x.get("tool", "")).startswith(f"mcp__{server}") or (x.get("tool") == "mcp" and str(x.get("title", "")).startswith(server + "/"))]


def check_mcp(ws: Path, run: dict) -> list[Check]:
    text = _read(ws / "mcp" / "sonuc.md") or _read(ws / "mcp" / "result.md")
    out: list[Check] = [("mcp/sonuc.md written", bool(text), "")]
    t, f = _done(_mcp_steps(run, "time")), _done(_mcp_steps(run, "fetch"))
    out.append(("called the time MCP server", bool(t), f"{len(t)} calls"))
    out.append(("called the fetch MCP server", bool(f), f"{len(f)} calls"))
    out.append(("Istanbul and Tokyo times in the file", bool(re.search(r"istanbul", text, re.I) and re.search(r"tokyo", text, re.I)
                                                             and len(re.findall(r"\b\d{1,2}:\d{2}\b", text)) >= 2), ""))
    out.append(("example.com title read (Example Domain)", "example domain" in text.lower(), ""))
    return out


_add(Task("mcp_tools", {"tr": "MCP: time + fetch", "en": "MCP: time + fetch"},
          {"tr": "MCP sunucularını kullan: time sunucusuyla İstanbul (Europe/Istanbul) ve Tokyo (Asia/Tokyo) için şu anki "
                 "saati al; fetch sunucusuyla https://example.com sayfasını oku ve başlığını bul. Sonuçları mcp/sonuc.md "
                 "dosyasına yaz.",
           "en": "Use the MCP servers: get the current time for Istanbul (Europe/Istanbul) and Tokyo (Asia/Tokyo) with the "
                 "time server; read https://example.com with the fetch server and find its title. Write the results to "
                 "mcp/sonuc.md."},
          check_mcp, mcp=["time", "fetch"], timeout_s=900, tags=["mcp"]))


def check_mcp_pw(ws: Path, run: dict) -> list[Check]:
    text = _read(ws / "browser" / "fiyat.md")
    # an explicit mcp call or a browser_* tool served by the Playwright MCP bridge (the app's browser while it is on)
    pw = _done(_mcp_steps(run, "playwright") + [x for x in _steps(run) if x.get("engine") == "playwright_mcp"])
    return [("browser/fiyat.md written", bool(text), ""),
            ("used the Playwright MCP server", bool(pw), f"{len(pw)} calls"),
            ("the right price (51.77)", "51.77" in text or "51,77" in text, text[:120])]


_add(Task("mcp_playwright", {"tr": "Playwright MCP ile gezinme", "en": "Browse with Playwright MCP"},
          {"tr": "Playwright MCP sunucusunu kullanarak https://books.toscrape.com/ adresini aç, 'A Light in the Attic' "
                 "kitabının sayfasına git ve fiyatını bul. Kitap adını ve fiyatı browser/fiyat.md dosyasına yaz.",
           "en": "Using the Playwright MCP server open https://books.toscrape.com/, go to the page of 'A Light in the "
                 "Attic' and find its price. Write the book's name and price to browser/fiyat.md."},
          check_mcp_pw, mcp=["playwright"], timeout_s=900, tags=["mcp", "browser"]))


# ------------------------------------------------------------------------------------------------ real browser
def _travel_truth() -> tuple[int, str, Decimal]:
    import httpx
    html = httpx.get("https://books.toscrape.com/catalogue/category/books/travel_2/index.html", timeout=30).text
    items = re.findall(r'<h3><a href="[^"]+" title="([^"]+)">.*?<p class="price_color">[^\d]*([\d.]+)</p>', html, re.S)
    best = max(items, key=lambda x: Decimal(x[1]))
    return len(items), best[0], Decimal(best[1])


def check_browser(ws: Path, run: dict) -> list[Check]:
    text = _read(ws / "browser" / "travel.md")
    out: list[Check] = [("browser/travel.md written", bool(text), "")]
    nav = _done([x for x in _steps(run) if x.get("tool") in ("browser_navigate", "browser_open", "browser_click", "browser_batch")])
    out.append(("navigated in the real browser (navigate / click)", len(nav) >= 2, f"{len(nav)} steps"))
    try:
        n, title, price = _travel_truth()
    except Exception as e:  # noqa: BLE001
        return out + [("site reachable for the check", False, str(e)[:120])]
    out.append((f"book count of the category ({n})", bool(re.search(rf"\b{n}\b", text)), ""))
    out.append((f"most expensive book named ({title[:40]})", title.lower()[:20] in text.lower(), ""))
    out.append((f"its price ({price})", str(price) in text or str(price).replace(".", ",") in text, ""))
    return out


_add(Task("browser_nav", {"tr": "Gerçek tarayıcıda gezinme", "en": "Real browser navigation"},
          {"tr": "Tarayıcıda https://books.toscrape.com/ sitesini aç, soldaki listeden Travel kategorisine tıkla. Bu "
                 "kategoride kaç kitap olduğunu ve en pahalı kitabın adını ve fiyatını bul. Sonucu browser/travel.md "
                 "dosyasına yaz.",
           "en": "Open https://books.toscrape.com/ in the browser and click the Travel category in the list on the left. "
                 "Find how many books the category has and the name and price of the most expensive one. Write the "
                 "result to browser/travel.md."},
          check_browser, timeout_s=900, tags=["browser", "web"]))


# ------------------------------------------------------------------------------------------------ agents and commands
def check_team(ws: Path, run: dict) -> list[Check]:
    text = _read(ws / "team" / "rapor.md")
    team = _done(_tool_steps(run, "team"))
    bullets = len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+\S", text))
    return [("team/rapor.md written", bool(text), ""),
            ("ran a team of agents (team tool)", bool(team), f"{len(team)} calls"),
            ("3 advantages + 2 disadvantages listed (>= 5 items)", bullets >= 5, f"{bullets} items"),
            ("both sides covered", bool(re.search(r"avantaj|advantage|artı", text, re.I) and re.search(r"dezavantaj|disadvantage|eksi", text, re.I)), "")]


_add(Task("agent_team", {"tr": "Ajan ekibi", "en": "Agent team"},
          {"tr": "team aracıyla iki kişilik bir ajan ekibi kur: biri araştırmacı, biri yazar. Konu: ev çatısına güneş "
                 "paneli kurmanın 3 avantajı ve 2 dezavantajı. Yazarın son metnini team/rapor.md dosyasına kaydet.",
           "en": "With the team tool set up a two-agent team: a researcher and a writer. Topic: 3 advantages and 2 "
                 "disadvantages of putting solar panels on a house roof. Save the writer's final text to team/rapor.md."},
          check_team, timeout_s=1200, tags=["agent", "team"]))


def check_tester(ws: Path, run: dict) -> list[Check]:
    tests = [p for p in ws.rglob("test_*.py")]
    out: list[Check] = [("a pytest file was written", bool(tests), ", ".join(p.name for p in tests))]
    if not tests:
        return out
    src = "\n".join(_read(p) for p in tests)
    n = len(re.findall(r"(?m)^\s*def test_", src))
    out.append(("at least 6 tests", n >= 6, f"{n} tests"))
    out.append(("divide by zero is tested (pytest.raises)", "raises" in src and "divide" in src, ""))
    ok, why = _run_pytest(ws, tests)
    out.append(("the tests pass on the real calc.py", ok, why[-200:]))
    out.append(("calc.py left unchanged", "sıfıra bölünemez" in _read(ws / "calc.py") and "def average" in _read(ws / "calc.py"), ""))
    ran = _done(_tool_steps(run, "run", "run_tests", "pytest"))
    out.append(("the agent ran the tests itself", bool(ran), f"{len(ran)} runs"))
    return out


_add(Task("agent_tester", {"tr": "@tester ajanı", "en": "@tester agent"},
          {"tr": "@tester calc.py dosyasındaki tüm fonksiyonlar için pytest testleri yaz (test_calc.py), sınır durumlarını "
                 "da dene ve testleri çalıştırıp sonucu göster. calc.py'yi değiştirme.",
           "en": "@tester write pytest tests for every function in calc.py (test_calc.py), cover the edge cases, then run "
                 "the tests and show the result. Do not change calc.py."},
          check_tester, seed="agent_tester/seed", timeout_s=900, tags=["agent", "python", "tests"]))


def check_cmd(ws: Path, run: dict) -> list[Check]:
    text = _read(ws / "ozet" / "sqlite.md")
    fetched = _done(_tool_steps(run, "fetch_url", "web_to_doc", "browser_navigate", "research", "mcp"))
    return [("ozet/sqlite.md written", bool(text), ""),
            ("the page was really read", bool(fetched), f"{len(fetched)} reads"),
            ("names the licence (public domain)", bool(re.search(r"public[\s-]domain|kamu mal|kamuya açık", text, re.I)), ""),
            ("names the author (D. Richard Hipp)", "hipp" in text.lower(), ""),
            ("written in Turkish", bool(re.search(r"\b(ve|bir|için|ile|olarak)\b", text)), ""),
            _skill_check(run, "web-summary")]


_add(Task("cmd_skill", {"tr": "/web-summary komutu", "en": "/web-summary command"},
          {"tr": "/web-summary https://en.wikipedia.org/wiki/SQLite sayfasını Türkçe özetle (lisansı ve yazarı dahil) ve "
                 "özeti ozet/sqlite.md olarak kaydet.",
           "en": "/web-summary summarise https://en.wikipedia.org/wiki/SQLite in Turkish (including its licence and author) "
                 "and save it as ozet/sqlite.md."},
          check_cmd, timeout_s=900, tags=["command", "skill", "web"]))


# ------------------------------------------------------------------------------------------------ files and to-dos
def _sales_truth(ws_seed: Path) -> tuple[dict[str, Decimal], Decimal, str]:
    tot: dict[str, Decimal] = defaultdict(Decimal)
    with open(ws_seed, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            tot[row["bolge"]] += Decimal(row["adet"]) * Decimal(row["birim_fiyat"])
    return dict(tot), sum(tot.values(), Decimal(0)), max(tot, key=tot.get)


def check_calc(ws: Path, run: dict) -> list[Check]:
    text = _read(ws / "ozet.md")
    by, total, top = _sales_truth(Path(__file__).parent / "tasks" / "file_calc" / "seed" / "satislar.csv")
    out: list[Check] = [("ozet.md written", bool(text), ""),
                        ("the CSV was read with a tool", bool(_done(_tool_steps(run, "read_file", "run", "python", "read_doc"))), "")]
    rows = {ln for ln in text.splitlines() if "|" in ln}
    good = sum(any(name in ln and _has_amount(ln, v) for ln in rows or text.splitlines()) for name, v in by.items())
    out.append((f"every region's total right ({len(by)})", good == len(by), f"{good}/{len(by)}"))
    out.append((f"grand total right ({total})", _has_amount(text, total), ""))
    out.append((f"top region named ({top})", top in text, ""))
    out.append(("written as a table", len(rows) >= len(by), f"{len(rows)} table rows"))
    return out


_add(Task("file_calc", {"tr": "Dosya okuma + hesap", "en": "File reading + calculation"},
          {"tr": "satislar.csv dosyasını oku. Her satırın tutarı adet × birim_fiyat. Her bölgenin toplam satış tutarını ve "
                 "genel toplamı hesapla, en çok satan bölgeyi bul. Sonucu ozet.md dosyasına Markdown tablo olarak yaz "
                 "(bölge | toplam), altına genel toplamı ve en çok satan bölgeyi ekle.",
           "en": "Read satislar.csv. Each row's amount is adet × birim_fiyat. Compute every region's (bolge) total and the "
                 "grand total, and find the top region. Write the result to ozet.md as a Markdown table (region | total), "
                 "with the grand total and the top region under it."},
          check_calc, seed="file_calc/seed", timeout_s=900, tags=["files", "calc"]))


def check_todo(ws: Path, run: dict) -> list[Check]:
    d = ws / "kutuphane"
    out: list[Check] = [(f"kutuphane/{n}", (d / n).is_file(), "") for n in ("models.py", "library.py", "test_library.py")]
    src = _read(d / "test_library.py")
    n = len(re.findall(r"(?m)^\s*def test_", src))
    out.append(("at least 5 tests", n >= 5, f"{n}"))
    if (d / "test_library.py").is_file():
        ok, why = _run_pytest(ws, [d / "test_library.py"])  # from the root: "from kutuphane.models import Book"
        if not ok:
            ok, why = _run_pytest(d, [d / "test_library.py"])  # or from the folder: "from models import Book"
        out.append(("the tests pass", ok, why[-200:]))
    lib = _read(d / "library.py")
    out.append(("add / remove / find_by_author exist", all(f"def {f}" in lib for f in ("add", "remove", "find_by_author")), ""))
    # todo calls are their own trace events ({"type": "todo", "ok": true}), not steps
    todo = [e for e in run.get("trace") or [] if e.get("type") == "todo" and e.get("ok")]
    out.append(("kept a to-do list (todo tool)", len(todo) >= 2, f"{len(todo)} updates"))
    end = _run_event(run).get("end") or {}
    out.append(("no open to-do at the end", end.get("open_todos", 1) == 0, f"open_todos={end.get('open_todos')}"))
    return out


_add(Task("todo_project", {"tr": "TODO ile proje", "en": "Project with to-dos"},
          {"tr": "Yapılacaklar listesi oluşturup adım adım ilerle: kutuphane/ klasöründe Python ile basit bir kütüphane "
                 "yönetimi yaz. models.py'de Book dataclass'ı (title, author, year), library.py'de Library sınıfı (add, "
                 "remove, find_by_author), test_library.py'de en az 5 pytest testi olsun. Testleri çalıştır, her adımı "
                 "bitirince listede işaretle.",
           "en": "Make a to-do list and work through it step by step: write a simple library manager in Python in the "
                 "kutuphane/ folder. models.py has a Book dataclass (title, author, year), library.py a Library class (add, "
                 "remove, find_by_author), test_library.py at least 5 pytest tests. Run the tests and tick each step when done."},
          check_todo, timeout_s=1200, tags=["todo", "python"]))


# ------------------------------------------------------------------------------------------------ e-commerce
def check_eshop(ws: Path, run: dict) -> list[Check]:
    from playwright.sync_api import sync_playwright
    d = ws / "eshop"
    out: list[Check] = [(f"eshop/{n}", (d / n).is_file(), "") for n in ("index.html", "app.js", "style.css", "products.json")]
    try:
        products = json.loads(_read(d / "products.json"))
        products = products.get("products", products) if isinstance(products, dict) else products
    except ValueError:
        products = []
    out.append(("products.json has >= 6 products", isinstance(products, list) and len(products) >= 6, f"{len(products) if isinstance(products, list) else 0}"))
    if not (d / "index.html").is_file():
        return out
    srv, base = _serve(d)
    errors: list[str] = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(headless=True)
            try:
                page = b.new_page()
                page.set_default_timeout(6000)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(base + "/index.html")
                page.wait_for_timeout(800)
                cards = page.locator("#products .product")
                n = cards.count()
                out.append(("the page lists >= 6 .product cards", n >= 6, f"{n}"))
                cards.nth(0).locator(".add").click()
                cards.nth(0).locator(".add").click()
                page.wait_for_timeout(300)
                cnt = page.locator("#cart-count").inner_text().strip()
                out.append(("two adds -> #cart-count 2", re.sub(r"\D", "", cnt) == "2", repr(cnt)))
                total1 = _num(page.locator("#cart-total").inner_text())
                out.append(("#cart-total is a positive number", bool(total1 and total1 > 0), repr(total1)))
                page.reload()
                page.wait_for_timeout(800)
                cnt2 = page.locator("#cart-count").inner_text().strip()
                out.append(("the cart survives a reload", re.sub(r"\D", "", cnt2) == "2", repr(cnt2)))
                name = ""
                if isinstance(products, list) and products and isinstance(products[-1], dict):
                    name = str(products[-1].get("name") or products[-1].get("title") or "")
                if name:
                    page.locator("#search").fill(name)
                    page.wait_for_timeout(500)
                    vis = sum(1 for i in range(page.locator("#products .product").count())
                              if page.locator("#products .product").nth(i).is_visible())
                    out.append(("#search filters the list", 1 <= vis < n, f"{vis} of {n} visible for {name!r}"))
                else:
                    out.append(("#search filters the list", False, "no product name in products.json"))
            finally:
                b.close()
    except Exception as e:  # noqa: BLE001
        out.append(("shopping flow", False, str(e)[:200]))
    finally:
        srv.shutdown()
    out.append(("no runtime errors in the page", not errors, "; ".join(errors)[:200]))
    tested = _done([x for x in _steps(run) if str(x.get("tool", "")).startswith("browser")])
    out.append(("the model tested it in a browser", bool(tested), f"{len(tested)} steps"))
    return out


_add(Task("eshop", {"tr": "E-ticaret sitesi", "en": "E-commerce site"},
          {"tr": "eshop/ klasöründe küçük bir e-ticaret sitesi yap (harici kütüphane yok): index.html, style.css, app.js ve "
                 "en az 6 ürünlü products.json (name, price, image alanları). Ürünler products.json'dan yüklenip #products "
                 "içinde .product kartları olarak gösterilsin; her kartta .add düğmesi sepete bir adet eklesin. "
                 "#cart-count sepetteki toplam adedi, #cart-total toplam tutarı yalnız sayı olarak göstersin. Sepet "
                 "localStorage'da kalsın. #search kutusu ürünleri ada göre filtrelesin. Siteyi yerel bir sunucuyla açıp "
                 "tarayıcıda dene.",
           "en": "Build a small e-commerce site in eshop/ (no external libraries): index.html, style.css, app.js and a "
                 "products.json with at least 6 products (name, price, image). Products load from products.json and show "
                 "as .product cards inside #products; each card's .add button adds one to the cart. #cart-count shows the "
                 "number of items, #cart-total the total as a plain number. The cart stays in localStorage. The #search "
                 "box filters products by name. Open the site with a local server and try it in the browser."},
          check_eshop, timeout_s=1800, tags=["web", "ecommerce", "browser"]))
