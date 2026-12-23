import { useEffect, useRef, useState } from "react";
import { AudioLines, Loader2, Monitor, Moon, Plus, Sun, Trash2, Volume2 } from "lucide-react";
import { speak, speechOpts, speechSupported } from "../../lib/speech";
import { langName, useAutoVoice, useVoices } from "../../lib/voices";
import { useStore, useT, useListTick } from "../../lib/store";
import { api } from "../../lib/api";
import { Button, Toggle } from "../ui";
import Select from "../Select";
import { Card, Col, Cols, Row, Segmented } from "./parts";

// Settings page: General.
// Global rules: added to every chat (project rules live in each project's AIIQ.md).
function GlobalRules() {
  const t = useT();
  const saved = useStore((s) => s.settings?.rules || "");
  const auto = useStore((s) => s.settings?.agent?.auto_memory !== false);
  const [text, setText] = useState(saved);
  const last = useRef({ text, saved });
  const save = () => { const { text: now, saved: was } = last.current; if (now !== was) useStore.getState().updateSettings({ rules: now }).catch(() => {}); };
  // changed elsewhere (the memory panel, another window): shown here, unless something is being written
  useEffect(() => { if (last.current.text === last.current.saved) setText(saved); }, [saved]);
  useEffect(() => { last.current = { text, saved }; });
  useEffect(() => save, []); // the page was left without leaving the field
  return (
    <Card title={t("global_rules")} desc={t("global_rules_desc")}>
      <div className="px-5 py-4">
        <textarea value={text} onChange={(e) => setText(e.target.value)} onBlur={save} maxLength={6000}
          spellCheck={false} placeholder={t("rules_placeholder")}
          className="h-40 w-full resize-y rounded-2xl border border-line bg-bg p-3 font-mono text-[13px] leading-relaxed outline-none focus:border-accent" />
        <div className="mt-1 flex justify-between gap-3 text-[11px] text-subtle"><span>{t("global_rules_hint")}</span><span className="tabular-nums">{text.length} / 6000</span></div>
      </div>
      <Row tight label={t("env_memory")} desc={t(auto ? "env_auto_on" : "env_auto_off")}>
        <Toggle checked={auto} label={t("env_memory")} onChange={(v) => useStore.getState().updateSettings({ agent: { auto_memory: v } }).catch(() => {})} />
      </Row>
    </Card>
  );
}

// Spoken replies: only whether answers are read. Who reads them is one setting for the whole app: Settings > Voices.
function VoiceCard() {
  const t = useT();
  const prefs = useStore((s) => s.prefs);
  const st = useStore.getState();
  const lang = prefs.lang || "tr";
  const voices = useVoices();
  const id = useAutoVoice(lang);
  if (!speechSupported()) return <Card title={t("voice_title")} desc={t("voice_unsupported")} />;
  const name = voices?.voices?.find((v) => v.id === id)?.name;
  return (
    <Card title={t("voice_title")} desc={t("voice_desc")}>
      <Row tight label={t("voice_auto")} desc={t("voice_auto_desc")}><Toggle checked={!!prefs.voiceReply} onChange={(v) => st.setPref("voiceReply", v)} /></Row>
      <Row label={t("voice_voice")} desc={t("voice_from_voices", { lang: langName(lang) })}>
        <div className="flex flex-wrap items-center gap-2 @2xl:justify-end">
          <span className="min-w-0 truncate text-[13px] font-medium">{name || "…"}</span>
          <Button className="!px-2.5 !py-1 text-xs" onClick={() => speak("test", t("voice_sample"), speechOpts(prefs))}><Volume2 size={13} /> {t("voice_test")}</Button>
          <Button className="!px-2.5 !py-1 text-xs" onClick={() => useStore.setState({ settingsTab: "voices" })}><AudioLines size={13} /> {t("voice_open_page")}</Button>
        </div>
      </Row>
    </Card>
  );
}

// Which programs run without being used.
function Performance() {
  const t = useT();
  const lazy = useStore((s) => s.settings?.performance?.lazy !== false);
  return (
    <Card title={t("perf_title")}>
      <Row tight label={t("perf_lazy")} desc={t("perf_lazy_desc")}>
        <Toggle checked={lazy} onChange={(v) => useStore.getState().updateSettings({ performance: { lazy: v } }).catch(() => {})} />
      </Row>
    </Card>
  );
}

export default function General() {
  const t = useT();
  const theme = useStore((s) => s.prefs.theme);
  const lang = useStore((s) => s.prefs.lang);
  const [langs, setLangs] = useState([]);
  const langTick = useListTick("languages");
  useEffect(() => { api.get("/api/languages").then(setLangs).catch(() => {}); }, [langTick]);
  return (
    <Cols>
    <Col>
    <Card title={t("appearance")}>
      <Row label={t("theme")} desc={t("theme_desc")}>
        <Segmented value={theme} onChange={(v) => useStore.getState().setPref("theme", v)}
          options={[{ id: "light", label: t("light"), icon: Sun }, { id: "dark", label: t("dark"), icon: Moon }, { id: "system", label: t("system"), icon: Monitor }]} />
      </Row>
      <Row label={t("language")} desc={t("language_desc")}>
        <div className="flex gap-2">
          <Select value={lang} onChange={(v) => useStore.getState().loadLanguage(v, { pick: true }).catch((e) => useStore.getState().notify(e.message, "error"))}
            options={langs.map((l) => ({ value: l.code, label: l.name }))} />
          <Button className="shrink-0" onClick={() => useStore.setState({ settingsTab: "languages" })}><Plus size={14} /> {t("add_language")}</Button>
        </div>
      </Row>
    </Card>
    <Performance />
    <GlobalRules />
    </Col>
    <Col>
    <VoiceCard />
    <Remains />
    </Col>
    </Cols>
  );
}

// What deleted chats of earlier versions left in the app's data folder: listed, deleted with one button. Hidden when
// nothing is left (backend/app/chat_data.py).
function Remains() {
  const t = useT();
  const { notify, confirm } = useStore.getState();
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(false);
  const read = (r) => {
    const folders = (r.items || []).filter((x) => !x.project);
    setRows([...(r.data || []), ...(folders.length ? [{ kind: "folders", count: folders.length, bytes: folders.reduce((n, x) => n + x.bytes, 0), names: folders.map((x) => x.title || x.name) }] : [])]);
  };
  const tick = useListTick("leftovers");
  useEffect(() => { api.get("/api/leftovers").then(read).catch(() => {}); }, [tick]);
  if (!rows.length) return null;
  const clear = async () => {
    if (!(await confirm({ title: t("rem_title"), message: t("rem_ask"), confirmLabel: t("rem_clear"), danger: true }))) return;
    setBusy(true);
    try { read(await api.post("/api/leftovers/clear")); notify(t("rem_done"), "ok"); } catch (e) { notify(e.message, "error"); } finally { setBusy(false); }
  };
  return (
    <Card title={t("rem_title")}>
      <p className="px-5 py-3 text-[12.5px] leading-snug text-muted">{t("rem_desc")}</p>
      <ul className="divide-y divide-line px-5">
        {rows.map((r) => (
          <li key={r.kind} className="flex items-baseline gap-3 py-2.5 text-[13px]">
            <div className="min-w-0 flex-1"><div className="font-medium">{t(`rem_${r.kind}`)}</div>
              <div className="truncate text-[12px] text-subtle" title={r.names.join("\n")}>{r.names.join(", ")}</div></div>
            <span className="shrink-0 text-[12.5px] tabular-nums text-muted">{r.count}{r.bytes >= 1024 && ` · ${r.bytes >= 1048576 ? `${(r.bytes / 1048576).toFixed(1)} MB` : `${Math.round(r.bytes / 1024)} KB`}`}</span>
          </li>
        ))}
      </ul>
      <div className="flex justify-end px-5 pb-4 pt-1"><Button variant="danger" disabled={busy} onClick={clear}>{busy ? <Loader2 size={13} className="animate-spin" /> : <Trash2 size={13} />}{t("rem_clear")}</Button></div>
    </Card>
  );
}
