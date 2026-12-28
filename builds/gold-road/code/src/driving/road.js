// Where along the road is the car, and where is the road again after a mishap. One number for each metre, so asking costs nothing while driving.
import { clamp } from '../core/springs.js';
export class Road {
  // path.at(s) gives p (middle), t (along), r (right). joints: their places in metres, rising. span: [from, to] in metres. closed: a lap, the end is the start. joint: metres between two joints
  constructor(path, { span, closed = false, joint = 12, joints = null, width = 9.5 } = {}) {
    const [a, b] = span, n = this.n = Math.max(2, Math.round(b - a)), D = this.d = new Float32Array((n + 1) * 7); this.from = a; this.step = (b - a) / n; this.length = b - a; this.closed = closed; this.joints = joints || Array.from({ length: Math.floor((b - a) / joint) }, (_, i) => a + (i + 1) * joint); this.next = 0; this.s = a; this.off = 99; this.side = 0;
    for (let i = 0; i <= n; i++) { const f = path.at(Math.min(b - 1e-3, a + i * this.step)); D.set([f.p[0], f.p[1], f.p[2], f.t[0], f.t[1], f.t[2], f.w || width], i * 7); }
    // how much it bends at each metre (1/m, + is left in the direction of the road), over 14 m, so that no joint of two pieces is felt
    const K = this.k = new Float32Array(n + 1), g = Math.max(1, Math.round(7 / this.step)), at = i => (closed ? ((i % n) + n) % n : clamp(i, 0, n)) * 7; for (let i = 0; i <= n; i++) { const a = at(i - g), b = at(i + g), x = Math.atan2(D[b + 3], D[b + 5]) - Math.atan2(D[a + 3], D[a + 5]); K[i] = Math.atan2(Math.sin(x), Math.cos(x)) / (2 * g * this.step); }
  }
  wrap(s) { return this.closed ? this.from + (((s - this.from) % this.length) + this.length) % this.length : clamp(s, this.from, this.from + this.length); }
  // place, direction, width at s metres: out = { x, y, z, tx, ty, tz, w }
  at(s, o = {}) { const f = clamp((this.wrap(s) - this.from) / this.step, 0, this.n - 1e-6), i = Math.floor(f), t = f - i, D = this.d, a = i * 7, b = a + 7, m = k => D[a + k] + (D[b + k] - D[a + k]) * t; o.x = m(0); o.y = m(1); o.z = m(2); o.tx = m(3); o.ty = m(4); o.tz = m(5); o.w = m(6); return o; }
  bend(s) { const f = clamp((this.wrap(s) - this.from) / this.step, 0, this.n - 1e-6), i = Math.floor(f); return this.k[i] + (this.k[i + 1] - this.k[i]) * (f - i); }
  // did this point roll over a joint between two steps?
  crossed(s0, s1) { if (Math.abs(s1 - s0) > 5) return false; const J = this.joints, lo = Math.min(s0, s1), hi = Math.max(s0, s1); let a = 0, b = J.length; while (a < b) { const c = a + b >> 1; if (J[c] <= lo) a = c + 1; else b = c; } return a < J.length && J[a] <= hi; }
  // from the last place on, twice a small step. Loses it only when the car is put somewhere else, then find() is asked
  track(x, y, z) { const o = this.now ||= {}; for (let i = 0; i < 2; i++) { this.at(this.s, o); this.s = this.wrap(this.s + clamp((x - o.x) * o.tx + (y - o.y) * o.ty + (z - o.z) * o.tz, -12, 12)); } this.at(this.s, o); this.side = (x - o.x) * -o.tz + (z - o.z) * o.tx; this.off = Math.hypot(x - o.x, y - o.y, z - o.z); return this.s; }
  // the whole road once: height counts double, so that a bridge over the car is not taken for its road
  find(x, y, z) { let best = 1e18, s = this.from; const D = this.d; for (let i = 0; i <= this.n; i++) { const a = i * 7, dx = x - D[a], dy = (y - D[a + 1]) * 2, dz = z - D[a + 2], l = dx * dx + dy * dy + dz * dz; if (l < best) { best = l; s = this.from + i * this.step; } } this.s = s; return this.track(x, y, z); }
}
// The joints of the map's lap: every road counts its own from its start.
// zero: the loop metre where the path counts from.
export const lapJoints = (loop, zero = 0) => loop?.pieces?.flatMap(p => { const n = p.road.joints || 0, out = []; if (n) for (let r = Math.ceil(Math.min(p.from, p.to) / n) * n; r < Math.max(p.from, p.to); r += n) out.push(p.start + (r - p.from) * p.dir); return out; }).map(j => (((j - zero) % loop.length) + loop.length) % loop.length).sort((a, b) => a - b) || null;
