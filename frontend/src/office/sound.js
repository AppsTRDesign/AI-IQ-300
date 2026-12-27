// The sounds of the office, made in the browser: wooden bars, a soft bell, paper and air. Nothing is loaded, nothing plays before
// the user has touched the page (browsers ask for that), and the audio device is let go when it has been quiet for a while.

let ctx = null, out = null, room = null, air = null, sleep = 0, volume = 0.5;
const last = {}, GAP = { throw: 90, land: 110, note: 1500, tick: 700, start: 1500, meet: 4000, ask: 2500, done: 1500, stop: 1500, error: 1500 };

function open() {
  if (ctx) return true;
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx || (navigator.userActivation && !navigator.userActivation.hasBeenActive)) return false;
  try { ctx = new Ctx({ latencyHint: "interactive" }); } catch { return false; }
  const press = ctx.createDynamicsCompressor(); press.threshold.value = -16; press.ratio.value = 5; press.connect(ctx.destination);
  out = ctx.createGain(); out.gain.value = volume; out.connect(press);
  // a small room: a short tail of noise that dies away
  const n = Math.floor(ctx.sampleRate * 0.9), tail = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let c = 0; c < 2; c += 1) { const d = tail.getChannelData(c); for (let i = 0; i < n; i += 1) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 3.2; }
  const wet = ctx.createGain(); wet.gain.value = 0.22;
  room = ctx.createConvolver(); room.buffer = tail; room.connect(wet); wet.connect(out);
  air = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); { const d = air.getChannelData(0); for (let i = 0; i < d.length; i += 1) d[i] = Math.random() * 2 - 1; }
  return true;
}
const place = (pan, dry = 1, wet = 1) => { // where in the room it is heard, and how much of the room
  const p = ctx.createStereoPanner ? ctx.createStereoPanner() : ctx.createGain(), a = ctx.createGain(), b = ctx.createGain();
  if (p.pan) p.pan.value = Math.max(-0.7, Math.min(0.7, pan || 0));
  a.gain.value = dry; b.gain.value = wet; p.connect(a); p.connect(b); a.connect(out); b.connect(room);
  return p;
};
const hz = (note) => 440 * 2 ** ((note - 69) / 12);
function tone(to, at, f, loud, long, type = "sine", from = f) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(from, at); if (from !== f) o.frequency.exponentialRampToValueAtTime(f, at + 0.06);
  g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(loud, at + 0.006); g.gain.exponentialRampToValueAtTime(0.0001, at + long);
  o.connect(g); g.connect(to); o.start(at); o.stop(at + long + 0.02);
}
const bar = (to, at, note, loud = 0.3, long = 0.55) => { const f = hz(note); tone(to, at, f, loud, long); tone(to, at, f * 3.98, loud * 0.22, long * 0.3); tone(to, at, f * 9.8, loud * 0.05, 0.05); }; // a marimba bar
const bell = (to, at, note, loud = 0.16, long = 1.5) => { const f = hz(note); [[1, 1, 1], [2.01, 0.42, 0.7], [3.02, 0.2, 0.45], [4.6, 0.08, 0.25]].forEach(([m, l, t]) => tone(to, at, f * m, loud * l, long * t)); };
function breath(to, at, long, loud, f0, f1, q = 0.9, type = "bandpass", peak = 0.45) { // moving air, or paper when it is short and high
  const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = air; b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f0, at); b.frequency.exponentialRampToValueAtTime(f1, at + long);
  g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(loud, at + long * peak); g.gain.exponentialRampToValueAtTime(0.0001, at + long);
  s.connect(b); b.connect(g); g.connect(to); s.start(at, Math.random() * 0.5, long + 0.02);
}

const PLAY = {
  start(t, p) { const to = place(p); [60, 67, 72].forEach((n, i) => bar(to, t + i * 0.095, n, 0.26 + i * 0.03, 0.6)); },
  throw(t, p, long = 0.5) { const to = place(p, 1, 0.5), l = Math.min(0.75, Math.max(0.32, long * 0.7)); breath(to, t, 0.045, 0.34, 5200, 3600, 1.4, "bandpass", 0.2); breath(to, t + 0.02, l, 0.36, 700, 2300, 0.8, "bandpass", 0.35); },
  land(t, p) { const to = place(p, 1, 0.6); breath(to, t, 0.035, 0.45, 4200, 2600, 1.2, "bandpass", 0.12); breath(to, t + 0.045, 0.05, 0.26, 3400, 2200, 1.2, "bandpass", 0.2); tone(to, t, 210, 0.2, 0.1, "sine", 300); },
  note(t, p) { const to = place(p, 1, 0.7); tone(to, t, hz(79), 0.2, 0.13, "sine", hz(72)); tone(to, t + 0.075, hz(84), 0.15, 0.14); },
  tick(t, p) { const to = place(p); bar(to, t, 76, 0.16, 0.4); bar(to, t + 0.085, 83, 0.17, 0.5); },
  meet(t, p) { const to = place(p, 0.9, 1.5); bell(to, t, 76, 0.15, 1.5); bell(to, t + 0.34, 72, 0.15, 1.9); },
  ask(t) { const to = place(0); [0, 0.36].forEach((d, i) => { bell(to, t + d, 74, 0.13, 0.7); bell(to, t + d + 0.13, 79, 0.15, 0.9 + i * 0.4); }); },
  done(t) { const to = place(0, 1, 1.6); [60, 64, 67, 72].forEach((n, i) => bar(to, t + i * 0.1, n, 0.25, 0.7)); bell(to, t + 0.42, 84, 0.09, 1.9); bell(to, t + 0.42, 79, 0.07, 1.7); },
  stop(t) { const to = place(0); bar(to, t, 67, 0.22, 0.5); bar(to, t + 0.14, 60, 0.24, 0.75); },
  error(t) { const to = place(0); bar(to, t, 63, 0.25, 0.45); bar(to, t + 0.17, 57, 0.28, 0.85); tone(to, t + 0.17, hz(45), 0.12, 0.6); },
};

// one piece of news makes one sound, however many windows show the office
const KEY = "aiiq_ofc_heard";
export function mine(id) {
  if (!id) return true;
  try {
    const now = Date.now(), x = Object.fromEntries(Object.entries(JSON.parse(localStorage.getItem(KEY)) || {}).filter(([, at]) => now - at < 60000));
    if (x[id]) return false;
    x[id] = now; localStorage.setItem(KEY, JSON.stringify(x));
  } catch { /* no storage: this window plays it */ }
  return true;
}

export const setVolume = (v) => { volume = (Math.max(0, Math.min(100, v)) / 100) ** 1.6 * 1.5; if (out) out.gain.setTargetAtTime(volume, ctx.currentTime, 0.03); };
export function play(name, { pan = 0, long, id = "" } = {}) {
  const now = performance.now();
  if (!volume || now - (last[name] ?? -1e9) < (GAP[name] || 0) || !mine(id) || !open()) return;
  last[name] = now;
  clearTimeout(sleep); sleep = setTimeout(() => ctx?.state === "running" && ctx.suspend(), 12000);
  const go = () => PLAY[name](ctx.currentTime + 0.02, pan, long);
  if (ctx.state === "running") go(); else ctx.resume().then(() => { if (performance.now() - now < 1200) go(); }).catch(() => {}); // a sound that comes late says something false
}
export const hush = () => { clearTimeout(sleep); ctx?.close().catch(() => {}); ctx = null; out = null; room = null; };
