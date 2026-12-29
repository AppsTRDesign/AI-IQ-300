import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { FileCheck2, ArrowDown, ArrowRight, AtSign, CalendarClock, Check, CheckCheck, ChevronDown, ChevronRight, ClipboardCheck, ClipboardList, CornerDownRight, ExternalLink, Files as FilesIcon, Gavel, LayoutList, HelpCircle, Loader2, MessagesSquare, Play, SendHorizontal, ShieldAlert, Square, Undo2, Users } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import { MARKS, castFor, crewOf, endName, keyOf, niceTitle, roleName, roleOf, running, shortModel, tagOf, whoIs } from "../../office/state";
import { EffortMenu, ModelPicker } from "../Composer";
import { Button, Modal, Popover } from "../ui";
import { Elapsed, Face, Files, Mark, RoleChip, clockAt, say } from "./bits";
import { Dots, Fate, Report, Result, Sent, Typing, Words } from "./Talk";
import Jobs, { isAt, isNew, useSeen } from "./Jobs";
import { Crew, CrewLine, NOBODY, TaskDialog } from "./Give";
import { FileList, PlanCard, madeOf } from "./Plan";

// The team's chat: what the user asked, who got which part, what they say to each other, what they hand over, the lead's
// decision and the result. Everything in it was really said or done; it is read from the floor (office/state.js).

/* ---------- a line of the chat ---------- */
const Open = createContext(null); // opens a person's work
const Person = ({ who, size = 18, bold }) => { // a name that leads to the person's work
  const open = useContext(Open), inner = <><Face look={who.look} size={size} /><span className={`truncate ${bold ? "font-semibold" : ""}`}>{who.name}</span></>;
  return who.key && open ? <button type="button" onClick={() => open(who.key)} className="flex min-w-0 items-center gap-1 rounded-md hover:text-accent">{inner}</button> : <span className="flex min-w-0 items-center gap-1">{inner}</span>;
};
function Mine({ r, floor }) {
  const t = useT(), planned = useStore((s) => (r.id === "request" ? Boolean(s.office.tasks[floor.meta.task]?.flow) : false)); // an automation gave it, not the user
  return (
    <div className="fade-in mt-4 flex flex-col items-end">
      <span className="mb-1 flex max-w-full items-center gap-1.5 pe-1 text-[11.5px] text-muted"><span className="font-semibold text-fg">{t(planned ? "ofc_by_plan" : "office_you")}</span>{r.to && <><ArrowRight size={11} className="shrink-0 text-subtle rtl:rotate-180" />{r.to.all ? <span>{r.to.name}</span> : <Person who={r.to} size={16} />}</>}<span className="tabular-nums text-subtle">{clockAt(r.at)}</span></span>
      <div className="max-w-[86%] rounded-3xl rounded-ee-lg bg-accent-soft px-4 py-2 text-[13.5px] leading-relaxed [overflow-wrap:anywhere]" dir="auto"><Words text={r.text} sid={floor.meta.session} lines={10} /></div>
      {r.sent && <Sent h={r} floor={floor} />}
    </div>
  );
}

// tone: "" what is meant for the user, "team" a word among the team (quieter), "ask", "decide"; bare: the content has a frame of its own
function Bubble({ who, at, first = true, to, you, label, tone = "", bare, foot, children }) {
  const open = useContext(Open), t = useT(), go = who.key && open ? () => open(who.key) : null;
  const mark = MARKS[tone], look = mark ? `${mark[2]} ${mark[3]}` : { ask: "bg-warn/12", decide: "border border-accent/40 bg-accent-soft/60", team: "border border-line bg-elev" }[tone] || "bg-hover";
  return (
    <div className={`fade-in flex gap-2.5 ${first ? "mt-4" : "mt-1"}`}>
      <span className="w-9 shrink-0">{first && (go ? <button type="button" onClick={go} title={t("ofc_open_flow", { name: who.name })} className="rounded-full outline-none transition-transform duration-150 hover:scale-[1.07] focus-visible:ring-2 focus-visible:ring-accent/50 motion-reduce:transform-none"><Face look={who.look} size={36} /></button> : <Face look={who.look} size={36} />)}</span>
      <div className="min-w-0 flex-1">
        {first && <div className="mb-1 flex min-h-[18px] min-w-0 items-center gap-1.5 text-[12.5px] leading-none">
          {go ? <button type="button" onClick={go} className="shrink-0 font-semibold hover:text-accent">{who.name}</button> : <span className="shrink-0 font-semibold">{who.name}</span>}
          {to ? <><ArrowRight size={12} className="shrink-0 text-subtle rtl:rotate-180" /><span className="min-w-0 text-muted">{to.all ? to.name : <Person who={to} size={16} />}</span></> : <>{who.job && <RoleChip role={who.role} name={who.job} />}{you && <><ArrowRight size={12} className="shrink-0 text-subtle rtl:rotate-180" /><span className="shrink-0 text-muted">{t("office_you")}</span></>}</>}
          <span className="ms-auto shrink-0 ps-1 text-[11px] tabular-nums text-subtle">{clockAt(at)}</span></div>}
        {label && <div className={`mb-1 flex items-center gap-1 text-[11.5px] font-medium ${mark ? mark[1] : tone === "ask" ? "text-warn" : tone === "decide" ? "text-accent" : "text-muted"}`}>{label}</div>}
        {bare ? children : <div className={`w-fit max-w-full rounded-[18px] rounded-ss-md px-3.5 py-2 text-[13.5px] leading-relaxed [overflow-wrap:anywhere] ${look}`} dir="auto">{children}</div>}
        {foot && <div className="mt-0.5 ps-1 text-[11px] text-subtle">{foot}</div>}
      </div>
    </div>
  );
}

// what a part is about, as a mark: its kind of work, or the files it writes
const KIND_MARK = { tests: ["flask", "#3f9b87"], review: ["shield", "#5f8f4f"], research: ["search", "#2f8fa3"], analysis: ["chart", "#8a63d2"], writing: ["pen", "#e0a43c"], translation: ["languages", "#d9574c"], documents: ["file", "#46617d"], media: ["camera", "#c8506f"] };
function markOf(r) {
  if (r.who.role) return [r.who.role.icon, r.who.role.color];
  const has = (re) => r.plan.length > 0 && r.plan.filter((f) => re.test(f)).length * 2 >= r.plan.length;
  return has(/\.(css|scss|svg|png|jpe?g|webp)$/i) ? ["palette", "#c8506f"] : has(/\.(sql|db|sqlite)$/i) ? ["database", "#46617d"] : has(/\.(docx|pdf|pptx|xlsx|md|txt)$/i) ? ["file", "#46617d"] : KIND_MARK[r.kind] || ["layout", "#4470c9"];
}
const WORK_STATE = { done: "text-ok", working: "text-accent", waiting: "text-warn", error: "text-danger", stopped: "text-subtle", skipped: "text-subtle", queued: "text-subtle" };

function Assigned({ rows }) { // the lead hands the parts out: the work first, then who does it with which files
  const t = useT(), open = useContext(Open);
  return <div className="divide-y divide-line/70 overflow-hidden rounded-2xl border border-line bg-elev">{rows.map((r) => { const [icon, color] = markOf(r), title = r.title && r.title !== r.who.name ? niceTitle(r.title) : ""; return (
    <button key={r.id} type="button" disabled={!open} onClick={() => open(r.who.key)} className="flex w-full items-start gap-3 px-3 py-3 text-start enabled:hover:bg-hover">
      <Mark icon={icon} color={color} size={34} />
      <span className="min-w-0 flex-1">
        <span className="flex min-w-0 items-start gap-2"><span className="min-w-0 flex-1 text-[13.5px] font-semibold leading-snug [overflow-wrap:anywhere]" dir="auto">{title || r.who.name}</span>
          {r.state && <span className={`mt-px flex shrink-0 items-center gap-1 text-[11px] font-medium ${WORK_STATE[r.state] || "text-subtle"}`}>{r.state === "done" ? <Check size={13} /> : r.state === "working" ? <Loader2 size={12} className="animate-spin motion-reduce:animate-none" /> : null}{t(`office_state_${r.state}`)}</span>}</span>
        <span className="mt-1 flex min-w-0 items-center gap-1.5 text-[12px] text-muted"><Face look={r.who.look} size={18} /><span className="shrink-0">{r.who.name}</span>{r.who.model && <span className="truncate text-[11px] text-subtle" dir="ltr">{shortModel(r.who.model)}</span>}</span>
        {r.plan.length > 0 ? <span className="mt-1.5 flex flex-wrap gap-1">{r.plan.map((f) => <span key={f} title={f} className="max-w-full truncate rounded-md bg-hover px-1.5 py-0.5 font-mono text-[10.5px] text-muted">{f.split("/").pop()}</span>)}</span> : r.brief && <span className="mt-1 line-clamp-2 block text-[12px] text-subtle" dir="auto">{r.brief}</span>}</span>
    </button>); })}</div>;
}

const Passed = ({ a, b, files, sid, at }) => ( // work goes from one to the other
  <div className="fade-in ms-[46px] mt-2.5 flex flex-wrap items-center gap-x-2 gap-y-1.5 border-s-2 border-accent/40 ps-2.5 text-[12px] text-muted">
    <span className="flex min-w-0 items-center gap-1.5"><Person who={a} /><ArrowRight size={12} className="shrink-0 text-accent rtl:rotate-180" /><Person who={b} /></span>
    {files?.length > 0 && <Files files={files} sid={sid} max={4} />}<span className="ms-auto text-[11px] tabular-nums text-subtle">{clockAt(at)}</span>
  </div>
);

const Line = ({ icon: I, children }) => <div className="my-4 flex items-center gap-2 text-[11.5px] text-subtle"><span className="h-px flex-1 bg-line" />{I && <I size={13} />}<span className="max-w-[78%] text-center">{children}</span><span className="h-px flex-1 bg-line" /></div>;

/* ---------- approvals (one without a hash belongs to a recording and cannot be answered) ---------- */
export function Ask({ floor, a, team, other }) {
  const t = useT(), [busy, setBusy] = useState(!a.hash), label = t(`appr_${a.category}`), p = floor.people[a.member], w = p ? whoIs(p, team, t) : whoIs({ lead: true }, team, t);
  const answer = async (approved) => {
    setBusy(true);
    try { await api.post(`/api/approvals/${a.approval_id}`, { hash: a.hash, approved }); } catch (e) { if (e.status !== 404 && e.status !== 409) say(e); }
    setBusy(false);
  };
  return (
    <div className="fade-in mt-3 rounded-2xl border border-warn/50 bg-warn/10 p-3">
      <div className="flex items-center gap-2"><Face look={w.look} size={30} /><span className="min-w-0 flex-1 leading-snug"><span className="block truncate text-[13px] font-semibold">{t("ofc_asks_you", { name: w.name })}</span><span className="flex items-center gap-1 truncate text-[11.5px] text-warn"><ShieldAlert size={12} />{label.startsWith("appr_") ? a.category : label}{other ? ` · ${floor.meta.title}` : ""}</span></span></div>
      {a.what && <pre className="mt-2 max-h-32 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-elev p-2.5 font-mono text-[11.5px]" dir="ltr">{a.what}</pre>}
      <div className="mt-2.5 flex gap-2"><Button variant="primary" className="flex-1" disabled={busy} onClick={() => answer(true)}>{t("approve")}</Button><Button className="flex-1" disabled={busy} onClick={() => answer(false)}>{t("deny")}</Button></div>
    </div>
  );
}

/* ---------- the thread ---------- */
const MARK_ICON = { plan: ClipboardList, return: Undo2, fixed: CheckCheck, check: ClipboardCheck, order: CornerDownRight };
const TALK = new Set(["message", "ask", "say", "return", "fixed", "check", "order", "plan", "meet", "decide", "user", "answer"]), PAPER = new Set(["handoff", "report", "made", "answer"]);

function rowsOf(floor, team, as, t) {
  const m = floor.meta, out = [], who = (id) => { const p = floor.people[id] || floor.left?.[id]; return p ? { ...whoIs(p, team, t, as), key: floor.people[id] ? keyOf(p) : "", model: p.model, steps: p.steps } : { name: endName(id, floor, team, t), look: 0, job: "", all: id === "all" }; };
  if (m.request || (m.kind === "chat" && m.title)) out.push({ id: "request", kind: "user", at: m.started - 0.5, text: m.request || m.title });
  for (const h of floor.handoffs) {
    const last = out[out.length - 1];
    if (h.from === "user") out.push({ ...h, kind: "user", to: who(h.to) });
    else if (h.kind === "assign") {
      const p = floor.people[h.to] || floor.left?.[h.to], row = { id: h.id, title: h.text || p?.title, brief: h.brief, plan: h.plan || [], who: who(h.to), state: p?.state, kind: p?.kind || "" };
      if (last?.kind === "assign" && h.at - last.at < 20) last.rows.push(row); else out.push({ id: h.id, kind: "assign", at: h.at, from: h.from, who: who(h.from), rows: [row] });
    } else if (h.kind === "made" && last?.kind === "made" && last.from === h.from && h.at - last.at < 90) { last.files = [...new Set([...last.files, ...h.files])]; if (h.text) last.notes = { ...last.notes, [h.files[0]]: h.text }; }
    else out.push({ ...h, who: who(h.from), other: h.to === "user" ? null : who(h.to), ...(h.kind === "made" && h.text ? { notes: { [h.files[0]]: h.text } } : {}) });
  }
  if (m.answer) out.push({ id: "answer", kind: "answer", at: m.ended, text: m.answer, from: m.run, who: { ...whoIs({ lead: true }, team, t), key: "lead" } });
  return out.sort((a, b) => a.at - b.at);
}

// an earlier answer of the chat has its own files and time; the newest one those of the floor
const gave = (r, floor, files) => (r.id === "answer" ? { files, took: floor.meta.ended - floor.meta.started } : { files: r.files || [], took: r.took || 0 });

// what the work gave: the newest result first, then every person with the files and the report, each file once
function Papers({ floor, rows, crew, files, onPerson }) {
  const t = useT(), sid = floor.meta.session, answer = rows.filter((r) => r.kind === "answer").at(-1), groups = new Map();
  for (const r of rows) {
    if (r.kind !== "made" && r.kind !== "report") continue;
    const k = r.who.name, g = groups.get(k) || { who: r.who, files: [], notes: {}, report: null }; // by name: a second request gives the same person a new key
    if (r.who.key) g.who = r.who;
    g.files = [...new Set([...g.files, ...(r.files || [])])]; Object.assign(g.notes, r.notes); if (r.kind === "report") g.report = r;
    groups.set(k, g);
  }
  if (!answer && !groups.size) return <p className="py-14 text-center text-[13px] text-muted">{t("ofc_papers_none")}</p>;
  const live = running(floor);
  return (
    <div className="flex flex-col gap-3 pt-3">
      {answer && <div className={live ? "order-last" : ""}><Result text={answer.text} {...gave(answer, floor, files)} sid={sid} who={answer.who} at={answer.at} /></div>}
      {[...groups.values()].map((g) => <Paper key={g.who.key || g.who.name} g={g} sid={sid} part={crew.find((p) => p.id === g.who.key)?.title} onPerson={onPerson} />)}
    </div>
  );
}
function Paper({ g, sid, part, onPerson }) {
  const t = useT(), [open, setOpen] = useState(false), title = part && part !== g.who.name ? niceTitle(part) : g.who.job;
  return (
    <section className="fade-in overflow-hidden rounded-2xl border border-line bg-elev">
      <div className="flex items-center gap-2.5 border-b border-line/60 px-3 py-2.5">
        <Face look={g.who.look} size={32} />
        <span className="min-w-0 flex-1 leading-snug"><span className="block truncate text-[13px] font-semibold">{g.who.name}</span>{title && <span className="block truncate text-[11.5px] text-muted" dir="auto">{title}</span>}</span>
        <span className="shrink-0 text-[11.5px] tabular-nums text-subtle">{t("files_n", { n: g.files.length })}</span>
      </div>
      {g.files.length > 0 && <FileList files={g.files} notes={g.notes} sid={sid} max={5} />}
      {g.report && <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex w-full items-center gap-2 border-t border-line/60 px-3 py-2.5 text-start text-[12.5px] font-medium text-accent hover:bg-hover"><ClipboardCheck size={14} /><span className="flex-1">{t("team_report")}</span><ChevronDown size={14} className={`transition ${open ? "rotate-180" : ""}`} /></button>}
      {open && <div className="fade-in border-t border-line/60 bg-panel/60 p-2.5"><Report text={g.report.text} files={[]} sid={sid} who={g.who} at={g.report.at} onSteps={onPerson && g.who.key ? () => onPerson(g.who.key) : null} /></div>}
    </section>
  );
}

const THREAD_PAGE = 60;
const NONE = [];
function Thread({ floor, away = NONE, team, as, filter, onPerson }) {
  const t = useT(), sid = floor.meta.session, live = running(floor);
  const all = useMemo(() => rowsOf(floor, team, as, t).filter((r) => filter === "all" || (filter === "talk" ? TALK : PAPER).has(r.kind)), [floor, team, as, filter, t]), [shown, setShown] = useState(THREAD_PAGE), rows = all.slice(-shown);
  const crew = useMemo(() => crewOf(floor, team, t, as), [floor, team, as, t]);
  const files = useMemo(() => [...new Set(crew.flatMap((p) => p.files))], [crew]);
  const sit = live && floor.meta.gather?.length ? [team?.lead, ...[...(team?.people || []), ...(floor.meta.guests || [])].filter((p) => floor.meta.gather.includes(p.id))].filter(Boolean) : null; // the opening: the lead plans, the team is there
  if (filter === "files") return <Papers floor={floor} rows={all} crew={crew} files={files} team={team} onPerson={onPerson} />;
  const busy = live && !sit ? crew.filter((p) => p.state === "working" && !away.includes(p.id) && !p.meet && !(p.lead && p.act !== "check" && crew.some((x) => !x.lead && x.state === "working"))) : [];
  return (
    <Open.Provider value={onPerson}>
      {all.length > shown && <button type="button" onClick={() => setShown(shown + THREAD_PAGE)} className="mx-auto mb-1 block rounded-full bg-hover px-3.5 py-1.5 text-[12px] font-medium text-muted hover:text-fg">{t("load_older")}</button>}
      {rows.map((r, i) => {
        const prev = rows[i - 1], first = !prev || prev.from !== r.from || prev.to !== r.to || r.at - prev.at > 150 || r.kind !== prev.kind;
        if (r.kind === "user") return <Mine key={r.id} r={r} floor={floor} />;
        if (r.kind === "assign") return <Bubble key={r.id} who={r.who} at={r.at} bare label={<><Users size={12} />{t("ofc_gave_out", { n: r.rows.length })}</>}><Assigned rows={r.rows} /></Bubble>;
        if (r.kind === "handoff") return <Passed key={r.id} a={r.who} b={r.other || r.who} files={r.files} sid={sid} at={r.at} />;
        if (r.kind === "made") return <Bubble key={r.id} who={r.who} at={r.at} first={first} bare label={<><FileCheck2 size={12} />{t("ofc_made")}</>}><div className="overflow-hidden rounded-2xl border border-line bg-elev"><FileList files={r.files} notes={r.notes} sid={sid} max={4} /></div></Bubble>;
        if (r.kind === "plan") return <Bubble key={r.id} who={r.who} at={r.at} to={r.other} bare><PlanCard text={r.text} floor={floor} team={team} sid={sid} at={r.at} /></Bubble>;
        if (r.kind === "meet") return <div key={r.id} className="fade-in mt-5 rounded-2xl bg-accent-soft/60 px-3.5 py-3"><div className="flex items-center gap-2 text-[13px] font-semibold text-accent"><MessagesSquare size={15} />{t("ofc_meeting")}<span className="ms-auto text-[11px] font-normal tabular-nums text-subtle">{clockAt(r.at)}</span></div><div className="mt-1 text-[13px] leading-relaxed" dir="auto">{r.open ? t("ofc_opening") : r.title || <Words text={r.text} lines={4} />}</div></div>;
        if (r.kind === "decide") return <Bubble key={r.id} who={r.who} at={r.at} first={first} tone="decide" label={<><Gavel size={12} />{t("ofc_decision")}</>}><Words text={r.text} sid={sid} /></Bubble>;
        if (r.kind === "answer") return <Bubble key={r.id} who={r.who} at={r.at} bare><Result text={r.text} {...gave(r, floor, files)} sid={sid} who={r.who} at={r.at} /></Bubble>;
        if (r.kind === "report") return <Bubble key={r.id} who={r.who} at={r.at} first={first} bare><Report text={r.text} files={r.files} sid={sid} who={r.who} at={r.at} onSteps={onPerson && r.who.key ? () => onPerson(r.who.key) : null} /></Bubble>;
        if (MARKS[r.kind]) { const I = MARK_ICON[r.kind]; return <Bubble key={r.id} who={r.who} at={r.at} to={r.other} tone={r.kind} label={<><I size={12} />{t(MARKS[r.kind][0])}</>}><Words text={r.text} sid={sid} lines={6} />{r.files?.length > 0 && <div className="mt-2 border-t border-line/60 pt-2"><Files files={r.files} sid={sid} max={4} /></div>}</Bubble>; }
        const ask = r.kind === "ask", other = r.by && r.by !== r.who.model;
        return <Bubble key={r.id} who={r.who} at={r.at} first={first || ask} to={ask || !r.other ? null : r.other} you={r.to === "user"} tone={ask ? "ask" : r.other && r.kind !== "say" ? "team" : ""} label={ask ? <><HelpCircle size={12} />{t("ofc_asks", { name: r.other?.name || t("office_you") })}</> : null} foot={r.state ? <Fate state={r.state} react={r.react} who={r.other?.name} /> : other ? t("ofc_by", { model: shortModel(r.by) }) : null}><Words text={r.text} sid={sid} lines={r.other ? 4 : 10} /></Bubble>;
      })}
      {(floor.meta.approvals || []).map((a) => <Ask key={a.approval_id} floor={floor} a={a} team={team} />)}
      {crew.filter((p) => p.typing).map((p) => <Typing key={`t${p.id}`} who={p} />)}
      {sit && <div className="fade-in mt-3 flex items-center gap-2.5 rounded-2xl bg-accent-soft/60 px-3 py-2 text-[12px] text-accent"><span className="flex -space-x-1.5 rtl:space-x-reverse">{sit.map((p, i) => <Face key={p.id || i} look={p.look} size={24} ring />)}</span><Dots />{t("ofc_opening_now")}</div>}
      {live && crew.some((p) => p.meet) && <div className="fade-in mt-3 flex items-center gap-2.5 rounded-2xl bg-accent-soft/60 px-3 py-2 text-[12px] text-accent"><span className="flex -space-x-1.5 rtl:space-x-reverse">{crew.filter((p) => p.meet).map((p) => <Face key={p.id} look={p.look} size={24} ring />)}</span><Dots />{t("office_act_meet")}</div>}
      {busy.length > 0 && <div className="fade-in mt-4 divide-y divide-line/70 overflow-hidden rounded-2xl border border-line">{busy.map((p) => (
        <button key={p.id} type="button" disabled={!onPerson} onClick={() => onPerson(p.id)} title={t("ofc_open_flow", { name: p.name })} className="flex w-full items-center gap-2 px-2.5 py-1.5 text-start text-[12px] text-muted enabled:hover:bg-hover">
          <Face look={p.look} size={22} /><span className="shrink-0 font-medium text-fg">{p.name}</span><span className="min-w-0 flex-1 truncate" dir="auto">{tagOf(p, t)}</span><Loader2 size={12} className="shrink-0 animate-spin text-accent motion-reduce:animate-none" /><ChevronRight size={13} className="shrink-0 text-subtle rtl:rotate-180" />
        </button>))}</div>}
      {!live && !floor.meta.answer && floor.meta.ended > 0 && <Line>{t(`office_end_${["ok", "budget", "cancelled"].includes(floor.meta.status) ? floor.meta.status : "error"}`)}</Line>}
    </Open.Provider>
  );
}

/* ---------- nothing running: the lead says hello ---------- */
const TRY = ["website", "research", "social", "content", "fix"];
function Hello({ team, onTry, onDemo, tasks, onOpen }) {
  const t = useT(), lead = whoIs({ lead: true }, team, t), now = Date.now() / 1000;
  const last = Object.values(tasks).filter((x) => x.ended && x.session).sort((a, b) => b.ended - a.ended).slice(0, 4);
  return (
    <>
      <Bubble who={lead} at={now}>{t("ofc_hello")}</Bubble>
      <Bubble who={lead} at={now} first={false}>
        <p className="mb-2 text-[12.5px] font-medium">{t("ofc_try")}</p>
        <div className="space-y-1.5">{TRY.map((id) => { const w = team?.works.find((x) => x.id === id); return w && (
          <button key={id} type="button" onClick={() => onTry(id, t(`ofk_${id}_try`))} className="flex w-full items-center gap-3 rounded-2xl bg-elev px-2.5 py-2 text-start shadow-sm transition hover:-translate-y-px hover:shadow-md motion-reduce:transform-none"><Mark icon={w.icon} color={roleOf(team, w.roles[0])?.color} size={36} /><span className="min-w-0 flex-1"><span className="block text-[13px] font-medium leading-snug">{t(`ofk_${id}_try`)}</span><span className="block truncate text-[11.5px] text-subtle">{w.roles.map((r) => roleName(roleOf(team, r), t)).join(", ")}</span></span></button>); })}</div>
      </Bubble>
      {onDemo && <button type="button" onClick={onDemo} className="ms-[46px] mt-3 flex items-center gap-2 rounded-full border border-line px-3 py-1.5 text-[12.5px] text-muted hover:border-accent hover:text-accent"><Play size={13} />{t("ofc_demo")}</button>}
      {last.length > 0 && <><Line>{t("ofc_last_tasks")}</Line><div className="space-y-1">{last.map((x) => <button key={x.id} type="button" onClick={() => onOpen(x)} className="flex w-full items-center gap-2.5 rounded-xl px-2 py-1.5 text-start hover:bg-hover"><span className={`grid h-6 w-6 shrink-0 place-items-center rounded-full ${x.state === "done" ? "bg-ok/15 text-ok" : "bg-hover text-subtle"}`}>{x.state === "done" ? <Check size={13} /> : <Square size={10} />}</span><span className="min-w-0 flex-1 truncate text-[13px]" dir="auto">{x.title}</span><span className="shrink-0 text-[11px] text-subtle">{clockAt(x.ended)}</span></button>)}</div></>}
    </>
  );
}

/* ---------- writing: a new job for the team, or a word to somebody at work ---------- */
export function Writer({ floor, crew, able, onStarted, draft }) {
  const t = useT(), st = useStore.getState(), team = useStore((s) => s.office.team);
  const [text, setText] = useState(""), [cast, setCast] = useState(NOBODY), [to, setTo] = useState("lead"), [chosen, setFresh] = useState(null);
  const [open, setOpen] = useState(""), [busy, setBusy] = useState(false), box = useRef(null);
  // a word to this team (answered at once, also when the work is over) or a new job for it
  const talks = floor && floor.meta.kind === "chat" && !floor.meta.past, live = talks && running(floor), fresh = chosen ?? !live, here = talks && !fresh, fid = floor?.meta.id;
  useEffect(() => { setFresh(null); setTo("lead"); }, [fid]);
  const model = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  useEffect(() => { if (draft?.text) { setText(draft.text); setCast(draft.cast || NOBODY); setFresh(true); box.current?.focus(); } }, [draft]);
  const ears = [{ id: "lead", name: team?.lead?.name, look: team?.lead?.look, job: t("office_lead") }, ...((crew || []).length > 1 ? [{ id: "all", name: t("team_to_all"), all: true }] : []), ...(crew || []).filter((p) => !p.lead)];
  const ear = ears.find((x) => x.id === to) || ears[0];
  const send = async (how) => {
    const s = text.trim();
    if (!s || busy) return;
    if (!here && !model) return st.notify(t("select_model"), "warn");
    setBusy(true);
    try {
      if (here) {
        await api.post("/api/office/tell", { floor: floor.meta.id, id: ear.card || ear.id, text: s });
        setFresh(false);
      } else {
        const r = await api.post("/api/office/tasks", { text: s, ...cast, model: st.currentModel(), lang: st.prefs.lang, start: how === "board" ? "" : "queue" });
        if (r.state === "running") onStarted(r); else st.notify(t(r.state === "queued" ? "ofc_queued" : "ofc_on_board"), "ok");
        setCast(NOBODY); setFresh(null);
      }
      setText("");
    } catch (e) { say(e); } finally { setBusy(false); }
  };
  const pill = "flex h-8 min-w-0 items-center gap-1.5 rounded-full px-2.5 text-[12.5px] transition";
  return (
    <div className="rounded-[22px] border border-line bg-elev p-2 shadow-sm transition focus-within:border-accent">
      {talks && <div className="mb-1 flex w-fit rounded-full bg-hover p-0.5 text-[12px]">{[[false, "office_this_task"], [true, "office_new_task"]].map(([v, k]) => <button key={k} type="button" onClick={() => setFresh(v)} aria-pressed={fresh === v} className={`rounded-full px-3 py-1 ${fresh === v ? "bg-elev font-medium shadow-sm" : "text-muted"}`}>{t(k)}</button>)}</div>}
      {!here && <CrewLine value={cast} onOpen={() => setOpen("crew")} onClear={() => setCast(NOBODY)} />}
      <textarea ref={box} value={text} onChange={(e) => setText(e.target.value)} rows={1} placeholder={here ? t("ofc_ask_ph", { name: ear.name }) : t("office_new_ph")} aria-label={here ? t("ofc_ask_ph", { name: ear.name }) : t("office_new_ph")}
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); } }}
        className="max-h-40 min-h-9 w-full !resize-none bg-transparent px-2 py-1.5 text-[14px] outline-none placeholder:text-subtle [field-sizing:content]" />
      <div className="@container"><div className="flex items-center gap-1">
        {here ? (
          <div className="relative min-w-0">
            <button type="button" onClick={() => setOpen(open === "to" ? "" : "to")} className={`${pill} bg-hover`}>{ear.all ? <Users size={14} /> : <Face look={ear.look} size={20} />}<span className="truncate">{ear.name}</span><ChevronDown size={13} className="shrink-0" /></button>
            {open === "to" && <Popover onClose={() => setOpen("")} className="bottom-full start-0 mb-1.5 w-64">{ears.map((x) => <button key={x.id} type="button" onClick={() => { setTo(x.id); setOpen(""); box.current?.focus(); }} className="flex w-full items-center gap-2.5 rounded-lg px-2 py-1.5 text-start hover:bg-hover">{x.all ? <span className="grid h-7 w-7 place-items-center rounded-full bg-hover"><AtSign size={14} /></span> : <Face look={x.look} size={28} />}<span className="min-w-0 flex-1 leading-tight"><span className="block truncate text-[13px]">{x.name}</span><span className="block truncate text-[11px] text-subtle">{x.job}</span></span>{to === x.id && <Check size={14} className="text-accent" />}</button>)}</Popover>}
          </div>
        ) : <>
          <button type="button" onClick={() => setOpen("crew")} title={t("ofc_work")} className={`${pill} shrink-0 ${cast.who.length || cast.work ? "bg-accent-soft text-accent" : "bg-hover text-muted hover:text-fg"}`}><Users size={14} className="shrink-0" /><span className="truncate">{cast.who.length ? t("team_mode_selected", { n: cast.who.length }) : t("ofc_work")}</span></button>
          <button type="button" onClick={() => setOpen("time")} title={t("ofc_when_time")} className="grid h-8 w-8 shrink-0 place-items-center rounded-full text-muted hover:bg-hover"><CalendarClock size={15} /></button>
          <button type="button" disabled={!text.trim() || busy} onClick={() => send("board")} title={t("ofc_when_board")} className="grid h-8 w-8 shrink-0 place-items-center rounded-full text-muted hover:bg-hover disabled:opacity-40"><ClipboardList size={15} /></button>
        </>}
        <span className="flex-1" />
        {!here && <><span className="min-w-0 shrink overflow-visible"><ModelPicker /></span><EffortMenu /></>}
        <button type="button" disabled={!text.trim() || busy} onClick={() => send()} title={t("send")} aria-label={t("send")} className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-accent text-accent-fg transition hover:opacity-90 disabled:opacity-35">{busy ? <Loader2 size={16} className="animate-spin" /> : <SendHorizontal size={16} className="rtl:rotate-180" />}</button>
      </div></div>
      {open === "crew" && <Modal title={t("ofc_pick_work")} width="max-w-2xl" onClose={() => setOpen("")} footer={<Button variant="primary" onClick={() => setOpen("")}>{t("ofc_ready")}</Button>}><Crew value={cast} onChange={setCast} able={able} /></Modal>}
      {open === "time" && <TaskDialog preset={{ text, cast, when: "auto" }} able={able} onClose={() => { setOpen(""); setText(""); }} />}
    </div>
  );
}

/* ---------- the whole chat ---------- */
export default function Chat({ floor, walking = NONE, team, others, able, onStarted, onOpenTask, onDemo, onPerson, demo, jobs, at, onJob, listing, setList, onPast }) {
  const t = useT(), st = useStore.getState(), tasks = useStore((s) => s.office.tasks);
  const seen = useSeen(jobs), shut = useCallback(() => setList(false), [setList]);
  const asked = others.length, news = asked || jobs.filter((j) => !isAt(j, at) && isNew(j, seen)).length, pickJob = (id) => { setList(false); onJob(id); };
  const [filter, setFilter] = useState("all"), [draft, setDraft] = useState(null), [away, setAway] = useState(false);
  const list = useRef(null), stick = useRef(true), fid = floor?.meta.id;
  const as = floor?.meta.task ? tasks[floor.meta.task]?.as : undefined;
  const crew = useMemo(() => (floor ? crewOf(floor, team, t, as) : []), [floor, team, as, t]);
  useLayoutEffect(() => { stick.current = true; setAway(false); setFilter("all"); }, [fid]); // another task: its whole talk (finding 1328)
  useLayoutEffect(() => { const el = list.current; if (el && stick.current && floor) el.scrollTop = el.scrollHeight; }, [floor, filter]);
  useLayoutEffect(() => { if (filter === "files" && list.current) list.current.scrollTop = 0; }, [filter]);
  const scrolled = () => { const el = list.current, end = el.scrollHeight - el.scrollTop - el.clientHeight < 80; stick.current = end; setAway(!end); };
  const live = floor && running(floor), n = (floor?.handoffs || []).length;
  const said = useMemo(() => (floor?.handoffs || []).filter((h) => TALK.has(h.kind) && !["plan", "meet"].includes(h.kind)).length, [floor]), papers = useMemo(() => (floor ? madeOf(floor).size : 0), [floor]);
  return (
    <section className="flex min-h-0 min-w-0 flex-1 flex-col bg-panel" aria-label={t("ofc_chat")}>
      <header className="flex shrink-0 items-center gap-2.5 border-b border-line px-3 py-2.5">
        <button type="button" disabled={demo} onClick={() => setList(!listing)} aria-expanded={listing} title={demo ? undefined : t("ofc_jobs_open")} className="group -my-1 -ms-1 flex min-w-0 flex-1 items-center gap-2.5 rounded-xl p-1 text-start enabled:hover:bg-hover">
          <span className="relative grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent"><MessagesSquare size={18} />{!listing && news > 0 && <span className={`absolute -end-1 -top-1 grid h-4 min-w-4 place-items-center rounded-full px-1 text-[10px] font-semibold leading-none ring-2 ring-panel ${asked ? "bg-warn text-white" : "bg-accent text-accent-fg"}`}>{news}</span>}</span>
          <span className="min-w-0 flex-1 leading-tight">
            <span className="flex items-center gap-1"><h2 className="truncate text-[14px] font-semibold" dir="auto">{listing ? t("ofc_jobs") : floor ? floor.meta.title || t("office_untitled") : t("office_new_task")}</h2>{!demo && <ChevronDown size={15} className={`shrink-0 text-subtle transition-transform group-hover:text-fg motion-reduce:transition-none ${listing ? "rotate-180" : ""}`} />}</span>
            {listing ? <span className="mt-0.5 block truncate text-[11.5px] text-muted">{t("ofc_jobs_n", { n: jobs.length })}</span> : <div className="mt-0.5 flex items-center gap-1.5 text-[11.5px] text-muted">{floor ? <><span className={`h-1.5 w-1.5 rounded-full ${live ? "animate-pulse bg-ok" : "bg-subtle"}`} />{(demo || !live) && <span className="truncate">{demo ? t("ofc_demo_on") : t(`office_end_${["ok", "budget", "cancelled"].includes(floor.meta.status) ? floor.meta.status : "error"}`)} ·</span>}<span className="shrink-0 whitespace-nowrap"><Elapsed from={floor.meta.started} to={floor.meta.ended} /></span>{floor.meta.todo_all > 0 && <span className="truncate">· {t("office_todos", { a: floor.meta.todo_done, b: floor.meta.todo_all })}</span>}</> : <span className="truncate">{t("ofc_people_n", { n: (team?.people || []).filter((p) => p.on).length + 1 })}</span>}</div>}
          </span>
        </button>
        <span className="flex shrink-0 -space-x-2 rtl:space-x-reverse">{(floor ? crew : [whoIs({ lead: true }, team, t), ...(team?.people || []).filter((p) => p.on)]).slice(0, 3).map((p, i) => <Face key={p.id || i} look={p.look} size={26} ring />)}</span>
        {live && !demo && floor.meta.kind === "chat" && <button type="button" onClick={() => api.post(`/api/runs/${floor.meta.run}/cancel`).catch(say)} title={t("office_stop_task")} className="rounded-lg p-1.5 text-danger hover:bg-hover"><Square size={14} /></button>}
        {floor?.meta.session && !demo && <button type="button" onClick={() => st.openSession(floor.meta.session)} title={t("office_open_chat")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><ExternalLink size={15} /></button>}
      </header>
      {listing ? <Jobs jobs={jobs} now={at} onPick={pickJob} onNew={() => pickJob("")} onPast={onPast} onClose={shut} /> : <>
      {live && floor.meta.todo_all > 0 && <div className="h-0.5 shrink-0 bg-hover"><div className="h-full bg-accent transition-[width] duration-500" style={{ width: `${(100 * floor.meta.todo_done) / floor.meta.todo_all}%` }} /></div>}
      {floor && n > 3 && <div className="shrink-0 px-3 pb-1 pt-2.5"><div className="flex rounded-xl bg-hover p-0.5 text-[12px]">{[["all", "ofc_f_all", LayoutList, 0], ["talk", "ofc_f_talk", MessagesSquare, said], ["files", "ofc_f_files", FilesIcon, papers]].map(([id, k, I, c]) => <button key={id} type="button" aria-pressed={filter === id} onClick={() => { stick.current = id !== "files"; setFilter(id); }} title={t(k)} className={`flex h-8 min-w-0 flex-1 items-center justify-center gap-1.5 rounded-[10px] px-2 transition ${filter === id ? "bg-elev font-medium text-fg shadow-sm" : "text-muted hover:text-fg"}`}><I size={13} className="shrink-0" /><span className="truncate">{t(k)}</span>{c > 0 && <span className="shrink-0 text-[11px] font-normal tabular-nums text-subtle">{c}</span>}</button>)}</div></div>}
      <div className="relative min-h-0 flex-1">
        <div ref={list} onScroll={scrolled} className="h-full overflow-y-auto overscroll-contain px-3 pb-3">
          {others.map(({ f, a }) => <Ask key={a.approval_id} floor={f} a={a} team={team} other />)}
          {floor ? <Thread floor={floor} away={walking} team={team} as={as} filter={filter} onPerson={onPerson} /> : <Hello team={team} tasks={tasks} onOpen={onOpenTask} onDemo={onDemo} onTry={(work, text) => setDraft({ text, cast: { ...NOBODY, work, ...pickCast(work, team, able) } })} />}
        </div>
        {away && <button type="button" onClick={() => { const el = list.current; el.scrollTo({ top: el.scrollHeight, behavior: "smooth" }); }} title={t("ofc_newest")} className="absolute bottom-3 end-4 grid h-9 w-9 place-items-center rounded-full border border-line bg-elev shadow-lg hover:bg-hover"><ArrowDown size={16} /></button>}
      </div>
      {!demo && <div className="shrink-0 px-2 pb-2 pt-1 sm:px-3 sm:pb-3"><Writer floor={floor} crew={crew} able={able} onStarted={onStarted} draft={draft} /></div>}
      </>}
    </section>
  );
}
const pickCast = (work, team, able) => { const c = castFor(team.works.find((w) => w.id === work), team, able); return { who: c.who, as: c.as }; };
