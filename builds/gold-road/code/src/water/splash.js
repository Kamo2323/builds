// Splashes. A crown is a real thin sheet: every bit of it left the foot at its own moment with its own speed and then only falls. Its edge tears into drops.
// Drops are lenses: they show the picture behind them upside down and flare when the sun stands behind them.
import * as THREE from 'three/webgpu';
import { Fn, vec2, vec3, vec4, float, uniform, uniformArray, instanceIndex, positionGeometry, mix, smoothstep, clamp, max, min, abs, exp, dot, length, sqrt, pow, normalize, cross, reflect, select, cameraPosition, cameraViewMatrix, cameraProjectionMatrix, cameraWorldMatrix, screenUV, varying, varyingProperty, Discard, dFdx, dFdy, texture, sin, cos, fract, atan, screenSize, attribute, instancedDynamicBufferAttribute, instancedBufferAttribute, sign, int, float as f1 } from 'three/tsl';
import { setReactive } from '../shared/material.js'; import { mild } from './nodes.js';
const G = 9.81, CROWNS = 32, PER = 220, DROPS = 2048;
const h1 = n => fract(sin(n).mul(43758.5453));
export function makeSplashes(nodes, mirror, foam, behind) {
  const { U } = nodes, film = mirror.jitter, group = new THREE.Group(), now = uniform(0), D = Array.from({ length: CROWNS * 4 }, () => new THREE.Vector4(0, 0, 0, -99)), data = uniformArray(D, 'vec4'), sunHere = nodes.sunAt, shutter = uniform(1 / 110);
  const at = (k, i) => data.element(k.mul(4).add(i)), crowns = [], drops = [];
  const muv = p => { const c = mirror.vp.mul(vec4(p, 1)); return clamp(vec2(c.x.div(c.w).mul(.5).add(.5), float(.5).sub(c.y.div(c.w).mul(.5))), .02, .98); };
  const around = (P, lod) => { const c = mirror.color.sample(muv(vec3(P.x, U.base.add(.02), P.z))).level(lod).rgb.toVar(); return film ? c : mild(c); };       // the light of the place, from the mirror picture
  // one bit of water that left the ring at angle a, moment te. Gives its place and speed at time t
  const flight = (k, a, te, boost, tilt) => {
    const A = at(k, 0), B = at(k, 1), C = at(k, 2), E = at(k, 3), t = now.sub(A.w), T = E.x, age = max(t.sub(te), 0).toVar();
    const ca = cos(a), sa = sin(a), yaw = C.w, cy = cos(yaw), sy = sin(yaw), lx = ca.mul(B.z), lz = sa.mul(B.w), off = vec3(lx.mul(cy).sub(lz.mul(sy)), 0, lx.mul(sy).add(lz.mul(cy))), nx = ca.div(B.z), nz = sa.div(B.w), n = normalize(vec3(nx.mul(cy).sub(nz.mul(sy)), 0, nx.mul(sy).add(nz.mul(cy)))).toVar();
    const lobe = foam.sample(vec2(ca, sa).mul(.055).add(vec2(E.w, E.w.mul(.37)))).level(1.5).b.mul(1.5).add(foam.sample(vec2(ca, sa).mul(.16).add(vec2(E.w.mul(.7), E.w))).level(1).b.mul(.75)).sub(1.125).toVar();
    const late = clamp(te.div(T), 0, 1), v = B.x.mul(pow(late.oneMinus(), 1.15).mul(.86).add(.14)).mul(lobe.mul(mix(1.25, .25, late)).add(1)).mul(max(dot(n.xz, C.xy).mul(.75).add(1), .18)).mul(boost).toVar(), el = B.y.add(tilt).add(lobe.mul(.35)).toVar();
    const vel = n.mul(v.mul(cos(el))).add(vec3(C.x, 0, C.y).mul(C.z)).add(vec3(0, v.mul(sin(el)), 0)).toVar(), drag = float(1).div(age.mul(.9).add(1));
    const p = vec3(A.x, A.z, A.y).add(off).add(n.mul(min(t, .35).mul(.32))).add(vel.mul(age).mul(drag)).sub(vec3(0, age.mul(age).mul(G / 2), 0)).toVar();
    return { p, vel: vel.sub(vec3(0, age.mul(G), 0)), age, t, late, life: E.y, n };
  };
  const sunGlow = (P, V) => { const c = dot(V, U.sun).negate(); return sunHere(P).mul(pow(max(c, 0), 6).mul(1.5).add(pow(max(c, 0), 40).mul(5)).add(.12)); };          // V: from the drop to the eye. Bright when we look towards the sun
  // ---- crowns
  { const nu = 96, nv = 12, pos = [], idx = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) pos.push(i / nu, j / nv, 0); for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i; idx.push(a, a + 1, a + nu + 2, a, a + nu + 2, a + nu + 1); }
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos), 3)); g.setIndex(idx); g.instanceCount = CROWNS; const m = new THREE.NodeMaterial(), vP = varyingProperty('vec3', 'vSheet'), vQ = varyingProperty('vec4', 'vSheetQ'), vN = varyingProperty('vec3', 'vSheetN');
    m.vertexNode = Fn(() => { const k = int(instanceIndex), a = positionGeometry.x.mul(6.28318), s = positionGeometry.y, T = at(k, 3).x, f = flight(k, a, s.oneMinus().mul(T), float(1), float(0)); const alive = f.t.greaterThan(0).and(f.t.lessThan(f.life)); vP.assign(f.p); vQ.assign(vec4(positionGeometry.x, s, f.t.div(f.life), f.t)); vN.assign(vec3(at(k, 3).w, at(k, 3).z, f.age)); const w = vec3(f.p.x, max(f.p.y, at(k, 0).z.sub(.06)), f.p.z); return select(alive, cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(w, 1)), vec4(0, 0, -9, 1)); })();
    m.outputNode = Fn(() => {
      const P = vP, V = normalize(cameraPosition.sub(P)).toVar(), q = vQ, seed = vN.x, sh = foam.sample(vec2(q.x.mul(3).add(seed), q.y.mul(.35).sub(vN.z.mul(.35)).add(seed))).toVar(), fine = foam.sample(vec2(q.x.mul(9).add(seed), q.y.mul(.6).add(seed.mul(3)))).b;
      const N = normalize(cross(dFdx(P), dFdy(P))).toVar(); N.assign(select(dot(N, V).lessThan(0), N.negate(), N)); const side = normalize(cross(N, vec3(0, 1, 0)).add(1e-4)); N.assign(normalize(N.add(side.mul(fine.sub(.5).mul(1.5).add(sh.b.sub(.5).mul(1.3)))).add(vec3(0, 1, 0).mul(sh.b.sub(.5).mul(.8)))));
      // the sheet gets thinner, holes open from the edge down until only threads are left
      const open = smoothstep(.10, 1.0, q.z.mul(1.12).add(q.y.mul(.40)).sub(.16)), film = sh.r.oneMinus().sub(open.oneMinus()).toVar(), cover = smoothstep(-.02, .06, sh.r.oneMinus().mul(.55).add(sh.b.mul(.45)).sub(open)).mul(smoothstep(0, .06, q.z)).toVar(); Discard(cover.lessThan(.02));
      const nv = normalize(cameraViewMatrix.transformDirection(N)), thick = vN.y, c = max(dot(N, V), .02), F = pow(c.oneMinus(), 4).mul(.9).add(.04), off = nv.xy.mul(vec2(-1, 1)).mul(.05).mul(thick.add(.5)), bg = behind.sample(clamp(screenUV.add(off), .002, .998)).rgb, R = reflect(V.negate(), N), env = around(P, 3.5), up = mirror.color.sample(muv(P.add(vec3(R.x, max(R.y, .1), R.z).mul(8)))).level(2.5).rgb;
      const hv = normalize(V.add(U.sun)), spec = pow(max(dot(N, hv), 0), 180).mul(9).add(pow(max(dot(N, hv), 0), 22).mul(.35)).mul(sunHere(P)), rim = smoothstep(.0, .07, film.abs()).oneMinus().mul(.0).add(smoothstep(.8, 1, q.y).mul(.35)).add(smoothstep(.25, 0, cover.sub(.35).abs()).mul(.35));
      const col = bg.mul(vec3(.86, .95, .92)).mul(F.oneMinus()).add(up.mul(F)).add(U.sunColor.mul(spec.mul(.30))).add(env.mul(rim.mul(.9))).add(U.sunColor.mul(sunGlow(P, V)).mul(rim.mul(.16).add(sh.b.mul(.035))));
      return vec4(col, cover.mul(smoothstep(1, .8, q.z)));
    })();
    m.transparent = true; m.depthWrite = false; m.side = THREE.DoubleSide; setReactive(m, .6); const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 21; mesh.name = 'splash crowns'; group.add(mesh); crowns.push(mesh); }
  // ---- drops: first the ones that tear off crowns, then free ones (drips, feet leaving the water, rain from the deck)
  const quad = () => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; };
  const vC = varyingProperty('vec4', 'vDrop'), vW = varyingProperty('vec3', 'vDropW'), vE = varyingProperty('vec4', 'vDropE');
  // a round drop drawn as the short streak it leaves while the shutter is open
  const streak = (P, vel, r, ok) => { const c = cameraViewMatrix.mul(vec4(P, 1)).xyz.toVar(), v = cameraViewMatrix.transformDirection(vel).mul(length(vel)).mul(shutter.mul(.5)).toVar(), d = max(c.z.negate(), .05), px = d.div(cameraProjectionMatrix.element(1).element(1).mul(screenSize.y).mul(.5)), rr = max(r, px.mul(.62)).toVar(), l = length(v.xy).toVar(), ax = select(l.greaterThan(1e-5), v.xy.div(max(l, 1e-5)), vec2(1, 0)), pp = vec2(ax.y.negate(), ax.x), L = l.add(rr), o = ax.mul(positionGeometry.x.mul(L)).add(pp.mul(positionGeometry.y.mul(rr)));
    vC.assign(vec4(positionGeometry.xy.mul(vec2(L.div(rr), 1)), l.div(rr), min(r.div(rr), 1).mul(r.div(rr)).mul(rr.div(rr.add(l.mul(.6)))))); vW.assign(P); vE.assign(vec4(ax, r.div(d), 0)); return select(ok, cameraProjectionMatrix.mul(vec4(c.add(vec3(o, 0)), 1)), vec4(0, 0, -9, 1)); };
  const dropColor = Fn(() => { const x = vec2(sign(vC.x).mul(max(abs(vC.x).sub(vC.z), 0)), vC.y), q = dot(x, x); Discard(q.greaterThan(1)); const z = sqrt(q.oneMinus()), V = normalize(cameraPosition.sub(vW)), ax = vE.xy, n = ax.mul(x.x).add(vec2(ax.y.negate(), ax.x).mul(x.y)), uvB = clamp(screenUV.add(n.mul(vec2(-1, 1)).mul(vE.z.mul(2.2).add(.05)).mul(q.add(.15))), .002, .998);
    const F = pow(z.oneMinus(), 3).mul(.7).add(.03), bg = behind.sample(uvB).rgb, env = around(vW, 4), up = around(vW, 2), top = smoothstep(-.2, .9, n.y);
    const col = bg.mul(.75).add(env.mul(.35)).mul(F.oneMinus()).add(up.mul(F)).add(env.mul(top).mul(.35)).add(U.sunColor.mul(sunGlow(vW, V)).mul(smoothstep(.75, 0, length(x.sub(vec2(.25, .3)))).mul(1.1).add(.05)));
    return vec4(col, smoothstep(0, .25, z).mul(clamp(vC.w, 0, 1))); });
  const dropMat = f => { const m = new THREE.NodeMaterial(); m.vertexNode = Fn(f)(); m.outputNode = dropColor(); m.transparent = true; m.depthWrite = false; m.side = THREE.DoubleSide; setReactive(m, .7); return m; };
  { const g = quad(); g.instanceCount = CROWNS * PER; const m = dropMat(() => { const i = int(instanceIndex), k = i.div(PER), j = float(i.mod(PER)), sd = at(k, 3).w.mul(91.7), r1 = h1(j.mul(12.9).add(sd)), r2 = h1(j.mul(78.2).add(sd.mul(1.7)).add(3)), r3 = h1(j.mul(37.7).add(sd.mul(2.3)).add(7)), r4 = h1(j.mul(5.31).add(sd.mul(3.1)).add(11)), T = at(k, 3).x;
      const f = flight(k, r1.mul(6.28318), r2.mul(r2).mul(T).mul(.8), r3.mul(.75).add(.62), r4.sub(.5).mul(.55)), size = mix(.0012, .0062, pow(r4, 4)).mul(at(k, 3).z.mul(.7).add(.45)), wait = r3.mul(.07).add(.02), count = at(k, 1).x.mul(at(k, 3).z.add(.25)).mul(.45).add(.10);
      return streak(f.p, f.vel, size, f.age.greaterThan(wait).and(f.t.lessThan(1.6)).and(f.p.y.greaterThan(at(k, 0).z)).and(r2.lessThan(count.mul(1.4)))); });
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 22; mesh.name = 'splash drops'; group.add(mesh); crowns.push(mesh); }
  const free = { a: new THREE.InstancedBufferAttribute(new Float32Array(DROPS * 4), 4), b: new THREE.InstancedBufferAttribute(new Float32Array(DROPS * 4), 4), next: 0, lo: DROPS, hi: 0, land: new Float32Array(DROPS * 4), dirty: false };
  { for (const k of ['a', 'b']) free[k].setUsage(THREE.DynamicDrawUsage); const A = instancedBufferAttribute(free.a), B = instancedBufferAttribute(free.b), g = quad(); g.instanceCount = DROPS;         // a: start place, start time. b: speed, size. The time it lands is known at the start, so size < 0 is never drawn
    const m = dropMat(() => { const t = now.sub(A.w), v = B.xyz, p = A.xyz.add(v.mul(t)).sub(vec3(0, t.mul(t).mul(G / 2), 0)); return streak(p, v.sub(vec3(0, t.mul(G), 0)), abs(B.w), B.w.greaterThan(0).and(t.greaterThan(0)).and(t.lessThan(4)).and(p.y.greaterThan(U.base.sub(.4)))); }); const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 22; mesh.name = 'free drops'; group.add(mesh); drops.push(mesh); }
  // Playing: nothing in the air, nothing to draw. Each of these also needs a copy of the picture in the middle of a pass, which is dear on Apple chips. They stay on for the first second, so their shaders are there
  let slot = 0, crownEnd = 1, dropEnd = 1;
  return { group, quad, streak, dropMat, around, sunGlow, now, shutter, D, free, CROWNS,
    // x z level: place. v: speed of the crown in m/s, el: angle it leaves at, a b: half size of what hit, yaw, dx dz: direction it moved in (length 0 to 1), carry: speed it shares, thick 0..1
    crown(t, x, z, level, v, el, a, b, yaw, dx, dz, carry, thick, T, life) { const i = slot * 4; slot = (slot + 1) % CROWNS; crownEnd = Math.max(crownEnd, t + Math.max(1.7, T + life)); D[i].set(x, z, level, t); D[i + 1].set(v, el, a, b); D[i + 2].set(dx, dz, carry, yaw); D[i + 3].set(T, life, thick, (t * 7.31 + x * 3.7 + z * 1.3 + slot * .37) % 1); },
    drop(t, x, y, z, vx, vy, vz, size) { const i = free.next; free.next = (i + 1) % DROPS; dropEnd = Math.max(dropEnd, t + 4.1); free.a.setXYZW(i, x, y, z, t); free.b.setXYZW(i, vx, vy, vz, size); free.dirty = true; return i; },
    flush() { if (!film) { const t = now.value; for (const m of crowns) m.visible = t < crownEnd; for (const m of drops) m.visible = t < dropEnd; } if (free.dirty) { free.a.needsUpdate = free.b.needsUpdate = true; free.dirty = false; } } };
}
