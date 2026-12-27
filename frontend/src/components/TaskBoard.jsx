import { memo, useLayoutEffect, useRef, useState } from "react";
import { AlertCircle, ArrowRight, Ban, Building2, Circle, CheckCircle2, ChevronDown, ChevronRight, Clock, FileCode2, ListChecks, Loader2, MessagesSquare, Users } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { formatTokens } from "../lib/fileTypes";
import { MARKS, niceTitle, whoIs } from "../office/state";
import { fmtDur } from "./ActivityTrace";
import { Face, McpTags, SkillTags, clockAt } from "./office/bits";
import { CardSteps } from "./office/Steps";
import { Fate, Quote, Words, fateOf } from "./office/Talk";
import { Modal } from "./ui";

const STATE = {
  queued: [Clock, "text-subtle", "team_queued"], running: [Loader2, "text-accent", "team_running"],
  done: [CheckCircle2, "text-ok", "team_done"], error: [AlertCircle, "text-danger", "team_error"],
  skipped: [Ban, "text-subtle", "team_skipped"], stopped: [Ban, "text-subtle", "team_stopped"],
};
const WAIT = { approval: "office_wait_approval", limit: "office_wait_limit", provider: "office_wait_provider", reply: "office_wait_reply", fix: "office_wait_fix" }; // why a member that runs does nothing

const SETTLED = { verified: ["text-ok", "team_verified"], fixed: ["text-warn", "team_fixed"] };

const whoOf = (c, team, t) => whoIs({ id: c.id || c.title, model: c.model, person: c.person, title: c.title, name: c.name, look: c.look }, team, t);
const lookOf = (c, team, t) => whoOf(c, team, t).look;
const nameOf = (c, team, t) => (c.person || c.name ? whoOf(c, team, t).name : ""); // older tasks have the part's title only

function Member({ c, staged, look, name, onOpen }) {
  const t = useT();
  const [Icon, color, key] = WAIT[c.waiting] && c.state === "running" ? [Clock, "text-warn", WAIT[c.waiting]] : STATE[c.stopped ? "stopped" : c.state] || STATE.queued;
  // one or two words, the same as over the person's head in the office: what exactly it does stands in its steps
  const act = c.state !== "running" ? "" : c.handed ? "report" : c.doing ? (c.doing === "thinking" ? "think" : "write") : c.act || "think";
  return (
    <div className="flex min-w-0 flex-col rounded-xl border border-line bg-bg p-2.5 sm:last:odd:col-span-2">
      <button type="button" onClick={() => onOpen("steps")} className="group flex w-full min-w-0 items-center gap-2.5 text-start">
        <Face look={look} size={32} />
        <span className="min-w-0 flex-1 leading-tight">
          <span className="flex min-w-0 items-center gap-1.5"><span className={`${name ? "shrink-0" : "truncate"} text-[13px] font-medium group-hover:text-accent`}>{name || niceTitle(c.title)}</span>{name && <span className="min-w-0 truncate text-[12px] text-muted" title={c.title}>{niceTitle(c.title)}</span>}{c.kind && <span className="shrink-0 rounded-md bg-accent-soft px-1.5 text-[10.5px] font-medium leading-[1.55] text-accent">{t(`kind_${c.kind}`)}</span>}{staged && <span className="shrink-0 text-[10.5px] text-subtle">{t("team_stage", { n: c.stage })}</span>}</span>
          <span className="mt-0.5 block truncate text-[11px] text-subtle">{c.model ? <span className="font-mono" title={c.model}>{c.model}</span> : c.state === "queued" && c.after?.length > 0 ? <span title={c.after.join(", ")}>{t("team_waits", { list: c.after.join(", ") })}</span> : "—"}</span>
        </span>
        <span className={`flex shrink-0 items-center gap-1 self-start text-[11px] ${color}`}><Icon size={13} className={c.state === "running" && !WAIT[c.waiting] ? "animate-spin motion-reduce:animate-none" : ""} />{t(key)}</span>
      </button>
      {act && !WAIT[c.waiting] && <div className="mt-1.5 rounded-lg bg-hover/70 px-2 py-1 text-[11px] font-medium text-accent">{t(`office_act_${act}`)}</div>}
      {c.files?.length > 0 && <div className="mt-1.5 flex flex-wrap gap-1">{c.files.slice(0, 6).map((f) => <span key={f} title={f} className="flex max-w-full items-center gap-1 rounded-md bg-hover px-1.5 py-0.5 font-mono text-[10.5px] text-muted"><FileCode2 size={10} className="shrink-0" /><span className="truncate">{f}</span></span>)}</div>}
      <div className="mt-auto flex flex-wrap items-center gap-x-2 gap-y-0.5 pt-1.5 text-[11px] text-muted">
        <SkillTags names={c.skill} />
        <McpTags names={c.mcp} />
        {c.steps > 0 && <button type="button" onClick={() => onOpen("steps")} className="flex shrink-0 items-center gap-0.5 font-medium text-accent hover:underline">{t("team_steps", { n: c.steps })}<ChevronRight size={11} className="rtl:rotate-180" /></button>}
        {c.report && <button type="button" onClick={() => onOpen("report")} className="flex shrink-0 items-center gap-0.5 font-medium text-accent hover:underline">{t("team_report")}<ChevronRight size={11} className="rtl:rotate-180" /></button>}
        {c.limit && <span className="shrink-0 rounded-md bg-amber-500/12 px-1.5 text-amber-700 dark:text-amber-400" title={t("team_step_limit_hint")}>{t("team_step_limit")}</span>}
        {c.context > 0 && <span className="shrink-0" title={t("team_tokens_hint")}>{t("team_tokens", { ctx: formatTokens(c.context), total: formatTokens(Math.max(c.tokens || 0, c.context)) })}</span>}
        {c.secs > 0 && <span className="shrink-0 tabular-nums">{fmtDur(t, c.secs * 1000)}</span>}
        {c.lessons?.length > 0 && <span className="shrink-0" title={t("team_lessons_hint")}>{t("team_lessons", { n: c.lessons.length })}</span>}
        {SETTLED[c.settled] && <span className={`shrink-0 font-medium ${SETTLED[c.settled][0]}`}>{t(SETTLED[c.settled][1])}</span>}
      </div>
    </div>
  );
}

// one member in a window of its own: every step, the part it was given, its report
function MemberDialog({ c, look, name, whom, tab, onTab, onClose }) {
  const t = useT(), tabs = [["steps", "ofc_tab_flow"], ...(c.task ? [["task", "office_task"]] : []), ...(c.report ? [["report", "team_report"]] : [])];
  return (
    <Modal width="max-w-2xl" onClose={onClose} title={<span className="flex items-center gap-2.5"><Face look={look} size={34} /><span className="min-w-0 leading-tight"><span className="block truncate">{name ? `${name} · ${niceTitle(c.title)}` : niceTitle(c.title)}</span><span className="block truncate font-mono text-[11px] font-normal text-subtle">{c.model}</span></span></span>}>
      <nav className="sticky -top-5 z-[2] -mx-5 -mt-5 mb-3 flex gap-1 border-b border-line bg-elev px-5 pt-1.5">{tabs.map(([id, k]) => <button key={id} type="button" aria-pressed={tab === id} onClick={() => onTab(id)} className={`-mb-px border-b-2 px-2.5 py-2 text-[13px] ${tab === id ? "border-accent font-medium" : "border-transparent text-muted hover:text-fg"}`}>{t(k)}</button>)}</nav>
      {tab === "steps" && <CardSteps id={c.id} n={c.steps} live={c.state === "running"} name={whom} />}
      {tab === "task" && <div className="doc-md" dir="auto"><Quote text={c.task} /></div>}
      {tab === "report" && <div className="doc-md" dir="auto"><Quote text={c.report} /></div>}
    </Modal>
  );
}

const TASK = { done: [CheckCircle2, "text-ok"], in_progress: [Loader2, "animate-spin text-accent"], waiting: [Clock, "text-subtle"], failed: [Ban, "text-danger"] };

function Messages({ rows: all, members, team, onOpen }) {
  const rows = all.filter((x) => !x.re); // an answer stands under the message it belongs to
  const t = useT(), [open, setOpen] = useState(true), box = useRef(null), end = useRef(true);
  useLayoutEffect(() => { const el = box.current; if (el && end.current) el.scrollTop = el.scrollHeight; }, [rows.length, open]);
  // the lead is no card of the board: its face and name open its detail in the office (user, 2026-12-27; finding 1430)
  const lead = () => { const sid = useStore.getState().sessionId; useStore.setState({ view: "office", officeFloor: sid ? `talk:${sid}` : "", officeWho: "lead" }); };
  const by = (name) => members.find((m) => m.title === name), name = (x) => (x === "all" ? t("team_to_all") : x === "user" ? t("office_you") : x === "lead" ? team?.lead?.name || t("office_lead") : by(x) ? nameOf(by(x), team, t) || niceTitle(x) : x);
  return (
    <section className="mt-2 overflow-hidden rounded-xl border border-line bg-bg">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex w-full items-center gap-1.5 px-3 py-2 text-start text-xs font-medium text-muted hover:bg-hover"><MessagesSquare size={13} />{t("team_messages")}<span className="rounded-full bg-hover px-1.5 text-[10.5px] tabular-nums">{rows.length}</span><ChevronDown size={13} className={`ms-auto transition ${open ? "rotate-180" : ""}`} /></button>
      {open && <div ref={box} onScroll={(e) => { const el = e.currentTarget; end.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40; }} className="max-h-80 overflow-y-auto overscroll-contain border-t border-line/70 px-3 pb-3">
        {rows.map((x, i) => {
          const prev = rows[i - 1], first = !prev || prev.from !== x.from || prev.to !== x.to || x.kind || prev.kind || x.ts - prev.ts > 150, m = by(x.from), text = String(x.text || "");
          if (x.user) return <div key={x.id || i} className="mt-3 flex flex-col items-end"><span className="mb-0.5 flex items-center gap-1 pe-1 text-[11px] text-subtle"><ArrowRight size={10} className="rtl:rotate-180" />{name(x.to)}{x.ts > 0 && <span className="tabular-nums">· {clockAt(x.ts)}</span>}{!x.quiet && <span>· {t(x.read ? "team_read" : "team_unread")}</span>}</span><div className="max-w-[85%] rounded-2xl rounded-ee-md bg-accent-soft px-3 py-1.5 text-[12.5px] leading-relaxed [overflow-wrap:anywhere]" dir="auto"><Words text={text} lines={8} /></div></div>;
          return (
            <div key={x.id || i} className={`flex gap-2 ${first ? "mt-3" : "mt-1"}`}>
              <span className="w-[26px] shrink-0">{first && <button type="button" disabled={!m && x.from !== "lead"} onClick={() => (m ? onOpen(m) : lead())} className="rounded-full outline-none transition-transform duration-150 hover:scale-[1.07] focus-visible:ring-2 focus-visible:ring-accent/50 motion-reduce:transform-none"><Face look={m ? lookOf(m, team, t) : x.from === "lead" ? team?.lead?.look || 0 : 0} size={26} /></button>}</span>
              <div className="min-w-0 flex-1">
                {first && <div className="mb-0.5 flex min-w-0 items-center gap-1 text-[11.5px]"><button type="button" disabled={!m && x.from !== "lead"} onClick={() => (m ? onOpen(m) : lead())} className="shrink-0 font-semibold enabled:hover:text-accent">{name(x.from)}</button><ArrowRight size={10} className="shrink-0 text-subtle rtl:rotate-180" /><span className="truncate text-muted">{name(x.to)}</span>{MARKS[x.kind] && <span className={`shrink-0 font-medium ${MARKS[x.kind][1]}`}>{t(MARKS[x.kind][0])}</span>}{x.ts > 0 && <span className="ms-auto shrink-0 tabular-nums text-subtle">{clockAt(x.ts)}</span>}</div>}
                <div className={`w-fit max-w-full rounded-2xl rounded-ss-md px-3 py-1.5 [overflow-wrap:anywhere] ${MARKS[x.kind] ? MARKS[x.kind][2] : x.to === "user" ? "bg-accent-soft/70" : "bg-hover"}`} dir="auto"><Words text={text} lines={3} /></div>
                {m && by(x.to) && <Fate state={fateOf(x)} react={x.react} who={name(x.to)} />}
              </div>
            </div>
          );
        })}
      </div>}
    </section>
  );
}

// Live task board of a parallel agent team (the 'team' step of a run).
function TaskBoard({ steps }) {
  const t = useT(), team = useStore((s) => s.office.team), [shown, setShown] = useState(null); // {id, tab}: the member that is open
  const step = [...(steps || [])].reverse().find((s) => s.kind === "team" && s.data?.members);
  if (!step) return null;
  const members = step.status === "running" ? step.data.members : step.data.members.map((m) => (["running", "queued"].includes(m.state) ? { ...m, state: "skipped", stopped: true, waiting: "", handed: false } : m)); // nobody works on after the task has ended
  const done = members.filter((m) => m.state === "done").length;
  const total = members.reduce((n, m) => n + (m.tokens || 0), 0);
  const staged = new Set(members.map((m) => m.stage || 1)).size > 1;
  const own = new Set(members.map((m) => m.title)), tasks = (step.data.tasks || []).filter((x) => !own.has(x.text)); // a part's own line says what its card says
  const open = shown && members.find((m) => m.id === shown.id);
  return (
    <div className="fade-in my-2 rounded-2xl border border-line bg-elev p-3">
      <div className="mb-2 flex items-center gap-1.5 text-[13px] font-semibold">
        <Users size={15} className="text-accent" />{t("team_board")}
        <span className="ms-auto text-xs font-normal text-muted">{total > 0 && `${t("team_total", { n: formatTokens(total) })} · `}{done}/{members.length}</span>
        <button onClick={() => useStore.setState({ view: "office", officeFloor: "" })} title={t("office_open")} className="rounded-lg p-1 text-muted hover:bg-hover hover:text-fg"><Building2 size={14} /></button>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">{members.map((c, i) => <Member key={c.id || i} c={c} staged={staged} look={lookOf(c, team, t)} name={nameOf(c, team, t)} onOpen={(tab) => setShown({ id: c.id, tab })} />)}</div>
      {tasks.length > 0 && (
        <section className="mt-2 rounded-xl border border-line bg-bg px-3 py-2">
          <div className="mb-1 flex items-center gap-1.5 text-xs font-medium text-muted"><ListChecks size={13} />{t("team_tasks")}<span className="rounded-full bg-hover px-1.5 text-[10.5px] tabular-nums">{tasks.filter((x) => x.status === "done").length}/{tasks.length}</span></div>
          <div className="gap-x-6 sm:columns-2">{tasks.map((x) => { const [I, tone] = TASK[x.status] || [Circle, "text-subtle"]; return (
            <div key={x.id} className="flex break-inside-avoid items-start gap-1.5 py-0.5 text-xs"><I size={13} className={`mt-px shrink-0 ${tone}`} /><span className={`min-w-0 flex-1 ${x.status === "done" ? "text-muted line-through" : ""}`}>{x.text}</span>{x.owner && x.owner !== x.text && <span className="shrink-0 text-[11px] text-subtle">{x.owner}</span>}</div>); })}</div>
        </section>
      )}
      {step.data.messages?.length > 0 && <Messages rows={step.data.messages} members={members} team={team} onOpen={(m) => setShown({ id: m.id, tab: "steps" })} />}
      {open && <MemberDialog c={open} whom={(x) => { const m = members.find((k) => k.title === x); return m ? nameOf(m, team, t) || niceTitle(x) : x; }} look={lookOf(open, team, t)} name={nameOf(open, team, t)} tab={shown.tab} onTab={(tab) => setShown({ id: open.id, tab })} onClose={() => setShown(null)} />}
    </div>
  );
}

export default memo(TaskBoard);
