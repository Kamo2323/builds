// Reads a map file (docs/map-tools.md), fills in what was left out and gives quick answers: which ground, which road, which section.
import { Line, Near } from './line.js'; import { inside, area, ring } from './geo.js';
export const FORMAT = 'gold-road-map/1';
// What the agreed plan asks for (research/PLAN.md 3, world-size.md, driving.md). A map may write its own "targets", the small test map does.
export const TARGETS = {
  size: [1000, 650], sizeSlack: .06, loop: 3300, loopSlack: .05, roads: 8000, roadsSlack: .12, straight: [500, 600], bendRadius: 290, levels: 4,
  grip: 1.1, slope: .08, slopeSteep: .1, hop: .35, press: .6, bank: .14, bankChange: .012, width: [9, 11], widthRamp: 7, clear: 5, side: .15, joint: .25,
  sun: [.35, .8], deep: [.08, .45], sameLight: 12, changes: 3, newSight: 4, sightSeen: 1, idea: 100, view: 250 };
const PILLARS = { every: 30, size: [1.4, 1.8], cap: [1, 1.8], clear: .9, reach: 7 };
const STEEP = new Set(['spiral', 'ramp']);
const holesOf = (list, map) => (list || []).map(h => typeof h === 'string' ? (map.basins || []).concat(map.decks || [], map.land || []).find(b => b.id === h)?.outline : h).filter(Boolean);
const span = (v, len, make) => v == null ? [] : typeof v === 'string' ? (v === 'none' ? [] : [make({ from: 0, to: len, kind: v })]) : (Array.isArray(v) ? v : [v]).map(q => make({ from: 0, ...q, to: Math.min(q.to ?? len, len) }));

export function prepare(json) {
  if (json.format !== FORMAT) throw new Error(`format is "${json.format}", this reader knows "${FORMAT}"`);
  for (const [k, ok, want] of [['size', json.size?.min?.length === 2 && json.size?.max?.length === 2, '{ min: [x, z], max: [x, z] }'], ['sun', json.sun?.length === 3 && json.sun[1] > 0, '[x, y, z] with y above 0'], ['roads', Array.isArray(json.roads) && json.roads.length > 0, 'a list with one road or more']]) if (!ok) throw new Error(`${k}: the file needs ${want}`);
  const m = structuredClone(json); for (const k of ['land', 'roads', 'ramps', 'decks', 'trees', 'rows', 'woods', 'basins', 'gates', 'towers', 'ways', 'places', 'sights', 'views', 'walls']) m[k] ||= [];
  for (const [k, list] of Object.entries(m)) if (Array.isArray(list)) { const seen = new Set(); for (const o of list) if (o && typeof o === 'object' && !Array.isArray(o) && o.id != null) { if (seen.has(o.id)) throw new Error(`${k}: id "${o.id}" is used twice`); seen.add(o.id); } }
  const l = Math.hypot(...m.sun); m.sun = m.sun.map(v => v / l); m.targets = { ...TARGETS, ...m.targets }; m.pillars = { ...PILLARS, ...m.pillars };
  m.far = { ground: -4, city: [], ...m.far }; m.levels ||= [{ level: 0, y: 0 }]; m.levels.sort((a, b) => a.y - b.y);
  for (const o of [...m.land, ...m.decks]) o.holes = holesOf(o.holes, m);
  if (m.mall) { m.mall = { floors: 6, floorHeight: 4.5, entrances: [], ...m.mall }; m.mall.holes = holesOf(m.mall.holes, m); }
  if (m.parking) m.parking = { levels: 11, floorHeight: 2.8, radius: 17, core: 5, cars: 60, hanging: [], ...m.parking };
  for (const t of m.towers) { t.kind ||= 'glass'; t.floor ||= 3.6; t.green ??= .5; }
  for (const w of m.ways) { w.width ||= { ledge: .5, gap: .45, climb: .8, swim: 2 }[w.kind] || 1.6; w.line = new Line(w); w.length = w.line.length; }
  const R = m.roads.map((r, i) => {
    r.i = i; r.kind ||= 'street'; r.level ??= null; r.width ||= 10; r.surface ||= 'asphalt'; r.thickness ||= 1.2; r.speed ??= r.kind === 'main' ? 40 : 20; r.joints ??= 30; r.marks ||= r.level === 0 ? 'bars' : 'dashes'; r.ground ??= r.level === 0; r.steep = STEEP.has(r.kind);
    r.line = new Line(r); r.length = r.line.length; r.railing ||= {}; r.plants ||= {};
    for (const side of ['left', 'right']) { r.railing[side] = span(r.railing[side] ?? (r.ground ? 'none' : 'parapet'), r.length, q => ({ kind: 'parapet', ...q })); r.plants[side] = span(r.plants[side], r.length, q => ({ height: { wall: 5, rail: .9, ivy: 2.2 }[q.kind] || 1, ...q })); }
    r.speeds = typeof r.speed === 'number' ? [{ from: 0, to: r.length, speed: r.speed }] : r.speed; return r;
  });
  const byId = Object.fromEntries(R.map(r => [r.id, r])), near = new Near(R.map(r => r.line)), ways = Object.fromEntries(m.ways.map(w => [w.id, w]));
  const has = (list, s) => list.find(q => q.from <= q.to ? s >= q.from && s <= q.to : s >= q.from || s <= q.to);
  const api = {
    map: m, roads: R, road: byId, way: ways, near, levelY: n => m.levels.find(q => q.level === n)?.y,
    railing: (r, side, s) => has(r.railing[side], s)?.kind || 'none', plant: (r, side, s) => has(r.plants[side], s) || null, designSpeed: (r, s) => has(r.speeds, s)?.speed ?? r.speeds[r.speeds.length - 1].speed,
    // The solid ground below a spot, without any deck: basin floor, land or river bed.
    ground(x, z) { let b = null; for (const q of m.basins) if (inside(q.outline, x, z) && (!b || q.floor < b.y)) b = { y: q.floor, kind: 'basin', id: q.id, water: q.flooded, dry: q.dry }; if (b) return b;
      for (const q of m.land) if ((!b || q.y > b.y) && inside(q.outline, x, z) && !q.holes.some(h => inside(h, x, z))) b = { y: q.y, kind: 'land', id: q.id }; if (b) return b;
      if (m.river && inside(m.river.outline, x, z)) return { y: m.river.bed, kind: 'river', id: 'river', water: m.river.water }; return { y: m.far.ground, kind: 'far', id: 'far' }; },
    // Roads whose surface covers this spot at this height.
    on(x, z, y, up = .9, extra = .1, skip = null) { return near.find(x, z, 9).filter(h => Math.abs(h.a) < h.w / 2 + extra && Math.abs(h.y - y) < up && h.line !== skip); } };
  // A spot is [x, y, z] or { road, at, side, up }: metres along the road, metres to the right, metres above the surface. So views stay right when a road moves.
  api.spot = v => { if (Array.isArray(v)) return v; if (v.loop != null) { const o = api.loop.at(v.loop), a = v.side || 0, b = v.up || 0; return [0, 1, 2].map(k => o.p[k] + o.r[k] * a + o.u[k] * b); } const r = byId[v.road]; if (!r) throw new Error(`spot: no road "${v.road}"`); return r.line.point(v.at < 0 ? r.length + v.at : v.at, v.side || 0, v.up || 0); };
  for (const t of m.trees) treeSize(t, api);
  api.trees = [...m.trees, ...rows(m, api), ...woods(m, api)]; api.loop = makeLoop(m, byId); for (const v of m.views) { if (v.camera) v.camera = api.spot(v.camera); if (v.target) v.target = api.spot(v.target); } for (const k of ['places', 'sights']) for (const p of m[k]) p.at = api.spot(p.at); return api;
}
const TREE = { green: { height: 14, crown: 6, trunk: .4 }, ginkgo: { height: 20, crown: 4, trunk: .45 }, redwood: { height: 38, crown: 6.5, trunk: 1.3 }, bush: { height: 3, crown: 2, trunk: .1 } };
function treeSize(t, api) { const d = TREE[t.kind] || TREE.green; t.height ??= d.height; t.crown ??= d.crown; t.trunk ??= d.trunk; t.foot ??= api.ground(t.at[0], t.at[1]).y; t.lean ||= [0, 0]; return t; }
function rows(m, api) {
  const out = []; for (const q of m.rows) { const r = api.road[q.road]; if (!r) continue; const every = q.every || 35; let n = 0; for (let s = q.from ?? 0; s <= (q.to ?? r.length); s += every) for (const side of q.side === 'both' ? ['left', 'right'] : [q.side || 'left']) {
    n++; const j = Math.sin(n * 12.9898 + r.i * 7.1) * 43758.5453, f = j - Math.floor(j), sgn = side === 'left' ? -1 : 1, o = r.line.at(Math.min(r.length, s + (f - .5) * every * .4)), a = sgn * (o.w / 2 + (q.offset ?? 3)), x = o.p[0] + o.r[0] * a, z = o.p[2] + o.r[2] * a, foot = api.ground(x, z).y, reach = q.reach ?? 5, l = Math.hypot(o.r[0], o.r[2]); if (api.near.find(x, z, 9).some(h => (h.line !== r.line || Math.abs(h.y - o.p[1]) > 2) && Math.abs(h.a) < h.w / 2 + 1.2)) continue;   // its trunk would stand on another road
    out.push(treeSize({ id: `${q.id || q.road}-${n}`, kind: q.kind || 'green', at: [x, z], foot, height: o.p[1] - foot + (q.height ?? 10) * (.9 + f * .25), crown: (q.crown ?? 6) * (.85 + f * .35), lean: [-sgn * o.r[0] / l * reach, -sgn * o.r[2] / l * reach], over: o.p[1] + 5.4, row: true }, api)); } } return out;
}
function woods(m, api) {
  const out = []; for (const q of m.woods) { let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (const p of q.outline) { x0 = Math.min(x0, p[0]); z0 = Math.min(z0, p[1]); x1 = Math.max(x1, p[0]); z1 = Math.max(z1, p[1]); } const every = q.every || 14, [lo, hi] = q.height || [10, 18]; let n = 0;
    for (let x = x0; x < x1; x += every) for (let z = z0; z < z1; z += every) { n++; const j = Math.sin(n * 78.233 + x * .37 + z * .11) * 43758.5453, f = j - Math.floor(j), g = (f * 97) % 1, px = x + (f - .5) * every, pz = z + (g - .5) * every; if (!inside(q.outline, px, pz) || api.near.find(px, pz, 9).length) continue; out.push(treeSize({ id: `${q.id}-${n}`, kind: q.kind || 'green', at: [px, pz], height: lo + (hi - lo) * g, crown: (q.crown ?? every * .55) * (.8 + f * .4), wood: true }, api)); } } return out;
}
// The loop: road pieces one after the other. A piece with from > to is driven backwards. Gives the spot for a distance along the loop.
function makeLoop(m, byId) {
  if (!m.loop?.pieces?.length) return null; let len = 0; const P = m.loop.pieces.map(q => { const r = byId[q.road]; if (!r) throw new Error(`loop: no road "${q.road}"`); let from = q.from ?? (q.back ? r.length : 0), to = q.to ?? (q.back ? 0 : r.length); if (q.back && from < to && !q.wrap) [from, to] = [to, from]; const dir = q.back || to < from && !q.wrap ? -1 : 1, L = r.closed && q.wrap ? (((to - from) * dir % r.length + r.length) % r.length || r.length) : Math.abs(to - from), o = { road: r, from, to, dir, start: len, length: L }; len += L; return o; });
  const piece = d => { d = ((d % len) + len) % len; let q = P[P.length - 1]; for (const p of P) if (d < p.start + p.length) { q = p; break; } return [q, d - q.start]; };
  return { pieces: P, length: len, where(d) { const [q, e] = piece(d); return { road: q.road, s: q.road.line.wrap(q.from + q.dir * e), dir: q.dir, piece: q }; },
    at(d) { const w = this.where(d), o = w.road.line.at(w.s); if (w.dir < 0) { o.t = o.t.map(v => -v); o.r = o.r.map(v => -v); o.k = -o.k; o.slope = -o.slope; o.bank = -o.bank; } o.road = w.road; o.rs = w.s; o.d = d; return o; } };
}
export const discArea = (c, r) => ring(c[0], c[1], r, 32); export { area };
