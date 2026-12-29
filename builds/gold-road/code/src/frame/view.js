// The frame owner: draws one picture. Order: solid things, metering, air, see-through things, smoothing, motion blur or lens focus, glow, local exposure, final picture.
import * as THREE from 'three/webgpu';
import { velocity, context } from 'three/tsl'; import './narrow.js';
import { Upscaler } from '@pmndrs/upscaler';
import { Post } from './post.js'; import { Smooth } from './smooth.js'; import { Grow } from './grow.js'; import { TILE } from './wgsl.js'; import { Grade, LO, RANGE } from './grade.js'; import { States } from './states.js'; import { Timing, stat } from './timing.js';
import { sceneTarget, preTarget, airTarget, behindTarget, solidMRT, clearMRT, preMRT } from './targets.js'; import { aim, cam } from './motion.js'; import { resizes } from './lean.js'; import { follow } from './pace.js'; import { cardClock } from './autoscale.js'; import { sharper, shift, tidied } from './shaders.js'; import { FORCED, L as LEVEL, setStep, setCpu } from '../shared/level.js';
const _s = new THREE.Vector2(), _p = new THREE.Vector3(), _d = new THREE.Vector3(), FROM = { texture: null }, TO = { texture: null }, SIZE = [1, 1], EXACT = context({ invariant: true });
// A picture is taken (_shoot: into rt, light values) and then developed (_develop: into the canvas).
const DIM = Object.assign(new THREE.Lighting(), { enabled: false });
const JX = .5, JY = -.5;                                       // clip space to pixels
const BEHIND = i => (i.object.userData.water || i.object.name === 'smoke') && i.object.geometry.instanceCount !== 0;      // who reads view.behind. A new one must be named here
export class View {
  constructor(ctx, { ratio = 1, sharp = .25, keep = 4 } = {}) {
    const { renderer } = ctx; Object.assign(this, { ctx, renderer, scene: ctx.scene, camera: ctx.camera, ratio, ready: false, count: 0, off: { first: !ctx.film && !!ctx.query?.has('nofirst'), blur: !ctx.film && LEVEL.less.includes('blur') }, first: true /* does this picture have a pass of its own for depth and normals */, late: [], hold3: false, hold3Supported: null, holdTex: null, holdView: null, heldReady: false });
    this.level = { L: LEVEL, setStep, setCpu, cardClock, tidied }; /* for tools */ this.states = new States(); this.now = this.states.now; this.gpu = t => renderer.backend.get(t).texture;
    // How the picture is made. All of it may be changed at any time.
    this.look = { adapt: .65, darkest: -.5, brightest: 3.5, toBright: 3, toDark: 1, fixed: null, trim: 0, speed: 0, bloom: .04, vignette: .1, fringe: .45, grain: .012, high: .75, low: 1, detail: 1.04, mid: -2.47, fade: 1, sharp, keep };
    // Places for other parts. pre: after the depth pass. air: after all solid things, draw into view.airRT. Both are lists of functions (view, dt).
    this.pre = []; this.air = []; this.need = { pre: false, behind: false }; this.ao = null;
    const rt = this.rt = sceneTarget(1, 1); this.preRT = preTarget(rt); this.airRT = airTarget(rt); this.behindRT = behindTarget();
    this.color = rt.textures[0]; this.motion = rt.textures[1]; this.depth = rt.depthTexture; this.normal = this.preRT.texture; this.behind = { color: this.behindRT.texture, depth: this.behindRT.depthTexture };
  }
  async init() {
    const r = this.renderer, d = this.device = r.backend.device; r.getDrawingBufferSize(_s); this.w = _s.x; this.h = _s.y;
    this.up = this.ctx.film || !LEVEL.own ? new Upscaler({ renderer: r }) : new Grow(this, () => LEVEL.fine); /* playing: our own, straight to every point of a Retina screen */ if (!this.ctx.film) this.up._internal = { ...this.up._internal, _exposureMetering: 'taps' }; /* it would build shaders for a way of metering nobody uses here, in the middle of play when the picture becomes small */ Object.assign(this.up.settings, { autoExposure: false, sharpness: this.look.sharp, maxAccumulation: this.look.keep });
    this.one = new THREE.StorageTexture(1, 1); this.one.type = THREE.HalfFloatType; this.one.generateMipmaps = false; this.one.name = 'exposure'; r.initTexture(this.one);
    this.canvas = r.getContext(); this.post = new Post(d, navigator.gpu.getPreferredCanvasFormat()); await this.post.build(); this.own = new Smooth(d); if (!this.up.gather) await this.own.build();
    if (!this.ctx.film) { const q = this.ctx.query; if (!q.has('noshift')) { sharper(this); this.shift = shift; } if (FORCED.step !== null || !q.has('hold') && !q.has('nopace') && (!navigator.webdriver || q.has('pace') || q.has('ratio'))) follow(this, +q.get('ratio') || 0); } this.grade = new Grade(); this.grade.bake(r); this.size(); await this.up.init(); this.inputs = { color: null, depth: null, velocity: null, reactive: null, exposureTexture: this.one, reset: false, deltaTime: 0 }; this.ready = true;
  }
  // keep: only the inner picture changes (pace.js). The smoothing keeps what it has gathered so far, that is as large as the screen, so the change is not to be seen
  size(keep = false) {
    const r = this.renderer; r.getDrawingBufferSize(_s); const resized = this.w !== _s.x || this.h !== _s.y, same = !resized && !!this.rw; this.w = _s.x; this.h = _s.y; const q = this.ratio, u = this.up, o = { displayWidth: this.w, displayHeight: this.h, customUpscaleRatio: q, path: 'temporal' };
    if (u.gather) keep = u.configure(o) && keep; else if (!keep || !same || !this._kept(o)) { keep = false; u.configure(o); } const w = this.rw = this.up.renderWidth, h = this.rh = this.up.renderHeight;
    this.rt.setSize(w, h); r.initRenderTarget(this.rt); this.preRT.setSize(w, h); this.behindRT.setSize(w, h); r.initRenderTarget(this.behindRT); Object.assign(this.airRT, { width: w, height: h }); this.airRT.viewport.set(0, 0, w, h); this.airRT.scissor.set(0, 0, w, h);
    this.pw = u.mw || this.w; this.ph = u.mh || this.h; /* the size at which blur, glow and colours are made */ this.post.size(this.pw, this.ph); this.post.sw = w; this.post.sh = h; if (!this.ctx.film) resizes(...this.rt.textures, this.depth, this.motion, this.normal, this.behind.color, this.behind.depth); if (!keep) this.cut();
    if (resized || (this.holdTex && (this.holdTex.width !== this.w || this.holdTex.height !== this.h))) { this.holdTex?.destroy(); this.holdTex = null; this.holdView = null; this.heldReady = false; if (resized) this.holdBlank = true; }
    if (this.hold3) this._ensureHold3();
  }
  get hold3Active() { return !!(this.hold3 && this.hold3Supported); }
  _ensureHold3() {
    if (this.hold3Supported === false) return false;
    const cfg = this.canvas?.getConfiguration?.();
    if (!cfg) return false;
    if (!(cfg.usage & GPUTextureUsage.COPY_DST)) {
      try { this.canvas.configure({ ...cfg, usage: cfg.usage | GPUTextureUsage.COPY_DST }); } catch { this.hold3Supported = false; return false; }
      const next = this.canvas.getConfiguration?.();
      if (!next || !(next.usage & GPUTextureUsage.COPY_DST)) { this.hold3Supported = false; return false; }
    }
    this.hold3Supported = true;
    if (!this.device || !this.post || this.w < 1 || this.h < 1) return false;
    if (!this.holdTex || this.holdTex.width !== this.w || this.holdTex.height !== this.h) {
      this.holdTex?.destroy();
      this.holdTex = this.device.createTexture({ label: 'hold3', size: [this.w, this.h], format: this.post.format, usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });
      this.holdView = this.holdTex.createView();
      this.heldReady = false;
    }
    return true;
  }
  setHold3(on) {
    on = !!on && !this.ctx.film;
    if (!on) { if (this.heldReady) this.presentHeld(); this.hold3 = false; return false; }
    this.hold3 = true;
    return this._ensureHold3();
  }
  presentHeld() {
    if (!this.heldReady || !this.holdTex) return false;
    this.heldReady = false;
    const tex = this.holdTex;
    if (!((this.canvas?.getConfiguration?.()?.usage ?? 0) & GPUTextureUsage.COPY_DST)) {
      if (!this._ensureHold3() || this.holdTex !== tex) return false;
    }
    const c = this.canvas.canvas;
    if (c && (c.width !== tex.width || c.height !== tex.height)) return false;
    const dst = this.canvas.getCurrentTexture();
    if (dst.width !== tex.width || dst.height !== tex.height) return false;
    const enc = this.device.createCommandEncoder({ label: 'hold3 present' });
    enc.copyTextureToTexture({ texture: tex }, { texture: dst }, [tex.width, tex.height]);
    this.device.queue.submit([enc.finish()]);
    return true;
  }
  // configure() of the upscaler throws everything away. What is as large as the screen is taken out before and put back. false: this version of it looks different inside, then the usual way
  _kept(o) {
    const c = this.up._core, g = c?._guideTex; if (!c?._output || !g?.history || !g.locks || !g.exposure || typeof c._createSharedTexture !== 'function' || c._path !== 'temporal') return false;
    const mine = { output: c._output, 'history-0': g.history[0], 'history-1': g.history[1], 'locks-0': g.locks[0], 'locks-1': g.locks[1], 'exposure-0': g.exposure[0], 'exposure-1': g.exposure[1] }, index = c._historyIndex; let n = 0;
    c._output = null; g.history = g.locks = g.exposure = null; c._createSharedTexture = function (name, ...a) { const t = mine[name]; if (t) { n++; return t; } return Object.getPrototypeOf(c)._createSharedTexture.call(this, name, ...a); };
    try { this.up.configure(o); } finally { delete c._createSharedTexture; } if (n === 7 && !this.off.keep) { c._pendingReset = false; c._historyIndex = index; return true; } return n === 7;
  }
  cut() { this.fresh = true; }                                // a new camera place: forget the old pictures, set the exposure at once
  state(name, atOnce) { this.states.set(name, atOnce); }
  _moved() {                                                  // notices cuts by itself: further than 3 m or 40 degrees in one picture
    const c = this.camera; c.updateMatrixWorld(); _p.setFromMatrixPosition(c.matrixWorld); _d.set(0, 0, -1).transformDirection(c.matrixWorld);
    if (!this.lastP) { this.lastP = _p.clone(); this.lastD = _d.clone(); this.fresh = true; } else if (_p.distanceTo(this.lastP) > 3 || _d.dot(this.lastD) < .766) this.fresh = true; this.lastP.copy(_p); this.lastD.copy(_d);
  }
  _draw(target, mrt, opaque, clear, clearDepth = clear) {
    const r = this.renderer; r.setRenderTarget(target); r.setMRT(mrt); r.opaque = opaque; r.transparent = !opaque; r.autoClear = clear; r.autoClearColor = clear; r.autoClearDepth = clearDepth;
    r.render(this.scene, this.camera); r.setRenderTarget(null); r.setMRT(null); r.opaque = r.transparent = r.autoClear = r.autoClearColor = r.autoClearDepth = true;
  }
  // Depth and normals. The main pass then draws onto exactly the same depth, so "invariant" makes both shaders agree to the last bit.
  // few: only the car, for the rays of its paint (src/paint/rays.js)
  _early(few = false) {
    const r = this.renderer, s = this.scene, l = r.lighting, c = r.contextNode, bg = s.background, bn = s.backgroundNode; r.lighting = DIM; r.contextNode = EXACT; s.background = null; if (bn) s.backgroundNode = null;
    const L = this.camera.layers; L.early = true; const all = L.mask; if (few) { L.mask = 1 << 30; if (!this.few) { this.few = true; s.traverse(o => { if (o.isLight) o.layers.enable(30); }); } } /* the same lights as ever, else three.js would want other shaders */ this._draw(this.preRT, preMRT, true, true); L.mask = all; L.early = false; r.lighting = l; r.contextNode = c; s.background = bg; if (bn) s.backgroundNode = bn;
  }
  _solid() {
    const o = this.sunPass; if (o) o.lit.value = o.ready ? 1 : 0; try { this._main(); } finally { if (o) o.lit.value = 0; }
  }
  _main() {
    const r = this.renderer, pre = this.need.pre, c = r.contextNode; if (!pre) return this._draw(this.rt, solidMRT, true, true);
    if (this.ao && this.aoFor !== this.ao) { this.aoFor = this.ao; this.aoContext = context({ invariant: true, ao: this.ao }); } r.contextNode = this.ao && !this.off.ao ? this.aoContext : EXACT; this._draw(this.rt, solidMRT, true, true, !this.first); r.contextNode = c;
  }
  get solidContext() { return this.need.pre ? this.aoContext || EXACT : this.renderer.contextNode; }      // for mirrors that draw with the shaders of the main pass (src/water/mirror.js)
  _timed(name, f) { if (!this.timing) return f(); const b = this.renderer.backend, t = b.beginTimer(); f(); this.wait.push(b.endTimer(t).then(x => [name, x ? x.delta : 0])); }
  // Everything that has a place in the world, into rt. The camera's projection is already shifted for this picture.
  _shoot(dt) {
    const { rt, post } = this, G = this.gpu; velocity.setProjectionMatrix(null);
    if (this.need.pre) { /* off.first: Apple's chips find out by themselves what is hidden, before they colour a point. For them the pass means a third more triangles for nothing. Its one reader, the shade in corners, then takes the depth of the picture before (src/light/contact.js), so after a cut or with a new size the pass comes once */ this.first = !this.off.first || this.fresh || this.deep !== this.gpu(this.depth); this.deep = this.gpu(this.depth); if (this.first) this._timed('depth first', () => this._early()); for (const f of this.pre) f(this, dt); }
    this._timed('solid', () => this._solid());
    let enc = this.device.createCommandEncoder(); post.meter(enc, G(this.color), G(this.depth), G(this.one)); this.device.queue.submit([enc.finish()]);
    for (const f of this.air) f(this, dt);
    const l = this.renderer._renderLists?.get(this.scene, this.camera, this.renderer.lighting); if (l && !l.transparent.length) return;
    if (this.need.behind && (this.ctx.film || !l || l.transparent.some(BEHIND))) { /* playing: only while something is there that looks through (water, smoke): on Apple's chips the copy is 20 MB read and written again */ enc = this.device.createCommandEncoder(); FROM.texture = G(this.color); TO.texture = G(this.behind.color); SIZE[0] = this.rw; SIZE[1] = this.rh; enc.copyTextureToTexture(FROM, TO, SIZE); FROM.texture = G(this.depth); TO.texture = G(this.behind.depth); enc.copyTextureToTexture(FROM, TO, SIZE); this.device.queue.submit([enc.finish()]); }
    this._timed('see-through', () => this._draw(rt, clearMRT, false, false));
  }
  _frame(dt) {
    const F = this.post.F, L = this.look, c = this.camera, n = this.now, px = Math.round(.04 * this.pw / 2);
    F[0] = this.pw; F[1] = this.ph; F[2] = 1 / this.pw; F[3] = 1 / this.ph; F[4] = this.ctx.time; F[5] = dt; F[6] = this.count; F[7] = c.near;
    F[8] = c.far; F[9] = this.renderer.toneMappingExposure * 2 ** L.trim; F[10] = L.adapt; F[11] = this.sunlit ?? 3.07; F[12] = L.darkest; F[13] = L.brightest; const q = 1 + L.speed / 15; F[14] = L.toBright * q; F[15] = L.toDark * q;
    F[16] = this.fresh ? 1 : 0; F[17] = L.fixed === null ? 0 : 1; F[18] = this.off.blur ? 0 : n.shutter * (this.ctx.film || dt < .02 ? 1 : (1 / 60 / dt) ** .7); /* at an even 30 a picture lasts twice as long: the smear only gets a quarter longer, else everything beside the road is gone */ F[19] = Math.min(px, TILE); F[20] = this.off.glow ? 0 : L.bloom; F[21] = L.vignette; F[22] = L.fringe; F[23] = this.off.grain ? 0 : L.grain;
    F[24] = this.off.local ? 1 : L.high; F[25] = this.off.local ? 1 : L.low; F[26] = this.off.local ? 1 : L.detail; F[27] = L.mid; F[36] = LO; F[37] = RANGE; F[38] = L.fade; F[43] = L.fixed ?? 0; this.post.upload();
  }
  render(dt = 0) {
    const { renderer: r, camera: c, post, up } = this; r.getDrawingBufferSize(_s); if (_s.x !== this.w || _s.y !== this.h) { this.fit?.(); this.size(); }
    this._moved(); this.states.step(dt); if (this.fresh) up.resetHistory(); this.count++; this._frame(dt);
    const smooth = !this.off.smooth, T = this.timing, G = this.gpu; if (T) { this.wait = this.owed || []; this.owed = null; T.begin(); }
    if (smooth) up.beginFrame(c); else up.unjitteredProjectionMatrix.copy(c.projectionMatrix); aim(c, up.unjitteredProjectionMatrix, this.fresh, _s.set(this.rw, this.rh), this.count, this.count);
    const S = this.scene, auto = S.matrixWorldAutoUpdate; if (auto) S.updateMatrixWorld(); S.matrixWorldAutoUpdate = false; this._shoot(dt); S.matrixWorldAutoUpdate = auto; if (smooth) up.endFrame(c);      // the places of all objects are worked out once, not in every pass
    const mine = smooth && this.how === 'own' && !up.gather; let full = G(this.color), enc = null; if (mine) { if (this.own.w !== this.rw || this.own.h !== this.rh) this.own.size(this.rw, this.rh); enc = this.device.createCommandEncoder(); const p = post.pass(enc, 'smooth'); full = this.own.run(p, full, G(this.depth), G(this.motion), G(this.rt.textures[2]), post.expo, cam.jitter.value.x * this.rw * JX, cam.jitter.value.y * this.rh * JY, this.fresh); p.end(); } else if (smooth && up.gather) { enc = this.device.createCommandEncoder(); const p = post.pass(enc, 'smooth'); full = up.gather(p, full, G(this.depth), G(this.motion), G(this.rt.textures[2]), post.expo, this.fresh); p.end(); } else if (smooth) { const i = this.inputs; i.color = this.color; i.depth = this.depth; i.velocity = this.motion; i.reactive = this.rt.textures[2]; i.deltaTime = dt; up.dispatch(i, c); full = G(up.outputTexture); }
    enc ||= this.device.createCommandEncoder(); if (post.F[18] > .01 && !this.fresh) full = post.blur(enc, full, G(this.depth), G(this.motion), up.gather ? up.moved : null);
    this._develop(enc, full); const t = T?.end(enc); this.device.queue.submit([enc.finish()]); this.fresh = false;
    if (T) { const w = this.wait, u = smooth && !mine ? up.gpuTimings : null; this.wait = null; T.last = Promise.all([t ? T.read(t) : {}, ...w]).then(([a, ...b]) => { for (const [k, x] of b) a[k] = (a[k] || 0) + x; if (u) { let s = 0; for (const x of u.values()) s += x; a.smooth = s; } T.log?.push(a); return a; }); }
  }
  _develop(enc, full) { const p = this.post; p.glow(enc, full); p.local(enc); const hold = !this.holdBlank && this.hold3 && this._ensureHold3(), to = hold ? this.holdView : this.canvas.getCurrentTexture().createView(), lut = this.gpu(this.grade.tex), u = this.up; this.full = full; if (u.show) { p.final(enc, u.oneView, full, lut, 'flat'); u.show(enc, to, p.timing); } else p.final(enc, to, full, lut); if (hold) this.heldReady = true; else this.holdBlank = false; }
  // Makes every shader the scene can need, also of things that are hidden now or behind the camera. Called once before "ready".
  async compile() { await this.first; this._show(); for (const p of this._ask()) await p(); }
  // The same for what stands there already, while the files of the last parts arrive (src/game/main.js). three.js writes the list of the work at once and does it in between, each piece with its own setting, so everything is put back straight away
  soon() { this._show(); const l = this._ask().map(p => p()); this.thaw(); return this.first = Promise.all(l).catch(e => console.warn('shaders while loading: ' + (e?.message || e))); }
  _show() {
    const s = this.scene, seen = [];
    const lit = new Set(); s.traverseVisible(o => { if (o.isLight) lit.add(o); });      // hidden lights stay out: shaders are made for one exact set of lights, with a hidden one shown they would all be made for nothing
    s.traverse(o => { if (o.userData.cold) return; seen.push(o, o.visible, o.frustumCulled); o.visible = !o.isLight || lit.has(o); o.frustumCulled = false; });
    this.thaw = () => { for (let i = 0; i < seen.length; i += 3) { seen[i].visible = seen[i + 1]; seen[i].frustumCulled = seen[i + 2]; } this.thaw = null; };
  }
  _ask() {
    const r = this.renderer, s = this.scene, c = this.camera, own = r.contextNode; return [[this.rt, solidMRT, true], [this.rt, clearMRT, false]].map(([t, m, o]) => () => { r.setRenderTarget(t); r.setMRT(m); r.opaque = o; r.transparent = !o; if (o && this.need.pre) { if (!this.aoContext || this.aoFor !== this.ao) { this.aoContext = this.ao ? context({ invariant: true, ao: this.ao }) : EXACT; this.aoFor = this.ao; } /* a new context would build every shader again */ r.contextNode = this.aoContext; }
      const p = r.compileAsync(s, c); r.contextNode = own; r.setRenderTarget(null); r.setMRT(null); r.opaque = r.transparent = true; return p; });
  }
  // From here on a new shader is a fault: it stops the picture. Names land in view.late and in the console.
  watch() {
    const d = this.device; for (const k of ['createRenderPipeline', 'createRenderPipelineAsync', 'createComputePipeline', 'createComputePipelineAsync']) { const f = d[k].bind(d); d[k] = q => { this.late.push(q.label || k); if (this.late.length < 20) console.warn('Shader made after ready: ' + (q.label || k)); return f(q); }; }
  }
  time(on) { this.timing = this.post.timing = on ? new Timing(this.device) : null; this.up.gpuTiming = !!on; if (on) this.timing.log = []; return this.timing; }
  part(k, p, dt) { const b = this.renderer.backend, t = b.beginTimer(); p.update(dt, this.ctx); (this.owed ||= []).push(b.endTimer(t).then(x => ['part ' + k, x ? x.delta : 0])); }
  // Milliseconds per pass over n pictures
  async measure(n = 60, step = () => this.ctx.step()) { const T = this.time(true); for (let i = 0; i < n + 8; i++) { await step(i); if (i % 4 === 3) await this.device.queue.onSubmittedWorkDone(); this.renderer.backend.resolveTimestamps(); } let there = false; T.last.then(() => { there = true; }); for (let i = 0; i < 200 && !there; i++) { this.renderer.backend.resolveTimestamps(); await new Promise(r => setTimeout(r, 10)); } /* the last times are only fetched when somebody asks again */ const by = {}; for (const a of T.log.slice(8)) { let s = 0; for (const k in a) { (by[k] ||= []).push(a[k]); s += a[k]; } (by.all ||= []).push(s); } this.time(false); return Object.fromEntries(Object.entries(by).map(([k, v]) => [k, stat(v)])); }
  // The finished picture as numbers. deep: 16 bit light steps instead of 8. grain: with the grain and the noise of one light step that keep skies free of bands
  async read(deep = false, grain = false) {
    const d = this.device, fmt = deep ? 'rgba16float' : 'rgba8unorm', bpp = deep ? 8 : 4, row = Math.ceil(this.w * bpp / 256) * 256, t = d.createTexture({ size: [this.w, this.h], format: fmt, usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC }), b = d.createBuffer({ size: row * this.h, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
    const e = d.createCommandEncoder(), T = this.post.timing; this.post.timing = null; if (this.up.show && !deep) { this.post.final(e, this.up.oneView, this.full, this.gpu(this.grade.tex), 'flat'); this.up.show(e, t.createView(), null, true); } else this.post.final(e, t.createView(), this.full, this.gpu(this.grade.tex), deep ? 'final16' : grain ? 'film8' : 'final8'); this.post.timing = T; e.copyTextureToBuffer({ texture: t }, { buffer: b, bytesPerRow: row }, [this.w, this.h]); d.queue.submit([e.finish()]); await b.mapAsync(GPUMapMode.READ);
    const src = new Uint8Array(b.getMappedRange()), out = new Uint8Array(this.w * this.h * bpp); for (let y = 0; y < this.h; y++) out.set(src.subarray(y * row, y * row + this.w * bpp), y * this.w * bpp); b.unmap(); b.destroy(); t.destroy(); return out;
  }
  async exposure() { const d = this.device, b = d.createBuffer({ size: 32, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ }), e = d.createCommandEncoder(); e.copyBufferToBuffer(this.post.expo, 0, b, 0, 32); d.queue.submit([e.finish()]); await b.mapAsync(GPUMapMode.READ); const [ev, want, seen, have, mul] = new Float32Array(b.getMappedRange()); b.unmap(); b.destroy(); return { ev, want, seen, have, mul }; }
}
