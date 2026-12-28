// World pack: shapes that are already cut into clusters, so nothing is cut while the game runs. Made by blender/concrete/cut.mjs, layout in docs/concrete.md.
//   const pack = await loadPack('/concrete/corner.grp'); const pipe = ready(renderer.drawingPipeline); for (const m of meshes(pack, materials, pipe)) group.add(m);
import * as THREE from 'three/webgpu'; import { storage, uniform, uniformArray, vec2 } from 'three/tsl'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
export const Q = { pos: 4096, st: 2048, side: 1024, brk: 8192 }, REC = 36, STRIDE = 4;     // whole numbers per metre, bytes per point in the file, vec4 per point on the card
export function readHead(buf) { const u = new Uint32Array(buf, 0, 2); if (u[0] !== 0x31505247) throw new Error('not a pack'); return { head: JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, u[1]))), base: 8 + u[1] }; }
export async function loadPack(url) {
  await MeshoptDecoder.ready; const r = await fetch(url); if (!r.ok) throw new Error('missing ' + url); const buf = await r.arrayBuffer(), { head, base } = readHead(buf), at = (o, n) => new Uint8Array(buf, base + o, n), pieces = {};
  for (const p of head.pieces) {
    const raw = new Uint8Array(p.points * REC); MeshoptDecoder.decodeVertexBuffer(raw, p.points, REC, at(...p.vtx)); const index = new Uint32Array(p.clusters * 192); MeshoptDecoder.decodeIndexBuffer(new Uint8Array(index.buffer), index.length, 4, at(...p.idx));
    const i32 = new Int32Array(raw.buffer), i16 = new Int16Array(raw.buffer), u16 = new Uint16Array(raw.buffer), a = new Float32Array(p.points * STRIDE * 4);
    for (let k = 0; k < p.points; k++) {
      const d = k * 9, h = k * 18, o = k * 16; let x = i16[h + 6] / 32767, y = i16[h + 7] / 32767; const z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (t < 0 ? -1 : 1); y = (1 - Math.abs(t)) * (y < 0 ? -1 : 1); } const l = 1 / Math.hypot(x, y, z);
      a[o] = i32[d] / Q.pos; a[o + 1] = i32[d + 1] / Q.pos; a[o + 2] = i32[d + 2] / Q.pos; a[o + 3] = i32[d + 4] / Q.st; a[o + 4] = x * l; a[o + 5] = y * l; a[o + 6] = z * l; a[o + 7] = i32[d + 5] / Q.st;
      a[o + 8] = u16[h + 12] / 65535; a[o + 9] = u16[h + 13] / 65535; a[o + 12] = i16[h + 14] / Q.side; a[o + 13] = i16[h + 15] / Q.side; a[o + 14] = i16[h + 16] / Q.side; a[o + 15] = i16[h + 17] / Q.brk;
    }
    pieces[p.name] = { ...p, vertexArray: a, indexArray: index, chunkArray: new Float32Array(buf.slice(base + p.chk[0], base + p.chk[0] + p.chk[1])) };
  }
  return { pieces, places: head.places || [], info: head.info || {}, bytes: buf.byteLength };
}
const swz = (n, k) => k === 1 ? n.x : k === 2 ? n.xy : k === 3 ? n.xyz : n;
function clustersOf(p, geometry) {                                        // the same object createMeshlets() returns in r188, filled from the file
  const vb = storage(new THREE.StorageBufferAttribute(p.vertexArray, 4), 'vec4').toReadOnly(), stride = uniform(STRIDE, 'uint'), el = (v, o) => vb.element(v.mul(stride).add(o)), cb = storage(new THREE.StorageBufferAttribute(p.chunkArray, 4), 'vec4').toReadOnly(), lodOffsets = Array.from({ length: 6 }, (_, i) => new THREE.Vector4(...(p.lods[i] || [0, 0, 0, 0]))), attributes = new Map([['uv1', { offset: 2, itemSize: 2 }], ['sp', { offset: 3, itemSize: 4 }]]), inst = ['iA', 'lmRect'].map(name => ({ name, itemSize: 4 }));
  return { position: v => el(v, 0).xyz, normal: v => el(v, 1).xyz, uv: v => vec2(el(v, 0).w, el(v, 1).w), hasAttribute: n => attributes.has(n), attribute: (n, v) => swz(el(v, attributes.get(n).offset), attributes.get(n).itemSize), indexBuffer: storage(new THREE.StorageBufferAttribute(p.indexArray, 1), 'uint').toReadOnly(), chunkBounds: c => cb.element(c.mul(5)), chunkCone: c => cb.element(c.mul(5).add(1)), chunkArray: p.chunkArray, chunkCount: p.clusters, lodOffsets: uniformArray(lodOffsets, 'vec4'), lodOffsetValues: lodOffsets, lodTriangleEnds: p.ends, lodCount: p.lods.length, hierarchy: p.tree, maxChunks: p.tree ? p.clusters : p.lods[0][1] / 64, instancedAttributes: inst, vertexArray: p.vertexArray, stride: STRIDE, indexArray: p.indexArray, attributeLayout: attributes, layoutKey: 'uv1:2,sp:4|iA:4,lmRect:4', geometry, boundingSphere: geometry.boundingSphere, boundingBox: geometry.boundingBox };
}
export function geometryOf(p, full = false) {                             // full: also a plain index of the finest level, for passes outside the cluster renderer (cube pictures)
  const g = new THREE.BufferGeometry(), ib = new THREE.InterleavedBuffer(p.vertexArray, STRIDE * 4), A = (n, k, o) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(ib, k, o)); A('position', 3, 0); A('normal', 3, 4); A('uv1', 2, 8); A('sp', 4, 12);
  if (full) { const n = p.points, uv = new Float32Array(n * 2); for (let i = 0; i < n; i++) { uv[i * 2] = p.vertexArray[i * 16 + 3]; uv[i * 2 + 1] = p.vertexArray[i * 16 + 7]; } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); const c = p.chunkArray, out = []; for (let k = 0; k < p.clusters; k++) if (p.tree ? c[k * 20 + 16] <= 0 : k < p.lods[0][1] / 64) for (let t = 0; t < 64; t++) { const o = (k * 64 + t) * 3, a = p.indexArray[o], b = p.indexArray[o + 1], d = p.indexArray[o + 2]; if (a !== b && b !== d && a !== d) out.push(a, b, d); } g.setIndex(out); }
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...p.ball), p.ball[3]); g.boundingBox = new THREE.Box3(new THREE.Vector3(...p.box), new THREE.Vector3(...p.box.slice(3))); return g;
}
// Teaches a MeshletDrawingPipeline to take ready clusters instead of cutting them.
export function ready(pipeline) { if (pipeline && !pipeline.fromPack) { const old = pipeline._getClusters.bind(pipeline); pipeline.fromPack = true; pipeline._getClusters = (geometry, group = null, prepare = false) => { if (group === null && geometry.userData.clusters && !pipeline._clusters.has(geometry)) { pipeline._updateGeometry(geometry); pipeline._clusters.set(geometry, geometry.userData.clusters()); if (!geometry.hasEventListener('dispose', pipeline._onGeometryDispose)) geometry.addEventListener('dispose', pipeline._onGeometryDispose); } return old(geometry, group, prepare); }; } return pipeline; }
// One InstancedMesh per piece and material. places: [{ piece, mat, at: [12 numbers row by row, iA 4, lmRect 4] ... }]
export function* meshes(pack, materials, { full = false, filter = null } = {}) {
  const M = new THREE.Matrix4();
  for (const pl of pack.places) {
    if (filter && !filter(pl)) continue; const p = pack.pieces[pl.piece], mat = materials[pl.mat]; if (!p || !mat) { console.warn('no shape or material for', pl.piece, pl.mat); continue; }
    const n = pl.at.length / 20, g = geometryOf(p, full), a = new Float32Array(n * 4), l = new Float32Array(n * 4), m = new THREE.InstancedMesh(g, mat, n); g.userData.clusters = () => clustersOf(p, g);
    for (let i = 0; i < n; i++) { const o = i * 20, t = pl.at; M.set(t[o], t[o + 1], t[o + 2], t[o + 3], t[o + 4], t[o + 5], t[o + 6], t[o + 7], t[o + 8], t[o + 9], t[o + 10], t[o + 11], 0, 0, 0, 1); m.setMatrixAt(i, M); for (let k = 0; k < 4; k++) { a[i * 4 + k] = t[o + 12 + k]; l[i * 4 + k] = t[o + 16 + k]; } }
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('lmRect', new THREE.InstancedBufferAttribute(l, 4)); m.name = pl.piece; m.castShadow = pl.mat !== 'road'; m.receiveShadow = true; m.matrixAutoUpdate = false; yield m;
  }
}
