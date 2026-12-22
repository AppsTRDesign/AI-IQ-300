import { useEffect, useRef, useState } from "react";
import { Copy, Laptop, Loader2, QrCode, RefreshCw, Smartphone, Trash2 } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, Toggle, inputCls } from "./ui";
import { Advanced, Card, Row } from "./settings/parts";
import BackgroundCard from "./BackgroundCard";

// Settings > Remote control: the app on a phone while this PC stays on (backend/app/remote.py).
// Off by default; a paired device needs a one-time QR code made here; only the computer changes these settings.
const ago = (t, ts) => {
  if (!ts) return "";
  if (Date.now() / 1000 - ts < 90) return t("rc_now");
  return new Date(ts * 1000).toLocaleString(document.documentElement.lang || undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};
const clock = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

function PairBox({ onClose }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const [d, setD] = useState(null);
  const [left, setLeft] = useState(0);
  const [i, setI] = useState(0);
  const make = () => api.post("/api/remote/code").then((r) => { setD(r); setI(0); }).catch((e) => { notify(t("rc_code_failed"), "error", e.message); onClose(); });
  useEffect(() => { make(); }, []);
  useEffect(() => {
    if (!d) return;
    const tick = () => setLeft(Math.max(0, Math.round(d.expires - Date.now() / 1000)));
    tick();
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [d]);
  if (!d) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  const link = d.links[i];
  return (
    <div className="flex flex-col items-center gap-3 px-4 py-4 @md:flex-row @md:items-start @md:px-5">
      {link ? (
        <div className={`w-48 shrink-0 rounded-xl bg-white p-2 [&_svg]:h-auto [&_svg]:w-full ${left > 0 ? "" : "opacity-20"}`} dangerouslySetInnerHTML={{ __html: link.qr }} />
      ) : <div className="text-[12.5px] text-danger">{t("rc_no_address")}</div>}
      <div className="min-w-0 flex-1 space-y-2 text-[12.5px]">
        <p className="leading-snug text-muted">{t("rc_scan")}</p>
        {d.links.length > 1 && (
          <div className="flex flex-wrap gap-1">
            {d.links.map((l, k) => (
              <button key={l.url} onClick={() => setI(k)} className={`rounded-lg px-2 py-1 font-mono text-[11px] ${k === i ? "bg-accent/15 text-accent" : "bg-hover text-muted"}`}>
                {l.url.startsWith("https") ? t("rc_tunnel_short") : l.url.split("/")[2]}
              </button>
            ))}
          </div>
        )}
        {link && (
          <button onClick={() => navigator.clipboard?.writeText(link.url).then(() => notify(t("copied"), "ok"))}
            className="flex w-full items-center gap-1.5 rounded-lg bg-hover px-2 py-1.5 text-start font-mono text-[11px] hover:bg-active" title={link.url}>
            <Copy size={12} className="shrink-0" /><span className="truncate">{link.url}</span>
          </button>
        )}
        <div className="flex items-center gap-2">
          <span className="text-muted">{t("rc_code")}</span>
          <span className="rounded-lg bg-hover px-2 py-0.5 font-mono text-[14px] font-semibold tracking-[0.2em]">{d.code}</span>
          <span className={`ms-auto tabular-nums ${left < 60 ? "text-warn" : "text-subtle"}`}>{left > 0 ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}` : t("rc_expired")}</span>
        </div>
        <div className="flex gap-1.5">
          <Button className="!px-2.5 !py-1 !text-[12px]" onClick={make}><RefreshCw size={12} /> {t("rc_new_code")}</Button>
          <Button variant="ghost" className="!px-2.5 !py-1 !text-[12px]" onClick={onClose}>{t("close")}</Button>
        </div>
      </div>
    </div>
  );
}

// What the outside address does right now, in one line under its switch
function TunnelState({ st, now }) {
  const t = useT();
  const waited = st.tunnel_since ? Math.max(0, Math.round(now - st.tunnel_since)) : 0;
  const more = [waited >= 5 ? t("rc_tunnel_waited", { t: clock(waited) }) : "", st.tunnel_renewed ? t("rc_tunnel_renewed") : ""].filter(Boolean).join(" · ");
  if (!st.cloudflared) return t("rc_cf_missing");
  if (!st.tunnel) return t("rc_tunnel_desc");
  if (st.tunnel_url && !st.tunnel_error) return <span className="block break-all font-mono text-ok">{st.tunnel_url}</span>;
  if (st.tunnel_error && st.tunnel_error !== "tunnel_unverified") return <span className="text-danger">{t("rc_tunnel_failed")}</span>;
  return (
    <span className="flex items-start gap-1.5"><Loader2 size={12} className="mt-0.5 shrink-0 animate-spin" />
      <span className="min-w-0">{t(st.tunnel_url ? "rc_tunnel_unverified" : st.tunnel_checking ? "rc_tunnel_checking" : "rc_tunnel_starting")}
        {more && <span className="block text-subtle">{more}</span>}</span></span>
  );
}

export default function RemotePane() {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const saved = useStore((s) => JSON.stringify(s.settings?.remote || 0)); // the switch is in the side panel too
  const [st, setSt] = useState(null);
  const [away, setAway] = useState(false); // this page is open on the phone itself
  const [busy, setBusy] = useState("");
  const [pairing, setPairing] = useState(false);
  const [port, setPort] = useState(null); // only while it is being typed: the page reads the state again every few seconds
  const [now, setNow] = useState(Date.now() / 1000);
  const turn = useRef(0), sending = useRef(0), told = useRef(false);

  const load = () => {
    const mine = turn.current;
    return api.get("/api/remote").then((r) => { told.current = false; if (!sending.current && mine === turn.current) setSt(r); })
      .catch((e) => {
        if (e.code === "remote_local_only") return setAway(true);
        if (!told.current) notify(t("rc_load_failed"), "error", e.message);
        told.current = true;
      });
  };
  // The change shows at once; an answer asked for before it never puts the switch back.
  const put = async (patch, key = "", shown = {}) => {
    const mine = ++turn.current;
    sending.current += 1;
    setSt((s) => ({ ...s, ...patch, ...shown })); setBusy(key);
    let r = null;
    try { r = await api.put("/api/remote", patch); }
    catch (e) { notify(t("rc_save_failed"), "error", e.message); }
    sending.current -= 1;
    if (mine !== turn.current) return;
    setBusy("");
    if (r) setSt(r); else load();
  };

  const starting = !!(st?.enabled && st.tunnel && !st.tunnel_url && !st.tunnel_error);
  // Cloudflare can take 4-8 minutes to publish a new name (2026-12-16): the server goes on checking, the page says so
  // the moment the address really opens
  const unverified = !!(st?.tunnel && st.tunnel_url && st.tunnel_error === "tunnel_unverified");
  const every = away ? 0 : starting || pairing ? 2500 : unverified ? 5000 : 15000;
  useEffect(() => { load(); }, [saved]);
  useEffect(() => { if (!every) return undefined; const h = setInterval(load, every); return () => clearInterval(h); }, [every]);
  useEffect(() => { if (!starting && !unverified) return undefined; const h = setInterval(() => setNow(Date.now() / 1000), 1000); return () => clearInterval(h); }, [starting, unverified]);
  const wasWaiting = useRef(false);
  useEffect(() => {
    if (wasWaiting.current && st?.tunnel_url && !st.tunnel_error) notify(t("rc_tunnel_ready"), "ok");
    wasWaiting.current = starting || unverified;
  }, [starting, unverified]);
  // A phone that has just paired: the code is used up, its box closes
  const known = useRef(null);
  useEffect(() => {
    if (!st) return;
    const fresh = known.current && (st.devices || []).find((d) => !known.current.has(d.id));
    known.current = new Set((st.devices || []).map((d) => d.id));
    if (fresh && pairing) { setPairing(false); notify(t("rc_paired", { name: fresh.name }), "ok"); }
  }, [st?.devices]);
  useEffect(() => { if (st && !st.enabled) setPairing(false); }, [st?.enabled]);

  const forget = async (d) => {
    if (!(await useStore.getState().confirm({ title: t("rc_forget_q"), message: d.name, danger: true, confirmLabel: t("delete") }))) return;
    try { const r = await api.del(`/api/remote/devices/${d.id}`); setSt((s) => ({ ...s, devices: r.devices })); } catch (e) { notify(t("rc_save_failed"), "error", e.message); }
  };
  const installCf = async () => {
    setBusy("cf");
    try { setSt(await api.post("/api/remote/cloudflared")); notify(t("rc_cf_installed"), "ok"); }
    catch (e) { notify(t("rc_cf_failed"), "error", e.message); }
    finally { setBusy(""); }
  };
  const copy = (u) => navigator.clipboard?.writeText(u).then(() => notify(t("copied"), "ok"));
  const notifyRow = (
    <Row tight label={t("set_notify")} desc={t("rc_notify_link")}>
      <Button onClick={() => useStore.setState({ settingsTab: "notify" })}>{t("rc_notify_open")}</Button>
    </Row>
  );

  if (away) return <Card title={t("rc_title")} desc={t("err_remote_local_only")}>{notifyRow}</Card>;
  if (!st) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  const on = st.enabled, live = on && st.running, devices = st.devices || [];
  const savePort = () => { const p = +port; setPort(null); if (p && p !== st.port) put({ port: p }); };
  return (
    <div className="space-y-4">
      <Card title={t("rc_title")} desc={t("rc_desc")}>
        <Row tight label={t("rc_enable")} desc={busy === "enabled" && on ? t("rc_opening")
          : on && st.error ? <span className="text-danger">{t("rc_port_busy", { p: st.port })}</span> : t(live ? "rc_running" : "rc_enable_desc")}>
          <Toggle checked={on} label={t("rc_enable")} disabled={busy === "enabled"} onChange={(v) => put({ enabled: v }, "enabled")} />
        </Row>
        {live && (
          <>
            <Row tight label={t("rc_tunnel")} desc={<TunnelState st={st} now={now} />}>
              {!st.cloudflared
                ? <Button onClick={installCf} disabled={busy === "cf"}>{busy === "cf" && <Loader2 size={13} className="animate-spin" />}{t("rc_cf_install")}</Button>
                : (
                  <div className="flex items-center gap-1.5">
                    {st.tunnel && st.tunnel_url && !st.tunnel_error && <button onClick={() => copy(st.tunnel_url)} title={t("copy")} aria-label={t("copy")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><Copy size={14} /></button>}
                    {st.tunnel && st.tunnel_error && !unverified && <Button variant="ghost" onClick={() => put({ tunnel: true }, "", { tunnel_error: "" })}><RefreshCw size={13} />{t("rc_retry")}</Button>}
                    <Toggle checked={st.tunnel} label={t("rc_tunnel")} onChange={(v) => put({ tunnel: v }, "", { tunnel_url: "", tunnel_error: "" })} />
                  </div>
                )}
            </Row>
            <Row tight label={t("rc_ask_mode")} desc={t("rc_ask_mode_desc")}><Toggle checked={st.ask_mode} label={t("rc_ask_mode")} onChange={(v) => put({ ask_mode: v })} /></Row>
            <Row tight label={t("rc_keep_awake")} desc={t("rc_keep_awake_desc")}><Toggle checked={st.keep_awake} label={t("rc_keep_awake")} onChange={(v) => put({ keep_awake: v })} /></Row>
            {notifyRow}
          </>
        )}
        <Advanced key={st.error ? "error" : ""} open={!!st.error}>
          <Row tight label={t("rc_port")} desc={t("rc_port_desc")}>
            <input value={port ?? st.port} inputMode="numeric" onChange={(e) => setPort(e.target.value.replace(/\D/g, "").slice(0, 5))}
              onBlur={savePort} onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()} className={`${inputCls} !w-24 !py-1 text-center font-mono`} aria-label={t("rc_port")} />
          </Row>
          {live && (
            <Row stack label={t("rc_addresses")} desc={t("rc_firewall")}>
              <div className="space-y-1">
                {st.urls.map((u) => (
                  <button key={u} onClick={() => copy(u)} title={t("copy")} className="flex max-w-full items-center gap-1.5 rounded-lg px-1.5 py-0.5 font-mono text-[11.5px] text-muted hover:bg-hover hover:text-fg">
                    <span className="truncate">{u}</span><Copy size={11} className="shrink-0" /></button>
                ))}
              </div>
            </Row>
          )}
        </Advanced>
      </Card>

      {live && (
        <Card title={t("rc_pair_title")} desc={devices.length ? "" : t("rc_no_devices")}
          action={!pairing && <Button variant={devices.length ? "default" : "primary"} onClick={() => setPairing(true)}><QrCode size={14} /> {t("rc_pair_btn")}</Button>}>
          {pairing && <PairBox onClose={() => { setPairing(false); load(); }} />}
          {devices.map((d) => (
            <div key={d.id} className="flex items-center gap-3 px-4 py-2.5 @md:px-5">
              {/(iPhone|Android|iPad|Pixel|Galaxy)/i.test(d.name) ? <Smartphone size={16} className="shrink-0 text-muted" /> : <Laptop size={16} className="shrink-0 text-muted" />}
              <div className="min-w-0 flex-1" title={d.ip || ""}>
                <div className="truncate text-[13px] font-medium">{d.name}</div>
                <div className="text-[11px] text-subtle">{t("rc_last_seen")}: {ago(t, d.last_seen)}</div>
              </div>
              <button onClick={() => forget(d)} title={t("delete")} aria-label={t("delete")} className="rounded-lg p-1.5 text-danger hover:bg-hover"><Trash2 size={14} /></button>
            </div>
          ))}
        </Card>
      )}

      <BackgroundCard full />
    </div>
  );
}
