import { useEffect, useMemo, useRef, useState } from "react";
import { Building2, Check, ChevronDown, ChevronRight, CircleDashed, ExternalLink, History as Clock, Loader2, MessageSquare, Plug, Plus, Search, ShieldAlert, Square, Trash2, Workflow, X } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { floorsOf, keyOf, running } from "../../office/state";
import { Pager, usePaged } from "../Pager";
import { Modal } from "../ui";
import { Face, clockAt } from "./bits";

// The jobs of the office: what runs, waits or has just ended stands in the head and in the list under the title of the chat, and
// leaves it when its floor closes. Everything older is in the history, a window of its own, from where a job can be brought back.

const SEEN = "aiiq_ofc_seen", SIZE = 12;
const readSeen = () => { try { const x = JSON.parse(localStorage.getItem(SEEN)); if (x?.from) return x; } catch { /* the first look */ } const x = { from: Date.now() / 1000, ids: {} }; keep(x); return x; };
const keep = (x) => { try { localStorage.setItem(SEEN, JSON.stringify(x)); } catch { /* a private window forgets it */ } };
export const markSeen = (id, at) => { // the user has looked at how this job ended
  const x = readSeen();
  if ((x.ids[id] || 0) >= at) return;
  x.ids[id] = at; x.ids = Object.fromEntries(Object.entries(x.ids).sort((a, b) => b[1] - a[1]).slice(0, 200)); keep(x);
};

const LOOK = { // state: [mark, its colours, words]
  you: [ShieldAlert, "bg-warn/15 text-warn", "office_wait_approval"], run: [Loader2, "bg-accent-soft text-accent", "office_running"], queued: [CircleDashed, "bg-hover text-muted", "office_state_queued"],
  ok: [Check, "bg-ok/15 text-ok", "office_end_ok"], cancelled: [Square, "bg-hover text-muted", "office_end_cancelled"], budget: [Square, "bg-warn/15 text-warn", "office_end_budget"], error: [X, "bg-danger/12 text-danger", "office_end_error"],
  talk: [MessageSquare, "bg-hover text-muted", "ofc_jobs_talk"],
};
const TASK = { done: "ok", stopped: "cancelled", failed: "error", queued: "queued", running: "run" };
const FROM = { mcp: Plug, flow: Workflow };

const BACK = "aiiq_ofc_back", STAY = 1800; // what the user brought back stays as long as a job that has just ended
const readBack = () => { try { return Object.fromEntries(Object.entries(JSON.parse(localStorage.getItem(BACK)) || {}).filter(([, at]) => Date.now() / 1000 - at < STAY)); } catch { return {}; } };
export const bringBack = (id, on = true) => { const x = readBack(); if (on) x[id] = Date.now() / 1000; else delete x[id]; try { localStorage.setItem(BACK, JSON.stringify(x)); } catch { /* it opens all the same */ } };

export function jobsOf(office, sessions = [], projects = []) { // [what is in the office now, the history]
  const team = office.team, look = new Map((team?.people || []).map((p) => [p.id, p.look]));
  const open = floorsOf(office).filter((f) => f.kind !== "demo").map((f) => {
    const m = f.meta, asks = (m.approvals || []).length > 0, who = [...new Set(f.order.map((id) => keyOf(f.people[id])))];
    return { id: m.id, task: m.task || "", session: m.session, title: m.title, from: m.kind, flow: m.flow || "", flow_run: m.flow_run || "", at: m.ended || m.started, ended: m.ended || 0, state: running(f) ? (asks ? "you" : "run") : LOOK[m.status] ? m.status : "error", looks: who.map((k) => (k === "lead" ? team?.lead?.look : look.get(k))) };
  });
  const has = new Set(open.flatMap((j) => [j.task, j.session]).filter(Boolean));
  const past = Object.values(office.tasks).filter((x) => TASK[x.state] && !has.has(x.id) && !(x.session && has.has(x.session)) && (x.session || x.state === "queued"))
    .map((x) => ({ id: `task:${x.id}`, task: x.id, session: x.session, title: x.title || x.text, from: x.flow ? "flow" : "chat", at: x.ended || x.started || x.created, ended: x.ended || 0, state: TASK[x.state], looks: [team?.lead?.look, ...(x.did?.length ? x.did : x.who || []).map((k) => look.get(k))] }));
  past.forEach((j) => j.session && has.add(j.session));
  const names = new Map(projects.map((p) => [p.id, p.name])), back = readBack();
  const talks = sessions.filter((s) => !has.has(s.id)).map((s) => ({ id: `talk:${s.id}`, session: s.id, task: "", title: s.title, from: "chat", at: s.updated || s.created || 0, ended: 0, state: "talk", where: names.get(s.project_id) || "", looks: [] }));
  const old = [...past, ...talks].sort((a, b) => b.at - a.at), here = (j) => j.state === "queued" || back[j.id];
  return [[...open, ...old.filter(here).map((j) => (back[j.id] ? { ...j, back: true } : j))].sort((a, b) => b.at - a.at), old.filter((j) => j.state !== "queued")];
}
export const isAt = (j, at) => Boolean(at) && (j.id === at || at === `task:${j.task}` || at === `talk:${j.session}`);
const live = (j) => j.state === "run" || j.state === "you" || j.state === "queued";
const dayOf = (at, start) => (at >= start ? "side_today" : at >= start - 86400 ? "side_yesterday" : at >= start - 7 * 86400 ? "side_week" : at >= start - 30 * 86400 ? "side_month" : "side_older");
export const useJobs = () => { const floors = useStore((s) => s.office.floors), tasks = useStore((s) => s.office.tasks), team = useStore((s) => s.office.team), sessions = useStore((s) => s.sessions), projects = useStore((s) => s.projects), at = useStore((s) => s.officeFloor); return useMemo(() => jobsOf({ floors, tasks, team }, sessions, projects), [floors, tasks, team, sessions, projects, at]); /* eslint-disable-line react-hooks/exhaustive-deps */ };
export const isNew = (j, seen) => !live(j) && j.ended > Math.max(seen.from, seen.ids[j.id] || 0, j.task ? seen.ids[`task:${j.task}`] || 0 : 0);
export const useSeen = (dep) => useMemo(readSeen, [dep]); // eslint-disable-line react-hooks/exhaustive-deps

// On a wide screen the newest jobs also stand in the head of the office: as many as there is room for, never a row to scroll.
export function JobTabs({ jobs, at, listing, onPick, onNew, onAll, onPast }) {
  const t = useT(), row = useRef(null), [room, setRoom] = useState(0), seen = useSeen(jobs);
  useEffect(() => {
    const fit = new ResizeObserver(([e]) => setRoom(Math.max(0, Math.min(6, Math.floor((e.contentRect.width - 200) / 172)))));
    fit.observe(row.current);
    return () => fit.disconnect();
  }, []);
  const first = [...jobs.filter(live), ...jobs.filter((j) => !live(j))], tabs = first.slice(0, room), cur = jobs.find((j) => isAt(j, at));
  if (cur && room && !tabs.includes(cur)) tabs[tabs.length - 1] = cur;
  return (
    <div ref={row} className="hidden min-w-0 flex-1 items-center gap-1 px-1 @3xl:flex">
      {room > 0 && <button type="button" onClick={onNew} title={t("ofc_new_talk")} aria-label={t("ofc_new_talk")} className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg"><Plus size={16} /></button>}
      {tabs.map((j) => { const [Icon, tone] = LOOK[j.state], on = j === cur; return (
        <button key={j.id} type="button" onClick={() => onPick(j.id)} title={j.title} aria-current={on ? "true" : undefined} className={`flex h-8 min-w-0 max-w-[210px] flex-1 items-center gap-1.5 rounded-lg px-2 text-[12.5px] transition-colors ${on ? "bg-active font-medium" : "text-muted hover:bg-hover hover:text-fg"}`}>
          <span className={`grid h-5 w-5 shrink-0 place-items-center rounded-full ${tone}`}><Icon size={11} className={j.state === "run" ? "animate-spin motion-reduce:animate-none" : ""} /></span>
          <span className="min-w-0 flex-1 truncate text-start" dir="auto">{j.title || t("office_untitled")}</span>{isNew(j, seen) && !on && <span title={t("ofc_jobs_new")} className="h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />}
        </button>); })}
      {room > 0 && jobs.length > tabs.length && <button type="button" onClick={onAll} aria-expanded={listing} title={t("ofc_jobs_open")} className={`flex h-8 shrink-0 items-center gap-1 rounded-lg px-2.5 text-[12.5px] ${listing ? "bg-accent-soft font-medium text-accent" : "text-muted hover:bg-hover hover:text-fg"}`}>{t("ofc_jobs_all")}<span className="tabular-nums text-subtle">{jobs.length}</span><ChevronDown size={13} className={`transition-transform motion-reduce:transition-none ${listing ? "rotate-180" : ""}`} /></button>}
      <button type="button" onClick={onPast} title={t("ofc_past_tip")} className="flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-2.5 text-[12.5px] text-muted hover:bg-hover hover:text-fg"><Clock size={14} />{t("ofc_past")}</button>
    </div>
  );
}

const whenOf = (j, lang) => (j.head === "side_today" || live(j) ? clockAt(j.at) : new Date(j.at * 1000).toLocaleDateString(lang, j.head === "side_week" ? { weekday: "long" } : { day: "numeric", month: "short", ...(j.head === "side_older" ? { year: "numeric" } : {}) }));
const byDay = (jobs, q, lang) => { // what fits the search, under its heading
  const start = new Date().setHours(0, 0, 0, 0) / 1000, s = q.trim().toLocaleLowerCase(lang), fit = s ? jobs.filter((j) => `${j.title} ${j.where || ""}`.toLocaleLowerCase(lang).includes(s)) : jobs;
  return [...fit.filter(live).sort((a, b) => (b.state === "you") - (a.state === "you")).map((j) => ({ ...j, head: "ofc_jobs_now" })), ...fit.filter((j) => !live(j)).map((j) => ({ ...j, head: dayOf(j.at, start) }))];
};
const wide = () => matchMedia("(hover: hover)").matches; // on a phone the keyboard would cover the list

function Find({ q, setQ, className = "flex-1" }) {
  const t = useT(), box = useRef(null);
  useEffect(() => { if (wide()) box.current?.focus(); }, []);
  return <label className={`flex h-9 min-w-0 items-center gap-2 rounded-xl border border-line bg-elev px-3 focus-within:border-accent ${className}`}><Search size={14} className="shrink-0 text-subtle" /><input ref={box} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("ofc_jobs_find")} aria-label={t("ofc_jobs_find")} className="min-w-0 flex-1 bg-transparent text-[13px] outline-none placeholder:text-subtle" />{q && <button type="button" onClick={() => { setQ(""); box.current?.focus(); }} title={t("clear")} aria-label={t("clear")} className="text-subtle hover:text-fg"><X size={14} /></button>}</label>;
}

const canGo = (j) => Boolean(j.session || j.task || j.flow_run) && j.from !== "mcp";
const Remove = ({ j }) => { const t = useT(); return canGo(j) && <button type="button" onClick={() => useStore.getState().deleteWork({ sid: j.session, tid: j.task, wid: j.flow, rid: j.flow_run, title: j.title })} title={t("delete")} aria-label={`${t("delete")} ${j.title}`} className="me-1 grid h-8 w-8 shrink-0 place-items-center rounded-lg text-subtle transition-colors hover:bg-active hover:text-danger"><Trash2 size={14} /></button>; };

function Row({ j, here, fresh, lang, onPick, children }) {
  const t = useT(), [Icon, tone, words] = LOOK[j.state], From = FROM[j.from], faces = j.looks.filter((x) => x !== undefined).slice(0, 3);
  return (
    <div className={`group flex items-center gap-1 rounded-xl transition-colors ${here ? "bg-active" : "hover:bg-hover"}`}>
      <button type="button" onClick={onPick} aria-current={here ? "true" : undefined} title={j.title} className="flex min-w-0 flex-1 items-center gap-3 rounded-xl px-2.5 py-2 text-start">
        <span className={`grid h-8 w-8 shrink-0 place-items-center rounded-full ${tone}`}><Icon size={15} className={j.state === "run" ? "animate-spin motion-reduce:animate-none" : ""} /></span>
        <span className="min-w-0 flex-1 leading-snug">
          <span className="flex items-center gap-2"><span className={`min-w-0 flex-1 truncate text-[13.5px] ${fresh || here ? "font-semibold" : "font-medium"}`} dir="auto">{j.title || t("office_untitled")}</span><span className="shrink-0 text-[11.5px] tabular-nums text-subtle">{whenOf(j, lang)}</span></span>
          <span className="mt-0.5 flex items-center gap-1.5 text-[12px] text-muted">{From && <From size={12} className="shrink-0 text-subtle" />}<span className={`min-w-0 flex-1 truncate ${j.state === "you" ? "text-warn" : j.state === "error" ? "text-danger" : ""}`}>{t(words)}{j.where ? ` · ${j.where}` : ""}</span>
            {faces.length > 0 && <span className="flex shrink-0 -space-x-1 rtl:space-x-reverse">{faces.map((l, n) => <Face key={n} look={l} size={18} ring />)}</span>}
            {fresh && <span title={t("ofc_jobs_new")} className="h-2 w-2 shrink-0 rounded-full bg-accent" />}</span>
        </span>
      </button>{children}
    </div>
  );
}
const Head = ({ j, before, first }) => { const t = useT(); return before?.head === j.head ? null : <h3 className={`px-2.5 pb-1 text-[11.5px] font-semibold text-subtle ${first ? "pt-1.5" : "pt-4"}`}>{t(j.head)}</h3>; };

export default function Jobs({ jobs, now: at, onPick, onNew, onPast, onClose }) {
  const t = useT(), lang = useStore((s) => s.prefs.lang) || "tr", [q, setQ] = useState(""), seen = useSeen(jobs);
  const rows = useMemo(() => byDay(jobs, q, lang), [jobs, q, lang]), [page, pager] = usePaged(rows, SIZE, q ? -1 : rows.findIndex((j) => isAt(j, at)), q);
  useEffect(() => {
    const esc = (e) => { if (e.key === "Escape") { e.stopPropagation(); onClose(); } };
    addEventListener("keydown", esc, true);
    return () => removeEventListener("keydown", esc, true);
  }, [onClose]);
  return (
    <div className="fade-in flex min-h-0 flex-1 flex-col" role="region" aria-label={t("ofc_jobs")}>
      <div className="flex shrink-0 items-center gap-2 px-3 pb-2 pt-3">
        <Find q={q} setQ={setQ} />
        <button type="button" onClick={onNew} className="flex h-9 shrink-0 items-center gap-1.5 rounded-xl bg-accent px-3 text-[13px] font-medium text-accent-fg hover:opacity-90"><Plus size={15} />{t("ofc_new_talk")}</button>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 pb-3">
        {page.map((j, i) => <div key={j.id}><Head j={j} before={page[i - 1]} first={!i} /><Row j={j} here={isAt(j, at)} fresh={isNew(j, seen)} lang={lang} onPick={() => onPick(j.id)}><Remove j={j} /></Row></div>)}
        {!rows.length && <p className="px-3 py-10 text-center text-[13px] text-muted">{t(q ? "ofc_jobs_none" : "ofc_jobs_empty")}</p>}
      </div>
      {pager && <Pager {...pager} className="shrink-0 border-t border-line" />}
      <button type="button" onClick={onPast} className="flex h-11 shrink-0 items-center gap-2 border-t border-line px-4 text-[13px] text-muted hover:bg-hover hover:text-fg"><Clock size={15} /><span className="flex-1 text-start">{t("ofc_past")}</span><ChevronRight size={15} className="text-subtle rtl:rotate-180" /></button>
    </div>
  );
}

/* ---------- the history: a window of its own ---------- */
const PARTS = [["all", "ofc_f_all", () => true], ["work", "ofc_past_work", (j) => j.state !== "talk"], ["talk", "ofc_past_talk", (j) => j.state === "talk"]];
export function Past({ past, onBring, onClose }) {
  const t = useT(), lang = useStore((s) => s.prefs.lang) || "tr", [q, setQ] = useState(""), [part, setPart] = useState("all");
  const all = useMemo(() => byDay(past, q, lang), [past, q, lang]), rows = useMemo(() => all.filter(PARTS.find((x) => x[0] === part)[2]), [all, part]), [page, pager] = usePaged(rows, 10, -1, q + part);
  return (
    <Modal title={t("ofc_past")} sub={t("ofc_past_sub")} width="max-w-2xl" onClose={onClose}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <Find q={q} setQ={setQ} className="shrink-0 sm:flex-1 sm:shrink" />
        <div className="flex shrink-0 rounded-xl bg-hover p-0.5 text-[12.5px]">{PARTS.map(([id, k, fit]) => <button key={id} type="button" aria-pressed={part === id} onClick={() => setPart(id)} className={`flex h-8 flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-[10px] px-3 ${part === id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>{t(k)}<span className="tabular-nums text-subtle">{all.filter(fit).length}</span></button>)}</div>
      </div>
      <div className="-mx-2 mt-2 min-h-[300px]">
        {page.map((j, i) => <div key={j.id}><Head j={j} before={page[i - 1]} first={!i} /><Row j={j} lang={lang} onPick={() => onBring(j.id)}>
          {j.session && <button type="button" onClick={() => useStore.getState().openSession(j.session)} title={t("office_open_chat")} aria-label={t("office_open_chat")} className="hidden h-8 w-8 shrink-0 place-items-center rounded-lg text-subtle hover:bg-active hover:text-fg sm:grid"><ExternalLink size={14} /></button>}
          <button type="button" onClick={() => onBring(j.id)} className="me-2 flex h-8 shrink-0 items-center gap-1.5 rounded-lg border border-line bg-elev px-2.5 text-[12.5px] font-medium hover:border-accent hover:text-accent"><Building2 size={14} /><span className="hidden sm:inline">{t("ofc_past_bring")}</span><span className="sr-only sm:hidden">{t("ofc_past_bring")}</span></button>
          <Remove j={j} />
        </Row></div>)}
        {!rows.length && <p className="px-3 py-14 text-center text-[13px] text-muted">{t(q ? "ofc_jobs_none" : "ofc_past_none")}</p>}
      </div>
      {pager && <Pager {...pager} className="-mx-2" />}
    </Modal>
  );
}
