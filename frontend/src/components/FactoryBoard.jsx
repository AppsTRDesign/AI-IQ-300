import { memo, useEffect, useState } from "react";
import { Check, ChevronDown, Copy as CopyIcon, Database, ExternalLink, Factory, Globe, Images, Package, Smartphone, TerminalSquare, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";

// Web Factory / App Factory (+ menu): the task's to-do list shown as the eight factory stages, with quick links to what
// was built (backend agents/factory.py): the running site, its logs, database and package; or, for an Android / iPhone
// app (its stages start with "m_"), a run on the emulator, the screenshots and the APK.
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

// A URL as the server reports it, without ledger brackets or trailing punctuation (it once ended in "⟧").
const cleanUrl = (u) => String(u || "").replace(/[⟦⟧\[\]()<>"'`]+.*$/, "").replace(/[.,;:]+$/, "");

function Copy({ value }) {
  const t = useT();
  const [ok, setOk] = useState(false);
  return (
    <button onClick={async () => {
      if (await copyText(value)) { setOk(true); setTimeout(() => setOk(false), 1200); }
      else useStore.getState().notify(t("copy_failed"), "warn");
    }}
      className="shrink-0 rounded-md p-1 text-muted hover:bg-hover hover:text-fg" title={t("copy")}>
      {ok ? <Check size={13} className="text-ok" /> : <CopyIcon size={13} />}
    </button>
  );
}

// The project's MySQL / MariaDB database in WSL: the login phpMyAdmin asks for (when its automatic sign-in could not
// be set up), and the button that opens it. SQLite opens in the SQLite editor (SqliteEditor.jsx).
function DbDialog({ info, onClose }) {
  const t = useT();
  const L = info.db_login;
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/40 p-4" onClick={onClose}>
      <div onClick={(e) => e.stopPropagation()} className="flex max-h-[85vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-line bg-panel shadow-2xl">
        <div className="flex items-center gap-2 border-b border-line px-4 py-3">
          <Database size={16} className="text-accent" />
          <span className="min-w-0 flex-1 truncate font-semibold">MySQL · {L?.database}</span>
          <button onClick={onClose} className="rounded p-1 text-muted hover:bg-hover"><X size={15} /></button>
        </div>
        {L ? (
          <div className="space-y-2 p-4 text-[13px]">
            <p className="text-muted">{t("factory_db_login")}</p>
            {[["factory_db_user", L.user], ["factory_db_password", L.password], ["factory_db_name", L.database], ["factory_db_host", `${L.host}:${L.port}`]].map(([k, v]) => (
              <div key={k} className="flex items-center gap-3 rounded-lg border border-line px-3 py-2">
                <span className="w-28 shrink-0 text-muted">{t(k)}</span>
                <code className="min-w-0 flex-1 truncate font-mono">{v}</code>
                <Copy value={String(v)} />
              </div>
            ))}
            <button onClick={() => window.open(info.db, "_blank")} className="mt-2 flex items-center gap-2 rounded-xl bg-accent px-4 py-2 font-medium text-accent-fg hover:opacity-90">
              <ExternalLink size={14} /> phpMyAdmin
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );
}

function FactoryBoard({ todos, live }) {
  const t = useT();
  const sid = useStore((s) => s.sessionId);
  const [open, setOpen] = useState(true);
  const [info, setInfo] = useState(null);
  const [dbOpen, setDbOpen] = useState(false);
  const [starting, setStarting] = useState(false);
  const [startErr, setStartErr] = useState("");
  const [opened, setOpened] = useState(false); // the app stands open in the emulator's window
  const done = (todos || []).filter((x) => x.status === "completed").length;
  const mobile = !!todos?.some((x) => String(x.stage || "").startsWith("m_"));
  const tick = useStore((s) => s.serversTick); // a server started or stopped: the preview's state changes with it
  // The answer of the chat that was open before came last and switched this board's buttons off (2026-12-24): only the
  // newest question counts, and it is asked again when the task ends (its last files, its server) or a server changes.
  useEffect(() => {
    if (!sid) return undefined;
    let mine = true;
    api.get(`/api/sessions/${sid}/factory${mobile ? "?kind=app" : ""}`).then((r) => mine && setInfo(r)).catch(() => {});
    return () => { mine = false; };
  }, [sid, done, mobile, live, tick]);
  useEffect(() => { setInfo(null); setStartErr(""); setOpened(false); setStarting(false); }, [sid]);
  if (!todos?.length) return null;
  const total = todos.length;
  const pct = Math.round((done / total) * 100);
  const st = useStore.getState();
  const row = (x, i) => {
    const key = x.stage || (total === STAGES.length ? STAGES[i] : null);
    return {
      name: key ? t(`factory_s_${key}`) : x.content,
      sub: key ? t(`factory_s_${key}_d`) : "",
      who: x.who || [],
      label: t(x.status === "completed" ? "factory_done" : x.status === "in_progress" ? (live ? "factory_running" : "factory_stopped") : "factory_waiting"),
      status: x.status === "in_progress" && !live ? "pending" : x.status,
    };
  };
  return (
    <div className="fade-in my-3 overflow-hidden rounded-2xl border border-line bg-elev shadow-[0_1px_6px_rgb(0_0_0/0.04)]">
      <button onClick={() => setOpen(!open)} className="flex w-full items-center gap-3 px-4 py-3 text-start hover:bg-hover/50">
        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-emerald-500/12 text-emerald-600 dark:text-emerald-300">{mobile ? <Smartphone size={18} /> : <Factory size={18} />}</span>
        <span className="min-w-0 flex-1">
          <span className="block text-[14.5px] font-semibold">{t(mobile ? "app_factory_title" : "factory_title")}</span>
          <span className="block truncate text-[11.5px] text-muted">{t(mobile ? "app_factory_sub" : "factory_sub")}</span>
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
                  {r.who.length > 0 && (
                    <span className="flex max-w-[45%] shrink-0 flex-wrap justify-end gap-1" title={r.who.map((w) => `${w.name} · ${w.model}`).join("\n")}>
                      {r.who.slice(0, 3).map((w) => <span key={w.name} className="max-w-[120px] truncate rounded-full bg-hover px-2 py-0.5 text-[11px] font-medium text-muted">{w.name}</span>)}
                      {r.who.length > 3 && <span className="rounded-full bg-hover px-2 py-0.5 text-[11px] text-subtle">+{r.who.length - 3}</span>}
                    </span>
                  )}
                  <span className={`shrink-0 text-[11.5px] ${x.status === "completed" ? "text-ok" : x.status === "in_progress" && live ? "text-accent" : "text-subtle"}`}>{r.label}</span>
                </li>
              );
            })}
          </ul>
          {mobile ? (
            <div className="grid grid-cols-2 gap-2 border-t border-line px-4 py-3">
              <Action icon={Smartphone} label={starting ? t("factory_starting") : t("factory_run_device")}
                hint={info?.apk?.endsWith(".apk") ? t("factory_run_device_hint") : t("factory_none_yet")}
                disabled={starting || live || !info?.apk?.endsWith(".apk")}
                onClick={async () => {
                  setStarting(true); setStartErr(""); setOpened(false);
                  try { await api.post(`/api/sessions/${sid}/factory/start?kind=app`); setOpened(true); }
                  catch (e) { setStartErr(e.message); }
                  finally { setStarting(false); }
                }} />
              <Action icon={TerminalSquare} label={t("processes")} hint={t("factory_logs_hint")}
                onClick={() => useStore.setState({ panel: true })} />
              <Action icon={Images} label={t("factory_shots")} hint={info?.shots || t("factory_none_yet")} disabled={!info?.shots}
                onClick={() => api.post("/api/environment/open", { sid, what: "folder", path: info.shots }).catch((e) => setStartErr(e.message))} />
              <Action icon={Package} label={t("factory_apk")} hint={info?.apk || t("factory_none_yet")} disabled={!info?.apk}
                onClick={() => st.openFile(info.apk)} />
            </div>
          ) : <div className="grid grid-cols-2 gap-2 border-t border-line px-4 py-3">
            <Action icon={Globe} label={starting ? t("factory_starting") : t("factory_preview")}
              hint={cleanUrl(info?.preview) || (info?.start ? `${t("factory_start_hint")}: ${info.start}` : t("factory_none_yet"))}
              disabled={starting || (!info?.preview && !info?.start)}
              onClick={async () => {
                if (info.preview) return st.browse({ url: cleanUrl(info.preview) });
                // the task's server is gone (temporary, or the app restarted): start the app with its own run command
                setStarting(true); setStartErr("");
                try {
                  const r = await api.post(`/api/sessions/${sid}/factory/start`);
                  setInfo({ ...info, preview: r.url, start: "" });
                  st.browse({ url: cleanUrl(r.url) });
                } catch (e) { setStartErr(e.message); }
                finally { setStarting(false); }
              }} />
            <Action icon={TerminalSquare} label={t("factory_logs")} hint={t("factory_logs_hint")}
              onClick={() => useStore.setState({ panel: true })} />
            <Action icon={Database} label={t("factory_db")}
              hint={info?.db_login ? `phpMyAdmin · ${info.db_login.database} · ${info.db_login.user} / ${info.db_login.password}` : info?.sqlite || info?.sql || t("factory_none_yet")}
              disabled={!info?.db_login && !info?.sqlite && !info?.sql}
              // MySQL: phpMyAdmin opens straight on the project's database, signed in; SQLite: the tables in the app
              onClick={() => (info.db_login && info.pma_auto ? window.open(info.db, "_blank")
                : info.db_login ? setDbOpen(true) : info.sqlite ? st.openSqlite(info.sqlite) : st.openFile(info.sql))} />
            <Action icon={Package} label={t("factory_package")} hint={info?.package || t("factory_none_yet")} disabled={!info?.package}
              onClick={() => st.openFile(info.package)} />
          </div>}
          {mobile && (starting || opened) && (
            <p className={`mx-4 mb-3 flex items-center gap-2 rounded-lg px-3 py-2 text-[12px] ${opened ? "bg-ok/10 text-ok" : "bg-accent-soft text-accent"}`}>
              {opened ? <Check size={14} className="shrink-0" /> : <Smartphone size={14} className="shrink-0 animate-pulse" />}{t(opened ? "factory_device_open" : "factory_device_starting")}
            </p>
          )}
          {startErr && <p className="mx-4 mb-3 whitespace-pre-wrap rounded-lg bg-red-500/10 px-3 py-2 font-mono text-[11.5px] text-red-600">{startErr}</p>}
        </>
      )}
      {dbOpen && info && <DbDialog info={info} onClose={() => setDbOpen(false)} />}
    </div>
  );
}

export default memo(FactoryBoard);
