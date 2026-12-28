// What makes the lap look lived in and left behind: weeds at the kerbs, ivy over the parapets, cables with washing and banners, rubble. Pieces come from the kit of the towers (src/buildings), so they cost no new pictures and no new shaders.
//   const D = dressing(api, edges)      D.list for a Flock

import { Places } from '../buildings/place.js'; import { rng, noise, inside } from '../map/geo.js';
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
// where cables cross the road: from, to (loop metres), how far apart, height
const LINES = [[1238, 1330, 23, 6.2], [1562, 1690, 25, 7], [2080, 2200, 30, 7.4], [2212, 2380, 27, 7.2], [2420, 2650, 29, 7.2], [2672, 2700, 14, 7], [2880, 3110, 19, 7.2], [3130, 3230, 24, 7]];
export function dressing(api, E) {
  const L = api.loop, P = new Places(), flowers = (r, side, s) => { const p = api.plant(r, side, s); return p && p.kind !== 'ivy'; }, edgeKind = new Map(); for (const e of E) { const k = e.road.id + e.side; if (!edgeKind.has(k)) edgeKind.set(k, []); edgeKind.get(k).push(e); }
  const kindAt = (o, side) => edgeKind.get(o.road.id + side)?.find(e => o.rs >= e.from && o.rs <= e.to)?.kind || 'rail', high = new Set(['pink', 'ring', 'helix', 'colonnade']), dice = rng('dress');
  const at = (o, a, h = 0) => [0, 1, 2].map(k => o.p[k] + o.r[k] * a + o.u[k] * h), flat = v => { const l = Math.hypot(v[0], v[2]) || 1; return [v[0] / l, v[2] / l]; };
  for (let s = 0; s < L.length; s += 1.1) {
    const o = L.at(s), id = o.road.id, [tx, tz] = flat(o.t), wet = id === 'jade'; for (const side of ['left', 'right']) {
      const g = side === 'left' ? -1 : 1, k = kindAt(o, side), w = o.w / 2, X = [tx * -g, tz * -g], r = dice(), q = dice(), n = noise(s * .11 + (g > 0 ? 40 : 0), 5.1); if (k === 'foot') continue; const pink = flowers(o.road, side, o.rs);
      // weeds where dust gathers: in groups, small in the middle of nowhere, big at the barriers
      if (!wet && r < (n > .52 ? .8 : .13) * (pink ? .35 : 1)) for (let i = 0, N = k === 'barrier' ? 4 : pink ? 1 : 2; i < N; i++) { const u = (q * 7 + i * .618) % 1, z = .28 + u * u * .42, c = L.at(s + (i + u) * 1.1 / N); P.put(u > .35 ? 'tuftM' : 'tuftS', 'leaf', Math.cos(u * 40), Math.sin(u * 40), z, z * (1 + u * .5), z, ...at(c, g * (w - .02 - r * .16), -.02), s, 0, u, 0); }
      if (pink || k !== 'rail') continue; const h = high.has(id) ? .9 : .32;
      // ivy over the parapet, on the road side and hanging outside
      if (!wet && Math.abs(s % 3.3) < 1.1) { const m = noise(s * .045 + (g > 0 ? 90 : 0), 9.3); if (m > .5 && r < .85) for (let i = 0; i < 2; i++) P.put('strip', 'leaf', ...X, .56, .55 + ((q + i * .5) % 1) * .4, .6, ...at(L.at(s + i * 1.65), g * (w + .06), h + .04 + q * .1), s, 0, (q + i * .5) % 1, 0); if (r < .16 + (m > .5 ? .5 : 0) && o.p[1] > 5) P.put('hangL', 'leaf', -X[0], -X[1], .62, .45 + r * .5, .62, ...at(o, g * (w + .46), h - .35), s, 0, r, 0); }
      if (!wet && r > .985) P.put('rubble' + Math.floor(q * 3), 'house', Math.cos(q * 9), Math.sin(q * 9), .3 + q * .35, .3 + q * .3, .3 + q * .35, ...at(o, g * (w - .55), -.05), s, 0, q, 6 * 32);
    }
  }
  // the upper plaza went wild: low broad trees with bushes at their feet, seen from the pink road
  for (const [x, y, z, a, k] of api.map.bushes || []) { const c = Math.cos(a), n = Math.sin(a), i = Math.abs(Math.round(x * 7 + z)) % 3; P.put('g_tree' + i, 'leaf', c, n, k * 1.75, k * 1.3, k * 1.75, x, y - .1, z, x, z, (a * .159) % 1, 0); P.put('g_tree' + (i + 1) % 3, 'leaf', -n, c, k * 1.5, k * 1.05, k * 1.5, x + c * 2.6, y - .1, z + n * 2.6, z, x, (a * .31) % 1, 0); P.put('g_bush' + i % 2, 'leaf', n, c, 1.6, 1.3, 1.6, x - n * 3.4, y - .1, z + c * 3.4, x, z, (a * .47) % 1, 0); }
  // the black colonnade: ivy from the edges of the ceiling, thick round the three sun windows, strips down the parapet
  const plaza = api.map.decks.find(d => d.id === 'plaza'); if (plaza) { const roof = plaza.y - plaza.thickness - .05, open = (x, z) => plaza.holes.some(h => inside(h, x, z)), under = (x, z) => inside(plaza.outline, x, z) && !open(x, z);
    for (let s = 1236; s < 1546; s += 1.5) for (const g of [-1, 1]) { const o = L.at(s), n = noise(s * .09 + (g > 0 ? 60 : 0), 3.7), q = dice(), a = g * (o.w / 2 + .3 + dice() * 1.6), p = at(o, a, 0); if (n < .5 || q < .25 || !under(p[0], p[2])) continue; const k = .9 + q * .7; P.put(q > .6 ? 'hangL' : 'hangM', 'leaf', Math.cos(q * 40), Math.sin(q * 40), k, .8 + n * q * 1.5, k, p[0], roof, p[2], s, 0, q, 0); }
    for (const h of plaza.holes) { const m = h.reduce((c, p) => [c[0] + p[0] / h.length, c[1] + p[1] / h.length], [0, 0]); h.forEach((p, i) => { const e = h[(i + 1) % h.length], l = Math.hypot(e[0] - p[0], e[1] - p[1]), N = Math.max(1, Math.round(l / 1.1)); for (let j = 0; j < N; j++) { const q = dice(), n = noise(i * .31 + m[0], j * .2 + 8); if (q < .35 || n < .42 || p[1] < m[1] + 1) continue; /* not on the side where the sun comes through */ const u = (j + dice()) / N, x = p[0] + (e[0] - p[0]) * u, z = p[1] + (e[1] - p[1]) * u, d = Math.hypot(m[0] - x, m[1] - z) || 1, X = (m[0] - x) / d, Z = (m[1] - z) / d; P.put(q > .7 ? 'hangL' : q > .5 ? 'hangM' : 'hangS', 'leaf', Z, -X, 1.1, .8 + q * n * 1.6, 1.1, x + X * .1, plaza.y - .1, z + Z * .1, i, j, q, 0); } }); } }
  // cables from side to side, sagging, with washing and old banners
  for (const [a, b, every, h] of LINES) for (let s = a, i = 0; s < b; s += every * (.75 + dice() * .5), i++) {
    const o = L.at(s), e = L.at(s + 3 - dice() * 6), A = at(o, -(o.w / 2 + 1.6), h + dice()), B = at(e, e.w / 2 + 1.6, h + dice()), sag = .5 + dice() * .5, K = 7, pt = t => { const p = [0, 1, 2].map(k => A[k] + (B[k] - A[k]) * t); p[1] -= sag * 4 * t * (1 - t); return p; };
    for (let k = 0; k < K; k++) { const u = pt(k / K), v = pt((k + 1) / K), d = add(v, u, -1), l = Math.hypot(...d), X = [-d[2] / l, 0, d[0] / l], Z = [X[1] * d[2] / l - X[2] * d[1] / l, X[2] * d[0] / l - X[0] * d[2] / l, X[0] * d[1] / l - X[1] * d[0] / l]; P.putM('cable', 'house', X, d, Z, u, 0, 0, .5, 0); }
    const [dx, dz] = flat(add(B, A, -1)); for (let t = .14 + dice() * .1; t < .84; t += .15 + dice() * .13) { const p = pt(t), q = dice(), k = .32 + q * .3; if (q < .18) { P.put('hangS', 'leaf', dx, dz, .9, 1, .9, p[0], p[1], p[2], s, 0, q, 0); continue; } P.put('flag', 'house', dz, -dx, 1, k, .5 + q * .28, p[0], p[1] - 2.3 * k, p[2], s + t * 9, p[1], (q * 7) % 1, (i % 9) * 32 + Math.floor(q * 15.9)); }
    for (const q of [A, B]) { P.put('cable', 'house', 1, 0, 2.6, h + 3, 2.6, q[0], q[1] - h - 2.8, q[2], 0, 0, .5, 0); }
  }
  return { list: P.list(), count: P.n, solids: [] };
}
