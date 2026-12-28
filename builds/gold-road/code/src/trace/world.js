// Everything the rays can meet, in a few big buffers on the card: fixed solid things, moving ones (car, wheels, doors, her bones, crates) and the sprigs. The small tree on top (tops) is made anew for every sub-picture on the processor.
//   w.solids(meshes)  w.moves(name, meshes, follow)  w.skinned(mesh)  w.car(paint.shapes)  w.plants(field)  w.done()   then for every picture  w.aim(eye)
import * as THREE from 'three/webgpu'; import { pack, NODE, TRI } from '../paint/trace.js'; import { boxTree } from './boxes.js'; import { kitShapes, cells, INST } from './sprigs.js'; import { PLACE } from './wgsl.js';
const _m = new THREE.Matrix4(), _v = new THREE.Vector3(), MAX = 1024, ONE = new THREE.Matrix4();
export class World {
  constructor(device) { Object.assign(this, { d: device, N: [], T: [], I: [], nn: 0, nt: 0, ni: 0, places: [], copies: [], colours: null, reach: 90 }); this.kit = new Uint32Array(128 * 4); this.F = new Float32Array(MAX * PLACE); this.U = new Uint32Array(this.F.buffer); this.box = new Float32Array(MAX * 6); }
  _tree(p) { const at = { root: this.nn, off: this.nn, base: this.nt }; this.N.push([p.nodes, this.nn]); this.T.push([p.tris, this.nt]); this.nn += p.nodes.length / NODE; this.nt += p.tris.length / TRI; return at; }
  _place(o) { const x = { on: true, tint: [1, 1, 1, 1], matrix: ONE, follow: null, ...o }; this.places.push(x); return x; }
  // colour of a mesh for the rays. set(mesh, material) => [r, g, b] linear or null
  paint(mesh) { const m = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material, c = this.colours?.(mesh, m); if (c) return c; const k = m?.color; return k ? [k.r, k.g, k.b] : [.3, .3, .3]; }
  // triangles of meshes, corners given in the space of "root" (or the world)
  soup(meshes, root = null, wanted = null) {
    const inv = root ? _m.copy(root.matrixWorld).invert().clone() : ONE; let n = 0; const jobs = []; for (const o of meshes) { const g = o.geometry, P = g.attributes.position, I = g.index, r = g.drawRange, all = I ? I.count : P.count, from = r?.start || 0, c = Math.floor((Math.min(all, r && r.count !== Infinity ? from + r.count : all) - from) / 3), copies = o.isInstancedMesh ? o.count : 1; for (let k = 0; k < copies; k++) { const m = new THREE.Matrix4(); if (o.isInstancedMesh) o.getMatrixAt(k, m); m.premultiply(o.matrixWorld).premultiply(inv); if (wanted) { if (!g.boundingSphere) g.computeBoundingSphere(); const s = g.boundingSphere, e = m.getMaxScaleOnAxis(); if (!wanted(_v.copy(s.center).applyMatrix4(m), s.radius * e)) continue; } jobs.push({ o, P, I, from, c, m, flip: m.determinant() < 0 }); n += c; } }
    const pos = new Float32Array(n * 9), col = new Float32Array(n * 9); let k = 0; for (const j of jobs) {
      const e = j.m.elements, base = this.paint(j.o), C = j.o.geometry.attributes.color, V = j.o.isInstancedMesh && j.o.instanceColor ? null : C; for (let t = 0; t < j.c; t++) { let ok = true; for (let q = 0; q < 3; q++) { const jj = j.flip ? 2 - q : q, i = j.I ? j.I.getX(j.from + t * 3 + jj) : j.from + t * 3 + jj, x = j.P.getX(i), y = j.P.getY(i), z = j.P.getZ(i), a = k * 9 + q * 3; pos[a] = e[0] * x + e[4] * y + e[8] * z + e[12]; pos[a + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; pos[a + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; for (let c = 0; c < 3; c++) col[a + c] = base[c] * (V && j.o.userData.rayCorners ? V.getComponent(i, c) : 1); if (!(pos[a] === pos[a])) ok = false; } if (ok && (!wanted || wanted(_v.set(pos[k * 9], pos[k * 9 + 1], pos[k * 9 + 2]), 12))) k++; } }
    return { positions: pos.subarray(0, k * 9), colour: col.subarray(0, k * 9), n: k };
  }
  add(name, s, { kind = 0, follow = null, matrix = ONE } = {}) { if (!s.n) return null; const p = pack({ positions: s.positions, colour: s.colour, leaf: 3 }); return this._place({ name, kind, follow, matrix, ...this._tree(p), lo: p.lo, hi: p.hi, n: s.n }); }
  solids(meshes, wanted = null, name = 'fixed') { return this.add(name, this.soup(meshes, null, wanted)); }
  moves(name, meshes, follow, kind = 0) { return this.add(name, this.soup(meshes, follow), { follow, kind }); }
  // many copies of one small thing that move by their own matrices (fruit, boards). tint(i) => [r, g, b]. A copy of size 0 is not there
  flock(mesh, tint = null) {
    const g = mesh.geometry, stand = { geometry: g, matrixWorld: ONE, material: mesh.material, name: mesh.name, userData: tint ? { rayColour: [1, 1, 1] } : mesh.userData }, s = this.soup([stand]), p = s.n && this.add(mesh.name, s); if (!p) return; const A = mesh.instanceMatrix.array; this.places.pop();
    for (let i = 0; i < mesh.count; i++) { const m = new THREE.Matrix4(), c = tint?.(i); this._place({ ...p, follow: { matrixWorld: m }, tint: c ? [...c, 1] : p.tint, from: () => A[i * 16] || A[i * 16 + 1] || A[i * 16 + 2] ? (m.fromArray(A, i * 16), true) : false, when: mesh }); }
  }
  // a body on bones: every triangle rides on the bone that holds most of it. Joints overlap a little, in a mirror nobody sees that
  skinned(mesh, colour = null) {
    const g = mesh.geometry, P = g.attributes.position, I = g.index, J = g.attributes.skinIndex, W = g.attributes.skinWeight, S = mesh.skeleton, n = (I ? I.count : P.count) / 3, by = new Map(), at = t => I ? I.getX(t) : t, c = colour || this.paint(mesh), out = [];
    for (let t = 0; t < n; t++) { const sum = new Map(); for (let q = 0; q < 3; q++) { const i = at(t * 3 + q); for (let k = 0; k < 4; k++) { const w = W.getComponent(i, k), b = J.getComponent(i, k); if (w) sum.set(b, (sum.get(b) || 0) + w); } } let b = 0, m = -1; for (const [k, w] of sum) if (w > m) { m = w; b = k; } let l = by.get(b); if (!l) by.set(b, l = []); l.push(t); }
    for (const [b, list] of by) { const pos = new Float32Array(list.length * 9), col = new Float32Array(list.length * 9), m = _m.multiplyMatrices(S.boneInverses[b], mesh.bindMatrix).clone(); list.forEach((t, k) => { for (let q = 0; q < 3; q++) { _v.fromBufferAttribute(P, at(t * 3 + q)).applyMatrix4(m).toArray(pos, k * 9 + q * 3); col.set(c, k * 9 + q * 3); } }); const p = this.add(S.bones[b].name, { positions: pos, colour: col, n: list.length }, { kind: 4, follow: S.bones[b] }); if (p) { p.when = mesh; out.push(p); } } return out;
  }
  // the car's own triangles lie on the card already (src/paint/shapes.js): copied over in done()
  car(shapes) { for (const x of shapes.list) { if (!x.car) continue; const p = x.piece; this._place({ name: p.name, kind: 1, follow: x.follow, root: this.nn, off: this.nn, base: this.nt, lo: p.lo.toArray(), hi: p.hi.toArray(), n: p.triangles }); this.copies.push([shapes.nodes.buffer, p.n, NODE * 4, 'nodes', this.nn], [shapes.tris.buffer, p.t, TRI * 4, 'tris', this.nt]); this.nn += p.n.n; this.nt += p.t.n; } }
  plants(field, o = {}) { const k = kitShapes(field.kit, this.nn, this.nt); this.N.push([k.nodes, this.nn]); this.T.push([k.tris, this.nt]); this.nn += k.nodes.length / NODE; this.nt += k.tris.length / TRI; this.kit.set(k.table); this.field = field; for (const c of cells(field, o)) { this._place({ name: 'sprigs', kind: 2, root: this.nn, off: this.nn, base: this.ni, lo: c.lo, hi: c.hi, n: c.n }); this.N.push([c.nodes, this.nn]); this.I.push([c.inst, this.ni]); this.nn += c.nodes.length / NODE; this.ni += c.n; } }
  done() {
    const d = this.d, B = GPUBufferUsage, make = (label, size, usage = B.STORAGE | B.COPY_DST) => d.createBuffer({ label, size: Math.max(256, size), usage }), put = (b, list, row) => { for (const [a, at] of list) d.queue.writeBuffer(b, at * row * 4, a); };
    this.nodes = make('trace nodes', this.nn * NODE * 4); this.tris = make('trace triangles', this.nt * TRI * 4); this.inst = make('trace sprigs', this.ni * INST * 4); this.placeB = make('trace places', MAX * PLACE * 4); this.topB = make('trace tops', MAX * NODE * 4); this.kitB = make('trace kit', 2048, B.UNIFORM | B.COPY_DST);
    put(this.nodes, this.N, NODE); put(this.tris, this.T, TRI); put(this.inst, this.I, INST); d.queue.writeBuffer(this.kitB, 0, this.kit); if (this.copies.length) { const e = d.createCommandEncoder(); for (const [from, r, row, to, at] of this.copies) e.copyBufferToBuffer(from, r.at * row, this[to], at * row, r.n * row); d.queue.submit([e.finish()]); }
    this.counts = { nodes: this.nn, triangles: this.nt, sprigs: this.ni, places: this.places.length, MB: Math.round((this.nn * 64 + this.nt * 48 + this.ni * 48) / 1048576) }; this.N = this.T = this.I = this.copies = null; return this;
  }
  aim(eye) {
    const { F, U, box, places } = this; let n = 0; for (const x of places) {
      if (!x.on || x.when && !shown(x.when) || x.from && !x.from()) continue; const o = n * PLACE, b = n * 6, m = x.follow ? x.follow.matrixWorld : x.matrix; if (n >= MAX) break;
      if (m === ONE) { for (let k = 0; k < 3; k++) { box[b + k] = x.lo[k]; box[b + 3 + k] = x.hi[k]; } } else { const e = m.elements; for (let r = 0; r < 3; r++) { let c = e[12 + r], h = 0; for (let k = 0; k < 3; k++) { c += e[k * 4 + r] * (x.lo[k] + x.hi[k]) * .5; h += Math.abs(e[k * 4 + r]) * (x.hi[k] - x.lo[k]) * .5; } box[b + r] = c - h; box[b + 3 + r] = c + h; } }
      let far = 0; for (let k = 0; k < 3; k++) { const v = Math.max(box[b + k] - eye.getComponent(k), 0, eye.getComponent(k) - box[b + 3 + k]); far += v * v; } if (far > this.reach * this.reach) continue;
      if (m === ONE) { F.fill(0, o, o + 12); F[o] = F[o + 5] = F[o + 10] = 1; } else { const e = _m.copy(m).invert().elements; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) F[o + r * 4 + c] = e[c * 4 + r]; } U[o + 12] = x.root; U[o + 13] = x.base; U[o + 14] = x.kind; U[o + 15] = x.off; F.set(x.tint, o + 16); n++;
    }
    this.count = n; const t = boxTree(box, n, 1), T = t.nodes; for (let i = 0; i < T.length; i += 8) if (T[i + 7]) T[i + 3] = t.order[T[i + 3]]; this.d.queue.writeBuffer(this.placeB, 0, F.buffer, 0, Math.max(1, n) * PLACE * 4); this.d.queue.writeBuffer(this.topB, 0, T.buffer, T.byteOffset, T.byteLength);
  }
  layout(d = this.d) { const V = GPUShaderStage.COMPUTE; return this.L ||= d.createBindGroupLayout({ entries: [0, 1, 2, 3, 4, 5, 6].map(binding => ({ binding, visibility: V, buffer: { type: binding > 4 ? 'uniform' : 'read-only-storage' } })) }); }
  group(layout, shared) { return this.d.createBindGroup({ layout, entries: [this.nodes, this.tris, this.placeB, this.topB, this.inst, this.kitB, shared].map((buffer, binding) => ({ binding, resource: { buffer } })) }); }
  dispose() { for (const b of [this.nodes, this.tris, this.placeB, this.topB, this.inst, this.kitB]) b?.destroy(); }
}
const shown = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
