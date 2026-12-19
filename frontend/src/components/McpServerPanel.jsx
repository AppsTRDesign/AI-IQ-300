import { useEffect, useMemo, useState } from "react";
import {
  Activity, AlertTriangle, Check, CheckCircle2, ChevronDown, Copy, Eye, EyeOff, FolderOpen, KeyRound, Loader2, Lock,
  Plug, RefreshCw, Search, Server, ShieldCheck, Terminal, Trash2, XCircle,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, Toggle, inputCls } from "./ui";
import DuetPanel from "./DuetPanel";

// Settings > MCP > AI IQ 300 MCP: this app as an MCP server for the other AI programs on this computer
// (backend/app/mcp_server.py, mcp_clients.py). Overview (connection, access, folder), Programs (one-click add / remove
// / update in each program's own configuration, or copy it by hand), Tools (grouped, searchable) and Activity.

const MASK = "••••••••••••••••••••";
const GROUP_ORDER = ["files", "commands", "web", "browser", "documents", "media", "system", "agents", "memory", "mcp", "other"];
const TINT = {
  claude_desktop: "#d97757", claude_code: "#c2410c", codex: "#111827", antigravity: "#1a73e8", cursor: "#0f172a", vscode: "#0078d4", vscode_insiders: "#24bfa5",
  windsurf: "#0f766e", gemini: "#4f46e5", generic: "#64748b",
};
const MONO = { claude_desktop: "CD", claude_code: "CC", codex: "CX", antigravity: "AG", cursor: "CU", vscode: "VS", vscode_insiders: "VI", windsurf: "WS", gemini: "GE", generic: "{ }" };

// The clients' own configuration formats (checked against each program, 2026-12-17; Codex measured with `codex mcp list`)
function snippet(id, info, tok) {
  const { url, name } = info;
  const auth = `Bearer ${tok}`;
  const json = (o) => JSON.stringify(o, null, 2);
  switch (id) {
    case "claude_code": return { lang: "shell", code: `claude mcp add --scope user --transport http ${name} ${url} --header "Authorization: ${auth}"` };
    case "antigravity":
    case "claude_desktop": return { lang: "json", code: json({ mcpServers: { [name]: { command: info.python, args: [info.proxy, url], env: { AIIQ_MCP_TOKEN: tok } } } }) };
    case "codex": return { lang: "toml", code: `[mcp_servers.aiiq_300]\nurl = "${url}"\nhttp_headers = { "Authorization" = "${auth}" }\ntool_timeout_sec = 3600` };
    case "cursor": return { lang: "json", code: json({ mcpServers: { [name]: { url, headers: { Authorization: auth } } } }) };
    case "vscode_insiders":
    case "vscode": return { lang: "json", code: json({ servers: { [name]: { type: "http", url, headers: { Authorization: auth } } } }) };
    case "windsurf": return { lang: "json", code: json({ mcpServers: { [name]: { serverUrl: url, headers: { Authorization: auth } } } }) };
    case "gemini": return { lang: "json", code: json({ mcpServers: { [name]: { httpUrl: url, headers: { Authorization: auth } } } }) };
    default: return { lang: "json", code: json({ name, transport: "streamable-http", url, headers: { Authorization: auth } }) };
  }
}

function useCopy() {
  const [done, setDone] = useState("");
  const copy = async (text, key = "x") => {
    try { await navigator.clipboard.writeText(text); setDone(key); setTimeout(() => setDone(""), 1500); } catch { /* clipboard refused */ }
  };
  return [done, copy];
}

function IconBtn({ title, onClick, disabled, children }) {
  return (
    <button type="button" title={title} aria-label={title} onClick={onClick} disabled={disabled}
      className="grid h-7 w-7 shrink-0 place-items-center rounded-lg text-muted transition hover:bg-hover hover:text-fg disabled:opacity-40">{children}</button>
  );
}

function Card({ title, icon: Icon, desc, children, right, pad = true }) {
  return (
    <section className="rounded-2xl border border-line bg-elev">
      {title && (
        <header className="flex items-start gap-3 border-b border-line px-4 py-3 @md:px-5">
          <div className="min-w-0 flex-1">
            <h4 className="flex items-center gap-1.5 text-[13.5px] font-semibold">{Icon && <Icon size={14} className="text-muted" />}{title}</h4>
            {desc && <p className="mt-0.5 text-[12px] leading-snug text-muted">{desc}</p>}
          </div>
          {right}
        </header>
      )}
      <div className={pad ? "px-4 py-4 @md:px-5" : ""}>{children}</div>
    </section>
  );
}

function Stat({ label, children, mono }) {
  return (
    <div className="min-w-0 rounded-xl bg-bg/70 px-3 py-2.5 ring-1 ring-line">
      <div className="text-[11px] text-subtle">{label}</div>
      <div className={`mt-0.5 truncate text-[13px] font-medium ${mono ? "font-mono text-[12.5px]" : ""}`}>{children}</div>
    </div>
  );
}

function CodeBox({ lang, label, code, copyText }) {
  const t = useT();
  const [done, copy] = useCopy();
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-bg">
      <div className="flex items-center justify-between border-b border-line bg-hover/40 px-3 py-1">
        <span className="font-mono text-[11px] text-subtle">{label} · {lang}</span>
        <button onClick={() => copy(copyText)} className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[12px] text-muted hover:bg-hover hover:text-fg">
          {done ? <Check size={13} className="text-ok" /> : <Copy size={13} />}{done ? t("mcps_copied") : t("mcps_copy")}</button>
      </div>
      <pre className="max-h-64 overflow-auto px-3 py-2.5 font-mono text-[12px] leading-relaxed"><code>{code}</code></pre>
    </div>
  );
}

// ---------- Overview ----------
function Overview({ info, save, busy, setBusy, notify }) {
  const t = useT();
  const [show, setShow] = useState(false);
  const [folder, setFolder] = useState(info.root);
  const [test, setTest] = useState(null);
  const [done, copy] = useCopy();
  useEffect(() => { setFolder(info.root); }, [info.root]);

  const renew = async () => {
    if (!window.confirm(t("mcps_renew_confirm"))) return;
    setBusy("token");
    try { await save(null, "token", () => api.post("/api/mcp-server/token")); setTest(null); } finally { setBusy(""); }
  };
  const pick = async () => {
    try { const r = await api.post("/api/fs/pick_folder", { start: folder, title: t("mcps_folder") }); if (r.path) setFolder(r.path); }
    catch (e) { notify(e.message, "error"); }
  };
  // the same requests a client sends: initialize, then tools/list, with the token
  const runTest = async () => {
    setBusy("test"); setTest(null);
    try {
      const call = async (body, sid) => {
        const r = await fetch("/mcp", { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${info.token}`, ...(sid ? { "Mcp-Session-Id": sid } : {}) }, body: JSON.stringify(body) });
        const j = await r.json();
        if (j.error) throw new Error(j.error.message);
        return [j.result, r.headers.get("Mcp-Session-Id") || sid];
      };
      const [init, sid] = await call({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "AI IQ 300 settings", version: "1" } } });
      const [list] = await call({ jsonrpc: "2.0", id: 2, method: "tools/list" }, sid);
      fetch("/mcp", { method: "DELETE", headers: { Authorization: `Bearer ${info.token}`, "Mcp-Session-Id": sid } }).catch(() => {});
      setTest({ ok: true, text: t("mcps_test_ok", { name: init.serverInfo.name, version: init.serverInfo.version, proto: init.protocolVersion, n: list.tools.length }) });
    } catch (e) { setTest({ ok: false, text: t("mcps_test_fail", { msg: e.message }) }); }
    setBusy("");
  };

  return (
    <div className="grid gap-4 @4xl:grid-cols-[1fr_300px]">
      <div className="min-w-0 space-y-4">
        <Card title={t("mcps_connection")} icon={Plug}>
          <div className="space-y-3">
            <div>
              <div className="mb-1 text-[12px] font-medium text-muted">{t("mcps_address")}</div>
              <div className="flex items-center gap-1 rounded-xl border border-line bg-bg ps-3 pe-1 py-1">
                <code className="min-w-0 flex-1 truncate font-mono text-[12.5px]">{info.url}</code>
                <IconBtn title={t("mcps_copy")} onClick={() => copy(info.url, "url")}>{done === "url" ? <Check size={14} className="text-ok" /> : <Copy size={14} />}</IconBtn>
              </div>
            </div>
            {info.local && (
              <div>
                <div className="mb-1 flex items-center gap-1.5 text-[12px] font-medium text-muted"><KeyRound size={13} />{t("mcps_token")}</div>
                <div className="flex items-center gap-1 rounded-xl border border-line bg-bg ps-3 pe-1 py-1">
                  <code className="min-w-0 flex-1 truncate font-mono text-[12.5px]">{info.token ? (show ? info.token : MASK) : "—"}</code>
                  <IconBtn title={show ? t("mcps_hide") : t("mcps_show")} onClick={() => setShow(!show)} disabled={!info.token}>{show ? <EyeOff size={14} /> : <Eye size={14} />}</IconBtn>
                  <IconBtn title={t("mcps_copy")} onClick={() => copy(info.token, "tok")} disabled={!info.token}>{done === "tok" ? <Check size={14} className="text-ok" /> : <Copy size={14} />}</IconBtn>
                  <IconBtn title={t("mcps_renew")} onClick={renew} disabled={busy === "token"}><RefreshCw size={14} className={busy === "token" ? "animate-spin" : ""} /></IconBtn>
                </div>
                <p className="mt-1 text-[11.5px] leading-snug text-subtle">{t("mcps_token_hint")}</p>
              </div>
            )}
            <div className="flex flex-wrap items-center gap-2 border-t border-line pt-3">
              <Button onClick={runTest} disabled={!info.enabled || !info.token || busy === "test"}>
                {busy === "test" ? <Loader2 size={14} className="animate-spin" /> : <Activity size={14} />}{t("mcps_test")}</Button>
              {!info.enabled && <span className="text-[12px] text-muted">{t("mcps_off_note")}</span>}
              {test && <span className={`inline-flex min-w-0 items-center gap-1 text-[12px] ${test.ok ? "text-ok" : "text-danger"}`}>{test.ok ? <CheckCircle2 size={13} className="shrink-0" /> : <XCircle size={13} className="shrink-0" />}<span className="truncate">{test.text}</span></span>}
            </div>
          </div>
        </Card>

        <Card title={t("mcps_access")} icon={ShieldCheck} desc={t("mcps_access_desc")}>
          <div className="grid gap-2 @2xl:grid-cols-3" role="radiogroup">
            {["read", "auto", "full"].map((a) => {
              const sel = info.access === a;
              return (
                <button key={a} role="radio" aria-checked={sel} disabled={!info.local || busy === "access"} onClick={() => save({ access: a }, "access")}
                  className={`rounded-xl border px-3 py-2.5 text-start transition ${!sel ? "border-line hover:bg-hover" : a === "full" ? "border-warn/60 bg-warn/10 ring-1 ring-warn/30" : "border-accent/60 bg-accent-soft ring-1 ring-accent/30"}`}>
                  <div className="flex items-center gap-1.5 text-[13px] font-medium">
                    <span className={`grid h-4 w-4 place-items-center rounded-full border ${sel ? "border-accent bg-accent" : "border-line"}`}>{sel && <span className="h-1.5 w-1.5 rounded-full bg-accent-fg" />}</span>
                    {t(`mcps_access_${a}`)}<span className="ms-auto text-[11px] font-normal text-subtle">{t("mcps_n_short", { n: a === "read" ? info.tools.filter((x) => x.read).length : info.tools.length })}</span>
                  </div>
                  <div className="mt-1 text-[11.5px] leading-snug text-muted">{t(`mcps_access_${a}_desc`)}</div>
                </button>
              );
            })}
          </div>
          <div className="mt-4 border-t border-line pt-3">
            <div className="mb-1 flex items-center gap-1.5 text-[12px] font-medium text-muted"><FolderOpen size={13} />{t("mcps_folder")}</div>
            <div className="flex gap-2">
              <input className={`${inputCls} font-mono text-[12.5px]`} value={folder} disabled={!info.local} onChange={(e) => setFolder(e.target.value)} />
              <Button disabled={!info.local} onClick={pick}><FolderOpen size={14} />{t("mcps_pick")}</Button>
              <Button variant="primary" disabled={!info.local || folder === info.root || busy === "root"} onClick={() => save({ root: folder }, "root")}>{t("mcps_save")}</Button>
            </div>
            <p className="mt-1 text-[11.5px] leading-snug text-subtle">{t("mcps_folder_hint")}</p>
          </div>
        </Card>
      </div>

      <div className="min-w-0 space-y-4">
        <Card title={t("mcps_how")}>
          <ol className="space-y-2.5 text-[12.5px] leading-relaxed text-muted">
            {[1, 2, 3, 4, 5].map((i) => (
              <li key={i} className="flex gap-2.5"><span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-hover text-[11px] font-semibold text-fg/80">{i}</span><span>{t(`mcps_how_${i}`)}</span></li>
            ))}
          </ol>
        </Card>
        <details className="group rounded-2xl border border-line bg-elev">
          <summary className="flex cursor-pointer list-none items-center gap-1.5 px-4 py-3 text-[13px] font-semibold @md:px-5">
            <Terminal size={14} className="text-muted" />{t("mcps_tech")}<ChevronDown size={14} className="ms-auto text-muted transition group-open:rotate-180" /></summary>
          <dl className="space-y-2 border-t border-line px-4 py-3 text-[12px] @md:px-5">
            {[["mcps_t_transport", t("mcps_t_transport_v")], ["mcps_t_protocol", `JSON-RPC 2.0 · MCP ${info.protocols.join(", ")}`],
              ["mcps_t_auth", t("mcps_t_auth_v")], ["mcps_t_net", t("mcps_t_net_v")], ["mcps_t_methods", "initialize · ping · tools/list · tools/call"],
              ["mcps_t_stdio", t("mcps_t_stdio_v")]].map(([k, v]) => (
              <div key={k}><dt className="text-subtle">{t(k)}</dt><dd className="mt-0.5 break-words text-fg/90">{v}</dd></div>
            ))}
          </dl>
        </details>
      </div>
    </div>
  );
}

// ---------- Programs ----------
function Programs({ info, act, busy }) {
  const t = useT();
  const [open, setOpen] = useState("");
  const rows = [...info.clients, { id: "generic", label: t("mcps_c_other"), installed: true, method: "manual" }];
  return (
    <div className="space-y-4">
      <div className="flex gap-2.5 rounded-2xl border border-line bg-elev px-4 py-3 text-[12.5px] leading-relaxed text-muted @md:px-5">
        <ShieldCheck size={16} className="mt-0.5 shrink-0 text-accent" /><span>{t("mcps_c_note")}</span>
      </div>
      <Card pad={false}>
        <ul className="divide-y divide-line">
          {rows.map((c) => {
            const sn = snippet(c.id, info, info.token || "TOKEN");
            const state = c.id === "generic" ? "manual" : c.unreadable ? "unreadable" : c.added ? (c.current ? "added" : "outdated") : c.installed ? "ready" : "missing";
            const pill = {
              added: ["bg-ok/10 text-ok", t("mcps_c_added")], outdated: ["bg-warn/10 text-warn", t("mcps_c_outdated")],
              ready: ["bg-hover text-muted", t("mcps_c_installed")], missing: ["bg-hover text-subtle", t("mcps_c_notfound")],
              unreadable: ["bg-danger/10 text-danger", t("mcps_c_unreadable")], manual: ["bg-hover text-muted", t("mcps_c_manual_only")],
            }[state];
            const isBusy = busy === `c:${c.id}`;
            return (
              <li key={c.id} className="px-4 py-3 @md:px-5">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl font-mono text-[11.5px] font-bold text-white" style={{ background: TINT[c.id] }}>{MONO[c.id]}</span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13.5px] font-medium">{c.label}</span>
                      <span className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${pill[0]}`}>{pill[1]}</span>
                    </div>
                    <div className="mt-0.5 text-[12px] leading-snug text-muted">{t(`mcps_cdesc_${c.id}`)}</div>
                    {c.id !== "generic" && <div className="mt-0.5 truncate font-mono text-[11px] text-subtle" title={c.path}>{c.method === "cli" ? "claude mcp add --scope user" : c.path}</div>}
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {isBusy && <Loader2 size={14} className="animate-spin text-accent" />}
                    {state === "outdated" && <Button variant="primary" className="!py-1 text-xs" disabled={isBusy} onClick={() => act(c, "add")}><RefreshCw size={13} />{t("mcps_c_update")}</Button>}
                    {(state === "ready" || state === "missing") && c.id !== "generic" && <Button variant={state === "ready" ? "primary" : "default"} className="!py-1 text-xs" disabled={isBusy || !info.local} onClick={() => act(c, "add")}><Plug size={13} />{t("mcps_c_add")}</Button>}
                    {(state === "added" || state === "outdated") && <Button className="!py-1 text-xs" disabled={isBusy} onClick={() => act(c, "remove")}><Trash2 size={13} />{t("mcps_c_remove")}</Button>}
                    <button onClick={() => setOpen(open === c.id ? "" : c.id)} aria-expanded={open === c.id}
                      className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[12px] text-muted hover:bg-hover hover:text-fg">
                      {t("mcps_c_manual")}<ChevronDown size={13} className={`transition ${open === c.id ? "rotate-180" : ""}`} /></button>
                  </div>
                </div>
                {state === "unreadable" && <p className="mt-2 ps-12 text-[12px] text-danger">{t("mcps_c_unreadable_hint")}</p>}
                {open === c.id && (
                  <div className="mt-3 space-y-2 ps-12">
                    <p className="text-[12px] text-muted">{t(`mcps_where_${c.id}`)}</p>
                    <CodeBox lang={sn.lang} label={c.label} code={snippet(c.id, info, MASK).code} copyText={sn.code} />
                    <p className="text-[11.5px] text-subtle">{t("mcps_copy_has_token")}</p>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      </Card>
    </div>
  );
}

// ---------- Tools ----------
function Tools({ info }) {
  const t = useT();
  const [q, setQ] = useState("");
  const [kind, setKind] = useState("all");
  const avail = info.access === "read" ? info.tools.filter((x) => x.read) : info.tools;
  const list = avail.filter((x) => (kind === "all" || (kind === "read" ? x.read : !x.read))
    && (!q || `${x.name} ${x.description}`.toLowerCase().includes(q.toLowerCase())));
  const groups = GROUP_ORDER.map((g) => [g, list.filter((x) => x.group === g)]).filter(([, xs]) => xs.length);
  return (
    <Card title={t("mcps_tools", { n: avail.length })} desc={t("mcps_tools_desc")} pad={false}>
      <div className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3 @md:px-5">
        <div className="relative min-w-[200px] flex-1">
          <Search size={14} className="pointer-events-none absolute start-2.5 top-1/2 -translate-y-1/2 text-subtle" />
          <input className={`${inputCls} ps-8`} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("mcps_search")} />
        </div>
        <div className="inline-flex rounded-xl bg-hover p-1">
          {["all", "read", "write"].map((k) => (
            <button key={k} onClick={() => setKind(k)} className={`rounded-lg px-3 py-1 text-[12.5px] transition ${kind === k ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>{t(`mcps_filter_${k}`)}</button>
          ))}
        </div>
      </div>
      <div className="space-y-5 px-4 py-4 @md:px-5">
        {groups.length === 0 && <p className="py-6 text-center text-[13px] text-muted">{t("mcp_find_none")}</p>}
        {groups.map(([g, xs]) => (
          <div key={g}>
            <div className="mb-2 flex items-baseline gap-2"><h5 className="text-[12.5px] font-semibold">{t(`mcps_group_${g}`)}</h5><span className="text-[11.5px] tabular-nums text-subtle">{xs.length}</span></div>
            <div className="grid gap-2 @2xl:grid-cols-2">
              {xs.map((x) => (
                <div key={x.name} className="min-w-0 rounded-xl border border-line bg-bg/60 px-3 py-2">
                  <div className="flex items-center gap-1.5">
                    <code className="truncate font-mono text-[12px] font-semibold">{x.name}</code>
                    {x.read && <span className="rounded-md bg-ok/10 px-1.5 text-[10.5px] text-ok">{t("mcps_read_tag")}</span>}
                    {x.destructive && <span className="rounded-md bg-warn/10 px-1.5 text-[10.5px] text-warn">{t("mcps_tag_changes")}</span>}
                  </div>
                  <p className="mt-0.5 line-clamp-2 text-[11.5px] leading-snug text-muted" title={x.description}>{x.description}</p>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ---------- Activity ----------
const ago = (t, ts) => {
  const s = Math.max(0, Date.now() / 1000 - ts);
  return s < 60 ? t("mcps_ago_now") : s < 3600 ? t("mcps_ago_min", { n: Math.floor(s / 60) }) : t("mcps_ago_h", { n: Math.floor(s / 3600) });
};

function ActivityView({ info }) {
  const t = useT();
  return (
    <div className="space-y-4">
      <Card title={t("mcps_sessions")} desc={t("mcps_sessions_desc")}>
        {info.sessions.length === 0 ? <p className="text-[12.5px] text-muted">{t("mcps_sessions_empty")}</p> : (
          <ul className="grid gap-2 @2xl:grid-cols-2">
            {info.sessions.map((s, i) => (
              <li key={i} className="flex items-center gap-3 rounded-xl border border-line bg-bg/60 px-3 py-2">
                <span className={`h-2 w-2 shrink-0 rounded-full ${Date.now() / 1000 - s.last < 300 ? "bg-ok" : "bg-subtle"}`} />
                <div className="min-w-0 flex-1"><div className="truncate text-[13px] font-medium">{s.client}{s.version ? <span className="ms-1.5 font-normal text-subtle">{s.version}</span> : null}</div>
                  <div className="text-[11.5px] text-muted">{s.listed ? t("mcps_listed_n", { n: s.listed }) : t("mcps_listed_none")} · {t("mcps_calls_n", { n: s.calls })} · {ago(t, s.last)}</div></div>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card title={t("mcps_log")} pad={false}>
        {info.log.length === 0 ? <p className="px-4 py-4 text-[12.5px] text-muted @md:px-5">{t("mcps_log_empty")}</p> : (
          <div className="overflow-x-auto">
            <table className="w-full text-[12px]">
              <thead><tr className="border-b border-line text-start text-[11px] text-subtle">
                <th className="px-4 py-2 text-start font-medium @md:px-5">{t("mcps_col_tool")}</th><th className="px-2 py-2 text-start font-medium">{t("mcps_col_target")}</th>
                <th className="px-2 py-2 text-start font-medium">{t("mcps_col_client")}</th><th className="px-2 py-2 text-end font-medium">{t("mcps_col_time")}</th>
                <th className="px-4 py-2 text-end font-medium @md:px-5">{t("mcps_col_when")}</th></tr></thead>
              <tbody className="divide-y divide-line">
                {info.log.map((l, i) => (
                  <tr key={i}>
                    <td className="px-4 py-1.5 @md:px-5"><span className="inline-flex items-center gap-1.5">{l.ok ? <CheckCircle2 size={12} className="text-ok" /> : <XCircle size={12} className="text-danger" />}<code className="font-mono">{l.tool}</code></span></td>
                    <td className="max-w-[260px] truncate px-2 py-1.5 text-muted" title={l.what}>{l.what || "—"}</td>
                    <td className="px-2 py-1.5 text-muted">{l.client || "—"}</td>
                    <td className="px-2 py-1.5 text-end tabular-nums text-muted">{(l.ms / 1000).toFixed(1)} {t("unit_s")}</td>
                    <td className="px-4 py-1.5 text-end tabular-nums text-subtle @md:px-5">{new Date(l.at * 1000).toLocaleTimeString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}

export default function McpServerPanel() {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const [info, setInfo] = useState(null);
  const [tab, setTab] = useState("overview");
  const [busy, setBusy] = useState("");
  const [done, copy] = useCopy();

  useEffect(() => {
    let live = true;
    const get = () => api.get("/api/mcp-server").then((r) => live && setInfo(r)).catch((e) => live && notify(e.message, "error"));
    get();
    const i = setInterval(get, 5000);
    return () => { live = false; clearInterval(i); };
  }, []);

  const save = async (patch, key, fn) => {
    setBusy(key);
    try { setInfo(await (fn ? fn() : api.patch("/api/mcp-server", patch))); }
    catch (e) { notify(e.message, "error"); }
    setBusy("");
  };
  const act = async (c, what) => {
    setBusy(`c:${c.id}`);
    try {
      setInfo(await (what === "add" ? api.post(`/api/mcp-server/clients/${c.id}`) : api.del(`/api/mcp-server/clients/${c.id}`)));
      notify(t(what === "add" ? "mcps_c_done_add" : "mcps_c_done_remove", { name: c.label }), "ok");
    } catch (e) { notify(t("mcps_c_failed", { name: c.label }), "error", e.message); }
    setBusy("");
  };

  const counts = useMemo(() => info && ({ added: info.clients.filter((c) => c.added).length, live: info.sessions.filter((s) => Date.now() / 1000 - s.last < 300).length }), [info]);
  if (!info) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  const on = info.enabled;
  const outdated = info.clients.some((c) => c.added && !c.current);

  return (
    <div className="space-y-4">
      <section className="overflow-hidden rounded-2xl border border-line bg-elev">
        <div className="flex items-start gap-4 px-4 py-4 @md:px-5">
          <div className={`relative grid h-11 w-11 shrink-0 place-items-center rounded-2xl ${on ? "bg-accent text-accent-fg" : "bg-hover text-subtle"}`}>
            <Server size={20} />
            {on && <span className="absolute -end-0.5 -top-0.5 h-3 w-3 rounded-full border-2 border-elev bg-ok" />}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-[16px] font-semibold tracking-tight">{t("mcps_title")}</h3>
              <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${on ? "bg-ok/10 text-ok" : "bg-hover text-muted"}`}>
                <span className={`h-1.5 w-1.5 rounded-full ${on ? "bg-ok" : "bg-subtle"}`} />{on ? t("mcps_on") : t("mcps_off")}</span>
            </div>
            <p className="mt-1 max-w-[78ch] text-[12.5px] leading-relaxed text-muted">{t("mcps_desc")}</p>
          </div>
          <Toggle checked={on} disabled={!info.local || busy === "on"} label={t("mcps_title")} onChange={(v) => save({ enabled: v }, "on")} />
        </div>
        <div className="grid gap-2 border-t border-line bg-hover/30 px-4 py-3 @lg:grid-cols-2 @3xl:grid-cols-[1.7fr_1fr_0.8fr_1.2fr] @md:px-5">
          <Stat label={t("mcps_address")} mono>
            <span className="flex items-center gap-1"><span className="truncate">{info.url}</span>
              <button onClick={() => copy(info.url)} title={t("mcps_copy")} className="shrink-0 text-subtle hover:text-fg">{done ? <Check size={12} className="text-ok" /> : <Copy size={12} />}</button></span>
          </Stat>
          <Stat label={t("mcps_access")}><span className="inline-flex items-center gap-1">{info.access === "full" ? <AlertTriangle size={12} className="text-warn" /> : <Lock size={12} className="text-subtle" />}{t(`mcps_access_${info.access}`)}</span></Stat>
          <Stat label={t("mcps_stat_tools")}>{info.active}</Stat>
          <Stat label={t("mcps_stat_clients")}>{t("mcps_stat_clients_v", { added: counts.added, live: counts.live })}</Stat>
        </div>
        {!info.local && <p className="border-t border-line px-4 py-2.5 text-[12px] text-muted @md:px-5">{t("mcps_remote_note")}</p>}
      </section>

      <div className="flex flex-wrap items-center gap-2">
        <div className="inline-flex rounded-xl bg-hover p-1" role="tablist">
          {["overview", "clients", "duet", "tools", "activity"].map((k) => (
            <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13px] transition ${tab === k ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>
              {t(`mcps_sub_${k}`)}
              {k === "clients" && outdated && <span className="h-1.5 w-1.5 rounded-full bg-warn" />}
              {k === "activity" && info.log.length > 0 && <span className="text-[11px] tabular-nums text-subtle">{info.log.length}</span>}
            </button>
          ))}
        </div>
      </div>

      {tab === "overview" && <Overview info={info} save={save} busy={busy} setBusy={setBusy} notify={notify} />}
      {tab === "clients" && <Programs info={info} act={act} busy={busy} />}
      {tab === "duet" && <DuetPanel />}
      {tab === "tools" && <Tools info={info} />}
      {tab === "activity" && <ActivityView info={info} />}
    </div>
  );
}
