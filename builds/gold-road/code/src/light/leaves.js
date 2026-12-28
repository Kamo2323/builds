// Sun through petals and leaves. All leaves are drawn along the sun into two pictures per ring: the colour that gets through (multiplied) and the height of the first and last leaf. wgsl.js, leafTint reads them.
import * as THREE from 'three/webgpu'; import { Fn, If, mrt, vec3, vec4, uniform, texture, dot, positionWorld } from 'three/tsl';
import { AXIS, LEAF, LEAFSIZE, REACH, SPAN } from './wgsl.js'; import { leafTint } from './nodes.js'; import { aimRing, setForward, offRing } from './shadows.js'; import { share } from '../frame/lean.js'; import { L as LEVEL } from '../shared/level.js';
const blend = (src, dst, eq) => Object.assign(new THREE.BlendMode(THREE.CustomBlending), { blendSrc: src, blendDst: dst, blendEquation: eq });
export class Leaves {
  constructor(ctx) {
    this.ctx = ctx; this.on = uniform(1); this.few = uniform(+(!ctx.film && LEVEL.mem > 1)); /* fewer readings, wgsl.js */ this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = true; this.pairs = []; this.count = 0; this.every = [1, 2, 16];
    const n = LEAF.length, t = this.rt = new THREE.RenderTarget(LEAFSIZE, LEAFSIZE, { count: 2, depth: n, depthBuffer: false, generateMipmaps: false }), [a, b] = t.textures; a.name = 'tint'; a.type = THREE.UnsignedByteType; a.format = THREE.RGBAFormat; a.colorSpace = THREE.NoColorSpace; b.name = 'ends'; b.type = THREE.HalfFloatType; b.format = THREE.RGFormat; for (const x of [a, b]) { x.minFilter = x.magFilter = THREE.NearestFilter; x.isArrayTexture = true; }
    this.rings = LEAF.map(h => uniform(new THREE.Vector4(0, 0, 0, h))); this.cams = LEAF.map(h => new THREE.OrthographicCamera(-h, h, h, -h, 0, SPAN)); if (!ctx.film) { share([...this.rings, this.few]); this.done = LEAF.map(() => -1e9); this.now = LEAF.map(() => false); this.asked = -1; } this.mid = uniform(0); this.A = texture(a); this.B = texture(b);
    this.mrt = mrt({ tint: vec4(1), ends: vec4(0) }); this.mrt.setBlendMode('tint', blend(THREE.DstColorFactor, THREE.ZeroFactor, THREE.AddEquation)); this.mrt.setBlendMode('ends', blend(THREE.OneFactor, THREE.OneFactor, THREE.MaxEquation)); this.mrt.setClearColor('tint', new THREE.Color(1, 1, 1), 1); this.mrt.setClearColor('ends', new THREE.Color(-999, -999, 0), 0);
  }
  tint = Fn(([p, noise]) => { const o = vec3(1).toVar(); If(this.on.greaterThan(.5), () => { o.assign(leafTint(this.A, this.B, p, ...this.rings, ...(this.ctx.film ? [] : [this.few]), noise)); }); return o; });
  material(tint, source) {
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false }), h = dot(positionWorld, vec3(...AXIS.L)).sub(this.mid); m.name = 'leaf in the sun'; m.mrtNode = mrt({ tint: vec4(tint, 1), ends: vec4(h.negate(), h, 0, 0) }); if (source?.positionNode) m.positionNode = source.positionNode; return m;
  }
  // mesh: any mesh of leaves, also with many copies. tint: the light one leaf lets through (vec3 or node). It then no longer casts a black shadow.
  add(mesh, tint) {
    const t = tint.isNode ? tint : vec3(...tint), m = (mesh.material.__leaf ||= this.material(t, mesh.material)), o = mesh.isInstancedMesh ? new THREE.InstancedMesh(mesh.geometry, m, mesh.count) : new THREE.Mesh(mesh.geometry, m); if (o.isInstancedMesh) { o.instanceMatrix = mesh.instanceMatrix; o.computeBoundingSphere(); }
    mesh.castShadow = false; mesh.updateWorldMatrix(true, false); o.matrixAutoUpdate = false; o.matrix.copy(mesh.matrixWorld); this.scene.add(o); this.pairs.push([mesh, o]); return o;
  }
  // Playing: which rings are drawn in this picture, the same answer for everybody who asks (the plants choose their sprigs before, src/plants/index.js). The nearest as often as L.c.shade says, because leaves move in the wind, and at most one of the others
  due(i) {
    const f = this.ctx.frame; if (this.asked === f) return this.now[i]; this.asked = f; const n = this.count, all = n < 2 || this.ctx.view?.fresh, eye = this.ctx.camera, e = LEVEL.c.shade; eye.updateMatrixWorld(); setForward(eye); const at = (this.eye ||= new THREE.Vector3()).setFromMatrixPosition(eye.matrixWorld); let far = 0, best = all ? 0 : .999;
    for (let k = 0; k < LEAF.length; k++) { const h = LEAF[k], w = !e[k] && !all ? 0 : Math.max((n - this.done[k]) / (e[k] || 1), k ? offRing(this.rings[k], h, k > 1 ? 0 : h * .66, at) / .15 : 0); this.now[k] = k ? all : all || w >= 1; if (k && w > best) { best = w; far = k; } } if (far) this.now[far] = true; return this.now[i];
  }
  heavy() { return this.due(1) || this.due(2); }
  play() {
    const r = this.ctx.renderer; if (!this.pairs.length || !this.on.value) { this.count++; return; } if (this.warm && this.ctx.settled) { for (const o of this.warm) o.frustumCulled = true; this.warm = null; } this.due(0); const n = this.count++, at = this.eye; setForward(this.ctx.camera); for (let i = 0; i < this.pairs.length; i++) { const [a, b] = this.pairs[i]; b.visible = a.visible; }
    if (!this.now.some(x => x)) return; const s = this.state = THREE.RendererUtils.resetRendererState(r, this.state); r.setMRT(this.mrt); r.autoClear = true;
    for (let i = 0; i < LEAF.length; i++) { if (!this.now[i]) continue; const h = LEAF[i]; this.done[i] = n; aimRing(this.cams[i], this.rings[i], h, h * 2 / LEAFSIZE, i > 1 ? 0 : h * .66, at); if (!LEVEL.c.shade[i] && n > 1) this.rings[i].value.w = 0; this.mid.value = this.rings[i].value.z; r.setRenderTarget(this.rt, i); r.render(this.scene, this.cams[i]); }
    for (let i = 0; i < LEAF.length; i++) if (!LEVEL.c.shade[i] && n > 1) this.rings[i].value.w = 0; r.setMRT(null); THREE.RendererUtils.restoreRendererState(r, s);
  }
  draw(eye = this.ctx.camera) {
    if (this.done) return this.play(); const r = this.ctx.renderer, n = this.count++; if (!this.pairs.length || !this.on.value) return; eye.updateMatrixWorld(); setForward(eye); const at = (this.eye ||= new THREE.Vector3()).setFromMatrixPosition(eye.matrixWorld); for (let i = 0; i < this.pairs.length; i++) { const [a, b] = this.pairs[i]; b.visible = a.visible; }
    const s = this.state = THREE.RendererUtils.resetRendererState(r, this.state); r.setMRT(this.mrt); r.autoClear = true;
    for (let i = 0; i < this.cams.length; i++) { const e = this.every[i], h = LEAF[i]; if (n > 1 && n % e !== i % e && at.distanceTo(this.last?.[i] || at) < h * .15) continue; ((this.last ||= [])[i] ||= new THREE.Vector3()).copy(at); aimRing(this.cams[i], this.rings[i], h, h * 2 / LEAFSIZE, i > 1 ? 0 : h * .66, at); this.mid.value = this.rings[i].value.z; r.setRenderTarget(this.rt, i); r.render(this.scene, this.cams[i]); }
    r.setMRT(null); THREE.RendererUtils.restoreRendererState(r, s);
  }
  dispose() { this.rt.dispose(); }
}
