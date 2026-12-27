import { Paged } from "../Pager";
import { useEffect, useMemo, useState } from "react";
import { ChevronDown, Eye, EyeOff, KeyRound, Loader2, RefreshCw, Save, Search, Server, X, Zap, Film, Play } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { api } from "../../lib/api";
import { serviceError } from "../../lib/errors";
import { Button, Toggle, inputCls } from "../ui";
import Select from "../Select";
import { Advanced, useDraft } from "./parts";

// One outside service (search, maps, images, video, stock photos, cloud voices): key, switch, test, model.
// Services whose model the user may pick (only models of that kind: image models for images, video models for video)
const PICKS_MODEL = { media: new Set(["gemini", "cloudflare", "huggingface", "together", "openai", "stability"]), video: new Set(["veo", "fal", "replicate", "runway"]),
  voice_cloud: new Set(["openai", "gemini"]) };  // ElevenLabs: its own panel on the Voices page

// One account's key, used by the chat provider and by every service of that account
const SHARED_KEYS = new Set(["gemini_api_key", "openai_api_key", "cloudflare_api_key", "huggingface_api_key", "together_api_key"]);

function ModelPick({ kind, section, sid }) {
  const t = useT();
  const [d, setD] = useState(null);
  const chosen = useStore((x) => x.settings?.[section]?.models?.[sid]) || "";
  useEffect(() => { api.get(kind === "voice" ? `/api/voices/cloud/models/${sid}` : `/api/media/models/${kind}/${sid}`).then(setD).catch(() => setD({ choices: [] })); }, [kind, sid, chosen]);
  if (!d) return null;
  const list = d.choices || [];
  const cur = chosen || d.current || d.default;
  const opts = list.includes(cur) || !cur ? list : [cur, ...list];
  const label = t(kind === "video" ? "media_model_video" : kind === "voice" ? "ct_model" : "media_model_image");
  return (
    <div className="text-xs text-muted">{label}
      <span className="text-subtle"> · {t("media_model_desc", { d: d.default || "-" })}</span>
      <div className="mt-1">
        <Select value={cur || ""} mono searchable={opts.length > 6} ariaLabel={label}
          onChange={(v) => useStore.getState().updateSettings({ [section]: { models: { [sid]: v === d.default ? "" : v } } })}
          options={opts.map((m) => {
            const preview = /preview|exp|beta/i.test(m);
            return { value: m, label: m, group: m === d.default ? t("default") : preview ? t("mp_preview") : t("mp_stable"),
              badge: m === d.default ? t("default") : preview ? "preview" : undefined,
              dot: m === d.default ? "var(--ok)" : preview ? "var(--warn)" : "var(--accent)" };
          }).sort((a, b) => (a.value === d.default ? -1 : b.value === d.default ? 1 : (a.badge === "preview") - (b.badge === "preview")))} />
      </div>
    </div>
  );
}

// This app's own SearXNG (installer / Install button): its state, the main search settings and every engine switch,
// saved into SearXNG's own settings file (data/searxng/settings.yml) and applied by a restart.
const SX_LANGS = ["auto", "tr", "en", "de", "fr", "es", "it", "pt", "nl", "ru", "ar", "fa", "ja", "zh", "ko"];
const SX_AUTOCOMPLETE = ["", "duckduckgo", "google", "brave", "qwant", "wikipedia", "startpage", "yandex", "swisscows"];
const SX_CATS = { general: "sx_cat_general", news: "sx_cat_news", images: "sx_cat_images", videos: "sx_cat_videos",
  science: "sx_cat_science", it: "sx_cat_it", map: "sx_cat_map", music: "sx_cat_music", files: "sx_cat_files",
  "social media": "sx_cat_social", other: "sx_cat_other", web: "sx_cat_web", packages: "sx_cat_packages",
  repos: "sx_cat_repos", dictionaries: "sx_cat_dictionaries", translate: "sx_cat_translate", weather: "sx_cat_weather",
  movies: "sx_cat_movies", books: "sx_cat_books", shopping: "sx_cat_shopping", apps: "sx_cat_apps", radio: "sx_cat_radio",
  lyrics: "sx_cat_lyrics", currency: "sx_cat_currency", "scientific publications": "sx_cat_scipub", "q&a": "sx_cat_qa",
  icons: "sx_cat_icons", "stock images": "sx_cat_stock", "software wikis": "sx_cat_swwiki", blogs: "sx_cat_blogs",
  define: "sx_cat_define", cargo: "sx_cat_cargo", wikimedia: "sx_cat_wikimedia" };
const SX_EMPTY = { options: {}, engines: {}, dns: null };

function SearxPanel({ off, onState }) {
  const t = useT();
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState("");
  const [draft, setDraft] = useState(SX_EMPTY);
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("general");
  const load = () => api.get("/api/searxng").then(setD).catch((e) => setD({ error: e.message }));
  useEffect(() => { load(); }, []);
  const isDraft = Object.keys(draft.options).length > 0 || Object.keys(draft.engines).length > 0 || draft.dns !== null;
  useDraft(isDraft);
  const running = d?.job?.state === "running";
  useEffect(() => { // it starts with the first search and stops with its switch: read again while this is open
    const id = setInterval(() => !document.hidden && load(), running ? 2000 : 8000);
    return () => clearInterval(id);
  }, [running]);
  useEffect(() => { onState?.(!!d?.running); }, [!!d?.running]);
  const engines = d?.engines || [];
  const cats = useMemo(() => {
    const n = {};
    for (const e of engines) for (const c of e.categories.length ? e.categories : ["other"]) n[c] = (n[c] || 0) + 1;
    return Object.entries(n).sort((a, b) => b[1] - a[1]).map(([c]) => c);
  }, [engines]);
  if (!d) return <div className="flex items-center gap-2 text-xs text-subtle"><Loader2 size={13} className="animate-spin" />{t("loading")}</div>;
  const act = async (name, fn) => {
    setBusy(name);
    try {
      const r = await fn();
      setD((x) => ({ ...x, ...r }));
      if (name === "save") { setDraft(SX_EMPTY); useStore.getState().notify(t("sx_saved"), "ok"); }
    } catch (e) { useStore.getState().notify(e.message, "error"); }
    setBusy("");
  };
  const job = d.job || {};
  if (!d.installed) {
    return (
      <div className="grid gap-2 rounded-xl border border-line p-3 text-xs">
        <div className="font-semibold text-fg">{t("sx_title")}</div>
        <p className="text-muted">{t("sx_not_installed")}</p>
        {running ? (
          <div className="grid gap-1">
            <div className="h-1.5 overflow-hidden rounded-full bg-hover"><div className="h-full bg-accent transition-all" style={{ width: `${Math.round((job.frac || 0) * 100)}%` }} /></div>
            <span className="text-subtle">{t("sx_installing", { pct: Math.round((job.frac || 0) * 100) })} · {job.detail}</span>
          </div>
        ) : <div><Button variant="primary" className="!px-2.5 !py-1" onClick={() => act("install", () => api.post("/api/searxng/install"))} disabled={!!busy}><Server size={13} />{t("sx_install")}</Button></div>}
        {job.state === "error" && <div className="break-words text-danger">{job.error}</div>}
      </div>
    );
  }
  const opt = { ...d.options, ...draft.options };
  const setOpt = (k, v) => setDraft((x) => ({ ...x, options: { ...x.options, [k]: v } }));
  const on = (e) => draft.engines[e.name] ?? e.enabled;
  const setOn = (names, v) => setDraft((x) => ({ ...x, engines: { ...x.engines, ...Object.fromEntries(names.map((n) => [n, v])) } }));
  const shown = engines.filter((e) => (cat === "*" || (e.categories.length ? e.categories : ["other"]).includes(cat))
    && (!q || e.name.toLowerCase().includes(q.toLowerCase()) || (e.shortcut || "").toLowerCase() === q.toLowerCase()));
  const dirty = isDraft;
  const catLabel = (c) => (SX_CATS[c] ? t(SX_CATS[c]) : c);
  const numField = (k, label, step) => (
    <label className="text-xs text-muted">{t(label)}
      <input type="number" step={step} min="0" className={`${inputCls} mt-1`} value={opt[k] ?? ""}
        onChange={(e) => setOpt(k, e.target.value === "" ? "" : Number(e.target.value))} />
    </label>
  );
  return (
    <div className="divide-y divide-line rounded-xl border border-line">
      <div className="flex flex-wrap items-center gap-2 p-3 text-xs">
        <span className={`h-2 w-2 rounded-full ${d.running ? "bg-ok" : "bg-warn"}`} />
        <span className="font-semibold text-fg">{t("sx_title")}</span>
        <span className="text-muted">{d.running ? t("sx_running") : t(off ? "pw_off" : "rt_waits")}</span>
        <Button className="ms-auto !px-2.5 !py-1" onClick={() => act("restart", () => api.post("/api/searxng/restart"))} disabled={!!busy || off}>
          {busy === "restart" ? <Loader2 size={13} className="animate-spin" /> : d.running ? <RefreshCw size={13} /> : <Play size={13} />}{d.running ? t("sx_restart") : t("sx_start")}</Button>
      </div>
      <div className="grid gap-2 p-3 sm:grid-cols-2">
        <label className="text-xs text-muted">{t("sx_lang")}
          <div className="mt-1"><Select value={opt.default_lang || "auto"} ariaLabel={t("sx_lang")} onChange={(v) => setOpt("default_lang", v)}
            options={SX_LANGS.map((l) => ({ value: l, label: l === "auto" ? t("sx_lang_auto") : l }))} /></div>
        </label>
        <label className="text-xs text-muted">{t("sx_safe")}
          <div className="mt-1"><Select value={String(opt.safe_search ?? 0)} ariaLabel={t("sx_safe")} onChange={(v) => setOpt("safe_search", Number(v))}
            options={[0, 1, 2].map((n) => ({ value: String(n), label: t(`sx_safe_${n}`) }))} /></div>
        </label>
      </div>
      <Advanced title={t("sx_engines")} desc={d.running ? t("sx_engines_count", { on: engines.filter(on).length, n: engines.length }) : t("sx_no_engines")}>
        {d.running && (
          <div className="grid gap-2 p-3">
            <div className="relative">
              <Search size={12} className="absolute start-2 top-1/2 -translate-y-1/2 text-subtle" />
              <input className={`${inputCls} !py-1 ps-6 text-xs`} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("sx_search_ph")} />
            </div>
            <div className="flex flex-wrap gap-1">
              {["*", ...cats].map((c) => {
                const list = c === "*" ? engines : engines.filter((e) => (e.categories.length ? e.categories : ["other"]).includes(c));
                return (
                  <button key={c} onClick={() => setCat(c)}
                    className={`rounded-md px-2 py-0.5 text-[11px] ${cat === c ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"}`}>
                    {c === "*" ? t("sx_cat_all") : catLabel(c)} <span className="opacity-70">{list.filter(on).length}/{list.length}</span></button>
                );
              })}
            </div>
            <div className="flex gap-3 text-[11px]">
              <button className="text-accent hover:underline" onClick={() => setOn(shown.map((e) => e.name), true)}>{t("sx_all_on")}</button>
              <button className="text-accent hover:underline" onClick={() => setOn(shown.map((e) => e.name), false)}>{t("sx_all_off")}</button>
            </div>
            <div className="grid gap-x-4 sm:grid-cols-2">
              <Paged items={shown} size={24} className="!px-0">{(e) => (
                <div key={e.name} className="flex items-center gap-2 border-b border-line py-1.5">
                  <span className={`min-w-0 flex-1 truncate text-xs ${on(e) ? "text-fg" : "text-subtle"}`}>{e.name}
                    {e.shortcut && <span className="ms-1.5 rounded bg-hover px-1 font-mono text-[10px] text-muted">!{e.shortcut}</span>}
                    {(draft.engines[e.name] !== undefined || e.changed) && <span className="ms-1.5 text-[10px] text-warn">{t("sx_changed")}</span>}
                  </span>
                  <Toggle checked={on(e)} label={e.name} onChange={(v) => setOn([e.name], v)} />
                </div>
              )}</Paged>
            </div>
          </div>
        )}
      </Advanced>
      <Advanced>
        <div className="grid gap-2 p-3 sm:grid-cols-2">
          {numField("request_timeout", "sx_timeout", "0.5")}
          {numField("max_request_timeout", "sx_max_timeout", "0.5")}
          {numField("retries", "sx_retries", "1")}
          <label className="text-xs text-muted">{t("sx_autocomplete")}
            <div className="mt-1"><Select value={opt.autocomplete || ""} ariaLabel={t("sx_autocomplete")} onChange={(v) => setOpt("autocomplete", v)}
              options={SX_AUTOCOMPLETE.map((x) => ({ value: x, label: x || t("sx_off") }))} /></div>
          </label>
          {d.backend === "wsl" && (
            <label className="text-xs text-muted sm:col-span-2">{t("sx_dns")}<span className="text-subtle"> · {t("sx_dns_desc")}</span>
              <input className={`${inputCls} mt-1 font-mono`} value={draft.dns ?? (d.dns || []).join(", ")}
                onChange={(e) => setDraft((x) => ({ ...x, dns: e.target.value }))} placeholder="1.1.1.1, 8.8.8.8" />
            </label>
          )}
          <div className="flex items-center justify-between gap-2 text-xs text-muted sm:col-span-2">{t("sx_http2")}
            <Toggle checked={!!opt.enable_http2} label={t("sx_http2")} onChange={(v) => setOpt("enable_http2", v)} /></div>
          <div className="truncate font-mono text-[10.5px] text-subtle sm:col-span-2" title={d.settings_file}>{d.backend === "docker" ? "Docker" : `WSL · ${d.distro}`} · {d.url}</div>
        </div>
      </Advanced>
      {dirty && (
        <div className="flex flex-wrap items-center justify-end gap-2 p-3">
          <Button variant="ghost" className="!px-2.5 !py-1" onClick={() => setDraft(SX_EMPTY)} disabled={!!busy}>{t("sx_discard")}</Button>
          <Button variant="primary" className="!px-2.5 !py-1" disabled={!!busy}
            onClick={() => act("save", () => api.put("/api/searxng", {
              options: Object.keys(draft.options).length ? draft.options : null,
              engines: Object.keys(draft.engines).length ? draft.engines : null,
              dns: draft.dns === null ? null : draft.dns.split(/[\s,]+/).filter(Boolean),
            }))}>
            {busy === "save" ? <Loader2 size={13} className="animate-spin" /> : <Save size={13} />}{t("sx_save")}</Button>
        </div>
      )}
    </div>
  );
}

const NO_CONF = {};
const fieldsOf = (svc, conf) => (svc.fields || []).filter((f) => !f.optional).every((f) => conf[f.field]);
// Set up and usable: a free service, or one whose key and ids are saved (whether it is switched on is conf.disabled)
export const serviceReady = (svc, secrets, conf) => !!(svc.free || ((svc.secret ? secrets?.[svc.secret] : true)
  && fieldsOf(svc, conf || NO_CONF) && (svc.secret || (svc.fields || []).length)));

// How many services of a list are in use now: follows every switch and key at once
export function useServicesOn(list, section) {
  return useStore((x) => list.filter((svc) => serviceReady(svc, x.settings?.secrets, x.settings?.[section])
    && !(x.settings?.[section]?.disabled || []).includes(svc.id)).length);
}

// A kind's services: the ones set up first (pin: always among them), the rest behind one closed line. All of them are one
// keyed list, so a service whose key was just saved moves up with its open card and its test result.
export function ServiceList({ list, section, kind, statusOf, onTested }) {
  const t = useT();
  const secrets = useStore((x) => x.settings?.secrets);
  const conf = useStore((x) => x.settings?.[section]) || NO_CONF;
  const [open, setOpen] = useState(false);
  const mine = list.filter((svc) => svc.pin || serviceReady(svc, secrets, conf));
  const rest = list.filter((svc) => !mine.includes(svc));
  const [n, setN] = useState(rest.length);
  if (n !== rest.length) { // a removed key moves its card down: it stays in sight
    setN(rest.length);
    if (rest.length > n) setOpen(true);
  }
  const card = (svc) => <ServiceCard key={svc.id} svc={svc} section={section} kind={kind} status={statusOf?.(svc.id)} onTested={onTested} />;
  return [
    ...mine.map(card),
    rest.length > 0 && (
      <button key="_rest" type="button" onClick={() => setOpen(!open)} aria-expanded={open}
        className="flex w-full items-center gap-3 px-4 py-3 text-start hover:bg-hover/60 sm:px-5">
        <span className="min-w-0 flex-1"><span className="block text-[13px] font-medium">{t("svc_more", { n: rest.length })}</span>
          <span className="block truncate text-xs text-subtle">{rest.map((x) => x.name.replace(/ \(.*/, "")).join(", ")}</span></span>
        <ChevronDown size={15} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
    ),
    ...(open ? rest.map(card) : []),
  ];
}

export function ServiceCard({ svc, section, kind, status, onTested }) {
  const t = useT();
  const st = useStore.getState();
  const has = useStore((x) => (svc.secret ? !!x.settings?.secrets?.[svc.secret] : true));
  const conf = useStore((x) => x.settings?.[section]) || NO_CONF; // a missing section must not be a new {} on every render (endless re-render)
  const off = (conf.disabled || []).includes(svc.id);
  const [open, setOpen] = useState(false);
  const [key, setKey] = useState("");
  const [show, setShow] = useState(false);
  const [vals, setVals] = useState({});
  const [test, setTest] = useState(null);
  const [busy, setBusy] = useState(false);
  const ready = svc.free || (has && fieldsOf(svc, conf) && !!(svc.secret || (svc.fields || []).length));
  const dirty = Object.entries(vals).some(([k, v]) => v !== (conf[k] || ""));
  useDraft(dirty || !!key);
  const [up, setUp] = useState(null); // the app's own SearXNG: runs now?
  useEffect(() => { if (svc.id === "searxng") api.get("/api/modules/power").then((r) => setUp(r.searxng ? r.searxng.run === "on" : null)).catch(() => {}); }, [off]);
  // after saving, the field shows the stored value again (it may later change from the provider card)
  const saveFields = async () => { if (dirty) { await st.updateSettings({ [section]: Object.fromEntries(Object.entries(vals).map(([k, v]) => [k, v.trim()])) }); setVals({}); } };
  const saveKey = async () => { if (!key) return; await st.setSecret(svc.secret, key); setKey(""); setTest(null); onTested?.(); };
  const dropKey = async () => {
    if (SHARED_KEYS.has(svc.secret) && !(await st.confirm({ title: svc.name, message: t("svc_shared_confirm"), confirmLabel: t("delete"), danger: true }))) return;
    await st.setSecret(svc.secret, null);
    setTest(null);
    st.notify(t("key_removed"), "ok");
    onTested?.();
  };
  const toggle = async (v) => {
    const now = useStore.getState().settings?.[section]?.disabled || []; // two quick switches: the second starts from the first
    await st.updateSettings({ [section]: { disabled: v ? now.filter((x) => x !== svc.id) : [...new Set([...now, svc.id])] } });
    onTested?.();
  };
  const runTest = async (real = false) => {
    setBusy(true); setTest(null); setOpen(true);
    try {
      await saveKey(); await saveFields();
      const path = kind === "maps" ? "maps" : kind === "media" ? "media" : kind === "stock" ? "stock" : kind === "video" ? "video" : kind === "voice" ? "voices/cloud" : "web";
      setTest(await api.post(`/api/${path}/test/${svc.test || svc.id}${real === true ? "?real=true" : ""}`, { q: "" }));
    } catch (e) { setTest({ ok: false, error: e.message }); }
    setBusy(false);
    onTested?.();
  };
  const blocked = !!status?.blocked;
  const dot = !svc.system && (off || !ready || up === false) ? "bg-active" : test ? (test.ok ? "bg-ok" : "bg-danger") : blocked || (status?.last_error && !svc.system) ? "bg-warn" : "bg-ok";
  return (
    <div className="px-4 py-3 sm:px-5">
      <div className="flex items-center gap-3">
        <span className={`h-2 w-2 shrink-0 rounded-full ${dot}`} />
        <button onClick={() => setOpen(!open)} className="flex min-w-0 flex-1 items-center gap-2 text-start">
          <span className="min-w-0 text-[13px] font-semibold leading-snug [overflow-wrap:anywhere] sm:truncate">{svc.name}</span>
          {up === false && !off && <span className="shrink-0 rounded-md bg-hover px-1.5 py-px text-[10px] text-muted">{t("rt_waits")}</span>}
          {svc.free ? <span className="hidden shrink-0 rounded-md bg-ok/10 px-1.5 py-px text-[10px] text-ok sm:inline">{t("free_no_key")}</span>
            : has && svc.secret ? <KeyRound size={12} className="shrink-0 text-ok" />
              : !svc.secret ? (ready ? null : <span className="hidden shrink-0 rounded-md bg-hover px-1.5 py-px text-[10px] text-muted sm:inline">{t("svc_setup")}</span>) : <span className="hidden shrink-0 rounded-md bg-hover px-1.5 py-px text-[10px] text-muted sm:inline">{t("key_missing_short")}</span>}
          {has && svc.secret && !ready && <span className="hidden shrink-0 rounded-md bg-warn/10 px-1.5 py-px text-[10px] text-warn sm:inline">{t("svc_setup")}</span>}
          <ChevronDown size={14} className={`ms-auto shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
        </button>
        <Button onClick={() => runTest()} disabled={busy || (!ready && !key)} className="!px-2.5 !py-1">{busy ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}<span className="hidden sm:inline">{t("test")}</span></Button>
        <Toggle checked={!!ready && !off} disabled={!ready || svc.system} label={svc.name} onChange={toggle} />
      </div>
      {open && (
        <div className="fade-in mt-3 grid gap-3 ps-5">
          <p className="text-xs leading-snug text-muted">{t(svc.desc)}{svc.doc && <> · <a href={svc.doc} target="_blank" rel="noreferrer" className="text-accent hover:underline">{t("docs_link")}</a></>}</p>
          {status && (
            <div className="flex flex-wrap gap-1.5 text-[11px]">
              {svc.system ? <span className="rounded-md bg-hover px-1.5 py-0.5 text-muted">{t("svc_system")}</span>
                : status.active ? <span className="rounded-md bg-ok/10 px-1.5 py-0.5 text-ok">{t("svc_active")}</span>
                  : <span className="rounded-md bg-hover px-1.5 py-0.5 text-muted">{!status.keyed ? t("svc_no_key") : status.blocked ? t("svc_out") : t("svc_off")}</span>}
              {blocked && <span className="rounded-md bg-warn/10 px-1.5 py-0.5 text-warn">{t("svc_until", { time: status.blocked_until })}</span>}
              {status.today > 0 && <span className="rounded-md bg-hover px-1.5 py-0.5 text-muted">{t("svc_today", { n: status.today })}</span>}
              {status.month > 0 && <span className="rounded-md bg-hover px-1.5 py-0.5 text-muted">{t("svc_month", { n: status.month })}</span>}
              {status.window_max && <span className="rounded-md bg-hover px-1.5 py-0.5 text-muted">{t("svc_window", { n: status.window_used, max: status.window_max })}</span>}
              {status.remaining != null && <span className="rounded-md bg-hover px-1.5 py-0.5 text-muted">{t("svc_remaining", { n: status.remaining, max: status.limit ?? "?" })}</span>}
              {status.last_error && !blocked && <span className="max-w-full truncate rounded-md bg-danger/10 px-1.5 py-0.5 text-danger" title={status.last_error}>{serviceError(t, status.last_error).title}</span>}
              {blocked && status.reason && <span className="max-w-full truncate rounded-md bg-warn/10 px-1.5 py-0.5 text-warn" title={status.reason}>{serviceError(t, status.reason).title}</span>}
            </div>
          )}
          {svc.secret && (
            <label className="text-xs text-muted">{t("api_key")}
              <div className="mt-1 flex gap-2">
                <div className="relative flex-1">
                  <input className={`${inputCls} pe-16 font-mono ${key ? "!border-warn" : ""}`} type={show ? "text" : "password"} value={key} autoComplete="off"
                    placeholder={has ? "••••••••••••  " + t("key_saved") : svc.ph} onChange={(e) => setKey(e.target.value)} onKeyDown={(e) => e.key === "Enter" && saveKey()} />
                  <div className="absolute end-1.5 top-1/2 flex -translate-y-1/2 gap-0.5">
                    <button onClick={() => setShow(!show)} className="rounded-md p-1 text-subtle hover:bg-hover">{show ? <EyeOff size={14} /> : <Eye size={14} />}</button>
                    {has && !key && <button title={t("delete")} onClick={dropKey} className="rounded-md p-1 text-subtle hover:bg-hover hover:text-danger"><X size={14} /></button>}
                  </div>
                </div>
                {key && <Button variant="primary" onClick={saveKey}><Save size={14} /> {t("save")}</Button>}
              </div>
              {SHARED_KEYS.has(svc.secret) && <div className="mt-1 text-[11px] text-subtle">{t("svc_shared_key")}</div>}
            </label>
          )}
          {PICKS_MODEL[section]?.has(svc.id) && has && <ModelPick kind={section === "video" ? "video" : section === "voice_cloud" ? "voice" : "image"} section={section} sid={svc.id} />}
          {kind === "video" && ready && (
            <div className="flex flex-wrap items-center gap-2 text-[11.5px] text-subtle">
              <Button onClick={() => runTest(true)} disabled={busy} className="!px-2.5 !py-1"><Film size={13} />{t("video_real_test")}</Button>
              <span>{t(svc.free ? "video_real_test_free" : "video_real_test_paid")}</span>
            </div>
          )}
          {(svc.fields || []).map((f) => (
            <label key={f.field} className="text-xs text-muted">{t(f.label)}{f.desc && <span className="text-subtle"> · {t(f.desc)}</span>}
              <div className="mt-1 flex gap-2">
                <input className={`${inputCls} font-mono ${(vals[f.field] ?? conf[f.field] ?? "") !== (conf[f.field] || "") ? "!border-warn" : ""}`}
                  value={vals[f.field] ?? conf[f.field] ?? ""} placeholder={f.ph} onChange={(e) => setVals({ ...vals, [f.field]: e.target.value })}
                  onKeyDown={(e) => e.key === "Enter" && saveFields()} />
                {(vals[f.field] ?? conf[f.field] ?? "") !== (conf[f.field] || "") && <Button variant="primary" onClick={saveFields}><Save size={14} /></Button>}
              </div>
            </label>
          ))}
          {svc.id === "searxng" && <SearxPanel off={off} onState={setUp} />}
          {test && (
            <div className={`fade-in rounded-xl px-3 py-2 text-xs ${test.ok ? "bg-ok/10 text-ok" : "bg-danger/10 text-danger"}`}>
              {test.ok ? <>✓ {t("service_test_ok", { n: test.count, ms: test.ms })}</> : <><div className="font-medium">✕ {serviceError(t, test.error).title}</div>
                <details className="mt-0.5"><summary className="cursor-pointer text-[11px] opacity-70">{t("svc_details")}</summary><div className="mt-0.5 break-words font-mono text-[11px] opacity-80">{test.error}</div></details></>}
              {test.results?.length > 0 && (
                <div className="mt-1.5 space-y-0.5 text-muted">
                  {test.results.map((r, i) => <div key={i} className="truncate">{r.url ? <a href={r.url} target="_blank" rel="noreferrer" className="hover:underline">{r.title || r.url}</a> : r.title}</div>)}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
