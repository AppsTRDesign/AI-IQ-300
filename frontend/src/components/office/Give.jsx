import { useMemo, useState } from "react";
import { AlarmClock, BookmarkPlus, ChevronDown, Hand, Loader2, Repeat, SendHorizontal, UserPlus, X } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import { castFor, dutiesOf, roleName, roleOf, workName } from "../../office/state";
import Select from "../Select";
import { Button, Modal, Popover, Toggle, inputCls } from "../ui";
import { TriggerForm } from "../workflows/Form";
import { scheduleText, useModelOptions } from "../workflows/shared";
import { DateField } from "./Calendar";
import { Face, Mark, agentName, say } from "./bits";

// Giving the team a job: what kind of work it is puts the people together, every one of them with a role and its duties.

export const NOBODY = { work: "", who: [], as: {} };

const roleOptions = (team, t) => [{ value: "", label: t("ofc_no_role") }, ...(team?.roles || []).map((r) => ({ value: r.id, label: roleName(r, t), hint: dutiesOf(r, t)[0], icon: <Mark icon={r.icon} color={r.color} size={22} /> }))];
export function RoleSelect({ value, onChange, size, className }) {
  const t = useT(), team = useStore((s) => s.office.team), options = useMemo(() => roleOptions(team, t), [team, t]);
  return <Select value={value || ""} onChange={onChange} options={options} size={size} className={className} ariaLabel={t("ofc_role")} searchable />;
}

export function WorkTiles({ value, onPick }) {
  const t = useT(), team = useStore((s) => s.office.team);
  const tile = (id, on, icon, color, name, sub) => (
    <button key={id || "auto"} type="button" aria-pressed={on} onClick={() => onPick(id)} className={`flex min-w-0 items-center gap-2.5 rounded-2xl border p-2.5 text-start transition ${on ? "border-accent bg-accent-soft/50" : "border-line hover:border-accent/60 hover:bg-hover/60"}`}>
      <Mark icon={icon} color={color} size={34} /><span className="min-w-0"><span className="block truncate text-[13px] font-medium">{name}</span><span className="block truncate text-[11px] text-subtle">{sub}</span></span>
    </button>
  );
  const colorOf = (w) => roleOf(team, w.roles[0])?.color;
  return (
    <div className="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] gap-2 sm:grid-cols-[repeat(auto-fill,minmax(170px,1fr))]">
      {tile("", !value, "bot", "var(--color-accent)", t("ofc_work_auto"), t("ofc_work_auto_hint"))}
      {(team?.works || []).map((w) => tile(w.id, value === w.id, w.icon, colorOf(w), workName(w, t), w.roles.map((r) => roleName(roleOf(team, r), t)).join(", ")))}
    </div>
  );
}

// The user's named teams: one click puts its people into this chat or task; the team on screen can be kept under a name
function SavedCrews({ value, onChange, keep }) {
  const t = useT(), team = useStore((s) => s.office.team), crews = team?.crews || [], [name, setName] = useState(null);
  const same = (c) => c.who.length === value.who.length && c.who.every((x) => value.who.includes(x) && (c.as?.[x] || "") === (value.as?.[x] || ""));
  const save = async () => { try { await api.post("/api/office/crews", { name: name.trim(), who: value.who, as: value.as }); setName(null); } catch (e) { say(e); } };
  const fresh = keep && value.who.length > 0 && !crews.some(same);
  if (!crews.length && !fresh) return null;
  return (
    <section>
      <h3 className="mb-1.5 text-[12.5px] font-semibold">{t("ofc_crews")}</h3>
      <div className="flex flex-wrap gap-1.5">
        {crews.map((c) => { const on = same(c); return <button key={c.id} type="button" aria-pressed={on} disabled={!c.who.length} onClick={() => onChange(on ? NOBODY : { work: "", who: c.who, as: c.as || {} })} className={`flex h-9 max-w-full items-center gap-2 rounded-full border ps-1.5 pe-3 text-[12.5px] font-medium transition disabled:opacity-50 ${on ? "border-accent bg-accent-soft/60" : "border-line hover:border-accent/60 hover:bg-hover/60"}`}>
          <span className="flex shrink-0 -space-x-1.5 rtl:space-x-reverse">{c.who.slice(0, 4).map((id) => { const p = team.people.find((x) => x.id === id); return p && <Face key={id} look={p.look} size={24} ring />; })}</span><span className="truncate">{c.name}</span></button>; })}
        {fresh && (name === null ? <button type="button" onClick={() => setName("")} className="flex h-9 items-center gap-1.5 rounded-full border border-dashed border-line px-3 text-[12.5px] text-muted hover:border-accent hover:text-accent"><BookmarkPlus size={14} />{t("ofc_crew_keep")}</button>
          : <span className="flex items-center gap-1.5"><input autoFocus value={name} maxLength={40} onChange={(e) => setName(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && name.trim()) { e.preventDefault(); save(); } }} placeholder={t("ofc_crew_name")} aria-label={t("ofc_crew_name")} className={`${inputCls} !h-9 !w-48`} /><Button disabled={!name.trim()} onClick={save}>{t("save")}</Button></span>)}
      </div>
    </section>
  );
}

// The kind of job and its team. value: {work, who, as}. auto: the words for "nobody chosen"; keep: the team can be saved here
export function Crew({ value, onChange, able, auto = "ofc_crew_auto", keep = true }) {
  const t = useT(), team = useStore((s) => s.office.team), cli = useStore((s) => s.cliAgents);
  const [add, setAdd] = useState(false), [missing, setMissing] = useState([]);
  const people = team?.people || [], rest = people.filter((p) => !value.who.includes(p.id));
  const pick = (id) => {
    if (!id) { setMissing([]); return onChange(NOBODY); }
    const c = castFor(team.works.find((w) => w.id === id), team, able);
    setMissing(c.missing); onChange({ work: c.work, who: c.who, as: c.as });
  };
  const role = (id, r) => { const p = people.find((x) => x.id === id), as = { ...value.as }; if (r === p.role) delete as[id]; else as[id] = r; onChange({ ...value, as }); };
  const drop = (id) => { const as = { ...value.as }; delete as[id]; onChange({ ...value, who: value.who.filter((x) => x !== id), as }); };
  return (
    <div className="space-y-4">
      {keep && <SavedCrews value={value} onChange={onChange} keep />}
      <section><h3 className="mb-1.5 text-[12.5px] font-semibold">{t("ofc_work")}</h3><WorkTiles value={value.work} onPick={pick} /></section>
      <section>
        <h3 className="mb-0.5 text-[12.5px] font-semibold">{t("ofc_crew")}</h3>
        <p className="mb-2 text-[11.5px] text-subtle">{t(value.who.length ? "ofc_crew_hint" : auto)}</p>
        <div className="space-y-2">
          <div className="flex items-center gap-2.5 rounded-2xl bg-hover/60 px-3 py-2"><Face look={team?.lead?.look} size={36} /><span className="min-w-0 flex-1"><span className="block truncate text-[13px] font-medium">{team?.lead?.name}</span><span className="block text-[11.5px] text-muted">{t("office_lead")}</span></span><span className="hidden max-w-[52%] text-end text-[11.5px] leading-snug text-subtle sm:block">{t("ofc_lead_does")}</span></div>
          {value.who.map((id) => { const p = people.find((x) => x.id === id); if (!p) return null; const rid = value.as[id] || p.role, r = roleOf(team, rid), a = able?.[id]; return (
            <div key={id} className="fade-in rounded-2xl border border-line px-3 py-2">
              <div className="flex items-center gap-2.5">
                <Face look={p.look} size={36} />
                <span className="min-w-0 flex-1"><span className="block truncate text-[13px] font-medium">{p.name}</span><span className="block truncate text-[11px] text-subtle rtl:text-right" dir="ltr">{agentName(p.agent, cli, t)}</span></span>
                <RoleSelect value={rid} onChange={(v) => role(id, v)} size="sm" className="w-[46%] max-w-[210px]" />
                <button type="button" onClick={() => drop(id)} title={t("remove")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-danger"><X size={14} /></button>
              </div>
              {r && <p className="mt-1.5 line-clamp-2 ps-[46px] text-[11.5px] leading-snug text-muted">{dutiesOf(r, t).join(" · ")}</p>}
              {a && !a.ok && <p className="mt-1 ps-[46px] text-[11.5px] text-warn">{t(`ofc_able_${a.why}`)}</p>}
            </div>); })}
          {missing.map((r) => <p key={r} className="rounded-xl bg-warn/10 px-3 py-2 text-[12px] text-warn">{t("ofc_missing_role", { role: roleName(roleOf(team, r), t) })}</p>)}
          {rest.length > 0 && value.who.length < 8 && (
            <div className="relative">
              <button type="button" onClick={() => setAdd(!add)} className="flex w-full items-center justify-center gap-1.5 rounded-2xl border border-dashed border-line py-2 text-[12.5px] text-muted hover:border-accent hover:text-accent"><UserPlus size={14} />{t("ofc_add_to_crew")}</button>
              {add && <Popover onClose={() => setAdd(false)} className="bottom-full start-0 mb-1 max-h-64 w-full overflow-y-auto">
                {rest.map((p) => <button key={p.id} type="button" onClick={() => { onChange({ ...value, who: [...value.who, p.id] }); setAdd(false); }} className="flex w-full items-center gap-2.5 rounded-lg px-2 py-1.5 text-start hover:bg-hover"><Face look={p.look} size={28} /><span className="min-w-0 flex-1 truncate text-[13px]">{p.name}</span><span className="truncate text-[11.5px] text-subtle">{roleName(roleOf(team, p.role), t)}</span></button>)}
              </Popover>}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

// The chosen team as one line: in the chat's writing box and on a card of the board
export function CrewLine({ value, onOpen, onClear, size = 22 }) {
  const t = useT(), team = useStore((s) => s.office.team);
  const work = team?.works.find((w) => w.id === value.work), staff = value.who.map((id) => team?.people.find((p) => p.id === id)).filter(Boolean);
  if (!work && !staff.length) return null;
  const Tag = onOpen ? "button" : "div";
  return (
    <div className="flex min-w-0 items-center gap-1">
      <Tag {...(onOpen ? { type: "button", onClick: onOpen } : {})} className={`flex min-w-0 items-center gap-2 rounded-xl ${onOpen ? "px-1.5 py-1 hover:bg-hover" : ""}`}>
        {work && <Mark icon={work.icon} color={roleOf(team, work.roles[0])?.color} size={size + 2} />}
        <span className="flex shrink-0 -space-x-1.5 rtl:space-x-reverse">{staff.map((p) => <Face key={p.id} look={p.look} size={size} ring />)}</span>
        <span className="min-w-0 truncate text-[11.5px] text-muted">{staff.map((p) => { const r = roleOf(team, value.as?.[p.id] || p.role); return r ? `${p.name} · ${roleName(r, t)}` : p.name; }).join(", ") || workName(work, t)}</span>
      </Tag>
      {onClear && <button type="button" onClick={onClear} title={t("remove")} className="shrink-0 rounded-full p-1 text-subtle hover:bg-hover"><X size={12} /></button>}
    </div>
  );
}

// What the team does again and again for one job: go on with it, talk about it in the morning, sum it up, report on it. Each is an
// automation of its own that knows its job
export const HABITS = [["shift", "bot", "#4470c9", { kind: "interval", minutes: 120 }], ["morning", "megaphone", "#e0a43c", { kind: "daily", time: "09:00", days: [1, 2, 3, 4, 5] }], ["evening", "file", "#3f9b87", { kind: "daily", time: "18:00", days: [1, 2, 3, 4, 5] }], ["weekly", "chart", "#8a63d2", { kind: "daily", time: "16:00", days: [5] }]]; // as in office_team.ROUTINES
const flipHabit = (rid, job, on) => api.put(`/api/office/routines/${rid}?lang=${useStore.getState().prefs.lang || ""}&job=${job}`, { on });
export function Habits({ job, plans, value, onChange }) { // of a job that is there (switched at once), or of one still being written (value)
  const t = useT(), [busy, setBusy] = useState("");
  const flip = async (id, on) => { if (value) return onChange({ ...value, [id]: on }); setBusy(id); try { await flipHabit(id, job.id, on); } catch (e) { say(e); } finally { setBusy(""); } };
  return (
    <section>
      <h3 className="text-[12.5px] font-semibold">{t("ofc_habits")}</h3><p className="mb-2 text-[11.5px] text-subtle">{t("ofc_habits_d")}</p>
      <div className="divide-y divide-line overflow-hidden rounded-2xl border border-line">{HABITS.map(([id, icon, color, first]) => { const p = plans?.find((x) => x.routine === id && x.job === job?.id), on = value ? Boolean(value[id]) : Boolean(p?.on); return (
        <div key={id} className="flex items-center gap-2.5 px-3 py-2"><Mark icon={icon} color={color} size={30} />
          <span className="min-w-0 flex-1 leading-snug"><span className="flex flex-wrap items-baseline gap-x-2"><span className="text-[12.5px] font-medium">{t(`ofw_${id}`)}</span><span className="text-[11px] text-subtle">{scheduleText(t, p?.when || first)}</span></span><span className="block text-[11.5px] text-muted">{t(`ofw_${id}_d`)}</span></span>
          <Toggle checked={on} disabled={busy === id} label={t(`ofw_${id}`)} onChange={(v) => flip(id, v)} /></div>); })}</div>
    </section>
  );
}

// Ready tasks for social media: a click writes the job, puts the right people on it and, where it is a habit, sets how often. The user only
// changes what stands in [brackets]. id, icon, colour, when it repeats
const READY = [["plan", "file", "#4470c9"], ["rivals", "search", "#8a63d2", { kind: "daily", time: "09:00", days: [1] }], ["audit", "chart", "#5f8f4f"], ["video", "rocket", "#d9574c"], ["post", "pen", "#e2725b"], ["comments", "megaphone", "#3f9b87"], ["linkedin", "share", "#0a66c2"], ["report", "chart", "#e0a43c", { kind: "daily", time: "16:00", days: [5] }]];
function Ready({ onPick, picked }) {
  const t = useT(), [open, setOpen] = useState(false);
  return (
    <section>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex w-full items-center gap-2.5 rounded-2xl border border-line px-3 py-2 text-start hover:bg-hover/60">
        <Mark icon="share" color="#d9574c" size={30} /><span className="min-w-0 flex-1 leading-snug"><span className="block text-[12.5px] font-semibold">{t("ofs_title")}</span><span className="block truncate text-[11.5px] text-subtle">{t("ofs_sub")}</span></span><ChevronDown size={15} className={`shrink-0 text-subtle transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <div className="fade-in mt-2 grid gap-2 sm:grid-cols-2">{READY.map(([id, icon, color, trig]) => (
        <button key={id} type="button" aria-pressed={picked === id} onClick={() => { onPick(id, trig); setOpen(false); }} className={`flex min-w-0 items-center gap-2.5 rounded-2xl border p-2.5 text-start transition ${picked === id ? "border-accent bg-accent-soft/50" : "border-line hover:border-accent/60 hover:bg-hover/60"}`}>
          <Mark icon={icon} color={color} size={32} /><span className="min-w-0"><span className="block text-[12.5px] font-medium leading-snug">{t(`ofs_${id}`)}</span><span className="block text-[11px] leading-snug text-subtle">{t(`ofs_${id}_d`)}</span></span>
        </button>))}</div>}
    </section>
  );
}

const WHEN = [["now", SendHorizontal], ["auto", AlarmClock], ["hand", Hand], ["repeat", Repeat]];
export const nextHour = () => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours() + 1).getTime() / 1000; };

// One dialog for a task of the board and for planned work, new or to be changed
export function TaskDialog({ task, plan, preset, able, onClose, onStarted }) {
  const t = useT(), st = useStore.getState(), old = task || plan;
  const [text, setText] = useState(old?.text ?? preset?.text ?? ""), [title, setTitle] = useState(task?.title || plan?.name || "");
  const [cast, setCast] = useState(old ? { work: old.work || "", who: old.who || [], as: old.as || {} } : preset?.cast || NOBODY);
  const [when, setWhen] = useState(plan ? "repeat" : task ? (task.auto ? "auto" : "hand") : preset?.when || "now"), [at, setAt] = useState(() => (task ? (task.state === "todo" || task.auto ? task.at || task.created : 0) : preset?.at || (preset?.when === "auto" ? nextHour() : 0))), [habits, setHabits] = useState({}), [trig, setTrig] = useState(plan?.when || { kind: "daily", time: "09:00", days: [1, 2, 3, 4, 5] });
  const [model, setModel] = useState(old?.model || ""), [busy, setBusy] = useState(false);
  const models = useModelOptions(t), options = useMemo(() => [{ value: "", label: t("ofc_lead_model_auto") }, ...models.slice(1)], [models, t]);
  const plans = useStore((s) => s.office.plans), over = at > 0 && at < Date.now() / 1000 - 60, bad = over && at !== (task?.at || task?.created), dated = !plan && (!task || ["todo", "failed", "stopped"].includes(task.state));
  const choose = (id) => { setWhen(id); if (id === "now") setAt(0); if (id === "auto" && (!at || over)) setAt(nextHour()); };
  const [ready, setReady] = useState("");
  const pickReady = (id, rep) => {
    const team = st.office.team, w = team?.works.find((x) => x.id === "social"), c = w ? castFor(w, team, able) : NOBODY;
    setReady(id); setText(t(`ofs_${id}_t`)); setTitle(t(`ofs_${id}`)); setCast({ work: c.work, who: c.who, as: c.as });
    if (rep && when === "now" && !task) { setTrig(rep); setWhen("repeat"); } else if (!rep && when === "repeat" && !plan) setWhen("now");
  };
  const date = (v) => { setAt(v); if (v > Date.now() / 1000 && when === "now") setWhen("auto"); if (!v && when === "auto") setWhen(task ? "hand" : "now"); };
  const save = async () => {
    setBusy(true);
    try {
      const body = { text: text.trim(), title: title.trim(), ...cast, model, lang: st.prefs.lang };
      if (when === "repeat") {
        const url = plan ? `/api/office/plans/${plan.id}` : "/api/office/plans";
        await api[plan ? "put" : "post"](url, { ...body, when: trig, on: plan ? plan.on : true });
        st.notify(t("ofc_planned"), "ok");
      } else if (task) await api.patch(`/api/office/tasks/${task.id}`, { ...body, ...(dated && at && (!over || bad) ? { at, auto: when === "auto" } : {}) });
      else {
        const r = await api.post("/api/office/tasks", { ...body, model: model || st.currentModel(), start: when === "now" ? "queue" : "", at: at || null, auto: when === "auto" });
        for (const [id, on] of Object.entries(habits)) if (on) await flipHabit(id, r.id, true);
        if (r.state === "running") onStarted?.(r); else st.notify(t(r.state === "queued" ? "ofc_queued" : "ofc_on_board"), "ok");
      }
      onClose();
    } catch (e) { say(e); setBusy(false); }
  };
  return (
    <Modal title={t(plan ? "ofc_edit_plan" : task ? "ofc_edit_task" : "ofc_new_task")} onClose={onClose} width="max-w-2xl"
      footer={<><Button onClick={onClose}>{t("cancel")}</Button><Button variant="primary" disabled={!text.trim() || busy || (dated && bad && when !== "repeat")} onClick={save}>{busy ? <Loader2 size={14} className="animate-spin" /> : null}{t(old ? "save" : when === "now" ? "ofc_give" : when === "hand" ? "ofc_put" : "ofc_plan")}</Button></>}>
      <div className="space-y-4">
        {!old && <Ready onPick={pickReady} picked={ready} />}
        <textarea autoFocus value={text} onChange={(e) => setText(e.target.value)} rows={4} placeholder={t("ofc_task_ph")} className={`${inputCls} max-h-60 min-h-[92px] !resize-none [field-sizing:content]`} />
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={90} placeholder={t("ofc_title_ph")} className={inputCls} />
        {dated && (
          <section>
            <h3 className="mb-1.5 text-[12.5px] font-semibold">{t("ofc_when")}</h3>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{WHEN.filter(([id]) => !task || ["auto", "hand"].includes(id)).map(([id, I]) => <button key={id} type="button" aria-pressed={when === id} onClick={() => choose(id)} className={`flex flex-col gap-1 rounded-2xl border px-3 py-2.5 text-start transition ${when === id ? "border-accent bg-accent-soft/50" : "border-line hover:bg-hover"}`}><I size={16} className={`${when === id ? "text-accent" : "text-muted"} ${id === "now" ? "rtl:rotate-180" : ""}`} /><span className="text-[12.5px] font-medium leading-tight">{t(`ofc_when_${id}`)}</span><span className="text-[11px] leading-snug text-subtle">{t(`ofc_when_${id}_h`)}</span></button>)}</div>
            {when !== "repeat" && <div className="mt-2.5"><div className="mb-1 text-[12px] text-muted">{t("ofc_date")}</div><DateField value={at} onChange={date} />{(!at || bad) && <p className={`mt-1.5 text-[11.5px] ${bad ? "text-warn" : "text-subtle"}`}>{t(at ? "ofc_date_over" : "ofc_date_now")}</p>}</div>}
          </section>
        )}
        {when === "repeat" && <div className="space-y-3 rounded-2xl border border-line p-3"><TriggerForm kinds={["daily", "interval", "monthly", ...(plan?.when?.kind === "once" ? ["once"] : []), "cron"]} p={trig} setP={(v) => setTrig((x) => ({ ...x, ...v }))} wf={{ enabled: true }}
          text={(k, o = {}) => <input value={trig[k] || ""} placeholder={o.ph} onChange={(e) => setTrig((x) => ({ ...x, [k]: e.target.value }))} className={`${inputCls} font-mono`} />} /></div>}
        <Crew value={cast} onChange={setCast} able={able} />
        {!plan && !task?.job && when !== "repeat" && (task ? <Habits job={task} plans={plans} /> : <Habits value={habits} onChange={setHabits} />)}
        <section><h3 className="mb-1.5 text-[12.5px] font-semibold">{t("ofc_lead_model")}</h3><Select value={model} onChange={setModel} options={options} searchable /></section>
      </div>
    </Modal>
  );
}
