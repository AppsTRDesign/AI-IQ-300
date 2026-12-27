import { BoxGeometry, BufferAttribute, BufferGeometry, Color, CylinderGeometry, DynamicDrawUsage, InstancedMesh, Matrix4, MeshBasicMaterial, MeshStandardMaterial, PlaneGeometry, ShaderMaterial, SphereGeometry, TorusGeometry } from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { SHOULDER, headOf, join, limbs, paint, shade, torsoOf } from "./body";

// The people of the office. All of them together are drawn with one call per body part, however many there are; their
// joints are moved here, on the processor, from a short list of angles (a pose).

export const MAX = 26;
const skin = ["#f0c6a4", "#e2ae88", "#c98d63", "#a56c47", "#7d4e33", "#f5d3b8"];
// Who sits on which chair: 0 is the lead. form: the build; wear: what they have on (see body.js); hair: which cut; trim: collar, laces, the shirt below
export const LOOKS = [
  { form: "m", wear: "suit", tie: "#a93d4d", skin: skin[1], hair: 5, hairColor: "#8b898d", eye: "#5d7288", top: "#34384f", pants: "#2b2e40", shoe: "#26232a", glasses: true, size: 1.03 },
  { form: "f", wear: "cardigan", skin: skin[0], hair: 1, hairColor: "#9a4a26", eye: "#4f7d5a", lips: "#cf5f56", top: "#e2725b", trim: "#fff1e4", pants: "#33405f", shoe: "#f2f0ec", ring: true, size: 0.97 },
  { form: "m", wear: "hoodie", skin: skin[2], hair: 0, hairColor: "#2a2120", eye: "#5a3a26", top: "#4470c9", trim: "#f2f5fb", pants: "#3a3d49", shoe: "#e9e6e1", headset: true, size: 1.02 },
  { form: "m", wear: "polo", bare: true, skin: skin[1], hair: 3, hairColor: "#3d291f", eye: "#6b4a2c", top: "#3f9b87", trim: "#e9f7f2", pants: "#514a45", shoe: "#3a3a44", size: 1 },
  { form: "f", wear: "sweater", print: "#c9b4f4", skin: skin[5], hair: 4, hairColor: "#33262c", eye: "#54688c", lips: "#c4546a", top: "#8a63d2", pants: "#2c2f3f", shoe: "#d9574c", glasses: true, size: 0.96 },
  { form: "m", wear: "tee", bare: true, print: "#fff3d6", skin: skin[3], hair: 6, hairColor: "#1f1816", eye: "#3d271b", top: "#e0a43c", pants: "#2f3a4d", shoe: "#f2f0ec", beard: true, size: 1.04 },
  { form: "f", wear: "shirt", skin: skin[0], hair: 2, hairColor: "#c99b55", eye: "#4f7fa3", lips: "#c9655c", top: "#5d86ad", trim: "#f6f8fb", pants: "#6b5a4c", shoe: "#4a4341", ring: true, size: 0.97 },
  { form: "f", wear: "sweater", print: "#f4b9c8", skin: skin[4], hair: 3, hairColor: "#1f1719", eye: "#38211a", lips: "#a8434a", top: "#c8506f", pants: "#2f3240", shoe: "#e9e6e1", ring: true, size: 0.98 },
  { form: "f", wear: "cardigan", skin: skin[2], hair: 1, hairColor: "#33241f", eye: "#5a3a26", lips: "#b8524c", top: "#5f8f4f", trim: "#f6f3e6", pants: "#3d3b46", shoe: "#3a3a44", glasses: true, size: 0.97 },
  { form: "m", wear: "shirt", skin: skin[5], hair: 6, hairColor: "#b0602f", eye: "#4f7d7a", top: "#5a6b86", trim: "#eef1f6", pants: "#8a7a62", shoe: "#6a4a36", beard: true, size: 1.01 },
  { form: "f", wear: "tee", bare: true, print: "#fff2f8", skin: skin[1], hair: 4, hairColor: "#5f3c29", eye: "#5b7548", lips: "#c95a63", top: "#d98cae", pants: "#38405a", shoe: "#f2f0ec", size: 0.96 },
  { form: "f", wear: "hoodie", skin: skin[3], hair: 2, hairColor: "#2a1f1d", eye: "#3d271b", lips: "#a94c48", top: "#2f8fa3", trim: "#eafaff", pants: "#2a2d39", shoe: "#d9d5cd", headset: true, size: 0.98 },
  { form: "m", wear: "suit", tie: "#3f63b5", skin: skin[0], hair: 0, hairColor: "#4a362b", eye: "#4d6f8f", top: "#7b7f8c", pants: "#2f3a4d", shoe: "#3a3a44", size: 1.02 },
];
LOOKS.forEach((L, i) => { L.id = i; L.trim ||= shade(L.top, 0.8); L.brow = shade(L.hairColor, 0.72); L.sole = L.wear === "suit" ? shade(L.shoe, 0.7) : "#f4f2ee"; });

/* ---- poses: angles in radians. f forward, o outward, e elbow, t turned inward; h height of the hips, z how far in front of the spot;
   legs: h hip, k knee, s spread; hands: r the palm turned down, w the wrist bent towards the palm ---- */
const KEYS = ["h", "z", "lean", "twist", "hp", "hy", "lf", "lo", "le", "lt", "rf", "ro", "re", "rt", "lh", "lk", "rh", "rk", "ls", "rs", "lr", "lw", "rr", "rw"];
const pose = (o) => Float32Array.from(KEYS, (k) => o[k] || 0);
const SIT = { h: 0.545, z: 0.17, lean: 0.05, lh: 1.5, lk: 1.42, rh: 1.5, rk: 1.42, ls: 0.1, rs: 0.1 };
const STAND = { h: 0.915, lo: 0.09, ro: 0.09, lf: 0.02, rf: 0.02, le: 0.16, re: 0.16, ls: 0.03, rs: 0.03 };
export const POSES = {
  type: pose({ ...SIT, lean: 0.09, hp: 0.1, lf: 0.78, le: 0.76, lo: 0.1, lt: 0.32, rf: 0.78, re: 0.76, ro: 0.1, rt: 0.32, lr: 1.4, lw: 0.12, rr: 1.4, rw: 0.12 }),
  mouse: pose({ ...SIT, lean: 0.1, hp: 0.06, lf: 0.72, le: 0.8, lo: 0.1, lt: 0.35, rf: 0.8, re: 0.62, ro: 0.2, rt: -0.05, lr: 1.35, lw: 0.1, rr: 1.35, rw: 0.1 }),
  read: pose({ ...SIT, lean: 0.17, hp: 0.16, lf: 0.6, le: 1.05, lo: 0.12, lt: 0.7, rf: 0.62, re: 1.0, ro: 0.12, rt: 0.6, lr: 1.2, rr: 1.2 }),
  think: pose({ ...SIT, lean: 0.12, hp: -0.06, hy: 0.22, lf: 0.55, le: 1.1, lo: 0.1, lt: 0.85, rf: 0.85, re: 2.15, ro: 0.05, rt: 0.35, lr: 1.2, rr: 0.4, rw: 0.5 }),
  talk: pose({ ...SIT, lean: 0.02, hy: -0.2, lf: 0.6, le: 1.2, lo: 0.25, lt: 0.1, rf: 0.7, re: 1.35, ro: 0.3, rt: 0, lr: -0.5, rr: -0.5 }),
  rest: pose({ ...SIT, z: 0.1, lean: -0.16, hp: 0.06, lf: 0.3, le: 0.85, lo: 0.16, lt: 0.45, rf: 0.3, re: 0.85, ro: 0.16, rt: 0.45, lh: 1.42, lk: 1.2, rh: 1.42, rk: 1.05, lr: 1.1, rr: 1.1, lw: 0.2, rw: 0.2 }),
  raise: pose({ ...SIT, lean: -0.02, hp: -0.12, hy: 0.25, lf: 0.5, le: 1.0, lo: 0.12, lt: 0.6, rf: 2.95, re: 0.22, ro: 0.12 }),
  worry: pose({ ...SIT, lean: 0.3, hp: 0.3, lf: 0.95, le: 2.05, lo: 0.05, lt: 0.35, rf: 0.95, re: 2.05, ro: 0.05, rt: 0.35, lr: 0.3, rr: 0.3 }),
  sofa: pose({ h: 0.5, z: 0.12, lean: -0.2, hp: 0.12, lf: 0.35, le: 0.8, lo: 0.2, lt: 0.4, rf: 0.55, re: 1.35, ro: 0.15, rt: 0.35, lh: 1.52, lk: 1.3, rh: 1.62, rk: 1.15, ls: 0.12, rs: 0.1, lr: 1.1, rr: -0.3 }),
  coffee: pose({ ...STAND, rf: 0.55, re: 1.75, rt: 0.25, lf: 0.1, le: 0.5, hp: 0.04 }),
  stand: pose(STAND),
  // time off, sitting
  phone: pose({ h: 0.5, z: 0.12, lean: -0.13, hp: 0.38, lf: 0.6, le: 1.42, lo: 0.1, lt: 0.62, rf: 0.6, re: 1.42, ro: 0.1, rt: 0.62, lh: 1.52, lk: 1.3, rh: 1.74, rk: 0.95, ls: 0.12, rs: 0, lr: -0.7, rr: -0.7, lw: 0.2, rw: 0.2 }),
  book: pose({ h: 0.5, z: 0.12, lean: -0.16, hp: 0.32, lf: 0.72, le: 1.18, lo: 0.12, lt: 0.5, rf: 0.72, re: 1.18, ro: 0.12, rt: 0.5, lh: 1.6, lk: 1.2, rh: 1.6, rk: 1.2, ls: 0.06, rs: 0.06, lr: -0.6, rr: -0.6 }),
  stretch: pose({ h: 0.5, z: 0.12, lean: -0.3, hp: -0.16, lf: 2.55, le: 2.0, lo: 0.42, lt: 0.15, rf: 2.55, re: 2.0, ro: 0.42, rt: 0.15, lh: 1.38, lk: 0.75, rh: 1.38, rk: 0.85, ls: 0.08, rs: 0.12 }),
  sofaTalk: pose({ h: 0.5, z: 0.12, lean: -0.08, hp: 0.02, lf: 0.45, le: 1.2, lo: 0.24, lt: 0.2, rf: 0.72, re: 1.4, ro: 0.3, rt: 0.05, lh: 1.52, lk: 1.3, rh: 1.62, rk: 1.15, ls: 0.12, rs: 0.1, lr: 1, rr: -0.5 }),
  // standing
  sip: pose({ ...STAND, lean: -0.04, hp: -0.1, rf: 1.02, re: 2.12, rt: 0.34, lf: 0.1, le: 0.5 }),
  behind: pose({ ...STAND, lean: -0.03, hp: -0.06, lf: -0.42, le: 0.95, lo: 0.16, lt: 0.95, rf: -0.42, re: 0.95, ro: 0.16, rt: 0.95 }),
  arms: pose({ ...STAND, lean: -0.05, lf: 0.52, le: 1.72, lo: 0.1, lt: 1.12, rf: 0.6, re: 1.62, ro: 0.1, rt: 1.15 }),
  standTalk: pose({ ...STAND, lean: 0.02, lf: 0.12, le: 0.45, rf: 0.68, re: 1.35, ro: 0.26, rt: 0, rr: -0.5 }),
  lean: pose({ ...STAND, lean: 0.36, hp: 0.12, lf: 0.98, le: 0.18, lo: 0.2, rf: 0.98, re: 0.18, ro: 0.2, lh: 0.1, rh: -0.05, rk: 0.05, lr: 1.5, rr: 1.5 }),
  water: pose({ ...STAND, lean: 0.16, hp: 0.3, lf: 0.15, le: 0.4, rf: 0.92, re: 0.5, ro: 0.05 }),
  // at the own desk, nothing to do
  restLook: pose({ ...SIT, z: 0.1, lean: -0.14, hy: 0.55, hp: -0.04, lf: 0.3, le: 0.85, lo: 0.16, lt: 0.45, rf: 0.42, re: 1.1, ro: 0.2, rt: 0.35, lh: 1.42, lk: 1.2, rh: 1.42, rk: 1.05, lr: 1.1, rr: 1.1 }),
  restStretch: pose({ ...SIT, z: 0.1, lean: -0.26, hp: -0.16, lf: 2.55, le: 2.0, lo: 0.42, lt: 0.15, rf: 2.55, re: 2.0, ro: 0.42, rt: 0.15, lh: 1.4, lk: 0.95, rh: 1.4, rk: 1.05 }),
  // at work: the pieces a stretch of work is made of (see BEAT in stage.js)
  peer: pose({ ...SIT, z: 0.2, lean: 0.3, hp: 0.0, lf: 0.52, le: 1.12, lo: 0.14, lt: 0.6, lr: 1.3, rf: 0.8, re: 0.62, ro: 0.2, rt: -0.05, rr: 1.35 }),
  muse: pose({ ...SIT, z: 0.1, lean: -0.2, hp: -0.24, hy: 0.3, lf: 0.42, le: 1.62, lo: 0.1, lt: 1.1, lr: 0.6, rf: 0.92, re: 2.12, ro: 0.05, rt: 0.42, rr: 0.4, rw: 0.5, lh: 1.42, lk: 1.2, rh: 1.42, rk: 1.05 }),
  scratch: pose({ ...SIT, lean: 0.06, hp: 0.12, hy: 0.16, lf: 0.7, le: 0.84, lo: 0.1, lt: 0.3, lr: 1.4, rf: 1.75, re: 2.25, ro: 0.55, rt: 0.35, rw: 0.5 }),
  deskSip: pose({ ...SIT, z: 0.12, lean: -0.08, hp: -0.12, lf: 0.55, le: 1.0, lo: 0.12, lt: 0.5, lr: 1.3, rf: 1.02, re: 2.12, rt: 0.34 }),
  jot: pose({ ...SIT, lean: 0.22, hp: 0.26, hy: -0.1, lf: 0.6, le: 1.08, lo: 0.12, lt: 0.8, lr: 1.3, rf: 0.8, re: 0.72, ro: 0.06, rt: 0.42, rr: 0.9, rw: 0.35 }),
  call: pose({ ...SIT, z: 0.12, lean: -0.06, hy: -0.18, lf: 0.6, le: 1.15, lo: 0.26, lt: 0.05, lr: -0.6, rf: 0.72, re: 1.3, ro: 0.3, rt: 0, rr: -0.6 }),
  cheer: pose({ ...SIT, z: 0.12, lean: -0.1, hp: -0.2, lf: 2.65, le: 0.45, lo: 0.4, rf: 2.65, re: 0.45, ro: 0.4 }),
  // a file from the lead's hand: taken, carried under the arm
  take: pose({ ...STAND, lean: 0.1, hp: 0.12, lf: 1.05, le: 0.5, lt: 0.2, lr: -0.7, rf: 1.05, re: 0.5, rt: 0.2, rr: -0.7 }),
  // a paper plane: folded in front of the chest, drawn back over the shoulder, thrown, caught
  fold: pose({ ...STAND, z: 0.36, lean: 0.08, hp: 0.2, lf: 0.82, le: 1.0, lo: 0.06, lt: 0.62, rf: 0.82, re: 1.0, ro: 0.06, rt: 0.62 }),
  wind: pose({ ...STAND, z: 0.36, lean: -0.1, twist: -0.42, hp: -0.12, hy: 0.36, lf: 1.25, le: 0.25, lo: 0.12, rf: 2.05, re: 1.75, ro: 0.34, lh: 0.16, lk: 0.1, rh: -0.16, rk: 0.16 }),
  toss: pose({ ...STAND, z: 0.36, lean: 0.24, twist: 0.34, hp: -0.16, hy: -0.28, lf: -0.25, le: 0.5, lo: 0.2, rf: 1.75, re: 0.08, ro: 0.05, lh: 0.3, lk: 0.22, rh: -0.22, rk: 0.12 }),
  catch: pose({ ...SIT, lean: 0, hp: -0.2, lf: 1.72, le: 0.55, lo: 0.1, lt: 0.35, rf: 2.05, re: 0.45, ro: 0.1, rt: 0.35 }),
  catchUp: pose({ ...STAND, lean: -0.03, hp: -0.16, lf: 1.6, le: 0.6, lo: 0.1, lt: 0.35, rf: 1.95, re: 0.5, ro: 0.1, rt: 0.35 }),
  give: pose({ ...STAND, lean: 0.06, lf: 0.95, le: 0.55, lt: 0.25, rf: 0.95, re: 0.55, rt: 0.25 }),
  // a meeting: who talks, who writes along, who shows something on the board or the screen (it hangs on the right hand's side)
  note: pose({ ...SIT, lean: 0.24, hp: 0.3, hy: -0.08, lf: 0.6, le: 1.12, lo: 0.12, lt: 0.85, rf: 0.8, re: 0.72, ro: 0.06, rt: 0.42, lr: 1.3, rr: 0.9, rw: 0.3 }),
  explain: pose({ ...STAND, lean: 0.03, lf: 0.42, le: 1.35, lo: 0.26, lt: 0.1, rf: 0.6, re: 1.35, ro: 0.3, rt: 0, lr: -0.5, rr: -0.5 }),
  sketch: pose({ ...STAND, lean: 0.05, hp: -0.05, lf: 0.1, le: 0.55, lt: 0.4, rf: 1.5, re: 0.42, ro: 0.1, rt: 0.12 }),
  point: pose({ ...STAND, twist: -0.18, hy: -0.35, lf: 0.35, le: 1.2, lt: 0.7, rf: 0.55, re: 0.12, ro: 1.38, rr: 0.8 }),
  walk: pose(STAND),
};

/* ---- shapes ---- */
function dart() { // a folded paper plane, its nose towards +z; every sheet has two sides
  const nose = [0, 0.012, 0.27], keel = [0, -0.085, -0.2], tri = [];
  for (const s of [1, -1]) {
    const root = [s * 0.02, 0.012, -0.2], tip = [s * 0.17, 0.05, -0.2], fold = [s * 0.17, 0.075, -0.17], end = [s * 0.176, 0.085, -0.2];
    for (const [a, b, c] of [[nose, root, tip], [nose, keel, root], [fold, tip, end]]) tri.push(a, b, c, a, c, b);
  }
  const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(tri.flat()), 3)); g.computeVertexNormals();
  return g;
}
const shapes = () => ({
  ...limbs(),
  folder: join([paint(new RoundedBoxGeometry(0.25, 0.018, 0.33, 1, 0.006), "#f4c430"), paint(new BoxGeometry(0.225, 0.012, 0.3).translate(0.004, 0.01, 0.006), "#fffdf5"), paint(new RoundedBoxGeometry(0.25, 0.007, 0.33, 1, 0.003).rotateZ(0.035).translate(0, 0.024, 0), "#ffd54a"), paint(new BoxGeometry(0.11, 0.003, 0.035).translate(0.02, 0.031, -0.06), "#ffffff")]),
  plane: join([dart()]), sheet: join([new BoxGeometry(0.22, 0.004, 0.3)]),
  mug: join([paint(new CylinderGeometry(0.036, 0.034, 0.088, 18), "#ffffff"), paint(new CylinderGeometry(0.031, 0.031, 0.004, 14).translate(0, 0.043, 0), "#3b2417"), paint(new TorusGeometry(0.024, 0.007, 8, 14).translate(0.042, 0, 0), "#ffffff")]),
});
const TWO = new Set(["upper", "sleeve", "bare", "fore", "arm", "thigh", "shin", "shoe", "sole", "folder", "plane", "sheet"]), SKIN = new Set(["bare", "arm", "handL", "handR", "lids", "mouth"]), FIXED = new Set(["folder", "mouth"]);

const pool = Array.from({ length: 26 }, () => new Matrix4()), R = new Matrix4(), P = new Matrix4(), COL = new Color();
let used = 0;
// the joint x, y, z of a parent, turned: first around y, then x, then z
function joint(parent, x, y, z, rx, ry = 0, rz = 0) {
  const m = pool[used++].copy(parent).multiply(P.makeTranslation(x, y, z));
  if (ry) m.multiply(R.makeRotationY(ry));
  if (rz) m.multiply(R.makeRotationZ(rz));
  if (rx) m.multiply(R.makeRotationX(rx));
  return m;
}

export class Crowd {
  constructor(scene) {
    this.scene = scene; this.mesh = {}; this.count = {};
    this.cloth = new MeshStandardMaterial({ roughness: 0.82, vertexColors: true, envMapIntensity: 0.5 }); this.skin = new MeshStandardMaterial({ roughness: 0.58, vertexColors: true, envMapIntensity: 0.5 });
    this.materials = [this.cloth, this.skin];
    for (const [name, geo] of Object.entries(shapes())) this.add(name, geo, SKIN.has(name) ? this.skin : this.cloth, MAX * (TWO.has(name) ? 2 : 1), !FIXED.has(name));
    const blob = new ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: "varying vec2 v; void main(){ v = uv - .5; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }", fragmentShader: "varying vec2 v; void main(){ gl_FragColor = vec4(.05,.04,.08, .42 * smoothstep(.5, .08, length(v))); }" });
    const ring = new MeshBasicMaterial({ transparent: true, opacity: 0.85, toneMapped: false, depthWrite: false });
    const air = new MeshBasicMaterial({ transparent: true, opacity: 0.75, toneMapped: false, depthWrite: false });
    this.materials.push(blob, ring, air);
    this.add("dot", new SphereGeometry(1, 8, 6), air, 360, true); // the trail of a plane and the little pop when it is caught
    this.add("blob", new PlaneGeometry(1, 1).rotateX(-Math.PI / 2), blob, MAX * 2, false);
    this.add("ring", new TorusGeometry(0.36, 0.022, 6, 40).rotateX(-Math.PI / 2).scale(1, 0.3, 1), ring, MAX, true);
  }
  add(name, geo, material, n, colored) {
    const m = new InstancedMesh(geo, material, n);
    m.frustumCulled = false; m.count = 0; m.instanceMatrix.setUsage(DynamicDrawUsage); m.receiveShadow = false;
    if (colored) m.setColorAt(0, COL.set("#ffffff"));
    this.mesh[name] = m; this.scene.add(m);
  }
  put(name, matrix, color) {
    const m = this.mesh[name], i = this.count[name] || 0;
    if (i >= m.instanceMatrix.count) return;
    m.setMatrixAt(i, matrix);
    if (color && m.instanceColor) m.setColorAt(i, COL.set(color));
    this.count[name] = i + 1;
  }
  begin() { for (const k in this.mesh) this.count[k] = 0; }
  end() {
    for (const k in this.mesh) {
      const m = this.mesh[k], n = this.count[k];
      m.count = n; m.visible = n > 0;
      if (!n) continue;
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }
  }
  // a: { x, y, z, yaw, look, pose: Float32Array, folder, mug, ring }. Leaves the top of the head in a.top
  draw(a) {
    used = 0;
    const [h, z, lean, twist, hp, hy, lf, lo, le, lt, rf, ro, re, rt, lh, lk, rh, rk, ls, rs, lr, lw, rr, rw] = a.pose, L = a.look, s = L.size;
    const base = pool[used++].makeTranslation(a.x, a.y || 0, a.z).multiply(R.makeRotationY(a.yaw)).multiply(P.makeScale(s, s, s));
    const root = joint(base, 0, h, z, 0), id = L.id;
    if (!this.mesh[`chest${id}`]) { this.add(`chest${id}`, torsoOf(L), this.cloth, MAX, false); this.add(`head${id}`, headOf(L), this.skin, MAX, false); } // made when somebody looks like that
    this.put("hips", root, L.pants);
    const chest = joint(root, 0, 0.02, -0.01, lean, twist);
    this.put(`chest${id}`, chest);
    const head = joint(chest, 0, 0.446, 0.004, hp - lean * 0.6, hy);
    this.put(`head${id}`, head);
    if (a.blink) this.put("lids", head, L.skin);
    if (a.open) this.put("mouth", head);
    a.top = 0; a.top = (a.y || 0) + head.elements[13] + 0.44 * s;
    a.hx = head.elements[12]; a.hz = head.elements[14];
    for (const side of [1, -1]) {
      const f = side > 0 ? lf : rf, o = side > 0 ? lo : ro, e = side > 0 ? le : re, t = side > 0 ? lt : rt, roll = side > 0 ? lr : rr, bend = side > 0 ? lw : rw;
      const arm = joint(chest, side * SHOULDER[L.form], 0.386, -0.004, -f, 0, side * o);
      this.put(L.bare ? "sleeve" : "upper", arm, L.top); if (L.bare) this.put("bare", arm, L.skin);
      const fore = joint(arm, 0, -0.27, 0, -e, -side * t);
      this.put(L.bare ? "arm" : "fore", fore, L.bare ? L.skin : L.top);
      const hand = joint(fore, 0, -0.238, 0, 0, -side * roll, -side * bend);
      this.put(side > 0 ? "handL" : "handR", hand, L.skin);
      if (side < 0) (a.hand ||= []).splice(0, 3, hand.elements[12], hand.elements[13], hand.elements[14]);
      if (a.mug && side < 0) this.put("mug", joint(fore, 0.012, -0.3, 0.045, e + f - lean), a.mug);
      const thigh = joint(root, side * 0.082, -0.03, 0, -(side > 0 ? lh : rh), 0, side * (side > 0 ? ls : rs));
      this.put("thigh", thigh, L.pants);
      const shin = joint(thigh, 0, -0.41, 0, side > 0 ? lk : rk);
      this.put("shin", shin, L.pants);
      const foot = joint(shin, 0, -0.41, 0, (side > 0 ? lh : rh) - (side > 0 ? lk : rk));
      this.put("shoe", foot, L.shoe); this.put("sole", foot, L.sole);
    }
    if (a.prop) { // a telephone or a book between the hands
      const p = a.prop === "phone" ? joint(chest, 0, 0.115, 0.295, -0.75) : joint(chest, 0, 0.06, 0.36, -0.85);
      this.put("sheet", p.scale(a.prop === "phone" ? { x: 0.34, y: 3.4, z: 0.5 } : { x: 1.25, y: 5, z: 0.72 }), a.prop === "phone" ? "#1d2029" : "#c8506f");
    }
    if (a.carry) this.put("folder", a.carry > 1 ? joint(chest, 0, 0.13, 0.36, -lean + 0.5) : joint(chest, 0.1, 0.16, 0.165, 1.35, 0.25, 0.12).scale({ x: 0.92, y: 0.92, z: 0.8 })); // held out or under the arm
    if (a.hold && a.hold.k < 1) { const k = a.hold.k, e = joint(chest, 0, 0.13, 0.36, -lean + 0.3, 0, Math.sin(k * 9) * 0.25); this.put("sheet", e.scale({ x: 1 - k * 0.78, y: 1, z: 1 - k * 0.12 }), a.hold.tone); }
    else if (a.hold) this.plane(...a.hand, a.yaw + a.pose[3], a.pose[1] > 0.1 ? 0 : 0.35, 0, a.hold.size * 0.8, a.hold.tone);
    base.makeTranslation(a.x + Math.sin(a.yaw) * z, 0.03, a.z + Math.cos(a.yaw) * z).multiply(P.makeScale(0.95, 1, 0.95));
    this.put("blob", base);
    if (a.ring) this.put("ring", base.makeTranslation(a.x + Math.sin(a.yaw) * z, 0.05, a.z + Math.cos(a.yaw) * z), a.ring);
  }
  plane(x, y, z, yaw, up, roll, size, tone) { this.put("plane", new Matrix4().makeTranslation(x, y, z).multiply(R.makeRotationY(yaw)).multiply(R.makeRotationX(-up)).multiply(R.makeRotationZ(roll)).scale({ x: size, y: size, z: size }), tone); }
  dot(x, y, z, r, tone) { this.put("dot", P.makeScale(r, r, r).setPosition(x, y, z), tone); }
  shade(x, z, r) { this.put("blob", P.makeScale(r, 1, r).setPosition(x, 0.032, z)); }
  sheet(x, y, z, yaw, size, tone) { this.put("sheet", P.makeTranslation(x, y, z).multiply(R.makeRotationY(yaw)).scale({ x: size, y: 1, z: size }), tone); }
  // a folder lying on a desk
  paper(x, y, z, yaw, tilt, scale = 1) { this.put("folder", P.makeTranslation(x, y, z).multiply(R.makeRotationY(yaw)).multiply(new Matrix4().makeRotationX(tilt)).scale({ x: scale, y: scale, z: scale })); }
  dispose() { for (const m of Object.values(this.mesh)) { this.scene.remove(m); m.geometry.dispose(); m.dispose(); } this.materials.forEach((m) => m.dispose()); }
}
