// Smooth flight paths: every channel is a cubic spline with continuous acceleration, straight-line outside its ends.
import { V } from '../core/geo.js';
/** Clamped cubic spline through (ts, vs) with end slopes d0 and d1. */
export function spline(ts, vs, d0 = 0, d1 = 0) {
  const n = ts.length; if (n === 1) return () => vs[0]; const h = [], a = new Array(n).fill(0), b = [], c = new Array(n).fill(0), r = []; for (let i = 0; i < n - 1; i++) h.push(ts[i + 1] - ts[i]);
  for (let i = 0; i < n; i++) { if (i === 0) { b[0] = 2 * h[0]; c[0] = h[0]; r[0] = 6 * ((vs[1] - vs[0]) / h[0] - d0); } else if (i === n - 1) { a[i] = h[i - 1]; b[i] = 2 * h[i - 1]; r[i] = 6 * (d1 - (vs[i] - vs[i - 1]) / h[i - 1]); } else { a[i] = h[i - 1]; b[i] = 2 * (h[i - 1] + h[i]); c[i] = h[i]; r[i] = 6 * ((vs[i + 1] - vs[i]) / h[i] - (vs[i] - vs[i - 1]) / h[i - 1]); } }
  for (let i = 1; i < n; i++) { const w = a[i] / b[i - 1]; b[i] -= w * c[i - 1]; r[i] -= w * r[i - 1]; } const m = new Array(n); m[n - 1] = r[n - 1] / b[n - 1]; for (let i = n - 2; i >= 0; i--) m[i] = (r[i] - c[i] * m[i + 1]) / b[i];
  return t => { if (t <= ts[0]) return vs[0] + d0 * (t - ts[0]); if (t >= ts[n - 1]) return vs[n - 1] + d1 * (t - ts[n - 1]); let i = 0; while (t > ts[i + 1]) i++; const H = h[i], A = (ts[i + 1] - t) / H, B = 1 - A; return A * vs[i] + B * vs[i + 1] + ((A * A * A - A) * m[i] + (B * B * B - B) * m[i + 1]) * H * H / 6; };
}
/** Position path through [t, x, y, z] rows with end velocities. */
export function path3(K, v0 = [0, 0, 0], v1 = [0, 0, 0]) { const ts = K.map(k => k[0]), f = [1, 2, 3].map(j => spline(ts, K.map(k => k[j]), v0[j - 1], v1[j - 1])); return t => V(f[0](t), f[1](t), f[2](t)); }
/** Camera from a position path and angle channels in degrees. yaw 0 looks along -z and grows to the left, pitch is up, roll leans left. ch: {yaw:[[t,v],...],pitch,roll,fov,focus,aperture} */
export function flyCam(pos, ch, extra = {}) {
  const f = {}; for (const k in ch) f[k] = spline(ch[k].map(q => q[0]), ch[k].map(q => q[1])); const R = Math.PI / 180;
  return t => { const p = pos(t), y = f.yaw(t) * R, a = f.pitch(t) * R, d = extra.look ?? 6; return { pos: p, target: V(p.x - Math.sin(y) * Math.cos(a) * d, p.y + Math.sin(a) * d, p.z - Math.cos(y) * Math.cos(a) * d), fov: f.fov(t), roll: f.roll(t) * R, focus: Math.max(.3, f.focus(t)), aperture: Math.max(0, f.aperture(t)), near: extra.near ?? .03, far: extra.far ?? 160 }; };
}
