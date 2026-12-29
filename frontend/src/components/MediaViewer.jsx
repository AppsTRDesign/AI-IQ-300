import { useEffect, useRef, useState } from "react";
import Lightbox, { useLightboxState } from "yet-another-react-lightbox";
import Zoom from "yet-another-react-lightbox/plugins/zoom";
import Download from "yet-another-react-lightbox/plugins/download";
import Counter from "yet-another-react-lightbox/plugins/counter";
import "yet-another-react-lightbox/styles.css";
import "yet-another-react-lightbox/plugins/counter.css";
import {
  AlertCircle, AlertTriangle, AppWindow, ArrowLeft, ArrowRight, ExternalLink, Globe, Home, Loader2, Monitor, RotateCcwSquare, RotateCw,
  Smartphone, SquareTerminal, Tablet, X,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatPercent } from "../lib/fileTypes";
import LiveBrowser, { LiveTabs } from "./LiveBrowser";
import RevealButton from "./Reveal";

// Images the agent produced open in a zoomable lightbox; web pages open in an in-app browser that serves the
// working folder from its own localhost origin (relative CSS/JS/images load, the page cannot reach the app API).

const DIRECT = /^(\/api\/|blob:|data:)/; // a picture of the message box or of a sent message, not a file of the folder
const rawUrl = (path) => DIRECT.test(path) ? path : useStore.getState().fileApi(`/fs/raw?path=${encodeURIComponent(path)}`);
const nameOf = (path) => (DIRECT.test(path) ? decodeURIComponent(path.match(/[?&]name=([^&]+)/)?.[1] || "image.png") : path.split(/[\\/]/).pop());

function RevealSlide({ paths }) {
  const { currentIndex } = useLightboxState();
  return <RevealButton path={paths[currentIndex] ?? paths[0]} size={24} className="yarl__button" />;
}

export function ImageViewer() {
  const dialog = useStore((s) => s.dialog);
  const close = () => useStore.setState({ dialog: null });
  const paths = dialog.paths || [];
  return (
    <Lightbox open close={close} index={dialog.index || 0} plugins={[Zoom, Download, Counter]}
      slides={paths.map((p) => ({ src: rawUrl(p), alt: nameOf(p), download: { url: rawUrl(p) + (DIRECT.test(p) ? "" : "&download=true"), filename: nameOf(p) } }))}
      toolbar={{ buttons: [...(paths.some((p) => DIRECT.test(p)) ? [] : [<RevealSlide key="reveal" paths={paths} />]), "close"] }}
      zoom={{ maxZoomPixelRatio: 4, scrollToZoom: true }}
      carousel={{ finite: paths.length < 2, padding: "64px" }} // keeps the counter and toolbar off the image
      render={paths.length < 2 ? { buttonPrev: () => null, buttonNext: () => null } : undefined}
      styles={{ container: { backgroundColor: "rgba(10,10,14,.92)" } }} />
  );
}

// [w, h] of each device frame; desktop fills the window
const SIZES = [["desktop", Monitor, null], ["tablet", Tablet, [820, 1180]], ["mobile", Smartphone, [390, 844]]];
const ZOOMS = [50, 67, 80, 90, 100, 110, 125, 150];
const LOCAL = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(\/|$)/i;
const originOf = (u) => { try { return new URL(u).origin; } catch { return ""; } };

// The browser: a full-screen window (phone, tablet), or docked = a tab of the side pane beside the chat (target and
// onClose come from that tab).
export function BrowserDialog({ target, docked = false, onClose }) {
  const t = useT();
  const stored = useStore((s) => s.dialog);
  const dialog = target || stored;
  const close = onClose || (() => useStore.setState({ dialog: null }));
  const [url, setUrl] = useState(dialog.url || "");
  const [address, setAddress] = useState(dialog.url || "");
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const [size, setSize] = useState("desktop");
  const [turned, setTurned] = useState(false);
  const [zoom, setZoom] = useState(100);
  const [loading, setLoading] = useState(true);
  const [nonce, setNonce] = useState(0);
  const [pageTitle, setPageTitle] = useState("");
  const [bridge, setBridge] = useState(false); // the page reports itself (browser_bridge.py): back / forward work
  const [logs, setLogs] = useState([]);
  const [showLogs, setShowLogs] = useState(false);
  // a site of this computer stands in a frame (sharp, at once); every other one in the real browser: most refuse a frame, and
  // in one no sign-in holds. The button switches, for a site that wants more than a frame gives.
  const [real, setReal] = useState(!dialog.path && !LOCAL.test(dialog.url || ""));
  const [tabs, setTabs] = useState([]), [nav, setNav] = useState({}), live = useRef(null);
  const frame = useRef(null);
  // a tablet or phone wider than the pane is made smaller to fit: centred and wider, its left part was cut off out of reach (2026-12-27)
  const stage = useRef(null);
  const [room, setRoom] = useState(0);
  useEffect(() => {
    const el = stage.current;
    if (!el) return undefined;
    const ro = new ResizeObserver(() => setRoom(el.clientWidth));
    ro.observe(el);
    return () => ro.disconnect();
  });
  const home = useRef(dialog.url || "");
  // A local server address (a WSL PHP site whose VM stopped): the server is woken before the page loads, instead of
  // "localhost refused to connect" until a task touched it again.
  const [frameUrl, setFrameUrl] = useState("");
  useEffect(() => {
    if (!url || real) return;
    if (!LOCAL.test(url)) { setFrameUrl(url); return; }
    let alive = true;
    setFrameUrl("");
    // frame_url: the same site through the app's frame proxy (a site sending X-Frame-Options still shows here); on a
    // phone / through the tunnel, through the remote address (127.0.0.1 is the phone there)
    api.post("/api/servers/wake", { url }).then((r) => alive && setFrameUrl(r?.frame_url ? new URL(r.frame_url, location.href).href : url))
      .catch(() => alive && setFrameUrl(url));
    return () => { alive = false; };
  }, [url, nonce, real]);

  useEffect(() => {
    if (!dialog.path) return;
    let alive = true;
    const ask = `/fs/preview?path=${encodeURIComponent(dialog.path)}`;
    api.get(dialog.base ? dialog.base + ask : useStore.getState().fileApi(ask))
      // on a phone / through the tunnel the page comes back as /pv/... on this same address
      .then((r) => { if (alive) { const u = new URL(r.url, location.href).href; home.current = u; setUrl(u); setAddress(u); if (r.template) { const st = useStore.getState(); st.notify(st.t("pv_template_note"), "info"); } } })
      .catch((e) => alive && setError(e.message));
    return () => { alive = false; };
  }, [dialog.path]);

  // the page's own address, as the user knows it: a frame-proxy port is shown as the site's own address
  const shown = (raw) => {
    const from = originOf(frameUrl), to = originOf(url);
    return from && to && from !== to && raw.startsWith(from) ? to + raw.slice(from.length) : raw;
  };
  useEffect(() => {
    const on = (e) => {
      const d = e.data;
      if (!frame.current || e.source !== frame.current.contentWindow || !d || d.aiiq !== 1) return;
      if (d.t === "nav") {
        setBridge(true);
        if (d.start) setLogs([]); // a new document: its own console, as in a browser's devtools
        if (d.title != null) setPageTitle(d.title);
        if (d.url && !editing) setAddress(shown(d.url));
        if (d.load) setLoading(false);
      } else if (d.t === "restart") { // the page of a closed server (frame_proxy.py): the chat's project is started again
        const sid = useStore.getState().sessionId;
        if (!sid) return;
        api.post(`/api/sessions/${sid}/factory/start`).then((r) => open(r.url))
          .catch((x) => { useStore.getState().notify(t("env_server_start_failed"), "error", x.message); frame.current?.contentWindow?.postMessage({ aiiq: 1, cmd: "failed" }, "*"); });
      } else if (d.t === "log") {
        setLogs((l) => [...l.slice(-199), { level: d.level === "warn" ? "warn" : "error", text: String(d.text || ""), at: Date.now() }]);
      }
    };
    addEventListener("message", on);
    return () => removeEventListener("message", on);
  }, [frameUrl, url, editing]);
  useEffect(() => {
    const k = (e) => {
      if (e.defaultPrevented) return;
      if (e.key === "Escape") { if (!docked) close(); }
      else if (e.altKey && e.key === "ArrowLeft") send("back");
      else if (e.altKey && e.key === "ArrowRight") send("forward");
    };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, []);

  const send = (cmd) => { if (live.current) return live.current.send({ t: cmd }); try { frame.current?.contentWindow?.postMessage({ aiiq: 1, cmd }, "*"); } catch { /* closed */ } };
  const open = (next) => {
    setError(""); setLoading(true); setLogs([]); setPageTitle(""); setBridge(false);
    const wants = real || !LOCAL.test(next); // once in the real browser, it stays there
    setUrl(next); setAddress(next);
    if (wants && live.current) return live.current.send({ t: "go", url: next });
    setReal(wants); setNonce((n) => n + 1);
  };
  const go = (e) => {
    e.preventDefault();
    let next = address.trim();
    if (!next) return;
    if (!/^https?:\/\//i.test(next) && !/\s/.test(next) && /[.:]/.test(next)) next = /^(localhost|127\.|\[::1\])/.test(next) ? `http://${next}` : `https://${next}`; // words are searched for
    setEditing(false);
    e.target.querySelector("input")?.blur();
    open(next);
  };
  const reload = () => {
    setLoading(true); setLogs([]);
    if (bridge || real) send("reload"); // the page the user is on now, not the first one
    else setNonce((n) => n + 1);
  };
  const dims = SIZES.find((s) => s[0] === size)[2];
  let fit = 1;
  const [w, h] = dims ? (turned ? [dims[1], dims[0]] : dims) : [null, null];
  const link = (real ? address : frameUrl || url) || "";
  const host = (() => { try { return new URL(address || url).host; } catch { return url; } })();
  const title = pageTitle || (dialog.path ? nameOf(dialog.path) : host);
  const onPage = (p) => { setNav(p); if (p.title) setPageTitle(p.title); if (p.loading === true) setLogs([]); if (p.loading !== undefined) setLoading(p.loading); if (p.url && p.url !== "about:blank" && !document.activeElement?.matches?.("[data-address]")) { setAddress(p.url); } };
  const canBack = real ? nav.back : bridge, canForward = real ? nav.forward : bridge;
  const errors = logs.filter((l) => l.level === "error").length, warns = logs.length - errors;
  const navBtn = "rounded-lg p-1.5 text-muted hover:bg-hover disabled:opacity-35 disabled:hover:bg-transparent";

  const Outer = docked ? DockedFrame : ModalFrame;
  return (
    <Outer label={t("browser")} close={close}>
        <div className="flex items-center gap-1 border-b border-line px-2 py-2 sm:gap-1.5 sm:px-3">
          {!docked && <span className="hidden h-8 w-8 shrink-0 place-items-center rounded-xl bg-[#e34f26] text-white sm:grid"><Globe size={16} /></span>}
          <div className={`hidden min-w-0 max-w-[180px] ${docked ? "" : "lg:block"}`}>
            <div className="truncate text-[13px] font-semibold" title={title}>{title}</div>
            <div className="text-[11px] text-subtle">{t("browser")}</div>
          </div>
          <button onClick={() => send("back")} disabled={!canBack} title={`${t("browser_back")} (Alt+←)`} aria-label={t("browser_back")} className={navBtn}><ArrowLeft size={15} /></button>
          <button onClick={() => send("forward")} disabled={!canForward} title={`${t("browser_forward")} (Alt+→)`} aria-label={t("browser_forward")} className={`hidden sm:block ${navBtn}`}><ArrowRight size={15} /></button>
          <button onClick={reload} title={t("reload")} aria-label={t("reload")} className={navBtn}><RotateCw size={15} className={loading ? "animate-spin" : ""} /></button>
          <button onClick={() => open(home.current)} disabled={!home.current} title={t("browser_home")} aria-label={t("browser_home")} className={`hidden sm:block ${navBtn}`}><Home size={15} /></button>
          <form onSubmit={go} className="min-w-0 flex-1">
            <input value={address} onChange={(e) => setAddress(e.target.value)} onFocus={(e) => { setEditing(true); e.target.select(); }}
              onBlur={() => setEditing(false)} spellCheck={false} data-address autoFocus={!dialog.url && !dialog.path} aria-label={t("address")} inputMode="url" enterKeyHint="go"
              className="w-full min-w-0 rounded-xl border border-line bg-bg px-3 py-1.5 font-mono text-xs outline-none focus:border-accent" />
          </form>
          <div className="hidden items-center rounded-xl border border-line p-0.5 md:flex">
            {SIZES.map(([k, Icon]) => (
              <button key={k} onClick={() => { setSize(k); if (k === "desktop") setTurned(false); }} title={t(`view_${k}`)} aria-label={t(`view_${k}`)} aria-pressed={size === k}
                className={`rounded-lg p-1.5 ${size === k ? "bg-hover text-fg" : "text-subtle hover:text-fg"}`}><Icon size={14} /></button>
            ))}
            {size !== "desktop" && (
              <button onClick={() => setTurned(!turned)} title={t("browser_rotate")} aria-label={t("browser_rotate")} aria-pressed={turned}
                className={`rounded-lg p-1.5 ${turned ? "bg-hover text-fg" : "text-subtle hover:text-fg"}`}><RotateCcwSquare size={14} /></button>
            )}
          </div>
          <select value={zoom} onChange={(e) => setZoom(Number(e.target.value))} title={t("browser_zoom")} aria-label={t("browser_zoom")}
            className="hidden rounded-lg border border-line bg-bg px-1 py-1 text-xs text-muted outline-none focus:border-accent lg:block">
            {ZOOMS.map((z) => <option key={z} value={z}>{formatPercent(z)}</option>)}
          </select>
          <button onClick={() => setShowLogs(!showLogs)} title={t("browser_console")} aria-label={t("browser_console")} aria-pressed={showLogs}
            className={`relative flex items-center gap-1 rounded-lg p-1.5 text-xs hover:bg-hover ${showLogs ? "bg-hover text-fg" : "text-muted"}`}>
            <SquareTerminal size={15} />
            {errors > 0 && <span className="rounded-full bg-danger px-1.5 text-[10px] font-semibold leading-4 text-white">{errors}</span>}
            {!errors && warns > 0 && <span className="rounded-full bg-warn px-1.5 text-[10px] font-semibold leading-4 text-white">{warns}</span>}
          </button>
          <button onClick={() => { const now = LOCAL.test(address) || /^https?:/i.test(address) ? address : url; setUrl(now); setReal(!real); setLoading(true); setLogs([]); setBridge(false); setNonce((n) => n + 1); }} title={t(real ? "lb_to_frame" : "lb_to_real")} aria-label={t("lb_real")} aria-pressed={real}
            className={`rounded-lg p-1.5 hover:bg-hover ${real ? "bg-accent-soft text-accent" : "text-muted"}`}><AppWindow size={15} /></button>
          <a href={/^https?:\/\//i.test(link) ? link : undefined} target="_blank" rel="noreferrer" title={t("open_new_tab")} aria-label={t("open_new_tab")} className="hidden rounded-lg p-1.5 text-muted hover:bg-hover sm:block"><ExternalLink size={15} /></a>
          {dialog.path && <RevealButton path={dialog.path} base={dialog.base} size={15} className="hidden rounded-lg p-1.5 text-muted hover:bg-hover sm:block" />}
          {!docked && <button onClick={close} title={t("close")} aria-label={t("close")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><X size={18} /></button>}
        </div>
        {real && tabs.length > 0 && <LiveTabs tabs={tabs} onSend={(m) => live.current?.send(m)} />}
        <div ref={stage} className="relative min-h-0 flex-1 overflow-auto bg-panel">
          {real ? <LiveBrowser key="live" ref={live} url={url} dims={w ? [w, h] : null} zoom={zoom} onPage={onPage} onTabs={setTabs} onLog={(m) => setLogs((l) => [...l.slice(-199), { level: m.level, text: m.text, at: Date.now() }])} /> : error ? (
            <div className="grid h-full place-items-center p-6 text-center text-[13px] text-muted">
              <div><AlertTriangle size={22} className="mx-auto mb-2 text-warn" />{t("preview_failed")}<div className="mt-1 font-mono text-xs text-subtle">{error}</div></div>
            </div>
          ) : frameUrl ? (
            <>
              <div className={w ? "flex min-h-full items-start justify-center p-4" : "h-full"}>
                <iframe key={`${nonce}|${frameUrl}`} ref={frame} src={frameUrl} title={title} onLoad={() => setLoading(false)}
                  sandbox="allow-scripts allow-same-origin allow-forms allow-modals allow-popups allow-downloads"
                  className={`block border-0 bg-white ${w ? "shrink-0 rounded-2xl shadow-xl ring-1 ring-line" : "h-full w-full"}`}
                  style={{ ...(w ? { width: w, height: h, maxWidth: "none" } : {}), ...((fit = w && room ? Math.min(1, (room - 32) / (w * zoom / 100)) : 1) * zoom !== 100 ? { zoom: fit * zoom / 100 } : {}) }} />
              </div>
              {loading && <div className="pointer-events-none absolute inset-x-0 top-0 h-0.5 overflow-hidden"><div className="h-full w-1/3 animate-pulse bg-accent" /></div>}
            </>
          ) : (
            <div className="grid h-full place-items-center"><Loader2 size={20} className="animate-spin text-accent" /></div>
          )}
        </div>
        {showLogs && (
          <div className="flex max-h-[38%] min-h-[120px] flex-col border-t border-line bg-bg">
            <div className="flex items-center gap-2 border-b border-line px-3 py-1.5 text-xs">
              <span className="font-semibold">{t("browser_console")}</span>
              <span className="text-danger">{errors} {t("browser_errors")}</span>
              <span className="text-warn">{warns} {t("browser_warnings")}</span>
              <span className="flex-1" />
              <button onClick={() => setLogs([])} className="rounded-md px-2 py-0.5 text-muted hover:bg-hover hover:text-fg">{t("browser_console_clear")}</button>
              <button onClick={() => setShowLogs(false)} aria-label={t("close")} className="rounded-md p-0.5 text-muted hover:bg-hover"><X size={14} /></button>
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto font-mono text-[11.5px]">
              {logs.length === 0 ? (
                <div className="px-3 py-3 font-sans text-xs text-subtle">{bridge || real ? t("browser_console_empty") : t("browser_console_off")}</div>
              ) : logs.map((l, i) => (
                <div key={i} className={`flex gap-2 border-b border-line/50 px-3 py-1 ${l.level === "error" ? "bg-danger/5 text-danger" : "bg-warn/5 text-warn"}`}>
                  {l.level === "error" ? <AlertCircle size={13} className="mt-0.5 shrink-0" /> : <AlertTriangle size={13} className="mt-0.5 shrink-0" />}
                  <span className="min-w-0 whitespace-pre-wrap break-words">{l.text}</span>
                </div>
              ))}
            </div>
          </div>
        )}
    </Outer>
  );
}

function ModalFrame({ label, close, children }) {
  return (
    <div role="dialog" aria-modal="true" aria-label={label} className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-0 backdrop-blur-[2px] sm:p-5"
      onMouseDown={(e) => e.target === e.currentTarget && close()}>
      <div className="fade-in flex h-full w-full max-w-6xl flex-col overflow-hidden border border-line bg-elev shadow-2xl sm:h-[92vh] sm:rounded-3xl">{children}</div>
    </div>
  );
}

function DockedFrame({ label, children }) {
  return <div aria-label={label} className="flex min-h-0 flex-1 flex-col overflow-hidden bg-elev">{children}</div>;
}
