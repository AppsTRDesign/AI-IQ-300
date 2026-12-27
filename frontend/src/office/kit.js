import { BoxGeometry, BufferAttribute, BufferGeometry, Color, ConeGeometry, CylinderGeometry, Matrix4, Quaternion, SphereGeometry, TorusGeometry, Vector3, Euler } from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

// Builds furniture out of small solids and joins all of one material into a single geometry: a room of a thousand
// pieces is drawn with one call. Colours are kept per corner, so one material serves every colour.

const C = new Color(), V = new Vector3(), M = new Matrix4(), S = new Vector3(), Q = new Quaternion(), E = new Euler();

class Bag {
  constructor() { this.pos = []; this.nor = []; this.col = []; this.uv = []; this.idx = []; }
  add(geo, m, color, uvBox, ground) { // ground: the texture lies on the floor, one unit per metre
    const p = geo.attributes.position, n = geo.attributes.normal, u = geo.attributes.uv, base = this.pos.length / 3;
    const flip = m.determinant() < 0;
    C.set(color);
    for (let i = 0; i < p.count; i += 1) {
      V.fromBufferAttribute(p, i).applyMatrix4(m);
      this.pos.push(V.x, V.y, V.z);
      const gx = V.x, gz = V.z;
      V.fromBufferAttribute(n, i).transformDirection(m);
      this.nor.push(V.x, V.y, V.z);
      this.col.push(C.r, C.g, C.b);
      const x = u ? u.getX(i) : 0, y = u ? u.getY(i) : 0;
      if (ground) this.uv.push(gx, gz); else if (uvBox) this.uv.push(uvBox[0] + x * (uvBox[2] - uvBox[0]), uvBox[1] + y * (uvBox[3] - uvBox[1])); else this.uv.push(x, y);
    }
    const count = geo.index ? geo.index.count : p.count;
    for (let i = 0; i < count; i += 3) {
      const a = geo.index ? geo.index.getX(i) : i, b = geo.index ? geo.index.getX(i + 1) : i + 1, c = geo.index ? geo.index.getX(i + 2) : i + 2;
      if (flip) this.idx.push(base + a, base + c, base + b); else this.idx.push(base + a, base + b, base + c);
    }
  }
  build() {
    const g = new BufferGeometry(), n = this.pos.length / 3;
    g.setAttribute("position", new BufferAttribute(new Float32Array(this.pos), 3));
    g.setAttribute("normal", new BufferAttribute(new Float32Array(this.nor), 3));
    g.setAttribute("color", new BufferAttribute(new Float32Array(this.col), 3));
    g.setAttribute("uv", new BufferAttribute(new Float32Array(this.uv), 2));
    g.setIndex(new BufferAttribute(n > 65535 ? new Uint32Array(this.idx) : new Uint16Array(this.idx), 1));
    this.pos = this.nor = this.col = this.uv = this.idx = null;
    return g;
  }
}

const cache = new Map();
const shape = (key, make) => { if (!cache.has(key)) cache.set(key, make()); return cache.get(key); };
const UNIT = () => shape("box", () => new BoxGeometry(1, 1, 1));

export class Kit {
  constructor() { this.bags = {}; this.stack = [new Matrix4()]; }
  bag(name) { return (this.bags[name] ||= new Bag()); }
  get top() { return this.stack[this.stack.length - 1]; }
  // everything made inside fn stands at x, y, z, turned by ry
  at(x, y, z, ry, fn) {
    this.stack.push(new Matrix4().multiplyMatrices(this.top, M.compose(V.set(x, y, z), Q.setFromEuler(E.set(0, ry, 0)), S.set(1, 1, 1))));
    fn();
    this.stack.pop();
    return this;
  }
  put(geo, x, y, z, color, { mat = "matte", rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1, uv } = {}) {
    const m = new Matrix4().compose(V.set(x, y, z), Q.setFromEuler(E.set(rx, ry, rz)), S.set(sx, sy, sz)).premultiply(this.top);
    this.bag(mat).add(geo, m, color, uv, mat === "wood" || mat === "carpet");
    return this;
  }
  // sharp box: y is its underside
  box(x, y, z, w, h, d, color, o = {}) { return this.put(UNIT(), x, y + h / 2, z, color, { ...o, sx: w, sy: h, sz: d }); }
  // box with soft edges
  soft(x, y, z, w, h, d, color, r = 0.02, o = {}) {
    const key = `r${w.toFixed(3)},${h.toFixed(3)},${d.toFixed(3)},${r}`;
    return this.put(shape(key, () => new RoundedBoxGeometry(w, h, d, o.seg || 1, Math.min(r, w / 2.01, h / 2.01, d / 2.01))), x, y + h / 2, z, color, o);
  }
  // upright cylinder / cone: y is its underside
  cyl(x, y, z, r, h, color, { r2 = r, seg = 14, ...o } = {}) {
    return this.put(shape(`c${(r2 / r).toFixed(2)},${seg}`, () => new CylinderGeometry(r2 / r, 1, 1, seg)), x, y + h / 2, z, color, { ...o, sx: r, sy: h, sz: r });
  }
  ball(x, y, z, r, color, { seg = 12, ...o } = {}) {
    return this.put(shape(`s${seg}`, () => new SphereGeometry(1, seg, Math.max(6, Math.round(seg * 0.7)))), x, y, z, color, { ...o, sx: r * (o.sx || 1), sy: r * (o.sy || 1), sz: r * (o.sz || 1) });
  }
  cone(x, y, z, r, h, color, { seg = 10, ...o } = {}) { return this.put(shape(`k${seg}`, () => new ConeGeometry(1, 1, seg)), x, y + h / 2, z, color, { ...o, sx: r, sy: h, sz: r }); }
  ring(x, y, z, r, tube, color, o = {}) {
    return this.put(shape(`t${(tube / r).toFixed(3)},${o.arc || 0}`, () => new TorusGeometry(1, tube / r, 6, 20, o.arc || Math.PI * 2)), x, y, z, color, { ...o, sx: r, sy: r, sz: r });
  }
  // a thin rod between two points
  rod(a, b, r, color, o = {}) {
    const from = new Vector3(...a), to = new Vector3(...b), len = from.distanceTo(to);
    const q = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), to.clone().sub(from).normalize());
    const m = new Matrix4().compose(from.add(to).multiplyScalar(0.5), q, new Vector3(r, len, r)).premultiply(this.top);
    this.bag(o.mat || "matte").add(shape("c1.00,8", () => new CylinderGeometry(1, 1, 1, 8)), m, color);
    return this;
  }
  // flat picture that looks along +z (before ry); uv: its part of a texture
  sheet(x, y, z, w, h, color, o = {}) { return this.put(shape("plane", plane), x, y, z, color, { ...o, sx: w, sy: h }); }
  // soft dark patch where something stands on the floor (what a baked light would leave there)
  shade(x, z, w, d, y = 0.012, strength = 0.5, ry = 0) {
    return this.put(shape("plane", plane), x, y, z, new Color(strength, strength, strength), { mat: "shade", rx: -Math.PI / 2, rz: ry, sx: w, sy: d });
  }
  build() { return Object.fromEntries(Object.entries(this.bags).map(([k, b]) => [k, b.build()])); }
}

function plane() {
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  return g;
}

// a pointed, slightly bent leaf along +y
export function leaf(w, h, bend = 0.25) {
  const pts = [[0, 0, 0], [-w * 0.42, h * 0.3, 0], [0, h * 0.34, w * 0.16], [w * 0.42, h * 0.3, 0], [-w * 0.38, h * 0.66, bend * h * 0.4], [0, h * 0.7, bend * h * 0.55], [w * 0.38, h * 0.66, bend * h * 0.4], [0, h, bend * h]];
  const tri = [0, 2, 1, 0, 3, 2, 1, 2, 4, 2, 5, 4, 2, 3, 5, 3, 6, 5, 4, 5, 7, 5, 6, 7];
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pts.flat()), 3));
  g.setIndex([...tri, ...tri.map((_, i) => tri[i - (i % 3) + [0, 2, 1][i % 3]])]); // both sides
  g.computeVertexNormals();
  const n = g.attributes.normal; // both sides share corners: the normals would cancel out
  for (let i = 0; i < n.count; i += 1) n.setXYZ(i, 0, 0.55, 0.83);
  return g;
}

// the same "random" every time: the room looks alike on every device
export function dice(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
