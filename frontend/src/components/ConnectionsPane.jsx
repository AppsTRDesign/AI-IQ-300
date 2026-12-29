import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle, Check, CheckCircle2, ChevronDown, Copy, Download, ExternalLink, FolderGit2, GitBranch, KeyRound,
  Loader2, Lock, LogIn, LogOut, Mail, Plug, RefreshCw, Search, Server, Trash2, X,
} from "lucide-react";
import { useListTick, useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";
import { formatPercent } from "../lib/fileTypes";
import { followAuth, openAuthTab, sendAuthTab } from "../lib/authTab";
import { Button, Toggle, copyNote, inputCls } from "./ui";
import { Page } from "./settings/parts";
import SocialAccounts from "./SocialAccounts";

// Settings > Connections: the user's accounts (GitHub, Google, Microsoft 365, and the social ones in SocialAccounts.jsx). Signing in and out happens here and
// nowhere else. Each account brings its own MCP servers; those are switched on and off in Settings > MCP, and the card
// shows what the chat really has from them. GitHub also imports repositories as projects and keeps them up to date.

// One account: what it is and its state on the left, the one thing to do with it on the right, the rest below.
const Box = ({ id, icon: Icon, title, desc, status, action, children }) => (
  <section id={`conn-${id}`} className="scroll-mt-16 rounded-2xl border border-line bg-elev">
    <div className="flex flex-wrap items-center gap-x-4 gap-y-3 px-4 py-4 @md:px-5">
      <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-hover"><Icon size={19} /></span>
      <div className="min-w-0 flex-1 basis-56">
        <div className="flex flex-wrap items-center gap-2"><h3 className="text-[14px] font-semibold @xl:text-[15px]">{title}</h3>{status}</div>
        <p className="mt-0.5 text-xs leading-snug text-muted @xl:text-[12.5px]">{desc}</p>
      </div>
      {action && <div className="flex shrink-0 flex-wrap items-center gap-2">{action}</div>}
    </div>
    <div className="space-y-3.5 border-t border-line px-4 py-4 empty:hidden @md:px-5">{children}</div>
  </section>
);

const TONE = { ok: "bg-ok/10 text-ok", warn: "bg-warn/10 text-warn", off: "bg-hover text-muted" };
const Badge = ({ tone = "off", children }) => (
  <span className={`flex min-w-0 max-w-full shrink-0 items-center gap-1 rounded-md px-1.5 py-0.5 text-[11.5px] ${TONE[tone]}`}>
    {tone === "ok" ? <CheckCircle2 size={12} className="shrink-0" /> : tone === "warn" ? <AlertTriangle size={12} className="shrink-0" /> : null}
    <span className="truncate">{children}</span>
  </span>
);

const Err = ({ children }) => children ? (
  <div className="flex items-start gap-1.5 rounded-lg bg-danger/10 px-2.5 py-1.5 text-[12px] text-danger">
    <AlertTriangle size={13} className="mt-0.5 shrink-0" /><span className="min-w-0 break-words">{children}</span>
  </div>
) : null;

const openUrl = (u) => window.open(u, "_blank", "noopener");
const openMcp = () => useStore.setState({ settingsTab: "mcp", mcpView: "mine" });

// The account's tools in the chat: the real state of its MCP servers, with the one thing to do about it
function ToolsLine({ kind, tools, reload, onReconnect }) {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const turnOn = async () => {
    setBusy(true);
    try { await api.post(`/api/connections/${kind}/tools`); } catch (e) { useStore.getState().notify(t("conn_tools_failed"), "error", e.message); }
    await reload();
    setBusy(false);
  };
  const s = tools?.state || "none";
  const good = s === "ready", wait = s === "starting";
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line px-3 py-2 text-[12.5px]">
      {busy || wait ? <Loader2 size={14} className="shrink-0 animate-spin text-accent" /> : good ? <CheckCircle2 size={14} className="shrink-0 text-ok" />
        : <AlertTriangle size={14} className={`shrink-0 ${s === "off" ? "text-subtle" : "text-warn"}`} />}
      <span className="min-w-[170px] flex-1 leading-snug">{t(`conn_tools_${s}`, { n: tools?.count || 0 })}</span>
      {(s === "off" || s === "none") && <Button className="!px-2.5 !py-1 text-xs" disabled={busy} onClick={turnOn}>{t(s === "off" ? "conn_tools_turn_on" : "conn_tools_setup")}</Button>}
      {s === "signin" && <Button variant="primary" className="!px-2.5 !py-1 text-xs" onClick={onReconnect}><LogIn size={13} />{t("conn_reconnect")}</Button>}
      <button onClick={openMcp} className="inline-flex items-center gap-1 text-[12px] text-accent hover:underline"><Plug size={12} />{t(s === "error" ? "conn_tools_why" : "conn_tools_see")}</button>
    </div>
  );
}

const DisconnectButton = ({ busy, onClick }) => {
  const t = useT();
  return <Button variant="danger" disabled={busy} onClick={onClick}>
    {busy ? <Loader2 size={13} className="animate-spin" /> : <LogOut size={13} />}{t("conn_disconnect")}</Button>;
};

// Asks, then ends the connection; the card follows at once, and an error is said instead of nothing happening
function useDisconnect(kind, name, reload) {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const off = async () => {
    const st = useStore.getState();
    if (!(await st.confirm({ title: t("conn_disconnect"), message: t("conn_disconnect_q", { name }), confirmLabel: t("conn_disconnect"), danger: true }))) return;
    setBusy(true);
    try {
      const r = await api.del(`/api/connections/${kind}`);
      // the tokens are gone here either way; when Google could not be reached the access is still listed there
      if (r?.google_revoked === false) st.notify(t("conn_google_revoke_failed"), "error");
    } catch (e) { st.notify(t("conn_disconnect"), "error", e.message); }
    await reload();
    setBusy(false);
  };
  return [busy, off];
}

// ---------------------------------------------------------------------------------------------------------- GitHub
function GitHubCard({ s, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [manual, setManual] = useState(false);
  const [token, setToken] = useState("");
  const [leaving, off] = useDisconnect("github", "GitHub", reload);
  const connect = async (tok) => {
    setBusy(true); setErr("");
    try {
      await api.post("/api/connections/github", tok ? { token: tok } : {});
      setToken(""); setManual(false); await reload();
      st.notify(t("conn_connected", { name: "GitHub" }), "ok");
    } catch (e) {
      setErr(e.message);
      if (!tok) { setManual(true); openUrl(s.token_page); }
    }
    setBusy(false);
  };
  const ended = s.connected && s.tools?.state === "signin";
  const byToken = (
    <div className="space-y-2 rounded-xl border border-line p-3">
      <div className="text-[12.5px] font-medium">{t("conn_github_manual")}</div>
      <p className="text-[11.5px] text-muted">{t("conn_github_manual_desc")}</p>
      <div className="flex flex-wrap gap-2">
        <input type="password" autoComplete="off" aria-label={t("conn_github_manual")} className={`${inputCls} min-w-0 flex-1 font-mono`} placeholder="ghp_… / github_pat_…"
          value={token} onChange={(e) => setToken(e.target.value)} />
        <Button onClick={() => connect(token)} disabled={!token.trim() || busy}><KeyRound size={14} />{t("conn_save_connect")}</Button>
        <Button variant="ghost" onClick={() => openUrl(s.token_page)}><ExternalLink size={14} />{t("conn_github_token_page")}</Button>
      </div>
    </div>
  );
  return (
    <Box id="github" icon={GitBranch} title="GitHub" desc={t("conn_github_desc")}
      status={ended ? <Badge tone="warn">{t("conn_ended")}</Badge> : s.connected ? <Badge tone="ok">{t("conn_connected_short")}</Badge> : <Badge>{t("conn_not_connected")}</Badge>}
      action={s.connected ? <DisconnectButton busy={leaving} onClick={off} /> : (
        <>
          {!busy && !manual && s.git && <Button variant="ghost" onClick={() => setManual(true)}>{t("conn_github_manual")}</Button>}
          <Button variant="primary" onClick={() => connect()} disabled={busy}>
            {busy ? <Loader2 size={14} className="animate-spin" /> : <LogIn size={14} />}{t("conn_connect")}
          </Button>
        </>
      )}>
      {!s.connected ? [
        busy && <p key="wait" className="text-[12px] text-muted">{t("conn_github_waiting")}</p>,
        err && <Err key="err">{err}</Err>,
        (manual || !s.git) && <div key="token">{byToken}</div>,
        !s.git && <p key="git" className="text-[12px] text-warn">{t("conn_git_missing")}</p>,
      ] : (
        <>
          <div className="flex flex-wrap items-center gap-2 text-[12.5px]">
            {s.avatar && <img src={s.avatar} alt="" className="h-6 w-6 rounded-full" />}
            <span className="font-medium">{s.name || s.login}</span>
            <span className="text-subtle">@{s.login}</span>
          </div>
          <ToolsLine kind="github" tools={s.tools} reload={reload} onReconnect={() => connect()} />
          <Err>{err}</Err>
          {manual && byToken}
          <GitHubProjects />
          <GitHubRepos />
        </>
      )}
    </Box>
  );
}

function GitHubRepos() {
  const t = useT();
  const st = useStore.getState();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [list, setList] = useState(null);
  const [err, setErr] = useState("");
  const [jobs, setJobs] = useState({});
  const [removing, setRemoving] = useState("");
  const [busy, setBusy] = useState("");
  const seen = useRef({});
  // quiet: after an import or a removal the list is refreshed in place (no spinner, scroll position kept).
  const load = (quiet = false) => {
    setErr(""); if (!quiet) setList(null);
    api.get(`/api/connections/github/repos?q=${encodeURIComponent(q)}`).then(setList).catch((e) => { setErr(e.message); if (!quiet) setList([]); });
  };
  const mark = (full, project_id) => setList((l) => l && l.map((x) => x.full_name.toLowerCase() === full.toLowerCase() ? { ...x, project_id } : x));
  const poll = async () => {
    const j = await api.get("/api/connections/github/imports").catch(() => null);
    if (!j) return;
    setJobs(j);
    let changed = false;
    for (const [k, v] of Object.entries(j)) {
      const was = seen.current[k];
      if (was === "running" && v.state !== "running") {
        changed = true;
        if (v.state === "done") { mark(v.full_name, v.project_id); st.notify(t("conn_repo_imported", { name: v.full_name }), "ok"); }
        if (v.state === "error") st.notify(t("conn_repo_failed", { name: v.full_name }), "error", v.error);
      }
      seen.current[k] = v.state;
    }
    if (changed) {
      useStore.setState({ projects: await api.get("/api/projects") });
      window.dispatchEvent(new Event("aiiq-git-projects"));
    }
  };
  useEffect(() => { if (open) { load(); poll(); } }, [open]);
  const running = Object.values(jobs).some((v) => v.state === "running");
  useEffect(() => {
    if (!running) return;
    const id = setInterval(poll, 700);
    return () => clearInterval(id);
  }, [running]);
  const importRepo = async (r) => {
    setErr("");
    try {
      const p = await api.post("/api/connections/github/import", { full_name: r.full_name });
      if (p.existing) { mark(r.full_name, p.id); st.notify(t("conn_repo_exists", { name: r.full_name }), "ok"); return; }
      seen.current[r.full_name.toLowerCase()] = "running";
      await poll();
    } catch (e) { setErr(e.message); }
  };
  const cancel = async (r) => { setJobs(await api.post("/api/connections/github/import/cancel", { full_name: r.full_name })); };
  const remove = async (r, files) => {
    setBusy(r.full_name);
    try {
      const x = await api.post("/api/connections/github/remove", { project_id: r.project_id, delete_files: files });
      if (useStore.getState().projectId === r.project_id) useStore.setState({ projectId: null, scope: "all" });
      useStore.setState({ projects: await api.get("/api/projects") });
      st.notify(t(x.deleted_files && !x.left ? "conn_repo_removed_files" : "conn_repo_removed", { name: r.full_name }), "ok");
      window.dispatchEvent(new Event("aiiq-git-projects"));
      mark(r.full_name, null); setRemoving("");
    } catch (e) { setErr(e.message); }
    setBusy("");
  };
  const openProject = (r) => { useStore.getState().selectProject(r.project_id); };
  const phaseKey = { "Counting objects": "conn_ph_count", "Compressing objects": "conn_ph_compress", "Receiving objects": "conn_ph_receive",
    "Resolving deltas": "conn_ph_resolve", "Updating files": "conn_ph_files", "Checking out files": "conn_ph_files" };
  const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  return (
    <div className="rounded-xl border border-line">
      <button onClick={() => setOpen(!open)} className="flex w-full items-center gap-2 px-3 py-2.5 text-start text-[13px] font-medium">
        <Download size={14} className="text-accent" />{t("conn_import_title")}
        {running && <span className="flex items-center gap-1 text-[11px] font-normal text-accent"><Loader2 size={11} className="animate-spin" />{t("conn_repo_importing")}</span>}
        <ChevronDown size={14} className={`ms-auto text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div className="space-y-2 border-t border-line p-3">
          <div className="flex gap-2">
            <div className="relative min-w-0 flex-1">
              <Search size={13} className="pointer-events-none absolute start-2.5 top-1/2 -translate-y-1/2 text-subtle" />
              <input className={`${inputCls} !ps-8`} placeholder={t("conn_repo_search")} value={q}
                onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && load()} />
            </div>
            <Button onClick={() => load()}><RefreshCw size={13} /></Button>
          </div>
          <Err>{err}</Err>
          {!list ? <div className="flex items-center gap-2 text-xs text-muted"><Loader2 size={13} className="animate-spin" />{t("loading")}</div> : (
            <div className="max-h-96 divide-y divide-line overflow-y-auto rounded-lg border border-line">
              {list.length === 0 && <div className="px-3 py-2 text-xs text-muted">{t("conn_repo_none")}</div>}
              {list.map((r) => {
                const j = jobs[r.full_name.toLowerCase()] || {};
                const run = j.state === "running";
                return (
                  <div key={r.full_name} className="space-y-1.5 px-3 py-2">
                    <div className="flex items-center gap-2">
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-1.5 text-[12.5px] font-medium">
                          {r.private && <Lock size={11} className="shrink-0 text-subtle" />}<span className="truncate">{r.full_name}</span>
                          {r.language && <span className="shrink-0 text-[10.5px] font-normal text-subtle">{r.language}</span>}
                        </div>
                        {r.description && <div className="truncate text-[11px] text-subtle">{r.description}</div>}
                      </div>
                      {r.project_id ? (
                        <div className="flex shrink-0 items-center gap-1.5">
                          <Badge tone="ok">{t("conn_repo_done")}</Badge>
                          <Button className="!px-2.5 !py-1" onClick={() => openProject(r)}><FolderGit2 size={13} />{t("conn_repo_open")}</Button>
                          <Button variant="ghost" className="!px-2 !py-1 text-danger" title={t("conn_repo_remove")} onClick={() => setRemoving(removing === r.full_name ? "" : r.full_name)}><Trash2 size={13} /></Button>
                        </div>
                      ) : run ? (
                        <Button variant="ghost" className="!px-2.5 !py-1" onClick={() => cancel(r)}><X size={13} />{t("cancel")}</Button>
                      ) : (
                        <Button className="!px-2.5 !py-1" onClick={() => importRepo(r)}>
                          {j.state === "error" ? <RefreshCw size={13} /> : <Download size={13} />}{t(j.state === "error" ? "conn_repo_retry" : "conn_repo_import")}
                        </Button>
                      )}
                    </div>
                    {run && (
                      <div className="space-y-1">
                        <div className="h-1.5 overflow-hidden rounded-full bg-hover">
                          <div className={`h-full rounded-full bg-accent transition-all duration-500 ${j.pct ? "" : "w-1/3 animate-pulse"}`} style={j.pct ? { width: `${j.pct}%` } : undefined} />
                        </div>
                        <div className="flex flex-wrap gap-x-3 text-[11px] tabular-nums text-subtle">
                          <span className="font-medium text-muted">{formatPercent(j.pct || 0)}</span>
                          <span>{j.phase ? t(phaseKey[j.phase] || "conn_ph_count") + (j.objects ? ` (${j.objects})` : "") : t("conn_ph_connect")}</span>
                          {j.size && <span>{j.size}</span>}
                          {j.speed && <span>{j.speed.replace("/s", "/" + t("proc_per_sec").replace("/", ""))}</span>}
                          <span>{t("proc_elapsed")} {clock(j.elapsed || 0)}</span>
                        </div>
                      </div>
                    )}
                    {j.state === "error" && !r.project_id && <Err>{t("conn_repo_failed", { name: r.full_name })}: {j.error}</Err>}
                    {j.state === "cancelled" && !r.project_id && <div className="text-[11px] text-subtle">{t("conn_repo_cancelled")}</div>}
                    {removing === r.full_name && r.project_id && (
                      <div className="space-y-2 rounded-lg border border-danger/30 bg-danger/5 p-2.5">
                        <div className="text-[11.5px] text-muted">{t("conn_repo_remove_q", { name: r.full_name })}</div>
                        <div className="flex flex-wrap gap-1.5">
                          <Button className="!px-2.5 !py-1" disabled={busy === r.full_name} onClick={() => remove(r, false)}>{t("conn_repo_remove_app")}</Button>
                          <Button variant="danger" className="!px-2.5 !py-1" disabled={busy === r.full_name} onClick={() => remove(r, true)}>
                            {busy === r.full_name ? <Loader2 size={13} className="animate-spin" /> : <Trash2 size={13} />}{t("conn_repo_remove_files")}
                          </Button>
                          <Button variant="ghost" className="!px-2.5 !py-1" onClick={() => setRemoving("")}>{t("cancel")}</Button>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function GitHubProjects() {
  const t = useT();
  const st = useStore.getState();
  const [list, setList] = useState([]);
  const [info, setInfo] = useState({});
  const [busy, setBusy] = useState("");
  const check = async (p) => {
    setInfo((x) => ({ ...x, [p.id]: { ...(x[p.id] || {}), checking: true } }));
    try { const r = await api.get(`/api/projects/${p.id}/git`); setInfo((x) => ({ ...x, [p.id]: r })); }
    catch (e) { setInfo((x) => ({ ...x, [p.id]: { ok: false, error: e.message } })); }
  };
  const known = useRef(new Set());
  // all: the refresh button checks every project again; after an import / removal only new projects are checked,
  // so the rows already shown do not flash.
  const load = async (all = true) => {
    const l = await api.get("/api/connections/github/projects").catch(() => []);
    setList(l);
    for (const p of l) { // one after another: each is a git fetch
      if (all || !known.current.has(p.id)) { known.current.add(p.id); await check(p); }
    }
  };
  useEffect(() => {
    load();
    const h = () => load(false);
    window.addEventListener("aiiq-git-projects", h);
    return () => window.removeEventListener("aiiq-git-projects", h);
  }, []);
  const pull = async (p, stash = false) => {
    setBusy(p.id);
    try {
      const r = await api.post(`/api/projects/${p.id}/git/pull`, { stash });
      setInfo((x) => ({ ...x, [p.id]: r }));
      st.notify(r.updated ? t("conn_pulled", { n: r.updated, name: p.name }) : t("conn_up_to_date"), "ok", r.note || undefined);
    } catch (e) { setInfo((x) => ({ ...x, [p.id]: { ...(x[p.id] || {}), error: e.message } })); }
    setBusy("");
  };
  if (!list.length) return null;
  return (
    <div className="rounded-xl border border-line">
      <div className="flex items-center gap-2 px-3 py-2.5 text-[13px] font-medium">
        <FolderGit2 size={14} className="text-accent" />{t("conn_projects_title")}
        <Button variant="ghost" className="ms-auto !px-2 !py-1" onClick={() => load()}><RefreshCw size={13} /></Button>
      </div>
      <div className="divide-y divide-line border-t border-line">
        {list.map((p) => {
          const g = info[p.id] || {};
          return (
            <div key={p.id} className="space-y-1 px-3 py-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[12.5px] font-medium">{p.name}</span>
                {g.branch && <span className="rounded-md bg-hover px-1.5 py-px font-mono text-[10.5px] text-muted">{g.branch}</span>}
                <span className="text-[11.5px] text-subtle">
                  {g.checking ? <Loader2 size={12} className="inline animate-spin" />
                    : g.ok === false ? "" : g.behind ? t("conn_behind", { n: g.behind })
                      : g.ok ? t("conn_up_to_date") : ""}
                  {g.ahead ? " · " + t("conn_ahead", { n: g.ahead }) : ""}
                  {g.dirty ? " · " + t("conn_dirty", { n: g.dirty }) : ""}
                </span>
                <div className="ms-auto flex gap-1.5">
                  {g.behind > 0 && (
                    <Button variant="primary" className="!px-2.5 !py-1" disabled={busy === p.id} onClick={() => pull(p, false)}>
                      {busy === p.id ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}{t("conn_pull")}
                    </Button>
                  )}
                  {g.behind > 0 && g.dirty > 0 && (
                    <Button className="!px-2.5 !py-1" disabled={busy === p.id} onClick={() => pull(p, true)}>{t("conn_pull_keep")}</Button>
                  )}
                  <Button variant="ghost" className="!px-2 !py-1" title={t("conn_check")} onClick={() => check(p)}><RefreshCw size={13} /></Button>
                </div>
              </div>
              {g.remote_last && <div className="truncate text-[11px] text-subtle">{g.remote_last}</div>}
              <Err>{g.error}</Err>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------- Google
function GoogleCard({ s, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [cid, setCid] = useState("");
  const [sec, setSec] = useState("");
  const [svc, setSvc] = useState(s.services);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [guide, setGuide] = useState(!s.client_set);
  const [leaving, off] = useDisconnect("google", "Google", reload);
  const poll = useRef(null);
  useEffect(() => () => poll.current?.(), []);
  useEffect(() => setSvc(s.services), [s.services.join()]); // changed elsewhere (another window, the sign-in itself)
  // Which APIs are really still off (asked from Google, not assumed): the warning shows only for those.
  const [apis, setApis] = useState(null);
  const checkApis = (force = false) => api.get(`/api/connections/google/apis${force ? "?force=true" : ""}`).then((r) => { setApis(r); if (r.expired) reload(); }).catch(() => setApis(null));
  useEffect(() => { if (s.connected && !s.expired) checkApis(); else setApis(null); }, [s.connected, s.expired, s.at]);
  // Google sends the sign-in back to this computer's loopback address (desktop client): never the tunnel
  const redirect = `http://127.0.0.1:${location.port || 8300}/api/connections/google/callback`;
  const saveClient = async () => {
    setErr("");
    try { await api.put("/api/connections/google/client", { client_id: cid, client_secret: sec }); setCid(""); setSec(""); await reload(); st.notify(t("saved"), "ok"); }
    catch (e) { setErr(e.message); }
  };
  // The Google tab is opened in the click and followed: done, refused on Google's page, the tab closed (or the user is
  // back in the app with nothing finished) or Cancel - the button is free again at once, never locked for minutes.
  const connect = async () => {
    setErr(""); setBusy(true);
    const w = openAuthTab("about:blank", t("mcpx_signin_opening"));
    try {
      const { url } = await api.post("/api/connections/google", { services: svc });
      const tab = sendAuthTab(w, url);
      poll.current?.();
      poll.current = followAuth({
        win: tab,
        check: async () => {
          const r = await api.get("/api/connections").catch(() => null);
          const l = r?.google?.login;
          return l?.state === "done" || (r?.google?.connected && r.google.at !== s.at) ? "done" : l?.state === "error" ? "error" : null;
        },
        onEnd: async (r) => {
          poll.current = null; setBusy(false);
          const c = await api.get("/api/connections").catch(() => null);
          reload();
          if (r === "error") setErr(c?.google?.login?.error || "Google");
          else if (r === "done") st.notify(t("conn_connected", { name: "Google" }), "ok");
        },
      });
    } catch (e) { try { w?.close(); } catch { /* */ } setErr(e.message); setBusy(false); }
  };
  const cancel = async () => {
    poll.current?.(); poll.current = null; setBusy(false);
    await api.del("/api/connections/google/login").catch(() => {}); reload();
  };
  // Taking a service out needs no sign-in: it is gone at once. Adding one asks Google for its permission.
  const added = svc.filter((x) => !s.services.includes(x)), removed = s.services.filter((x) => !svc.includes(x));
  const changed = added.length + removed.length > 0;
  const apply = async () => {
    setErr(""); setBusy(true);
    try { await api.put("/api/connections/google/services", { services: svc }); await reload(); st.notify(t("saved"), "ok"); }
    catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const direct = s.connected && !s.expired && changed && !added.length;
  const primary = !s.connected || s.expired || changed;
  const go = (
    <Button variant={primary ? "primary" : "default"} onClick={direct ? apply : connect} disabled={busy || !svc.length}>
      {busy ? <Loader2 size={14} className="animate-spin" /> : direct ? <Check size={14} /> : <LogIn size={14} />}
      {t(direct ? "conn_google_apply" : !s.connected ? "conn_connect" : changed && !s.expired ? "conn_google_add" : "conn_reconnect")}
    </Button>
  );
  return (
    <Box id="google" icon={Mail} title="Google Workspace" desc={t("conn_google_desc")}
      status={s.expired ? <Badge tone="warn">{t("conn_ended")}</Badge> : s.connected ? <Badge tone="ok">{t("conn_connected_short")}</Badge> : <Badge>{t("conn_not_connected")}</Badge>}
      action={<>{s.connected && <DisconnectButton busy={leaving} onClick={off} />}{s.client_set && !s.connected && go}</>}>
      {s.connected && <div className="truncate text-[12.5px] font-medium">{s.email || "Google"}</div>}
      <div>
        <div className="mb-1.5 text-[12px] font-medium text-muted">{t("conn_google_services")}</div>
        <div className="flex flex-wrap gap-1.5">
          {s.all_services.map((x) => {
            const on = svc.includes(x.id);
            return (
              <button key={x.id} aria-pressed={on} disabled={busy} onClick={() => setSvc(on ? svc.filter((y) => y !== x.id) : [...svc, x.id])}
                title={x.restricted ? t("conn_google_restricted_tip") : undefined}
                className={`flex items-center gap-1 rounded-lg border px-2 py-1 text-[11.5px] transition disabled:opacity-60 ${on ? "border-accent/50 bg-accent/10 text-fg" : "border-line text-muted hover:bg-hover"}`}>
                {on && <Check size={11} />}{x.name}{x.restricted && <Lock size={10} className="text-warn" aria-label={t("conn_google_restricted_tip")} />}
              </button>
            );
          })}
        </div>
      </div>
      {s.all_services.some((x) => x.restricted && (s.connected ? added : svc).includes(x.id)) && (
        <p className="flex items-start gap-1.5 text-[11.5px] leading-snug text-muted">
          <Lock size={12} className="mt-0.5 shrink-0 text-warn" />{t("conn_google_restricted_note")}</p>
      )}
      {s.client_set && (s.connected || (busy && !direct)) && (
        <div className="flex flex-wrap items-center gap-2">
          {s.connected && go}
          {busy && !direct && <><span className="text-[11.5px] text-subtle">{t("conn_browser_waiting")}</span>
            <Button className="!px-2.5 !py-1" onClick={cancel}><X size={13} />{t("cancel")}</Button></>}
          {!busy && changed && s.connected && <Button variant="ghost" className="!px-2.5 !py-1" onClick={() => setSvc(s.services)}>{t("cancel")}</Button>}
        </div>
      )}
      {s.connected && !s.expired && apis?.disabled?.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-warn/30 bg-warn/5 px-3 py-2 text-[12px] text-muted">
          <AlertTriangle size={13} className="shrink-0 text-warn" />
          <span className="min-w-0 flex-1">
            {t("conn_google_apis_off", { names: apis.disabled.map((id) => s.all_services.find((x) => x.id === id)?.name || id).join(", ") })}
          </span>
          {apis.enable_url && <Button className="!px-2.5 !py-1" onClick={() => openUrl(apis.enable_url)}><ExternalLink size={13} />{t("conn_google_apis_btn")}</Button>}
          <Button className="!px-2.5 !py-1" onClick={() => checkApis(true)}><RefreshCw size={13} />{t("conn_check_again")}</Button>
        </div>
      )}
      {s.connected && !s.expired && s.mcp_blocked && apis && !apis.disabled?.length && (
        <p className="flex items-center gap-1.5 text-[12px] text-ok"><CheckCircle2 size={13} className="shrink-0" />{t("conn_google_ready")}</p>
      )}
      {s.connected && !s.expired && !s.mcp_blocked && <ToolsLine kind="google" tools={s.tools} reload={reload} onReconnect={connect} />}
      <Err>{err}</Err>
      {/* The app's own Google client is built in: one button, no Cloud project, no keys to paste */}
      {!s.builtin && <div className="rounded-xl border border-line">
        <button onClick={() => setGuide(!guide)} aria-expanded={guide} className="flex w-full items-center gap-2 px-3 py-2.5 text-start text-[12.5px] font-medium">
          <KeyRound size={13} className="text-accent" />{t(s.client_set ? "conn_google_client_change" : "conn_google_setup")}
          {s.client_set && <span className="truncate font-mono text-[10.5px] font-normal text-subtle">{s.client_id}</span>}
          <ChevronDown size={14} className={`ms-auto shrink-0 text-subtle transition ${guide ? "rotate-180" : ""}`} />
        </button>
        {guide && (
          <div className="space-y-2 border-t border-line p-3 text-[12px] leading-relaxed">
            <ol className="list-decimal space-y-1 ps-5 text-muted">
              <li>{t("conn_google_step1")} <a className="text-accent hover:underline" href="https://console.cloud.google.com/projectcreate" target="_blank" rel="noreferrer">console.cloud.google.com</a></li>
              <li>{t("conn_google_step2")}</li>
              <li>{t("conn_google_step3")} <a className="text-accent hover:underline" href="https://console.cloud.google.com/auth/clients" target="_blank" rel="noreferrer">Google Auth Platform › Clients</a></li>
              <li>{t("conn_google_step4")} <CopyCode text={redirect} /></li>
              <li>{t("conn_google_step_testers")} <a className="text-accent hover:underline" href="https://console.cloud.google.com/auth/audience" target="_blank" rel="noreferrer">Google Auth Platform › Audience</a></li>
              <li>{t("conn_google_step5")}</li>
            </ol>
            <p className="text-[11.5px] text-warn">{t("conn_google_preview")} <a className="underline" href="https://developers.google.com/workspace/guides/configure-mcp-servers" target="_blank" rel="noreferrer">{t("conn_guide")}</a></p>
            <div className="grid gap-2 @lg:grid-cols-2">
              <input className={`${inputCls} font-mono`} placeholder="…apps.googleusercontent.com" value={cid} onChange={(e) => setCid(e.target.value)} />
              <input type="password" autoComplete="off" className={`${inputCls} font-mono`} placeholder="GOCSPX-…" value={sec} onChange={(e) => setSec(e.target.value)} />
            </div>
            <Button onClick={saveClient} disabled={!cid.trim() || !sec.trim()}><KeyRound size={14} />{t("save")}</Button>
          </div>
        )}
      </div>}
    </Box>
  );
}

// ---------------------------------------------------------------------------------------------------------- Microsoft
function MicrosoftCard({ s, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [org, setOrg] = useState(s.org);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [leaving, off] = useDisconnect("microsoft", "Microsoft 365", reload);
  // The sign-in lives in the app, not in this page: another window, or the page opened again, shows the same code
  const login = s.login?.state === "waiting" ? s.login : null;
  const was = useRef(null);
  useEffect(() => {
    if (was.current === "waiting" && s.login?.state === "done") st.notify(t("conn_connected", { name: "Microsoft 365" }), "ok");
    was.current = s.login?.state;
  }, [s.login?.state]);
  const cancel = async () => {
    setBusy(false);
    await api.del("/api/connections/microsoft/login").catch(() => {});
    await reload();
  };
  useEffect(() => {
    if (!login) return undefined;
    const h = setInterval(() => {
      if (login.expires && Date.now() / 1000 > login.expires) { cancel(); setErr(t("conn_ms_expired")); } else reload();
    }, 3000);
    return () => clearInterval(h);
  }, [login?.code]);
  const connect = async () => {
    setErr(""); setBusy(true);
    try {
      const r = await api.post("/api/connections/microsoft", { org });
      if (r.login?.state === "waiting") openUrl(r.login.url);
      await reload();
    } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  return (
    <Box id="microsoft" icon={Server} title="Microsoft 365" desc={t("conn_ms_desc")}
      status={s.connected && s.tools?.state === "signin" ? <Badge tone="warn">{t("conn_ended")}</Badge> : s.connected ? <Badge tone="ok">{t("conn_connected_short")}</Badge> : <Badge>{t("conn_not_connected")}</Badge>}
      action={s.connected ? <DisconnectButton busy={leaving} onClick={off} /> : !login && (
        <>
          {busy && <Button variant="ghost" onClick={cancel}>{t("cancel")}</Button>}
          <Button variant="primary" onClick={connect} disabled={busy || !s.node}>{busy ? <Loader2 size={14} className="animate-spin" /> : <LogIn size={14} />}{t("conn_connect")}</Button>
        </>
      )}>
      {!s.connected ? (
        <>
          {!login && (
            <div className="flex items-center justify-between gap-3">
              <div className="min-w-0"><div className="text-[12.5px] font-medium">{t("conn_ms_org")}</div><div className="text-[11px] text-subtle">{t("conn_ms_org_desc")}</div></div>
              <Toggle checked={org} disabled={busy} label={t("conn_ms_org")} onChange={setOrg} />
            </div>
          )}
          {!login && busy && <p className="text-[12px] text-muted">{t("conn_ms_preparing")}</p>}
          {!s.node && <p className="text-[11.5px] text-warn">{t("conn_node_missing")}</p>}
        </>
      ) : (
        <>
          <div className="text-[12.5px] font-medium">{t(s.org ? "conn_ms_work" : "conn_ms_personal")}</div>
          {!login && !busy && <ToolsLine kind="microsoft" tools={s.tools} reload={reload} onReconnect={connect} />}
          {busy && <div className="flex items-center gap-1.5 text-[11.5px] text-subtle"><Loader2 size={12} className="animate-spin" />{t("conn_ms_preparing")}</div>}
        </>
      )}
      {login && (
        <div className="space-y-2 rounded-xl border border-accent/40 bg-accent/5 p-3">
          <div className="text-[12.5px]">{t("conn_ms_code")}</div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-lg bg-elev px-3 py-1.5 font-mono text-lg font-semibold tracking-widest">{login.code}</span>
            <Button className="!px-2.5 !py-1" onClick={() => copyNote(login.code)}><Copy size={13} />{t("copy")}</Button>
            <Button className="!px-2.5 !py-1" onClick={() => openUrl(login.url)}><ExternalLink size={13} />{t("conn_ms_open")}</Button>
            <Button className="!px-2.5 !py-1" onClick={cancel}><X size={13} />{t("cancel")}</Button>
          </div>
          <div className="flex items-center gap-1.5 text-[11px] text-subtle"><Loader2 size={12} className="animate-spin" />{t("conn_browser_waiting")}</div>
        </div>
      )}
      <Err>{err || (!busy && s.login?.state === "error" ? s.login.error : "")}</Err>
    </Box>
  );
}

export function CopyCode({ text }) {
  const t = useT();
  const [ok, setOk] = useState(false);
  return (
    <span className="flex min-w-0 items-center gap-1">
      <code className="min-w-0 break-all rounded bg-hover px-1 font-mono text-[11px]">{text}</code>
      <button title={t("copy")} aria-label={t("copy")} className="shrink-0 rounded p-1 text-subtle hover:bg-hover"
        onClick={async () => {
          if (await copyText(text)) { setOk(true); setTimeout(() => setOk(false), 1200); }
          else useStore.getState().notify(t("copy_failed"), "warn");
        }}>
        {ok ? <Check size={12} className="text-ok" /> : <Copy size={12} />}
      </button>
    </span>
  );
}

export default function ConnectionsPane() {
  const t = useT();
  const [s, setS] = useState(null);
  const [failed, setFailed] = useState(false);
  const reload = () => api.get("/api/connections").then((r) => { setS(r); setFailed(false); }).catch(() => setFailed(true));
  // a server switched in Settings > MCP, a connection made in another window, a sign-in that ended: shown here too
  const tick = useStore((x) => x.mcpTick || 0) + useListTick("social");
  useEffect(() => { reload(); }, [tick]);
  useEffect(() => { api.post("/api/mcp-check").catch(() => {}); }, []); // servers that no longer answer; changes come as a tick
  // tools still starting come as a tick when they are ready; this is only for a socket that is down
  const starting = !!s && ["github", "google", "microsoft"].some((k) => s[k].connected && s[k].tools?.state === "starting");
  useEffect(() => { if (!starting) return undefined; const h = setInterval(reload, 4000); return () => clearInterval(h); }, [starting]);
  const focus = useStore((x) => x.connFocus); // "Manage" of Settings > MCP opens the page at that account
  useEffect(() => {
    if (!s || !focus) return;
    document.getElementById(`conn-${focus}`)?.scrollIntoView({ block: "start" });
    useStore.setState({ connFocus: null });
  }, [!!s, focus]);
  if (!s) return failed
    ? <Button onClick={reload}><RefreshCw size={14} />{t("conn_repo_retry")}</Button>
    : <div className="flex items-center gap-2 text-xs text-muted"><Loader2 size={13} className="animate-spin" />{t("loading")}</div>;
  return (
    <Page>
      <p className="text-[12.5px] leading-relaxed text-muted">{t("conn_intro")}</p>
      <GitHubCard s={s.github} reload={reload} />
      <GoogleCard s={s.google} reload={reload} />
      <MicrosoftCard s={s.microsoft} reload={reload} />
      {s.social && <SocialAccounts list={s.social} reload={reload} />}
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 px-1 text-[12px] text-muted">
        <span>{t("conn_more")}</span>
        <button onClick={() => useStore.setState({ settingsTab: "mcp", mcpView: "store" })} className="inline-flex items-center gap-1 text-accent hover:underline"><Plug size={12} />{t("conn_more_btn")}</button>
      </div>
    </Page>
  );
}
