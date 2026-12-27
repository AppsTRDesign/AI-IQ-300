import { useEffect, useState } from "react";
import { Square } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatPercent } from "../lib/fileTypes";

// The live progress of a command (a download, an install): a bar from the percent the app read in its output, or a
// moving stripe when it prints no percent, and the latest progress line. Shown under a running run/start step and
// for a background job whose step is already over (it keeps downloading after the task moved on).
const norm = (s) => (s || "").split(/\s+/).filter(Boolean).join(" ").slice(0, 160);

export function findProc(processes, { processId, command }) {
  if (processId && processes[processId]) return processes[processId];
  const want = norm(command);
  if (!want) return null;
  const all = Object.values(processes);
  for (let i = all.length - 1; i >= 0; i -= 1) if (norm(all[i].label) === want) return all[i];
  return null;
}

const num = (v, digits = 1) => new Intl.NumberFormat(document.documentElement.lang || undefined,
  { maximumFractionDigits: digits }).format(v);
export function bytes(v) {
  if (v == null || Number.isNaN(v)) return "";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
  return `${num(v, i < 2 ? 0 : 1)} ${units[i]}`;
}
export function clock(sec) {
  if (sec == null || !Number.isFinite(sec) || sec < 0) return "";
  sec = Math.round(sec);
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  const p = (n) => String(n).padStart(2, "0");
  return h ? `${h}:${p(m)}:${p(s)}` : `${m}:${p(s)}`;
}

// a clock for the elapsed time (a quiet job sends no events to redraw it)
function useNow(on) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (!on) return undefined;
    const iv = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(iv);
  }, [on]);
  return now;
}

// The step of a running task that looks at this process last (a wait for it, a check of it): the bar is shown there,
// so a job a stopped task started moves to the task that goes on with it ("Continue") instead of staying behind.
function liveStepFor(runs, id) {
  let best = null;
  for (const run of Object.values(runs || {})) {
    for (const st of run?.steps || []) {
      const d = st.data || {};
      // a check whose id came in the call's text (not as an attribute) names it in its title
      const about = (d.process_id || d.args?.id) === id || (d.tool === "process" && (st.title || "").includes(id));
      if (about && (!best || (st.ts || 0) >= (best.ts || 0))) best = st;
    }
  }
  return best ? best.id : null;
}

// A background process with no progress to measure (a server, a watcher, a test client): a calm line with what it is,
// how long it runs, its port or last line, and Stop - no endless animation (Sorun 56).
function QuietLine({ proc, now, compact }) {
  const t = useT();
  const log = useStore((s) => s.logs[proc.id]);
  const [busy, setBusy] = useState(false);
  const recent = (log || []).slice(-60);
  // its own port; its log also names the ports of the browsers that connect ("127.0.0.1:37779 Accept")
  const port = proc.port || recent.map((l) => (l.line || "").match(/(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]):(\d{2,5})/)?.[1]).filter(Boolean).shift();
  const last = recent.length ? recent[recent.length - 1] : null;
  const quiet = last ? Math.floor((now / 1000 - last.ts) / 60) : 0;
  const stop = async (e) => {
    e.stopPropagation();
    setBusy(true);
    try { await api.post(`/api/processes/${proc.id}/stop`); } catch (err) { useStore.getState().notify(err.message, "error"); }
    setBusy(false);
  };
  const facts = [proc.started ? clock(now / 1000 - proc.started) : "", port ? `:${port}` : "", quiet >= 1 ? t("proc_quiet", { n: quiet }) : ""].filter(Boolean);
  return (
    <div className={`${compact ? "mt-1" : "ms-7 mt-0.5 mb-1"} flex items-center gap-2 text-[11px] text-subtle`}>
      <span className={`h-2 w-2 shrink-0 rounded-full ${proc.stalled && !port ? "bg-warn" : "bg-ok"}`} />
      <span className="shrink-0">{t(port ? "proc_ready" : proc.stalled ? "proc_stalled" : "proc_in_background")}</span>
      {facts.length > 0 && <span className="shrink-0 tabular-nums">{facts.join(" · ")}</span>}
      {last && !port && !compact && <span className="min-w-0 flex-1 truncate font-mono text-[10.5px]" title={last.line}>{last.line}</span>}
      <button type="button" onClick={stop} disabled={busy} className="ms-auto flex shrink-0 items-center gap-1 rounded-md border border-line px-1.5 py-px hover:border-danger hover:text-danger disabled:opacity-50">
        <Square size={9} /> {t("stop")}
      </button>
    </div>
  );
}

export default function ProcProgress({ processId, command, stepId, compact = false }) {
  const t = useT();
  const proc = useStore((s) => findProc(s.processes, { processId, command }));
  const owner = useStore((s) => (proc && stepId ? liveStepFor(s.runs, proc.id) : null));
  const live = !!proc && proc.state === "running";
  const now = useNow(live);
  if (!live || (owner && owner !== stepId)) return null; // a later step of a running task shows it
  // The bar only where something is measured: a percent, bytes, or a download / install that prints neither.
  const measured = proc.pct != null || Object.keys(proc.meter || {}).length > 0 || (proc.kind === "transfer" && !proc.stalled);
  if (!measured) return proc.background ? <QuietLine proc={proc} now={now} compact={compact} /> : null;
  const pct = proc.pct == null ? null : Math.max(0, Math.min(100, proc.pct));
  const m = proc.meter || {};
  const elapsed = proc.started ? Math.max(0, now / 1000 - proc.started) : null;
  // time left: the tool's own estimate, else from the percent and the time so far
  const left = m.left ?? (pct && pct > 0.5 && elapsed ? (elapsed * (100 - pct)) / pct : null);
  const facts = [
    m.done != null && m.total ? `${bytes(m.done)} / ${bytes(m.total)}` : m.total ? bytes(m.total) : "",
    m.speed ? `${bytes(m.speed)}${t("proc_per_sec")}` : "",
    elapsed != null ? `${t("proc_elapsed")} ${clock(elapsed)}` : "",
    left != null && pct !== 100 ? `${t("proc_left")} ${clock(left)}` : "",
  ].filter(Boolean);
  const raw = (proc.progress || "").trim();
  // the tool's own line only when none of its figures could be read (an unknown tool's text)
  const showRaw = !compact && raw && m.done == null && m.speed == null && m.left == null && m.total == null;
  return (
    <div className={compact ? "mt-1" : "ms-7 mt-0.5 mb-1"} title={raw}>
      <div className="flex items-center gap-2 text-[11px] text-subtle">
        <div className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-hover" role="progressbar"
          aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct ?? undefined} aria-label={t("proc_progress")}>
          {pct == null
            ? <div className="proc-indeterminate absolute inset-y-0 w-1/3 rounded-full bg-accent/70" />
            : <div className="h-full rounded-full bg-accent transition-[width] duration-700" style={{ width: `${pct}%` }} />}
        </div>
        <span className="w-10 shrink-0 text-end font-mono tabular-nums">{pct == null ? "…" : formatPercent(pct)}</span>
      </div>
      {facts.length > 0 && (
        <div className="mt-0.5 flex flex-wrap gap-x-3 text-[11px] tabular-nums text-subtle">
          {facts.map((f) => <span key={f}>{f}</span>)}
        </div>
      )}
      {showRaw && <div className="overflow-hidden whitespace-pre font-mono text-[10.5px] text-subtle/80">{raw}</div>}
      {proc.job && !compact && <div className="text-[10.5px] text-subtle/80">{t("proc_background_job")}</div>}
    </div>
  );
}
