// The bones as the shaders see them. Every point of hers is moved once per picture by a compute step, so the depth, shadow and colour passes only read the result.
import * as THREE from 'three/webgpu'; import { screenCoordinate, wgslFn, Fn, storage, uniform, instanceIndex, vertexIndex, vec3, vec4, uvec4, float, uint, normalLocal, positionPrevious, dot, mix } from 'three/tsl';
import { L } from '../shared/level.js';
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1);
export const made = [];                                                   // every list that is only written once from here, index.js throws the page's copies away after the start
export const store = (a, type, n) => { const s = new THREE.StorageBufferAttribute(a, a.length / n); made.push(s); return storage(s, type, n); };
export class Bones {
  constructor(rest) {
    this.rest = rest; this.names = rest.names; this.n = rest.names.length; this.inverse = rest.at.map((p, i) => new THREE.Matrix4().compose(_p.fromArray(p), _q.fromArray(rest.turn[i]), ONE).invert());
    this.data = new Float32Array(this.n * 12); this.attr = new THREE.StorageBufferAttribute(this.data, 4); this.rows = storage(this.attr, 'vec4', this.n * 3).toReadOnly(); this.origin = new THREE.Vector3(); this.now = this.names.map(() => new THREE.Matrix4()); this.jump = uniform(1); this.ix = Object.fromEntries(this.names.map((n, i) => [n, i]));
  }
  // her own standing skeleton, as long as nobody gives one
  stand() { const b = this.names.map(n => { const x = new THREE.Bone(); x.name = n; return x; }), w = this.rest.at.map((p, i) => new THREE.Matrix4().compose(_p.fromArray(p), _q.fromArray(this.rest.turn[i]), ONE)); this.rest.parent.forEach((p, i) => { if (p >= 0) b[p].add(b[i]); _m.copy(w[i]); if (p >= 0) _m.premultiply(w[p].clone().invert()); _m.decompose(b[i].position, b[i].quaternion, b[i].scale); }); return this.take(b[0]); }
  take(root) { this.root = root; this.bones = this.names.map(n => { let f = null; root.traverse(o => { if (o.name === n) f ||= o; }); return f; }); const miss = this.names.filter((n, i) => !this.bones[i]); if (miss.length) console.warn('Her skeleton lacks', miss.join(' ')); this.jump.value = 1; return this; }
  // places relative to the floor point under her, so the numbers stay small far from the middle of the world
  read() {
    const o = this.root; o.updateWorldMatrix(true, true); this.origin.setFromMatrixPosition(o.matrixWorld); const d = this.data;
    for (let i = 0; i < this.n; i++) { const b = this.bones[i]; if (b) this.now[i].copy(b.matrixWorld); else { const p = this.rest.parent[i]; this.now[i].multiplyMatrices(this.now[p], this.local(i, p)); } _m.multiplyMatrices(this.now[i], this.inverse[i]); const e = _m.elements, k = i * 12; for (let r = 0; r < 3; r++) { d[k + r * 4] = e[r]; d[k + r * 4 + 1] = e[r + 4]; d[k + r * 4 + 2] = e[r + 8]; d[k + r * 4 + 3] = e[r + 12] - (r === 0 ? this.origin.x : r === 1 ? this.origin.y : this.origin.z); } }
    if (this.sunk > 0) { const h = this.ix.pelvis * 12, s = this.sunk; for (const i of this.gloves ||= this.names.flatMap((n, i) => n.startsWith('cloth_glove') ? [i] : [])) { const far = this.rest.at[this.gloves[0]][2] - .035; for (let r = 0; r < 3; r++) d[i * 12 + r * 4 + 3] -= d[h + r * 4 + 2] * far * s; } }          // swimming: the gloves go into her hip, else they stand out of the water beside her like something lost
    this.attr.needsUpdate = true;
  }
  local(i, p) { return (this._local ||= [])[i] ||= this.inverse[p].clone().multiply(this.inverse[i].clone().invert()); }
}
export const move = (rows, j, w, p, one) => { const r = [0, 1, 2].map(k => { const row = c => rows.element(j[c].mul(3).add(k)); return row('x').mul(w.x).add(row('y').mul(w.y)).add(row('z').mul(w.z)).add(row('w').mul(w.w)).toVar(); }), v = vec4(p, one); return vec3(dot(r[0], v), dot(r[1], v), dot(r[2], v)); };
// Three.js wants places and normals in every shape, but the shaders here take theirs from the moved points: one for all while playing instead of a list on the card
export const unread = (n, v = 0) => L.film ? new THREE.BufferAttribute(new Float32Array(n * 3).fill(v), 3) : new THREE.InstancedBufferAttribute(new Float32Array(3).fill(v), 3);
// A set of points on the bones. bend(p, n, i) may change the rest place first (folds, breath, face)
export class Points {
  constructor(bones, { position, normal, joints, weights, count }, bend = null) {
    this.n = count ||= position.length / 3; const v4 = (a, fill) => { const o = new Float32Array(count * 4); for (let i = 0; i < count; i++) { o[i * 4] = a[i * 3]; o[i * 4 + 1] = a[i * 3 + 1]; o[i * 4 + 2] = a[i * 3 + 2]; o[i * 4 + 3] = fill; } return o; }, pack = (a) => { const o = new Uint32Array(count); for (let i = 0; i < count; i++) o[i] = (a[i * 4] | a[i * 4 + 1] << 8 | a[i * 4 + 2] << 16 | a[i * 4 + 3] << 24) >>> 0; return o; };
    const P = store(v4(position, 1), 'vec4', 4).toReadOnly(), N = store(v4(normal, 0), 'vec4', 4).toReadOnly(), JW = new Uint32Array(count * 2), a = pack(joints), b = pack(weights); for (let i = 0; i < count; i++) { JW[i * 2] = a[i]; JW[i * 2 + 1] = b[i]; } const K = store(JW, 'uvec2', 2).toReadOnly();
    const mk = () => { const s = new THREE.StorageBufferAttribute(new Float32Array(count * 4), 4); made.push(s); return s; }; this.aNow = mk(); this.aLast = mk(); this.aTurn = mk(); const now = storage(this.aNow, 'vec4', count), last = storage(this.aLast, 'vec4', count), turn = storage(this.aTurn, 'vec4', count);
    this.now = storage(this.aNow, 'vec4', count).toReadOnly(); this.last = storage(this.aLast, 'vec4', count).toReadOnly(); this.turn = storage(this.aTurn, 'vec4', count).toReadOnly();
    this.step = Fn(() => {
      const i = instanceIndex, jw = K.element(i).toVar(), un = u => uvec4(u.bitAnd(255), u.shiftRight(8).bitAnd(255), u.shiftRight(16).bitAnd(255), u.shiftRight(24)), j = un(jw.x).toVar(), w0 = vec4(un(jw.y)).toVar(), w = w0.div(dot(w0, vec4(1))).toVar(), p = P.element(i).xyz.toVar(), n = N.element(i).xyz.toVar(); if (bend) bend(p, n, i);
      const q = move(bones.rows, j, w, p, 1).toVar(), old = now.element(i).toVar(); last.element(i).assign(bones.jump.greaterThan(.5).select(vec4(q, 1), old)); now.element(i).assign(vec4(q, 1)); turn.element(i).assign(vec4(move(bones.rows, j, w, n, 0).normalize(), 0));
    })().compute(count);
  }
  // lets a material read the moved points
  // inset: how far the shape that throws the shadow lies inside, so round parts do not get stripes from their own facets
  dress(material, inset = 0) { if (inset) material.castShadowPositionNode = Fn(() => this.now.element(vertexIndex).xyz.sub(this.turn.element(vertexIndex).xyz.mul(inset)))(); material.positionNode = Fn(b => { if (b.needsPreviousData()) positionPrevious.assign(this.last.element(vertexIndex).xyz); normalLocal.assign(this.turn.element(vertexIndex).xyz); return this.now.element(vertexIndex).xyz; })(); return material; }
  shape(index, uv, extra = {}) { const g = new THREE.BufferGeometry(); g.setAttribute('position', unread(this.n)); g.setAttribute('normal', unread(this.n, 1));  /* never read, but without it three shades every facet flat */ if (uv) g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); for (const k in extra) g.setAttribute(k, extra[k]); g.setIndex(new THREE.BufferAttribute(index, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .8, 0), 2.2); return g; }
}
// Sun and leaf shade come with noise that differs from pixel to pixel. On smooth skin one sees it as dots as soon as she moves. This takes the middle of each block of 2 x 2 pixels, from the differences the card has anyway
// (dpdxFine, not dpdx: the plain one is measured once per block and leaves half of the noise in)
const four = wgslFn(`fn four(v: vec3f, at: vec2f) -> vec3f { let s = .5 - step(vec2f(.5), fract(at * .5)); let h = v + dpdxFine(v) * s.x; return max(h + dpdyFine(h) * s.y, vec3f(0.)); }`);
export const calm4 = c => four(vec3(c), screenCoordinate.xy).toVar();
// The contact shade of the light part is measured at half size, on her small round shapes it comes out as dark steps. Her own sheets already hold the small corners, so only a share of it counts
export const faint = (ao, film) => mix(float(1), float(ao), film ? .22 : .40);
