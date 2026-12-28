// A road or path as a smooth line. Points come from the map file, the line between them is a cubic curve, stored every metre.
// s = metres along the line. Lateral a: + is right of the driver. bank: + means the right side is lower, as in a right hand bend.
export class Line {
  constructor({ points, closed = false, width = 10, id = '' }, step = 1) {
    let P = points.map(p => [p[0], p[1], p[2], p[3] || 0, p[4] || width]); this.id = id; this.closed = closed;
    const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); P = P.filter((p, i) => !i || far(p, P[i - 1]) > 1e-4); if (closed && far(P[0], P[P.length - 1]) < .01) P.pop();
    const n = P.length, segs = closed ? n : n - 1, idx = i => closed ? (i + n) % n : i, L = i => far(P[idx(i)], P[idx(i + 1)]);
    if (n < 2) throw new Error(`line ${id}: needs two points or more`);
    const M = P.map((p, i) => { const a = !closed && i === 0, b = !closed && i === n - 1, m = []; const h0 = a ? 0 : L(i - 1 + (closed ? n : 0)), h1 = b ? 0 : L(i); for (let k = 0; k < 5; k++) { const d1 = b ? 0 : (P[idx(i + 1)][k] - p[k]) / h1, d0 = a ? 0 : (p[k] - P[idx(i - 1)][k]) / h0; m[k] = a ? d1 : b ? d0 : (d0 * h1 + d1 * h0) / (h0 + h1); } return m; });
    if (!closed && n > 2) { for (const [i, j, h] of [[0, 1, L(0)], [n - 1, n - 2, L(n - 2)]]) for (let k = 0; k < 5; k++) { const d = (P[Math.max(i, j)][k] - P[Math.min(i, j)][k]) / h; M[i][k] = 2 * d - M[j][k]; } }   // ends keep the same bend as their neighbour
    const fine = [], S = [0]; for (let i = 0; i < segs; i++) { const a = P[i], b = P[idx(i + 1)], m = M[i], q = M[idx(i + 1)], h = L(i), c = Math.max(2, Math.ceil(h / .25)); for (let j = i ? 1 : 0; j <= c; j++) { const t = j / c, t2 = t * t, t3 = t2 * t, o = []; for (let k = 0; k < 5; k++) o[k] = (2 * t3 - 3 * t2 + 1) * a[k] + (t3 - 2 * t2 + t) * h * m[k] + (3 * t2 - 2 * t3) * b[k] + (t3 - t2) * h * q[k]; if (fine.length) S.push(S[S.length - 1] + far(o, fine[fine.length - 1])); fine.push(o); } }
    this.length = S[S.length - 1]; this.n = Math.max(2, Math.round(this.length / step)); this.step = this.length / this.n; const N = this.n + 1, D = this.data = new Float64Array(N * 9);   // x y z bank width tx ty tz curve
    for (let i = 0, j = 0; i < N; i++) { const s = Math.min(i * this.step, this.length); while (j < S.length - 2 && S[j + 1] < s) j++; const f = Math.min(1, (s - S[j]) / (S[j + 1] - S[j] || 1)); for (let k = 0; k < 5; k++) D[i * 9 + k] = fine[j][k] + (fine[j + 1][k] - fine[j][k]) * f; }
    const w = i => closed ? ((i % this.n) + this.n) % this.n : Math.max(0, Math.min(this.n, i));
    const Fp = q => { q = closed ? ((q % this.length) + this.length) % this.length : q; let a = 0, b = S.length - 1; while (b - a > 1) { const c = a + b >> 1; if (S[c] <= q) a = c; else b = c; } const f = (q - S[a]) / (S[a + 1] - S[a] || 1); return [0, 1, 2].map(k => fine[a][k] + (fine[a + 1][k] - fine[a][k]) * f); };
    for (let i = 0; i < N; i++) { const q = i * this.step, h = .4, end = !closed && (q < h || q > this.length - h), v = (a, b) => { const A = Fp(a), B = Fp(b); return [0, 1, 2].map(k => (B[k] - A[k]) / (b - a)); }; let t; if (end) { const g = q < h ? 1 : -1, e = q < h ? 0 : this.length, c1 = g > 0 ? v(e, e + h) : v(e - h, e), c2 = g > 0 ? v(e + h, e + 2 * h) : v(e - 2 * h, e - h); t = [0, 1, 2].map(k => 1.5 * c1[k] - .5 * c2[k]); } else t = v(q - h, q + h); const l = Math.hypot(...t) || 1; for (let k = 0; k < 3; k++) D[i * 9 + 5 + k] = t[k] / l; }
    const r = Math.max(1, Math.round(4 / this.step)); for (let i = 0; i < N; i++) { const a = w(i - r) * 9, b = w(i + r) * 9, u = [D[a + 5], D[a + 7]], v = [D[b + 5], D[b + 7]], c = Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]); let d = (closed ? 2 * r : (b - a) / 9) * this.step; D[i * 9 + 8] = d ? c / d : 0; }
  }
  wrap(s) { return this.closed ? ((s % this.length) + this.length) % this.length : Math.max(0, Math.min(this.length, s)); }
  // Everything about one spot. p = middle of the surface, t = forward, r = right (leans with the bank), u = up, k = bend in 1/m (+ right).
  at(s, o = {}) {
    const f = this.wrap(s) / this.step, i = Math.min(this.n - 1, Math.floor(f)), t = f - i, D = this.data, a = i * 9, b = a + 9, m = k => D[a + k] + (D[b + k] - D[a + k]) * t; let x = m(5), y = m(6), z = m(7); const l = Math.hypot(x, y, z) || 1; x /= l; y /= l; z /= l;
    const h = Math.hypot(x, z) || 1e-9, rx = -z / h, rz = x / h, bank = m(3), c = Math.cos(bank), q = Math.sin(bank);
    const vx = -y * x / h, vy = h, vz = -y * z / h;   // up, square to the slope
    o.s = s; o.p = [m(0), m(1), m(2)]; o.t = [x, y, z]; o.r = [rx * c - vx * q, -vy * q, rz * c - vz * q]; o.u = [vx * c + rx * q, vy * c, vz * c + rz * q]; o.w = m(4); o.bank = bank; o.k = m(8); o.slope = y / h; return o;
  }
  point(s, a = 0, b = 0) { const o = this.at(s); return [o.p[0] + o.r[0] * a + o.u[0] * b, o.p[1] + o.r[1] * a + o.u[1] * b, o.p[2] + o.r[2] * a + o.u[2] * b]; }
  // Spots for drawing: close together in bends, far apart on straights.
  stations(from, to, max = 5, angle = .05) { const out = [from]; let s = from; while (s < to - 1e-6) { const k = Math.max(Math.abs(this.at(s).k), Math.abs(this.at(Math.min(to, s + 2)).k)); s = Math.min(to, s + Math.max(.6, Math.min(max, k ? angle / k : max))); if (to - s < .3) s = to; out.push(s); } return out; }
  heading(s) { const o = this.at(s); return Math.atan2(o.t[0], o.t[2]); }
}
// Finds roads near a spot quickly.
export class Near {
  constructor(lines, cell = 16) { this.lines = lines; this.cell = cell; this.map = new Map(); lines.forEach((l, i) => { for (let j = 0; j <= l.n; j++) { const k = this.key(l.data[j * 9], l.data[j * 9 + 2]); let a = this.map.get(k); if (!a) this.map.set(k, a = []); a.push(i, j); } }); }
  key(x, z) { return Math.floor(x / this.cell) * 73856093 + Math.floor(z / this.cell) * 19349663; }
  // All places where a road passes within r metres (measured flat, from its middle line): [{ line, s, a, y, w }], a = sideways metres. One result for each pass, so a spiral gives one per turn.
  find(x, z, r) {
    const best = new Map(), c = this.cell, R = Math.ceil(r / c); const ix = Math.floor(x / c), iz = Math.floor(z / c);
    for (let i = -R; i <= R; i++) for (let j = -R; j <= R; j++) { const a = this.map.get((ix + i) * 73856093 + (iz + j) * 19349663); if (!a) continue; for (let q = 0; q < a.length; q += 2) { const l = this.lines[a[q]], d = l.data, o = a[q + 1] * 9, dx = x - d[o], dz = z - d[o + 2], e = dx * dx + dz * dz; if (e > r * r) continue; const list = best.get(a[q]) || []; if (!list.length) best.set(a[q], list); const s = a[q + 1] * l.step; let hit = null; for (const h of list) { const g = Math.abs(h.s - s); if (Math.min(g, l.closed ? l.length - g : g) < r + 6 && Math.abs(h.y0 - d[o + 1]) < 3) { hit = h; break; } } if (!hit) list.push({ s, e, y0: d[o + 1] }); else if (e < hit.e) { hit.s = s; hit.e = e; hit.y0 = d[o + 1]; } } }
    const out = []; for (const [i, list] of best) { const l = this.lines[i]; for (const h of list) { const o = l.at(h.s), dx = x - o.p[0], dz = z - o.p[2], f = Math.hypot(o.t[0], o.t[2]) || 1, along = (dx * o.t[0] + dz * o.t[2]) / f, a = (dx * -o.t[2] + dz * o.t[0]) / f; if (Math.abs(along) > l.step * 1.2 + .5) continue; out.push({ line: l, i, s: h.s, a, w: o.w, y: o.p[1] - Math.tan(o.bank) * a + along * o.slope }); } } return out;
  }
}
