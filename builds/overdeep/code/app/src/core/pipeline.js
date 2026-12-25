// Frame: normals+motion+depth, ambient occlusion, colour, light shafts, transparents, temporal upscale, bloom, grade.
import * as THREE from 'three/webgpu';
import { Fn, vec2, vec3, vec4, float, int, uv, pass, mrt, output, velocity, normalView, sample, packNormalToRGB, unpackRGBToNormal, builtinAOContext, screenUV, uniform, texture, Loop, exp, mix, smoothstep, max, min, clamp, dot, pow, luminance, screenCoordinate, floor, fract, If, Break, passTexture, context, sRGBTransferOETF, interleavedGradientNoise, abs, length, normalize, select, positionView } from 'three/tsl';
import { ao } from 'three/addons/tsl/display/GTAONode.js';
import { taau } from './taau.js';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { U, T, W, SUN, seaField, shaft, absorb, sunAt, gap } from './env.js';
import { skyRad, extra } from './ambient.js'; import { L } from './level.js'; import { stats } from './pictures.js';
const { Node: TempNode, NodeUpdateType, RenderTarget, QuadMesh, NodeMaterial, RendererUtils, Vector2 } = THREE;
// a light that does not reach a pixel (in shadow, or the flash of a shot that is off) costs nothing there
{ const p = THREE.PhysicalLightingModel.prototype, d = p.direct; p.direct = function (l, b) { const c = l.lightColor.toVar(), r = l.reflectedLight; for (const v of [r.directDiffuse, r.directSpecular, this.clearcoatSpecularDirect, this.sheenSpecularDirect]) v?.addAssign(vec3(0)); /* the sums have to exist outside the branch */ If(c.r.add(c.g).add(c.b).greaterThan(0), () => { d.call(this, { ...l, lightColor: c }, b); }); }; }
const _size = new Vector2(); let _state; const _q = new QuadMesh(), _v = new THREE.Vector3(); let _glow; const BRIGHT = -1, SUM = 9, ALL = [BRIGHT, 0, 1, 2, 3, 4, SUM], TURNS = { 2: [[BRIGHT, 0, SUM], [1, 2, 3, 4]], 3: [[BRIGHT, 0, SUM], [1, 2], [3, 4]] }, ACROSS = new Vector2(1, 0), DOWN = new Vector2(0, 1);
// A fullscreen pass at a fraction of the screen
export class Pass extends TempNode {
  static get type() { return 'ODPass'; }
  constructor(node, scale, name, opt = {}) { super('vec4'); this.node = node; this.scale = scale; this.rt = new RenderTarget(1, 1, { depthBuffer: false, type: THREE.HalfFloatType, ...opt }); this.rt.texture.name = name; this.mat = new NodeMaterial(); this.mat.name = name; this.updateBeforeType = NodeUpdateType.FRAME; this.renderTarget = this.rt; this.tex = passTexture(this, this.rt.texture); }
  getTextureNode() { return this.tex; }
  updateBefore({ renderer }) {
    renderer.getDrawingBufferSize(_size); const s = typeof this.scale === 'function' ? this.scale() : this.scale; this.rt.setSize(Math.max(1, Math.round(_size.x * s)), Math.max(1, Math.round(_size.y * s)));
    const st = RendererUtils.resetRendererState(renderer, {}); renderer.setClearColor(0x000000, 0); renderer.setRenderTarget(this.rt); _q.material = this.mat; _q.name = this.mat.name; _q.render(renderer); renderer.setRenderTarget(null); RendererUtils.restoreRendererState(renderer, st);
  }
  setup(b) { this.mat.contextNode = context(b.getSharedContext()); this.mat.fragmentNode = this.node; this.mat.needsUpdate = true; return this.tex; }
  dispose() { this.rt.dispose(); this.mat.dispose(); }
}
export class Pipeline {
  constructor(renderer, scene, camera, shadow, q) {
    // last frame's picture, small and with blurred levels: polished things near the eye reflect it
    const er = this.env = new RenderTarget(480, 270, { depthBuffer: false, type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }); er.texture.name = 'env'; extra.screen = texture(er.texture);
    this.r = renderer; this.camera = camera; this.shadow = shadow; this.q = q; const S = this.S = q.scale;
    this.iVP = uniform(new THREE.Matrix4()); this.pVP = uniform(new THREE.Matrix4()); this.vp0 = null; this.cam = uniform(new THREE.Vector3()); this.frame = uniform(0); this.nf = uniform(new Vector2(camera.near, camera.far));
    // Two ways to the same picture. Most cards draw everything twice: first normal, motion and depth, then the colour of what is left standing.
    // The other way needs one set of pictures less: the colour drawing writes normal and motion as well, and the contact shadows of the last picture are carried along with the motion. Measured on an M2: 260 MB less at the peak, but up to 12 percent slower, so it is only for a computer that broke down although it already had the lightest level. ?one=1 or ?one=0 forces it
    const force = new URLSearchParams(location.search).get('one'), one = this.one = force ? force === '1' : L.mem > 1 && stats().less > 0;
    const pre = this.pre = one ? pass(scene, camera) : pass(scene, camera, { type: THREE.UnsignedByteType }); pre.name = one ? 'colour' : 'pre'; pre.transparent = false; pre.setResolutionScale(S); pre.setMRT(mrt(one ? { normal: packNormalToRGB(normalView), velocity } : { output: packNormalToRGB(normalView), velocity })); if (one) { const t = pre.getTexture('normal'); t.type = THREE.UnsignedByteType; }
    const vt = pre.getTexture('velocity'); vt.type = THREE.HalfFloatType; vt.format = THREE.RGFormat;
    const nrm = sample(u => unpackRGBToNormal(pre.getTextureNode(one ? 'normal' : 'output').sample(u))), dep = this.dep = pre.getTextureNode('depth'), vel = pre.getTextureNode('velocity');
    const col = this.col = one ? pre : pass(scene, camera, { depthTexture: pre.renderTarget.depthTexture, autoClearDepth: false }); col.name = 'colour'; col.transparent = false; col.setResolutionScale(S);
    if (q.ao) { const a = this.ao = ao(dep, nrm, camera); a.resolutionScale = (q.aoScale ?? .5) * S; a.radius.value = .9; a.scale.value = 1.25; a.thickness.value = 1; a.samples.value = q.ao; a.useTemporalFiltering = true; { const su = a.setup; a.setup = function (b) { if (this.made) return this._textureNode; this.made = true; /* once: every shader that reads the shadows asked for it again and had this pass made anew */ const t = su.call(this, b), f = this._ao; this._ao = () => Fn(() => { const g = dep.gather().sample(uv()).toConst(); min(min(g.x, g.y), min(g.z, g.w)).greaterThan(this.gone).discard(); return f.call(this); })(); this._material.fragmentNode = this._ao(); return t; }; const { near: n, far: f } = camera; a.gone = f * (112 - n) / (112 * (f - n)); } /* contact shadows end at 110 m, see below: nothing to work out behind that */ if (one) { const ub = a.updateBefore.bind(a); a.updateBefore = f => { f.updateBeforeNode(pre); ub(f); }; } /* the scene first: drawn from inside this pass it would rebuild the pass that is just running */ col.contextNode = builtinAOContext(mix(a.getTextureNode().sample(one ? screenUV.sub(velocity.mul(vec2(.5, -.5))) : screenUV).r, 1, smoothstep(45, 110, positionView.z.negate()))); }
    const tr = this.tr = pass(scene, camera, { depthTexture: pre.renderTarget.depthTexture, autoClearDepth: false }); tr.name = 'transparent'; tr.opaque = false; tr.setResolutionScale(S);
    const world = Fn(([u, d]) => { const p = this.iVP.mul(vec4(u.x.mul(2).sub(1), u.y.oneMinus().mul(2).sub(1), d, 1)); return p.xyz.div(p.w); });
    this.world = world;
    // light shafts: march through the shadow rings and the caustic net
    this.m1 = [uniform(new THREE.Vector3()), 0]; const Lx = shadow.axL, ring = shadow.rings;
    // the colour pass reuses the depth of the first pass: nudge it forward by a hair so both agree. A single drawing gets the same hair, haze and mist are made from this depth
    // A new size makes three.js clear the depth of a target once, although it is told not to. These two share the depth of the first pass: mist and spray showed through hills and the rifle for one picture at every step. So take the new size here and say that the depth is there. _textures is private to three.js: check this after an update
    const keep = x => { renderer.getDrawingBufferSize(px); x.setSize(px.x, px.y); const t = renderer._textures?.get(x.renderTarget); if (t) t.depthInitialized = true; }, px = new Vector2();
    for (const x of [col, tr]) { const ub = x.updateBefore.bind(x), e = camera.projectionMatrix.elements; x.updateBefore = f => { const k = camera.projectionMatrix.elements[10]; camera.projectionMatrix.elements[10] = k + 4e-5; if (x !== pre) keep(x); ub(f); camera.projectionMatrix.elements[10] = k; }; }
    // peek: called around each of the three passes, main.js shows things there for the first time
    this.peek = null; for (const x of one ? [col, tr] : [pre, col, tr]) { const ub = x.updateBefore.bind(x); x.updateBefore = f => { const early = one && x === col ? this.peek?.('pre') : null, back = this.peek?.(x.name); ub(f); back?.(); early?.(); }; }
    this.dt1 = texture(dummyDepth()); this.dt2 = texture(dummyDepth()); this.t1 = uniform(new THREE.Vector3()); this.t2 = uniform(new THREE.Vector3());
    const v3 = v => vec3(v.x, v.y, v.z), R = v3(shadow.axR), Uu = v3(shadow.axU), Ld = v3(Lx);
    const lit = (tex, c, g, p) => { const d = p.sub(c), s = vec3(d.dot(R).div(g.half).mul(.5).add(.5), d.dot(Uu).div(g.half).mul(-.5).add(.5), float(g.back).sub(d.dot(Ld)).sub(.5).div(g.back * 2 - .5)); return { s, v: tex.sample(s.xy).compare(s.z.sub(.0022)) }; };
    this.fogN = uniform(q.fog, 'int'); const FOG = [28, 28, 26, 24, 22, 20, 18, 16].map(n => Math.round(n * q.fog / 28)); this.level = () => { this.fogN.value = FOG[L.card] ?? FOG[7]; }; // looks per pixel into the haze, by step of the card
    const fogFn = Fn(() => {
      const u = uv().toVar(), d = dep.sample(u).r.toVar(), wp = world(u, d).toVar(), ray = wp.sub(this.cam).toVar(), dist = ray.length().toVar(), dir = ray.div(dist).toVar();
      const N = float(this.fogN), far = U.tear.mul(80).add(150).toVar(), jp = floor(screenCoordinate.xy).toVar(), j0 = jp.mod(2), j1 = floor(jp.div(2)).mod(2), jit = fract(j0.x.add(j0.y.mul(2)).add(abs(j1.x.sub(j1.y)).mul(8)).add(j1.y.mul(4)).add(.5).div(16).add(this.frame.mod(64).mul(.6180339))).toVar(); // every 4 by 4 block holds 16 even steps, so the box filter below removes the pattern
      const acc = vec3(0).toVar(), tr = float(1).toVar(), prev = float(0).toVar(), mu = dir.dot(Ld).toVar();
      const ph = mix(float(.70).div(pow(float(1.3025).sub(mu.mul(1.1)), 1.5)).mul(.17).min(.52), float(.05), .3).mul(smoothstep(.35, .85, dir.y).mul(-.80).add(1)).toVar(), thin = smoothstep(.35, .85, dir.y).mul(-.5).add(1).toVar(); // forward scattering. Looking up, the haze thins out so the sea stays visible
      Loop(this.fogN, ({ i }) => {
        const f = float(i).add(jit).div(N), t = f.mul(f).mul(far).toVar(); If(t.greaterThan(dist), () => { Break(); });
        const p = this.cam.add(dir.mul(t)).toVar(), dt = f.mul(far).mul(float(2).div(N)); prev.assign(t);
        const s = seaField(p.xz).toVar(), up = p.y.sub(texture(W.hTex, uvOf(p.xz)).level(0).r).toVar();
        const den = U.fogDen.toVar(); If(U.fogLow.greaterThan(0), () => { const wisp = texture(W.caus, p.xz.mul(.013).add(vec2(T.mul(.006), p.y.mul(.021)))).level(0).b; den.addAssign(U.fogLow.mul(exp(up.max(0).mul(-.16))).mul(wisp.mul(2.2).sub(.35).max(0))); }); den.mulAssign(thin);
        const a = float(0).toVar(), m = lit(this.dt1, this.t1, ring[1], p), sun = vec3(0).toVar(); If(max(abs(m.s.x.sub(.5)), abs(m.s.y.sub(.5))).lessThan(.49), () => { a.assign(m.v); }).Else(() => { a.assign(lit(this.dt2, this.t2, ring[2], p).v); });
        If(a.greaterThan(0), () => { const caus = shaft(p, s.x), beam = gap(p).toVar(); sun.assign(mix(absorb(s.y.sub(.2).max(0)).mul(caus).mul(ph), vec3(1.7, 1.12, .60).mul(ph.max(.20)), beam).mul(U.sun).mul(U.sunI).mul(a).mul(U.shaftK)); }); // in the shade there is no light to work out
        const amb = U.fogCol.mul(absorb(s.y.sub(.34).max(0).mul(1.2))).mul(.42).mul(smoothstep(-6, 26, up).mul(.6).add(.4));
        const st = exp(den.mul(dt).negate()); acc.addAssign(sun.add(amb).mul(tr).mul(st.oneMinus())); tr.mulAssign(st);
      });
      // beyond the march: analytic haze toward the horizon colour
      const rest = dist.sub(far).max(0), hz = exp(rest.mul(U.fogDen.mul(.42).add(.00062)).negate().mul(smoothstep(.55, -.02, abs(dir.y)).mul(.8).add(.2)));
      const g = mu.max(0), hc = U.fogCol.mul(.46).add(U.ambSide.mul(.12)).add(U.sun.mul(U.sunI).mul(U.shaftK).mul(thin).mul(g.pow(6).mul(.05).add(g.pow(28).mul(.08))));
      acc.addAssign(hc.mul(tr).mul(hz.oneMinus())); tr.mulAssign(hz);
      return vec4(acc, tr);
    });
    const fog = this.fog = new Pass(fogFn(), () => this.S * (q.fogScale ?? .5), 'shafts');
    // depth aware upsample of the shafts, then transparents on top
    const comp = Fn(() => {
      const u = uv().toVar(), c = col.getTextureNode().sample(u).rgb.toVar(), lin = x => this.nf.x.mul(this.nf.y).div(this.nf.y.sub(x.mul(this.nf.y.sub(this.nf.x)))), z0 = lin(dep.sample(u).r).toVar(), ft = fog.getTextureNode(), px = vec2(1).div(vec2(ft.size())).toVar();
      const s = vec4(0).toVar(), w = float(0).toVar();
      for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const q2 = u.add(px.mul(vec2(x, y))), z = lin(dep.sample(q2).r), k = float(1).div(abs(z.sub(z0)).div(z0).mul(26).add(.02)); s.addAssign(ft.sample(q2).mul(k)); w.addAssign(k); }
      s.divAssign(w); c.assign(c.mul(s.a).add(s.rgb));
      const t = tr.getTextureNode().sample(u); c.assign(c.mul(t.a.oneMinus().max(0)).add(t.rgb)); return vec4(c.min(200), 1);
    });
    const lit0 = this.comp = new Pass(comp(), () => this.S, 'composite');
    { const m = this.envMat = new NodeMaterial(); m.name = 'env'; const e = vec2(1 / 960, 1 / 540), c = texture(lit0.rt.texture), t = (x, y) => c.sample(uv().add(e.mul(vec2(x, y)))).rgb.min(14); m.fragmentNode = vec4(t(-1, -1).add(t(1, -1)).add(t(-1, 1)).add(t(1, 1)).mul(.25), 1); }
    const up = this.up = taau(lit0.getTextureNode(), dep, vel, camera); up.currentFrameWeight = .045;
    { const z = this.nf.x.div(this.nf.y.sub(dep.sample(uv()).r.mul(this.nf.y.sub(this.nf.x)))); up.depthThreshold = z.mul(.05).max(.00025); up.edgeDepthDiff = z.mul(.06).max(.0004); } // a fixed distance would reject the steep far sea
    const full = up.getTextureNode(); const bl = this.bl = bloom(full.mul(U.exposure).min(24), .34, .72, 1.05); bl.smoothWidth.value = .6; bl.updateBefore = () => this.glow();
    this.slip = uniform(new Vector2()); this.glowVP = new THREE.Matrix4(); this.turn = 0; const glow = bl.getTextureNode();
    this.blur = uniform(q.blur ?? .45); // share of the time between two pictures during which the shutter is open
    const final = Fn(() => {
      const u = uv().toVar(), e = vec2(1).div(vec2(full.size())).toVar(), cc = u.sub(.5), ca = cc.mul(cc.dot(cc)).mul(.0055);
      const m = full.sample(u).rgb, c = vec3(full.sample(u.sub(ca)).r, m.g, full.sample(u.add(ca)).b).toVar();
      const n = full.sample(u.add(vec2(0, e.y))).rgb.add(full.sample(u.sub(vec2(0, e.y))).rgb).add(full.sample(u.add(vec2(e.x, 0))).rgb).add(full.sample(u.sub(vec2(e.x, 0))).rgb).mul(.25);
      const sh = luminance(m).sub(luminance(n)).toVar(); c.addAssign(c.mul(clamp(sh.div(luminance(m).add(.02)), -.35, .35).mul(q.sharp ?? .55)));
      // fast turns smear like in a camera: seven looks along the way this point moved during the picture. The rifle does not bleed into the view behind it
      const d0 = dep.sample(u).r.toVar(), zOf = d => this.nf.x.mul(this.nf.y).div(this.nf.y.sub(d.mul(this.nf.y.sub(this.nf.x)))), z0 = zOf(d0).toVar(), was = this.pVP.mul(vec4(world(u, d0), 1)).toVar(), mv = u.sub(was.xy.div(was.w).mul(vec2(.5, -.5)).add(.5)).mul(this.blur).mul(smoothstep(1.3, 2.2, z0)).toVar(), px = mv.mul(vec2(full.size())).length().toVar();
      If(px.greaterThan(1.5), () => { mv.mulAssign(min(1, float(110).div(px))); const j = interleavedGradientNoise(screenCoordinate.xy).sub(.5).toVar(), sum = vec4(m, 1).toVar(); for (let i = -3; i <= 3; i++) { if (!i) continue; const v = u.add(mv.mul(j.add(i).div(7))).clamp(.001, .999).toVar(), w = smoothstep(1.0, 2.2, zOf(dep.sample(v).r)); sum.addAssign(vec4(full.sample(v).rgb.min(40), 1).mul(w)); } c.assign(mix(c, sum.rgb.div(sum.a), smoothstep(1.5, 4, px))); });
      c.mulAssign(U.exposure); c.addAssign(glow.sample(u.add(this.slip.mul(smoothstep(1.3, 2.2, z0)))).rgb); // the rifle does not turn with the view
      c.mulAssign(smoothstep(1.25, .25, cc.mul(vec2(1.0, .86)).length().mul(1.5)).mul(U.vign).add(U.vign.oneMinus()));
      return vec4(grade(c.max(0)).add(interleavedGradientNoise(screenCoordinate.xy.add(this.frame.mul(3.1))).sub(.5).mul(q.grain ?? .012)), 1);
    });
    this.out = new THREE.RenderPipeline(renderer); this.out.outputColorTransform = false; this.out.outputNode = final();
    this.dbg = { col: vec4(col.getTextureNode().sample(uv()).rgb.mul(.4), 1), nrm: vec4(pre.getTextureNode().sample(uv()).rgb, 1), dep: vec4(vec3(dep.sample(uv()).r.oneMinus().mul(20)), 1), fog: vec4(fog.getTextureNode().sample(uv()).rgb, 1), tr: vec4(vec3(fog.getTextureNode().sample(uv()).a), 1), comp: vec4(lit0.getTextureNode().sample(uv()).rgb.mul(.4), 1), up: vec4(full.sample(uv()).rgb.mul(.4), 1), ao: q.ao ? vec4(vec3(this.ao.getTextureNode().sample(uv()).r), 1) : vec4(1) };
    this.show = k => { this.out.outputNode = k ? this.dbg[k] : final(); this.out.needsUpdate = true; };
  }
  setScale(S) { if (S === this.S) return; this.S = S; if (this.ao) this.ao.resolutionScale = (this.q.aoScale ?? .5) * S; /* half of the drawn picture, not of the shown one */ for (const p of [this.pre, this.col, this.tr]) p.setResolutionScale(S); }
  // The glow around bright things: three's own steps, but a slow computer makes them in turns, over two or three pictures. The narrow glow is made together with the sum, the wide ones wait for their turn.
  // slip: how far the view turned since the sum was made, so that the glow stays on its light. Called before the picture is drawn, then glow() does the steps of this turn
  plan() {
    const { r, bl, slip } = this, k = L.cpu > 2 ? 3 : L.cpu > 1 || L.card > 3 ? 2 : 1; r.getDrawingBufferSize(_size); const fresh = !this.lit || _size.x !== this.glowW || _size.y !== this.glowH; this.turn = fresh || k === 1 ? 0 : (this.turn + 1) % k; this.steps = fresh || k === 1 ? ALL : TURNS[k][this.turn]; this.wide = _size.x; this.high = _size.y;
    if (this.turn) { _v.set(0, 0, .5).applyMatrix4(this.iVP.value).sub(this.cam.value).setLength(1e4).add(this.cam.value).applyMatrix4(this.glowVP); if (Math.abs(_v.x) < 1 && Math.abs(_v.y) < 1) { slip.value.set(_v.x * .5, -_v.y * .5); return; } this.turn = 0; this.steps = ALL; } slip.value.set(0, 0); this.glowVP.copy(this.vp0);
  }
  glow() {
    const { r, bl } = this, st = _glow = RendererUtils.resetRendererState(r, _glow); this.lit = true; if (this.glowW !== this.wide || this.glowH !== this.high) bl.setSize(this.glowW = this.wide, this.glowH = this.high);
    const go = (to, m) => { r.setRenderTarget(to); _q.material = m; _q.name = 'glow'; _q.render(r); }, H = bl._renderTargetsHorizontal, V = bl._renderTargetsVertical;
    for (const i of this.steps) if (i === BRIGHT) go(bl._renderTargetBright, bl._highPassFilterMaterial); else if (i === SUM) go(H[0], bl._compositeMaterial); else { const m = bl._separableBlurMaterials[i]; m.colorTexture.value = (i ? V[i - 1] : bl._renderTargetBright).texture; m.direction.value = ACROSS; go(H[i], m); m.colorTexture.value = H[i].texture; m.direction.value = DOWN; go(V[i], m); }
    RendererUtils.restoreRendererState(r, st);
  }
  render() {
    this.level(); const c = this.camera; c.updateMatrixWorld(); this.cam.value.setFromMatrixPosition(c.matrixWorld); this.iVP.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); if (this.vp0 && this.cam0.distanceTo(this.cam.value) < 3) this.pVP.value.copy(this.vp0); else { this.pVP.value.copy(this.iVP.value); this.vp0 = new THREE.Matrix4(); this.cam0 = new THREE.Vector3(); } this.vp0.copy(this.iVP.value); this.cam0.copy(this.cam.value); this.iVP.value.invert(); this.frame.value++; U.frame.value = this.frame.value % 64; U.eye.value.copy(this.cam.value);
    const [, a, b] = this.shadow.rings; this.t1.value.copy(a.l.target.position); this.t2.value.copy(b.l.target.position);
    if (a.s.map?.depthTexture && this.dt1.value !== a.s.map.depthTexture) this.dt1.value = a.s.map.depthTexture; if (b.s.map?.depthTexture && this.dt2.value !== b.s.map.depthTexture) this.dt2.value = b.s.map.depthTexture;
    this.plan(); this.out.render();
    const r = this.r, st = RendererUtils.resetRendererState(r, {}); r.setRenderTarget(this.env); _q.material = this.envMat; _q.name = 'env'; _q.render(r); r.setRenderTarget(null); RendererUtils.restoreRendererState(r, st);
  }
}
const uvOf = p => { const [x0, x1, z0, z1] = W.rect; return vec2(p.x.sub(x0).div(x1 - x0), p.y.sub(z0).div(z1 - z0)); };
function dummyDepth() { const t = new THREE.DepthTexture(4, 4); t.compareFunction = THREE.LessEqualCompare; return t; }
// filmic curve that keeps saturated crimson and teal instead of washing them to white
export const grade = Fn(([x]) => {
  const l0 = luminance(x), y = mix(vec3(l0), x, U.sat).max(0).toVar();
  const f = v => v.mul(v.mul(2.43).add(.05)).div(v.mul(v.mul(2.38).add(.62)).add(.15)); // contrast curve
  const pc = f(y.mul(.62)).clamp(0, 1), l = luminance(y).max(1e-4), lp = y.mul(f(l.mul(.62)).div(l)); const over = max(lp.x, max(lp.y, lp.z)).max(1), h = mix(pc, lp.div(over), .28);
  const o = sRGBTransferOETF(h.clamp(0, 1)).toVar(); const l1 = luminance(o).max(1e-3), l2 = mix(l1, smoothstep(.03, .97, l1), U.con); o.assign(mix(o.mul(l2.div(l1)), mix(o, smoothstep(.03, .97, o), U.con), .5)); const s = luminance(o);
  o.assign(mix(o.mul(vec3(.965, 1.0, 1.03)), o.mul(vec3(1.025, 1.0, .965)), smoothstep(.15, .75, s))); return o.clamp(0, 1);
});
