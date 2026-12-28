import { useEffect, useState } from "react";
import { AlertTriangle, Check, Copy, ExternalLink, Eye, EyeOff, Info, Loader2, RefreshCw } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";
import { Button, Toggle, inputCls } from "./ui";
import { InternetConfigs } from "./McpConfig";
import { Segmented } from "./settings/parts";

// Settings > MCP > AI IQ 300 MCP > Internet address: the app's tools for every MCP program over one secret https address
// (backend/app/aiiq_connect.py), step by step: ngrok, its account, the connection, the address in the program. It began as the
// Claude Duet connection; the names in the code and in the address stayed, so addresses already in use keep working.

const LINKS = { token: "https://dashboard.ngrok.com/get-started/your-authtoken", domain: "https://dashboard.ngrok.com/domains",
  claude: "https://claude.ai/settings/connectors" };

function Link({ to, children }) {
  return <a href={to} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[12.5px] text-accent hover:underline">{children}<ExternalLink size={12} /></a>;
}

function Step({ n, title, done, busy, children }) {
  return (
    <li className="flex gap-3 px-4 py-4 @md:px-5">
      <span className={`mt-px grid h-6 w-6 shrink-0 place-items-center rounded-full text-[12px] font-semibold ${done ? "bg-ok/15 text-ok" : "bg-hover text-muted"}`}>
        {busy ? <Loader2 size={13} className="animate-spin" /> : done ? <Check size={13} /> : n}</span>
      <div className="min-w-0 flex-1 space-y-2">
        <h4 className="text-[13.5px] font-semibold leading-6">{title}</h4>
        {children}
      </div>
    </li>
  );
}
const Hint = ({ children }) => <p className="max-w-[78ch] text-[12.5px] leading-relaxed text-muted">{children}</p>;

export default function AiiqConnectPanel({ onState }) {
  const t = useT();
  const { notify, confirm } = useStore.getState();
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState("");
  const [tok, setTok] = useState("");
  const settings = useStore((x) => x.settings); // saved anywhere: read at once, not at the next round
  const [domain, setDomain] = useState(null); // null: not edited
  const [show, setShow] = useState(false);
  const [copied, setCopied] = useState("");
  const [denied, setDenied] = useState(false);
  const [setup, setSetup] = useState(false); // the finished steps opened again (another ngrok account)

  useEffect(() => {
    let live = true;
    const get = () => api.get("/api/duet").then((r) => live && setS(r)).catch((e) => live && e.status === 403 && setDenied(true));
    get();
    const i = setInterval(get, 3000);
    return () => { live = false; clearInterval(i); };
  }, [settings]);

  useEffect(() => { if (s) onState?.(s.enabled, s.state); }, [s?.enabled, s?.state]); // the line above the tabs follows

  const run = async (what, fn) => {
    setBusy(what);
    try { setS(await fn()); return true; } catch (e) {
      api.get("/api/duet").then(setS).catch(() => {}); // a switch that did not take goes back
      notify(t("duet_failed"), "error", e.code === "ngrok_install_failed" ? e.detail : e.message); return false;
    } finally { setBusy(""); }
  };
  const put = (what, body) => run(what, () => useStore.getState().persist(() => api.put("/api/duet", body)));
  const copy = async (what, text) => {
    if (!(await copyText(text))) { notify(t("duet_copy_failed"), "warn"); return; }
    setCopied(what); setTimeout(() => setCopied(""), 1500);
    if (what === "url") api.post("/api/duet/copied").then(setS).catch(() => {});
  };

  if (denied) return <p className="rounded-2xl border border-line bg-elev px-4 py-3 text-[12.5px] text-muted">{t("duet_local_only")}</p>;
  if (!s) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;

  const toggle = async (on) => {
    if (on && !(await confirm({ title: t("duet_on_title"), message: t(s.access === "read" ? "duet_on_read" : "duet_on_full", { root: s.root }), confirmLabel: t("duet_s3"), danger: s.access !== "read" }))) return;
    setS((x) => ({ ...x, enabled: on, state: on ? "starting" : "off" }));
    put("on", { enabled: on });
  };
  const access = async (a) => {
    if (a === "full" && s.enabled && !(await confirm({ title: t("mcps_access_full"), message: t("duet_on_full", { root: s.root }), confirmLabel: t("mcps_access_full"), danger: true }))) return;
    setS((x) => ({ ...x, access: a }));
    put("access", { access: a });
  };
  const renew = async () => {
    if (await confirm({ title: t("duet_renew"), message: t("duet_renew_q"), confirmLabel: t("duet_renew"), danger: true })) run("key", () => api.post("/api/duet/key"));
  };
  const starting = s.state === "starting" || s.state === "checking";
  const icon = "rounded-lg p-1.5 text-muted hover:bg-hover hover:text-fg";

  return (
    <section className="overflow-hidden rounded-2xl border border-line bg-elev">
      <header className="border-b border-line px-4 py-4 @md:px-5">
        <h3 className="text-[15px] font-semibold">{t("duet_title")}</h3>
        <p className="mt-1 max-w-[78ch] text-[12.5px] leading-relaxed text-muted">{t("duet_desc")}</p>
      </header>
      {s.outdated && (
        <div className="flex gap-2.5 border-b border-line bg-warn/10 px-4 py-3 text-[12.5px] leading-snug text-warn @md:px-5">
          <AlertTriangle size={14} className="mt-0.5 shrink-0" />
          <div className="min-w-0"><p>{t("duet_outdated")}</p><p className="mt-1 break-words font-mono text-[11px] opacity-80">{s.outdated}</p></div>
        </div>
      )}
      {s.news.map((n) => (
        <div key={n.id} className="flex gap-2.5 border-b border-line bg-accent-soft px-4 py-3 text-[12.5px] leading-snug @md:px-5">
          <Info size={14} className="mt-0.5 shrink-0 text-accent" />
          <div className="min-w-0"><p className="break-words">{n.text}</p>{n.url && <Link to={n.url}>{t("duet_news_more")}</Link>}</div>
        </div>
      ))}
      <ol className="divide-y divide-line">
        {s.ngrok && s.token_ok && !setup ? (
          <Step n={1} title={t("duet_setup")} done>
            <Hint>{t("duet_setup_ok")} <button type="button" className="text-accent hover:underline" onClick={() => setSetup(true)}>{t("duet_setup_change")}</button></Hint>
          </Step>
        ) : <>
        <Step n={1} title={t("duet_s1")} done={s.ngrok} busy={busy === "ngrok"}>
          {s.ngrok ? <Hint>{t("duet_s1_ok")}</Hint> : <>
            <Hint>{t("duet_s1_hint")}</Hint>
            <Button variant="primary" disabled={!!busy} onClick={() => run("ngrok", () => api.post("/api/duet/ngrok"))}>{t(busy === "ngrok" ? "duet_s1_busy" : "duet_s1_do")}</Button></>}
        </Step>

        <Step n={2} title={t("duet_s2")} done={s.token_ok}>
          <Hint>{t(s.own_login ? "duet_s2_own" : s.token_ok ? "duet_s2_ok" : "duet_s2_hint")}</Hint>
          <Link to={LINKS.token}>{t("duet_s2_link")}</Link>
          <form className="flex max-w-xl gap-2" onSubmit={async (e) => { e.preventDefault(); if (await put("token", { authtoken: tok })) { setTok(""); notify(t("duet_s2_saved"), "ok"); } }}>
            <input type="password" autoComplete="off" aria-label="ngrok authtoken" className={`${inputCls} font-mono text-[12.5px]`} value={tok} onChange={(e) => setTok(e.target.value)}
              placeholder={s.token_saved ? t("duet_s2_have") : "ngrok authtoken"} />
            <Button type="submit" disabled={!tok.trim() || !!busy}>{t("mcps_save")}</Button>
          </form>
        </Step></>}

        <Step n={3} title={t("duet_s3")} done={s.state === "ready"} busy={starting || busy === "on"}>
          <label className="flex items-center gap-3 text-[13px]">
            <Toggle checked={s.enabled} disabled={(!s.ngrok && !s.enabled) || !!busy} label={t("duet_s3")} onChange={toggle} />
            <span>{t(!s.enabled ? "duet_st_off" : s.state === "ready" ? "duet_st_ready" : s.state === "error" ? "duet_st_error" : "duet_st_wait")}</span>
          </label>
          {s.state === "error" && (
            <div className="max-w-xl rounded-xl bg-danger/10 px-3 py-2.5 text-[12.5px] leading-snug text-danger">
              <p>{t(`duet_err_${s.error}`)}</p>
              {s.detail && <p className="mt-1 break-words font-mono text-[11px] opacity-80">{s.detail}</p>}
              <Button className="mt-2 !py-1 text-xs" disabled={!!busy} onClick={() => run("restart", () => api.post("/api/duet/restart"))}><RefreshCw size={13} />{t("duet_retry")}</Button>
            </div>
          )}
          <div className="pt-1">
            <div className="mb-1.5 text-[12px] font-medium text-muted">{t("duet_access")}</div>
            <Segmented label={t("duet_access")} value={s.access} onChange={access} disabled={!!busy}
              options={["read", "auto", "full"].map((a) => ({ id: a, label: t(`mcps_access_${a}`), icon: a === "full" ? AlertTriangle : undefined }))} />
            <p className="mt-1.5 max-w-[78ch] text-[12px] leading-snug text-muted">{t(`mcps_access_${s.access}_desc`)} {t("duet_tools", { n: s.tools })}</p>
            {s.access === "full" && <p className="mt-1 max-w-[78ch] text-[12px] leading-snug text-warn">{t("duet_full_note")}</p>}
          </div>
          <div className={s.fixed === false && s.enabled ? "max-w-3xl rounded-2xl border border-warn/40 bg-warn/5 p-3" : "pt-1"}>
            {s.fixed === false && s.enabled && <p className="mb-2 flex items-start gap-2 text-[12.5px] font-medium leading-snug"><AlertTriangle size={14} className="mt-0.5 shrink-0 text-warn" />{t("duet_temp")}</p>}
            <div className="mb-1 flex items-center gap-1.5 text-[12px] font-medium text-muted">{t("duet_domain")}{s.domain && <span className="inline-flex items-center gap-1 rounded-full bg-ok/10 px-2 py-0.5 text-[11px] text-ok"><Check size={11} />{t("duet_fixed")}</span>}</div>
            <form className="flex max-w-xl gap-2" onSubmit={async (e) => { e.preventDefault(); if (await put("domain", { domain: domain ?? "" })) setDomain(null); }}>
              <input aria-label={t("duet_domain")} className={`${inputCls} font-mono text-[12.5px]`} value={domain ?? s.domain} onChange={(e) => setDomain(e.target.value)} placeholder="name.ngrok-free.app"
                onPaste={(e) => { // the address, also inside ngrok's whole command: taken and saved at once
                  const m = e.clipboardData.getData("text").toLowerCase().match(/[a-z0-9-]+\.ngrok(?:-free)?\.(?:app|dev|pizza|io)/);
                  if (m && m[0] !== s.domain) { e.preventDefault(); setDomain(m[0]); put("domain", { domain: m[0] }).then((ok) => ok && setDomain(null)); }
                }} />
              <Button type="submit" disabled={domain === null || domain.trim() === s.domain || !!busy}>{t("mcps_save")}</Button>
            </form>
            <p className="mt-1.5 max-w-[78ch] text-[12px] leading-snug text-muted">{t("duet_domain_hint")} <Link to={LINKS.domain}>{t("duet_domain_link")}</Link></p>
          </div>
        </Step>

        <Step n={4} title={t("duet_s4")}>
          {s.changed && <p className="max-w-[78ch] rounded-xl bg-warn/10 px-3 py-2 text-[12.5px] leading-snug text-warn">{t("duet_changed")}</p>}
          <Hint>{t("duet_s4_hint")}</Hint>
          {s.url ? (
            <div className="flex max-w-3xl items-center gap-1 rounded-xl border border-line bg-bg px-3 py-1.5">
              <code className="min-w-0 flex-1 break-all text-[12px]">{show ? s.url : `${s.base}/connect/••••••••/mcp`}</code>
              <button title={t(show ? "duet_hide" : "duet_show")} aria-label={t(show ? "duet_hide" : "duet_show")} onClick={() => setShow(!show)} className={icon}>{show ? <EyeOff size={14} /> : <Eye size={14} />}</button>
              <button title={t("mcps_copy")} aria-label={t("mcps_copy")} onClick={() => copy("url", s.url)} className={icon}>{copied === "url" ? <Check size={14} className="text-ok" /> : <Copy size={14} />}</button>
            </div>
          ) : <p className="text-[12.5px] text-subtle">{t("duet_no_url")}</p>}
          <dl className="max-w-3xl divide-y divide-line rounded-xl border border-line text-[12.5px] leading-snug">
            <div className="px-3 py-2"><dt className="font-medium">Claude</dt><dd className="mt-0.5 text-muted">{t("duet_s4_claude")} <Link to={LINKS.claude}>{t("duet_s4_link")}</Link></dd></div>
          </dl>
          <div className="pt-1 text-[13px] font-medium">{t("duet_s4_other")}</div>
          <Hint>{t("duet_s4_other_hint")}</Hint>
          {s.url && <InternetConfigs url={s.url} base={s.base} />}
          <div>
            <button onClick={renew} disabled={!!busy} className="text-[12.5px] text-muted hover:text-fg hover:underline">{t("duet_renew")}</button>
          </div>
        </Step>
      </ol>
    </section>
  );
}
