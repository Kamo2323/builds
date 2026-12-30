// The shot: where the helicopter is, where the camera is, what light there is, at every moment.
import * as THREE from 'three'; import { V3 } from './engine.js';
export const D2R = Math.PI / 180, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), sst = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, mixf = (a, b, t) => a + (b - a) * t;
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const hh = (i, k) => { let x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); }; export const n1 = (t, k) => { const i = Math.floor(t), f = t - i, u = f * f * f * (f * (f * 6 - 15) + 10); return (hh(i, k) * (1 - u) + hh(i + 1, k) * u) * 2 - 1; };
/** natural cubic spline through [t, ...v] */
export function spline(k) { const n = k.length, m = k[0].length - 1, M = []; for (let c = 1; c <= m; c++) { const a = new Float64Array(n), b = new Float64Array(n), z = new Float64Array(n); for (let i = 1; i < n - 1; i++) { const h0 = k[i][0] - k[i - 1][0], h1 = k[i + 1][0] - k[i][0], l = 2 * (h0 + h1) - h0 * a[i - 1]; a[i] = h1 / l; b[i] = (6 * ((k[i + 1][c] - k[i][c]) / h1 - (k[i][c] - k[i - 1][c]) / h0) - h0 * b[i - 1]) / l; } for (let i = n - 2; i > 0; i--) z[i] = b[i] - a[i] * z[i + 1]; M.push(z); }
  return (t, o = []) => { let i = 0; while (i < n - 2 && t > k[i + 1][0]) i++; const h = k[i + 1][0] - k[i][0], a = (k[i + 1][0] - t), b = t - k[i][0]; for (let c = 0; c < m; c++) { const z = M[c]; o[c] = z[i] * a * a * a / (6 * h) + z[i + 1] * b * b * b / (6 * h) + (k[i][c + 1] / h - z[i] * h / 6) * a + (k[i + 1][c + 1] / h - z[i + 1] * h / 6) * b; } return o; }; }
export const key = ks => { const f = spline(ks); return t => f(t)[0]; };
export const ramp = keys => t => { let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++; const [a, p] = keys[i], [b, q] = keys[i + 1], u = sst(a, b, t); return Array.isArray(p) ? p.map((v, k) => v + (q[k] - v) * u) : p + (q - p) * u; };

// ---- the flight and the camera come from the shot plan: src/plan.json holds one smooth value per frame
const TIPS = []; for (let i = 0; i < 24; i++) { const a = i / 24 * 6.2831853; TIPS.push([Math.cos(a) * 5.08, 1.62, Math.sin(a) * 5.08 - .1]); } TIPS.push([0, .2, -3.1], [0, 1.0, 6.6], [0, -1.3, 0], [0, 1.7, 6.5]);
const HZ = 240, T0 = -.5, T1 = 20.5, NT = Math.round((T1 - T0) * HZ) + 1;
export class Shot {
  constructor(plan, w, h) { this.a = h / w; const at = n => { const v = plan[n], f0 = plan.f0; return t => { const u = clamp(t * 60 - f0, 1, v.length - 3), i = Math.min(v.length - 3, Math.floor(u)), x = u - i; return v[i - 1] * (-x * (x - 1) * (x - 2) / 6) + v[i] * ((x + 1) * (x - 1) * (x - 2) / 2) + v[i + 1] * (-(x + 1) * x * (x - 2) / 2) + v[i + 2] * ((x + 1) * x * (x - 1) / 6); }; }; this.q = {}; for (const k in plan) if (k !== 'f0') this.q[k] = at(k); const { x, y, d } = this.q; this.P = t => V3(x(t), y(t), -d(t)); this.plan(); }
  plan() {
    const Q = this.q; this.H = []; this.C = []; const V = t => { const e = .05; return this.P(t + e).sub(this.P(t - e)).multiplyScalar(.5 / e); };
    const psiAt = t => { let s = 0, w = 0; for (let k = -6; k <= 6; k++) { const g = Math.exp(-.5 * (k / 3) ** 2), v = V(t + k * .06); s += Math.atan2(v.x, -v.z) * g; w += g; } return s / w; };
    for (let i = 0; i < NT; i++) { const t = T0 + i / HZ, v = V(t), psi = psiAt(t), roll = Q.bank(t) * D2R + .010 * n1(t * 1.3, 3) + .005 * n1(t * 3.7, 4), pitch = Q.nose(t) * D2R + .008 * n1(t * 1.1, 5) + .003 * n1(t * 4.1, 6), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch, -psi + .008 * n1(t * .9, 7), -roll, 'YXZ')), p = this.P(t);
      this.H.push({ pos: p, quat: q, matrix: new THREE.Matrix4().compose(p, q, V3(1, 1, 1)), v, psi, roll, pitch }); }
    const kp = []; for (let i = 0; i < NT; i += 4) kp.push(this.solve(T0 + i / HZ, this.H[i])); this.kp = kp;
    const f = (i, g) => { const u = i / 4, a = clamp(Math.floor(u) - 1, 0, kp.length - 4), x = u - a; const L = [-(x - 1) * (x - 2) * (x - 3) / 6, x * (x - 2) * (x - 3) / 2, -x * (x - 1) * (x - 3) / 2, x * (x - 1) * (x - 2) / 6]; return L[0] * g(kp[a]) + L[1] * g(kp[a + 1]) + L[2] * g(kp[a + 2]) + L[3] * g(kp[a + 3]); };
    // the last small corrections of a gyro head
    for (let i = 0; i < NT; i++) { const t = T0 + i / HZ, am = D2R; const yaw = f(i, c => c.yaw) + (.07 * n1(t * .9, 21) + .025 * n1(t * 3.3, 22) + .007 * n1(t * 9, 23)) * am, pit = f(i, c => c.pit) + (.06 * n1(t * .8, 24) + .022 * n1(t * 3.9, 25) + .008 * n1(t * 11, 26)) * am, rol = f(i, c => c.rol) + .04 * n1(t * 2.7, 28) * am;
      this.C.push({ pos: V3(f(i, c => c.pos.x), f(i, c => c.pos.y), f(i, c => c.pos.z)), quat: new THREE.Quaternion().setFromEuler(new THREE.Euler(pit, yaw, rol, 'YXZ')), fov: f(i, c => c.fov), D: f(i, c => c.D) }); }
  }
  /** Finds the camera from the plan's numbers: side, height angle, tilt, roll and lens are given, the distance follows from the width, the aim from cx and cy. */
  solve(t, h) {
    const Q = this.q, az = h.psi - Q.side(t) * D2R, th = Math.tan(Q.fov(t) * D2R / 2), tv = th * this.a, want = Q.w(t) / 100, cx = Q.cx(t), cy = Q.cy(t), rol = -Q.roll(t) * D2R, pit = Q.tilt(t) * D2R; let ab = Q.above(t) * D2R, ya = -az; const pts = TIPS.map(p => V3(...p).applyMatrix4(h.matrix)), pos = V3(), q = new THREE.Quaternion(), qi = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ'), p = V3(); let D = 20;
    for (let i = 0; i < 60; i++) { const F = V3(Math.sin(az) * Math.cos(ab), -Math.sin(ab), -Math.cos(az) * Math.cos(ab)); pos.copy(h.pos).addScaledVector(F, -D); e.set(pit, ya, rol); q.setFromEuler(e); qi.copy(q).invert(); let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const b of pts) { p.copy(b).sub(pos).applyQuaternion(qi); const z = Math.max(-p.z, .5), x = p.x / z / th, y = p.y / z / tv; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } const w = (x1 - x0) / 2; D *= 1 + .8 * (w / want - 1); ya -= ((x0 + x1) / 2 - cx) * th * .8 / Math.max(.5, Math.cos(pit)); ab += ((y0 + y1) / 2 - cy) * tv * .8; }
    return { pos: pos.clone(), yaw: ya, pit, rol, fov: 2 * Math.atan(tv) / D2R, D, ab };
  }
  lerpAt(t) { const f = clamp((t - T0) * HZ, 0, NT - 1.001), i = Math.floor(f), u = f - i, a = this.H[i], b = this.H[i + 1], c = this.C[i], d = this.C[i + 1]; const pos = a.pos.clone().lerp(b.pos, u), quat = a.quat.clone().slerp(b.quat, u); return { heli: { pos, quat, matrix: new THREE.Matrix4().compose(pos, quat, V3(1, 1, 1)), v: a.v, psi: a.psi, roll: a.roll }, cam: { pos: c.pos.clone().lerp(d.pos, u), quat: c.quat.clone().slerp(d.quat, u), fov: c.fov + (d.fov - c.fov) * u, focus: c.D, ap: .010 } }; }
  /** The box round the helicopter at time t: share of the width, centre. */
  width(t) { const s = this.lerpAt(t), qi = s.cam.quat.clone().invert(), th = Math.tan(s.cam.fov * D2R / 2) / this.a; let lo = 9, hi = -9, y0 = 9, y1 = -9; for (const b of TIPS) { const p = V3(...b).applyMatrix4(s.heli.matrix).sub(s.cam.pos).applyQuaternion(qi), x = p.x / -p.z / th, y = p.y / -p.z / th / this.a; lo = Math.min(lo, x); hi = Math.max(hi, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { w: (hi - lo) / 2, x: (hi + lo) / 2, y: (y0 + y1) / 2, D: s.cam.focus }; }
}
export const dirOf = (az, el) => V3(Math.sin(az * D2R) * Math.cos(el * D2R), Math.sin(el * D2R), -Math.cos(az * D2R) * Math.cos(el * D2R));
