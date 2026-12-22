// The voice catalog on the client: local voices (Piper, Kokoro, Chatterbox) + Microsoft's online voices, installs with
// progress, previews with tone. Every picker (Text to speech, Video Studio, Settings, spoken replies) uses this.
import { useEffect, useState } from "react";
import { api } from "./api";
import { useStore } from "./store";
export { SAMPLES, langName, sampleFor } from "./voiceSamples";

export const ENGINE_LABEL = { piper: "Piper", kokoro: "Kokoro", chatterbox: "Chatterbox", edge: "Online",
  // Turkish voice packs (each in its own environment; Settings > Voices > Turkish voice packs)
  seda: "Seda", clarvia: "Clarvia", supertonic: "Supertonic", ema: "EMA", ahenkcep: "Ahenk Cep", pocket: "Pocket",
  mms: "MMS", turkvits: "TR VITS", openbible: "OpenBible", xtts: "XTTS", anka: "Anka", freya: "Freya",
  drifting: "Drifting", kizagan: "Kızagan", trendyol: "Trendyol", ahenk: "Ahenk", nefes: "Nefes", fish: "Fish S2",
  // cloud voices with the user's own key (Settings > Voices > Cloud voices)
  elevenlabs: "ElevenLabs", openai: "OpenAI", google: "Google Cloud", gemini: "Gemini", azure: "Azure" };
export const CLOUD_ENGINES = ["elevenlabs", "openai", "google", "gemini", "azure"];
// A voice speaks a language: its own, or one of a multilingual cloud voice's languages
export const langOf = (v) => (v.lang || v.locale?.split("-")[0] || "").toLowerCase();
export const speaks = (v, l) => (v.langs ? v.langs.includes(l) : langOf(v) === l);
export const QUALITY_ORDER = { studio: 0, high: 1, standard: 2, basic: 3 };
// Every local voice id is "<engine>:<voice>"; Microsoft's online ids have no colon (tr-TR-EmelNeural)
export const isLocalVoice = (id) => /^[a-z]+:/.test(id || "") && !/^edge:/.test(id || "");
export const clampRate = (r) => Math.min(2, Math.max(0.5, +r || 1));

let cache = null, cacheSig = "";
const watchers = new Set(); // every open voice list
// What changes the list: engines and cloud services switched on or off, their keys, models and region
const sigOf = ({ settings: s, listTick }) => JSON.stringify([listTick?.voices, s?.voice?.disabled, s?.voice?.cloud_on, s?.voice?.order, s?.voice?.defaults, s?.voice_cloud?.disabled, s?.voice_cloud?.models,
  s?.voice_cloud?.azure_region, ["elevenlabs_api_key", "openai_api_key", "google_tts_api_key", "gemini_api_key", "azure_speech_key"].map((k) => !!s?.secrets?.[k])]);
export async function loadVoices(force = false) {
  const sig = sigOf(useStore.getState());
  if (!cache || force || sig !== cacheSig) {
    cacheSig = sig;
    const mine = api.get("/api/voices").catch((e) => { if (cache === mine) cache = null; throw e; });
    cache = mine;
    mine.then((d) => { if (cache === mine) watchers.forEach((f) => f(d)); }).catch(() => {});
  }
  return cache;
}
// The voice list for a page or a picker: one list for the whole app, read again by itself when a service is switched
// on or off, a key is saved or a voice comes or goes, in this window or another one. null while it loads.
export function useVoices() {
  const [data, setData] = useState(null);
  const sig = useStore(sigOf);
  useEffect(() => { watchers.add(setData); return () => watchers.delete(setData); }, []);
  useEffect(() => {
    const timer = setTimeout(() => loadVoices().then(setData).catch(() => setData((d) => d || { voices: [], engines: {} })), data ? 200 : 0);
    return () => clearTimeout(timer);
  }, [sig]);
  return data;
}
// The voice that speaks a language when none is chosen, as the server will pick it (the default, else the backup order)
export function useAutoVoice(lang) {
  const [id, setId] = useState("");
  const data = useVoices();
  useEffect(() => {
    let live = true;
    if (lang) api.get(`/api/voices/auto?lang=${encodeURIComponent(lang)}`).then((d) => live && setId(d.voice || "")).catch(() => {});
    else setId("");
    return () => { live = false; };
  }, [lang, data]);
  return id;
}

// Download a local voice and wait for it (the backend reports progress; onProgress(frac 0..1, state))
export async function installVoice(id, onProgress) {
  await api.post("/api/voices/install", { id });
  for (;;) {
    await new Promise((r) => setTimeout(r, 900));
    const d = await loadVoices(true);
    const p = d.progress?.[id] || {};
    onProgress?.(p.frac || 0, p.state);
    if (p.state === "done") return d;
    if (p.state === "error") throw new Error(p.error || "install failed");
  }
}

let playing = null;
export function stopPreview() { playing?.pause(); playing = null; }
// Moods of the one emotion system (backend voice/emotion.py) and the inline cues the expressive models act out
export const MOODS = ["neutral", "happy", "excited", "calm", "sad", "angry", "surprised", "whisper", "curious", "mysterious",
  "sarcastic", "fearful", "tender", "serious"];
export const CUES = ["laughs", "chuckles", "sighs", "whispers", "gasps", "exhales", "short pause", "crying", "shouting", "sad", "excited"];
const EMO_CACHE = new Map();
export async function emotionOf(voice) {
  const k = voice || "";
  if (!EMO_CACHE.has(k)) EMO_CACHE.set(k, api.get(`/api/voices/emotion${k ? `?voice=${encodeURIComponent(k)}` : ""}`).catch(() => null));
  return EMO_CACHE.get(k);
}
export const forgetEmotion = () => EMO_CACHE.clear();

// Speaks a sentence with exactly this voice (or, without one, the language's default); an error says why it cannot
export async function previewVoice({ text, voice, lang, rate, pitch, emotion, preset, room, pause, mood }) {
  stopPreview();
  const r = await fetch("/api/voices/preview", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, voice: voice || "", lang: lang || "", rate: rate ? clampRate(rate) : undefined, pitch, emotion, preset, room, pause, mood }) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail?.message || `HTTP ${r.status}`);
  const a = new Audio(URL.createObjectURL(await r.blob()));
  a.usedVoice = r.headers.get("X-Voice") || "";
  playing = a;
  await a.play().catch(() => {});
  return a;
}
