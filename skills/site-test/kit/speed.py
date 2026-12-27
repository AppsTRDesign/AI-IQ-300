"""How fast a page really is in a browser, on a computer and on a phone: the numbers Google measures, and what makes it slow.
Usage: <url> [--phone] [--runs 2]

Loads the page in Chromium (--phone: 390 px, 4x slower processor, a fast 4G line) and prints: time to first byte, first and largest
paint (LCP), layout shift (CLS), total blocking time, the number and weight of the requests by kind, the 8 heaviest files, pictures
much larger than they are shown, and scripts or styles that block the first paint. Good: LCP under 2.5 s, CLS under 0.1, TBT under 200 ms.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from urllib.parse import urlsplit

MEASURE = """async () => {
  const lcp = await new Promise(r => { let v = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) v = e.startTime; }).observe({type: "largest-contentful-paint", buffered: true}); setTimeout(() => r(v), 1500); });
  let cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value; }).observe({type: "layout-shift", buffered: true});
  let tbt = 0; try { new PerformanceObserver(l => { for (const e of l.getEntries()) tbt += Math.max(0, e.duration - 50); }).observe({type: "longtask", buffered: true}); } catch (e) {}
  await new Promise(r => setTimeout(r, 300));
  const nav = performance.getEntriesByType("navigation")[0] || {};
  const fcp = (performance.getEntriesByName("first-contentful-paint")[0] || {}).startTime || 0;
  const big = [...document.images].filter(i => i.naturalWidth && i.clientWidth && i.naturalWidth > i.clientWidth * 2.5 * devicePixelRatio / 2)
    .map(i => `${i.currentSrc.split("/").pop()} ${i.naturalWidth}px shown at ${i.clientWidth}px`).slice(0, 6);
  const blocking = performance.getEntriesByType("resource").filter(r => r.renderBlockingStatus === "blocking").map(r => r.name.split("/").pop()).slice(0, 8);
  return {ttfb: nav.responseStart, fcp, lcp, cls, tbt, load: nav.loadEventEnd, big, blocking};
}"""


def main(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        raise SystemExit(2)
    from playwright.sync_api import sync_playwright
    url, phone = argv[0], "--phone" in argv
    runs = int(argv[argv.index("--runs") + 1]) if "--runs" in argv else 2
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:  # noqa: BLE001
            browser = pw.chromium.launch(channel="msedge")
        best, sizes = None, {}
        for n in range(runs):  # the first run fills nothing: each run is a new visitor (fresh context, empty cache)
            ctx = browser.new_context(viewport={"width": 390, "height": 844} if phone else {"width": 1366, "height": 900},
                                      device_scale_factor=3 if phone else 1, is_mobile=phone, has_touch=phone)
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            if phone:
                cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
                cdp.send("Network.enable")
                cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 60, "downloadThroughput": 9e6 / 8, "uploadThroughput": 1.5e6 / 8})
            got: dict[str, tuple[str, int]] = {}
            page.on("response", lambda r: got.__setitem__(r.url, (r.request.resource_type, int(r.headers.get("content-length") or 0))))
            page.goto(url, wait_until="load", timeout=60000)
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE)
            for u, (kind, size) in got.items():
                if not size:
                    try:
                        size = len(page.context.request.get(u).body()) if n == 0 and kind in ("image", "script", "stylesheet", "font") else 0
                    except Exception:  # noqa: BLE001
                        size = 0
                sizes[u] = (kind, size or sizes.get(u, (kind, 0))[1])
            if best is None or m["lcp"] < best["lcp"]:
                best = m
            ctx.close()
        browser.close()
    by = defaultdict(lambda: [0, 0])
    for kind, size in sizes.values():
        by[kind][0] += 1
        by[kind][1] += size
    total = sum(s for _, s in sizes.values())

    def mark(v, good, poor):
        return "good" if v <= good else "needs work" if v <= poor else "POOR"
    print(f"{url} on a {'phone (4G, slow processor)' if phone else 'computer'}, best of {runs}:")
    print(f"  first byte {best['ttfb']:.0f} ms | first paint {best['fcp']:.0f} ms | LCP {best['lcp'] / 1000:.2f} s ({mark(best['lcp'], 2500, 4000)})"
          f" | CLS {best['cls']:.3f} ({mark(best['cls'], 0.1, 0.25)}) | TBT {best['tbt']:.0f} ms ({mark(best['tbt'], 200, 600)}) | load {best['load'] / 1000:.2f} s")
    print(f"  {len(sizes)} requests, {total / 1024:.0f} KB: " + ", ".join(f"{k} {c} ({s / 1024:.0f} KB)" for k, (c, s) in sorted(by.items(), key=lambda x: -x[1][1])))
    heavy = sorted(sizes.items(), key=lambda x: -x[1][1])[:8]
    print("  heaviest: " + "; ".join(f"{(urlsplit(u).path.split('/')[-1] or u)[:40]} {s / 1024:.0f} KB" for u, (_, s) in heavy if s))
    if best["big"]:
        print("  pictures much larger than shown: " + "; ".join(best["big"]))
    if best["blocking"]:
        print("  block the first paint: " + ", ".join(best["blocking"]))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
