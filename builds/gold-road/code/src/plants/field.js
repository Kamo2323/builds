// All sprigs of the world in one buffer. The graphics card picks what is visible, how detailed, how many leaves, and bends it in the wind.
import * as THREE from 'three/webgpu';
import { Fn, If, Loop, uniform, uniformArray, storage, vec2, vec3, vec4, uvec4, float, uint, int, instanceIndex, floatBitsToUint, uintBitsToFloat, min, max, sqrt, sin, cos, clamp, mix, smoothstep, dot, cross, normalize, length, select, attribute, varying, positionPrevious, positionLocal, unpackSnorm4x8, unpackSnorm2x16, fract, texture, normalMap, uv, normalView, positionView, positionViewDirection, cameraViewMatrix, transformDirection, cameraPosition, pow, step, faceDirection, mrt } from 'three/tsl';
import { windAt, wind } from './wind.js'; import { lookFrom } from './bake.js'; import { LeafMaterial, BACK } from './leaf.js'; import { Choose, BLOCK } from './choose.js'; export { BLOCK };
// levels 0 to 3: simpler shapes. From 4 on level 3 with only that share of its leaves. The last three hold only what is so small that the other leaves were nothing but empty triangles before
export const LEVELS = 11, FAR = [2, 3, 4, 5, 6, 7, 8, 9, 10], SHARE = [1, 1, 1, 1, .62, .38, .23, .14, .08, .045, .02], ROW = 3, BEND = 4;
// px: length of one leaf on screen in pixels where a level ends (level 0 above PX[0], and so on). Below 6 pixels leaves thin out and the rest grows.
const LOD = { live: { px: [24, 11, 5.4], small: 4.8, cap: 2.4 }, film: { px: [20, 7, 3], small: 1.1, cap: 3.6 } };
const WALL = 4.5;
export const SPECIES = { boug: 0, tree: 1, ginkgo: 2, redwood: 3, ivy: 4, fall: 0 };
const LEAFSIZE = { boug: .050, tree: .080, ginkgo: .064, redwood: .085, ivy: .075, fall: .05 };
const THROUGH = [[.80, .70, 1.0], [.95, 1.45, .28], [.84, .66, .20], [.40, .28, .20], [.62, 1.05, .30]], ROUGH = [.62, .44, .56, .72, .40];
const quatMul = (a, b) => vec4(a.w.mul(b.xyz).add(b.w.mul(a.xyz)).add(cross(a.xyz, b.xyz)), a.w.mul(b.w).sub(dot(a.xyz, b.xyz)));
export const spin = (q, v) => { const t = cross(q.xyz, v).mul(2); return v.add(t.mul(q.w)).add(cross(q.xyz, t)); };
const small = r => { const h = r.mul(.5).toVar(); return normalize(vec4(h, float(1).sub(h.dot(h).mul(.5)))); };   // small turn, r = axis times angle
export const packColour = (r, g, b, a = 0) => { const f = x => Math.round(Math.sqrt(Math.min(1, Math.max(0, x))) * 255); return (f(r) | f(g) << 8 | f(b) << 16 | Math.round(a * 255) << 24) >>> 0; };
export class Field {
  constructor(ctx, kit, sun, { max: MAXI = 420000, maxBend = 24000, film = false, visible = film ? 1200000 : 600000, room = MAXI } = {}) {
    const lod = this.lod = LOD[film ? 'film' : 'live'];
    Object.assign(this, { ctx, kit, sun, MAXI, maxBend, visible, share: SHARE }); this.n = 0; this.nb = 1; const S = kit.sprigs, N = this.N = S.length;
    // data: sprigs while they grow, 48 bytes, on the processor (room 0: they come ready made from src/plants/web.js). card: the same on the graphics card, 32 bytes (choose.js says what is in them), in blocks of 64
    this.data = { array: new Float32Array(room * ROW * 4) }; this.bits = new Uint32Array(this.data.array.buffer); this.blocks = Math.ceil(MAXI / BLOCK); this.bend = new THREE.StorageBufferAttribute(new Float32Array(maxBend * BEND * 4), 4); this.rest = new THREE.StorageBufferAttribute(new Float32Array(maxBend * 2 * 4), 4);
    this.u = { F: uniform(1100), eye: uniform(new THREE.Vector3()), dt: uniform(0), count: uniform(0, 'uint'), bends: uniform(1, 'uint'), now: wind.now, before: wind.before, thin: uniform(1), cap: uniform(lod.cap), far: uniform(400), only: uniform(-1), leaf: { value: 1 }, crisp: { value: 1 }, wall: { value: 1 }, turned: { value: 1 } }; if (!film) this.crownF = { value: 1100 };      // leaf: sprigs on walls and ground (never crowns) count as that many times smaller
    this.push = uniformArray(Array.from({ length: 8 }, () => new THREE.Vector4(0, -999, 0, 0))); this.pushV = uniformArray(Array.from({ length: 8 }, () => new THREE.Vector4()));
    this.table = uniformArray(S.map(s => new THREE.Vector4(s.name.startsWith('b_leaf') || s.name.startsWith('b_whip') ? .075 : s.name.startsWith('b_tuft') ? .076 : s.name.startsWith('t_spray') ? .115 : LEAFSIZE[s.plant] || .05, s.r, SPECIES[s.plant] ?? 0, { tree: 5, ginkgo: 5, redwood: 5, fall: -1, ...(film ? null : { boug: WALL, ivy: WALL }) }[s.plant] || 0)));      // last: how far leaves may grow when others go, -1 a petal. WALL: playing, sprigs on flower walls stay as few larger ones until the wall picture takes over at 45 to 85 m (before from 17 m on: seen along the wall it looked like dripping wax)
    this.tableArray = new Float32Array(512); this.table.array.forEach((t, i) => this.tableArray.set([t.x, t.y, t.z, t.w], i * 8)); if (kit.attributes) this._ranks();
    this.through = uniformArray(THROUGH.map((t, i) => new THREE.Vector4(...t, ROUGH[i]))); this.views = [];
  }
  // ---- filling on the processor, before start
  bender(x, y, z, { hz = 1.2, gain = .010, damp = .16, parent = 0, at = 0 } = {}) { const i = this.nb++; if (i >= this.maxBend) throw new Error('too many branches'); this.rest.array.set([x, y, z, hz * 6.2832, parent, at, gain, damp], i * 8); return i; }
  add(id, x, y, z, s, q, colour, { shade = 1, rank = 0, bend = 0, at = 1, soft = 1, keep = 0, lit = 1, seed = Math.random() } = {}) {
    const i = this.n++; if (i >= this.MAXI) throw new Error('too many sprigs'); const o = i * ROW * 4, D = this.data.array, B = this.bits; D[o] = x; D[o + 1] = y; D[o + 2] = z; D[o + 3] = s; D[o + 4] = q[0]; D[o + 5] = q[1]; D[o + 6] = q[2]; D[o + 7] = q[3];
    B[o + 8] = (id | Math.round(Math.min(1, shade) * 255) << 8 | Math.round(rank * 255) << 16 | keep << 24 | (bend ? 1 : 0) << 25 | Math.round(Math.min(1, Math.max(0, lit)) * 63) << 26) >>> 0; B[o + 9] = colour; B[o + 10] = (bend | Math.round(at * 4095) << 20) >>> 0; B[o + 11] = (Math.round(seed * 65535) | Math.round(Math.min(1, soft / 2) * 65535) << 16) >>> 0; return i;
  }
  tone(c, k) { const f = i => Math.min(255, Math.round((c >>> i * 8 & 255) * Math.sqrt(k))); return (f(0) | f(1) << 8 | f(2) << 16 | c & 0xff000000) >>> 0; }   // the same colour, lighter or darker
  // how many corners of level 3 are left for each share of the leaves (they are sorted by the moment they go), and from which share on the first leaf of a sprig is seen at all
  _ranks() { const { attributes: A, index } = this.kit, P = A.pivot.array, I = index.array; for (const s of this.kit.sprigs) { const l = s.lods[3], w = Array.from({ length: l.count / 3 }, (_, i) => P[(I[l.first + i * 3] + l.base) * 4 + 3] / 32767); l.ranks = SHARE.slice(3).map((q, k) => l.ranks?.[k] ?? w.filter(x => x <= q).length * 3); this.tableArray[s.id * 8 + 4] = Math.max(0, w[0] - .001); } }
  ready() {
    this.rest.needsUpdate = this.bend.needsUpdate = true; this.u.count.value = this.n; this.u.bends.value = this.nb; if (!this.card) { this.card = new THREE.StorageBufferAttribute(new Uint32Array(this.blocks * BLOCK * 8), 4); this.blockData = new Float32Array(this.blocks * 8).fill(-1); this.pack(0, this.n); this.bound(this.card.array, this.blockData, 0, this.n); }
    if (!this.chooser) this._start(); this.springs = this._springs(); return this;
  }
  _start() { const c = this.chooser = new Choose(this, this.ctx.renderer); this.blockBuf = c.raw(this.blockData.byteLength, 'leaves, blocks'); c.d.queue.writeBuffer(this.blockBuf, 0, this.blockData); }
  // playing: the list of all sprigs starts empty on the card and is filled piece by piece (web.js), so the script never holds all of it. blocks: how many there will be, the flying petals first
  open(blocks) {
    const be = this.ctx.renderer.backend, a = this.card = new THREE.StorageBufferAttribute(new Uint32Array(0), 4); this.blocks = blocks; a.count = blocks * BLOCK * 2; be.get(a).buffer = be.device.createBuffer({ label: 'all leaves', size: blocks * BLOCK * 32, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST });
    this.blockData = new Float32Array(blocks * 8).fill(-1); this._start(); const n = this.fly; this.fly = 0; const c = this.card; this.card = { array: new Uint32Array(n * 8) }; this.pack(0, n); const first = this.card.array; this.card = c; this.fly = n; this.put(0, first); this.live = n;
  }
  // one piece. at: its first block
  put(at, C) { const q = this.chooser.d.queue, n = C.length / 8, b = at * BLOCK; q.writeBuffer(this.chooser.gpu(this.card), b * 32, C); this.bound(C, this.blockData, b, b + n, b); q.writeBuffer(this.blockBuf, at * 32, this.blockData, at * 8, n / BLOCK * 8); if (at) for (let i = 3; i < C.length; i += 8) if (C[i] & 65535) this.live++; }
  // from growing to the card
  pack(from, to) { const D = this.data.array, B = this.bits, C = this.card.array, F = new Float32Array(C.buffer); for (let i = from; i < to; i++) { const o = i * 12, c = i * 8, z = B[o + 10], w = B[o + 11]; F[c] = D[o]; F[c + 1] = D[o + 1]; F[c + 2] = D[o + 2]; C[c + 3] = (Math.min(65535, Math.max(0, Math.round(D[o + 3] * 16384))) | (w & 65535) << 16) >>> 0; let t = 0; for (let k = 0; k < 4; k++) t |= (Math.round(D[o + 4 + k] * 127) & 255) << k * 8; C[c + 4] = t; C[c + 5] = B[o + 8]; C[c + 6] = B[o + 9]; C[c + 7] = z & 65535 || w >>> 16 ? (z & 65535 | Math.round((z >>> 20) / 4.0029) << 16 | Math.round((w >>> 16) / 1040.24) << 26) >>> 0 : 0; } }   // stiff and on no branch: 0, as a petal that lies still
  // a ball round each block of 64 and what choose.js wants to know of it. regions: which kinds stand where, so that only those kinds are drawn
  bound(C, out, from, to, at = 0) {
    const F = new Float32Array(C.buffer, C.byteOffset, C.length), T = this.tableArray, U = new Uint32Array(out.buffer, out.byteOffset, out.length), fly = this.fly || 0, R = this.regions ||= new Map();
    for (let b = Math.floor(from / BLOCK); b * BLOCK < to; b++) {
      const i0 = Math.max(from, b * BLOCK), i1 = Math.min(to, (b + 1) * BLOCK), o = b * 8; if (i0 < fly) { out.set([0, 0, 0, 1e9, 0, 1e9, 0], o); U[o + 7] = 1; continue; } let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, r = 0, rank = 1, px = 0, least = 1, all = 1, keep = 0, cap = 0;
      for (let i = i0; i < i1; i++) { const c = (i - at) * 8, x = F[c], y = F[c + 1], z = F[c + 2]; if (!(C[c + 3] & 65535)) continue; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; } const x = (x0 + x1) / 2, y = (y0 + y1) / 2, z = (z0 + z1) / 2, key = Math.floor(x / 40) * 4096 + Math.floor(z / 40); let g = R.get(key); if (!g) R.set(key, g = { x0: 1e9, y0: 1e9, z0: 1e9, x1: -1e9, y1: -1e9, z1: -1e9, ids: new Map() });
      for (let i = i0; i < i1; i++) { const c = (i - at) * 8, s = (C[c + 3] & 65535) / 16384, m = C[c + 5], t = (m & 255) * 8, p = T[t] * s; if (!s) continue; r = Math.max(r, Math.hypot(F[c] - x, F[c + 1] - y, F[c + 2] - z) + T[t + 1] * s + .25); rank = Math.min(rank, (m >>> 16 & 255) / 255); px = Math.max(px, p); least = Math.min(least, T[t + 4]); if (T[t + 3] >= 0) all = 0; if (m >>> 24 & 1) keep = 2; cap = Math.max(cap, T[t + 3]); const e = g.ids.get(m & 255); if (!e) g.ids.set(m & 255, [p, p]); else { if (p < e[0]) e[0] = p; if (p > e[1]) e[1] = p; } }
      g.x0 = Math.min(g.x0, x - r); g.y0 = Math.min(g.y0, y - r); g.z0 = Math.min(g.z0, z - r); g.x1 = Math.max(g.x1, x + r); g.y1 = Math.max(g.y1, y + r); g.z1 = Math.max(g.z1, z + r); out.set([x, y, z, r, rank, px * 1.081, least], o); U[o + 7] = all | keep | cap << 8 | (cap > 0 && cap < 4.8 && !all ? this.lookOf(x, y, z) : 0);
    } this.where = [...R.values()].map(g => ({ x: (g.x0 + g.x1) / 2, y: (g.y0 + g.y1) / 2, z: (g.z0 + g.z1) / 2, r: Math.hypot(g.x1 - g.x0, g.y1 - g.y0, g.z1 - g.z0) / 2, ids: [...g.ids].map(([id, [a, b]]) => [id, a * .919, b * 1.081]) }));
  }
  // from where the far picture of the flower wall was taken in which a block stands: bit 2 and the way there in 256 steps of a turn (choose.js). looks: the pieces of bake.js
  lookOf(x, y, z) {
    if (!this.looks) return 0; const S = 16, key = (a, b) => (a + 512) * 1024 + b + 512; if (!this.lookMap) { this.lookMap = new Map(); for (const p of this.looks) for (let k = 0; k <= 4; k++) { const q = key(Math.floor((p.O[0] + p.T[0] * p.L * k / 4) / S), Math.floor((p.O[2] + p.T[2] * p.L * k / 4) / S)); let l = this.lookMap.get(q); if (!l) this.lookMap.set(q, l = []); if (l.at(-1) !== p) l.push(p); } }
    let best = null, at = 6; const cx = Math.floor(x / S), cz = Math.floor(z / S); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const p of this.lookMap.get(key(cx + i, cz + j)) || []) { const a = x - p.O[0], b = z - p.O[2], u = a * p.T[0] + b * p.T[2], d = a * p.N[0] + b * p.N[2], h = y - p.O[1], e = Math.max(0, -u, u - p.L) + Math.abs(d) + (d < -.3 ? 1.5 : 0) + Math.max(0, p.y0 - h, h - p.y1); if (e < at) { at = e; best = p; } }
    return best ? 4 | Math.round(lookFrom(best) / (2 * Math.PI) * 256 + 256 & 255) << 16 : 0;
  }
  // all sprigs as plain numbers, for others: f(x, y, z, size, bits, colour)
  each(f, from = this.fly || 0) { if (this.data.array.length) { const D = this.data.array, B = this.bits; for (let i = from; i < this.n; i++) { const o = i * 12; f(D[o], D[o + 1], D[o + 2], D[o + 3], B[o + 8], B[o + 9]); } return; } const C = this.card.array, F = new Float32Array(C.buffer); for (let i = from; i < this.n; i++) { const o = i * 8, s = C[o + 3] & 65535; if (s) f(F[o], F[o + 1], F[o + 2], s / 16384, C[o + 5], C[o + 6]); } }
  // the kinds that occur
  used() { if (this.kinds) return this.kinds; if (this.usedIds?.n === this.n) return this.usedIds.ids; const has = new Set(); if (this.where) for (const g of this.where) for (const [id] of g.ids) has.add(id); else this.each((x, y, z, s, m) => has.add(m & 255)); if (this.fly) for (const s of this.kit.sprigs) if (s.plant === 'fall') has.add(s.id); const ids = [...has].sort((a, b) => a - b); this.usedIds = { n: this.n, ids }; return ids; }
  _springs() {   // one spring per cane or branch: wind, air pushed by the car, hands and bodies
    const R = storage(this.rest, 'vec4', this.maxBend * 2).toReadOnly(), B = storage(this.bend, 'vec4', this.maxBend * BEND), { dt, now } = this.u;   // rows: tip offset | speed | tip offset one picture ago | -
    return Fn(() => {
      const i = instanceIndex, p = R.element(i.mul(2)).toVar(), k = R.element(i.mul(2).add(1)).toVar(), x = B.element(i.mul(4)).toVar(), v = B.element(i.mul(4).add(1)).toVar(); const w = windAt(p.xyz, now).toVar(), f = w.mul(w.length()).mul(k.z).toVar(), ph = fract(float(i).mul(.6180339)).mul(6.2832);
      f.addAssign(w.mul(sin(now.mul(p.w).mul(.83).add(ph))).mul(k.z).mul(1.6));
      Loop(8, ({ i: j }) => { const a = this.push.element(j), b = this.pushV.element(j), d = p.xyz.add(x.xyz).sub(a.xyz).toVar(), l = d.length().max(.05).toVar(), g = l.div(a.w.max(.001)).oneMinus().max(0).toVar(); f.addAssign(b.xyz.mul(.55).add(d.div(l).mul(b.xyz.length().mul(.5).add(b.w))).mul(g.mul(g))); });
      const o2 = p.w.mul(p.w), h = dt.min(.03).mul(.5).toVar(), l = v.xyz.toVar(), y = x.xyz.toVar();
      for (let s = 0; s < 2; s++) { l.addAssign(f.sub(y).mul(o2).sub(l.mul(p.w).mul(k.w).mul(2)).mul(h)); y.addAssign(l.mul(h)); }
      const m = y.length().max(1e-4); y.mulAssign(min(1, float(.9).div(m))); B.element(i.mul(4).add(2)).assign(x); B.element(i.mul(4)).assign(vec4(y, 0)); B.element(i.mul(4).add(1)).assign(vec4(l, 0));
    })().compute(this.maxBend);
  }
  // offset of a point on branch b at t (0 root, 1 tip), prev: one picture ago. Two steps up the family
  offset(B, R, b, t, prev) { const at = i => B.element(i.mul(4).add(prev ? 2 : 0)).xyz, r = R.element(b.mul(2).add(1)), p = uint(r.x), q = R.element(p.mul(2).add(1)); return at(b).mul(t.mul(t).mul(.55).add(t.mul(.45))).add(at(p).mul(r.y)).add(at(uint(q.x)).mul(q.y)); }
  // ---- one view: camera or sun. kind 'eye' or 'sun'. size: most sprigs it can show at once
  // sun: every sprig at one level, part = share of the sprigs that is drawn, bigger. petals: also what lies on the ground
  view(kind, { variants, size = this.visible, level = 5, part = 1, petals = true } = {}) {
    const ids = variants || this.used(), sun = kind === 'sun', levels = sun ? 1 : LEVELS, slots = ids.length * levels, map = new Int32Array(64).fill(-1); ids.forEach((id, k) => { map[id] = k; });
    const v = { kind, ids, map, levels, slots, size, level, part, petals, planes: { array: Array.from({ length: 6 }, () => new THREE.Vector4()) }, forceLevel: { value: -1 }, args: new THREE.IndirectStorageBufferAttribute(new Uint32Array(slots * 5), 5), list: new THREE.StorageBufferAttribute(new Uint32Array(size), 1), vis: new THREE.StorageBufferAttribute(new Uint32Array(size * (sun ? 4 : 8)), 4), lam: uniform(1), wide: uniform(1), meshes: [] };
    this.chooser.prepare(v); v.set = (level, part = 1) => { v.level = level; v.part = part; v.lam.value = SHARE[level]; v.wide.value = Math.min(this.lod === LOD.film ? 5 : 7.2, 1 / Math.sqrt(SHARE[level] * part)); this._shapes(v); }; v.set(level, part); (this.lists ||= []).push(v.list, v.vis); this.views.push(v); return v;
  }
  // corners of every kind and level, in the order of the draws
  _shapes(v) { const S = this.kit.sprigs, K = new Uint32Array(v.slots * 4); v.ids.forEach((id, k) => { for (let l = 0; l < v.levels; l++) { const q = v.kind === 'sun' ? v.level : l, L = S[id].lods[Math.min(q, 3)]; K.set([q > 3 ? L.ranks[q - 3] : L.count, L.first, L.base, 0], (k * v.levels + l) * 4); } }); this.ctx.renderer.backend.device.queue.writeBuffer(v.kinds, 0, K); }
  // now: after aim() or box(). Only on the card
  choose(views, label) { this.chooser.run([].concat(views), label); }
  // geometry that draws some levels of a view
  shape(v, levels) { const g = new THREE.BufferGeometry(); for (const k in this.kit.attributes) g.setAttribute(k, this.kit.attributes[k]); g.setIndex(this.kit.index); const off = []; for (const l of v.kind === 'sun' ? [0] : levels) for (let k = 0; k < v.ids.length; k++) off.push((k * v.levels + l) * 20); g.setIndirect(v.args, off); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); return g; }
  // leaves out the draws of kinds and levels that cannot be there (most of 660): o.levels says which levels a mesh shows
  thin(v, meshes) {
    const P = v.planes.array, sun = v.kind === 'sun', np = sun ? 4 : 6, on = v.on ||= new Uint8Array(v.slots), e = this.u.eye.value, F = this.u.F.value, T = this.tableArray, { px: X, small } = this.lod, far = this.u.far.value, lv = px => { if (px > X[0]) return 0; if (px > X[1]) return 1; if (px > X[2]) return 2; const l = Math.min(1, (px / small) ** 2 * this.u.thin.value); let k = 3; while (k + 1 < LEVELS && l < SHARE[k + 1]) k++; return k; }; on.fill(0);
    const mark = (id, near, dist, lo, hi) => { const k = v.map[id]; if (k < 0) return; if (sun) { if (v.petals || T[id * 8 + 3] >= 0) on[k] = 1; return; } const w = T[id * 8 + 3], f = F * (w <= 0 ? 1 / this.u.leaf.value : w < 4.8 ? this.u.wall.value : this.u.crisp.value), most = hi * f * (w > 0 && w < 4.8 ? this.u.turned.value : 1) / Math.max(near, .3); if (Math.min(1, (most / small) ** 2 * this.u.thin.value) < T[id * 8 + 4]) return; for (let l = lv(most), b = lv(lo * f / Math.max(dist, .3)); l <= b; l++) on[k * LEVELS + l] = 1; };
    for (const g of this.where) { const d = Math.hypot(g.x - e.x, g.y - e.y, g.z - e.z); if (d - g.r > far) continue; let p = 0; for (; p < np; p++) { const q = P[p]; if (q.x * g.x + q.y * g.y + q.z * g.z + q.w < -g.r) break; } if (p < np) continue; for (const [id, lo, hi] of g.ids) mark(id, d - g.r, d + g.r, lo, hi); }
    if (this.fly) for (const s of this.kit.sprigs) if (s.plant === 'fall') mark(s.id, 0, 115, T[s.id * 8] * .3, T[s.id * 8] * 2.6);
    for (const o of meshes) { const l = []; for (const q of sun ? [0] : o.levels) for (let k = 0; k < v.ids.length; k++) if (on[k * v.levels + q]) l.push((k * v.levels + q) * 20); if (!l.length) l.push(0); o.geometry.indirectOffset = l; }
  }
  // one sprig on the card, for shaders: i its number. set() for petals
  read(i, I = storage(this.card, 'uvec4', this.blocks * BLOCK * 2)) { const a = I.element(i.mul(2)).toVar(), b = I.element(i.mul(2).add(1)).toVar(); return { a, b, pos: vec3(uintBitsToFloat(a.x), uintBitsToFloat(a.y), uintBitsToFloat(a.z)), size: float(a.w.bitAnd(0xffff)).div(16384), id: b.y.bitAnd(255), turn: unpackSnorm4x8(b.x), colour: b.z }; }
  write(I, i, pos, size, seed) { I.element(i.mul(2)).assign(uvec4(floatBitsToUint(pos.x), floatBitsToUint(pos.y), floatBitsToUint(pos.z), uint(size.mul(16384).clamp(0, 65535)).bitOr(seed.shiftLeft(16)))); }
  // the shared start of every vertex shader: place one corner
  corner(v, { prev = false } = {}) {
    const sun = v.kind === 'sun', L = storage(v.list, 'uint', v.size).toReadOnly(), O = storage(v.vis, 'uvec4', v.size * (sun ? 1 : 2)).toReadOnly(), I = storage(this.card, 'uvec4', this.blocks * BLOCK * 2).toReadOnly(), n = L.element(instanceIndex).toVar(), o = O.element(sun ? n : n.mul(2)).toVar(), o2 = sun ? null : O.element(n.mul(2).add(1)).toVar(), S = this.read(o.x.bitAnd(0xffffff).toVar(), I), piv = attribute('pivot', 'vec4'), p0 = attribute('position', 'vec4'), n0 = attribute('nrm', 'vec4'), part = attribute('part', 'vec4');
    const a = S.pos.add(vec3(unpackSnorm2x16(o.y), unpackSnorm2x16(o.z).x).mul(2)).toVar(), scale = float(o.z.shiftRight(16)).div(16384).toVar(), q = (sun ? four(o.w) : normalize(vec4(unpackSnorm2x16(o.w), unpackSnorm2x16(o2.x)))).toVar(), seed = float(S.a.w.shiftRight(16)).toVar();
    const lam = (sun ? v.lam : float(o2.z.shiftRight(16)).div(65535)).toVar(), wide = sun ? v.wide : min(this.table.element(S.id).w.max(this.lod.cap), float(1).div(sqrt(lam))), grow = wide.mul(smoothstep(-.001, .10, lam.sub(piv.w))).toVar(), stem = step(2.5, part.x.mul(255)).mul(step(part.x.mul(255), 4.5)).toVar(), size = select(lam.lessThan(.999), mix(grow, 1, stem), float(1)).toVar();
    const g = float(o.x.shiftRight(24)).div(12.75).toVar(), ph = part.y.mul(43).add(seed.mul(.0007)).toVar(), arm = p0.xyz.sub(piv.xyz).mul(size).toVar(), ax = normalize(vec3(sin(ph.mul(3.1)), cos(ph.mul(1.7)), sin(ph.mul(2.3).add(1)))).toVar();
    const shake = t => cross(ax, arm).mul(sin(t.mul(ph.mul(.13).add(1).sin().mul(5).add(17)).add(ph.mul(9))).mul(g).mul(n0.w).mul(.038)), at = (a, q, t) => spin(q, piv.xyz.add(arm).add(shake(t)).mul(scale)).add(a);
    const old = () => { const d = vec3(float(o2.w.bitAnd(1023)), float(o2.w.shiftRight(10).bitAnd(1023)), float(o2.w.shiftRight(20).bitAnd(1023))).sub(511).div(2044).toVar(); return at(a.add(vec3(unpackSnorm2x16(o2.y), unpackSnorm2x16(o2.z).x)), quatMul(vec4(d, sqrt(d.dot(d).oneMinus().max(0))), q).toVar(), this.u.before); };
    const pos = at(a, q, this.u.now).toVar(); return { pos, before: prev && !sun ? old : () => pos, normal: spin(q, n0.xyz), part, lam, ao: p0.w, shade: float(S.b.y.shiftRight(8).bitAnd(255)).div(255), lit: float(S.b.y.shiftRight(26)).div(63), species: S.id, colour: S.colour, seed: seed.div(65535) };
  }
  // colour of one leaf, linear. R: sent back, T: let through
  paint(c, uvN) {
    const byte = k => float(c.colour.shiftRight(k * 8).bitAnd(255)).div(255), root = vec3(byte(0), byte(1), byte(2)), C = root.mul(root).toVar(), old = byte(3), sp = uint(this.table.element(c.species).z).toVar(), tr = this.through.element(sp).toVar(), rnd = c.part.y, h1 = fract(rnd.mul(17.31).add(c.seed.mul(7.7))).toVar(), h2 = fract(rnd.mul(43.7).add(c.seed.mul(3.1))).toVar(), h3 = fract(rnd.mul(91.7).add(c.seed.mul(13.3))).toVar(), calm = sqrt(c.lam).toVar(), kind = c.part.x.mul(255).round().toVar();
    const R = vec3(0).toVar(), T = vec3(0).toVar(), rough = tr.w.toVar(), lum = C.dot(vec3(.3, .5, .2)).toVar();
    // the plant's own colour: hue runs a little to both sides, some faded, few dry
    const boug = sp.equal(0), own = C.mul(h1.sub(.5).mul(.42).mul(calm).add(1)).toVar(); own.addAssign(select(boug, C.r.mul(vec3(.02, .012, h2.sub(.42).mul(.20)).mul(calm)), C.mul(vec3(h2.sub(.5).mul(.5), h2.sub(.5).mul(.16), 0)).mul(calm)));
    const pale = select(boug, vec3(.62, .22, .33), vec3(.42, .34, .05)), dry = select(boug, vec3(.34, .17, .085), vec3(.22, .11, .035)), fade = smoothstep(.93, .97, h3).mul(.6).add(old.mul(h2).mul(.8)).clamp(0, .85).mul(calm); own.assign(mix(own, mix(pale, C, .35), select(boug.or(sp.equal(1)), fade, fade.mul(.25)))); own.assign(mix(own, dry, step(h3, old.mul(.35).add(.018)).mul(calm)));
    const green = mix(vec3(.040, .062, .015), vec3(.120, .145, .028), h1.mul(h1)).toVar(), tip = smoothstep(.25, 1, uvN.y).mul(.75).add(.25);   // olive, with yellow and orange towards the tips of the young ones
    green.assign(mix(green, vec3(.30, .235, .030), smoothstep(.76, .97, h2.add(old.mul(.30))).mul(tip).mul(calm.mul(.6).add(.4)).mul(.85))); green.assign(mix(green, vec3(.36, .105, .022), smoothstep(.90, .985, h3.add(old.mul(.16))).mul(tip).mul(calm.mul(.6).add(.4)).mul(.9)));
    R.assign(own); T.assign(own.mul(tr.xyz));
    If(kind.equal(1), () => { R.assign(green); T.assign(green.mul(vec3(1.9, 2.5, .40))); rough.assign(.42); });
    If(kind.equal(2), () => { const e = uvN.x; R.assign(mix(vec3(.62, .52, .10), vec3(.84, .80, .66), smoothstep(.15, .5, e))); T.assign(R.mul(.3)); rough.assign(.7); });
    If(kind.equal(3), () => { const wood = mix(vec3(.105, .085, .055), vec3(.13, .105, .080), h1); R.assign(mix(select(boug, vec3(.11, .12, .040), wood), wood, smoothstep(.3, .6, rnd))); T.assign(vec3(0)); rough.assign(.75); });
    If(kind.equal(4), () => { R.assign(select(sp.equal(2), vec3(.42, .36, .07), mix(vec3(.45, .035, .10), vec3(.30, .20, .10), h1.mul(.5)))); T.assign(R.mul(.25)); rough.assign(.6); });
    If(kind.equal(5), () => { R.assign(mix(vec3(.36, .20, .10), vec3(.50, .33, .20), h1)); T.assign(R.mul(vec3(.5, .4, .3))); rough.assign(.8); });
    return { R, T, rough };
  }
  // draws a view into the scene. near: levels 0 and 1 with veins, far: the rest without pictures
  material(v, near) {
    const m = new LeafMaterial(), vR = varying(vec4(0), 'lR'), vT = varying(vec4(0), 'lT'), vN = varying(vec4(0), 'lN'), vU = varying(vec4(0), 'lU'); m.name = near ? 'leaves near' : 'leaves';
    m.positionNode = Fn((_, b) => { const c = this.corner(v, { prev: true }), at = attribute('uv', 'vec2'), col = this.paint(c, at); if (b.needsPreviousData()) positionPrevious.assign(c.before()); const dist = c.pos.sub(this.u.eye).length().toVar(), away = smoothstep(5, 45, dist).toVar(), bloom = uint(this.table.element(c.species).z).equal(0).and(c.part.x.mul(255).round().notEqual(1)).toVar();
      // seen from far off many small bracts over each other are deeper in colour than one alone, and what lies in the shade of its own plant gets less of the sky too
      const off = smoothstep(9, 34, dist).toVar(), deep = select(bloom, mix(vec3(1), vec3(.84, .56, .84), off), select(uint(this.table.element(c.species).z).equal(0), mix(vec3(1), vec3(.55, .52, .42), off), vec3(1))).toVar(); deep.mulAssign(mix(float(1), fract(c.part.y.mul(17.31).add(c.seed.mul(7.7))).pow(2).mul(1.8).add(.40).mul(fract(c.seed.mul(61.7)).pow(1.7).mul(1.7).add(.42)), off.mul(select(uint(this.table.element(c.species).z).equal(0), float(1), float(.6)))));   // and single ones stand out
      vR.assign(vec4(col.R.mul(deep), c.ao.mul(c.shade).mul(mix(float(1), c.lit.mul(.85).add(.15), smoothstep(8, 24, dist))))); vT.assign(vec4(col.T.mul(deep).mul(select(bloom, mix(float(1), float(.8), away), float(1))), mix(col.rough, float(.92), away))); vN.assign(vec4(c.normal, select(bloom, float(.30), mix(float(.8), float(.12), away)))); vU.assign(vec4(at, c.part.w.mul(255), mix(float(1), c.lit, select(uint(this.table.element(c.species).z).equal(0), smoothstep(5, 20, c.pos.sub(this.u.eye).length()), float(1))))); return c.pos; })();
    const n0 = cameraViewMatrix.transformDirection(vN.xyz).normalize(), nv = n0.mul(n0.dot(positionViewDirection).greaterThanEqual(0).select(1, -1));
    if (near) {
      const lay = vU.z.add(.5).floor().toVar(), has = lay.lessThan(6.5), s = texture(this.kit.veins, vU.xy).depth(int(lay.min(6))).toVar(), through = select(has, s.r.mul(1.18), float(1)), tone = select(has, s.g.mul(2), float(1)); m.colorNode = vec4(vR.rgb.mul(tone.mul(tone)), 1);
      m.normalNode = Fn(() => { const N = nv.toVar(), P = positionView, dx = P.dFdx().toVar(), dy = P.dFdy().toVar(), ux = vU.xy.dFdx().toVar(), uy = vU.xy.dFdy().toVar(), a = cross(dy, N), b = cross(N, dx), t = a.mul(ux.x).add(b.mul(uy.x)).toVar(), q = a.mul(ux.y).add(b.mul(uy.y)).toVar(), k = float(1).div(sqrt(max(t.dot(t), q.dot(q)).max(1e-12))), e = s.ba.mul(2).sub(1).mul(select(has, float(1.15), float(0))); return normalize(N.add(t.mul(e.x.mul(k))).add(q.mul(e.y.mul(k)))); })();
      m.leaf = { T: vT.rgb.mul(through.mul(through)), rough: vT.w, sheen: vN.w, lit: vU.w };
    } else { m.colorNode = vec4(vR.rgb, 1); m.normalNode = nv; m.leaf = { T: vT.rgb.mul(.86), rough: vT.w, sheen: vN.w, lit: vU.w }; }
    m.aoNode = vR.w; m.sunBehind = true; return m;
  }
  // the same leaves for the light part's coloured sun picture (src/light/leaves.js)
  casterMaterial(v, leaves, clear = 1) { const vT = varying(vec3(0), 'sT'), m = leaves.material(vT, null); m.name = 'leaves in the sun'; m.positionNode = Fn(() => { const c = this.corner(v), col = this.paint(c, attribute('uv', 'vec2')); const through = col.T.mul(.95).max(1e-4).toVar(); vT.assign(pow(mix(through, vec3(through.dot(vec3(.4, .4, .2))), .65), vec3(clear))); return c.pos; })(); return m; }   // clear below 1: more light goes through, as it does round the edges of real leaves
  sunMaterial(v, sun) { const m = new THREE.NodeMaterial(); m.name = 'leaves, sun map'; m.side = THREE.DoubleSide; m.depthTest = m.depthWrite = false; m.lights = false; m.toneMapped = false; m.fog = false; const vT = varying(vec3(0), 'sT'), vP = varying(vec3(0), 'sP'); m.positionNode = Fn(() => { const c = this.corner(v), col = this.paint(c, attribute('uv', 'vec2')); vT.assign(col.T.mul(.95)); vP.assign(c.pos); return c.pos; })(); m.fragmentNode = sun.out(vT, vP); return m; }
  // for bake.js: the light of the sun a leaf sends to the viewer, and what it makes of the light of the sky
  bakeMaterial(v, sun) {
    const m = new THREE.NodeMaterial(), vR = varying(vec4(0), 'lR'), vT = varying(vec3(0), 'lT'), vN = varying(vec3(0), 'lN'), vP = varying(vec3(0), 'lP'), to = this.bakeTo ||= uniform(new THREE.Vector3(0, 0, 1)), L = vec3(...this.ctx.sunDir); m.side = THREE.DoubleSide; m.lights = m.fog = m.toneMapped = false;
    m.positionNode = Fn(() => { const c = this.corner(v), col = this.paint(c, attribute('uv', 'vec2')); vR.assign(vec4(col.R, c.ao.mul(c.shade))); vT.assign(col.T.mul(.86)); vN.assign(c.normal); vP.assign(c.pos); return c.pos; })();
    const n0 = vN.normalize(), n = n0.mul(n0.dot(to).greaterThanEqual(0).select(1, -1)).toVar(), nl = n.dot(L).toVar(), lit = vR.rgb.mul(nl.max(0)).add(vT.mul(nl.negate().max(0).mul(BACK).add(.09))).mul(sun.tint(vP)), both = vR.rgb.add(vT.mul(.8)).toVar(), ao = pow(vec3(vR.w.max(.002)), vec3(1).sub(vR.rgb.add(vT).mul(.55).min(.42)));
    m.fragmentNode = mrt({ lit: vec4(lit.min(1), 1), own: vec4(both.mul(ao).min(1), 1) }); return m;
  }
  mesh(v, levels, mat, name) { const o = new THREE.Mesh(this.shape(v, levels), mat); o.name = name; o.levels = levels; o.frustumCulled = false; o.matrixAutoUpdate = false; o.castShadow = false; o.receiveShadow = true; v.meshes.push(o); return o; }
  aim(v, cam, sun) { const m = _m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); _f.setFromProjectionMatrix(m, cam.coordinateSystem); _f.planes.forEach((p, i) => v.planes.array[i].set(p.normal.x, p.normal.y, p.normal.z, p.constant)); }
  // everything within h metres of the spot (u, v) in the plane across the sun
  box(v, R, U, u, w, h) { const p = v.planes.array; p[0].set(R.x, R.y, R.z, h - u); p[1].set(-R.x, -R.y, -R.z, h + u); p[2].set(U.x, U.y, U.z, h - w); p[3].set(-U.x, -U.y, -U.z, h + w); }
  // a view that is not needed any more: its lists leave the card
  drop(v) { for (const a of [v.list, v.vis, v.args]) a.dispose(); for (const b of v.own) b.destroy(); const i = this.views.indexOf(v); if (i >= 0) this.views.splice(i, 1); this.lists = this.lists.filter(a => a !== v.list && a !== v.vis); }
}
// four numbers of a turn out of 30 bits, see small4 in choose.js
const four = w => { const u = vec3(float(w.bitAnd(1023)), float(w.shiftRight(10).bitAnd(1023)), float(w.shiftRight(20).bitAnd(1023))).div(1023).sub(.5).mul(1.41421356).toVar(), k = w.shiftRight(30).toVar(), f = sqrt(u.dot(u).oneMinus().max(0)).toVar(); return normalize(select(k.equal(0), vec4(f, u), select(k.equal(1), vec4(u.x, f, u.yz), select(k.equal(2), vec4(u.xy, f, u.z), vec4(u, f))))); };
const _m = new THREE.Matrix4(), _f = new THREE.Frustum();
