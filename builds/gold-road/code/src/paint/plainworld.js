// What the paint mirrors while playing: not the real scene (18 ms a face), but the plain slabs of the lap with a flower pattern (simple.js), the towers as blocks with windows and the real shade crowns. About 1 ms.
//   plainWorld(P, { towers: map.towers, trees: light.trees, solid: decks and pillars (src/world/mirror.js), hung: lanterns (src/effects/hang.js), leaves: () => bunches of the trees beside the lap (src/world/crowns.js, paint) })     only drawn into the live cube, the rays read them from there
import * as THREE from 'three/webgpu'; import { Fn, float, vec3, vec4, attribute, varying, positionGeometry, normalGeometry, normalWorld, positionWorld, cameraPosition, length, max, dot } from 'three/tsl';
import { bunch } from '../world/crowns.js'; import { geometryOf } from './simple.js'; import { KIND } from './trace.js'; import { AXIS } from '../light/wgsl.js';
export function towerSlabs(towers) {
  const P = [], C = [], K = [], tone = i => { const v = .16 + .16 * Math.abs(Math.sin(i * 7.31)); return [v * 1.04, v, v * .93]; };
  towers.forEach((t, i) => { let o = t.outline; if (!o || o.length < 3) return; let a = 0; o.forEach((p, k) => { const q = o[(k + 1) % o.length]; a += p[0] * q[1] - q[0] * p[1]; }); if (a > 0) o = [...o].reverse(); const c = tone(i), tri = (...v) => { for (const p of v) { P.push(...p); C.push(...c); } K.push(KIND.facade); };
    for (let k = 0; k < o.length; k++) { const p = o[k], q = o[(k + 1) % o.length], A = [p[0], t.foot, p[1]], B = [q[0], t.foot, q[1]], D = [q[0], t.top, q[1]], E = [p[0], t.top, p[1]]; tri(A, B, D); tri(A, D, E); } });
  return { positions: new Float32Array(P), colour: new Float32Array(C), kind: new Uint8Array(K) };
}
export function plainWorld(P, { towers = null, trees = null, solid = null, hung = null, leaves = null } = {}) {
  const add = o => { o.frustumCulled = false; P.cube.scene.add(o); return o; };
  if (towers?.length) { const d = towerSlabs(towers); if (d.positions.length) add(new THREE.Mesh(geometryOf(d), P.simple)).name = 'towers in the paint'; }
  if (solid?.positions.length) add(new THREE.Mesh(geometryOf(solid), P.simple)).name = 'decks in the paint';
  if (hung?.length) add(lanterns(hung)).name = 'lanterns in the paint';
  if (trees?.meshes?.length) crowns(P, trees.meshes, add);
  if (leaves) bunches(P, leaves, add);
}
// The trees beside the road, red, orange, yellow and green, as the paint shows them in flank, pillars and side windows: the bunches of the far crowns within ROUND metres as four large leaves, at most MOST of them: where more stand (up to 12,700 at 2,020 m) the far ones become fewer and larger. Filled again when the car has gone 4 m
const ROUND = 60, MOST = 5000;
function bunches(P, list, add) {
  const one = bunch(4, 7, 1.45), g = new THREE.InstancedBufferGeometry(), A = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4), C = new THREE.InstancedBufferAttribute(new Uint8Array(MOST * 4), 4, true); for (const a of [A, C]) a.setUsage(THREE.DynamicDrawUsage); A.name = 'bunches in the paint';
  g.setAttribute('position', new THREE.BufferAttribute(one.P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(one.N, 3)); g.setIndex(new THREE.BufferAttribute(one.I, 1)); g.setAttribute('pA', A); g.setAttribute('pC', C); g.instanceCount = 1; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), a = attribute('pA', 'vec4'), c = attribute('pC', 'vec4'), vC = varying(vec4(0), 'pcol'), vN = varying(vec3(0), 'pdir'); m.name = 'trees in the plain mirror'; m.lights = false; m.fog = false;
  m.positionNode = Fn(() => { const w = a.x.mul(3.1).add(a.y.mul(5.3)).add(a.z.mul(1.7)).toVar(), k = w.cos(), s = w.sin(), turn = v => vec3(v.x.mul(k).sub(v.z.mul(s)), v.y, v.x.mul(s).add(v.z.mul(k))); vC.assign(vec4(c.rgb.mul(c.rgb).mul(w.fract().mul(.6).add(.7)), c.w)); vN.assign(turn(normalGeometry)); return a.xyz.add(turn(positionGeometry).mul(a.w)); })();
  m.outputNode = Fn(() => { const n = vN.normalize().toVar(), way = positionWorld.sub(cameraPosition), s = dot(n, vec3(...AXIS.L)), sun = P.light.sunColour.mul(vC.w).mul(max(s, 0).add(max(s.negate(), 0).mul(.55)).add(.12)), fill = P.light.points.at(positionWorld, vec3(0, 1, 0)).mul(.8); return vec4(vC.rgb.mul(sun.add(fill)).div(Math.PI).mul(P.under(positionWorld)), length(way)); })();
  const o = add(new THREE.Mesh(g, m)), last = new THREE.Vector3(1e9, 0, 0), bins = new Uint32Array(16); o.name = 'trees in the paint'; o.matrixAutoUpdate = false;
  const was = P.cube.before; P.cube.before = eye => {
    was?.(eye); const own = list(); if (!own || last.distanceTo(eye) < 4) return; last.copy(eye); bins.fill(0); const close = own.filter(q => Math.hypot(q.x - eye.x, q.z - eye.z) - q.r < ROUND), step = ROUND * ROUND / 16; let n = 0;
    for (const q of close) for (let i = 0; i < q.n; i++) { const x = q.A[i * 4] - eye.x, z = q.A[i * 4 + 2] - eye.z, d = x * x + z * z; if (d < ROUND * ROUND) bins[d / step | 0]++; } let full = 16; for (; full > .5; full -= .5) { let s = 0; for (let b = 0; b < 16; b++) s += bins[b] * Math.min(1, full / (b + .5)); if (s <= MOST) break; } full *= step;
    for (const q of close) for (let i = 0; i < q.n; i++) { const k = i * 4, x = q.A[k] - eye.x, z = q.A[k + 2] - eye.z, d = x * x + z * z; if (d >= ROUND * ROUND || n >= MOST) continue; const share = Math.min(1, full / Math.max(d, step / 2)); if (share < 1 && i * .618034 % 1 > share) continue; for (let j = 0; j < 4; j++) { A.array[n * 4 + j] = q.A[k + j]; C.array[n * 4 + j] = q.C[k + j]; } if (share < 1) A.array[n * 4 + 3] /= Math.sqrt(Math.max(share, .25)); n++; }
    o.visible = n > 0 || P.warm > 0; g.instanceCount = Math.max(1, n); if (n) for (const b of [A, C]) { b.clearUpdateRanges(); b.addUpdateRange(0, n * 4); b.needsUpdate = true; } };
  P.trees = o;
}
// Lanterns as small lights of eight faces: red dots that glide over the bonnet under the plaza
function lanterns(list) {
  const P = [], C = []; for (const l of list) { if (l.k.name && !/lantern/.test(l.k.name)) continue; const [x, y, z] = l.at, r = .17 * l.size, p = [[r, 0, 0], [0, 0, r], [-r, 0, 0], [0, 0, -r]].map(v => [x + v[0], y - .2, z + v[2]]), hi = [x, y - .2 + r * 1.2, z], lo = [x, y - .2 - r * 1.2, z]; for (let i = 0; i < 4; i++) { const a = p[i], b = p[(i + 1) % 4]; P.push(...hi, ...b, ...a, ...lo, ...a, ...b); for (let k = 0; k < 6; k++) C.push(...l.tint.map(v => v * l.glow)); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('col', new THREE.Float32BufferAttribute(C, 3)); const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); m.name = 'lanterns in the plain mirror'; m.lights = false; m.fog = false; m.outputNode = vec4(attribute('col', 'vec3'), length(positionWorld.sub(cameraPosition))); return new THREE.Mesh(g, m);
}
// The crowns that shade the road, seen from below in the bonnet and the roof: 35,000 twigs, 1.3 million triangles. Here only the twigs near the car, each leaf two triangles, further away three larger leaves a twig. The lists are filled again when the car has gone 4 m
const NEAR = 16, FAR = 80;
function crowns(P, meshes, add) {
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); m.name = 'crowns in the plain mirror'; m.lights = false; m.fog = false; const face = normalWorld.dot(vec3(...AXIS.L)).abs().mul(.75).add(.10); m.outputNode = vec4(P.light.sunColour.mul(vec3(.050, .082, .016)).mul(face).div(Math.PI), length(positionWorld.sub(cameraPosition)));
  const isTwig = o => o.geometry.index?.count === 108, twig = meshes.find(isTwig)?.geometry, limb = meshes.find(o => !isTwig(o))?.geometry, own = [], v = new THREE.Vector3(); if (!twig) return;
  // a leaf of the twig has six points (foot, two, tip, two): four of them make two triangles. big: every third leaf, larger
  const leaves = big => { const A = twig.attributes.position, p = []; for (let l = 0; l < 9; l += big ? 3 : 1) { const q = [0, 1, 3, 5].map(k => new THREE.Vector3().fromBufferAttribute(A, l * 6 + k)), c = q[0].clone().add(q[2]).multiplyScalar(.5); if (big) for (const x of q) x.sub(c).multiplyScalar(1.75).add(c); for (const k of [0, 1, 3, 1, 2, 3]) p.push(...q[k].toArray()); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.computeVertexNormals(); return g; };
  for (const o of meshes) { const a = o.instanceMatrix.array, n = o.count, lo = new THREE.Vector3(1e9, 1e9, 1e9), hi = lo.clone().negate(); for (let i = 0; i < n; i++) { v.set(a[i * 16 + 12], a[i * 16 + 13], a[i * 16 + 14]); lo.min(v); hi.max(v); } own.push({ a, n, limb: !isTwig(o), c: lo.clone().add(hi).multiplyScalar(.5), r: lo.distanceTo(hi) / 2 }); }
  const room = (g, n, name) => { const o = new THREE.InstancedMesh(g, m, n); o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.name = name; o.count = 1; return add(o); }, near = room(leaves(false), 6000, 'near crowns in the paint'), far = room(leaves(true), 16000, 'far crowns in the paint'), limbs = limb && room(limb, Math.max(1, own.filter(o => o.limb).reduce((s, o) => s + o.n, 0)), 'limbs in the paint'), last = new THREE.Vector3(1e9, 0, 0); if (limb && !limb.attributes.normal) limb.computeVertexNormals();
  const was = P.cube.before; P.cube.before = eye => {
    was?.(eye); if (last.distanceTo(eye) < 4) return; last.copy(eye); let n = 0, f = 0, l = 0; const N = near.instanceMatrix.array, F = far.instanceMatrix.array, B = limbs?.instanceMatrix.array;
    for (const o of own) { const d = Math.hypot(o.c.x - eye.x, o.c.z - eye.z) - o.r; if (d > FAR) continue; if (o.limb) { B.set(o.a.subarray(0, o.n * 16), l * 16); l += o.n; continue; } for (let i = 0; i < o.n; i++) { const k = i * 16, x = o.a[k + 12] - eye.x, z = o.a[k + 14] - eye.z, q = x * x + z * z; if (q > FAR * FAR) continue; if (q < NEAR * NEAR && n < 6000) { for (let j = 0; j < 16; j++) N[n * 16 + j] = o.a[k + j]; n++; } else if (f < 16000) { for (let j = 0; j < 16; j++) F[f * 16 + j] = o.a[k + j]; f++; } } }
    for (const [o, c] of [[near, n], [far, f], [limbs, l]]) if (o) { o.visible = c > 0 || P.warm > 0; o.count = Math.max(1, c); if (c) { const a = o.instanceMatrix; a.clearUpdateRanges(); a.addUpdateRange(0, c * 16); a.needsUpdate = true; } } };
}
// The hedge along the rail is a low band in the slabs; the real one is fuller and hangs higher, and it is what the shaded flank shows
export function fuller(d, up = .5) {
  const P = d.positions, K = d.kind; if (typeof K === 'number') return d; for (let t = 0; t + 1 < K.length; t += 2) { if (K[t] !== KIND.petal && K[t] !== KIND.leaf) continue; const o = t * 9; let lo = 1e9, hi = -1e9; for (let i = 0; i < 6; i++) { const y = P[o + i * 3 + 1]; lo = Math.min(lo, y); hi = Math.max(hi, y); } if (hi - lo > 1.6) continue; const m = (lo + hi) / 2; for (let i = 0; i < 6; i++) if (P[o + i * 3 + 1] > m) P[o + i * 3 + 1] += up; } return d;
}
