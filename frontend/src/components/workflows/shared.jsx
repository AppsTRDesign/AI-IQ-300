import { useEffect, useMemo, useState } from "react";
import {
  Bell, CalendarClock, CheckCircle2, CircleSlash, Clock, FileSpreadsheet, FileText, Film, GitBranch, Globe, HardDriveUpload, Image, Loader2, Mail,
  MessageCircle, MousePointerClick, Play, Reply, Sparkles, StopCircle, Terminal, Timer, TriangleAlert, Users, Volume2, Wrench, XCircle, Zap,
} from "lucide-react";
import { useStore } from "../../lib/store";
import { CapIcons, capsHint } from "../Caps";

// What every part of the Automations page shares: the step kinds, names for people, schedules in words, run states.

export const TYPES = {
  trigger: { icon: Zap, tone: "text-amber-500 bg-amber-500/10" },
  ai: { icon: Sparkles, tone: "text-violet-500 bg-violet-500/10" },
  team: { icon: Users, tone: "text-blue-500 bg-blue-500/10" },
  tool: { icon: Wrench, tone: "text-sky-500 bg-sky-500/10" },
  gdrive: { icon: HardDriveUpload, tone: "text-green-600 bg-green-500/10" },
  gmail: { icon: Mail, tone: "text-red-500 bg-red-500/10" },
  gsheet: { icon: FileSpreadsheet, tone: "text-emerald-600 bg-emerald-500/10" },
  condition: { icon: GitBranch, tone: "text-orange-500 bg-orange-500/10" },
  delay: { icon: Timer, tone: "text-teal-500 bg-teal-500/10" },
  notify: { icon: Bell, tone: "text-pink-500 bg-pink-500/10" },
  reply: { icon: Reply, tone: "text-emerald-500 bg-emerald-500/10" },
};
const TOOL_ICON = { web_search: Globe, research: Globe, fetch_url: Globe, make_doc: FileText, write_file: FileText, read_document: FileText,
  generate_image: Image, stock_photo: Image, edit_video: Film, generate_video: Film, animate_image: Film, text_to_speech: Volume2, sound_effect: Volume2, run: Terminal };
export const iconOf = (type, tool) => (type === "tool" && TOOL_ICON[tool]) || (TYPES[type] || TYPES.tool).icon;

export function StepIcon({ type, tool, size = 17, box = "h-9 w-9" }) {
  const I = iconOf(type, tool);
  return <span className={`grid ${box} shrink-0 place-items-center rounded-xl ${(TYPES[type] || TYPES.tool).tone}`}><I size={size} /></span>;
}

// The tools' names and texts for people (languages/*.json wftn_<tool>, wft_<tool>, wfa_<arg>, wfp_<tool>__<arg>); the
// registry's own English text, written for models, only when a language has none.
const own = (t, key, fallback) => { const v = t(key); return v && v !== key ? v : fallback; };
export const toolName = (t, name) => own(t, `wftn_${name}`, String(name || "").replace(/_/g, " "));
export const toolDesc = (t, x) => own(t, `wft_${x.name}`, x.description);
export const argName = (t, k) => own(t, `wfa_${k}`, String(k).replace(/_/g, " "));
export const argHint = (t, tool, k, sch) => own(t, `wfp_${tool}__${k}`, sch.description ? String(sch.description) : "");

export const CHANNELS = ["telegram", "discord", "whatsapp", "sms", "webhook"]; // where a "message received" trigger listens
const CH_NAME = { telegram: "Telegram", discord: "Discord", whatsapp: "WhatsApp", sms: "SMS" };
export const chName = (t, c) => (c === "webhook" ? t("wf_ch_webhook") : CH_NAME[c] || "?");
export const channelName = (t, c) => ({ desktop: t("nt_desktop").split(" (")[0], push: t("nt_push"), sms: "SMS" })[c] || c[0].toUpperCase() + c.slice(1);

// ---------- dates and schedules in words ----------
const lang = () => document.documentElement.lang || "en";
export const clock = (sec) => new Date(sec * 1000).toLocaleTimeString(lang(), { hour: "2-digit", minute: "2-digit" });
export const when = (sec) => new Date(sec * 1000).toLocaleString(lang(), { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
export const fullWhen = (sec) => new Date(sec * 1000).toLocaleString(lang(), { dateStyle: "long", timeStyle: "short" });
const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
export function dayName(sec) { // Today, Yesterday, else the date
  const diff = Math.round((startOfDay(new Date(sec * 1000)) - startOfDay(new Date())) / 864e5);
  const s = Math.abs(diff) < 2 ? new Intl.RelativeTimeFormat(lang(), { numeric: "auto" }).format(diff, "day")
    : new Date(sec * 1000).toLocaleDateString(lang(), { day: "numeric", month: "long", year: "numeric" });
  return s.charAt(0).toLocaleUpperCase(lang()) + s.slice(1);
}
export function ago(sec) {
  const s = Math.round(sec - Date.now() / 1000), f = new Intl.RelativeTimeFormat(lang(), { numeric: "auto", style: "short" });
  for (const [unit, n] of [["day", 86400], ["hour", 3600], ["minute", 60]]) if (Math.abs(s) >= n) return f.format(Math.trunc(s / n), unit);
  return f.format(0, "minute");
}
const unit = (n, u) => new Intl.NumberFormat(lang(), { style: "unit", unit: u, unitDisplay: "short" }).format(n);
export function duration(sec) {
  const s = Math.max(1, Math.round(sec || 0));
  if (s < 60) return unit(s, "second");
  if (s < 3600) return [unit(Math.floor(s / 60), "minute"), s % 60 ? unit(s % 60, "second") : ""].filter(Boolean).join(" ");
  return [unit(Math.floor(s / 3600), "hour"), Math.floor((s % 3600) / 60) ? unit(Math.floor((s % 3600) / 60), "minute") : ""].filter(Boolean).join(" ");
}
export const weekday = (d, style = "long") => new Date(2026, 1, 1 + (d % 7)).toLocaleDateString(lang(), { weekday: style }); // 1 February 2026 is a Sunday

function byDays(t, days, time) {
  const set = [...new Set(days.map((d) => d % 7))].sort((a, b) => ((a || 7) - (b || 7)));
  if (set.length === 7) return t("wf_s_daily", { time });
  if (set.join() === "1,2,3,4,5") return t("wf_s_workdays", { time });
  if (set.join() === "6,0") return t("wf_s_weekend", { time });
  if (set.length === 1) return t("wf_s_weekly", { day: weekday(set[0]), time });
  return `${set.map((d) => weekday(d, "short")).join(", ")} ${time}`;
}
function cronDays(f) { // "1-5", "1,3", "mon-fri" -> [1, 2, ...]; null when it is more than that
  const names = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];
  const num = (x) => (names.includes(x) ? names.indexOf(x) : /^[0-7]$/.test(x) ? Number(x) : NaN);
  const out = [];
  for (const part of f.split(",")) {
    const [a, b] = part.split("-").map(num);
    if (Number.isNaN(a) || (b !== undefined && Number.isNaN(b))) return null;
    for (let i = a; i <= (b ?? a); i += 1) out.push(i);
  }
  return out;
}
export function scheduleText(t, p = {}) {
  const kind = p.kind || "manual", time = p.time || "09:00";
  const every = (n) => (n % 60 === 0 ? t("wf_s_hours", { n: n / 60 }) : t("wf_trig_every", { n }));
  if (kind === "daily") return byDays(t, p.days || [0, 1, 2, 3, 4, 5, 6], time);
  if (kind === "monthly") return t("wf_s_monthly", { day: p.day || 1, time });
  if (kind === "once") return p.at ? new Date(p.at).toLocaleString(lang(), { dateStyle: "medium", timeStyle: "short" }) : t("wf_trig_once");
  if (kind === "interval") return every(p.minutes || 60);
  if (kind === "message") return t("wf_trig_msg_on", { ch: chName(t, p.channel || "telegram") });
  if (kind === "cron") {
    const [m, h, dom, mon, dow] = String(p.cron || "").toLowerCase().trim().split(/\s+/);
    if (/^\d+$/.test(m) && /^\d+$/.test(h) && mon === "*") {
      const at = `${h.padStart(2, "0")}:${m.padStart(2, "0")}`;
      if (dom === "*" && dow === "*") return t("wf_s_daily", { time: at });
      const days = dom === "*" && dow ? cronDays(dow) : null;
      if (days) return byDays(t, days, at);
      if (/^\d+$/.test(dom) && dow === "*") return t("wf_s_monthly", { day: dom, time: at });
    }
    if (/^\*\/\d+$/.test(m) && [h, dom, mon, dow].every((x) => x === "*")) return every(Number(m.slice(2)));
    return `${t("wf_s_custom")} · ${p.cron || ""}`;
  }
  return t("wf_trig_manual");
}
export const triggerOf = (wf) => (wf.nodes || []).find((n) => n.type === "trigger");
export const triggerIcon = (p = {}) => ({ manual: MousePointerClick, message: MessageCircle, once: CalendarClock })[p.kind || "manual"] || Clock;

// ---------- a step on the canvas and in lists ----------
export const nodeTitle = (t, n) => n.label || (n.type === "tool" && n.params?.tool ? toolName(t, n.params.tool) : t(`wf_type_${n.type}`));
export function subtitle(t, n) {
  const p = n.params || {};
  if (n.type === "trigger") return scheduleText(t, p);
  if (n.type === "tool" && p.tool && !n.label) return Object.values(p.args || {}).find((v) => typeof v === "string" && v.trim()) || t(`wft_${p.tool}`).split(/[.。]/)[0]; // its name is the title already
  if (n.type === "tool") return p.tool ? toolName(t, p.tool) : t("wf_choose_tool");
  if (n.type === "ai") return p.model ? p.model.split(":").slice(1).join(":") || p.model : t("wf_model_auto");
  if (n.type === "condition") {
    const rules = rulesOf(p), r = rules[0];
    const one = r.op === "ai" ? r.right || t("wf_op_ai") : `${t(`wf_op_${r.op || "contains"}`)} ${r.right || ""}`.trim();
    return rules.length > 1 ? `${one} +${rules.length - 1}` : one;
  }
  if (n.type === "delay") return p.until ? t("wf_until", { time: p.until }) : duration(p.seconds || 0);
  if (n.type === "team") return String(p.task || "").split("\n")[0];
  if (n.type === "notify") return p.title || "";
  if (n.type === "reply") return p.text || "";
  if (n.type === "gmail") return p.to || t("wf_to_me");
  return t(`wf_type_${n.type}_desc`);
}
export const rulesOf = (p) => (p.rules?.length ? p.rules : [{ left: p.left || "", op: p.op || "contains", right: p.right || "" }]);

// ---------- run states ----------
export const RUN = {
  ok: { icon: CheckCircle2, tone: "text-ok", bg: "bg-ok/10", key: "wf_run_ok" },
  warned: { icon: TriangleAlert, tone: "text-warn", bg: "bg-warn/10", key: "wf_run_warned" },
  error: { icon: XCircle, tone: "text-danger", bg: "bg-danger/10", key: "wf_run_error" },
  running: { icon: Loader2, tone: "text-accent", bg: "bg-accent-soft", key: "wf_run_running" },
  stopped: { icon: StopCircle, tone: "text-warn", bg: "bg-warn/10", key: "wf_run_stopped" },
  missed: { icon: CircleSlash, tone: "text-subtle", bg: "bg-hover", key: "wf_run_missed" },
};
export const runState = (r) => RUN[r?.status === "ok" && r.warned ? "warned" : r?.status] || RUN.stopped;
export const STEP = {
  done: { icon: CheckCircle2, tone: "text-ok" }, error: { icon: XCircle, tone: "text-danger" }, running: { icon: Loader2, tone: "text-accent" },
  skipped: { icon: CircleSlash, tone: "text-subtle" }, stopped: { icon: StopCircle, tone: "text-warn" }, waiting: { icon: Clock, tone: "text-subtle" },
};
export function StateIcon({ of, size = 16, className = "" }) {
  const I = of.icon;
  return <I size={size} className={`shrink-0 ${of.tone} ${I === Loader2 ? "animate-spin" : ""} ${className}`} />;
}
export const startedBy = (t, trig) => (trig?.kind === "message" ? (trig.channel === "test" ? t("wf_by_hand") : chName(t, trig.channel))
  : t(trig?.kind === "schedule" ? "wf_by_schedule" : "wf_by_hand"));
export { Play };

// ---------- hooks ----------
export function useWide(q = "(min-width: 768px)") {
  const [wide, setWide] = useState(() => matchMedia(q).matches);
  useEffect(() => {
    const mq = matchMedia(q);
    const on = () => setWide(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [q]);
  return wide;
}
export function useModelOptions(t) {
  const models = useStore((s) => s.models);
  return useMemo(() => [{ value: "", label: t("wf_model_auto") }, ...Object.entries(models).flatMap(([pid, p]) =>
    (p.models || []).map((m) => ({ value: `${pid}:${m.id}`, label: m.id, icons: <CapIcons m={m} />, keywords: capsHint(t, m), group: `${p.name} · ${p.local ? t("local") : t("cloud")}` })))], [models, t]);
}
