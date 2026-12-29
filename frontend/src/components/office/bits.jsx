import { useSeconds } from "../../lib/second";
import { useEffect, useMemo, useState } from "react";
import { BookOpen, Bot, Brain, Building2, Calculator, Camera, ChartColumn, Database, FileText, FlaskConical, Globe, Heart, Languages, LayoutTemplate, Megaphone, Music, Palette, Plug, PenLine, Rocket, Scale, Search, Server, Share2, ShieldCheck, ShoppingCart, Smartphone, Sparkles, Star, Wrench } from "lucide-react";
import { api } from "../../lib/api";
import { isSqlite, isTextFile, docKind, fileType, isAudio, isImage, isVideo, isWebPage } from "../../lib/fileTypes";
import { useStore, useT } from "../../lib/store";
import { levelNow, saveLevel, useCaps, useLevelOptions } from "../../lib/effort";
import { fmtDur } from "../ActivityTrace";
import { CapIcons, capsHint } from "../Caps";
import Select from "../Select";

// Small things every page of the office shares: faces, role marks, states, files.

const FACES = Object.values(import.meta.glob("../../office/faces/*.webp", { eager: true, import: "default", query: "?url" }));
const NAMES = Object.keys(import.meta.glob("../../office/faces/*.webp"));
const FACE = NAMES.reduce((o, k, i) => ({ ...o, [k.match(/(\d+)\.webp$/)[1]]: FACES[i] }), {});
export const LOOKS = 13;
const BACK = ["#d5d9ea", "#fbdccf", "#d3e0fa", "#cfece4", "#e3d8f6", "#fbe9c4", "#d3dee8", "#fbd3de", "#dcebd3", "#d9e0ea", "#f8dcea", "#cdeaf0", "#e2e4ea"]; // behind a face, from its shirt

export const TONE = { working: "bg-ok", waiting: "bg-warn", done: "bg-accent", error: "bg-danger", queued: "bg-subtle", stopped: "bg-subtle", skipped: "bg-subtle", ready: "bg-ok" };
export const TEXT = { working: "text-ok", waiting: "text-warn", done: "text-accent", error: "text-danger" };
export const say = (e) => useStore.getState().notify(e.message, "error");
export const Dot = ({ state, live }) => <span className={`h-2 w-2 shrink-0 rounded-full ${TONE[state] || "bg-subtle"} ${live ? "animate-pulse motion-reduce:animate-none" : ""}`} />;

export function Face({ look = 0, size = 32, state, className = "", ring }) {
  const n = ((look % LOOKS) + LOOKS) % LOOKS;
  return (
    <span className={`relative inline-block shrink-0 ${className}`} style={{ width: size, height: size }}>
      <span className={`block h-full w-full overflow-hidden rounded-full ${ring ? "ring-2 ring-panel" : ""}`} style={{ background: BACK[n] }}><img src={FACE[n]} alt="" draggable={false} className="h-full w-full object-cover" /></span>
      {state && <span className={`absolute -bottom-px -end-px h-[28%] max-h-3 w-[28%] max-w-3 rounded-full border-2 border-panel ${TONE[state] || "bg-subtle"}`} />}
    </span>
  );
}

const ICONS = { layout: LayoutTemplate, server: Server, palette: Palette, phone: Smartphone, flask: FlaskConical, search: Search, share: Share2, globe: Globe, chart: ChartColumn, pen: PenLine, languages: Languages, megaphone: Megaphone, file: FileText, wrench: Wrench,
  star: Star, shield: ShieldCheck, camera: Camera, music: Music, cart: ShoppingCart, heart: Heart, book: BookOpen, database: Database, bot: Bot, rocket: Rocket, calculator: Calculator, scale: Scale, office: Building2 };
export const ICON_NAMES = Object.keys(ICONS);
export const COLORS = ["#4470c9", "#3f9b87", "#c8506f", "#2f8fa3", "#e0a43c", "#8a63d2", "#46617d", "#5f8f4f", "#e2725b", "#5a6b86", "#d9574c", "#7b7f8c"];
export function Mark({ icon, color = "#5a6b86", size = 28, className = "" }) {
  const I = ICONS[icon] || Star;
  return <span className={`grid shrink-0 place-items-center rounded-[30%] ${className}`} style={{ width: size, height: size, color: `color-mix(in srgb, ${color} 80%, var(--color-fg))`, background: `color-mix(in srgb, ${color} 15%, transparent)` }}><I size={Math.round(size * 0.55)} /></span>;
}
export const RoleChip = ({ role, name }) => (role || name ? <span className="inline-flex min-w-0 max-w-full items-center rounded-md px-1.5 py-px text-[10.5px] font-medium leading-[1.55]" style={role ? { color: `color-mix(in srgb, ${role.color} 78%, var(--color-fg))`, background: `color-mix(in srgb, ${role.color} 14%, transparent)` } : undefined}><span className="truncate">{name}</span></span> : null);

export function Elapsed({ from, to }) {
  const t = useT(), secs = useSeconds(from && !to ? from * 1000 : 0, !to);
  return from ? <span className="tabular-nums">{fmtDur(t, to ? Math.max(0, to - from) * 1000 : secs * 1000)}</span> : null;
}

// a file of a task opens in its viewer right here; the chat it belongs to says where it lies
export async function openTaskFile(sid, path) {
  const st = useStore.getState(), base = `/api/sessions/${sid}`, set = (dialog) => useStore.setState({ dialog: { ...dialog, base } });
  if (!sid) return;
  if (/\/$/.test(path)) return st.openFolder(path, sid); // a folder of the task: its chat's Files page (finding 1420)
  if (docKind(path)) return set({ type: "preview", path });
  if (isImage(path)) return set({ type: "images", paths: [path], index: 0 });
  if (isVideo(path) || isAudio(path)) return set({ type: "media", path, kind: isVideo(path) ? "video" : "audio" });
  if (isWebPage(path)) return st.browse({ path, base });
  if (isSqlite(path)) return set({ type: "sqlite", path }); // tables, not the bytes of the file (finding 677)
  if (!isTextFile(path)) return window.open(`${base}/fs/raw?path=${encodeURIComponent(path)}&download=true`);
  try { const r = await api.get(`${base}/file?path=${encodeURIComponent(path)}`); st.openBuffer({ id: `${base}:${path}`, path, base, content: r.content, saved: r.content, readonly: r.readonly }); } catch (e) {
    // a folder named without its "/" (finding 1420)
    if (e.status === 404 && await api.get(`${base}/fs/list?path=${encodeURIComponent(path)}`).then(() => true, () => false)) return st.openFolder(path, sid);
    say(e);
  }
}
export function Files({ files, sid, max = 6 }) {
  const [all, setAll] = useState(false), list = all ? files : files.slice(0, max);
  if (!files?.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {list.map((f) => { const type = fileType(f), I = type.icon || FileText; return (
        <button key={f} type="button" title={f} disabled={!sid} onClick={() => openTaskFile(sid, f)} dir="ltr" className="flex max-w-full items-center gap-1.5 rounded-lg border border-line bg-bg px-2 py-1 text-[11.5px] transition enabled:hover:border-accent">
          <I size={12} className="shrink-0" style={type.color ? { color: type.color } : undefined} /><span className="truncate">{f.split("/").pop()}</span>
        </button>); })}
      {!all && files.length > max && <button type="button" onClick={() => setAll(true)} className="rounded-lg px-2 py-1 text-[11.5px] text-muted hover:bg-hover">+{files.length - max}</button>}
    </div>
  );
}

// a text of markdown or a page as one plain line, for a card
export const plain = (s) => String(s || "").replace(/```[\s\S]*?(```|$)/g, " ").replace(/<\/?[a-z][^<>\n]*(>|(?=<|$))/gim, " ").replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/^\s*[-:|\s]{3,}$/gm, " ").replace(/^[ \t]*>+ ?/gm, "").replace(/^\s*(#{1,6}|[-*+]|\d+\.)\s+/gm, "").replace(/[*`|~]+|__+/g, " ").replace(/\s+/g, " ").trim();
export const clockAt = (s) => new Date(s * 1000).toLocaleTimeString(document.documentElement.lang || undefined, { hour: "2-digit", minute: "2-digit" });

// every agent a member can work with: the coding agents and the cloud models that are switched on. A model of this computer
// can lead, but it is no member
export function useAgents() {
  const t = useT(), models = useStore((s) => s.models), cli = useStore((s) => s.cliAgents), settings = useStore((s) => s.settings);
  return useMemo(() => {
    const ext = settings?.external_agents || {}, pool = new Set((settings?.multi_model?.pool || []).map((e) => (typeof e === "string" ? e : e.model)));
    const can = (m) => (m ? { icons: <CapIcons m={m} />, keywords: capsHint(t, m) } : {});
    const cloud = Object.entries(models).filter(([, p]) => !p.local && !p.subscription).flatMap(([pid, p]) => p.models.map((m) => ({ value: `${pid}:${m.id}`, label: m.id, group: p.name || pid, ...can(m) }))), own = (c) => { const l = models[c.pid]?.models || []; return l.find((m) => m.id === ext[c.id]?.model) || l[0]; };
    return [{ value: "", label: t("ofc_agent_auto"), hint: t("ofc_agent_auto_hint") },
      // an installed coding agent: with the model of the settings, or with one of its own models
      ...cli.filter((c) => ext[c.id]?.enabled).flatMap((c) => [{ value: c.id, label: c.name, hint: t("ofc_agent_cli_hint", { model: ext[c.id].model || t("ofc_agent_auto") }), group: c.name, ...can(own(c)) },
        ...(models[c.pid]?.models || []).map((m) => ({ value: `${c.pid}:${m.id}`, label: m.name || m.id, hint: m.name && m.name !== m.id ? m.id : undefined, group: c.name, ...can(m) }))]),
      ...cloud.filter((o) => pool.has(o.value)).map((o) => ({ ...o, group: t("team_mode_pool") })), ...cloud.filter((o) => !pool.has(o.value))];
  }, [models, cli, settings, t]);
}
export const agentName = (agent, cli, t) => (agent ? cli.find((c) => c.id === agent)?.name || (agent.includes(":") ? agent.split(":").slice(1).join(":").split("/").pop() : agent) : t("ofc_agent_auto"));

// how long a person may think, changed where the person is shown; the levels are what the model itself offers
export function LevelPick({ person, team, className = "" }) { // person: "lead" or a member of the team
  const t = useT(), boss = person === "lead", now = useStore((s) => s.currentModel()), model = boss ? now : person.agent, caps = useCaps(model), levels = useLevelOptions(model);
  const prof = useStore((s) => s.settings?.model_profiles?.[model]);
  if (!levels || (boss && !model)) return null;
  const level = boss ? levelNow(prof, caps) : levels.some((l) => l.value === person.effort) ? person.effort : "";
  const save = (effort) => (boss ? saveLevel(model, effort) : api.put("/api/office/team", { people: team.people.map((x) => (x.id === person.id ? { ...x, effort } : x)) })).catch(say);
  return <span className={`block ${className}`} onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.stopPropagation()}><Select size="sm" value={level} onChange={save} options={levels} searchable={false} title={t("think_level")} ariaLabel={t("think_level")} renderValue={(o) => <span className="flex items-center gap-1.5"><Brain size={12} className="shrink-0 text-accent" /><span className="truncate">{o.label}</span></span>} /></span>;
}

export function useDark() { // the page's own theme, also when it follows the computer's
  const now = () => document.documentElement.classList.contains("dark"), [dark, setDark] = useState(now);
  useEffect(() => { const o = new MutationObserver(() => setDark(now())); o.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] }); return () => o.disconnect(); }, []);
  return dark;
}

// a skill as the user reads it: "Web design", "AIQ Claude SEO · technical"
export const skillTitle = (list, name, lang) => { const [head, part] = String(name).split("/"), x = list.find((s) => s.name === head); return `${x?.[`title_${lang}`] || x?.title || head}${part ? ` · ${part}` : ""}`; };
// the MCP servers a part was given
export const McpTags = ({ names }) => { const t = useT(); return String(names || "").split(",").map((x) => x.trim()).filter(Boolean).map((n) => <span key={n} title={t("team_mcp", { name: n })} className="inline-flex min-w-0 max-w-full items-center gap-1 text-[11px] text-muted"><Plug size={11} className="shrink-0 text-sky-500" /><span className="truncate">{n}</span></span>); };
// the skills a part is worked by (assigned by the lead, or those of the person's role)
export function SkillTags({ names, className = "" }) {
  const t = useT(), lang = useStore((s) => s.prefs.lang), list = useStore((s) => s.catalog.skills), all = String(names || "").split(",").map((x) => x.trim()).filter(Boolean);
  return all.map((n) => <span key={n} title={t("team_skill", { name: skillTitle(list, n, lang) })} className={`inline-flex min-w-0 max-w-full items-center gap-1 text-[11px] text-muted ${className}`}><Sparkles size={11} className="shrink-0 text-amber-500" /><span className="truncate">{skillTitle(list, n, lang)}</span></span>);
}
