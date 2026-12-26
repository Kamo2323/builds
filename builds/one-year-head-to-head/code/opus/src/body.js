// The body of the car as one implicit shape. Metres. x forward from the rear axle, y up from the road, z to the right.
// Every panel is a smooth function (side view, plan view, cross-section). The mesh comes from rays that start on a line inside the car.
export const spline = (pts) => { // natural cubic spline, so reflections stay smooth
  const n = pts.length, x = pts.map(p => p[0]), y = pts.map(p => p[1]), a = [], b = [], c = [], d = [], m = new Array(n).fill(0); const h = i => x[i + 1] - x[i];
  for (let i = 1; i < n - 1; i++) { a[i] = h(i - 1); b[i] = 2 * (h(i - 1) + h(i)); c[i] = h(i); d[i] = 6 * ((y[i + 1] - y[i]) / h(i) - (y[i] - y[i - 1]) / h(i - 1)); }
  for (let i = 2; i < n - 1; i++) { const w = a[i] / b[i - 1]; b[i] -= w * c[i - 1]; d[i] -= w * d[i - 1]; } for (let i = n - 2; i > 0; i--) m[i] = (d[i] - (i < n - 2 ? c[i] * m[i + 1] : 0)) / b[i];
  return t => { if (t <= x[0]) return y[0] + (t - x[0]) * ((y[1] - y[0]) / h(0) - h(0) * m[1] / 6); if (t >= x[n - 1]) return y[n - 1] + (t - x[n - 1]) * ((y[n - 1] - y[n - 2]) / h(n - 2) + h(n - 2) * m[n - 2] / 6); let i = 0; while (t > x[i + 1]) i++; const H = h(i), A = (x[i + 1] - t) / H, B = 1 - A; return A * y[i] + B * y[i + 1] + ((A * A * A - A) * m[i] + (B * B * B - B) * m[i + 1]) * H * H / 6; };
};
const smax = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.max(a, b) + h * h * h * k / 6; }, smin = (a, b, k) => -smax(-a, -b, k);
const sst = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const WR = { x: 0, y: .316, r: .356 }, WF = { x: 2.271, y: .316, r: .342 };
// lower body
const deck = spline([[-1.1, .600], [-.95, .672], [-.8, .752], [-.6, .826], [-.4, .880], [-.2, .918], [.1, .945], [.6, .955], [1.2, .955], [1.7, .945], [2.0, .915], [2.25, .872], [2.5, .812], [2.75, .735], [2.95, .660], [3.1, .588], [3.25, .50]]);
const crest = spline([[1.7, 0], [1.95, .008], [2.2, .030], [2.45, .066], [2.7, .112], [2.85, .132], [2.98, .122], [3.1, .075], [3.2, .02]]);
const wide = spline([[-1.1, .66], [-.95, .728], [-.8, .776], [-.55, .806], [-.2, .818], [.2, .815], [.6, .803], [1.1, .795], [1.6, .793], [2.0, .796], [2.3, .794], [2.6, .774], [2.85, .728], [3.0, .682], [3.15, .62]]);
const tailX = spline([[.10, -.70], [.20, -.80], [.30, -.880], [.40, -.915], [.50, -.925], [.60, -.922], [.68, -.900], [.76, -.868], [.90, -.80]]);
const noseX = spline([[.12, 2.90], [.22, 3.02], [.32, 3.085], [.42, 3.105], [.52, 3.100], [.60, 3.07], [.70, 3.01], [.82, 2.92], [.95, 2.78]]);
const flare = (x, y, w, amp, wd) => { const q = Math.hypot(x - w.x, (y - w.y) * 1.02) - w.r; return amp * Math.exp(-Math.pow(Math.max(q, 0) / wd, 2)) * (q < 0 ? 1 : 1) * sst(.12, .30, y); };
const bodyF = (x, y, z) => { const az = Math.abs(z);
  const lower = y < .60 ? .040 * Math.pow((.60 - y) / .40, 2) : .115 * Math.pow((y - .60) / .32, 2.2); let W = wide(x) - lower + flare(x, y, WR, .034, .17) + flare(x, y, WF, .022, .14); const fs = az - W;
  const fr = sst(1.6, 2.1, x), q = az / .7; let H = deck(x) - (1 - fr) * (.098 * Math.pow(q, 2.3)) - fr * .035 * q * q; if (x > 1.7) { const e = (az - (.60 - .06 * sst(2.5, 3.1, x))) / .155; H += crest(x) * Math.exp(-e * e); if (az > .6) H -= .03 * fr * sst(.6, .8, az); } const ft = (y - H) * .93;
  const k = .10 + .09 * (1 - sst(-.2, .8, x)) + .05 * sst(1.9, 2.5, x); let f = smax(fs, ft, k);
  const fb = tailX(y) + .235 * Math.pow(az / .78, 3.4) + .02 * az * az - x; f = smax(f, fb * .95, .10); const fn = x - (noseX(y) - .37 * Math.pow(az / .78, 2.7) - .05 * az * az); f = smax(f, fn * .92, .13); f = smax(f, .175 - y, .05); return f; };
// headlamp barrels
const lamp = (x, y, z) => { const cz = Math.abs(z) - .575, a = .52; const ax = [Math.cos(a), Math.sin(a)]; const dx = x - 2.86, dy = y - .672; const t = dx * ax[0] + dy * ax[1], r = Math.hypot(dx * -ax[1] + dy * ax[0], cz); return smax(r - .112 - .02 * sst(0, -.4, t), Math.abs(t + .16) - .20, .03); };
// cabin: roof line, side glass, windscreen, fast back
const roof = spline([[-.75, .700], [-.5, .822], [-.3, .910], [-.1, .998], [.1, 1.082], [.3, 1.156], [.5, 1.217], [.7, 1.262], [.95, 1.297], [1.2, 1.306], [1.4, 1.292], [1.55, 1.255], [1.7, 1.17], [1.85, 1.069], [2.0, .966], [2.15, .862], [2.3, .755]]);
const cabW = spline([[-.7, .40], [-.45, .485], [-.2, .558], [0, .604], [.3, .650], [.7, .678], [1.1, .686], [1.5, .680], [1.8, .655], [2.0, .620], [2.2, .57]]);
const cabF = (x, y, z) => { const az = Math.abs(z), u = Math.max(y - .90, 0); const W = cabW(x) - .30 * u - .62 * Math.pow(Math.max(u - .10, 0), 2) * 1.1; const fs = (az - W) * .95; const wsc = sst(1.35, 1.75, x), bk = 1 - sst(.2, .7, x); const H = roof(x) - (.050 + .055 * wsc + .030 * bk) * Math.pow(az / .52, 2.2); const ft = (y - H) * (.98 - .12 * wsc - .05 * bk); return smax(smax(fs, ft, .085 - .03 * wsc), .78 - y, .02); };
// ducktail
const duck = spline([[-1.0, .945], [-.93, .925], [-.84, .886], [-.74, .860], [-.62, .848], [-.50, .853], [-.38, .87]]);
const duckF = (x, y, z) => { const az = Math.abs(z); const e = sst(.36, .60, az); const H = duck(x) - .125 * e * e - .012 * Math.pow(az / .5, 2); const ft = (y - H) * .95; const xb = -.938 + .075 * Math.pow(az / .56, 4) + sst(.915, .72, y) * .040; const fb = (xb - x) * .97; const fs = az - .60 + .06 * sst(-.6, -.95, x) * -1 - .0; let f = smax(ft, fb, .012); f = smax(f, fs, .05); return smax(f, .64 - y, .03); };
// rear bumper and its two uprights
const bumpF = (x, y, z) => { const az = Math.abs(z); const sh = -.040 * (1 - Math.pow(Math.abs(y - .455) / .125, 4)); const xb = tailX(.47) + .235 * Math.pow(az / .78, 3.4) + .02 * az * az - .012 + Math.max(-.045, sh) * 1; const fb = xb - x; const lower = .040 * Math.pow((.60 - y) / .40, 2); const fs = az - (wide(Math.max(x, -.8)) - lower + .010); let f = smax(fb, fs, .11); f = smax(f, Math.abs(y - .448) - .112, .028); return smax(f, x + .40, .02); };
const upr = (x, y, z) => { const dz = Math.abs(Math.abs(z) - .285) - .030; const xb = tailX(.47) - .095 + .4 * Math.pow(Math.max(Math.abs(y - .46) - .05, 0), 1.4); const f = Math.max(dz, 0); return smax(smax(dz, Math.abs(y - .455) - .118, .045), Math.max(xb - x, x + .86), .03) + f * 0; };
const frontB = (x, y, z) => { const az = Math.abs(z); const xb = noseX(.45) - .37 * Math.pow(az / .78, 2.7) - .05 * az * az + .018; let f = smax(x - xb, az - (wide(Math.min(x, 2.75)) + .004), .11); f = smax(f, Math.abs(y - .43) - .085, .03); return smax(f, 2.66 - x, .02); };
export function F(x, y, z) { let f = bodyF(x, y, z); if (x < .1) { f = smin(f, bumpF(x, y, z), .016); f = smin(f, upr(x, y, z), .02); f = smin(f, duckF(x, y, z), .035); } if (x > 2.3) { f = smin(f, lamp(x, y, z), .035); f = smin(f, frontB(x, y, z), .014); } return smin(f, cabF(x, y, z), .030); }
export function N(x, y, z, e = .0012) { const a = F(x + e, y, z) - F(x - e, y, z), b = F(x, y + e, z) - F(x, y - e, z), c = F(x, y, z + e) - F(x, y, z - e), l = Math.hypot(a, b, c) || 1; return [a / l, b / l, c / l]; }
/** First surface point from p along unit d. */
export function cast(p, d, max = 2.4) { let a = 0, b = max; let t = .05; for (; t < max; t += .035) if (F(p[0] + d[0] * t, p[1] + d[1] * t, p[2] + d[2] * t) > 0) { b = t; a = t - .035; break; } for (let i = 0; i < 22; i++) { const m = .5 * (a + b); if (F(p[0] + d[0] * m, p[1] + d[1] * m, p[2] + d[2] * m) > 0) b = m; else a = m; } const m = .5 * (a + b); return [p[0] + d[0] * m, p[1] + d[1] * m, p[2] + d[2] * m]; }
/** Outer side of the body at (x, y): the z where the skin is. */
export function sideZ(x, y) { let a = .3, b = 1.0; for (let i = 0; i < 30; i++) { const m = .5 * (a + b); if (F(x, y, m) > 0) b = m; else a = m; } return .5 * (a + b); }
/** Skin mesh of the right half plus its mirror. nu along the car, nv around it. */
export function skin(nu, nv) {
  const A = [-.22, .60], B = [2.50, .55]; const L = B[0] - A[0]; const P = new Float32Array((nu + 1) * (nv + 1) * 3 * 2), Nn = new Float32Array(P.length), idx = []; const rA = .74, rB = .62; const tot = rA * Math.PI / 2 * 1.35 + L + rB * Math.PI / 2 * 1.2, ea = rA * Math.PI / 2 * 1.35 / tot, eb = 1 - rB * Math.PI / 2 * 1.2 / tot;
  // around: 0 is straight up, 1 straight down, denser near the ducktail lip
  for (let i = 0; i <= nu; i++) { const u = i / nu; let cx, cy, fan; if (u < ea) { cx = A[0]; cy = A[1]; fan = -(1 - u / ea) * Math.PI / 2; } else if (u > eb) { cx = B[0]; cy = B[1]; fan = (u - eb) / (1 - eb) * Math.PI / 2; } else { const t = (u - ea) / (eb - ea); cx = A[0] + L * t; cy = A[1] + (B[1] - A[1]) * t; fan = 0; }
    for (let j = 0; j <= nv; j++) { const v = j / nv, th = v * Math.PI; let dx, dy, dz; if (fan === 0) { dx = 0; dy = Math.cos(th); dz = Math.sin(th); } else { const c = Math.cos(fan), s = Math.sin(fan); dy = Math.cos(th) * c * 1; dz = Math.sin(th) * c; dx = s; /* sweep the end caps */ }
      const l = Math.hypot(dx, dy, dz); const p = cast([cx, cy, 0], [dx / l, dy / l, dz / l]), n = N(p[0], p[1], p[2]); const k = (i * (nv + 1) + j) * 3; P[k] = p[0]; P[k + 1] = p[1]; P[k + 2] = Math.max(0, p[2]); Nn[k] = n[0]; Nn[k + 1] = n[1]; Nn[k + 2] = j === 0 || j === nv ? 0 : n[2]; } }
  const half = (nu + 1) * (nv + 1); for (let i = 0; i < half; i++) { const k = i * 3, m = (i + half) * 3; P[m] = P[k]; P[m + 1] = P[k + 1]; P[m + 2] = -P[k + 2]; Nn[m] = Nn[k]; Nn[m + 1] = Nn[k + 1]; Nn[m + 2] = -Nn[k + 2]; }
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); const c = a + half, d = b + half; idx.push(c, d, c + 1, d, d + 1, c + 1); }
  return { P, N: Nn, idx: new Uint32Array(idx) };
}
