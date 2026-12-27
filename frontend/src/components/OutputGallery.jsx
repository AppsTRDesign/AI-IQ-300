import { Paged } from "./Pager";
import { thumbProps } from "../lib/thumb";
import { useState } from "react";
import { Clapperboard, Download, Film, Loader2, Mic2, Music2, RefreshCw, SlidersHorizontal, SquareArrowOutUpRight } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { fileType, formatPercent, isAudio, isImage, isVideo, isWebPage } from "../lib/fileTypes";
import VideoPlayer from "./VideoPlayer";
import RevealButton from "./Reveal";
import { AudioPlayer } from "./MediaPlayer";
import { ToneSliders, VoicePicker } from "./VoiceLibrary";
import { useVoices } from "../lib/voices";
import { ownTone, swapNotes, withTone } from "../lib/voiceTone";

const rawUrl = (path, v = 0) => useStore.getState().fileApi(`/fs/raw?path=${encodeURIComponent(path)}`) + (v ? `&v=${v}` : "");
const nameOf = (path) => path.split(/[\\/]/).pop();

// Another voice or tone for a finished recording: the shared voice list (every sample speaks the recording's own first
// sentence) and the tone. Nothing is written until the button, which makes the file again with what is chosen above.
function RemakeVoice({ path, tts, onDone }) {
  const t = useT();
  const settings = useStore((s) => s.settings);
  const names = useVoices();
  const dialog = !!tts.speakers; // "Name: line" with a voice per speaker: they stay until one voice is chosen
  const [value, setValue] = useState({ voice: dialog ? undefined : tts.voice,
    ...Object.fromEntries(["rate", "pitch", "emotion", "mood", "studio"].filter((k) => tts[k] != null).map((k) => [k, tts[k]])) });
  const [toneOpen, setToneOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notes, setNotes] = useState([]);
  const [error, setError] = useState("");
  const shown = withTone(value, settings);
  const change = (v) => setValue(ownTone(v, settings));
  const sample = (tts.text.match(/^[\s\S]{20,180}?[.!?…。！？](\s|$)/) || [tts.text.slice(0, 160)])[0].trim();
  const remake = async () => {
    setBusy(true); setError(""); setNotes([]);
    try {
      const r = await api.post(useStore.getState().fileApi("/tts-file").split("?")[0], {
        text: tts.text, path, lang: tts.lang || "", voice: value.voice || "", rate: shown.rate, pitch: shown.pitch, emotion: shown.emotion,
        preset: value.studio || undefined, mood: value.mood || undefined, srt: !!tts.srt,
        speakers: dialog && !value.voice ? tts.speakers : undefined });
      setNotes(swapNotes(t, r.swaps, names?.voices));
      onDone(r);
    } catch (e) { setError(String(e.message || e)); }
    setBusy(false);
  };
  return (
    <div className="mt-2 space-y-2 rounded-xl border border-line bg-panel/50 p-2">
      {dialog && !value.voice && <p className="px-1 text-[11.5px] leading-snug text-muted">{t("voice_dialog_note")}</p>}
      <VoicePicker value={shown} onChange={change} sample={sample} lang={tts.lang || "tr"} rate={false} installedOnly />
      <div className="rounded-lg border border-line bg-elev">
        <button onClick={() => setToneOpen(!toneOpen)} aria-expanded={toneOpen} className="flex w-full items-center gap-1.5 px-2.5 py-1.5 text-start text-[12px] font-medium">
          <SlidersHorizontal size={13} className="shrink-0 text-accent" /><span className="min-w-0 truncate">{t("voice_tone_settings")}</span>
          <span className="ms-auto shrink-0 text-[11px] font-normal tabular-nums text-subtle">{(+shown.rate).toFixed(2)}× · {shown.pitch > 0 ? "+" : ""}{(+shown.pitch).toFixed(1)} · {formatPercent(shown.emotion * 100)}</span>
        </button>
        {toneOpen && <div className="border-t border-line px-2.5 py-2"><ToneSliders value={shown} onChange={change} presets={names?.presets} voice={value.voice} /></div>}
      </div>
      {notes.map((n) => <p key={n} className="px-1 text-[11.5px] leading-snug text-warn">{n}</p>)}
      {error && <p className="px-1 text-[11.5px] leading-snug text-danger">{error}</p>}
      <div className="flex justify-end">
        <button onClick={remake} disabled={busy}
          className="flex items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 text-[12px] font-medium text-accent-fg disabled:opacity-50">
          {busy ? <Loader2 size={13} className="animate-spin" /> : <RefreshCw size={13} />}{t("voice_remake")}</button>
      </div>
    </div>
  );
}

// A generated audio or video file: a card with a real player (like the document cards), open/download, and for
// speech made by text_to_speech the voice picker.
function MediaCard({ path, tts }) {
  const t = useT();
  const [v, setV] = useState(0);
  const [pick, setPick] = useState(false);
  const [voice, setVoice] = useState(tts?.voice_name || tts?.voice || "");
  const video = isVideo(path);
  const ft = fileType(path);
  const Icon = video ? Film : Music2;
  return (
    <div className="w-full max-w-lg rounded-2xl border border-line bg-elev p-2.5 shadow-[0_1px_4px_rgb(0_0_0/0.04)]">
      <div className="flex items-center gap-3">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-white shadow-sm" style={{ background: ft.color || "#7c3aed" }}><Icon size={20} /></span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13.5px] font-semibold">{nameOf(path)}</span>
          <span className="block truncate text-xs text-subtle">{t(video ? "media_video" : "media_audio")}{voice ? ` · ${voice}` : ""}</span>
        </span>
        {tts && <button onClick={() => setPick(!pick)} className={`shrink-0 rounded-lg px-2 py-1 text-[11px] font-medium ${pick ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"}`}><Mic2 size={12} className="me-1 inline" />{t("voice_change")}</button>}
        {video && <button onClick={() => useStore.getState().openStudio(path)} title={t("vs_edit_in_studio")} className="flex shrink-0 items-center gap-1 rounded-lg bg-accent/10 px-2 py-1 text-[11px] font-medium text-accent hover:bg-accent/20"><Clapperboard size={12} />{t("vs_studio_short")}</button>}
        <a href={rawUrl(path) + "&download=true"} download={nameOf(path)} title={t("download")} className="shrink-0 rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-fg"><Download size={14} /></a>
        <RevealButton path={path} />
        <button type="button" onClick={(e) => { e.preventDefault(); e.stopPropagation(); useStore.getState().playMedia(path); }} title={t("open")} className="shrink-0 rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-fg"><SquareArrowOutUpRight size={14} /></button>
      </div>
      {/* the same players as the full-screen viewer: custom video controls, the audio waveform */}
      <div className="mt-2">
        {video
          ? <VideoPlayer key={v} url={rawUrl(path, v)} path={path} inline />
          : <AudioPlayer key={v} url={rawUrl(path, v)} inline />}
      </div>
      {pick && tts && <RemakeVoice path={path} tts={tts} onDone={(r) => { setV((n) => n + 1); setVoice(r.voice_name || r.voice); }} />}
    </div>
  );
}

// What a task produced: image thumbnails (open the viewer), web pages (open the browser) and audio/video players.
export default function OutputGallery({ paths, steps }) {
  const t = useT();
  const images = (paths || []).filter(isImage);
  const pages = (paths || []).filter(isWebPage);
  const media = (paths || []).filter((p) => isAudio(p) || isVideo(p));
  if (!images.length && !pages.length && !media.length) return null;
  const st = useStore.getState();
  const ttsOf = (p) => (steps || []).find((s) => s.data?.tts && s.data?.path === p)?.data.tts;
  return (
    <div className="mt-3 space-y-2">
      {media.length > 0 && <div className="flex flex-col gap-2">{media.map((p) => <MediaCard key={p} path={p} tts={ttsOf(p)} />)}</div>}
      {images.length > 0 && (
        <div className="flex flex-wrap gap-2">
          <Paged items={images} size={24}>{(p, i) => (
            <button type="button" key={p} onClick={() => st.viewImages(images, i)} title={p}
              className="group relative h-36 w-36 overflow-hidden rounded-2xl border border-line bg-[conic-gradient(#8881_25%,transparent_0_50%,#8881_0_75%,transparent_0)] bg-[length:16px_16px] shadow-sm transition hover:shadow-md sm:h-44 sm:w-44">
              <img {...thumbProps(rawUrl(p))} alt={nameOf(p)} loading="lazy" className="h-full w-full object-contain transition group-hover:scale-[1.03]" />
              <span className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-black/70 to-transparent px-2 pb-1.5 pt-4 text-start text-[11px] font-medium text-white">{nameOf(p)}</span>
            </button>
          )}</Paged>
        </div>
      )}
      {pages.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {pages.map((p) => {
            const Icon = fileType(p).icon;
            return (
              <div key={p} className="group flex w-full max-w-sm items-center gap-1 rounded-2xl border border-line bg-elev p-2.5 shadow-[0_1px_4px_rgb(0_0_0/0.04)] transition hover:border-subtle hover:shadow-md">
              <button type="button" onClick={() => st.browse({ path: p })} title={p} className="flex min-w-0 flex-1 items-center gap-3 text-start">
                <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-[#e34f26] text-white shadow-sm"><Icon size={22} /></span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-[13.5px] font-semibold">{nameOf(p)}</span>
                  <span className="block truncate text-xs text-subtle">{t("web_page")} · {p}</span>
                </span>
                <span className="shrink-0 rounded-lg bg-hover px-2 py-1 text-[11px] font-medium text-muted group-hover:bg-accent group-hover:text-accent-fg">{t("open_browser")}</span>
              </button>
              <RevealButton path={p} />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
