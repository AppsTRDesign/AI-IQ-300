import { useEffect, useRef, useState } from "react";
import { CornerDownLeft, Maximize2, Minimize2, Square, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import ProcProgress from "./ProcProgress";

const STATE_COLOR = { running: "bg-ok", cancelling: "bg-warn", exited: "bg-subtle", failed: "bg-danger",
  timed_out: "bg-danger", cancelled: "bg-subtle" };

const procName = (p) => p.label || (p.argv || []).slice(-1)[0]?.split(/[\\/]/).pop() || p.id;

// Live process list + streamed logs (text only) + a command line for user-run commands.
// Layout follows the panel's own width (container queries): narrow (phone, split view) puts the processes
// in a scrolling chip row above a full-width terminal; wide keeps the side list.
export default function ProcessPanel() {
  const processes = useStore((s) => s.processes);
  const logs = useStore((s) => s.logs);
  const { toggle, ensureSession } = useStore.getState();
  const t = useT();
  const list = Object.values(processes).reverse();
  const [sel, setSel] = useState(null);
  const [cmd, setCmd] = useState("");
  const [err, setErr] = useState("");
  const [big, setBig] = useState(false);
  const active = sel || list[0]?.id;
  const bottom = useRef(null);
  useEffect(() => { bottom.current?.scrollIntoView({ block: "end" }); }, [logs[active]?.length, active]);

  const run = async (e) => {
    e.preventDefault();
    if (!cmd.trim()) return;
    try {
      const p = await api.post("/api/processes", { command: cmd, session_id: await ensureSession() });
      setSel(p.id); setCmd(""); setErr("");
    } catch (x) { setErr(x.message); }
  };
  const stop = (e, id) => { e.stopPropagation(); api.post(`/api/processes/${id}/stop`); };
  const running = list.filter((p) => p.state === "running").length;

  return (
    <div className={`@container flex shrink-0 flex-col border-t border-line bg-panel ${big ? "h-[80dvh] md:h-[60vh]" : "h-[45dvh] min-h-64 md:h-72"}`}>
      <div className="flex items-center gap-1 border-b border-line py-1 pl-3 pr-1 text-xs font-medium text-muted">
        {t("processes")}
        {running > 0 && <span className="rounded-full bg-ok/15 px-1.5 text-[10px] text-ok">{running}</span>}
        <div className="flex-1" />
        <button title={big ? t("proc_minimize") : t("proc_maximize")} onClick={() => setBig(!big)}
          className="rounded p-1.5 hover:bg-hover">{big ? <Minimize2 size={14} /> : <Maximize2 size={14} />}</button>
        <button title={t("close")} onClick={() => toggle("panel")} className="rounded p-1.5 hover:bg-hover"><X size={15} /></button>
      </div>

      {/* narrow: processes as a horizontal chip row */}
      <div className="scroll-thin flex shrink-0 gap-1.5 overflow-x-auto border-b border-line px-2 py-1.5 @xl:hidden">
        {list.length === 0 && <span className="py-1 text-xs text-subtle">{t("no_processes")}</span>}
        {list.map((p) => (
          <button key={p.id} onClick={() => setSel(p.id)}
            className={`flex max-w-[60%] shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs ${p.id === active ? "border-accent bg-bg" : "border-line hover:bg-hover"}`}>
            <span className={`h-2 w-2 shrink-0 rounded-full ${STATE_COLOR[p.state] || "bg-active"}`} />
            <span className="truncate font-mono">{procName(p)}</span>
            {p.state === "running" && (
              <span role="button" title={t("stop")} onClick={(e) => stop(e, p.id)}
                className="-mr-1 rounded-full p-1 text-danger hover:bg-hover"><Square size={10} fill="currentColor" /></span>
            )}
          </button>
        ))}
      </div>

      <div className="flex min-h-0 flex-1">
        {/* wide: side list */}
        <div className="scroll-thin hidden w-52 shrink-0 overflow-y-auto border-r border-line @xl:block @3xl:w-60">
          {list.length === 0 && <div className="p-3 text-xs text-subtle">{t("no_processes")}</div>}
          {list.map((p) => (
            <div key={p.id} onClick={() => setSel(p.id)}
              className={`flex cursor-pointer items-center gap-2 px-2 py-1.5 text-xs ${p.id === active ? "bg-bg" : "hover:bg-hover"}`}>
              <span className={`h-2 w-2 shrink-0 rounded-full ${STATE_COLOR[p.state] || "bg-active"}`} />
              <span className="flex-1 truncate font-mono">{procName(p)}</span>
              {p.state === "running" && (
                <button title={t("stop")} onClick={(e) => stop(e, p.id)}
                  className="rounded p-0.5 text-danger hover:bg-hover"><Square size={11} fill="currentColor" /></button>
              )}
            </div>
          ))}
        </div>
        <div className="flex min-w-0 flex-1 flex-col">
          {active && <div className="border-b border-line px-2 pb-1"><ProcProgress processId={active} compact /></div>}
          <pre className="scroll-thin min-h-0 flex-1 overflow-auto whitespace-pre-wrap break-all bg-[#1e1e1e] p-2 font-mono text-[12px] leading-5 text-zinc-200 @xl:whitespace-pre @xl:break-normal">
            {(logs[active] || []).map((l, i) => (
              <div key={i} className={l.stream === "stderr" ? "text-red-300" : ""}>{l.line}</div>
            ))}
            {processes[active]?.exit_code != null && <div className="text-subtle">— exit {processes[active].exit_code} ({processes[active].state})</div>}
            <div ref={bottom} />
          </pre>
          {err && <div className="border-t border-line bg-danger/10 px-2 py-1 text-xs text-danger">{err}</div>}
          <form onSubmit={run} className="flex items-center gap-1 border-t border-line bg-bg pr-1">
            <span className="pl-2 font-mono text-xs text-subtle">PS&gt;</span>
            {/* 16 px on narrow screens: smaller inputs make iOS zoom the page on focus */}
            <input value={cmd} onChange={(e) => setCmd(e.target.value)} placeholder={t("terminal_ph")}
              autoCapitalize="off" autoCorrect="off" spellCheck={false} enterKeyHint="go"
              className="min-w-0 flex-1 bg-transparent py-2.5 font-mono text-base outline-none @xl:py-1.5 @xl:text-xs" />
            <button type="submit" disabled={!cmd.trim()} title={t("proc_run")}
              className="rounded-md p-2 text-accent hover:bg-hover disabled:text-subtle @xl:p-1"><CornerDownLeft size={15} /></button>
          </form>
        </div>
      </div>
    </div>
  );
}
