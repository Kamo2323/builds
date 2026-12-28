// Her fingers on foot, in the water and in the air: a few shapes, soft changes between them, and a little life. In the car the clip has them (car.js).
// Degrees each joint bends (+x of the finger bones), first to last: [first, middle, ring, little] fingers, then how far they stand apart, then the thumb: bend of its three joints and how far it lies in.
import * as THREE from 'three/webgpu'; import { fade } from './math.js';
const NAMES = ['index', 'middle', 'ring', 'pinky'], SHAPE = {
  easy: { f: [[2, 16, 9], [5, 20, 11], [9, 23, 13], [11, 22, 13]], wide: 2.5, t: [2, 9, 11, 6] },
  run: { f: [[40, 58, 26], [49, 64, 30], [54, 66, 32], [54, 62, 30]], wide: 0, t: [16, 24, 26, 20] },
  jog: { f: [[24, 40, 18], [30, 45, 21], [35, 47, 23], [37, 44, 22]], wide: 1, t: [10, 18, 20, 14] },
  swim: { f: [[-10, 1, 0], [-9, 2, 0], [-9, 3, 1], [-9, 2, 1]], wide: -3, t: [0, 4, 3, 12] },
  open: { f: [[-4, 6, 3], [0, 10, 5], [4, 14, 7], [3, 12, 7]], wide: 6, t: [-6, 4, 6, -6] },
  floor: { f: [[-14, 3, 2], [-14, 4, 2], [-14, 5, 3], [-13, 5, 3]], wide: 8, t: [-6, 3, 4, -10] },
};
const Q = new THREE.Quaternion(), E = new THREE.Euler(), R = Math.PI / 180, N = 17;
const row = k => { const s = SHAPE[k], o = []; s.f.forEach(f => o.push(...f)); o.push(s.wide, ...s.t); return o; }, ROWS = Object.fromEntries(Object.keys(SHAPE).map(k => [k, row(k)]));
export class Hands {
  constructor(her) {
    this.t = 0; this.now = [Float64Array.from(ROWS.easy), Float64Array.from(ROWS.easy)]; this.bones = ['l', 'r'].map(s => NAMES.flatMap(n => [1, 2, 3].map(i => her.bone[`${n}_0${i}_${s}`])).concat([1, 2, 3].map(i => her.bone[`thumb_0${i}_${s}`]))); this.rest = this.bones.map(b => b.map(x => her.rig.rest[x.name].clone())); this.seen = false;
  }
  // from the shape the car clip left, so nothing jumps: the first pictures mix
  step(dt, left, right, fresh) {
    if (fresh) { this.mix = 0; this.from = this.bones.map(b => b.map(x => x.quaternion.clone())); } this.mix = Math.min(1, (this.mix ?? 1) + dt / .35); this.t += dt; const k = fade(.075, dt), t = this.t;
    for (let s = 0; s < 2; s++) {
      const want = ROWS[s ? right : left], a = this.now[s], side = s ? -1 : 1, b = this.bones[s], r = this.rest[s]; for (let i = 0; i < N; i++) a[i] += (want[i] - a[i]) * k;
      const put = (i, x, y, z) => { E.set(x * R, y * R, z * R); Q.setFromEuler(E); const q = b[i].quaternion.copy(r[i]).multiply(Q); if (this.mix < 1) { Q.copy(q); q.copy(this.from[s][i]).slerp(Q, this.mix * this.mix * (3 - 2 * this.mix)); } };
      for (let f = 0; f < 4; f++) { const w = Math.sin(t * (.53 + f * .11) + f * 1.9 + s * 2.4) * 2.6 + Math.sin(t * (1.31 + f * .17) + f * 2.7 + s) * 1.1, g = (1.5 - f) * a[12] * side; put(f * 3, a[f * 3] + w, 0, g); put(f * 3 + 1, a[f * 3 + 1] + w * 1.1, 0, 0); put(f * 3 + 2, a[f * 3 + 2] + w * .6, 0, 0); }
      const w = Math.sin(t * .47 + s * 1.3) * 2; put(12, a[13] + w, 0, a[16] * side); put(13, a[14] + w * .7, 0, 0); put(14, a[15], 0, 0);
    }
  }
}
