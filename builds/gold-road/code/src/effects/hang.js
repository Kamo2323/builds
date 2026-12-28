// Strings of lanterns between two masts and signs on an arm. Everything that hangs is a pendulum: wind moves it a little, a passing car a lot. A mast that is hit lets go of everything.
import * as THREE from 'three/webgpu'; const UP = new THREE.Vector3(0, 1, 0), Q = new THREE.Quaternion(), Q0 = new THREE.Quaternion(), V = new THREE.Vector3(), W = [1, 1, 1];
export class Hang {
  constructor(g, things) { this.g = g; this.T = things; this.list = []; this.cords = []; this.time = 0; }
  one(kind, at, yaw, tint, glow, masts, len = .5, size = 1) { this.list.push({ k: this.T.kind[kind], at, tint, glow, masts, size, w2: 9.81 / len, a: 0, b: 0, va: 0, vb: 0, yaw, ph: this.list.length * 1.7, on: true, q: new Float64Array(8), o: new Float64Array(8), fresh: true }); }
  string(A, B, h, tints, n, sun) {
    const a = new THREE.Vector3().fromArray(A.home, 0), b = new THREE.Vector3().fromArray(B.home, 0); a.y += h; b.y += h; const at = t => { const p = a.clone().lerp(b, t); p.y -= .62 * 4 * t * (1 - t); return p; }, m = 11, d = b.clone().sub(a).normalize(), yaw = Math.atan2(-d.z, d.x);
    for (let i = 0; i < m; i++) { const p = at(i / m), q = at((i + 1) / m), l = q.clone().sub(p); this.cords.push({ p: p.add(q).multiplyScalar(.5).toArray(), q: new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), l.clone().normalize()).toArray(), s: l.length(), masts: [A, B] }); }
    for (let i = 0; i < n; i++) this.one('lantern', at((i + .5) / n).toArray(), yaw, tints[i % tints.length], sun ? 1.15 : 2.6, [A, B], .42);
  }
  sign(A, kind, sun) { const q = Q.set(A.home[4], A.home[5], A.home[6], A.home[7]), d = V.set(1, 0, 0).applyQuaternion(q), at = [A.home[0] + d.x * .86, A.home[1] + 4.43, A.home[2] + d.z * .86]; this.one(kind, at, Math.atan2(-d.z, d.x), W, sun, [A], .8); }
  // Film: a lantern comes off in the fixed step (Things.rouse), hanging straight, so a take runs the same with any number of sub-pictures
  loosen() { const { g, T } = this, v = g.vehicle?.thing.velocity, vx = v?.x || 0, vz = v?.z || 0; for (const l of this.list) { const free = l.masts.some(m => m.moved); if (free && l.on) { l.on = false; const [x, y, z] = l.at, s = Math.sin(l.ph * 97) * .5; T.speed(T.spawn(l.k, x, y, z, Q.setFromAxisAngle(UP, l.yaw), l.tint, l.glow, l.masts[0].floor), vx * .2 + s, 1, vz * .2 - s, s * 3, 0, s * 2); } else if (!free) l.on = true; } }
  update(dt) {
    const { g, T, list, cords } = this, H = T.herd, c = g.vehicle?.thing, p = c?.position, v = c?.velocity, vx = v?.x || 0, vz = v?.z || 0, sp = Math.hypot(vx, vz), t = this.time += dt; const h = Math.min(dt, .05), kind = T.kind.cord.id, e = H.eye;
    for (const k of cords) { if (k.masts[0].moved || k.masts[1].moved || Math.abs(k.p[0] - e.x) + Math.abs(k.p[2] - e.z) > 200) continue; H.put(kind, k.p[0], k.p[1], k.p[2], k.q[0], k.q[1], k.q[2], k.q[3], k.s, null, 0, 1, 1, 1, 0); }
    for (const l of list) {
      const free = l.masts.some(m => m.moved); if (T.film) { if (!l.on) continue; } else if (free && l.on) { l.on = false; const [x, y, z] = l.at, b = T.spawn(l.k, x, y, z, Q.set(l.q[4], l.q[5], l.q[6], l.q[7]), l.tint, l.glow, l.masts[0].floor); T.speed(b, vx * .2 + l.va, 1, vz * .2 + l.vb, l.va * 3, 0, l.vb * 3); } else if (!free) l.on = true; if (!l.on) continue;
      const dx = l.at[0] - e.x, dz = l.at[2] - e.z; if (dx * dx + dz * dz > 32000) { l.fresh = true; continue; }
      let fx = Math.sin(t * .9 + l.ph) * .22 + Math.sin(t * 2.3 + l.ph * 2.1) * .12, fz = Math.cos(t * .7 + l.ph * 1.3) * .22; if (p && sp > 6) { const cx = l.at[0] - p.x, cz = l.at[2] - p.z, cy = l.at[1] - p.y, d = Math.sqrt(cx * cx + cz * cz + cy * cy); if (d < 9 && cy > 0 && cy < 7) { const f = (1 - d / 9) * sp * .55; fx += vx / sp * f + cx / d * f * .3; fz += vz / sp * f + cz / d * f * .3; } }
      l.va += (-l.w2 * Math.sin(l.a) + fx - l.va * .7) * h; l.vb += (-l.w2 * Math.sin(l.b) + fz - l.vb * .7) * h; l.a = Math.max(-1.3, Math.min(1.3, l.a + l.va * h)); l.b = Math.max(-1.3, Math.min(1.3, l.b + l.vb * h));
      const m = Math.hypot(l.a, l.b); V.set(-l.b, 0, l.a); if (m > 1e-5) V.divideScalar(m); else V.set(1, 0, 0); Q.setFromAxisAngle(V, m).multiply(Q0.setFromAxisAngle(UP, l.yaw)); const q = l.q; l.o.set(q); q[0] = l.at[0]; q[1] = l.at[1]; q[2] = l.at[2]; q[4] = Q.x; q[5] = Q.y; q[6] = Q.z; q[7] = Q.w; if (l.fresh) { l.fresh = false; l.o.set(q); }
      H.put(l.k.id, q[0], q[1], q[2], q[4], q[5], q[6], q[7], l.size, l.o, 0, l.tint[0], l.tint[1], l.tint[2], l.glow);
    }
  }
}
