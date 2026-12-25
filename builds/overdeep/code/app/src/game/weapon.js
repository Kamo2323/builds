// The rifle in the player's hands: poses, recoil, the water in its glass, firing, reload, the anchor round.
import * as THREE from 'three/webgpu';
import { model, bump } from '../core/pictures.js';
import { Fn, vec2, vec3, vec4, float, uniform, texture, uv, normalMap, normalView, positionView, positionWorld, positionLocal, positionViewDirection, cameraViewMatrix, mix, smoothstep, max, abs, select, frontFacing, step, exp, sin, varying, bool, normalLocal, atan, luminance, output } from 'three/tsl';
import { T, U, W, seaAt } from '../core/env.js';
import { haze } from '../world/water.js';
import { input, Spring, rayWorld } from './player.js'; import { held } from '../core/fewer.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const VM = 54, WF = 74; // the gun has its own field of view so it never looks stretched
export const POSE = { hip: { p: V(.150, -.170, -.320), r: V(6, 7.5, -12) }, run: { p: V(.085, -.185, -.30), r: V(-5, 27, 3) } };
export const MAG = 24;
export class Gun {
  static async load() { return held(model('assets/rifle.glb'), 'rifle', .28, VM); }
  constructor(G, gltf) {
    this.G = G; this.ammo = MAG; this.fill = 1; this.aimK = 0; this.runK = 0; this.cool = 0; this.alt = 0; this.altCd = 0; this.rl = -1; this.pend = []; this.shots = 0;
    this.kz = uniform(1.4); this.root = new THREE.Group(); this.root.name = 'gun'; this.g = new THREE.Group(); this.root.add(this.g); G.cam.add(this.root); const n = this.n = {}; gltf.scene.traverse(o => { n[o.name] = o; }); this.g.add(gltf.scene); this.rest = {}; for (const k in n) this.rest[k] = { p: n[k].position.clone(), q: n[k].quaternion.clone() };
    this.pos = new Spring(190, 17); this.rot = new Spring(170, 15); this.sway = new Spring(70, 11); this.slosh = new Spring(46, 3.4); this.lastV = V(0, 0, 0);
    this.up = uniform(V(0, 1, 0)); this.level = uniform(-1); this.heat = uniform(0); this.charge = uniform(0); this.wc = uniform(V(0, 0, 0)); this.fire = uniform(0); this.seed = uniform(0);
    this.materials(); n.sight = n.sight_eye; this.flash();
  }
  materials() {
    const n = this.n, k = this.kz, fixN = nn => nn.mul(vec3(k, k, 1)).normalize(), each = (o, f) => o?.traverse(m => { if (m.isMesh) { m.frustumCulled = false; m.receiveShadow = true; m.castShadow = false; f(m); } }), done = new Map();
    const conv = src => { if (done.has(src)) return done.get(src); const glow = src.name.startsWith('prong_glow'), arms = src.name.startsWith('arms'), m = new THREE.MeshPhysicalNodeMaterial({ color: src.color, roughness: src.roughness, metalness: src.metalness }), orm = src.roughnessMap ? texture(src.roughnessMap).toVar() : null; if (src.map) m.colorNode = (t => vec4(arms ? t.mul(mix(.86, .33, luminance(t))) : t.mul(.76), 1))(texture(src.map).rgb); const base = m.colorNode?.rgb; if (base && !glow) m.emissiveNode = base.mul(U.ambSide.mul(.10).add(U.ambTop.mul(.07))).mul(arms ? 1.5 : .8).mul(normalView.y.mul(.35).add(.65)); if (orm) { m.roughnessNode = orm.g; m.metalnessNode = orm.b; m.aoNode = orm.r; } m.name = 'vm_' + src.name; m.wet = arms ? .25 : .62; for (const t of [src.map, src.roughnessMap, src.normalMap]) if (t) t.anisotropy = 16;
      m.normalNode = src.normalMap ? fixN(normalMap(bump(src.normalMap), vec2(src.normalScale?.x || 1, src.normalScale?.y || 1))) : fixN(normalView);
      if (!arms && !glow && src.roughnessMap) { m.clearcoatNode = orm.b.oneMinus().mul(.55); m.clearcoatRoughnessNode = float(.06); }
      if (glow) { m.color.set(0x021a1a); m.emissiveNode = vec3(.05, .80, .95).mul(this.heat.mul(7).add(1.1).add(this.charge.mul(16)).add(sin(T.mul(5)).mul(.12))); }
      if (!glow) m.outputNode = Fn(() => { const l = output.r.max(output.g).max(output.b).mul(U.exposure).max(1e-4), e = l.sub(1).max(0); return vec4(output.rgb.mul(l.min(1).add(e.div(e.mul(.9).add(1)))).div(l), output.a); })(); // full sun on white ceramic keeps its detail
      done.set(src, m); return m; };
    for (const o of ['rifle_body', 'prongs', 'charging_lever', 'trigger', 'bottle', 'arm_L', 'arm_R']) each(n[o], m => { m.material = Array.isArray(m.material) ? m.material.map(conv) : conv(m.material); });
    // water: solid, cut flat at its level, which hangs under the top of the chamber
    const w = this.water = new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide, roughness: .06, metalness: 0 }); w.name = 'vm_water'; w.wet = .5; const h = positionWorld.sub(this.wc).dot(this.up), wave = sin(positionWorld.x.mul(140).add(T.mul(9))).mul(sin(positionWorld.z.mul(120).sub(T.mul(7)))).mul(this.fire.mul(.004).add(.0006)); const d = h.sub(this.level.add(wave)), rim = smoothstep(.0045, 0, d);
    w.maskNode = d.greaterThan(0); const cell = texture(W.caus, positionLocal.xy.mul(6).add(vec2(T.mul(.05), T.mul(-.12)))).r.mul(texture(W.caus, positionLocal.zx.mul(5).sub(T.mul(.04))).g).mul(9), bub = smoothstep(.70, .78, texture(W.caus, positionLocal.zy.mul(9).add(vec2(T.mul(.03), T.mul(-.35)))).b), f = normalView.dot(positionViewDirection).abs().oneMinus();
    w.colorNode = mix(vec3(.02, .30, .36), vec3(.03, .45, .50), cell.min(1)); w.normalNode = select(frontFacing, fixN(normalView), cameraViewMatrix.transformDirection(this.up).negate()); w.emissiveNode = vec3(.02, .62, .78).mul(cell.pow(1.4).mul(.55).add(.14).add(f.pow(2.5).mul(.9))).add(vec3(.5, 1, 1).mul(rim.mul(.9))).add(vec3(.25, .7, .8).mul(bub).mul(.5)).mul(this.charge.mul(5).add(this.fire.mul(1.5)).add(.75));
    each(n.water, m => { m.material = w; m.renderOrder = 1; });
    const gl = new THREE.MeshPhysicalNodeMaterial({ transparent: true, depthWrite: false, roughness: .04, metalness: 0, side: THREE.FrontSide }); gl.name = 'vm_glass'; gl.wet = .85; const fr = float(1).sub(normalView.dot(positionViewDirection).abs()).pow(3.2); gl.colorNode = vec3(.02, .05, .05); gl.normalNode = fixN(normalView); gl.opacityNode = fr.mul(.62).add(.10); gl.specularIntensity = 1; each(n.glass, m => { m.material = gl; m.receiveShadow = false; m.renderOrder = 6; });
    // reflex sight: the ring sits at infinity, so it stays on target when the gun moves
    const og = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }); og.name = 'vm_optic'; this.axis = uniform(V(0, 0, -1)); og.outputNode = Fn(() => { const p = positionView.xy.div(positionView.z.negate()).div(k), a = this.axis.xy.div(this.axis.z.negate()).div(k), q = p.sub(a).mul(57.3).toVar(), r = q.length(), px = float(.035), ring = smoothstep(px.add(.045), .045, abs(r.sub(1.15))), dot = smoothstep(.13, .05, r), tick = smoothstep(.07, .02, abs(q.x)).mul(step(1.2, q.y.negate())).mul(step(q.y.negate(), 1.9)).add(smoothstep(.07, .02, abs(q.y)).mul(step(1.2, abs(q.x))).mul(step(abs(q.x), 1.9))), c = vec3(.25, 1, .95), v = ring.mul(.8).add(dot.mul(1.5)).add(tick.mul(.8)).min(1.5), e = uv().sub(.5).length().mul(2); const film = smoothstep(.75, 1.0, e).mul(.22).add(.05), col = c.mul(v.mul(3.2).div(U.exposure)).add(vec3(.10, .32, .30).mul(film)); return vec4(col, v.mul(.9).add(film).min(1)); })();
    each(n.optic_glass, m => { m.material = og; m.receiveShadow = false; m.renderOrder = 7; });
  }
  flash() { // star of pressurised spray at the muzzle
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }); m.name = 'vm_flash'; const q = uv().sub(.5).mul(2), r = q.length(), a = atan(q.y, q.x), n = texture(W.caus, vec2(a.mul(.32).add(this.seed), r.mul(.12).add(this.seed.mul(.7)))).b, st = smoothstep(.15, .8, n).mul(1.2).add(.12), g = exp(r.mul(r).mul(-26)).mul(2.2).add(smoothstep(st, 0, r).pow(2).mul(1.1)); m.outputNode = vec4(mix(vec3(.10, .75, 1), vec3(.9, 1, 1), g.min(1).pow(2)).mul(6), g.mul(this.fire).min(1).mul(smoothstep(1, .7, r)));
    this.fl = new THREE.Mesh(new THREE.PlaneGeometry(.34, .34), m); this.fl.frustumCulled = false; this.fl.position.copy(this.n.muzzle.position); this.g.children[0].add(this.fl); this.fl.visible = false; this.fl.renderOrder = 9;
  }
  muzzle(o = V()) { return this.n.muzzle.getWorldPosition(o); }
  busy() { return this.rl >= 0 || this.alt > 0; }
  step(dt) {
    const G = this.G, P = G.player, i = input, cam = G.cam, on = !P.frozen; this.cool -= dt; this.altCd = Math.max(0, this.altCd - dt);
    const aim = i.aim && this.rl < 0 && !P.running; this.aimK = damp(this.aimK, aim ? 1 : 0, 15, dt); if (this.aimK < .001) this.aimK = 0; this.runK = damp(this.runK, P.running && this.rl < 0 && !i.fire ? 1 : 0, 9, dt);
    if (i.reload && this.rl < 0 && this.ammo < MAG && !this.alt) this.reload(); i.reload = false; if (this.ammo <= 0 && this.rl < 0 && this.cool < -.12 && !this.alt) this.reload();
    if (on && i.fire && this.rl < 0 && this.cool <= 0 && this.ammo > 0 && !this.alt && this.runK < .5) this.shoot();
    if (i.alt && on && !this.alt && this.altCd <= 0 && this.rl < 0) { this.alt = 1e-3; G.sound?.charge(); } i.alt = false; if (this.alt) { this.alt += dt; if (this.alt > .62) { this.alt = 0; this.altCd = 9; this.anchor(); } } this.charge.value = damp(this.charge.value, this.alt ? ss(0, .6, this.alt) : 0, 16, dt);
    this.pend = this.pend.filter(h => { h.t -= dt; if (h.t > 0) return true; h.f(); return false; });
    this.heat.value *= Math.exp(-dt * 3.2); this.fire.value *= Math.exp(-dt * 26); this.fl.visible = this.fire.value > .02;
    this.pose(dt);
  }
  pose(dt) {
    const G = this.G, P = G.player, n = this.n, R = this.rest, t = T.value, a = this.aimK, ae = a * a * (3 - 2 * a), D = Math.PI / 180; this.pos.step(dt); this.rot.step(dt); const lx = Math.max(-4, Math.min(4, P.lookV.x)), ly = Math.max(-4, Math.min(4, P.lookV.y)); const sw = this.sway.step(dt, lx, ly, 0);
    const b = P.bob * Math.PI * 2, w = Math.min(1, P.speed / 5) * (P.ground ? 1 : .25), q = 1 - ae * .86, r = this.runK, eye = R.sight_eye.p;
    const p = V().copy(POSE.hip.p).lerp(POSE.run.p, r).lerp(V(-eye.x, -eye.y, -eye.z), ae), e = V().copy(POSE.hip.r).lerp(POSE.run.r, r).multiplyScalar(1 - ae);
    // breathing, walking, turning
    p.x += (Math.sin(b) * .0105 * w * (1 + r * 1.9) + sw.x * .0075) * q; p.y += (-Math.abs(Math.cos(b)) * .0105 * w * (1 + r) + Math.sin(t * 1.35) * .0014 - sw.y * .006 + P.land.p.y * .22) * q; p.z += (this.pos.p.z); p.x += this.pos.p.x * q; p.y += this.pos.p.y * q; e.x += (sw.y * -1.7 + Math.sin(t * 1.1 + 1) * .22 + Math.cos(b * 2) * .4 * w) * q; e.y += (sw.x * 2.0 + Math.sin(t * .8) * .22 + Math.sin(b) * .9 * w * (1 + r * 2)) * q; e.z += (sw.x * 2.6 + Math.sin(b) * 1.2 * w - P.roll * 60) * q;
    const sl = P.slideK * q; p.y += .018 * sl; p.x -= .010 * sl; e.z += 15 * sl; e.x += 2 * sl; const L = this.reloadPose(dt); p.add(L.p); e.add(L.e); if (this.alt) { const c = this.charge.value; p.z += .025 * c; p.x += (Math.sin(t * 91) * .0011) * c; p.y += Math.sin(t * 77) * .0011 * c; e.x += 1.4 * c; }
    this.g.position.copy(p); this.g.rotation.set((e.x + this.rot.p.x) * D, (e.y + this.rot.p.y) * D, (e.z + this.rot.p.z) * D, 'YXZ');
    const k = Math.tan(G.cam.fov * D / 2) / Math.tan((VM - ae * 8) * D / 2); this.kz.value = k; this.root.scale.set(k, k, 1);
    n.trigger.rotation.x = -.35 * Math.min(1, this.fire.value * 1.5 + (input.fire ? .5 : 0)); n.prongs.rotation.z = this.spin = (this.spin || 0) * Math.exp(-dt * 4) + this.charge.value * dt * 22; n.charging_lever.position.copy(R.charging_lever.p); n.charging_lever.position.z += this.fire.value * .012 + L.lever * .044;
    // water level: hang the liquid under the "top" of the chamber, wherever that is now, and let it slosh
    G.cam.updateMatrixWorld(); const acc = V().copy(P.v).sub(this.lastV).divideScalar(Math.max(dt, .004)); this.lastV.copy(P.v); const s = this.slosh; if (this.fire.value > .9) s.kick((this.R() - .5) * 2.4, 0, (this.R() - .5) * 2.4); s.step(dt, -acc.x * .012, 0, -acc.z * .012);
    this.up.value.set(s.p.x + Math.sin(t * 2.3) * .012, 1, s.p.z + Math.cos(t * 1.9) * .012).normalize(); const o = this.wmesh ||= (() => { let m; n.water.traverse(c => { if (c.isMesh) m = m || c; }); m.geometry.computeBoundingBox(); return m; })(), bb = o.geometry.boundingBox, v = V(); let lo = 1e9, hi = -1e9; o.updateWorldMatrix(true, false); const c0 = bb.getCenter(V()).applyMatrix4(o.matrixWorld); this.wc.value.copy(c0);
    for (let i = 0; i < 8; i++) { v.set(i & 1 ? bb.max.x : bb.min.x, i & 2 ? bb.max.y : bb.min.y, i & 4 ? bb.max.z : bb.min.z).applyMatrix4(o.matrixWorld).sub(c0); const h = v.dot(this.up.value); lo = Math.min(lo, h); hi = Math.max(hi, h); }
    const want = this.rl >= 0 ? this.fillAt : this.ammo / MAG; this.fill = damp(this.fill, want, this.rl >= 0 ? 7 : 12, dt); this.level.value = hi - (hi - lo) * (.02 + .96 * this.fill);
    this.axis.value.set(0, 0, -1).applyQuaternion(this.g.quaternion); this.axis.value.x *= k; this.axis.value.y *= k;
  }
  R() { return this.G.rand(); }
  reload() { this.rl = 0; this.fillAt = this.ammo / MAG; this.G.sound?.reload(); }
  reloadPose(dt) { // 0-.35 tilt and grab, .35-.7 old bottle out, .7-1.25 new one in, 1.25 seat, 1.4 water rushes up, 1.75 back
    const z = { p: V(0, 0, 0), e: V(0, 0, 0), lever: 0 }, n = this.n, R = this.rest; if (this.rl < 0) { n.arm_L.position.copy(R.arm_L.p); n.arm_L.quaternion.copy(R.arm_L.q); n.bottle.position.copy(R.bottle.p); n.bottle.quaternion.copy(R.bottle.q); n.bottle.visible = true; return z; }
    const was = this.rl; this.rl += dt; const t = this.rl, tilt = ss(0, .32, t) * (1 - ss(1.45, 1.85, t)), hold = ss(.05, .32, t) * (1 - ss(1.38, 1.75, t)), out = ss(.36, .66, t) * (1 - ss(.78, 1.22, t)), seat = Math.exp(-Math.pow((t - 1.24) / .05, 2)), pop = Math.exp(-Math.pow((t - .36) / .05, 2));
    z.p.set(-.012 * tilt, .028 * tilt + seat * .012, .02 * tilt); z.e.set(9 * tilt + seat * 2.5 - pop * 2, 6 * tilt, -21 * tilt + pop * 2); z.lever = ss(1.3, 1.38, t) * (1 - ss(1.42, 1.5, t));
    const B = R.bottle.p, grip = V(B.x - R.arm_L.p.x, B.y - R.arm_L.p.y - .05, B.z - R.arm_L.p.z + .02).multiplyScalar(hold), drop = V(-.10, -.34, .10).multiplyScalar(out); n.arm_L.position.copy(R.arm_L.p).add(grip).add(drop); n.arm_L.quaternion.copy(R.arm_L.q); n.arm_L.rotateZ(-.25 * out); n.arm_L.rotateX(-.35 * out); n.bottle.position.copy(B).add(t > .36 && t < 1.24 ? drop : V(0, 0, 0)); n.bottle.quaternion.copy(R.bottle.q); if (t > .36 && t < 1.24) { n.bottle.rotateZ(-.25 * out); n.bottle.rotateX(-.35 * out); }
    this.fillAt = t < .36 ? this.ammo / MAG : t < 1.26 ? 0 : 1; if (was < .37 && t >= .37) this.vent(); if (was < 1.24 && t >= 1.24) { this.slosh.kick(3, 0, 2); this.heat.value = .35; } if (t > 1.85) { this.rl = -1; this.ammo = MAG; this.fill = 1; } return z;
  }
  vent() { const p = this.n.bottle.getWorldPosition(V()), c = this.G.cam.matrixWorld.elements; this.G.drops.burst(p, 14, 1.2, { life: 1.1, size: .006, lift: 3.4, glow: .5, spread: .03 }, [c[0] * -.4, .4, c[2] * -.4], this.G.rand); }
  aimRay(spread = 0) { const c = this.G.cam; c.updateMatrixWorld(); const d = V((this.R() - .5) * spread, (this.R() - .5) * spread, -1).normalize().transformDirection(c.matrixWorld); return { o: V().setFromMatrixPosition(c.matrixWorld), d }; }
  shoot() {
    const G = this.G; this.ammo--; this.shots++; this.cool = .112; const a = this.aimK, { o, d } = this.aimRay(.004 + (1 - a) * .017), m = this.muzzle(), far = 420; const w = rayWorld(G, o, d, far), c = G.mobs?.ray(o, d, w ? w.t : far), end = c ? c.t : w ? w.t : far, hit = V().copy(o).addScaledVector(d, end), dir = V().subVectors(hit, m), len = dir.length(); dir.divideScalar(len);
    G.fx.bolts.add(m, dir, len, { w: .013 }); this.pend.push({ t: len / 240, f: () => { if (c) c.hit(24, d, hit); else if (w) { G.fx.splash({ p: hit, n: w.n, what: w.what }, 1); } else { const s = seaAt(hit.x, hit.z); if (hit.y > s - 5) G.fx.hitSea(hit.x, hit.z, .4); } } });
    this.fire.value = 1; this.seed.value = this.R(); this.heat.value = Math.min(1, this.heat.value + .2); this.fl.rotation.z = this.R() * 6; const s = (.5 + this.R() * .4) * (1 - a * .62); this.fl.scale.set(s, s, s); const k = 1 - a * .45; this.pos.kick((this.R() - .5) * .16 * k, .10 * k, .95 * (1 - a * .35)); this.rot.kick(62 * k, (this.R() - .5) * 46 * k, (this.R() - .5) * 90 * k); G.player.kick.kick(.13 + .05 * k, (this.R() - .5) * .12, (this.R() - .5) * .10); G.player.pitch += .0035 * (1 - a * .3); G.fx.flash(m, 7 * Math.min(1, .3 + len * .12));
    G.drops.burst(m, 5, 1.6, { life: .7, size: .006, lift: 6, glow: .9, spread: .02 }, [dir.x * .9, dir.y * .9 + .3, dir.z * .9], G.rand); G.sound?.shot(this.shots); G.onShot?.();
  }
  anchor() { // one heavy round into the sky (or anywhere: the column falls where it points)
    const G = this.G, { o, d } = this.aimRay(0), m = this.muzzle(); let t = d.y > .05 ? (seaAt(o.x, o.z) - o.y) / d.y : 1e9; for (let i = 0; i < 4 && t < 1e8; i++) t = (seaAt(o.x + d.x * t, o.z + d.z * t) - o.y) / d.y; const w = rayWorld(G, o, d, Math.min(t, 400)), end = Math.min(t, w ? w.t : 400), hit = V().copy(o).addScaledVector(d, end), dir = V().subVectors(hit, m), len = dir.length(); dir.divideScalar(len); const sp = 260;
    G.fx.bolts.add(m, dir, len, { speed: sp, tail: 70, w: .10 }); for (let i = 0; i < 110; i++) { const u = (i / 110) ** 1.6 * Math.min(len, 130); G.drops.add(m.x + dir.x * u, m.y + dir.y * u, m.z + dir.z * u, (this.R() - .5) * .6, (this.R() - .5) * .6, (this.R() - .5) * .6, { life: 1.6 + this.R(), size: (.004 + this.R() ** 3 * .016) * (1 + u * .04), lift: 1.5, glow: .5 }); }
    this.fire.value = 1.6; this.seed.value = this.R(); this.fl.scale.setScalar(2.6); this.heat.value = 1; this.pos.kick(0, .3, 2.3); this.rot.kick(210, 20, -90); G.player.kick.kick(.75, .1, -.1); G.player.shake += .55; G.fx.flash(m, 26); G.sound?.anchor(); this.ammo = Math.max(0, this.ammo - 6); this.slosh.kick(5, 0, 5);
    const x = hit.x, z = hit.z; this.pend.push({ t: len / sp, f: () => { if (w && w.t < t) G.fx.splash({ p: hit, n: w.n, what: w.what }, 4); G.slam(x, z); } });
  }
}
