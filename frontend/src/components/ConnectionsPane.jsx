import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle, Check, CheckCircle2, ChevronDown, Copy, Download, ExternalLink, FolderGit2, GitBranch, KeyRound,
  Globe, Loader2, Lock, LogIn, LogOut, Mail, RefreshCw, Search, Server, Trash2, X,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { followAuth, openAuthTab, sendAuthTab } from "../lib/authTab";
import { Button, Toggle, inputCls } from "./ui";

// Settings > Connections: one click connects GitHub, Google and Microsoft 365. Each connection sets up its MCP
// server(s) by itself; GitHub also imports repositories as projects and keeps them up to date.

const Box = ({ icon: Icon, title, desc, status, children }) => (
  <section className="rounded-2xl border border-line bg-elev">
    <div className="flex flex-wrap items-start gap-3 border-b border-line px-4 py-3.5 @md:px-5">
      <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-xl bg-hover"><Icon size={16} /></span>
      <div className="min-w-0 flex-1">
        <h3 className="text-[14px] font-semibold">{title}</h3>
        <p className="mt-0.5 text-xs leading-snug text-muted">{desc}</p>
      </div>
      {status}
    </div>
    <div className="space-y-3 px-4 py-3.5 @md:px-5">{children}</div>
  </section>
);

const Badge = ({ ok, children }) => (
  <span className={`flex shrink-0 items-center gap-1 rounded-lg px-2 py-1 text-[11.5px] ${ok ? "bg-ok/10 text-ok" : "bg-hover text-muted"}`}>
    {ok ? <CheckCircle2 size={12} /> : null}{children}
  </span>
);

const Err = ({ children }) => children ? (
  <div className="flex items-start gap-1.5 rounded-lg bg-danger/10 px-2.5 py-1.5 text-[12px] text-danger">
    <AlertTriangle size={13} className="mt-0.5 shrink-0" /><span className="min-w-0 break-words">{children}</span>
  </div>
) : null;

const openUrl = (u) => window.open(u, "_blank", "noopener");

// ---------------------------------------------------------------------------------------------------------- GitHub
export function GitHubCard({ s, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [manual, setManual] = useState(false);
  const [token, setToken] = useState("");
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
  const off = async () => {
    if (!(await st.confirm({ title: t("conn_disconnect"), message: t("conn_disconnect_q", { name: "GitHub" }), confirmLabel: t("conn_disconnect"), danger: true }))) return;
    await api.del("/api/connections/github"); reload();
  };
  return (
    <Box icon={GitBranch} title="GitHub" desc={t("conn_github_desc")}
      status={s.connected ? <Badge ok>{s.login}</Badge> : <Badge>{t("conn_not_connected")}</Badge>}>
      {!s.connected ? (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="primary" onClick={() => connect()} disabled={busy}>
              {busy ? <Loader2 size={14} className="animate-spin" /> : <LogIn size={14} />}{t("conn_github_connect")}
            </Button>
            <span className="text-[11.5px] text-subtle">{busy ? t("conn_github_waiting") : t("conn_github_how")}</span>
          </div>
          <Err>{err}</Err>
          {(manual || !s.git) && (
            <div className="space-y-2 rounded-xl border border-line p-3">
              <div className="text-[12.5px] font-medium">{t("conn_github_manual")}</div>
              <p className="text-[11.5px] text-muted">{t("conn_github_manual_desc")}</p>
              <div className="flex flex-wrap gap-2">
                <input type="password" className={`${inputCls} min-w-0 flex-1 font-mono`} placeholder="ghp_… / github_pat_…"
                  value={token} onChange={(e) => setToken(e.target.value)} />
                <Button onClick={() => connect(token)} disabled={!token.trim() || busy}><KeyRound size={14} />{t("conn_save_connect")}</Button>
                <Button variant="ghost" onClick={() => openUrl(s.token_page)}><ExternalLink size={14} />{t("conn_github_token_page")}</Button>
              </div>
            </div>
          )}
          {!s.git && <p className="text-[11.5px] text-warn">{t("conn_git_missing")}</p>}
        </>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-2 text-[12.5px]">
            {s.avatar && <img src={s.avatar} alt="" className="h-6 w-6 rounded-full" />}
            <span className="font-medium">{s.name || s.login}</span>
            <span className="text-subtle">@{s.login}</span>
            <span className="rounded-md bg-hover px-1.5 py-px text-[10.5px] text-muted">{t(`conn_method_${s.method}`)}</span>
            <span className="flex items-center gap-1 rounded-md bg-hover px-1.5 py-px text-[10.5px] text-muted"><Server size={11} />MCP: github</span>
            <Button variant="danger" className="ms-auto !px-2.5 !py-1" onClick={off}><LogOut size={13} />{t("conn_disconnect")}</Button>
          </div>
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
                          <Badge ok>{t("conn_repo_done")}</Badge>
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
                          <span className="font-medium text-muted">{j.pct || 0}%</span>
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
export function GoogleCard({ s, reload, cb }) {
  const t = useT();
  const st = useStore.getState();
  const [cid, setCid] = useState("");
  const [sec, setSec] = useState("");
  const [svc, setSvc] = useState(s.services);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [guide, setGuide] = useState(!s.client_set);
  const poll = useRef(null);
  useEffect(() => () => poll.current?.(), []);
  // Which APIs are really still off (asked from Google, not assumed): the warning shows only for those.
  const [apis, setApis] = useState(null);
  const checkApis = (force = false) => api.get(`/api/connections/google/apis${force ? "?force=true" : ""}`).then(setApis).catch(() => setApis(null));
  useEffect(() => { if (s.connected) checkApis(); else setApis(null); }, [s.connected, s.at]);
  // Google sends the sign-in back to this computer's loopback address (desktop client): never the tunnel
  const redirect = `http://127.0.0.1:${location.port || 8300}/api/connections/google/callback`;
  const viaTunnel = false;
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
  const off = async () => {
    if (!(await st.confirm({ title: t("conn_disconnect"), message: t("conn_disconnect_q", { name: "Google" }), confirmLabel: t("conn_disconnect"), danger: true }))) return;
    const r = await api.del("/api/connections/google");
    // the tokens are gone here either way; when Google could not be reached the access is still listed there
    if (r?.google_revoked === false) st.notify(t("conn_google_revoke_failed"), "error");
    reload();
  };
  return (
    <Box icon={Mail} title="Google Workspace" desc={t("conn_google_desc")}
      status={s.connected ? <Badge ok>{s.email || t("conn_connected_short")}</Badge> : <Badge>{t("conn_not_connected")}</Badge>}>
      <div className="flex flex-wrap gap-1.5">
        {s.all_services.map((x) => {
          const on = svc.includes(x.id);
          return (
            <button key={x.id} onClick={() => setSvc(on ? svc.filter((y) => y !== x.id) : [...svc, x.id])}
              title={x.restricted ? t("conn_google_restricted_tip") : undefined}
              className={`flex items-center gap-1 rounded-lg border px-2 py-1 text-[11.5px] transition ${on ? "border-accent/50 bg-accent/10 text-fg" : "border-line text-muted hover:bg-hover"}`}>
              {on && <Check size={11} />}{x.name}{x.restricted && <Lock size={10} className="text-warn" aria-label={t("conn_google_restricted_tip")} />}
            </button>
          );
        })}
      </div>
      {s.all_services.some((x) => x.restricted && svc.includes(x.id)) && (
        <p className="flex items-start gap-1.5 text-[11.5px] leading-snug text-muted">
          <Lock size={12} className="mt-0.5 shrink-0 text-warn" />{t("conn_google_restricted_note")}</p>
      )}
      {s.client_set ? (
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="primary" onClick={connect} disabled={busy || !svc.length}>
            {busy ? <Loader2 size={14} className="animate-spin" /> : <LogIn size={14} />}{t(s.connected ? "conn_google_reconnect" : "conn_google_connect")}
          </Button>
          {busy && <span className="text-[11.5px] text-subtle">{t("conn_browser_waiting")}</span>}
          {busy && <Button className="!px-2.5 !py-1" onClick={cancel}><X size={13} />{t("cancel")}</Button>}
          {!s.builtin && <span className="font-mono text-[10.5px] text-subtle">{s.client_id}</span>}
          {s.connected && <Button variant="danger" className="ms-auto !px-2.5 !py-1" onClick={off}><LogOut size={13} />{t("conn_disconnect")}</Button>}
        </div>
      ) : null}
      {s.connected && apis?.disabled?.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-warn/30 bg-warn/5 px-3 py-2 text-[12px] text-muted">
          <AlertTriangle size={13} className="shrink-0 text-warn" />
          <span className="min-w-0 flex-1">
            {t("conn_google_apis_off", { names: apis.disabled.map((id) => s.all_services.find((x) => x.id === id)?.name || id).join(", ") })}
          </span>
          {apis.enable_url && <Button className="!px-2.5 !py-1" onClick={() => openUrl(apis.enable_url)}><ExternalLink size={13} />{t("conn_google_apis_btn")}</Button>}
          <Button className="!px-2.5 !py-1" onClick={() => checkApis(true)}><RefreshCw size={13} />{t("conn_check_again")}</Button>
        </div>
      )}
      {s.connected && apis && !apis.disabled?.length && (
        <p className="flex items-center gap-1.5 text-[11.5px] text-ok"><CheckCircle2 size={13} />{t("conn_google_ready")}</p>
      )}
      <Err>{err}</Err>
      {/* The app's own Google client is built in: one button, no Cloud project, no keys to paste */}
      {!s.builtin && <div className="rounded-xl border border-line">
        <button onClick={() => setGuide(!guide)} className="flex w-full items-center gap-2 px-3 py-2.5 text-start text-[12.5px] font-medium">
          <KeyRound size={13} className="text-accent" />{t(s.client_set ? "conn_google_client_change" : "conn_google_setup")}
          <ChevronDown size={14} className={`ms-auto text-subtle transition ${guide ? "rotate-180" : ""}`} />
        </button>
        {guide && (
          <div className="space-y-2 border-t border-line p-3 text-[12px] leading-relaxed">
            <ol className="list-decimal space-y-1 ps-5 text-muted">
              <li>{t("conn_google_step1")} <a className="text-accent hover:underline" href="https://console.cloud.google.com/projectcreate" target="_blank" rel="noreferrer">console.cloud.google.com</a></li>
              <li>{t("conn_google_step2")}</li>
              <li>{t("conn_google_step3")} <a className="text-accent hover:underline" href="https://console.cloud.google.com/auth/clients" target="_blank" rel="noreferrer">Google Auth Platform › Clients</a></li>
              <li>{t(viaTunnel ? "conn_google_step4_tunnel" : "conn_google_step4")} <CopyCode text={redirect} />
                {viaTunnel && <span className="block text-[11px] text-warn">{t("conn_google_tunnel_note")}</span>}</li>
              <li>{t("conn_google_step_testers")} <a className="text-accent hover:underline" href="https://console.cloud.google.com/auth/audience" target="_blank" rel="noreferrer">Google Auth Platform › Audience</a></li>
              <li>{t("conn_google_step5")}</li>
            </ol>
            <p className="text-[11.5px] text-warn">{t("conn_google_preview")} <a className="underline" href="https://developers.google.com/workspace/guides/configure-mcp-servers" target="_blank" rel="noreferrer">{t("conn_guide")}</a></p>
            <div className="grid gap-2 @lg:grid-cols-2">
              <input className={`${inputCls} font-mono`} placeholder="…apps.googleusercontent.com" value={cid} onChange={(e) => setCid(e.target.value)} />
              <input type="password" className={`${inputCls} font-mono`} placeholder="GOCSPX-…" value={sec} onChange={(e) => setSec(e.target.value)} />
            </div>
            <Button onClick={saveClient} disabled={!cid.trim() || !sec.trim()}><KeyRound size={14} />{t("save")}</Button>
          </div>
        )}
      </div>}
    </Box>
  );
}

// ---------------------------------------------------------------------------------------------------------- Microsoft
export function MicrosoftCard({ s, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [org, setOrg] = useState(s.org);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [login, setLogin] = useState(s.login?.state === "waiting" ? s.login : null);
  const poll = useRef(null);
  useEffect(() => () => clearInterval(poll.current), []);
  const watch = () => {
    clearInterval(poll.current);
    poll.current = setInterval(async () => {
      const r = await api.get("/api/connections").catch(() => null);
      const l = r?.microsoft?.login;
      if (l?.state === "waiting" && l.expires && Date.now() / 1000 > l.expires) { cancel(); setErr(t("conn_ms_expired")); return; }
      if ((r && !l) || l?.state === "done" || l?.state === "error" || l?.state === "idle") {
        clearInterval(poll.current); setLogin(null);
        if (l?.state === "error") setErr(l.error);
        else if (l?.state === "done") st.notify(t("conn_connected", { name: "Microsoft 365" }), "ok");
        reload();
      }
    }, 3000);
  };
  useEffect(() => { if (login) watch(); }, []);
  const connect = async () => {
    setErr(""); setBusy(true);
    try {
      const r = await api.post("/api/connections/microsoft", { org });
      if (r.login?.state === "waiting") { setLogin(r.login); openUrl(r.login.url); watch(); }
      else if (r.login?.state === "error") setErr(r.login.error);
      else reload();
    } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const cancel = async () => {
    clearInterval(poll.current); setLogin(null); setBusy(false);
    await api.del("/api/connections/microsoft/login").catch(() => {}); reload();
  };
  const off = async () => {
    if (!(await st.confirm({ title: t("conn_disconnect"), message: t("conn_disconnect_q", { name: "Microsoft 365" }), confirmLabel: t("conn_disconnect"), danger: true }))) return;
    await api.del("/api/connections/microsoft"); reload();
  };
  return (
    <Box icon={Server} title="Microsoft 365" desc={t("conn_ms_desc")}
      status={s.connected ? <Badge ok>{t(s.org ? "conn_ms_work" : "conn_ms_personal")}</Badge> : <Badge>{t("conn_not_connected")}</Badge>}>
      {!s.connected ? (
        <>
          <div className="flex items-center justify-between gap-3">
            <div className="min-w-0"><div className="text-[12.5px] font-medium">{t("conn_ms_org")}</div><div className="text-[11px] text-subtle">{t("conn_ms_org_desc")}</div></div>
            <Toggle checked={org} onChange={setOrg} />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="primary" onClick={connect} disabled={busy || !!login || !s.node}>
              {busy ? <Loader2 size={14} className="animate-spin" /> : <LogIn size={14} />}{t("conn_ms_connect")}
            </Button>
            {busy && <span className="text-[11.5px] text-subtle">{t("conn_ms_preparing")}</span>}
          </div>
          {!s.node && <p className="text-[11.5px] text-warn">{t("conn_node_missing")}</p>}
          {login && (
            <div className="space-y-2 rounded-xl border border-accent/40 bg-accent/5 p-3">
              <div className="text-[12.5px]">{t("conn_ms_code")}</div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-lg bg-elev px-3 py-1.5 font-mono text-lg font-semibold tracking-widest">{login.code}</span>
                <Button className="!px-2.5 !py-1" onClick={() => navigator.clipboard?.writeText(login.code)}><Copy size={13} />{t("copy")}</Button>
                <Button className="!px-2.5 !py-1" onClick={() => openUrl(login.url)}><ExternalLink size={13} />{t("conn_ms_open")}</Button>
                <Button className="!px-2.5 !py-1" onClick={cancel}><X size={13} />{t("cancel")}</Button>
              </div>
              <div className="flex items-center gap-1.5 text-[11px] text-subtle"><Loader2 size={12} className="animate-spin" />{t("conn_browser_waiting")}</div>
            </div>
          )}
        </>
      ) : (
        <div className="flex flex-wrap items-center gap-2 text-[12px] text-muted">
          <span className="flex items-center gap-1 rounded-md bg-hover px-1.5 py-px text-[10.5px]"><Server size={11} />MCP: microsoft-365</span>
          <span>{t("conn_ms_tools")}</span>
          <Button variant="danger" className="ms-auto !px-2.5 !py-1" onClick={off}><LogOut size={13} />{t("conn_disconnect")}</Button>
        </div>
      )}
      <Err>{err}</Err>
    </Box>
  );
}

// ------------------------------------------------------------------------------------------------- Callback addresses
// Every sign-in callback of the app in one place. With remote control's tunnel on, its https address is suggested
// (and used): OAuth providers want https, and a phone can reach it. "Local" keeps the 127.0.0.1 address.
function CopyCode({ text }) {
  const t = useT();
  const [ok, setOk] = useState(false);
  return (
    <span className="flex min-w-0 items-center gap-1">
      <code className="min-w-0 break-all rounded bg-hover px-1 font-mono text-[11px]">{text}</code>
      <button title={t("copy")} aria-label={t("copy")} className="shrink-0 rounded p-1 text-subtle hover:bg-hover"
        onClick={() => { navigator.clipboard?.writeText(text); setOk(true); setTimeout(() => setOk(false), 1200); }}>
        {ok ? <Check size={12} className="text-ok" /> : <Copy size={12} />}
      </button>
    </span>
  );
}

function CallbackBox({ cb, setCb }) {
  const t = useT();
  if (!cb) return null;
  const choose = async (choice) => setCb(await api.put("/api/connections/callbacks", { choice }));
  const usingTunnel = !!cb.tunnel && cb.choice !== "local";
  return (
    <section className="rounded-2xl border border-line bg-elev px-4 py-3.5 @md:px-5">
      <div className="flex flex-wrap items-center gap-2">
        <Globe size={15} className={cb.tunnel ? "text-ok" : "text-subtle"} />
        <h3 className="text-[13.5px] font-semibold">{t("conn_cb_title")}</h3>
        {cb.tunnel && (
          <div className="ms-auto flex overflow-hidden rounded-lg border border-line text-[11.5px]">
            {[["auto", "conn_cb_tunnel"], ["local", "conn_cb_local"]].map(([k, l]) => (
              <button key={k} onClick={() => choose(k)}
                className={`px-2.5 py-1 ${(k === "auto") === usingTunnel ? "bg-accent/10 font-medium text-fg" : "text-muted hover:bg-hover"}`}>{t(l)}</button>
            ))}
          </div>
        )}
      </div>
      <p className="mt-1 text-[11.5px] leading-snug text-muted">
        {cb.tunnel ? t(usingTunnel ? "conn_cb_desc_tunnel" : "conn_cb_desc_local_pick") : t("conn_cb_desc_local")}
      </p>
      <div className="mt-2 space-y-1.5">
        {cb.items.map((x) => (
          <div key={x.id} className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11.5px]">
            <span className="w-44 shrink-0 text-subtle">{x.name}</span>
            <CopyCode text={x.url} />
            {usingTunnel && <span className="rounded bg-ok/10 px-1.5 py-px text-[10.5px] text-ok">{t("conn_cb_suggested")}</span>}
          </div>
        ))}
      </div>
    </section>
  );
}

export default function ConnectionsPane() {
  const t = useT();
  const [s, setS] = useState(null);
  const [cb, setCb] = useState(null);
  const reload = () => api.get("/api/connections").then(setS).catch(() => setS(null));
  const loadCb = () => api.get("/api/connections/callbacks").then(setCb).catch(() => setCb(null));
  useEffect(() => { reload(); loadCb(); const h = setInterval(loadCb, 10000); return () => clearInterval(h); }, []);
  if (!s) return <div className="flex items-center gap-2 text-xs text-muted"><Loader2 size={13} className="animate-spin" />{t("loading")}</div>;
  return (
    <div className="space-y-4">
      <p className="text-[12.5px] leading-relaxed text-muted">{t("conn_intro")}</p>
      <CallbackBox cb={cb} setCb={setCb} />
      <GitHubCard s={s.github} reload={reload} />
      <GoogleCard s={s.google} reload={reload} cb={cb} />
      <MicrosoftCard s={s.microsoft} reload={reload} />
      <p className="text-[11.5px] text-subtle">{t("conn_footer")}</p>
    </div>
  );
}
