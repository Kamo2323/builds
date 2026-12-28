// Where the lap ends sideways: every road of the lap is closed on both sides, all along. Gives runs for the drawing (rails, barriers) and the faces that wheels and boots feel.
// kind: 'rail' the railing of the map stands there, 'barrier' a closed road leaves the lap there, 'foot' a way on foot goes through (1.4 m, too narrow for the car), 'free' the jade street, where water and walls round the hall are the limit
export const LEAN = .16;                                       // up to 1.2 m the faces lean over the road by so much a metre: a car that is pressed against them is pushed down, before it climbed up on its side
export const HIGH = 3.4;                                        // the faces reach this far above the road, so that nobody flies or climbs out
export function edges(api) {
  const own = new Set(api.loop.pieces.map(p => p.road)), out = [];
  for (const r of own) for (const side of ['left', 'right']) {
    const sgn = side === 'left' ? -1 : 1, runs = []; let cur = null;
    const feet = []; for (const w of api.map.ways) if (!/swim|slide|jump|gap|ledge/.test(w.kind)) for (const s of [0, w.length]) { const p = w.line.at(s).p; for (const h of api.near.find(p[0], p[2], 9)) if (h.line === r.line && Math.abs(h.y - p[1]) < 1.2 && Math.sign(h.a) === sgn && Math.abs(Math.abs(h.a) - h.w / 2) < 1.6) feet.push({ s: h.s, id: w.id }); }
    for (let s = 0; s <= r.length + .01; s += .5) {
      const q = Math.min(r.length, s), o = r.line.at(q), a = sgn * (o.w / 2 + .6), x = o.p[0] + o.r[0] * a, y = o.p[1] + o.r[1] * a, z = o.p[2] + o.r[2] * a, hits = api.on(x, z, y, .9, .25, r.line).map(h => api.roads[h.i]), f = feet.find(f => Math.abs(f.s - q) < .7);
      const kind = f ? 'foot' : hits.some(h => !own.has(h)) ? 'barrier' : api.railing(r, side, q) === 'none' ? r.ground ? 'free' : 'rail' : 'rail';
      if (!cur || cur.kind !== kind) { cur = { road: r, side, sgn, kind, from: cur ? cur.to : 0, to: q, way: f?.id, other: hits[0]?.id }; runs.push(cur); } cur.to = q;
    }
    out.push(...runs.filter(k => k.to > k.from));
  }
  return out;
}
// One face for each metre or two, looking at the road
export function edgeFaces(list, { high = HIGH, low = -.6 } = {}) {
  const by = new Map(); for (const e of list) { if (e.kind === 'foot' || e.kind === 'free') continue; const n = Math.max(1, Math.round((e.to - e.from) / 1.5)); let last = null; for (let i = 0; i <= n; i++) { const s = e.from + (e.to - e.from) * i / n, o = e.road.line.at(s), q = e.sgn * (o.w / 2 + .02), p = (h, a = q - e.sgn * LEAN * Math.min(1.2, Math.max(0, h))) => [o.p[0] + o.r[0] * a, o.p[1] + o.r[1] * a + h, o.p[2] + o.r[2] * a], now = [p(low), p(0), p(1.2), p(high)]; if (last) { const k = Math.floor(o.p[0] / 192) + ',' + Math.floor(o.p[2] / 192); let l = by.get(k); if (!l) by.set(k, l = []); for (let k = 0; k < 3; k++) { const a0 = last[k], a1 = last[k + 1], b0 = now[k], b1 = now[k + 1]; e.sgn > 0 ? l.push(...a0, ...a1, ...b1, ...a0, ...b1, ...b0) : l.push(...a0, ...b1, ...a1, ...a0, ...b0, ...b1); } } last = now; } }
  return [...by.values()].map(l => ({ positions: new Float32Array(l), index: null, surface: 'concrete', thin: true }));
}

// The jade street lies 60 cm above the floor of its hall and has no railing, so its sides slope down under the water: the car can leave the road and come back
export function shoulders(list, { wide = 4.8, down = .62 } = {}) {
  const P = []; for (const e of list) { if (e.kind !== 'free') continue; const n = Math.max(1, Math.round((e.to - e.from) / 3)); let last = null; for (let i = 0; i <= n; i++) { const o = e.road.line.at(e.from + (e.to - e.from) * i / n), t = Math.min(1, i / 2, (n - i) / 2), p = (a, y) => [o.p[0] + o.r[0] * a * e.sgn, y, o.p[2] + o.r[2] * a * e.sgn], w = o.w / 2, now = [p(w - .55, o.p[1] + o.r[1] * w * e.sgn - .03), p(w + .05 + wide * t, -down)]; if (last) { const [a, b] = last, [c, d] = now; e.sgn > 0 ? P.push(...a, ...b, ...c, ...c, ...b, ...d) : P.push(...a, ...c, ...b, ...c, ...d, ...b); } last = now; } }
  return new Float32Array(P);
}

// The end of the slope: a drowned kerb with posts, KERB metres beside the street. The car stops there, she steps over it or walks between the posts. solid: what it feels like, drawn: the same shape for the eye
export const KERB = 4.9, POST = 1.75;
export function kerbs(list, clear = () => true) {
  const S = [], D = { P: [], N: [], U: [], sp: [], A: [] }, quad = (a, b, c, d, y0, y1, seed) => { const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1, m = n.map(x => x / l), flat = Math.abs(m[1]) > .7; for (const q of [a, b, c, a, c, d]) { S.push(...q); D.P.push(...q); D.N.push(...m); if (flat) { D.U.push(q[0], q[1]); D.sp.push(q[2], 9, 9, 0); } else { const h = Math.hypot(m[0], m[2]) || 1; D.U.push((q[0] * m[2] - q[2] * m[0]) / h, q[1]); D.sp.push((q[0] * m[0] + q[2] * m[2]) / h % 8, Math.max(0, y1 - q[1]), Math.max(0, q[1] - y0), 0); } D.A.push(0, 0, seed, 0); } };
  // a block from ring 0 (below) to ring 1: corners in order round it seen from above
  const block = (lo, hi, seed) => { const y0 = lo[0][1], y1 = hi[0][1]; for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad(lo[j], lo[i], hi[i], hi[j], y0, y1, seed); } quad(hi[3], hi[2], hi[1], hi[0], y0, y1, seed); };
  for (const e of list) { if (e.kind !== 'free') continue; const n = Math.max(1, Math.round((e.to - e.from) / POST)); for (let i = 0; i < n; i++) {
    const o = e.road.line.at(e.from + (e.to - e.from) * (i + .5) / n), q = e.road.line.at(e.from + (e.to - e.from) * (i + 1) / n), z = e.road.line.at(e.from + (e.to - e.from) * i / n), T = Math.min(1, (i + 1) / 2.2, (n - i) / 2.2), at = (l, a, y) => [l.p[0] + l.r[0] * a * e.sgn, y, l.p[2] + l.r[2] * a * e.sgn], a0 = o.w / 2 + .3 + KERB * T, seed = (i * .6180339) % 1, h = (seed * 7.3) % 1, order = c => e.sgn > 0 ? c : [c[1], c[0], c[3], c[2]]; if (!clear(o.p[0] + o.r[0] * a0 * e.sgn, o.p[2] + o.r[2] * a0 * e.sgn)) continue;
    const ring = (a, b, y, la = z, lb = q) => order([at(la, a, y), at(lb, a, y), at(lb, b, y), at(la, b, y)]); block(ring(a0, a0 + .42, -.75), ring(a0 + .04, a0 + .38, .12 - h * .05), seed);
    const near = e.road.line.at(Math.max(e.from, e.from + (e.to - e.from) * (i + .5) / n - .13)), next = e.road.line.at(Math.min(e.to, e.from + (e.to - e.from) * (i + .5) / n + .13)), tip = h * .10; if (h > .1) { block(ring(a0 + .08, a0 + .34, .05, near, next), ring(a0 + .09 + tip, a0 + .33 + tip, 1.02 - h * .1, near, next), seed); } } }
  const F = a => new Float32Array(a); return { solid: F(S), drawn: { mat: 'concrete', zone: 'wet', name: 'world kerb', position: F(D.P), normal: F(D.N), uv: F(D.U), sp: F(D.sp), iA: F(D.A) } };
}

// What only the car feels beside the jade street: a face just inside the drowned kerb that swings in front of the pillars of the hall, so it neither climbs the posts nor wedges itself behind them and S always brings it back. piers: S.report.piers
export function lanes(list, piers, { gap = .75, before = .3, swing = .2, step = .5 } = {}) {
  const P = [], feet = piers.filter(p => p.foot < 0 && p.top > 1); for (const e of list) { if (e.kind !== 'free') continue;
    const n = Math.max(2, Math.round((e.to - e.from) / step)), at = i => e.road.line.at(e.from + (e.to - e.from) * i / n), far = [], low = [], d = (e.to - e.from) / n;
    for (let i = 0; i <= n; i++) { const o = at(i), T = Math.min(1, (i * d) / 4, ((n - i) * d) / 4), w = o.w / 2 + .02; low.push(.6 * T); let a = w + (KERB + .28 - gap) * T; for (const p of feet) { const x = p.x - o.p[0], z = p.z - o.p[2]; if (Math.abs(x * o.t[0] + z * o.t[2]) < p.half * 1.45 + .4) { const q = (x * o.r[0] + z * o.r[2]) * e.sgn; if (q > 0) a = Math.min(a, Math.max(w, q - p.half * 1.25 - before)); } } far.push(a); }
    for (let i = 1; i <= n; i++) far[i] = Math.min(far[i], far[i - 1] + swing * d); for (let i = n - 1; i >= 0; i--) far[i] = Math.min(far[i], far[i + 1] + swing * d);
    let last = null; for (let i = 0; i <= n; i += 2) { const j = Math.min(n, i), o = at(j), p = (h, a = far[j] - LEAN * Math.min(1.2, Math.max(0, h + low[j]))) => [o.p[0] + o.r[0] * a * e.sgn, o.p[1] + h, o.p[2] + o.r[2] * a * e.sgn], now = [p(-1), p(-low[j]), p(1.2 - low[j]), p(HIGH)]; if (last) for (let k = 0; k < 3; k++) { const a0 = last[k], a1 = last[k + 1], b0 = now[k], b1 = now[k + 1]; e.sgn > 0 ? P.push(...a0, ...a1, ...b1, ...a0, ...b1, ...b0) : P.push(...a0, ...b1, ...a1, ...a0, ...b0, ...b1); } last = now; } }
  return new Float32Array(P);
}
