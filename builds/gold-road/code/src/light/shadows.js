// Shadows of the sun: five rings around the camera, each a depth picture along the sun. The reading (wgsl.js, sunShade) is sharp where things touch and softens with the height of what blocks the sun.
// Playing (play() below): the rings only hold what stands still, so they are drawn when the camera has left their middle, one a picture, and nobody can see when. The car and she have pictures of their own that travel with them (who, L.c.moving). Film: draw(), everything in every ring.
import * as THREE from 'three/webgpu'; import { Fn, vec2, vec3, vec4, float, uniform, texture, positionWorld, positionView, normalWorld, cameraWorldMatrix, screenCoordinate, fract, dot, select, If, wgslFn } from 'three/tsl';
import { AXIS, RINGS, SIZE, BACK, SPAN } from './wgsl.js'; import { sunShade } from './nodes.js'; import { cam } from '../frame/motion.js'; import { share } from '../frame/lean.js'; import { L as LEVEL } from '../shared/level.js';
const R = new THREE.Vector3(...AXIS.R), U = new THREE.Vector3(...AXIS.U), L = new THREE.Vector3(...AXIS.L), _f = new THREE.Vector3(), _p = new THREE.Vector3();
// Two numbers per pixel that change with every picture, spread evenly
export const noise2 = Fn(() => { const p = screenCoordinate.xy, i = q => fract(fract(dot(q, vec2(.06711056, .00583715))).mul(52.9829189)), c = float(cam.count.bitAnd(63)); return vec2(fract(i(p).add(c.mul(.61803399))), fract(i(p.yx.add(vec2(37, 113))).add(c.mul(.75487767)))); });
// The true plane of the triangle, from its position in front of the camera (exact also far from the middle of the world)
const anyOfFour = wgslFn('fn anyOfFour(v: f32) -> f32 { let a = min(v + abs(dpdxFine(v)), 1.); return min(a + abs(dpdyFine(a)), 1.); }');
export const flatNormal = Fn(() => cameraWorldMatrix.mul(vec4(positionView.dFdx().cross(positionView.dFdy()).normalize(), 0)).xyz);
export const aimRing = (camera, ring, half, texel, ahead, eye) => {
  _p.copy(eye).addScaledVector(_f, ahead); const u = Math.round(_p.dot(R) / texel) * texel, v = Math.round(_p.dot(U) / texel) * texel, d = Math.round(_p.dot(L)); ring.value.set(u, v, d, half);
  camera.position.set(0, 0, 0).addScaledVector(R, u).addScaledVector(U, v).addScaledVector(L, d + BACK); camera.matrix.makeBasis(R, U, L).setPosition(camera.position); camera.matrix.decompose(camera.position, camera.quaternion, camera.scale); camera.updateMatrixWorld(true);
};
export const setForward = camera => { camera.getWorldDirection(_f); };
// how far the middle of a ring is from where it should be now, as a share of its half width
export const offRing = (ring, half, ahead, eye) => { _p.copy(eye).addScaledVector(_f, ahead); const v = ring.value; return Math.max(Math.abs(_p.dot(R) - v.x), Math.abs(_p.dot(U) - v.y)) / half; };
class SunShadowNode extends THREE.ShadowBaseNode {
  static get type() { return 'GoldSunShadowNode'; }
  constructor(light, make) { super(light); this.make = make; this.nodeType = 'vec3'; }
  updateBefore() {}                                                                                       // drawn by Shadows.draw, before the picture
  setup(b) { return this.make(b); }
}
export class Shadows {
  constructor(ctx, { rings = RINGS } = {}) {
    this.ctx = ctx; this.half = rings; this.on = uniform(1); this.slack = uniform(0); /* metres per metre from the eye, see wgsl.js */ this.few = uniform(+(!ctx.film && LEVEL.mem > 1)); this.tints = []; this.extra = []; this.count = 0; this.every = [1, 1, 1, 4, 30]; this.loose = .15; this.state = undefined; this.names = rings.map((_, i) => 'Shadow ring ' + i);
    const d = this.map = new THREE.DepthTexture(SIZE, SIZE, THREE.FloatType, undefined, undefined, undefined, undefined, undefined, undefined, undefined, rings.length + (ctx.film ? 0 : 2)); d.name = 'sun depth'; d.compareFunction = null; d.minFilter = d.magFilter = THREE.NearestFilter;
    this.rt = new THREE.RenderTarget(SIZE, SIZE, { count: 0, depth: d.image.depth, useArrayDepthTexture: true, depthTexture: d }); d.isArrayTexture = true;
    this.rings = rings.map(h => uniform(new THREE.Vector4(0, 0, 0, h))); this.cams = rings.map(h => new THREE.OrthographicCamera(-h, h, h, -h, 0, SPAN)); this.tex = texture(d);
    const s = ctx.sun; s.castShadow = true; s.shadow.mapSize.set(16, 16); s.shadow.autoUpdate = false; this.node = s.shadow.shadowNode = new SunShadowNode(s, b => this.shade(b.material)); this.flat = null; this.keep = new Map(); if (ctx.film) return;
    // who: set by the game, gives [the car, her, does she sit in it]. half: what has room in their picture, in metres
    this.once = new WeakMap(); this.who = null; this.movers = [2.9, 1.4].map((h, i) => ({ h, name: ['Shadow of the car', 'Shadow of her'][i], mid: new THREE.Vector3(0, .9, 0), cam: new THREE.OrthographicCamera(-h, h, h, -h, 0, SPAN), box: uniform(new THREE.Vector4()), carry: uniform(new THREE.Matrix4()), was: new THREE.Matrix4(), at: -99, stage: new THREE.Scene(), shift: new THREE.Vector4() /* the same as carry, only as a way along R, U, L: for whoever needs no more (src/paint/rays.js) */ })); this.stage = new THREE.Scene(); this.done = rings.map(() => -1e9); ctx.sunRings = this;
    for (const s of [this.stage, ...this.movers.map(m => m.stage)]) s.matrixWorldAutoUpdate = false; share([this.slack, this.few, ...this.rings, ...this.movers.flatMap(m => [m.box, m.carry])]);
  }
  // what is left of the sun at this pixel, in colour
  // Playing: leaves ask twice, for the light that falls on them and for the light that comes through. Same material, same answer, so it is worked out once (.toVar). Who asks outside the light has to do it in the open, not inside an If (docs/frame.md)
  shade(material = {}) { if (!this.movers || !material.isMaterial || !material.sunOnce) return this._shade(material); return this.once.get(material) || (this.once.set(material, this._shade(material).toVar()), this.once.get(material)); }
  _shade(material) {
    return Fn(() => {
      const n = noise2().toVar(), away = material.sunBehind ? float(1) : dot(normalWorld, vec3(...AXIS.L)), out = vec3(1).toVar(), flat = flatNormal().toVar();
      if (this.pass) return this._once(material, n, away, out, flat);
      If(this.on.greaterThan(.5), () => { out.assign(vec3(select(away.greaterThan(0), sunShade(this.tex, positionWorld, flat, ...this.rings, ...(this.movers ? [...this.movers.map(m => m.box), ...this.movers.map(m => m.carry), positionView.length().mul(this.slack).min(.15), this.few] : []), n), float(0)))); });
      If(out.x.greaterThan(0), () => { for (const t of this.tints) out.mulAssign(t(positionWorld, n)); if (material.sunMask) out.mulAssign(material.sunMask); /* leaves that know their own shade, src/buildings/material.js */ }); return out;
    })();
  }
  // Mac (once.js): the answer for this point is there already. Only a point the first pass did not draw reads the rings itself
  // A chip colours blocks of four points, also those of them that lie outside the triangle. One point of the block that finds itself is enough for all four, else the whole block waits for the long way (M, his M2: without this the pass gained nothing)
  _once(material, n, away, out, flat) {
    const o = this.pass.node.toVar(), far = positionView.z.negate(), lit = this.pass.lit, own = select(o.w.sub(far).abs().lessThan(far.mul(.002).add(.004)), 1, 0), mine = lit.greaterThan(.5).and(anyOfFour(own).greaterThan(.5)).toVar();
    If(this.on.greaterThan(.5), () => {
      
      If(away.lessThanEqual(0), () => { out.assign(vec3(0)); }).ElseIf(mine, () => { out.assign(o.xyz); }).Else(() => {
        out.assign(vec3(sunShade(this.tex, positionWorld, flat, ...this.rings, ...this.movers.map(m => m.box), ...this.movers.map(m => m.carry), positionView.length().mul(this.slack).min(.15), this.few, n)));
        If(out.x.greaterThan(0), () => { for (const t of this.tints) out.mulAssign(t(positionWorld, n)); });
      });
    }); if (material.sunMask) out.mulAssign(material.sunMask); return out;
  }
  // Playing: which rings this picture draws and where they lie. Whoever fills a list for the sun asks first (src/buildings/crowd.js), the same answer for everybody in one picture
  plan(eye = this.ctx.camera) {
    const { ctx, rings, half } = this, n = this.count, all = n < 2 || !!ctx.view?.fresh, T = this.todo ||= [], at = this.eye ||= new THREE.Vector3(); if (this.planned === ctx.frame && this.planEye === eye && this.planAll === all) return T;
    this.planned = ctx.frame; this.planEye = eye; this.planAll = all; T.length = 0; eye.updateMatrixWorld(); setForward(eye); at.setFromMatrixPosition(eye.matrixWorld); (this.ahead ||= new THREE.Vector3()).copy(_f);
    const c = LEVEL.c, want = this.want ||= []; for (let i = 0; i < half.length; i++) want[i] = Math.max((n - this.done[i]) / c.rings[i], offRing(rings[i], half[i], i > 3 ? 0 : half[i] * .66, at) / (i ? .15 : .4));
    if (LEVEL.one && LEVEL.slow && !all) { if (want[0] >= 1) T.push([0, want[0]]); let i = 1; for (let k = 2; k < want.length; k++) if (want[k] > want[i]) i = k; if (want[i] >= 1) T.push([i, want[i]]); return T; }
    for (let left = all ? 9 : 1; ;) { let i = 0; for (let k = 1; k < want.length; k++) if (want[k] > want[i]) i = k; const w = want[i]; if (!all && w < 1 || w < 0 || left <= 0 && w < 2.2 || T.length > 1 && !all) return T; want[i] = -1; left--; T.push([i, w]); }      // two rings only when one is far behind: a quick turn
  }
  // the four sides of what these rings see, as planes that look inwards (a, b, c, d each), into F from o on. 0: no ring in this picture, 1: everything
  sides(eye, F, o) {
    const T = this.plan(eye); if (!T.length) return 0; if (this.planAll) return 1; let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9;
    for (const [i] of T) { const h = this.half[i]; _p.copy(this.eye).addScaledVector(this.ahead, i > 3 ? 0 : h * .66); const u = _p.dot(R), v = _p.dot(U), m = h + h * 2 / SIZE; u0 = Math.min(u0, u - m); u1 = Math.max(u1, u + m); v0 = Math.min(v0, v - m); v1 = Math.max(v1, v + m); }
    F.set([R.x, R.y, R.z, -u0, -R.x, -R.y, -R.z, u1, U.x, U.y, U.z, -v0, -U.x, -U.y, -U.z, v1], o); return 2;
  }
  // Playing. Things that move first, then the ring that waits longest: too old (L.c.rings) or the camera too far from its middle. busy: something else heavy is in this picture (a water mirror)
  play(eye = this.ctx.camera, busy = false) {
    if (!this.on.value) return; const { ctx, cams, rings, half } = this, r = ctx.renderer, had = this.planned === ctx.frame && !this.planAll, T = this.plan(eye), all = this.planAll, at = this.eye, n = this.count++, first = n < 2; _f.copy(this.ahead); if (all && had) ctx.crowd?.cast?.(eye); /* a cut after the list was made */
    this.slack.value = ctx.crowd?.on ? 2.3 / ctx.crowd.scale(eye, 1) : 0;      // both shapes may be wrong by what crowd.js allows at this distance
    const was = r.getRenderObjectFunction(), mat = this.node.getShadowMaterial(), [car, her, inside] = this.who?.() || []; this.state = THREE.RendererUtils.resetRendererState(r, this.state); r.setClearColor(0, 0); r.setRenderObjectFunction(this.object ||= this.pick());
    this.moving(0, car, inside ? her : null, first, n, mat); this.moving(1, inside ? null : her, null, first, n, mat);
    this.drawn = 0;
    for (const [i, w] of T) {
      if (busy && !all && (LEVEL.one && LEVEL.slow ? i ? w < 4 : ctx.mirrored === ctx.frame : w < 2.2)) continue;      // one beside a mirror only when it is far behind
      if (!this.drawn++) { const l = this.stage.children; l.length = 0; for (const o of ctx.scene.children) if (o !== car && o !== her) l.push(o); this.stage.overrideMaterial = mat; }
      const h = half[i]; aimRing(cams[i], rings[i], h, h * 2 / SIZE, i > 3 ? 0 : h * .66, at); this.done[i] = n; this.stage.name = this.names[i]; this.ring = i; r.setRenderTarget(this.rt, i); r.render(this.stage, cams[i]);
    }
    r.setRenderObjectFunction(was); THREE.RendererUtils.restoreRendererState(r, this.state);
  }
  pick() { return (o, s, c, g, m, group, lights, clip, pass) => { if (o.castShadow !== true || o.userData.far && this.ring < 4) return; const r = this.ctx.renderer; if (m.shadowSide === null) m.shadowSide = THREE.DoubleSide; o.onBeforeShadow(r, o, c, c, g, s.overrideMaterial, group); r.renderObject(o, s, c, g, m, group, lights, clip, pass); o.onAfterShadow(r, o, c, c, g, s.overrideMaterial, group); }; }
  // the picture of one moving thing, and of whoever sits in it. In between its shadow is carried along with it
  moving(i, o, inside, first, n, mat) {
    const m = this.movers[i], v = m.box.value, r = this.ctx.renderer; if (!o || !o.visible || !o.parent) { v.w = 0; m.at = -99; return; }
    if (!first && v.w && n - m.at < (i ? LEVEL.c.moving : Math.max(2, LEVEL.c.moving) /* the car is stiff, its picture is carried along exactly */)) { m.carry.value.copy(o.matrixWorld).invert().premultiply(m.was); _p.copy(m.mid).applyMatrix4(o.matrixWorld).sub(m.spot).negate(); m.shift.set(_p.dot(R), _p.dot(U), _p.dot(L), 0); return; }
    if (i === 0 && !m.sized) { m.sized = true; const b = new THREE.Box3(), q = new THREE.Box3(), back = new THREE.Matrix4().copy(o.matrixWorld).invert(); o.traverse(x => { if (x.isMesh && x.castShadow) { q.setFromObject(x); if (!q.isEmpty() && q.getSize(_p).length() < 12) b.union(q.applyMatrix4(back)); } }); if (!b.isEmpty()) { b.getCenter(m.mid); m.h = Math.min(4, b.getSize(_p).length() / 2 + .35); const c = m.cam; c.left = c.bottom = -m.h; c.right = c.top = m.h; c.updateProjectionMatrix(); } }
    m.was.copy(o.matrixWorld); m.carry.value.identity(); m.shift.set(0, 0, 0, 0); m.at = first ? n - i : n; const at = (m.spot ||= new THREE.Vector3()).copy(m.mid).applyMatrix4(o.matrixWorld), f = _f.clone(); _f.set(0, 0, 0); aimRing(m.cam, m.box, m.h, .001, 0, at); _f.copy(f);
    const l = m.stage.children; l.length = 0; l.push(o); if (inside?.visible && at.distanceTo(this.eye) < 3.2) l.push(inside); /* she sits behind dark glass, 190,000 triangles: only for an eye in the car or right beside it */ m.stage.overrideMaterial = mat; m.stage.name = m.name; this.ring = 5 + i; r.setRenderTarget(this.rt, 5 + i); r.render(m.stage, m.cam);
  }
  draw(eye = this.ctx.camera, busy = false) {
    if (!this.on.value) return; if (this.movers) return this.play(eye, busy);
    const { ctx, cams, rings } = this, r = ctx.renderer, scene = ctx.scene; eye.updateMatrixWorld(); setForward(eye); _p.setFromMatrixPosition(eye.matrixWorld); const at = this.eye ||= new THREE.Vector3(); at.copy(_p); const n = this.count++;
    const was = r.getRenderObjectFunction(), name = scene.name; this.state = THREE.RendererUtils.resetRendererAndSceneState(r, scene, this.state); scene.overrideMaterial = this.node.getShadowMaterial(); r.setClearColor(0, 0); const auto = scene.matrixWorldAutoUpdate;
    r.setRenderObjectFunction(this.object ||= (o, s, c, g, m, group, lights, clip, pass) => { if (o.castShadow !== true || o.userData.far && this.ring < 4) return; if (m.shadowSide === null) m.shadowSide = THREE.DoubleSide; o.onBeforeShadow(r, o, c, c, g, s.overrideMaterial, group); r.renderObject(o, s, c, g, m, group, lights, clip, pass); o.onAfterShadow(r, o, c, c, g, s.overrideMaterial, group); });
    for (let i = 0; i < cams.length; i++) {
      const h = this.half[i], e = this.every[i]; if (n > 1 && n % e !== i % e && at.distanceTo(this.last?.[i] || at) < h * (i ? .15 : this.loose)) continue; ((this.last ||= [])[i] ||= new THREE.Vector3()).copy(at);
      aimRing(cams[i], rings[i], h, h * 2 / SIZE, i > 3 ? 0 : h * .66, at); scene.name = this.names[i]; this.ring = i; r.setRenderTarget(this.rt, i); r.render(scene, cams[i]); for (const f of this.extra) f(r, cams[i], i); scene.matrixWorldAutoUpdate = false;
    }
    scene.matrixWorldAutoUpdate = auto; scene.name = name; r.setRenderObjectFunction(was); THREE.RendererUtils.restoreRendererAndSceneState(r, scene, this.state);
  }
  dispose() { this.rt.dispose(); this.map.dispose(); }
}
