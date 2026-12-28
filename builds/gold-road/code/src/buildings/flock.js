// Copies of the kit's pieces whose detail follows the camera. Every copy has its own small shift of the switching distance, so a wall never changes all at once.
//   const F = new Flock(pack, list, mats, { eyes }); group.add(F.group); F.update(camera.position)
import * as THREE from 'three/webgpu'; import { geometryOf } from '../concrete/pack.js'; import { greens } from './greens.js'; import { Cull } from './cull.js'; import { late } from '../shared/batch.js';
export const LEVELS = [38, 100, 230, 520, 1e9];                                       // up to how many metres level 0, 1, 2, 3, 4 is drawn
export const LIVE = .6;                                                               // while playing the simpler levels begin at this share of the distances above
const REACH2 = LEVELS.map(d => d * d), cut = new WeakMap();
export function pieceAt(p, level) {                                                     // plain geometry of one level of a piece, all levels share the points
  let e = cut.get(p); if (!e) cut.set(p, e = { base: geometryOf(p, true), by: [] }); const k = Math.min(level, p.lods.length - 1); if (e.by[k]) return e.by[k];
  const [from, n] = p.lods[k], out = []; for (let t = from; t < from + n; t++) { const a = p.indexArray[t * 3], b = p.indexArray[t * 3 + 1], c = p.indexArray[t * 3 + 2]; if (a !== b && b !== c && a !== c) out.push(a, b, c); } return e.by[k] = out;
}
export function geometryFor(p, level) { const index = pieceAt(p, level), base = cut.get(p).base, g = new THREE.BufferGeometry(); for (const a in base.attributes) g.setAttribute(a, base.attributes[a]); g.setIndex(index); g.boundingSphere = base.boundingSphere; g.boundingBox = base.boundingBox; return g; }
// Which levels a piece has at all: glass is the same everywhere, the kit's fine ivy ends at 100 m, sprays have four forms (greens.js)
const rule = (piece, mat, own) => own ? [0, 1, 2, 2, 3] : mat === 'glass' || piece.startsWith('mark') ? [0, 0, 0, 0, 0] : mat === 'leaf' ? [0, 1, null, null, null] : [0, 1, 2, 3, 4];
const WALL = /^(bronze|estate|balcony|cage|crate|ribbon|bones|pods|gallery|street|strip|hang|g_hedge|g_fall|g_long|blade|flag|long)/, BACK = 90;      // walls that look away from the camera are left out beyond BACK metres. Nearer ones stay, their shadows are seen
// All pieces of one material and shadow class are ONE object with a list of draws (indirect, one entry per piece and level): 566 objects cost 13 ms a picture on the processor, these eight next to nothing.
//   class a: levels 0 and 1, seen by every camera. b: farther ones, casting only into the widest sun picture (skyline.js). c: glass and the coarsest, no shadow
const PARTS = [['position', 3], ['normal', 3], ['uv', 2], ['uv1', 2], ['sp', 4]], WIDE = PARTS.reduce((a, q) => a + q[1], 0);
function pool(bases) {                                                                  // the points of many pieces in one buffer. at: first point of each
  const at = new Map(); let n = 0; for (const b of bases) if (!at.has(b)) { at.set(b, n); n += b.attributes.position.count; } const D = new Float32Array(n * WIDE);
  for (const [b, from] of at) { let o = 0; for (const [name, size] of PARTS) { const a = b.attributes[name]; if (a) for (let i = 0; i < a.count; i++) for (let c = 0; c < size; c++) D[(from + i) * WIDE + o + c] = a.getComponent(i, c); o += size; } }
  const ib = new THREE.InterleavedBuffer(D, WIDE), attributes = {}; let o = 0; for (const [name, size] of PARTS) { attributes[name] = new THREE.InterleavedBufferAttribute(ib, size, o); o += size; } return { at, attributes };
}
export class Flock {
  constructor(pack, list, mats, { eyes, name = 'towers', cast = 3, ctx = null } = {}) {
    this.group = new THREE.Group(); this.group.name = name; this.flocks = []; this.herds = []; this.at = new THREE.Vector3(1e9, 0, 0); this.step = 2.5; this.triangles = 0; const G = greens(), some = eyes.filter((_, i) => i % Math.max(1, Math.floor(eyes.length / (ctx ? 45 : 90))) === 0), slots = [];
    for (const { piece, mat, at } of list) {
      const own = G[piece], p = pack.pieces[piece]; if (!own && !p || !mats[mat]) continue; const n = at.length / 20, R = own && ctx ? [0, 1, 2, 3, 4] : rule(piece, mat, own), M = new Float32Array(n * 16), A = new Float32Array(n * 4), P = new Float32Array(n * 4), N = WALL.test(piece) ? new Float32Array(n * 2) : null, box = own ? own.boundingBox.getCenter(new THREE.Vector3()) : new THREE.Vector3((p.box[0] + p.box[3]) / 2, (p.box[1] + p.box[4]) / 2, 0);
      for (let i = 0; i < n; i++) { const o = i * 20, m = i * 16; for (let c = 0; c < 4; c++) for (let r = 0; r < 3; r++) M[m + c * 4 + r] = at[o + r * 4 + c]; M[m + 15] = 1; for (let k = 0; k < 4; k++) A[i * 4 + k] = at[o + 12 + k]; for (let r = 0; r < 3; r++) P[i * 4 + r] = at[o + r * 4] * box.x + at[o + r * 4 + 1] * box.y + at[o + r * 4 + 2] * box.z + at[o + r * 4 + 3]; const h = 1 + ((i * .6180339 + at[o + 14]) % 1 - .5) * .24; P[i * 4 + 3] = 1 / (h * h); if (N) { const l = Math.hypot(at[o + 2], at[o + 10]) || 1; N[i * 2] = at[o + 2] / l; N[i * 2 + 1] = at[o + 10] / l; } }
      const keys = [...new Set(R.filter(k => k !== null))], f = { n, R, M, A, P, N, r: own ? own.boundingBox.getSize(new THREE.Vector3()).length() / 2 : Math.hypot(p.box[3] - p.box[0], p.box[4] - p.box[1], 2 * Math.max(Math.abs(p.box[2]), Math.abs(p.box[5]))) / 2, keys, still: keys.length === 1 && !R.includes(null) && !N, slots: [] }, need = {}; for (const k of keys) need[k] = f.still ? n : 0;
      if (!f.still) for (const e of some) for (const z of ctx ? [LIVE, LIVE * .4] : [1, LIVE]) {      /* .4: the water mirrors */ const c = this.count(f, e[0], e[1], e[2], z); for (const k of keys) need[k] = Math.max(need[k], c[k] || 0); }
      for (const k of keys) { const room = Math.min(n, Math.ceil(need[k] * (ctx ? 1.25 : 1.12)) + 6); if (!need[k]) continue; const base = own ? own.levels[k] : (pieceAt(p, k), cut.get(p).base), index = own ? base.index.array : pieceAt(p, k), kind = own ? 'spray' : mat, far = k > 1 || mat === 'glass', s = { f, k, room, base, index, kind, herd: kind + (!far ? ' a' : mat === 'glass' || k > (own ? 2 : cast) ? ' c' : ' b'), tri: index.length / 3, count: 0 }; f.slots[k] = s; slots.push(s); }
      this.flocks.push(f);
    }
    const pools = {}; for (const kind of new Set(slots.map(s => s.kind))) pools[kind] = pool(slots.filter(s => s.kind === kind).map(s => s.base));
    for (const id of [...new Set(slots.map(s => s.herd))].sort()) {
      const own = slots.filter(s => s.herd === id), [kind, c] = id.split(' '), g = new THREE.BufferGeometry(), args = new Uint32Array(own.length * 5), index = new Uint32Array(own.reduce((a, s) => a + s.index.length, 0)); let from = 0, seat = 0; for (const a in pools[kind].attributes) g.setAttribute(a, pools[kind].attributes[a]);
      own.forEach((s, i) => { index.set(s.index, from); s.i = i; s.seat = seat; args.set([s.index.length, 0, from, pools[kind].at.get(s.base), seat], i * 5); from += s.index.length; seat += s.room; }); seat = Math.max(seat, 1030);              // under 1000 copies three.js would take another way for the matrices
      g.setIndex(new THREE.BufferAttribute(index, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); g.boundingBox = new THREE.Box3(new THREE.Vector3(-1e5, -1e5, -1e5), new THREE.Vector3(1e5, 1e5, 1e5)); g.setIndirect(new THREE.IndirectStorageBufferAttribute(args, 5), []);
      const m = new THREE.InstancedMesh(g, mats[kind], seat), a = new THREE.InstancedBufferAttribute(new Float32Array(seat * 4), 4); g.setAttribute('iA', a);      /* never DynamicDrawUsage: three.js then uploads the whole array again in every pass */
      m.name = `${name} ${id}`; m.matrixAutoUpdate = false; m.frustumCulled = false; m.receiveShadow = true; m.castShadow = c !== 'c'; if (c !== 'a') m.layers.test = l => l.ring === undefined ? !l.sky && (m.layers.mask & l.mask) !== 0 : l.ring === 4 && kind !== 'glass';
      const herd = { m, own, args, seat, M: m.instanceMatrix, A: a, fresh: true }; for (const s of own) { s.herd = herd; if (s.f.still) { herd.M.array.set(s.f.M, s.seat * 16); a.array.set(s.f.A, s.seat * 4); s.count = s.f.n; args[s.i * 5 + 1] = s.count; } } this.herds.push(herd); this.group.add(m);
    }
    if (ctx) this.pool(ctx);
    this.update({ x: some[0][0], y: some[0][1], z: some[0][2] }, true);
  }
  // Playing: all herds share one buffer of matrices, one of iA and one list of draws, and cull.js fills them on the card. The first pictures (loading, depth under the water, light under water) still get the lists of the processor
  pool(ctx) {
    let seats = 0, n = 0; this.slots = []; for (const h of this.herds) for (const s of h.own) { s.n = n++; this.slots.push(s); } const args = new Uint32Array(n * 5), M = this.M = new THREE.StorageInstancedBufferAttribute(new Float32Array(this.herds.reduce((a, h) => a + h.seat, 0) * 16), 16), A = this.A = new THREE.StorageInstancedBufferAttribute(new Float32Array(M.count * 4), 4); this.args = new THREE.IndirectStorageBufferAttribute(args, 5);
    for (const h of this.herds) { const g = h.m.geometry, at = []; M.array.set(h.M.array, seats * 16); A.array.set(h.A.array, seats * 4); for (const s of h.own) { s.seat += seats; h.args[s.i * 5 + 4] = s.seat; args.set(h.args.subarray(s.i * 5, s.i * 5 + 5), s.n * 5); s.i = s.n; at.push(s.n * 20); } h.args = args; h.M = h.m.instanceMatrix = M; h.A = A; h.all = at; g.setAttribute('iA', A); g.setIndirect(this.args, at); if (/ b$/.test(h.m.name)) h.m.castShadow = false; /* the plain hulls do that */ h.m.count = M.count; seats += h.seat; }
    M.clone = () => M;                                       // no copy ever moves: the matrices of the picture before are these
    this.cull = new Cull(ctx, this, [30, 80, 170, 330]); this.ctx = ctx; this.pictures = 0;
  }
  owned() { this.M.array = this.A.array = new Float32Array(0); for (const h of this.herds) { const g = h.m.geometry, L = h.m.layers, was = L.test; g.indirectOffset = h.all; h.m.visible = true; h.m.still = []; L.test = l => g.indirectOffset.length > 0 && was.call(L, l); if (/ c$/.test(h.m.name)) late(h.m); /* nothing of it in view: not asked at all */ } for (const f of this.flocks) f.M = f.A = f.P = f.N = null; }
  level(d2) { let k = 0; while (d2 >= LEVELS[k] * LEVELS[k]) k++; return k; }
  count(f, x, y, z, near = 1) { const { P, N, R, n } = f, c = {}, q = 1 / (near * near); for (let i = 0; i < n; i++) { const o = i * 4, a = P[o] - x, b = P[o + 1] - y, e = P[o + 2] - z, d = a * a + b * b + e * e, k = R[this.level(d * P[o + 3] * q)]; if (k !== null && !(N && d > BACK * BACK && a * N[i * 2] + e * N[i * 2 + 1] > 3)) c[k] = (c[k] || 0) + 1; } return c; }
  // A round begins when the camera has moved step metres. all: the whole round at once (film), else about 25,000 copies a picture, so nothing jerks while playing. near: every distance of LEVELS times this
  update(p, all = false, near = 1) {
    if (this.cull && (this.cull.on || this.ctx.live && ++this.pictures > 1) && this.cull.run(this.ctx.camera, near)) return true;
    if (near !== this.near) { this.near = near; this.next = undefined; }
    if (this.next === undefined || this.next >= this.flocks.length) { const way = this.next === undefined ? 1e9 : (p.x - this.at.x) ** 2 + (p.y - this.at.y) ** 2 + (p.z - this.at.z) ** 2; if (way < (all ? 1.44 : this.step * this.step)) return false; /* film: it used to sort and upload everything 64 times a picture, a third of its time */ all ||= way > 3600; /* first picture and every cut: everything at once, 9 to 17 ms */ this.at.set(p.x, p.y, p.z); this.next = 0; }
    let work = 0; while (this.next < this.flocks.length && (all || work < 25000)) { const f = this.flocks[this.next++]; if (!f.still) work += f.n; this.sort(f, this.at.x, this.at.y, this.at.z); }
    for (const h of this.herds) if (h.fresh) { h.fresh = false; const at = []; for (const s of h.own) if (s.count) at.push(s.i * 20); h.m.geometry.indirectOffset = at; h.m.geometry.indirect.needsUpdate = true; h.m.visible = at.length > 0; h.M.needsUpdate = true; h.A.needsUpdate = true; }
    if (this.next >= this.flocks.length) this.triangles = Math.round(this.flocks.reduce((a, f) => a + f.tri, 0)); return true;
  }
  sort(f, x, y, z) {
    const { M, A, P, N, R, n, slots, keys } = f, L = REACH2, zoom = 1 / (this.near * this.near); if (f.still) { f.tri = slots[keys[0]].tri * n; return; } const fill = [0, 0, 0, 0, 0], arr = [], iA = [], seat = [0, 0, 0, 0, 0], room = [0, 0, 0, 0, 0]; f.tri = 0; for (const k of keys) if (slots[k]) { const s = slots[k]; arr[k] = s.herd.M.array; iA[k] = s.herd.A.array; room[k] = s.room; seat[k] = s.seat; }
    for (let i = 0; i < n; i++) { const o = i * 4, a = P[o] - x, b = P[o + 1] - y, c = P[o + 2] - z, e = a * a + b * b + c * c, d = e * P[o + 3] * zoom; if (N !== null && e > BACK * BACK && a * N[i * 2] + c * N[i * 2 + 1] > 3) continue; let q = 0; while (d >= L[q]) q++; let k = R[q]; if (k === null) continue; while (k < 5 && fill[k] >= room[k]) k++; if (k > 4) continue; const s = i * 16, w = seat[k] + fill[k]++, t = w * 16, T = arr[k]; for (let j = 0; j < 16; j++) T[t + j] = M[s + j]; const v = iA[k]; v[w * 4] = A[o]; v[w * 4 + 1] = A[o + 1]; v[w * 4 + 2] = A[o + 2]; v[w * 4 + 3] = A[o + 3]; }
    for (const k of keys) { const s = slots[k]; if (!s) continue; const h = s.herd; s.count = fill[k]; h.args[s.i * 5 + 1] = fill[k]; h.fresh = true; if (fill[k]) { h.M.addUpdateRange(s.seat * 16, fill[k] * 16); h.A.addUpdateRange(s.seat * 4, fill[k] * 4); f.tri += fill[k] * s.tri; } }
  }
  info() { const by = {}; let bytes = 0, draws = 0; for (const h of this.herds) { bytes += h.seat * 80; for (const s of h.own) if (s.count) { draws++; by[s.k] = +((by[s.k] || 0) + s.count * s.tri / 1e6).toFixed(3); } } return { copies: this.flocks.reduce((a, f) => a + f.n, 0), meshes: this.herds.length, draws, triangles: this.triangles, bytes, by }; }
  dispose() { for (const m of this.group.children) { m.geometry.dispose(); m.dispose(); } }
}
