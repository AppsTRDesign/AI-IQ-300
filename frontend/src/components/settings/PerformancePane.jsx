import { useEffect, useState } from "react";
import { AlertCircle, BadgeCheck, BookOpenText, CheckCircle2, ChevronDown, ClipboardCheck, Cloud, Code2, Coins, Cpu, FileText, FlaskConical, Gauge, Globe, Image as ImageIcon, Languages, LineChart, Loader2, MessageCircleQuestion, MessageSquare, PenLine, RefreshCw, Search, Sparkles, Terminal, Timer, Trash2, Users, Wrench, Zap } from "lucide-react";
import { useStore, useT, useListTick } from "../../lib/store";
import { api } from "../../lib/api";
import { formatTokens } from "../../lib/fileTypes";
import { explain } from "../../lib/errors";
import { gradeCls } from "../KindGrades";
import { Paged } from "../Pager";
import { Card, Page, Segmented } from "./parts";

// Settings page: Performance. What each model has really done here: first who is good at what, then each model on one
// line, opened with a click. Measured by the app (backend llm/modelstats.py); teams and MCP programs choose by it too.
const SOURCES = [["chat", MessageSquare], ["team", Users], ["asked", MessageCircleQuestion]];
const NOT_A_SKILL = new Set(["other", "chat", "team"]);
const barCls = (g) => (g >= 75 ? "bg-ok" : g >= 50 ? "bg-warn" : "bg-danger");
const one = (v) => new Intl.NumberFormat(document.documentElement.lang || undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(v);
const fmtTps = (v) => (v >= 100 ? Math.round(v) : one(v));
const shortName = (id) => id.slice(id.indexOf(":") + 1).split("/").pop();
// Each kind of work has its own sign and colour, the same in both parts of the page
const KIND = {
  code: [Code2, "bg-blue-500/12 text-blue-600 dark:text-blue-400"], tests: [FlaskConical, "bg-emerald-500/12 text-emerald-600 dark:text-emerald-400"],
  review: [ClipboardCheck, "bg-violet-500/12 text-violet-600 dark:text-violet-400"], research: [Search, "bg-amber-500/15 text-amber-600 dark:text-amber-400"],
  analysis: [LineChart, "bg-cyan-500/12 text-cyan-600 dark:text-cyan-400"], writing: [PenLine, "bg-pink-500/12 text-pink-600 dark:text-pink-400"],
  translation: [Languages, "bg-teal-500/12 text-teal-600 dark:text-teal-400"], documents: [FileText, "bg-orange-500/12 text-orange-600 dark:text-orange-400"],
  browser: [Globe, "bg-sky-500/12 text-sky-600 dark:text-sky-400"], media: [ImageIcon, "bg-fuchsia-500/12 text-fuchsia-600 dark:text-fuchsia-400"],
  commands: [Terminal, "bg-slate-500/15 text-slate-600 dark:text-slate-300"], chat: [MessageSquare, "bg-indigo-500/12 text-indigo-600 dark:text-indigo-400"],
  team: [Users, "bg-rose-500/12 text-rose-600 dark:text-rose-400"],
};
function KindIcon({ k, size = 32 }) {
  const [I, cls] = KIND[k] || [Sparkles, "bg-hover text-muted"];
  return <span className={`grid shrink-0 place-items-center rounded-xl ${cls}`} style={{ width: size, height: size }}><I size={Math.round(size / 2)} /></span>;
}
const RESULT = {
  verified: [BadgeCheck, "text-ok"], ok: [CheckCircle2, "text-ok"], partial: [AlertCircle, "text-warn"], fixed: [Wrench, "text-warn"],
  switched: [AlertCircle, "text-warn"], error: [AlertCircle, "text-danger"], stalled: [AlertCircle, "text-danger"],
};

function useDur() {
  const t = useT();
  return (ms) => {
    if (ms == null) return "–";
    if (ms < 1000) return `${Math.round(ms)} ms`;
    const s = ms / 1000;
    if (s < 60) return `${s < 10 ? one(s) : Math.round(s)} ${t("unit_s")}`;
    return `${Math.floor(s / 60)} ${t("unit_min")} ${Math.round(s % 60)} ${t("unit_s")}`;
  };
}

function Where({ id }) {
  const t = useT();
  const p = useStore((s) => s.models[id.split(":")[0]] || s.settings?.providers?.[id.split(":")[0]]);
  const agent = /^(codex-cli|claude-code|antigravity-cli):/.test(id);
  const [Icon, key] = agent ? [Terminal, "subscription"] : p?.local ? [Cpu, "local"] : [Cloud, "cloud"];
  return <span className="inline-flex shrink-0 items-center gap-1 text-[11px] text-subtle"><Icon size={12} />{t(key)}</span>;
}

const Bar = ({ value, className = "" }) => (
  <span className={`block h-1.5 overflow-hidden rounded-full bg-hover ${className}`}><span className={`block h-full rounded-full ${barCls(value)}`} style={{ width: `${value}%` }} /></span>
);

// Who to give which work: a line for each kind with its best model; the others are ranked under it, opened with a click
function BestRow({ kind, models }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [first, ...next] = models;
  const grade = (x) => <b className={`w-7 shrink-0 text-end text-[14px] font-semibold tabular-nums ${gradeCls(x.grade)}`}>{x.grade}</b>;
  return (
    <div>
      <button type="button" onClick={() => next.length && setOpen(!open)} aria-expanded={next.length ? open : undefined}
        className={`flex w-full items-center gap-3 px-4 py-3 text-start @md:px-5 ${next.length ? "hover:bg-hover/60" : "cursor-default"}`}>
        <KindIcon k={kind} />
        <span className="min-w-0 flex-1 @2xl:flex @2xl:items-center @2xl:gap-4">
          <span className="block text-[12px] text-muted @2xl:w-24 @2xl:shrink-0 @2xl:text-[13px]">{t(`kind_${kind}`)}</span>
          <span className="flex min-w-0 items-center gap-2 @2xl:flex-1">
            <span className="truncate text-[13px] font-medium" title={first[0]}>{shortName(first[0])}</span>
            {next.length > 0 && <span className="hidden shrink-0 rounded-full bg-hover px-2 py-0.5 text-[11px] text-muted @md:inline">{t("perf_more_models", { n: next.length })}</span>}
          </span>
        </span>
        <Bar value={first[1].grade} className="hidden w-36 shrink-0 @2xl:block" />
        {grade(first[1])}
        <ChevronDown size={16} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""} ${next.length ? "" : "invisible"}`} />
      </button>
      {open && (
        <div className="fade-in border-t border-line bg-panel/50 py-1.5">
          <Paged items={next} size={5} sm>{([m, x], i) => (
            <div key={m} className="flex items-center gap-3 px-4 py-1.5 text-[12.5px] @md:px-5" title={m}>
              <span className="grid h-6 w-8 shrink-0 place-items-center text-[12px] font-semibold tabular-nums text-subtle">{i + 2}.</span>
              <span className="min-w-0 flex-1 truncate">{shortName(m)}</span>
              <span className="hidden shrink-0 text-[11.5px] text-subtle @md:inline">{t("perf_works", { n: x.tasks })}</span>
              <Bar value={x.grade} className="hidden w-36 shrink-0 @2xl:block" />
              {grade(x)}<span className="w-4 shrink-0" />
            </div>)}</Paged>
        </div>
      )}
    </div>
  );
}

function BestFor({ rows }) {
  const t = useT();
  const kinds = {};
  for (const [m, v] of rows) for (const [k, x] of Object.entries(v.kinds || {})) if (!NOT_A_SKILL.has(k) && x.tasks) (kinds[k] ||= []).push([m, x]);
  const list = Object.entries(kinds).sort((a, b) => b[1].reduce((n, r) => n + r[1].tasks, 0) - a[1].reduce((n, r) => n + r[1].tasks, 0));
  if (!list.length) return null;
  return (
    <Card title={t("perf_best")} desc={t("perf_best_desc")}>
      {list.map(([k, models]) => <BestRow key={k} kind={k} models={models.sort((a, b) => b[1].grade - a[1].grade || b[1].tasks - a[1].tasks)} />)}
    </Card>
  );
}

// The grade as a ring that fills up
function Ring({ value, size = 84 }) {
  const r = size / 2 - 6, whole = 2 * Math.PI * r;
  return (
    <span className="relative grid shrink-0 place-items-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth="7" className="stroke-hover" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth="7" strokeLinecap="round" strokeDasharray={`${(whole * value) / 100} ${whole}`} className={value >= 75 ? "stroke-ok" : value >= 50 ? "stroke-warn" : "stroke-danger"} />
      </svg>
      <b className={`absolute text-[24px] font-semibold tabular-nums ${gradeCls(value)}`}>{value}</b>
    </span>
  );
}

// One big number with its sign; bar: how it stands against the best (0-100)
function Tile({ icon: I, tone, label, hint, value, sub, bar, barTone }) {
  return (
    <div className="flex min-w-0 flex-col rounded-2xl border border-line bg-elev p-3.5" title={hint}>
      <span className="flex items-center gap-2 text-[12px] text-muted"><span className={`grid h-7 w-7 shrink-0 place-items-center rounded-lg ${tone}`}><I size={14} /></span><span className="truncate">{label}</span></span>
      <span className="mt-2.5 block truncate text-[20px] font-semibold leading-none tabular-nums">{value}</span>
      <span className="mt-1.5 block truncate text-[11.5px] text-subtle">{sub || "\u00a0"}</span>
      <span className="mt-2.5 block h-1.5 overflow-hidden rounded-full bg-hover"><span className={`block h-full rounded-full ${barTone}`} style={{ width: `${Math.max(0, Math.min(100, bar || 0))}%` }} /></span>
    </div>
  );
}

const Panel = ({ title, children }) => (
  <section className="min-w-0 rounded-2xl border border-line bg-elev p-4"><h4 className="mb-3 text-[12.5px] font-semibold">{title}</h4>{children}</section>
);

// Parts of one whole in one bar, and what each colour is
function Split({ parts }) {
  const whole = parts.reduce((n, p) => n + p.n, 0) || 1;
  return (
    <>
      <div className="flex h-2.5 gap-0.5 overflow-hidden rounded-full bg-hover">
        {parts.filter((p) => p.n > 0).map((p) => <span key={p.label} className={`h-full first:rounded-s-full last:rounded-e-full ${p.tone}`} style={{ width: `${(100 * p.n) / whole}%` }} />)}
      </div>
      <ul className="mt-3 space-y-2 text-[12.5px]">
        {parts.map((p) => (
          <li key={p.label} className="flex items-center gap-2" title={p.hint}>
            <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${p.n > 0 ? p.tone : "bg-hover"}`} /><span className="min-w-0 flex-1 truncate text-muted">{p.label}</span>
            <span className="shrink-0 font-medium tabular-nums">{p.value}</span>
          </li>
        ))}
      </ul>
    </>
  );
}

function Recent({ rows }) {
  const t = useT();
  const dur = useDur();
  const list = [...rows].reverse();
  return (
    <section className="overflow-hidden rounded-2xl border border-line bg-elev">
      <h4 className="flex items-center gap-2 border-b border-line px-4 py-3 text-[12.5px] font-semibold">{t("perf_recent")}<span className="rounded-full bg-hover px-2 py-px text-[11px] font-normal tabular-nums text-muted">{list.length}</span></h4>
      <div className="divide-y divide-line">
        <Paged items={list} size={5}>{(r, i) => {
          const [Icon, cls] = RESULT[r.status] || RESULT.ok;
          return (
            <div key={`${r.mark || r.at}-${i}`} className="flex items-center gap-3 px-4 py-2.5 text-[12.5px]">
              <KindIcon k={r.kind} size={30} />
              <div className="min-w-0 flex-1">
                <div className="truncate font-medium" title={r.what || undefined}>{r.what || t(`kind_${r.kind}`)}</div>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-[11.5px] text-subtle">
                  <span className={`inline-flex items-center gap-1 ${cls}`}><Icon size={12} />{t(`perf_r_${r.status === "stalled" ? "error" : r.status}`)}</span>
                  <span>{t(`perf_src_${r.source}`)}{r.role ? ` · @${r.role}` : ""}</span>
                  {r.secs > 0 && <span className="tabular-nums">{dur(r.secs * 1000)}</span>}
                  {r.tokens > 0 && <span className="tabular-nums">{t("perf_tokens", { n: formatTokens(r.tokens) })}</span>}
                </div>
              </div>
              <time className="shrink-0 text-[11.5px] tabular-nums text-subtle">{new Date(r.at * 1000).toLocaleString(document.documentElement.lang || [], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}</time>
            </div>
          );
        }}</Paged>
      </div>
    </section>
  );
}

const WHERE_TONE = { chat: "bg-indigo-500", team: "bg-violet-500", asked: "bg-amber-500" };
function Detail({ id, v, top, onReset }) {
  const t = useT();
  const dur = useDur();
  const kinds = Object.entries(v.kinds || {}).filter(([k, x]) => k !== "other" && x.tasks).sort((a, b) => b[1].grade - a[1].grade || b[1].tasks - a[1].tasks);
  const share = (n) => Math.round((100 * (n || 0)) / v.tasks), pct = (n) => t("ms_pct", { n: share(n) });
  const rest = [["ms_read", dur(v.read_ms_per_1k), BookOpenText], ["ms_median", dur(v.median_ms), Timer], ["ms_tok_ok", v.tokens_per_verified ? formatTokens(v.tokens_per_verified) : "–", BadgeCheck]].filter(([, x]) => x !== "–");
  const stages = ["new", "repair", "verify"].filter((k) => v.stages?.[k]?.n);
  const speed = v.tps && top.tps ? Math.round((100 * v.tps) / top.tps) : 0, start = v.first_ms && top.first ? Math.round((100 * top.first) / v.first_ms) : 0, part = top.tokens ? Math.round((100 * (v.tokens || 0)) / top.tokens) : 0;
  return (
    <div className="fade-in space-y-4 border-t border-line bg-panel/60 px-4 py-4 @md:px-5 @md:py-5">
      <div className="flex items-center gap-4">
        <Ring value={v.grade} />
        <div className="min-w-0 flex-1">
          <div className="truncate text-[16px] font-semibold">{shortName(id)}</div>
          <div className="mt-0.5 break-all font-mono text-[11.5px] text-subtle">{id}</div>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-[12px] text-muted"><Where id={id} /><span>{t("perf_ok_of", { ok: v.ok || 0, n: v.tasks })}</span></div>
        </div>
        <button type="button" onClick={() => onReset(id)} title={t("perf_reset_one")} aria-label={t("perf_reset_one")} className="grid h-8 w-8 shrink-0 place-items-center self-start rounded-lg text-subtle hover:bg-hover hover:text-danger"><Trash2 size={15} /></button>
      </div>
      <div className="grid grid-cols-2 gap-3 @3xl:grid-cols-4">
        <Tile icon={CheckCircle2} tone="bg-ok/12 text-ok" label={t("perf_r_ok")} value={pct(v.ok)} sub={t("perf_ok_of", { ok: v.ok || 0, n: v.tasks })} bar={share(v.ok)} barTone={barCls(share(v.ok))} />
        <Tile icon={Zap} tone="bg-amber-500/15 text-amber-600 dark:text-amber-400" label={t("perf_start_col")} value={v.first_ms > 0 ? dur(v.first_ms) : "–"} sub={start > 0 && t("perf_vs_best", { n: start })} bar={start} barTone="bg-amber-500" />
        <Tile icon={Gauge} tone="bg-blue-500/12 text-blue-600 dark:text-blue-400" label={t("ms_speed")} hint={t("ms_speed_hint")} value={v.tps ? `${fmtTps(v.tps)} ${t("ms_tps_unit")}` : "–"} sub={speed > 0 && t("perf_vs_best", { n: speed })} bar={speed} barTone="bg-blue-500" />
        <Tile icon={Coins} tone="bg-violet-500/12 text-violet-600 dark:text-violet-400" label={t("perf_tokens_all")} value={v.tokens ? formatTokens(v.tokens) : "–"} sub={part > 0 && t("perf_of_all_tokens", { n: part })} bar={part} barTone="bg-violet-500" />
      </div>
      {kinds.length > 0 && (
        <Panel title={t("ms_kinds")}>
          <div className={`grid gap-x-8 gap-y-3 ${kinds.length > 2 ? "@3xl:grid-cols-2" : ""}`}>
            {kinds.map(([k, x]) => (
              <div key={k} className="flex items-center gap-3 text-[12.5px]" title={t("ms_kinds_hint", { kind: t(`kind_${k}`), g: x.grade, n: x.tasks })}>
                <KindIcon k={k} size={30} />
                <span className="min-w-0 flex-1">
                  <span className="mb-1.5 flex items-baseline gap-2"><span className="truncate font-medium">{t(`kind_${k}`)}</span><span className="text-[11.5px] text-subtle">{t("perf_works", { n: x.tasks })}</span></span>
                  <Bar value={x.grade} />
                </span>
                <b className={`w-7 shrink-0 text-end text-[15px] font-semibold tabular-nums ${gradeCls(x.grade)}`}>{x.grade}</b>
              </div>
            ))}
          </div>
        </Panel>
      )}
      <div className="grid gap-4 @3xl:grid-cols-2">
        <Panel title={t("perf_g_result")}>
          <Split parts={[{ label: t("perf_r_ok"), n: v.ok || 0, value: pct(v.ok), tone: "bg-ok" }, { label: t("ms_partial"), hint: t("ms_partial_hint"), n: v.partial || 0, value: pct(v.partial), tone: "bg-warn" },
            { label: t("ms_fail"), n: v.failed || 0, value: pct(v.failed), tone: "bg-danger" }]} />
        </Panel>
        <Panel title={t("perf_g_where")}>
          <Split parts={SOURCES.map(([s]) => ({ label: t(`perf_src_${s}`), n: v.by?.[s]?.n || 0, value: v.by?.[s]?.n ? t("perf_of", { ok: v.by[s].ok, n: v.by[s].n }) : "–", tone: WHERE_TONE[s] }))} />
        </Panel>
      </div>
      {rest.length + stages.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {rest.map(([k, x, I]) => <span key={k} title={t(`${k}_hint`)} className="inline-flex items-center gap-1.5 rounded-full border border-line bg-elev px-3 py-1.5 text-[12px]"><I size={13} className="text-subtle" /><span className="text-muted">{t(k)}</span><b className="font-semibold tabular-nums">{x}</b></span>)}
          {stages.map((k) => <span key={k} className="inline-flex items-center gap-1.5 rounded-full border border-line bg-elev px-3 py-1.5 text-[12px]"><Wrench size={13} className="text-subtle" /><span className="text-muted">{t(`perf_st_${k}`)}</span><b className="font-semibold tabular-nums">{t("perf_of", { ok: v.stages[k].ok, n: v.stages[k].n })}</b></span>)}
        </div>
      )}
      {v.recent?.length > 0 && <Recent rows={v.recent} />}
      {v.last_error && <div className="flex items-start gap-2.5 rounded-2xl border border-danger/25 bg-danger/5 px-4 py-3 text-[12px]"><AlertCircle size={15} className="mt-px shrink-0 text-danger" /><span className="min-w-0 break-words text-muted" title={v.last_error}><b className="font-medium text-fg">{t("ms_last_error")}:</b> {explain(t, v.last_error).text}</span></div>}
    </div>
  );
}

// The columns of the model list; on a narrow page the same numbers follow the name as one line
const COLS = "@2xl:grid-cols-[40px_minmax(0,1fr)_52px_110px_80px_100px_16px]";

function ModelHead() {
  const t = useT();
  return (
    <div className={`hidden items-center gap-4 px-5 py-2 text-[11.5px] font-medium text-subtle @2xl:grid ${COLS}`}>
      <span className="text-center">{t("ms_grade")}</span><span>{t("model")}</span><span className="text-end">{t("perf_jobs")}</span><span>{t("perf_success")}</span>
      <span className="text-end">{t("perf_start_col")}</span><span className="text-end">{t("ms_speed")}</span><span />
    </div>
  );
}

function ModelRow({ id, v, source, open, top, onOpen, onReset }) {
  const t = useT();
  const dur = useDur();
  const n = source === "all" ? v.tasks : v.by[source].n, ok = source === "all" ? v.ok : v.by[source].ok;
  const good = Math.round((100 * (ok || 0)) / n), start = v.first_ms > 0 ? dur(v.first_ms) : "–", speed = v.tps > 0 ? `${fmtTps(v.tps)} ${t("ms_tps_unit")}` : "–";
  return (
    <div>
      <button type="button" onClick={onOpen} aria-expanded={open} className={`grid w-full grid-cols-[40px_minmax(0,1fr)_16px] items-center gap-x-4 px-4 py-3 text-start text-[12.5px] tabular-nums hover:bg-hover/60 @md:px-5 ${COLS}`}>
        <span className={`grid h-8 w-10 place-items-center rounded-lg bg-hover text-[14px] font-semibold ${gradeCls(v.grade)}`} title={t("ms_grade_hint")}>{v.grade}</span>
        <span className="min-w-0">
          <span className="block truncate text-[13px] font-medium" title={id}>{shortName(id)}</span>
          <span className="mt-0.5 flex flex-wrap items-center gap-x-2.5 text-[12px] text-muted"><Where id={id} />
            <span className="contents @2xl:hidden"><span>{t("perf_works", { n })}</span><span>{t("perf_ok_pct", { n: good })}</span>{v.first_ms > 0 && <span>{t("perf_starts", { s: start })}</span>}{v.tps > 0 && <span>{speed}</span>}</span>
          </span>
        </span>
        <span className="hidden text-end @2xl:block">{n}</span>
        <span className="hidden items-center gap-2 @2xl:flex"><Bar value={good} className="flex-1" /><span className="w-9 text-end">{t("ms_pct", { n: good })}</span></span>
        <span className="hidden text-end @2xl:block">{start}</span>
        <span className="hidden text-end @2xl:block">{speed}</span>
        <ChevronDown size={16} className={`text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <Detail id={id} v={v} top={top} onReset={onReset} />}
    </div>
  );
}

export default function Performance() {
  const t = useT();
  const [data, setData] = useState(null);
  const [source, setSource] = useState("all");
  const [open, setOpen] = useState("");
  const load = () => api.get("/api/models/stats").then((r) => setData(r.models || {})).catch(() => setData({}));
  const tick = useListTick("models");
  useEffect(() => { load(); }, [tick]);
  const rows = Object.entries(data || {}).filter(([, v]) => v.tasks > 0);
  const shown = rows.filter(([, v]) => source === "all" || v.by?.[source]?.n).sort((a, b) => b[1].grade - a[1].grade || b[1].tasks - a[1].tasks);
  const best = (k, pick) => { const x = rows.map(([, v]) => v[k]).filter((n) => n > 0); return x.length ? pick(...x) : 0; }; // what one model's numbers are held against
  const top = { tps: best("tps", Math.max), first: best("first_ms", Math.min), tokens: rows.reduce((n, [, v]) => n + (v.tokens || 0), 0) };
  const reset = async (id) => {
    const st = useStore.getState();
    if (!(await st.confirm({ title: t(id ? "perf_reset_one" : "ms_reset"), message: id ? t("perf_reset_one_confirm", { model: shortName(id) }) : t("ms_reset_confirm"), confirmLabel: t("ms_reset"), danger: true }))) return;
    await api.del(`/api/models/stats${id ? `?model=${encodeURIComponent(id)}` : ""}`).catch((e) => st.notify(e.message, "error"));
    load();
  };
  if (!data) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  if (!rows.length) return <Card><div className="px-5 py-8 text-center text-[13px] text-muted">{t("ms_empty")}</div></Card>;
  return (
    <Page>
      <BestFor rows={rows} />
      <Card title={t("perf_models")} desc={t("perf_models_desc")} action={<span className="flex gap-1">
        <button onClick={load} title={t("refresh")} aria-label={t("refresh")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><RefreshCw size={15} /></button>
        <button onClick={() => reset("")} title={t("ms_reset")} aria-label={t("ms_reset")} className="rounded-lg p-1.5 text-muted hover:bg-hover hover:text-danger"><Trash2 size={15} /></button></span>}>
        <div className="px-4 py-3 @md:px-5">
          <Segmented value={source} label={t("perf_g_where")} onChange={setSource}
            options={[{ id: "all", label: t("perf_src_all") }, ...SOURCES.map(([id, icon]) => ({ id, icon, label: t(`perf_src_${id}`) }))]} />
        </div>
        {!shown.length && <div className="px-5 py-6 text-center text-[13px] text-muted">{t("perf_none_here")}</div>}
        {shown.length > 0 && <ModelHead />}
        <Paged items={shown} size={10} reset={source}>{([id, v]) => <ModelRow key={id} id={id} v={v} source={source} top={top} open={open === id} onOpen={() => setOpen(open === id ? "" : id)} onReset={reset} />}</Paged>
      </Card>
    </Page>
  );
}
