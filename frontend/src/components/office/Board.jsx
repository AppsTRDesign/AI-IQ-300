import { Paged } from "../Pager";
import { useEffect, useMemo, useRef, useState } from "react";
import { CalendarPlus, Check, ChevronDown, ChevronLeft, ChevronRight, Clock3, Eye, Link2, MoreHorizontal, Pencil, Play, Plus, Repeat, RotateCcw, Search, Square, Trash2, Undo2, Workflow } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import { roleOf, workName } from "../../office/state";
import { Button, MenuItem, Popover, Toggle, inputCls } from "../ui";
import { fmtDur } from "../ActivityTrace";
import { scheduleText, when } from "../workflows/shared";
import { Month, TONES, Week, addDays, dateText, dayOf, isPast, keyAt, keyOfDay, monthDays, weekStart } from "./Calendar";
import { Ask } from "./Chat";
import { Elapsed, Face, Files, Mark, clockAt, plain, say } from "./bits";
import { nextHour, HABITS, Habits, TaskDialog } from "./Give";
import { Words } from "./Talk";

// The office's board is a calendar: every task stands on its day (when it ran, else when it is meant to), planned work on the
// days it comes. A day opens beside it with all of its work: what was asked, who did it, how long, the files, the answer.

const STATES = [["plan", "ofc_c_plan"], ["todo", "ofc_c_todo"], ["run", "ofc_c_run"], ["you", "ofc_c_you"], ["done", "ofc_c_done"]];
const stateOf = (x, asks) => (x.state === "running" ? (asks[x.id] ? "you" : "run") : x.state === "queued" ? "run" : x.state === "todo" ? "todo" : x.state === "done" ? "done" : "you");
const momentOf = (x) => (x.state === "todo" ? x.at || x.created : x.state === "queued" ? x.queued || x.at || x.created : x.first || x.started || x.at || x.created);
const Tag = ({ state, children }) => <span className="inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-px text-[10.5px] font-medium leading-[1.7]" style={{ color: `color-mix(in srgb, ${TONES[state]} 72%, var(--fg))`, background: `color-mix(in srgb, ${TONES[state]} 14%, transparent)` }}>{children}</span>;
const act = async (f) => { try { await f(); } catch (e) { say(e); } };

function TaskCard({ x: row, state, team, floor, open, onToggle, onOpen, onEdit }) {
  const t = useT(), [menu, setMenu] = useState(false), [busy, setBusy] = useState(false), plans = useStore((s) => s.office.plans), jobs = useStore((s) => s.office.tasks), box = useRef(null);
  const [full, setFull] = useState(null), x = open && full?.ended === row.ended ? { ...row, text: full.text, answer: full.answer } : row; // the list has only the beginning of long texts
  useEffect(() => { let gone = false; if (open) api.get(`/api/office/tasks/${row.id}?talk=0`).then((r) => { if (!gone) setFull(r); }).catch(() => {}); return () => { gone = true; }; }, [open, row.id, row.ended, row.state]);
  const go = (f) => { setMenu(false); setBusy(true); act(f).finally(() => setBusy(false)); };
  const url = `/api/office/tasks/${x.id}`, start = (how) => go(() => api.post(`${url}/start`, { how }));
  const staff = [...new Set([...(x.did?.length ? x.did : x.who)])].map((id) => team?.people.find((p) => p.id === id)).filter(Boolean), work = team?.works.find((w) => w.id === x.work);
  const live = x.state === "running", waits = x.state === "queued", bad = x.state === "failed" || x.state === "stopped", took = x.ended && x.started ? (x.spent || 0) + x.ended - x.started : 0, short = x.answer ? plain(x.answer) : "";
  const habits = plans.filter((p) => p.job === x.id && p.on), parent = x.job ? jobs[x.job] : null;
  useEffect(() => { if (open) box.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [open]);
  const sm = "shrink-0 whitespace-nowrap !px-2.5 !py-1 !text-[12px]";
  return (
    <article ref={box} draggable={x.state === "todo" && !open} onDragStart={(e) => { e.dataTransfer.setData("text/plain", x.id); e.dataTransfer.effectAllowed = "move"; }} className={`fade-in scroll-my-3 rounded-2xl border bg-elev transition ${open ? "border-accent/50 shadow-md" : floor?.meta.approvals?.length ? "border-warn/60" : "border-line hover:border-accent/40"}`}>
      <div className="flex items-start gap-2.5 p-3">
        <Mark icon={work?.icon || "bot"} color={(work && roleOf(team, work.roles[0])?.color) || "var(--accent)"} size={32} />
        <button type="button" aria-expanded={open} onClick={onToggle} className="min-w-0 flex-1 text-start">
          <span className={`block text-[13px] font-medium leading-snug ${open ? "" : "line-clamp-2"}`} dir="auto">{x.title}</span>
          <span className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11.5px] text-subtle"><Tag state={state}>{t(STATES.find((s) => s[0] === state)[1])}</Tag><span className="tabular-nums">{clockAt(momentOf(x))}{x.ended && x.started ? ` – ${clockAt(x.ended)}` : ""}</span>{live ? <Elapsed from={x.started} /> : took > 0 && <span>{fmtDur(t, took * 1000)}</span>}
            {staff.length > 0 && <span className="ms-auto flex -space-x-1.5 rtl:space-x-reverse" title={staff.map((p) => p.name).join(", ")}>{staff.slice(0, 4).map((p) => <Face key={p.id} look={p.look} size={20} ring />)}</span>}</span>
        </button>
        <div className="relative -me-1 flex shrink-0 items-center">
          <button type="button" onClick={() => setMenu(!menu)} title={t("ofc_menu")} aria-label={t("ofc_menu")} className="rounded-lg p-1 text-subtle hover:bg-hover"><MoreHorizontal size={15} /></button>
          {menu && <Popover onClose={() => setMenu(false)} className="end-0 top-full mt-1 w-52">
            {x.session && <MenuItem icon={Eye} label={t("ofc_look")} onClick={() => onOpen(x)} />}
            {!live && <MenuItem icon={Pencil} label={t("edit")} onClick={() => { setMenu(false); onEdit(x); }} />}
            {!live && x.state !== "done" && <MenuItem icon={Check} label={t("ofc_tick")} onClick={() => go(() => api.patch(url, { state: "done" }))} />}
            {["done", "queued"].includes(x.state) && <MenuItem icon={Undo2} label={t("ofc_reopen")} onClick={() => go(() => (waits ? api.post(`${url}/stop`) : api.patch(url, { state: "todo" })))} />}
            <MenuItem icon={Trash2} danger label={t("delete")} onClick={() => { setMenu(false); useStore.getState().deleteWork({ sid: x.session, tid: x.id, title: x.title }); }} />
          </Popover>}
        </div>
      </div>
      {(bad || x.missed || (x.auto && x.state === "todo") || (!open && short && x.state === "done")) && <div className="space-y-1.5 px-3 pb-3 text-[12px] leading-snug">
        {bad && <p className="rounded-lg bg-warn/10 px-2 py-1.5 text-warn">{x.error || t(x.state === "stopped" ? "ofc_stopped" : "ofc_failed")}</p>}
        {x.missed && <p className="rounded-lg bg-warn/10 px-2 py-1.5 text-warn">{t("ofc_missed")}</p>}
        {x.auto && x.state === "todo" && <p className="flex items-center gap-1.5 text-muted"><Clock3 size={12} className="shrink-0 text-accent" />{t("ofc_auto_at", { when: when(x.at) })}</p>}
        {!open && short && x.state === "done" && <p className="line-clamp-2 text-muted" dir="auto">{short}</p>}
      </div>}
      {open && (
        <div className="space-y-3 border-t border-line px-3 py-3">
          {x.text.trim() !== x.title && <section><h4 className="mb-1 text-[11px] font-semibold text-subtle">{t("ofc_task")}</h4><p className="max-h-40 overflow-y-auto whitespace-pre-wrap text-[12.5px] leading-relaxed" dir="auto">{x.text}</p></section>}
          {(work || parent) && <div className="flex flex-wrap gap-x-3 gap-y-1 text-[11.5px] text-muted">{work && <span>{t("ofc_work")}: {workName(work, t)}</span>}{parent && <span className="flex min-w-0 items-center gap-1"><Link2 size={11} className="shrink-0" /><span className="truncate">{t("ofc_of_job", { title: parent.title })}</span></span>}</div>}
          {staff.length > 0 && <div className="flex flex-wrap gap-1.5">{staff.map((p) => <span key={p.id} className="flex items-center gap-1.5 rounded-full bg-hover py-0.5 pe-2.5 ps-0.5 text-[11.5px]"><Face look={p.look} size={22} />{p.name}</span>)}</div>}
          {x.answer && <section className="rounded-xl bg-hover/50 px-3 py-2 text-[12.5px]"><Words text={x.answer} sid={x.session} /></section>}
          {x.files?.length > 0 && <Files files={x.files} sid={x.session} max={8} />}
          {!x.job && <Habits job={x} plans={plans} />}
        </div>)}
      {!open && habits.length > 0 && <p className="flex items-center gap-1.5 px-3 pb-3 text-[11.5px] text-muted"><Repeat size={12} style={{ color: TONES.plan }} />{habits.map((p) => (p.routine ? t(`ofw_${p.routine}`) : p.name)).join(", ")}</p>}
      <div className="flex flex-wrap items-center gap-1.5 px-3 pb-3 empty:hidden">
        {x.session && <Button onClick={() => onOpen(x)} className={sm}><Eye size={12} />{t("ofc_look")}</Button>}
        {x.state === "todo" && <Button variant="primary" disabled={busy} onClick={() => start("queue")} className={sm}><Play size={12} />{t("ofc_start")}</Button>}
        {waits && <><span className="text-[11.5px] text-subtle">{t("ofc_waits_turn")}</span><Button disabled={busy} onClick={() => start("now")} title={t("ofc_start_now_hint")} className={sm}><Play size={12} />{t("ofc_start_now")}</Button></>}
        {live && <Button variant="danger" disabled={busy} onClick={() => go(() => api.post(`${url}/stop`))} className={sm}><Square size={11} />{t("stop")}</Button>}
        {bad && <Button disabled={busy} onClick={() => start(x.resumable ? "resume" : "queue")} className={sm}>{x.resumable ? <Play size={12} /> : <RotateCcw size={12} />}{t(x.resumable ? "ofc_continue" : "ofc_again")}</Button>}
      </div>
    </article>
  );
}

function PlanCard({ x, at, n, team, onEdit }) {
  const t = useT(), st = useStore.getState(), job = useStore((s) => (x.job ? s.office.tasks[x.job] : null)), h = HABITS.find((k) => k[0] === x.routine), staff = x.who.map((id) => team?.people.find((p) => p.id === id)).filter(Boolean);
  const icon = "rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-fg";
  return (
    <article className={`fade-in rounded-2xl border border-line bg-elev p-3 transition hover:border-accent/40 ${x.on ? "" : "opacity-70"}`}>
      <div className="flex items-start gap-2.5"><Mark icon={h?.[1] || "office"} color={h?.[2] || TONES.plan} size={32} />
        <button type="button" onClick={() => onEdit(x)} className="min-w-0 flex-1 text-start"><span className="line-clamp-2 text-[13px] font-medium leading-snug" dir="auto">{x.routine ? t(`ofw_${x.routine}`) : x.name}</span>
          <span className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11.5px] text-subtle"><Tag state="plan"><Repeat size={10} />{scheduleText(t, x.when)}</Tag>{at && <span className="tabular-nums">{clockAt(at)}{n > 1 ? ` · ${t("ofc_cal_times", { n })}` : ""}</span>}</span></button>
        <Toggle checked={x.on} label={x.name} onChange={(v) => act(() => api.put(`/api/office/plans/${x.id}/on`, { on: v }))} /></div>
      <div className="mt-2 flex items-center gap-1 text-[11.5px] text-muted">
        <Link2 size={12} className="shrink-0 text-subtle" /><span className="min-w-0 flex-1 truncate" title={job?.title}>{job ? t("ofc_of_job", { title: job.title }) : t("ofc_of_all")}</span>
        {staff.length > 0 && <span className="flex shrink-0 -space-x-1.5 rtl:space-x-reverse">{staff.slice(0, 4).map((p) => <Face key={p.id} look={p.look} size={20} ring />)}</span>}
        <button type="button" onClick={() => act(async () => { await api.post(`/api/workflows/${x.id}/run`); st.notify(t("ofc_started"), "ok"); })} title={t("ofc_run_once")} className={icon}><Play size={13} /></button>
        <button type="button" onClick={() => st.openLink(`#workflows=${x.id}`)} title={t("ofc_in_automations")} className={icon}><Workflow size={13} /></button>
        <button type="button" onClick={async () => { if (await st.deleteWork({ wid: x.id, title: x.routine ? t(`ofw_${x.routine}`) : x.name })) st.notify(t("ofc_plan_gone"), "info"); }} title={t("delete")} className={`${icon} hover:!text-danger`}><Trash2 size={13} /></button>
      </div>
    </article>
  );
}

export default function Board({ able, onOpen }) {
  const t = useT(), office = useStore((s) => s.office), { team, tasks, plans } = office, lang = useStore((s) => s.prefs.lang);
  const [q, setQ] = useState(""), [who, setWho] = useState(""), [state, setState] = useState(""), [view, setView] = useState("month"), [date, setDate] = useState(() => dayOf(new Date())), [day, setDay] = useState(() => dayOf(new Date()));
  const [dialog, setDialog] = useState(null), [picked, setPicked] = useState(""), [coming, setComing] = useState([]), [left, setLeft] = useState(false);
  const floors = useMemo(() => Object.fromEntries(Object.values(office.floors).filter((f) => f.meta.task).map((f) => [f.meta.task, f])), [office.floors]);
  const asks = useMemo(() => Object.fromEntries(Object.entries(floors).filter(([, f]) => f.meta.approvals?.length)), [floors]);
  const span = useMemo(() => { const d = view === "month" ? monthDays(date) : [weekStart(date)]; return [d[0], view === "month" ? addDays(d[d.length - 1], 1) : addDays(d[0], 7)]; }, [date, view]);
  const sig = plans.map((p) => `${p.id}${p.on}${p.next}${JSON.stringify(p.when)}`).join();
  useEffect(() => { // the days planned work falls on: counted by the clock that also starts it. The chosen day may lie outside of the days shown
    let gone = false;
    const a = Math.min(+span[0], +day), b = Math.max(+span[1], +addDays(day, 1));
    api.get(`/api/office/calendar?start=${a / 1000}&end=${b / 1000}`).then((r) => { if (!gone) setComing(r.days); }).catch(() => { if (!gone) setComing([]); });
    return () => { gone = true; };
  }, [span, day, sig]);

  const { byDay, counts, rest } = useMemo(() => {
    const s = q.trim().toLocaleLowerCase(lang), fits = (x) => (!s || `${x.title || x.name} ${x.text}`.toLocaleLowerCase(lang).includes(s)) && (!who || x.who?.includes(who) || x.did?.includes(who));
    const all = Object.values(tasks).filter(fits).map((x) => ({ id: x.id, task: x, state: stateOf(x, asks), at: momentOf(x), end: x.ended || (x.state === "running" ? Date.now() / 1000 : 0), title: x.title, n: 1 }));
    for (const c of coming) { const p = plans.find((x) => x.id === c.plan); if (p && fits(p)) all.push({ id: `${p.id}${c.at}`, plan: p, state: "plan", at: c.at, title: p.routine ? [t(`ofw_${p.routine}`), tasks[p.job]?.title].filter(Boolean).join(": ") : p.name, n: c.n }); }
    const from = span[0] / 1000, to = span[1] / 1000, counts = { plan: plans.filter(fits).length, todo: 0, run: 0, you: 0, done: 0 }, map = new Map(), today = +dayOf(new Date()) / 1000;
    for (const e of all) { if (e.task && e.at >= from && e.at < to) counts[e.state]++; if (state && e.state !== state) continue; const k = keyAt(e.at); if (!map.has(k)) map.set(k, []); map.get(k).push(e); }
    for (const l of map.values()) l.sort((a, b) => a.at - b.at);
    return { byDay: map, counts, rest: all.filter((e) => e.task && ["todo", "you"].includes(e.state) && e.at < today && (!state || e.state === state)).sort((a, b) => b.at - a.at) };
  }, [tasks, plans, coming, q, who, state, lang, asks, span]);

  const step = (n) => { const d = view === "month" ? new Date(date.getFullYear(), date.getMonth() + n, 1) : addDays(date, 7 * n); setDate(d);
    const today = dayOf(new Date()), end = view === "month" ? new Date(d.getFullYear(), d.getMonth() + 1, 1) : addDays(weekStart(d), 7), from = view === "month" ? d : weekStart(d);
    if (from > today) return setDay(from);
    if (end > today) return setDay(today);
    for (let x = addDays(end, -1); x >= from; x = addDays(x, -1)) if (byDay.get(keyOfDay(x))?.length) return setDay(x); // of a time that is over: the last day with work; without one the chosen day stays
  };
  const goDay = (d) => { setDay(d); if (view === "month" ? d.getMonth() !== date.getMonth() : keyOfDay(weekStart(d)) !== keyOfDay(weekStart(date))) setDate(d); };
  const now = () => { const d = dayOf(new Date()); setDate(d); setDay(d); };
  const add = (d, hour) => { // a day of its own: the morning of it, today: this moment
    const at = hour === undefined && keyOfDay(d) === keyOfDay(new Date()) ? 0 : new Date(d.getFullYear(), d.getMonth(), d.getDate(), hour ?? 9).getTime() / 1000;
    setDialog(at > Date.now() / 1000 ? { at, when: "auto" } : { at: 0, when: "now" }); // what is over gets nothing new
  };
  const move = (id, d) => {
    const x = tasks[id], old = x && new Date(momentOf(x) * 1000);
    if (!x || keyOfDay(old) === keyOfDay(d)) return;
    if (isPast(d)) return useStore.getState().notify(t("ofc_no_past"), "info");
    const at = new Date(d.getFullYear(), d.getMonth(), d.getDate(), old.getHours(), old.getMinutes()).getTime() / 1000, now = Date.now() / 1000; // today, but its hour is over: the next full hour
    act(async () => { await api.patch(`/api/office/tasks/${id}`, { at: at > now ? at : nextHour() }); goDay(d); });
  };
  const edit = (v) => act(async () => setDialog({ task: await api.get(`/api/office/tasks/${v.id}`) }));

  const list = byDay.get(keyOfDay(day)) || [], isToday = keyOfDay(day) === keyOfDay(new Date()), Grid = view === "month" ? Month : Week, filtered = Boolean(q.trim() || who || state);
  const card = (e) => (e.plan ? <PlanCard key={e.id} x={e.plan} at={e.at} n={e.n} team={team} onEdit={(p) => setDialog({ plan: p })} />
    : <div key={e.id} className="space-y-2"><TaskCard x={e.task} state={e.state} team={team} floor={floors[e.id]} open={picked === e.id} onToggle={() => setPicked(picked === e.id ? "" : e.id)} onOpen={onOpen} onEdit={edit} />{asks[e.id]?.meta.approvals.map((a) => <Ask key={a.approval_id} floor={asks[e.id]} a={a} team={team} />)}</div>);
  const title = view === "month" ? dateText(date, { month: "long", year: "numeric" }) : (() => { const a = weekStart(date), b = addDays(a, 6); return `${a.toLocaleDateString(lang, { day: "numeric", month: "short" })} – ${b.toLocaleDateString(lang, { day: "numeric", month: "short", year: "numeric" })}`; })();
  const chip = "flex h-8 shrink-0 items-center gap-1.5 rounded-full border px-3 text-[12px] transition";
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div className="flex shrink-0 flex-wrap items-center gap-2 px-4 pt-4">
        <div className="flex items-center gap-1"><Button onClick={now} className="!py-2">{t("ofc_cal_today")}</Button>
          {[[-1, ChevronLeft, "ofc_cal_prev"], [1, ChevronRight, "ofc_cal_next"]].map(([n, I, k]) => <button key={k} type="button" title={t(k)} aria-label={t(k)} onClick={() => step(n)} className="grid h-9 w-9 place-items-center rounded-xl text-muted hover:bg-hover hover:text-fg"><I size={18} className="rtl:rotate-180" /></button>)}</div>
        <h2 className="min-w-[150px] flex-1 truncate text-[17px] font-semibold tracking-tight">{title}</h2>
        <div className="flex rounded-xl bg-hover p-0.5">{[["month", "ofc_cal_month"], ["week", "ofc_cal_week"]].map(([id, k]) => <button key={id} type="button" aria-pressed={view === id} onClick={() => { setView(id); setDate(day); }} className={`h-8 rounded-[10px] px-3 text-[12.5px] ${view === id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>{t(k)}</button>)}</div>
        <Button variant="primary" onClick={() => add(day)} className="!py-2"><Plus size={15} />{t("ofc_new_task")}</Button>
      </div>
      <div className="flex shrink-0 items-center gap-2 overflow-x-auto px-4 py-3 [scrollbar-width:none]">
        <button type="button" aria-pressed={!state} onClick={() => setState("")} className={`${chip} ${state ? "border-line text-muted hover:bg-hover" : "border-transparent bg-active font-medium"}`}>{t("ofc_cal_all")}</button>
        {STATES.map(([id, k]) => <button key={id} type="button" aria-pressed={state === id} onClick={() => setState(state === id ? "" : id)} className={`${chip} ${state === id ? "font-medium" : "border-line text-muted hover:bg-hover"}`} style={state === id ? { borderColor: TONES[id], background: `color-mix(in srgb, ${TONES[id]} 13%, transparent)` } : undefined}><span className="h-2 w-2 rounded-full" style={{ background: TONES[id] }} />{t(k)}<span className="tabular-nums text-subtle">{counts[id]}</span></button>)}
        <div className="ms-auto flex shrink-0 -space-x-1 px-1 rtl:space-x-reverse">{(team?.people || []).filter((p) => p.on).slice(0, 8).map((p) => <button key={p.id} type="button" title={p.name} aria-label={p.name} aria-pressed={who === p.id} onClick={() => setWho(who === p.id ? "" : p.id)} className={`rounded-full transition ${who === p.id ? "z-10 ring-2 ring-accent" : who ? "opacity-45" : ""}`}><Face look={p.look} size={28} ring /></button>)}</div>
        <div className="relative min-w-[120px] max-w-[220px] flex-1"><Search size={14} className="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-subtle" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("ofc_find_task")} aria-label={t("ofc_find_task")} className={`${inputCls} !py-1.5 !ps-8`} /></div>
      </div>
      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto px-4 pb-4 @4xl:flex-row @4xl:overflow-hidden">
        <div className={`flex shrink-0 flex-col @4xl:h-auto @4xl:min-h-0 @4xl:min-w-0 @4xl:shrink @4xl:flex-1 @4xl:overflow-y-auto ${view === "week" ? "h-[420px]" : ""}`}><Grid date={date} day={day} byDay={byDay} picked={picked} onDay={goDay} onPick={(e) => setPicked(e.plan ? "" : e.id)} onMove={move} onAdd={add} /></div>
        <aside aria-live="polite" className="flex shrink-0 flex-col @4xl:min-h-0 @4xl:w-[372px] @4xl:overflow-hidden @4xl:rounded-2xl @4xl:border @4xl:border-line @4xl:bg-panel @6xl:w-[420px]">
          <header className="flex shrink-0 items-center gap-3 py-2 @4xl:border-b @4xl:border-line @4xl:px-4 @4xl:py-3">
            {state === "plan" ? <h3 className="flex-1 text-[15px] font-semibold">{t("ofc_c_plan")}<span className="ms-2 text-[12px] font-normal text-subtle">{plans.length}</span></h3> : <>
              <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl text-[19px] font-semibold tabular-nums ${isToday ? "bg-accent text-accent-fg" : "bg-hover"}`}>{day.getDate()}</span>
              <div className="min-w-0 flex-1"><h3 className="truncate text-[14.5px] font-semibold leading-tight">{isToday ? t("ofc_cal_today") : dateText(day, { weekday: "long" })}</h3><p className="truncate text-[12px] text-subtle">{dateText(day, isToday ? undefined : { day: "numeric", month: "long", year: "numeric" })} · {t("ofc_cal_count", { n: list.length })}</p></div>
              {!isPast(day) && <button type="button" onClick={() => add(day)} title={t("ofc_cal_add")} aria-label={t("ofc_cal_add")} className="grid h-9 w-9 place-items-center rounded-xl text-accent hover:bg-accent-soft"><CalendarPlus size={18} /></button>}</>}
          </header>
          <div className="min-h-0 flex-1 space-y-2.5 @4xl:overflow-y-auto @4xl:p-3">
            {state === "plan" ? (counts.plan ? plans.filter((p) => !who || p.who.includes(who)).filter((p) => !q.trim() || p.name.toLocaleLowerCase(lang).includes(q.trim().toLocaleLowerCase(lang))).map((p) => <PlanCard key={p.id} x={p} team={team} onEdit={(v) => setDialog({ plan: v })} />) : <Empty text={t("ofc_none_plan")} />) : <>
              <Paged items={[...list].reverse()} size={12} sm reset={`${+day}|${state}|${who}|${q}`}>{card}</Paged>
              {!list.length && <Empty text={t(filtered ? "ofc_cal_none" : "ofc_cal_empty")}>{!filtered && !isPast(day) && <Button onClick={() => add(day)}><Plus size={14} />{t("ofc_new_task")}</Button>}</Empty>}
              {isToday && rest.length > 0 && <section className="pt-1"><button type="button" aria-expanded={left} onClick={() => setLeft(!left)} className="mb-2 flex w-full items-center gap-2 rounded-xl bg-warn/10 px-3 py-2 text-[12.5px] font-medium"><ChevronDown size={14} className={`shrink-0 transition ${left ? "" : "-rotate-90 rtl:rotate-90"}`} /><span className="min-w-0 flex-1 truncate text-start">{t("ofc_cal_left")}</span><span className="tabular-nums text-muted">{rest.length}</span></button>{left && <div className="space-y-2.5">{rest.map(card)}</div>}</section>}
            </>}
          </div>
        </aside>
      </div>
      {dialog && <TaskDialog task={dialog.task} plan={dialog.plan} preset={{ when: dialog.when, at: dialog.at }} able={able} onClose={() => setDialog(null)} onStarted={onOpen} />}
    </div>
  );
}

const Empty = ({ text, children }) => <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-line px-4 py-8 text-center text-[12.5px] leading-relaxed text-subtle">{text}{children}</div>;
