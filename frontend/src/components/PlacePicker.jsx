import { memo, useCallback, useEffect, useState } from "react";
import {
  AlertTriangle, ArrowUp, Check, ChevronDown, CircleStop, Cloud, Copy, ExternalLink, File, Folder, FolderPlus, KeyRound, Laptop, Loader2,
  Plus, RefreshCw, Server, Settings2, ShieldQuestion, Terminal, Trash2, Waypoints,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, MenuItem, MenuSep, Modal, Popover, inputCls } from "./ui";

// Where the commands of a chat (or of all chats of a project) run: this computer, a Linux of WSL, a machine over SSH, a
// GitHub Codespace, a machine behind a dev tunnel (backend/app/places.py). The same button on the new-chat screen, in the
// message box and in Settings > MCP.

const LOOK = {
  local: [Laptop, "bg-slate-500/15 text-slate-500"], wsl: [Terminal, "bg-orange-500/15 text-orange-500"],
  ssh: [Server, "bg-sky-500/15 text-sky-500"], codespace: [Cloud, "bg-violet-500/15 text-violet-500"],
  tunnel: [Waypoints, "bg-teal-500/15 text-teal-500"],
};
const LOCAL = { id: "local", kind: "local", name: "" };
const on = (s) => /^(running|available)$/i.test(s || "");

function useOwner(mcp) {
  const sid = useStore((s) => s.sessionId);
  const projectId = useStore((s) => (s.scope === "project" ? s.projectId : null));
  if (mcp) return { q: "sid=mcp-server", body: { sid: "mcp-server" }, project: false };
  if (sid) return { q: `sid=${sid}`, body: { sid }, project: !!projectId };
  return projectId ? { q: `project_id=${projectId}`, body: { project_id: projectId }, project: true } : { q: "", body: null, project: false };
}

export const PlaceButton = memo(function PlaceButton({ look = "bar", mcp = false }) {
  const t = useT();
  const { q, body, project } = useOwner(mcp);
  const pending = useStore((s) => s.pendingPlace); // a chat that does not exist yet
  const tick = useStore((s) => s.placeTick);
  const [cur, setCur] = useState(LOCAL);
  const [open, setOpen] = useState(false);
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState("");
  const [dialog, setDialog] = useState(null); // {kind: add | tunnel | trust | key | folder | manage | codespaces}
  useEffect(() => {
    if (!q) return void setCur(pending || LOCAL);
    let live = true;
    api.get(`/api/places/current?${q}`).then((c) => live && setCur(c)).catch(() => {});
    return () => { live = false; };
  }, [q, pending, tick]);

  const load = useCallback(async (fresh = false) => {
    try {
      const d = await api.get(`/api/places?cloud=false&${q}`);
      setData((x) => ({ ...d, places: [...d.places, ...(x?.places || []).filter((p) => p.kind === "codespace" && !d.places.some((y) => y.id === p.id))], codespaces: x?.codespaces || d.codespaces }));
      setData(await api.get(`/api/places?fresh=${fresh}&${q}`)); // GitHub answers later
    } catch (e) { useStore.getState().notify(t("place_failed"), "error", e.message); }
  }, [q, t]);
  const [at, setAt] = useState(null);
  const toggle = (e) => {
    if (!open) load();
    // On the new-chat page the menu hangs over the page: inside its scroller it made the page scroll.
    const r = e.currentTarget.getBoundingClientRect();
    const room = Math.min(540, innerHeight - 16); // in a low window it moves up instead of showing two rows
    setAt(look === "hero" ? { position: "fixed", top: Math.min(r.bottom + 8, innerHeight - 8 - room), left: Math.max(8, r.left + r.width / 2 - 175), maxHeight: room } : undefined);
    setOpen(!open);
  };

  const failed = (e, place, dir) => {
    if (e.code === "place_hostkey") return setDialog({ kind: "trust", place, dir, keys: e.data?.keys || [] });
    if (e.code === "place_auth") return setDialog({ kind: "key", place: { ...place, host: e.data?.host || place.host }, dir });
    setDialog(null);
    useStore.getState().notify(e.message, "error", e.detail !== e.message ? e.detail : place?.name);
  };
  // Reached first (a stopped Linux or codespace starts now), then chosen: a place that does not answer never becomes the chat's.
  // On a machine elsewhere the files there are shown next, and nothing is copied until the folder is chosen (picked).
  const choose = async (place, dir = "", trust = false, picked = false) => {
    setBusy(place.id);
    try {
      if (place.id !== "local" && !picked) {
        const r = await api.post("/api/places/check", { id: place.id, trust });
        if (!dir && !mcp && place.kind !== "wsl") return setDialog({ kind: "folder", place: { ...place, dir: r.dir || "" }, connected: true });
      }
      if (body) {
        const r = await api.put("/api/places", { ...body, id: place.id, dir });
        setCur(r.current);
        const n = r.files && (r.files.sent || r.files.got) ? t("place_synced", { sent: r.files.sent, got: r.files.got }) : "";
        useStore.getState().notify(t("place_now", { name: place.id === "local" ? t("this_computer") : place.name }), "ok", [r.folder, n].filter(Boolean).join(" · ") || undefined);
      } else useStore.setState({ pendingPlace: place.id === "local" ? null : { ...place, dir } });
      useStore.setState((s) => ({ placeTick: s.placeTick + 1 }));
      setDialog(null);
      setOpen(false);
    } catch (e) { failed(e, place, dir); } finally { setBusy(""); }
  };

  const [Icon] = LOOK[cur.kind] || LOOK.local;
  const label = cur.id === "local" ? t("this_computer") : cur.name;
  const far = cur.id !== "local" && cur.kind !== "wsl";
  const hero = look === "hero";
  const rows = data?.places || [];
  const row = (p) => {
    const [I, color] = LOOK[p.kind];
    return (
      <MenuItem key={p.id} icon={I} color={color} label={p.id === "local" ? t("this_computer") : p.name} onClick={() => !busy && (p.id === cur.id ? setOpen(false) : choose(p))}
        desc={[p.id === "local" && t("place_local_desc"), p.kind === "wsl" && t("place_wsl_desc"), p.kind === "ssh" && "SSH", p.kind === "tunnel" && "Dev Tunnel", p.detail, p.kind !== "wsl" && p.os].filter(Boolean).join(" · ")}
        right={busy === p.id ? <span className="flex shrink-0 items-center gap-1 text-[11.5px] text-muted"><Loader2 size={13} className="animate-spin" />{t("place_connecting")}</span>
          : <span className="mt-0.5 flex shrink-0 items-center gap-2 text-[11.5px] text-subtle">
            {p.state && <span className="flex items-center gap-1"><i className={`h-1.5 w-1.5 rounded-full ${on(p.state) ? "bg-ok" : "bg-active"}`} />{t(on(p.state) ? "place_running" : "place_stopped")}</span>}
            {p.id === cur.id && <Check size={15} className="text-accent" />}
          </span>} />
    );
  };
  return (
    <div className="relative text-start">
      <button onClick={toggle} aria-haspopup="menu" aria-expanded={open} title={`${t("place_title")} ${label}`}
        className={hero ? "flex max-w-[70vw] items-center gap-1.5 rounded-full border border-line bg-elev px-3.5 py-1.5 text-[13px] font-medium shadow-sm transition hover:bg-hover"
          : look === "card" ? "flex items-center gap-1.5 rounded-xl border border-line bg-elev px-3 py-1.5 text-[13px] font-medium hover:bg-hover"
          : `flex h-8 max-w-[190px] shrink-0 items-center gap-1 whitespace-nowrap rounded-full px-2 text-[13px] hover:bg-hover @xl:px-2.5 ${cur.id === "local" ? "text-muted" : "text-accent"}`}>
        <Icon size={hero ? 14 : 15} className="shrink-0" />
        <span className={hero || look === "card" ? "truncate" : `truncate ${cur.id === "local" ? "hidden @3xl:inline" : "hidden max-w-[130px] @md:inline"}`}>{label}</span>
        <ChevronDown size={13} className={`shrink-0 text-subtle ${look === "bar" ? "hidden @min-[430px]:block" : ""}`} />
      </button>
      {open && (
        <Popover onClose={() => !dialog && setOpen(false)} style={at}
          className={`flex w-[min(350px,calc(100vw-16px))] flex-col text-start ${look === "bar" ? "bottom-full start-0 mb-2" : hero ? "" : "start-0 top-full mt-2"}`}>
          <div className="flex items-start gap-2 px-2.5 pb-1 pt-1.5">
            <div className="min-w-0 flex-1">
              <div className="text-xs font-medium text-subtle">{t("place_title")}</div>
              <div className="text-[11.5px] leading-snug text-subtle">{t(mcp ? "place_for_mcp" : project ? "place_for_project" : "place_for_chat")}</div>
            </div>
            <button onClick={() => { setData(null); load(true); }} title={t("refresh")} className="rounded-lg p-1 text-subtle hover:bg-hover hover:text-fg"><RefreshCw size={13} /></button>
          </div>
          <div className={hero ? "min-h-0 flex-1 overflow-y-auto" : "max-h-[min(340px,42vh)] overflow-y-auto"}>
            {[["place_group_here", [LOCAL, ...rows.filter((p) => p.kind === "wsl")]], ["place_group_far", rows.filter((p) => p.kind === "ssh" || p.kind === "tunnel")],
              ["place_group_cloud", rows.filter((p) => p.kind === "codespace")]].map(([g, list]) => !!list.length && (
              <div key={g} role="group" aria-label={t(g)}><div className="px-2.5 pb-0.5 pt-2 text-[11px] font-semibold text-subtle">{t(g)}</div>{list.map(row)}</div>
            ))}
            {!data && <div className="flex items-center gap-2 px-3 py-2 text-xs text-subtle"><Loader2 size={13} className="animate-spin" />{t("place_searching")}</div>}
          </div>
          {far && !mcp && <><MenuSep /><MenuItem icon={Folder} label={t("place_folder")} desc={cur.folder || cur.dir || t("place_folder_auto")} onClick={() => setDialog({ kind: "folder", place: cur })} /></>}
          <MenuSep />
          {data && <MenuItem icon={Cloud} label="GitHub Codespaces…" onClick={() => setDialog({ kind: "codespaces" })} />}
          <MenuItem icon={Server} label={t("place_add_ssh")} onClick={() => setDialog({ kind: "add", type: "ssh" })} />
          <MenuItem icon={Waypoints} label={t("place_add_tunnel")} onClick={() => setDialog({ kind: "tunnel" })} />
          {rows.some((p) => p.saved) && <MenuItem icon={Settings2} label={t("place_manage")} onClick={() => setDialog({ kind: "manage" })} />}
        </Popover>
      )}
      {dialog?.kind === "add" && <AddPlace busy={!!busy} onClose={() => setDialog(null)} onAdded={(p) => { load(); choose(p); }} />}
      {dialog?.kind === "tunnel" && <Tunnel busy={!!busy} onClose={() => setDialog(null)} onAdded={(p) => { load(); choose(p); }} />}
      {dialog?.kind === "key" && <GiveKey {...dialog} onClose={() => setDialog(null)} onDone={(p) => { load(); choose(p, dialog.dir); }} />}
      {dialog?.kind === "trust" && <Trust {...dialog} busy={!!busy} onClose={() => setDialog(null)} onYes={() => choose(dialog.place, dialog.dir, true)} />}
      {dialog?.kind === "folder" && <PlaceFolder place={dialog.place} connected={dialog.connected} busy={!!busy} onClose={() => setDialog(null)} onPick={(dir) => choose(dialog.place, dir, false, true)} />}
      {dialog?.kind === "manage" && <Manage rows={rows.filter((p) => p.saved)} onClose={() => setDialog(null)} onAdd={() => setDialog({ kind: "add", type: "ssh" })}
        onRemoved={() => { load(); useStore.setState((s) => ({ placeTick: s.placeTick + 1 })); }} />}
      {dialog?.kind === "codespaces" && <Codespaces info={data?.codespaces} rows={rows.filter((p) => p.kind === "codespace")} busy={busy} onClose={() => setDialog(null)} onRetry={() => load(true)} onPick={choose} />}
    </div>
  );
});

function Field({ label, hint, ...p }) {
  return (
    <label className="block">
      <span className="mb-1 block text-[12px] font-medium text-muted">{label}</span>
      <input spellCheck={false} autoCapitalize="off" autoComplete="off" {...p} className={inputCls} />
      {hint && <span className="mt-1 block text-[11.5px] leading-snug text-subtle">{hint}</span>}
    </label>
  );
}

function AddPlace({ busy, onClose, onAdded }) {
  const t = useT();
  const [f, setF] = useState({ host: "", name: "", port: "", identity: "", dir: "" });
  const [err, setErr] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault();
    try { onAdded(await api.post("/api/places", { ...f, kind: "ssh", port: Number(f.port) || 0 })); } catch (x) { setErr(x.detail || x.message); }
  };
  return (
    <Modal title={t("place_add_ssh").replace(/…$/, "")} onClose={onClose}
      footer={<><Button onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" form="place-add" type="submit" disabled={busy || !f.host.trim()}>{busy && <Loader2 size={14} className="animate-spin" />}{t("place_connect")}</Button></>}>
      <form id="place-add" onSubmit={save} className="space-y-3">
        <Field autoFocus label={t("place_host")} placeholder="onur@192.168.1.20" value={f.host} onChange={set("host")} hint={t("place_host_hint")} />
        <Field label={t("name")} placeholder={f.host} value={f.name} onChange={set("name")} />
        <details className="group rounded-xl border border-line px-3 py-2">
          <summary className="cursor-pointer list-none text-[12.5px] font-medium text-muted">{t("place_more")}<ChevronDown size={13} className="ms-1 inline transition group-open:rotate-180" /></summary>
          <div className="mt-3 space-y-3">
            <Field label={t("place_port")} inputMode="numeric" placeholder="22" value={f.port} onChange={set("port")} />
            <Field label={t("place_key")} placeholder="~/.ssh/id_ed25519" value={f.identity} onChange={set("identity")} />
            <Field label={t("place_base")} placeholder="~/aiiq" value={f.dir} onChange={set("dir")} />
          </div>
        </details>
        <p className="flex items-start gap-1.5 text-[12px] leading-snug text-muted"><KeyRound size={13} className="mt-0.5 shrink-0" />{t("place_password_later")}</p>
        {err && <p className="text-[12.5px] text-danger">{err}</p>}
      </form>
    </Modal>
  );
}

// The machine knows no key of this computer: its password once (the app puts a key there), a key file, or the public key by hand.
function GiveKey({ place, onClose, onDone }) {
  const t = useT();
  const at = (place.host || "").includes("@");
  const [f, setF] = useState({ user: at ? place.host.split("@")[0] : place.kind === "tunnel" ? place.host || "" : "", password: "", identity: "" });
  const [way, setWay] = useState("password");
  const [pub, setPub] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => { if (way === "hand" && !pub) api.get("/api/places/key").then((r) => setPub(r.key)).catch((e) => setErr(e.detail || e.message)); }, [way, pub]);
  const go = async (e) => {
    e.preventDefault();
    setBusy(true); setErr("");
    try { onDone(await api.post("/api/places/key", { id: place.id, user: f.user, password: way === "password" ? f.password : "", identity: way === "file" ? f.identity : "" })); }
    catch (x) { setErr(x.message); setBusy(false); }
  };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal title={`${t("place_key_title")} · ${place.name}`} onClose={onClose}
      footer={<><Button onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" form="place-key" type="submit" disabled={busy || !f.user.trim() || (way === "password" && !f.password) || (way === "file" && !f.identity.trim())}>{busy && <Loader2 size={14} className="animate-spin" />}{t("place_connect")}</Button></>}>
      <form id="place-key" onSubmit={go} className="space-y-3">
        <div className="flex gap-1 rounded-xl bg-hover p-1 text-[12.5px] font-medium">
          {["password", "file", "hand"].map((w) => (
            <button key={w} type="button" onClick={() => { setWay(w); setErr(""); }} className={`flex-1 rounded-lg px-2 py-1.5 ${way === w ? "bg-elev shadow-sm" : "text-muted hover:text-fg"}`}>{t(`place_way_${w}`)}</button>
          ))}
        </div>
        <p className="text-[12.5px] leading-snug text-muted">{t(`place_way_${way}_text`)}</p>
        <Field label={t("place_user")} hint={t("place_user_hint")} placeholder="root" value={f.user} onChange={set("user")} autoFocus={!at} />
        {way === "password" && <Field label={t("place_password")} type="password" value={f.password} onChange={set("password")} autoFocus={at} />}
        {way === "file" && <Field label={t("place_key")} placeholder="~/.ssh/id_ed25519" value={f.identity} onChange={set("identity")} />}
        {way === "hand" && (pub ? <Code text={pub} /> : <Loader2 size={15} className="animate-spin text-subtle" />)}
        {err && <p className="flex items-start gap-1.5 text-[12.5px] text-danger"><AlertTriangle size={14} className="mt-0.5 shrink-0" />{err}</p>}
      </form>
    </Modal>
  );
}

// Signing in on GitHub's own page with a one-time code; done is called when GitHub has confirmed it.
function SignIn({ what, label, onDone }) {
  const t = useT();
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const start = async () => {
    setBusy(true); setErr("");
    try { setD(await api.post("/api/places/login", { what })); } catch (e) { setErr(e.detail || e.message); } finally { setBusy(false); }
  };
  useEffect(() => {
    if (!d) return;
    const timer = setInterval(async () => {
      const r = await api.get(`/api/places/login?what=${what}`).catch(() => null);
      if (!r || r.state === "waiting") return;
      clearInterval(timer);
      setD(null);
      if (r.state === "done") onDone(); else setErr(r.detail || t("place_login_failed"));
    }, 2000);
    return () => { clearInterval(timer); };
  }, [d]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { api.post("/api/places/login/stop", { what }).catch(() => {}); }, [what]);
  return (
    <div className="space-y-2">
      {!d ? <Button variant="primary" onClick={start} disabled={busy}>{busy && <Loader2 size={14} className="animate-spin" />}{label}</Button> : (
        <Note>
          <p>{t("place_login_code")}</p>
          <Code text={d.code} />
          <a href={d.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-accent hover:underline">{t("place_login_open")}<ExternalLink size={12} /></a>
          <p className="flex items-center gap-1.5"><Loader2 size={13} className="animate-spin" />{t("place_login_wait")}</p>
        </Note>
      )}
      {err && <p className="text-[12.5px] text-danger">{err}</p>}
    </div>
  );
}

const Step = ({ n, done, title, children }) => (
  <div className="flex gap-3">
    <span className={`mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] font-semibold ${done ? "bg-ok/15 text-ok" : "bg-hover text-muted"}`}>{done ? <Check size={12} /> : n}</span>
    <div className="min-w-0 flex-1 space-y-2"><div className="text-[13px] font-medium">{title}</div>{children}</div>
  </div>
);

// A missing program: one button on Windows, the command for the other systems.
function Install({ what, command, onDone }) {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const go = async () => {
    setBusy(true); setErr("");
    try { await api.post("/api/places/install", { what }); onDone(); } catch (e) { setErr(e.detail || e.message); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-2">
      {/Windows/.test(navigator.userAgent) && <Button type="button" variant="primary" onClick={go} disabled={busy}>{busy && <Loader2 size={14} className="animate-spin" />}{t("place_install")}</Button>}
      <Code text={command} />
      {err && <p className="text-[12.5px] text-danger">{err}</p>}
    </div>
  );
}

// The line for the other computer: the app made the tunnel, the token may only host it (24 hours), so no sign-in there.
const OTHER = {
  Linux: (id, tok) => `curl -sL https://aka.ms/DevTunnelCliInstall | bash; [ -x /usr/sbin/sshd ] || sudo apt-get install -y openssh-server; whoami; ~/bin/devtunnel host ${id} --access-token ${tok}`,
  macOS: (id, tok) => `curl -sL https://aka.ms/DevTunnelCliInstall | bash; sudo systemsetup -setremotelogin on; whoami; ~/bin/devtunnel host ${id} --access-token ${tok}`,
  Windows: (id, tok) => `Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0; Set-Service sshd -StartupType Automatic; Start-Service sshd; winget install -e --id Microsoft.devtunnel --accept-source-agreements --accept-package-agreements; $env:USERNAME; & (Get-ChildItem "$env:LOCALAPPDATA\\Microsoft\\WinGet\\Packages\\Microsoft.devtunnel*\\devtunnel.exe")[0].FullName host ${id} --access-token ${tok}`,
};

function Tunnel({ busy, onClose, onAdded }) {
  const t = useT();
  const [d, setD] = useState(null);
  const [os, setOs] = useState("Linux");
  const [f, setF] = useState({ tunnel: "", host: "" });
  const [err, setErr] = useState("");
  const [line, setLine] = useState(null);
  const [making, setMaking] = useState(false);
  const make = async () => {
    setMaking(true);
    try { setLine(await api.post("/api/places/tunnels/line", {})); setErr(""); } catch (x) { setErr(x.detail || x.message); } finally { setMaking(false); }
  };
  const load = useCallback(() => api.get("/api/places/tunnels").then((r) => { setD(r); setErr(""); }).catch((e) => setErr(e.detail || e.message)), []);
  useEffect(() => { load(); }, [load]);
  const st = d?.state;
  // The tunnel appears here by itself once it is open over there.
  useEffect(() => {
    if (st !== "ok" || busy) return;
    const timer = setInterval(load, 6000);
    return () => clearInterval(timer);
  }, [st, busy, load]);
  const live = (d?.list || []).filter((x) => x.on);
  const picked = f.tunnel || (line && live.some((x) => x.id === line.id) ? line.id : live.length === 1 ? live[0].id : "");
  const row = (d?.list || []).find((x) => x.id === picked);
  const save = async (e) => {
    e.preventDefault();
    try { onAdded(await api.post("/api/places", { kind: "tunnel", tunnel: picked, host: f.host, name: row?.name || picked })); } catch (x) { setErr(x.detail || x.message); }
  };
  return (
    <Modal title={t("place_add_tunnel").replace(/…$/, "")} onClose={onClose}
      footer={<><Button onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" form="place-tunnel" type="submit" disabled={busy || st !== "ok" || !row?.on || d.here || !f.host.trim()}>{busy && <Loader2 size={14} className="animate-spin" />}{t("place_connect")}</Button></>}>
      <form id="place-tunnel" onSubmit={save} className="space-y-4">
        <p className="text-[12.5px] leading-snug text-muted">{t("place_tunnel_text")}</p>
        {!d && !err && <div className="flex items-center gap-2 text-[12.5px] text-subtle"><Loader2 size={14} className="animate-spin" />{t("place_searching")}</div>}
        {d && <>
          <Step n={1} done={st === "ok"} title={st === "ok" && d.user ? t("place_tunnel_signed", { user: d.user }) : t("place_tunnel_here")}>
            {st === "missing" && <Install what="tunnel" command="winget install Microsoft.devtunnel" onDone={load} />}
            {st === "signin" && <SignIn what="tunnel" label={t("place_login_github")} onDone={load} />}
          </Step>
          <Step n={2} done={live.length > 0 && !d.here} title={t("place_tunnel_there")}>
            <p className="text-[12.5px] leading-snug text-muted">{t("place_tunnel_other")}</p>
            {!line && <Button onClick={make} disabled={making || st !== "ok"}>{making ? <Loader2 size={14} className="animate-spin" /> : <Waypoints size={14} />}{t("place_tunnel_make")}</Button>}
            {line && <>
              <div className="flex w-fit gap-1 rounded-lg bg-hover p-0.5 text-[12px] font-medium">
                {Object.keys(OTHER).map((k) => <button key={k} type="button" onClick={() => setOs(k)} className={`rounded-md px-2.5 py-1 ${os === k ? "bg-elev shadow-sm" : "text-muted hover:text-fg"}`}>{k}</button>)}
              </div>
              {os === "Windows" && <p className="text-[12px] text-subtle">{t("place_tunnel_admin")}</p>}
              <Code clamp text={OTHER[os](line.id, line.token)} />
              <p className="text-[12px] leading-snug text-subtle">{t("place_tunnel_valid")}</p>
            </>}
            {d.here && <p className="flex items-start gap-1.5 rounded-lg bg-warn/10 px-2.5 py-2 text-[12.5px] leading-snug"><AlertTriangle size={14} className="mt-0.5 shrink-0 text-warn" />{t("err_place_tunnelself")}</p>}
          </Step>
          <Step n={3} title={t("place_tunnel_step4")}>
            {st === "ok" && !live.length && <p className="flex items-center gap-2 text-[12.5px] text-subtle"><Loader2 size={13} className="animate-spin" />{t("place_tunnel_wait")}</p>}
            {st === "ok" && d.list.length > 0 && (
              <div className="max-h-40 space-y-1 overflow-y-auto">
                {d.list.map((x) => (
                  <button key={x.id} type="button" disabled={!x.on} onClick={() => setF({ ...f, tunnel: x.id })} className={`flex w-full items-center gap-2 rounded-lg border px-2.5 py-2 text-start text-[13px] disabled:opacity-50 ${picked === x.id ? "border-accent bg-accent/5" : "border-line hover:bg-hover"}`}>
                    <Waypoints size={14} className="shrink-0 text-teal-500" /><span className="min-w-0 flex-1 truncate">{x.name}{x.name !== x.id && <span className="text-subtle"> · {x.id}</span>}</span>
                    <span className="flex shrink-0 items-center gap-1 text-[11.5px] text-subtle"><i className={`h-1.5 w-1.5 rounded-full ${x.on ? "bg-ok" : "bg-active"}`} />{t(x.on ? "place_tunnel_on" : "place_tunnel_off")}</span>
                  </button>
                ))}
              </div>
            )}
            <Field label={t("place_user")} hint={t("place_user_hint")} placeholder="root" value={f.host} onChange={(e) => setF({ ...f, host: e.target.value })} disabled={st !== "ok"} />
          </Step>
        </>}
        {(err || d?.detail) && <p className="text-[12.5px] text-danger">{err || d.detail}</p>}
      </form>
    </Modal>
  );
}

const Note = ({ children }) => <div className="space-y-2 rounded-xl border border-line bg-hover/50 px-3 py-2.5 text-[12.5px] leading-snug text-muted">{children}</div>;

function Code({ text, clamp }) {
  const t = useT();
  const copy = () => navigator.clipboard.writeText(text).then(() => useStore.getState().notify(t("copied"), "ok")).catch(() => {});
  return (
    <div className="flex items-center gap-1 rounded-lg border border-line bg-bg ps-2.5 pe-1 py-1">
      <code className={`min-w-0 flex-1 whitespace-pre-wrap font-mono text-[12px] text-fg [overflow-wrap:anywhere] ${clamp ? "line-clamp-4" : ""}`}>{text}</code>
      <button type="button" onClick={copy} title={t("copy")} className="rounded-md p-1 text-subtle hover:bg-hover hover:text-fg"><Copy size={13} /></button>
    </div>
  );
}

// A machine seen for the first time shows its key; only the user can say that it is the right machine.
function Trust({ place, keys, busy, onClose, onYes }) {
  const t = useT();
  return (
    <Modal title={t("place_trust_title")} onClose={onClose}
      footer={<><Button onClick={onClose}>{t("cancel")}</Button><Button variant="primary" onClick={onYes} disabled={busy || !keys.length}>{busy && <Loader2 size={14} className="animate-spin" />}{t("place_trust_yes")}</Button></>}>
      <div className="flex gap-3">
        <ShieldQuestion size={22} className="mt-0.5 shrink-0 text-warn" />
        <div className="min-w-0 flex-1 space-y-3 text-[13px] leading-relaxed">
          <p><b>{place.name}</b>{place.host || place.detail ? ` · ${place.host || place.detail}` : ""}</p>
          <p className="text-muted">{t("place_trust_text")}</p>
          {keys.length ? keys.map((k) => <Code key={k} text={k} />) : <p className="flex items-center gap-1.5 text-danger"><AlertTriangle size={14} />{t("place_trust_nokey")}</p>}
        </div>
      </div>
    </Modal>
  );
}

function PlaceFolder({ place, connected, busy, onClose, onPick }) {
  const t = useT();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [path, setPath] = useState("");
  const go = (p) => { setErr(""); api.get(`/api/places/folders?id=${encodeURIComponent(place.id)}&path=${encodeURIComponent(p)}`).then((x) => { setD(x); setPath(x.path); }).catch((e) => setErr(e.detail || e.message)); };
  useEffect(() => { go(place.dir || ""); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [name, setName] = useState(null); // null: no new folder is being named
  const [making, setMaking] = useState(false);
  const make = async (e) => {
    e.preventDefault();
    setMaking(true); setErr("");
    try { const x = await api.post("/api/places/folders", { id: place.id, path: d.path, name }); setD(x); setPath(x.path); setName(null); }
    catch (x) { setErr(["place_folderthere", "place_foldername"].includes(x.code) ? x.message : x.detail || x.message); } finally { setMaking(false); }
  };
  return (
    <Modal title={`${t("place_folder")} · ${place.name}`} onClose={onClose}
      footer={<><Button className="me-auto" onClick={() => onPick("")} disabled={busy}>{t("place_folder_auto")}</Button><Button onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={busy || !path.trim()} onClick={() => onPick(path.trim())}>{busy && <Loader2 size={14} className="animate-spin" />}{t("select_this_folder")}</Button></>}>
      {connected && <p className="mb-2 flex items-center gap-1.5 text-[13px] font-medium text-ok"><Check size={15} />{t("place_connected", { name: place.name })}</p>}
      <p className="mb-3 text-[12.5px] leading-snug text-muted">{t(connected ? "place_connected_hint" : "place_folder_hint")}</p>
      <form onSubmit={(e) => { e.preventDefault(); go(path); }} className="mb-2 flex items-center gap-1.5">
        <button type="button" disabled={!d?.parent} onClick={() => go(d.parent)} className="rounded-lg border border-line p-2 hover:bg-hover disabled:opacity-40"><ArrowUp size={14} /></button>
        <input value={path} onChange={(e) => setPath(e.target.value)} spellCheck={false} className={`${inputCls} font-mono`} />
        <Button type="button" className="shrink-0" disabled={!d} onClick={() => { setErr(""); setName(name === null ? "" : null); }}><FolderPlus size={14} />{t("new_folder")}</Button>
      </form>
      {name !== null && (
        <form onSubmit={make} className="mb-2 flex items-center gap-1.5 rounded-xl border border-accent/40 bg-accent/5 p-2">
          <FolderPlus size={15} className="mx-1 shrink-0 text-accent" />
          <input autoFocus value={name} onChange={(e) => setName(e.target.value)} onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); setName(null); } }} placeholder={t("folder_name_ph")} className={inputCls} />
          <Button variant="primary" type="submit" className="shrink-0" disabled={making || !name.trim()}>{making && <Loader2 size={14} className="animate-spin" />}{t("create")}</Button>
        </form>
      )}
      <div className="h-56 overflow-y-auto rounded-xl border border-line p-1">
        {!d && !err && <div className="flex justify-center py-8"><Loader2 size={18} className="animate-spin text-subtle" /></div>}
        {d?.dirs.map((x) => (
          <button key={x} onClick={() => go(`${d.path.replace(/\/$/, "")}/${x}`)} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-start text-[13px] hover:bg-hover">
            <Folder size={14} className="shrink-0 text-accent" /><span className="truncate">{x}</span></button>
        ))}
        {d?.files?.map((x) => <div key={x} className="flex items-center gap-2 px-2.5 py-1.5 text-[13px] text-muted"><File size={14} className="shrink-0 text-subtle" /><span className="truncate">{x}</span></div>)}
        {d && !d.dirs.length && !d.files?.length && <div className="px-3 py-6 text-center text-xs text-subtle">{t("place_folder_empty")}</div>}
      </div>
      {err && <p className="mt-2 text-[12.5px] text-danger">{err}</p>}
    </Modal>
  );
}

function Manage({ rows, onClose, onAdd, onRemoved }) {
  const t = useT();
  const drop = async (p) => {
    if (!(await useStore.getState().confirm({ title: t("remove"), message: t("place_remove", { name: p.name }), confirmLabel: t("remove") }))) return;
    try { await api.del(`/api/places/${encodeURIComponent(p.id)}`); onRemoved(); } catch (e) { useStore.getState().notify(e.message, "error"); }
  };
  return (
    <Modal title={t("place_manage").replace(/…$/, "")} onClose={onClose} footer={<Button onClick={onAdd}><Plus size={14} />{t("place_add_ssh")}</Button>}>
      <div className="space-y-1.5">
        {rows.length === 0 && <p className="py-4 text-center text-[13px] text-subtle">{t("place_none")}</p>}
        {rows.map((p) => {
          const [I, color] = LOOK[p.kind];
          return (
            <div key={p.id} className="flex items-center gap-3 rounded-xl border border-line px-3 py-2.5">
              <span className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg ${color}`}><I size={15} /></span>
              <div className="min-w-0 flex-1">
                <div className="truncate text-[13px] font-medium">{p.name}</div>
                <div className="truncate text-[12px] text-subtle">{[p.detail, p.os].filter(Boolean).join(" · ")}</div>
              </div>
              <button onClick={() => drop(p)} title={t("remove")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-danger"><Trash2 size={15} /></button>
            </div>
          );
        })}
      </div>
    </Modal>
  );
}

function Codespaces({ info, rows, busy, onClose, onRetry, onPick }) {
  const t = useT();
  const st = info?.state || "";
  const [making, setMaking] = useState(false);
  const [wait, setWait] = useState("");
  const end = async (p, del) => {
    if (del && !(await useStore.getState().confirm({ title: t("delete"), message: t("place_cs_delete", { name: p.name }), confirmLabel: t("delete") }))) return;
    setWait(p.id);
    try { await api.del(`/api/places/codespaces/${encodeURIComponent(p.id.split(":")[1])}?delete=${!!del}`); await onRetry(); }
    catch (e) { useStore.getState().notify(e.message, "error", e.detail); } finally { setWait(""); }
  };
  return (
    <Modal title="GitHub Codespaces" onClose={onClose} footer={<><Button className="me-auto" onClick={onRetry} disabled={!st}>{st ? <RefreshCw size={14} /> : <Loader2 size={14} className="animate-spin" />}{t("refresh")}</Button><Button onClick={onClose}>{t("close")}</Button>
      {st === "ok" && !making && <Button variant="primary" onClick={() => setMaking(true)}><Plus size={14} />{t("place_cs_new")}</Button>}</>}>
      <div className="space-y-3 text-[13px] leading-relaxed">
        <p className={st === "ok" ? "flex items-center gap-1.5 font-medium text-ok" : ""}>{st === "ok" && <Check size={15} />}{st === "ok" ? t("place_cs_ok") : st ? t(`place_cs_${st}`) : t("place_searching")}</p>
        {st === "missing" && <Install what="gh" command="winget install --id GitHub.cli -e" onDone={onRetry} />}
        {(st === "signin" || st === "scope") && <SignIn what={st === "scope" ? "scope" : "gh"} label={t("place_login_github")} onDone={onRetry} />}
        {st === "error" && info.detail && <p className="text-[12px] text-subtle">{info.detail}</p>}
        {st === "ok" && !rows.length && !making && <p className="rounded-xl border border-dashed border-line px-3 py-4 text-center text-muted">{t("place_cs_none")}</p>}
        {rows.map((p) => (
          <div key={p.id} className="flex items-center gap-3 rounded-xl border border-line px-3 py-2.5">
            <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-violet-500/15 text-violet-500"><Cloud size={15} /></span>
            <div className="min-w-0 flex-1">
              <div className="truncate font-medium">{p.name}</div>
              <div className="flex items-center gap-1.5 truncate text-[12px] text-subtle"><i className={`h-1.5 w-1.5 shrink-0 rounded-full ${on(p.state) ? "bg-ok" : "bg-active"}`} />{t(on(p.state) ? "place_running" : "place_stopped")} · {p.detail}</div>
            </div>
            {wait === p.id ? <Loader2 size={15} className="animate-spin text-subtle" /> : <>
              {on(p.state) && <button onClick={() => end(p)} title={t("stop")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-fg"><CircleStop size={15} /></button>}
              <button onClick={() => end(p, true)} title={t("delete")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-danger"><Trash2 size={15} /></button></>}
            <Button onClick={() => onPick(p)} disabled={!!busy}>{busy === p.id && <Loader2 size={14} className="animate-spin" />}{t("place_connect")}</Button>
          </div>
        ))}
        {making && <NewCodespace onClose={() => setMaking(false)} onMade={(p) => { setMaking(false); onRetry(); onPick(p); }} />}
        <p className="text-[12px] text-muted">{t("place_cs_cost")}</p>
      </div>
    </Modal>
  );
}

function NewCodespace({ onClose, onMade }) {
  const t = useT();
  const [repos, setRepos] = useState(null);
  const [repo, setRepo] = useState("");
  const [branch, setBranch] = useState("");
  const [sizes, setSizes] = useState(null);
  const [size, setSize] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const fail = (e) => setErr(e.detail || e.message);
  useEffect(() => { api.get("/api/places/codespaces/repos").then((r) => setRepos(r.repos)).catch(fail); }, []);
  useEffect(() => {
    setSizes(null); setSize(""); setErr("");
    if (!/^[\w.-]+\/[\w.-]+$/.test(repo)) return;
    let live = true;
    const timer = setTimeout(() => api.get(`/api/places/codespaces/machines?repo=${encodeURIComponent(repo)}`)
      .then((r) => { if (live) { setSizes(r.machines); setSize(r.machines[0]?.id || ""); } }).catch((e) => live && fail(e)), 500);
    return () => { live = false; clearTimeout(timer); };
  }, [repo]);
  const make = async () => {
    setBusy(true); setErr("");
    try { onMade(await api.post("/api/places/codespaces", { repo, machine: size, branch })); } catch (e) { fail(e); setBusy(false); }
  };
  return (
    <div className="space-y-3 rounded-xl border border-line p-3">
      <Field label={t("place_cs_repo")} list="place-repos" placeholder={repos ? "owner/repo" : t("place_searching")} value={repo} onChange={(e) => setRepo(e.target.value.trim())} autoFocus />
      <datalist id="place-repos">{(repos || []).map((r) => <option key={r.name} value={r.name} />)}</datalist>
      <Field label={t("place_cs_branch")} placeholder={t("place_cs_branch_auto")} value={branch} onChange={(e) => setBranch(e.target.value.trim())} />
      <label className="block"><span className="mb-1 block text-[12px] font-medium text-muted">{t("place_cs_machine")}</span>
        <select value={size} onChange={(e) => setSize(e.target.value)} disabled={!sizes?.length} className={inputCls}>{(sizes || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select></label>
      {err && <p className="text-[12.5px] text-danger">{err}</p>}
      {busy && <p className="text-[12px] text-muted">{t("place_cs_making")}</p>}
      <div className="flex justify-end gap-2"><Button onClick={onClose} disabled={busy}>{t("cancel")}</Button>
        <Button variant="primary" onClick={make} disabled={busy || !size}>{busy && <Loader2 size={14} className="animate-spin" />}{t("place_cs_make")}</Button></div>
    </div>
  );
}
