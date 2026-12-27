// Live voice talk with the model: listen, send each finished turn, read the answer aloud, listen again.
// The browser's speech recognition where there is one (Chrome, Edge, Safari); elsewhere the microphone is recorded turn by
// turn and the app's own speech to text (/api/stt, faster-whisper on this computer) writes it. Listening pauses while an
// answer is read aloud, so the app never hears itself; the talk button then stops the reading and listening goes on.
import { onSpeech, speakingId, speechLocale } from "./speech";

const PAUSE = 1100; // ms of quiet after the last words: the turn is over

function viaBrowser(SR, lang, { onSaid, onHeard, onDenied, alive }) {
  const rec = new SR();
  rec.lang = speechLocale(lang);
  rec.continuous = true;
  rec.interimResults = true;
  let done = "", timer = null, live = true;
  const flush = () => {
    const said = done.trim();
    done = "";
    onHeard("");
    if (said) onSaid(said);
  };
  rec.onresult = (e) => {
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      if (e.results[i].isFinal) done += " " + e.results[i][0].transcript;
      else interim += e.results[i][0].transcript;
    }
    onHeard((done + " " + interim).trim());
    clearTimeout(timer);
    timer = setTimeout(flush, PAUSE);
  };
  rec.onerror = (e) => { if (e.error === "not-allowed" || e.error === "service-not-allowed") { live = false; onDenied(); } };
  rec.onend = () => { if (live && alive()) { try { rec.start(); } catch { /* starting already */ } } }; // browsers stop after silence
  try { rec.start(); } catch { /* starting already */ }
  return () => { live = false; clearTimeout(timer); flush(); try { rec.abort(); } catch { /* gone */ } };
}

async function viaApp(lang, { onSaid, onHeard, onDenied }) {
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  } catch {
    onDenied();
    return () => {};
  }
  const ctx = new AudioContext();
  const meter = ctx.createAnalyser();
  meter.fftSize = 1024;
  ctx.createMediaStreamSource(stream).connect(meter);
  const buf = new Float32Array(meter.fftSize);
  let rec = null, chunks = [], loud = 0, quiet = 0, floor = 0.01, live = true;
  const send = async () => {
    const blob = new Blob(chunks, { type: chunks[0]?.type || "audio/webm" });
    if (!live || blob.size < 3000) return onHeard("");
    onHeard("…");
    const form = new FormData();
    form.append("file", blob, "talk.webm");
    try {
      const r = await fetch(`/api/stt?language=${encodeURIComponent(lang)}`, { method: "POST", body: form });
      const said = r.ok ? ((await r.json()).text || "").trim() : "";
      onHeard("");
      if (said && live) onSaid(said);
    } catch { onHeard(""); }
  };
  const tick = () => {
    if (!live) return;
    meter.getFloatTimeDomainData(buf);
    let sum = 0;
    for (const x of buf) sum += x * x;
    const rms = Math.sqrt(sum / buf.length);
    if (!rec) floor = floor * 0.97 + rms * 0.03; // the room's own noise, learnt while nobody speaks
    const speaking = rms > Math.max(0.015, floor * 3);
    if (speaking) { loud += 1; quiet = 0; } else { quiet += 1; if (!rec) loud = 0; }
    if (!rec && loud >= 3) { // about 150 ms of voice: a turn starts
      chunks = [];
      rec = new MediaRecorder(stream);
      rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      rec.onstop = send;
      rec.start();
      onHeard("…");
    } else if (rec && quiet * 50 >= PAUSE) {
      const r = rec;
      rec = null;
      loud = 0;
      r.stop();
    }
    setTimeout(tick, 50);
  };
  tick();
  return () => {
    live = false;
    try { rec?.stop(); } catch { /* stopped */ }
    stream.getTracks().forEach((t) => t.stop());
    ctx.close().catch(() => {});
    onHeard("");
  };
}

// onSaid(text): one finished turn; onHeard(text): the words heard so far ("" when none); onState("listening" | "speaking" |
// "off" | "denied").
export function createTalk({ lang, onSaid, onHeard, onState }) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR && !(navigator.mediaDevices?.getUserMedia && window.MediaRecorder)) return null;
  let on = false, paused = false, stop = null;
  const hooks = {
    onSaid, onHeard, alive: () => on && !paused,
    onDenied: () => { on = false; stop = null; onState("denied"); },
  };
  const begin = () => {
    if (!on || paused || stop) return;
    if (SR) stop = viaBrowser(SR, lang, hooks);
    else { const ready = viaApp(lang, hooks); stop = () => ready.then((f) => f()); }
  };
  const end = () => { const s = stop; stop = null; s?.(); };
  const off = onSpeech((id) => { // the answer is read aloud: nothing is heard meanwhile
    paused = !!id;
    if (!on) return;
    onState(paused ? "speaking" : "listening");
    if (paused) end(); else begin();
  });
  return {
    enable() { on = true; paused = !!speakingId(); onState(paused ? "speaking" : "listening"); begin(); },
    disable() { on = false; end(); onState("off"); },
    dispose() { on = false; end(); off(); },
  };
}
