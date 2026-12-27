import { Box2, CanvasTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, SRGBColorSpace, Vector2 } from "three";

// What the televisions, the monitors and the clock show. Only what the task really reports: names, states, steps, files.
// Two canvases hold every screen of the room; a part is drawn again only when its content has changed.

const FONT = "'Inter','Segoe UI',system-ui,-apple-system,'Noto Sans',sans-serif";
const TONE = { working: "#4ade80", waiting: "#fbbf24", done: "#60a5fa", queued: "#94a3b8", error: "#f87171", stopped: "#94a3b8", skipped: "#94a3b8" };
const ACT = { write: "#7c9cff", run: "#4ade80", web: "#38bdf8", read: "#c4b5fd", think: "#f0abfc", plan: "#f0abfc", doc: "#fdba74", media: "#fb7185", talk: "#5eead4", lead: "#fbbf24", tool: "#a5b4fc" };

function canvas(w, h, mip, soft) { // soft: kept in the computer's memory, a piece of it goes to the graphics card in half the time
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace; t.generateMipmaps = mip; t.minFilter = mip ? LinearMipmapLinearFilter : LinearFilter; t.anisotropy = 4;
  return [c.getContext("2d", { willReadFrequently: Boolean(soft) }), t];
}

export function woodTexture() {
  const [g, t] = canvas(512, 512, true);
  for (let i = 0; i < 4; i += 1) for (let j = 0; j < 2; j += 1) {
    const x = i * 128, y = ((j * 256 + i * 97) % 512), tone = 74 + ((i * 5 + j * 3) % 4) * 2.4;
    for (const o of [0, -512]) {
      g.fillStyle = `hsl(${31 + (i % 2)} 34% ${tone}%)`; g.fillRect(x, y + o, 128, 256);
      g.globalAlpha = 0.07; g.strokeStyle = "#5b3a1c"; g.lineWidth = 1.4;
      for (let q = 0; q < 9; q += 1) { g.beginPath(); const gx = x + 8 + q * 13.5; g.moveTo(gx, y + o); g.bezierCurveTo(gx + 7 * Math.sin(q + i), y + o + 80, gx - 7 * Math.cos(q * 2 + j), y + o + 170, gx + 2, y + o + 256); g.stroke(); }
      g.globalAlpha = 1; g.strokeStyle = "rgba(70,45,25,.35)"; g.lineWidth = 1.6; g.strokeRect(x, y + o, 128, 256);
    }
  }
  t.wrapS = t.wrapT = RepeatWrapping; t.repeat.set(1 / 1.3, 1 / 2.6);
  return t;
}

export function carpetTexture() {
  const [g, t] = canvas(128, 128, true);
  g.fillStyle = "#e9e9e9"; g.fillRect(0, 0, 128, 128);
  let a = 7;
  for (let i = 0; i < 2600; i += 1) { a = (a * 16807) % 2147483647; const v = 205 + (a % 50); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect((a >> 4) % 128, (a >> 11) % 128, 2, 1); }
  t.wrapS = t.wrapT = RepeatWrapping; t.repeat.set(2.2, 2.2);
  return t;
}

export function skyTexture() {
  const [g, t] = canvas(512, 256, false);
  const paint = (dark) => {
    const s = g.createLinearGradient(0, 0, 0, 256);
    (dark ? [[0, "#101631"], [0.55, "#2f2f63"], [0.85, "#a35a6d"], [1, "#e79a62"]] : [[0, "#7db7ef"], [0.6, "#bfe0f8"], [1, "#f3f6f4"]]).forEach(([p, c]) => s.addColorStop(p, c));
    g.fillStyle = s; g.fillRect(0, 0, 512, 256);
    if (!dark) { g.fillStyle = "rgba(255,255,255,.75)"; for (const [x, y, r] of [[80, 60, 22], [108, 54, 30], [140, 62, 20], [330, 42, 18], [356, 36, 26], [388, 44, 18]]) { g.beginPath(); g.ellipse(x, y, r * 1.5, r * 0.7, 0, 0, 7); g.fill(); } }
    for (const [layer, col] of [[0, dark ? "#2a2a52" : "#a9c3d8"], [1, dark ? "#181a35" : "#7f9db8"]]) for (let i = 0, x = -10; x < 512; i += 1) {
      const w = 24 + ((i * 37 + layer * 11) % 30), h = 45 + ((i * 53 + layer * 29) % (layer ? 70 : 105));
      g.fillStyle = col; g.fillRect(x, 256 - h, w, h);
      if (layer) for (let q = 0; q < h / 11 - 1; q += 1) for (let r = 0; r < w / 8 - 1; r += 1) if ((i * 7 + q * 5 + r * 3) % (dark ? 3 : 5) === 0) { g.fillStyle = dark ? "#ffd58a" : "rgba(255,255,255,.5)"; g.fillRect(x + 4 + r * 8, 256 - h + 6 + q * 11, 3.4, 5); }
      x += w + 2;
    }
    t.needsUpdate = true;
  };
  return { texture: t, paint };
}

const TILE = 512, AT = new Vector2(), PIECE = new Box2();

export class Screens {
  constructor(size) { // size: 1024 or 2048
    this.k = size / 2048;
    [this.wall, this.wallTexture] = canvas(size, size, true, true);
    [this.desk, this.deskTexture] = canvas(size, Math.round(size * 0.3), true, true);
    [this.tile, this.tileTexture] = canvas(TILE, TILE / 2, false, true); this.tileTexture.generateMipmaps = false;
    this.todo = []; this.sent = false;
    this.was = {};
    this.wall.fillStyle = "#0b0e17"; this.wall.fillRect(0, 0, size, size);
    this.desk.fillStyle = "#0b0e17"; this.desk.fillRect(0, 0, size, size);
  }
  part(g, name, key, x, y, w, h, scale, draw) {
    if (this.was[name] === key) return false;
    this.was[name] = key;
    g.save(); g.scale(scale, scale); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y);
    draw(g, w, h);
    g.restore();
    const wall = g === this.wall, H = g.canvas.height, x1 = Math.min(g.canvas.width, Math.ceil((x + w) * scale)), y1 = Math.min(H, Math.ceil((y + h) * scale));
    for (let ty = Math.floor(y * scale); ty < y1; ty += TILE / 2) for (let tx = Math.floor(x * scale); tx < x1; tx += TILE) {
      if (!this.todo.some((q) => q[0] === wall && q[1] === tx && q[2] === ty)) this.todo.push([wall, tx, ty, Math.min(TILE, x1 - tx), Math.min(TILE / 2, y1 - ty)]);
    }
    return true;
  }
  // The whole picture costs the graphics card 63 ms (measured on an RX 580), which stopped every plane in the air for a moment:
  // after the first time only what has changed goes over, one small piece with each picture. True while pieces are left.
  send(renderer) {
    if (!this.sent) { this.sent = true; this.todo = []; this.wallTexture.needsUpdate = this.deskTexture.needsUpdate = true; return false; }
    const job = this.todo.shift();
    if (!job) return false;
    const [wall, x, y, w, h] = job, from = (wall ? this.wall : this.desk).canvas, to = wall ? this.wallTexture : this.deskTexture;
    this.tile.drawImage(from, x, y, w, h, 0, TILE / 2 - h, w, h);
    PIECE.min.set(0, 0); PIECE.max.set(w, h);
    to.generateMipmaps = !this.todo.some((q) => q[0] === wall); // the smaller versions once, after the last piece
    renderer.copyTextureToTexture(this.tileTexture, to, PIECE, AT.set(x, from.height - y - h));
    to.generateMipmaps = true;
    return this.todo.length > 0;
  }
  // view: { people: [{name, title, state, act, what, words, model, steps, nfiles, seat}], meta, feed: [text], t, rtl, now }
  update(view) {
    const { people, meta, feed, t, rtl, now } = view, k = this.k;
    const day = now.toLocaleDateString(view.lang, { weekday: "long", day: "numeric", month: "long" }), clock = now.toLocaleTimeString(view.lang, { hour: "2-digit", minute: "2-digit" });
    const todos = meta?.todos || [];
    let wall = false, desk = false;
    wall = this.part(this.wall, "team", JSON.stringify([people.map((p) => [p.name, p.title, p.state, p.words, p.model, p.steps, p.nfiles]), meta?.title, view.lang]), 0, 0, 2048, 800, k, (g, w, h) => this.team(g, w, h, people, meta, t, rtl)) || wall;
    wall = this.part(this.wall, "plan", JSON.stringify([todos, view.lang]), 0, 800, 1024, 640, k, (g, w, h) => this.plan(g, w, h, todos, meta, t, rtl)) || wall;
    wall = this.part(this.wall, "talk", JSON.stringify([feed.slice(0, 7), view.lang]), 1024, 800, 1024, 640, k, (g, w, h) => this.talk(g, w, h, feed, t, rtl)) || wall;
    wall = this.part(this.wall, "info", JSON.stringify([day, clock, people.filter((p) => p.state === "working").length, meta?.status, view.lang]), 0, 1440, 819, 512, k, (g, w, h) => this.info(g, w, h, day, clock, people, t)) || wall;
    wall = this.part(this.wall, "clock", clock, 1792, 1440, 256, 256, k, (g) => dial(g, now)) || wall;
    wall = this.part(this.wall, "logo", "1", 819, 1440, 973, 512, k, logo) || wall;
    for (let i = 0; i < 8; i += 1) {
      const p = people.find((q) => q.seat === i);
      desk = this.part(this.desk, `d${i}`, p ? JSON.stringify([p.state, p.act, p.what, p.words, p.title, p.steps, p.files]) : "", (i % 4) * 512, Math.floor(i / 4) * 307, 512, 307, k, (g, w, h) => monitor(g, w, h, p, rtl)) || desk;
    }
    return wall || desk;
  }
  frame(g, w, h, title, rtl, right = "") {
    const s = g.createLinearGradient(0, 0, w, h); s.addColorStop(0, "#141a2e"); s.addColorStop(1, "#0d111d"); g.fillStyle = s; g.fillRect(0, 0, w, h);
    g.direction = rtl ? "rtl" : "ltr"; g.textBaseline = "middle"; g.textAlign = rtl ? "right" : "left";
    text(g, title, rtl ? w - 48 : 48, 62, w * (right ? 0.62 : 0.9), 46, 700, "#eef2ff");
    if (right) { g.textAlign = rtl ? "left" : "right"; text(g, right, rtl ? 48 : w - 48, 62, w * 0.28, 38, 600, "#9fb0d9"); g.textAlign = rtl ? "right" : "left"; }
    g.fillStyle = "#26304d"; g.fillRect(48, 108, w - 96, 3);
  }
  team(g, w, h, people, meta, t, rtl) {
    const busy = people.filter((p) => p.state === "working").length;
    this.frame(g, w, h, meta?.title || t("office_tv_team"), rtl, people.length ? `${busy} / ${people.length}` : "");
    if (!people.length) { g.textAlign = "center"; text(g, t("office_tv_empty"), w / 2, h / 2 + 30, w * 0.8, 58, 600, "#8292ba"); return; }
    const cols = people.length > 4 ? 4 : Math.max(2, people.length), rows = Math.ceil(Math.min(people.length, 8) / cols), cw = (w - 96 - (cols - 1) * 24) / cols, ch = (h - 140 - rows * 24) / rows;
    people.slice(0, 8).forEach((p, i) => {
      const x0 = 48 + (rtl ? cols - 1 - (i % cols) : i % cols) * (cw + 24), y0 = 138 + Math.floor(i / cols) * (ch + 24), tone = TONE[p.state] || "#94a3b8", x = rtl ? x0 + cw - 30 : x0 + 30;
      g.fillStyle = "#1b2440"; round(g, x0, y0, cw, ch, 22); g.fillStyle = tone; round(g, rtl ? x0 + cw - 10 : x0, y0 + 20, 10, ch - 40, 5);
      text(g, p.name, x, y0 + 50, cw - 60, 42, 700, "#f4f6ff");
      text(g, p.title || "", x, y0 + 98, cw - 60, 30, 500, "#9fb0d9");
      text(g, p.words, x, y0 + ch - (ch > 260 ? 118 : 74), cw - 60, 33, 600, tone);
      if (ch > 260) text(g, p.model, x, y0 + ch - 62, cw - 60, 27, 500, "#7f8fb8"); else text(g, p.model, x, y0 + ch - 32, cw - 60, 24, 500, "#7f8fb8");
      const n = Math.min(24, p.steps || 0); // one mark per real step
      for (let q = 0; q < n && ch > 260; q += 1) { g.fillStyle = q === n - 1 && p.state === "working" ? tone : "#33416b"; const bw = (cw - 60) / 24; round(g, rtl ? x - (q + 1) * bw : x + q * bw, y0 + ch / 2 - 8, bw - 5, 18, 5); }
    });
  }
  plan(g, w, h, todos, meta, t, rtl) {
    const done = todos.filter((x) => x.s === "completed").length;
    this.frame(g, w, h, t("office_tv_plan"), rtl, todos.length ? `${meta?.todo_done ?? done} / ${meta?.todo_all ?? todos.length}` : "");
    if (!todos.length) { g.textAlign = "center"; text(g, t("office_tv_no_plan"), w / 2, h / 2 + 40, w * 0.8, 40, 500, "#8292ba"); return; }
    const from = Math.max(0, Math.min(todos.length - 8, todos.findIndex((x) => x.s !== "completed") - 2));
    todos.slice(from, from + 8).forEach((x, i) => {
      const y = 152 + i * 59, ok = x.s === "completed", now = x.s === "in_progress", bx = rtl ? w - 84 : 48;
      g.fillStyle = ok ? "#22c55e" : now ? "#f59e0b" : "#2b3659"; round(g, bx, y - 18, 36, 36, 10);
      if (ok) { g.strokeStyle = "#fff"; g.lineWidth = 5; g.beginPath(); g.moveTo(bx + 9, y); g.lineTo(bx + 16, y + 8); g.lineTo(bx + 28, y - 8); g.stroke(); }
      text(g, x.t, rtl ? w - 104 : 104, y, w - 152, 33, now ? 700 : 500, ok ? "#7f8fb8" : "#e8ecfb");
    });
  }
  talk(g, w, h, feed, t, rtl) {
    this.frame(g, w, h, t("office_tv_feed"), rtl);
    if (!feed.length) { g.textAlign = "center"; text(g, t("office_tv_no_feed"), w / 2, h / 2 + 40, w * 0.8, 40, 500, "#8292ba"); return; }
    feed.slice(0, 7).forEach((f, i) => { g.globalAlpha = 1 - i * 0.09; g.fillStyle = ["#7c9cff", "#4ade80", "#fbbf24", "#f0abfc"][i % 4]; g.beginPath(); g.arc(rtl ? w - 62 : 62, 158 + i * 67, 9, 0, 7); g.fill(); text(g, f, rtl ? w - 92 : 92, 158 + i * 67, w - 140, 34, i ? 500 : 700, "#e8ecfb"); g.globalAlpha = 1; });
  }
  info(g, w, h, day, clock, people, t) {
    const s = g.createLinearGradient(0, 0, w, h); s.addColorStop(0, "#1d3b6b"); s.addColorStop(1, "#5b3a86"); g.fillStyle = s; g.fillRect(0, 0, w, h);
    g.textAlign = "center"; g.textBaseline = "middle";
    text(g, clock, w / 2, 190, w * 0.9, 170, 700, "#ffffff"); text(g, day, w / 2, 320, w * 0.9, 48, 500, "#dbe4ff");
    text(g, t("office_tv_working", { n: people.filter((p) => p.state === "working").length }), w / 2, 416, w * 0.9, 40, 600, "#a7f3d0");
  }
  dispose() { this.wallTexture.dispose(); this.deskTexture.dispose(); this.tileTexture.dispose(); }
}

function round(g, x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, Math.max(1, w), Math.max(1, h), Math.min(r, w / 2, h / 2)); g.fill(); }
function text(g, s, x, y, max, size, weight, color) {
  g.font = `${weight} ${size}px ${FONT}`; g.fillStyle = color;
  let v = String(s || "");
  if (g.measureText(v).width > max) { let lo = 0, hi = v.length; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (g.measureText(`${v.slice(0, m)}…`).width <= max) lo = m; else hi = m - 1; } v = `${v.slice(0, lo)}…`; }
  g.fillText(v, x, y);
}

function monitor(g, w, h, p, rtl) {
  g.fillStyle = "#0a0d16"; g.fillRect(0, 0, w, h);
  if (!p || ["queued", "stopped", "skipped"].includes(p.state)) { g.fillStyle = "#151b2c"; round(g, w / 2 - 34, h / 2 - 34, 68, 68, 20); g.fillStyle = "#2a3454"; round(g, w / 2 - 14, h / 2 - 14, 28, 28, 8); return; }
  const tone = p.state === "working" ? ACT[p.act] || ACT.tool : TONE[p.state] || "#94a3b8";
  g.fillStyle = "#161d31"; g.fillRect(0, 0, w, 52); g.fillStyle = tone; g.fillRect(0, 50, w, 4);
  g.direction = rtl ? "rtl" : "ltr"; g.textAlign = rtl ? "right" : "left"; g.textBaseline = "middle";
  const x = rtl ? w - 20 : 20;
  text(g, p.title || p.name, x, 27, w - 40, 27, 700, "#eef2ff");
  text(g, p.words, x, 90, w - 40, 30, 700, tone);
  g.fillStyle = "#111728"; round(g, 16, 118, w - 32, h - 134, 12);
  const files = (p.files || []).slice(-4);
  if (files.length) files.forEach((f, i) => { g.fillStyle = tone; round(g, rtl ? w - 40 : 30, 136 + i * 40, 10, 24, 4); g.direction = "ltr"; text(g, String(f).split(/[\\/]/).pop(), rtl ? w - 54 : 54, 149 + i * 40, w - 90, 24, 500, "#cdd6f4"); });
  else { const n = Math.min(40, p.steps || 0); for (let i = 0; i < 40; i += 1) { g.fillStyle = i < n ? tone : "#1d2640"; g.globalAlpha = i < n ? 0.35 + 0.65 * ((i + 1) / n) : 1; round(g, 32 + (i % 10) * 45, 138 + Math.floor(i / 10) * 36, 37, 24, 6); } g.globalAlpha = 1; }
}

function dial(g, now) {
  g.fillStyle = "#fbfaf6"; g.fillRect(0, 0, 256, 256); g.translate(128, 128); g.lineCap = "round";
  for (let i = 0; i < 12; i += 1) { g.save(); g.rotate((i * Math.PI) / 6); g.fillStyle = "#2b2d36"; g.fillRect(-3, -112, i % 3 ? 5 : 8, i % 3 ? 14 : 24); g.restore(); }
  const hand = (turn, len, wide, c) => { g.save(); g.rotate(turn * Math.PI * 2); g.strokeStyle = c; g.lineWidth = wide; g.beginPath(); g.moveTo(0, 14); g.lineTo(0, -len); g.stroke(); g.restore(); };
  hand(((now.getHours() % 12) + now.getMinutes() / 60) / 12, 62, 11, "#2b2d36"); hand(now.getMinutes() / 60, 96, 7, "#2b2d36");
  g.fillStyle = "#db2777"; g.beginPath(); g.arc(0, 0, 9, 0, 7); g.fill();
}

function logo(g, w, h) {
  g.fillStyle = "#2a2440"; g.fillRect(0, 0, w, h);
  const s = g.createLinearGradient(w * 0.2, 0, w * 0.8, h); s.addColorStop(0, "#60a5fa"); s.addColorStop(0.5, "#a78bfa"); s.addColorStop(1, "#f472b6");
  g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = s; g.font = `800 176px ${FONT}`; g.fillText("AI IQ", w / 2, h * 0.38); g.font = `800 150px ${FONT}`; g.fillText("300", w / 2, h * 0.74);
}
