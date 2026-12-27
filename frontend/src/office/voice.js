// The people of the office speak, when the user has switched it on: one after the other, each with the voice chosen for them
// (Settings > Voices has them all), short words only. What is old by the time its turn comes is not said any more.
import { speakingId } from "../lib/speech";
import { mine } from "./sound";

const WAIT = 3, OLD = 15000;
let line = [], busy = false, audio = null, loud = 0.5, turn = 0;

export const setSpeech = (v) => { loud = Math.max(0, Math.min(1, v / 100)); if (audio) audio.volume = loud; };
export function quiet() { turn += 1; line = []; busy = false; audio?.pause(); audio = null; }

const fetchVoice = async (text, voice, lang) => {
  const res = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, voice, lang }) });
  if (!res.ok) throw new Error(`tts ${res.status}`);
  return res.blob();
};
const sound = (blob) => new Promise((done) => {
  const url = URL.createObjectURL(blob), a = new Audio(url), end = () => { URL.revokeObjectURL(url); done(); };
  audio = a; a.volume = loud; a.onended = a.onerror = a.onpause = end;
  a.play().catch(end);
});

async function go() {
  if (busy) return;
  busy = true;
  const my = turn;
  while (line.length && my === turn) {
    const x = line.shift();
    if (Date.now() - x.at > OLD || speakingId() !== null) continue; // an answer is being read aloud: nobody talks into it
    try { const blob = await x.blob; if (my === turn) await sound(blob); } catch { /* this voice cannot speak now: the office goes on without it */ }
  }
  if (my === turn) { busy = false; audio = null; }
}
export function speakAs({ id, text, voice = "", lang }) {
  if (!text || (id && !mine(`v${id}`))) return;
  const blob = fetchVoice(text, voice, lang);
  blob.catch(() => {});
  line = [...line, { text, blob, at: Date.now() }].slice(-WAIT);
  go();
}
