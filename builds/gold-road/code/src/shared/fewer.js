// Fewer things to draw. join(geometries) makes one out of many with the same attributes. cells(list, size, at) sorts a list into squares of the ground.
import * as THREE from 'three/webgpu';
export function join(list) {
  if (list.length === 1) return list[0]; const first = list[0], g = new THREE.BufferGeometry(); let nv = 0, ni = 0; for (const q of list) { nv += q.attributes.position.count; ni += q.index ? q.index.count : q.attributes.position.count; }
  for (const k in first.attributes) { const a = first.attributes[k], n = a.itemSize, out = new a.array.constructor(nv * n); let v = 0; for (const q of list) { const b = q.attributes[k]; out.set(b.array.length === b.count * n ? b.array : b.array.subarray(0, b.count * n), v * n); v += b.count; } g.setAttribute(k, new THREE.BufferAttribute(out, n, a.normalized)); }
  const I = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni); let v = 0, k = 0; for (const q of list) { const n = q.attributes.position.count; if (q.index) { const x = q.index.array, m = q.index.count; for (let i = 0; i < m; i++) I[k++] = x[i] + v; } else for (let i = 0; i < n; i++) I[k++] = v + i; v += n; }
  g.setIndex(new THREE.BufferAttribute(I, 1)); g.computeBoundingSphere(); return g;
}
// another level of detail: the points of base (made by join from the same order), only the indices of list
export function level(base, list) { if (list.length === 1) return list[0]; const g = new THREE.BufferGeometry(), nv = base.attributes.position.count, I = new (nv > 65535 ? Uint32Array : Uint16Array)(list.reduce((a, q) => a + q.index.count, 0)); let v = 0, k = 0; for (const a in base.attributes) g.setAttribute(a, base.attributes[a]); for (const q of list) { const x = q.index.array; for (let i = 0; i < q.index.count; i++) I[k++] = x[i] + v; v += q.attributes.position.count; } g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = base.boundingSphere; return g; }
export function cells(list, size, at) { const m = new Map(); for (const q of list) { const p = at(q), k = Math.floor(p[0] / size) + '|' + Math.floor(p[2] / size); if (!m.has(k)) m.set(k, []); m.get(k).push(q); } return [...m.values()]; }
export const mid = g => { if (!g.boundingSphere) g.computeBoundingSphere(); const c = g.boundingSphere.center; return [c.x, c.y, c.z]; };
// how far the eye is from the outside of a thing's ball
export const away = (eye, o) => { const s = o.geometry.boundingSphere; return eye.distanceTo(s.center) - s.radius; };
