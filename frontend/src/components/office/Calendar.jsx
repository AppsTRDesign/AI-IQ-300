import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { CalendarDays, ChevronLeft, ChevronRight, Repeat, X } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { inputCls } from "../ui";
import { clockAt } from "./bits";

// The office's calendar: a month of days, a week of hours, and the small month a date is chosen from. An entry is
// {id, at, end, state, title, n, task | plan}; what it is about is shown by the day's list beside the calendar (Board.jsx).

export const TONES = { plan: "#8a63d2", todo: "#7b8496", run: "var(--ok)", you: "var(--warn)", done: "var(--accent)" };
const lang = () => document.documentElement.lang || undefined;
export const dayOf = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
export const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
export const keyOfDay = (d) => `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
export const keyAt = (sec) => keyOfDay(new Date(sec * 1000));
export const isPast = (d) => +d < +dayOf(new Date()); // over: what was done there can be read, nothing new goes there
export const weekStart = (d) => addDays(d, -((d.getDay() + 6) % 7)); // Monday first, as in the app's other date choices
export const monthDays = (d) => { // every week the month touches
  const first = weekStart(new Date(d.getFullYear(), d.getMonth(), 1)), last = new Date(d.getFullYear(), d.getMonth() + 1, 0), weeks = Math.ceil((Math.round((last - first) / 864e5) + 1) / 7);
  return Array.from({ length: weeks * 7 }, (_, i) => addDays(first, i));
};
const tint = (c, n) => `color-mix(in srgb, ${c} ${n}%, transparent)`;
const cap = (s) => s.charAt(0).toLocaleUpperCase(lang()) + s.slice(1);
export const dateText = (d, o = { weekday: "long", day: "numeric", month: "long" }) => cap(d.toLocaleDateString(lang(), o));

function useSize(ref) {
  const [size, setSize] = useState([0, 0]);
  useLayoutEffect(() => { const o = new ResizeObserver(([e]) => setSize([Math.round(e.contentRect.width), Math.round(e.contentRect.height)])); o.observe(ref.current); return () => o.disconnect(); }, [ref]);
  return size;
}
function useMinute() { const [now, set] = useState(() => new Date()); useEffect(() => { const i = setInterval(() => set(new Date()), 30000); return () => clearInterval(i); }, []); return now; }

const movable = (e) => e.task && !["run", "you"].includes(e.state) && e.task.state !== "queued" && e.state !== "done";
function drags(e) { return movable(e) ? { draggable: true, onDragStart: (ev) => { ev.dataTransfer.setData("text/plain", e.task.id); ev.dataTransfer.effectAllowed = "move"; } } : {}; }

function Chip({ e, on, onPick, narrow }) {
  const live = e.state === "run", c = TONES[e.state];
  return (
    <button type="button" {...drags(e)} onDoubleClick={(ev) => ev.stopPropagation()} onClick={(ev) => { ev.stopPropagation(); onPick(e); }} title={`${clockAt(e.at)}  ${e.title}`} style={{ background: tint(c, on ? 30 : 13), color: `color-mix(in srgb, ${c} 45%, var(--fg))` }}
      className={`flex h-[21px] w-full min-w-0 items-center gap-1.5 rounded-md px-1.5 text-start text-[11.5px] leading-none transition hover:brightness-95 dark:hover:brightness-125 ${movable(e) ? "cursor-grab active:cursor-grabbing" : ""}`}>
      {e.plan ? <Repeat size={10} className="shrink-0" style={{ color: c }} /> : <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${live ? "animate-pulse motion-reduce:animate-none" : ""}`} style={{ background: c }} />}
      {!narrow && <span className="shrink-0 tabular-nums opacity-70">{clockAt(e.at)}</span>}<span className="min-w-0 truncate font-medium" dir="auto">{e.title}</span>
    </button>
  );
}

function useDrop(onMove) {
  const [over, setOver] = useState("");
  return [over, (day, key) => ({
    onDragOver: (e) => { if (!isPast(day) && e.dataTransfer.types.includes("text/plain")) { e.preventDefault(); setOver(key); } },
    onDragLeave: (e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOver(""); },
    onDrop: (e) => { e.preventDefault(); setOver(""); if (!isPast(day)) onMove(e.dataTransfer.getData("text/plain"), day); },
  })];
}

// a full day shows what runs or waits first, then the newest, in the order of the day
const RANK = { run: 0, todo: 1, plan: 1, you: 2, done: 3 };
const first = (list, n) => (list.length <= n ? list : [...list].sort((a, b) => RANK[a.state] - RANK[b.state] || b.at - a.at).slice(0, n).sort((a, b) => a.at - b.at));

export function Month({ date, day, byDay, picked, onDay, onPick, onMove, onAdd }) {
  const t = useT(), box = useRef(null), [w, h] = useSize(box), days = useMemo(() => monthDays(date), [date]), weeks = days.length / 7, today = keyOfDay(useMinute());
  const small = w > 0 && w < 620, fit = Math.max(1, Math.floor((h / weeks - 34) / 24)), [over, drop] = useDrop(onMove), chosen = keyOfDay(day);
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-2xl border border-line bg-elev">
      <div className="grid shrink-0 grid-cols-7 border-b border-line bg-hover/40">{days.slice(0, 7).map((d) => <div key={+d} className="truncate px-2 py-2 text-center text-[11px] font-medium text-subtle">{d.toLocaleDateString(lang(), { weekday: small ? "narrow" : "short" })}</div>)}</div>
      <div ref={box} role="grid" className="grid min-h-0 flex-1 grid-cols-7" style={{ gridTemplateRows: `repeat(${weeks}, minmax(${small ? 50 : 74}px, 1fr))` }}>
        {days.map((d, i) => {
          const k = keyOfDay(d), list = byDay.get(k) || [], other = d.getMonth() !== date.getMonth(), room = list.length > fit ? Math.max(0, fit - 1) : fit, past = isPast(d), shut = past && !list.length;
          return (
            <div key={k} role="gridcell" tabIndex={0} aria-disabled={shut} aria-selected={k === chosen} aria-label={`${dateText(d)} · ${t("ofc_cal_count", { n: list.length })}`} onClick={() => { if (!shut) onDay(d); }} onDoubleClick={() => { if (!past) onAdd(d); }} onKeyDown={(e) => { const go = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 7, ArrowUp: -7 }[e.key]; if (e.target !== e.currentTarget) return; if (e.key === "Enter") { if (!shut) onDay(d); } else if (go) { e.preventDefault(); e.currentTarget.parentElement.children[i + go]?.focus(); } }} {...drop(d, k)}
              className={`relative min-w-0 ${shut ? "cursor-default" : "cursor-pointer"} overflow-hidden border-line p-1 outline-none transition focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent ${i % 7 ? "border-s" : ""} ${i >= 7 ? "border-t" : ""} ${k === chosen ? "bg-accent-soft/45" : over === k ? "bg-accent-soft/70" : shut ? "bg-hover/45" : other ? "bg-hover/30 hover:bg-hover/60" : "hover:bg-hover/50"}`}>
              <div className="flex h-6 items-center justify-center @4xl:justify-start"><span className={`grid h-6 min-w-6 place-items-center rounded-full px-1 text-[12px] tabular-nums ${k === today ? "bg-accent font-semibold text-accent-fg" : k === chosen ? "font-semibold text-accent" : other || past ? "text-subtle/70" : "font-medium"}`}>{d.getDate()}</span></div>
              {small ? <div className="mt-1 flex justify-center gap-0.5">{list.slice(0, 4).map((e) => <span key={e.id} className="h-1.5 w-1.5 rounded-full" style={{ background: TONES[e.state] }} />)}</div>
                : <div className="mt-0.5 space-y-[3px]">{first(list, room).map((e) => <Chip key={e.id} e={e} narrow={w < 900} on={picked === e.id} onPick={(x) => { onDay(d); onPick(x); }} />)}{list.length > room && <span className="block px-1.5 text-[11px] font-medium leading-[18px] text-muted">{t("ofc_cal_more", { n: list.length - room })}</span>}</div>}
            </div>);
        })}
      </div>
    </div>
  );
}

const HOUR = 46;
function beside(list) { // work at the same hours stands side by side
  const out = [], ends = [];
  let group = [], until = 0;
  const close = () => { // more than two at once would be slivers: the rest becomes one "+n" beside the first
    const many = ends.length > 2, more = many ? group.filter((x) => x.col > 0) : [];
    group.forEach((x) => { x.cols = many ? 0 : ends.length; // 0: all but the strip of the "+n"
    });
    if (many) { for (const x of more) out.splice(out.indexOf(x), 1); out.push({ more: more.length, id: `m${more[0].e.id}`, e: more[0].e, from: Math.min(...more.map((x) => x.from)), to: Math.max(...more.map((x) => x.to)), col: 1, cols: 0 }); }
    group = []; ends.length = 0; };
  for (const e of list) {
    const d = new Date(e.at * 1000), from = d.getHours() + d.getMinutes() / 60, to = Math.min(24, from + Math.max(0.52, ((e.end || e.at) - e.at) / 3600));
    if (from >= until) close();
    let col = ends.findIndex((x) => x <= from); if (col < 0) col = ends.length;
    ends[col] = to; until = Math.max(group.length ? until : 0, to);
    const x = { e, from, to, col, cols: 1 }; group.push(x); out.push(x);
  }
  close();
  return out;
}

export function Week({ date, day, byDay, picked, onDay, onPick, onMove, onAdd }) {
  const t = useT(), box = useRef(null), now = useMinute(), today = keyOfDay(now), first = weekStart(date), days = Array.from({ length: 7 }, (_, i) => addDays(first, i)), chosen = keyOfDay(day), [over, drop] = useDrop(onMove);
  useEffect(() => { box.current.scrollTop = Math.max(0, (new Date().getHours() - 2) * HOUR); }, []);
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-2xl border border-line bg-elev">
      <div ref={box} className="min-h-0 flex-1 overflow-auto">
        <div className="min-w-[640px]">
          <div className="sticky top-0 z-20 grid grid-cols-[48px_repeat(7,minmax(0,1fr))] border-b border-line bg-elev">
            <span />{days.map((d) => { const k = keyOfDay(d), shut = isPast(d) && !byDay.get(k)?.length; return (
              <button key={k} type="button" disabled={shut} aria-pressed={k === chosen} onClick={() => onDay(d)} className={`flex flex-col items-center gap-0.5 border-s border-line py-2 transition enabled:hover:bg-hover disabled:text-subtle/70 ${k === chosen ? "bg-accent-soft/45" : ""}`}>
                <span className="text-[11px] text-subtle">{d.toLocaleDateString(lang(), { weekday: "short" })}</span><span className={`grid h-7 min-w-7 place-items-center rounded-full text-[14px] tabular-nums ${k === today ? "bg-accent font-semibold text-accent-fg" : "font-medium"}`}>{d.getDate()}</span>
              </button>); })}
          </div>
          <div className="relative grid grid-cols-[48px_repeat(7,minmax(0,1fr))]" style={{ height: 24 * HOUR }}>
            <div className="relative">{Array.from({ length: 23 }, (_, i) => <span key={i} className="absolute end-1.5 -translate-y-1/2 text-[10.5px] tabular-nums text-subtle" style={{ top: (i + 1) * HOUR }}>{String(i + 1).padStart(2, "0")}:00</span>)}</div>
            {days.map((d) => { const k = keyOfDay(d), past = isPast(d), shut = past && !byDay.get(k)?.length; return (
              <div key={k} onClick={(e) => { if (shut) return; onDay(d); if (!past && e.detail === 2) onAdd(d, Math.floor((e.clientY - e.currentTarget.getBoundingClientRect().top) / HOUR)); }} {...drop(d, k)} className={`relative border-s border-line ${over === k ? "bg-accent-soft/70" : k === chosen ? "bg-accent-soft/25" : past ? "bg-hover/45" : ""}`}
                style={{ backgroundImage: `repeating-linear-gradient(to bottom, transparent 0, transparent ${HOUR - 1}px, var(--line) ${HOUR - 1}px, var(--line) ${HOUR}px)` }}>
                {beside(byDay.get(k) || []).map(({ e, from, to, col, cols, more, id }) => { const c = TONES[e.state], tall = (to - from) * HOUR; return more ? (
                  <button key={id} type="button" onClick={(ev) => { ev.stopPropagation(); onDay(d); }} title={t("ofc_cal_more", { n: more })} style={{ top: from * HOUR + 1, height: tall - 2, insetInlineEnd: 2, width: 28 }} className="absolute z-[1] rounded-md bg-active text-[11.5px] font-semibold text-muted hover:text-fg">+{more}</button>) : (
                  <button key={e.id} type="button" {...drags(e)} onClick={(ev) => { ev.stopPropagation(); onDay(d); onPick(e); }} title={`${clockAt(e.at)}  ${e.title}`}
                    style={{ top: from * HOUR + 1, height: tall - 2, insetInlineStart: cols ? `calc(${(col / cols) * 100}% + 2px)` : 2, width: cols ? `calc(${100 / cols}% - 4px)` : "calc(100% - 34px)", background: `color-mix(in srgb, ${c} ${picked === e.id ? 34 : 17}%, var(--elev))`, borderInlineStartColor: c, color: `color-mix(in srgb, ${c} 40%, var(--fg))` }}
                    className="absolute z-[1] overflow-hidden rounded-md border-s-[3px] px-1.5 py-0.5 text-start text-[11px] leading-[1.35] transition hover:z-10 hover:shadow-md">
                    <span className="block truncate font-medium" dir="auto">{e.title}</span>{tall > 34 && <span className="block truncate tabular-nums opacity-75">{clockAt(e.at)}{e.n > 1 ? ` · ${t("ofc_cal_times", { n: e.n })}` : ""}</span>}
                  </button>); })}
                {k === today && <span className="pointer-events-none absolute inset-x-0 z-10 h-0.5 bg-danger" style={{ top: (now.getHours() + now.getMinutes() / 60) * HOUR }}><span className="absolute -top-[3px] start-0 h-2 w-2 rounded-full bg-danger" /></span>}
              </div>); })}
          </div>
        </div>
      </div>
    </div>
  );
}

// Choosing a date and an hour. value: seconds, 0 for "nothing chosen"
export function DateField({ value, onChange }) {
  const t = useT(), at = value ? new Date(value * 1000) : null, [open, setOpen] = useState(false), [month, setMonth] = useState(() => at || new Date()), today = keyOfDay(new Date());
  useStore((s) => s.prefs.lang);
  const set = (d, time) => { const [h, m] = time.split(":").map(Number), x = new Date(d.getFullYear(), d.getMonth(), d.getDate(), h || 0, m || 0); onChange(x.getTime() / 1000); };
  const time = at ? `${String(at.getHours()).padStart(2, "0")}:${String(at.getMinutes()).padStart(2, "0")}` : "";
  const pick = (d) => { const now = new Date(), next = `${String(Math.min(23, now.getHours() + 1)).padStart(2, "0")}:00`; set(d, time || (keyOfDay(d) === today ? next : "09:00")); setOpen(false); };
  return (
    <div>
      <div className="flex gap-2">
        <button type="button" aria-expanded={open} onClick={() => { setMonth(at || new Date()); setOpen(!open); }} className={`flex min-w-0 flex-1 items-center gap-2.5 rounded-xl border px-3 py-2 text-start text-[13px] transition ${open ? "border-accent" : "border-line hover:border-accent/60"}`}>
          <CalendarDays size={16} className="shrink-0 text-accent" /><span className="min-w-0 flex-1 truncate">{at ? dateText(at, { weekday: "long", day: "numeric", month: "long", year: "numeric" }) : `${t("ofc_cal_today")}, ${dateText(new Date(), { day: "numeric", month: "long" })}`}</span>
          {at && <span role="button" tabIndex={0} aria-label={t("remove")} title={t("remove")} onKeyDown={(e) => { if (e.key === "Enter") { e.stopPropagation(); onChange(0); } }} onClick={(e) => { e.stopPropagation(); onChange(0); }} className="rounded-full p-0.5 text-subtle hover:bg-hover hover:text-fg"><X size={13} /></span>}
        </button>
        <input type="time" aria-label={t("ofc_date")} value={time} onChange={(e) => e.target.value && set(at || new Date(), e.target.value)} className={`${inputCls} !w-[118px] shrink-0 tabular-nums`} />
      </div>
      {open && (
        <div className="fade-in mt-2 rounded-2xl border border-line p-3">
          <div className="mb-2 flex items-center gap-1"><span className="flex-1 ps-1 text-[13px] font-semibold">{dateText(month, { month: "long", year: "numeric" })}</span>
            {[[-1, ChevronLeft, "ofc_cal_prev"], [1, ChevronRight, "ofc_cal_next"]].map(([n, I, k]) => <button key={k} type="button" title={t(k)} aria-label={t(k)} disabled={n < 0 && isPast(new Date(month.getFullYear(), month.getMonth(), 0))} onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + n, 1))} className="rounded-lg p-1.5 text-muted enabled:hover:bg-hover disabled:opacity-30"><I size={15} className="rtl:rotate-180" /></button>)}</div>
          <div className="grid grid-cols-7 gap-0.5 text-center">
            {monthDays(month).slice(0, 7).map((d) => <span key={+d} className="pb-1 text-[10.5px] text-subtle">{d.toLocaleDateString(lang(), { weekday: "short" })}</span>)}
            {monthDays(month).map((d) => { const k = keyOfDay(d), on = at && k === keyOfDay(at); return <button key={k} type="button" aria-pressed={Boolean(on)} aria-label={dateText(d)} disabled={isPast(d)} onClick={() => pick(d)} className={`mx-auto grid h-8 w-full max-w-12 place-items-center rounded-lg text-[12.5px] tabular-nums transition ${isPast(d) ? "cursor-not-allowed text-subtle/40" : on ? "bg-accent font-semibold text-accent-fg" : k === today ? "font-semibold text-accent ring-1 ring-inset ring-accent/50 hover:bg-hover" : d.getMonth() !== month.getMonth() ? "text-subtle/60 hover:bg-hover" : "hover:bg-hover"}`}>{d.getDate()}</button>; })}
          </div>
        </div>)}
    </div>
  );
}
