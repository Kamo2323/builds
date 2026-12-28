// What the water mirrors: the scene drawn once from below the water plane, half size, with mip levels so rough water can blur it the right way.
import * as THREE from 'three/webgpu'; import { texture, uniform } from 'three/tsl'; import { solidMRT, clearMRT } from '../frame/targets.js'; import { L as LEVEL } from '../shared/level.js';
const n = new THREE.Vector3(0, 1, 0), R = new THREE.Matrix4(), p = new THREE.Vector3(), t = new THREE.Vector3(), pl = new THREE.Plane(), c = new THREE.Vector4(), q = new THREE.Vector4(), at = new THREE.Vector3(), size = new THREE.Vector2();
const NONE = [];
export class Mirror {
  constructor(scale, { jitter = false, view = null } = {}) {
    this.scale = scale; this.cam = new THREE.PerspectiveCamera(); this.cam.matrixAutoUpdate = true; this.on = true;
    this.rt = new THREE.RenderTarget(8, 8, { count: view ? 3 : 1, type: THREE.HalfFloatType, depthBuffer: true, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, anisotropy: 8 }); this.rt.texture.name = 'water mirror'; this.rt.depthTexture = new THREE.DepthTexture(8, 8, THREE.FloatType); this.rt.depthTexture.name = 'water mirror depth';
    // Playing: the mirror has the same three pictures as the main pass, so it draws with the shaders that are there already. On its own it needed 58 more of 388 (M, 25 December, 4.3 of 12.3 MB of text), on the Mac that is seconds of every first start
    this.view = view; if (view) this.rt.textures.forEach((t, i) => { const { name, format, type } = view.rt.textures[i]; Object.assign(t, { name, format, type }); if (i) Object.assign(t, { generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, anisotropy: 1 }); });
    this.color = texture(this.rt.texture); this.depth = texture(this.rt.depthTexture); this.vp = uniform(new THREE.Matrix4()); this.ivp = uniform(new THREE.Matrix4()); this.px = uniform(new THREE.Vector2(8, 8)); this.state = {}; this.wide = new THREE.Matrix4(); this.y = 0; this.turn = 0; this.jitter = jitter; this.leaves = null; this.plants = this.world = null; /* playing: walls as their picture, no canes */ this.sky = null;
  }
  size(r) { r.getDrawingBufferSize(size); const k = this.scale / (this.jitter ? 1 : Math.max(1, r.getPixelRatio())), w = Math.max(8, Math.round(size.x * k)), h = Math.max(8, Math.round(size.y * k)); if (this.rt.width !== w || this.rt.height !== h) { this.rt.setSize(w, h); this.px.value.set(w, h); } return [w, h]; }
  // The world above, for eyes below the water: a wide look up from just above the surface
  lookUp(r, scene, cam, y, hidden) {
    this.size(r);
    const v = this.cam; t.set(0, 0, -1).transformDirection(cam.matrixWorld); const pitch = Math.max(.75, Math.min(1.53, .75 + Math.max(0, Math.asin(Math.min(1, t.y))) * .55)), l = Math.hypot(t.x, t.z) || 1; p.setFromMatrixPosition(cam.matrixWorld); p.y = y + .03; t.set(t.x / l * Math.cos(pitch), Math.sin(pitch), t.z / l * Math.cos(pitch)).add(p);
    v.coordinateSystem = cam.coordinateSystem; v.position.copy(p); v.up.set(0, 1, 0); v.lookAt(t); v.near = .05; v.far = cam.far; v.fov = 126; v.aspect = 1.25; v.layers.mask = cam.layers.mask; v.updateMatrixWorld(); v.updateProjectionMatrix(); this.vp.value.multiplyMatrices(v.projectionMatrix, v.matrixWorldInverse); this.ivp.value.copy(this.vp.value).invert(); this.wide.copy(this.vp.value); this.y = y; this.shoot(r, scene, v, hidden);
  }
  render(r, scene, cam, y, hidden) {
    const [w, h] = this.size(r);
    const v = this.cam; R.extractRotation(cam.matrixWorld); p.setFromMatrixPosition(cam.matrixWorld); t.set(0, 0, -1).applyMatrix4(R).add(p); p.y = 2 * y - p.y; t.y = 2 * y - t.y;
    v.coordinateSystem = cam.coordinateSystem; v.position.copy(p); v.up.set(0, 1, 0).applyMatrix4(R).reflect(n); v.lookAt(t); v.near = cam.near; v.far = cam.far; v.updateMatrixWorld(); v.projectionMatrix.copy(cam.projectionMatrix); v.layers.mask = cam.layers.mask; this.y = y;
    if (this.jitter) { const n = ++this.turn, P = v.projectionMatrix.elements; P[8] += ((n * .7548776662) % 1 - .5) * 2 / w; P[9] += ((n * .5698402910) % 1 - .5) * 2 / h; } this.wide.multiplyMatrices(v.projectionMatrix, v.matrixWorldInverse);      // film: every sub-picture looks at another spot inside the pixel
    // the near plane is moved onto the water, so nothing below shows
    pl.setFromNormalAndCoplanarPoint(n, at.set(0, y - .015, 0)).applyMatrix4(v.matrixWorldInverse); c.set(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant); const e = v.projectionMatrix.elements;
    q.set((Math.sign(c.x) + e[8]) / e[0], (Math.sign(c.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); c.multiplyScalar(1 / c.dot(q)); e[2] = c.x; e[6] = c.y; e[10] = c.z; e[14] = c.w; v.projectionMatrixInverse.copy(v.projectionMatrix).invert();
    this.vp.value.multiplyMatrices(v.projectionMatrix, v.matrixWorldInverse); this.ivp.value.copy(this.vp.value).invert();
    this.shoot(r, scene, v, hidden);
  }
  // As view.js draws: solid things, then see-through ones. The shade of near things belongs to the main picture, so it is off meanwhile
  same(r, scene, v) {
    const own = r.contextNode, on = this.view.ctx.parts.light?.contact?.on, was = on?.value; if (on) on.value = 0; r.contextNode = this.view.solidContext; r.setMRT(solidMRT); r.transparent = false; r.render(scene, v); r.contextNode = own; if (on) on.value = was;
    if (!r._renderLists.get(scene, v, r.lighting).transparent.length) return; r.setMRT(clearMRT); r.opaque = false; r.transparent = true; r.autoClear = r.autoClearColor = r.autoClearDepth = r.autoClearStencil = false; r.render(scene, v);
  }
  shoot(r, scene, v, hidden) {
    const more = !this.all && this.without?.() || NONE /* all: the first pictures show everybody, so no shader is made late */; for (const o of hidden) { o.userData.was = o.visible; o.visible = false; } for (const o of more) { o.userData.was2 = o.visible; o.visible = false; } const sun = this.sky?.sun.value; if (this.sky) this.sky.sun.value = 0; this.leaves?.before(this.wide, this.y); this.plants?.cube(true); this.plants?.reflect?.(this.wide, this.y, this.scale * LEVEL.c.ratio * .8); const culls = this.world?.culls; if (culls) for (const c of culls) c.mirror(v);
    THREE.RendererUtils.resetRendererState(r, this.state); r.setClearColor(0x000000, 1); r.setRenderTarget(this.rt); if (this.view) this.same(r, scene, v); else r.render(scene, v); r.setRenderTarget(null); THREE.RendererUtils.restoreRendererState(r, this.state);
    this.leaves?.after(); this.plants?.cube(false); this.plants?.back?.(); if (culls) for (const c of culls) c.again(); if (this.sky) this.sky.sun.value = sun; for (const o of more) o.visible = o.userData.was2; for (const o of hidden) o.visible = o.userData.was;
  }
}
