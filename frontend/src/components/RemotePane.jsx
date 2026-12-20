import { useEffect, useRef, useState } from "react";
import { Bell, Cloud, Copy, Laptop, Loader2, QrCode, RefreshCw, ShieldCheck, Smartphone, Trash2, Wifi } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { notifyState, requestNotify } from "../lib/notify";
import { Button, Toggle, inputCls } from "./ui";
import BackgroundCard from "./BackgroundCard";

// Settings > Remote control: the app on a phone while this PC stays on (backend/app/remote.py).
// Off by default; a paired device needs a one-time QR code made here; only the computer changes these settings.
const ago = (t, ts, lang) => {
  if (!ts) return "";
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 90) return t("rc_now");
  return new Date(ts * 1000).toLocaleString(lang === "tr" ? "tr-TR" : "en-US", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};

function Section({ icon: Icon, title, desc, children }) {
  return (
    <section className="rounded-2xl border border-line bg-elev">
      <div className="border-b border-line px-4 py-3.5 @md:px-5">
        <h3 className="flex items-center gap-2 text-[14px] font-semibold"><Icon size={15} className="text-accent" />{title}</h3>
        {desc && <p className="mt-0.5 text-xs leading-snug text-muted">{desc}</p>}
      </div>
      <div className="divide-y divide-line">{children}</div>
    </section>
  );
}

const Line = ({ label, desc, children }) => (
  <div className="flex items-center justify-between gap-3 px-4 py-3 @md:px-5">
    <div className="min-w-0 flex-1"><div className="text-[13px] font-medium">{label}</div>{desc && <div className="mt-0.5 text-xs leading-snug text-muted">{desc}</div>}</div>
    <div className="shrink-0">{children}</div>
  </div>
);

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
        <div className="w-48 shrink-0 rounded-xl bg-white p-2 [&_svg]:h-auto [&_svg]:w-full" dangerouslySetInnerHTML={{ __html: link.qr }} />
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

export default function RemotePane() {
  const t = useT();
  const lang = useStore((s) => s.prefs.lang);
  const notify = useStore((s) => s.notify);
  const [st, setSt] = useState(null);
  const [busy, setBusy] = useState("");
  const [pairing, setPairing] = useState(false);
  const [port, setPort] = useState("");
  const [nState, setNState] = useState(notifyState());
  const load = () => api.get("/api/remote").then((r) => { setSt(r); setPort(String(r.port)); }).catch((e) => notify(t("rc_load_failed"), "error", e.message));
  useEffect(() => { load(); const h = setInterval(load, 15000); return () => clearInterval(h); }, []);
  // While the tunnel is coming up its address arrives a few seconds later: look more often until it is there.
  const waitingUrl = !!(st && st.enabled && st.tunnel && !st.tunnel_url && !st.tunnel_error);
  useEffect(() => { if (!waitingUrl) return; const h = setInterval(load, 2000); return () => clearInterval(h); }, [waitingUrl]);
  // Shown but not verified yet (Cloudflare can take 4-8 minutes to publish a new name, 2026-12-16): the server goes on
  // checking, so the page asks every few seconds and says so the moment it really opens
  const unverified = !!(st && st.tunnel && st.tunnel_url && st.tunnel_error === "tunnel_unverified");
  useEffect(() => { if (!unverified) return; const h = setInterval(load, 5000); return () => clearInterval(h); }, [unverified]);
  const wasUnverified = useRef(false);
  useEffect(() => {
    if (wasUnverified.current && st?.tunnel_url && !st.tunnel_error) notify(t("rc_tunnel_ready"), "ok");
    wasUnverified.current = unverified;
  }, [unverified, st?.tunnel_url, st?.tunnel_error]);
  const [nowS, setNowS] = useState(Date.now() / 1000);
  useEffect(() => { if (!waitingUrl && !unverified) return; const h = setInterval(() => setNowS(Date.now() / 1000), 1000); return () => clearInterval(h); }, [waitingUrl, unverified]);
  const waited = st?.tunnel_since ? Math.max(0, Math.round(nowS - st.tunnel_since)) : 0;
  const waitedText = waited >= 5 ? t("rc_tunnel_waited").replace("{t}", `${Math.floor(waited / 60)}:${String(waited % 60).padStart(2, "0")}`) : "";
  // The address is published only once it really answers (DNS can lag behind cloudflared by a minute): say so when
  // the wait ends, so the user opens it at the right moment instead of hitting "this site can't be reached".
  const [wasWaiting, setWasWaiting] = useState(false);
  useEffect(() => {
    if (waitingUrl) { setWasWaiting(true); return; }
    if (wasWaiting && st?.tunnel_url) notify(t(st.tunnel_error === "tunnel_unverified" ? "rc_tunnel_unverified" : "rc_tunnel_ready"), st.tunnel_error ? "warn" : "ok");
    setWasWaiting(false);
  }, [waitingUrl, st?.tunnel_url]);
  const put = async (patch, key = "save") => {
    setBusy(key);
    try { setSt(await api.put("/api/remote", patch)); }
    catch (e) { notify(t("rc_save_failed"), "error", e.message); }
    finally { setBusy(""); }
  };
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
  if (!st) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  const on = st.enabled;
  return (
    <div className="space-y-4">
      <BackgroundCard />
      <Section icon={Smartphone} title={t("rc_title")} desc={t("rc_desc")}>
        <Line label={t("rc_enable")} desc={st.error ? <span className="text-danger">{st.error}</span> : on && st.running ? t("rc_running", { n: st.urls.length }) : t("rc_enable_desc")}>
          {busy === "enabled" ? <Loader2 size={16} className="animate-spin text-accent" /> : <Toggle checked={on} onChange={(v) => put({ enabled: v }, "enabled")} />}
        </Line>
        <Line label={t("rc_port")} desc={t("rc_port_desc")}>
          <input value={port} inputMode="numeric" onChange={(e) => setPort(e.target.value.replace(/\D/g, "").slice(0, 5))}
            onBlur={() => +port !== st.port && port && put({ port: +port })} className={`${inputCls} !w-24 !py-1 text-center font-mono`} aria-label={t("rc_port")} />
        </Line>
        {on && st.running && (
          <div className="px-4 py-3 @md:px-5">
            <div className="mb-1.5 flex items-center gap-1.5 text-[12px] font-medium"><Wifi size={13} className="text-ok" />{t("rc_addresses")}</div>
            <div className="space-y-1">
              {[...(st.tunnel_url ? [st.tunnel_url + "/"] : []), ...st.urls].map((u) => (
                <div key={u} className="truncate font-mono text-[11.5px] text-muted">{u}</div>
              ))}
            </div>
            <p className="mt-1.5 text-[11px] leading-snug text-subtle">{t("rc_firewall")}</p>
          </div>
        )}
      </Section>

      {on && st.running && (
        <Section icon={QrCode} title={t("rc_pair_title")} desc={t("rc_pair_desc")}>
          {pairing ? <PairBox onClose={() => { setPairing(false); load(); }} /> : (
            <div className="px-4 py-3 @md:px-5"><Button variant="primary" onClick={() => setPairing(true)}><QrCode size={14} /> {t("rc_pair_btn")}</Button></div>
          )}
          {(st.devices || []).map((d) => (
            <div key={d.id} className="flex items-center gap-3 px-4 py-2.5 @md:px-5">
              {/(iPhone|Android|iPad|Pixel|Galaxy)/i.test(d.name) ? <Smartphone size={16} className="shrink-0 text-muted" /> : <Laptop size={16} className="shrink-0 text-muted" />}
              <div className="min-w-0 flex-1">
                <div className="truncate text-[13px] font-medium">{d.name}</div>
                <div className="text-[11px] text-subtle">{t("rc_last_seen")}: {ago(t, d.last_seen, lang)}{d.ip ? ` · ${d.ip}` : ""}</div>
              </div>
              <button onClick={() => forget(d)} title={t("delete")} aria-label={t("delete")} className="rounded-lg p-1.5 text-danger hover:bg-hover"><Trash2 size={14} /></button>
            </div>
          ))}
          {!(st.devices || []).length && <div className="px-4 py-2.5 text-[12px] text-subtle @md:px-5">{t("rc_no_devices")}</div>}
        </Section>
      )}

      <div className={on ? "" : "pointer-events-none select-none opacity-50"} aria-disabled={!on}>
        {!on && <p className="mb-2 px-1 text-[12px] text-subtle">{t("rc_needs_on")}</p>}
        <Section icon={ShieldCheck} title={t("rc_safety")}>
          <Line label={t("rc_ask_mode")} desc={t("rc_ask_mode_desc")}><Toggle checked={on && st.ask_mode} disabled={!on} onChange={(v) => put({ ask_mode: v })} /></Line>
          <Line label={t("rc_keep_awake")} desc={t("rc_keep_awake_desc")}><Toggle checked={on && st.keep_awake} disabled={!on} onChange={(v) => put({ keep_awake: v })} /></Line>
        </Section>
      </div>

      <div className={on ? "" : "pointer-events-none select-none opacity-50"} aria-disabled={!on}>
      <Section icon={Cloud} title={t("rc_tunnel")} desc={t("rc_tunnel_desc")}>
        <Line label={t("rc_tunnel_on")} desc={!on ? t("rc_tunnel_off")
          : st.tunnel_url ? <span className="flex flex-col gap-0.5"><span className={`font-mono ${st.tunnel_error === "tunnel_unverified" ? "text-warn" : "text-ok"}`}>{st.tunnel_url}</span>
            {unverified && <span className="flex items-center gap-1.5 text-warn"><Loader2 size={12} className="shrink-0 animate-spin" />{t("rc_tunnel_unverified")}</span>}
            {unverified && waitedText && <span className="text-subtle">{waitedText}{st.tunnel_renewed ? " · " + t("rc_tunnel_renewed") : ""}</span>}</span>
          : st.tunnel_checking ? <span className="flex flex-col gap-0.5"><span className="flex items-center gap-1.5"><Loader2 size={12} className="animate-spin" />{t("rc_tunnel_checking")}</span>
            <span className="font-mono text-subtle">{st.tunnel_checking}</span>
            {waitedText && <span className="text-subtle">{waitedText}{st.tunnel_renewed ? " · " + t("rc_tunnel_renewed") : ""}</span>}</span>
          : waitingUrl || busy === "tunnel" ? <span className="flex items-center gap-1.5"><Loader2 size={12} className="animate-spin" />{t(st.tunnel || busy === "tunnel" ? "rc_tunnel_starting" : "rc_tunnel_hint")}</span>
          : st.tunnel_error === "cloudflared_missing" ? t("rc_cf_missing") : st.tunnel_error && st.tunnel ? <span className="text-danger">{t("rc_tunnel_failed")}</span> : t("rc_tunnel_hint")}>
          {busy === "tunnel" ? <Loader2 size={16} className="animate-spin text-accent" /> : <Toggle checked={on && st.tunnel} onChange={(v) => put({ tunnel: v }, "tunnel")} disabled={!on || (!st.cloudflared && !st.tunnel)} />}
        </Line>
        {on && st.tunnel_url && <p className="px-4 pb-3 text-[11px] leading-snug text-subtle @md:px-5">{t("rc_tunnel_callbacks")}</p>}
        {!st.cloudflared && (
          <div className="px-4 py-3 @md:px-5">
            <Button onClick={installCf} disabled={busy === "cf"}>{busy === "cf" ? <Loader2 size={13} className="animate-spin" /> : <Cloud size={13} />} {t("rc_cf_install")}</Button>
          </div>
        )}
      </Section>
      </div>

      <Section icon={Bell} title={t("rc_notify")} desc={t("rc_notify_desc")}>
        <Line label={t("rc_notify_this")} desc={t(`rc_notify_${nState}`)}>
          <Button disabled={nState !== "ask"} onClick={async () => setNState(await requestNotify())}>{t(nState === "on" ? "rc_notify_on_btn" : "rc_notify_btn")}</Button>
        </Line>
      </Section>
    </div>
  );
}
