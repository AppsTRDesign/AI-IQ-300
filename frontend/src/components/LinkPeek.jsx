import { useEffect, useRef, useState } from "react";
import { Copy, ExternalLink, Globe } from "lucide-react";
import { useT } from "../lib/store";
import { copyNote } from "./ui";

// Links everywhere in the chat: the site's own icon before the address, and a small card (site, copy, open) under the pointer.
export const hostOf = (url) => { try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return ""; } };
// own: a link the user wrote may ask that site for its icon. A link a model wrote only shows an icon that is stored
// already: an address in an answer must not make this computer call a site by itself.
export const iconUrl = (host, own) => `/api/mcp-icon?domain=${encodeURIComponent(host)}&link=${own ? "own" : "seen"}`;
// "https://www.site.com/docs/" -> "site.com/docs"
export const shortUrl = (url) => { let s = url; try { s = decodeURI(url); } catch { /* shown as it is */ } return s.replace(/^https?:\/\/(www\.)?/i, "").replace(/\/$/, ""); };

export function SiteIcon({ host, own, size = 14, className = "" }) {
  const [ok, setOk] = useState(false);
  return (
    <span className={`site-ico relative inline-grid shrink-0 place-items-center ${className}`} style={{ width: size, height: size }}>
      {!ok && <Globe size={size - 1} />}
      {host && <img src={iconUrl(host, own)} alt="" loading="lazy" onLoad={() => setOk(true)} className={`absolute inset-0 h-full w-full rounded-[3px] object-contain ${ok ? "" : "opacity-0"}`} />}
    </span>
  );
}

export default function LinkPeek() {
  const t = useT();
  const [at, setAt] = useState(null); // { url, x, y, own }
  const timer = useRef(0);
  useEffect(() => {
    const later = (fn, ms) => { clearTimeout(timer.current); timer.current = setTimeout(fn, ms); };
    const over = (e) => {
      if (e.pointerType === "touch") return;
      if (e.target.closest?.("[data-link-peek]")) return clearTimeout(timer.current);
      const a = e.target.closest?.("[data-url]");
      if (!a) return later(() => setAt(null), 180);
      const r = [...a.getClientRects()].find((q) => e.clientY >= q.top - 1 && e.clientY <= q.bottom + 1) || a.getBoundingClientRect();
      later(() => setAt({ url: a.dataset.url, own: a.dataset.own === "1", x: Math.max(8, Math.min(r.left, innerWidth - 308)), y: r.bottom + 6 + 48 > innerHeight ? r.top - 50 : r.bottom + 6 }), 220);
    };
    const gone = () => { clearTimeout(timer.current); setAt(null); };
    addEventListener("pointerover", over);
    addEventListener("scroll", gone, true);
    addEventListener("keydown", gone);
    return () => { clearTimeout(timer.current); removeEventListener("pointerover", over); removeEventListener("scroll", gone, true); removeEventListener("keydown", gone); };
  }, []);
  if (!at) return null;
  const host = hostOf(at.url);
  return (
    <div data-link-peek style={{ left: at.x, top: at.y }} className="fade-in fixed z-[70] flex h-11 w-[300px] items-center gap-2 rounded-xl border border-line bg-elev pe-1.5 ps-3 shadow-xl shadow-black/15">
      <SiteIcon key={host} host={host} own={at.own} size={16} className="text-subtle" />
      <span className="min-w-0 flex-1 truncate text-[12.5px] text-muted">{host}</span>
      <button onClick={() => { copyNote(at.url); setAt(null); }} title={t("link_copy")} aria-label={t("link_copy")} className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg"><Copy size={14} /></button>
      <a href={at.url} target="_blank" rel="noreferrer" onClick={() => setAt(null)} className="flex h-8 items-center gap-1.5 rounded-lg px-2.5 text-[12.5px] font-medium hover:bg-hover">{t("open")}<ExternalLink size={13} /></a>
    </div>
  );
}
