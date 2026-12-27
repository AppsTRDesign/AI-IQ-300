// Ways through the office. The floor is a small grid; furniture, walls and glass block its cells, doors stay open.

const CELL = 0.25;

export class Grid {
  constructor(x0, z0, x1, z1) {
    Object.assign(this, { x0, z0, w: Math.round((x1 - x0) / CELL), h: Math.round((z1 - z0) / CELL) });
    this.shut = new Uint8Array(this.w * this.h);
  }
  cell(x, z) { return [Math.floor((x - this.x0) / CELL), Math.floor((z - this.z0) / CELL)]; }
  // a piece of furniture with its middle at x, z; pad: the room a walking person needs beside it
  block(x, z, w, d, pad = 0.2) {
    const [i0, j0] = this.cell(x - w / 2 - pad, z - d / 2 - pad), [i1, j1] = this.cell(x + w / 2 + pad, z + d / 2 + pad);
    for (let j = Math.max(0, j0); j <= Math.min(this.h - 1, j1); j += 1) for (let i = Math.max(0, i0); i <= Math.min(this.w - 1, i1); i += 1) this.shut[j * this.w + i] = 1;
  }
  open(x, z, w, d) {
    const [i0, j0] = this.cell(x - w / 2, z - d / 2), [i1, j1] = this.cell(x + w / 2, z + d / 2);
    for (let j = Math.max(0, j0); j <= Math.min(this.h - 1, j1); j += 1) for (let i = Math.max(0, i0); i <= Math.min(this.w - 1, i1); i += 1) this.shut[j * this.w + i] = 0;
  }
  free(i, j) { return i >= 0 && j >= 0 && i < this.w && j < this.h && !this.shut[j * this.w + i]; }
  // the free cell next to a place (a chair stands on a blocked one)
  near(x, z) {
    const [ci, cj] = this.cell(x, z);
    if (this.free(ci, cj)) return [ci, cj];
    let best = null, far = 1e9;
    for (let r = 1; r < 10 && !best; r += 1) for (let j = cj - r; j <= cj + r; j += 1) for (let i = ci - r; i <= ci + r; i += 1) {
      const d = (i - ci) ** 2 + (j - cj) ** 2;
      if (d < far && this.free(i, j)) { far = d; best = [i, j]; }
    }
    return best;
  }
  sees(a, b) { // nothing blocked between two cells
    const n = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) * 2 || 1;
    for (let k = 0; k <= n; k += 1) if (!this.free(Math.round(a[0] + ((b[0] - a[0]) * k) / n), Math.round(a[1] + ((b[1] - a[1]) * k) / n))) return false;
    return true;
  }
  // A*: the corner points of the way from one place to another, [] when they are together already, null without a way
  find(x, z, tx, tz) {
    const from = this.near(x, z), to = this.near(tx, tz), { w, h } = this;
    if (!from || !to) return null;
    const start = from[1] * w + from[0], goal = to[1] * w + to[0];
    const cost = new Float32Array(w * h).fill(Infinity), back = new Int32Array(w * h).fill(-1), done = new Uint8Array(w * h);
    const heap = [[0, start]];
    const push = (e) => { let i = heap.push(e) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => {
      const top = heap[0], last = heap.pop();
      if (heap.length) {
        heap[0] = last;
        for (let i = 0; ;) { let k = 2 * i + 1; if (k >= heap.length) break; if (k + 1 < heap.length && heap[k + 1][0] < heap[k][0]) k += 1; if (heap[i][0] <= heap[k][0]) break; [heap[k], heap[i]] = [heap[i], heap[k]]; i = k; }
      }
      return top;
    };
    cost[start] = 0;
    while (heap.length) {
      const at = pop()[1];
      if (at === goal) break;
      if (done[at]) continue;
      done[at] = 1;
      const i = at % w, j = (at - i) / w;
      for (let dj = -1; dj <= 1; dj += 1) for (let di = -1; di <= 1; di += 1) {
        if (!di && !dj) continue;
        const ni = i + di, nj = j + dj;
        if (!this.free(ni, nj) || (di && dj && (!this.free(ni, j) || !this.free(i, nj)))) continue;
        const n = nj * w + ni, c = cost[at] + (di && dj ? 1.4142 : 1);
        if (c < cost[n]) { cost[n] = c; back[n] = at; push([c + Math.hypot(ni - to[0], nj - to[1]), n]); }
      }
    }
    if (start !== goal && back[goal] < 0) return null;
    const cells = [];
    for (let at = goal; at >= 0; at = back[at]) cells.unshift([at % w, Math.floor(at / w)]);
    const out = [];
    for (let i = 0; i < cells.length - 1;) { // straight lines instead of steps
      let k = cells.length - 1;
      while (k > i + 1 && !this.sees(cells[i], cells[k])) k -= 1;
      out.push(cells[k]);
      i = k;
    }
    return out.map(([i, j]) => [this.x0 + (i + 0.5) * CELL, this.z0 + (j + 0.5) * CELL]);
  }
}
