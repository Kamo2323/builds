// Crowns out of the picture: trees behind the camera that only the sun sees. They lay broken leaf shade over the road, as a lamp man hangs a cut out board before his lamp. They stand up the sun's way, so the shade falls where it is wanted under any sun.
//   const s = new ShadeTrees(ctx, light); s.over([x, y, z], 4.2, { height: 11, seed: 3 }); s.done();     over: middle of the shade on the ground, radius of the crown in metres
import * as THREE from 'three/webgpu'; import { vec3, vec4, normalWorld } from 'three/tsl'; import { AXIS } from './wgsl.js';
const L = new THREE.Vector3(...AXIS.L), rnd = seed => { let x = (seed * 48271 + 11) % 2147483647; const r = () => (x = x * 16807 % 2147483647) / 2147483647; r(); r(); return r; };
// a twig with nine leaves, 45 cm long
function twig() {
  const P = [], I = [], r = rnd(5), A = new THREE.Vector3(), B = new THREE.Vector3(), N = new THREE.Vector3(), leaf = (at, dir, len, wide) => { N.set(r() - .5, 1.4, r() - .5).normalize(); B.crossVectors(dir, N).normalize().multiplyScalar(wide / 2); const n = P.length / 3; for (const [a, b] of [[0, 0], [.35, 1], [.72, .8], [1, 0], [.72, -.8], [.35, -1]]) P.push(...A.copy(at).addScaledVector(dir, a * len).addScaledVector(B, b).toArray()); I.push(n, n + 1, n + 5, n + 1, n + 2, n + 5, n + 2, n + 4, n + 5, n + 2, n + 3, n + 4); };
  for (let i = 0; i < 9; i++) { const t = i / 8, a = i * 2.4 + r(), at = new THREE.Vector3(t * .34 - .17, (r() - .5) * .10, (r() - .5) * .08), dir = new THREE.Vector3(.35 + t * .7, (r() - .6) * .7, Math.sin(a) * .9).normalize(); leaf(at, dir, .11 + r() * .05, .052 + r() * .02); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); return g;
}
export class ShadeTrees {
  constructor(ctx, light) { Object.assign(this, { ctx, light }); this.leaves = []; this.limbs = []; this.group = new THREE.Group(); this.group.name = 'crowns out of the picture'; light.leaves.scene.add(this.group); }
  over(at, R, { height = 11, seed = 1, clumps = Math.round(R * R * .75), dense = 1 } = {}) {
    const r = rnd(seed), t = height / L.y, c = new THREE.Vector3(...at).addScaledVector(L, t), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(), p = new THREE.Vector3(), foot = c.clone().setY(c.y - R * .55), up = new THREE.Vector3(0, 1, 0), d = new THREE.Vector3();
    for (let k = 0; k < clumps; k++) {
      const a = k * 2.399963 + r() * .9, w = Math.sqrt((k + .3 + r() * .5) / clumps) * R, m = new THREE.Vector3(c.x + Math.cos(a) * w, c.y + (1 - w * w / R / R) * R * .32 + (r() - .5) * R * .25, c.z + Math.sin(a) * w), rad = .75 + r() * .75, n = Math.round(rad * rad * 58 * dense);
      d.copy(m).sub(foot); const len = d.length(); if (k % 4 === 1) this.limbs.push(new THREE.Matrix4().compose(p.copy(foot).addScaledVector(d, .5), q.setFromUnitVectors(up, d.normalize()), s.set(.035 + .03 * r(), len, .035)));
      for (let i = 0; i < n; i++) { const h = r() * 2 - 1, b = r() * 6.2832, o = Math.cbrt(r()) * rad, f = Math.sqrt(1 - h * h); p.set(m.x + Math.cos(b) * f * o * 1.15, m.y + h * o * .5, m.z + Math.sin(b) * f * o * 1.15); q.setFromEuler(e.set((r() - .5) * 1.1, r() * 6.2832, (r() - .5) * 1.1)); const z = .85 + r() * .5; this.leaves.push(new THREE.Matrix4().compose(p, q, s.set(z, z, z))); }
    } return this;
  }
  // a whole road at once. at(s) gives { p, r }: place and direction to the right. Groups of two or three crowns, then 12 to 25 m of open sun, now and then one whose shade falls on the wall to the left (wall: how far left of the middle its foot stands)
  along(at, from, to, { seed = 5, half = 5, wall = 0 } = {}) {
    const r = rnd(seed); let i = 0; for (let s = from + 4; s < to; s += 13 + r() * 12) for (let n = 2 + (r() < .4), k = 0; k < n && s < to; k++, i++) { const f = at(s), d = (k % 2 ? -.4 : .5) * half * (.6 + r() * .7); this.over([0, 1, 2].map(q => f.p[q] + f.r[q] * d), half * (.8 + r() * .24), { height: 8 + r() * 3.5, seed: seed + i }); s += 7 + r() * 2; if (wall && k === n - 1) { const g = at(s + 4); this.over([0, 1, 2].map(q => g.p[q] - g.r[q] * (wall + 4)), half * .8, { height: 9 + r() * 2, seed: seed + 400 + i }); } }
    return this;
  }
  done() {
    const kinds = {}, put = (geo, list, tint) => { const o = new THREE.InstancedMesh(geo, this.ctx.film ? this.light.leaves.material(vec3(...tint)) : kinds[tint] ||= this.light.leaves.material(vec3(...tint)), list.length); list.forEach((m, i) => o.setMatrixAt(i, m)); o.instanceMatrix.needsUpdate = true; if (this.ctx.film) o.frustumCulled = false; else o.computeBoundingSphere(); this.group.add(o); return o; };
    // playing: in pieces of about 40 m, so a ring of leaf shade draws only the crowns it can see (all together 1.3 million triangles, before in every ring, also a kilometre away)
    if (!this.ctx.film) { const by = new Map(), twigs = twig(), limb = new THREE.CylinderGeometry(.6, 1, 1, 6, 1); for (const [k, l] of [this.leaves, this.limbs].entries()) for (const m of l) { const e = m.elements, id = Math.round(e[12] / 40) + '|' + Math.round(e[14] / 40) + '|' + k; if (!by.has(id)) by.set(id, []); by.get(id).push(m); } this.meshes = [...by].map(([id, l]) => id.endsWith('0') ? put(twigs, l, [.05, .085, .012]) : put(limb, l, [.001, .001, .001])); this.light.leaves.warm = Object.values(kinds).map(m => this.meshes.find(o => o.material === m)); for (const o of this.light.leaves.warm) o.frustumCulled = false; /* one piece of each kind is drawn wherever it stands until the start is over, else its shader is made in the first second of play when no crown is near (324 ms on his Mac's level) */ this.count = this.leaves.length; this.leaves = this.limbs = null; return this; }
    this.meshes = [put(twig(), this.leaves, [.05, .085, .012]), put(new THREE.CylinderGeometry(.6, 1, 1, 6, 1), this.limbs, [.001, .001, .001])]; this.count = this.leaves.length; this.leaves = this.limbs = null; return this;
  }
  // The car's paint sees these crowns too (film): dark leaves with sharp bright sky between them glide over the deck. real: what the paint mirrors, { scene, hide() }
  mirrored(real) {
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), face = normalWorld.dot(vec3(...AXIS.L)).abs().mul(.75).add(.10), g = new THREE.Group(), was = real.hide; m.name = 'crowns in the paint'; m.colorNode = vec4(this.light.sunColour.mul(vec3(.050, .082, .016)).mul(face).div(Math.PI), 1);
    for (const o of this.meshes) { if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals(); const c = new THREE.InstancedMesh(o.geometry, m, o.count); c.instanceMatrix = o.instanceMatrix; c.frustumCulled = false; c.castShadow = c.receiveShadow = false; g.add(c); }
    g.name = 'crowns in the paint'; g.visible = false; real.scene.add(g); real.hide = () => { const back = was(); g.visible = this.seen !== false; return () => { g.visible = false; back(); }; }; return this.inPaint = g;
  }
}
