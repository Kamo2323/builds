// The flight: where the jet is, how it is turned, and the chase camera. Everything is a pure function of time.
import * as THREE from '../node_modules/three/build/three.module.js';
const V = THREE.Vector3, { PI, exp, log, sin, cos, tan, atan2, sqrt, min, max, abs } = Math, D = PI / 180;
export const clamp = (x, a = 0, b = 1) => min(b, max(a, x)), smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); }, mix = (a, b, k) => a + (b - a) * k;
// natural cubic spline, second derivative continuous
export function spline(ks, vs) {
  const n = ks.length, m = new Float64Array(n), c = new Float64Array(n), d = new Float64Array(n);
  for (let i = 1; i < n - 1; i++) { const h0 = ks[i] - ks[i - 1], h1 = ks[i + 1] - ks[i], b = 2 * (h0 + h1) - h0 * c[i - 1]; c[i] = h1 / b; d[i] = (6 * ((vs[i + 1] - vs[i]) / h1 - (vs[i] - vs[i - 1]) / h0) - h0 * d[i - 1]) / b; }
  for (let i = n - 2; i > 0; i--) m[i] = d[i] - c[i] * m[i + 1];
  return t => { let i = 0; while (i < n - 2 && t > ks[i + 1]) i++; const h = ks[i + 1] - ks[i], a = (ks[i + 1] - t) / h, b = 1 - a; if (t < ks[0]) return vs[0] + (t - ks[0]) * ((vs[1] - vs[0]) / h - h * m[1] / 6); return a * vs[i] + b * vs[i + 1] + ((a * a * a - a) * m[i] + (b * b * b - b) * m[i + 1]) * h * h / 6; };
}
// monotone (Hermite) keys: never overshoots, for camera values
export function keys(o) {
  const k = Object.keys(o).map(Number).sort((a, b) => a - b), v = k.map(x => o[x] ?? o[String(x)]), n = k.length, s = [], m = [];
  for (let i = 0; i < n - 1; i++) s[i] = (v[i + 1] - v[i]) / (k[i + 1] - k[i]);
  for (let i = 0; i < n; i++) m[i] = i == 0 ? s[0] : i == n - 1 ? s[n - 2] : s[i - 1] * s[i] <= 0 ? 0 : 3 * (k[i + 1] - k[i - 1]) / ((2 * (k[i + 1] - k[i]) + k[i] - k[i - 1]) / s[i - 1] + (k[i + 1] - k[i] + 2 * (k[i] - k[i - 1])) / s[i]);
  m[0] *= .5; m[n - 1] *= .5;
  return t => { if (t <= k[0]) return v[0]; if (t >= k[n - 1]) return v[n - 1]; let i = 0; while (t > k[i + 1]) i++; const h = k[i + 1] - k[i], x = (t - k[i]) / h, x2 = x * x, x3 = x2 * x; return (2 * x3 - 3 * x2 + 1) * v[i] + (x3 - 2 * x2 + x) * h * m[i] + (3 * x2 - 2 * x3) * v[i + 1] + (x3 - x2) * h * m[i + 1]; };
}
export const T0 = -1.5, T1 = 21, FPS = 60;
// ---- ground track: heading and speed are given, position is their integral, so the turn never wobbles
const vh = keys({ '-2': 248, 0: 248, 3.2: 255, 4.4: 290, 5.6: 338, 6.6: 370, 8: 355, 10: 318, 12: 285, 14: 258, 16: 246, 18: 243, 21: 240 });
// the flight runs up to .3 s ahead of its old clock through the canyon, so the sea opens right at 4 s
const AH = .32, wt = t => t + AH * smooth(0, 3.8, t) * (1 - smooth(5.2, 8.4, t)), wv = t => t > 0 && t < 3.8 ? (wt(t + 1e-3) - wt(t - 1e-3)) / 2e-3 : 1;
const hd0 = spline([-1.5, -.7, 0, .8, 1.6, 2.4, 3.2, 3.9, 4.6, 5.4, 6.4, 7.6, 8.6, 9.6, 10.6, 12, 13, 14.4, 15.5, 16.4, 17.2, 18, 18.6, 19.2, 19.8, 20.4, 21], [-41, -36, -30.5, -23.2, -15.8, -8.4, -1, 5.4, 9.8, 11.8, 12.8, 13.6, 14.1, 14.4, 14.5, 14.3, 14.3, 14.6, 15.8, 18.0, 18.6, 16.2, 14.6, 15.4, 18.6, 22.4, 26.2]);
const hd = t => hd0(wt(t));
export const H0 = 14.5 * D;
const N = 4600, dt = (T1 - T0) / N, ax = new Float64Array(N + 1), az_ = new Float64Array(N + 1); { for (let i = 1; i <= N; i++) { const t = T0 + (i - .5) * dt, h = hd(t) * D, v = vh(wt(t)) * wv(t); ax[i] = ax[i - 1] + sin(h) * v * dt; az_[i] = az_[i - 1] - cos(h) * v * dt; } const i0 = Math.round(-T0 / dt), x0 = ax[i0], z0 = az_[i0]; for (let i = 0; i <= N; i++) { ax[i] += 14 - x0; az_[i] -= z0 + 34; } }
const at = (a, t) => { const u = clamp((t - T0) / dt, 1, N - 2.001), i = u | 0, f = u - i, p0 = a[i - 1], p1 = a[i], p2 = a[i + 1], p3 = a[i + 2]; return p1 + .5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0))); };
const ly = keys({ '-1.5': 15, 0: 13.5, 1.2: 12.2, 2.6: 13, 3.6: 18, 4.1: 18.5, 5.3: 6.2, 6.6: 6.4, 7.6: 13, 8.6: 27, 9.4: 27.5, 10.4: 40, 11.4: 72, 12.2: 90, 13.4: 80, 14.8: 40, 16: 23, 17.3: 21, 18.5: 34, 20: 58, 21: 68 });
const lys = t => { let a = 0, w = 0; for (let k = -6; k <= 6; k++) { const q = exp(-k * k / 14); a += q * ly(wt(t + k * .05)); w += q; } return a / w; };
export function jetPos(t, o = new V()) { return o.set(at(ax, t), lys(t), at(az_, t)); }
const vel = (t, o = new V()) => { const e = 1 / 240, a = jetPos(t + e), b = jetPos(t - e); return o.subVectors(a, b).multiplyScalar(1 / (2 * e)); };
const heading = t => hd(t) * D;                       // + is to the right
export const speed = t => vel(t).length();
// ---- attitude: the bank follows the turn, the keys add what the pilot does on top
const rollKey = keys({ '-1.5': 0, 3.4: 0, 4.1: -14, 4.9: 0, 6.6: 0, 7.4: -14, 8.3: -9, 8.7: -10, 9.15: -8, 9.85: -34, 10.55: -4, 11.2: 0, 11.8: 5, 12.55: 0, 13.0: -14, 14.0: 205, 14.75: 366, 15.1: 360, 21: 360 });     // extra roll, degrees, + is right wing down
function bankRaw(t) { const e = 1 / 60, w = (heading(t + e) - heading(t - e)) / (2 * e), v = vel(t); return Math.atan(Math.hypot(v.x, v.z) * w / 9.81) * .97; }
const NB = 1400, bt = new Float64Array(NB + 1); { for (let i = 0; i <= NB; i++) bt[i] = bankRaw(T0 + .1 + (T1 - T0 - .3) * i / NB); }
const bank = t => { let a = 0, w = 0; for (let k = -9; k <= 9; k++) { const q = exp(-k * k / 30), u = clamp((t + .16 + k * .03 - T0 - .1) / (T1 - T0 - .3) * NB, 0, NB - 1), i = u | 0; a += q * mix(bt[i], bt[i + 1], u - i); w += q; } return a / w; };       // the roll leads the turn
const n1 = (t, s) => sin(t * 1.7 + s) * .5 + sin(t * 2.9 + s * 2.3) * .3 + sin(t * 5.3 + s * 4.1) * .2;
const X = new V(1, 0, 0), Y = new V(0, 1, 0), Z = new V(0, 0, 1), Qt = THREE.Quaternion, qa = (a, b) => new Qt().setFromAxisAngle(a, b);
export function gLoad(t) { const e = 1 / 60, a = vel(t + e).sub(vel(t - e)).multiplyScalar(1 / (2 * e)); a.y += 9.81; return a.length() / 9.81; }
const rough = t => smooth(7.4, 8.4, t) * smooth(11.9, 11, t);
export function jetState(t) {
  const pos = jetPos(t), v = vel(t), h = heading(t), sp = v.length(), pitch = Math.asin(clamp(v.y / sp, -1, 1)), b = bank(t) + rollKey(t) * D + n1(t, 1) * .02 + (n1(t * 1.9, 41) * .034 + n1(t * 3.7, 43) * .012) * rough(t);
  const g = gLoad(t), aoa = (1.2 + 1.15 * min(g, 6)) * D, q = qa(Y, -h).multiply(qa(X, pitch + n1(t, 5) * .004)).multiply(qa(Z, -b)).multiply(qa(X, aoa * .8));
  return { pos, quat: q, bank: b, pitch, heading: h, speed: sp, vel: v };
}
// ---- the camera: one shot. It hangs beside the jet on a soft line: place in metres right of, above and behind the jet, the point it looks at, where that point sits in the frame
const Kt = (...a) => { const o = {}; for (let i = 0; i < a.length; i += 2) o[a[i]] = a[i + 1]; return keys(o); };
//        time   right   up    back
const CP = [[-1, 19.5, -8.2, -25], [0, 16.4, -7.6, -20], [1, 14.6, -5.8, -12.6], [2, 17, -4.1, -6.6], [3, 19.5, -3.2, .5], [4, 24, -2.6, 9], [4.9, 26, -1.8, 16.5], [5.8, 23.5, -1.4, 21.5], [6.6, 18, .2, 24], [7.4, 11, 3.0, 24], [8.1, 4.6, 5.6, 20.5], [8.65, 1.2, 6.3, 13], [9.1, .4, 5.0, 4.6], [9.55, .2, 2.5, -1.3], [9.95, .1, 1.95, -1.85], [10.35, .05, 2.35, -1.5], [10.75, -.1, 5.0, 4], [11.15, -.6, 6.8, 14], [11.8, -3.5, 9, 42], [12.9, -6, 13, 82], [13.5, -3, 11.5, 76], [14.1, 3, 8.5, 58], [14.8, 11, 4, 37], [15.6, 17.6, .2, 22.5], [16.6, 21, -3, 9.8], [17.6, 21, -4.8, -.5], [18.6, 18.4, -5.8, -9.4], [19.4, 15.6, -6.2, -14], [20, 14, -6.4, -16.2], [21, 12.8, -6.4, -18.4]];
const sp3 = [1, 2, 3].map(i => { const k = CP.map(a => a[0]), v = CP.map(a => a[i]); const o = {}; k.forEach((t, j) => o[t] = v[j]); const f = keys(o); return t => { let a = 0, w = 0; for (let q = -5; q <= 5; q++) { const e = exp(-q * q / 10); a += e * f(t + q * .06); w += e; } return a / w; }; });
export const FOV = keys({ 0: 70, 3: 68, 5.6: 64, 7.6: 64, 9.4: 72, 10.4: 72, 12.4: 62, 14.4: 60, 16: 64, 18: 70, 20: 72 });                                       // horizontal degrees
const mount = t => smooth(7.9, 8.9, t) * smooth(11.6, 10.8, t);                                          // 1 while the camera rides on the airframe behind the pilot
const C = {
  az: keys({ '-1': -1, 0: -1, 2: -1, 4: 0, 7.2: 0, 8.2: -14, 9: -40, 10.8: -40, 11.6: -14, 12.4: 0, 20: 0 }), ay: keys({ 0: 0, 8.2: 0, 9.4: .1, 10.4: .1, 11.2: 0, 20: 0 }),                         // the point it looks at, along and above the jet's own axis
  sx: keys({ '-1': -.22, 0: -.21, 1.2: -.10, 2.1: -.03, 3: -.03, 4: .02, 5.6: .04, 7: .0, 8.2: .0, 9.4: 0, 10.4: 0, 12: .06, 13.4: .14, 15: .04, 16.4: .02, 18: .02, 19: -.04, 20: -.12 }),
  sy: keys({ '-1': .06, 0: .06, 1.5: .07, 3: .05, 4: .08, 5.6: .04, 7: -.12, 7.7: -.28, 8.2: -.34, 8.7: -.20, 9.1: .08, 9.6: .22, 10.1: .18, 10.8: .0, 11.2: -.24, 11.6: -.34, 12.6: -.28, 13.6: -.22, 15: -.16, 16.4: -.06, 18: .0, 20: .02 }),
  ro: keys({ "-1": 5, 0: 4.5, 2: 5.5, 3.4: 3, 4.6: -1, 6: -1.6, 8: 0, 15: 0, 16.4: 1.5, 18: 3.2, 20: 4 }),
};
const lagBase = t => { const o = new V(); let w = 0, h = 0; for (let k = -7; k <= 7; k++) { const q = exp(-k * k / 20), s = t - .05 + k * .045; o.addScaledVector(jetPos(s).addScaledVector(vel(t), t - s), q); h += q * hd(s) * D; w += q; } return [o.multiplyScalar(1 / w), h / w]; };
export function camState(t) {
  const j = jetState(t), m = mount(t), [b, h] = lagBase(t), qh = qa(Y, -h), off = new V(sp3[0](t), sp3[1](t), sp3[2](t));
  const p0 = b.add(off.clone().applyQuaternion(qh)), p1 = j.pos.clone().add(off.clone().applyQuaternion(j.quat)), pos = p0.lerp(p1, m), fr = 1 - m;
  pos.x += n1(t * 1.1, 11) * .15 * fr; pos.y += n1(t * 1.3, 12) * .12 * fr;
  const hf = FOV(t) * D, tx = tan(hf / 2), ty = tx * 9 / 16, aimP = new V(0, C.ay(t), C.az(t)).applyQuaternion(j.quat).add(j.pos), sl = new V(); { let w = 0; for (let k = -5; k <= 5; k++) { const q = exp(-k * k / 11), s = t - .06 + k * .05, e = jetState(s); sl.addScaledVector(new V(0, C.ay(t), C.az(t)).applyQuaternion(e.quat).add(e.pos).addScaledVector(j.vel, t - s), q); w += q; } sl.multiplyScalar(1 / w); } aimP.lerp(sl, .75 * fr);
  const kick = (a, d) => t > a ? exp(-(t - a) / d) * smooth(a, a + .04, t) : 0, buf = .0013 * kick(5.62, .30) + .0009 * m + .0004 * rough(t) + .00018; const bx = buf * (sin(t * 57) + .6 * sin(t * 83 + 1)), by = buf * (sin(t * 63 + 2) + .6 * sin(t * 91 + 4));
  const f0 = aimP.clone().sub(pos).normalize(), up = new V(0, 1, 0), sx = (C.sx(t) + n1(t * .7, 21) * .010 * fr + bx) * tx, sy = (C.sy(t) + n1(t * .8, 22) * .012 * fr + by * 1.7) * ty, r0 = new V().crossVectors(f0, up).normalize(), u0 = new V().crossVectors(r0, f0), f = f0.clone().addScaledVector(r0, -sx).addScaledVector(u0, -sy).normalize();
  const r = new V().crossVectors(f, up).normalize(), u = new V().crossVectors(r, f), ro = (C.ro(t) + n1(t * .9, 31) * .3) * D + j.bank * .2 * m, r2 = r.clone().multiplyScalar(cos(ro)).addScaledVector(u, -sin(ro)), u2 = new V().crossVectors(r2, f);
  return { pos, right: r2, up: u2, fwd: f, tx, ty, dist: pos.distanceTo(j.pos) };
}
// a few points of the jet, metres in its own frame (nose at -z), for measuring how big it is in the picture
export const HULL = [[0, 0, -9.6], [0, .4, -5], [6.2, -.1, 3.4], [-6.2, -.1, 3.4], [6.2, -.1, 4.6], [-6.2, -.1, 4.6], [2.4, 3.1, 7.8], [-2.4, 3.1, 7.8], [3.9, -.1, 8.8], [-3.9, -.1, 8.8], [1.1, 0, 8.9], [-1.1, 0, 8.9]];
export function screenBox(t, flame = 0) { const j = jetState(t), c = camState(t), b = [9, -9, 9, -9]; for (const p of flame ? [...HULL, [1, 0, 8.9 + flame], [-1, 0, 8.9 + flame]] : HULL) { const q = new V(...p).applyQuaternion(j.quat).add(j.pos).sub(c.pos), z = q.dot(c.fwd); if (z < .5) continue; const x = q.dot(c.right) / z / c.tx * .5 + .5, y = .5 - q.dot(c.up) / z / c.ty * .5; if (mount(t) > .2 && (y > 1 || y < 0)) continue; b[0] = min(b[0], x); b[1] = max(b[1], x); b[2] = min(b[2], y); b[3] = max(b[3], y); } return b; }
