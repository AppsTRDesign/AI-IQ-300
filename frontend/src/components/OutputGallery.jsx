import { Paged } from "./Pager";
import { thumbProps } from "../lib/thumb";
import { useRef, useState } from "react";
import { ChevronDown, Clapperboard, Download, Film, ListMusic, Loader2, Mic2, Music2, Pause, Play, RefreshCw, SlidersHorizontal, SquareArrowOutUpRight } from "lucide-react";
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
function MediaCard({ path, tts, fill }) {
  const t = useT();
  const [v, setV] = useState(0);
  const [pick, setPick] = useState(false);
  const [voice, setVoice] = useState(tts?.voice_name || tts?.voice || "");
  const video = isVideo(path);
  const ft = fileType(path);
  const Icon = video ? Film : Music2;
  return (
    <div className={`w-full min-w-0 rounded-2xl border border-line bg-elev p-2.5 shadow-[0_1px_4px_rgb(0_0_0/0.04)] ${fill ? "" : "max-w-lg"}`}>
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

const clock = (s) => (Number.isFinite(s) ? `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}` : "0:00");

// One line of the sound list: play, name, a bar to seek in, the length. Its name opens the full player (waveform, speed, loop).
function SoundRow({ path, tts, alone }) {
  const t = useT();
  const el = useRef(null);
  const [v, setV] = useState(0);
  const [on, setOn] = useState(false);
  const [time, setTime] = useState(0);
  const [dur, setDur] = useState(0);
  const [pick, setPick] = useState(false);
  const [voice, setVoice] = useState(tts?.voice_name || tts?.voice || "");
  const icon = "grid h-8 w-8 shrink-0 place-items-center rounded-lg text-subtle hover:bg-hover hover:text-fg";
  return (
    <li className="px-2.5 py-1.5">
      <audio ref={el} src={rawUrl(path, v)} preload="metadata" onPlay={() => { alone(el.current); setOn(true); }} onPause={() => setOn(false)}
        onTimeUpdate={(e) => setTime(e.currentTarget.currentTime)} onLoadedMetadata={(e) => { setDur(e.currentTarget.duration); setTime(0); }} />
      <div className="flex items-center gap-2.5">
        <button type="button" onClick={() => (el.current.paused ? el.current.play() : el.current.pause())} aria-label={`${t(on ? "media_pause" : "media_play")}: ${nameOf(path)}`}
          className={`grid h-9 w-9 shrink-0 place-items-center rounded-full transition ${on ? "bg-accent text-accent-fg" : "bg-hover text-fg hover:bg-active"}`}>
          {on ? <Pause size={15} fill="currentColor" /> : <Play size={15} fill="currentColor" className="ms-0.5" />}</button>
        <div className="min-w-0 flex-1">
          <div className="flex items-baseline gap-2">
            <button type="button" onClick={() => { el.current.pause(); useStore.getState().playMedia(path); }} title={path} className="min-w-0 truncate text-start text-[13px] font-medium hover:underline">{nameOf(path)}</button>
            {voice && <span className="min-w-0 truncate text-[11.5px] text-subtle">{voice}</span>}
            <span className="ms-auto shrink-0 text-[11.5px] tabular-nums text-subtle">{on || time ? `${clock(time)} / ` : ""}{clock(dur && Math.max(1, dur))}</span>
          </div>
          <input type="range" dir="ltr" min={0} max={dur || 1} step={0.01} value={time} aria-label={nameOf(path)} className="slider mt-1 block w-full"
            onChange={(e) => { el.current.currentTime = +e.target.value; setTime(+e.target.value); }} />
        </div>
        {tts && <button type="button" onClick={() => setPick(!pick)} aria-expanded={pick} title={t("voice_change")} aria-label={t("voice_change")} className={pick ? `${icon} !bg-accent !text-accent-fg` : icon}><Mic2 size={14} /></button>}
        <a href={rawUrl(path) + "&download=true"} download={nameOf(path)} title={t("download")} aria-label={`${t("download")}: ${nameOf(path)}`} className={icon}><Download size={14} /></a>
        <span className="hidden sm:block"><RevealButton path={path} /></span>
      </div>
      {pick && tts && <RemakeVoice path={path} tts={tts} onDone={(x) => { setV((n) => n + 1); setVoice(x.voice_name || x.voice); }} />}
    </li>
  );
}

// Several sounds of one task: one list instead of a tall player for each; starting one stops the one before.
const SHOWN = 4;
function SoundList({ paths, ttsOf }) {
  const t = useT();
  const [all, setAll] = useState(false);
  const last = useRef(null);
  const alone = (a) => { if (last.current && last.current !== a) last.current.pause(); last.current = a; };
  const cut = paths.length > SHOWN + 1; // one more line is no longer than the button that would hide it
  return (
    <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-line bg-elev shadow-[0_1px_4px_rgb(0_0_0/0.04)]">
      <div className="flex items-center gap-2 border-b border-line px-3 py-2 text-[12.5px] font-semibold"><ListMusic size={15} className="text-accent" />{t("media_sounds", { n: paths.length })}</div>
      <ul className="divide-y divide-line">{(cut && !all ? paths.slice(0, SHOWN) : paths).map((p) => <SoundRow key={p} path={p} tts={ttsOf(p)} alone={alone} />)}</ul>
      {cut && <button type="button" onClick={() => setAll(!all)} aria-expanded={all} className="flex w-full items-center justify-center gap-1.5 border-t border-line py-2 text-[12.5px] font-medium text-muted hover:bg-hover hover:text-fg">
        {all ? t("show_less") : t("media_sounds_more", { n: paths.length - SHOWN })}<ChevronDown size={14} className={all ? "rotate-180" : ""} /></button>}
    </div>
  );
}

// What a task produced: image thumbnails (open the viewer), web pages (open the browser) and audio/video players.
export default function OutputGallery({ paths, steps }) {
  const t = useT();
  const images = (paths || []).filter(isImage);
  const pages = (paths || []).filter(isWebPage);
  const videos = (paths || []).filter(isVideo);
  const sounds = (paths || []).filter((p) => isAudio(p) && !isVideo(p));
  if (!images.length && !pages.length && !videos.length && !sounds.length) return null;
  const st = useStore.getState();
  const ttsOf = (p) => (steps || []).find((s) => s.data?.tts && s.data?.path === p)?.data.tts;
  return (
    <div className="mt-3 space-y-2">
      {videos.length === 1 && <MediaCard path={videos[0]} tts={ttsOf(videos[0])} />}
      {videos.length > 1 && <div className="grid gap-2 [grid-template-columns:repeat(auto-fill,minmax(min(100%,19rem),1fr))]"><Paged items={videos} size={6}>{(p) => <MediaCard key={p} path={p} tts={ttsOf(p)} fill />}</Paged></div>}
      {sounds.length === 1 && <MediaCard path={sounds[0]} tts={ttsOf(sounds[0])} />}
      {sounds.length > 1 && <SoundList paths={sounds} ttsOf={ttsOf} />}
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
