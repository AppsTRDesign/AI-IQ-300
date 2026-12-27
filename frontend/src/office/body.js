import { BufferAttribute, BufferGeometry, CapsuleGeometry, Color, CylinderGeometry, Quaternion, SphereGeometry, TorusGeometry, Vector3 } from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";

// How the people of the office look. Bodies, clothes and hair are shaped here once and painted corner by corner (folds and
// the shade under an arm or a chin too), so a person is a handful of drawings however much there is to see on them.

const mix = (a, b, k) => a + (b - a) * k, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
const bell = (x, w) => Math.exp(-(x * x) / (w * w));
export const shade = (c, k) => { const x = new Color(c), h = {}; x.getHSL(h); return `#${x.setHSL(h.h, h.s, clamp(h.l * k)).getHexString()}`; };

// colour: one, or a function of the corner; ao: how much light arrives there
export function paint(geo, color, ao) {
  const p = geo.attributes.position, a = new Float32Array(p.count * 3), one = typeof color === "function" ? null : new Color(color), C = new Color();
  for (let i = 0; i < p.count; i += 1) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = ao ? ao(x, y, z) : 1, c = one || color(x, y, z, C);
    a.set([c.r * k, c.g * k, c.b * k], i * 3);
  }
  geo.setAttribute("color", new BufferAttribute(a, 3));
  return geo;
}
export const join = (list) => mergeGeometries(list.flat(Infinity).filter(Boolean).map((g) => { const f = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(f.attributes)) if (!["position", "normal", "color"].includes(k)) f.deleteAttribute(k); if (!f.attributes.color) paint(f, "#ffffff"); return f; }), false);
export const ball = (r, x, y, z, sx = 1, sy = 1, sz = 1, seg = 14) => new SphereGeometry(r, seg, Math.round(seg * 0.72)).scale(sx, sy, sz).translate(x, y, z);

function grid(nu, nv, at, round) { // a surface out of nu x nv corners; round: closed along u
  const pos = new Float32Array((nu + (round ? 0 : 1)) * (nv + 1) * 3), idx = [], w = nu + (round ? 0 : 1);
  for (let j = 0; j <= nv; j += 1) for (let i = 0; i < w; i += 1) pos.set(at(i / nu, j / nv), (j * w + i) * 3);
  for (let j = 0; j < nv; j += 1) for (let i = 0; i < nu; i += 1) { const a = j * w + i, b = j * w + ((i + 1) % w), c = a + w, d = b + w; idx.push(a, b, c, b, d, c); }
  const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

const stick = (a, b, r) => { const A = new Vector3(...a), B = new Vector3(...b), d = B.clone().sub(A); return new CapsuleGeometry(r, d.length(), 3, 8).applyQuaternion(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), d.normalize())).translate((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); };

/* ---- a body out of rings: [y, half width, half depth, z, how square] from the top down or up ---- */
function form(rings, bend) {
  const list = rings.map((r) => [r[0], r[1], r[2] ?? r[1], r[3] || 0, r[4] || 2]).sort((a, b) => a[0] - b[0]);
  const ring = (y) => { // soft from ring to ring
    let i = 0; while (i < list.length - 2 && y > list[i + 1][0]) i += 1;
    const a = list[Math.max(0, i - 1)], b = list[i], c = list[i + 1], d = list[Math.min(list.length - 1, i + 2)], t = clamp((y - b[0]) / (c[0] - b[0] || 1));
    return [1, 2, 3, 4].map((k) => { const m1 = (c[k] - a[k]) / 2, m2 = (d[k] - b[k]) / 2, t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * b[k] + (t3 - 2 * t2 + t) * m1 + (3 * t2 - 2 * t3) * c[k] + (t3 - t2) * m2; });
  };
  const y0 = list[0][0], y1 = list.at(-1)[0];
  // the corner at angle a (0 in front, a quarter turn to the left hand), off metres above the surface
  const at = (y, a, off = 0) => { const [w, d, z, e] = ring(y), s = Math.sin(a), c = Math.cos(a), q = 2 / e; return [Math.sign(s) * Math.abs(s) ** q * (Math.max(0.001, w) + off), y, z + Math.sign(c) * Math.abs(c) ** q * (Math.max(0.001, d) + off)]; };
  const solid = (nu = 24, nv = 18) => {
    const ys = [...Array(nv + 1)].map((_, j) => mix(y0, y1, j / nv));
    const g = grid(nu, nv, (u, v) => { const y = ys[Math.round(v * nv)], a = u * Math.PI * 2; return at(y, a, bend ? bend(y, a) : 0); }, true);
    return g;
  };
  // a piece of cloth lying on the body, between two angles that may change with the height
  const patch = (from, to, left, right, off = 0.004, nu = 6, nv = 10) => grid(nu, nv, (u, v) => { const y = mix(from, to, v), l = typeof left === "function" ? left(v) : left, r = typeof right === "function" ? right(v) : right, edge = (r - l < 6 && Math.min(u, 1 - u) * nu < 0.5) || Math.min(v, 1 - v) * nv < 0.5, a = mix(l, r, u); return at(y, a, (edge ? -0.001 : off) + (bend ? bend(y, a) : 0)); });
  return { at, solid, patch, ring };
}

/* ---- clothes ---- */
const CHEST = {
  m: [[-0.078, 0.149, 0.112, 0, 2.3], [-0.045, 0.152, 0.113, 0, 2.3], [0.05, 0.146, 0.106, 0.003, 2.3], [0.15, 0.15, 0.108, 0.007, 2.3], [0.26, 0.168, 0.114, 0.008, 2.4], [0.335, 0.176, 0.11, 0.003, 2.45], [0.388, 0.166, 0.096, -0.003, 2.3], [0.424, 0.128, 0.08, -0.007, 2.1], [0.452, 0.08, 0.065, -0.006, 2], [0.478, 0.055, 0.053, -0.002, 2]],
  f: [[-0.078, 0.151, 0.116, 0, 2.2], [-0.04, 0.149, 0.114, 0, 2.2], [0.055, 0.129, 0.099, 0.002, 2.1], [0.135, 0.125, 0.097, 0.004, 2.1], [0.235, 0.145, 0.113, 0.013, 2.15], [0.3, 0.154, 0.113, 0.011, 2.2], [0.366, 0.152, 0.094, 0, 2.2], [0.408, 0.12, 0.077, -0.006, 2.05], [0.442, 0.074, 0.061, -0.005, 2], [0.474, 0.051, 0.05, -0.002, 2]],
};
export const SHOULDER = { m: 0.18, f: 0.163 };
const FULL = Math.PI * 2;
function torso(L) {
  const top = L.top, side = SHOULDER[L.form];
  // less light under the arms, in the waist's folds and below the neck
  const ao = (x, y, z) => { const arm = bell(Math.abs(x) - side + 0.02, 0.05) * smooth(0.02, 0.2, y) * smooth(0.42, 0.3, y); return (0.83 + 0.17 * smooth(-0.08, 0.3, y)) * (1 - 0.3 * arm) * (1 - 0.1 * smooth(0.03, -0.09, z)); };
  // cloth is not a pipe: folds run from the arms to the waist
  const fold = (y, a) => { const low = smooth(0.3, 0.02, y) * smooth(-0.075, 0.0, y); return low * 0.0042 * Math.sin(a * 5 + y * 38) * Math.abs(Math.sin(a)) + 0.0026 * low * Math.sin(y * 62 + Math.cos(a) * 2.4); };
  const F = form(CHEST[L.form], L.wear === "suit" ? null : fold), all = [], add = (g, c, k) => all.push(paint(g, c, k ? (x, y, z) => ao(x, y, z) * k : ao));
  add(F.solid(40, 34), top);
  const band = (from, to, off, c) => add(F.patch(from, to, 0, FULL, off, 40, 4), c), dot = (y, a, r, c, off = 0.006) => { const [x, , z] = F.at(y, a, off); add(ball(r, x, y, z, 1, 1, 0.55, 8), c); };
  const wing = (s, from, to, a0, a1, off, c) => add(F.patch(from, to, (v) => s * mix(a0[0], a0[1], v), (v) => s * mix(a1[0], a1[1], v), off, 5, 8).scale(1, 1, 1), c);
  const sheet = (s, ...r) => { wing(s, ...r); if (s < 0) flip(all.at(-1)); };
  const neck = (r, h, c) => add(new TorusGeometry(L.form === "f" ? 0.053 : 0.057, r, 10, 30).rotateX(Math.PI / 2 + 0.12).scale(1.06, h, 1).translate(0, 0.468, 0.0), c);
  const dark = shade(top, 0.8), trim = L.trim;
  if (L.wear === "suit") {
    add(F.patch(0.19, 0.468, (v) => -0.62 * v ** 0.85, (v) => 0.62 * v ** 0.85, 0.003, 10, 14), "#f6f6f9");
    if (L.tie) { add(F.patch(0.2, 0.44, (v) => -mix(0.13, 0.07, v), (v) => mix(0.13, 0.07, v), 0.012, 4, 10), L.tie); const [x, y, z] = F.at(0.447, 0, 0.012); add(ball(0.017, x, y, z, 1.05, 0.9, 0.75, 10), shade(L.tie, 0.88)); }
    for (const s of [1, -1]) {
      sheet(s, 0.15, 0.455, [0.0, 0.5], [0.12, 0.98], 0.0105, shade(top, 1.28)); // the lapel
      sheet(s, 0.425, 0.482, [0.1, 0.3], [0.72, 1.5], 0.0125, "#ffffff"); // the shirt's collar
      sheet(s, 0.0, 0.035, [0.62, 0.62], [1.15, 1.15], 0.006, dark); // the pocket's flap
    }
    add(F.patch(-0.078, 0.16, -0.02, 0.012, 0.003, 2, 6), shade(top, 0.6)); dot(0.13, 0.03, 0.0085, "#15161c"); dot(0.055, 0.03, 0.0085, "#15161c");
    add(F.patch(0.285, 0.315, 0.56, 0.8, 0.007, 3, 3), "#ffffff");
  } else if (L.wear === "shirt") {
    add(F.patch(-0.076, 0.45, -0.085, 0.085, 0.005, 4, 16), shade(top, 1.12)); for (let y = -0.03; y < 0.42; y += 0.078) dot(y, 0, 0.0062, trim, 0.0075);
    for (const s of [1, -1]) sheet(s, 0.405, 0.486, [0.03, 0.2], [0.95, 1.7], 0.0115, trim);
    add(F.patch(0.23, 0.315, 0.42, 0.86, 0.005, 4, 5), shade(top, 0.9)); add(F.patch(0.302, 0.316, 0.42, 0.86, 0.007, 4, 2), shade(top, 1.1));
    neck(0.0105, 1, trim);
  } else if (L.wear === "hoodie") {
    add(new TorusGeometry(0.083, 0.031, 12, 30).scale(1.04, 0.9, 1).rotateX(Math.PI / 2 - 0.42).translate(0, 0.444, -0.028), shade(top, 0.94)); // the hood lies on the shoulders
    add(ball(0.078, 0, 0.405, -0.092, 1.12, 0.95, 0.52, 18), shade(top, 0.9));
    add(F.patch(-0.02, 0.125, (v) => -mix(0.95, 0.62, v), (v) => mix(0.95, 0.62, v), 0.008, 12, 8), shade(top, 0.92)); band(-0.0785, -0.04, 0.004, dark);
    for (const s of [1, -1]) { const [x, , z] = F.at(0.36, s * 0.3, 0.007); add(new CapsuleGeometry(0.0036, 0.085, 3, 6).rotateZ(s * 0.06).translate(x, 0.372, z), trim); add(ball(0.0062, x + s * 0.003, 0.325, z + 0.003, 1, 1.5, 1, 8), trim); }
  } else if (L.wear === "cardigan") {
    add(F.patch(-0.076, 0.468, (v) => -mix(0.3, 0.62, v), (v) => mix(0.3, 0.62, v), 0.003, 10, 16), trim);
    for (const s of [1, -1]) { sheet(s, -0.086, 0.462, [0.28, 0.56], [0.44, 0.86], 0.011, shade(top, 0.88)); sheet(s, 0.01, 0.085, [0.72, 0.72], [1.2, 1.2], 0.006, shade(top, 0.86)); }
    band(-0.0785, -0.055, 0.0025, shade(top, 0.86)); neck(0.0085, 1, trim);
  } else if (L.wear === "tee") {
    neck(0.0085, 1, shade(top, 0.86)); band(-0.0785, -0.066, 0.0018, shade(top, 0.88));
    add(F.patch(0.225, 0.3, -0.3, 0.3, 0.0022, 10, 6), L.print); add(F.patch(0.245, 0.28, -0.14, 0.14, 0.0032, 6, 4), top);
  } else if (L.wear === "polo") {
    add(F.patch(0.31, 0.46, -0.1, 0.1, 0.005, 4, 8), shade(top, 0.92)); dot(0.35, 0, 0.0062, trim); dot(0.395, 0, 0.0062, trim);
    for (const s of [1, -1]) sheet(s, 0.41, 0.484, [0.05, 0.24], [0.95, 1.7], 0.0115, trim);
    neck(0.0105, 1, trim); band(-0.0785, -0.066, 0.0018, shade(top, 0.88));
  } else { // a pullover
    neck(0.0125, 1.05, trim); band(-0.0785, -0.036, 0.003, dark);
    if (L.print) { band(0.205, 0.262, 0.0022, L.print); band(0.174, 0.19, 0.0022, L.print); }
  }
  return join(all);
}
const flip = (g) => { const i = g.index.array; for (let k = 0; k < i.length; k += 3) [i[k + 1], i[k + 2]] = [i[k + 2], i[k + 1]]; g.computeVertexNormals(); return g; };

/* ---- the head: above the neck joint, its middle at HEAD ---- */
const HEAD = [0, 0.205, 0.012], R0 = 0.118;
const big = (g) => g.translate(0, -0.03, 0).scale(1.13, 1.13, 1.13).translate(0, 0.03, 0); // a little larger than life: a face is read from far
function skullAt(x, y, z) { // from a direction to the skin
  const down = Math.max(0, -y), front = Math.max(0, z), jaw = down ** 1.5;
  const cheek = 0.0055 * bell(y + 0.28, 0.34) * bell(Math.abs(x) - 0.6, 0.34) * front;
  return [x * (R0 * (0.985 - 0.25 * jaw) + cheek), y * R0 * 1.08, z * R0 * (z < 0 ? 1.05 : 0.985 - 0.03 * down) + 0.0105 * jaw * (0.4 + front) + cheek * 0.6];
}
const warm = new Color("#e0664f");
function face(L) {
  const S = L.skin, [hx, hy, hz] = HEAD, eyes = [], all = [];
  const skull = new SphereGeometry(1, 44, 34), p = skull.attributes.position;
  for (let i = 0; i < p.count; i += 1) p.setXYZ(i, ...skullAt(p.getX(i), p.getY(i), p.getZ(i)));
  skull.computeVertexNormals(); skull.translate(hx, hy, hz);
  const base = new Color(S), red = (x, y, z, C) => { const k = z > 0.03 ? 0.3 * bell(Math.hypot(Math.abs(x) - 0.062, y - 0.175), 0.027) : 0; return C.copy(base).lerp(warm, k); };
  all.push(paint(skull, red, (x, y, z) => 1 - 0.2 * smooth(0.115, 0.07, y) - 0.07 * bell(Math.hypot(Math.abs(x) - 0.043, y - 0.222), 0.02) * (z > 0.05 ? 1 : 0)));
  all.push(paint(form([[-0.045, 0.054, 0.054, -0.004], [-0.01, 0.046, 0.047, 0], [0.05, 0.043, 0.045, 0.002], [0.125, 0.047, 0.05, 0.0]]).solid(20, 8), S, (x, y) => 0.97 - 0.27 * smooth(0.0, 0.09, y)));
  all.push(paint(ball(0.0125, 0, 0.186, 0.1285, 1.05, 0.9, 0.95, 14), red), paint(ball(0.0085, 0, 0.202, 0.1245, 0.85, 2.0, 0.75, 12), S), ...[1, -1].map((s) => paint(ball(0.0072, s * 0.0085, 0.1835, 0.1255, 1, 0.8, 0.85, 8), shade(S, 0.93))));
  for (const s of [1, -1]) {
    all.push(paint(ball(0.0245, s * 0.1125, 0.199, 0.004, 0.42, 1.15, 0.8, 14).rotateY(0), S), paint(ball(0.0165, s * 0.119, 0.2, 0.0085, 0.35, 1.1, 0.72, 12), shade(S, 0.8)), paint(ball(0.008, s * 0.114, 0.176, 0.008, 0.6, 1, 0.8, 8), S));
    const ex = s * 0.0425, ey = 0.2125, ez = 0.1125;
    eyes.push(paint(ball(0.0178, ex, ey, ez, 1.06, 1.06, 0.55, 18), "#fdfdfd", (x, y) => 0.8 + 0.2 * smooth(ey + 0.018, ey + 0.004, y)), paint(ball(0.0122, ex - s * 0.0014, ey - 0.0004, ez + 0.0052, 1, 1.06, 0.42, 16), L.eye), paint(ball(0.0076, ex - s * 0.0014, ey - 0.0004, ez + 0.0083, 1, 1.05, 0.36, 12), "#1a1213"),
      paint(ball(0.0034, ex - s * 0.0014 + 0.0042, ey + 0.0052, ez + 0.0107, 1, 1, 0.5, 8), "#ffffff"), paint(ball(0.0017, ex - s * 0.0014 - 0.0036, ey - 0.0045, ez + 0.0106, 1, 1, 0.5, 6), "#ffffff"));
    eyes.push(paint(new TorusGeometry(0.0187, L.form === "f" ? 0.0036 : 0.0028, 6, 16, Math.PI * 0.82).rotateZ(Math.PI * 0.09).scale(1.04, 1.02, 1).rotateX(-0.06).translate(ex, ey + 0.0006, ez + 0.0044), "#2a1b18"));
    if (L.form === "f") eyes.push(paint(new CapsuleGeometry(0.0021, 0.008, 2, 5).rotateZ(-s * 0.95).translate(ex + s * 0.0215, ey + 0.0098, ez + 0.0005), "#2a1b18"));
    const brow = new TorusGeometry(0.034, L.form === "f" ? 0.0036 : 0.0052, 6, 14, 1.02), b = brow.attributes.position; // thin towards its ends
    for (let i = 0; i < b.count; i += 1) { const x = b.getX(i), y = b.getY(i), r = Math.hypot(x, y) || 1, a = Math.atan2(y, x) / 1.02, k = 0.45 + 0.55 * Math.sin(Math.PI * clamp(s > 0 ? a * 0.8 + 0.05 : a * 0.8 + 0.15)), q = 0.034 + (r - 0.034) * k; b.setXYZ(i, x / r * q, y / r * q, b.getZ(i) * k); }
    brow.computeVertexNormals(); eyes.push(paint(brow.rotateZ(Math.PI / 2 - 0.51 + s * 0.1).translate(s * 0.0445, 0.2225, 0.1105).rotateX(-0.03), L.brow));
  }
  // the lips: a soft smile
  const lip = L.form === "f" ? shade(L.lips || "#c4574f", 1) : shade(S, 0.62), smile = (r, y, z, k, wide, c) => paint(new TorusGeometry(0.03, r, 8, 20, Math.PI * wide).rotateZ(Math.PI * (1.5 - wide / 2)).scale(1, k, 1).rotateX(0.1).translate(0, y, z), c);
  eyes.push(smile(L.form === "f" ? 0.0052 : 0.004, 0.1735, 0.1215, 0.62, 0.66, lip)); if (L.form === "f") eyes.push(smile(0.0038, 0.1755, 0.1205, 0.42, 0.6, shade(lip, 0.86)));
  return [all, eyes];
}

/* ---- hair: a shell over the skull that ends at a hairline, with locks in it ---- */
// az: 0 in front, half a turn at the back; el: -1 chin side to 1 crown. line(az): where the hair begins; lift(az, el): how far it stands off; ends(az): an upper end
function shell({ line, lift, ends, locks = 26, twist = 5, deep = 0.0052, nu = 84, nv = 34, color }) {
  const ridge = (az, el) => Math.abs(Math.sin((az * locks) / 2 + el * twist)) ** 0.8;
  const g = grid(nu, nv, (u, v) => {
    const a = u * Math.PI * 2, az = Math.min(a, Math.PI * 2 - a), th = v * Math.PI, el = Math.cos(th), r = Math.sin(th), s = [Math.sin(a) * r, el, Math.cos(a) * r];
    let k = smooth(-0.02, 0.16, el - line(az)); if (ends) k = Math.min(k, smooth(0.0, 0.14, ends(az) - el));
    const [x, y, z] = skullAt(...s), up = k ? lift(az, el, a) * k + deep * ridge(a, el) * k * smooth(1, 0.86, el) : 0, off = (k ? 0.0015 : -0.012) * smooth(0, 0.05, k || 1) + up - (k ? 0 : 0.0);
    return [HEAD[0] + x + s[0] * off, HEAD[1] + y + s[1] * off, HEAD[2] + z + s[2] * off];
  }, true);
  // v runs from the crown down: turn the faces outwards
  flip(g);
  return paint(g, color, (x, y, z) => { const a = Math.atan2(x, z - HEAD[2]), el = clamp((y - HEAD[1]) / (R0 * 1.1), -1, 1); return 0.74 + 0.3 * ridge(a < 0 ? a + Math.PI * 2 : a, el) - 0.1 * smooth(0.3, -0.5, el); });
}
// hair that hangs down from the shell: from the angle `from` round the back; y: where it ends, out: how far it stands off there
function curtain({ from, top, y, out, thick = 0.026, locks = 26, color, curl = 0 }) {
  const n = 64, half = n / 2;
  const g = grid(n, 16, (u, v) => {
    const i = u * n, inner = i > half, t = inner ? 1 - (i - half) / half : i / half, a = mix(from, Math.PI * 2 - from, t), side = Math.abs(Math.cos((t - 0.5) * Math.PI)); // round the head and back again on the inside
    const h = mix(top, typeof y === "function" ? y(a) : y, v), wide = mix(1, out, v ** 1.3), edge = Math.sqrt(1 - clamp(Math.abs(t - 0.5) * 2) ** 8), close = Math.sqrt(1 - v ** 10);
    const grow = smooth(-0.1, 0.32, v), rx = 0.128 * wide * mix(0.9, 1, grow), rz = 0.13 * mix(1, out, v) * mix(0.9, 1, grow), d = thick * edge * close * mix(0.35, 1, grow) * 0.5, r = (inner ? -d : d + 0.0038 * Math.abs(Math.sin(a * locks / 2 + v * 2.2)) * edge), bend = curl * smooth(0.55, 1, v);
    return [Math.sin(a) * (rx + r - bend), h, HEAD[2] + Math.cos(a) * (rz + r - bend) - 0.006 * (1 - side)];
  }, true);
  flip(g);
  return paint(g, color, (x, yy, z) => 0.72 + 0.3 * Math.abs(Math.sin(Math.atan2(x, z - HEAD[2]) * locks / 2 + 1.1)) - 0.08 * smooth(0.2, 0.0, yy));
}
const line = (front, side, back) => (az) => (az < 1.35 ? mix(front, side, smooth(0.55, 1.35, az)) : az < 1.75 ? side : mix(side, back, smooth(1.75, 2.35, az)));
function hair(L) {
  const color = L.hairColor, lock = (x, y, z, r, sx, sy, sz, tilt = 0) => paint(ball(r, 0, 0, 0, sx, sy, sz, 16).rotateZ(tilt).translate(x, y, z), color, (a, b, c) => 0.84 + 0.2 * Math.abs(Math.sin(a * 120 + c * 70)));
  switch (L.hair) {
    case 1: return [ // a bob, the fringe to one side
      shell({ color, line: (az) => (az < 0.95 ? 0.42 : az < 1.2 ? mix(0.42, -0.5, smooth(0.95, 1.2, az)) : -0.6), lift: (az, el, a) => 0.0135 + 0.006 * bell(el - 0.55, 0.3) + 0.008 * bell(a - 0.5, 0.6) * smooth(0.2, 0.6, el), locks: 30, twist: 3.4 }),
      curtain({ color, from: 1.02, top: 0.235, y: (a) => 0.082 + 0.03 * Math.abs(Math.cos(a / 2)) , out: 1.03, thick: 0.034, curl: 0.022, locks: 30 })];
    case 2: return [ // tied up into a knot
      shell({ color, line: line(0.6, 0.02, -0.42), lift: (az, el) => 0.0085 + 0.004 * smooth(0.4, 0.9, el), locks: 40, twist: 7, deep: 0.0032 }),
      ...Array.from({ length: 9 }, (_, i) => { const a = i * 2.4, r = 0.026 * Math.sqrt((i + 0.4) / 9); return lock(Math.cos(a) * r, 0.352 + 0.017 * Math.sin(i * 1.7), -0.052 + Math.sin(a) * r, 0.026, 1.1, 0.8, 0.9, a); }),
      paint(new TorusGeometry(0.03, 0.0072, 8, 20).rotateX(Math.PI / 2 - 0.35).translate(0, 0.331, -0.045), L.trim), ...[1, -1].map((s) => lock(s * 0.108, 0.196, 0.045, 0.0078, 0.7, 3.4, 0.9, s * 0.1))];
    case 3: { // curls
      const list = [shell({ color, line: line(0.5, 0.05, -0.45), lift: () => 0.012, locks: 18, twist: 0, deep: 0.004 })];
      for (let i = 0; i < 74; i += 1) { const a = i * 2.39996, u = 1 - ((i + 0.5) / 74) * 1.28, q = Math.sqrt(1 - u * u), x = Math.cos(a) * q, z = Math.sin(a) * q, az = Math.atan2(Math.abs(x), z); if (u < line(0.52, 0.12, -0.36)(az)) continue; const k = 0.8 + 0.45 * (((i * 7) % 11) / 10), r = 0.0215 * k, [sx, sy, sz] = skullAt(x, u, z), o = 0.016;
        list.push(paint(new TorusGeometry(r * 0.5, r * 0.56, 8, 10).rotateX(i * 1.3).rotateY(i * 2.1).translate(HEAD[0] + sx + x * o, HEAD[1] + sy + u * o, HEAD[2] + sz + z * o), color, () => 0.86 + 0.2 * ((i * 5) % 7) / 7)); }
      return list; }
    case 4: return [ // long, over the shoulders
      shell({ color, line: (az) => (az < 0.85 ? mix(0.62, 0.42, smooth(0, 0.85, az)) : az < 1.15 ? mix(0.42, -0.5, smooth(0.85, 1.15, az)) : -0.6), lift: (az, el, a) => 0.0125 + 0.004 * bell(el - 0.5, 0.3) - 0.006 * bell(Math.min(a, Math.PI * 2 - a), 0.07) * smooth(0.5, 0.8, el), locks: 34, twist: 2.4 }),
      curtain({ color, from: 1.0, top: 0.24, y: (a) => -0.03 + 0.045 * Math.abs(Math.cos(a / 2)), out: 1.02, thick: 0.034, curl: -0.006, locks: 34 })];
    case 5: return [ // a wreath and a moustache
      shell({ color, line: line(2, -0.08, -0.5), ends: () => 0.4, lift: (az) => 0.01 * smooth(0.95, 1.3, az), locks: 44, twist: 1, deep: 0.003 }),
      ...[1, -1].map((s) => lock(s * 0.0165, 0.1685, 0.1235, 0.0135, 1.75, 0.55, 0.6, -s * 0.22))];
    case 6: return [ // a side parting
      shell({ color, line: line(0.63, 0.1, -0.4), lift: (az, el, a) => { const p = a > Math.PI ? a - Math.PI * 2 : a, topp = smooth(0.35, 0.8, el); return 0.008 + topp * (0.019 * smooth(-0.5, 0.35, p) * smooth(2.6, 0.9, p) + 0.006) - 0.007 * bell(p + 0.55, 0.11) * smooth(0.4, 0.6, el); }, locks: 26, twist: -8 })];
    default: return [ // short, brushed up at the front
      shell({ color, line: line(0.63, 0.1, -0.4), lift: (az, el) => 0.0065 + 0.0245 * smooth(0.4, 0.78, el) * smooth(1.9, 0.2, az) + 0.006 * smooth(0.6, 0.95, el), locks: 22, twist: 7, deep: 0.0068 })];
  }
}
function beard(L) {
  return shell({ color: L.hairColor, line: () => -2, ends: (az) => (az < 0.42 ? -0.5 + 0.0 * az : mix(-0.5, 0.12, smooth(0.42, 1.3, az))), lift: (az) => 0.008 * smooth(1.62, 1.35, az), locks: 40, twist: 0, deep: 0.0022 });
}
function headOf(L) {
  const [all, eyes] = face(L), G = "#24242b";
  all.push(...eyes, ...hair(L)); if (L.beard) all.push(beard(L), ...[1, -1].map((s) => paint(ball(0.0125, s * 0.0155, 0.1705, 0.122, 1.6, 0.5, 0.6, 12).rotateZ(0), L.hairColor)));
  if (L.glasses) all.push(...[1, -1].flatMap((s) => [paint(new TorusGeometry(0.0275, 0.0034, 8, 26).scale(1.04, 0.95, 1).translate(s * 0.0425, 0.212, 0.1285), G), paint(new CapsuleGeometry(0.0031, 0.1, 2, 6).rotateX(Math.PI / 2).rotateY(-s * 0.4).translate(s * 0.0925, 0.216, 0.079), G)]), paint(new TorusGeometry(0.0105, 0.0031, 6, 10, Math.PI).translate(0, 0.214, 0.1315), G));
  if (L.headset) all.push(paint(new TorusGeometry(0.1405, 0.0082, 8, 32, Math.PI).scale(0.94, 1.08, 1).translate(0, 0.205, 0), "#2a2d38"), ...[1, -1].flatMap((s) => [paint(new CylinderGeometry(0.035, 0.037, 0.024, 22).rotateZ(Math.PI / 2).translate(s * 0.127, 0.2, 0.004), "#3a3f50"), paint(new CylinderGeometry(0.03, 0.03, 0.012, 20).rotateZ(Math.PI / 2).translate(s * 0.142, 0.2, 0.004), "#5b6fd8")]), paint(stick([0.134, 0.182, 0.02], [0.112, 0.152, 0.088], 0.0036), "#2a2d38"), paint(stick([0.112, 0.152, 0.088], [0.066, 0.146, 0.127], 0.0036), "#2a2d38"), paint(ball(0.0085, 0.062, 0.146, 0.129, 1.3, 1, 1, 10), "#17181f"));
  if (L.ring) all.push(...[1, -1].map((s) => paint(ball(0.0055, s * 0.1165, 0.171, 0.0095, 1, 1, 1, 10), "#f3d27a")));
  return big(join(all));
}
export const torsoOf = (L) => torso(L);
export { headOf };

/* ---- what everybody shares: their colour comes with the person ---- */
export function limbs() {
  const S = (rings, nu = 18, nv = 16, ao) => paint(form(rings).solid(nu, nv), "#ffffff", ao), ends = (a, b, k = 0.22) => (x, y) => 1 - k * (1 - smooth(a, a + 0.07, y)) - k * smooth(b - 0.05, b, y);
  const crease = (y0, k = 0.12) => (x, y) => 1 - k * bell(y - y0, 0.012) - k * 0.8 * bell(y - y0 - 0.03, 0.01);
  const hand = (s) => { // hangs down, the thumb in front, the palm towards the body
    const list = [form([[0.018, 0.008, 0.012], [0.012, 0.0175, 0.0205], [-0.02, 0.0178, 0.0275], [-0.055, 0.0165, 0.0355], [-0.078, 0.0145, 0.035], [-0.088, 0.006, 0.026]]).solid(14, 10)], bone = (r, len, x, y, z, bend, lean) => new CapsuleGeometry(r, len, 4, 8).translate(0, -len / 2, 0).rotateZ(-s * bend).rotateX(lean).translate(x, y, z);
    [[-0.0265, 0.021, 0.0072], [-0.009, 0.0265, 0.0079], [0.0088, 0.0275, 0.0081], [0.0262, 0.0245, 0.0079]].forEach(([z, len, r], i) => { const b = 0.26 + i * 0.03; list.push(bone(r, len, 0, -0.08, z, b, -z * 3), bone(r * 0.92, len * 0.86, -s * Math.sin(b) * len, -0.08 - Math.cos(b) * len, z * 1.09, b + 0.42, -z * 2)); });
    list.push(bone(0.0098, 0.026, -s * 0.004, -0.018, 0.026, 0.3, -0.75), bone(0.0088, 0.021, -s * 0.0115, -0.0365, 0.0435, 0.45, -0.3));
    return paint(join(list), "#ffffff", (x, y, z) => 0.9 + 0.1 * smooth(-0.03, 0.02, y) - 0.09 * (y < -0.075 ? Math.abs(Math.cos(z * 178)) ** 6 : 0)).scale(1.1, 1.1, 1.1);
  };
  const sleeve = [[0.032, 0.01], [0.027, 0.03, 0.032], [0.008, 0.0475, 0.052], [-0.036, 0.0525, 0.056], [-0.1, 0.05, 0.052], [-0.18, 0.0465, 0.0475], [-0.245, 0.0445, 0.045], [-0.28, 0.038, 0.039], [-0.297, 0.01]];
  const foot = [[-0.082, 0.014, 0.014, 0.03], [-0.074, 0.034, 0.036, 0.018, 2.4], [-0.03, 0.0415, 0.052, 0.002, 2.5], [0.02, 0.042, 0.047, 0.008, 2.6], [0.07, 0.0455, 0.034, 0.021, 2.7], [0.12, 0.045, 0.026, 0.029, 2.6], [0.155, 0.034, 0.02, 0.035, 2.3], [0.174, 0.01, 0.008, 0.043]], lie = (g) => g.rotateX(Math.PI / 2);
  return {
    hips: S([[-0.088, 0.03, 0.05], [-0.075, 0.09, 0.085, 0, 2.2], [-0.062, 0.128, 0.1, -0.006, 2.3], [-0.03, 0.134, 0.1, -0.01, 2.3], [0.0, 0.122, 0.086, -0.01, 2.2], [0.02, 0.08, 0.06, -0.01]], 26, 12, (x, y) => 0.72 + 0.28 * smooth(0.05, -0.05, y)),
    upper: S(sleeve, 18, 18, (x, y) => ends(-0.29, 0.06, 0.12)(x, y) * crease(-0.235)(x, y)),
    sleeve: S([[0.032, 0.01], [0.027, 0.03, 0.032], [0.008, 0.0475, 0.052], [-0.036, 0.054, 0.0575], [-0.1, 0.0555, 0.058], [-0.158, 0.056, 0.0585], [-0.166, 0.052, 0.054], [-0.16, 0.03]].slice(0, 7), 18, 16, (x, y) => 1 - 0.16 * bell(y + 0.146, 0.004)),
    bare: S([[-0.1, 0.03], [-0.12, 0.0425, 0.044], [-0.18, 0.0415, 0.0425], [-0.25, 0.0375, 0.039], [-0.285, 0.031, 0.033], [-0.3, 0.008]], 16, 12, (x, y) => 1 - 0.3 * smooth(-0.2, -0.155, y)),
    fore: S([[0.04, 0.008], [0.028, 0.033], [0, 0.0435], [-0.05, 0.0445], [-0.13, 0.0395], [-0.196, 0.034], [-0.206, 0.0365], [-0.232, 0.036], [-0.238, 0.02]], 18, 20, (x, y) => crease(-0.02, 0.14)(x, y) * (1 - 0.18 * bell(y + 0.2, 0.005))),
    arm: S([[0.036, 0.008], [0.024, 0.031], [0, 0.0385], [-0.05, 0.0405], [-0.12, 0.0345], [-0.2, 0.0262], [-0.235, 0.0245], [-0.25, 0.018]], 16, 14, (x, y) => 1 - 0.08 * smooth(-0.15, -0.23, y)),
    handL: hand(1), handR: hand(-1),
    thigh: S([[0.075, 0.03], [0.05, 0.066, 0.07], [0.0, 0.08, 0.086], [-0.08, 0.077, 0.082], [-0.22, 0.066, 0.071], [-0.36, 0.0575, 0.062], [-0.425, 0.0555, 0.0605], [-0.462, 0.044, 0.048], [-0.478, 0.01]], 20, 18, (x, y) => (0.84 + 0.16 * smooth(0.06, -0.12, y)) * crease(-0.4, 0.1)(x, y)),
    shin: S([[0.046, 0.01], [0.034, 0.042], [0.0, 0.0555, 0.058], [-0.09, 0.0545, 0.061, -0.006], [-0.2, 0.0485, 0.0535, -0.005], [-0.33, 0.0445, 0.0485], [-0.372, 0.0465, 0.052, 0.003], [-0.382, 0.044, 0.049, 0.003], [-0.386, 0.02]], 18, 20, (x, y) => crease(-0.335, 0.12)(x, y) * (1 - 0.1 * smooth(0.0, 0.04, y))),
    shoe: paint(lie(form(foot).solid(20, 20)), "#ffffff", (x, y, z) => 0.82 + 0.18 * smooth(-0.05, 0.0, y) - 0.1 * bell(z - 0.105, 0.004)),
    sole: join([paint(lie(form(foot.map(([y, w, , , e]) => [y * 1.02, w + 0.0035, 0.0105, 0.0545, Math.max(e || 2, 2)])).solid(20, 14)), "#ffffff"), ...[0.035, 0.055, 0.075].map((z, i) => paint(new CapsuleGeometry(0.0036, 0.032 + i * 0.004, 3, 6).rotateZ(Math.PI / 2).translate(0, 0.029 - i * 0.0085, z), "#ffffff")), paint(new CylinderGeometry(0.0315, 0.0335, 0.05, 14).translate(0, 0.045, -0.012), "#ffffff", () => 0.93)]),
    lids: big(join([1, -1].flatMap((s) => [paint(ball(0.0186, s * 0.0425, 0.2125, 0.1128, 1.06, 1.06, 0.72, 16), "#ffffff", (x, y) => 0.97 - 0.05 * smooth(0.215, 0.2, y)), paint(new TorusGeometry(0.0172, 0.0021, 5, 14, Math.PI * 0.7).rotateZ(Math.PI * 1.15).scale(1, 0.5, 1).translate(s * 0.0425, 0.2125, 0.1255), "#33201b")]))),
    mouth: big(join([paint(ball(0.0165, 0, 0.1555, 0.1185, 1.05, 0.82, 0.5, 16), "#6d2426"), paint(ball(0.0125, 0, 0.162, 0.1218, 1, 0.4, 0.42, 12), "#ffffff"), paint(ball(0.011, 0, 0.1485, 0.1215, 1, 0.5, 0.4, 12), "#d8706c")])),
  };
}
