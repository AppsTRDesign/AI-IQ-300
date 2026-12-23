import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle, Check, CheckCircle2, ChevronDown, Cpu, ExternalLink, FileArchive, FolderOpen, Globe, Info, KeyRound,
  Link2, Loader2, LogIn, LogOut, MessageSquarePlus, Pencil, Play, Plus, Plug, Radar, RefreshCw, Search, Sparkles, Trash2,
  Upload, X,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { followAuth, openAuthTab, sendAuthTab } from "../lib/authTab";
import { Button, Modal, Toggle, inputCls, Popover, MenuItem } from "./ui";
import Select from "./Select";
import RepoSkillsModal, { SKILLS_CMD } from "./RepoSkillsModal";
import { McpArgFields, argsFromVals, missingArgs } from "./McpArgs";
import { CopyCode } from "./ConnectionsPane";
import McpServerPanel from "./McpServerPanel";
import { Advanced, Segmented } from "./settings/parts";

// Settings > MCP, three views. "My servers": every server the models can use, each with its switch (this is the only
// place a server is switched). "Add new": 60+ ready services that connect with one click (public ones at once, sign-in
// ones open the service's own page in the same click), a custom command / address, an MCP bundle file (.mcpb / .zip), a
// server on this computer's ports, and the MCP registry. "Other programs": this app as a server for them
// (McpServerPanel). Google, Microsoft and GitHub sign in and out in Settings > Connections; only their switch is here.

const MCP_EMPTY = { id: "", name: "", transport: "stdio", command: "", args: "", url: "", env: "", headers: "", enabled: true };
const parseLines = (text) => Object.fromEntries(text.split("\n").map((l) => l.trim()).filter((l) => l.includes("="))
  .map((l) => [l.slice(0, l.indexOf("=")).trim(), l.slice(l.indexOf("=") + 1).trim()]));
const splitArgs = (s) => (s.match(/"[^"]*"|\S+/g) || []).map((a) => a.replace(/^"|"$/g, ""));
const slug = (s) => String(s || "").toLowerCase().split("/").pop().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 32) || "mcp";
const lang = () => useStore.getState().prefs?.lang || "tr";
const descOf = (p) => (p.desc ? p.desc[lang()] || p.desc.en : "") || "";
const notify = (...a) => useStore.getState().notify(...a);

// A connector's logo; its initial on a tinted square when there is none (or it fails to load)
const TINTS = ["#6366f1", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#14b8a6", "#ec4899"];
export function Logo({ src, name, size = 36 }) {
  const [state, setState] = useState(src ? "loading" : "bad"); // the initial shows until the logo has loaded
  useEffect(() => setState(src ? "loading" : "bad"), [src]);
  const ch = (String(name || "?").replace(/^@/, "").trim()[0] || "?").toUpperCase();
  const tint = TINTS[[...String(name || "")].reduce((a, c) => a + c.charCodeAt(0), 0) % TINTS.length];
  return (
    <span className={`relative grid shrink-0 place-items-center overflow-hidden rounded-xl border ${state === "ok" ? "border-line bg-white" : "border-transparent"}`}
      style={{ width: size, height: size, background: state === "ok" ? undefined : state === "bad" ? tint : "rgb(127 127 127 / .12)" }}>
      {state !== "ok" && <span className={`text-[13px] font-semibold ${state === "bad" ? "text-white" : "text-muted"}`}>{ch}</span>}
      {state !== "bad" && <img src={src} alt="" loading="lazy" onLoad={() => setState("ok")} onError={() => setState("bad")}
        style={{ width: size * 0.66, height: size * 0.66 }}
        className={`absolute inset-0 m-auto object-contain transition-opacity duration-300 ${state === "ok" ? "opacity-100" : "opacity-0"}`} />}
    </span>
  );
}

// ------------------------------------------------------------------------------------------------- run a tool by hand
const pretty = (text) => {
  const s = String(text || "").trim();
  if (!/^[[{]/.test(s) || s.length > 400000) return s;
  try { return JSON.stringify(JSON.parse(s), null, 2); } catch { return s; }
};

function McpTry({ sid, server, init, onClose }) {
  const t = useT();
  const tools = server.tools || [];
  const [name, setName] = useState(init || tools[0]?.name || "");
  const tool = tools.find((x) => x.name === name) || {};
  const schema = tool.input_schema || {};
  const [vals, setVals] = useState({});
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setVals({}); setRes(null); }, [name]);
  const run = async () => {
    setBusy(true); setRes(null);
    try { setRes(await api.post(`/api/mcp/${sid}/call`, { tool: name, arguments: argsFromVals(schema, vals) })); }
    catch (e) { setRes({ ok: false, text: e.message }); }
    finally { setBusy(false); }
  };
  const toChat = () => {
    useStore.setState({ mcpTool: { tool: `${sid}/${name}`, vals } });
    useStore.getState().setView("chat");
    onClose();
  };
  const missing = missingArgs(schema, vals).length > 0;
  return (
    <Modal title={t("mcp_try_title", { name: server.name || sid })} onClose={onClose} width="max-w-2xl"
      footer={<>
        <Button onClick={toChat}><MessageSquarePlus size={14} /> {t("mcp_use_in_chat")}</Button>
        <Button variant="primary" disabled={busy || !name || missing} onClick={run}>
          {busy ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />} {t("mcp_run")}</Button></>}>
      <div className="space-y-3 text-[13px]">
        <Select value={name} onChange={setName} options={tools.map((x) => ({ value: x.name, label: x.name, hint: x.description ? String(x.description).slice(0, 90) : undefined }))} />
        {tool.description && <p className="text-xs leading-snug text-muted">{tool.description}</p>}
        <McpArgFields schema={schema} vals={vals} onChange={setVals} />
        {res && (
          <div className={`rounded-xl border px-3 py-2 ${res.ok ? "border-line" : "border-danger/40 bg-danger/5"}`}>
            <div className={`mb-1 text-[11.5px] ${res.ok ? "text-ok" : "text-danger"}`}>{res.ok ? t("mcp_result_ok") : t("mcp_result_err")}{res.ms != null ? ` · ${(res.ms / 1000).toFixed(1)} ${t("unit_s")}` : ""}</div>
            <pre className="max-h-80 overflow-auto whitespace-pre-wrap break-words font-mono text-[12px] leading-relaxed">{pretty(res.text)}</pre>
          </div>
        )}
      </div>
    </Modal>
  );
}

// ------------------------------------------------------------------------------------------------- custom server form
function McpForm({ init, taken, onClose, onSaved }) {
  const t = useT();
  const [f, setF] = useState(init);
  const [busy, setBusy] = useState(false);
  const [repo, setRepo] = useState("");
  const isNew = !init.id;
  const used = isNew && !!f.name && taken(slug(f.name)); // saving would replace the server that has this name
  const skillsCmd = f.transport === "stdio" && SKILLS_CMD.test(`${f.command} ${f.args}`) ? `${f.command} ${f.args}`.trim() : "";
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async () => {
    const id = slug(f.id || f.name);
    setBusy(true);
    try {
      const body = { name: f.label || f.name || id, transport: f.transport, command: f.command, args: splitArgs(f.args), url: f.url.trim(), enabled: f.enabled };
      if (f.env.trim() || isNew || f.envTouched) body.env = parseLines(f.env);
      if (f.headers.trim() || isNew || f.headersTouched) body.headers = parseLines(f.headers);
      const r = await api.put(`/api/mcp/${id}`, body);
      onSaved(id, r);
    } catch (e) {
      notify(t("mcp_save_failed"), "error", e.message);
    } finally { setBusy(false); }
  };
  const local = f.transport === "http" && /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])/i.test(f.url.trim());
  return (
    <Modal title={t(isNew ? "mcp_add" : "mcp_edit")} onClose={onClose} width="max-w-xl"
      footer={<><Button variant="ghost" onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={busy || used || !!skillsCmd || !(f.id || f.name) || (f.transport === "stdio" ? !f.command.trim() : !/^https?:\/\/\S+/.test(f.url.trim()))} onClick={save}>
          {busy ? <Loader2 size={14} className="animate-spin" /> : null}{t(isNew ? "mcp_connect" : "save")}</Button></>}>
      <div className="space-y-3 text-[13px]">
        <label className="block"><span className="mb-1 block font-medium">{t("name")}</span>
          <input className={inputCls} value={f.name} onChange={set("name")} placeholder="postgres" disabled={!isNew} />
          {used && <span className="mt-1 block text-xs text-danger">{t("mcpx_name_taken")}</span>}</label>
        <Segmented value={f.transport} onChange={(v) => setF({ ...f, transport: v })}
          options={[{ id: "stdio", label: t("mcp_stdio") }, { id: "http", label: t("mcp_http") }]} />
        {f.transport === "stdio" ? (
          <>
            <label className="block"><span className="mb-1 block font-medium">{t("mcp_command")}</span>
              <input className={`${inputCls} font-mono`} value={f.command} onChange={set("command")} placeholder="npx" /></label>
            <label className="block"><span className="mb-1 block font-medium">{t("mcp_args")}</span>
              <input className={`${inputCls} font-mono`} value={f.args} onChange={set("args")} placeholder="-y @modelcontextprotocol/server-github" /></label>
            <label className="block"><span className="mb-1 block font-medium">{t("mcp_env")}</span>
              <textarea className={`${inputCls} h-20 font-mono`} value={f.env} onChange={(e) => setF({ ...f, env: e.target.value, envTouched: true })}
                placeholder={isNew ? "GITHUB_PERSONAL_ACCESS_TOKEN=..." : t("mcp_secret_keep", { keys: (init.env_keys || []).join(", ") || "—" })} /></label>
          </>
        ) : (
          <>
            <label className="block"><span className="mb-1 block font-medium">URL</span>
              <input className={`${inputCls} font-mono`} value={f.url} onChange={set("url")} placeholder="https://example.com/mcp  ·  http://127.0.0.1:8000/mcp" /></label>
            {local && <p className="flex items-start gap-1.5 text-xs leading-snug text-ok"><Cpu size={13} className="mt-0.5 shrink-0" />{t("mcpx_local_url")}</p>}
            <label className="block"><span className="mb-1 block font-medium">{t("mcp_headers")}</span>
              <textarea className={`${inputCls} h-20 font-mono`} value={f.headers} onChange={(e) => setF({ ...f, headers: e.target.value, headersTouched: true })}
                placeholder={isNew ? "Authorization=Bearer ..." : t("mcp_secret_keep", { keys: (init.header_keys || []).join(", ") || "—" })} /></label>
          </>
        )}
        {skillsCmd && (
          <div className="rounded-xl border border-accent/40 bg-accent-soft px-3 py-2.5 text-xs leading-snug">
            <p>{t("mcp_is_skills")}</p>
            <Button className="mt-2" variant="primary" onClick={() => setRepo(skillsCmd)}><Sparkles size={14} /> {t("mcp_import_skills")}</Button>
          </div>
        )}
        <p className="text-xs leading-snug text-muted">{t(f.transport === "stdio" ? "mcp_cmd_note" : "mcpx_http_note")}</p>
        <p className="text-xs leading-snug text-muted">{t("mcp_secret_note")}</p>
      </div>
      {repo && <RepoSkillsModal spec={repo} onClose={() => setRepo("")} onDone={onClose} />}
    </Modal>
  );
}

// The general way in for a sign-in service: its API key, or the client ID of an app the user registered there. Opens by
// itself when the service does not register apps on its own (ngrok), and from every server that waits for a sign-in.
function McpKeyForm({ id, name, reason, onClose, onSaved, onSignIn }) {
  const t = useT();
  const [tab, setTab] = useState("key");
  const [f, setF] = useState({ header: "Authorization", key: "", client_id: "", client_secret: "" });
  const [back, setBack] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => { api.get(`/api/mcp/${id}/credentials`).then((r) => setBack(r.redirect_uri)).catch(() => {}); }, [id]);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const byKey = tab === "key";
  const save = async () => {
    setErr("");
    const pre = byKey ? null : openAuthTab("about:blank", t("mcpx_signin_opening")); // in the click: later it is a blocked pop-up
    setBusy(true);
    try {
      const r = await api.put(`/api/mcp/${id}/credentials`, byKey ? { header: f.header, key: f.key } : { client_id: f.client_id, client_secret: f.client_secret });
      if (!byKey) { onSignIn(pre); return; }
      if (r?.running) { onSaved(r); return; }
      setErr(r?.needs_auth ? t("mcpx_key_refused") : r?.error || t("mcpx_key_refused"));
    } catch (e) {
      try { pre?.close(); } catch { /* */ }
      setErr(e.message);
    } finally { setBusy(false); }
  };
  return (
    <Modal title={t("mcpx_key_title", { name })} onClose={onClose} width="max-w-xl"
      footer={<><Button variant="ghost" onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={busy || !(byKey ? f.key.trim() && f.header.trim() : f.client_id.trim())} onClick={save}>
          {busy ? <Loader2 size={14} className="animate-spin" /> : byKey ? <KeyRound size={14} /> : <LogIn size={14} />}{t(byKey ? "mcpx_connect" : "mcp_signin")}</Button></>}>
      <div className="space-y-3 text-[13px]">
        {reason && <p className="flex items-start gap-1.5 rounded-xl bg-warn/10 px-3 py-2 text-xs leading-snug text-warn"><Info size={13} className="mt-0.5 shrink-0" />{reason}</p>}
        <Segmented value={tab} onChange={(v) => { setTab(v); setErr(""); }} options={[{ id: "key", label: t("mcpx_key_label") }, { id: "client", label: t("mcpx_client_tab") }]} />
        <p className="text-xs leading-snug text-muted">{t(byKey ? "mcpx_key_hint" : "mcpx_client_hint")}</p>
        {byKey ? (
          <>
            <label className="block"><span className="mb-1 block font-medium">{t("mcpx_key_label")}</span>
              <input type="password" autoComplete="off" className={`${inputCls} font-mono`} value={f.key} onChange={set("key")} /></label>
            <label className="block"><span className="mb-1 block font-medium">{t("mcpx_key_header")}</span>
              <input className={`${inputCls} font-mono`} value={f.header} onChange={set("header")} /></label>
          </>
        ) : (
          <>
            <div><span className="mb-1 block font-medium">{t("mcpx_client_redirect")}</span>
              <div className="select-all rounded-lg bg-hover px-2.5 py-1.5 font-mono text-[12px] [overflow-wrap:anywhere]">{back}</div></div>
            <label className="block"><span className="mb-1 block font-medium">{t("mcpx_client_id")}</span>
              <input autoComplete="off" className={`${inputCls} font-mono`} value={f.client_id} onChange={set("client_id")} /></label>
            <label className="block"><span className="mb-1 block font-medium">{t("mcpx_client_secret")}</span>
              <input type="password" autoComplete="off" className={`${inputCls} font-mono`} value={f.client_secret} onChange={set("client_secret")} /></label>
          </>
        )}
        {err && <p className="text-xs leading-snug text-danger">{err}</p>}
      </div>
    </Modal>
  );
}

// ------------------------------------------------------------------------------------------------- install from a file
function FieldInput({ f, value, onChange }) {
  if (f.type === "boolean") return <Toggle label={f.title || f.key} checked={!!value} onChange={onChange} />;
  if (f.multiple) return <textarea className={`${inputCls} h-16 font-mono`} value={(value || []).join("\n")} onChange={(e) => onChange(e.target.value.split("\n").map((x) => x.trim()).filter(Boolean))} />;
  return <input className={`${inputCls} ${f.type === "string" && !f.sensitive ? "" : "font-mono"}`} type={f.sensitive ? "password" : f.type === "number" ? "number" : "text"}
    value={value ?? ""} placeholder={f.type === "directory" ? "C:\\Users\\..." : ""} onChange={(e) => onChange(e.target.value)} />;
}

function McpBundle({ onClose, onInstalled, onScan }) {
  const t = useT();
  const [info, setInfo] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [drag, setDrag] = useState(false);
  const [id, setId] = useState("");
  const [vals, setVals] = useState({});
  const input = useRef(null);
  const take = async (file) => {
    if (!file) return;
    setBusy(true); setErr(""); setInfo(null);
    try {
      const r = await api.upload("/api/mcp/bundle", file);
      setInfo(r); setId(r.id || "");
      setVals(Object.fromEntries((r.fields || []).filter((f) => f.default != null).map((f) => [f.key, f.default])));
    } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const install = async () => {
    setBusy(true); setErr("");
    try {
      const r = await api.post(`/api/mcp/bundle/${info.token}/install`, { id: slug(id), values: vals });
      onInstalled(slug(id), r);
    } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const missingReq = (info?.fields || []).some((f) => f.required && (vals[f.key] == null || vals[f.key] === "" || (Array.isArray(vals[f.key]) && !vals[f.key].length)));
  const addon = info?.kind === "blender_addon";
  return (
    <Modal title={t("mcpx_file_title")} onClose={onClose} width="max-w-xl"
      footer={info && !addon ? <><Button variant="ghost" onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={busy || missingReq || !id.trim()} onClick={install}>
          {busy ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}{t("mcpx_install")}</Button></> : null}>
      <div className="space-y-3 text-[13px]">
        {!info && (
          <button type="button" onClick={() => input.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); take(e.dataTransfer.files?.[0]); }}
            className={`flex w-full flex-col items-center gap-2 rounded-2xl border-2 border-dashed px-4 py-8 text-center transition ${drag ? "border-accent bg-accent/5" : "border-line hover:bg-hover"}`}>
            {busy ? <Loader2 size={26} className="animate-spin text-accent" /> : <Upload size={26} className="text-muted" />}
            <span className="font-medium">{t(busy ? "mcpx_file_reading" : "mcpx_file_drop")}</span>
            <span className="text-xs text-muted">{t("mcpx_file_kinds")}</span>
          </button>
        )}
        <input ref={input} type="file" accept=".mcpb,.dxt,.zip" className="hidden" onChange={(e) => take(e.target.files?.[0])} />
        {err && <div className="flex items-start gap-1.5 rounded-lg bg-danger/10 px-2.5 py-1.5 text-[12px] text-danger"><AlertTriangle size={13} className="mt-0.5 shrink-0" /><span className="min-w-0 break-words">{err}</span></div>}
        {info && (
          <div className="fade-in space-y-3">
            <div className="flex items-start gap-3 rounded-xl border border-line p-3">
              <Logo name={info.name} size={40} />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5 font-semibold">{info.name}
                  {info.version && <span className="rounded bg-hover px-1 font-mono text-[10.5px] font-normal text-muted">v{info.version}</span>}
                  <span className="rounded bg-accent/10 px-1.5 text-[10.5px] font-medium text-accent">{t(`mcpx_kind_${info.kind}`)}</span></div>
                {info.author && <div className="text-[11.5px] text-subtle">{t("mcpx_by", { name: info.author })}</div>}
                {info.description && <p className="mt-1 text-xs leading-snug text-muted">{info.description}</p>}
              </div>
            </div>
            {addon ? (
              <div className="space-y-2 rounded-xl border border-accent/30 bg-accent/5 p-3 text-[12.5px] leading-relaxed">
                <p className="font-medium">{t("mcpx_blender_title")}</p>
                <ol className="list-decimal space-y-1 ps-5 text-muted">
                  <li>{t("mcpx_blender_1", { v: info.blender_min || "5.1" })}</li>
                  <li>{t("mcpx_blender_2")}</li>
                  <li>{t("mcpx_blender_3")}</li>
                  <li>{t("mcpx_blender_4")}</li>
                </ol>
                <div className="flex flex-wrap gap-2 pt-1">
                  <Button onClick={() => api.post("/api/mcp/bundle/open-addons").catch((e) => notify(e.message, "error"))}><FolderOpen size={14} />{t("mcpx_open_folder")}</Button>
                  <Button variant="primary" onClick={onScan}><Radar size={14} />{t("mcpx_scan")}</Button>
                  <a className="inline-flex items-center gap-1 self-center text-xs text-accent hover:underline" href="https://projects.blender.org/lab/blender_mcp/wiki/Llama.cpp" target="_blank" rel="noreferrer"><ExternalLink size={12} />{t("mcpx_blender_guide")}</a>
                </div>
              </div>
            ) : (
              <>
                <label className="block"><span className="mb-1 block font-medium">{t("mcpx_server_id")}</span>
                  <input className={`${inputCls} font-mono`} value={id} onChange={(e) => setId(e.target.value)} /></label>
                {info.command && <div className="rounded-lg bg-hover px-2.5 py-1.5 font-mono text-[11.5px] text-muted [overflow-wrap:anywhere]">{info.command}</div>}
                {info.missing_program && <p className="flex items-start gap-1.5 text-xs text-warn"><AlertTriangle size={13} className="mt-0.5 shrink-0" />{t("mcpx_missing_program", { name: info.missing_program })}</p>}
                {(info.fields || []).map((f) => (
                  <label key={f.key} className="block"><span className="mb-1 block font-medium">{f.title}{f.required && <span className="text-danger"> *</span>}</span>
                    <FieldInput f={f} value={vals[f.key]} onChange={(v) => setVals({ ...vals, [f.key]: v })} />
                    {f.description && <span className="mt-0.5 block text-[11.5px] text-subtle">{f.description}</span>}</label>
                ))}
                {info.tools?.length > 0 && <div className="flex flex-wrap gap-1">{info.tools.map((n) => <span key={n} className="rounded-md bg-hover px-1.5 py-0.5 font-mono text-[11px] text-muted">{n}</span>)}</div>}
              </>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}

// ------------------------------------------------------------------------------------------------- servers on this PC
function McpLocalScan({ onClose, onAdded, installedUrls, freeId }) {
  const t = useT();
  const [rows, setRows] = useState(null);
  const [url, setUrl] = useState("http://127.0.0.1:8000/mcp");
  const [busy, setBusy] = useState("");
  const scan = async () => {
    setRows(null);
    try { setRows((await api.get("/api/mcp/local-scan")).servers || []); } catch (e) { setRows([]); notify(e.message, "error"); }
  };
  useEffect(() => { scan(); }, []);
  const add = async (u, name) => {
    const port = (u.match(/:(\d+)/) || [])[1] || "";
    const id = freeId(slug(name ? name : `local-${port}`));
    setBusy(u);
    try { const r = await api.put(`/api/mcp/${id}`, { name: name || `localhost:${port}`, transport: "http", url: u, command: "", args: [], env: {}, headers: {}, enabled: true }); onAdded(id, r); }
    catch (e) { notify(t("mcp_save_failed"), "error", e.message); }
    setBusy("");
  };
  return (
    <Modal title={t("mcpx_scan_title")} onClose={onClose} width="max-w-xl">
      <div className="space-y-3 text-[13px]">
        <p className="text-xs leading-snug text-muted">{t("mcpx_scan_desc")}</p>
        {rows == null && <div className="flex items-center gap-2 py-4 text-muted"><Loader2 size={15} className="animate-spin text-accent" />{t("mcpx_scanning")}</div>}
        {rows?.length === 0 && <div className="rounded-xl border border-line px-3 py-4 text-center text-[12.5px] text-muted">{t("mcpx_scan_none")}</div>}
        {rows?.map((r) => {
          const has = r.added || installedUrls.has(r.url);
          return (
            <div key={r.url} className="fade-in flex items-center gap-2.5 rounded-xl border border-line px-3 py-2.5">
              <Logo name={r.name || "L"} size={32} />
              <span className="min-w-0 flex-1">
                <span className="block font-medium">{r.name || `localhost:${r.port}`}{r.version && <span className="ms-1.5 font-mono text-[10.5px] text-subtle">v{r.version}</span>}</span>
                <span className="block font-mono text-[11px] text-subtle">{r.url}{r.transport === "sse" ? " · SSE" : ""}{r.auth ? ` · ${t("mcp_p_auth")}` : ""}</span>
              </span>
              {has ? <span className="flex items-center gap-1 rounded-lg bg-ok/10 px-2 py-1 text-[11.5px] text-ok"><Check size={12} />{t("mcpx_connected")}</span>
                : <Button variant="primary" className="!py-1 text-xs" disabled={busy === r.url} onClick={() => add(r.url, r.name)}>
                  {busy === r.url ? <Loader2 size={13} className="animate-spin" /> : <Plus size={13} />}{t("mcpx_connect")}</Button>}
            </div>
          );
        })}
        <div className="space-y-1.5 rounded-xl border border-line p-3">
          <div className="text-[12.5px] font-medium">{t("mcpx_scan_manual")}</div>
          <div className="flex gap-2">
            <input className={`${inputCls} min-w-0 flex-1 font-mono`} value={url} onChange={(e) => setUrl(e.target.value)} />
            <Button className="shrink-0 whitespace-nowrap" disabled={!/^https?:\/\/\S+/.test(url.trim()) || busy === url} onClick={() => add(url.trim(), "")}>
              {busy === url ? <Loader2 size={13} className="animate-spin" /> : <Plus size={13} />}{t("add")}</Button>
          </div>
        </div>
        <div className="flex justify-end"><Button variant="ghost" onClick={scan}><RefreshCw size={13} />{t("mcpx_scan_again")}</Button></div>
      </div>
    </Modal>
  );
}

// ------------------------------------------------------------------------------------------------- one server, in full
const statusText = (t, s, waiting) => waiting ? t("mcpx_waiting_signin") : !s ? "" : s.running ? t(s.asleep ? "mcp_asleep" : "mcp_running", { n: s.tools?.length || 0 })
  : s.enabled === false && !s.broken ? t("mcp_disabled") : s.needs_auth ? t("mcpx_needs_signin") : s.error ? t("mcp_failed") : t("mcpx_starting");

function ErrorBox({ s, onSignIn, onEdit, onRestart, homepage }) {
  const t = useT();
  if (!s?.error || s.needs_auth) return null;
  const kind = s.broken ? "broken" : s.error_kind || "other";
  const links = [...(s.links || []), ...(homepage && !(s.links || []).includes(homepage) ? [homepage] : [])].slice(0, 3);
  return (
    <div className="space-y-2 rounded-xl border border-danger/30 bg-danger/5 p-3 text-[12.5px]">
      <div className="flex items-start gap-2"><AlertTriangle size={15} className="mt-0.5 shrink-0 text-danger" />
        <div className="min-w-0"><div className="font-medium text-danger">{t(`mcpx_err_${kind}`)}</div>
          <div className="mt-0.5 text-xs leading-snug text-muted">{t(`mcpx_err_${kind}_hint`)}</div></div></div>
      <div className="flex flex-wrap gap-2">
        {kind === "auth" && <Button variant="primary" className="!py-1 text-xs" onClick={onSignIn}><LogIn size={13} />{t("mcp_signin")}</Button>}
        {kind === "program" && <a className="inline-flex items-center gap-1 rounded-xl border border-line bg-elev px-2.5 py-1 text-xs hover:bg-hover" href={/uv/.test(s.error) ? "https://docs.astral.sh/uv/getting-started/installation/" : "https://nodejs.org/"} target="_blank" rel="noreferrer"><ExternalLink size={12} />{t("mcpx_install_program")}</a>}
        {links.map((u) => <a key={u} className="inline-flex max-w-full items-center gap-1 rounded-xl border border-line bg-elev px-2.5 py-1 text-xs hover:bg-hover" href={u} target="_blank" rel="noreferrer"><ExternalLink size={12} className="shrink-0" /><span className="truncate">{u.replace(/^https?:\/\//, "").slice(0, 60)}</span></a>)}
        {(kind === "setup" || kind === "broken") && !s.managed && <Button className="!py-1 text-xs" onClick={onEdit}><KeyRound size={13} />{t("mcpx_add_keys")}</Button>}
        <Button className="!py-1 text-xs" onClick={onRestart}><RefreshCw size={13} />{t("mcp_restart")}</Button>
      </div>
      <details className="text-[11.5px]"><summary className="cursor-pointer text-subtle">{t("mcpx_details")}</summary>
        <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words font-mono text-[11px] text-muted">{s.error}</pre></details>
    </div>
  );
}

function McpDetail({ id, item, s, waiting, busy, actions, onClose }) {
  const t = useT();
  const [trying, setTrying] = useState(null);
  const name = item?.label || s?.name || id;
  const http = s ? s.transport === "http" : !item?.command;
  return (
    <Modal title={<span className="flex items-center gap-3"><Logo src={item?.icon_url || `/api/mcp-icon?sid=${id}`} name={name} size={44} />
      <span className="min-w-0"><span className="block text-[15px]">{name}</span>
        <span className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11.5px] font-normal text-subtle">
          {item?.vendor && <span>{t("mcpx_by", { name: item.vendor })}</span>}
          {s?.info?.version && <span className="rounded bg-hover px-1 tabular-nums">v{s.info.version}</span>}
          <span className="rounded bg-hover px-1">{http ? (s?.sse ? "HTTP+SSE" : "HTTP") : t("mcpx_auth_local")}</span></span></span></span>}
      onClose={onClose} width="max-w-2xl">
      <div className="space-y-3.5 text-[13px]">
        {item && descOf(item) && <p className="text-[13.5px] leading-relaxed text-fg/90">{descOf(item)}</p>}
        {s?.info?.description && s.info.description !== descOf(item || {}) && (
          <div className={item ? "rounded-xl bg-hover px-3 py-2" : ""}>
            {item && <div className="mb-0.5 text-[11.5px] font-medium text-subtle">{t("mcpx_own_desc")}</div>}
            <p className={`leading-relaxed ${item ? "text-[12.5px] text-muted" : "text-[13.5px] text-fg/90"}`}>{s.info.description}</p>
          </div>
        )}
        {item && !s && (() => {
          const a = authOf(item);
          const Icon = AUTH_ICON[a];
          return (
            <div className="flex items-start gap-2.5 rounded-xl border border-line bg-panel px-3 py-2.5">
              <Icon size={15} className="mt-0.5 shrink-0 text-accent" />
              <div className="min-w-0"><div className="text-[12.5px] font-medium">{t(`mcpx_auth_${a}`)}</div>
                <div className="mt-0.5 text-[12px] leading-snug text-muted">{t(`mcpx_how_${a}`)}</div></div>
            </div>
          );
        })()}
        <div className="flex flex-wrap items-center gap-2">
          <span className={`flex items-center gap-1 rounded-lg px-2 py-1 text-[11.5px] ${s?.running ? "bg-ok/10 text-ok" : s?.error && !s.needs_auth ? "bg-danger/10 text-danger" : "bg-hover text-muted"}`}>
            {s?.running ? <CheckCircle2 size={12} /> : busy || waiting || (s && !s.error && s.enabled !== false) ? <Loader2 size={12} className="animate-spin" /> : null}
            {s ? statusText(t, s, waiting) : t("mcpx_not_added")}</span>
          {!s && <Button variant="primary" className="!py-1 text-xs" disabled={!!busy} onClick={actions.connect}>{busy ? <Loader2 size={13} className="animate-spin" /> : <Plug size={13} />}{t("mcpx_connect")}</Button>}
          {s?.managed && <Button className="!py-1 text-xs" onClick={actions.manage}><Link2 size={13} />{t("mcpx_manage_account")}</Button>}
          {s && !s.managed && http && s.needs_auth && <Button variant="primary" className="!py-1 text-xs" onClick={actions.signIn}><LogIn size={13} />{t("mcp_signin")}</Button>}
          {s && !s.managed && http && s.needs_auth && !waiting && <Button className="!py-1 text-xs" onClick={actions.keyIn}><KeyRound size={13} />{t("mcpx_key_in")}</Button>}
          {waiting && actions.authUrl && <a href={actions.authUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-xl border border-line bg-elev px-2.5 py-1 text-xs hover:bg-hover"><ExternalLink size={12} />{t("mcpx_open_signin")}</a>}
          {waiting && <Button className="!py-1 text-xs" onClick={actions.cancelSignIn}><X size={13} />{t("cancel")}</Button>}
          {s?.signed_in && !s.managed && <span className="rounded-md bg-ok/10 px-1.5 py-0.5 text-[11px] text-ok">{t("mcp_signed_in")}</span>}
          {s?.signed_in && !s.managed && <Button className="!py-1 text-xs" onClick={actions.signOut}><LogOut size={13} />{t("mcp_signout")}</Button>}
          {s && <span className="ms-auto flex items-center gap-1">
            {!s.broken && <Toggle checked={s.enabled !== false} onChange={actions.toggle} label={t("mcpx_enabled")} />}
            <button title={t("mcp_restart")} aria-label={t("mcp_restart")} disabled={s.enabled === false} onClick={actions.restart} className="rounded-lg p-1.5 text-muted hover:bg-hover disabled:opacity-40"><RefreshCw size={14} className={busy ? "animate-spin" : ""} /></button>
            {!s.managed && <><button title={t("mcp_edit")} aria-label={t("mcp_edit")} onClick={actions.edit} className="rounded-lg p-1.5 text-muted hover:bg-hover"><Pencil size={14} /></button>
              <button title={t("mcp_remove")} aria-label={t("mcp_remove")} onClick={actions.remove} className="rounded-lg p-1.5 text-muted hover:bg-hover hover:text-danger"><Trash2 size={14} /></button></>}
          </span>}
        </div>
        {s?.google_closed && <p className="text-[12px] leading-snug text-muted">{t("mcpx_google_closed")}</p>}
        {s?.managed && <p className="text-[12px] leading-snug text-muted">{t("mcpx_managed_note")}</p>}
        {s?.needs_auth && !s.managed && !waiting && <p className="text-[11.5px] text-muted">{t("mcp_signin_hint")}</p>}
        <ErrorBox s={s?.enabled === false && !s.broken ? null : s} onSignIn={actions.signIn} onEdit={actions.edit} onRestart={actions.restart} homepage={s?.info?.website} />
        <div className="rounded-lg bg-hover px-2.5 py-1.5 font-mono text-[11.5px] text-muted [overflow-wrap:anywhere]">
          {s ? (s.transport === "http" ? s.url : [s.command, ...(s.args || [])].join(" ")) : item?.url || [item?.command, item?.args].filter(Boolean).join(" ")}</div>
        {s?.running && s.tools?.length > 0 && (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-[12px] font-medium">{t("mcpx_tools", { n: s.tools.length })}
              <button onClick={() => setTrying(s.tools[0].name)} className="inline-flex items-center gap-1 rounded-md bg-accent-soft px-1.5 py-0.5 text-[11px] font-medium text-accent hover:opacity-90"><Play size={11} /> {t("mcp_try")}</button></div>
            <div className="flex max-h-56 flex-wrap gap-1 overflow-y-auto">
              {s.tools.map((tl) => <button key={tl.name} title={`${tl.description || tl.name}\n\n${t("mcp_try_hint")}`} onClick={() => setTrying(tl.name)}
                className={`rounded-md px-1.5 py-0.5 font-mono text-[11px] hover:ring-1 hover:ring-accent ${tl.read_only ? "bg-ok/10 text-ok" : "bg-hover text-muted"}`}>{tl.name}</button>)}
            </div>
          </div>
        )}
        {s?.info?.website && <a className="inline-flex items-center gap-1 text-xs text-accent hover:underline" href={s.info.website} target="_blank" rel="noreferrer"><Globe size={12} />{s.info.website.replace(/^https?:\/\//, "")}</a>}
      </div>
      {trying && s && <McpTry sid={id} server={s} init={trying} onClose={() => setTrying(null)} />}
    </Modal>
  );
}

// ------------------------------------------------------------------------------------------------- a connector in the store
// How a connector signs in, said with an icon: the user knows before the click whether a page or a key comes next.
// The app's own connections (Settings > Connections): the catalog marks every other entry kind "mcp"
const CONN_KINDS = new Set(["google", "microsoft", "github"]);
const isConn = (p) => CONN_KINDS.has(p?.kind);
const authOf = (item) => item.kind === "google" || item.kind === "microsoft" || item.kind === "github" || item.auth === "oauth" ? "account"
  : item.auth === "header" || item.auth === "env" ? "key" : item.category === "local" || item.command ? "local" : "free";
const AUTH_ICON = { account: LogIn, key: KeyRound, local: Cpu, free: Globe };

function AuthHint({ item }) {
  const t = useT();
  const a = authOf(item);
  const Icon = AUTH_ICON[a];
  return (
    <span className="flex min-w-0 items-center gap-1 text-[11px] text-subtle">
      <Icon size={11} className="shrink-0" /><span className="truncate">{t(`mcpx_auth_${a}`)}</span>
    </span>
  );
}

// The action at the end of a connector: one control that always says what happens next.
function ConnectorAction({ state, waiting, authUrl, flash, onConnect, onSignIn, onCancel }) {
  const t = useT();
  const pad = "!px-2.5 !py-1 text-xs";
  return (
    <span className="flex shrink-0 items-center gap-1" onClick={(e) => e.stopPropagation()}>
      {waiting ? <>
        <span className="flex items-center gap-1 rounded-lg px-2 py-1 text-[11.5px] text-accent"><Loader2 size={12} className="animate-spin" />{t("mcpx_waiting_short")}</span>
        {authUrl && <a href={authUrl} target="_blank" rel="noreferrer" title={t("mcpx_open_signin")} className="rounded-lg p-1 text-muted hover:bg-active"><ExternalLink size={13} /></a>}
        <button title={t("cancel")} onClick={onCancel} className="rounded-lg p-1 text-muted hover:bg-active"><X size={13} /></button></>
        : state === "busy" ? <span className="flex items-center gap-1 rounded-lg px-2 py-1 text-[11.5px] text-accent"><Loader2 size={12} className="animate-spin" />{t("mcpx_connecting")}</span>
        : state === "connected" ? <span className={`flex items-center gap-1 rounded-full bg-ok/10 px-2.5 py-1 text-[11.5px] font-medium text-ok ${flash === "ok" ? "mcp-pop" : ""}`}><Check size={12} />{t("mcpx_connected")}</span>
        : state === "account" ? <><span className="flex items-center gap-1 rounded-full bg-ok/10 px-2.5 py-1 text-[11.5px] font-medium text-ok"><Check size={12} />{t("mcpx_connected")}</span>
          <Button className={pad} onClick={onConnect}>{t("mcpx_manage")}</Button></>
        : state === "ended" ? <Button variant="primary" className={pad} onClick={onConnect}><LogIn size={13} />{t("conn_reconnect")}</Button>
        : state === "signin" ? <Button variant="primary" className={pad} onClick={onSignIn}><LogIn size={13} />{t("mcp_signin")}</Button>
        : state === "error" ? <span className="flex items-center gap-1 rounded-full bg-danger/10 px-2.5 py-1 text-[11.5px] text-danger"><AlertTriangle size={12} />{t("mcpx_error")}</span>
        : state === "off" ? <span className="rounded-full bg-hover px-2.5 py-1 text-[11.5px] text-muted">{t("mcp_disabled")}</span>
        : state === "starting" ? <span className="flex items-center gap-1 rounded-lg px-2 py-1 text-[11.5px] text-muted"><Loader2 size={12} className="animate-spin" />{t("mcpx_starting")}</span>
        : <Button className={pad} onClick={onConnect}><Plus size={13} />{t("mcpx_connect")}</Button>}
    </span>
  );
}

// Featured: the services most people connect first, as larger tiles with their whole description.
function FeaturedTile({ item, state, waiting, authUrl, flash, onOpen, onConnect, onSignIn, onCancel }) {
  const t = useT();
  const name = item.label || item.name;
  return (
    <div role="button" tabIndex={0} onClick={onOpen} onKeyDown={(e) => e.key === "Enter" && onOpen()}
      className={`flex cursor-pointer flex-col rounded-2xl border border-line bg-panel p-4 outline-none transition-colors hover:border-accent/40 focus-visible:ring-2 focus-visible:ring-accent ${flash === "ok" ? "mcp-glow" : flash === "err" ? "mcp-shake" : ""}`}>
      <div className="flex items-start gap-3">
        <Logo src={item.icon_url} name={name} size={44} />
        <div className="min-w-0 pt-0.5">
          <div className="truncate text-[14px] font-semibold leading-tight">{name}</div>
          {item.vendor && <div className="mt-0.5 truncate text-[11.5px] text-subtle">{t("mcpx_by", { name: item.vendor })}</div>}
        </div>
      </div>
      <p className="mt-3 line-clamp-2 min-h-[2.6em] text-[12.5px] leading-[1.3] text-muted">{descOf(item) || item.description}</p>
      <div className="mt-3 flex items-center justify-between gap-2">
        <AuthHint item={item} />
        <ConnectorAction state={state} waiting={waiting} authUrl={authUrl} flash={flash} onConnect={onConnect} onSignIn={onSignIn} onCancel={onCancel} />
      </div>
    </div>
  );
}

function ConnectorRow({ item, state, waiting, authUrl, flash, onOpen, onConnect, onSignIn, onCancel }) {
  const name = item.label || item.name;
  return (
    <div role="button" tabIndex={0} onClick={onOpen} onKeyDown={(e) => e.key === "Enter" && onOpen()}
      className={`group flex cursor-pointer items-start gap-3 bg-elev px-3.5 py-3 outline-none transition-colors hover:bg-hover focus-visible:bg-hover ${flash === "ok" ? "mcp-glow" : flash === "err" ? "mcp-shake" : ""}`}>
      <Logo src={item.icon_url} name={name} size={38} />
      <span className="min-w-0 flex-1">
        <span className="flex items-center gap-1.5 text-[13.5px] font-medium leading-tight">{name}
</span>
        <span className="mt-1 line-clamp-2 text-[12px] leading-[1.35] text-muted">{descOf(item) || item.description}</span>
        <span className="mt-1.5 block"><AuthHint item={item} /></span>
      </span>
      <span className="self-center"><ConnectorAction state={state} waiting={waiting} authUrl={authUrl} flash={flash} onConnect={onConnect} onSignIn={onSignIn} onCancel={onCancel} /></span>
    </div>
  );
}

// A group of connectors as one block with hairline dividers (one column, two on a wide pane)
function ConnectorGrid({ children, count, short }) {
  const t = useT();
  const [all, setAll] = useState(false);
  const cut = short && !all && count > 6;
  const n = cut ? 4 : count;
  return (
    <>
      <div className="grid gap-px overflow-hidden rounded-xl border border-line bg-line @3xl:grid-cols-2">
        {cut ? children.slice(0, n) : children}
        {n % 2 === 1 && <div className="hidden bg-elev @3xl:block" />}
      </div>
      {cut && <button type="button" onClick={() => setAll(true)} className="mt-1.5 rounded-lg px-2 py-1 text-xs text-accent hover:bg-hover">{t("mcpf_show_all")} ({count})</button>}
    </>
  );
}

// ------------------------------------------------------------------------------------------------- registry search
// Under the ready services: a closed line that opens with what was typed in the search above
function McpFind({ query, servers, onAdd, adding, flash, onOpen }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [rows, setRows] = useState(null);
  const [busy, setBusy] = useState(false);
  const search = async (text) => {
    if (!text.trim()) return;
    setBusy(true);
    try { setRows((await api.get(`/api/mcp-registry?q=${encodeURIComponent(text.trim())}`)).results || []); }
    catch (err) { setRows([]); notify(t("mcp_find_failed"), "error", err.message); }
    finally { setBusy(false); }
  };
  const show = () => { setOpen(!open); if (!open && query.trim()) { setQ(query); search(query); } };
  const byName = new Map(Object.entries(servers || {}).map(([id, s]) => [s.name || id, id]));
  return (
    <section className="rounded-2xl border border-line bg-elev">
      <button type="button" onClick={show} aria-expanded={open} className="flex w-full items-center gap-2.5 px-4 py-3 text-start @md:px-5">
        <Search size={14} className="shrink-0 text-subtle" />
        <span className="min-w-0 flex-1"><span className="block text-[13px] font-medium">{t("mcp_find")}</span>
          <span className="mt-0.5 block text-xs leading-snug text-muted">{t("mcp_find_desc")}</span></span>
        <ChevronDown size={15} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <form onSubmit={(e) => { e.preventDefault(); search(q); }} className="flex gap-2 border-t border-line px-4 py-3.5 @md:px-5">
        <div className="relative min-w-0 flex-1">
          <Search size={14} className="pointer-events-none absolute start-2.5 top-1/2 -translate-y-1/2 text-subtle" />
          <input autoFocus className={`${inputCls} ps-8`} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("mcp_find_ph")} />
        </div>
        <Button variant="primary" disabled={busy || !q.trim()}>{busy ? <Loader2 size={14} className="animate-spin" /> : <Search size={14} />} {t("mcp_find_btn")}</Button>
      </form>}
      {open && rows && <div className="space-y-2 px-4 pb-4 @md:px-5">
        {rows.length === 0 && <div className="py-4 text-center text-[13px] text-muted">{t("mcp_find_none")}</div>}
        {rows.map((r, i) => {
          const runnable = !!(r.command || r.url);
          const sid = byName.get(r.name.slice(0, 60)) || byName.get(r.name);
          const s = sid ? servers[sid] : null;
          const key = r.url || r.name;
          const f = flash[key];
          return (
            <div key={i} className={`fade-in flex items-start gap-2.5 rounded-xl border border-line px-3 py-2.5 ${f === "ok" ? "mcp-glow" : f === "err" ? "mcp-shake" : ""}`}>
              <Logo src={r.icon_url} name={r.name.replace(/^@[^/]+\//, "")} size={34} />
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center gap-1.5 text-[13px] font-medium"><span className="break-all">{r.name}</span>
                  <span className="rounded bg-hover px-1 font-mono text-[10px] font-normal text-muted">{r.source}</span>
                  {r.stars ? <span className="text-[10.5px] font-normal text-subtle">★ {r.stars}</span> : null}</span>
                {r.description && <span className="mt-0.5 block text-xs leading-snug text-muted">{r.description}</span>}
                <span className="mt-0.5 block truncate font-mono text-[11px] text-subtle">{r.url || [r.command, ...(r.args || [])].join(" ") || r.homepage}</span>
                {(r.env?.length > 0 || r.auth) && <span className="mt-0.5 block text-[11px] text-warn">{[r.env?.length ? `env: ${r.env.join(", ")}` : "", r.auth].filter(Boolean).join(" · ")}</span>}
                {s && <button onClick={() => onOpen(sid)} className={`mt-1 inline-flex items-center gap-1 text-[11.5px] ${s.running ? "text-ok" : s.error && !s.needs_auth ? "text-danger" : s.enabled === false ? "text-muted" : "text-accent"} hover:underline`}>
                  {s.running ? <Check size={12} /> : s.needs_auth ? <LogIn size={12} /> : s.error ? <AlertTriangle size={12} /> : s.enabled === false ? null : <Loader2 size={12} className="animate-spin" />}
                  {statusText(t, s)}</button>}
              </span>
              {r.homepage && <a href={r.homepage} target="_blank" rel="noreferrer" title="README" className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-accent"><Globe size={14} /></a>}
              {runnable && (
                s ? <span className="mcp-pop grid h-7 w-7 place-items-center rounded-lg bg-ok/10 text-ok"><Check size={14} /></span>
                  : <button title={t("add")} aria-label={t("add")} disabled={adding === key} onClick={() => onAdd(r)}
                    className="grid h-7 w-7 place-items-center rounded-lg border border-line text-muted transition hover:border-accent hover:bg-accent hover:text-accent-fg active:scale-90 disabled:opacity-60">
                    {adding === key ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />}</button>
              )}
            </div>
          );
        })}
      </div>}
    </section>
  );
}

// ------------------------------------------------------------------------------------------------- my servers
// One line per server: what it is, how it is doing, and its switch. Everything else is one click away in its window.
function ServerRow({ id, s, item, state, waiting, flash, onOpen, onToggle, onSignIn, onCancel }) {
  const t = useT();
  const name = item?.label || s.name || id;
  const closed = s.google_closed && s.enabled !== false;
  const dot = closed ? "bg-warn" : { connected: "bg-ok", error: "bg-danger", signin: "bg-warn" }[state] || "bg-subtle";
  return (
    <li className={`flex items-center gap-3 px-4 py-2.5 @md:px-5 ${flash === "ok" ? "mcp-glow" : flash === "err" ? "mcp-shake" : ""}`}>
      <button type="button" onClick={onOpen} className={`flex min-w-0 flex-1 items-center gap-3 rounded-lg text-start outline-none focus-visible:ring-2 focus-visible:ring-accent ${state === "off" ? "opacity-60" : ""}`}>
        <Logo src={item?.icon_url || `/api/mcp-icon?sid=${id}`} name={name} size={34} />
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[13.5px] font-medium leading-tight"><span className="break-words">{name}</span>
            {s.managed && <span className="rounded-md bg-hover px-1.5 py-px text-[10.5px] font-normal text-muted">{t("mcpx_from_account")}</span>}
            {s.bundle && <span className="rounded-md bg-hover px-1.5 py-px text-[10.5px] font-normal text-muted">{t("mcpx_from_file")}</span>}</span>
          <span className="mt-1 flex items-start gap-1.5 text-[12px] leading-snug text-muted">
            {state === "starting" || waiting ? <Loader2 size={11} className="mt-0.5 shrink-0 animate-spin" /> : <span className={`mt-[5px] h-1.5 w-1.5 shrink-0 rounded-full ${dot}`} />}
            <span className="min-w-0">{closed ? t("mcpx_google_closed") : s.error && !s.needs_auth && !s.running ? t(`mcpx_err_${s.broken ? "broken" : s.error_kind || "other"}`) : statusText(t, s, waiting)}</span></span>
        </span>
      </button>
      {waiting ? <Button className="!px-2.5 !py-1 text-xs" onClick={onCancel}><X size={13} />{t("cancel")}</Button>
        : state === "signin" ? <Button variant="primary" className="!px-2.5 !py-1 text-xs" onClick={onSignIn}><LogIn size={13} />{t("mcp_signin")}</Button> : null}
      {!s.broken && <Toggle checked={s.enabled !== false} label={`${name}: ${t("mcpx_enabled")}`} onChange={onToggle} />}
    </li>
  );
}

// Where a service's sign-in page sends the browser back to. Few people need it: the address to register at a service, or
// the tunnel's https address instead of this computer's.
function Callback() {
  const t = useT();
  const [cb, setCb] = useState(null);
  const get = () => api.get("/api/connections/callbacks").then(setCb).catch(() => {});
  useEffect(() => { get(); const h = setInterval(get, 10000); return () => clearInterval(h); }, []);
  if (!cb) return <div className="grid h-16 place-items-center"><Loader2 size={16} className="animate-spin text-accent" /></div>;
  const tunnel = !!cb.tunnel && cb.choice !== "local";
  const choose = (id) => api.put("/api/connections/callbacks", { choice: id }).then(setCb).catch((e) => notify(e.message, "error"));
  return (
    <div className="space-y-2 px-4 py-3.5 @md:px-5">
      <div className="text-[13px] font-medium">{t("conn_cb_title")}</div>
      <p className="text-xs leading-snug text-muted">{t(cb.tunnel ? "conn_cb_desc_tunnel" : "conn_cb_desc_local")}</p>
      {cb.tunnel && <Segmented value={tunnel ? "auto" : "local"} onChange={choose} options={[{ id: "auto", label: t("conn_cb_tunnel") }, { id: "local", label: t("conn_cb_local") }]} />}
      {cb.items.map((x) => <div key={x.id} className="text-[11.5px]"><CopyCode text={x.url} /></div>)}
    </div>
  );
}

// ------------------------------------------------------------------------------------------------- the page
export default function McpPane() {
  const t = useT();
  const [servers, setServers] = useState(null);
  const [cat, setCat] = useState({ categories: [], servers: [] });
  const [conns, setConns] = useState(null);
  const [picked, setPicked] = useState(() => useStore.getState().mcpView || ""); // asked for by another page, else by what is there
  const [q, setQ] = useState("");
  const [catSel, setCatSel] = useState("");
  const [busy, setBusy] = useState({}); // id -> true while adding / restarting
  const [waiting, setWaiting] = useState({}); // id -> cancel() while a sign-in tab is open
  const [flash, setFlash] = useState({}); // id -> "ok" | "err" (one animation)
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState(null);
  const [modal, setModal] = useState(null); // "file" | "scan" | {key: id, reason}
  const [menu, setMenu] = useState(false);
  const [findAdding, setFindAdding] = useState("");
  const load = () => api.get("/api/mcp").then((r) => { setServers(r); return r; }).catch(() => { setServers((x) => x || {}); return {}; });
  const loadConns = () => api.get("/api/connections").then(setConns).catch(() => {});
  // Every change of a server or an account - made here, in another window, by the model, or a server that went down by
  // itself - arrives as a tick
  const mcpTick = useStore((s) => s.mcpTick || 0);
  useEffect(() => { load(); loadConns(); }, [mcpTick]);
  useEffect(() => {
    useStore.setState({ mcpView: null });
    api.get("/api/mcp-catalog").then(setCat).catch(() => {});
    api.post("/api/mcp-check").then(setServers).catch(() => {}); // the ones reached over HTTP: do they still answer?
    const onFocus = () => { load(); loadConns(); };
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, []);
  // only for a socket that is down: a server that is starting is followed until it runs or fails
  const starting = Object.values(servers || {}).some((s) => s.enabled !== false && !s.running && !s.error && !s.broken);
  useEffect(() => {
    if (!starting) return undefined;
    const h = setInterval(load, 2500);
    return () => clearInterval(h);
  }, [starting]);
  const open = useRef(waiting);
  open.current = waiting;
  useEffect(() => () => Object.values(open.current).forEach((c) => c?.()), []);
  const doFlash = (id, kind) => { setFlash((f) => ({ ...f, [id]: kind })); setTimeout(() => setFlash((f) => { const n = { ...f }; delete n[id]; return n; }), 1500); };
  const setB = (id, v) => setBusy((b) => { const n = { ...b }; if (v) n[id] = true; else delete n[id]; return n; });
  const [authUrls, setAuthUrls] = useState({}); // id -> the sign-in page (opened again from the row if a pop-up was blocked)
  const stopWaiting = (id) => {
    setWaiting((w) => { const n = { ...w }; delete n[id]; return n; });
    setAuthUrls((w) => { const n = { ...w }; delete n[id]; return n; });
  };
  const blocked = (id, tab, url) => {
    setAuthUrls((x) => ({ ...x, [id]: url }));
    if (!tab) notify(t("mcpx_popup_blocked"), "info");
  };
  const toConn = (kind) => useStore.setState({ settingsTab: "connections", connFocus: kind });

  // -------- sign-in of an MCP server: the tab is opened in the click, the button never locks
  const signIn = async (id, pre = null) => {
    if (servers?.[id]?.managed) { toConn(servers[id].managed); return; } // an account's server signs in with the account
    const w = pre || openAuthTab("about:blank", t("mcpx_signin_opening"));
    try {
      const { url } = await api.post(`/api/mcp/${id}/oauth`);
      const tab = sendAuthTab(w, url);
      blocked(id, tab, url);
      waiting[id]?.();
      const cancel = followAuth({
        win: tab,
        check: async () => {
          const all = await load();
          const s = all?.[id];
          if (s?.signin?.state === "error") return "error";
          return s?.signin?.state === "done" && (s.running || s.error) ? "done" : null;
        },
        onEnd: async (r) => {
          stopWaiting(id);
          const all = await load();
          const s = all?.[id];
          if (r === "done" && s?.running) { doFlash(id, "ok"); notify(t("mcpx_connected_n", { name: s.name || id, n: s.tools?.length || 0 }), "ok"); }
          else if (r === "error" || (r === "done" && s?.error)) { doFlash(id, "err"); notify(t("mcp_signin_failed"), "error", s?.signin?.error || s?.error || ""); }
          else if (r === "closed" || r === "timeout") notify(t("mcpx_signin_unfinished"), "info");
        },
      });
      setWaiting((x) => ({ ...x, [id]: cancel }));
    } catch (e) {
      try { w?.close(); } catch { /* */ }
      doFlash(id, "err");
      if (e.code === "mcp_oauth_key") { setDetail(null); setModal({ key: id, reason: e.message }); return; }
      notify(t("mcp_signin_failed"), "error", e.code === "mcp_oauth" && e.detail ? `${e.message}: ${e.detail}` : e.message);
    }
  };
  const cancelSignIn = (id) => { waiting[id]?.(); stopWaiting(id); api.del(`/api/mcp/${id}/oauth/pending`).catch(() => {}); };
  const during = async (id, fn) => { setB(id, true); try { await fn(); } catch (e) { notify(t("mcp_save_failed"), "error", e.message); } setB(id, false); load(); };
  const signOut = (id) => during(id, () => api.del(`/api/mcp/${id}/oauth`));
  const restart = (id) => during(id, () => api.post(`/api/mcp/${id}/restart`));

  // -------- add a ready connector: public at once; sign-in ones open their page in the same click
  const put = (id, body) => api.put(`/api/mcp/${id}`, { command: "", url: "", args: [], env: {}, headers: {}, enabled: true, ...body });
  // two packages can end in the same word ("a/mcp", "b/mcp"): the second one never takes the first one's place
  const freeId = (id) => { let x = id; for (let i = 2; servers?.[x]; i++) x = `${id.slice(0, 29)}-${i}`; return x; };
  const connect = async (p) => {
    if (isConn(p)) { toConn(p.kind); return; }
    if (p.auth === "header" || p.auth === "env") {
      setForm({ ...MCP_EMPTY, name: p.id, label: p.label, transport: p.transport, url: p.url || "", command: p.command || "", args: p.args || "",
        headers: p.auth === "header" ? p.hint || "" : "", env: (p.env || []).map((k) => `${k}=`).join("\n") });
      return;
    }
    const pre = p.auth === "oauth" ? openAuthTab("about:blank", t("mcpx_signin_opening")) : null;
    setB(p.id, true);
    try {
      const r = await put(p.id, { name: p.label, transport: p.transport, command: p.command || "", url: p.url || "", args: splitArgs(p.args || "") });
      await load();
      if (r?.needs_auth || (p.auth === "oauth" && !r?.running)) { setB(p.id, false); await signIn(p.id, pre); return; }
      try { pre?.close(); } catch { /* */ }
      if (r?.running) { doFlash(p.id, "ok"); notify(t("mcpx_connected_n", { name: p.label, n: r.tools?.length || 0 }), "ok"); }
      else if (r?.error) { doFlash(p.id, "err"); notify(t("mcpx_connect_failed", { name: p.label }), "error", r.error); }
    } catch (e) {
      try { pre?.close(); } catch { /* */ }
      doFlash(p.id, "err"); notify(t("mcp_save_failed"), "error", e.message);
    } finally { setB(p.id, false); }
  };

  // -------- a registry / npm result
  const addFound = async (r) => {
    const id = freeId(slug(r.name));
    const key = r.url || r.name;
    const env = (r.env || []).map((e) => `${e.split(" ")[0]}=`).join("\n");
    const init = { ...MCP_EMPTY, name: id, label: r.name.slice(0, 60), transport: r.url ? "http" : "stdio", url: r.url || "", command: r.command || "", args: (r.args || []).join(" "), env };
    if (env || /header/i.test(r.auth || "") || /smithery/.test(r.url || "")) { setForm(init); return; }
    const pre = r.url ? openAuthTab("about:blank", t("mcpx_signin_opening")) : null;
    setFindAdding(key);
    try {
      const s = await put(id, { name: r.name.slice(0, 60), transport: init.transport, command: init.command, url: init.url, args: r.args || [] });
      await load();
      if (s?.needs_auth) { setFindAdding(""); doFlash(key, "ok"); await signIn(id, pre); return; }
      try { pre?.close(); } catch { /* */ }
      if (s?.running) { doFlash(key, "ok"); notify(t("mcpx_connected_n", { name: r.name, n: s.tools?.length || 0 }), "ok"); }
      else if (s?.error) { doFlash(key, "err"); notify(t("mcpx_connect_failed", { name: r.name }), "error", s.error); }
      else doFlash(key, "ok");
    } catch (e) {
      try { pre?.close(); } catch { /* */ }
      doFlash(key, "err"); notify(t("mcp_save_failed"), "error", e.message);
    } finally { setFindAdding(""); }
  };

  // The switch moves in the click; the server's program starts or ends behind it
  const toggle = async (id, enabled) => {
    const s = servers[id];
    setServers((x) => ({ ...x, [id]: { ...x[id], enabled, running: false, error: null, needs_auth: false } }));
    try { await api.put(`/api/mcp/${id}`, { name: s.name, transport: s.transport, command: s.command, args: s.args, url: s.url, cwd: s.cwd || "", enabled }); }
    catch (e) { notify(t("mcp_save_failed"), "error", e.message); }
    load();
  };
  const remove = async (id) => {
    if (!(await useStore.getState().confirm({ title: t("mcp_remove"), message: t("mcp_remove_confirm", { name: servers?.[id]?.name || id }), danger: true }))) return;
    cancelSignIn(id);
    setDetail(null);
    try { await api.del(`/api/mcp/${id}`); } catch (e) { notify(t("mcp_save_failed"), "error", e.message); }
    load();
  };
  const edit = (id) => { const s = servers[id]; setForm({ ...MCP_EMPTY, ...s, id, args: (s.args || []).join(" "), env: "", headers: "" }); };

  // -------- what each connector shows
  const byId = useMemo(() => Object.fromEntries(cat.servers.map((p) => [p.id, p])), [cat]);
  // The accounts of Settings > Connections: one line each. Google's eight services share one sign-in, so they are one line.
  const accounts = useMemo(() => {
    const google = cat.servers.filter((p) => p.kind === "google");
    return [
      ...(google.length ? [{ id: "google", kind: "google", label: "Google Workspace", description: google.map((p) => p.label.replace(/^Google /, "")).join(", "), icon_url: "/api/mcp-icon?domain=workspace.google.com" }] : []),
      ...cat.servers.filter((p) => isConn(p) && p.kind !== "google"),
    ];
  }, [cat]);
  const items = useMemo(() => cat.servers.filter((p) => !p.test && !isConn(p)), [cat]);
  const stateOf = (id, s) => {
    if (busy[id]) return "busy";
    if (!s) return "";
    if (s.broken) return "error";
    if (s.enabled === false) return "off";
    if (s.running) return "connected";
    if (s.needs_auth) return "signin";
    if (s.error) return "error";
    return "starting";
  };
  const accState = (p) => { const c = conns?.[p.kind]; return !c?.connected ? "" : c.expired || c.tools?.state === "signin" ? "ended" : "account"; };
  const ql = q.trim().toLowerCase();
  const match = (p) => !ql || `${p.label} ${p.id} ${p.vendor || ""} ${descOf(p)} ${p.description || ""}`.toLowerCase().includes(ql);
  const shown = items.filter((p) => (!catSel || p.category === catSel) && match(p));
  const accShown = catSel ? [] : accounts.filter(match);
  const cats = cat.categories.filter((c) => items.some((p) => p.category === c));
  // six featured tiles (a full grid in two or three columns); the other featured ones stay in their category
  const featured = shown.filter((p) => p.featured).slice(0, 6);
  const top = new Set(featured.map((p) => p.id));
  const groups = !ql && !catSel
    ? [{ id: "featured", items: featured }, ...cats.map((c) => ({ id: c, items: shown.filter((p) => p.category === c && !top.has(p.id)) }))]
    : [{ id: "results", items: shown }];
  const all = Object.entries(servers || {}).sort(([, a], [, b]) => !!b.managed - !!a.managed); // the accounts' servers together, first
  const view = picked || (!servers || all.length ? "mine" : "store");
  const actionsFor = (id) => ({
    authUrl: authUrls[id], connect: () => byId[id] && connect(byId[id]), signIn: () => signIn(id), keyIn: () => { setDetail(null); setModal({ key: id }); }, cancelSignIn: () => cancelSignIn(id), signOut: () => signOut(id),
    toggle: (v) => toggle(id, v), restart: () => restart(id), edit: () => edit(id), remove: () => remove(id), manage: () => toConn(servers[id].managed),
  });
  const propsFor = (p) => (isConn(p)
    ? { item: p, state: accState(p), onOpen: () => toConn(p.kind), onConnect: () => toConn(p.kind), onSignIn: () => toConn(p.kind) }
    : { item: p, state: stateOf(p.id, servers?.[p.id]), waiting: !!waiting[p.id], authUrl: authUrls[p.id], flash: flash[p.id],
      onOpen: () => setDetail(p.id), onConnect: () => connect(p), onSignIn: () => signIn(p.id), onCancel: () => cancelSignIn(p.id) });
  const rowFor = (p) => <ConnectorRow key={p.id} {...propsFor(p)} />;
  const countIn = (c) => items.filter((p) => p.category === c).length;
  const head = (title, desc, n) => (
    <div className="mb-2.5 flex items-end justify-between gap-3">
      <div className="min-w-0"><h4 className="text-[13.5px] font-semibold">{t(title)}</h4><p className="mt-0.5 text-[12px] text-muted">{t(desc)}</p></div>
      {n != null && <span className="shrink-0 text-[11.5px] tabular-nums text-subtle">{t("mcpx_n_connectors", { n })}</span>}
    </div>
  );
  const added = (id, r) => { doFlash(id, r?.running ? "ok" : "err"); if (r?.running) notify(t("mcpx_connected_n", { name: r.name || id, n: r.tools?.length || 0 }), "ok"); };

  return (
    <div className="space-y-4">
      <div>
        <Segmented value={view} onChange={setPicked} options={[
          { id: "mine", label: `${t("mcpx_tab_mine")}${all.length ? ` · ${all.length}` : ""}` },
          { id: "store", label: t("mcpx_tab_add") },
          { id: "server", label: t("mcpx_tab_share") }]} />
        <p className="mt-2 px-1 text-[12.5px] leading-snug text-muted">{t(`mcpx_tab_${view === "server" ? "share" : view === "store" ? "add" : "mine"}_desc`)}</p>
      </div>

      {view === "mine" && (
        <section className="rounded-2xl border border-line bg-elev">
          {servers == null && <div className="grid h-20 place-items-center"><Loader2 size={16} className="animate-spin text-accent" /></div>}
          {servers && !all.length && <div className="space-y-3 px-4 py-8 text-center text-[13px] text-muted"><p>{t("mcpx_none_connected")}</p>
            <Button variant="primary" onClick={() => setPicked("store")}><Plus size={14} />{t("mcpx_tab_add")}</Button></div>}
          {all.length > 0 && <ul className="divide-y divide-line">
            {all.map(([id, s]) => (
              <ServerRow key={id} id={id} s={s} item={byId[id]} state={stateOf(id, s)} waiting={!!waiting[id]} flash={flash[id]}
                onOpen={() => setDetail(id)} onToggle={(v) => toggle(id, v)} onSignIn={() => signIn(id)} onCancel={() => cancelSignIn(id)} />
            ))}
          </ul>}
        </section>
      )}
      {view === "mine" && all.length > 0 && <div className="flex gap-2 px-1 text-xs leading-snug text-muted"><Info size={14} className="mt-0.5 shrink-0" />{t("mcp_safety")}</div>}

      {view === "store" && (
        <>
          <section className="rounded-2xl border border-line bg-elev">
            <div className="space-y-2.5 border-b border-line px-4 py-3.5 @md:px-5">
              <div className="flex flex-wrap gap-2">
                <div className="relative min-w-[200px] flex-1">
                  <Search size={14} className="pointer-events-none absolute start-2.5 top-1/2 -translate-y-1/2 text-subtle" />
                  <input className={`${inputCls} ps-8`} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("mcpx_search")} />
                </div>
                <div className="relative">
                  <Button onClick={() => setMenu(!menu)}><Plus size={14} />{t("mcpx_add_own")}<ChevronDown size={13} /></Button>
                  {menu && (
                    <Popover onClose={() => setMenu(false)} className="end-0 top-full mt-1 w-72">
                      <MenuItem icon={Plug} label={t("mcpx_add_custom")} desc={t("mcpx_add_custom_desc")} onClick={() => { setMenu(false); setForm({ ...MCP_EMPTY }); }} />
                      <MenuItem icon={FileArchive} label={t("mcpx_add_file")} desc={t("mcpx_add_file_desc")} onClick={() => { setMenu(false); setModal("file"); }} />
                      <MenuItem icon={Radar} label={t("mcpx_scan")} desc={t("mcpx_scan_short")} onClick={() => { setMenu(false); setModal("scan"); }} />
                    </Popover>
                  )}
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5" role="tablist">
                {["", ...cats].map((c) => (
                  <button key={c || "all"} role="tab" aria-selected={catSel === c} onClick={() => setCatSel(c)}
                    className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition-colors ${catSel === c ? "border-accent/50 bg-accent-soft font-medium text-accent" : "border-line text-muted hover:bg-hover hover:text-fg"}`}>
                    {t(c ? `mcp_cat_${c}` : "mcp_cat_all")}
                    {c && <span className={`tabular-nums ${catSel === c ? "text-accent/70" : "text-subtle"}`}>{countIn(c)}</span>}</button>
                ))}
              </div>
            </div>
            <div className="space-y-6 px-4 py-4 @md:px-5 @md:py-5">
              {shown.length + accShown.length === 0 && <div className="py-8 text-center text-[13px] text-muted">{t("mcp_find_none")}</div>}
              {accShown.length > 0 && <div>{!ql && head("mcpx_accounts", "mcpx_accounts_desc")}
                <ConnectorGrid count={accShown.length}>{accShown.map(rowFor)}</ConnectorGrid></div>}
              {groups.filter((g) => g.items.length).map((g) => (
                <div key={g.id}>
                  {g.id !== "results" && head(g.id === "featured" ? "mcpx_featured" : `mcp_cat_${g.id}`, `mcpx_catdesc_${g.id}`, g.id === "featured" ? null : g.items.length)}
                  {g.id === "featured"
                    ? <div className="grid gap-3 @xl:grid-cols-2 @4xl:grid-cols-3">{g.items.map((p) => <FeaturedTile key={p.id} {...propsFor(p)} />)}</div>
                    : <ConnectorGrid count={g.items.length} short={g.id !== "results"}>{g.items.map(rowFor)}</ConnectorGrid>}
                </div>
              ))}
            </div>
          </section>
          <McpFind query={q} servers={servers} onAdd={addFound} adding={findAdding} flash={flash} onOpen={setDetail} />
          <section className="rounded-2xl border border-line bg-elev"><Advanced desc={t("conn_cb_title")}><Callback /></Advanced></section>
        </>
      )}

      {view === "server" && <McpServerPanel />}

      {detail && (servers?.[detail] || byId[detail]) && (
        <McpDetail id={detail} item={byId[detail]} s={servers?.[detail]} waiting={!!waiting[detail]}
          busy={!!busy[detail]} actions={actionsFor(detail)} onClose={() => setDetail(null)} />
      )}
      {form && <McpForm init={form} taken={(id) => !!servers?.[id]} onClose={() => setForm(null)} onSaved={async (id, r) => {
        setForm(null); const now = await load(); if (view === "store" && !byId[id]) setPicked("mine");
        if (r?.needs_auth || now?.[id]?.needs_auth) signIn(id);
        else if (r?.error) setDetail(id); else added(id, r);
      }} />}
      {modal === "file" && <McpBundle onClose={() => setModal(null)} onScan={() => setModal("scan")} onInstalled={(id, r) => {
        setModal(null); load(); setPicked("mine"); added(id, r);
        if (!r?.running) setDetail(id);
      }} />}
      {modal === "scan" && <McpLocalScan freeId={freeId} installedUrls={new Set(all.map(([, s]) => s.url).filter(Boolean))} onClose={() => setModal(null)} onAdded={(id, r) => {
        load(); added(id, r);
        if (r?.needs_auth) signIn(id); else if (r?.error) { setModal(null); setDetail(id); }
      }} />}
      {modal?.key && <McpKeyForm id={modal.key} name={servers?.[modal.key]?.name || modal.key} reason={modal.reason} onClose={() => { setModal(null); load(); }}
        onSignIn={(pre) => { const id = modal.key; setModal(null); signIn(id, pre); }}
        onSaved={(r) => { const id = modal.key; setModal(null); load(); added(id, r); }} />}
    </div>
  );
}
