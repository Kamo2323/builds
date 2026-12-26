// The road: one line through all five places. s is metres along it, d is metres to the right of it.
import { spline } from './body.js';
export const S0 = -90, S1 = 700, DS = .5, NS = Math.round((S1 - S0) / DS) + 1;
const sst = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }; export { sst };
// start, end, degrees to the right
const BENDS = [[8, 62, -13], [70, 124, -34], [126, 180, 35], [198, 246, -17], [250, 306, 24], [312, 368, -20], [403, 516, 64], [524, 616, -58]];
const elev = spline([[-120, 47.5], [-60, 45.6], [0, 43.4], [60, 41.2], [110, 39.6], [180, 38.8], [230, 37.6], [290, 34.2], [350, 29.4], [392, 26.9], [420, 26.35], [480, 26.3], [560, 26.3], [720, 26.3]]);
export const X = new Float64Array(NS), Z = new Float64Array(NS), Y = new Float64Array(NS), H = new Float64Array(NS), K = new Float64Array(NS);
{ let x = 0, z = 0, th = 0; for (let i = 0; i < NS; i++) { const s = S0 + i * DS; let k = 0; for (const [a, b, g] of BENDS) { const L = b - a, t = (s - a) / L; if (t > 0 && t < 1) { const w = sst(0, .28, t) * (1 - sst(.72, 1, t)); k += g * Math.PI / 180 / (L * .72) * w; } } K[i] = k; H[i] = th; X[i] = x; Z[i] = z; Y[i] = elev(s); th += k * DS; x += Math.sin(th - k * DS / 2) * DS; z -= Math.cos(th - k * DS / 2) * DS; } const o = Math.round(-S0 / DS), x0 = X[o], z0 = Z[o]; for (let i = 0; i < NS; i++) { X[i] -= x0; Z[i] -= z0; } }
const lerpAt = (A, s) => { const f = Math.min(NS - 1.001, Math.max(0, (s - S0) / DS)), i = Math.floor(f); return A[i] + (A[i + 1] - A[i]) * (f - i); };
export const yAt = s => lerpAt(Y, s), hAt = s => lerpAt(H, s), kAt = s => lerpAt(K, s);
/** World point of (s, d), h above the road. */
export function at(s, d = 0, h = 0) { const th = hAt(s); return [lerpAt(X, s) + Math.cos(th) * d, yAt(s) + h, lerpAt(Z, s) + Math.sin(th) * d]; }
/** Nearest (s, d) of a world point. */
export function near(x, z, lo = S0, hi = S1) { let b = 1e18, k = 0; const i0 = Math.max(0, Math.floor((lo - S0) / DS)), i1 = Math.min(NS - 1, Math.ceil((hi - S0) / DS)); for (let i = i0; i <= i1; i += 6) { const q = (X[i] - x) ** 2 + (Z[i] - z) ** 2; if (q < b) { b = q; k = i; } } for (let i = Math.max(i0, k - 6); i <= Math.min(i1, k + 6); i++) { const q = (X[i] - x) ** 2 + (Z[i] - z) ** 2; if (q < b) { b = q; k = i; } } const th = H[k], dx = x - X[k], dz = z - Z[k]; const al = dx * Math.sin(th) - dz * Math.cos(th); return [S0 + k * DS + al, dx * Math.cos(th) + dz * Math.sin(th), Math.sqrt(b)]; }
// value noise for heights and placement
const fr = x => x - Math.floor(x); export const h2 = (x, y) => { let a = fr(x * .1031), b = fr(y * .1031), c = a; const d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33); a += d; b += d; c += d; return fr((a + b) * c); }; export const h3 = (x, y, z) => { let a = fr(x * .1031), b = fr(y * .1031), c = fr(z * .1031); const d = a * (c + 31.32) + b * (b + 31.32) + c * (a + 31.32); a += d; b += d; c += d; return fr((a + b) * c); };
export const n2 = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return (h2(i, j) * (1 - u) + h2(i + 1, j) * u) * (1 - v) + (h2(i, j + 1) * (1 - u) + h2(i + 1, j + 1) * u) * v; };
export const n3 = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); const f = (a, b) => (h3(i, a, b) * (1 - u) + h3(i + 1, a, b) * u); return (f(j, k) * (1 - v) + f(j + 1, k) * v) * (1 - w) + (f(j, k + 1) * (1 - v) + f(j + 1, k + 1) * v) * w; };
export const fb2 = (x, y, o = 5) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { s += a * n2(x, y); const q = 1.6 * x + 1.2 * y + 7.1; y = -1.2 * x + 1.6 * y + 7.1; x = q; a *= .5; } return s; };
export const fb = (x, y, z, o = 4) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { s += a * n3(x, y, z); x = x * 2.03 + 3.1; y = y * 2.03 + 1.7; z = z * 2.03 + 5.3; a *= .5; } return s; };
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// Places along the road
export const ARCH0 = 183, ARCH1 = 195.5, SHORE = 393, ICE = 24.75;
/** Ground height next to the road, for the green, golden and white parts. The rock coast between 88 and 200 is its own mesh. */
export function ground(x, z, s, d) {
  const ad = Math.abs(d), r = yAt(s); const nz = fb2(x * .045, z * .045, 4) - .47, nf = fb2(x * .35, z * .35, 3) - .44; const o = Math.max(0, ad - 4.4); let h;
  const spring = d < 0 ? .34 * o + .0016 * o * o : -.24 * o - .0018 * Math.min(o, 90) ** 2; const autumn = d < 0 ? .36 * o + .001 * o * o : -.10 * Math.min(o, 9) + .30 * Math.max(0, o - 11) + .001 * o * o; const winter = .10 * o + .0035 * Math.min(o, 60) ** 2;
  const a = sst(150, 200, s), w = sst(286, 330, s); h = spring * (1 - a) + autumn * a * (1 - w) + winter * w; h = Math.min(h, 46 + 20 * nz); if (d > 8 && s > 180 && s < 330) { const j = 15 * (fb2(x * .07, z * .07, 4) - .47) + 5 * (n2(x * .33, z * .33) - .5), led = 5 * n2(x * .12 + 7, z * .12); const a1 = Math.min(1, Math.max(0, (d + j - 31 - 75 * sst(236, 300, s)) / 15)), a2 = Math.min(1, Math.max(0, (d + j * .6 - 12) / 10)) * (1 - Math.min(1, Math.max(0, (s + j - 200) / 13))); const q = Math.max(a1, a2) * sst(180, 189, s); h -= 62 * (q + .05 * Math.sin(q * 25 + led) * Math.min(1, q * 5)) * sst(8, 11, d) * sst(330, 318, s); }
  h += nz * Math.min(8, o * .28) + nf * Math.min(.55, o * .16) - .06 - .05 * sst(3.4, 4.4, ad); // a snow bank thrown up by the plough
  h += w * .55 * Math.exp(-(((ad - 5.3) / .75) ** 2)) * (.7 + .8 * n2(s * .4, d > 0 ? 3 : 9)); let y = r + h; if (d > 0 && s > 186 && s < 272) y -= 0;
  const lk = sst(SHORE - 24, SHORE + 5, s + 30 * (fb2(d * .035, 4.4, 4) - .46) * sst(7, 26, ad)); if (lk > 0) { const w = sst(4.2, 10.5, ad), bank = ICE - .9 - .10 * Math.max(0, ad - 10); y = y * (1 - lk) + ((r - .12) * (1 - w) + bank * w) * lk; }
  return y; }
