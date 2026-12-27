import { Paged } from "../Pager";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Cloud, Cpu, ExternalLink, Eye, EyeOff, FileText, Info, KeyRound, Loader2, Package, Plus, Save, Search, Trash2, X, Zap } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { api } from "../../lib/api";
import { formatTokens } from "../../lib/fileTypes";
import { errorText } from "../../lib/errors";
import { Button, Modal, Toggle, inputCls } from "../ui";
import Select from "../Select";
import Markdown from "../Markdown";
import { CapIcons } from "../Caps";
import RangeField from "../RangeField";
import { ExternalAgents } from "./MultiModelPane";
import { Experimental, LocalPanel, MemoryGuard, ModelPool } from "./LocalServers";
import { Advanced, Card, Page, Row, useDraft } from "./parts";

export { MemoryGuard };

// Settings page: Providers. Local programs first (their switch starts and stops them), then the subscription agents,
// then the cloud: the ones with a key, and one line that opens the rest.
function TermsModal({ id, onClose, onAccepted }) {
  const t = useT();
  const [terms, setTerms] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api.get(`/api/providers/${id}/terms`).then(setTerms).catch((e) => { useStore.getState().notify(t("terms_load_failed"), "error", e.message); onClose(); });
  }, []);
  const accept = async () => {
    setBusy(true);
    try {
      await api.post(`/api/providers/${id}/terms/accept`, { version: terms.current_version });
      useStore.getState().notify(t("terms_accepted"), "ok");
      onAccepted(); onClose();
    } catch (e) { useStore.getState().notify(t("terms_accept_failed"), "error", e.message); setBusy(false); }
  };
  return (
    <Modal title={t("terms_title")} onClose={onClose} width="max-w-3xl"
      footer={<><Button variant="ghost" onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={!terms || busy} onClick={accept}>{busy && <Loader2 size={14} className="animate-spin" />}{t("terms_accept_btn")}</Button></>}>
      {!terms ? <div className="grid h-40 place-items-center"><Loader2 className="animate-spin text-subtle" /></div> : (
        <>
          <div className="mb-3 rounded-xl bg-hover px-3 py-2 text-xs text-muted">{t("terms_version", { v: terms.current_version })} · {terms.doc_path}</div>
          <div className="max-h-[55vh] overflow-y-auto rounded-2xl border border-line p-4 text-[13px]"><Markdown text={terms.content || ""} /></div>
        </>
      )}
    </Modal>
  );
}

function ProviderModels({ id }) {
  const t = useT();
  const p = useStore((s) => s.models[id]);
  const chosen = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const [q, setQ] = useState("");
  if (!p) return null;
  if (p.loading && !p.models?.length) return <div className="flex items-center gap-2 text-xs text-muted"><Loader2 size={13} className="animate-spin" /> {t("loading_models")}</div>;
  if (p.error) { const e = errorText(t, p.code, p.error); return <div className="text-xs text-danger">{e.title}<div className="mt-0.5 break-words font-mono text-[11px] opacity-80">{e.detail}</div></div>; }
  const list = p.models.filter((m) => !q || m.id.toLowerCase().includes(q.toLowerCase()));
  return (
    <div>
      <div className="mb-2 flex items-center gap-2">
        <span className="text-xs font-medium">{t("n_models", { n: p.models.length })}</span>
        {p.models.length > 6 && (
          <div className="relative ms-auto w-48">
            <Search size={12} className="absolute start-2 top-1/2 -translate-y-1/2 text-subtle" />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search")} className="w-full rounded-lg border border-line bg-bg py-1 ps-7 pe-2 text-xs outline-none focus:border-accent" />
          </div>
        )}
      </div>
      <div className="flex flex-wrap gap-1.5">
        <Paged items={list} size={24} reset={q} className="basis-full !px-0">{(m) => (
          <button key={m.id} title={t("use_this_model")} aria-pressed={chosen === `${id}:${m.id}`} onClick={() => useStore.getState().selectModel(`${id}:${m.id}`)}
            className={`flex items-center gap-1 rounded-lg border px-2 py-0.5 font-mono text-[11px] hover:border-accent hover:text-accent ${chosen === `${id}:${m.id}` ? "border-accent bg-accent-soft text-accent" : "border-line bg-bg"}`}>
            {m.id}<CapIcons m={m} />{m.context && <span className="text-subtle">· {formatTokens(m.context)}</span>}
          </button>
        )}</Paged>
      </div>
    </div>
  );
}

// These keys also serve the image, voice and video services (main.py SHARED_KEYS)
const SHARED = ["gemini", "cloudflare", "huggingface", "together", "openai"];
const LOCAL_ADDRESS = /\/\/(?:localhost|127\.|\[::1\]|0\.0\.0\.0)/;
const TONES = { ok: ["bg-ok", "bg-ok/10 text-ok"], warn: ["bg-warn", "bg-warn/10 text-warn"], bad: ["bg-danger", "bg-danger/10 text-danger"], off: ["bg-active", "bg-hover text-subtle"] };

// One word on how a provider is now, for its row: [text, tone]
function stateOf(t, cfg, hasKey, info, s) {
  if (!cfg.local) {
    if (!hasKey) return [t("key_missing_short"), "off"];
    if (!cfg.enabled) return [t("prof_off"), "off"];
    if (info?.error) return [errorText(t, info.code, info.error).title, "bad"];
    return info && !info.loading ? [t("n_models", { n: info.models.length }), "ok"] : ["", "warn"];
  }
  const live = info && !info.error && (!info.loading || info.models?.length > 0); // being read again: still there
  if (s?.power) return [t(`rt_${s.power}`), "warn"];
  if (s?.installed === false && !live) return [t("mod_missing"), "warn"];
  if (!cfg.enabled) return s?.loaded?.length ? [t("rt_stopping"), "warn"] : s?.running ? [t("prov_open_unused"), "warn"] : [t("rt_stopped"), "off"];
  if (s?.loaded?.length) return [t("prov_in_memory", { m: s.loaded.map((x) => x.replace(/:latest$/, "")).join(", ") }), "ok"];
  if (s?.power_error) return [t("prov_st_failed"), "bad"];
  if (s?.waits && !s.running) return [t("rt_waits"), "off"];
  if (info?.error) return [t("prov_st_silent"), "bad"];
  return live ? [t("colibri_health_ready"), "ok"] : ["", "warn"];
}

function ProviderCard({ id, cfg, hasKey, status, open, setOpen, reload, mark }) {
  const t = useT();
  const st = useStore.getState();
  const info = useStore((s) => s.models[id]);
  // Cloudflare Workers AI is addressed by its Account ID (the URL is built from it), every other provider by URL.
  const field = cfg.kind === "cloudflare" ? "account_id" : "base_url";
  const [url, setUrl] = useState(cfg[field] || "");
  const [key, setKey] = useState("");
  const [show, setShow] = useState(false);
  const [test, setTest] = useState(null);
  const [busy, setBusy] = useState(false);
  const [terms, setTerms] = useState(false);
  const row = useRef(null);
  useEffect(() => setUrl(cfg[field] || ""), [cfg[field]]);
  useEffect(() => { if (open) row.current?.scrollIntoView({ block: "nearest" }); }, [hasKey]); // its first key moves the row up
  const urlDirty = url.trim() !== (cfg[field] || "");
  useDraft(!!key || urlDirty);
  const save = (p) => (cfg.local && "enabled" in p && mark(id, p.enabled), st.updateSettings({ providers: { [id]: p } })).then(async () => {
    reload();
    if (!("enabled" in p || field in p)) return; // a limit changes nothing in the model list
    setTest(null);
    await st.refreshProvider(id);
    if (p.enabled) st.ensureModel();
    reload();
  }).catch(() => reload());
  const runTest = async () => {
    setBusy(true); setTest(null);
    try {
      if (key) { await st.setSecret(`${id}_api_key`, key); setKey(""); } // also re-queries this provider's models at once
      if (urlDirty) await save({ [field]: url.trim() });
      const r = await api.post(`/api/providers/${id}/test`);
      setTest(r);
      if (r.ok) st.loadProviderModels(id, true).then(() => st.ensureModel()); // the card's old error goes away at once
    } catch (e) { setTest({ ok: false, code: "request", error: e.message }); }
    setBusy(false);
  };
  const removeKey = async () => {
    if (SHARED.includes(id) && !(await st.confirm({ title: t("api_key"), message: t("prov_key_shared"), confirmLabel: t("delete"), danger: true }))) return;
    setTest(null);
    await st.setSecret(`${id}_api_key`, null).then(() => st.notify(t("key_removed"), "ok")).catch(() => {});
  };
  const remove = async () => {
    const message = [t("confirm_delete_provider"), hasKey && SHARED.includes(id) && t("prov_key_shared")].filter(Boolean).join("\n\n");
    if (!(await st.confirm({ title: t("delete_provider"), message, confirmLabel: t("delete"), danger: true }))) return;
    try { await st.persist(() => api.del(`/api/providers/${id}`)); } catch { return; }
    await st.refreshSettings();
    await st.refreshProvider(id);
    if (useStore.getState().prefs.model?.startsWith(`${id}:`)) st.ensureModel(); // its model is chosen no more
    st.notify(t("deleted", { name: cfg.name || id }), "ok");
  };
  const ready = cfg.local || hasKey;
  const missing = status?.installed === false && !(info && !info.loading && !info.error);
  const err = test && !test.ok ? errorText(t, test.code, test.error) : null;
  const needsTerms = test?.terms && !test.terms.accepted;
  const [text, tone] = stateOf(t, cfg, hasKey, info, status);
  const fixed = cfg.kind === "llamacpp" || (cfg.colibri && LOCAL_ADDRESS.test(cfg.base_url || "")); // the app gives these their address
  const testButton = (
    <Button onClick={runTest} disabled={busy || !(ready || key)}>{busy ? <Loader2 size={14} className="animate-spin" /> : key ? <Save size={14} /> : <Zap size={14} />}{t(key ? "save" : "test")}</Button>
  );
  const address = (
    <Row stack label={t(field === "account_id" ? "cf_account_id" : "base_url")} desc={field === "account_id" ? t("cf_account_hint") : undefined}>
      <div className="flex gap-2">
        <input className={`${inputCls} font-mono ${urlDirty ? "!border-warn" : ""}`} value={url} onChange={(e) => setUrl(e.target.value)}
          placeholder={field === "account_id" ? "0123456789abcdef0123456789abcdef" : undefined}
          onKeyDown={(e) => e.key === "Enter" && urlDirty && save({ [field]: url.trim() })} />
        {urlDirty && <Button variant="primary" onClick={() => save({ [field]: url.trim() })}><Save size={14} /> {t("save")}</Button>}
      </div>
    </Row>
  );
  const keyRow = (
    <Row stack label={t(cfg.local ? "prov_key_optional" : "api_key")} desc={hasKey && SHARED.includes(id) ? t("prov_key_shared_note") : undefined}>
      <div className="flex gap-2">
        <div className="relative flex-1">
          <input className={`${inputCls} pe-16 font-mono ${key ? "!border-warn" : ""}`} type={show ? "text" : "password"} value={key} autoComplete="off"
            placeholder={hasKey ? "••••••••••••  " + t("key_saved") : t("api_key_ph")} onChange={(e) => setKey(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && key && runTest()} />
          <div className="absolute end-1.5 top-1/2 flex -translate-y-1/2 gap-0.5">
            {key && <button type="button" onClick={() => setShow(!show)} className="rounded-md p-1 text-subtle hover:bg-hover">{show ? <EyeOff size={14} /> : <Eye size={14} />}</button>}
            {hasKey && !key && <button type="button" title={t("delete")} onClick={removeKey} className="rounded-md p-1 text-subtle hover:bg-hover hover:text-danger"><X size={14} /></button>}
          </div>
        </div>
        {testButton}
      </div>
      {!cfg.local && cfg.key_url && (
        <a href={cfg.key_url} target="_blank" rel="noreferrer" className="mt-1.5 inline-flex items-center gap-1 text-[11.5px] text-accent hover:underline">
          <ExternalLink size={11} />{t(cfg.gateway ? "provider_gateway_docs" : "get_api_key")}
        </a>
      )}
    </Row>
  );
  const models = ready && cfg.enabled
    ? info && <div className="rounded-xl border border-line bg-panel p-3"><ProviderModels id={id} /></div>
    : cfg.local && !missing && <div className="text-xs text-subtle">{t("prov_off_local")}</div>;
  const addressFirst = field === "account_id" || cfg.gateway;
  const more = (
    <>
      {!fixed && !addressFirst && address}
      {cfg.local && !fixed && cfg.kind !== "ollama" && keyRow}
      {cfg.colibri && fixed && keyRow}
      {!cfg.local && (
        <>
          <Row label={t("rpm_limit")} desc={t("rpm_limit_desc")}><RangeField value={cfg.rpm || 0} min={0} max={1000} log zeroLabel="∞" unit={t("unit_per_min")} onCommit={(v) => save({ rpm: v || 0 })} /></Row>
          {cfg.free_rpm != null && (
            <Row label={t("free_rpm_limit")} desc={t("free_rpm_limit_desc")}><RangeField value={cfg.free_rpm || 0} min={0} max={1000} log zeroLabel="∞" unit={t("unit_per_min")} onCommit={(v) => save({ free_rpm: v || 0 })} /></Row>
          )}
          <Row label={t("concurrency_limit")} desc={t("concurrency_limit_desc")}><RangeField value={cfg.concurrency || null} min={1} max={32} auto="3" autoAt={3} onCommit={(v) => save({ concurrency: v || 0 })} /></Row>
        </>
      )}
      {!["anthropic", "gemini"].includes(cfg.kind) /* these two are always read as they are written */ && (
        <Row tight label={t("streaming")} desc={t("streaming_desc")}><Toggle checked={cfg.streaming !== false} onChange={(v) => save({ streaming: v })} /></Row>
      )}
      <div className="flex items-center gap-3 px-4 py-3 text-xs text-subtle @md:px-5">
        <span className="min-w-0 truncate font-mono">{id}</span>
        {cfg.local && ["ollama", "llamacpp"].includes(cfg.kind) && <button type="button" onClick={runTest} disabled={busy} className="flex items-center gap-1 hover:text-fg">{busy ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}{t("test")}</button>}
        <button type="button" onClick={remove} className="ms-auto flex shrink-0 items-center gap-1 hover:text-danger"><Trash2 size={13} /> {t("delete_provider")}</button>
      </div>
    </>
  );
  return (
    <div ref={row} className="px-4 py-3 sm:px-5">
      <div className="flex items-center gap-3">
        <span className={`h-2 w-2 shrink-0 rounded-full ${TONES[tone][0]}`} />
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex min-h-6 min-w-0 flex-1 items-center gap-2 text-start">
          <span className="max-w-full shrink-0 truncate text-[13px] font-semibold">{cfg.name || id}</span>
          {info?.loading && !missing && <Loader2 size={12} className="shrink-0 animate-spin text-accent" />}
          {text && <span className={`min-w-0 truncate rounded-md px-1.5 py-px text-[10.5px] ${TONES[tone][1]}`} title={text}>{text}</span>}
          <ChevronDown size={14} className={`ms-auto shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
        </button>
        {missing && !cfg.enabled ? <Button className="!px-2.5 !py-1 text-xs" onClick={() => useStore.setState({ settingsTab: "modules" })}><Package size={13} /> <span className="hidden sm:inline">{t("prov_to_modules")}</span></Button>
          : ready && <Toggle label={cfg.name || id} checked={!!cfg.enabled} onChange={(v) => save({ enabled: v })} />}
      </div>
      {terms && <TermsModal id={id} onClose={() => setTerms(false)} onAccepted={() => { runTest(); st.refreshProvider(id); }} />}
      {open && (
        <div className="fade-in mt-3 grid gap-3 sm:ps-5">
          {test && (
            <div className={`rounded-xl px-3 py-2 text-xs ${test.ok && !needsTerms ? "bg-ok/10 text-ok" : needsTerms ? "bg-warn/10 text-warn" : "bg-danger/10 text-danger"}`}>
              {needsTerms ? (
                <div className="flex flex-wrap items-center gap-2">
                  <span className="flex-1">{t("terms_needed")}</span>
                  <Button className="!px-2.5 !py-1" onClick={() => setTerms(true)}><FileText size={13} /> {t("terms_read_accept")}</Button>
                </div>
              ) : test.ok ? <>✓ {t("test_ok", { n: test.models, ms: test.ms })}</> : (
                <><div className="font-medium">✕ {err.title}</div><div className="mt-0.5 break-words font-mono text-[11px] opacity-80">{err.detail}</div></>
              )}
              {test.quota && <div className="mt-1 text-muted">{t("quota_left", { cr: test.quota.remaining_cr ?? "?", lvl: test.quota.level ?? "" })}</div>}
            </div>
          )}
          {cfg.local ? (
            <>
              {cfg.experimental && <Experimental kind={cfg.kind} />}
              <LocalPanel id={id} cfg={cfg} here={!!status} models={models} advanced={more} reload={reload} />
            </>
          ) : (
            <>
              {cfg.gateway && <div className="flex items-start gap-1.5 text-[11.5px] leading-snug text-muted"><Info size={12} className="mt-0.5 shrink-0" />{t("provider_gateway_note")}</div>}
              <div className="divide-y divide-line overflow-hidden rounded-xl border border-line">
                {addressFirst && address}
                {keyRow}
              </div>
              {models}
              <div className="overflow-hidden rounded-xl border border-line"><Advanced>{more}</Advanced></div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

const PROTOCOLS = (t) => [
  { value: "openai", label: t("proto_openai"), hint: "OpenAI, OpenRouter, Groq, LM Studio, EVREN, vLLM…" },
  { value: "ollama", label: "Ollama", hint: t("proto_ollama_hint") },
  { value: "anthropic", label: "Anthropic", hint: "Claude Messages API" },
  { value: "gemini", label: "Gemini (native)", hint: "generativelanguage.googleapis.com" },
];

// The first free id of the form base, base-2, base-3 ... (a second Ollama on another port is a new provider).
const freeId = (base, taken) => {
  if (!taken[base]) return base;
  for (let i = 2; i < 100; i += 1) if (!taken[`${base}-${i}`]) return `${base}-${i}`;
  return "";
};
const EMPTY_PROVIDER = { id: "", name: "", kind: "openai", base_url: "", local: false };

function AddProvider({ onClose, onAdded }) {
  const t = useT();
  const providers = useStore((x) => x.settings.providers) || {};
  const [f, setF] = useState(EMPTY_PROVIDER);
  const [key, setKey] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  // Ready providers: the local ones, and shipped cloud ones that were deleted
  const [presets, setPresets] = useState([]);
  const [picked, setPicked] = useState("");
  useEffect(() => { api.get("/api/providers/presets").then((r) => setPresets(r.presets || [])).catch(() => setPresets([])); }, []);
  const set = (k) => (e) => setF({ ...f, [k]: e?.target ? e.target.value : e });
  const single = (p) => !!p && (p.colibri || p.kind === "llamacpp"); // the app runs one of these itself
  const pick = (p) => {
    setErr("");
    setPicked(p?.id || "");
    if (!p) { setF(EMPTY_PROVIDER); return; }
    const id = single(p) ? p.id : freeId(p.id, providers);
    const extra = Object.fromEntries(["experimental", "colibri", "concurrency"].filter((k) => p[k] != null).map((k) => [k, p[k]]));
    setF({ ...EMPTY_PROVIDER, id, name: id === p.id ? p.name : `${p.name} (${id.split("-").pop()})`, kind: p.kind,
      base_url: p.base_url || "", local: !!p.local, ...extra });
  };
  const preset = presets.find((p) => p.id === picked);
  const again = !!preset && f.id === preset.id; // comes back as the app ships it: nothing to fill in
  const exists = !!f.id && !!providers[f.id];
  const save = async () => {
    setBusy(true); setErr("");
    try {
      const { id, ...body } = f;
      const st = useStore.getState();
      await api.put(`/api/providers/${id}`, { ...body, name: body.name || id, enabled: !!(body.local || key) });
      if (key && !body.local) await st.setSecret(`${id}_api_key`, key); // also asks for its models
      else { await st.refreshSettings(); if (body.local) st.refreshProvider(id); }
      st.notify(t("provider_added", { name: body.name || id }), "ok");
      onAdded(id);
      onClose();
    } catch (e) { setErr(e.message); setBusy(false); }
  };
  return (
    <Modal title={t("add_provider")} onClose={onClose} footer={<><Button variant="ghost" onClick={onClose}>{t("cancel")}</Button><Button variant="primary" disabled={busy || !f.id || exists || (!f.base_url && !again)} onClick={save}>{busy && <Loader2 size={14} className="animate-spin" />}{t("save")}</Button></>}>
      <div className="grid gap-3">
        {presets.length > 0 && (
          <div className="text-xs text-muted">
            {t("prov_preset_title")}
            <div className="mt-1 grid grid-cols-2 gap-2 sm:grid-cols-3" role="radiogroup" aria-label={t("prov_preset_title")}>
              {[null, ...presets].map((p) => {
                const on = (p?.id || "") === picked;
                return (
                  <button key={p?.id || "custom"} type="button" role="radio" aria-checked={on} disabled={single(p) && p.exists} onClick={() => pick(p)}
                    className={`flex min-h-11 flex-col items-start justify-center rounded-xl border px-3 py-1.5 text-start text-[13px] transition disabled:opacity-50 ${on ? "border-accent bg-accent-soft text-fg" : "border-line bg-elev text-fg hover:bg-hover"}`}>
                    <span className="flex items-center gap-1.5 font-medium">{!p ? <Plus size={13} /> : p.local ? <Cpu size={13} /> : <Cloud size={13} />}{p ? p.name : t("prov_preset_custom")}</span>
                    {p?.exists && <span className="text-[10.5px] text-subtle">{t("prov_preset_added")}</span>}
                  </button>
                );
              })}
            </div>
          </div>
        )}
        {again ? <div className="text-xs text-muted">{t("prov_preset_again")}</div> : (
          <>
            {preset && <div className="rounded-xl bg-accent-soft/60 px-3 py-2 text-xs text-muted">{t("prov_preset_second", { name: preset.name, id: f.id })}</div>}
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="text-xs text-muted">{t("name")}<input className={`${inputCls} mt-1`} value={f.name} onChange={set("name")} /></label>
              <label className="text-xs text-muted">{t("prov_id")}<input className={`${inputCls} mt-1 font-mono`} value={f.id} placeholder="my-provider" onChange={(e) => setF({ ...f, id: e.target.value.toLowerCase().replace(/[^a-z0-9_-]/g, "") })} /></label>
            </div>
            {exists && <div className="rounded-xl bg-warn/10 px-3 py-2 text-xs text-warn">{t("prov_id_exists", { id: f.id })}</div>}
            <label className="text-xs text-muted">{t("base_url")}<input className={`${inputCls} mt-1 font-mono`} value={f.base_url} placeholder="https://api.example.com/v1" onChange={set("base_url")} /></label>
            {!preset && <div className="text-xs text-muted">{t("protocol")}<div className="mt-1"><Select value={f.kind} onChange={set("kind")} options={PROTOCOLS(t)} /></div></div>}
            {!preset && <label className="flex items-center gap-2 text-[13px]"><Toggle label={t("prov_is_local")} checked={f.local} onChange={set("local")} /> {t("prov_is_local")}</label>}
          </>
        )}
        {(again ? !preset.local : !f.local) && (
          <label className="text-xs text-muted">{t("api_key")}<input className={`${inputCls} mt-1 font-mono`} type="password" autoComplete="off" value={key} placeholder={t("api_key_ph")} onChange={(e) => setKey(e.target.value)} /></label>
        )}
        {err && <div className="rounded-xl bg-danger/10 px-3 py-2 text-xs text-danger">{err}</div>}
      </div>
    </Modal>
  );
}

// How the local programs are now (starting, stopped, the model in memory): read at once when one changes, and every 4 s
// while this page is seen. mark: a switch just moved says so before the server has answered.
function useLocalStatus() {
  const [status, setStatus] = useState({});
  const tick = useStore((s) => s.localTick);
  const turn = useRef(0);
  const reload = useCallback(async () => {
    const mine = ++turn.current;
    try { const v = await api.get("/api/local/status"); if (mine === turn.current) setStatus(v); } catch { /* the app is restarting */ }
  }, []);
  const mark = useCallback((id, on) => {
    turn.current += 1; // an answer on its way was asked before the switch
    setStatus((s) => (s[id]?.installed ? { ...s, [id]: { ...s[id], power: on ? "starting" : "stopping", power_error: "" } } : s));
  }, []);
  useEffect(() => { reload(); }, [tick]);
  useEffect(() => { const i = setInterval(() => !document.hidden && reload(), 4000); return () => clearInterval(i); }, [reload]);
  return [status, reload, mark];
}

export default function Providers() {
  const t = useT();
  const s = useStore((x) => x.settings);
  const [q, setQ] = useState("");
  const [cq, setCq] = useState(""); // the cloud card's own search
  const [adding, setAdding] = useState(false);
  const [openId, setOpenId] = useState("");
  const [rest, setRest] = useState(false); // the cloud providers without a key are shown
  const [status, reload, mark] = useLocalStatus();
  const { local, clouds, keyed, other } = useMemo(() => {
    const all = Object.entries(s.providers).filter(([id, c]) => !q || `${id} ${c.name}`.toLowerCase().includes(q.toLowerCase()));
    const has = (id) => !!s.secrets?.[`${id}_api_key`];
    const cl = cq.trim().toLowerCase(), cloud = all.filter(([, c]) => !c.local), hit = cloud.filter(([id, c]) => !cl || `${id} ${c.name}`.toLowerCase().includes(cl));
    return { local: all.filter(([, c]) => c.local), clouds: cloud.length, keyed: hit.filter(([id]) => has(id)), other: hit.filter(([id]) => !has(id)) };
  }, [s.providers, s.secrets, q, cq]);
  const card = ([id, cfg]) => (
    <ProviderCard key={id} id={id} cfg={cfg} hasKey={!!s.secrets?.[`${id}_api_key`]} status={status[id]} open={openId === id} setOpen={(v) => setOpenId(v ? id : "")} reload={reload} mark={mark} />
  );
  const showRest = rest || !!q || !!cq || !keyed.length;
  return (
    <Page>
      <div className="flex gap-2">
        <div className="relative min-w-0 flex-1">
          <Search size={14} className="absolute start-3 top-1/2 -translate-y-1/2 text-subtle" />
          <input className={`${inputCls} ps-9`} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search_providers")} />
        </div>
        <Button variant="primary" onClick={() => setAdding(true)} title={t("add_provider")}><Plus size={15} /><span className="hidden sm:inline">{t("add_provider")}</span></Button>
      </div>
      {local.length > 0 && (
        <Card title={<span className="flex items-center gap-2"><Cpu size={15} />{t("local_providers")}</span>} desc={t("local_providers_desc")}>
          {local.map(card)}
          {!q && <ModelPool key="pool" status={status} />}
          {!q && <MemoryGuard key="guard" />}
        </Card>
      )}
      {!q && <ExternalAgents />}
      {clouds > 0 && (
        <Card title={<span className="flex items-center gap-2"><Cloud size={15} />{t("cloud_providers")}</span>} desc={t("cloud_providers_desc")}>
          {/* one list: a provider keeps its open card when its first key moves it from the lower part to the upper */}
          {[!q && <div key="+find" className="px-4 py-3 sm:px-5"><div className="relative">
              <Search size={14} className="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-subtle" />
              <input className={`${inputCls} ps-9`} value={cq} onChange={(e) => setCq(e.target.value)} placeholder={t("search_providers")} aria-label={t("search_providers")} />
            </div></div>,
            ...keyed.map(card),
            cq && !keyed.length && !other.length && <div key="+none" className="py-6 text-center text-[13px] text-subtle">{t("no_results")}</div>,
            !q && !cq && keyed.length > 0 && other.length > 0 && (
              <button key="+rest" type="button" onClick={() => setRest(!rest)} aria-expanded={rest} className="flex w-full items-center gap-2 px-4 py-3 text-start text-[13px] font-medium hover:bg-hover/60 sm:px-5">
                <KeyRound size={14} className="shrink-0 text-subtle" />{t("prov_others")}
                <span className="text-xs font-normal text-subtle">{other.length}</span>
                <ChevronDown size={14} className={`ms-auto shrink-0 text-subtle transition ${rest ? "rotate-180" : ""}`} />
              </button>
            ),
            ...(showRest ? [<Paged key="+pages" items={other} size={12} reset={`${q}|${cq}`}>{card}</Paged>] : other.filter(([id]) => id === openId).map(card))]}
        </Card>
      )}
      {local.length + clouds === 0 && <div className="py-8 text-center text-[13px] text-subtle">{t("no_results")}</div>}
      {adding && <AddProvider onClose={() => setAdding(false)} onAdded={(id) => { setQ(""); setCq(""); setOpenId(id); reload(); }} />}
    </Page>
  );
}
