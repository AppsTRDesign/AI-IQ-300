// Sign-in tabs the app opens (MCP OAuth, Google): the sign-in button is never locked while one is open.
//
// openAuthTab() runs inside the click (a tab opened after an await is blocked as a pop-up) and gets its address
// later. followAuth() asks the backend until the sign-in is done or refused, and stops waiting when the user closed the
// tab, or when the tab cannot be followed (a sign-in page with its own opener policy, e.g. Google, detaches the tab)
// and the user is back in the app with nothing finished. The backend still finishes a late sign-in by itself.

// note: shown in the tab until the service's address is known (a blank page looked broken)
export function openAuthTab(url = "about:blank", note = "") {
  let w = null;
  try {
    w = window.open(url, "_blank");
    if (w && note) {
      try {
        w.document.title = "AI IQ 300";
        w.document.body.style.cssText = "margin:0;min-height:100vh;display:grid;place-items:center;font:15px system-ui,sans-serif;color:#666";
        w.document.body.textContent = note;
      } catch { /* the tab is already elsewhere */ }
    }
    if (w) { try { w.opener = null; } catch { /* cross-origin already */ } }
  } catch { /* blocked */ }
  return w;
}

export function sendAuthTab(w, url) {
  if (!/^https?:\/\//i.test(url)) { try { w?.close(); } catch { /* closed already */ } return null; } // "javascript:..." would run as the app itself
  if (w && !w.closed) {
    try { w.location.href = url; return w; } catch { /* closed meanwhile */ }
  }
  return openAuthTab(url);
}

// check(): "done" | "error" | anything else (still waiting). onEnd(result): done / error / closed / timeout / cancel.
// Returns a function that cancels the waiting (onEnd("cancel")).
export function followAuth({ win, check, onEnd, every = 2000, max = 600000 }) {
  let stopped = false;
  let tracked = null; // the tab can be followed (null: not known yet)
  const t0 = Date.now();
  const finish = (r) => {
    if (stopped) return;
    stopped = true;
    clearInterval(h);
    clearTimeout(probe);
    window.removeEventListener("focus", onFocus);
    onEnd(r);
  };
  const ask = async () => { try { return await check(); } catch { return null; } };
  const tick = async () => {
    if (stopped) return;
    const r = await ask();
    if (r === "done" || r === "error") return finish(r);
    if (Date.now() - t0 > max) return finish("timeout");
    if (tracked && win?.closed) { // closed by the user (or by the success page): one last look
      await new Promise((x) => setTimeout(x, 1200));
      const last = await ask();
      finish(last === "done" || last === "error" ? last : "closed");
    }
  };
  const probe = setTimeout(() => { tracked = !!(win && !win.closed); }, 1500);
  let back = null;
  const onFocus = () => {
    tick();
    if (tracked === false) { // cannot see the tab: the user is back for a while and nothing finished
      clearTimeout(back);
      back = setTimeout(async () => {
        if (stopped || !document.hasFocus()) return;
        const r = await ask();
        finish(r === "done" || r === "error" ? r : "closed");
      }, 8000);
    }
  };
  const h = setInterval(tick, every);
  window.addEventListener("focus", onFocus);
  return () => finish("cancel");
}
