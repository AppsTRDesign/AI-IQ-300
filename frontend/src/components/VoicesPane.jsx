import { useEffect, useMemo, useState } from "react";
import { ArrowDown, ArrowUp, Cloud, Cpu, Download, ListOrdered, Loader2, Mic, Pause, Play, Sparkles, Trash2, Volume2, Wand2 } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatPercent } from "../lib/fileTypes";
import { CLOUD_ENGINES, ENGINE_LABEL, installVoice, langName, langOf, loadVoices, previewVoice, sampleFor, speaks, stopPreview, useAutoVoice, useVoices } from "../lib/voices";
import { Button, Toggle } from "./ui";
import Select from "./Select";
import { Advanced, Card, Col, Cols, Row } from "./settings/parts";
import CloudVoicesCard from "./settings/CloudVoicesCard";
import { EngineBadge, GenderIcon, ToneSliders, VoicePicker } from "./VoiceLibrary";
import VoicePacks from "./VoicePacks";
import CloneStudio from "./CloneStudio";
import { CloudBalance, CloudEnginePanel, ElevenPanel, EmotionGuide } from "./CloudVoiceExtras";

// Settings > Voices, one subject per tab:
//   voice   who speaks: the default voice of each language and the tone of everything the app says
//   local   voices on this computer: Turkish packs, Chatterbox, downloaded ones
//   cloud   services with the user's own key; ElevenLabs' settings, account voices and library live only here
//   clone   the user's own voice
//   backup  who speaks when a voice fails
//   emotion what each engine does with a mood
const TABS = [["voice", Volume2], ["local", Cpu], ["cloud", Cloud], ["clone", Mic], ["backup", ListOrdered], ["emotion", Wand2]];
const TAB_KEY = "aiiq_voices_tab";
const BUILTIN_ENGINES = ["piper", "kokoro", "chatterbox", "edge"];

export default function VoicesPane() {
  const t = useT();
  const st = useStore.getState();
  const cfg = useStore((s) => s.settings?.voice) || {};
  const ui = useStore((s) => s.prefs?.lang) || "tr";
  const data = useVoices();
  const [tab, setTabState] = useState(() => { try { const v = localStorage.getItem(TAB_KEY); return TABS.some(([k]) => k === v) ? v : "voice"; } catch { return "voice"; } });
  const setTab = (k) => { setTabState(k); try { localStorage.setItem(TAB_KEY, k); } catch { /* private window */ } };
  const [lang, setLang] = useState(ui); // one language for the whole page: the default, the library and the clone all mean this one
  const save = (patch) => st.updateSettings({ voice: patch }).then(() => true, () => false); // the frame shows a failed save
  const reload = () => loadVoices(true).catch(() => {});
  const remove = async (id, name) => {
    if (!(await st.confirm({ title: t("delete"), message: t("vp_remove_q", { name }), confirmLabel: t("delete"), danger: true }))) return;
    try { await api.del(`/api/voices/${encodeURIComponent(id)}`); } catch (e) { st.notify(t("delete_failed"), "error", e.message); }
    reload();
  };
  if (!data) return <div className="grid h-40 place-items-center text-muted"><Loader2 className="animate-spin" /></div>;
  const offNow = cfg.disabled || [], every = data.voices || []; // every: what is on the disk, also of an engine that is switched off
  const voices = (data.voices || []).filter((v) => !offNow.includes(v.engine)); // a switched-off engine shows on no tab but its own switch
  const makeDefault = async (vid) => { // a voice that cannot speak the page's language becomes the default of its own
    const v = ((await loadVoices(true).catch(() => null))?.voices || []).find((x) => x.id === vid); // it may have been saved just now
    return save({ defaults: { [v && !speaks(v, lang) ? langOf(v) : lang]: vid } });
  };
  const clouds = [...new Set(voices.filter((v) => v.cloud).map((v) => v.engine))], cloudOn = clouds.length;
  const shared = { t, st, cfg, ui, lang, setLang, data, voices, save, reload, remove };
  return (
    <div className="space-y-4">
      {/* every part in sight in every language: six next to each other, three and three in a narrow place */}
      <div className="@container"><nav className="grid grid-cols-3 gap-1 rounded-2xl bg-hover p-1 @2xl:grid-cols-6" role="tablist" aria-label={t("set_voices")}>
        {TABS.map(([k, Icon]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
            className={`relative flex min-w-0 flex-col items-center gap-1 rounded-xl px-1 py-2 text-center text-[12px] leading-tight transition ${tab === k ? "bg-elev font-medium text-accent shadow-sm" : "text-muted hover:text-fg"}`}>
            <Icon size={16} /><span className="max-w-full">{t(`vt_${k}`)}</span>
            {k === "cloud" && cloudOn > 0 && <span className={`absolute end-1.5 top-1 rounded-full px-1.5 text-[10px] ${tab === k ? "bg-accent text-accent-fg" : "bg-active text-muted"}`}>{cloudOn}</span>}
          </button>
        ))}
      </nav></div>
      {tab === "voice" && <Cols><Col><DefaultVoice {...shared} onOpenCloud={() => setTab("cloud")} /></Col><Col><Tone {...shared} /></Col></Cols>}
      {tab === "local" && <LocalVoices {...shared} voices={every} />}
      {tab === "cloud" && <Cols><Col>
        <CloudVoicesCard onChanged={reload} />
        </Col><Col>
        <ElevenPanel lang={lang} onLang={setLang} />
        {clouds.some((c) => c !== "elevenlabs") && <section className="rounded-2xl border border-line bg-elev"><CloudBalance skip="elevenlabs" /></section>}
      </Col></Cols>}
      {tab === "clone" && <CloneStudio key={voices.filter((v) => v.installed && (v.pack || v.engine === "chatterbox")).length}
        lang={lang} defaults={cfg.defaults} onSaved={reload} onMakeDefault={makeDefault} />}
      {tab === "backup" && <BackupOrder {...shared} voices={every} />}
      {tab === "emotion" && <EmotionGuide />}
    </div>
  );
}

// ---- who speaks: one language, one list, one listen button
function DefaultVoice({ t, st, cfg, ui, lang, setLang, voices, save, onOpenCloud }) {
  const [pick, setPick] = useState(false); // hundreds of voices only when asked for
  const [busy, setBusy] = useState("");
  const auto = useAutoVoice(lang);
  const chosen = voices.find((v) => v.id === cfg.defaults?.[lang]);
  const now = chosen || voices.find((v) => v.id === auto);
  const langs = useMemo(() => [...new Set(voices.map(langOf))]
    .sort((a, b) => (a === ui ? -1 : b === ui ? 1 : langName(a).localeCompare(langName(b)))), [voices, ui]);
  useEffect(() => () => stopPreview(), []);
  const listen = async () => {
    if (busy === "playing") { stopPreview(); setBusy(""); return; }
    setBusy("test");
    try {
      const a = await previewVoice({ text: sampleFor(lang), voice: now?.id, lang });
      setBusy("playing");
      const end = () => setBusy((b) => (b === "playing" ? "" : b));
      a.addEventListener("ended", end); a.addEventListener("pause", end);
    } catch (e) { st.notify(t("vl_listen_failed"), "error", e.message); setBusy(""); }
  };
  return (
    <Card title={t("vp_default_title")} desc={t("vp_default_desc")}>
      <div className="space-y-3 px-4 py-3.5 @md:px-5">
        <div className="grid gap-2 @xl:grid-cols-[260px_minmax(0,1fr)]">
          <Select value={lang} onChange={setLang} searchable ariaLabel={t("vl_lang")}
            options={langs.map((l) => ({ value: l, label: langName(l), keywords: langName(l, true), badge: l.toUpperCase(),
              hint: voices.find((v) => v.id === cfg.defaults?.[l] && speaks(v, l))?.name || t("vl_auto") }))} />
          <div className="flex min-w-0 items-center gap-2.5 rounded-xl border border-accent/40 bg-accent-soft px-3 py-1.5">
            <button onClick={listen} disabled={busy === "test" || !now} title={busy === "playing" ? t("vl_pause") : t("vl_listen")}
              className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-accent text-accent-fg disabled:opacity-50">
              {busy === "test" ? <Loader2 size={14} className="animate-spin" /> : busy === "playing" ? <Pause size={14} /> : <Play size={14} className="ms-0.5" />}</button>
            <div className="min-w-0 flex-1">
              <div className="truncate text-[13px] font-semibold">{now?.name || t("vl_none")}</div>
              <div className="text-[11px] leading-snug text-muted">{t(chosen ? "vp_now_chosen" : "vp_now_auto", { lang: langName(lang) })}</div>
            </div>
            {now && <EngineBadge engine={now.engine} />}
            <Button className="shrink-0 !px-2.5 !py-1 text-xs" aria-expanded={pick} onClick={() => setPick(!pick)}>{t(pick ? "vp_pick_close" : "vp_pick")}</Button>
          </div>
        </div>
        {!chosen && cfg.defaults?.[lang] && !pick && <div className="text-[12px] text-warn">{t("vl_gone", { v: now?.name || "" })}</div>}
        {pick && <VoicePicker key={lang} lang={lang} rate={false} height="max-h-80" value={{ voice: cfg.defaults?.[lang] || undefined }}
          onChange={(v) => save({ defaults: { [lang]: v.voice || "" } })} />}
        {chosen?.cloud && <CloudEnginePanel engine={chosen.engine} onOpenCloud={onOpenCloud} />}
      </div>
    </Card>
  );
}

// ---- the tone of everything the app says
function Tone({ t, cfg, lang, data, save }) {
  const saved = { rate: cfg.rate ?? 1, pitch: cfg.pitch ?? 0, emotion: cfg.emotion ?? 0.5, studio: cfg.studio || "natural", mood: cfg.mood || "" };
  const [tone, setTone] = useState(saved);
  const [pause, setPause] = useState(cfg.pause ?? 0.3);
  useEffect(() => { setTone(saved); }, [cfg.rate, cfg.pitch, cfg.emotion, cfg.studio, cfg.mood]);
  useEffect(() => { setPause(cfg.pause ?? 0.3); }, [cfg.pause]);
  const commit = () => { // sliders save when they are let go
    const { rate, pitch, emotion } = tone;
    if (rate !== saved.rate || pitch !== saved.pitch || emotion !== saved.emotion) save({ rate, pitch, emotion });
  };
  const change = (v) => {
    setTone(v);
    if ((v.studio || "natural") !== saved.studio) save({ studio: v.studio || "natural" });
    if ((v.mood || "") !== saved.mood) save({ mood: v.mood || "" });
  };
  const sliders = (part) => <div className="px-4 py-3.5 @md:px-5" onPointerUp={commit} onKeyUp={commit}>
    <ToneSliders ownMood part={part} voice={cfg.defaults?.[lang]} value={tone} presets={data.presets} onChange={change} /></div>;
  return (
    <Card title={t("vp_tone_title")} desc={t("vp_tone_desc")}>
      {sliders("main")}
      <Advanced>
        {sliders("fine")}
        <Row label={t("vp_pause")} desc={t("vp_pause_desc")}>
          <div className="flex items-center gap-2 text-[11.5px] text-muted">
            <input type="range" min={0.1} max={1.2} step={0.05} value={pause} onChange={(e) => setPause(+e.target.value)}
              onPointerUp={() => save({ pause })} onKeyUp={() => save({ pause })} className="min-w-0 flex-1" />
            <span className="w-12 text-end font-mono">{pause.toFixed(2)} s</span>
          </div>
        </Row>
        <Row tight label={t("vp_room")} desc={t("vp_room_desc")}><Toggle checked={!!cfg.room} onChange={(v) => save({ room: v })} /></Row>
      </Advanced>
    </Card>
  );
}

// ---- voices on this computer
function LocalVoices({ t, st, cfg, ui, data, voices, save, reload, remove }) {
  const [cbx, setCbx] = useState(null); // progress 0..1 while Chatterbox installs
  const ready = !!data.engines?.chatterbox;
  const files = voices.filter((v) => ["piper", "kokoro"].includes(v.engine) && v.installed !== false && !v.own)
    .filter((v, i, a) => v.engine !== "kokoro" || a.findIndex((x) => x.engine === "kokoro") === i); // Kokoro is one download
  const install = async () => {
    setCbx(0);
    try { await installVoice(`chatterbox:default@${ui}`, setCbx); st.notify(t("vp_cbx_ready"), "ok"); reload(); }
    catch (e) { st.notify(t("vl_install_failed"), "error", e.message); }
    setCbx(null);
  };
  return (
    <Cols>
      <Col><Card title={t("vp_installed_title")} desc={t("vp_installed_desc")}>
        {files.map((v) => (
          <div key={v.id} className="flex items-center gap-2.5 px-4 py-2.5 text-[12.5px] @md:px-5">
            <GenderIcon g={v.engine === "kokoro" ? "" : v.gender} />
            <span className="min-w-0 flex-1 truncate font-medium">{v.engine === "kokoro" ? t("vp_kokoro_pack") : `${v.name} · ${langName(langOf(v))}`}</span>
            <EngineBadge engine={v.engine} />
            <span className="w-14 shrink-0 text-end text-[11px] text-subtle">{v.mb} MB</span>
            <button onClick={() => remove(v.id, v.engine === "kokoro" ? "Kokoro" : v.name)} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-danger" title={t("delete")}><Trash2 size={14} /></button>
          </div>
        ))}
        {!files.length && <div className="px-4 py-4 text-[12.5px] text-muted @md:px-5">{t("vp_none_installed")}</div>}
        <div className="flex flex-wrap items-center gap-3 px-4 py-3 @md:px-5">
          <Sparkles size={15} className="shrink-0 text-amber-500" />
          <div className="min-w-0 flex-1 basis-56"><div className="text-[13px] font-medium">Chatterbox</div><div className="text-xs leading-snug text-muted">{t("vp_cbx_desc")}</div></div>
          {ready ? <Button variant="danger" className="text-xs" onClick={() => remove(`chatterbox:default@${ui}`, "Chatterbox")}><Trash2 size={14} />{t("vp_cbx_remove")}</Button>
            : cbx !== null ? <span className="flex items-center gap-1.5 text-[12px] text-accent"><Loader2 size={13} className="animate-spin" />{formatPercent(cbx * 100)}</span>
              : <Button className="text-xs" onClick={install}><Download size={14} />{t("vp_cbx_install")}</Button>}
        </div>
      </Card></Col>
      <Col><VoicePacks voices={voices} hardware={data.hardware} moods={cfg.moods} onSaveMoods={(m) => save({ moods: m })} onChanged={reload} onRemove={remove} /></Col>
    </Cols>
  );
}

// ---- who speaks when a voice fails
function BackupOrder({ t, cfg, data, voices, save }) {
  const order = data.order || BUILTIN_ENGINES;
  const off = new Set(cfg.disabled || []);
  const cloudOk = new Set(cfg.cloud_on || []);
  const engines = data.engines || {};
  const [list, setList] = useState(order);
  useEffect(() => { setList(order); }, [order.join()]);
  const move = (i, d) => { const o = [...list]; [o[i], o[i + d]] = [o[i + d], o[i]]; setList(o); save({ order: o }); };
  const toggle = (e, on) => {
    const cloud = CLOUD_ENGINES.includes(e), key = cloud ? "cloud_on" : "disabled", cur = cfg[key] || [];
    save({ [key]: on === cloud ? [...new Set([...cur, e])] : cur.filter((x) => x !== e) });
  };
  const n = (e) => voices.filter((v) => v.engine === e && v.installed !== false).length;
  const about = (e) => {
    if (CLOUD_ENGINES.includes(e)) return t(cloudOk.has(e) ? "vb_cloud_on" : "vb_cloud_off");
    if (e === "edge") return engines.edge ? t("vp_engine_edge") : `${t("vp_engine_edge")} · ${t("vp_online_off")}`;
    if (["kokoro", "chatterbox"].includes(e)) return `${t(`vp_engine_${e}`)} · ${engines[e] ? t("vp_ready") : t("vp_not_installed")}`;
    if (e === "piper") return `${t("vp_engine_piper")} · ${t("vp_n_installed", { n: engines.piper || 0 })}`;
    return `${t(voices.find((v) => v.engine === e)?.speed === "slow" ? "vp_engine_pack_slow" : "vp_engine_pack")} · ${t("vp_n_installed", { n: n(e) })}`;
  };
  return (
    <Card title={t("vb_title")} desc={t("vb_desc")}>
      <Row label={t("vp_quality")} desc={t("vp_quality_desc")}>
        <Select value={cfg.quality || "fast"} onChange={(v) => save({ quality: v })} ariaLabel={t("vp_quality")}
          options={[{ value: "fast", label: t("vp_quality_fast"), hint: t("vp_quality_fast_hint") }, { value: "best", label: t("vp_quality_best"), hint: t("vp_quality_best_hint") }]} />
      </Row>
      {list.map((e, i) => {
        const on = CLOUD_ENGINES.includes(e) ? cloudOk.has(e) : !off.has(e);
        return (
          <div key={e} className={`flex items-center gap-3 px-4 py-2.5 @md:px-5 ${on ? "" : "opacity-60"}`}>
            <span className="grid h-6 w-6 shrink-0 place-items-center rounded-lg bg-hover text-[11px] font-semibold text-muted">{i + 1}</span>
            <div className="min-w-0 flex-1">
              <div className="text-[13px] font-medium">{e === "edge" ? "Microsoft" : voices.find((v) => v.engine === e)?.pack_name || ENGINE_LABEL[e] || e}</div>
              <div className="text-[11.5px] leading-snug text-muted">{about(e)}</div>
            </div>
            <div className="flex shrink-0 items-center gap-0.5">
              <button disabled={i === 0} onClick={() => move(i, -1)} className="rounded-lg p-1.5 text-subtle hover:bg-hover disabled:opacity-30" title={t("vp_up")}><ArrowUp size={14} /></button>
              <button disabled={i === list.length - 1} onClick={() => move(i, 1)} className="rounded-lg p-1.5 text-subtle hover:bg-hover disabled:opacity-30" title={t("vp_down")}><ArrowDown size={14} /></button>
            </div>
            <Toggle label={e === "edge" ? "Microsoft" : ENGINE_LABEL[e] || e} checked={on} onChange={(v) => toggle(e, v)} />
          </div>
        );
      })}
    </Card>
  );
}
