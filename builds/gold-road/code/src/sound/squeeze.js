// The engine tables packed small: lapped cosine transform, one step size per band, numbers coded by what stands beside them (rANS). Makes the very buffers of motor-1..3.bin again (differences far under the sound, docs/sound.md).
// Written by tools/sound/web-motor.mjs, which also uses the sums below. Runs in a worker (motor.js) and in Node, so the class must not use anything from outside itself.
export class Squeeze {
  constructor() { this.memo = {}; this.map = new Uint8Array(4096); for (let i = 0; i < 4096; i++) this.map[i] = i < 10 ? i : Math.min(31, 10 + Math.floor(2.5 * Math.log2(i / 10))); }
  plan(N) { return this.memo[N] ||= (() => { const H = N / 2, r = new Uint16Array(H), c = new Float64Array(H), s = new Float64Array(H), tc = new Float64Array(H), ts = new Float64Array(H), w = new Float64Array(2 * N); let bits = 0; while (1 << bits < H) bits++; for (let i = 0; i < H; i++) { let q = 0; for (let b = 0; b < bits; b++) if (i >> b & 1) q |= 1 << bits - 1 - b; r[i] = q; c[i] = Math.cos(-2 * Math.PI * i / H); s[i] = Math.sin(-2 * Math.PI * i / H); tc[i] = Math.cos(-Math.PI * (8 * i + 1) / (8 * N)); ts[i] = Math.sin(-Math.PI * (8 * i + 1) / (8 * N)); } for (let i = 0; i < 2 * N; i++) w[i] = Math.sin(Math.PI * (i + .5) / (2 * N)); return { H, r, c, s, tc, ts, w, a: new Float64Array(H), b: new Float64Array(H), u: new Float64Array(N) }; })(); }
  // cosine transform of the fourth kind, its own way back. x: N numbers, changed in place
  dct4(x, N) {
    const { H, r, c, s, tc, ts, a, b } = this.plan(N), k = Math.sqrt(2 / N); for (let i = 0; i < H; i++) { const p = x[2 * i], q = x[N - 1 - 2 * i], j = r[i]; a[j] = p * tc[i] - q * ts[i]; b[j] = p * ts[i] + q * tc[i]; }
    for (let n = 2; n <= H; n *= 2) { const h = n >> 1, d = H / n; for (let i = 0; i < H; i += n) for (let j = 0, t = 0; j < h; j++, t += d) { const p = i + j, q = p + h, X = a[q] * c[t] - b[q] * s[t], Y = a[q] * s[t] + b[q] * c[t]; a[q] = a[p] - X; b[q] = b[p] - Y; a[p] += X; b[p] += Y; } }
    for (let i = 0; i < H; i++) { const X = a[i] * tc[i] - b[i] * ts[i], Y = a[i] * ts[i] + b[i] * tc[i]; x[2 * i] = X * k; x[N - 1 - 2 * i] = -Y * k; }
  }
  blocks(n, N) { return Math.ceil(n / N) + 1; }
  // rows of N numbers back to n samples, block t covers samples (t - 1) N to (t + 1) N
  back(rows, n, N) {
    const { w, u } = this.plan(N), T = this.blocks(n, N), h = N / 2, o = new Float64Array((T + 1) * N); for (let t = 0; t < T; t++) { for (let i = 0; i < N; i++) u[i] = rows[t * N + i]; this.dct4(u, N); const z = t * N; for (let i = 0; i < h; i++) { o[z + i] += u[h + i] * w[i]; o[z + h + i] -= u[N - 1 - i] * w[h + i]; o[z + N + i] -= u[h - 1 - i] * w[N + i]; o[z + N + h + i] -= u[i] * w[N + h + i]; } } return o.subarray(N, N + n);
  }
  // T rows of F whole numbers. tab: 32 lists of 64 shares (sum 4096), one for each kind of neighbourhood
  numbers(buf, at, T, F, tab) {
    const v = new DataView(buf, at), n = v.getUint32(0, true), codes = new Uint16Array(buf, at + 8, n), raw = new Uint8Array(buf, at + 8 + 2 * n, v.getUint32(4, true)), o = new Int32Array(T * F), size = new Uint16Array(F + 3), map = this.map, { sym, freq, cum } = tab; let x = (codes[0] << 16 | codes[1]) >>> 0, p = 2, bit = 0, z = 0;
    for (let t = 0; t < T; t++) { let a = 0, b = 0, left = 0; for (let f = 0; f < F; f++) {
      const up = size[f + 1], m = 2 * a + b + 2 * up + left + size[f + 2], c = map[m > 4095 ? 4095 : m]; left = up; const s = x & 4095, y = sym[c << 12 | s], e = c << 6 | y; x = freq[e] * (x >>> 12) + s - cum[e]; if (x < 65536) x = x * 65536 + codes[p++];
      let u = y; if (y > 23) { const k = (y - 24 >> 1) + 3; u = 1 << k + 1 | (y & 1) << k; for (let i = 0; i < k; i++, bit++) u |= (raw[bit >> 3] >> (bit & 7) & 1) << i; } const q = u & 1 ? -(u + 1 >> 1) : u >> 1; o[z++] = q; b = a; a = q < 0 ? -q : q; if (a > 999) a = 999; size[f + 1] = a; } } return o;
  }
  shares(list) { const sym = new Uint8Array(32 * 4096), freq = new Uint16Array(2048), cum = new Uint16Array(2048); for (let c = 0; c < 32; c++) { let s = 0; for (let y = 0; y < 64; y++) { const e = c << 6 | y, f = list[e]; freq[e] = f; cum[e] = s; sym.fill(y, (c << 12) + s, (c << 12) + s + f); s += f; } } return { sym, freq, cum }; }
  // buf: engine.bin. Gives { head, files }, what MotorCore wants
  open(buf) {
    const len = new DataView(buf).getUint32(0, true), M = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))), base = 4 + len + (-(4 + len) & 7), { head } = M, files = M.sizes.map(n => new ArrayBuffer(n)), tab = M.tables.map(at => this.shares(new Uint16Array(buf, base + at, 2048)));
    for (const [name, how] of Object.entries(M.pack)) {
      const [f, at, n, t] = head.arrays[name], out = new (t === 'f8' ? Float64Array : t === 'f4' ? Float32Array : Int16Array)(files[f], at, n), src = base + how.at;
      if (how.k === 'raw') out.set(new out.constructor(buf, src, n));
      else if (how.k === 'line') { const d = this.numbers(buf, src, how.n, 1, tab[how.t]); let a = 0, b = 0; for (let i = 0; i < n; i++) { if (how.o === 2) { b += d[i]; a += b; } else a += d[i]; out[i] = a * how.q + how.z; } }
      else if (how.k === 'wave') { const { N, step } = how, T = this.blocks(n, N), q = this.numbers(buf, src, T, N, tab[how.t]), x = new Float64Array(T * N), k = this.spread(step, N); for (let t = 0, i = 0; t < T; t++) for (let j = 0; j < N; j++, i++) x[i] = q[i] * k[j]; const y = this.back(x, n, N); for (let i = 0; i < n; i++) { const r = Math.round(y[i]); out[i] = r > 32767 ? 32767 : r < -32767 ? -32767 : r; } }
      else { const { m, H, N, step } = how, rows = n / m, C = 2 * H, T = this.blocks(rows, N), q = this.numbers(buf, src, T * N, C, tab[how.t]), k = this.spread(step, H), u = new Float64Array(T * N), spec = new Float64Array(rows * C);          // rings: C columns, each a slow line over the rows
        for (let c = 0; c < C; c++) { for (let i = 0; i < T * N; i++) u[i] = q[i * C + c] * k[c >> 1]; const y = this.back(u, rows, N); for (let r = 0; r < rows; r++) spec[r * C + c] = y[r]; }
        for (let r = 0; r < rows; r++) { const y = this.ring(spec.subarray(r * C, r * C + C), m); for (let i = 0; i < m; i++) { const v = Math.round(y[i]); out[r * m + i] = v > 32767 ? 32767 : v < -32767 ? -32767 : v; } } }
    }
    return { head, files };
  }
  // step sizes of a few bands to one for every line
  spread(step, N) { const o = new Float64Array(N), e = this.edges(N, step.length); for (let b = 0; b < step.length; b++) o.fill(step[b], e[b], e[b + 1]); return o; }
  edges(N, n) { const e = [0]; for (let b = 1; b < n; b++) e.push(Math.max(e[b - 1] + 1, Math.round(N * (b / n) ** 2.2))); e.push(N); return e; }
  // harmonics (real, imaginary, ...) to one ring of m points
  ring(s, m) { const M = this.memo['r' + m] ||= (() => { const r = new Uint16Array(m), c = new Float64Array(m), d = new Float64Array(m); let bits = 0; while (1 << bits < m) bits++; for (let i = 0; i < m; i++) { let q = 0; for (let b = 0; b < bits; b++) if (i >> b & 1) q |= 1 << bits - 1 - b; r[i] = q; c[i] = Math.cos(2 * Math.PI * i / m); d[i] = Math.sin(2 * Math.PI * i / m); } return { r, c, d, a: new Float64Array(m), b: new Float64Array(m) }; })(), { r, c, d, a, b } = M; a.fill(0); b.fill(0);
    for (let h = 0; 2 * h < s.length; h++) { const k = h ? 2 : 1; a[r[h]] = s[2 * h] * k; b[r[h]] = s[2 * h + 1] * k; } for (let n = 2; n <= m; n *= 2) { const h = n >> 1, w = m / n; for (let i = 0; i < m; i += n) for (let j = 0, t = 0; j < h; j++, t += w) { const p = i + j, q = p + h, X = a[q] * c[t] - b[q] * d[t], Y = a[q] * d[t] + b[q] * c[t]; a[q] = a[p] - X; b[q] = b[p] - Y; a[p] += X; b[p] += Y; } } return a; }
}
// The text of a class for a worker or the sound thread. The build for playing (tools/play.mjs, minified with kept names) writes a small helper into every class, "static { N(this, 'Name') }", that does not exist there: without this line the engine and with it the whole sound failed on the link
export const asText = (name, C) => { const t = C.toString(), h = /static\s*\{\s*([\w$]+)\(this/.exec(t)?.[1]; return `${h ? `const ${h} = f => f;\n` : ''}const ${name} = ${t};\n`; };
