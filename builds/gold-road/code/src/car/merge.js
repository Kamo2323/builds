// Playing: the car drew 1,143 times a picture and cost the processor 17 ms. Everything that never moves against its neighbour becomes one mesh per surface.
//   const r = merge(group, [f, g, ...])     f, g: move everything that can move; the last one puts it back. Returns { before, after, movers }
import * as THREE from 'three/webgpu'; import { rides } from '../shared/material.js';
const HOME = /titanium|wheel|rubber|disc|lamp|door glass|cabin (leather|hide)/;                                                     // surfaces drawn from their own middle: only merged where nothing has to be shifted
const SHADOW = /^(paint|forged|splitter|rubber|wheel face|wheel dark|black|gloss black|panel)$/;
export function merge(group, moves, { drop = [], shadows = true, freeze = null } = {}) {
  for (const o of drop) o?.removeFromParent(); const all = [], was = new Map(), movers = new Set(), toggles = new Set(); group.traverse(o => { all.push(o); o.updateMatrix(); was.set(o, [o.matrix.clone(), o.visible]); });
  for (const f of moves) { f(); for (const o of all) { if (o === group) continue; if (o.matrixAutoUpdate) o.updateMatrix(); const [m, v] = was.get(o); if (o.matrix.elements.some((x, i) => Math.abs(x - m.elements[i]) > 1e-5) && !freeze?.test(o.name)) movers.add(o); if (o.visible !== v) toggles.add(o); } }
  const host = o => { let x = o; while (x && x !== group && !movers.has(x) && !toggles.has(x)) x = x.parent; return x || group; }, seen = o => { for (let x = o, h = host(o); x && x !== h; x = x.parent) if (!x.visible) return false; return true; };
  group.updateMatrixWorld(true); const bins = new Map(), inv = new THREE.Matrix4(), rel = new THREE.Matrix4(); let before = 0;
  for (const o of all) {
    if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || Array.isArray(o.material)) continue; before++; if (!seen(o)) { o.removeFromParent(); continue; } const h = host(o); if (h === o) { o.castShadow = shadows && o.castShadow && SHADOW.test(o.material.name); continue; } inv.copy(h.matrixWorld).invert(); rel.multiplyMatrices(inv, o.matrixWorld); const A = o.geometry.attributes, sign = Object.keys(A).sort().map(k => k + A[k].itemSize).join(), own = HOME.test(o.material.name) && rel.elements.some((x, i) => Math.abs(x - (i % 5 ? 0 : 1)) > 1e-4), key = [h.uuid, o.material.uuid, sign, o.renderOrder, own ? o.uuid : ''].join('|');
    if (!bins.has(key)) bins.set(key, { h, own, list: [] }); bins.get(key).list.push([o, rel.clone()]);
  }
  const p = new THREE.Vector3(), nm = new THREE.Matrix3(); let after = 0;
  for (const { h, own, list } of bins.values()) {
    after++; const first = list[0][0], cast = shadows && list.some(([o]) => o.castShadow) && SHADOW.test(first.material.name) && !/^cabin/.test(first.material.name); if (own || list.length === 1) { first.castShadow = cast; continue; }
    const A = first.geometry.attributes, n = list.reduce((s, [o]) => s + o.geometry.attributes.position.count, 0), out = {}, idx = []; for (const k in A) out[k] = new Float32Array(n * A[k].itemSize); let at = 0;
    for (const [o, m] of list) { const g = o.geometry, c = g.attributes.position.count, flip = m.determinant() < 0; nm.getNormalMatrix(m);
      for (const k in A) { const a = g.attributes[k], z = a.itemSize, q = out[k]; for (let i = 0; i < c; i++) { const w = (at + i) * z; if (k === 'position' || k === 'normal' || k === 'open' || k === 'tangent') { p.set(a.getX(i), a.getY(i), a.getZ(i)); if (k === 'position') p.applyMatrix4(m); else p.applyMatrix3(nm).normalize(); q[w] = p.x; q[w + 1] = p.y; q[w + 2] = p.z; if (z > 3) q[w + 3] = a.getW(i); } else for (let j = 0; j < z; j++) q[w + j] = a.getComponent(i, j); } }
      const I = g.index, N = I ? I.count : c; for (let i = 0; i < N; i += 3) { const x = I ? I.getX(i) : i, y = I ? I.getX(i + 1) : i + 1, z = I ? I.getX(i + 2) : i + 2; idx.push(at + x, at + (flip ? z : y), at + (flip ? y : z)); } at += c; }
    const g = new THREE.BufferGeometry(); for (const k in A) g.setAttribute(k, new THREE.BufferAttribute(out[k], A[k].itemSize)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1)); g.computeBoundingSphere();
    const M = new THREE.Mesh(g, first.material); M.name = 'all ' + first.material.name; M.castShadow = cast; M.receiveShadow = first.receiveShadow; M.renderOrder = first.renderOrder; Object.assign(M.userData, first.userData); for (const [o] of list) { if (o.children.length) { const q = new THREE.Group(); q.name = o.name; q.position.copy(o.position); q.quaternion.copy(o.quaternion); q.scale.copy(o.scale); q.add(...o.children); o.parent.add(q); } o.removeFromParent(); } h.add(M); if (h !== group) rides(M, group);
  }
  const by = {}; for (const { h } of bins.values()) by[h.name] = (by[h.name] || 0) + 1; return { before, after, movers: [...movers].map(o => o.name), by };
}
