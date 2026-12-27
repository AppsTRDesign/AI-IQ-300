import { forwardRef, useEffect, useImperativeHandle, useLayoutEffect, useRef, useState } from "react";
import { AlertTriangle, Check, FileUp, Loader2, Plus, X } from "lucide-react";
import { api } from "../lib/api";
import { useStore, useT } from "../lib/store";
import { Button, inputCls } from "./ui";

// A real Chromium page shown live (backend live_browser.py): its picture is drawn on a canvas, clicks and keys go back to it.
// Every site opens here and keeps its sign-in; what Chromium draws outside the page (lists, date pickers, dialogs, the file
// window) comes as data and is shown by the app.

const mods = (e) => ({ ctrl: e.ctrlKey, shift: e.shiftKey, alt: e.altKey, meta: e.metaKey });
const BUTTON = ["left", "middle", "right", "back", "forward"];
const LINE = 40; // what one line of a wheel is in pixels, where the browser counts in lines

const LiveBrowser = forwardRef(function LiveBrowser({ url, dims, zoom = 100, onPage, onTabs, onLog, onStart }, ref) {
  const t = useT(), box = useRef(null), canvas = useRef(null), keys = useRef(null), picker = useRef(null), ws = useRef(null), hold = useRef(null), at = useRef({ w: 1280, h: 800 });
  const [ready, setReady] = useState(false), [fatal, setFatal] = useState(""), [note, setNote] = useState(""), [cursor, setCursor] = useState("default"), [again, setAgain] = useState(0);
  const [pick, setPick] = useState(null), [ask, setAsk] = useState(null), [files, setFiles] = useState(null), [typed, setTyped] = useState("");
  const say = (m) => { if (ws.current?.readyState === 1) ws.current.send(JSON.stringify(m)); };
  useImperativeHandle(ref, () => ({ send: say, focus: () => keys.current?.focus() }), []);
  const calls = useRef({}); calls.current = { onPage, onTabs, onLog, onStart };

  const size = () => {
    const el = box.current;
    if (!el) return;
    const k = zoom / 100, w = Math.round(dims ? dims[0] : el.clientWidth / k), h = Math.round(dims ? dims[1] : el.clientHeight / k);
    if (w < 50 || h < 50) return;
    at.current = { w, h };
    say({ t: "size", w, h, scale: Math.min(2, (devicePixelRatio || 1) * Math.max(1, k)), mobile: !!dims && Math.min(...dims) < 500 });
  };
  const fit = useRef(size); fit.current = size;
  useLayoutEffect(() => { fit.current(); }, [dims?.[0], dims?.[1], zoom]);
  useEffect(() => {
    let wait; const ro = new ResizeObserver(() => { clearTimeout(wait); wait = setTimeout(() => fit.current(), 120); });
    ro.observe(box.current);
    return () => { ro.disconnect(); clearTimeout(wait); };
  }, []);

  useEffect(() => {
    let over = false, drawing = false, next = null, retry;
    const draw = async (data) => { // only the newest picture: a slow screen never runs behind
      if (drawing) { next = data; return; }
      drawing = true;
      try {
        const img = await createImageBitmap(data), c = canvas.current;
        if (c && !over) { if (c.width !== img.width || c.height !== img.height) { c.width = img.width; c.height = img.height; } c.getContext("2d").drawImage(img, 0, 0); setReady(true); }
        img.close();
      } catch { /* half a picture */ }
      drawing = false;
      if (next) { const n = next; next = null; draw(n); }
    };
    const mine = (ws.current = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/browser?lang=${useStore.getState().prefs.lang || ""}&url=${again ? "" : encodeURIComponent(url || "")}`));
    mine.binaryType = "blob";
    mine.onopen = () => fit.current();
    mine.onmessage = (e) => {
      if (typeof e.data !== "string") return draw(e.data);
      const m = JSON.parse(e.data);
      if (m.t === "page") { calls.current.onPage?.(m); if (m.loading) { setPick(null); setNote(""); } }
      else if (m.t === "tabs") calls.current.onTabs?.(m.tabs);
      else if (m.t === "cursor") setCursor(m.cursor);
      else if (m.t === "pick") { setPick(m); setTyped(m.value); }
      else if (m.t === "dialog") { setAsk(m); setTyped(m.value); }
      else if (m.t === "files") { setFiles(m); setTimeout(() => picker.current?.click(), 30); }
      else if (m.t === "copied") { if (m.text) navigator.clipboard?.writeText(m.text).catch(() => {}); }
      else if (m.t === "log") calls.current.onLog?.(m);
      else if (m.t === "download") useStore.getState().notify(t("lb_download", { name: m.name }));
      else if (m.t === "ended") say({ t: "new" });
      else if (m.t === "error") m.fatal ? setFatal(m.text) : setNote(m.text);
    };
    mine.onclose = () => { if (!over) retry = setTimeout(() => setAgain((n) => n + 1), 1500); };
    return () => { over = true; clearTimeout(retry); mine.close(); };
  }, [again]);

  const spot = (e) => { const r = canvas.current.getBoundingClientRect(); return { x: ((e.clientX - r.left) / r.width) * at.current.w, y: ((e.clientY - r.top) / r.height) * at.current.h }; };
  const mouse = (kind, e, extra) => say({ t: "mouse", kind, ...spot(e), ...mods(e), button: BUTTON[e.button] || "none", buttons: e.buttons, ...extra });
  const down = (e) => {
    if (pick) setPick(null);
    keys.current?.focus({ preventScroll: true });
    if (e.pointerType === "touch") { hold.current = { x: e.clientX, y: e.clientY, moved: false }; return; }
    e.preventDefault();
    canvas.current.setPointerCapture?.(e.pointerId);
    mouse("down", e, { clicks: Math.max(1, e.detail || clicks(e)) });
  };
  const last = useRef({ n: 0, at: 0, x: 0, y: 0 });
  const clicks = (e) => { const l = last.current, same = e.timeStamp - l.at < 450 && Math.hypot(e.clientX - l.x, e.clientY - l.y) < 6; last.current = { n: same ? l.n + 1 : 1, at: e.timeStamp, x: e.clientX, y: e.clientY }; return last.current.n; };
  const moved = useRef(0);
  const move = (e) => {
    const h = hold.current;
    if (e.pointerType === "touch") { // a finger scrolls, a tap clicks
      if (!h) return;
      const dx = h.x - e.clientX, dy = h.y - e.clientY;
      if (!h.moved && Math.hypot(dx, dy) < 8) return;
      hold.current = { x: e.clientX, y: e.clientY, moved: true };
      const r = canvas.current.getBoundingClientRect(), k = at.current.w / r.width;
      say({ t: "wheel", ...spot(e), dx: dx * k, dy: dy * k });
      return;
    }
    if (performance.now() - moved.current < 16) return;
    moved.current = performance.now();
    mouse("move", e, { button: e.buttons & 1 ? "left" : "none" });
  };
  const up = (e) => {
    if (e.pointerType === "touch") {
      const h = hold.current; hold.current = null;
      if (h && !h.moved) { mouse("move", e, { button: "none" }); mouse("down", e, { button: "left", buttons: 1, clicks: 1 }); mouse("up", e, { button: "left", buttons: 0, clicks: 1 }); }
      return;
    }
    mouse("up", e, { clicks: last.current.n || 1 });
  };
  useEffect(() => { // not passive: the window behind must not scroll
    const el = canvas.current, on = (e) => { e.preventDefault(); const k = e.deltaMode === 1 ? LINE : e.deltaMode === 2 ? at.current.h : 1; say({ t: "wheel", ...spot(e), ...mods(e), dx: e.deltaX * k, dy: e.deltaY * k }); };
    el.addEventListener("wheel", on, { passive: false });
    return () => el.removeEventListener("wheel", on);
  }, []);

  const key = (e, isDown) => {
    e.stopPropagation(); // Escape and Alt+arrows belong to the page while it has the keyboard
    if (e.nativeEvent.isComposing || e.keyCode === 229) return; // a phone's keyboard, an input method: the text comes whole
    const cmd = e.ctrlKey || e.metaKey, altgr = e.getModifierState("AltGraph");
    if (cmd && !altgr && e.key.toLowerCase() === "v") return; // onPaste
    if (cmd && !altgr && ["c", "x"].includes(e.key.toLowerCase()) && isDown) say({ t: "copy" });
    e.preventDefault();
    if (isDown && e.altKey && !altgr && (e.key === "ArrowLeft" || e.key === "ArrowRight")) return say({ t: e.key === "ArrowLeft" ? "back" : "forward" });
    if (isDown && (e.key === "F5" || (cmd && e.key.toLowerCase() === "r"))) return say({ t: "reload" });
    say({ t: "key", down: isDown, key: e.key, code: e.code, n: e.keyCode, repeat: e.repeat, altgr: altgr && isDown && e.key.length === 1, ...mods(e) });
  };
  const text = (e) => { const el = keys.current; if (!el.value || e.nativeEvent?.isComposing) return; say({ t: "text", text: el.value }); el.value = ""; };
  const answer = (ok) => { say({ t: "answer", ok, text: typed }); setAsk(null); keys.current?.focus(); };
  const chosen = (value) => { say({ t: "pick", value }); setPick(null); keys.current?.focus(); };
  const send = async (list) => {
    setFiles(null);
    if (!list?.length) return say({ t: "files", ids: [] });
    const f = new FormData(); [...list].forEach((x) => f.append("files", x));
    try { say({ t: "files", ids: (await api.form("/api/browser/files", f)).ids }); } catch (x) { useStore.getState().notify(x.message, "error"); }
  };
  const k = dims ? zoom / 100 : 1, shown = dims ? { width: dims[0] * k, height: dims[1] * k } : { width: "100%", height: "100%" };
  const scale = pick && canvas.current ? canvas.current.getBoundingClientRect().width / at.current.w : 1;
  return (
    <div ref={box} className={`relative h-full w-full ${dims ? "flex items-start justify-center overflow-auto p-4" : "overflow-hidden"}`}>
      <div className={`relative shrink-0 ${dims ? "overflow-hidden rounded-2xl shadow-xl ring-1 ring-line" : "h-full w-full"}`} style={shown}>
        <canvas ref={canvas} role="img" aria-label={t("lb_page")} style={{ cursor, touchAction: "none" }} className="block h-full w-full bg-white outline-none" onPointerDown={down} onPointerMove={move} onPointerUp={up} onContextMenu={(e) => e.preventDefault()} />
        <textarea ref={keys} aria-label={t("lb_page")} autoCapitalize="off" autoCorrect="off" spellCheck={false} className="pointer-events-none absolute start-0 top-0 h-px w-px resize-none opacity-0" onKeyDown={(e) => key(e, true)} onKeyUp={(e) => key(e, false)} onInput={text} onCompositionEnd={text}
          onPaste={(e) => { e.preventDefault(); const x = e.clipboardData.getData("text/plain"); if (x) say({ t: "text", text: x }); }} />
        {pick?.pick === "select" && (
          <ul role="listbox" className="absolute z-10 max-h-72 overflow-auto rounded-xl border border-line bg-elev p-1 text-[13px] shadow-xl" style={{ left: Math.max(4, pick.box.x * scale), ...(pick.box.y * scale > (canvas.current?.clientHeight || 0) * 0.6 ? { bottom: `calc(100% - ${pick.box.y * scale - 4}px)` } : { top: (pick.box.y + pick.box.h) * scale + 4 }), minWidth: Math.max(140, pick.box.w * scale) }}>
            {pick.options.map((o, i) => <li key={o.value}>{o.group && o.group !== pick.options[i - 1]?.group && <div className="px-2.5 pb-1 pt-2 text-[11px] font-semibold text-subtle">{o.group}</div>}
              <button type="button" role="option" autoFocus={o.value === pick.value} aria-selected={o.value === pick.value} disabled={o.off} onClick={() => chosen(o.value)} onKeyDown={(e) => { const s = e.key === "ArrowDown" ? "nextElementSibling" : e.key === "ArrowUp" ? "previousElementSibling" : ""; if (s) { e.preventDefault(); e.currentTarget.parentElement[s]?.querySelector("button")?.focus(); } if (e.key === "Escape") { e.stopPropagation(); setPick(null); } }} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-start hover:bg-hover focus:bg-hover focus:outline-none disabled:opacity-40"><span className="min-w-0 flex-1">{o.label || "—"}</span>{o.value === pick.value && <Check size={13} className="text-accent" />}</button></li>)}
          </ul>)}
        {pick && pick.pick !== "select" && (
          <form onSubmit={(e) => { e.preventDefault(); chosen(typed); }} className="absolute z-10 flex items-center gap-2 rounded-xl border border-line bg-elev p-2 shadow-xl" style={{ left: Math.max(4, pick.box.x * scale), top: (pick.box.y + pick.box.h) * scale + 4 }}>
            <input autoFocus type={pick.pick} value={typed} min={pick.min || undefined} max={pick.max || undefined} step={pick.step || undefined} onChange={(e) => setTyped(e.target.value)} onFocus={(e) => { try { e.target.showPicker?.(); } catch { /* opens on a click */ } }} onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setPick(null); } }} className={`${inputCls} !w-auto`} /><Button variant="primary" type="submit">{t("ok")}</Button>
          </form>)}
      </div>
      {!ready && !fatal && <div className="absolute inset-0 grid place-items-center bg-panel"><div className="flex items-center gap-2.5 text-[13px] text-muted"><Loader2 size={18} className="animate-spin text-accent" />{t("lb_opening")}</div></div>}
      {fatal && <div className="absolute inset-0 grid place-items-center bg-panel p-6 text-center text-[13px] text-muted"><div><AlertTriangle size={22} className="mx-auto mb-2 text-warn" />{fatal}</div></div>}
      {note && <div role="alert" className="absolute inset-x-3 top-3 z-10 mx-auto flex max-w-xl items-start gap-2 rounded-xl border border-warn/40 bg-elev px-3 py-2 text-[12.5px] shadow-lg"><AlertTriangle size={15} className="mt-0.5 shrink-0 text-warn" /><span className="min-w-0 flex-1 [overflow-wrap:anywhere]">{note}</span><button type="button" aria-label={t("close")} onClick={() => setNote("")} className="text-muted hover:text-fg"><X size={14} /></button></div>}
      {ask && <div className="absolute inset-0 z-20 grid place-items-center bg-black/35 p-4"><form onSubmit={(e) => { e.preventDefault(); answer(true); }} className="w-full max-w-sm space-y-3 rounded-2xl border border-line bg-elev p-4 shadow-2xl">
        <p className="whitespace-pre-wrap text-[13.5px] [overflow-wrap:anywhere]">{ask.text}</p>{ask.kind === "prompt" && <input autoFocus value={typed} onChange={(e) => setTyped(e.target.value)} className={inputCls} />}
        <div className="flex justify-end gap-2">{ask.kind !== "alert" && <Button type="button" onClick={() => answer(false)}>{t("cancel")}</Button>}<Button variant="primary" type="submit" autoFocus={ask.kind !== "prompt"}>{t("ok")}</Button></div></form></div>}
      <input ref={picker} type="file" hidden multiple={files?.many} accept={files?.accept || undefined} onChange={(e) => { send(e.target.files); e.target.value = ""; }} onCancel={() => send(null)} />
      {files && <div className="absolute inset-x-3 bottom-3 z-10 mx-auto flex max-w-md items-center gap-2 rounded-xl border border-line bg-elev px-3 py-2 text-[12.5px] shadow-lg"><FileUp size={15} className="text-accent" /><span className="flex-1">{t("lb_file")}</span><Button onClick={() => send(null)}>{t("cancel")}</Button><Button variant="primary" onClick={() => picker.current?.click()}>{t("lb_choose")}</Button></div>}
    </div>
  );
});
export default LiveBrowser;

// the open tabs of the real browser, the ones a model works in too
export function LiveTabs({ tabs, onSend }) {
  const t = useT(), name = (u) => { try { return new URL(u).host.replace(/^www\./, "") || u; } catch { return u; } };
  return (
    <div role="tablist" className="flex items-center gap-1 overflow-x-auto border-b border-line bg-panel px-2 py-1">
      {tabs.map((x) => <span key={x.id} className={`group flex max-w-[190px] shrink-0 items-center rounded-lg text-[12px] ${x.on ? "bg-elev font-medium shadow-sm" : "text-muted hover:bg-hover"}`}>
        <button type="button" role="tab" aria-selected={x.on} title={x.url} onClick={() => onSend({ t: "tab", id: x.id })} className="min-w-0 truncate px-2.5 py-1">{!x.url || x.url === "about:blank" ? t("lb_new_tab") : name(x.url)}{!x.mine && <span className="ms-1.5 text-[10.5px] text-subtle">{t("lb_model_tab")}</span>}</button>
        <button type="button" aria-label={t("lb_close_tab")} onClick={() => onSend({ t: "close", id: x.id })} className="me-1 rounded p-0.5 text-subtle hover:bg-hover hover:text-fg"><X size={12} /></button></span>)}
      <button type="button" aria-label={t("lb_new_tab")} title={t("lb_new_tab")} onClick={() => onSend({ t: "new" })} className="shrink-0 rounded-lg p-1.5 text-muted hover:bg-hover"><Plus size={14} /></button>
    </div>
  );
}
