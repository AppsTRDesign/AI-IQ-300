import { dec } from "../../lib/num";
import { useEffect, useState } from "react";
import { Loader2, Search, Trash2, HardDrive, Power, Film, Image, Camera, MapPin, AppWindow } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { api } from "../../lib/api";
import { Button, Toggle, inputCls } from "../ui";
import Select from "../Select";
import { Advanced, Card, Page, Row, Segmented } from "./parts";
import LocalImageCard from "./LocalImageCard";
import { ServiceList, useServicesOn } from "./ServiceCard";

// Settings page: Web and media. Two views: what the agent searches and browses with, and what makes pictures and video.
const ENGINE_STATE = { ok: "text-ok", resting: "text-subtle", empty: "text-subtle", blocked: "text-warn", "off-topic": "text-warn", error: "text-danger" };
// A search engine's state in the user's language; a state the language file does not know shows as the backend sent
// it (t() gives the key back for a missing key, so `t(k) || v` printed "engine_timeout" - audit F8).
const engineState = (t, v) => {
  const s = v.split(/[ :]/)[0];
  const k = `engine_${s}`;
  return ENGINE_STATE[s] && t(k) !== k ? t(k) : v;
};

function BrowserAgentCard() {
  const t = useT();
  const s = useStore((x) => x.settings);
  const st = useStore.getState();
  const [status, setStatus] = useState(null);
  const [busy, setBusy] = useState("");
  const cfg = s.browser || { visible: true, channel: "" };
  const load = () => api.get("/api/browser/status").then(setStatus).catch(() => setStatus(null));
  // Open / closed window and its tabs: every 10 s while this card is on screen and the page is visible
  useEffect(() => { load(); const i = setInterval(() => !document.hidden && load(), 10000); return () => clearInterval(i); }, []);
  const act = async (name, fn) => {
    setBusy(name);
    try {
      const r = await fn();
      if (r?.ok === false) st.notify(name === "reset" ? t("browser_reset_failed") : t("pw_failed", { name: t("browser_agent") }), "error");
      else st.notify(t(name === "reset" ? "browser_reset_done" : "browser_closed"), "ok");
      await load();
    } catch (e) { st.notify(e.message, "error"); }
    setBusy("");
  };
  const mb = status?.profile_bytes || 0;
  const fast = cfg.channel === "fast"; // the quick reader never has a window
  const set = (p) => st.updateSettings({ browser: p }).then(load);
  return (
    <Card title={<Title icon={AppWindow} text={t("browser_agent")} />} desc={t("browser_agent_desc")}>
      {status?.mcp && <p className="bg-hover/40 px-4 py-2.5 text-xs text-muted @md:px-5">{t("browser_mcp_on")}</p>}
      <div className={`divide-y divide-line ${status?.mcp ? "opacity-55" : ""}`}>
      <Row tight label={t("browser_visible")} desc={t(fast ? "browser_channel_fast_hint" : "browser_visible_desc")}>
        <Toggle checked={!fast && cfg.visible !== false} disabled={fast} label={t("browser_visible")} onChange={(v) => set({ visible: v })} />
      </Row>
      {status?.stale && <p className="px-4 py-2.5 text-xs text-warn @md:px-5">{t("browser_stale")}</p>}
      <Row stack label={t("browser_profile")} desc={t("browser_profile_desc")}>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-line bg-bg px-3 py-2.5">
          <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-hover text-muted"><HardDrive size={15} /></span>
          <div className="min-w-0 leading-tight">
            <div className="text-[13px] font-medium">{mb > 0 ? `${dec(mb / 1e6, 1)} MB` : t("browser_profile_empty")}</div>
            <div className={`text-[11px] ${status?.running ? "text-ok" : "text-subtle"}`}>
              {status?.running ? t("browser_running", { n: status.tabs?.length || 0 }) : t("browser_not_running")}</div>
          </div>
          <div className="ms-auto flex flex-wrap items-center gap-2">
            <Button className="whitespace-nowrap" onClick={() => useStore.getState().browse({})}><AppWindow size={13} /> {t("lb_open")}</Button>
            {status?.running && (
              <Button className="whitespace-nowrap" onClick={() => act("close", () => api.post("/api/browser/close"))} disabled={!!busy}>
                {busy === "close" ? <Loader2 size={13} className="animate-spin" /> : <Power size={13} />} {t("browser_close")}
              </Button>
            )}
            <Button variant="danger" className="whitespace-nowrap" disabled={!!busy || mb === 0}
              onClick={async () => (await useStore.getState().confirm({ title: t("browser_forget_signins"), message: t("browser_forget_confirm"), confirmLabel: t("browser_forget_signins"), danger: true })) && act("reset", () => api.post("/api/browser/reset"))}>
              {busy === "reset" ? <Loader2 size={13} className="animate-spin" /> : <Trash2 size={13} />} {t("browser_forget_signins")}
            </Button>
          </div>
        </div>
      </Row>
      </div>
      <Advanced>
        <div className={`divide-y divide-line ${status?.mcp ? "opacity-55" : ""}`}>
        <Row tight label={t("browser_dismiss")} desc={t("browser_dismiss_desc")}>
          <Toggle checked={cfg.dismiss_popups !== false} label={t("browser_dismiss")} onChange={(v) => set({ dismiss_popups: v })} />
        </Row>
        <Row label={t("browser_channel")} desc={t("browser_channel_desc")}>
          <Select value={cfg.channel || ""} onChange={(v) => set({ channel: v })}
            options={[{ value: "", label: t("browser_channel_bundled") }, { value: "fast", label: t("browser_channel_fast") },
              { value: "chrome", label: "Google Chrome" }, { value: "msedge", label: "Microsoft Edge" }]} />
        </Row>
        </div>
        <Row label={t("browser_engine")} desc={t("browser_engine_desc")}>
          {/* "Playwright MCP" of earlier versions did what "automatic" does */}
          <Select value={cfg.engine === "builtin" ? "builtin" : "auto"} onChange={(v) => set({ engine: v })}
            options={[{ value: "auto", label: t("browser_engine_auto") }, { value: "builtin", label: t("browser_engine_builtin") }]} />
        </Row>
      </Advanced>
      <p className="px-4 py-3 text-xs leading-relaxed text-muted @md:px-5">{t("browser_agent_note")}</p>
    </Card>
  );
}

// A card's title: its icon, its name and (for services) how many are in use now
const Title = ({ icon: Icon, text, children }) => <span className="flex items-center gap-2"><Icon size={15} className="text-subtle" />{text}{children}</span>;

function ServicesCard({ icon, title, desc, list, section, kind, statusOf, onTested, children }) {
  const t = useT();
  const on = useServicesOn(list, section);
  return (
    <Card title={<Title icon={icon} text={title}>{on > 0 && <span className="text-xs font-normal text-subtle">{t("svc_on", { n: on })}</span>}</Title>} desc={desc}>
      <ServiceList list={list} section={section} kind={kind} statusOf={statusOf} onTested={onTested} />
      {children}
    </Card>
  );
}

// One search engine / place provider, laid out like a provider card: status dot, key badge, accordion with its key
// and IDs, its own test (only that service, with its real error) and an on/off switch.
const SEARCH_SERVICES = [
  { id: "searxng", name: "SearXNG", pin: true, desc: "searxng_desc", fields: [{ field: "searxng_url", label: "searxng_url", ph: "http://127.0.0.1:8888" }], doc: "https://docs.searxng.org" },
  { id: "google", name: "Google Programmable Search", secret: "google_search_key", ph: "AIza…", desc: "google_search_desc",
    fields: [{ field: "google_cx", label: "google_cx", desc: "google_cx_desc", ph: "0123456789abcdef0" }], doc: "https://developers.google.com/custom-search/v1/overview" },
  { id: "yandex", name: "Yandex Search API", secret: "yandex_search_key", ph: "AQVN…", desc: "yandex_search_desc",
    fields: [{ field: "yandex_folder", label: "yandex_folder", desc: "yandex_folder_desc", ph: "b1g…" }], doc: "https://yandex.cloud/en/docs/search-api/" },
  { id: "bing-api", name: "Bing Web Search API", secret: "bing_search_key", ph: "Ocp-Apim-Subscription-Key", desc: "bing_search_desc", doc: "https://learn.microsoft.com/bing/search-apis/" },
  { id: "brave", name: "Brave Search API", secret: "brave_api_key", ph: "BSA…", desc: "brave_desc", doc: "https://api-dashboard.search.brave.com/app/documentation" },
  { id: "tavily", name: "Tavily API", secret: "tavily_api_key", ph: "tvly-…", desc: "tavily_desc", doc: "https://docs.tavily.com" },
  { id: "ddgs", test: "ddgs-google", name: "DDGS (Google · Yahoo · Bing · Yandex · Brave)", desc: "ddgs_desc", free: true },
  { id: "duckduckgo", name: "DuckDuckGo", desc: "ddg_desc", free: true },
  { id: "wikipedia", name: "Wikipedia / Wikidata", desc: "wiki_desc", free: true },
];
// Image generation: works without a key (the free tier keeps its small logo); the free token of a registered
// Pollinations account makes pictures logo-free.
// Image services in priority order: a keyed service that is out of quota is skipped; Pollinations is the system's own
// free service and always the last resort.
const MEDIA_SERVICES = [
  { id: "gemini", name: "Google Gemini (Imagen / Flash Image)", secret: "gemini_api_key", ph: "AIza…", desc: "gemini_img_desc",
    doc: "https://ai.google.dev/gemini-api/docs/image-generation" },
  { id: "cloudflare", name: "Cloudflare Workers AI (FLUX)", secret: "cloudflare_api_key", ph: "cfut_…", desc: "cloudflare_img_desc",
    fields: [{ field: "cloudflare_account", label: "cloudflare_account", desc: "cloudflare_account_desc", ph: "ab03a8b1…" }],
    doc: "https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/" },
  { id: "huggingface", name: "Hugging Face (FLUX)", secret: "huggingface_api_key", ph: "hf_…", desc: "hf_img_desc",
    doc: "https://huggingface.co/docs/inference-providers" },
  { id: "together", name: "Together AI (FLUX)", secret: "together_api_key", ph: "…", desc: "together_img_desc", doc: "https://docs.together.ai" },
  { id: "openai", name: "OpenAI (gpt-image-1)", secret: "openai_api_key", ph: "sk-…", desc: "openai_img_desc",
    doc: "https://platform.openai.com/docs/guides/image-generation" },
  { id: "stability", name: "Stability AI", secret: "stability_api_key", ph: "sk-…", desc: "stability_img_desc", doc: "https://platform.stability.ai" },
  { id: "hf_flux", name: "FLUX.1 · Hugging Face", desc: "hf_flux_desc", free: true, doc: "https://huggingface.co/spaces/black-forest-labs/FLUX.1-schnell" },
  { id: "pollinations", name: "Pollinations (FLUX)", secret: "pollinations_token", ph: "token…", desc: "pollinations_desc",
    doc: "https://auth.pollinations.ai", free: true, system: true },
];
// AI video (image-to-video) services in the order they are tried: paid ones with a key first, then the free Hugging
// Face Spaces. Each can be switched off; one at a time is used (the next only when it fails), so they never race.
const VIDEO_SERVICES = [
  { id: "veo", name: "Google Veo (Gemini API)", secret: "gemini_api_key", ph: "AIza…", desc: "veo_desc", doc: "https://ai.google.dev/gemini-api/docs/video" },
  { id: "fal", name: "fal.ai (Wan · Kling · Hailuo · Seedance · Veo)", secret: "fal_api_key", ph: "key_id:secret", desc: "fal_desc", doc: "https://fal.ai/models" },
  { id: "replicate", name: "Replicate (Wan · Kling · Hailuo · Seedance)", secret: "replicate_api_key", ph: "r8_…", desc: "replicate_desc", doc: "https://replicate.com/collections/image-to-video" },
  { id: "runway", name: "Runway (Gen-4 Turbo)", secret: "runway_api_key", ph: "key_…", desc: "runway_desc", doc: "https://docs.dev.runwayml.com" },
  { id: "hf_wan", name: "Wan 2.2 · Hugging Face", desc: "ve_free_desc", free: true, doc: "https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster" },
  { id: "hf_wan2", name: "Wan 2.2 Lightning · Hugging Face", desc: "ve_free_desc", free: true, doc: "https://huggingface.co/spaces/Saravutw/WAN2.2_I2V_LIGHTNING_4-8step_custom" },
  { id: "hf_svd", name: "AnimateLCM-SVD · Hugging Face", desc: "ve_free_svd_desc", free: true, doc: "https://huggingface.co/spaces/wangfuyun/AnimateLCM-SVD" },
];

// Stock photo services: searched first when keyed and switched on; then the free Openverse / Wikimedia Commons.
const STOCK_SERVICES = [
  { id: "pexels", name: "Pexels", secret: "pexels_api_key", ph: "API key", desc: "pexels_desc", doc: "https://www.pexels.com/api/" },
  { id: "pixabay", name: "Pixabay", secret: "pixabay_api_key", ph: "12345678-…", desc: "pixabay_desc", doc: "https://pixabay.com/api/docs/" },
  { id: "unsplash", name: "Unsplash", secret: "unsplash_api_key", ph: "Access Key", desc: "unsplash_desc", doc: "https://unsplash.com/developers" },
];
const MAP_SERVICES = [
  { id: "google", name: "Google Places API", secret: "google_maps_key", ph: "AIza…", desc: "google_maps_desc", doc: "https://developers.google.com/maps/documentation/places/web-service" },
  { id: "yandex", name: "Yandex Places API", secret: "yandex_maps_key", ph: "…", desc: "yandex_maps_desc", doc: "https://yandex.com/dev/maps/geosearch/" },
  { id: "osm", name: "OpenStreetMap (Nominatim + Overpass)", desc: "osm_desc", free: true },
];

// A search with every engine in use now, and what each of them answered
function SearchTest() {
  const t = useT();
  const [q, setQ] = useState(null);
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const text = q ?? t("web_test_query");
  const test = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    try { setRes(await api.get(`/api/web/search?q=${encodeURIComponent(text)}`)); } catch (e) { setRes({ error: e.message }); }
    setBusy(false);
  };
  return (
    <div className="px-4 py-3.5 @md:px-5">
      <div className="text-[13px] font-medium">{t("web_test")}</div>
      <div className="mt-2 flex gap-2">
        <input value={text} aria-label={t("web_test")} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && test()} className={inputCls} />
        <Button className="shrink-0 whitespace-nowrap" onClick={test} disabled={busy || !text.trim()}>{busy ? <Loader2 size={14} className="animate-spin" /> : <Search size={14} />} {t("test")}</Button>
      </div>
      {res && (
        <div className="mt-3 text-xs">
          {res.error ? <div className="text-danger">{res.error}</div> : (
            <>
              <div className={`mb-2 ${res.count ? "text-ok" : "text-warn"}`}>{t("web_test_ok", { n: res.count, ms: res.ms, e: res.engines.join(", ") || "-" })}</div>
              {res.report && (
                <div className="mb-2 flex flex-wrap gap-1.5">
                  {Object.entries(res.report).filter(([k]) => k !== "cache").map(([k, v]) => (
                    <span key={k} title={v} className={`max-w-full truncate rounded-md bg-hover px-1.5 py-0.5 ${ENGINE_STATE[v.split(/[ :]/)[0]] || "text-muted"}`}>
                      {k}: {engineState(t, v)}{v.startsWith("ok") ? " " + v.slice(2) : ""}
                    </span>
                  ))}
                </div>
              )}
              {res.results.map((r) => <div key={r.url} className="truncate py-0.5"><a href={r.url} target="_blank" rel="noreferrer" className="text-accent hover:underline">{r.title || r.url}</a> <span className="text-subtle">· {(r.engines || [r.engine]).join(", ")}</span></div>)}
            </>
          )}
        </div>
      )}
    </div>
  );
}

let lastView = "search"; // the view left open, until the page is reloaded
export default function Web() {
  const t = useT();
  const [view, setView] = useState(lastView);
  const [svcs, setSvcs] = useState([]);
  const loadSvcs = () => api.get("/api/services").then((r) => setSvcs(r.services || [])).catch(() => {});
  // keys and switches can change elsewhere (a provider card shares the Cloudflare/Gemini/HF key): the badges follow
  const sig = useStore((x) => JSON.stringify([x.settings?.secrets, x.settings?.media, x.settings?.video, x.settings?.stock,
    x.settings?.providers?.cloudflare?.account_id]));
  useEffect(() => { loadSvcs(); }, [sig]);
  const media = { statusOf: (id) => svcs.find((s) => s.id === id), onTested: loadSvcs };
  return (
    <Page>
      <Segmented value={view} onChange={(v) => { lastView = v; setView(v); }}
        options={[{ id: "search", label: t("web_view_search"), icon: Search }, { id: "media", label: t("web_view_media"), icon: Image }]} />
      {view === "search" ? <Page key="search">
        <ServicesCard key="search" icon={Search} title={t("web_engines")} desc={t("web_engines_desc")} list={SEARCH_SERVICES} section="search" kind="web"><SearchTest /></ServicesCard>
        <BrowserAgentCard />
        <ServicesCard key="maps" icon={MapPin} title={t("maps_services")} desc={t("maps_services_desc")} list={MAP_SERVICES} section="maps" kind="maps" />
      </Page> : <Page key="media">
        <ServicesCard key="media" icon={Image} title={t("image_services")} desc={t("image_services_desc")} list={MEDIA_SERVICES} section="media" kind="media" {...media} />
        <LocalImageCard key="local-image" />
        <ServicesCard key="video" icon={Film} title={t("video_services")} desc={t("video_services_desc")} list={VIDEO_SERVICES} section="video" kind="video" {...media} />
        <ServicesCard key="stock" icon={Camera} title={t("stock_services")} desc={t("stock_services_desc")} list={STOCK_SERVICES} section="stock" kind="stock" {...media} />
      </Page>}
    </Page>
  );
}
