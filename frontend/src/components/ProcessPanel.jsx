import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowDown, Check, ChevronLeft, Copy, CornerDownLeft, Eraser, Globe, Maximize2, Minimize2, RotateCcw, Search, Square, TerminalSquare, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";
import ProcProgress, { clock } from "./ProcProgress";

const STATE = { running: ["bg-ok", "text-ok"], queued: ["bg-subtle", "text-muted"], cancelling: ["bg-warn", "text-warn"], exited: ["bg-subtle", "text-muted"],
  failed: ["bg-danger", "text-danger"], timed_out: ["bg-danger", "text-danger"], cancelled: ["bg-subtle", "text-muted"] };
const LIVE = ["running", "queued", "cancelling"];
const procName = (p) => p.label || (p.argv || []).slice(-1)[0]?.split(/[\\/]/).pop() || p.id;
const HIST = "aiiq_cmd_history", HIDE = "aiiq_proc_hidden";
const read = (k) => { try { return JSON.parse(localStorage.getItem(k) || "[]"); } catch { return []; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
const portOf = (lines) => {
  for (let i = (lines || []).length - 1; i >= Math.max(0, (lines || []).length - 80); i -= 1) {
    const m = (lines[i].line || "").match(/(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]):(\d{2,5})/);
    if (m) return m[1];
  }
  return "";
};

function useTick(on) {
  const [now, set] = useState(Date.now());
  useEffect(() => {
    if (!on) return undefined;
    const i = setInterval(() => set(Date.now()), 1000);
    return () => clearInterval(i);
  }, [on]);
  return now / 1000;
}

function Row({ p, active, now, onOpen, onStop }) {
  const t = useT();
  const last = useStore((s) => { const l = s.logs[p.id]; return l?.length ? l[l.length - 1].line : ""; });
  const live = LIVE.includes(p.state);
  return (
    <div role="button" tabIndex={0} onClick={onOpen} onKeyDown={(e) => e.key === "Enter" && onOpen()}
      className={`group flex min-h-14 cursor-pointer items-center gap-2.5 border-b border-line/60 px-3 py-2 outline-none focus-visible:bg-hover @2xl:min-h-0 ${active ? "@2xl:bg-accent-soft" : "hover:bg-hover"}`}>
      <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${STATE[p.state]?.[0] || "bg-active"} ${p.state === "running" ? "animate-pulse" : ""}`} />
      <div className="min-w-0 flex-1">
        <div className="truncate font-mono text-[12.5px]">{procName(p)}</div>
        <div className="truncate text-[11.5px] text-muted">{t(`proc_st_${p.state}`)}{live ? ` · ${clock(now - p.started)}` : p.exit_code != null && p.exit_code !== 0 ? ` · ${t("proc_exit", { n: p.exit_code })}` : ""}{last ? <span className="text-subtle"> · {last}</span> : null}</div>
      </div>
      {p.state === "running" && (
        <button title={t("stop")} aria-label={t("stop")} onClick={(e) => { e.stopPropagation(); onStop(p.id); }}
          className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-danger hover:bg-danger/10 @2xl:h-7 @2xl:w-7 @2xl:rounded-lg"><Square size={12} fill="currentColor" /></button>
      )}
    </div>
  );
}

// Processes: what runs, its live output and a command line. By the panel's own width (container queries): wide shows the
// list beside the output; narrow (phone, split view) shows the list, and a tap opens the output over it. On a phone the
// whole panel is a full-height page.
export default function ProcessPanel() {
  const processes = useStore((s) => s.processes);
  const logs = useStore((s) => s.logs);
  const sessions = useStore((s) => s.sessions);
  const { toggle, ensureSession, notify, browse } = useStore.getState();
  const t = useT();
  const [hidden, setHidden] = useState(() => new Set(read(HIDE)));
  const [only, setOnly] = useState("all"); // all | live | done
  const [sel, setSel] = useState(null);
  const [detail, setDetail] = useState(false); // narrow: the output is open over the list
  const [cmd, setCmd] = useState("");
  const [past, setPast] = useState(-1);
  const [err, setErr] = useState("");
  const [big, setBig] = useState(false);
  const [q, setQ] = useState("");
  const [find, setFind] = useState(false);
  const [copied, setCopied] = useState(false);
  const [away, setAway] = useState(false);
  const box = useRef(null);
  const stick = useRef(true);

  const all = useMemo(() => Object.values(processes).filter((p) => LIVE.includes(p.state) || !hidden.has(p.id)).reverse()
    .sort((a, b) => LIVE.includes(b.state) - LIVE.includes(a.state) || (b.started || 0) - (a.started || 0)), [processes, hidden]);
  const running = all.filter((p) => LIVE.includes(p.state)).length;
  const list = all.filter((p) => only === "all" || LIVE.includes(p.state) === (only === "live"));
  const now = useTick(running > 0);
  const p = processes[sel] && (!hidden.has(sel) || LIVE.includes(processes[sel].state)) ? processes[sel] : list[0];
  const lines = logs[p?.id] || [];
  const shown = q ? lines.filter((l) => l.line.toLowerCase().includes(q.toLowerCase())) : lines;
  const port = p?.state === "running" ? portOf(lines) : "";
  const chat = p && sessions.find((s) => String(p.owner || "").includes(s.id))?.title;

  useEffect(() => { stick.current = true; setAway(false); }, [p?.id, detail]);
  useEffect(() => { if (box.current && stick.current) box.current.scrollTop = box.current.scrollHeight; }, [lines.length, p?.id, detail, big, q]);
  const onScroll = () => {
    const el = box.current;
    stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 30;
    setAway(!stick.current);
  };

  const start = async (command) => {
    try {
      const r = await api.post("/api/processes", { command, session_id: await ensureSession() });
      setSel(r.id); setErr(""); setDetail(true); setOnly("all");
      write(HIST, [command, ...read(HIST).filter((x) => x !== command)].slice(0, 50));
      return true;
    } catch (x) { setErr(x.message); return false; }
  };
  const run = async (e) => { e.preventDefault(); if (cmd.trim() && await start(cmd.trim())) { setCmd(""); setPast(-1); } };
  const recall = (e) => {
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    const h = read(HIST), i = Math.max(-1, Math.min(h.length - 1, past + (e.key === "ArrowUp" ? 1 : -1)));
    if (!h.length || i === past) return;
    e.preventDefault(); setPast(i); setCmd(i < 0 ? "" : h[i]);
  };
  const stop = (id) => api.post(`/api/processes/${id}/stop`).catch((x) => notify(x.message, "error"));
  const clear = () => { const h = new Set([...all.filter((x) => !LIVE.includes(x.state)).map((x) => x.id)]); write(HIDE, [...h]); setHidden(h); setDetail(false); };
  const copy = async () => {
    if (await copyText(lines.map((l) => l.line).join("\n"))) { setCopied(true); setTimeout(() => setCopied(false), 1500); }
    else notify(t("copy_failed"), "warn");
  };
  const btn = "grid h-10 w-10 shrink-0 place-items-center rounded-xl text-muted hover:bg-hover hover:text-fg disabled:opacity-40 md:h-7 md:w-7 md:rounded-lg";

  return (
    <div className={`@container z-30 flex shrink-0 flex-col border-t border-line bg-panel max-md:fixed max-md:inset-0 max-md:h-dvh max-md:border-0 max-md:pb-[env(safe-area-inset-bottom)] max-md:pt-[env(safe-area-inset-top)] ${big ? "md:h-[70vh]" : "md:h-80"}`}>
      <div className="flex shrink-0 items-center gap-1.5 border-b border-line py-1 pe-1.5 ps-3">
        <TerminalSquare size={15} className="shrink-0 text-muted" />
        <span className="text-[14px] font-semibold md:text-[12.5px]">{t("processes")}</span>
        {running > 0 && <span className="rounded-full bg-ok/15 px-2 py-0.5 text-[11px] font-medium text-ok">{t("proc_running_n", { n: running })}</span>}
        <div className="flex-1" />
        {all.length > running && <button title={t("proc_clear")} aria-label={t("proc_clear")} onClick={clear} className={btn}><Eraser size={15} /></button>}
        <button title={t(big ? "proc_minimize" : "proc_maximize")} aria-label={t(big ? "proc_minimize" : "proc_maximize")} onClick={() => setBig(!big)} className={`${btn} max-md:hidden`}>{big ? <Minimize2 size={14} /> : <Maximize2 size={14} />}</button>
        <button title={t("close")} aria-label={t("close")} onClick={() => toggle("panel")} className={btn}><X size={17} /></button>
      </div>

      <div className="flex min-h-0 flex-1">
        <div className={`min-h-0 w-full shrink-0 flex-col @2xl:flex @2xl:w-72 @2xl:border-e @2xl:border-line ${detail && p ? "hidden" : "flex"}`}>
          {all.length > 0 && (
            <div className="flex shrink-0 gap-1 border-b border-line p-1.5">
              {[["all", all.length], ["live", running], ["done", all.length - running]].map(([k, n]) => (
                <button key={k} onClick={() => setOnly(k)} aria-pressed={only === k} className={`flex-1 rounded-lg px-2 py-1.5 text-[12px] @2xl:py-1 ${only === k ? "bg-active font-medium" : "text-muted hover:bg-hover"}`}>{t(`proc_f_${k}`)} <span className="tabular-nums text-subtle">{n}</span></button>))}
            </div>
          )}
          <div className="scroll-thin min-h-0 flex-1 overflow-y-auto overscroll-contain">
            {list.length === 0 && (
              <div className="flex h-full flex-col items-center justify-center gap-2 px-6 py-6 text-center">
                <span className="grid h-11 w-11 place-items-center rounded-2xl bg-hover text-subtle"><TerminalSquare size={20} /></span>
                <div className="text-[13px] font-medium">{t("no_processes")}</div>
                <div className="max-w-xs text-[12px] leading-snug text-muted">{t("proc_empty_desc")}</div>
              </div>
            )}
            {list.map((x) => <Row key={x.id} p={x} now={now} active={x.id === p?.id} onStop={stop} onOpen={() => { setSel(x.id); setDetail(true); }} />)}
          </div>
        </div>

        <div className={`min-w-0 flex-1 flex-col @2xl:flex ${detail && p ? "flex" : "hidden"}`}>
          {p ? (<>
            <div className="flex shrink-0 items-center gap-1 border-b border-line px-1.5 py-1">
              <button onClick={() => setDetail(false)} title={t("back")} aria-label={t("back")} className={`${btn} @2xl:hidden`}><ChevronLeft size={19} className="rtl:rotate-180" /></button>
              <div className="min-w-0 flex-1 px-1">
                <div className="truncate font-mono text-[12.5px]" title={procName(p)}>{procName(p)}</div>
                <div className="flex min-w-0 items-center gap-1.5 text-[11.5px] text-muted">
                  <span className={`shrink-0 font-medium ${STATE[p.state]?.[1] || ""}`}>{t(`proc_st_${p.state}`)}</span>
                  {LIVE.includes(p.state) && <span className="shrink-0 tabular-nums">{clock(now - p.started)}</span>}
                  {p.exit_code != null && <span className="shrink-0">{t("proc_exit", { n: p.exit_code })}</span>}
                  {chat && <span className="truncate">· {chat}</span>}
                </div>
              </div>
              {port && <button onClick={() => browse({ url: `http://localhost:${port}/` })} title={t("env_open_page")} className="flex h-10 shrink-0 items-center gap-1 rounded-xl px-2 text-[12px] text-accent hover:bg-hover md:h-7 md:rounded-lg"><Globe size={14} />:{port}</button>}
              <button onClick={() => { setFind(!find); setQ(""); }} aria-pressed={find} title={t("proc_find")} aria-label={t("proc_find")} className={`${btn} ${find ? "bg-hover text-fg" : ""}`}><Search size={14} /></button>
              <button onClick={copy} disabled={!lines.length} title={t("copy")} aria-label={t("copy")} className={btn}>{copied ? <Check size={14} className="text-ok" /> : <Copy size={14} />}</button>
              {LIVE.includes(p.state)
                ? <button onClick={() => stop(p.id)} title={t("stop")} aria-label={t("stop")} className={`${btn} !text-danger`}><Square size={12} fill="currentColor" /></button>
                : p.label && String(p.owner || "").endsWith(":user") && <button onClick={() => start(p.label)} title={t("proc_again")} aria-label={t("proc_again")} className={btn}><RotateCcw size={14} /></button>}
            </div>
            <div className="px-2 empty:hidden"><ProcProgress processId={p.id} compact /></div>
            {find && <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("proc_find")} aria-label={t("proc_find")}
              className="shrink-0 border-b border-line bg-bg px-3 py-2 text-base outline-none md:py-1.5 md:text-[12.5px]" />}
          </>) : null}
          <div className="relative min-h-0 flex-1 bg-[#16161a]">
            <pre ref={box} onScroll={onScroll} dir="ltr" className="scroll-thin h-full overflow-auto overscroll-contain whitespace-pre-wrap p-3 font-mono text-[12px] leading-5 text-zinc-200 [overflow-wrap:anywhere]">
              {shown.map((l, i) => <div key={i} className={l.stream === "stderr" ? "text-red-300" : ""}>{l.line || " "}</div>)}
              {shown.length === 0 && <div className="text-zinc-500">{q ? t("no_results") : p ? t("proc_no_output") : t("proc_hint")}</div>}
            </pre>
            {away && <button onClick={() => { stick.current = true; setAway(false); box.current.scrollTop = box.current.scrollHeight; }} title={t("jump_latest")} aria-label={t("jump_latest")}
              className="absolute bottom-3 end-4 grid h-9 w-9 place-items-center rounded-full bg-zinc-700 text-white shadow-lg hover:bg-zinc-600"><ArrowDown size={16} /></button>}
          </div>
        </div>
      </div>

      {err && <div className="flex shrink-0 items-start gap-2 border-t border-line bg-danger/10 px-3 py-2 text-xs text-danger"><span className="min-w-0 flex-1 break-words">{err}</span><button aria-label={t("close")} onClick={() => setErr("")}><X size={14} /></button></div>}
      <form onSubmit={run} className="flex shrink-0 items-center gap-1 border-t border-line bg-bg p-1 ps-3">
        <span className="font-mono text-[13px] text-accent">&gt;</span>
        {/* 16 px on narrow screens: smaller inputs make iOS zoom the page on focus */}
        <input value={cmd} onChange={(e) => { setCmd(e.target.value); setPast(-1); }} onKeyDown={recall} placeholder={t("terminal_ph")} aria-label={t("terminal_ph")} dir="ltr"
          autoCapitalize="off" autoCorrect="off" spellCheck={false} enterKeyHint="go"
          className="min-w-0 flex-1 bg-transparent px-1 py-2 font-mono text-base outline-none md:py-1 md:text-[12.5px]" />
        <button type="submit" disabled={!cmd.trim()} title={t("proc_run")} aria-label={t("proc_run")}
          className="grid h-10 w-10 place-items-center rounded-xl bg-accent text-accent-fg hover:opacity-90 disabled:bg-hover disabled:text-subtle md:h-7 md:w-8 md:rounded-lg"><CornerDownLeft size={15} /></button>
      </form>
    </div>
  );
}
