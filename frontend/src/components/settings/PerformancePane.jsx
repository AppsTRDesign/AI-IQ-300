import { useEffect, useState } from "react";
import { AlertCircle, BadgeCheck, CheckCircle2, ChevronDown, Cloud, Cpu, Loader2, MessageCircleQuestion, MessageSquare, RefreshCw, Terminal, Trash2, Users, Wrench } from "lucide-react";
import { useStore, useT, useListTick } from "../../lib/store";
import { api } from "../../lib/api";
import { formatTokens } from "../../lib/fileTypes";
import { gradeCls } from "../KindGrades";
import { Card, Segmented } from "./parts";

// Settings page: Performance. What each model has really done here: first who is good at what, then each model on one
// line, opened with a click. Measured by the app (backend llm/modelstats.py); teams and MCP programs choose by it too.
const SOURCES = [["chat", MessageSquare], ["team", Users], ["asked", MessageCircleQuestion]];
const NOT_A_SKILL = new Set(["other", "chat", "team"]);
const barCls = (g) => (g >= 75 ? "bg-ok" : g >= 50 ? "bg-warn" : "bg-danger");
const fmtTps = (v) => (v >= 100 ? Math.round(v) : v.toFixed(1));
const shortName = (id) => id.slice(id.indexOf(":") + 1).split("/").pop();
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
    if (s < 60) return `${s < 10 ? s.toFixed(1) : Math.round(s)} ${t("unit_s")}`;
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

// Who to give which work: the best three of each kind
function BestFor({ rows }) {
  const t = useT();
  const kinds = {};
  for (const [m, v] of rows) for (const [k, x] of Object.entries(v.kinds || {})) if (!NOT_A_SKILL.has(k) && x.tasks) (kinds[k] ||= []).push([m, x]);
  const list = Object.entries(kinds).sort((a, b) => b[1].reduce((n, r) => n + r[1].tasks, 0) - a[1].reduce((n, r) => n + r[1].tasks, 0));
  if (!list.length) return null;
  return (
    <Card title={t("perf_best")} desc={t("perf_best_desc")}>
      <div className="grid gap-3 p-4 @md:px-5 @lg:grid-cols-2 @3xl:grid-cols-3">
        {list.map(([k, models]) => (
          <div key={k} className="min-w-0 rounded-xl bg-panel p-3">
            <div className="mb-2 text-[13px] font-semibold">{t(`kind_${k}`)}</div>
            {models.sort((a, b) => b[1].grade - a[1].grade || b[1].tasks - a[1].tasks).slice(0, 3).map(([m, x], i) => (
              <div key={m} title={`${m} · ${t("perf_works", { n: x.tasks })}`} className={`flex items-center gap-2 py-0.5 text-[12.5px] ${i ? "text-muted" : "font-medium"}`}>
                <span className="min-w-0 flex-1 truncate">{shortName(m)}</span>
                <span className={`shrink-0 font-semibold tabular-nums ${gradeCls(x.grade)}`}>{x.grade}</span>
              </div>
            ))}
          </div>
        ))}
      </div>
    </Card>
  );
}

const Fact = ({ label, value, hint, cls = "" }) => (
  <div className="flex items-baseline justify-between gap-3 py-1 text-[12.5px]" title={hint}>
    <span className="min-w-0 text-muted">{label}</span><span className={`shrink-0 font-medium tabular-nums ${cls}`}>{value}</span>
  </div>
);
const Group = ({ title, children }) => <div className="min-w-0"><div className="mb-1 text-[12px] font-semibold">{title}</div>{children}</div>;

function Recent({ rows }) {
  const t = useT();
  const dur = useDur();
  const [all, setAll] = useState(false);
  const list = [...rows].reverse();
  return (
    <div>
      <div className="mb-1.5 text-[12px] font-semibold">{t("perf_recent")}</div>
      <ul className="divide-y divide-line rounded-xl border border-line">
        {(all ? list : list.slice(0, 6)).map((r, i) => {
          const [Icon, cls] = RESULT[r.status] || RESULT.ok;
          return (
            <li key={`${r.mark || r.at}-${i}`} className="flex items-start gap-2.5 px-3 py-2 text-[12.5px]">
              <Icon size={15} className={`mt-px shrink-0 ${cls}`} />
              <div className="min-w-0 flex-1">
                <div className="truncate" title={r.what || undefined}>{r.what || t(`kind_${r.kind}`)}</div>
                <div className="mt-0.5 flex flex-wrap gap-x-2 text-[11.5px] text-muted">
                  <span className={cls}>{t(`perf_r_${r.status === "stalled" ? "error" : r.status}`)}</span>
                  <span>{t(`perf_src_${r.source}`)}{r.role ? ` · @${r.role}` : ""}</span>
                  {r.what && <span>{t(`kind_${r.kind}`)}</span>}
                  {r.secs > 0 && <span>{dur(r.secs * 1000)}</span>}
                  {r.tokens > 0 && <span>{t("perf_tokens", { n: formatTokens(r.tokens) })}</span>}
                </div>
              </div>
              <time className="shrink-0 text-[11.5px] text-subtle">{new Date(r.at * 1000).toLocaleString(document.documentElement.lang || [], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}</time>
            </li>
          );
        })}
      </ul>
      {list.length > 6 && <button onClick={() => setAll(!all)} className="mt-1.5 text-xs font-medium text-accent hover:underline">{all ? t("perf_less") : t("perf_all", { n: list.length })}</button>}
    </div>
  );
}

function Detail({ id, v, onReset }) {
  const t = useT();
  const dur = useDur();
  const kinds = Object.entries(v.kinds || {}).filter(([k, x]) => k !== "other" && x.tasks).sort((a, b) => b[1].grade - a[1].grade || b[1].tasks - a[1].tasks);
  const pct = (n) => t("ms_pct", { n: Math.round((100 * (n || 0)) / v.tasks) });
  return (
    <div className="fade-in space-y-5 border-t border-line bg-panel/50 px-4 py-4 @md:px-5">
      <div className="break-all font-mono text-[11.5px] text-subtle">{id}</div>
      {kinds.length > 0 && (
        <Group title={t("ms_kinds")}>
          <div className="grid gap-x-6 @2xl:grid-cols-2">
            {kinds.map(([k, x]) => (
              <div key={k} className="flex items-center gap-3 py-1 text-[12.5px]" title={t("ms_kinds_hint", { kind: t(`kind_${k}`), g: x.grade, n: x.tasks })}>
                <span className="w-28 shrink-0 truncate">{t(`kind_${k}`)}</span>
                <span className="h-1.5 min-w-8 flex-1 overflow-hidden rounded-full bg-hover"><span className={`block h-full rounded-full ${barCls(x.grade)}`} style={{ width: `${x.grade}%` }} /></span>
                <b className={`w-7 text-end font-semibold tabular-nums ${gradeCls(x.grade)}`}>{x.grade}</b>
                <span className="w-14 text-end text-[11.5px] text-subtle">{t("perf_works", { n: x.tasks })}</span>
              </div>
            ))}
          </div>
        </Group>
      )}
      <div className="grid gap-x-8 gap-y-4 @lg:grid-cols-2 @3xl:grid-cols-4">
        <Group title={t("perf_g_result")}>
          <Fact label={t("perf_r_ok")} value={pct(v.ok)} cls={gradeCls((100 * (v.ok || 0)) / v.tasks)} />
          <Fact label={t("ms_partial")} hint={t("ms_partial_hint")} value={pct(v.partial)} />
          <Fact label={t("ms_fail")} value={pct(v.failed)} />
        </Group>
        <Group title={t("perf_g_speed")}>
          <Fact label={t("ms_first")} value={dur(v.first_ms)} />
          <Fact label={t("ms_speed")} hint={t("ms_speed_hint")} value={v.tps ? `${fmtTps(v.tps)} ${t("ms_tps_unit")}` : "–"} />
          <Fact label={t("ms_read")} hint={t("ms_read_hint")} value={dur(v.read_ms_per_1k)} />
          <Fact label={t("ms_median")} hint={t("ms_median_hint")} value={dur(v.median_ms)} />
        </Group>
        {SOURCES.some(([s]) => v.by?.[s]?.n) && <Group title={t("perf_g_where")}>
          {SOURCES.map(([s, Icon]) => <Fact key={s} label={<span className="inline-flex items-center gap-1.5"><Icon size={13} />{t(`perf_src_${s}`)}</span>}
            value={v.by?.[s]?.n ? t("perf_of", { ok: v.by[s].ok, n: v.by[s].n }) : "–"} />)}
        </Group>}
        <Group title={t("perf_g_use")}>
          <Fact label={t("perf_tokens_all")} value={v.tokens ? formatTokens(v.tokens) : "–"} />
          <Fact label={t("ms_tok_ok")} hint={t("ms_tok_ok_hint")} value={v.tokens_per_verified ? formatTokens(v.tokens_per_verified) : "–"} />
          {["new", "repair", "verify"].filter((k) => v.stages?.[k]?.n).map((k) => <Fact key={k} label={t(`perf_st_${k}`)} value={t("perf_of", { ok: v.stages[k].ok, n: v.stages[k].n })} />)}
        </Group>
      </div>
      {v.recent?.length > 0 && <Recent rows={v.recent} />}
      <div className="flex flex-wrap items-start justify-between gap-3">
        {v.last_error ? <div className="min-w-0 flex-1 basis-60 break-words text-xs text-muted">{t("ms_last_error")}: {v.last_error}</div> : <span />}
        <button onClick={() => onReset(id)} className="flex items-center gap-1.5 text-xs text-muted hover:text-danger"><Trash2 size={13} />{t("perf_reset_one")}</button>
      </div>
    </div>
  );
}

function ModelRow({ id, v, source, open, onOpen, onReset }) {
  const t = useT();
  const dur = useDur();
  const n = source === "all" ? v.tasks : v.by[source].n, ok = source === "all" ? v.ok : v.by[source].ok;
  return (
    <div>
      <button type="button" onClick={onOpen} aria-expanded={open} className="flex w-full items-center gap-3 px-4 py-3 text-start hover:bg-hover/60 @md:px-5">
        <span className={`grid h-9 w-10 shrink-0 place-items-center rounded-lg bg-hover text-[14px] font-semibold tabular-nums ${gradeCls(v.grade)}`} title={t("ms_grade_hint")}>{v.grade}</span>
        <span className="min-w-0 flex-1">
          <span className="flex min-w-0 items-center gap-2"><span className="truncate text-[13px] font-medium" title={id}>{shortName(id)}</span><Where id={id} /></span>
          <span className="mt-0.5 flex flex-wrap gap-x-2.5 text-[12px] text-muted">
            <span>{t("perf_works", { n })}</span>
            <span>{t("perf_ok_pct", { n: Math.round((100 * (ok || 0)) / n) })}</span>
            {v.first_ms > 0 && <span>{t("perf_starts", { s: dur(v.first_ms) })}</span>}
            {v.tps > 0 && <span>{fmtTps(v.tps)} {t("ms_tps_unit")}</span>}
          </span>
        </span>
        <ChevronDown size={16} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <Detail id={id} v={v} onReset={onReset} />}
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
  const reset = async (id) => {
    const st = useStore.getState();
    if (!(await st.confirm({ title: t(id ? "perf_reset_one" : "ms_reset"), message: id ? t("perf_reset_one_confirm", { model: shortName(id) }) : t("ms_reset_confirm"), confirmLabel: t("ms_reset"), danger: true }))) return;
    await api.del(`/api/models/stats${id ? `?model=${encodeURIComponent(id)}` : ""}`).catch((e) => st.notify(e.message, "error"));
    load();
  };
  if (!data) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  if (!rows.length) return <Card title={t("ms_title")}><div className="px-5 py-8 text-center text-[13px] text-muted">{t("ms_empty")}</div></Card>;
  return (
    <div className="space-y-4">
      <BestFor rows={rows} />
      <Card title={t("perf_models")} desc={t("perf_models_desc")} action={<span className="flex gap-1">
        <button onClick={load} title={t("refresh")} aria-label={t("refresh")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><RefreshCw size={15} /></button>
        <button onClick={() => reset("")} title={t("ms_reset")} aria-label={t("ms_reset")} className="rounded-lg p-1.5 text-muted hover:bg-hover hover:text-danger"><Trash2 size={15} /></button></span>}>
        <div className="px-4 py-3 @md:px-5">
          <Segmented value={source} label={t("perf_g_where")} onChange={setSource}
            options={[{ id: "all", label: t("perf_src_all") }, ...SOURCES.map(([id, icon]) => ({ id, icon, label: t(`perf_src_${id}`) }))]} />
        </div>
        {!shown.length && <div className="px-5 py-6 text-center text-[13px] text-muted">{t("perf_none_here")}</div>}
        {shown.map(([id, v]) => <ModelRow key={id} id={id} v={v} source={source} open={open === id} onOpen={() => setOpen(open === id ? "" : id)} onReset={reset} />)}
      </Card>
    </div>
  );
}
