// Her upper body on foot, on top of whatever recording plays: arms that swing against the legs at every speed, a chest that turns only as far as a real one, a trunk that leans into speeding up and braking and settles again, and weight that moves from leg to leg while she stands.
// The recordings come from three people with three ways of holding their arms. Here every speed gets one way (docs/movement.md). Works on turns seen from the parent, before the feet are placed, and never touches the legs' places.
import { B } from './library.js'; import { Spring, axis, clamp, fade, frame, lerp, mix, mul, norm, rel, rot, smooth } from './math.js';
const Q = new Float64Array(40), V = new Float64Array(24), R = Math.PI / 180, UP = [0, 1, 0], AHEAD = [0, 0, 1];
// by speed: arm in the middle of its swing (degrees ahead of the trunk), how far it follows the other thigh, elbow in the middle, elbow more in front, elbow more at both ends, away from the body, forearm turned in, most turn of the chest against the hips
const WAY = [
  [.0, 0, .55, 14, 5, 0, 8, 26, 9],
  [1.35, -3, .92, 20, 10, 2, 9, 22, 10],
  [2.3, -11, .92, 66, 8, 7, 12, 14, 11],
  [3.0, -15, .92, 84, 7, 11, 13, 12, 12],
  [4.4, -15, 1.0, 88, 8, 13, 13, 12, 14],
  [5.6, -13, 1.05, 90, 10, 14, 13, 12, 16]];
const N = WAY[0].length - 1;
const REST = { side: .042, tip: .085 };       // standing: how far her hips go over the leg that carries (m), how far they tip (rad)
const STOP = { at: .9, lean: .10, knees: .045, arms: .08 };
export class Upper {
  constructor(lib) { this.lib = lib; this.p = new Float64Array(N); this.w = new Spring(); this.v = new Spring(); this.t = [new Spring(), new Spring()]; this.on = true; this.lean = new Float64Array(2); this.side = new Float64Array(2); this.ax = new Spring(); this.az = new Spring(); this.sx = this.sz = 0; this.wade = new Spring(); this.hip = new Spring(); this.next = 2; this.goal = 0; this.clock = 0; this.calm = new Spring(); this.seed = 5; this.fresh = true; this.T = 0; this.twist = 0; this.born = 9; this.dip = 0; this.shift = 0; this.top = 0; this.bx = new Spring(); this.bz = new Spring(); this.set = -1; this.sets = 0; this.hang = new Float64Array(2); this.out = new Float64Array(2); }
  random() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  // another part led her bones until now: everything here comes in softly
  reset() { this.w.set(0); this.lean.fill(0); this.side.fill(0); this.hang.fill(0); this.out.fill(0); this.top = 0; this.hip.set(0); this.calm.set(0); this.bx.set(0); this.bz.set(0); this.set = -1; this.sets = 0; this.wade.set(0); this.fresh = true; this.born = 0; }
  // how far ahead a thigh points, seen from her root
  #thigh(q, s) { mul(Q, 0, q, 4, q, B.leg[s] * 4); rot(V, 0, Q, 0, UP, 0); return Math.atan2(V[2], -V[1]); }
  #way(v) { let i = 1; while (i < WAY.length - 1 && WAY[i][0] < v) i++; const a = WAY[i - 1], b = WAY[i], k = clamp((v - a[0]) / (b[0] - a[0]), 0, 1), u = k * k * (3 - 2 * k), p = this.p; for (let j = 0; j < N; j++) p[j] = mix(a[j + 1], b[j + 1], u); return p; }
  // turns bone b by pitch (ahead), yaw (to her left) and roll (to her left) as its parent sees it
  add(q, b, pitch, yaw, roll) { axis(Q, 0, 0, 1, 0, yaw); axis(Q, 4, 1, 0, 0, pitch); mul(Q, 8, Q, 0, Q, 4); axis(Q, 0, 0, 0, 1, -roll); mul(Q, 4, Q, 0, Q, 8); mul(q, b * 4, Q, 4, q, b * 4); norm(q, b * 4); }
  // she stands over her boots: the hips never further out than the ankle that carries. When her boots came to rest too close or too far apart, the free one is set down anew, a hip's width from the other
  #balance(w, o, c, still, dt, S, C) {
    const P = w.wp, F = w.feet.f, at = s => { const i = (B.leg[s] + 2) * 3, x = P[i] - w.x, z = P[i + 2] - w.z; V[20 + s * 2] = x * C - z * S; V[21 + s * 2] = x * S + z * C; }; at(0); at(1);
    const mx = (V[20] + V[22]) / 2, mz = (V[21] + V[23]) / 2, X = Math.abs(V[20] - V[22]) * .42 + .006, Z = Math.abs(V[21] - V[23]) * .42, x = o.p[0] - mx, z = o.p[2] - mz; if (Math.abs(x) > .4 || Math.abs(z) > .4) { this.bx.set(0); this.bz.set(0); return; }
    const on = still ? c : 0, h = still ? .12 : .13; o.p[0] += this.bx.to((clamp(x, -X, X) - x) * on, h, dt); o.p[2] += this.bz.to((clamp(z, .012 - Z, Z + .05) - z) * on, h, dt);
    if (!still) { this.set = -1; this.sets = 0; return; } for (const f of F) if (f.free && f.want && f.step <= 0 && Math.hypot(f.o[0] - f.want[0], f.o[2] - f.want[1]) < .006) { f.free = false; f.want = null; }
    if (c < .95 || F[0].free || F[1].free) return; const gap = V[20] - V[22], long = V[21] - V[23];
    if (this.set < 0) { if (this.sets > 2 || Math.abs(F[0].land - F[1].land) > .03 || gap > .125 && gap < .28 && Math.abs(long) < .17) return; this.set = this.hip.x > 0 ? 1 : 0; this.goal = this.set ? 1 : -1; this.next = 1.6; this.sets++; }
    else if ((this.set ? 1 : -1) * this.hip.x > .5) { const s = this.set, f = F[s], dx = s ? V[20] - .165 - V[22] : V[22] + .165 - V[20], a = s ? -long : long, dz = clamp(a, -.05, .05) - a; f.want = [f.o[0] + dx * C + dz * S, f.o[2] - dx * S + dz * C]; f.locked = false; f.free = true; f.step = .30; f.air = .001; f.v[0] = f.v[2] = 0; this.set = -1; }
  }
  // the hips turn, the legs stay where they are
  #hips(q, pitch, roll) { for (let i = 0; i < 4; i++) Q[12 + i] = q[4 + i]; this.add(q, 1, pitch, 0, roll); for (const l of B.leg) { mul(Q, 16, Q, 12, q, l * 4); rel(q, l * 4, q, 4, Q, 16); norm(q, l * 4); } }
  step(dt, w, o, want) {
    if (!this.on || dt <= 0) return; const q = o.q, speed = Math.hypot(want.vx, want.vz), v = this.v.to(speed, .1, dt), S = Math.sin(w.yaw), C = Math.cos(w.yaw); this.clock += dt; this.born += dt;
    // ---- legs, as they are in this very picture
    const l = this.#thigh(q, 0), r = this.#thigh(q, 1), T = this.T = (l - r) / 2, rows = w.lib.clip(w.f).tag === 'wade',      // these recordings have their own arms and trunk for deep water
      wade = this.wade.to(want.depth > .3 && want.grounded && !rows ? smooth((want.depth - .3) / .5) : 0, .2, dt), free = want.face || !want.grounded || rows ? 0 : 1;
    const go = Math.max(smooth((speed - .3) / .7), want.moving ? smooth((speed - .15) / .6) : 0) * free, k = clamp(this.w.to(go, go > this.w.x ? .11 : .17, dt), 0, 1), p = this.#way(v), [mid, follow, bend, front, ends, out, inn, most] = p;
    // ---- the chest against the hips: no further than p
    { Q[20] = Q[21] = Q[22] = 0; Q[23] = 1; for (const b of B.spine) { mul(Q, 24, Q, 20, q, b * 4); for (let i = 0; i < 4; i++) Q[20 + i] = Q[24 + i]; } rot(V, 0, Q, 20, AHEAD, 0); const y = Math.atan2(V[0], V[2]), m = most * R * (1 + .5 * wade), a = Math.abs(y); let d = 0; if (a > m) d = Math.sign(y) * (m + (a - m) * .2) - y; d = d * k + wade * k * T * .28; this.twist = y + d; if (Math.abs(d) > 1e-4) { this.add(q, B.spine[2], 0, d * .5, 0); this.add(q, B.spine[3], 0, d * .5, 0); this.add(q, B.neck[0], 0, -d * .5, 0); this.add(q, B.neck[1], 0, -d * .5, 0); } }
    // ---- arms
    for (let s = 0; s < 2; s++) {
      const e = s ? 1 : -1, t = this.t[s].to(T * e, .022, dt), h = t / R, f = clamp(h / (18 + 5.5 * v), -1.2, 1.2), side = s ? -1 : 1, a = B.arm[s];      // t: above 0 while the other leg is ahead, so is this arm
      let A = (mid + follow * h) * R, E = (bend + front * f + ends * f * f) * R, O = (out + 4 * Math.max(0, -f)) * R, I = (inn + 9 * f) * R; if (wade > 0) { A = mix(A, (6 + .7 * h) * R, wade); E = mix(E, (72 + 8 * f) * R, wade); O = mix(O, (34 - 6 * f) * R, wade); I = mix(I, 4 * R, wade); }
      if (k <= .001) continue;
      // collar bone: the shoulder goes a little with its arm
      { for (let i = 0; i < 4; i++) Q[12 + i] = this.lib.lq[a * 4 + i]; axis(Q, 0, 0, 1, 0, -side * clamp(t * .22, -.16, .16)); mul(Q, 4, Q, 0, Q, 12); lerp(q, a * 4, q, a * 4, Q, 4, k * .75); }
      // upper arm in the axes of the chest: down, swung ahead, lifted away. The forearm bends ahead and a little inwards
      const sa = Math.sin(A), ca = Math.cos(A), so = Math.sin(O), co = Math.cos(O), yx = side * so, yy = -ca * co, yz = sa * co; let zx = -side * Math.sin(I), zy = Math.cos(I) * sa, zz = Math.cos(I) * ca; frame(Q, 16, yx, yy, yz, zx, zy, zz); rel(Q, 20, q, a * 4, Q, 16); lerp(q, a * 4 + 4, q, a * 4 + 4, Q, 20, k * .92);
      axis(Q, 0, 1, 0, 0, E); lerp(q, a * 4 + 8, q, a * 4 + 8, Q, 0, k * .92); for (let i = 0; i < 4; i++) Q[12 + i] = this.lib.lq[a * 4 + 12 + i]; axis(Q, 0, 0, 1, 0, -side * .16 * smooth((v - 1.6) / 1.4)); mul(Q, 4, Q, 12, Q, 0); lerp(q, a * 4 + 12, q, a * 4 + 12, Q, 4, k * .7);
    }
    // ---- the trunk leans into speeding up, back against braking, and swings out for a moment afterwards. Hips a part of it, the head keeps looking ahead
    { if (this.fresh) { this.sx = want.vx; this.sz = want.vz; this.ax.set(0); this.az.set(0); this.fresh = false; } const ax = this.ax.to(clamp((want.vx - this.sx) / dt, -14, 14), .05, dt), az = this.az.to(clamp((want.vz - this.sz) / dt, -14, 14), .05, dt); this.sx = want.vx; this.sz = want.vz;
      // out of a run into standing: what the last step does not catch goes into her knees and trunk. The faster she was, the more
      this.top = Math.max(speed, this.top * (1 - fade(1.2, dt))); if (!want.moving && want.grounded && speed < STOP.at && this.top > 1.9 && want.depth < .3) { this.out[0] = 0; this.out[1] = clamp((this.top - .8) / 2.2, .4, 1); this.top = 0; }
      const O = this.out, bump = s => { const x = O[0] / s; return x * x * x * Math.exp(3 - 3 * x) * O[1]; }; O[0] += dt; if (O[0] > 1.5) O[1] = 0; w.feet.bow = STOP.knees * bump(.21);
      const on = want.grounded ? 1 : 0, own = !rows && w.lib.clip(w.f).tail > 20 ? 1 : .35, ahead = clamp((ax * S + az * C) * 1.35 * R, -7 * R, 8 * R) * on * own, left = clamp((ax * C - az * S) * .5 * R, -4 * R, 4 * R) * on * own, L = this.lean, D = this.side, P = this.hang, push = ax * S + az * C, n = dt > .02 ? 2 : 1, h = dt / n, W = 2 * Math.PI * 1.55, Z = 2 * .5 * W; for (let i = 0; i < n; i++) { L[1] += ((ahead - L[0]) * W * W - Z * L[1]) * h; L[0] += L[1] * h; D[1] += ((left - D[0]) * W * W - Z * D[1]) * h; D[0] += D[1] * h; P[1] += ((clamp(-push * STOP.arms, -.4, .4) * on - P[0]) * 34 - 2.9 * P[1]) * h; P[0] += P[1] * h; }
      o.p[2] -= this.dip * .3; const x = L[0] + STOP.lean * bump(.25) + this.dip * 1.7 + (3 * R + 9 * R * wade) * (1 - .5 * smooth((v - 2) / 2)) * wade, y = D[0]; this.#hips(q, x * .4, y * .5); this.add(q, B.spine[1], x * .3, 0, y * .3); this.add(q, B.spine[2], x * .3, 0, y * .2); for (const b of [B.neck[0], B.neck[1], B.head]) this.add(q, b, -x * .22, 0, -y * .3); }
    // arms that hang free swing out like the pendulums they are, the elbow a little later
    { const u = (1 - k) * (1 - wade) * free; if (u > .01 && Math.abs(this.hang[0]) > .002) for (let s = 0; s < 2; s++) { const a = B.arm[s] + 1, d = this.hang[0] * u * (s ? 1 : .8); this.add(q, a, -d, 0, 0); axis(Q, 0, 1, 0, 0, Math.max(0, d) * .6); mul(Q, 4, q, a * 4 + 4, Q, 0); for (let i = 0; i < 4; i++) q[a * 4 + 4 + i] = Q[4 + i]; } }
    // landing: arms go out and bend a little while her knees take it
    if (this.dip > .02) for (let s = 0; s < 2; s++) { const a = B.arm[s] + 1, d = Math.min(this.dip, .2); this.add(q, a, d * 1.3, 0, (s ? -1 : 1) * d * 2.0); axis(Q, 0, 1, 0, 0, d * 3.4); mul(Q, 4, q, a * 4 + 4, Q, 0); for (let i = 0; i < 4; i++) q[a * 4 + 4 + i] = Q[4 + i]; }
    // ---- standing: every few seconds her weight goes over to the other leg, the hips tip, the back answers, the arms follow late
    { const still = !want.moving && speed < .1 && want.grounded && !want.face, c = clamp(this.calm.to(still ? 1 : 0, still ? .3 : .08, dt), 0, 1); if (still && (this.next -= dt) <= 0) { this.goal = this.goal > 0 ? -(.6 + .4 * this.random()) : .6 + .4 * this.random(); this.next = 2.6 + this.random() * 3.6; } if (!still) { this.next = .5; this.goal *= 1 - fade(.3, dt); }
      const g = this.hip.to(this.goal, .34, dt) * c, t = this.clock, w1 = (f, a) => Math.sin(t * f + a) * .6 + Math.sin(t * f * 1.618 + a * 2.3) * .4; this.shift = g * REST.side; if (c > .002) { o.p[0] += g * REST.side + w1(.9, 0) * .003 * c; o.p[2] += w1(.7, 2) * .004 * c; o.p[1] -= .003 * (1 - Math.abs(g)) * c; this.#balance(w, o, c, still, dt, S, C); this.#hips(q, w1(.8, 1) * .006 * c, g * REST.tip); this.add(q, B.spine[1], w1(.6, 3) * .008 * c, w1(.43, 1) * .02 * c, -g * REST.tip * .8); this.add(q, B.spine[3], 0, w1(.37, 4) * .015 * c, -g * REST.tip * .5); this.add(q, B.neck[0], 0, 0, g * REST.tip * .3); for (let s = 0; s < 2; s++) { const a = B.arm[s] + 1; this.add(q, a, w1(.71, 1 + s * 2) * .028 * c + this.hip.v * .012 * (s ? 1 : -1), 0, -w1(.53, s * 3) * .012 * c); axis(Q, 0, 1, 0, 0, (w1(.61, 2 + s * 4) * .05 + .02) * c); mul(Q, 4, q, a * 4 + 4, Q, 0); for (let i = 0; i < 4; i++) q[a * 4 + 4 + i] = Q[4 + i]; } } }
    void clamp;
  }
}
