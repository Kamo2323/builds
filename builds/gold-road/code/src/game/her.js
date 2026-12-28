// Her body on the core's player: the grey suit body of the bodies part, moved by three loops cut from the movement part's library (public/movement/walk.*): stand, walk, run.
// A stand-in until src/movement has an entry of its own. Reads only the file format of tools/motion/bake.py.
import * as THREE from 'three/webgpu'; import { loadPerson } from '../bodies/rig.js';
const N = 24, smooth = t => (t = Math.min(1, Math.max(0, t)), t * t * (3 - 2 * t));
// ---- loops
async function loops() {
  const [J, buf] = await Promise.all([fetch('/movement/walk.json').then(r => r.json()), fetch('/movement/walk.bin').then(r => r.arrayBuffer())]), n = J.frames, root = new Float32Array(buf, 0, n * 3), pel = new Int16Array(buf, n * 12, n * 3), rot = new Int16Array(buf, n * 18, n * 96), con = new Uint16Array(buf, n * 210, n);
  const far = (a, b) => { let s = 0; for (let k = 0; k < N; k++) { let d = 0; for (let j = 0; j < 4; j++) d += rot[(a * N + k) * 4 + j] * rot[(b * N + k) * 4 + j]; s += 1 - Math.min(1, Math.abs(d) / 32767 / 32767); } return s; };
  const loop = name => {
    const c = J.clips.find(c => c.name === name); if (!c) throw new Error('no clip ' + name); let len = c.frames - c.tail, best = 1e9; if (c.tail) for (let l = Math.max(12, c.frames - c.tail - 3); l <= c.frames - c.tail + 2; l++) { const d = far(c.start, c.start + l); if (d < best) { best = d; len = l; } } else len = c.frames - 1;
    let on = 0; for (let i = 0; i < len; i++) if (con[c.start + i] & 3 && !(con[c.start + (i + len - 1) % len] & 3)) { on = i; break; }                                        // the left foot takes weight: there the walk and the run are laid on each other
    const a = c.start * 3, b = (c.start + len) * 3, way = c.tail ? Math.hypot(root[b] - root[a], root[b + 1] - root[a + 1]) : 0; return { start: c.start, len, on, way, seconds: len / J.rate, still: !c.tail, name };
  };
  const take = (L, t, out, slot) => { const x = ((t * L.len + L.on) % L.len + L.len) % L.len, i = L.start + Math.floor(x), j = i + 1, f = x - Math.floor(x); for (let k = 0; k < 3; k++) out.p[slot * 3 + k] = (pel[i * 3 + k] * (1 - f) + pel[j * 3 + k] * f) / 8000; for (let k = 0; k < N; k++) { const a = (i * N + k) * 4, b = (j * N + k) * 4, o = (slot * N + k) * 4; let d = 0; for (let q = 0; q < 4; q++) d += rot[a + q] * rot[b + q]; const g = d < 0 ? -f : f; for (let q = 0; q < 4; q++) out.q[o + q] = (rot[a + q] * (1 - f) + rot[b + q] * g) / 32767; } };
  return { bones: J.bones, stand: loop('F1 A01_Stand'), walk: loop('walk F1 x1 R0'), run: loop('run F1 x1 R0'), take };
}
export async function person(warn) {
  const P = await loadPerson('her'), B = P.bone, poses = await (await fetch('/bodies/poses.json')).json(); let M = null; try { M = await loops(); } catch (e) { warn('walk clips', e); }
  const bones = M ? M.bones : P.rig.main.filter(n => n !== 'root'), out = { p: new Float32Array(12), q: new Float32Array(4 * N * 4) }, w = [1, 0, 0], names = M ? bones : [], s = { phase: 0, idle: 0, sit: 0, blink: 2, t: 0 }, seat = new THREE.Vector3(), feet = new THREE.Vector3(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), sitQ = {}, standQ = {}; const set = (to, pose) => { for (const n of P.rig.main) to[n] = pose.bones[n] ? new THREE.Quaternion().fromArray(pose.bones[n]) : P.rig.rest[n].clone(); }; set(sitQ, poses.her.sit); set(standQ, poses.her.stand); const sitHips = new THREE.Vector3(...poses.her.sit.hips), standHips = new THREE.Vector3(...poses.her.stand.hips);
  P.group.name = 'her'; let known = new Set(names); const rate = v => { const wr = smooth((v - 1.7) / 1.2), stride = M.walk.way * (1 - wr) + M.run.way * wr; return v / Math.max(.4, stride); };
  return { group: P.group, name: M ? 'body with clips' : 'body, one pose', loops: M, person: P, tune: { y: 0, z: 0 }, update(core, dt) {
    const p = core.player, v = p.speed, st = p.state, S = p.seat, T = core.vehicles.times; P.group.position.copy(p.position); P.group.rotation.set(0, p.yaw, 0); s.t += dt;
    s.sit = st === 'drive' ? 1 : st === 'enter' && S?.t ? smooth((S.t - T.in.open) / (T.in.seated - T.in.open)) : st === 'exit' && S ? 1 - smooth((S.t - T.out.open * .7) / (T.out.stand - T.out.open * .7)) : 0;
    if (M) {
      const move = smooth((v - .08) / .5), r = smooth((v - 1.7) / 1.2), k = 1 - Math.exp(-dt * 11); w[0] += (1 - move - w[0]) * k; w[1] += (move * (1 - r) - w[1]) * k; w[2] += (move * r - w[2]) * k; if (v > .05) s.phase = (s.phase + rate(v) * dt) % 1; s.idle = (s.idle + dt / M.stand.seconds) % 2;
      M.take(M.stand, s.idle < 1 ? s.idle * .995 : (2 - s.idle) * .995, out, 0); M.take(M.walk, s.phase, out, 1); M.take(M.run, s.phase, out, 2); const sum = w[0] + w[1] + w[2] || 1; B.pelvis.position.set(0, 0, 0); for (let i = 0; i < 3; i++) { const g = w[i] / sum; B.pelvis.position.x += out.p[i * 3] * g; B.pelvis.position.y += out.p[i * 3 + 1] * g; B.pelvis.position.z += out.p[i * 3 + 2] * g; }
      for (let b = 0; b < N; b++) { let x = 0, y = 0, z = 0, q = 0; for (let i = 0; i < 3; i++) { const o = (i * N + b) * 4, a = out.q, g = w[i] / sum * (a[o] * x + a[o + 1] * y + a[o + 2] * z + a[o + 3] * q < 0 ? -1 : 1); x += a[o] * g; y += a[o + 1] * g; z += a[o + 2] * g; q += a[o + 3] * g; } B[names[b]].quaternion.set(x, y, z, q).normalize(); }
      if (s.sit > 0) for (const n of P.rig.main) if (!known.has(n)) B[n].quaternion.copy(P.rig.rest[n]).slerp(sitQ[n], s.sit); else B[n].quaternion.slerp(sitQ[n], s.sit); else if (s.was) for (const n of P.rig.main) if (!known.has(n)) B[n].quaternion.copy(standQ[n]); if (s.sit > 0) B.pelvis.position.lerp(sitHips, s.sit);
    } else { for (const n of P.rig.main) B[n].quaternion.copy(standQ[n]).slerp(sitQ[n], s.sit); B.pelvis.position.copy(standHips).lerp(sitHips, s.sit); }
    s.was = s.sit > 0; if (s.sit > 0) P.group.position.y += this.tune.y * s.sit; P.solve();
    P.face.clear(); const b = s.t - s.blink; if (b > 0) { P.face.blink(Math.max(0, 1 - Math.abs(b - .08) / .08)); if (b > .2) s.blink = s.t + 2 + Math.random() * 3; }
  } };
}
