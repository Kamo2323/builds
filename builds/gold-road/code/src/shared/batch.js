// Playing: many still pieces with one material as ONE object. The whole shape lies in one buffer, and for every camera the processor only writes down which parts of it to draw (a list of places in a table).
// Before, every square of the ground was an object of its own: 150 objects cost 5 ms of processor in every picture, this costs next to nothing.
//   const B = new Batch(ctx, 'stems', material, [{ geos: [fine, coarse, coarser] }], { far: [40, 120], reach: 1e9 }); group.add(B.mesh); B.run(camera)
//   far: from how many metres (to the outside of the piece) the next simpler shape is taken. reach: farther ones are not drawn at all. Shadows need their own objects (sunOnly)
//   A shape may also be a list of shapes. Shapes that share their points (the coarse form of a wall) share them here too.
import * as THREE from 'three/webgpu'; import { hidden } from '../frame/hidden.js'; import { L } from './level.js'; import { drop } from './unpack.js';
// How much nearer to its simple shapes everything stands in a water mirror than in the picture. The mirror is .34, .3 or .26 of its size (src/water/index.js) and waves run over it. At the Mac level it had two triangles and more for every point
export const inWater = () => [.4, .34, .2][L.mem];
// all shapes in one: the points of every different one once, the corners one after the other. items: which shapes belong to one item. When every item has fewer than 65,536 points, corners are 16 bit numbers counted from the item's first point (low)
function pool(list, items) {
  const at = new Map(), first = list[0], g = new THREE.BufferGeometry(); let nv = 0, ni = 0; for (const q of list) { const p = q.attributes.position; if (!at.has(p)) { at.set(p, nv); nv += p.count; } ni += q.index.count; }
  for (const k in first.attributes) { const a = first.attributes[k], n = a.itemSize, out = new a.array.constructor(nv * n), done = new Set(); for (const q of list) { const p = q.attributes.position; if (done.has(p)) continue; done.add(p); const b = q.attributes[k]; out.set(b.array.length === b.count * n ? b.array : b.array.subarray(0, b.count * n), at.get(p) * n); } g.setAttribute(k, new THREE.BufferAttribute(out, n, a.normalized)); }
  let small = true; const low = items.map(l => { let a = Infinity, b = 0; for (const q of l) { const p = q.attributes.position, v = at.get(p); a = Math.min(a, v); b = Math.max(b, v + p.count); } if (b - a > 65535) small = false; return a < Infinity ? a : 0; }); if (!small) low.fill(0);
  const I = small ? new Uint16Array(ni + (ni & 1)) : new Uint32Array(ni); let k = 0; items.forEach((l, j) => { for (const q of l) { const x = q.index.array, m = q.index.count, v = at.get(q.attributes.position) - low[j]; for (let i = 0; i < m; i++) I[k++] = x[i] + v; } }); g.setIndex(new THREE.BufferAttribute(I, 1)); return [g, low];
}
const f = new THREE.Frustum(), m = new THREE.Matrix4(), e = new THREE.Vector3();
export class Batch {
  constructor(ctx, name, material, items, { far = [], reach = Infinity, mirrorReach = reach } = {}) {
    const all = [], own = [], table = []; let first = 0; this.items = []; this.far = far; this.reach = reach; this.mirrorReach = mirrorReach; this.list = []; this.on = true; this.ctx = ctx; (ctx.slim ||= []).push(this); /* src/game/main.js: forget() as soon as the shapes are on the card */
    for (const item of items) { const geos = item.geos.map(g => [].concat(g)), s = new THREE.Sphere(); geos[0].forEach((g, i) => { if (!g.boundingSphere) g.computeBoundingSphere(); i ? s.union(g.boundingSphere) : s.copy(g.boundingSphere); }); const it = { c: s.center, r: s.radius, at: [] }, mine = []; own.push(mine); let last = -1;
      for (const l of geos) { const n = l.reduce((a, g) => a + g.index.count, 0); if (n) { last = table.length * 4; table.push(n, 1, first, 0, 0); first += n; all.push(...l); mine.push(...l); } else last = -1; it.at.push(last); } this.items.push(it); }
    // every five numbers one piece: how many corners, one copy, from where
    const [g, low] = pool(all, own); this.geometry = g; this.table = new Uint32Array(table); this.items.forEach((it, j) => { for (const a of new Set(it.at)) if (a >= 0) this.table[a / 4 + 3] = low[j]; }); this.triangles = first / 3; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); g.boundingBox = new THREE.Box3(new THREE.Vector3(-1e5, -1e5, -1e5), new THREE.Vector3(1e5, 1e5, 1e5)); g.setIndirect(new THREE.IndirectStorageBufferAttribute(this.table, 5), this.items.map(i => i.at[i.at.length - 1]).filter(a => a >= 0));
    const o = this.mesh = new THREE.Mesh(g, material); o.name = name; o.frustumCulled = false; o.castShadow = false; o.receiveShadow = true; o.matrixAutoUpdate = false; o.still = []; o.layers.test = l => g.indirectOffset.length > 0 && l.ring === undefined && !l.sky && (o.layers.mask & l.mask) !== 0; (ctx.culls ||= []).push(this);
  }
  pick(camera, near, reach) {
    f.setFromProjectionMatrix(m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem); e.setFromMatrixPosition(camera.matrixWorld); const P = f.planes, far = this.far, out = [];
    for (const it of this.items) { const c = it.c, d = Math.hypot(c.x - e.x, c.y - e.y, c.z - e.z) - it.r; if (d > reach) continue; let k = 0; for (; k < 4; k++) { const p = P[k], n = p.normal; if (n.x * c.x + n.y * c.y + n.z * c.z + p.constant < -it.r) break; } if (k < 4) continue; let l = 0; while (l < far.length && d > far[l] * near) l++; const a = it.at[Math.min(l, it.at.length - 1)]; if (a >= 0) out.push(a); }
    return out;
  }
  // for the eye the card strikes out what stands behind something else, in a table of its own (src/frame/hidden.js). Shadows and mirrors go on with ours
  run(camera) { const g = this.geometry, H = hidden(this.ctx), at = H?.seat(this), l = this.pick(camera, 1, this.reach); if (!l.length && !this.ctx.settled) l.push(...this.items[0]?.at.filter(a => a >= 0).slice(-1) || []); /* until the start is over one piece is always there, else the shader for depth and normals is made while he drives */ this.own ||= g.indirect; if (at !== undefined) { for (let i = 0; i < l.length; i++) l[i] += at; g.indirect = H.pieces.table; } this.list = g.indirectOffset = l; this.at0 = at; return true; }
  mirror(camera) { this.geometry.indirect = this.own || this.geometry.indirect; this.geometry.indirectOffset = this.pick(camera, inWater(), this.mirrorReach); }
  again() { if (this.at0 !== undefined) this.geometry.indirect = this.ctx.hidden.pieces.table; this.geometry.indirectOffset = this.list; }
  // the same pieces for objects of their own (shadows), without a second copy on the card: one shape for each square of size metres. level: 0 the finest. which: only some items
  shares(level, size = 48, which = () => true) {
    const by = new Map(); this.items.forEach((it, i) => { const a = it.at[Math.min(level, it.at.length - 1)]; if (a < 0 || !which(i)) return; const k = Math.floor(it.c.x / size) + '|' + Math.floor(it.c.z / size); if (!by.has(k)) by.set(k, []); by.get(k).push([it, a]); });
    return [...by.values()].map(l => { const g = new THREE.BufferGeometry(), s = new THREE.Sphere(); for (const k in this.geometry.attributes) g.setAttribute(k, this.geometry.attributes[k]); g.setIndex(this.geometry.index); g.setIndirect(this.geometry.indirect, l.map(q => q[1])); l.forEach(([it], i) => { const b = new THREE.Sphere(it.c, it.r); i ? s.union(b) : s.copy(b); }); g.boundingSphere = s; return g; });
  }
  // the shapes are on the card, the script's own copy (450 MB for the plants) can go. Only after everything was drawn once
  forget() { empty([...Object.values(this.geometry.attributes), this.geometry.index], this.ctx, true); }      // pool() made these lists for us alone
  count() { return Promise.resolve({ by: { [this.mesh.name]: +(this.list.reduce((a, o) => a + this.table[(o - (this.at0 || 0)) / 4], 0) / 3e6).toFixed(3) }, draws: this.list.length, whole: +(this.triangles / 1e6).toFixed(2) }); }
}
// far away things (playing) are left out of the pass that draws only depth and normals: soft contact shade cannot be seen there, and it is their corners that cost, not their pixels
export const late = o => { const L = o.layers, was = L.test; L.test = l => l.early !== true && was.call(L, l); return o; };
// lets go of the script's copy of lists that are on the card. alone: nobody else looks into these lists, their memory goes back at once and not with the next clean-up
export function empty(list, ctx, alone = false) { const be = ctx.renderer.backend; for (const a of list) if (a?.array?.length && be.has(a) && be.get(a).buffer) { const n = a.count, old = a.array; a.array = new old.constructor(0); if (a.count !== n) a.count = n; if (alone && old.byteLength === old.buffer.byteLength) drop(old.buffer); } }
// the same pieces for the sun only: seen by the shadow cameras, never by the eye
export function sunOnly(geos, material, name) { return geos.map(g => { const o = new THREE.Mesh(g, material); o.name = name; o.castShadow = true; o.receiveShadow = true; o.matrixAutoUpdate = false; o.updateMatrix(); o.still = []; o.layers.test = l => (l.ring !== undefined || l.sky === true) && (o.layers.mask & l.mask) !== 0; return o; }); }
