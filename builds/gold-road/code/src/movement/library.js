// The recorded movement: loads a .bin and .json pair made by tools/motion/bake.py, makes the mirrored half, and gives out poses.
// Frame numbers may have a fraction. Frames n .. 2n-1 are the mirrored half.
import { lerp, rot, mul, clamp, wrap } from './math.js'; import { open } from '../shared/fold.js';
export const B = { root: 0, pelvis: 1, spine: [2, 3, 4, 5], neck: [6, 7], head: 8, arm: [9, 13], leg: [17, 21] };      // places of the 25 main bones. arm: clavicle, upperarm, lowerarm, hand. leg: thigh, calf, foot, ball. 0 left, 1 right
export const SWAP = Array.from({ length: 25 }, (_, i) => i < 9 ? i : i < 13 ? i + 4 : i < 17 ? i - 4 : i < 21 ? i + 4 : i - 4), PARENT = [-1, 0, 1, 2, 3, 4, 5, 6, 7, 5, 9, 10, 11, 5, 13, 14, 15, 1, 17, 18, 19, 1, 21, 22, 23];
export class Pose { constructor() { this.x = 0; this.z = 0; this.yaw = 0; this.p = new Float64Array(3); this.q = new Float64Array(100); for (let i = 3; i < 100; i += 4) this.q[i] = 1; } copy(o) { this.x = o.x; this.z = o.z; this.yaw = o.yaw; this.p.set(o.p); this.q.set(o.q); return this; } }
export class Library {
  constructor(json, buffer) {
    this.json = json; const n = this.half = json.frames, N = this.frames = n * 2; this.rate = json.rate; this.lp = Float64Array.from(json.rest.lp.flat()); this.lq = Float64Array.from(json.rest.lq.flat()); this.sole = [json.sole.l, json.sole.r]; this.leg = json.leg; this.arm = json.arm;
    let o = 0; const R = new Float32Array(buffer, o, n * 3); o += n * 12; const P = new Int16Array(buffer, o, n * 3); o += n * 6; const Q = new Int16Array(buffer, o, n * 96); o += n * 192; const C = new Uint16Array(buffer, o, n);
    this.root = new Float32Array(N * 3); this.pel = new Int16Array(N * 3); this.rot = new Int16Array(N * 96); this.con = new Uint8Array(N); this.root.set(R); this.pel.set(P); this.rot.set(Q);
    for (let i = 0; i < n; i++) { const j = i + n, a = i * 3, b = j * 3; this.con[i] = C[i]; this.con[j] = (C[i] & 3) << 2 | C[i] >> 2 & 3; this.root[b] = -R[a]; this.root[b + 1] = R[a + 1]; this.root[b + 2] = -R[a + 2]; this.pel[b] = -P[a]; this.pel[b + 1] = P[a + 1]; this.pel[b + 2] = P[a + 2]; const s = i * 96, d = j * 96; for (let k = 1; k < 25; k++) { const u = s + (k - 1) * 4, v = d + (SWAP[k] - 1) * 4; this.rot[v] = Q[u]; this.rot[v + 1] = -Q[u + 1]; this.rot[v + 2] = -Q[u + 2]; this.rot[v + 3] = Q[u + 3]; } }
    this.clips = json.clips.map((c, i) => ({ ...c, end: c.start + c.frames, id: i, mirrored: false })); const m = this.clips.length; for (let i = 0; i < m; i++) { const c = this.clips[i]; this.clips.push({ ...c, start: c.start + n, end: c.end + n, id: i + m, mirrored: true }); } this.of = new Uint16Array(N); for (const c of this.clips) this.of.fill(c.id, c.start, c.end); this.byName = Object.fromEntries(this.clips.map(c => [c.name + (c.mirrored ? ' mirrored' : ''), c]));
    this.wp = new Float64Array(75); this.wq = new Float64Array(100); this.a = new Pose();
  }
  static async load(url) { const [j, b] = await Promise.all([fetch(url + '.json').then(r => r.json()), fetch(url + '.bin').then(r => r.arrayBuffer())]); return new Library(j, open(b)); }
  clip(f) { return this.clips[this.of[Math.min(this.frames - 1, f | 0)]]; }
  // the pose at frame f (with a fraction), seen from its own root
  // through four pictures, not two: the recordings have 30 a second, and straight lines between them can be seen in fast arms and legs
  sample(f, out) {
    const c = this.clip(f), i = clamp(Math.floor(f), c.start, c.end - 1), j = Math.min(i + 1, c.end - 1), g = Math.max(i - 1, c.start), l = Math.min(j + 1, c.end - 1), t = clamp(f - i, 0, 1), P = this.pel, R = this.root, Q = this.rot, k = 1 / 8000; if (t < 1e-4) return this.sample2(f, out);
    const w0 = t * (-.5 + t * (1 - .5 * t)), w1 = 1 + t * t * (1.5 * t - 2.5), w2 = t * (.5 + t * (2 - 1.5 * t)), w3 = t * t * (.5 * t - .5), A = R[i * 3 + 2]; out.x = R[g * 3] * w0 + R[i * 3] * w1 + R[j * 3] * w2 + R[l * 3] * w3; out.z = R[g * 3 + 1] * w0 + R[i * 3 + 1] * w1 + R[j * 3 + 1] * w2 + R[l * 3 + 1] * w3; out.yaw = A + wrap(R[g * 3 + 2] - A) * w0 + wrap(R[j * 3 + 2] - A) * w2 + wrap(R[l * 3 + 2] - A) * w3; for (let a = 0; a < 3; a++) out.p[a] = (P[g * 3 + a] * w0 + P[i * 3 + a] * w1 + P[j * 3 + a] * w2 + P[l * 3 + a] * w3) * k;
    for (let b = 0; b < 24; b++) { const q = i * 96 + b * 4, G = g * 96 + b * 4, J = j * 96 + b * 4, M = l * 96 + b * 4, x = Q[q], y = Q[q + 1], z = Q[q + 2], w = Q[q + 3], a0 = Q[G] * x + Q[G + 1] * y + Q[G + 2] * z + Q[G + 3] * w < 0 ? -w0 : w0, a2 = Q[J] * x + Q[J + 1] * y + Q[J + 2] * z + Q[J + 3] * w < 0 ? -w2 : w2, a3 = Q[M] * x + Q[M + 1] * y + Q[M + 2] * z + Q[M + 3] * w < 0 ? -w3 : w3, o = b * 4 + 4, q0 = Q[G] * a0 + x * w1 + Q[J] * a2 + Q[M] * a3, q1 = Q[G + 1] * a0 + y * w1 + Q[J + 1] * a2 + Q[M + 1] * a3, q2 = Q[G + 2] * a0 + z * w1 + Q[J + 2] * a2 + Q[M + 2] * a3, q3 = Q[G + 3] * a0 + w * w1 + Q[J + 3] * a2 + Q[M + 3] * a3, n = 1 / Math.sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3); out.q[o] = q0 * n; out.q[o + 1] = q1 * n; out.q[o + 2] = q2 * n; out.q[o + 3] = q3 * n; }
    return out;
  }
  sample2(f, out) {
    const c = this.clip(f), i = clamp(Math.floor(f), c.start, c.end - 1), j = Math.min(i + 1, c.end - 1), t = clamp(f - i, 0, 1), P = this.pel, R = this.root, Q = this.rot, u = 1 - t, k = 1 / 8000;
    out.x = R[i * 3] * u + R[j * 3] * t; out.z = R[i * 3 + 1] * u + R[j * 3 + 1] * t; out.yaw = R[i * 3 + 2] + wrap(R[j * 3 + 2] - R[i * 3 + 2]) * t; for (let a = 0; a < 3; a++) out.p[a] = (P[i * 3 + a] * u + P[j * 3 + a] * t) * k;
    for (let b = 0, q = i * 96, r = j * 96; b < 24; b++, q += 4, r += 4) lerp(out.q, b * 4 + 4, Q, q, Q, r, t); return out;
  }
  // places and turns of all bones seen from the root
  fk(pose, wp = this.wp, wq = this.wq, from = 1, to = 25) { const lp = this.lp, q = pose.q; wp[0] = wp[1] = wp[2] = 0; wq[0] = wq[1] = wq[2] = 0; wq[3] = 1; for (let b = from; b < to; b++) { const p = PARENT[b]; if (b === 1) { wp[3] = pose.p[0]; wp[4] = pose.p[1]; wp[5] = pose.p[2]; for (let a = 4; a < 8; a++) wq[a] = q[a]; continue; } rot(wp, b * 3, wq, p * 4, lp, b * 3); wp[b * 3] += wp[p * 3]; wp[b * 3 + 1] += wp[p * 3 + 1]; wp[b * 3 + 2] += wp[p * 3 + 2]; mul(wq, b * 4, wq, p * 4, q, b * 4); } }
  // frames until this foot next takes weight, counted from f, at most `most`. 0 while it already does. side 0 left, 1 right
  toDown(f, side, most = 45) { const c = this.clip(f), bits = 3 << side * 2, i = f | 0, e = Math.min(c.end - 1, i + most); for (let k = i; k <= e; k++) if (this.con[k] & bits) return k - f > 0 ? k - f : 0; return -1; }
}
