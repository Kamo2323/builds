// Sun shadows in three rings: near (every picture), mid (every few pictures), far (whole planet strip, baked on demand).
import * as THREE from 'three/webgpu';
import { Fn, vec3, vec4, float, positionWorld, normalWorld, shadow, uniform, If, max, abs, smoothstep, mix, texture, vec2 } from 'three/tsl';
import { SUN, sunLit } from './env.js'; import { share } from './lean.js'; import { L } from './level.js'; import { view, shade } from './many.js';
// how many pictures pass between two drawings of a ring. The near one is drawn in every picture, or in every second one while the processor is slow, then the middle one takes a turn between
const NEAR = [1, 2, 2, 2], MID = [4, 8, 8, 8], MIDC = [4, 4, 4, 4, 6, 6, 8, 8];
class Caster extends THREE.Object3D { constructor() { super(); this.target = new THREE.Object3D(); this.castShadow = true; } }
const was = { f: new THREE.Vector3(), e: new THREE.Vector3(), k: 0 }; // the middle ring holds what the view sees and 27 degrees more. It is drawn again at once when the view has turned by 19 or widened
const _r = new THREE.Vector3(), _u = new THREE.Vector3(), _c = new THREE.Vector3();
export class SunShadow extends THREE.ShadowBaseNode {
  constructor(light, q) {
    super(light); this.many = []; this.rings = []; this.frame = this.f1 = 0; this.hot = false; this.opt = q;
    const L = SUN.clone().normalize(); _r.crossVectors(new THREE.Vector3(0, 1, 0), L).normalize(); _u.crossVectors(L, _r).normalize(); this.axR = _r.clone(); this.axU = _u.clone(); this.axL = L;
    this._ring(q.near ?? 2048, 17, 90, .00012, .028, 1.2); this._ring(q.mid ?? 2048, 70, 170, -.0003, .09, 1); this._ring(q.far ?? 4096, 400, 420, -.0006, .35, 1);
    for (const g of this.rings) g.s.autoUpdate = false;
    this.c0 = uniform(new THREE.Vector3()); this.c1 = uniform(new THREE.Vector3()); share([this.c0, this.c1]);
    this.farC = new THREE.Vector3(0, 30, -330); this.fit(2, this.farC, 0);
  }
  _ring(size, half, back, bias, nb, radius) {
    const l = new Caster(), s = new THREE.DirectionalLight().shadow; l.shadow = s; s.mapSize.set(size, size); s.bias = bias; s.normalBias = nb; s.radius = radius;
    const c = s.camera; c.layers.mask = 1 | 2 << this.rings.length; c.left = c.bottom = -half; c.right = c.top = half; c.near = .5; c.far = back * 2; c.updateProjectionMatrix(); this.rings.push({ l, s, half, back, size });
  }
  fit(i, p, snap = 1) { // snap to texels so shadow edges do not crawl
    const g = this.rings[i], t = snap ? g.half * 2 / g.size * 4 : .01, a = Math.round(p.dot(this.axR) / t) * t, b = Math.round(p.dot(this.axU) / t) * t, c = Math.round(p.dot(this.axL));
    _c.copy(this.axR).multiplyScalar(a).addScaledVector(this.axU, b).addScaledVector(this.axL, c); g.l.target.position.copy(_c); g.l.position.copy(_c).addScaledVector(this.axL, g.back); g.l.updateMatrixWorld(); g.l.target.updateMatrixWorld(); return _c;
  }
  update(eye, fwd) {
    const p = new THREE.Vector3(); this.frame++;
    const near = (this.hot && L.cpu < 3 || this.frame % NEAR[L.cpu] === 0) || this.force || this.all === 1; if (near) { p.copy(eye).addScaledVector(fwd, 11); this.c0.value.copy(this.fit(0, p)); this.rings[0].s.needsUpdate = true; }
    // all: somebody needs the shadows outside the view too. 1 asks for them, 2 says they are there
    const all = this.force || view.mir || this.all === 1, { pl } = view, wide = pl[0] * fwd.x + pl[1] * fwd.y + pl[2] * fwd.z; if (this.all === 1) this.all = 2;
    if (this.frame % Math.max(MID[L.cpu], MIDC[L.card]) === 1 || this.force || this.frame - this.f1 >= 4 && _c.copy(eye).addScaledVector(fwd, 46).distanceToSquared(this.c1.value) > 400 || !this.whole && (all || fwd.dot(was.f) < .945 || eye.distanceTo(was.e) > 1.5 || wide > was.k + .08)) { this.f1 = this.frame; /* after a quick turn the middle ring does not wait for its turn */ was.f.copy(fwd); was.e.copy(eye); was.k = wide; this.whole = all; p.copy(eye).addScaledVector(fwd, 46); this.c1.value.copy(this.fit(1, p)); this.rings[1].s.needsUpdate = true; }
    if (this.force) { this.rings[2].s.needsUpdate = true; }
    for (const w of [1, 2, 3]) if (w === 1 && near || w === 2 && this.rings[1].s.needsUpdate || w === 3 && this.force) { shade.on = false; if (w < 3 && !all && !this.wide) { const t = this.rings[w - 1].l.target.position; if (w === 1) shade.set(fwd, t.x, t.z, 40, NEAR[L.cpu] > 1 ? .12 : 0, .6); else shade.set(fwd, t.x, t.z, 130, .48, 1.6); } for (const c of [this.casters, ...this.many]) c?.cullRing(w, this.axR, this.axU, this.rings[w - 1].half, this.rings[w - 1].l.target.position, eye.x, eye.z); } shade.on = false;
    this.force = false;
  }
  setup(builder) {
    if (!this.nodes) { this.nodes = this.rings.map(g => { const n = shadow(g.l, g.s), f = n.setupRenderTarget; if (this.opt.thin) n.setupRenderTarget = function (...a) { const t = f.apply(this, a); t.depthTexture.type = THREE.UnsignedShortType; return t; }; return n; }); const n = this.nodes[0], u = n.updateShadow; n.updateShadow = f => { const back = this.peek?.('shadow'); u.call(n, f); back?.(); }; }
    this.setupShadowPosition(builder);
    const r = vec3(this.axR.x, this.axR.y, this.axR.z), u = vec3(this.axU.x, this.axU.y, this.axU.z), [n, m, f] = this.nodes, [g0, g1] = this.rings;
    const model = builder.context.lightingModel, plain = model && model.direct === THREE.PhysicalLightingModel.prototype.direct && !model.clearcoat && !model.sheen; // leaves and lacquer also show light from behind
    return Fn(() => {
      const lit = vec3(0).toVar(), all = () => {
      const d0 = positionWorld.sub(this.c0), d1 = positionWorld.sub(this.c1);
      const e0 = max(abs(d0.dot(r)), abs(d0.dot(u))).div(g0.half), e1 = max(abs(d1.dot(r)), abs(d1.dot(u))).div(g1.half);
      const w0 = smoothstep(.98, .8, e0), w1 = smoothstep(.98, .85, e1);
      // each ring is only read where it shows
      const a = w0.toVar(), b = w1.toVar(), s = float(0).toVar();
      If(a.lessThan(1), () => { If(b.lessThan(1), () => { s.assign(f); }); If(b.greaterThan(0), () => { s.assign(mix(s, m, b)); }); }); If(a.greaterThan(0), () => { s.assign(mix(s, n, a)); }); lit.assign(sunLit(positionWorld, s)); };
      if (plain) If(normalWorld.dot(vec3(this.axL.x, this.axL.y, this.axL.z)).greaterThan(-.01), all); else all(); return lit; // the colour of the sun is in here too, see main.js
    })();
  }
}
