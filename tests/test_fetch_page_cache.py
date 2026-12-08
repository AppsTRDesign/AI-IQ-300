"""Web document reading (2026-12-08, open item 13): the next query= / start_index= call on the same URL reads the copy
fetched a moment ago instead of downloading the page or document again."""
import asyncio

import httpx

from backend.app.tools import web


def _mock(monkeypatch, handler):
    calls = []
    real = httpx.AsyncClient

    def h(request):
        calls.append(str(request.url))
        return handler(request)

    monkeypatch.setattr(web.httpx, "AsyncClient", lambda *a, **kw: real(*a, **{**kw, "transport": httpx.MockTransport(h)}))
    web._PAGES.clear()
    return calls


def test_web_page_paging_downloads_once(monkeypatch):
    body = "<html><head><title>Uzun</title></head><body><main>" + "".join(
        f"<p>Paragraf {i}: " + "metin " * 40 + "</p>" for i in range(80)) + "</main></body></html>"
    calls = _mock(monkeypatch, lambda r: httpx.Response(200, text=body, headers={"content-type": "text/html"}))
    first = asyncio.run(web.fetch("https://example.com/uzun", 3000))
    assert first["ok"] and first["next_index"]
    second = asyncio.run(web.fetch("https://example.com/uzun", 3000, start_index=first["next_index"]))
    assert second["ok"] and second.get("cached") and second["text"] != first["text"]
    assert len(calls) == 1


def test_document_queries_download_once(monkeypatch):
    csv = "ad,fiyat\n" + "\n".join(f"ürün{i},{i}" for i in range(200))
    calls = _mock(monkeypatch, lambda r: httpx.Response(200, content=csv.encode(), headers={"content-type": "text/csv"}))
    a = asyncio.run(web.fetch("https://example.com/liste.csv", 4000, "ürün5"))
    b = asyncio.run(web.fetch("https://example.com/liste.csv", 4000, "ürün150"))
    assert a["ok"] and b["ok"] and b.get("cached")
    assert len(calls) == 1


def test_errors_are_not_cached(monkeypatch):
    calls = _mock(monkeypatch, lambda r: httpx.Response(404, text="<html><body>yok</body></html>",
                                                        headers={"content-type": "text/html"}))
    monkeypatch.setattr(web, "_archived", lambda url: asyncio.sleep(0, result=("", "")))
    asyncio.run(web.fetch("https://example.com/yok", 2000))
    asyncio.run(web.fetch("https://example.com/yok", 2000))
    assert len(calls) == 2 and not web._PAGES


def test_local_server_is_always_read_live(monkeypatch):
    n = iter(range(100))
    calls = _mock(monkeypatch, lambda r: httpx.Response(200, text=f"<html><body><main>{'sürüm ' * 100}{next(n)}</main></body></html>",
                                                        headers={"content-type": "text/html"}))
    asyncio.run(web.fetch("http://127.0.0.1:8251/", 2000))
    asyncio.run(web.fetch("http://localhost:8251/", 2000))
    asyncio.run(web.fetch("http://localhost:8251/", 2000))
    assert len(calls) == 3 and not web._PAGES