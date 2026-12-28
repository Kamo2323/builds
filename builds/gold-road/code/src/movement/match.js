// Motion matching: finds the recorded frame that best continues her pose and goes where the keys ask. After Clavet (GDC 2016) and Daniel Holden's open code (MIT).
// 27 numbers per frame, seen from the root: ankles, their speed, hip speed, path and facing in 1/3, 2/3 and 1 second.
import { B, Pose } from './library.js'; import { wrap } from './math.js';
export const DIM = 27, TIMES = [1 / 3, 2 / 3, 1], TAG = { idle: 1, walk: 2, run: 4, back: 8, side: 16, wade: 32 }, WEIGHT = { foot: .75, footSpeed: 1, hip: 1, path: 1, face: 1.5 }, AHEAD = 6, OPEN = 24;      // OPEN: the last .8 s of a clip that ends on the move are never entered, only played: there the path is a guess, and two such ends used to take turns for ever
export class Matcher {
  constructor(lib, weight = WEIGHT) {
    this.lib = lib; const N = lib.frames, F = this.F = new Float32Array(N * DIM), pose = new Pose(), foot = new Float32Array(N * 6), n = lib.half, R = lib.root, r = lib.rate; this.speed = new Float32Array(N);
    for (let i = 0; i < n; i++) { lib.sample(i, pose); lib.fk(pose, lib.wp, lib.wq, 1, 2); lib.fk(pose, lib.wp, lib.wq, 17, 25); this.#keep(lib, foot, i, n); }
    // foot speed seen from the root's axes, but over the ground
    for (const c of lib.clips) for (let i = c.start; i < c.end; i++) {
      const o = i * DIM, a = Math.max(c.start, i - 1), b = Math.min(c.end - 1, i + 1), k = r / (b - a), y = R[i * 3 + 2], s = Math.sin(y), q = Math.cos(y);
      for (let f = 0; f < 2; f++) { const g = f * 3; for (let x = 0; x < 3; x++) F[o + g + x] = foot[i * 6 + g + x]; const w = (j, out) => { const Y = R[j * 3 + 2], S = Math.sin(Y), Q = Math.cos(Y), x = foot[j * 6 + g], z = foot[j * 6 + g + 2]; T[out] = R[j * 3] + x * Q + z * S; T[out + 1] = foot[j * 6 + g + 1]; T[out + 2] = R[j * 3 + 1] - x * S + z * Q; }; w(a, 0); w(b, 3); const X = (T[3] - T[0]) * k, Z = (T[5] - T[2]) * k; F[o + 6 + g] = X * q - Z * s; F[o + 7 + g] = (T[4] - T[1]) * k; F[o + 8 + g] = X * s + Z * q; }
      const h = j => { const Y = R[j * 3 + 2], S = Math.sin(Y), Q = Math.cos(Y), x = lib.pel[j * 3] / 8000, z = lib.pel[j * 3 + 2] / 8000; T[6] = R[j * 3] + x * Q + z * S; T[7] = R[j * 3 + 1] - x * S + z * Q; }; h(b); const bx = T[6], bz = T[7]; h(a); const X = (bx - T[6]) * k, Z = (bz - T[7]) * k; F[o + 12] = X * q - Z * s; F[o + 13] = (lib.pel[b * 3 + 1] - lib.pel[a * 3 + 1]) / 8000 * k; F[o + 14] = X * s + Z * q; this.speed[i] = Math.hypot(X, Z);
      for (let t = 0; t < 3; t++) { this.ahead(c, i + TIMES[t] * r, T); const X = T[0] - R[i * 3], Z = T[1] - R[i * 3 + 1], Y = wrap(T[2] - y); F[o + 15 + t * 2] = X * q - Z * s; F[o + 16 + t * 2] = X * s + Z * q; F[o + 21 + t * 2] = Math.sin(Y); F[o + 22 + t * 2] = Math.cos(Y); }
    }
    // the speed of a clip without the ups and downs inside a step
    { const v = Float32Array.from(this.speed); for (const c of lib.clips) for (let i = c.start; i < c.end; i++) { const a = Math.max(c.start, i - 9), b = Math.min(c.end, i + 10); let s = 0; for (let k = a; k < b; k++) s += v[k]; this.speed[i] = s / (b - a); } }
    // every group gets the same say, then its weight
    const mean = this.mean = new Float32Array(DIM), scale = this.scale = new Float32Array(DIM); for (let i = 0; i < N; i++) for (let d = 0; d < DIM; d++) mean[d] += F[i * DIM + d] / N; const dev = new Float64Array(DIM); for (let i = 0; i < N; i++) for (let d = 0; d < DIM; d++) dev[d] += (F[i * DIM + d] - mean[d]) ** 2 / N;
    for (const [from, to, w] of [[0, 3, weight.foot], [3, 6, weight.foot], [6, 9, weight.footSpeed], [9, 12, weight.footSpeed], [12, 15, weight.hip], [15, 21, weight.path], [21, 27, weight.face]]) { let s = 0; for (let d = from; d < to; d++) s += Math.sqrt(dev[d]) / (to - from); for (let d = from; d < to; d++) scale[d] = w / (s || 1); }
    for (let i = 0; i < N; i++) for (let d = 0; d < DIM; d++) F[i * DIM + d] = (F[i * DIM + d] - mean[d]) * scale[d];
    for (const c of lib.clips) { c.open = this.speed[c.end - 3] > .35; c.stop = c.end - Math.max(c.tail, c.open ? OPEN : AHEAD); c.calm = c.tag === 'idle' ? CALM.find(q => c.name.includes(q[0]))?.[1] : 0; if (c.calm) c.stop = c.start + Math.max(30, c.calm - 150); }
    this.has = {}; for (const c of lib.clips) { this.has[c.tag] = true; let s = 0; for (let i = c.start; i < c.end; i++) s = Math.max(s, this.speed[i]); c.still = s < .25; }
    // boxes round 16 and 64 frames, so whole pieces can be skipped
    this.b16 = this.#boxes(16); this.b64 = this.#boxes(64); this.q = new Float32Array(DIM); this.best = -1; this.cost = 0; this.now = 0; this.asked = 0; this.seen = 0;
  }
  #keep(lib, foot, i, n) { const w = lib.wp; for (let f = 0; f < 2; f++) { const a = (B.leg[f] + 2) * 3, g = i * 6 + f * 3, m = (i + n) * 6 + (1 - f) * 3; foot[g] = w[a]; foot[g + 1] = w[a + 1]; foot[g + 2] = w[a + 2]; foot[m] = -w[a]; foot[m + 1] = w[a + 1]; foot[m + 2] = w[a + 2]; } }
  // the root at a frame past the end of a clip goes on as it went
  ahead(c, f, out) { const R = this.lib.root, e = c.end - 1; if (f <= e) { const i = f | 0, t = f - i, j = Math.min(e, i + 1); out[0] = R[i * 3] * (1 - t) + R[j * 3] * t; out[1] = R[i * 3 + 1] * (1 - t) + R[j * 3 + 1] * t; out[2] = R[i * 3 + 2] + wrap(R[j * 3 + 2] - R[i * 3 + 2]) * t; return; } const a = Math.max(c.start, e - 9), n = e - a, k = f - e, vx = (R[e * 3] - R[a * 3]) / n, vz = (R[e * 3 + 1] - R[a * 3 + 1]) / n; out[0] = R[e * 3]; out[1] = R[e * 3 + 1]; out[2] = R[e * 3 + 2]; if (Math.hypot(vx, vz) * this.lib.rate > .35) { out[0] += vx * k; out[1] += vz * k; } }
  #boxes(size) { const F = this.F, n = Math.ceil(this.lib.frames / size), lo = new Float32Array(n * DIM).fill(1e9), hi = new Float32Array(n * DIM).fill(-1e9); for (let i = 0; i < this.lib.frames; i++) { const b = (i / size | 0) * DIM; for (let d = 0; d < DIM; d++) { const v = F[i * DIM + d]; if (v < lo[b + d]) lo[b + d] = v; if (v > hi[b + d]) hi[b + d] = v; } } return { lo, hi }; }
  // the pose half of the question: from the frame that plays now
  askPose(f) { const i = Math.min(this.lib.frames - 1, Math.round(f)) * DIM; for (let d = 0; d < 15; d++) this.q[d] = this.F[i + d]; }
  // the wish half: x, z, facing seen from her root, for each of the three times
  askPath(k, x, z, yaw) { const q = this.q, m = this.mean, s = this.scale, a = 15 + k * 2, b = 21 + k * 2; q[a] = (x - m[a]) * s[a]; q[a + 1] = (z - m[a + 1]) * s[a + 1]; q[b] = (Math.sin(yaw) - m[b]) * s[b]; q[b + 1] = (Math.cos(yaw) - m[b + 1]) * s[b + 1]; }
  costOf(f, like = 1) { const F = this.F, q = this.q, o = f * DIM; let s = 0; for (let d = 0; d < DIM; d++) { const e = q[d] - F[o + d]; s += e * e; } return s * like; }
  // tags: which kinds may be used. from: the frame that plays now, or -1 if it has to change. Returns the best frame
  // go: she is on her way, a recording of standing will not do
  search(tags, from = -1, stay = .92, go = false) {
    const L = this.lib, F = this.F, q = this.q; let best = from, cost = from >= 0 ? this.costOf(from, L.clip(from).like) * stay : 1e9; this.now = cost; let seen = 0;
    for (const c of L.clips) {
      if (!(TAG[c.tag] & tags) || go && c.still) continue; const like = c.like, stop = c.stop; let i = c.start;
      while (i < stop) {
        const B6 = i >> 6, e6 = Math.min((B6 + 1) << 6, stop); let s = 0, o = B6 * DIM, lo = this.b64.lo, hi = this.b64.hi; for (let d = 0; d < DIM; d++) { const v = q[d], e = v < lo[o + d] ? lo[o + d] - v : v > hi[o + d] ? v - hi[o + d] : 0; s += e * e; if (s * like >= cost) break; } if (s * like >= cost) { i = e6; continue; }
        while (i < e6) {
          const B4 = i >> 4, e4 = Math.min((B4 + 1) << 4, e6); s = 0; o = B4 * DIM; lo = this.b16.lo; hi = this.b16.hi; for (let d = 0; d < DIM; d++) { const v = q[d], e = v < lo[o + d] ? lo[o + d] - v : v > hi[o + d] ? v - hi[o + d] : 0; s += e * e; if (s * like >= cost) break; } if (s * like >= cost) { i = e4; continue; }
          for (; i < e4; i++) { seen++; s = 0; o = i * DIM; for (let d = 0; d < DIM; d++) { const e = q[d] - F[o + d]; s += e * e; if (s * like >= cost) break; } if (s * like < cost) { cost = s * like; best = i; } }
        }
      }
    }
    this.cost = cost; this.best = best; this.seen = seen; return best;
  }
}
const T = new Float64Array(9), CALM = [['D2_Wait', 210], ['A02_SwayT2', 215]];      // recordings of standing: how many frames until the performer looks at her watch, touches her toes, stretches. Out of the car she stood there with one arm held out (25 December)
