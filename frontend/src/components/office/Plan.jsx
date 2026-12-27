import { useMemo, useState } from "react";
import { Check, ChevronDown, FileText, FolderClosed, Scale } from "lucide-react";
import { fileType } from "../../lib/fileTypes";
import { useT } from "../../lib/store";
import { whoIs } from "../../office/state";
import { Modal } from "../ui";
import { Face, McpTags, RoleChip, SkillTags, openTaskFile } from "./bits";
import { Quote } from "./Talk";

// The file plan of a team and the task of one person: who writes what, what is there already, what was settled for each file.

const base = (f) => f.split("/").pop(), dir = (f) => f.split("/").slice(0, -1).join("/");

// the plan as the team got it (backend agents/fileplan.py whole()): "- **Name:** a, b" per person, then the lead's common words, in which
// a line that begins with a file of the plan opens what was settled for that file
export function readPlan(text) {
  const lines = String(text || "").split("\n"), own = [];
  let i = 0;
  for (; i < lines.length; i++) { const m = /^- \*\*(.+?):\*\* (.+)$/.exec(lines[i]); if (!m) break; own.push({ name: m[1], files: m[2].split(", ").map((f) => f.trim()).filter(Boolean) }); }
  const all = own.flatMap((o) => o.files), known = (f) => all.find((x) => x === f) || (all.filter((x) => x.endsWith(`/${f}`)).length === 1 ? all.find((x) => x.endsWith(`/${f}`)) : "");
  const common = [], rules = new Map();
  let at = "";
  for (const l of lines.slice(i)) {
    const m = /^\W{0,8}((?:[\w.-]+\/)*[\w-][\w.-]*\.\w{1,8})\b/.exec(l), f = m && known(m[1]);
    if (f && !rules.has(f)) { at = f; rules.set(f, [l.replace(/^\W{0,8}[\w./-]+[\])*:`]*\s*(\([^)]{1,24}\))?\s*[—–:-]*\s*/, "")]); } else if (at) rules.get(at).push(l); else common.push(l);
  }
  return { own, common: common.join("\n").trim(), rules: new Map([...rules].map(([f, x]) => [f, x.join("\n").trim()])) };
}
export const madeOf = (floor, since = 0) => new Set(floor.handoffs.filter((h) => h.kind === "made" && h.at >= since).flatMap((h) => h.files)); // since: of this plan, not of the task before
const planned = (floor) => floor.handoffs.filter((h) => h.kind === "plan");

export function FileRow({ f, note, sid, done, full, children }) { // children: what opens under it
  const type = fileType(f), I = type.icon || FileText, [open, setOpen] = useState(false), t = useT();
  return (
    <li>
      <div className="flex min-h-9 items-center gap-2.5 px-3 py-1.5">
        <I size={15} className="shrink-0" style={type.color ? { color: type.color } : undefined} />
        <button type="button" title={f} disabled={!sid || done === false} onClick={() => openTaskFile(sid, f)} className="min-w-0 flex-1 text-start leading-snug enabled:hover:text-accent">
          <span className="block truncate text-[12.5px] font-medium" dir="ltr">{base(f)}{full && dir(f) && <span className="ms-1.5 font-normal text-subtle">{dir(f)}</span>}</span>
          {note && <span className="block truncate text-[11.5px] text-muted" dir="auto" title={note}>{note}</span>}
        </button>
        {done !== undefined && <span title={t(done ? "ofc_duty_there" : "ofc_duty_open")} className={`grid h-4.5 w-4.5 shrink-0 place-items-center rounded-full ${done ? "bg-ok/15 text-ok" : "border border-line"}`}>{done && <Check size={11} strokeWidth={3} />}</span>}
        {children && <button type="button" aria-expanded={open} aria-label={t("ofc_plan_rules")} title={t("ofc_plan_rules")} onClick={() => setOpen(!open)} className="-me-1 rounded-md p-1 text-subtle hover:bg-hover hover:text-fg"><ChevronDown size={14} className={`transition ${open ? "rotate-180" : ""}`} /></button>}
      </div>
      {open && <div className="fade-in ofc-md mx-3 mb-2.5 rounded-xl bg-hover/60 px-3 py-2" dir="auto">{children}</div>}
    </li>
  );
}
// what was settled for all came as one block of text: a line for each sentence, as long as the writer made no list of it
export const lines = (s) => { const parts = /\n/.test(s.trim()) ? [] : s.trim().split(/(?<=[^\s\d]{2}[.;])\s+(?=[\p{Lu}\p{Lo}])|(?<=。)/u); return parts.length > 2 ? parts.map((x) => `- ${x.trim().replace(/;$/, "")}`).join("\n") : s; };
// files by their folder; one long list says nothing
export function FileList({ files, notes = {}, made, rules, sid, max = 0 }) {
  const t = useT(), [all, setAll] = useState(false), shown = max && !all ? files.slice(0, max) : files;
  const groups = useMemo(() => { const g = new Map(); for (const f of shown) g.set(dir(f), [...(g.get(dir(f)) || []), f]); return [...g]; }, [shown]);
  return (
    <div className="divide-y divide-line/60">
      {groups.map(([d, list]) => <div key={d || "."} className="py-0.5">{d && <div className="flex items-center gap-1.5 px-3 pt-1.5 text-[11px] text-subtle" dir="ltr"><FolderClosed size={11} />{d}</div>}
        <ul>{list.map((f) => <FileRow key={f} f={f} note={notes[f]} sid={sid} done={made ? made.has(f) : undefined}>{rules?.get(f) ? <Quote text={rules.get(f)} sid={sid} /> : null}</FileRow>)}</ul></div>)}
      {max > 0 && files.length > max && <button type="button" onClick={() => setAll(!all)} className="w-full px-3 py-2 text-start text-[12px] font-medium text-accent hover:bg-hover">{all ? t("ofc_less") : t("mcpf_more_files", { n: files.length - max })}</button>}
    </div>
  );
}

const Count = ({ a, b }) => <span className={`shrink-0 text-[11.5px] tabular-nums ${a >= b ? "text-ok" : "text-subtle"}`}>{a}/{b}</span>;

// in the chat: every person with the files, how many of them stand, and one button to what was settled for all
export function PlanCard({ text, floor, team, sid, at = 0 }) {
  const t = useT(), plan = useMemo(() => readPlan(text), [text]), made = useMemo(() => madeOf(floor, at), [floor, at]), [open, setOpen] = useState(""), [rules, setRules] = useState(false);
  const crew = [...Object.values(floor.left || {}), ...Object.values(floor.people)].map((p) => ({ ...whoIs(p, team, t), title: p.title }));
  const n = plan.own.reduce((k, o) => k + o.files.length, 0);
  if (!plan.own.length) return <div className="ofc-md rounded-2xl border border-line bg-elev px-3.5 py-2.5"><Quote text={text} sid={sid} /></div>;
  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-elev">
      <div className="flex items-center gap-2 border-b border-line px-3.5 py-2.5 text-[13px] font-semibold"><span className="flex-1">{t("ofc_files_plan")}</span><span className="text-[11.5px] font-normal tabular-nums text-subtle">{t("ofc_plan_sum", { p: plan.own.length, n })}</span></div>
      <div className="divide-y divide-line/60">{plan.own.map((o) => { const who = crew.find((c) => c.name === o.name || c.title === o.name), on = open === o.name; return (
        <div key={o.name}>
          <button type="button" aria-expanded={on} onClick={() => setOpen(on ? "" : o.name)} className="flex w-full items-center gap-2.5 px-3 py-2 text-start hover:bg-hover">
            <Face look={who?.look || 0} size={28} />
            <span className="min-w-0 flex-1 leading-snug"><span className="block truncate text-[12.5px] font-semibold" dir="auto">{o.name}</span><span className="block truncate text-[11.5px] text-muted" dir="ltr">{o.files.map(base).join(", ")}</span></span>
            <Count a={o.files.filter((f) => made.has(f)).length} b={o.files.length} /><ChevronDown size={14} className={`shrink-0 text-subtle transition ${on ? "rotate-180" : ""}`} />
          </button>
          {on && <div className="fade-in border-t border-line/60 bg-panel/60"><FileList files={o.files} made={made} rules={plan.rules} sid={sid} /></div>}
        </div>); })}</div>
      {(plan.common || plan.rules.size > 0) && <button type="button" onClick={() => setRules(true)} className="flex w-full items-center gap-2 border-t border-line px-3.5 py-2.5 text-start text-[12.5px] font-medium text-accent hover:bg-hover"><Scale size={14} />{t("ofc_plan_rules")}</button>}
      {rules && <Modal title={t("ofc_plan_rules")} sub={t("ofc_plan_sum", { p: plan.own.length, n })} width="max-w-3xl" onClose={() => setRules(false)}>
        <div className="space-y-3">
          {plan.common && <div className="doc-md tbl-fit text-[13.5px]" dir="auto"><Quote text={lines(plan.common)} sid={sid} /></div>}
          {plan.rules.size > 0 && <div className="overflow-hidden rounded-2xl border border-line"><ul className="divide-y divide-line/60">{[...plan.rules].map(([f, x]) => <FileRow key={f} f={f} full sid={sid} note={plan.own.find((o) => o.files.includes(f))?.name}><Quote text={x} sid={sid} /></FileRow>)}</ul></div>}
        </div></Modal>}
    </div>
  );
}

// the task of one person: what to do, which files, and what was settled for them
export function Duty({ person, task, floor, team }) {
  const t = useT(), sid = floor.meta.session;
  const { files, rules, at } = useMemo(() => {
    for (const h of planned(floor).reverse()) { const p = readPlan(h.text), o = p.own.find((x) => x.name === person.name || x.name === person.title); if (o) return { files: o.files, rules: p.rules, at: h.at }; }
    return { files: [], rules: new Map(), at: 0 };
  }, [floor, person.name, person.title]), made = useMemo(() => madeOf(floor, at), [floor, at]);
  const done = files.filter((f) => made.has(f)).length, waits = (person.after || []).map((id) => floor.people[id] || floor.left?.[id]).filter(Boolean).map((p) => whoIs(p, team, t));
  const head = "mb-1.5 flex items-center gap-1.5 px-0.5 text-[11.5px] font-medium text-subtle";
  return (
    <div className="space-y-4">
      <section>
        <div className="rounded-2xl border border-line bg-elev px-3.5 py-3">
          {person.title && person.title !== person.name && <div className="mb-1 text-[14px] font-semibold leading-snug" dir="auto">{person.title}</div>}
          <div className="ofc-md text-[13px] leading-relaxed" dir="auto"><Quote text={task || "—"} sid={sid} /></div>
          {(person.job && person.role || person.skill || person.mcp) && <div className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line/60 pt-2.5">{person.role && <RoleChip role={person.role} name={person.job} />}<SkillTags names={person.skill} /><McpTags names={person.mcp} /></div>}
        </div>
      </section>
      {waits.length > 0 && <section><h3 className={head}>{t("ofc_duty_after")}</h3><div className="flex flex-wrap gap-2">{waits.map((w) => <span key={w.name} className="flex items-center gap-1.5 rounded-full border border-line bg-elev py-1 pe-3 ps-1 text-[12.5px]"><Face look={w.look} size={22} />{w.name}</span>)}</div></section>}
      {files.length > 0 && <section>
        <h3 className={head}><FolderClosed size={13} /><span className="flex-1">{t("files")}</span><Count a={done} b={files.length} /></h3>
        <div className="overflow-hidden rounded-2xl border border-line bg-elev"><div className="h-1 bg-hover"><div className={`h-full transition-[width] duration-500 ${done === files.length ? "bg-ok" : "bg-accent"}`} style={{ width: `${(100 * done) / files.length}%` }} /></div><FileList files={files} made={made} rules={rules} sid={sid} /></div>
      </section>}
    </div>
  );
}
