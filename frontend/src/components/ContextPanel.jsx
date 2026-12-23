import { memo, useEffect, useMemo, useState } from "react";
import { Archive, ChevronRight, Code2, Loader2, Square, SquareTerminal } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatPercent, formatTokens } from "../lib/fileTypes";
import { Popover } from "./ui";

// Category -> color; keys come from backend orchestrator.context_breakdown.
export const CATS = [
  ["messages", "#3b82f6"], ["tool_io", "#f97316"], ["tools", "#14b8a6"], ["system", "#71717a"], ["skills", "#8b5cf6"],
  ["summary", "#ec4899"], ["attachments", "#84cc16"], ["project", "#06b6d4"], ["state", "#eab308"], ["plan", "#6366f1"],
  // a CLI agent's session (Codex / Claude Code / Antigravity as the main model): see external_main._breakdown
  ["notes", "#d946ef"], ["cli_fixed", "#71717a"], ["memory", "#06b6d4"], ["conversation", "#3b82f6"],
];

const fmtPct = (n) => formatPercent(n, 1);
export const elapsed = (t, start) => {
  const s = Math.max(0, Math.floor(Date.now() / 1000 - start));
  const [h, m, sec] = [t("unit_h"), t("unit_m"), t("unit_s")];
  return s >= 3600 ? `${Math.floor(s / 3600)}${h} ${Math.floor((s % 3600) / 60)}${m}` : s >= 60 ? `${Math.floor(s / 60)}${m} ${s % 60}${sec}` : `${s}${sec}`;
};

function Section({ title, count, open, onToggle, children }) {
  return (
    <div className="border-t border-line pt-2.5">
      <button onClick={onToggle} className="flex w-full items-center gap-1.5 rounded-lg px-1 py-1 text-[13px] font-medium hover:bg-hover">
        <ChevronRight size={14} className={`text-subtle transition ${open ? "rotate-90" : ""}`} />
        <span className="flex-1 text-start">{title}</span>
        {count != null && <span className="text-xs text-subtle">{count}</span>}
      </button>
      {open && <div className="fade-in mt-1">{children}</div>}
    </div>
  );
}

// One reading of the meter for the ring next to the message box and for the right panel: the same total, the same
// compression mark, the same free space (the two subtracted the buffer differently and did not agree, Sorun 61).
export function meterOf(ctx) {
  const used = ctx.used || 0, cap = ctx.current || 1;
  const pct = Math.min(100, (used / cap) * 100);
  // plan 6 (2026-12-09): where the backend really starts trimming (compress_at) - the bare threshold % put the red
  // mark well after compression had begun on small windows
  const at = ctx.compress_at > 0 && ctx.compress_at <= cap ? ctx.compress_at : cap * ctx.threshold / 100;
  const atPct = (at / cap) * 100;
  const color = pct >= atPct ? "var(--danger)" : pct >= atPct * 0.75 ? "var(--warn)" : "var(--accent)";
  const stats = ctx.stats || {};
  const rows = CATS.filter(([k]) => stats[k] > 0).map(([k, c]) => ({ k, c, v: stats[k] }));
  const buffer = Math.round(cap - at);
  return { used, cap, pct, atPct, color, stats, rows, buffer, free: Math.max(0, cap - used - buffer) };
}

export function ContextMeter({ ctx, live }) {
  const t = useT();
  const { used, cap, pct, atPct, color, stats, rows, buffer, free } = meterOf(ctx);
  const line = (key, mark, label, v) => (
    <div key={key} className="flex items-center gap-2 text-[12.5px]">
      {mark}
      <span className="min-w-0 flex-1 text-muted">{label}</span>
      <span className="w-14 text-end font-mono text-xs">{formatTokens(v)}</span>
      <span className="w-12 text-end font-mono text-xs text-subtle">{fmtPct((v / cap) * 100)}</span>
    </div>
  );
  return (
    <div>
      <div className="flex items-baseline justify-between text-[13px]">
        <span className="font-medium">{t("pct_used", { n: pct.toFixed(0) })}</span>
        <span className="font-mono text-xs text-muted">{formatTokens(used)} / {formatTokens(cap)}</span>
      </div>
      {stats._peak > used && <div className="mt-1 text-[11.5px] text-subtle">{t("ctx_peak", { n: formatTokens(stats._peak) })}</div>}
      {live && stats._next_estimate > 0 && stats._next_estimate < used && (
        <div className="mt-1 text-[11.5px] text-subtle">{t("ctx_next", { n: formatTokens(stats._next_estimate) })}</div>
      )}
      {!live && stats._compacted && <div className="mt-1 text-[11.5px] text-warn">{t("ctx_compacted")}</div>}
      <div className="mt-1.5 flex h-2 overflow-hidden rounded-full bg-hover">
        {rows.length ? rows.map((r) => <div key={r.k} style={{ width: `${(r.v / cap) * 100}%`, background: r.c }} />)
          : <div style={{ width: `${pct}%`, background: color }} />}
        <div className="ms-auto h-full" style={{ width: `${(buffer / cap) * 100}%`, background: "var(--active)" }} />
      </div>
      <div className="mt-3 space-y-1">
        {rows.map((r) => line(r.k, <span className="h-2.5 w-2.5 shrink-0 rounded-[3px]" style={{ background: r.c }} />,
          t(live && r.k === "tool_io" ? "ctx_tool_io_live" : `ctx_${r.k}`), r.v))}
        {!rows.length && <div className="text-xs text-subtle">{t("ctx_no_stats")}</div>}
        {line("buffer", <span className="h-2.5 w-2.5 shrink-0 rounded-[3px] bg-active" />, t("ctx_buffer", { n: Math.round(atPct) }), buffer)}
        {line("free", <span className="h-2.5 w-2.5 shrink-0 rounded-[3px] border border-line bg-bg" />, t("ctx_free"), free)}
      </div>
    </div>
  );
}

function ContextPanel() {
  const t = useT();
  const ctx = useStore((s) => s.context);
  const sid = useStore((s) => s.sessionId);
  const processes = useStore((s) => s.processes);
  const compressing = useStore((s) => s.compressing || (!!s.bgCompress && s.bgCompress === s.sessionId));
  const live = useStore((s) => !!(s.sessionId && s.runs[s.sessionId]));
  const [open, setOpen] = useState(false);
  const [val, setVal] = useState(null);
  const [sec, setSec] = useState({ outputs: true, tasks: true, size: false, done: false });
  const [more, setMore] = useState(false);
  const [, tick] = useState(0);
  const tasks = useMemo(() => Object.values(processes).filter((p) => sid && String(p.owner || "").startsWith(`${sid}:`)), [processes, sid]);
  const running = tasks.filter((p) => p.state === "running");
  const finished = tasks.filter((p) => p.state !== "running");
  useEffect(() => {
    if (!open || !running.length) return;
    const i = setInterval(() => tick((n) => n + 1), 1000);
    return () => clearInterval(i);
  }, [open, running.length]);
  useEffect(() => { if (open) useStore.getState().loadContext(); }, [open]);
  if (!ctx) return null;

  const { pct, color } = meterOf(ctx);
  const R = 7, C = 2 * Math.PI * R;
  const toggle = (k) => setSec((x) => ({ ...x, [k]: !x[k] }));
  const commit = async () => {
    if (val == null) return;
    await useStore.getState().setModelContext(ctx.model, val).catch(() => {}); // it said why; the slider goes back
    setVal(null);
  };
  // Only this chat's files: a context loaded for another chat (a switch mid-request) shows no list (Bulgu 15).
  const outputs = (ctx.sid === undefined || (ctx.sid || null) === (sid || null)) ? ctx.outputs || [] : [];

  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)} title={t("context")} className="grid h-8 w-8 shrink-0 place-items-center rounded-full hover:bg-hover">
        <svg width="18" height="18" viewBox="0 0 18 18" className="-rotate-90">
          <circle cx="9" cy="9" r={R} fill="none" stroke="var(--line)" strokeWidth="2.4" />
          {pct > 0 && <circle cx="9" cy="9" r={R} fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round"
            strokeDasharray={C} strokeDashoffset={C * (1 - Math.max(pct, 3) / 100)} style={{ transition: "stroke-dashoffset .4s" }} />}
        </svg>
      </button>
      {open && (
        <Popover onClose={() => setOpen(false)} className="bottom-full end-0 mb-2 max-h-[min(640px,75vh)] w-[min(360px,calc(100vw-20px))] overflow-y-auto p-3.5">
          <div className="text-[13px] font-semibold">{t("context")}</div>
          <div className="mt-2"><ContextMeter ctx={ctx} live={live} /></div>
          <div className="mt-2 text-[11px] text-subtle">
            {t("model_max")}: {formatTokens(ctx.max)}{ctx.summarized && <span className="ms-2 text-accent">· {t("summarized")}</span>}
          </div>
          <button disabled={compressing} onClick={() => useStore.getState().compressNow()}
            className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-xl border border-line py-1.5 text-[13px] font-medium hover:bg-hover disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-transparent">
            {compressing ? <Loader2 size={14} className="animate-spin" /> : <Archive size={14} />} {t(compressing ? "compressing" : "compress_now")}
          </button>

          {ctx.adjustable && (
            <div className="mt-3">
              <Section title={t("context_size")} count={formatTokens(val ?? ctx.current)} open={sec.size} onToggle={() => toggle("size")}>
                <input type="range" className="slider w-full" min={2048} max={ctx.max} step={1024} value={val ?? ctx.current}
                  onChange={(e) => setVal(+e.target.value)} onMouseUp={commit} onTouchEnd={commit} onKeyUp={commit} />
                <div className="mt-1 flex justify-between text-[10px] text-subtle"><span>2K</span><span>{formatTokens(ctx.max)}</span></div>
                <p className="mt-1.5 text-[11px] leading-snug text-subtle">{t("context_size_hint")}</p>
              </Section>
            </div>
          )}

          <div className="mt-3">
            <Section title={t("outputs")} count={outputs.length} open={sec.outputs} onToggle={() => toggle("outputs")}>
              {outputs.length === 0 && <div className="px-2 py-1 text-xs text-subtle">{t("no_outputs")}</div>}
              {outputs.slice(0, more ? 100 : 5).map((o) => (
                <button key={o.path} onClick={() => { setOpen(false); useStore.getState().openFile(o.path); }}
                  className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-start text-[13px] hover:bg-hover" title={o.path}>
                  <Code2 size={14} className="shrink-0 text-subtle" /><span className="truncate">{o.path.split(/[\\/]/).pop()}</span>
                </button>
              ))}
              {outputs.length > 5 && (
                <button onClick={() => setMore(!more)} className="px-2 py-1 text-xs text-muted hover:text-fg">{more ? t("show_less") : t("show_more")}</button>
              )}
            </Section>
          </div>
          <div className="mt-2">
            <Section title={t("bg_tasks")} count={running.length || null} open={sec.tasks} onToggle={() => toggle("tasks")}>
              {running.length === 0 && <div className="px-2 py-1 text-xs text-subtle">{t("no_running_tasks")}</div>}
              {running.map((p) => (
                <div key={p.id} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-[13px]">
                  <Loader2 size={13} className="shrink-0 animate-spin text-accent" />
                  <span className="min-w-0 flex-1 truncate font-mono text-xs">{(p.argv || []).slice(-1)[0]?.split(/[\\/]/).pop() || p.id}</span>
                  {p.started && <span className="text-[11px] text-subtle">{elapsed(t, p.started)}</span>}
                  {p.expires_at && <span className="text-[11px] text-warn" title={t("server_ttl_desc")}>
                    {t("stops_in", { m: Math.max(1, Math.ceil((p.expires_at - Date.now() / 1000) / 60)) })}</span>}
                  <button title={t("stop")} onClick={() => api.post(`/api/processes/${p.id}/stop`)} className="rounded p-0.5 text-danger hover:bg-hover"><Square size={11} fill="currentColor" /></button>
                </div>
              ))}
              {finished.length > 0 && (
                <>
                  <button onClick={() => toggle("done")} className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-start text-[13px] text-muted hover:bg-hover">
                    <SquareTerminal size={14} /> {t("finished_n", { n: finished.length })}
                    <ChevronRight size={13} className={`ms-auto transition ${sec.done ? "rotate-90" : ""}`} />
                  </button>
                  {sec.done && finished.slice(-20).reverse().map((p) => (
                    <div key={p.id} className="flex items-center gap-2 px-2 py-1 ps-8 text-xs text-muted">
                      <span className={`h-1.5 w-1.5 rounded-full ${p.exit_code === 0 ? "bg-ok" : "bg-danger"}`} />
                      <span className="min-w-0 flex-1 truncate font-mono">{(p.argv || []).slice(-1)[0]?.split(/[\\/]/).pop() || p.id}</span>
                      <span>{p.state} {p.exit_code != null ? `(${p.exit_code})` : ""}</span>
                    </div>
                  ))}
                </>
              )}
            </Section>
          </div>
        </Popover>
      )}
    </div>
  );
}

export default memo(ContextPanel);
