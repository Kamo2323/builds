// What the car's paint mirrors while playing: the lap as a few plain slabs (road, rails, flowers). Film mirrors the real scene.
const ROAD = [.12, .12, .12], PALE = [.30, .29, .265], FOOT = [.105, .105, .072], PINK = [.62, .035, .20], GREEN = [.03, .05, .015], STEEL = [.07, .055, .045];
export function mirrorShapes(api, KIND) {
  // Every slab is drawn from one side only, so the corners must run round the side the road sees. want: a way that points there. Until 25 December all slabs right of the road looked away from it, and the right flank, the one the camera sees, mirrored no wall and no flower
  const P = [], C = [], K = [], quad = (a, b, c, d, lo, hi, k, want) => { const u = b.map((v, i) => v - a[i]), v = c.map((x, i) => x - a[i]); if ((u[1] * v[2] - u[2] * v[1]) * want[0] + (u[2] * v[0] - u[0] * v[2]) * want[1] + (u[0] * v[1] - u[1] * v[0]) * want[2] >= 0) { P.push(...a, ...b, ...c, ...a, ...c, ...d); C.push(...lo, ...lo, ...hi, ...lo, ...hi, ...hi); } else { P.push(...a, ...c, ...b, ...a, ...d, ...c); C.push(...lo, ...hi, ...lo, ...lo, ...hi, ...hi); } K.push(k, k); };
  const L = api.loop, at = (o, a, h) => [o.p[0] + o.r[0] * a, o.p[1] + o.r[1] * a + h, o.p[2] + o.r[2] * a], petal = KIND?.petal ?? 3, leaf = KIND?.leaf ?? 4, chance = (s, k) => { const v = Math.sin(s * k) * 43758.5453; return v - Math.floor(v); };
  for (let s = 0; s < L.length; s += 3) {
    const o = L.at(s), e = L.at(Math.min(L.length - .01, s + 3)), w = o.w / 2, v = e.w / 2, up = [0, 1, 0]; let want = up; const strip = (a0, h0, a1, h1, b0, g0, b1, g1, c, k, top = c) => quad(at(o, a0, h0), at(e, b0, g0), at(e, b1, g1), at(o, a1, h1), c, top, k, want); strip(w, 0, -w, 0, v, 0, -v, 0, ROAD, 1);
    for (const side of ['left', 'right']) { const q = side === 'left' ? -1 : 1, W = q * w, V = q * v; const rail = api.railing(o.road, side, o.rs); if (rail === 'none') continue; want = [-q * o.r[0], .5, -q * o.r[2]]; const h0 = { low: .45, rail: .18, kerb: .16 }[rail] ?? .82, band = (out, y0, y1, c, k) => strip(W + q * out, y0, W + q * out, y1, V + q * out, y0, V + q * out, y1, c, k);
      // a wall is dirty at its foot and no stretch of it as pale as the next one: as one even slab it stood as a grey patch in the rear flank (201 km/h beside the first wall)
      const old = .55 + .5 * chance(s, 1.93), tone = PALE.map(x => x * old), foot = FOOT.map(x => x * (.7 + .6 * chance(s, 4.41))), mid = Math.min(h0 * .8, .22 + .3 * chance(s, 6.7)); strip(W, 0, W, mid, V, 0, V, mid, foot, 0, tone); strip(W, mid, W, h0, V, mid, V, h0, tone, 0);
      /* a fence is one looks through: low kerb and two dark bars. As a pale wall (until 25 December) it stood as a white patch in the flank for half of the lap */ if (h0 < .82) for (const b of rail === 'kerb' ? [] : [.72, 1.08]) band(.15, b - .05, b + .05, STEEL, 0); else strip(W, h0, W + q * .25, h0, V, h0, V + q * .25, h0, tone, 0);
      const p = api.plant(o.road, side, o.rs), n = chance(s, 12.9);
      if (p?.kind === 'wall') { const h = p.height - .7 + n * .9, g = n > .52; strip(W + q * .5, .9, W + q * .9, h, V + q * .5, .9, V + q * .9, h, g ? GREEN : PINK, g ? leaf : petal); /* one tongue in five hangs over the rail down to the road */ if (h0 > .8 && chance(s, 3.3) > .72) band(-.12, .2, 1.35, PINK, petal); }
      else if (p?.kind === 'ivy') { if (n > .22) strip(W + q * .1, .1, W + q * .2, .75, V + q * .1, .1, V + q * .2, .75, GREEN, leaf); }
      // the low band of flowers hangs on the road side of rail and wall, from the road to over the rail, thick and thin (LOW and cover in src/plants/wall.js). fuller() in src/paint/plainworld.js adds half a metre, the ragged edge takes it away again
      else if (p?.kind === 'rail') { const thick = chance(s - s % 9, 7.3); if (thick < .2) band(-.1, .55, .95 + n * .1, PINK, petal); else band(-.3, .08, .9 + n * .3, n > .68 ? GREEN : PINK, n > .68 ? leaf : petal); } }
  }
  return { positions: new Float32Array(P), colour: new Float32Array(C), kind: new Uint8Array(K) };
}
// Decks, ceilings, pillars and basin walls as plain concrete, only for the live cube (src/paint/plainworld.js): under a deck the paint must mirror the ceiling and the light between the pillars, not the sky. The road decks only with their sides and undersides, their tops are the strips above
const WHAT = /^(deck deck|deck pillar|road deck|road pillar|spiral pillar|wall wall|basin side \d)$/;
export function mirrorSolid(S) {
  const d = S.bags.concrete.done(), n = d.own.length, use = []; for (let i = 0; i < n; i++) { const t = S.tags[d.own[i]], k = t.kind + ' ' + (t.part || ''); if (!WHAT.test(k) || k === 'road deck' && d.normal[i * 9 + 1] > .3) continue; use.push(i); }
  const P = new Float32Array(use.length * 9), C = new Float32Array(use.length * 9).fill(.27); use.forEach((i, j) => P.set(d.position.subarray(i * 9, i * 9 + 9), j * 9)); return { positions: P, colour: C, kind: 0 };
}
