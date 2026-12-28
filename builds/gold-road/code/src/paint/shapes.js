// The simple copy of the world and of the car: pieces that rays can hit and that the cube draws. docs/paint.md
//   const p = shapes.piece('cell 3,1', { positions, index, colour, fill, kind })   build once (or hand in the result of pack(), made beforehand)
//   shapes.place(p, matrix4, { car: false })                                        put it somewhere, as often as you like
import * as THREE from 'three/webgpu'; import { pack, NODE, TRI, PLACE } from './trace.js';
const _m = new THREE.Matrix4(), MAX = 64;
class Shelf {                                                  // hands out rows of one big buffer
  constructor(device, label, row, size) { this.d = device; this.row = row; this.size = size; this.free = [[0, size]]; this.buffer = device.createBuffer({ label, size: row * 4 * size, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC }); }      // COPY_SRC: src/trace takes the car's triangles from here
  put(data) { const n = data.length / this.row, i = this.free.findIndex(f => f[1] >= n); if (i < 0) throw new Error(this.buffer.label + ' is full'); const f = this.free[i], at = f[0]; f[0] += n; f[1] -= n; if (!f[1]) this.free.splice(i, 1); this.d.queue.writeBuffer(this.buffer, at * this.row * 4, data); return { at, n }; }
  back({ at, n }) { this.free.push([at, n]); this.free.sort((a, b) => a[0] - b[0]); for (let i = 1; i < this.free.length;) { const a = this.free[i - 1], b = this.free[i]; if (a[0] + a[1] === b[0]) { a[1] += b[1]; this.free.splice(i, 1); } else i++; } }
}
export class Shapes {
  constructor(device, { triangles = 600000 } = {}) {
    this.d = device; this.nodes = new Shelf(device, 'ray nodes', NODE, Math.ceil(triangles * .7)); this.tris = new Shelf(device, 'ray triangles', TRI, triangles); this.list = []; this.pieces = new Map(); this.data = new ArrayBuffer(MAX * PLACE * 4); this.F = new Float32Array(this.data); this.U = new Uint32Array(this.data);
    this.places = device.createBuffer({ label: 'ray places', size: this.data.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST }); this.count = 0; this.reach = 110;
  }
  piece(name, data) { const p = data.nodes ? data : pack(data), q = { name, lo: new THREE.Vector3(...p.lo), hi: new THREE.Vector3(...p.hi), triangles: p.count, order: p.order, n: this.nodes.put(p.nodes), t: this.tris.put(p.tris), uses: 0 }; this.pieces.set(name, q); return q; }
  repaint(piece, tris) { this.d.queue.writeBuffer(this.tris.buffer, piece.t.at * TRI * 4, tris); }
  drop(piece) { this.list = this.list.filter(x => x.piece !== piece); this.nodes.back(piece.n); this.tris.back(piece.t); this.pieces.delete(piece.name); }
  place(piece, matrix = new THREE.Matrix4(), { car = false, follow = null } = {}) { const b = new THREE.Box3(piece.lo.clone(), piece.hi.clone()), x = { piece, matrix: matrix.clone(), car, follow, box: b, ball: b.getBoundingSphere(new THREE.Sphere()), at: new THREE.Vector3(), on: true }; this.list.push(x); return x; }
  // Which pieces are near enough this picture. Nearest first, so far ones are cut off early
  aim(eye) {
    const near = this.near ||= []; near.length = 0; for (const x of this.list) { if (!x.on) continue; const m = x.follow ? x.follow.matrixWorld : x.matrix; x.m = m; x.at.copy(x.ball.center).applyMatrix4(m); x.d = x.at.distanceTo(eye) - x.ball.radius; if (x.car || x.d < this.reach) near.push(x); }
    near.sort((a, b) => a.d - b.d); this.count = Math.min(MAX, near.length); let own = 0;
    for (let i = 0; i < this.count; i++) { const x = near[i], o = i * PLACE, e = _m.copy(x.m).invert().elements, F = this.F, U = this.U; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) F[o + r * 4 + c] = e[c * 4 + r]; x.piece.lo.toArray(F, o + 12); x.piece.hi.toArray(F, o + 16); U[o + 15] = x.piece.n.at; U[o + 19] = (x.car ? 1 : 0) | x.piece.t.at << 8; if (x.car) own++; }
    this.d.queue.writeBuffer(this.places, 0, this.data, 0, Math.max(1, this.count) * PLACE * 4); this.cars = own;
  }
  // The first three bindings of every ray shader
  entries() { return [this.nodes.buffer, this.tris.buffer, this.places].map((buffer, binding) => ({ binding, resource: { buffer } })); }
}
