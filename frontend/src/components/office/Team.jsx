import { Paged } from "../Pager";
import { useCallback, useEffect, useMemo, useState } from "react";
import { BookMarked, Boxes, Check, ClipboardCheck, Crown, Eye, FolderOpen, FolderX, Gavel, GraduationCap, Loader2, PenLine, Pencil, Plus, RotateCcw, Search, Trash2, UserPlus, Users, Volume2, X } from "lucide-react";
import { api } from "../../lib/api";
import { levelNow, saveLevel, useCaps, useLevelOptions } from "../../lib/effort";
import { useStore, useT } from "../../lib/store";
import { ENGINE_LABEL, previewVoice, speaks, stopPreview, useVoices } from "../../lib/voices";
import { dutiesOf, roleName, roleOf, workName } from "../../office/state";
import { fmtDur } from "../ActivityTrace";
import { CapIcons, capsHint } from "../Caps";
import Select from "../Select";
import { GenderIcon } from "../VoiceLibrary";
import { Button, Modal, Toggle, enterKey, inputCls } from "../ui";
import { fullWhen } from "../workflows/shared";
import { COLORS, Dot, Face, ICON_NAMES, LOOKS, LevelPick, Mark, RoleChip, agentName, say, skillTitle, useAgents } from "./bits";
import { Crew, RoleSelect } from "./Give";

// Who works in the office: the lead, the people with their roles, what every role is there for, the kinds of jobs a team is
// put together for, and what the team remembers.

const KINDS = ["code", "tests", "review", "research", "analysis", "writing", "translation", "documents", "browser", "media"];
const saveTeam = (body) => api.put("/api/office/team", body).catch(say);

function Looks({ value, onChange }) {
  return <div className="grid grid-cols-7 gap-1.5">{Array.from({ length: LOOKS }, (_, i) => <button key={i} type="button" aria-pressed={value === i} onClick={() => onChange(i)} className={`grid place-items-center rounded-2xl p-1 transition ${value === i ? "bg-accent-soft ring-2 ring-accent" : "hover:bg-hover"}`}><Face look={i} size={40} /></button>)}</div>;
}
const Field = ({ label, hint, children }) => <div><span className="mb-1 block text-[12.5px] font-medium">{label}</span>{children}{hint && <span className="mt-1 block text-[11.5px] leading-snug text-subtle">{hint}</span>}</div>; // several controls in one: no <label>
const Row = ({ label, hint, children }) => <label className="block"><span className="mb-1 block text-[12.5px] font-medium">{label}</span>{children}{hint && <span className="mt-1 block text-[11.5px] leading-snug text-subtle">{hint}</span>}</label>;

// The voice a person speaks with in the office: any voice the user has (Settings > Voices), heard before it is taken
function VoiceRow({ value, name, onChange }) {
  const t = useT(), lang = useStore((s) => s.prefs.lang) || "tr", data = useVoices(), [busy, setBusy] = useState(false);
  const options = useMemo(() => {
    const off = data?.off || [], all = (data?.voices || []).filter((v) => v.id === value || (v.installed !== false && !off.includes(v.engine) && speaks(v, lang)));
    return [{ value: "", label: t("ofc_voice_default"), hint: t("ofc_voice_default_hint") }, ...all.map((v) => ({ value: v.id, label: v.name, group: ENGINE_LABEL[v.engine] || v.engine, icon: <GenderIcon g={v.gender} />, keywords: `${v.id} ${v.gender || ""}` }))];
  }, [data, lang, value, t]);
  const hear = async () => { setBusy(true); try { await previewVoice({ text: t("ofc_v_hello", { name: name || t("office_member") }), voice: value, lang }); } catch (e) { say(e); } finally { setBusy(false); } };
  useEffect(() => stopPreview, []);
  return (
    <div><span className="mb-1 block text-[12.5px] font-medium">{t("ofc_voice")}</span>
      <div className="flex items-center gap-2"><div className="min-w-0 flex-1"><Select value={value || ""} onChange={onChange} options={options} searchable ariaLabel={t("ofc_voice")} /></div>
        <Button onClick={hear} disabled={busy} className="h-10 shrink-0">{busy ? <Loader2 size={14} className="animate-spin" /> : <Volume2 size={14} />}{t("ofc_voice_try")}</Button></div>
      <span className="mt-1 block text-[11.5px] leading-snug text-subtle">{t("ofc_voice_hint")}</span></div>
  );
}

// The skills somebody works by: the app's own and the installed packs. The manager assigns them with the work.
function SkillPick({ value, onChange, own }) {
  const t = useT(), lang = useStore((s) => s.prefs.lang), list = useStore((s) => s.catalog.skills), left = list.filter((s) => !value.includes(s.name)).map((s) => ({ value: s.name, label: skillTitle(list, s.name, lang), hint: s[`description_${lang}`] || s.description, keywords: s.name }));
  return (
    <div className="space-y-2">
      {(value.length > 0 || own?.length > 0) && <div className="flex flex-wrap gap-1.5">
        {value.map((n) => <span key={n} className="flex h-8 items-center gap-1.5 rounded-full bg-accent-soft ps-3 pe-1 text-[12.5px] font-medium">{skillTitle(list, n, lang)}<button type="button" aria-label={`${t("remove")}: ${skillTitle(list, n, lang)}`} onClick={(e) => { e.preventDefault(); onChange(value.filter((x) => x !== n)); }} className="grid h-6 w-6 place-items-center rounded-full text-muted hover:bg-hover hover:text-fg"><X size={13} /></button></span>)}
        {!value.length && own.map((n) => <span key={n} className="flex h-8 items-center rounded-full border border-dashed border-line px-3 text-[12.5px] text-muted">{skillTitle(list, n, lang)}</span>)}
      </div>}
      {value.length < 6 && <Select value="" onChange={(v) => v && onChange([...value, v])} options={left} searchable placeholder={t("ofc_skill_add")} ariaLabel={t("ofc_skill_add")} />}
    </div>
  );
}

// The connected MCP servers somebody works with; a server that is gone keeps its name so the choice is not lost while it is switched off.
function McpPick({ value, onChange, own }) {
  const t = useT(), ids = useStore((s) => s.mcpOn), about = useStore((s) => s.mcpAbout) || {}, title = (n) => about[n]?.name || n;
  useEffect(() => { useStore.getState().loadMcpTools(); }, []);
  const left = (ids || []).filter((n) => !value.includes(n)).map((n) => ({ value: n, label: title(n), hint: about[n]?.about, keywords: n, icon: <img src={`/api/mcp-icon?sid=${n}`} alt="" loading="lazy" className="h-5 w-5 object-contain" onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} /> }));
  if (ids && !ids.length && !value.length && !own?.length) return <p className="text-[12.5px] text-muted">{t("ofc_mcp_none")}</p>;
  return (
    <div className="space-y-2">
      {(value.length > 0 || own?.length > 0) && <div className="flex flex-wrap gap-1.5">
        {value.map((n) => <span key={n} title={ids && !ids.includes(n) ? t("mcps_off") : about[n]?.about} className={`flex h-8 max-w-full items-center gap-1.5 rounded-full ps-3 pe-1 text-[12.5px] font-medium ${ids && !ids.includes(n) ? "border border-dashed border-line text-muted" : "bg-accent-soft"}`}><span className="truncate">{title(n)}{ids && !ids.includes(n) ? ` · ${t("mcps_off")}` : ""}</span><button type="button" aria-label={`${t("remove")}: ${n}`} onClick={(e) => { e.preventDefault(); onChange(value.filter((x) => x !== n)); }} className="grid h-6 w-6 shrink-0 place-items-center rounded-full text-muted hover:bg-hover hover:text-fg"><X size={13} /></button></span>)}
        {!value.length && own.map((n) => <span key={n} className="flex h-8 items-center rounded-full border border-dashed border-line px-3 text-[12.5px] text-muted">{title(n)}</span>)}
      </div>}
      {value.length < 4 && <Select value="" onChange={(v) => v && onChange([...value, v])} options={left} searchable placeholder={t("ofc_mcp_add")} ariaLabel={t("ofc_mcp_add")} />}
    </div>
  );
}

function PersonDialog({ person, onClose }) {
  const t = useT(), team = useStore((s) => s.office.team), agents = useAgents(), boss = person === "lead", old = boss ? team.lead : person;
  const models = useStore((s) => s.models), now = useStore((s) => s.currentModel()), [lead, setLead] = useState(""); // the lead is the main chat's model: one choice, two places
  const leads = useMemo(() => Object.entries(models).sort(([, a], [, b]) => b.local - a.local).flatMap(([pid, g]) => g.models.map((m) => ({ value: `${pid}:${m.id}`, label: m.id, group: g.name || pid, icons: <CapIcons m={m} />, keywords: capsHint(t, m) }))), [models, t]);
  const [p, setP] = useState({ name: "", role: "", agent: "", note: "", look: (team.people.length + 1) % LOOKS, on: true, ...old }), set = (v) => setP((x) => ({ ...x, ...v }));
  const role = roleOf(team, p.role), model = boss ? lead || now : p.agent, levels = useLevelOptions(model), caps = useCaps(model);
  const prof = useStore((s) => s.settings?.model_profiles?.[model]), [bossLevel, setBossLevel] = useState(null); // the lead's level is the main chat's own
  const level = boss ? bossLevel ?? levelNow(prof, caps) : levels?.some((l) => l.value === p.effort) ? p.effort : "";
  const save = async () => {
    if (boss) { await saveTeam({ lead: { name: p.name.trim(), look: p.look, voice: p.voice || "" } }); if (lead && lead !== now) await useStore.getState().selectModel(lead).catch(say); if (bossLevel !== null) await saveLevel(model, bossLevel).catch(say); }
    else await saveTeam({ people: old ? team.people.map((x) => (x.id === old.id ? { ...p, name: p.name.trim() } : x)) : [...team.people, { ...p, name: p.name.trim() }] });
    onClose();
  };
  return (
    <Modal title={t(boss ? "office_lead" : old ? "ofc_edit_person" : "ofc_new_person")} onClose={onClose}
      footer={<>{!boss && old && <Button variant="danger" className="me-auto" onClick={async () => { if (await letGo(old, team, t)) onClose(); }}><Trash2 size={13} />{t("ofc_let_go")}</Button>}<Button onClick={onClose}>{t("cancel")}</Button><Button variant="primary" disabled={!p.name.trim()} onClick={save}>{t("save")}</Button></>}>
      <div className="space-y-4">
        <div className="flex items-center gap-3"><Face look={p.look} size={64} /><div className="min-w-0 flex-1"><Row label={t("ofc_name")}><input autoFocus value={p.name} maxLength={30} onChange={(e) => set({ name: e.target.value })} className={inputCls} /></Row></div></div>
        {boss && <Row label={t("ofc_agent")} hint={t("ofc_lead_model_hint")}><Select value={lead || now} onChange={(v) => { setLead(v); setBossLevel(null); }} options={leads} searchable placeholder={t("select_model")} /></Row>}
        {boss && levels && <Row label={t("think_level")} hint={t("think_level_hint")}><Select value={level} onChange={setBossLevel} options={levels} /></Row>}
        <Looks value={p.look} onChange={(look) => set({ look })} />
        {boss && <VoiceRow value={p.voice} name={p.name} onChange={(voice) => set({ voice })} />}
        {!boss && <>
          <Row label={t("ofc_role")}><RoleSelect value={p.role} onChange={(v) => set({ role: v })} /></Row>
          {role && <ul className="space-y-1 rounded-2xl bg-hover/60 px-3 py-2.5 text-[12px] leading-snug text-muted">{dutiesOf(role, t).map((d, i) => <li key={i} className="flex gap-2"><Check size={13} className="mt-px shrink-0" style={{ color: role.color }} />{d}</li>)}</ul>}
          <Field label={t("ofc_skills")} hint={t("ofc_skills_person")}><SkillPick value={p.skills || []} onChange={(skills) => set({ skills })} own={role?.skills} /></Field>
          <Field label={t("ofc_mcp")} hint={t("ofc_mcp_person")}><McpPick value={p.mcp || []} onChange={(mcp) => set({ mcp })} own={role?.mcp} /></Field>
          <Row label={t("ofc_agent")} hint={t("ofc_agent_hint")}><Select value={p.agent} onChange={(v) => set({ agent: v, effort: "" })} options={agents} searchable /></Row>
          {levels && <Row label={t("think_level")} hint={t("think_level_hint")}><Select value={level} onChange={(v) => set({ effort: v })} options={levels} /></Row>}
          <VoiceRow value={p.voice} name={p.name} onChange={(voice) => set({ voice })} />
          <Row label={t("ofc_note")}><textarea value={p.note} rows={4} maxLength={1500} onChange={(e) => set({ note: e.target.value })} placeholder={t("ofc_note_ph")} className={`${inputCls} max-h-72 min-h-[104px] !resize-y leading-relaxed [field-sizing:content]`} /></Row>
        </>}
      </div>
    </Modal>
  );
}

function RoleDialog({ role, onClose }) {
  const t = useT(), [r, setR] = useState({ icon: "star", color: COLORS[0], kind: "", ...role, name: roleName(role, t), duties: dutiesOf(role, t).join("\n") }), set = (v) => setR((x) => ({ ...x, ...v }));
  const save = async () => {
    const lines = r.duties.split("\n").map((x) => x.trim()).filter(Boolean), same = role?.ready && r.name.trim() === t(`ofr_${role.id}`), dut = role?.ready && lines.join("\n") === t(`ofr_${role.id}_d`);
    try { await api[role ? "put" : "post"](role ? `/api/office/roles/${role.id}` : "/api/office/roles", { name: same ? "" : r.name.trim(), icon: r.icon, color: r.color, kind: r.kind, skills: r.skills || [], mcp: r.mcp || [], duties: dut ? null : lines }); onClose(); } catch (e) { say(e); }
  };
  const drop = async () => { try { await api.del(`/api/office/roles/${role.id}`); onClose(); } catch (e) { say(e); } };
  return (
    <Modal title={t(role ? "ofc_edit_role" : "ofc_new_role")} onClose={onClose} footer={<>{role && <Button variant={role.ready ? "default" : "danger"} className="me-auto" onClick={drop}>{role.ready ? <RotateCcw size={13} /> : <Trash2 size={13} />}{t(role.ready ? "ofc_as_it_came" : "delete")}</Button>}<Button onClick={onClose}>{t("cancel")}</Button><Button variant="primary" disabled={!r.name.trim()} onClick={save}>{t("save")}</Button></>}>
      <div className="space-y-4">
        <div className="flex items-end gap-3"><Mark icon={r.icon} color={r.color} size={52} /><div className="flex-1"><Row label={t("ofc_role_name")}><input autoFocus value={r.name} maxLength={40} onChange={(e) => set({ name: e.target.value })} className={inputCls} /></Row></div></div>
        <div className="flex flex-wrap gap-1.5">{COLORS.map((c) => <button key={c} type="button" aria-label={c} aria-pressed={r.color === c} onClick={() => set({ color: c })} className={`h-7 w-7 rounded-full ${r.color === c ? "ring-2 ring-accent ring-offset-2 ring-offset-elev" : ""}`} style={{ background: c }} />)}</div>
        <div className="grid grid-cols-9 gap-1">{ICON_NAMES.map((n) => <button key={n} type="button" aria-label={n} aria-pressed={r.icon === n} onClick={() => set({ icon: n })} className={`grid place-items-center rounded-xl p-0.5 ${r.icon === n ? "ring-2 ring-accent" : "hover:bg-hover"}`}><Mark icon={n} color={r.color} size={30} /></button>)}</div>
        <Row label={t("ofc_duties")} hint={t("ofc_duties_hint")}><textarea value={r.duties} rows={5} onChange={(e) => set({ duties: e.target.value })} placeholder={t("ofc_duties_ph")} className={`${inputCls} max-h-72 min-h-[120px] !resize-y leading-relaxed [field-sizing:content]`} /></Row>
        <Field label={t("ofc_skills")} hint={t("ofc_skills_role")}><SkillPick value={r.skills || []} onChange={(skills) => set({ skills })} /></Field>
        <Field label={t("ofc_mcp")} hint={t("ofc_mcp_role")}><McpPick value={r.mcp || []} onChange={(mcp) => set({ mcp })} /></Field>
        <Row label={t("ofc_kind")} hint={t("ofc_kind_hint")}><Select value={r.kind} onChange={(v) => set({ kind: v })} options={[{ value: "", label: t("kind_general") }, ...KINDS.map((k) => ({ value: k, label: t(`kind_${k}`) }))]} searchable={false} /></Row>
      </div>
    </Modal>
  );
}

function WorkDialog({ work, onClose }) {
  const t = useT(), team = useStore((s) => s.office.team), [w, setW] = useState({ icon: "star", roles: [], ...work, name: workName(work, t) }), set = (v) => setW((x) => ({ ...x, ...v }));
  const save = async () => { try { await api[work ? "put" : "post"](work ? `/api/office/works/${work.id}` : "/api/office/works", { ...w, name: work?.ready && w.name.trim() === t(`ofk_${work.id}`) ? "" : w.name.trim() }); onClose(); } catch (e) { say(e); } };
  const drop = async () => { try { await api.del(`/api/office/works/${work.id}`); onClose(); } catch (e) { say(e); } };
  return (
    <Modal title={t(work ? "ofc_edit_work" : "ofc_new_work")} onClose={onClose} footer={<>{work && <Button variant={work.ready ? "default" : "danger"} className="me-auto" onClick={drop}>{work.ready ? <RotateCcw size={13} /> : <Trash2 size={13} />}{t(work.ready ? "ofc_as_it_came" : "delete")}</Button>}<Button onClick={onClose}>{t("cancel")}</Button><Button variant="primary" disabled={!w.name.trim() || !w.roles.length} onClick={save}>{t("save")}</Button></>}>
      <div className="space-y-4">
        <Row label={t("ofc_work_name")}><input autoFocus value={w.name} maxLength={40} onChange={(e) => set({ name: e.target.value })} className={inputCls} /></Row>
        <div className="grid grid-cols-9 gap-1">{ICON_NAMES.map((n) => <button key={n} type="button" aria-label={n} aria-pressed={w.icon === n} onClick={() => set({ icon: n })} className={`grid place-items-center rounded-xl p-0.5 ${w.icon === n ? "ring-2 ring-accent" : "hover:bg-hover"}`}><Mark icon={n} color={roleOf(team, w.roles[0])?.color} size={30} /></button>)}</div>
        <Row label={t("ofc_work_roles")} hint={t("ofc_work_roles_hint")}><span className="grid grid-cols-2 gap-1.5">{team.roles.map((r) => { const on = w.roles.includes(r.id); return <button key={r.id} type="button" aria-pressed={on} disabled={!on && w.roles.length >= 6} onClick={() => set({ roles: on ? w.roles.filter((x) => x !== r.id) : [...w.roles, r.id] })} className={`flex items-center gap-2 rounded-xl border px-2 py-1.5 text-start text-[12.5px] disabled:opacity-40 ${on ? "border-accent bg-accent-soft/50" : "border-line hover:bg-hover"}`}><Mark icon={r.icon} color={r.color} size={24} /><span className="min-w-0 flex-1 truncate">{roleName(r, t)}</span>{on && <Check size={13} className="text-accent" />}</button>; })}</span></Row>
      </div>
    </Modal>
  );
}

// Somebody leaves the team: asked first, because the job, notes and thinking level of the person go too
async function letGo(p, team, t) {
  const ok = await useStore.getState().confirm({ title: t("ofc_let_go"), message: t("ofc_let_go_ask", { name: p.name }), confirmLabel: t("delete"), danger: true });
  if (ok) await saveTeam({ people: team.people.filter((x) => x.id !== p.id) });
  return ok;
}

function CrewDialog({ crew, onClose, able }) {
  const t = useT(), [name, setName] = useState(crew?.name || ""), [cast, setCast] = useState({ work: "", who: crew?.who || [], as: crew?.as || {} });
  const save = async () => { try { await api[crew ? "put" : "post"](crew ? `/api/office/crews/${crew.id}` : "/api/office/crews", { name: name.trim(), who: cast.who, as: cast.as }); onClose(); } catch (e) { say(e); } };
  const drop = async () => { try { await api.del(`/api/office/crews/${crew.id}`); onClose(); } catch (e) { say(e); } };
  return (
    <Modal title={t(crew ? "ofc_edit_crew" : "ofc_new_crew")} onClose={onClose} width="max-w-2xl" footer={<>{crew && <Button variant="danger" className="me-auto" onClick={drop}><Trash2 size={13} />{t("delete")}</Button>}<Button onClick={onClose}>{t("cancel")}</Button><Button variant="primary" disabled={!name.trim() || !cast.who.length} onClick={save}>{t("save")}</Button></>}>
      <div className="space-y-4"><Row label={t("ofc_crew_name")}><input autoFocus value={name} maxLength={40} onChange={(e) => setName(e.target.value)} className={inputCls} /></Row>
        <Crew value={cast} onChange={setCast} able={able} auto="ofc_crew_pick" keep={false} /></div>
    </Modal>
  );
}

const kindName = (role, t) => (t(`kind_${role}`).startsWith("kind_") ? role : t(`kind_${role}`));

const shortDay = (at) => new Date(at * 1000).toLocaleDateString(document.documentElement.lang || undefined, { day: "numeric", month: "short" });

function MemoryItem({ x, by, onEdit, onDrop }) {
  const t = useT(), body = <><span className="block text-[13px] leading-relaxed [overflow-wrap:anywhere]" dir="auto">{x.text}</span>{x.more && x.more !== x.text && <span className="mt-0.5 block text-[12px] leading-snug text-muted [overflow-wrap:anywhere]" dir="auto">{x.more}</span>}</>;
  return (
    <li className="group flex items-start gap-2 rounded-xl border border-line bg-elev px-3 py-2.5 transition hover:border-accent/40">
      <div className="min-w-0 flex-1">{x.lesson ? body : <button type="button" onClick={() => onEdit(x)} className="w-full text-start hover:text-accent">{body}</button>}
        <div className="mt-1.5 flex items-center gap-2 text-[11px] text-subtle"><span>{shortDay(x.at)}</span>{x.lesson && by === "task" && <span className="rounded-md bg-violet-500/12 px-1.5 font-medium leading-[1.6] text-violet-600 dark:text-violet-300">{kindName(x.role, t)}</span>}</div></div>
      <button type="button" title={t("delete")} aria-label={t("delete")} onClick={() => onDrop(x)} className="-me-1 shrink-0 rounded-lg p-1 text-subtle opacity-0 hover:text-danger focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100"><Trash2 size={13} /></button>
    </li>
  );
}

// what one job left behind: its decisions beside what was learned in it; only one of the two takes the whole width
function MemoryDetail({ g, by, onEdit, onDrop }) {
  const t = useT(), go = g.task ? () => useStore.setState({ officeFloor: `task:${g.task.id}` }) : null;
  const parts = [["ofc_mem_decided", Gavel, "text-accent", g.items.filter((x) => !x.lesson)], ["ofc_mem_learned", GraduationCap, "text-violet-500", g.items.filter((x) => x.lesson)]].filter((p) => p[3].length);
  return (
    <div className="min-w-0 flex-1 p-4">
      <header className="mb-4 flex items-start gap-3"><div className="min-w-0 flex-1"><h3 className="text-[14.5px] font-semibold leading-snug [overflow-wrap:anywhere]" dir="auto">{g.title}</h3><p className="mt-0.5 text-[12px] text-subtle">{shortDay(g.at)}</p></div>{go && <Button onClick={go}><Eye size={13} />{t("ofc_look")}</Button>}</header>
      <div className={`grid gap-5 ${parts.length > 1 ? "lg:grid-cols-2" : ""}`}>{parts.map(([k, I, c, list]) => (
        <section key={k} className="min-w-0"><h4 className="mb-2 flex items-center gap-1.5 text-[12px] font-semibold text-muted"><I size={14} className={c} />{t(k)}<span className="font-normal tabular-nums text-subtle">{list.length}</span></h4>
          <ul className={`grid gap-2 ${parts.length > 1 ? "" : "lg:grid-cols-2"}`}><Paged items={list} size={12} sm className="lg:col-span-full">{(x) => <MemoryItem key={`${x.role || ""}${x.id}`} x={x} by={by} onEdit={onEdit} onDrop={onDrop} />}</Paged></ul></section>))}</div>
    </div>
  );
}

function ProjectPicker({ value, projects, onChange }) { // projects of the same name are told apart by their day, their jobs and their folder
  const t = useT(), tasks = useStore((s) => s.office.tasks), sessions = useStore((s) => s.sessions);
  const options = useMemo(() => {
    const home = new Map(sessions.map((x) => [x.id, x.project_id])), jobs = {};
    for (const k of Object.values(tasks)) { const p = home.get(k.session); if (p) (jobs[p] ||= []).push(k); }
    const row = (p) => { const mine = (jobs[p.id] || []).sort((a, b) => b.created - a.created), dir = p.path.split(/[\\/]/).pop(); return { value: p.id, label: p.name, icon: <span className="grid h-7 w-7 place-items-center rounded-lg bg-accent-soft text-accent"><FolderOpen size={14} /></span>, group: t(p.id === value ? "ofc_proj_now" : "ofc_proj_other"),
      hint: [fullWhen(p.created), mine[0]?.title || dir].join(" · "), badge: mine.length ? t("ofc_cal_count", { n: mine.length }) : undefined, keywords: `${p.path} ${mine.map((k) => k.title).join(" ")}` }; };
    return [...projects.filter((p) => p.id === value).map(row), { value: "", label: t("ofc_proj_none"), hint: t("ofc_proj_none_hint"), icon: <span className="grid h-7 w-7 place-items-center rounded-lg bg-hover"><FolderX size={14} /></span>, group: t("ofc_proj_other") }, ...projects.filter((p) => p.id !== value).map(row)];
  }, [projects, tasks, sessions, value, t]);
  return <Select value={value || ""} onChange={onChange} options={options} searchable ariaLabel={t("ofc_project")} renderValue={(o) => <span className="block leading-tight"><span className="block truncate font-medium">{o.label}</span><span className="block truncate text-[11px] text-subtle">{o.hint}</span></span>} />;
}

function Memory({ team }) {
  const t = useT(), projects = useStore((s) => s.projects), tick = useStore((s) => s.memoryTick), pid = team.project;
  const [data, setData] = useState(null), [edit, setEdit] = useState(null), [busy, setBusy] = useState(false);
  const load = useCallback(() => { if (pid) api.get(`/api/memory?project_id=${pid}`).then(setData).catch(() => setData({ notes: [], lessons: [] })); else setData(null); }, [pid]);
  useEffect(load, [load, tick]);
  const notes = (data?.notes || []).filter((n) => !n.history && n.scope === `project:${pid}`), lessons = (data?.lessons || []).flatMap((g) => (g.lessons || [g]).map((x) => ({ ...x, role: x.role || g.role })));
  const [by, setBy] = useState("task"), [q, setQ] = useState(""), [picked, setPicked] = useState(""), tasks = useStore((s) => s.office.tasks);
  const items = useMemo(() => [...notes.map((n) => ({ ...n, at: n.updated, text: n.name, more: n.description || n.body })), ...lessons.map((l) => ({ ...l, lesson: true, text: l.text || l.lesson }))].filter((x) => !q.trim() || `${x.text} ${x.more || ""}`.toLocaleLowerCase().includes(q.trim().toLocaleLowerCase())), [data, q]); // eslint-disable-line react-hooks/exhaustive-deps
  const groups = useMemo(() => { // every job with what was decided and learned in it, the newest first; or everything of one kind
    const all = Object.values(tasks), out = new Map();
    for (const x of items) {
      const task = by === "task" && (all.find((k) => x.chat && k.session === x.chat) || (!x.chat && x.lesson && all.find((k) => k.started && k.started <= x.at && x.at <= (k.ended || Infinity) + 60)));
      const id = by === "kind" ? (x.lesson ? x.role : "notes") : task ? task.id : x.chat || (x.lesson || x.by !== "user" ? "older" : "yours");
      const title = by === "kind" ? (x.lesson ? kindName(x.role, t) : t("ofc_mem_notes")) : task ? task.title : id === "yours" ? t("ofc_mem_yours") : data.chats?.[x.chat] || t("ofc_mem_older");
      if (!out.has(id)) out.set(id, { id, title, task, items: [], at: 0 });
      const g = out.get(id); g.items.push(x); g.at = Math.max(g.at, x.at);
    }
    const rank = (g) => (g.id === "yours" || g.id === "notes" ? 0 : g.id === "older" ? 2 : 1);
    for (const g of out.values()) g.items.sort((a, b) => Boolean(a.lesson) - Boolean(b.lesson) || b.at - a.at);
    return [...out.values()].sort((a, b) => rank(a) - rank(b) || b.at - a.at);
  }, [items, tasks, by, t]); // eslint-disable-line react-hooks/exhaustive-deps
  const act = async (f) => { setBusy(true); try { await f(); load(); return true; } catch (e) { say(e); return false; } finally { setBusy(false); } };
  const open = async (n) => { if (!n) return setEdit({ name: "", body: "" }); setEdit({ id: n.id, name: n.name, body: n.body || "", type: n.type, description: n.description }); };
  const shown = groups.find((g) => g.id === picked) || groups[0];
  return (
    <section>
      <Head icon={BookMarked} title={t("ofc_memory")} desc={t("ofc_memory_desc")}>{pid && <Button onClick={() => open(null)}><Plus size={14} />{t("ofc_new_note")}</Button>}</Head>
      <div className="mb-3 grid items-end gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
        <div className="min-w-0"><span className="mb-1 block text-[12px] text-muted">{t("ofc_project")}</span><div className="flex gap-2"><div className="min-w-0 max-w-[560px] flex-1"><ProjectPicker value={pid} projects={projects} onChange={(v) => saveTeam({ project: v })} /></div>{!pid && <Button disabled={busy} onClick={() => act(async () => { await api.post("/api/office/project"); useStore.getState().listsChanged("chats"); })}><Plus size={13} />{t("ofc_make_project")}</Button>}</div></div>
        {pid && data && (items.length > 1 || q) && <div className="flex flex-wrap items-center gap-2">
          <div className="relative w-[200px]"><Search size={14} className="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-subtle" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("ofc_mem_find")} aria-label={t("ofc_mem_find")} className={`${inputCls} !ps-8`} /></div>
          <div className="flex rounded-xl bg-hover p-0.5">{[["task", "ofc_mem_by_task"], ["kind", "ofc_mem_by_kind"]].map(([id, k]) => <button key={id} type="button" aria-pressed={by === id} onClick={() => setBy(id)} className={`h-8 rounded-[10px] px-3 text-[12.5px] ${by === id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>{t(k)}</button>)}</div></div>}
      </div>
      {pid && !data && <div className="grid h-24 place-items-center text-subtle"><Loader2 size={18} className="animate-spin" /></div>}
      {pid && data && (items.length === 0 ? <p className="rounded-2xl border border-dashed border-line px-4 py-8 text-center text-[12.5px] text-subtle">{t(q ? "no_results" : "ofc_memory_empty")}</p> : (
        <div className="overflow-hidden rounded-2xl border border-line bg-panel md:flex">
          {groups.length > 1 && <nav className="max-h-[230px] shrink-0 space-y-1 overflow-y-auto border-b border-line p-2 md:max-h-[560px] md:w-[290px] md:border-b-0 md:border-e" aria-label={t("ofc_memory")}>{groups.map((g) => { const on = g === shown, I = g.id === "yours" ? PenLine : g.id === "notes" ? Gavel : by === "kind" ? GraduationCap : ClipboardCheck; return (
            <button key={g.id} type="button" aria-pressed={on} onClick={() => setPicked(g.id)} title={g.title} className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-start transition ${on ? "bg-elev shadow-sm" : "hover:bg-hover"}`}>
              <span className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg ${on ? "bg-accent text-accent-fg" : "bg-hover text-muted"}`}><I size={15} /></span><span className="min-w-0 flex-1 leading-tight"><span className={`block truncate text-[12.5px] ${on ? "font-semibold" : "font-medium"}`} dir="auto">{g.title}</span><span className="mt-0.5 block text-[11px] text-subtle">{shortDay(g.at)}</span></span><span className="shrink-0 rounded-full bg-hover px-1.5 text-[10.5px] tabular-nums text-muted">{g.items.length}</span>
            </button>); })}</nav>}
          <MemoryDetail key={`${by}${shown.id}`} g={shown} by={by} onEdit={open} onDrop={(x) => act(() => api.del(x.lesson ? `/api/memory/lessons/${x.role}/${x.id}?project_id=${pid}` : `/api/memory/${x.id}`))} />
        </div>))}
      {edit && <Modal title={t(edit.id ? "ofc_edit_note" : "ofc_new_note")} onClose={() => setEdit(null)} footer={<><Button onClick={() => setEdit(null)}>{t("cancel")}</Button><Button variant="primary" disabled={busy || !edit.name.trim() || !edit.body.trim()} onClick={async () => { const b = { name: edit.name.trim(), body: edit.body.trim(), description: edit.description || "", type: edit.type || "project", scope: `project:${pid}` }; if (await act(() => (edit.id ? api.put(`/api/memory/${edit.id}`, b) : api.post("/api/memory", b)))) setEdit(null); }}>{t("save")}</Button></>}>
        <div className="space-y-3"><input autoFocus value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} placeholder={t("ofc_note_title")} className={inputCls} /><textarea rows={5} value={edit.body} onChange={(e) => setEdit({ ...edit, body: e.target.value })} placeholder={t("ofc_note_text")} className={`${inputCls} max-h-80 !resize-none [field-sizing:content]`} /></div>
      </Modal>}
    </section>
  );
}

const Head = ({ icon: I, title, desc, children }) => <div className="mb-3 flex flex-wrap items-start gap-3"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent"><I size={17} /></span><div className="min-w-[180px] flex-1"><h2 className="text-[15px] font-semibold leading-tight">{title}</h2><p className="mt-0.5 text-[12.5px] leading-snug text-muted">{desc}</p></div>{children}</div>;

export default function Team({ able, states }) {
  const t = useT(), team = useStore((s) => s.office.team), cli = useStore((s) => s.cliAgents), model = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const [dialog, setDialog] = useState(null), stats = team?.stats || {};
  const used = useMemo(() => (team?.people || []).reduce((o, p) => ({ ...o, [p.role]: (o[p.role] || 0) + 1 }), {}), [team]);
  if (!team) return <div className="grid flex-1 place-items-center text-subtle"><Loader2 className="animate-spin" /></div>;
  return (
    <div className="min-h-0 flex-1 overflow-y-auto"><div className="mx-auto max-w-[1180px] space-y-9 p-4 sm:p-6">
      <section>
        <Head icon={Users} title={t("ofc_team")} desc={t("ofc_team_desc")}><Button variant="primary" disabled={team.people.length >= 40} onClick={() => setDialog({ person: null })}><UserPlus size={14} />{t("ofc_new_person")}</Button></Head>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <div role="button" tabIndex={0} onKeyDown={enterKey(() => setDialog({ person: "lead" }))} onClick={() => setDialog({ person: "lead" })} className="relative cursor-pointer overflow-hidden rounded-3xl border border-accent/40 bg-accent-soft/50 p-4 transition hover:shadow-md">
            <Crown size={15} className="absolute end-4 top-4 text-accent" />
            <div className="flex items-center gap-3"><Face look={team.lead.look} size={64} /><div className="min-w-0"><div className="truncate text-[15px] font-semibold">{team.lead.name}</div><span className="text-[12px] font-medium text-accent">{t("office_lead")}</span><div className="truncate text-[11px] text-subtle rtl:text-right" dir="ltr">{model.split(":").slice(1).join(":") || model || "—"}</div></div></div>
            <p className="mt-3 text-[12px] leading-snug text-muted">{t("ofc_lead_does")}</p>
            <LevelPick person="lead" team={team} className="mt-3 w-40" />
          </div>
          {team.people.map((p) => { const r = roleOf(team, p.role), s = stats[p.id], a = able?.[p.id], now = states[p.id]; return (
            <div key={p.id} role="button" tabIndex={0} onKeyDown={enterKey(() => setDialog({ person: p }))} onClick={() => setDialog({ person: p })} className={`group cursor-pointer rounded-3xl border border-line bg-elev p-4 transition hover:border-accent/50 hover:shadow-md ${p.on ? "" : "opacity-60"}`}>
              <div className="flex items-center gap-3">
                <Face look={p.look} size={64} state={!p.on ? undefined : now ? now.state : a?.ok === false ? "waiting" : "ready"} />
                <div className="min-w-0 flex-1"><div className="flex items-center gap-1.5"><span className="truncate text-[15px] font-semibold">{p.name}</span><Pencil size={12} className="shrink-0 text-subtle opacity-0 group-hover:opacity-100" /></div><RoleChip role={r} name={roleName(r, t) || t("ofc_no_role")} /><div className="mt-0.5 truncate text-[11px] text-subtle rtl:text-right" dir="ltr">{agentName(p.agent, cli, t)}</div></div>
                <span className="flex items-center gap-1.5 self-start" onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.stopPropagation()}><button type="button" title={t("ofc_let_go")} aria-label={`${t("ofc_let_go")}: ${p.name}`} onClick={() => letGo(p, team, t)} className="rounded-lg p-1.5 text-subtle hover:bg-danger/10 hover:text-danger"><Trash2 size={15} /></button><Toggle checked={p.on} label={p.name} onChange={(on) => saveTeam({ people: team.people.map((x) => (x.id === p.id ? { ...x, on } : x)) })} /></span>
              </div>
              <p className="mt-3 line-clamp-2 text-[12px] leading-snug text-muted">{dutiesOf(r, t).join(" · ") || p.note}</p>
              <div className="mt-3 flex items-center gap-1.5 text-[11.5px] text-subtle"><LevelPick person={p} team={team} className="w-36 shrink-0" /><span className="flex-1" />{now ? <><Dot state={now.state} live /><span className="truncate text-ok">{now.words}</span></> : a?.ok === false && p.on ? <span className="text-warn">{t(`ofc_able_${a.why}`)}</span> : s ? <span className="truncate">{t("ofc_did", { n: s.done, f: s.files, time: fmtDur(t, s.secs * 1000) })}</span> : <span>{t("ofc_did_none")}</span>}</div>
            </div>); })}
        </div>
      </section>
      <section>
        <Head icon={Boxes} title={t("ofc_crews")} desc={t("ofc_crews_desc")}><Button disabled={!team.people.length} onClick={() => setDialog({ crew: null })}><Plus size={14} />{t("ofc_new_crew")}</Button></Head>
        {team.crews?.length > 0 && <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{team.crews.map((c) => { const who = c.who.map((id) => team.people.find((p) => p.id === id)).filter(Boolean); return (
          <button key={c.id} type="button" onClick={() => setDialog({ crew: c })} className="group flex items-center gap-3 rounded-2xl border border-line bg-elev p-3 text-start transition hover:border-accent/50"><span className="flex shrink-0 -space-x-2 rtl:space-x-reverse">{who.slice(0, 4).map((p) => <Face key={p.id} look={p.look} size={34} ring />)}</span>
            <span className="min-w-0 flex-1"><span className="block truncate text-[13px] font-medium">{c.name}</span><span className="block truncate text-[11.5px] text-subtle">{who.map((p) => p.name).join(", ") || t("ofc_crew_empty")}</span></span><Pencil size={12} className="shrink-0 text-subtle opacity-0 group-hover:opacity-100" /></button>); })}</div>}
      </section>
      <section>
        <Head icon={GraduationCap} title={t("ofc_roles")} desc={t("ofc_roles_desc")}><Button onClick={() => setDialog({ role: null })}><Plus size={14} />{t("ofc_new_role")}</Button></Head>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{team.roles.map((r) => <button key={r.id} type="button" onClick={() => setDialog({ role: r })} className="group flex items-start gap-3 rounded-2xl border border-line bg-elev p-3 text-start transition hover:border-accent/50"><Mark icon={r.icon} color={r.color} size={36} /><span className="min-w-0 flex-1"><span className="flex items-center gap-1.5 text-[13px] font-medium"><span className="truncate">{roleName(r, t)}</span>{used[r.id] > 0 && <span className="rounded-full bg-hover px-1.5 text-[10.5px] text-muted">{used[r.id]}</span>}</span><span className="mt-0.5 line-clamp-2 text-[11.5px] leading-snug text-subtle">{dutiesOf(r, t).join(" · ")}</span></span><Pencil size={12} className="mt-1 shrink-0 text-subtle opacity-0 group-hover:opacity-100" /></button>)}</div>
      </section>
      <section>
        <Head icon={FolderOpen} title={t("ofc_works")} desc={t("ofc_works_desc")}><Button onClick={() => setDialog({ work: null })}><Plus size={14} />{t("ofc_new_work")}</Button></Head>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">{team.works.map((w) => <button key={w.id} type="button" onClick={() => setDialog({ work: w })} className="rounded-2xl border border-line bg-elev p-3 text-start transition hover:border-accent/50"><span className="flex items-center gap-2.5"><Mark icon={w.icon} color={roleOf(team, w.roles[0])?.color} size={32} /><span className="min-w-0 truncate text-[13px] font-medium">{workName(w, t)}</span></span><span className="mt-2 flex flex-wrap gap-1">{w.roles.map((id) => <RoleChip key={id} role={roleOf(team, id)} name={roleName(roleOf(team, id), t)} />)}</span></button>)}</div>
      </section>
      <Memory team={team} />
      {dialog && "person" in dialog && <PersonDialog person={dialog.person} onClose={() => setDialog(null)} />}
      {dialog && "role" in dialog && <RoleDialog role={dialog.role} onClose={() => setDialog(null)} />}
      {dialog && "crew" in dialog && <CrewDialog crew={dialog.crew} able={able} onClose={() => setDialog(null)} />}
      {dialog && "work" in dialog && <WorkDialog work={dialog.work} onClose={() => setDialog(null)} />}
    </div></div>
  );
}
