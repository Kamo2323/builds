// The real place from the map file (src/world, docs/world.md): decks, roads, rails, ground, barriers, and everything the other parts ask for: g.map, g.path, g.start, g.span, g.solid, g.mirrors. Owner: the builder of the world. &testroad brings the old 200 m test road back.
import { prepare } from '../../map/format.js'; import { create as makeWorld } from '../../world/index.js'; import { KIND } from '../../paint/index.js'; import { before } from '../../frame/hooks.js'; import { shareSamplers } from '../../world/samplers.js'; import { rooms } from '../../light/rooms.js';
const ZERO = 530;                                             // g.path counts metres from here: loop metre 530, where the first free look stands. &s=100 starts 100 m later, &at=1700 at that loop metre
const START = { at: 502, right: .24, turn: -.032 };          // where the car stands at the start: his own picture of 25 December, 20:05, taken from his ride (metre of the loop, metres to the right, radians)
export default { name: 'world', order: 20, skip: g => g.q.has('testroad'),
  async create(g) {
    shareSamplers(g.ctx.renderer);
    const r = await fetch('/shared/map.json'); if (!r.ok) throw new Error('map.json is missing'); const map = prepare(await r.json()), W = await g.add(makeWorld, { api: map, light: g.part.light }), L = map.loop;      // files that break off on the way are asked for again under every fetch: src/game/net.js
    for (const [name, pieces] of W.solids) g.solid(name, pieces); g.map = map; g.map.name ||= 'final'; g.path = { at: s => L.at(s + ZERO), zero: ZERO, length: L.length, loop: true }; g.span = [-28, 186];
    let back = null; try { const b = JSON.parse(sessionStorage.getItem('gr-place')); if (!g.q.has('hold') && b && Date.now() - b[1] < 18e5) back = b[0]; } catch {}      // the last start ended with a fault: on from there (src/game/main.js place)
    const own = back === null && !g.q.has('at') && !g.q.has('s'), s = own ? START.at - ZERO : back !== null ? back - ZERO : g.q.has('at') ? +g.q.get('at') - ZERO : +g.q.get('s'), f = g.path.at(s), d = own ? START.right : 1.8; g.start = { at: [f.p[0] + f.r[0] * d, f.p[1] + f.r[1] * d, f.p[2] + f.r[2] * d], yaw: Math.atan2(f.t[0], f.t[2]) + (own ? START.turn : 0) };
    if (g.part.light?.points) roofed(g.part.light.points, map.map, g.ctx.film);
    before.push(() => { W.dress(g.part.buildings); W.crowns(g.part.plants); }); g.mirrors.push({ name: 'world', data: () => W.mirrors(KIND) }); return W;
  },
  ready(g) { const W = g.part.world, A = g.part.light?.air; W.ready();
    if (A) { A.far = .00036; windows(A, g.map.map); } if (g.part.light?.skyShade) g.part.light.skyShade.ground.value = g.ctx.film ? 2.6 : 1.9;      // the asphalt is a third darker now, so it sends less light up under the decks
    // petals behind the wheels only where flowers grow: metres of the loop with a wall or rail of flowers within 60 m
    const L = g.map.loop, n = Math.ceil(L.length / 10), has = new Uint8Array(n), U = g.part.plants?.petals?.u?.plume; for (let i = 0; i < n; i++) { const o = L.at(i * 10); for (const side of ['left', 'right']) { const p = g.map.plant(o.road, side, o.rs); if (p && p.kind !== 'ivy') has[i] = 1; } }
    if (U) { const full = U.value; let s = null, wait = 0, now = full; const P = []; for (let i = 0; i < n; i++) { const p = L.at(i * 10).p; P.push(p[0], p[1], p[2]); }
      W.petals = dt => { if ((wait -= dt) > 0) return; wait = .25; const t = g.vehicle.thing.position; let b = 1e12; for (let i = 0; i < n; i++) { const d = (P[i * 3] - t.x) ** 2 + ((P[i * 3 + 1] - t.y) * 3) ** 2 + (P[i * 3 + 2] - t.z) ** 2; if (d < b) { b = d; s = i; } } let near = 0; for (let k = -6; k <= 3; k++) near = Math.max(near, has[(s + k + n) % n] * (k < -1 ? 1 + (k + 1) / 6 : 1)); now += (near * full - now) * .4; U.value = now < 2 ? 0 : now; }; }
  },
  update(dt, g) { g.part.world.petals?.(dt); eyes?.(dt, g.ctx); },
};
// Hard beams of sun through the three windows over the black colonnade, seen in dust. at: where the sun lands on the road (map: y 8), radius of the window
function windows(A, m) { const L = [-.204, .6157, .7612], roof = m.decks.find(d => d.id === 'plaza')?.y ?? 16; for (const [i, [x, z, r]] of [[110, 74, 6.2], [175, 74.2, 5], [199, 75.3, 5], [249, 102, 5], [278, 130, 6]].entries()) { const up = (roof + 1.2 - 8) / L[1]; A.bundle([x + L[0] * up, 8 + L[1] * up, z + L[2] * up], r, up + .3, .32, i + 3); } A.mist([92, 8, 60], [300, 15, 150], .0035, 6);
  // the three broken pieces of the roof over the gallery (HALL_SUN in tools/map-final/make.mjs)
  for (const [i, [x, r]] of [[-97, 3], [-122.5, 3.4], [-149, 2.8]].entries()) { const up = (28 - 16.2) / L[1]; A.bundle([x + L[0] * up, 16.2 + L[1] * up, 43.8 + L[2] * up], r, up + .3, .3, i + 11); } A.mist([-160, 16, 34], [-88, 26, 59], .003, 4); }
// Playing: the fill light where the lap runs under a roof with open sides (src/light/rooms.js; the numbers are half of what they were before the open sky got twice its light): colonnade and jade hall under the plaza, the foot of the spiral, the gallery between the wings of the mall
function roofed(P, m, film) { const B = (id, y0, y1, d) => { const o = m.decks.find(q => q.id === id)?.outline; if (!o) return null; const x = o.map(p => p[0]), z = o.map(p => p[1]); return [Math.min(...x) + d[0], Math.max(...x) - d[0], y0, y1, Math.min(...z) + d[1], Math.max(...z) - d[1]]; }, c = m.spiral?.centre || [380, 145];
  const R = rooms([{ box: B('plaza', -3, 15.9, [14, 4]), soft: [8, .2, 5], floor: 1.14, roof: 1.5 }, { box: [c[0] - 43, c[0] + 43, -3, 7.3, c[1] - 43, c[1] + 43], soft: [6, .4, 6], floor: .72, roof: 1 }, { box: B('mall-roof', 7, 26.6, [0, -4]), soft: [7, .5, 1], floor: 1.19, roof: 1.56 }].filter(r => r.box)); if (!film) { P.room = R.node; P.rooms = R.list; }      // the film works out what stands before the sky by itself (skyshade.js)
  // in both settings the eye opens a little on the way in: stops of exposure added under the plaza's upper road and in the gallery, by where the camera is
  const at = [[R.list[0].box, 5.6, .42], [R.list.at(-1).box, 12, film ? .6 : .40]], ramp = (v, a, b) => Math.max(0, Math.min(1, (v - a) / 14, (b - v) / 14)); let base = null, now = 0;
  eyes = (dt, ctx) => { const L = ctx.view?.look, c = ctx.camera.matrixWorld.elements; if (!L) return; base ??= L.trim; let want = 0; for (const [b, y, more] of at) if (c[13] > y && c[13] < b[3]) want = Math.max(want, more * ramp(c[12], b[0] - 8, b[1] + 8) * (c[14] > b[4] - 4 && c[14] < b[5] + 4 ? 1 : 0)); now += (want - now) * Math.min(1, dt * 2.5); L.trim = base + now; }; }
let eyes = null;
