// Where the car is on the loop, and the laps. No drawing in here, Node can test it: node tools/check/laps.mjs
export class Route {
  constructor(loop, step = 2) {
    const n = this.n = Math.round(loop.length / step); this.length = loop.length; this.step = loop.length / n; this.p = new Float32Array(n * 3); this.w = new Float32Array(n);
    for (let i = 0; i < n; i++) { const o = loop.at(i * this.step); this.p.set(o.p, i * 3); this.w[i] = o.w; } this.out = { s: 0, side: 0, h: 0, on: false };
  }
  // the nearest place of the loop: s metres along it, side metres to the right, h metres above, on: really on that road. Roads above each other are 3 m and more apart, so height counts three times
  find(x, y, z) {
    const { p, n, out } = this; let b = 1e12, k = 0; for (let i = 0, j = 0; i < n; i++, j += 3) { const dx = p[j] - x, dy = (p[j + 1] - y) * 3, dz = p[j + 2] - z, d = dx * dx + dy * dy + dz * dz; if (d < b) { b = d; k = i; } }
    // between two points
    const a = (k + n - 1) % n * 3, c = (k + 1) % n * 3, tx = p[c] - p[a], tz = p[c + 2] - p[a + 2], l = Math.hypot(tx, tz) || 1, X = x - p[k * 3], Z = z - p[k * 3 + 2], f = (X * tx + Z * tz) / l;
    out.s = (k * this.step + Math.max(-this.step, Math.min(this.step, f)) + this.length) % this.length; out.side = (-X * tz + Z * tx) / l; out.h = y - p[k * 3 + 1]; out.on = Math.abs(out.side) < this.w[k] / 2 + 2 && Math.abs(out.h) < 4; return out;
  }
}
// line: metre of the loop where it lies. A lap counts when the whole loop was driven, a gap of up to GAP metres (a jump, R) is forgiven. Every crossing forwards starts the clock again.
const GAP = 400;
export class Laps {
  constructor(length, line, best = null) { this.length = length; this.line = line; this.best = best; this.lap = 0; this.start = 0; this.last = null; this.far = 0; this.was = null; this.crossed = 0; }
  // s: metre of the loop at the car's nose, on: it is on the road, now: seconds of the game's clock. Says 'start', 'lap' or 'again' in the picture in which the line is crossed
  update(s, on, now, dt) {
    const L = this.length, u = ((s - this.line) % L + L) % L, d = u > L / 2 ? u - L : u, was = this.was; this.was = on ? d : null; if (this.lap && on && u > this.far && u < this.far + GAP) this.far = u;
    if (!on || was === null || !(was < 0 && d >= 0) || d - was > 25) return '';
    const t = now - dt * d / (d - was || 1), whole = this.lap > 0 && this.far > L - GAP; this.crossed = t; let say = this.lap ? 'again' : 'start';
    if (whole) { this.last = t - this.start; this.record = this.best === null || this.last < this.best; if (this.record) this.best = this.last; this.lap++; say = 'lap'; } else if (!this.lap) this.lap = 1;
    this.start = t; this.far = 0; return say;
  }
  time(now) { return this.lap ? Math.max(0, now - this.start) : 0; }
}
export const clock = t => { const x = Math.floor(t * 10 + 1e-6), m = Math.floor(x / 600), s = x / 10 - m * 60; return `${m}:${s < 9.95 ? '0' : ''}${s.toFixed(1)}`; };
