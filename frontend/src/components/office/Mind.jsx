import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Brain } from "lucide-react";
import { api } from "../../lib/api";
import { useT } from "../../lib/store";
import ThinkText from "../ThinkText";
import { Elapsed } from "./bits";

// What a person is thinking right now, as it is thought (backend office.minds). Asked for only while somebody looks at it.

export function useMinds(url, on, every = 500) {
  const [minds, setMinds] = useState({});
  useEffect(() => {
    if (!on || !url) { setMinds({}); return undefined; }
    let gone = false, wait;
    const ask = async () => {
      if (!document.hidden) { try { const r = await api.get(url); if (!gone) setMinds(r.minds || {}); } catch { /* the next one tries again */ } }
      if (!gone) wait = setTimeout(ask, every);
    };
    ask();
    return () => { gone = true; clearTimeout(wait); };
  }, [url, on, every]);
  return minds;
}

const still = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
// the text comes in pieces twice a second; it is written out evenly in between
function useFlow(mind) {
  const [behind, setBehind] = useState(0), seen = useRef({ n: 0, at: 0 });
  const n = mind?.n || 0, at = mind?.at || 0;
  useLayoutEffect(() => {
    const was = seen.current, fresh = was.at === at && was.n ? Math.max(0, n - was.n) : 0;
    seen.current = { n, at };
    if (!fresh || still()) { setBehind(0); return undefined; }
    setBehind(fresh);
    const step = Math.max(1, Math.ceil(fresh / 6)), id = setInterval(() => setBehind((b) => { if (b <= step) clearInterval(id); return Math.max(0, b - step); }), 80);
    return () => clearInterval(id);
  }, [n, at]);
  const text = mind?.text || "";
  return behind ? text.slice(0, Math.max(0, text.length - behind)) : text;
}

export function MindBox({ mind, tall, now = true }) { // now: it is still thinking; else the thought that led to what it does
  const t = useT(), text = useFlow(mind), box = useRef(null), stick = useRef(true);
  useLayoutEffect(() => { const el = box.current; if (el && stick.current) el.scrollTop = el.scrollHeight; }, [text]);
  if (!mind?.text) return null;
  return (
    <div className="fade-in overflow-hidden rounded-xl border border-accent/30 bg-accent-soft/40">
      <div className="flex items-center gap-1.5 px-2.5 pb-0.5 pt-1.5 text-[11px] font-medium text-accent"><Brain size={12} />{t(now ? "ofc_mind_now" : "ofc_step_mind")}{now && <span className="ms-auto tabular-nums text-subtle"><Elapsed from={mind.at} /></span>}</div>
      <div ref={box} onScroll={() => { const el = box.current; stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40; }} className={`${tall ? "max-h-80" : "max-h-56"} think-live note-md ofc-think overflow-y-auto overscroll-contain px-3 pb-2 pt-1 [overflow-wrap:anywhere]`} dir="auto"><ThinkText text={text} live={now} /></div>
    </div>
  );
}

