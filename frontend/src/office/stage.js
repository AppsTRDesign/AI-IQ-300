import { ACESFilmicToneMapping, AdditiveBlending, Color, DirectionalLight, HemisphereLight, MathUtils, Mesh, MeshBasicMaterial, MeshStandardMaterial, PCFShadowMap, PerspectiveCamera, PMREMGenerator, PointLight, Scene, ShaderMaterial, SRGBColorSpace, Vector3, WebGLRenderer } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { buildRoom, DOOR, ORDER, PLACES, REST, SEATS } from "./room";
import { Crowd, LOOKS, MAX, POSES } from "./people";
import { carpetTexture, Screens, skyTexture, woodTexture } from "./screens";

// Moves the people through the office and draws it. The state comes from outside (setState) and is never waited for: a
// name tag changes at once, the walk that belongs to it follows as a picture. Nothing moves = nothing is drawn.

const SPEED = 1.35, V = new Vector3(), ease = (x) => x * x * (3 - 2 * x);
const LEVEL = { high: { ratio: 2, size: 2048, fps: 60, work: 24 }, medium: { ratio: 1.25, size: 1024, fps: 60, work: 18 }, low: { ratio: 1, size: 1024, fps: 30, work: 8 } };
const SOFT = 30; // pictures a second while only people without work move
const TYPING = new Set(["write", "run", "doc", "tool"]);
const MEETING = [[-2.7, -4.43, Math.PI], [-0.3, -6.47, 0], [-1.5, -4.43, Math.PI], [-2.7, -6.47, 0], [-0.3, -4.43, Math.PI], [-1.5, -6.47, 0]]; // the chairs of the meeting room, see room.js
// What people without work do: something else every few seconds, each at a time of their own, and now and then one of them gets
// up and goes somewhere else - one at a time, so the office stays calm and the picture cheap
const BREAK = { sofa: ["sofa", "phone", "book", "stretch", "sofaTalk"], bar: ["coffee", "sip", "standTalk", "arms"], view: ["behind", "sip", "arms"], table: ["lean", "arms", "standTalk"], plant: ["water", "behind"], desk: ["rest", "restLook", "restStretch", "deskSip"] };
// Work is made of pieces too: a stretch of typing, a look at the screen, the mouse, a sip while thinking. [pose, seconds from, to]
const BEAT = {
  write: [["type", 7, 12], ["peer", 1.6, 2.6], ["type", 6, 10], ["mouse", 1.4, 2.4], ["type", 5, 9], ["scratch", 1.4, 2.2]],
  run: [["type", 2.5, 4], ["peer", 3, 5], ["mouse", 1.5, 3]], doc: [["type", 6, 10], ["read", 2, 4]], tool: [["mouse", 2.5, 4], ["type", 3, 5], ["peer", 2, 3]],
  read: [["read", 5, 8], ["mouse", 1.6, 3], ["jot", 2.5, 4], ["peer", 2, 3]], web: [["mouse", 4, 7], ["peer", 2, 4], ["type", 1.6, 3]], media: [["mouse", 4, 7], ["peer", 2.5, 4]],
  think: [["think", 5, 8], ["muse", 3, 5], ["jot", 3, 5], ["deskSip", 2.4, 3.4], ["scratch", 1.4, 2.2]], plan: [["jot", 4, 7], ["think", 3, 5], ["muse", 2.5, 4], ["type", 2, 4]],
  talk: [["call", 5, 8], ["talk", 3, 5]], lead: [["call", 4, 7], ["type", 3, 6], ["read", 3, 5], ["muse", 2, 3.5]], check: [["read", 4, 7], ["mouse", 2, 4], ["peer", 2, 3], ["jot", 2.5, 4]],
};
const LOUD = new Set(["talk", "call", "explain", "sofaTalk", "standTalk"]), BITS = ["#4d7dff", "#ffb21a", "#2fbf7f", "#f2647f", "#a07bff"];
const inMeeting = (b) => b.x > -4.5 && b.x < 2.4 && b.z > -7.6 && b.z < -3.2; // the meeting room
const MUG = new Set(["coffee", "sip", "deskSip"]), PROP = { phone: "phone", book: "book" }, TALKS = new Set(["sofaTalk", "standTalk"]);
// a meeting: the lead talks at the table, at the screen and at the whiteboard, see room.js
const PODIUM = [{ x: 0.95, z: -5.45, yaw: -Math.PI / 2, pose: "explain" }, { x: 0.62, z: -7.0, yaw: -0.92, pose: "point" }, { x: 1.2, z: -6.9, yaw: 2.59, pose: "sketch" }];
const HEAR = ["rest", "note", "rest", "note", "think"];
const kindOf = (s) => PLACES.find((p) => Math.abs(p.x - s.x) + Math.abs(p.z - s.z) < 0.1)?.kind;
// a paper plane shows what it carries: work, files, a result, a question, something to put right
const WORK = new Set(["assign", "order", "handoff", "report", "return", "fixed"]);
const PAPER = { assign: "#4d7dff", order: "#4d7dff", handoff: "#ffb21a", report: "#2fbf7f", fixed: "#2fbf7f", ask: "#ff8f2e", return: "#f2503f", message: "#b9c9ff" };
const turn = (a, b) => { let d = (b - a) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; };

export const canDraw = () => { try { const c = document.createElement("canvas"), g = c.getContext("webgl2"); g?.getExtension("WEBGL_lose_context")?.loseContext(); return Boolean(g); } catch { return false; } };

export class Stage {
  // on: { tags(list), pick(id), lost() }
  constructor(canvas, { dark, quality = "auto", still = false, on }) {
    Object.assign(this, { canvas, on, dark, still, auto: quality === "auto", level: quality === "auto" ? "high" : quality, actors: new Map(), flights: [], deals: [], slides: [], bits: [], seen: new Set(), floor: null, last: 0, dirty: true, slow: [], frames: 0, spent: 0 });
    const r = this.renderer = new WebGLRenderer({ canvas, antialias: this.level !== "low", powerPreference: "default", alpha: false });
    r.debug.checkShaderErrors = false; // asking for each error text waits for the driver
    r.outputColorSpace = SRGBColorSpace; r.toneMapping = ACESFilmicToneMapping; r.shadowMap.enabled = this.level !== "low"; r.shadowMap.type = PCFShadowMap; r.shadowMap.autoUpdate = false;
    this.scene = new Scene();
    this.camera = new PerspectiveCamera(26, 1, 5, 120);
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableDamping: true, dampingFactor: 0.09, minPolarAngle: 0.45, maxPolarAngle: 1.28, minAzimuthAngle: 0.02, maxAzimuthAngle: Math.PI / 2 - 0.02, minDistance: 9, maxDistance: 70, screenSpacePanning: false, zoomToCursor: true });
    this.controls.addEventListener("change", () => { this.moved = performance.now(); this.wake(); });
    this.controls.addEventListener("start", () => { this.follow = null; this.fly = null; this.touched = true; this.held = this.camera.position.clone(); });
    this.controls.addEventListener("end", () => { if (this.held?.distanceTo(this.camera.position) > 0.15) this.aside(true); this.held = null; });
    this.build();
    this.crowd = new Crowd(this.scene);
    this.setDark(dark);
    this.home(true);
    this.down = (e) => { this.press = [e.clientX, e.clientY]; };
    this.up = (e) => { if (this.press && Math.hypot(e.clientX - this.press[0], e.clientY - this.press[1]) < 6) this.on.pick?.(this.at(e.clientX, e.clientY)); this.press = null; };
    this.gone = (e) => { e.preventDefault(); this.on.lost?.(); };
    this.shown = () => {
      if (document.hidden) { this.hid = performance.now(); return; }
      if (performance.now() - (this.hid || 0) > 1500) { this.flights = []; this.deals = []; this.slides = []; for (const a of this.actors.values()) { a.jobs = []; if (a.steps[0]?.job) a.steps = []; this.free(a); } } // what was on its way meanwhile has arrived: not all at once now
      this.wake();
    };
    canvas.addEventListener("pointerdown", this.down); canvas.addEventListener("pointerup", this.up); canvas.addEventListener("webglcontextlost", this.gone);
    document.addEventListener("visibilitychange", this.shown);
    this.loop = this.loop.bind(this);
    this.cold = true; // the graphics card prepares its programs beside the page, which stood still for it before
    const go = () => { if (this.cold && !this.dead) { this.cold = false; on.ready?.(); this.wake(true); } };
    r.compileAsync(this.scene, this.camera).then(go, go); setTimeout(go, 5000);
  }

  build() {
    const { parts, grid } = buildRoom();
    this.grid = grid; this.static = [];
    const size = LEVEL[this.level].size;
    this.screens = new Screens(size); this.sky = skyTexture(); this.wood = woodTexture(); this.carpet = carpetTexture();
    const lit = (o) => new MeshStandardMaterial({ vertexColors: true, ...o });
    this.sunMat = new ShaderMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending, uniforms: { a: { value: 0.3 } }, vertexShader: "varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }", fragmentShader: "varying vec2 v; uniform float a; void main(){ vec2 e = smoothstep(0., .05, v) * smoothstep(0., .05, 1. - v); float bar = smoothstep(.02, .05, abs(fract(v.x * 4. + .5) - .5)); gl_FragColor = vec4(vec3(1., .86, .6) * a * e.x * e.y * bar, 1.); }" });
    const m = this.materials = {
      matte: lit({ roughness: 0.82, envMapIntensity: 0.5 }), metal: lit({ roughness: 0.34, metalness: 0.6, envMapIntensity: 0.9 }),
      wood: lit({ map: this.wood, roughness: 0.55, envMapIntensity: 0.5 }), carpet: lit({ map: this.carpet, roughness: 1, envMapIntensity: 0.4 }),
      glass: new MeshBasicMaterial({ color: "#cfe2ff", transparent: true, opacity: 0.13, depthWrite: false }), frost: new MeshBasicMaterial({ color: "#ffffff", transparent: true, opacity: 0.3, depthWrite: false }),
      sky: new MeshBasicMaterial({ map: this.sky.texture, toneMapped: false }), glow: new MeshBasicMaterial({ vertexColors: true, toneMapped: false }),
      wall: new MeshBasicMaterial({ map: this.screens.wallTexture, toneMapped: false }), desk: new MeshBasicMaterial({ map: this.screens.deskTexture, toneMapped: false }),
      sun: this.sunMat,
      shade: new ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: "attribute vec3 color; varying vec2 v; varying float s; void main(){ v = uv - .5; s = color.r; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }", fragmentShader: "varying vec2 v; varying float s; void main(){ vec2 d = smoothstep(.5, .16, abs(v)); gl_FragColor = vec4(.09, .06, .1, s * d.x * d.y); }" }),
    };
    m.shade.vertexColors = false;
    const order = { shade: 1, sun: 2, frost: 4, glass: 5 };
    for (const [name, geo] of Object.entries(parts)) {
      const mesh = new Mesh(geo, m[name] || m.matte);
      mesh.matrixAutoUpdate = false; mesh.renderOrder = order[name] || 0;
      mesh.castShadow = name === "matte" || name === "metal"; mesh.receiveShadow = mesh.castShadow || name === "wood" || name === "carpet";
      this.scene.add(mesh); this.static.push(mesh);
    }
    const pm = new PMREMGenerator(this.renderer);
    this.env = pm.fromScene(new RoomEnvironment(), 0.04); pm.dispose();
    this.scene.environment = this.env.texture;
    this.hemi = new HemisphereLight("#ffffff", "#b59a80", 1);
    this.sun = new DirectionalLight("#fff3df", 2);
    this.sun.position.set(9, 17, 12); this.sun.target.position.set(0, 0, -0.5);
    const s = this.sun.shadow; this.sun.castShadow = true; s.mapSize.set(2048, 2048); s.bias = -0.0006; s.normalBias = 0.035; s.radius = 4;
    Object.assign(s.camera, { left: -16, right: 16, top: 14, bottom: -14, near: 2, far: 45 });
    this.lamps = [[-9, 2.3, -4.6, 9], [-1.5, 2.2, -5.2, 10], [8, 2.2, 4.4, 9], [-2.6, 2.5, 1.9, 12]].map(([x, y, z, d]) => { const p = new PointLight("#ffc98a", 0, d, 1.6); p.position.set(x, y, z); this.scene.add(p); return p; });
    this.scene.add(this.hemi, this.sun, this.sun.target);
  }

  setDark(dark) {
    this.dark = dark; this.sky.paint(dark);
    this.scene.background = new Color(dark ? "#12141c" : "#e9ecf3");
    this.hemi.intensity = dark ? 0.36 : 1.15; this.hemi.color.set(dark ? "#8fa3dc" : "#ffffff"); this.hemi.groundColor.set(dark ? "#4a3a48" : "#c9b39a");
    this.sun.intensity = dark ? 0.5 : 2.1; this.sun.color.set(dark ? "#93a6e8" : "#fff1dc");
    this.scene.environmentIntensity = dark ? 0.2 : 0.6; this.renderer.toneMappingExposure = dark ? 1.02 : 0.98;
    this.lamps.forEach((l) => { l.intensity = dark ? 21 : 0; l.visible = dark && this.level !== "low"; });
    this.sunMat.uniforms.a.value = dark ? 0 : 0.2;
    this.renderer.shadowMap.needsUpdate = true;
    this.wake(true);
  }
  // auto | high | medium | low
  setQuality(q) {
    this.auto = q === "auto"; this.slow = [];
    const next = this.auto ? "high" : q;
    if (next !== this.level) this.to(next);
  }
  to(level) {
    this.level = level;
    this.renderer.shadowMap.enabled = level !== "low"; this.renderer.shadowMap.needsUpdate = true;
    Object.values(this.materials).forEach((m) => { m.needsUpdate = true; });
    const s = new Screens(LEVEL[level].size);
    this.screens.dispose(); this.screens = s; this.materials.wall.map = s.wallTexture; this.materials.desk.map = s.deskTexture; this.viewed = 0;
    this.resize(); this.setDark(this.dark);
  }
  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if (!w || !h) return;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, LEVEL[this.level].ratio)); this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
    const was = this.fitted || 0; // a side bar that opens or a phone that is turned: the office is put into the middle again
    if (!this.touched || (!this.follow && Math.abs(w / h - was) > was * 0.06)) this.home(true);
    this.wake(true);
  }

  /* ---- camera ---- */
  // the whole office in the middle of the picture; in a small one the rooms of a team at work, during a meeting its room
  home(now = false) {
    const { aspect } = this.camera, small = this.canvas.clientWidth < 620 || this.canvas.clientHeight < 330, tall = aspect < 0.85, room = this.meeting, desks = small && this.team && !room, corners = [];
    const add = (x0, x1, z0, z1, y0, y1) => { for (const x of [x0, x1]) for (const z of [z0, z1]) for (const y of [y0, y1]) corners.push(new Vector3(x, y, z)); };
    if (room) add(-4.6, 2.4, -7.4, -3.3, 0, 2.5); else if (desks) add(-11, 4.6, tall ? -3 : -7.2, 4, 0, 2);
    else { add(-12.2, 12.2, -8.2, 7.7, -0.3, 0); add(-12.2, 12.2, -8.2, -8.2, 0, 3.2); add(-12.2, -12.2, -8.2, 7.7, 0, 3.2); }
    const cam = this.camera.clone(), half = Math.tan(MathUtils.degToRad(cam.fov / 2));
    const fit = (polar, turned) => { // moved and drawn near until the corners touch the edges on all sides alike
      const dir = new Vector3().setFromSphericalCoords(1, polar, turned), target = new Vector3(0, 0.55, 0), right = new Vector3(Math.cos(turned), 0, -Math.sin(turned)), back = new Vector3(dir.x, 0, dir.z).normalize();
      let dist = 40;
      for (let i = 0; i < 14; i += 1) {
        cam.position.copy(target).addScaledVector(dir, dist); cam.lookAt(target); cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
        let l = 9, r = -9, d = 9, u = -9;
        for (const c of corners) { V.copy(c).project(cam); l = Math.min(l, V.x); r = Math.max(r, V.x); d = Math.min(d, V.y); u = Math.max(u, V.y); }
        target.addScaledVector(right, ((l + r) / 2) * dist * half * aspect).addScaledVector(back, -((d + u) / 2) * dist * half / Math.max(0.3, dir.y));
        dist = MathUtils.clamp(dist * Math.max((r - l) / 1.94, (u - d) / 1.88), 12, 69);
      }
      return { dir, target, dist };
    };
    // the usual look, or the angle that fills a picture of this shape clearly better
    let best = fit(0.93, 0.62);
    if (!room) for (const polar of [0.93, 0.82, 0.7]) for (const turned of [0.45, 0.78, 1.0, 1.2]) { const one = fit(polar, turned); if (one.dist < best.dist * 0.94) best = one; }
    const { dir, target, dist } = best;
    this.fitted = aspect; this.follow = null; this.touched = !now; this.aside(false);
    this.goTo(target, target.clone().addScaledVector(dir, dist), now);
    if (!now) this.touched = false;
  }
  goTo(target, position, now) {
    if (now || this.still) { this.controls.target.copy(target); this.camera.position.copy(position); this.fly = null; this.controls.update(); this.wake(); return; }
    this.fly = { t: 0, a: this.controls.target.clone(), b: target, c: this.camera.position.clone(), d: position }; this.wake();
  }
  aside(v) { if (v !== Boolean(this.away)) { this.away = v; this.on.away?.(v); } } // the user looks somewhere else than at the whole office
  focus(id) {
    const a = this.actors.get(id);
    if (!a) return;
    const target = new Vector3(a.x, 0.9, a.z), dir = this.camera.position.clone().sub(this.controls.target).normalize();
    this.touched = true; this.aside(true);
    this.goTo(target, target.clone().addScaledVector(dir, Math.min(16, this.camera.position.distanceTo(this.controls.target))));
    this.follow = id;
  }
  // the person under the finger: nearest to the line from feet to head on the screen
  at(cx, cy) {
    const b = this.canvas.getBoundingClientRect(), px = cx - b.left, py = cy - b.top;
    let best = null, far = 1e9;
    for (const a of this.actors.values()) {
      const [x1, y1] = this.spot(a.x, 0.1, a.z), [x2, y2] = this.spot(a.hx ?? a.x, a.top || 1.7, a.hz ?? a.z), len = (x2 - x1) ** 2 + (y2 - y1) ** 2 || 1;
      const t = MathUtils.clamp(((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / len, 0, 1), d = Math.hypot(px - x1 - t * (x2 - x1), py - y1 - t * (y2 - y1));
      if (d < far) { far = d; best = a.id; }
    }
    return far < Math.max(16, b.height * 0.025) ? best : null;
  }
  spot(x, y, z) { V.set(x, y, z).project(this.camera); return [((V.x + 1) / 2) * this.canvas.clientWidth, ((1 - V.y) / 2) * this.canvas.clientHeight, V.z < 1]; }

  /* ---- the task's state ---- */
  // floor: { id, people: [{id, lead, seat, look, state, act, waiting, free, model}], handoffs: [{id, kind, from, to}] }, view: what the screens show
  setState(floor, view) {
    const first = this.floor !== floor.id;
    if (first) { this.actors.clear(); this.flights = []; this.deals = []; this.slides = []; this.seen = new Set(floor.handoffs.map((h) => h.id)); this.floor = floor.id; if (this.follow) this.follow = null; }
    const here = new Set();
    for (const p of floor.people.slice(0, MAX - 1)) {
      here.add(p.id);
      let a = this.actors.get(p.id);
      const spot = p.free ? (a?.free && a.stroll) || this.openPlace(this.place(p), a) : this.place(p);
      if (!a) {
        a = { id: p.id, pose: Float32Array.from(POSES[spot.pose]), steps: [], jobs: [], phase: this.actors.size * 1.7, x: spot.x, z: spot.z, yaw: spot.yaw, seated: true };
        this.actors.set(p.id, a);
        const old = !first && !p.free && [...this.actors.values()].find((q) => q !== a && q.free && q.model === p.model); // a colleague who was resting gets up
        if (!first && !this.still && !p.free) { [a.x, a.z] = old ? [old.x, old.z] : DOOR; a.seated = false; a.steps = [{ wait: this.actors.size * 0.12 }, { home: true }]; }
      }
      if (a.leaving && !this.still) { a.leaving = false; a.seated = false; a.steps = [{ home: true }]; } // called back before the door: straight to the own place
      if (!this.still && a.state === "working" && p.state === "done" && !p.meet && !a.meet && a.seated && !document.hidden) this.cheer(a);
      a.next = null;
      if (a.spot && !this.still && Math.hypot(a.spot.x - spot.x, a.spot.z - spot.z) > 0.6) { // to the meeting table and back
        if (a.jobs.length || a.steps[0]?.job) a.next = spot; // what is in the hands is thrown first
        else { if (a.seated) a.steps = [{ home: true }]; else a.steps.forEach((s) => { s.on = false; }); a.seated = false; }
      }
      Object.assign(a, { spot: a.next ? a.spot : spot, meet: p.meet, state: p.state, act: p.act, waiting: p.waiting, free: p.free, lead: p.lead, model: p.model, look: LOOKS[p.look % LOOKS.length], ring: p.waiting === "approval" ? "#fbbf24" : p.picked ? "#7c8cff" : null, leaving: false });
      if (!p.free) { a.stroll = null; if (a.mug && a.seated) a.mug = null; }
    }
    for (const a of this.actors.values()) if (!here.has(a.id) && !a.leaving) {
      if (this.still || a.free) this.actors.delete(a.id); else { a.leaving = true; a.jobs = []; this.free(a); a.steps = [{ go: DOOR }, { end: true }]; a.seated = false; }
    }
    const team = floor.people.some((p) => !p.free && !p.lead);
    if (!floor.people.some((p) => p.meet)) { this.podium = this.word = null; this.met = false; }
    const meeting = floor.people.some((p) => p.meet && !p.lead); // the view goes along into the meeting room and back
    if (team !== this.team || meeting !== Boolean(this.meeting)) { this.team = team; this.meeting = meeting; if (!this.touched && !this.follow) this.home(first); }
    const news = floor.handoffs.filter((h) => !this.seen.has(h.id)), newest = Math.max(...news.map((h) => h.at || 0));
    this.told = floor.handoffs; const fresh = news.filter((h) => !h.at || newest - h.at < 12).slice(-10); // after a lost connection only the latest is played, the chat has the rest
    news.forEach((h) => this.seen.add(h.id));
    if (!this.still && !document.hidden && fresh.length) this.hand(fresh);
    this.view = view; this.due ||= performance.now();
    this.wake(true);
  }
  place(p) {
    if (p.meet) { const at = this.podium || PODIUM[0], [x, z, yaw] = p.lead ? [at.x, at.z, at.yaw] : MEETING[(p.chair ?? p.seat) % 6]; return { x, z, yaw, visit: [x, z], desk: [p.lead ? 0.1 : x, -5.45], pose: p.lead ? "stand" : "rest" }; }
    if (p.free) { const r = REST[p.seat % REST.length]; return { x: r.x, z: r.z, yaw: r.yaw, pose: r.pose }; }
    const s = SEATS[p.lead ? 0 : ORDER[p.seat]] || null;
    if (s) return { x: s.x, z: s.z, yaw: s.yaw, visit: s.visit, desk: s.desk, pose: "rest" };
    const i = (p.seat - ORDER.length) % 6, side = i % 2 ? -1 : 1, x = -2.7 + Math.floor(i / 2) * 1.2; // more than six members: the meeting table
    return { x, z: -5.45 + side * 1.02, yaw: side > 0 ? Math.PI : 0, visit: [x + 0.55, -5.45 + side * 1.75], desk: [x, -5.45 + side * 0.4], pose: "rest" };
  }
  // a place to rest that nobody has taken
  openPlace(want, me) {
    const taken = (s) => [...this.actors.values()].some((b) => b !== me && b.free && b.spot && Math.abs(b.spot.x - s.x) + Math.abs(b.spot.z - s.z) < 0.6);
    return taken(want) ? PLACES.find((s) => !taken(s)) || want : want;
  }
  // a meeting: one has the word, the others look there, write along, nod or think. A real word of somebody always comes first.
  sit(a, t) {
    const all = [...this.actors.values()].filter((b) => b.meet && !b.leaving), lead = all.find((b) => b.lead);
    if (a.speak > 0 && this.word?.who !== a) this.word = { who: a, until: t + a.speak };
    if (!this.word || t > this.word.until || !all.includes(this.word.who)) {
      const others = all.filter((b) => b !== this.word?.who && b.seated), who = lead && this.word?.who !== lead ? lead : others[Math.floor(Math.random() * others.length)] || a;
      this.word = { who, until: t + (!this.met ? 5 : who.lead ? 5.5 : 3) + Math.random() * 3 };
      if (who.lead && who.seated && !who.jobs.length) { // goes over to the board or the screen, and back to the table
        const now = this.podium || PODIUM[0], next = now === PODIUM[0] ? PODIUM[1 + Math.floor(Math.random() * 2)] : Math.random() < 0.45 ? PODIUM[0] : PODIUM.find((p) => p !== now && p !== PODIUM[0]);
        if (this.met && next !== now) { this.podium = next; who.spot = { ...who.spot, x: next.x, z: next.z, yaw: next.yaw, visit: [next.x, next.z] }; who.seated = false; who.idle = null; who.steps = [{ home: true }]; this.word.until += 2; }
        this.met = true; // the first words are said at the table
      }
    }
    if (a.steps.length) return;
    const { who } = this.word, mine = who === a, look = mine ? lead : who, face = (b) => (b && b !== a ? MathUtils.clamp(turn(a.spot.yaw, Math.atan2(b.x - a.x, b.z - a.z)), -0.95, 0.95) : 0);
    if (mine) { const pose = a.lead ? (this.podium || PODIUM[0]).pose : "talk"; if (a.idle?.pose !== pose) a.idle = { pose, at: t, word: true }; a.idle.look = a.lead ? 0 : face(look); return; }
    if (!a.idle || a.idle.word || t > a.idle.at) { const list = a.lead ? ["arms", "behind"] : HEAR.filter((p) => p !== a.idle?.pose); a.idle = { pose: list[Math.floor(Math.random() * list.length)], at: t + 4 + Math.random() * 6, nod: Math.random() < 0.6 }; }
    a.idle.look = a.idle.pose === "note" ? 0 : face(look);
  }
  live(a, t) {
    if (a.meet && !this.still && !a.leaving && !a.jobs.length && (a.seated || a.steps[0]?.home)) { if (a.seated && !a.steps.length) this.sit(a, t); else a.idle = null; return; }
    const calm = !this.still && !a.leaving && !a.steps.length && !a.jobs.length && a.seated && (a.free || (!a.meet && a.next === null && this.workPose(a) === "rest"));
    if (!calm) { a.idle = null; return; }
    if (!a.idle) { a.idle = { pose: this.workPose(a), at: t + 2 + Math.random() * 8 }; return; }
    if (t < a.idle.at || this.flights.length) return;
    const all = [...this.actors.values()], kind = a.free ? kindOf(a.spot) || "bar" : "desk";
    if (a.free && t - (this.strolled || 0) > 15 && Math.random() < 0.4 && !all.some((b) => b.steps.length)) {
      const open = PLACES.filter((s) => s !== a.stroll && Math.hypot(s.x - a.spot.x, s.z - a.spot.z) > 1.5 && this.openPlace(s, a) === s);
      if (open.length) { this.strolled = t; a.stroll = a.spot = open[Math.floor(Math.random() * open.length)]; a.seated = false; a.idle = null; a.steps = [{ home: true }]; return; }
    }
    const near = all.find((b) => b !== a && b.idle && b.free && Math.hypot(b.x - a.x, b.z - a.z) < 2.2);
    const list = BREAK[kind].filter((p) => p !== a.idle.pose && (near || !TALKS.has(p))), pose = list[Math.floor(Math.random() * list.length)], until = t + 7 + Math.random() * 13;
    a.idle = { pose, at: until };
    if (TALKS.has(pose)) { // both look at each other; the other one listens
      const look = (p, q) => MathUtils.clamp(turn(p.yaw, Math.atan2(q.x - p.x, q.z - p.z)), -0.95, 0.95);
      a.idle.look = look(a, near); near.idle = { pose: kindOf(near.spot) === "sofa" ? "sofa" : "coffee", at: until + 1 + Math.random() * 4, look: look(near, a) };
    }
  }
  hand(list) {
    const people = [...this.actors.values()], who = (id) => this.actors.get(id);
    for (const h of list) {
      if (h.kind === "say" || h.kind === "decide" || h.to === "user") { const a = who(h.from); if (a) a.speak = 5; continue; }
      if (h.kind === "meet" || h.kind === "made") continue;
      const lead = people.find((a) => a.lead), one = who(h.to);
      if ((h.kind === "assign" || h.kind === "order") && lead && h.from === lead.id && one && inMeeting(lead) && inMeeting(one)) { this.deals.push({ b: one, t: 0 }); continue; } // at the table the lead hands the work out as a file
      if ([who(h.from), one].some((a) => a?.meet)) { const a = who(h.from); if (a) a.speak = 5; continue; } // nothing flies through a meeting
      // A plane is work on its way: handed out, handed over, given back with a fault, put right. What members say, ask and answer is said from the desk;
      // with a plane for every word the lead and a member threw one at each other the moment a job began.
      if (h.from !== "user" && !WORK.has(h.kind)) { const a = who(h.from); if (a) a.speak = 5; continue; }
      if (h.from === "user") { if (one?.seated && one.spot?.desk && !one.free) one.gift = { t: 3.5, all: 3.5, at: one.spot.desk, tone: PAPER.message, small: true }; continue; } // the user is not in the room: a note lies on the desk, no plane comes out of nowhere
      const from = who(h.from);
      const back = h.kind === "fixed" && [...(this.told || [])].reverse().find((x) => x.kind === "return" && x.to === h.from); // put right: to whoever gave it back
      const to = h.kind === "fixed" ? [who(back?.from) || people.find((a) => a.lead)].filter((a) => a && a.id !== h.from) : h.to === "all" ? people.filter((a) => a.id !== h.from && !a.free) : [who(h.to)].filter(Boolean);
      if (!from || !to.length) continue;
      const small = !["assign", "handoff", "report"].includes(h.kind), job = { to: to.map((b) => b.id), tone: PAPER[h.kind] || PAPER.message, small, at: performance.now() };
      const same = from.jobs.find((j) => j.to.join() === job.to.join()); // two things for the same person that are still to be folded go in one plane
      if (same) { if (!small) Object.assign(same, { small, tone: job.tone }); } else from.jobs.push(job); // everything goes by paper plane: nobody has to leave the desk for it
    }
  }
  free(a) { a.hold = null; a.aim = undefined; }
  // where somebody catches: at the place that is theirs, not where the body happens to be while it stands up or turns
  goal(b) { const s = b.next || b.spot, y = POSES[s.pose][0] < 0.7 ? 1.22 : 1.5; return [s.x + Math.sin(s.yaw) * 0.36, y, s.z + Math.cos(s.yaw) * 0.36, Math.sin(s.yaw), Math.cos(s.yaw)]; }
  // seconds until somebody's hands are free: planes land one after the other, and not while the person throws one
  hands(b) { let t = b.steps[0]?.job ? b.steps.reduce((n, s) => n + (s.fold ?? s.wind ?? s.toss ?? 0), 0) + 0.1 : 0; for (const f of this.flights) if (f.to === b) t = Math.max(t, (1 - f.t) * f.time + 0.42); return t; }
  launch(from, job) {
    const at = from.hand ? [...from.hand] : [from.x, 1.4, from.z];
    job.to.forEach((id, i) => {
      const b = this.actors.get(id);
      if (!b || this.flights.length > 36) return;
      const goal = this.goal(b), far = Math.hypot(goal[0] - at[0], goal[2] - at[2]), late = i * 0.14, time = Math.max(0.5 + far * 0.085, this.hands(b) - late), lane = this.flights.filter((f) => f.to === b || Math.hypot(f.at[0] - at[0], f.at[2] - at[2]) < 1).length % 4;
      this.flights.push({ at, to: b, goal, t: -late / time, tone: job.tone, small: job.small, far, time, up: Math.min(2.5, 0.25 + far * 0.36) + lane * 0.42, side: (this.turns = -(this.turns || 1)) * (Math.min(1.7, far * 0.22) + lane * 0.12), roll: !job.small && far > 3.5 });
      if (!i) this.on.sound?.("throw", this.side(at), time);
    });
  }
  side([x, y, z]) { return (this.spot(x, y, z)[0] / (this.canvas.clientWidth || 1)) * 2 - 1; } // left or right in the picture, -1 to 1
  // where a plane is at k (0 the hand that threw it, 1 the hands that catch it)
  course(f, k) {
    const [ex, ey, ez, fx, fz] = f.goal, [ax, ay, az] = f.at, dx = ex - ax, dz = ez - az, d = Math.hypot(dx, dz) || 1, nx = -dz / d * f.side, nz = dx / d * f.side, up = f.up, q = 1 - k;
    const land = Math.min(2.7, Math.max(0.6, f.far * 0.4)), a = q * q * q, c1 = 3 * q * q * k, c2 = 3 * q * k * k, e = k * k * k; // it comes in over the desk, towards the face, however it was thrown
    return [a * ax + c1 * (ax + dx * 0.3 + nx) + c2 * (ex + fx * land + nx * 0.3) + e * ex, a * ay + c1 * (ay + up) + c2 * (ey + 0.3 + land * 0.4) + e * ey, a * az + c1 * (az + dz * 0.3 + nz) + c2 * (ez + fz * land + nz * 0.3) + e * ez];
  }
  // somebody has finished: arms up and a handful of confetti
  cheer(a) {
    a.cheer = 1.7; this.on.sound?.("tick", this.side([a.x, 1.4, a.z]));
    for (let i = 0; i < 26; i += 1) { const w = i * 2.4, v = 0.5 + ((i * 7) % 10) / 9; this.bits.push({ x: a.x, y: (a.top || 1.6) - 0.1, z: a.z, vx: Math.cos(w) * v, vy: 1.7 + ((i * 3) % 7) / 6, vz: Math.sin(w) * v, t: 0, tone: BITS[i % BITS.length] }); }
  }
  // files from the lead's hand over the table, one person after the other
  hands2(dt) {
    const d = this.deals[0], lead = [...this.actors.values()].find((a) => a.lead);
    if (d) {
      d.t += dt;
      if (!lead || this.actors.get(d.b.id) !== d.b) this.deals.shift();
      else {
        lead.aim = Math.atan2(d.b.x - lead.x, d.b.z - lead.z); lead.yaw += turn(lead.yaw, lead.aim) * Math.min(1, dt * 11);
        if (d.t > 0.34 && !d.gone) { d.gone = true; this.slides.push({ at: [...(lead.hand || [lead.x, 1.1, lead.z])], b: d.b, t: 0 }); this.on.sound?.("throw", this.side([lead.x, 1.2, lead.z]), 0.45); }
        if (d.t > 0.72) { this.deals.shift(); if (!this.deals.length) lead.aim = undefined; }
      }
    }
    for (const s of this.slides) { s.t += dt / 0.46; if (s.t > 0.45) s.b.reach = Math.max(s.b.reach || 0, 0.2); if (s.t >= 1) { this.on.sound?.("land", this.side([s.b.x, 1, s.b.z])); s.b.file = 1; if (!s.b.meet && s.b.seated && !s.b.steps.length) this.lay(s.b); } }
    this.slides = this.slides.filter((s) => s.t < 1);
  }
  dealt(a) { return this.deals.length > 0 && (a.lead || this.deals.some((d) => d.b === a)) || this.slides.some((s) => s.b === a); }
  lay(a) { a.file = 0; if (a.spot?.desk) a.gift = { t: 3.5, all: 3.5, at: a.spot.desk, tone: PAPER.assign, small: false }; }
  beat(a, t) {
    if (this.still || a.state !== "working" || a.waiting || a.meet || a.free || !a.seated || a.steps.length) { a.beat = null; return null; }
    const list = BEAT[a.act] || BEAT.tool, same = a.beat?.act === a.act;
    if (!same || t > a.beat.until) { const i = same ? (a.beat.i + 1) % list.length : 0, [pose, from, to] = list[i]; a.beat = { act: a.act, i, pose, until: t + from + Math.random() * (to - from) }; }
    return a.beat.pose;
  }

  /* ---- movement ---- */
  next(a) {
    // nothing is thrown to an empty chair: the members were still on their way in when the lead threw the parts at their desks (user, 2026-12-25)
    const here = (j) => performance.now() - j.at > 14000 || !j.to.some((id) => { const b = this.actors.get(id); return b && b !== a && !b.seated && !b.leaving; });
    const job = a.jobs.find(here), soon = this.flights.some((f) => f.to === a && (1 - f.t) * f.time < 1);
    if (!job || (soon || this.flights.length > 5) && performance.now() - job.at < 4000) return; // first catch what is coming, and never a swarm in the air
    a.jobs.splice(a.jobs.indexOf(job), 1);
    if (performance.now() - job.at > 14000) { this.launch(a, job); return; } // the work has gone on since: only the plane still goes over
    const q = a.jobs.length ? 0.7 : 1; // several in a row are thrown faster
    a.steps = [{ fold: 0.36 * q, all: 0.36 * q, job }, { wind: 0.2 * q, job }, { toss: 0.26, job }];
  }
  walkTo(a, x, z) { a.path = this.grid.find(a.x, a.z, x, z) || [[x, z]]; a.path.push([x, z]); let far = 0, at = [a.x, a.z]; for (const q of a.path) { far += Math.hypot(q[0] - at[0], q[1] - at[1]); at = q; } a.hurry = far > 6 ? 1.6 : 1; } // a long way is walked faster: a meeting should not wait for the last chair
  step(a, dt) {
    if (!a.steps.length && a.jobs.length) this.next(a);
    if (a.next && !a.steps.length && !a.jobs.length) { a.spot = a.next; a.next = null; a.seated = false; a.steps = [{ home: true }]; }
    const s = a.steps[0], fast = Math.max(a.jobs.length > 1 ? 1.7 : 1, a.hurry || 1) * SPEED;
    a.want = null; a.walking = false;
    if (this.dealt(a)) { a.want = a.lead ? "give" : a.seated ? null : "take"; return; } // nobody leaves before the file is in the hand
    if (!s) { if (!a.seated && !a.leaving) a.steps.push({ home: true }); return; }
    if (s.wait !== undefined) { s.wait -= dt; a.want = "stand"; if (s.wait <= 0) a.steps.shift(); return; }
    if (s.job) {
      const b = this.actors.get(s.job.to[0]), k = s.fold !== undefined ? "fold" : s.wind !== undefined ? "wind" : "toss";
      if (b && b !== a) { a.aim = Math.atan2(b.x - a.x, b.z - a.z); a.yaw += turn(a.yaw, a.aim) * Math.min(1, dt * 13); }
      if (!a.hold && !s.gone) a.hold = { k: 0, tone: s.job.tone, size: (s.job.small ? 1.05 : 1.4) };
      s[k] -= dt; a.want = k; a.quick = true;
      if (k === "fold") a.hold.k = Math.min(0.99, 1 - Math.max(0, s.fold) / s.all); else if (a.hold) a.hold.k = 1;
      if (k === "toss" && !s.gone && s.toss < 0.17) { s.gone = true; a.hold = null; this.launch(a, s.job); }
      if (s[k] <= 0) { a.steps.shift(); if (k === "toss") { a.aim = undefined; a.hold = null; } }
      return;
    }
    if (s.end) { this.actors.delete(a.id); return; }
    if (s.go || s.home) {
      const [tx, tz] = s.go || [a.spot.x, a.spot.z];
      if (!s.on) { this.walkTo(a, tx, tz); s.on = true; }
      const [px, pz] = a.path[0], dx = px - a.x, dz = pz - a.z, d = Math.hypot(dx, dz);
      let v = fast;
      for (const b of this.actors.values()) if (b !== a && b.walking2 && b.phase < a.phase) { // two in one spot: the later one lets the other pass
        const ex = b.x - a.x, ez = b.z - a.z, e = Math.hypot(ex, ez);
        if (e < 0.75 && ex * dx + ez * dz > 0) v *= 0.5;
      }
      const last = a.path.length === 1 && s.home;
      if (d <= v * dt + 0.02) { a.x = px; a.z = pz; a.path.shift(); if (!a.path.length) { a.steps.shift(); if (s.home) { a.seated = true; if (!a.meet && a.file) this.lay(a); } } }
      else { a.x += (dx / d) * v * dt; a.z += (dz / d) * v * dt; }
      if (a.seated) return;
      const want = last && d < 0.45 ? a.spot.yaw : Math.atan2(dx, dz);
      if (d > 0.05) a.yaw += turn(a.yaw, want) * Math.min(1, dt * 8);
      a.walking = true; a.walkV = v; a.want = "walk";
    }
  }
  poseOf(a, t) { return (a.cheer > 0 && a.seated && "cheer") || a.idle?.pose || this.beat(a, t) || this.workPose(a); }
  workPose(a) { // what the real state looks like at the own place
    if (a.free) return a.spot.pose;
    if (a.meet) return a.lead ? (a.speak > 0 ? "give" : "stand") : a.speak > 0 ? "talk" : "rest";
    if (a.waiting === "approval") return "raise";
    if (a.state === "error") return "worry";
    if (a.state === "working") { if (a.waiting) return "rest"; if (TYPING.has(a.act)) return "type"; return { read: "read", web: "mouse", media: "mouse", talk: "talk", lead: "talk", plan: "think", think: "think" }[a.act] || "type"; }
    return "rest";
  }
  move(dt, t) {
    let busy = this.deals.length + this.slides.length + this.bits.length > 0, work = false, soft = false;
    this.hands2(dt);
    this.bits = this.bits.filter((b) => { b.t += dt; b.vy -= dt * 4.2; b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt; return b.t < 1.6 && b.y > 0.05; });
    for (const a of [...this.actors.values()]) {
      this.live(a, t);
      this.step(a, dt);
      a.walking2 = a.walking;
      if (a.speak > 0) { a.speak -= dt; busy = true; }
      if (a.cheer > 0) { a.cheer -= dt; busy = true; }
      const own = this.poseOf(a, t), name = a.want || (a.reach > 0 ? (POSES[own][0] < 0.7 ? "catch" : "catchUp") : own), goal = POSES[name], k = this.still ? 1 : 1 - Math.exp(-dt * (a.quick || a.reach > 0 ? 17 : a.walking ? 11 : 6));
      a.quick = false; if (a.reach > 0) { a.reach -= dt; busy = true; }
      if (a.seated && a.aim === undefined) { const d = turn(a.yaw, a.spot.yaw); if (Math.abs(d) > 0.01) { a.yaw += d * Math.min(1, dt * 7); busy = true; } if (Math.abs(a.x - a.spot.x) + Math.abs(a.z - a.spot.z) > 0.01) { a.x += (a.spot.x - a.x) * k; a.z += (a.spot.z - a.z) * k; busy = true; } }
      let rest = 0;
      a.base ||= Float32Array.from(a.pose);
      for (let i = 0; i < goal.length; i += 1) { const d = goal[i] - a.base[i]; a.base[i] += d * k; rest += Math.abs(d); }
      const off = (a.free || (a.lead && a.meet && this.podium)) && !a.jobs.length && !this.flights.length; // somebody without work: half the pictures are enough
      if (a.steps.length || a.jobs.length) { if (off) soft = true; else busy = true; } else if (rest > (a.idle ? 0.09 : 0.02)) { if (a.idle) soft = true; else busy = true; }
      a.pose.set(a.base);
      const gaze = (a.idle?.look || 0) - (a.gaze || 0);
      if (Math.abs(gaze) > 0.01) { a.gaze = (a.gaze || 0) + gaze * k; soft = true; }
      if (a.gaze) a.pose[5] += a.gaze;
      if (a.free) { a.mug = MUG.has(name) || (a.walking && a.mug) ? "#e8735a" : null; a.prop = !a.walking && PROP[name]; } else { a.prop = null; a.mug = name === "deskSip" ? "#f3f1ec" : null; }
      a.carry = a.file && !(a.seated && a.meet) ? 1 : 0;
      if (this.still) continue;
      const p = a.pose, ph = t + a.phase;
      if (this.pace >= 1 && dt < 0.12) { a.wink ||= t + Math.random() * 4; if (t > a.wink + 0.13) a.wink = t + 1.8 + Math.random() * 4.4; a.blink = t > a.wink; a.open = (a.speak > 0 || LOUD.has(name)) && Math.sin(ph * 13) + Math.sin(ph * 7.3) > 0.3; } else a.blink = a.open = false;
      if (a.walking) {
        a.gait = (a.gait || 0) + dt * a.walkV * 4.6;
        const s = Math.sin(a.gait), c = Math.cos(a.gait);
        p[14] = s * 0.5; p[15] = Math.max(0, c) * 0.95 + 0.08; p[16] = -s * 0.5; p[17] = Math.max(0, -c) * 0.95 + 0.08; // legs
        p[0] -= 0.018 + Math.abs(s) * 0.022; p[2] = 0.05; p[3] = s * 0.07;
        p[6] = -s * 0.42; p[10] = s * 0.42; p[8] = 0.35 + Math.max(0, -s) * 0.3; p[12] = 0.35 + Math.max(0, s) * 0.3;
        if (a.carry) { p[6] = 0.3; p[7] = 0.14; p[8] = 1.72; p[9] = 0.95; p[20] = 0.2; }
      } else if (name === "type") {
        work = true; const on = Math.sin(ph * 0.9) > -0.82, l = Math.sin(ph * 19), r = Math.sin(ph * 16.3 + 2.1), enter = Math.max(0, Math.sin(ph * 0.63) - 0.965) * 28; // the hands run over the keys, now and then the return key gets a tap
        if (on) { p[21] += l * 0.3; p[23] += r * 0.3; p[8] += l * 0.055; p[12] += r * 0.055; p[9] += Math.sin(ph * 2.3) * 0.13; p[13] += Math.sin(ph * 1.9 + 1) * 0.13; p[6] += Math.sin(ph * 3.1) * 0.03; p[10] += Math.sin(ph * 2.7 + 1) * 0.03; p[2] += Math.sin(ph * 4.2) * 0.012; }
        p[12] += enter * 0.32; p[23] -= enter * 0.4; p[4] += Math.sin(ph * 0.8) * 0.06 + (Math.sin(ph * 0.47) > 0.55 ? 0.13 : 0); p[5] += Math.sin(ph * 0.37) * 0.2;
      } else if (name === "mouse") { work = true; p[13] += Math.sin(ph * 1.7) * 0.16; p[10] += Math.sin(ph * 1.1) * 0.06; p[23] += Math.max(0, Math.sin(ph * 2.9) - 0.9) * 3; p[4] += Math.sin(ph * 0.9) * 0.06; p[5] += Math.sin(ph * 0.6) * 0.14; }
      else if (name === "read") { work = true; p[5] += Math.sin(ph * 1.15) * 0.17; p[4] += Math.sin(ph * 0.4) * 0.05; }
      else if (name === "think") { work = true; p[4] += Math.sin(ph * 0.5) * 0.08; p[5] += Math.sin(ph * 0.33) * 0.2; p[2] += Math.sin(ph * 0.7) * 0.02; }
      else if (name === "talk") { work = true; p[8] += Math.sin(ph * 2.3) * 0.22; p[12] += Math.sin(ph * 2.9 + 1) * 0.25; p[4] += Math.sin(ph * 2.1) * 0.05; p[5] += Math.sin(ph * 0.7) * 0.25; }
      else if (name === "peer") { work = true; p[5] += Math.sin(ph * 1.6) * 0.2; p[4] += Math.sin(ph * 0.9) * 0.05; p[13] += Math.sin(ph * 1.3) * 0.12; }
      else if (name === "muse") { work = true; p[5] += Math.sin(ph * 0.5) * 0.22; p[4] += Math.sin(ph * 0.37) * 0.06; p[2] += Math.sin(ph * 0.8) * 0.02; }
      else if (name === "scratch") { work = true; p[12] += Math.sin(ph * 15) * 0.09; p[23] += Math.sin(ph * 15) * 0.2; }
      else if (name === "call") { work = true; p[8] += Math.sin(ph * 2.1) * 0.24; p[7] += Math.sin(ph * 1.3) * 0.1; p[12] += Math.sin(ph * 2.7 + 1) * 0.28; p[11] += Math.sin(ph * 1.7) * 0.12; p[4] += Math.sin(ph * 2.2) * 0.05; p[5] += Math.sin(ph * 0.6) * 0.25; }
      else if (name === "cheer") { p[6] += Math.sin(ph * 11) * 0.16; p[10] += Math.sin(ph * 11 + 0.6) * 0.16; p[2] += Math.sin(ph * 11) * 0.03; p[5] += Math.sin(ph * 5) * 0.12; }
      else if (name === "deskSip") work = true;
      else if (name === "note" || name === "jot") { work = true; const on = Math.sin(ph * 0.8) > -0.4; if (on) { p[13] += Math.sin(ph * 9) * 0.07; p[12] += Math.sin(ph * 6.3) * 0.035; } p[4] += on ? 0 : -0.16; }
      else if (name === "explain") { work = true; p[8] += Math.sin(ph * 2.1) * 0.28; p[6] += Math.sin(ph * 1.3) * 0.12; p[12] += Math.sin(ph * 2.7 + 1) * 0.3; p[10] += Math.sin(ph * 1.6 + 2) * 0.14; p[4] += Math.sin(ph * 2.1) * 0.05; p[5] += Math.sin(ph * 0.6) * 0.45; p[3] += Math.sin(ph * 0.6) * 0.1; }
      else if (name === "sketch") { work = true; p[10] += Math.sin(ph * 1.1) * 0.16; p[11] += Math.sin(ph * 2.6) * 0.14; p[12] += Math.sin(ph * 3.4) * 0.09; p[5] += Math.max(0, Math.sin(ph * 0.45) - 0.55) * 2; }
      else if (name === "point") { work = true; p[11] += Math.sin(ph * 1.2) * 0.12; p[10] += Math.sin(ph * 0.9) * 0.14; p[8] += Math.sin(ph * 1.9) * 0.2; p[5] += Math.sin(ph * 0.7) * 0.5; }
      else if (a.meet && a.idle?.nod) { work = true; p[4] += Math.max(0, Math.sin(ph * 0.9) - 0.4) * Math.sin(ph * 6.5) * 0.2; }
      else if (name === "raise") { work = true; p[11] += Math.sin(ph * 4.2) * 0.13; }
      else p[2] += Math.sin(ph * 0.9) * 0.008;
    }
    for (const f of this.flights) {
      f.t += dt / f.time; busy = true;
      const g = this.goal(f.to), k = 1 - Math.exp(-dt * 7); f.goal = f.goal.map((x, i) => x + (g[i] - x) * k); // the place has changed meanwhile: a soft turn, never a leap
      if (f.t > 0 && f.t < 1 && (1 - f.t) * f.time < 0.34 && !f.to.steps.length) f.to.reach = Math.max(f.to.reach || 0, 0.16); // the hands go up for it
    }
    this.pops = (this.pops || []).filter((x) => (x.t += dt / 0.45) < 1);
    this.flights = this.flights.filter((f) => { if (f.t < 1) return true; const [x, y, z] = this.course(f, 1); this.pops.push({ x, y, z, t: 0, tone: f.tone }); this.on.sound?.("land", this.side([x, y, z])); f.to.reach = Math.max(f.to.reach || 0, 0.22); if (f.to.spot?.desk) f.to.gift = { t: f.small ? 2.2 : 3.5, all: f.small ? 2.2 : 3.5, at: f.to.spot.desk, tone: f.tone, small: f.small }; return false; });
    for (const a of this.actors.values()) if (a.gift && (a.gift.t -= dt) <= 0) { a.gift = null; busy = true; }
    return busy ? 2 : soft ? 1.5 : work ? 1 : 0;
  }

  /* ---- drawing ---- */
  wake(redraw) { if (redraw) this.dirty = true; if (this.dead || this.cold || this.raf) return; clearTimeout(this.timer); this.timer = 0; this.raf = requestAnimationFrame((n) => this.loop(n)); }
  loop(now) {
    this.raf = 0;
    if (this.dead || document.hidden || !this.canvas.clientWidth) return; // a hidden page draws nothing; it wakes up when it is shown
    const { fps, work } = LEVEL[this.level], gap = now - this.last;
    const need = this.pace === 2 || this.fly || now - (this.moved || 0) < 400 ? 1000 / fps : this.pace === 1.5 ? 1000 / SOFT : this.pace === 1 ? 1000 / work : 1000;
    // a 76 Hz screen shows every picture, a 144 Hz one every second
    if (!this.dirty && gap < need * 0.75) { this.again(need - gap); return; }
    this.last = now; this.dirty = false;
    const dt = Math.min(0.1, gap / 1000), start = performance.now();
    this.pace = this.move(dt, now / 1000);
    if (this.fly) {
      const f = this.fly; f.t = Math.min(1, f.t + dt / 0.75); const k = ease(f.t);
      this.controls.target.lerpVectors(f.a, f.b, k); this.camera.position.lerpVectors(f.c, f.d, k);
      if (f.t >= 1) this.fly = null;
    } else if (this.follow) {
      const a = this.actors.get(this.follow);
      if (a?.walking) { V.set(a.x, 0.9, a.z).sub(this.controls.target).multiplyScalar(Math.min(1, dt * 4)); this.controls.target.add(V); this.camera.position.add(V); }
    }
    const c = this.controls.target; // never lose the office out of sight
    c.set(MathUtils.clamp(c.x, -12, 12), MathUtils.clamp(c.y, 0, 2), MathUtils.clamp(c.z, -8, 7.5));
    this.controls.update();
    // the screens are painted between two flights: a new picture for the graphics card costs a moment
    if (this.view && now - (this.viewed || 0) > 700 && (this.pace !== 2 || !this.viewed || now - Math.max(this.viewed, this.due || now) > 3000)) { this.due = 0; this.screens.update({ ...this.view, now: new Date() }); this.viewed = now; }
    const more = this.screens.send(this.renderer);
    this.crowd.begin();
    for (const a of this.actors.values()) {
      this.crowd.draw(a);
      if (a.gift?.at) { // unfolded on the desk: a note is a sheet, work is a folder
        const g = a.gift, pop = Math.min(1, (g.all - g.t) / 0.25, g.t / 0.25);
        if (g.small) this.crowd.sheet(g.at[0], 0.762, g.at[1], a.spot.yaw + 0.3, 0.2 + 0.8 * pop, g.tone); else this.crowd.paper(g.at[0], 0.765, g.at[1], a.spot.yaw + 0.3, 0, 0.2 + 0.8 * pop);
      }
    }
    for (const a of this.actors.values()) if (a.file && a.seated && a.meet) this.crowd.paper(a.spot.x + Math.sin(a.spot.yaw) * 0.6, 0.77, a.spot.z + Math.cos(a.spot.yaw) * 0.6, a.spot.yaw + 0.2, 0, 1);
    for (const s of this.slides) { const k = ease(Math.min(1, s.t)), x = s.b.x + Math.sin(s.b.yaw) * 0.42, z = s.b.z + Math.cos(s.b.yaw) * 0.42, [ax, ay, az] = s.at; this.crowd.paper(ax + (x - ax) * k, ay + (0.98 - ay) * k + Math.sin(k * Math.PI) * 0.22, az + (z - az) * k, k * 1.4 + s.b.yaw, Math.sin(k * Math.PI) * 0.3, 1); }
    const near = MathUtils.clamp(this.camera.position.distanceTo(this.controls.target) / 15, 1, 2.3); // from far away a plane is drawn larger, or nobody would see it
    for (const b of this.bits) this.crowd.dot(b.x, b.y, b.z, 0.026 * near * Math.min(1, (1.6 - b.t) * 2.2), b.tone);
    for (const f of this.flights) if (f.t > 0) {
      const go = (t) => 1 - (1 - t) ** 1.3, k = go(f.t), p = this.course(f, k), n = this.course(f, Math.min(1, k + 0.02)), o = this.course(f, Math.max(0, k - 0.02));
      const dx = n[0] - o[0], dy = n[1] - o[1], dz = n[2] - o[2], spin = f.roll ? ease(MathUtils.clamp((f.t - 0.3) / 0.38, 0, 1)) * Math.PI * 2 : 0;
      const size = (f.small ? 1.15 : 1.5) * near;
      this.crowd.plane(...p, Math.atan2(dx, dz), Math.atan2(dy, Math.hypot(dx, dz)), Math.sign(f.side) * (Math.sin(f.t * Math.PI) * 0.6 + spin) + Math.sin(f.t * f.time * 15) * 0.09, size, f.tone);
      this.crowd.shade(p[0], p[2], 0.42 * size);
      for (let i = 1; i <= 9; i += 1) { const t = f.t - i * 0.026; if (t > 0) this.crowd.dot(...this.course(f, go(t)), 0.034 * size * (1 - i / 10), f.tone); }
    }
    for (const x of this.pops || []) for (let i = 0; i < 8; i += 1) { const a = i * 0.785, r = (0.1 + x.t * 0.42) * near; this.crowd.dot(x.x + Math.cos(a) * r, x.y + Math.sin(a * 2 + 1) * 0.1 + x.t * 0.12, x.z + Math.sin(a) * r, 0.034 * near * (1 - x.t), x.tone); }
    this.crowd.end();
    this.renderer.render(this.scene, this.camera);
    this.tags();
    this.frames += 1; this.spent += performance.now() - start;
    if (this.auto && this.pace === 2 && gap < 400 && document.hasFocus()) // a window behind others is slowed down by the browser itself
      this.watch(gap);
    if (this.lower && this.pace !== 2 && !this.fly) { this.lower = false; this.to(this.level === "high" ? "medium" : "low"); } // a new quality is built when nobody moves
    this.again(this.pace === 2 || this.fly ? 0 : this.pace === 1.5 ? 1000 / SOFT : this.pace === 1 || more ? 1000 / work : 1000);
    if (more) this.dirty = true;
  }
  again(ms) {
    if (this.raf || this.dead) return;
    clearTimeout(this.timer); this.timer = 0;
    if (ms > 24) this.timer = setTimeout(() => { this.timer = 0; this.wake(); }, ms - 8); else this.raf = requestAnimationFrame((n) => this.loop(n));
  }
  // slow pictures while people walk: one step down, and it stays there
  watch(gap) {
    this.slow.push(gap);
    if (this.slow.length < 50) return;
    const mid = [...this.slow].sort((a, b) => a - b)[25];
    this.slow = [];
    if (mid > 40 && this.level !== "low") this.lower = true;
  }
  tags() {
    const list = [];
    for (const a of this.actors.values()) { const [x, y, front] = this.spot(a.hx ?? a.x, (a.top || 1.7) + (a.waiting === "approval" && a.seated ? 0.62 : 0.16), a.hz ?? a.z); list.push([a.id, x, y, front, a.leaving, a.free || !a.seated]); }
    this.on.tags?.(list);
    // whoever is on the way to the desk, from the meeting or from the door: what the work says waits for the chair
    const way = [...this.actors.values()].filter((a) => !a.seated && !a.free && !a.meet && !a.leaving).map((a) => a.id).join(" ");
    if (way !== this.told2) { this.told2 = way; this.on.way?.(way); }
  }
  stats() { const i = this.renderer.info; return { calls: i.render.calls, triangles: i.render.triangles, frames: this.frames, spent: this.spent, level: this.level, pace: this.pace, textures: i.memory.textures, geometries: i.memory.geometries, ratio: this.renderer.getPixelRatio() }; }
  dispose() {
    this.dead = true; cancelAnimationFrame(this.raf); clearTimeout(this.timer);
    this.canvas.removeEventListener("pointerdown", this.down); this.canvas.removeEventListener("pointerup", this.up); this.canvas.removeEventListener("webglcontextlost", this.gone);
    document.removeEventListener("visibilitychange", this.shown);
    this.controls.dispose(); this.crowd.dispose(); this.screens.dispose();
    this.static.forEach((m) => m.geometry.dispose()); Object.values(this.materials).forEach((m) => m.dispose());
    [this.sky.texture, this.wood, this.carpet, this.env].forEach((x) => x.dispose());
    this.renderer.dispose();
  }
}
