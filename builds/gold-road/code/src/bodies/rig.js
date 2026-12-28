// Loads one of the two frozen skeletons and does the sums that no clip contains: helper bones, face, eyes.
//   const her = await loadPerson('her');  scene.add(her.group);
//   her.bone.pelvis.quaternion.copy(...)      clips turn the main bones only (kind "main")
//   her.solve();                              once per picture after the clip: turns the 28 helper bones, no memory used
//   her.face.set('jawOpen', .3); her.face.mood('effort', .8); her.gaze(x, y);
// Names, axes and rest pose: docs/bodies.md. blender/bodies/pose.py does the same sums, page bodies?test compares both.
import * as THREE from 'three/webgpu'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js'; import { dress } from './materials.js'; import { get as fetched } from '../shared/files.js'; import { L } from '../shared/level.js';
const FILES = { her: '/shared/her-skeleton.glb', man: '/shared/man-skeleton.glb' }, cache = new Map(), base = () => (import.meta.env?.BASE_URL || '/').replace(/\/$/, '');

// ---------------------------------------------------------------- turns as four numbers in a work array, nothing is created
const W = new Float64Array(4 * 24), A = 0, B = 4, C = 8, D = 12, E = 16, F = 20, G = 24, H = 28, T = 32, S = 36, U = 40;
const get = (o, q) => { W[o] = q.x; W[o + 1] = q.y; W[o + 2] = q.z; W[o + 3] = q.w; }, put = (q, o) => q.set(W[o], W[o + 1], W[o + 2], W[o + 3]);
function mul(o, a, b) { const ax = W[a], ay = W[a + 1], az = W[a + 2], aw = W[a + 3], bx = W[b], by = W[b + 1], bz = W[b + 2], bw = W[b + 3]; W[o] = aw * bx + ax * bw + ay * bz - az * by; W[o + 1] = aw * by - ax * bz + ay * bw + az * bx; W[o + 2] = aw * bz + ax * by - ay * bx + az * bw; W[o + 3] = aw * bw - ax * bx - ay * by - az * bz; }
function conj(o, a) { W[o] = -W[a]; W[o + 1] = -W[a + 1]; W[o + 2] = -W[a + 2]; W[o + 3] = W[a + 3]; }
function pow(o, a, k) { const s = W[a + 3] < 0 ? -1 : 1, w = Math.min(1, W[a + 3] * s), g = Math.acos(w), n = Math.sin(g); if (n < 1e-6) { W[o] = W[a] * s * k; W[o + 1] = W[a + 1] * s * k; W[o + 2] = W[a + 2] * s * k; W[o + 3] = 1; return; } const f = Math.sin(g * k) / n * s; W[o] = W[a] * f; W[o + 1] = W[a + 1] * f; W[o + 2] = W[a + 2] * f; W[o + 3] = Math.cos(g * k); }
// a = swing * twist, twist about the bone's own length (y)
function split(sw, tw, a) { const s = W[a + 3] < 0 ? -1 : 1, y = W[a + 1] * s, w = W[a + 3] * s, n = Math.hypot(y, w); W[tw] = 0; W[tw + 2] = 0; if (n > 1e-6) { W[tw + 1] = y / n; W[tw + 3] = w / n; } else { W[tw + 1] = 0; W[tw + 3] = 1; } conj(U, tw); mul(sw, a, U); }

const HALF = [['shoulder', 'upperarm'], ['elbow', 'lowerarm'], ['hip', 'thigh'], ['knee', 'calf']], HALF2 = [['wrist', 'hand'], ['ankle', 'foot']];
export class Rig {
  constructor(root) {
    this.bone = {}; this.rest = {}; this.kind = {}; this.names = []; this.restAt = {}; root.traverse(o => { const k = o.userData.kind; if (!k) return; this.bone[o.name] = o; this.rest[o.name] = o.quaternion.clone(); this.restAt[o.name] = o.position.clone(); this.kind[o.name] = k; this.names.push(o.name); });
    this.main = this.names.filter(n => this.kind[n] === 'main'); this.cloth = this.names.filter(n => this.kind[n] === 'cloth'); this.sides = ['l', 'r'].map(s => { const o = { m: s === 'l' ? 1 : -1 }; for (const n of ['upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'shoulder_half', 'elbow_half', 'wrist_half', 'hip_half', 'knee_half', 'ankle_half', 'upperarm_twist_01', 'upperarm_twist_02', 'lowerarm_twist_01', 'lowerarm_twist_02', 'lowerarm_twist_03', 'thigh_twist_01', 'thigh_twist_02', 'calf_twist_01']) o[n] = { b: this.bone[`${n}_${s}`], r: this.rest[`${n}_${s}`], at: this.restAt[`${n}_${s}`] }; return o; });
  }
  // the turn a bone made since its rest pose, in its own axes, into slot o
  turn(o, j) { get(T, j.r); conj(T, T); get(S, j.b.quaternion); mul(o, T, S); }
  give(j, o) { get(T, j.r); mul(S, T, o); put(j.b.quaternion, S); }
  // the same turn seen from the parent bone, and back
  outer(o, j) { this.turn(o, j); get(T, j.r); mul(S, T, o); conj(T, T); mul(o, S, T); }
  inner(o, j) { get(S, j.r); conj(T, S); mul(E, T, o); mul(o, E, S); }
  solve() {
    for (const s of this.sides) {
      for (const [a, b] of LIMB) { this.turn(A, s[a]); split(B, C, A); pow(D, C, -1); this.give(s[a + '_twist_01'], D); pow(D, C, -.5); this.give(s[a + '_twist_02'], D); }
      this.turn(A, s.lowerarm); split(B, C, A); this.outer(A, s.hand); split(B, D, A); conj(F, C); this.give(s.lowerarm_twist_01, F); this.give(s.lowerarm_twist_03, D); mul(G, C, D); pow(H, G, .5); mul(G, F, H); this.give(s.lowerarm_twist_02, G);
      this.outer(A, s.foot); split(B, C, A); this.give(s.calf_twist_01, C);
      for (const [h, c] of HALF) { this.turn(A, s[c]); split(B, C, A); pow(D, B, .5); this.give(s[h + '_half'], D); }
      for (const [h, c] of HALF2) { this.outer(A, s[c]); split(B, C, A); pow(D, B, .5); mul(G, D, C); this.inner(G, s[h + '_half']); this.give(s[h + '_half'], G); }
      push(s);
    }
  }
  reset() { for (const n of this.names) { this.bone[n].quaternion.copy(this.rest[n]); this.bone[n].position.copy(this.restAt[n]); } }
  // { bone: [x, y, z, w] } seen from the parent. Bones that are not named go back to rest. hips: [x, y, z] of the pelvis seen from the root
  pose(p, solve = true) { for (const n of this.main) { const q = p.bones[n]; if (q) this.bone[n].quaternion.fromArray(q); else this.bone[n].quaternion.copy(this.rest[n]); } if (p.hips) this.bone.pelvis.position.fromArray(p.hips); else this.bone.pelvis.position.copy(this.restAt.pelvis); if (solve) this.solve(); }
}
const LIMB = [['upperarm'], ['thigh']];
// a raised arm lifts the flesh of the shoulder, otherwise a deep fold opens between neck and arm
const up = new THREE.Vector3();
function push(s) { const j = s.shoulder_half, c = s.upperarm; if (!PUSH) return; up.set(0, 1, 0).applyQuaternion(c.b.quaternion); const k = Math.max(0, up.y * PUSH.k + PUSH.o); j.b.position.copy(j.at); j.b.position.y += k; }
const PUSH = null;

// ---------------------------------------------------------------- face
export const MOODS = {
  effort: { browDownLeft: .75, browDownRight: .75, eyeSquintLeft: .6, eyeSquintRight: .6, noseSneerLeft: .55, noseSneerRight: .55, mouthStretchLeft: .55, mouthStretchRight: .55, mouthUpperUpLeft: .35, mouthUpperUpRight: .35, mouthLowerDownLeft: .5, mouthLowerDownRight: .5, jawOpen: .10, neckStrain: .8 },
  breath: { jawOpen: .20, mouthFunnel: .28, nostrilFlare: .6, browInnerUp: .25 },
  pain: { eyeBlinkLeft: .7, eyeBlinkRight: .75, browDownLeft: .85, browDownRight: .85, cheekSquintLeft: .8, cheekSquintRight: .8, mouthStretchLeft: .7, mouthStretchRight: .7, jawOpen: .26, noseSneerLeft: .7, noseSneerRight: .7 },
  fear: { eyeWideLeft: .75, eyeWideRight: .75, browInnerUp: .85, jawOpen: .22, mouthStretchLeft: .25, mouthStretchRight: .25 },
  smile: { mouthSmileLeft: .55, mouthSmileRight: .5, cheekSquintLeft: .35, cheekSquintRight: .35, eyeSquintLeft: .15, eyeSquintRight: .15 },
  focus: { browDownLeft: .32, browDownRight: .32, eyeSquintLeft: .22, eyeSquintRight: .22, mouthPressLeft: .3, mouthPressRight: .3 },
};
export class Face {
  constructor(meshes) { this.at = {}; for (const m of meshes) for (const n in m.morphTargetDictionary || {}) (this.at[n] ||= []).push(m.morphTargetInfluences, m.morphTargetDictionary[n]); this.names = Object.keys(this.at); }
  set(n, v) { const L = this.at[n]; if (L) for (let i = 0; i < L.length; i += 2) L[i][L[i + 1]] = v; }
  add(n, v) { const L = this.at[n]; if (L) for (let i = 0; i < L.length; i += 2) L[i][L[i + 1]] += v; }
  clear() { for (const n of this.names) this.set(n, 0); }
  // mixes a mood on top of what is there: clear() once per picture, then mood() and set()
  mood(name, k = 1) { const M = MOODS[name]; for (const n in M) this.add(n, M[n] * k); }
  blink(k) { this.add('eyeBlinkLeft', k); this.add('eyeBlinkRight', k); }
}

// While playing nobody sees the grey body of this file: src/her draws her. So only her bones are fetched (24 kB instead of 9 MB, tools/pack/shapes-her.mjs), with the same names, order and rest pose, and an empty thing for every mesh that carries the strengths of the face shapes
// Whoever wants to see the body itself (page bodies, &oldmove, &greysuit) says so with body: true or in the address, the film always gets today's file
const bare = async () => { const J = await fetched(base() + '/her/web/bones.json', { rank: 1, as: 'json' }), all = J.nodes.map((n, i) => { const o = n.extras?.kind ? new THREE.Bone() : new THREE.Object3D(); o.name = n.shapes ? 'her shape ' + n.name : n.name; if (n.at) o.position.fromArray(n.at); if (n.turn) o.quaternion.fromArray(n.turn); if (n.extras) Object.assign(o.userData, n.extras); return o; });
  J.nodes.forEach((n, i) => { for (const c of n.children || []) all[i].add(all[c]); }); const root = new THREE.Group(); for (const i of J.scene) root.add(all[i]); const meshes = J.nodes.flatMap((n, i) => n.shapes ? [Object.assign(all[i], { morphTargetDictionary: Object.fromEntries(n.shapes.map((s, k) => [s, k])), morphTargetInfluences: n.shapes.map(() => 0) })] : []); return { root, meshes }; };
export async function loadPerson(who = 'her', { fresh = false, materials = true, hair = true, body = false } = {}) {
  const Q = new URLSearchParams(location.search); if (who === 'her' && !body && !L.film && !['oldher', 'oldmove', 'greysuit'].some(k => Q.has(k)) && (Q.get('page') || 'game') === 'game') { try { const { root, meshes } = await bare(); return person(who, root, meshes, {}); } catch (e) { console.warn('her small skeleton is missing, the whole file instead:', e); } }
  if (!cache.has(who)) cache.set(who, new GLTFLoader().loadAsync(base() + FILES[who])); const file = (await cache.get(who)).scene, group = fresh ? file : cloneSkinned(file), rig = new Rig(group), meshes = []; group.traverse(o => { if (o.isSkinnedMesh) { meshes.push(o); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; } });
  const mesh = Object.fromEntries(meshes.map(m => [m.name, m])), face = new Face(meshes); if (materials) dress(mesh, who); if (mesh.corneas) mesh.corneas.castShadow = false; if (mesh.hair) mesh.hair.visible = hair;
  return person(who, group, meshes, mesh, rig, face);
}
// Her looks failed: the grey body stands in on the bones and face strengths that already move
export async function greyBody(p) {
  const b = await loadPerson(p.who, { fresh: true, body: true }); for (const m of b.meshes) { const s = m.skeleton, f = p.meshes.find(x => x.name === 'her shape ' + m.name); m.bind(new THREE.Skeleton(s.bones.map(x => p.bone[x.name] || p.group.getObjectByName(x.name) || x), s.boneInverses), m.bindMatrix); if (f && f.morphTargetInfluences.length === m.morphTargetInfluences?.length) m.morphTargetInfluences = f.morphTargetInfluences; p.group.add(m); p.mesh[m.name] = m; m.visible = true; }
}
function person(who, group, meshes, mesh, rig = new Rig(group), face = new Face(meshes)) {
  const e = new THREE.Quaternion(), eu = new THREE.Euler();
  return { who, group, rig, bone: rig.bone, face, mesh, meshes, solve: () => rig.solve(), pose: p => rig.pose(p),
    // turn of both eyes in radians: x to her left, y up. The lids follow
    gaze(x, y) { for (const s of ['l', 'r']) { const b = rig.bone['eye_' + s]; b.quaternion.copy(rig.rest['eye_' + s]).multiply(e.setFromEuler(eu.set(-y, x, 0))); } face.add('eyeLookDownLeft', Math.max(0, -y) * 1.9); face.add('eyeLookDownRight', Math.max(0, -y) * 1.9); face.add('eyeLookUpLeft', Math.max(0, y) * 1.9); face.add('eyeLookUpRight', Math.max(0, y) * 1.9); },
    dispose() { group.removeFromParent(); for (const m of meshes) m.skeleton?.dispose(); } };
}
