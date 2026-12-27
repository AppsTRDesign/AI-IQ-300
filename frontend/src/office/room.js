import { Kit, dice, leaf } from "./kit";
import { Grid } from "./path";

// The office itself: one floor, open towards the viewer. x runs to the right, z towards the viewer, y up; metres.
// Everything here stands still, so it is built once and drawn with a handful of calls.

export const ROOM = { x0: -12, x1: 12, z0: -8, z1: 7.5, wall: 3.1 };
const P = { oak: "#c99a66", oakDark: "#9b6f45", walnut: "#6d4a33", white: "#f3f1ec", wall: "#ece8e1", wallCool: "#dfe3ea", dark: "#2b2d36", mid: "#5b6070", steel: "#aab0bb",
  black: "#17181d", cream: "#e8dfd0", blue: "#4c6ef5", violet: "#7c5cf0", teal: "#2f9e8f", coral: "#e8735a", amber: "#e5a53b", green: "#4f8f58", leaf: "#3f8f55", leaf2: "#5aa865", soil: "#4a382c", pot: "#e9e4dc" };

// Parts of the pictures the screens show (0..1, y up): wall.canvas and desk.canvas are drawn in screens.js
export const WALL_UV = { team: [0, 0.609, 1, 1], plan: [0, 0.297, 0.5, 0.609], talk: [0.5, 0.297, 1, 0.609], info: [0, 0.047, 0.4, 0.297], clock: [0.875, 0.172, 1, 0.297], logo: [0.4, 0.047, 0.875, 0.297] };
export const deskUV = (i) => { const c = i % 4, r = Math.floor(i / 4); return [c * 0.25, 1 - (r + 1) * 0.5, c * 0.25 + 0.25, 1 - r * 0.5]; };

// chairs that belong to somebody: at (x, z) looking along yaw; visit: where another person stands to talk to them
const seat = (x, z, yaw, visit, desk) => ({ x, z, yaw, visit, desk });
const POD_X = [-7.9, -2.6, 2.7], POD_Z = 1.9;
export const SEATS = [
  seat(-9.3, -6.35, 0, [-8.4, -4.25], [-9.3, -5.5]), // the lead
  ...POD_X.flatMap((x) => [seat(x - 1.28, POD_Z, Math.PI / 2, [x - 1.75, POD_Z + 1.3], [x - 0.42, POD_Z]), seat(x + 1.28, POD_Z, -Math.PI / 2, [x + 1.75, POD_Z + 1.3], [x + 0.42, POD_Z])]),
];
// in which order the chairs are given out: neighbours sit apart first
export const ORDER = [1, 4, 5, 2, 3, 6];
// places without work: coffee corner, sofas, the meeting table
export const REST = [
  { x: 5.35, z: -4.05, yaw: Math.PI * 0.85, pose: "coffee" }, { x: 7.05, z: 5.72, yaw: Math.PI, pose: "sofa" }, { x: 8.35, z: 5.72, yaw: Math.PI, pose: "sofa" },
  { x: 7.15, z: -4.3, yaw: -Math.PI * 0.8, pose: "coffee" }, { x: 10.55, z: 3.35, yaw: -Math.PI / 2, pose: "sofa" }, { x: 5.1, z: -6.55, yaw: Math.PI, pose: "coffee" }, { x: -9.2, z: 5.55, yaw: Math.PI / 2, pose: "sofa" },
];
// where somebody without work spends the time, and what one does there (kind: see BREAK in stage.js)
export const PLACES = [
  { x: 7.05, z: 5.72, yaw: Math.PI, pose: "sofa", kind: "sofa" }, { x: 8.35, z: 5.72, yaw: Math.PI, pose: "sofa", kind: "sofa" }, { x: 10.55, z: 3.35, yaw: -Math.PI / 2, pose: "sofa", kind: "sofa" }, { x: -9.2, z: 5.55, yaw: Math.PI / 2, pose: "sofa", kind: "sofa" },
  { x: 5.35, z: -4.05, yaw: Math.PI * 0.85, pose: "coffee", kind: "bar" }, { x: 7.15, z: -4.3, yaw: -Math.PI * 0.8, pose: "coffee", kind: "bar" }, { x: 5.1, z: -6.55, yaw: Math.PI, pose: "coffee", kind: "bar" },
  { x: 10.1, z: -6.75, yaw: Math.PI, pose: "behind", kind: "view" }, { x: -10.6, z: 6.05, yaw: -Math.PI / 2, pose: "behind", kind: "view" },
  { x: -2.7, z: 4.85, yaw: 0, pose: "lean", kind: "table" }, { x: -3.7, z: 4.85, yaw: 0.12, pose: "lean", kind: "table" }, { x: 5.3, z: 0.85, yaw: -2.75, pose: "water", kind: "plant" },
];
export const DOOR = [11.3, -1.9]; // the way in
export const HUDDLE = [-0.6, -1.55]; // where a team gets its parts
const MEET_X = -1.5, MEET_Z = -5.45;

export function buildRoom() {
  const k = new Kit(), g = new Grid(ROOM.x0, ROOM.z0, ROOM.x1, ROOM.z1), rnd = dice(300);
  const { x0, x1, z0, z1, wall } = ROOM, W = x1 - x0, D = z1 - z0;

  /* ---- shell ---- */
  k.soft(0, -0.34, (z0 + z1) / 2, W + 0.7, 0.34, D + 0.7, "#8d8478", 0.08);
  k.put(plate(), 0, 0.001, (z0 + z1) / 2, "#ffffff", { mat: "wood", sx: W, sz: D });
  const carpet = (x, z, w, d, c) => k.put(plate(), x, 0.008, z, c, { mat: "carpet", sx: w, sz: d });
  carpet(-9, -5.35, 5.9, 5.2, "#8f97b3"); // the lead's room
  carpet(MEET_X, -5.35, 8, 5.2, "#a7b0c4"); // meeting
  k.box(x0 - 0.12, 0, (z0 + z1) / 2, 0.24, wall, D + 0.48, P.wall);
  k.box(0, 0, z0 - 0.12, W + 0.48, wall, 0.24, P.wall);
  k.box(x0 + 0.03, 0, (z0 + z1) / 2, 0.05, 0.12, D, P.white); k.box(0, 0, z0 + 0.03, W, 0.12, 0.05, P.white); // skirting
  k.box(x0 - 0.12, wall, (z0 + z1) / 2, 0.3, 0.05, D + 0.54, P.dark); k.box(0, wall, z0 - 0.12, W + 0.54, 0.05, 0.3, P.dark);
  k.box(0, 0, z1 + 0.1, W + 0.4, 0.16, 0.12, "#d9d3c8"); k.box(x1 + 0.1, 0, z1 / 2 + 0.9, 0.12, 0.16, z1 + 1.6, "#d9d3c8");
  k.shade(0, z0 + 0.35, W, 1.1, 0.013, 0.32); k.shade(x0 + 0.35, 0, 1.1, D, 0.013, 0.32);
  // felt panels and a wooden slat wall behind the team's screen
  for (let i = 0; i < 26; i += 1) k.box(x0 + 0.06, 0.12, -1.1 + i * 0.235, 0.06, wall - 0.3, 0.12, i % 5 ? P.oak : P.oakDark);

  /* ---- windows ---- */
  const windowAt = (x, y, z, w, h, ry) => k.at(x, y, z, ry, () => {
    k.sheet(0, 0, 0.02, w, h, "#ffffff", { mat: "sky" });
    for (const s of [-1, 1]) { k.box((s * w) / 2, -h / 2 - 0.04, 0.03, 0.07, h + 0.08, 0.1, P.dark); k.box(0, (s * h) / 2 - 0.035, 0.03, w, 0.07, 0.1, P.dark); }
    for (let i = 1; i < Math.round(w / 1.1); i += 1) k.box(-w / 2 + (i * w) / Math.round(w / 1.1), -h / 2, 0.03, 0.04, h, 0.06, P.dark);
    k.box(0, -h / 2 - 0.09, 0.1, w + 0.2, 0.05, 0.24, P.white);
    k.sheet(0, 0, 0.09, w, h, "#ffffff", { mat: "glass" });
  });
  windowAt(-9.2, 1.95, z0, 4.4, 1.6, 0);
  windowAt(x0, 1.75, 6.05, 2.2, 1.9, Math.PI / 2);
  windowAt(10.35, 1.75, z0, 2.5, 1.9, 0);
  // daylight on the floor
  k.put(plate(), -9.6, 0.016, -5.9, "#fff1cf", { mat: "sun", sx: 3.8, sz: 1.7, ry: 0.35 }); k.put(plate(), -9.9, 0.016, 5.6, "#fff1cf", { mat: "sun", sx: 2.6, sz: 1.7, ry: 0.3 });
  k.put(plate(), 9.5, 0.016, -6.2, "#fff1cf", { mat: "sun", sx: 2.2, sz: 1.7, ry: 0.35 });

  /* ---- glass rooms ---- */
  const glass = (x, z, w, ry, door) => { // a glass wall of w metres; door: [from, to] along it stays open
    k.at(x, 0, z, ry, () => {
      const parts = door ? [[-w / 2, door[0]], [door[1], w / 2]] : [[-w / 2, w / 2]];
      for (const [a, b] of parts) {
        const len = b - a, mid = (a + b) / 2, n = Math.max(1, Math.round(len / 1.3));
        if (len < 0.1) continue;
        k.box(mid, 0.06, 0, len, 2.3, 0.03, "#ffffff", { mat: "glass" });
        k.box(mid, 1.02, 0.018, len, 0.16, 0.004, "#ffffff", { mat: "frost" });
        k.box(mid, 0, 0, len, 0.07, 0.07, P.dark, { mat: "metal" }); k.box(mid, 2.34, 0, len, 0.06, 0.07, P.dark, { mat: "metal" });
        for (let i = 0; i <= n; i += 1) k.box(a + (i * len) / n, 0, 0, 0.045, 2.4, 0.06, P.dark, { mat: "metal" });
      }
      if (door) {
        k.box((door[0] + door[1]) / 2, 2.34, 0, door[1] - door[0], 0.06, 0.07, P.dark, { mat: "metal" });
        k.at(door[1], 0, 0, 1.25, () => { // the door leaf stands open
          k.box(-0.5, 0.03, 0, 0.98, 2.26, 0.03, "#ffffff", { mat: "glass" }); k.box(-0.9, 0.85, 0.05, 0.03, 0.5, 0.03, P.steel, { mat: "metal" });
        });
      }
    });
  };
  glass(-9, -2.72, 6, 0, [0.35, 1.55]); g.block(-10.33, -2.72, 2.65, 0.05); g.block(-6.7, -2.72, 1.4, 0.05); // the lead's door at x -8.65..-7.45
  glass(-5.85, -5.35, 5.2, Math.PI / 2); g.block(-5.85, -5.35, 0.05, 5.2);
  glass(-1.65, -2.72, 8.3, 0, [2.3, 3.6]); g.block(-2.6, -2.72, 6.5, 0.05); g.block(2.25, -2.72, 0.6, 0.05); // the meeting room's door at x 0.65..1.95
  glass(2.5, -5.35, 5.2, Math.PI / 2); g.block(2.5, -5.35, 0.05, 5.2);

  /* ---- furniture ---- */
  const chair = (x, z, ry, color, high = false) => k.at(x, 0, z, ry, () => { // an office chair: five feet, gas lift, mesh back
    for (let i = 0; i < 5; i += 1) { const a = (i * Math.PI * 2) / 5; k.rod([0, 0.09, 0], [Math.sin(a) * 0.29, 0.06, Math.cos(a) * 0.29], 0.018, P.dark, { mat: "metal" }); k.ball(Math.sin(a) * 0.29, 0.035, Math.cos(a) * 0.29, 0.035, P.black, { seg: 6 }); }
    k.cyl(0, 0.09, 0, 0.025, 0.3, P.steel, { mat: "metal", seg: 8 });
    k.soft(0, 0.39, 0, 0.5, 0.09, 0.49, color, 0.04); k.soft(0, 0.56, -0.25, 0.46, high ? 0.72 : 0.52, 0.06, color, 0.03, { rx: 0.1 });
    if (high) k.soft(0, 1.3, -0.29, 0.28, 0.14, 0.07, color, 0.03);
    k.rod([0, 0.42, -0.2], [0, 0.72, -0.3], 0.02, P.dark, { mat: "metal" });
    for (const s of [-1, 1]) { k.rod([s * 0.27, 0.42, -0.06], [s * 0.29, 0.62, -0.06], 0.014, P.dark, { mat: "metal" }); k.soft(s * 0.29, 0.61, 0.0, 0.055, 0.03, 0.26, P.dark, 0.012); }
    k.shade(0, 0, 0.85, 0.85, 0.028, 0.42);
  });
  const screen = (x, y, z, ry, uv, w = 0.62) => k.at(x, y, z, ry, () => { // a monitor on its foot, looking along +z
    k.cyl(0, 0, -0.04, 0.09, 0.012, P.dark, { mat: "metal" }); k.box(0, 0.01, -0.05, 0.035, 0.2, 0.02, P.dark, { mat: "metal" });
    k.soft(0, 0.12, -0.012, w, w * 0.6, 0.026, P.black, 0.01, { mat: "metal" }); k.sheet(0, 0.12 + w * 0.3, 0.003, w - 0.03, w * 0.6 - 0.03, "#ffffff", { mat: "desk", uv });
  });
  const plant = (x, z, h, n = 11, potColor = P.pot, big = 1) => {
    k.cyl(x, 0, z, 0.15 * big, 0.3 * big, potColor, { r2: 0.19 * big, seg: 16 }); k.cyl(x, 0.28 * big, z, 0.165 * big, 0.015, P.soil);
    for (let i = 0; i < n; i += 1) {
      const a = i * 2.4 + rnd() * 0.5, tilt = 0.18 + (i / n) * 0.75, len = h * (1 - (i / n) * 0.35) * (0.85 + rnd() * 0.3), y = 0.28 * big;
      const tip = [x + Math.sin(a) * Math.sin(tilt) * len * 0.55, y + Math.cos(tilt) * len * 0.62, z + Math.cos(a) * Math.sin(tilt) * len * 0.55];
      k.rod([x, y, z], tip, 0.008, "#5d7a45");
      k.put(LEAF, tip[0], tip[1], tip[2], i % 3 ? P.leaf : P.leaf2, { ry: a, rx: tilt * 1.15, sx: big, sy: big * (0.8 + rnd() * 0.5), sz: big });
    }
    k.shade(x, z, 0.8 * big, 0.8 * big, 0.018, 0.5);
    g.block(x, z, 0.3 * big, 0.3 * big, 0.12);
  };
  const lamp = (x, y, z, len) => { k.rod([x, y + 0.2, z], [x, y + len, z], 0.006, P.dark); k.cone(x, y, z, 0.19, 0.2, P.dark, { mat: "metal", seg: 18 }); k.ball(x, y + 0.015, z, 0.07, "#ffe6b0", { mat: "glow", seg: 10 }); };
  const books = (x, y, z, w, tall = 0.24) => { // a row of books along x
    for (let at = -w / 2; at < w / 2 - 0.03;) {
      const t = 0.022 + rnd() * 0.028, h = tall * (0.72 + rnd() * 0.28);
      if (rnd() > 0.12) k.box(x + at + t / 2, y, z, t * 0.92, h, 0.16, ["#4c6ef5", "#e8735a", "#2f9e8f", "#e5a53b", "#ddd6c8", "#7c5cf0", "#35394a", "#b8455a"][Math.floor(rnd() * 8)], { rz: rnd() > 0.9 ? 0.12 : 0 });
      at += t;
    }
  };
  const mug = (x, y, z, c) => { k.cyl(x, y, z, 0.035, 0.085, c, { seg: 12 }); k.ring(x + 0.04, y + 0.045, z, 0.024, 0.007, c); k.cyl(x, y + 0.078, z, 0.03, 0.004, "#3b2417", { seg: 10 }); };
  const table = (x, z, w, d, ry, top = P.oak) => k.at(x, 0, z, ry, () => { // a height-adjustable desk
    k.soft(0, 0.71, 0, w, 0.035, d, top, 0.012);
    for (const s of [-1, 1]) { k.box(s * (w / 2 - 0.22), 0.03, 0, 0.07, 0.68, 0.09, P.white, { mat: "metal" }); k.soft(s * (w / 2 - 0.22), 0, 0, 0.08, 0.035, d * 0.86, P.white, 0.012); }
    k.box(0, 0.63, 0, w - 0.4, 0.05, 0.06, P.white, { mat: "metal" });
  });
  const keys = (x, y, z, ry) => k.at(x, y, z, ry, () => { // keyboard, mouse and mat; the typist sits at -z
    k.soft(0.04, 0, 0, 0.72, 0.005, 0.3, "#3a3d4a", 0.002); k.soft(-0.06, 0.005, 0.01, 0.42, 0.018, 0.135, "#dfe2e8", 0.006);
    for (let r = 0; r < 4; r += 1) k.box(-0.06, 0.022, -0.038 + r * 0.03, 0.39, 0.005, 0.02, "#b4bac6");
    k.ball(-0.33, 0.018, 0.0, 0.034, "#dfe2e8", { sy: 0.5, sz: 1.5, seg: 10 });
  });

  /* the lead's room */
  table(-9.3, -5.45, 2.3, 0.95, 0, P.walnut); g.block(-9.3, -5.45, 2.3, 0.95); g.block(-9.3, -6.35, 0.6, 0.6, 0.05);
  k.shade(-9.3, -5.45, 3, 1.6, 0.014, 0.55);
  chair(-9.3, -6.38, 0, "#33303f", true); screen(-9.95, 0.745, -5.38, Math.PI + 0.32, deskUV(0), 0.66); keys(-9.3, 0.745, -5.72, 0);
  k.box(-9.3, 0.1, -5.02, 2.0, 0.6, 0.03, P.walnut); mug(-8.75, 0.745, -5.6, P.violet);
  k.at(-8.4, 0.745, -5.3, -0.3, () => { k.soft(0, 0, 0, 0.32, 0.05, 0.24, "#f7d774", 0.01); k.soft(0.02, 0.05, 0.01, 0.3, 0.03, 0.22, "#ffffff", 0.004); });
  k.rod([-10.3, 0.75, -5.2], [-10.3, 1.1, -5.25], 0.01, P.amber, { mat: "metal" }); k.rod([-10.3, 1.1, -5.25], [-10.12, 1.2, -5.4], 0.01, P.amber, { mat: "metal" }); k.cone(-10.08, 1.13, -5.44, 0.07, 0.1, P.amber, { mat: "metal", seg: 12 });
  for (const [x, z, r] of [[-10.35, -3.75, Math.PI - 0.35], [-9.15, -3.75, Math.PI + 0.25]]) { // visitors' chairs
    k.at(x, 0, z, r, () => { k.soft(0, 0.34, 0, 0.58, 0.12, 0.56, "#b9845a", 0.05); k.soft(0, 0.44, -0.25, 0.58, 0.42, 0.1, "#b9845a", 0.05, { rx: 0.12 }); for (const a of [-1, 1]) for (const b of [-1, 1]) k.rod([a * 0.2, 0.35, b * 0.2], [a * 0.25, 0, b * 0.25], 0.014, P.walnut); });
    k.shade(x, z, 1, 1, 0.018, 0.45); g.block(x, z, 0.5, 0.5, 0.1);
  }
  k.at(-6.5, 0, -7.0, -Math.PI / 2, () => { // bookcase along the glass
    k.box(0, 0, -0.16, 1.7, 2.0, 0.03, P.walnut);
    for (const s of [-1, 0, 1]) k.box(s * 0.84, 0, 0, 0.035, 2.0, 0.32, P.walnut);
    for (let r = 0; r < 6; r += 1) k.box(0, r * 0.39 + 0.02, 0, 1.7, 0.03, 0.32, P.walnut);
    for (let r = 0; r < 5; r += 1) for (const s of [-0.42, 0.42]) {
      if ((r + (s > 0 ? 1 : 0)) % 4 === 3) { k.cyl(s - 0.15, r * 0.39 + 0.05, 0, 0.06, 0.16, P.coral, { r2: 0.04 }); k.ball(s + 0.15, r * 0.39 + 0.13, 0, 0.08, P.steel, { mat: "metal" }); } else books(s, r * 0.39 + 0.05, 0, 0.76, 0.27);
    }
  });
  g.block(-6.5, -7.0, 0.36, 1.7); k.shade(-6.6, -7, 1, 2.2, 0.018, 0.45);
  tv(k, x0 + 0.07, 1.62, -5.2, Math.PI / 2, 2.0, 1.25, WALL_UV.plan, P);
  k.at(x0 + 0.25, 0, -5.2, Math.PI / 2, () => { k.soft(0, 0.15, 0, 2.0, 0.42, 0.42, P.walnut, 0.02); for (const s of [-0.5, 0.5]) k.box(s, 0.2, 0.215, 0.92, 0.32, 0.01, "#7d583e"); k.cyl(-0.75, 0.57, 0, 0.06, 0.2, P.teal, { r2: 0.035 }); books(0.6, 0.57, 0, 0.4, 0.2); });
  g.block(x0 + 0.25, -5.2, 0.45, 2.0);
  plant(-11.45, -3.35, 1.3, 13); plant(-11.4, -7.4, 1.1, 11, P.violet);

  /* meeting room */
  k.soft(MEET_X, 0.71, MEET_Z, 3.7, 0.05, 1.35, P.oak, 0.025); k.soft(MEET_X, 0, MEET_Z, 2.2, 0.71, 0.45, P.white, 0.03); g.block(MEET_X, MEET_Z, 3.7, 1.35);
  k.shade(MEET_X, MEET_Z, 4.8, 2.4, 0.014, 0.6);
  for (let i = 0; i < 3; i += 1) for (const s of [-1, 1]) { const x = MEET_X - 1.2 + i * 1.2; chair(x, MEET_Z + s * 1.02, s > 0 ? Math.PI : 0, i % 2 ? P.teal : "#59617a"); g.block(x, MEET_Z + s * 1.02, 0.45, 0.45, 0.08); }
  k.soft(MEET_X, 0.76, MEET_Z, 0.16, 0.035, 0.16, P.black, 0.015); // conference phone
  for (const [x, z, r] of [[-2.6, -5.1, 0.2], [-0.4, -5.8, 2.9], [-1.4, -5.15, -0.1]]) { k.soft(x, 0.76, z, 0.21, 0.004, 0.29, "#ffffff", 0.001, { ry: r }); k.rod([x + 0.14, 0.767, z - 0.07], [x + 0.17, 0.767, z + 0.08], 0.005, P.blue); }
  mug(-2.15, 0.76, -5.8, P.coral); mug(-0.65, 0.76, -5.1, P.teal);
  tv(k, MEET_X, 1.72, z0 + 0.07, 0, 2.7, 1.68, WALL_UV.talk, P);
  lamp(MEET_X - 1, 2.12, MEET_Z, 1); lamp(MEET_X, 2.12, MEET_Z, 1); lamp(MEET_X + 1, 2.12, MEET_Z, 1);
  k.at(1.62, 0, -7.55, -0.55, () => { // whiteboard on wheels
    for (const s of [-1, 1]) { k.rod([s * 0.55, 0.05, 0], [s * 0.55, 1.95, 0], 0.018, P.steel, { mat: "metal" }); k.rod([s * 0.55, 0.05, -0.22], [s * 0.55, 0.05, 0.22], 0.018, P.steel, { mat: "metal" }); }
    k.soft(0, 0.85, 0, 1.2, 1.0, 0.03, "#ffffff", 0.01);
    for (const [x, y, c] of [[-0.42, 1.55, "#ffd166"], [-0.22, 1.55, "#ffd166"], [-0.42, 1.33, "#9ad9c7"], [0.1, 1.5, "#ff9aa2"], [0.3, 1.5, "#a5b8ff"], [0.3, 1.28, "#a5b8ff"]]) k.box(x, y, 0.02, 0.15, 0.15, 0.004, c);
    k.rod([-0.45, 1.12, 0.02], [0.4, 1.12, 0.02], 0.005, P.blue); k.rod([-0.45, 1.03, 0.02], [0.1, 1.03, 0.02], 0.005, P.coral);
  });
  g.block(1.62, -7.55, 1, 0.5); plant(-5.35, -7.5, 1.25, 12, P.teal);

  /* six desks: three pairs, face to face */
  POD_X.forEach((x, n) => {
    // a thin rug holds each pair of desks together, in the colour of its chairs
    k.box(x, 0.002, POD_Z, 4.3, 0.01, 3.2, ["#b9bfd2", "#b4c9c2", "#cdbcc4"][n], { mat: "carpet" }); k.box(x, 0.004, POD_Z, 4.06, 0.016, 2.96, ["#cdd2e0", "#c9d9d4", "#dccfd5"][n], { mat: "carpet" });
    table(x - 0.42, POD_Z, 1.75, 0.78, Math.PI / 2); table(x + 0.42, POD_Z, 1.75, 0.78, Math.PI / 2); g.block(x, POD_Z, 1.65, 1.75); k.shade(x, POD_Z, 3.0, 2.7, 0.026, 0.55);
    k.soft(x, 0.78, POD_Z, 0.04, 0.3, 1.66, ["#8b93ad", "#93a8a0", "#a89aa8"][n], 0.015); // felt between the two
    const a = 1 + n * 2;
    for (const s of [-1, 1]) {
      const i = s < 0 ? a : a + 1, face = s < 0 ? -Math.PI / 2 : Math.PI / 2, cx = x + s * 1.28;
      chair(cx, POD_Z, s < 0 ? Math.PI / 2 : -Math.PI / 2, ["#4a5170", "#4a5170", "#3f6e67", "#3f6e67", "#7a5561", "#7a5561"][i - 1]); g.block(cx, POD_Z, 0.5, 0.5, 0.05);
      screen(x + s * 0.17, 0.745, POD_Z + 0.02, face, deskUV(i), 0.66); keys(x + s * 0.58, 0.745, POD_Z, s < 0 ? Math.PI / 2 : -Math.PI / 2);
      k.at(x + s * 0.32, 0.745, POD_Z + s * 0.6, face + s * 0.35, () => { // laptop beside it
        k.soft(0, 0, 0.1, 0.32, 0.012, 0.22, P.steel, 0.004, { mat: "metal" }); k.soft(0, 0.012, -0.02, 0.32, 0.2, 0.008, P.steel, 0.003, { mat: "metal", rx: -0.28 }); k.sheet(0, 0.112, -0.012, 0.3, 0.18, "#8f9dc9", { mat: "glow", rx: -0.28 });
      });
      mug(x + s * 0.45, 0.745, POD_Z - s * 0.52, [P.coral, P.teal, P.amber, P.violet, P.blue, P.white][i - 1]);
      k.at(x + s * 0.72, 0, POD_Z - 0.62, 0, () => { k.soft(0, 0.06, 0, 0.36, 0.5, 0.42, P.white, 0.015); for (let r = 0; r < 3; r += 1) k.box(s * 0.183, 0.1 + r * 0.155, 0, 0.006, 0.02, 0.16, P.mid, { mat: "metal" }); });
      if (i % 3 === 0) { k.cyl(x + s * 0.14, 0.745, POD_Z + 0.7, 0.05, 0.09, P.pot); for (let q = 0; q < 6; q += 1) k.put(LEAF, x + s * 0.14, 0.82, POD_Z + 0.7, P.leaf2, { ry: q * 1.05, rx: 0.5, sx: 0.4, sy: 0.45, sz: 0.4 }); }
      if (i % 3 === 1) { k.rod([x + s * 0.12, 0.745, POD_Z - 0.72], [x + s * 0.12, 1.1, POD_Z - 0.72], 0.009, P.dark, { mat: "metal" }); k.soft(x + s * 0.24, 1.09, POD_Z - 0.72, 0.3, 0.018, 0.05, P.dark, 0.008); k.box(x + s * 0.24, 1.084, POD_Z - 0.72, 0.26, 0.006, 0.035, "#fff0c9", { mat: "glow" }); }
      if (i % 3 === 2) { k.box(x + s * 0.3, 0.745, POD_Z - 0.68, 0.2, 0.04, 0.26, P.coral); k.box(x + s * 0.3, 0.785, POD_Z - 0.67, 0.18, 0.03, 0.24, P.blue); }
    }
    k.at(x, 2.35, POD_Z, 0, () => { k.soft(0, 0, 0, 0.12, 0.06, 1.9, P.dark, 0.02); k.box(0, -0.006, 0, 0.09, 0.008, 1.84, "#fff2d6", { mat: "glow" }); for (const s of [-0.8, 0.8]) k.rod([0, 0.06, s], [0, 0.75, s], 0.004, P.dark); });
  });
  tv(k, x0 + 0.14, 1.72, 1.85, Math.PI / 2, 4.3, 1.68, WALL_UV.team, P); // the team's big screen
  k.at(x0 + 0.3, 0, 1.85, Math.PI / 2, () => { k.soft(0, 0.12, 0, 4.4, 0.46, 0.42, P.white, 0.02); for (let i = 0; i < 4; i += 1) k.box(-1.65 + i * 1.1, 0.16, 0.213, 1.06, 0.38, 0.008, i % 2 ? P.cream : P.oak); k.cyl(-1.9, 0.58, 0, 0.08, 0.22, P.amber, { r2: 0.05 }); books(1.6, 0.58, 0, 0.7, 0.2); });
  g.block(x0 + 0.3, 1.85, 0.45, 4.4);

  /* kitchen */
  k.soft(6.2, 0, -7.62, 5.4, 0.88, 0.62, P.white, 0.015); k.soft(6.2, 0.88, -7.6, 5.5, 0.045, 0.68, P.walnut, 0.012); g.block(6.2, -7.6, 5.5, 0.7); k.shade(6.2, -7.3, 6.2, 1.4, 0.014, 0.5);
  for (let i = 0; i < 6; i += 1) { k.box(3.95 + i * 0.9, 0.1, -7.305, 0.84, 0.74, 0.01, i % 3 === 1 ? "#cfd8d3" : "#e6e2da"); k.box(3.95 + i * 0.9 + 0.3, 0.68, -7.295, 0.16, 0.015, 0.015, P.steel, { mat: "metal" }); }
  for (let r = 0; r < 4; r += 1) for (let i = 0; i < 18; i += 1) k.box(3.65 + i * 0.3 + (r % 2 ? 0.15 : 0), 0.95 + r * 0.125, z0 + 0.012, 0.285, 0.112, 0.014, (i * 7 + r * 5) % 11 ? "#d5e3df" : "#b7d0ca"); // tiles
  k.at(4.6, 0.925, -7.62, 0, () => { k.soft(0, 0, 0, 0.36, 0.42, 0.4, P.black, 0.03, { mat: "metal" }); k.box(0, 0.12, 0.17, 0.22, 0.14, 0.08, "#33363f"); k.box(0, 0.34, 0.203, 0.2, 0.05, 0.004, "#79e0c0", { mat: "glow" }); k.cyl(0, 0.02, 0.24, 0.032, 0.07, P.white); k.soft(0, 0, 0.26, 0.3, 0.015, 0.16, P.steel, 0.004, { mat: "metal" }); });
  for (let i = 0; i < 4; i += 1) mug(5.1 + i * 0.12, 0.925, -7.7 + (i % 2) * 0.1, [P.coral, P.white, P.teal, P.amber][i]);
  k.soft(6.7, 0.9, -7.6, 0.6, 0.03, 0.42, P.steel, 0.01, { mat: "metal" }); k.rod([6.7, 0.92, -7.84], [6.7, 1.22, -7.84], 0.014, P.steel, { mat: "metal" }); k.rod([6.7, 1.22, -7.84], [6.7, 1.2, -7.65], 0.014, P.steel, { mat: "metal" });
  k.cyl(7.6, 0.925, -7.6, 0.16, 0.06, P.oak, { r2: 0.2 }); for (const [a, b, c] of [[-0.06, 0, "#e8735a"], [0.06, 0.04, "#8bc34a"], [0, -0.07, "#f2b134"], [0.02, 0.02, "#e8735a"]]) k.ball(7.6 + a, 1.0 + (c === "#e8735a" ? 0.03 : 0), -7.6 + b, 0.05, c, { seg: 9 });
  k.box(4.75, 1.62, -7.85, 2.1, 0.035, 0.26, P.walnut); books(4.3, 1.655, -7.85, 0.7, 0.2); for (let i = 0; i < 5; i += 1) k.cyl(4.95 + i * 0.16, 1.655, -7.85, 0.05, 0.15, ["#e9e4dc", "#c9d7c4", "#e9c9a0", "#e9e4dc", "#c2c9dc"][i]);
  tv(k, 7.3, 2.0, z0 + 0.06, 0, 1.75, 1.0, WALL_UV.info, P);
  k.at(9.75, 0, -6.95, 0, () => { /* the window's bench */ k.soft(0.7, 0.34, -0.45, 2.3, 0.1, 0.55, P.oak, 0.02); k.box(-0.3, 0, -0.45, 0.05, 0.34, 0.5, P.dark); k.box(1.7, 0, -0.45, 0.05, 0.34, 0.5, P.dark); k.soft(0.3, 0.44, -0.45, 0.5, 0.1, 0.48, P.teal, 0.04); k.soft(1.2, 0.44, -0.45, 0.5, 0.1, 0.48, P.amber, 0.04); });
  g.block(10.45, -7.4, 2.3, 0.55); plant(8.75, -7.35, 0.95, 10, P.coral, 0.85);
  k.soft(6.2, 1.02, -4.95, 1.9, 0.045, 0.72, P.oak, 0.02); k.box(5.5, 0, -4.95, 0.06, 1.02, 0.5, P.dark, { mat: "metal" }); k.box(6.9, 0, -4.95, 0.06, 1.02, 0.5, P.dark, { mat: "metal" }); g.block(6.2, -4.95, 1.9, 0.72); k.shade(6.2, -4.95, 2.6, 1.5, 0.014, 0.45);
  for (const [x, z] of [[5.6, -5.6], [6.25, -5.65], [6.9, -5.6]]) { k.cyl(x, 0, z, 0.17, 0.02, P.dark, { mat: "metal" }); k.cyl(x, 0.02, z, 0.022, 0.66, P.dark, { mat: "metal", seg: 8 }); k.cyl(x, 0.68, z, 0.17, 0.06, P.coral, { seg: 18 }); g.block(x, z, 0.3, 0.3, 0.05); }
  mug(5.9, 1.065, -4.85, P.violet); mug(6.6, 1.065, -5.05, P.amber); lamp(5.75, 2.05, -4.95, 1.05); lamp(6.65, 2.05, -4.95, 1.05);
  k.sheet(3.35, 2.25, z0 + 0.02, 0.6, 0.6, "#ffffff", { mat: "wall", uv: WALL_UV.clock }); k.ring(3.35, 2.25, z0 + 0.025, 0.3, 0.022, P.dark, { mat: "metal" });

  /* way in: logo wall, door mat, coat stand */
  k.at(x1 - 0.1, 0, -4.05, -Math.PI / 2, () => { k.soft(0, 0, 0, 2.6, 2.45, 0.14, "#2a2440", 0.02); k.sheet(0, 1.5, 0.076, 2.3, 1.24, "#ffffff", { mat: "wall", uv: WALL_UV.logo }); k.box(0, 0.35, 0.074, 2.3, 0.02, 0.01, "#9f8cff", { mat: "glow" }); });
  g.block(x1 - 0.1, -4.05, 0.2, 2.6); k.put(plate(), 10.9, 0.014, -1.9, "#3b3d49", { sx: 1.7, sz: 1.2 });

  /* server corner */
  k.at(10.75, 0, 0.55, 0, () => {
    for (const s of [-0.42, 0.42]) {
      k.soft(s, 0, 0, 0.72, 2.0, 0.85, "#1b1d25", 0.02, { mat: "metal" }); k.box(s, 0.08, 0.428, 0.62, 1.84, 0.006, "#0f1016");
      for (let r = 0; r < 14; r += 1) {
        k.box(s, 0.13 + r * 0.128, 0.434, 0.58, 0.1, 0.006, r % 4 === 3 ? "#262a36" : "#20232d");
        for (let q = 0; q < 4; q += 1) if ((r * 5 + q * 3) % 4) k.box(s - 0.24 + q * 0.035, 0.17 + r * 0.128, 0.439, 0.014, 0.014, 0.004, (r + q) % 5 ? "#53e0a1" : "#5aa9ff", { mat: "glow" });
        for (let q = 0; q < 5; q += 1) k.box(s + 0.02 + q * 0.05, 0.16 + r * 0.128, 0.439, 0.028, 0.034, 0.003, "#0c0d12");
      }
    }
  });
  g.block(10.75, 0.55, 1.6, 0.9); k.shade(10.75, 0.6, 2.2, 1.6, 0.014, 0.6);
  k.at(8.6, 0, 0.45, 0, () => { /* printer */ k.soft(0, 0, 0, 0.95, 0.55, 0.55, P.oak, 0.015); k.soft(0, 0.55, 0, 0.62, 0.34, 0.5, "#e9ebef", 0.03); k.box(0, 0.68, 0.253, 0.44, 0.04, 0.01, "#2a2d36"); k.box(0.0, 0.66, 0.31, 0.3, 0.008, 0.14, "#ffffff"); k.box(0.2, 0.84, 0.252, 0.12, 0.03, 0.006, "#69b7ff", { mat: "glow" }); });
  g.block(8.6, 0.45, 0.95, 0.55); k.shade(8.6, 0.5, 1.5, 1.1, 0.014, 0.45);

  /* lounge, with a low row of plants between it and the desks */
  k.soft(5.1, 0, 4.0, 0.4, 0.46, 2.3, P.white, 0.02); k.box(5.1, 0.46, 4.0, 0.32, 0.012, 2.2, P.soil); k.box(5.1, 0.03, 4.0, 0.41, 0.03, 2.31, P.oak); g.block(5.1, 4.0, 0.4, 2.3); k.shade(5.1, 4.0, 1.1, 2.9, 0.014, 0.5);
  for (let i = 0; i < 26; i += 1) { const z = 2.95 + (i / 25) * 2.1, a = i * 2.4, h = 0.24 + ((i * 7) % 5) * 0.05, dx = Math.sin(a) * 0.16; k.rod([5.1, 0.46, z], [5.1 + dx, 0.46 + h, z + Math.cos(a) * 0.1], 0.006, "#5d7a45"); k.put(LEAF, 5.1 + dx, 0.45 + h, z + Math.cos(a) * 0.1, i % 3 ? P.leaf : P.leaf2, { ry: a, rx: 0.5, sx: 0.75, sy: 0.85, sz: 0.75 }); }
  k.put(disc(), 8.1, 0.012, 4.15, "#d8c7ae", { mat: "carpet", sx: 2.6, sz: 2.0 }); k.put(disc(), 8.1, 0.015, 4.15, "#c9b394", { mat: "carpet", sx: 2.2, sz: 1.65 });
  const sofa = (x, z, w, ry, c, c2) => { k.at(x, 0, z, ry, () => {
    k.soft(0, 0.12, 0, w, 0.26, 0.86, c, 0.06, { seg: 2 }); k.soft(0, 0.3, -0.36, w, 0.46, 0.2, c, 0.08, { seg: 2 }); for (const s of [-1, 1]) k.soft(s * (w / 2 - 0.09), 0.2, 0, 0.18, 0.4, 0.86, c, 0.07, { seg: 2 });
    const n = Math.max(1, Math.round((w - 0.4) / 0.8)); for (let i = 0; i < n; i += 1) k.soft(-w / 2 + 0.2 + ((i + 0.5) * (w - 0.4)) / n, 0.36, 0.05, (w - 0.44) / n, 0.12, 0.66, c2, 0.05, { seg: 2 });
    for (const a of [-1, 1]) for (const b of [-1, 1]) k.cyl(a * (w / 2 - 0.12), 0, b * 0.32, 0.018, 0.13, P.walnut, { seg: 6 });
  }); k.shade(x, z, w + 0.6, 1.5, 0.018, 0.55, 0); };
  sofa(7.7, 5.95, 2.5, Math.PI, "#5f6fa8", "#6c7dba"); g.block(7.7, 5.95, 2.5, 0.86, 0.1); sofa(10.85, 3.35, 0.95, -Math.PI / 2, "#c98254", "#d8926a"); g.block(10.85, 3.35, 0.86, 0.95, 0.1);
  k.soft(6.75, 0.5, 5.95, 0.36, 0.34, 0.12, P.amber, 0.05, { rx: 0.35, rz: 0.15 }); k.soft(8.65, 0.5, 5.95, 0.36, 0.34, 0.12, P.coral, 0.05, { rx: 0.35, rz: -0.2 });
  k.cyl(8.1, 0.34, 4.2, 0.55, 0.035, P.walnut, { seg: 28 }); for (let i = 0; i < 3; i += 1) k.rod([8.1, 0.34, 4.2], [8.1 + Math.sin(i * 2.1) * 0.4, 0, 4.2 + Math.cos(i * 2.1) * 0.4], 0.018, P.dark, { mat: "metal" }); g.block(8.1, 4.2, 0.9, 0.9, 0.05); k.shade(8.1, 4.2, 1.6, 1.6, 0.019, 0.5);
  k.box(7.95, 0.375, 4.1, 0.24, 0.02, 0.32, P.blue, { ry: 0.3 }); k.box(7.96, 0.395, 4.11, 0.22, 0.02, 0.3, "#f3efe6", { ry: 0.1 }); k.cyl(8.38, 0.375, 4.35, 0.05, 0.12, P.teal, { r2: 0.03 }); mug(8.2, 0.375, 4.5, P.white);
  k.rod([5.85, 0, 6.35], [5.85, 1.7, 6.35], 0.014, P.dark, { mat: "metal" }); k.cyl(5.85, 0, 6.35, 0.15, 0.02, P.dark); k.cone(5.85, 1.55, 6.35, 0.22, 0.28, "#f1e3c4", { mat: "glow", seg: 18 }); g.block(5.85, 6.35, 0.3, 0.3, 0.1);
  plant(11.35, 5.9, 1.55, 15, P.pot, 1.15); plant(9.6, 6.55, 1.0, 10, P.violet, 0.9);

  /* reading corner by the window, and the plan table */
  k.put(disc(), -9.3, 0.012, 5.6, "#b9c4c0", { mat: "carpet", sx: 1.7, sz: 1.5 });
  sofa(-9.5, 5.55, 0.95, Math.PI / 2, "#4f8d80", "#5b9d8f"); g.block(-9.5, 5.55, 0.86, 0.95, 0.1); k.cyl(-8.75, 0, 6.35, 0.2, 0.44, P.oak, { seg: 20 }); mug(-8.8, 0.44, 6.3, P.coral); g.block(-8.75, 6.35, 0.4, 0.4, 0.1);
  plant(-11.35, 6.75, 1.45, 14, P.amber, 1.1); plant(-11.4, 4.75, 0.9, 9, P.pot, 0.8);
  k.soft(-3.2, 0.9, 5.75, 2.4, 0.05, 1.0, P.white, 0.02); for (const a of [-1, 1]) k.box(-3.2 + a, 0, 5.75, 0.08, 0.9, 0.8, P.oak); k.box(-3.2, 0.3, 5.75, 1.92, 0.035, 0.75, P.oak); g.block(-3.2, 5.75, 2.4, 1.0); k.shade(-3.2, 5.75, 3.2, 1.8, 0.014, 0.5);
  k.box(-3.7, 0.952, 5.7, 0.85, 0.004, 0.6, "#dbe6ff", { ry: 0.12 }); k.box(-3.75, 0.957, 5.65, 0.6, 0.002, 0.03, P.blue, { ry: 0.12 }); k.box(-3.65, 0.957, 5.85, 0.4, 0.002, 0.03, P.blue, { ry: 0.12 });
  k.box(-2.55, 0.952, 5.85, 0.3, 0.05, 0.22, P.coral); k.box(-2.53, 1.0, 5.85, 0.28, 0.04, 0.2, "#f3efe6"); for (let i = 0; i < 5; i += 1) k.rod([-2.25 + i * 0.02, 0.95, 5.5], [-2.27 + i * 0.03, 1.13, 5.48], 0.005, [P.blue, P.coral, P.amber, P.teal, P.violet][i]); k.cyl(-2.23, 0.95, 5.5, 0.045, 0.11, P.dark);
  for (let i = 0; i < 4; i += 1) k.box(-3.9 + i * 0.42, 0.335, 5.75, 0.34, 0.24, 0.6, i % 2 ? P.cream : "#b8c1d6");
  plant(1.3, 6.4, 1.2, 12, P.teal); plant(4.95, 0.1, 1.3, 12, P.pot); plant(3.35, -7.45, 0.6, 7, P.amber, 0.6);
  // pictures
  for (const [x, z, ry, c1, c2] of [[-11.96, -7.05, Math.PI / 2, "#e8735a", "#f3c26b"], [x0 + 0.1, -1.75, Math.PI / 2, "#5fa8a0", "#304f73"]]) k.at(x, 1.35, z, ry, () => { k.soft(0, 0, 0, 0.66, 0.86, 0.03, P.white, 0.008); k.box(0, 0.06, 0.017, 0.54, 0.74, 0.004, "#f6efe2"); k.cyl(0.04, 0.48, 0.02, 0.15, 0.004, c1, { rx: Math.PI / 2, seg: 24 }); k.box(-0.08, 0.14, 0.021, 0.3, 0.2, 0.004, c2, { rz: 0.2 }); });
  return { parts: k.build(), grid: g };
}

const LEAF = leaf(0.2, 0.34);

function tv(k, x, y, z, ry, w, h, uv, P2) {
  k.at(x, y, z, ry, () => {
    k.soft(0, -h / 2, 0, w, h, 0.06, P2.black, 0.015, { mat: "metal" });
    k.sheet(0, 0, 0.034, w - 0.07, h - 0.07, "#ffffff", { mat: "wall", uv });
    k.box(w / 2 - 0.12, -h / 2 + 0.012, 0.034, 0.03, 0.008, 0.004, "#ff5d5d", { mat: "glow" });
  });
}

// flat ground pieces with their own texture scale
let PLATE = null, DISC = null;
import { CircleGeometry, PlaneGeometry } from "three";
function plate() { return (PLATE ||= new PlaneGeometry(1, 1).rotateX(-Math.PI / 2)); }
function disc() { return (DISC ||= new CircleGeometry(1, 40).rotateX(-Math.PI / 2)); }
