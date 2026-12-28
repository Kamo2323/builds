// Film only: the light of the open sky and one real bounce. Every sub-picture picks another direction of the sky and draws the world along it: colour of the light each surface sends back, and how far along the direction it sits.
// A point that sees the sky that way gets its light, a blocked one gets what the blocker sends (sunlit flowers send pink). 64 sub-pictures together are 64 soft sky shadows of every leaf. L.skyShade in index.js.
import * as THREE from 'three/webgpu'; import { Fn, vec3, vec4, float, uniform, texture, wgslFn, wgsl, positionWorld, normalWorld, attribute, varying, dot, max, select, mix, fract, vec2, screenCoordinate } from 'three/tsl';
import { CONST, sunTap, AXIS } from './wgsl.js'; import { cam } from '../frame/motion.js';
const S = 2048, HALF = [13, 80], DEEP = 260, HIT = /* wgsl */`
fn skyHit(map: texture_2d<f32>, wide: texture_2d<f32>, p: vec3f, R: vec3f, U: vec3f, c0: vec4f, c1: vec4f) -> vec4f {
  let q = vec2f(dot(p, R), dot(p, U)); let a = q - c0.xy; if (max(abs(a.x), abs(a.y)) < c0.w * .97) { return textureLoad(map, vec2i(floor(vec2f(a.x, -a.y) / (c0.w * 2. / ${S}.) + ${S / 2}.)), 0); }
  let b = q - c1.xy; if (max(abs(b.x), abs(b.y)) < c1.w * .98) { return textureLoad(wide, vec2i(floor(vec2f(b.x, -b.y) / (c1.w * 2. / ${S}.) + ${S / 2}.)), 0); } return vec4f(0., 0., 0., -9999.);
}`;
const base = wgsl(CONST), hit = wgslFn(HIT), inSun = wgslFn(sunTap, [base]), _q = new THREE.Vector3(), _f = new THREE.Vector3();
export class SkyShade {
  constructor(ctx, L) {
    Object.assign(this, { ctx, L, plants: [], state: undefined }); this.on = uniform(0); this.sky = uniform(1); this.bounce = uniform(1); this.live = uniform(.55); this.pale = uniform(.45); this.ground = uniform(1); this.cool = uniform(new THREE.Vector3(1, 1, 1)); this.leaf = uniform(1); this.flush = uniform(1); this.R = uniform(new THREE.Vector3(1, 0, 0)); this.U = uniform(new THREE.Vector3(0, 0, 1)); this.D = uniform(new THREE.Vector3(0, 1, 0)); this.off = uniform(new THREE.Vector3());
    this.rings = HALF.map(h => uniform(new THREE.Vector4(0, 0, 0, h))); this.cams = HALF.map(h => new THREE.OrthographicCamera(-h, h, h, -h, 0, DEEP * 2));
    this.rts = HALF.map((_, i) => { const t = new THREE.RenderTarget(S, S, { type: THREE.FloatType, generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); t.texture.name = 'sky way ' + i; return t; }); this.tex = this.rts.map(t => texture(t.texture)); this.scene = new THREE.Scene();
    const m = this.solid = new THREE.NodeMaterial(); m.name = 'solid, sky way'; m.side = THREE.DoubleSide; m.lights = m.fog = m.toneMapped = false; m.blending = THREE.NoBlending; m.fragmentNode = this.sent(positionWorld, vec3(.31, .30, .275).mul(dot(normalWorld, vec3(...AXIS.L)).abs()));
  }
  // light a surface sends on: its colour times the sun it gets, plus a little of the sky. Fourth number: how far along the direction it is
  sent(p, colour) { const { L } = this, [, a, b, c, d] = L.shadows.rings, sun = inSun(L.shadows.tex, p.add(vec3(...AXIS.L).mul(.12)), a, b, c, d); return vec4(colour.mul(L.sunColour.mul(sun).add(vec3(.9, .95, 1.05))).div(Math.PI), dot(p, this.D)); }
  // plants: the Field of src/plants. Leaves near in full number, far away fewer and bigger
  addField(field, variants = field.used()) {
    this.field = field; [[5, 1], [7, .35]].forEach(([level, part], i) => {
      const v = field.view('sun', { variants, level, part }), m = new THREE.NodeMaterial(), vC = varying(vec3(0), 'wC'), vP = varying(vec3(0), 'wP'); m.name = 'leaves, sky way'; m.side = THREE.DoubleSide; m.lights = m.fog = m.toneMapped = false; m.blending = THREE.NoBlending;
      m.positionNode = Fn(() => { const c = field.corner(v), col = field.paint(c, attribute('uv', 'vec2')); vC.assign(col.R.mul(.55).add(col.T.mul(.55))); vP.assign(c.pos); return c.pos; })(); m.fragmentNode = this.sent(vP, vC); const o = field.mesh(v, [level], m, 'leaves, sky way ' + i); this.scene.add(o); this.plants.push({ v, o });
    });
  }
  // light on a surface at p facing n. w: share of the sky it sees. cool: colour and strength of the sky on everything but leaves, leaf: gain on leaves, flush: how much of the flowers' colour lands on what lies flat (the road)
  at(p, n, leaf = false) {
    const { L } = this, P = L.points;
    return Fn(() => {
      const near = P.at(p, n), D = this.D, face = dot(n, D).toVar(), z = dot(p, D).toVar(), k = max(face, 0).mul(2), h = hit(this.tex[0], this.tex[1], p.add(n.mul(.03)), this.R, this.U, ...this.rings).toVar(), free = h.w.lessThan(z.add(.07)).toVar();
      // four spots of the ground around, with a noise of its own: the one of the sun shadows went in step with the way of the sky and left black and white specks on undersides and pillars, however many sub-pictures
      const q = screenCoordinate.xy, ign = v => fract(fract(dot(v, vec2(.06711056, .00583715))).mul(52.9829189)), turn = float(cam.count.bitAnd(8191)), n0 = vec2(ign(q), ign(q.yx.add(vec2(37, 113)))).toVar(), low = vec3(0).toVar();
      for (let i = 0; i < 4; i++) { const o = fract(n0.add(vec2(.75487767, .56984029).mul(turn.mul(4).add(i)))).sub(.5).mul(4.5), g = p.add(vec3(o.x, 0, o.y)).toVar(), h2 = hit(this.tex[0], this.tex[1], g, this.R, this.U, ...this.rings).toVar(), y = g.y.add(h2.w.sub(dot(g, D)).mul(D.y)); low.addAssign(select(y.lessThan(p.y.add(.25)).and(h2.w.greaterThan(-999)), h2.rgb.mul(Math.PI), P.below.mul(.3)).mul(.25)); }
      const e = select(free, P.open.mul(this.sky).mul(leaf ? vec3(1) : this.cool), mix(h.rgb, vec3(dot(h.rgb, vec3(.2126, .7152, .0722))), leaf ? this.pale : this.pale.mul(n.y.max(0).mul(this.flush).oneMinus().max(0))).mul(Math.PI).mul(this.bounce)).mul(k).add(low.mul(this.bounce).mul(this.ground).mul(float(.5).sub(n.y.mul(.5)))).mul(leaf ? this.leaf : float(1));
      return select(this.on.greaterThan(.5), vec4(e, select(free, k, 0)), vec4(near.mul(this.live), this.live));
    })();
  }
  draw() {
    const { ctx, L, cams, rings, rts, field } = this, sub = ctx.view.sub; this.on.value = sub ? 1 : 0; if (!sub) return; const r = ctx.renderer, scene = ctx.scene, n = sub.n, i = sub.i, y = Math.max(.07, (((i * 37 + 11) % n) + .5) / n), a = i * 2.399963 + .7, w = Math.sqrt(1 - y * y), D = this.D.value.set(Math.cos(a) * w, y, Math.sin(a) * w), R = this.R.value.set(0, 1, 0).cross(D).normalize(), U = this.U.value.crossVectors(D, R);
    const eye = _q.setFromMatrixPosition(ctx.camera.matrixWorld).clone(); ctx.camera.getWorldDirection(_f);
    cams.forEach((c, k) => { const h = HALF[k], t = h * 2 / S, q = eye.clone().addScaledVector(_f, h * .7), u = Math.round(q.dot(R) / t) * t, v = Math.round(q.dot(U) / t) * t, d = q.dot(D); rings[k].value.set(u, v, d, h); c.matrixAutoUpdate = false; c.matrix.makeBasis(R, U, D).setPosition(R.x * u + U.x * v + D.x * (d + DEEP), R.y * u + U.y * v + D.y * (d + DEEP), R.z * u + U.z * v + D.z * (d + DEEP)); c.matrix.decompose(c.position, c.quaternion, c.scale); c.updateMatrixWorld(true); if (this.plants[k]) field.box(this.plants[k].v, R, U, u, v, h * 1.02 + .5); });
    if (this.plants.length) field.choose(this.plants.map(p => p.v));
    const was = r.getRenderObjectFunction(), auto = r.autoClear; this.state = THREE.RendererUtils.resetRendererAndSceneState(r, scene, this.state); r.setClearColor(0, -9999); r.setRenderObjectFunction(this.object ||= (o, s, c, g, m, ...rest) => { if (o.userData.far) return; if (o.castShadow || o.receiveShadow && o.isMesh && !m.transparent && !m.isLeafMaterial) r.renderObject(o, s, c, g, m, ...rest); });
    for (let k = 0; k < cams.length; k++) {
      scene.overrideMaterial = this.solid; r.autoClear = true; r.setRenderTarget(rts[k]); const own = field ? this.hide() : null; r.render(scene, cams[k]); own?.();
      if (this.plants[k]) { this.plants.forEach((p, j) => p.o.visible = j === k); r.autoClear = false; r.setRenderObjectFunction(null); r.render(this.scene, cams[k]); r.setRenderObjectFunction(this.object); }
    }
    r.autoClear = auto; r.setRenderObjectFunction(was); THREE.RendererUtils.restoreRendererAndSceneState(r, scene, this.state);
  }
  hide() { const l = this.skip ||= (() => { const l = []; this.ctx.scene.traverse(o => { if (o.isMesh && (o.material?.lightsNode === null && 0 || o.isSprite || this.field.views.some(v => v.meshes.includes(o)))) l.push(o); }); return l; })(), s = l.map(o => o.visible); l.forEach(o => o.visible = false); return () => l.forEach((o, i) => o.visible = s[i]); }
  dispose() { this.rts.forEach(t => t.dispose()); }
}
