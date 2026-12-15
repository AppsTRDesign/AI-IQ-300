import { memo, useEffect, useState } from "react";
import { Check, ChevronDown, Database, Factory, Globe, Package, TerminalSquare } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";

// App Factory (+ menu): the task's to-do list shown as the eight factory stages, with quick links to the running
// site, the server logs, the database and the release package (backend agents/factory.py).
const STAGES = ["architect", "backend", "frontend", "database", "server", "qa", "security", "release"];

function Mark({ status }) {
  if (status === "completed") return <span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-ok text-white"><Check size={12} strokeWidth={3} /></span>;
  if (status === "in_progress") {
    return <span className="relative block h-5 w-5 shrink-0"><span className="absolute inset-0 animate-spin rounded-full border-2 border-accent/25 border-t-accent" /></span>;
  }
  return <span className="block h-5 w-5 shrink-0 rounded-full bg-active" />;
}

function Action({ icon: Icon, label, hint, onClick, disabled }) {
  return (
    <button onClick={onClick} disabled={disabled} title={hint}
      className="flex min-w-0 items-center gap-2 rounded-xl border border-line px-3 py-2 text-start text-[12.5px] transition hover:bg-hover disabled:cursor-not-allowed disabled:opacity-45 disabled:hover:bg-transparent">
      <Icon size={15} className="shrink-0 text-accent" />
      <span className="min-w-0 flex-1 truncate font-medium">{label}</span>
    </button>
  );
}

function FactoryBoard({ todos, live }) {
  const t = useT();
  const sid = useStore((s) => s.sessionId);
  const [open, setOpen] = useState(true);
  const [info, setInfo] = useState(null);
  const done = (todos || []).filter((x) => x.status === "completed").length;
  useEffect(() => {
    if (!sid) return;
    api.get(`/api/sessions/${sid}/factory`).then(setInfo).catch(() => {});
  }, [sid, done]);
  if (!todos?.length) return null;
  const total = todos.length;
  const pct = Math.round((done / total) * 100);
  const st = useStore.getState();
  const row = (x, i) => {
    const key = x.stage || (total === STAGES.length ? STAGES[i] : null);
    return {
      name: key ? t(`factory_s_${key}`) : x.content,
      sub: key ? t(`factory_s_${key}_d`) : "",
      label: t(x.status === "completed" ? "factory_done" : x.status === "in_progress" ? (live ? "factory_running" : "factory_stopped") : "factory_waiting"),
      status: x.status === "in_progress" && !live ? "pending" : x.status,
    };
  };
  return (
    <div className="fade-in my-3 overflow-hidden rounded-2xl border border-line bg-elev shadow-[0_1px_6px_rgb(0_0_0/0.04)]">
      <button onClick={() => setOpen(!open)} className="flex w-full items-center gap-3 px-4 py-3 text-start hover:bg-hover/50">
        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-emerald-500/12 text-emerald-600 dark:text-emerald-300"><Factory size={18} /></span>
        <span className="min-w-0 flex-1">
          <span className="block text-[14.5px] font-semibold">{t("factory_title")}</span>
          <span className="block truncate text-[11.5px] text-muted">{t("factory_sub")}</span>
        </span>
        <span className="shrink-0 font-mono text-[12px] text-muted">{t("factory_progress", { n: done, of: total })}</span>
        <ChevronDown size={15} className={`shrink-0 text-subtle transition ${open ? "" : "-rotate-90"}`} />
      </button>
      <div className="mx-4 mb-1 h-2 overflow-hidden rounded-full bg-hover">
        <div className="h-full rounded-full bg-ok transition-all duration-500" style={{ width: `${pct}%` }} />
      </div>
      {open && (
        <>
          <ul className="px-2 py-1.5">
            {todos.map((x, i) => {
              const r = row(x, i);
              return (
                <li key={i} className="flex items-center gap-3 rounded-lg px-2 py-2">
                  <Mark status={r.status} />
                  <span className="min-w-0 flex-1">
                    <span className={`block truncate text-[13.5px] font-medium ${r.status === "pending" ? "text-muted" : ""}`}>{r.name}</span>
                    {r.sub && <span className="block truncate text-[11.5px] text-subtle">{r.sub}</span>}
                  </span>
                  <span className={`shrink-0 text-[11.5px] ${x.status === "completed" ? "text-ok" : x.status === "in_progress" && live ? "text-accent" : "text-subtle"}`}>{r.label}</span>
                </li>
              );
            })}
          </ul>
          <div className="grid grid-cols-2 gap-2 border-t border-line px-4 py-3">
            <Action icon={Globe} label={t("factory_preview")} hint={info?.preview || t("factory_none_yet")} disabled={!info?.preview}
              onClick={() => st.browse({ url: info.preview })} />
            <Action icon={TerminalSquare} label={t("factory_logs")} hint={t("factory_logs_hint")}
              onClick={() => useStore.setState({ panel: true })} />
            <Action icon={Database} label={t("factory_db")} hint={info?.db || info?.sql || t("factory_none_yet")} disabled={!info?.db && !info?.sql}
              onClick={() => (info.db ? window.open(info.db, "_blank", "noopener") : st.openFile(info.sql))} />
            <Action icon={Package} label={t("factory_package")} hint={info?.package || t("factory_none_yet")} disabled={!info?.package}
              onClick={() => st.openFile(info.package)} />
          </div>
        </>
      )}
    </div>
  );
}

export default memo(FactoryBoard);
