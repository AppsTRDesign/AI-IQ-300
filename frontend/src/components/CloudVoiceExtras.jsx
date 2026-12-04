import { useEffect, useMemo, useRef, useState } from "react";
import { AudioLines, Check, ExternalLink, Library, Loader2, Pause, Play, Plus, RefreshCw, Search, SlidersHorizontal, Sparkles, Star, Trash2, Users, Wallet } from "lucide-react";
import { ENGINE_LABEL } from "../lib/voices";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, inputCls } from "./ui";
import Select from "./Select";
import { GenderIcon } from "./VoiceLibrary";

// Settings > Voices > Cloud voices, below the service cards:
// - CloudBalance: what is left on every keyed cloud voice service. ElevenLabs tells it exactly (characters left in
//   the plan, reset date, voice slots); the others publish no balance through their keys, so the app's own spend this
//   month is shown against the service's free tier (an estimate) with a link to the service's billing page.
// - ElevenStudio: the ElevenLabs account voices (listen, make default, remove an own one) and the shared Voice Library
//   (search, filters, listen, add to the account: then it speaks in every voice picker).

const n = (x) => Number(x || 0).toLocaleString();
const pct = (used, limit) => (limit ? Math.min(100, Math.round((used / limit) * 100)) : 0);

function Bar({ used, limit }) {
  const p = pct(used, limit);
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-hover">
      <div className={`h-full rounded-full ${p >= 90 ? "bg-danger" : p >= 70 ? "bg-warn" : "bg-ok"}`} style={{ width: `${p}%` }} />
    </div>
  );
}

let player = null;
const stopPlayer = () => { try { player?.pause(); } catch {} player = null; };

export function CloudBalance() {
  const t = useT();
  const keys = useStore((x) => JSON.stringify(x.settings?.secrets || {}));
  const [rows, setRows] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => { setBusy(true); api.get("/api/voices/cloud/balance").then((d) => setRows(d.services || [])).catch(() => setRows([])).finally(() => setBusy(false)); };
  useEffect(load, [keys]);
  return (
    <div className="space-y-2.5 px-4 py-3.5 sm:px-5">
      <div className="flex items-center gap-2">
        <Wallet size={15} className="text-accent" />
        <div className="min-w-0 flex-1">
          <div className="text-[13px] font-semibold">{t("cb_title")}</div>
          <div className="text-[11.5px] leading-snug text-muted">{t("cb_desc")}</div>
        </div>
        <Button onClick={load} disabled={busy} className="!px-2.5 !py-1">{busy ? <Loader2 size={13} className="animate-spin" /> : <RefreshCw size={13} />}<span className="hidden sm:inline">{t("cb_refresh")}</span></Button>
      </div>
      {rows && !rows.length && <div className="text-[12px] text-muted">{t("cb_none")}</div>}
      {(rows || []).map((r) => (
        <div key={r.id} className="space-y-1.5 rounded-xl border border-line px-3 py-2.5">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[12.5px]">
            <span className="font-semibold">{r.name}</span>
            {r.tier && <span className="rounded-md bg-accent-soft px-1.5 py-0.5 text-[10.5px] text-accent">{r.tier}</span>}
            <span className={`rounded-md px-1.5 py-0.5 text-[10.5px] ${r.exact ? "bg-ok/10 text-ok" : "bg-hover text-muted"}`}>{t(r.exact ? "cb_exact" : "cb_estimate")}</span>
            <a href={r.billing} target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-1 text-[11px] text-accent hover:underline">{t("cb_billing")}<ExternalLink size={11} /></a>
          </div>
          {r.exact ? (
            <>
              <div className="flex items-baseline justify-between gap-2 text-[12px]">
                <span><span className="font-mono text-[14px] font-semibold">{n(r.remaining)}</span> <span className="text-muted">{t("cb_chars_left")}</span></span>
                <span className="font-mono text-[11px] text-subtle">{n(r.used)} / {n(r.limit)}</span>
              </div>
              <Bar used={r.used} limit={r.limit} />
              <div className="flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-muted">
                {r.reset && <span>{t("cb_reset", { date: new Date(r.reset).toLocaleDateString() })}</span>}
                {r.voice_limit != null && <span>{t("cb_slots", { n: r.voices_used ?? "?", max: r.voice_limit })}</span>}
                {r.id === "elevenlabs" && <span>{t(r.can_clone ? "cb_can_clone" : "cb_cannot_clone")}</span>}
              </div>
            </>
          ) : (
            <>
              {r.error && <div className="text-[11.5px] text-warn">{t(r.error === "missing_permissions" ? "cb_err_scope" : "cb_err", { e: r.error })}</div>}
              <div className="text-[11.5px] text-muted">{t(r.id === "elevenlabs" ? "cb_app_spend" : "cb_no_api", {
                chars: n(r.usage.month_chars), req: n(r.usage.month_requests), today: n(r.usage.today_requests) })}</div>
              {(r.free || []).filter((f) => f.used > 0 || (r.free || []).every((x) => !x.used)).slice(0, 3).map((f) => (
                <div key={f.tier} className="space-y-1">
                  <div className="flex justify-between text-[11px]"><span className="text-muted">{t("cb_free_tier", { tier: f.tier })}</span>
                    <span className="font-mono text-subtle">{t("cb_free_left", { n: n(f.remaining), max: n(f.limit) })}</span></div>
                  <Bar used={f.used} limit={f.limit} />
                </div>
              ))}
            </>
          )}
          {r.exact && <div className="text-[11px] text-subtle">{t("cb_app_month", { chars: n(r.usage.month_chars), req: n(r.usage.month_requests) })}</div>}
        </div>
      ))}
    </div>
  );
}

const LANGS = [["tr", "Türkçe"], ["en", "English"], ["de", "Deutsch"], ["fr", "Français"], ["es", "Español"], ["it", "Italiano"],
  ["ar", "العربية"], ["ru", "Русский"], ["pt", "Português"], ["ja", "日本語"], ["ko", "한국어"], ["zh", "中文"], ["hi", "हिन्दी"], ["nl", "Nederlands"],
  ["pl", "Polski"], ["sv", "Svenska"], ["uk", "Українська"], ["az", "Azərbaycan"], ["el", "Ελληνικά"], ["id", "Indonesia"], ["vi", "Tiếng Việt"]];
const USE_CASES = ["conversational", "narrative_story", "characters_animation", "social_media", "informative_educational", "advertisement", "entertainment_tv"];
const SORTS = ["trending", "created_date", "cloned_by_count", "usage_character_count_1y"];
const EMPTY = { search: "", language: "", accent: "", use_case: "", gender: "", age: "", category: "", sort: "trending", plan: "", featured: false };
const compact = (x) => { try { return new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 }).format(x || 0); } catch { return String(x || 0); } };

function Chip({ on, onClick, children }) {
  return <button type="button" onClick={onClick} aria-pressed={on}
    className={`rounded-lg border px-2 py-1 text-[11.5px] transition ${on ? "border-accent bg-accent-soft font-medium text-accent" : "border-line text-muted hover:bg-hover"}`}>{children}</button>;
}

export function ElevenStudio({ onChanged, lang }) {
  const t = useT();
  const st = useStore.getState();
  const uiLang = useStore((x) => x.prefs?.lang) || "tr";
  const ui = lang || uiLang; // the language whose default voice ★ sets (the one chosen above the picker)
  const keyed = useStore((x) => !!x.settings?.secrets?.elevenlabs_api_key);
  const on = useStore((x) => !(x.settings?.voice_cloud?.disabled || []).includes("elevenlabs"));
  const defaults = useStore((x) => x.settings?.voice?.defaults) || {};
  const [tab, setTab] = useState("library");
  const [mine, setMine] = useState(null);
  const [lib, setLib] = useState([]);
  const [total, setTotal] = useState(0);
  const [more, setMore] = useState(false);
  const [page, setPage] = useState(0);
  const [f, setF] = useState({ ...EMPTY, language: ui });
  const [showFilters, setShowFilters] = useState(false);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState("");
  const [playing, setPlaying] = useState("");
  const [accents, setAccents] = useState({});
  const seq = useRef(0);
  const set = (p) => { setF((x) => ({ ...x, ...p })); setPage(0); };
  const loadMine = () => api.get("/api/tts/voices").then((d) => {
    const seen = new Set();
    setMine((d.voices || []).filter((v) => v.engine === "elevenlabs" && !seen.has(v.id) && seen.add(v.id)));
  }).catch(() => setMine([]));
  useEffect(() => { if (keyed && on) loadMine(); }, [keyed, on]);
  useEffect(() => () => stopPlayer(), []);
  useEffect(() => {
    if (tab !== "library" || !keyed) return undefined;
    const my = ++seq.current;
    const timer = setTimeout(() => {
      setLoading(true); setErr("");
      const q = new URLSearchParams({ search: f.search, language: f.language, accent: f.accent, use_case: f.use_case, gender: f.gender,
        age: f.age, category: f.category, sort: f.sort, page: String(page), featured: f.featured ? "true" : "false", free: f.plan === "free" ? "true" : "false" });
      api.get(`/api/voices/cloud/elevenlabs/library?${q}`)
        .then((d) => {
          if (my !== seq.current) return;
          setLib((x) => (page ? [...x, ...d.voices] : d.voices)); setMore(d.has_more); setTotal(d.total || 0);
          // accents seen for this language: the accent filter offers them (ElevenLabs filters by the exact word)
          setAccents((a) => ({ ...a, [f.language || "*"]: [...new Set([...(a[f.language || "*"] || []), ...d.voices.map((v) => v.accent).filter(Boolean)])].sort() }));
        })
        .catch((e) => { if (my === seq.current) setErr(e.message); })
        .finally(() => { if (my === seq.current) setLoading(false); });
    }, page ? 0 : 350);
    return () => clearTimeout(timer);
  }, [tab, keyed, f.search, f.language, f.accent, f.use_case, f.gender, f.age, f.category, f.sort, f.featured, f.plan, page]);

  const listen = (v) => {
    stopPlayer();
    const k = v.id;
    if (playing === k || !v.preview) { setPlaying(""); return; }
    player = new Audio(v.preview); setPlaying(k);
    player.onended = () => setPlaying((p) => (p === k ? "" : p));
    player.play().catch(() => setPlaying(""));
  };
  const makeDefault = async (vid, name) => {
    await st.updateSettings({ voice: { defaults: { ...defaults, [ui]: vid } } });
    st.notify(t("el_default_set", { name }), "ok"); onChanged?.();
  };
  const accountIdOf = (v) => mine?.find((m) => m.id === `elevenlabs:${v.id}` || (m.own && m.name === v.name))?.id;
  const add = async (v, asDefault) => {
    setBusy(v.id);
    try {
      const d = await api.post("/api/voices/cloud/elevenlabs/add", { owner: v.owner, voice_id: v.id, name: v.name });
      st.notify(t("el_added", { name: v.name }), "ok");
      await loadMine(); onChanged?.();
      if (asDefault) await makeDefault(d.voice, v.name);
    } catch (e) { st.notify(t("el_add_failed"), "error", e.message); }
    setBusy("");
  };
  const remove = async (v) => {
    if (!(await st.confirm({ title: t("delete"), message: t("el_remove_q", { name: v.name }), confirmLabel: t("delete"), danger: true }))) return;
    setBusy(v.id);
    try { await api.del(`/api/voices/cloud/elevenlabs/voice/${encodeURIComponent(v.id.split(":")[1])}`); st.notify(t("el_removed", { name: v.name }), "ok"); await loadMine(); onChanged?.(); }
    catch (e) { st.notify(t("el_remove_failed"), "error", e.message); }
    setBusy("");
  };

  const ageLabel = (a) => (["young", "middle_aged", "old"].includes(a) ? t(`el_a_${a}`) : a);
  const useLabel = (u) => (USE_CASES.includes(u) ? t(`el_u_${u}`) : u);
  const list = useMemo(() => {
    if (tab === "library") return lib;
    const w = f.search.trim().toLocaleLowerCase();
    return (mine || []).filter((v) => (!w || [v.name, v.accent, v.desc, v.use_case].join(" ").toLocaleLowerCase().includes(w))
      && (!f.gender || v.gender === f.gender)).sort((a, b) => (b.own ? 1 : 0) - (a.own ? 1 : 0));
  }, [tab, mine, lib, f.search, f.gender]);
  const active = Object.entries(f).filter(([k, v]) => v && v !== EMPTY[k] && k !== "search" && !(k === "language" && v === ui)).length;

  if (!keyed) return null;
  const filters = (
    <div className="space-y-2.5 rounded-xl border border-line bg-bg/50 p-3">
      {tab === "library" && <>
        <div className="grid grid-cols-1 gap-2 min-[420px]:grid-cols-2 @2xl:grid-cols-4">
          <Select size="sm" value={f.language} onChange={(v) => set({ language: v, accent: "" })} ariaLabel={t("vl_lang")} searchable
            options={[{ value: "", label: t("el_all_langs") }, ...LANGS.map(([v, l]) => ({ value: v, label: l, badge: v.toUpperCase() }))]} />
          <Select size="sm" value={f.accent} onChange={(v) => set({ accent: v })} ariaLabel={t("el_accent")} searchable
            options={[{ value: "", label: t("el_all_accents") }, ...[...new Set([...(accents[f.language || "*"] || []), ...(f.accent ? [f.accent] : [])])].map((a) => ({ value: a, label: a }))]} />
          <Select size="sm" value={f.category} onChange={(v) => set({ category: v })} ariaLabel={t("el_category")}
            options={[{ value: "", label: t("el_all_types") }, ...["professional", "high_quality", "famous"].map((c) => ({ value: c, label: t(`el_c_${c}`) }))]} />
          <Select size="sm" value={f.plan} onChange={(v) => set({ plan: v })} ariaLabel={t("el_plan")}
            options={[{ value: "", label: t("el_all_plans") }, { value: "free", label: t("el_free") }]} />
        </div>
        <div>
          <div className="mb-1 text-[11px] font-medium text-subtle">{t("el_use_case")}</div>
          <div className="flex flex-wrap gap-1.5">{USE_CASES.map((u) => <Chip key={u} on={f.use_case === u} onClick={() => set({ use_case: f.use_case === u ? "" : u })}>{useLabel(u)}</Chip>)}</div>
        </div>
      </>}
      <div className="flex flex-wrap gap-x-5 gap-y-2">
        <div>
          <div className="mb-1 text-[11px] font-medium text-subtle">{t("el_gender")}</div>
          <div className="flex flex-wrap gap-1.5">{["male", "female", "neutral"].map((g) => <Chip key={g} on={f.gender === g} onClick={() => set({ gender: f.gender === g ? "" : g })}>{t(`el_g_${g}`)}</Chip>)}</div>
        </div>
        {tab === "library" && <div>
          <div className="mb-1 text-[11px] font-medium text-subtle">{t("el_age")}</div>
          <div className="flex flex-wrap gap-1.5">{["young", "middle_aged", "old"].map((a) => <Chip key={a} on={f.age === a} onClick={() => set({ age: f.age === a ? "" : a })}>{ageLabel(a)}</Chip>)}</div>
        </div>}
      </div>
      {tab === "library" && <label className="flex w-fit items-center gap-2 text-[12px] text-muted"><input type="checkbox" checked={f.featured} onChange={(e) => set({ featured: e.target.checked })} />{t("el_featured")}</label>}
      {active > 0 && <button type="button" onClick={() => set({ ...EMPTY, language: ui, search: f.search, sort: f.sort })} className="flex items-center gap-1 text-[11.5px] text-accent hover:underline"><RefreshCw size={11} />{t("el_reset")}</button>}
    </div>
  );
  return (
    <div className="space-y-2.5 px-4 py-3.5 sm:px-5">
      <div className="flex flex-wrap items-center gap-2">
        <Library size={15} className="text-accent" />
        <div className="min-w-0 flex-1 basis-48">
          <div className="text-[13px] font-semibold">{t("el_title")}</div>
          <div className="text-[11.5px] leading-snug text-muted">{t("el_desc")}</div>
        </div>
        <div className="flex overflow-hidden rounded-xl border border-line text-[12px]">
          {["library", "account"].map((k) => (
            <button key={k} onClick={() => { setTab(k); setPage(0); }} className={`px-3 py-1.5 ${tab === k ? "bg-accent text-white" : "hover:bg-hover"}`}>{t(`el_tab_${k}`)}</button>
          ))}
        </div>
      </div>
      {!on && <div className="text-[12px] text-warn">{t("el_switched_off")}</div>}
      <div className="flex gap-2">
        <label className="relative min-w-0 flex-1">
          <Search size={14} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-subtle" />
          <input className={`${inputCls} pl-9`} value={f.search} maxLength={80} placeholder={t("el_search")} onChange={(e) => set({ search: e.target.value })} />
        </label>
        <Button onClick={() => setShowFilters((x) => !x)} className={`!px-2.5 ${showFilters || active ? "!border-accent !text-accent" : ""}`} title={t("el_filters")}>
          <SlidersHorizontal size={14} /><span className="hidden sm:inline">{t("el_filters")}</span>{active > 0 && <span className="rounded-full bg-accent px-1.5 text-[10px] text-white">{active}</span>}</Button>
        {tab === "library" && <div className="hidden w-48 shrink-0 sm:block">
          <Select value={f.sort} onChange={(v) => set({ sort: v })} ariaLabel={t("el_sort")} options={SORTS.map((s) => ({ value: s, label: t(`el_s_${s}`) }))} />
        </div>}
      </div>
      {tab === "library" && <div className="sm:hidden">
        <Select size="sm" value={f.sort} onChange={(v) => set({ sort: v })} ariaLabel={t("el_sort")} options={SORTS.map((s) => ({ value: s, label: t(`el_s_${s}`) }))} />
      </div>}
      {showFilters && filters}
      <div className="flex flex-wrap items-center gap-x-2 text-[11px] text-subtle">
        <span className="font-medium text-muted">{t("el_count", { n: (tab === "library" ? total || list.length : list.length).toLocaleString() })}</span>
        {tab === "library" && <span>· {t("el_library_note")}</span>}
      </div>
      <div className="max-h-[560px] overflow-y-auto overscroll-contain rounded-xl border border-line">
        {list.map((v) => {
          const accId = tab === "account" ? v.id : accountIdOf(v);
          const isDef = accId && defaults[ui] === accId;
          const extra = Math.max(0, (v.langs || []).length - 1);
          return (
            <div key={(v.owner || "") + v.id} className="flex items-start gap-2 border-b border-line/70 px-2.5 py-2 text-[12.5px] last:border-0 sm:items-center sm:px-3">
              <button disabled={!v.preview} onClick={() => listen(v)} title={t("voice_test")}
                className={`grid h-8 w-8 shrink-0 place-items-center rounded-full transition disabled:opacity-30 ${playing === v.id ? "bg-accent text-white" : "bg-hover text-muted hover:bg-accent hover:text-white"}`}>
                {playing === v.id ? <Pause size={13} /> : <Play size={13} className="ml-0.5" />}</button>
              <div className="min-w-0 flex-1">
                <div className="flex min-w-0 items-center gap-1.5">
                  <GenderIcon g={v.gender} />
                  <span className="truncate font-medium">{v.name}</span>
                  {v.featured && <Sparkles size={11} className="shrink-0 text-amber-500" />}
                  {isDef && <span className="shrink-0 rounded-md bg-accent-soft px-1.5 py-px text-[10px] text-accent">{t("cs_is_default")}</span>}
                </div>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[10.5px] text-subtle">
                  {v.language && <span className="rounded bg-hover px-1 font-medium uppercase text-muted">{v.language}</span>}
                  {v.accent && <span>{v.accent}</span>}
                  {extra > 0 && <span className="rounded bg-hover px-1">+{extra}</span>}
                  {v.age && <span>{ageLabel(v.age)}</span>}
                  {v.use_case && <span>{useLabel(v.use_case)}</span>}
                  {v.uses > 0 && <span className="inline-flex items-center gap-0.5" title={t("el_uses", { n: n(v.uses) })}><Users size={10} />{compact(v.uses)}</span>}
                  {v.chars_1y > 0 && <span className="inline-flex items-center gap-0.5" title={t("el_chars_1y", { n: n(v.chars_1y) })}><AudioLines size={10} />{compact(v.chars_1y)}</span>}
                  {tab === "library" && !v.free && <span className="rounded bg-warn/10 px-1 text-warn">{t("el_paid")}</span>}
                  {tab === "account" && v.own && <span className="rounded bg-accent-soft px-1 text-accent">{t("el_own")}</span>}
                </div>
                {v.desc && <div className="mt-0.5 line-clamp-1 text-[10.5px] text-subtle" title={v.desc}>{v.desc}</div>}
              </div>
              <div className="flex shrink-0 items-center gap-0.5">
                {tab === "account" ? (
                  <>
                    {!isDef && <button onClick={() => makeDefault(v.id, v.name)} title={t("el_make_default")} className="rounded-lg p-1.5 text-subtle hover:bg-hover"><Star size={14} /></button>}
                    {v.own && <button disabled={busy === v.id} onClick={() => remove(v)} title={t("delete")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-danger">
                      {busy === v.id ? <Loader2 size={14} className="animate-spin" /> : <Trash2 size={14} />}</button>}
                  </>
                ) : accId ? (
                  !isDef ? <button onClick={() => makeDefault(accId, v.name)} title={t("el_make_default")} className="rounded-lg p-1.5 text-subtle hover:bg-hover"><Star size={14} /></button>
                    : <Check size={15} className="m-1.5 text-ok" />
                ) : (
                  <>
                    <Button className="!px-2 !py-1 text-[11.5px]" disabled={!!busy} onClick={() => add(v, false)}>
                      {busy === v.id ? <Loader2 size={12} className="animate-spin" /> : <Plus size={12} />}<span className="hidden min-[420px]:inline">{t("el_add")}</span></Button>
                    <button disabled={!!busy} onClick={() => add(v, true)} title={t("el_add_default")} className="rounded-lg p-1.5 text-subtle hover:bg-hover"><Star size={14} /></button>
                  </>
                )}
              </div>
            </div>
          );
        })}
        {(tab === "account" ? mine && !list.length : !loading && !list.length && !err) && <div className="p-3 text-[12px] text-muted">{t("el_none")}</div>}
        {(loading || (tab === "account" && !mine)) && <div className="flex items-center gap-2 p-3 text-[12px] text-muted"><Loader2 size={13} className="animate-spin" />{t("el_loading")}</div>}
        {err && <div className="p-3 text-[12px] text-danger">{err}</div>}
        {tab === "library" && more && !loading && <div className="p-2"><Button className="w-full justify-center" onClick={() => setPage((p) => p + 1)}>{t("el_more")}</Button></div>}
      </div>
    </div>
  );
}

// Settings > Voices: how every engine the user has acts emotion (live, from /api/voices/emotion)
export function EmotionGuide() {
  const t = useT();
  const [d, setD] = useState(null);
  const sig = useStore((x) => JSON.stringify([x.settings?.voice_cloud, x.settings?.voice?.order, Object.keys(x.settings?.secrets || {}).length]));
  useEffect(() => { api.get("/api/voices/emotion").then(setD).catch(() => setD({ engines: [] })); }, [sig]);
  const strong = (k) => ["tags", "direction", "moods", "style"].includes(k);
  return (
    <section className="rounded-2xl border border-line bg-elev">
      <div className="border-b border-line px-4 py-3.5 @md:px-5">
        <h3 className="flex items-center gap-2 text-[14px] font-semibold"><Sparkles size={15} className="text-amber-500" />{t("emo_guide_title")}</h3>
        <p className="mt-0.5 text-xs leading-snug text-muted">{t("emo_guide_desc")}</p>
      </div>
      <div className="grid gap-2 px-4 py-3.5 @md:px-5 @xl:grid-cols-2">
        {["tags", "direction", "style", "moods", "intensity", "prosody"].map((k) => {
          const es = (d?.engines || []).filter((e) => e.kind === k);
          return (
            <div key={k} className="rounded-xl border border-line px-3 py-2">
              <div className="flex items-center gap-2 text-[12.5px] font-medium">
                <span className={`h-2 w-2 rounded-full ${strong(k) ? "bg-ok" : k === "intensity" ? "bg-warn" : "bg-active"}`} />{t(`emo_kind_${k}`)}
              </div>
              <div className="mt-0.5 text-[11.5px] leading-snug text-muted">{t(`emo_kind_${k}_d`)}</div>
              <div className="mt-1 flex flex-wrap gap-1">
                {es.length ? es.map((e) => <span key={e.engine} className="rounded-md bg-hover px-1.5 py-0.5 text-[10.5px] text-muted">{ENGINE_LABEL[e.engine] || e.engine}{e.model ? ` · ${e.model}` : ""}</span>)
                  : <span className="text-[10.5px] text-subtle">{t("emo_none_here")}</span>}
              </div>
            </div>
          );
        })}
      </div>
      <div className="space-y-1.5 border-t border-line px-4 py-3.5 text-[11.5px] leading-snug text-muted @md:px-5">
        <div><span className="font-medium text-fg">{t("emo_moods")}:</span> {(d?.moods || []).map((m) => t(`emo_m_${m}`)).join(" · ")}</div>
        <div><span className="font-medium text-fg">{t("emo_cues")}:</span> <span className="font-mono">[laughs] [chuckles] [sighs] [whispers] [gasps] [exhales] [short pause] [crying] [shouting] [sad] [excited]</span></div>
        <div>{t("emo_example")}</div>
      </div>
    </section>
  );
}

// ---- Model and voice settings of one cloud service: in Settings > Voices > Cloud and right under the default voice
// picker when a cloud engine is chosen there (same component, same saved settings).

const EL_LANGS = ["", "tr", "en", "de", "fr", "es", "it", "ar", "ru", "pt", "ja", "ko", "zh", "hi", "nl", "pl", "sv", "uk", "el", "id", "vi"];
const EL_FORMATS = ["mp3_44100_128", "mp3_44100_192", "mp3_22050_32"];
const modelCache = {};

export function VoiceModelSelect({ sid }) {
  const t = useT();
  const chosen = useStore((x) => x.settings?.voice_cloud?.models?.[sid]) || "";
  const [d, setD] = useState(modelCache[sid] || null);
  useEffect(() => { api.get(`/api/voices/cloud/models/${sid}`).then((x) => { modelCache[sid] = x; setD(x); }).catch(() => setD({ choices: [] })); }, [sid]);
  if (!d) return <div className="flex items-center gap-2 text-[12px] text-muted"><Loader2 size={13} className="animate-spin" />{t("el_loading")}</div>;
  const list = d.choices || [];
  const cur = chosen || d.current || d.default;
  const opts = list.includes(cur) || !cur ? list : [cur, ...list];
  const expressive = new Set(d.expressive || []);
  const live = new Set(d.live || []);
  return (
    <Select value={cur || ""} searchable={opts.length > 6} ariaLabel={t("ct_model")}
      onChange={(v) => useStore.getState().updateSettings({ voice_cloud: { models: { [sid]: v === d.default ? "" : v } } })}
      options={opts.map((m) => {
        const info = d.info?.[m] || {};
        return { value: m, label: info.name || m, keywords: m,
          hint: [m !== info.name && info.name ? m : "", info.langs ? t("es_langs", { n: info.langs }) : ""].filter(Boolean).join(" · ") || undefined,
          group: expressive.has(m) ? t("es_g_emotion") : t("es_g_other"),
          badge: m === d.default ? t("default") : expressive.has(m) ? t("es_expressive") : !live.size || live.has(m) ? undefined : t("es_builtin"),
          dot: expressive.has(m) ? "var(--ok)" : "var(--accent)" };
      }).sort((a, b) => (a.group === b.group ? 0 : a.group === t("es_g_emotion") ? -1 : 1))} />
  );
}

function Slider({ label, desc, value, auto, onChange, onAuto, disabled, steps, fmt = (v) => v.toFixed(2) }) {
  const t = useT();
  const [v, setV] = useState(value ?? 0.5);
  useEffect(() => { if (value != null) setV(value); }, [value]);
  return (
    <div className={`space-y-1 ${disabled ? "opacity-45" : ""}`}>
      <div className="flex items-center justify-between gap-2 text-[12.5px]">
        <span className="font-medium">{label}</span>
        <span className="flex items-center gap-2">
          {onAuto && <label className="flex items-center gap-1 text-[11px] text-muted"><input type="checkbox" checked={auto} disabled={disabled} onChange={(e) => onAuto(e.target.checked, v)} />{t("es_auto")}</label>}
          <span className="w-16 text-right font-mono text-[11px] text-subtle">{auto ? t("es_auto_short") : steps ? steps.find((s) => s[0] === v)?.[1] || fmt(v) : fmt(v)}</span>
        </span>
      </div>
      <input type="range" min={0} max={1} step={steps ? 0.5 : 0.05} value={v} disabled={disabled || auto} className="w-full"
        onChange={(e) => setV(+e.target.value)} onPointerUp={(e) => onChange(+e.target.value)} onKeyUp={(e) => onChange(+e.target.value)} />
      {desc && <div className="text-[11px] leading-snug text-subtle">{disabled ? t("es_not_for_model") : desc}</div>}
    </div>
  );
}

export function ElevenSettings() {
  const t = useT();
  const st = useStore.getState();
  const es = useStore((x) => x.settings?.voice_cloud?.eleven) || {};
  const model = useStore((x) => x.settings?.voice_cloud?.models?.elevenlabs) || modelCache.elevenlabs?.current || modelCache.elevenlabs?.default || "";
  const [cur, setCur] = useState(model);
  useEffect(() => { if (model) setCur(model); else api.get("/api/voices/cloud/models/elevenlabs").then((d) => setCur(d.current || d.default || "")).catch(() => {}); }, [model]);
  const save = (p) => st.updateSettings({ voice_cloud: { eleven: p } });
  const v3 = cur.startsWith("eleven_v3"), v4 = cur.startsWith("eleven_v4");
  const langOk = /_v2_5|_v3|_v4/.test(cur);
  const any = Object.values(es).some((x) => x !== null && x !== undefined && x !== "");
  return (
    <div className="space-y-3.5">
      <div className="space-y-1">
        <div className="text-[12.5px] font-medium">{t("ct_model")}</div>
        <VoiceModelSelect sid="elevenlabs" />
        <div className="text-[11px] leading-snug text-subtle">{t(v3 || v4 ? "es_model_tags" : "es_model_plain")}</div>
      </div>
      <div className="grid gap-3.5 @xl:grid-cols-2">
        <Slider label={t("es_stability")} desc={t(v3 ? "es_stability_v3" : "es_stability_d")} value={es.stability} auto={es.stability == null}
          steps={v3 ? [[0, t("es_v3_creative")], [0.5, t("es_v3_natural")], [1, t("es_v3_robust")]] : null}
          onAuto={(a, v) => save({ stability: a ? null : v })} onChange={(v) => save({ stability: v })} />
        <Slider label={t("es_similarity")} desc={t("es_similarity_d")} value={es.similarity ?? 0.8} auto={es.similarity == null} disabled={v3}
          onAuto={(a, v) => save({ similarity: a ? null : v })} onChange={(v) => save({ similarity: v })} />
        <Slider label={t("es_style")} desc={t("es_style_d")} value={es.style ?? 0.2} auto={es.style == null} disabled={v3 || v4}
          onAuto={(a, v) => save({ style: a ? null : v })} onChange={(v) => save({ style: v })} />
        <div className={`space-y-1 ${v3 || v4 ? "opacity-45" : ""}`}>
          <div className="text-[12.5px] font-medium">{t("es_boost")}</div>
          <Select size="sm" value={es.boost == null ? "" : es.boost ? "on" : "off"} disabled={v3 || v4} ariaLabel={t("es_boost")}
            onChange={(v) => save({ boost: v === "" ? null : v === "on" })}
            options={[{ value: "", label: t("es_auto") }, { value: "on", label: t("es_on") }, { value: "off", label: t("es_off") }]} />
          <div className="text-[11px] leading-snug text-subtle">{v3 || v4 ? t("es_not_for_model") : t("es_boost_d")}</div>
        </div>
        <div className={`space-y-1 ${langOk ? "" : "opacity-45"}`}>
          <div className="text-[12.5px] font-medium">{t("es_lang")}</div>
          <Select size="sm" value={es.lang || ""} disabled={!langOk} searchable ariaLabel={t("es_lang")} onChange={(v) => save({ lang: v })}
            options={EL_LANGS.map((l) => ({ value: l, label: l ? LANGS.find((x) => x[0] === l)?.[1] || l : t("es_auto"), badge: l ? l.toUpperCase() : undefined }))} />
          <div className="text-[11px] leading-snug text-subtle">{langOk ? t("es_lang_d") : t("es_not_for_model")}</div>
        </div>
        <div className="space-y-1">
          <div className="text-[12.5px] font-medium">{t("es_format")}</div>
          <Select size="sm" value={es.format || "mp3_44100_128"} ariaLabel={t("es_format")} onChange={(v) => save({ format: v })}
            options={EL_FORMATS.map((f) => ({ value: f, label: t(`es_f_${f}`) }))} />
          <div className="text-[11px] leading-snug text-subtle">{t("es_format_d")}</div>
        </div>
      </div>
      {any && <button type="button" onClick={() => save({ stability: null, similarity: null, style: null, boost: null, lang: "", format: "" })}
        className="flex items-center gap-1 text-[11.5px] text-accent hover:underline"><RefreshCw size={11} />{t("es_reset")}</button>}
    </div>
  );
}

// One service's balance in a single line (the full panel is in the Cloud tab)
export function BalanceLine({ sid }) {
  const t = useT();
  const [r, setR] = useState(undefined);
  useEffect(() => { api.get("/api/voices/cloud/balance").then((d) => setR((d.services || []).find((x) => x.id === sid) || null)).catch(() => setR(null)); }, [sid]);
  if (r === undefined) return <span className="flex items-center gap-1 text-[11px] text-subtle"><Loader2 size={11} className="animate-spin" />{t("cb_title")}</span>;
  if (!r) return null;
  return (
    <div className="min-w-0 space-y-1">
      <div className="flex flex-wrap items-center gap-x-2 text-[11.5px]">
        <Wallet size={12} className="text-accent" />
        {r.exact ? <span><span className="font-mono font-semibold">{n(r.remaining)}</span> <span className="text-muted">{t("cb_chars_left")}</span></span>
          : <span className="text-muted">{t("cb_line_spend", { chars: n(r.usage?.month_chars), req: n(r.usage?.month_requests) })}</span>}
        {r.tier && <span className="rounded-md bg-accent-soft px-1.5 py-px text-[10px] text-accent">{r.tier}</span>}
        {r.exact && r.voice_limit != null && <span className="text-subtle">{t("cb_slots", { n: r.voices_used ?? "?", max: r.voice_limit })}</span>}
      </div>
      {r.exact && <div className="w-40 max-w-full"><Bar used={r.used} limit={r.limit} /></div>}
    </div>
  );
}

// Under the default voice picker: the chosen cloud engine's own model and settings, its balance and (ElevenLabs) the library
export function CloudEnginePanel({ engine, lang, onChanged, onOpenCloud }) {
  const t = useT();
  const secret = { elevenlabs: "elevenlabs_api_key", openai: "openai_api_key", google: "google_tts_api_key", gemini: "gemini_api_key", azure: "azure_speech_key" }[engine];
  const keyed = useStore((x) => !!x.settings?.secrets?.[secret]);
  const [lib, setLib] = useState(false);
  const name = ENGINE_LABEL[engine] || engine;
  return (
    <div className="space-y-3 rounded-xl border border-indigo-500/25 bg-indigo-500/[0.04] p-3 @md:p-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="min-w-0 flex-1 basis-40">
          <div className="text-[13px] font-semibold">{t("cp_title", { name })}</div>
          <div className="text-[11.5px] leading-snug text-muted">{t(`cp_desc_${engine}`)}</div>
        </div>
        {keyed && <BalanceLine sid={engine} />}
      </div>
      {!keyed ? (
        <div className="flex flex-wrap items-center gap-2 text-[12px] text-warn">{t("cp_no_key", { name })}
          {onOpenCloud && <Button className="!px-2.5 !py-1 text-[11.5px]" onClick={onOpenCloud}>{t("cp_open_cloud")}</Button>}</div>
      ) : engine === "elevenlabs" ? (
        <>
          <ElevenSettings />
          <div className="border-t border-line pt-3">
            <Button className="w-full justify-center @md:w-auto" onClick={() => setLib((x) => !x)}><Library size={14} />{t(lib ? "cp_hide_library" : "cp_library")}</Button>
          </div>
          {lib && <div className="-mx-3 -mb-3 rounded-b-xl border-t border-line bg-elev @md:-mx-4 @md:-mb-4"><ElevenStudio key={lang} lang={lang} onChanged={onChanged} /></div>}
        </>
      ) : ["openai", "gemini"].includes(engine) ? (
        <div className="space-y-1">
          <div className="text-[12.5px] font-medium">{t("ct_model")}</div>
          <VoiceModelSelect sid={engine} />
          <div className="text-[11px] leading-snug text-subtle">{t("cp_direction_note")}</div>
        </div>
      ) : (
        <div className="text-[11.5px] leading-snug text-subtle">{t(engine === "azure" ? "cp_azure_note" : "cp_google_note")}</div>
      )}
    </div>
  );
}
