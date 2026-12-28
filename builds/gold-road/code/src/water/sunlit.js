// Where does the sun reach the water? One picture seen from the sun, slanted so that every texel is a spot on the water plane.
// Sun rays are parallel, so the same picture answers for every point below the decks: slide it along the sun to the water plane, look there.
import * as THREE from 'three/webgpu'; import { vec3, vec4, float, texture, uniform, vec2, Fn, uv, positionWorld, min, max } from 'three/tsl';
import { shadowLeaves } from './leaves.js';
export const MOVING = 7;                                     // layer of everything that moves and throws a shadow into the water
export class Sunlit {
  constructor(o, sunDir) {
    this.o = o; this.sun = sunDir; const w = o.sunlitWidth, h = Math.round(w * o.h / o.w);
    const mk = (format = THREE.RedFormat, depthBuffer = false) => new THREE.RenderTarget(w, h, { type: THREE.HalfFloatType, format, depthBuffer, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.raw = mk(THREE.RGBAFormat, true); this.a = mk(); this.out = mk(); this.out.texture.name = 'sunlit';
    this.cam = new THREE.Camera(); this.cam.matrixAutoUpdate = false; this.cam.matrixWorldAutoUpdate = false; this.cam.isOrthographicCamera = true; Object.assign(this.cam, { near: 0, far: 1 });
    this.black = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); this.black.colorNode = vec3(0); this.black.toneMapped = false; this.black.fog = false;
    const blur = (src, dx, dz) => { const m = new THREE.NodeMaterial(); m.blending = THREE.NoBlending; m.depthTest = m.depthWrite = false; m.fragmentNode = Fn(() => { const s = float(0).toVar(); for (let i = -4; i <= 4; i++) s.addAssign(texture(src).sample(uv().add(vec2(dx * i / w, dz * i / h))).r.mul(Math.exp(-i * i / 7))); let t = 0; for (let i = -4; i <= 4; i++) t += Math.exp(-i * i / 7); return vec3(s.div(t)).toVec4(1); })(); return new THREE.QuadMesh(m); };
    this.b1 = blur(this.raw.texture, 1, 0); this.b2 = blur(this.a.texture, 0, 1); this.level = null;
  }
  // The same for things that move (her, the men, the car), every picture, in a small window. Parts under water are placed where the bent ray came in.
  moving(renderer, scene, level, x, z, bend, casters) {
    const size = this.o.shadowSize, res = this.o.shadowRes; if (!this.mv) { const mk = () => new THREE.RenderTarget(res, res, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); this.mv = mk(); this.mv.texture.name = 'moving shadows'; this.mc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.mc.layers.set(MOVING); this.uMid = uniform(new THREE.Vector4(0, 0, size, level)); this.uBend = uniform(bend);
      const m = this.mm = new THREE.NodeMaterial(); m.side = THREE.DoubleSide; m.depthTest = m.depthWrite = false; m.fragmentNode = vec4(0, 0, 0, 1); const P = positionWorld, d = this.uMid.w.sub(P.y), q = P.xz.sub(vec2(this.sun.x, this.sun.z).div(this.sun.y).mul(min(d, 0).negate())).add(vec2(this.sun.x, this.sun.z).mul(this.uBend).mul(max(d, 0))).sub(this.uMid.xy).div(size / 2); m.vertexNode = vec4(q.x, q.y.negate(), .5, 1); }
    const s = size / res; x = Math.round(x / s) * s; z = Math.round(z / s) * s; this.uMid.value.set(x, z, size, level); this.at = [x, z, size];
    const st = (this.st = THREE.RendererUtils.resetRendererAndSceneState(renderer, scene, this.st || {})); scene.overrideMaterial = this.mm; renderer.setClearColor(0xffffff, 1); renderer.setRenderTarget(this.mv); renderer.render(scene, this.mc); renderer.setRenderTarget(null); THREE.RendererUtils.restoreRendererAndSceneState(renderer, scene, st);
  }
  // places: functions, each puts other things into the scene. All of them go into the same picture
  render(renderer, scene, level, plants = null, skip = [], places = null) {
    const o = this.o, s = this.sun, top = 90, cam = this.cam, kx = s.x / s.y, kz = s.z / s.y; this.level = level;
    // x' = x + (level - y) * sun.x / sun.y, the spot where the ray through this point meets the water plane
    const px = 2 / o.w, pz = 2 / o.h, y0 = level + .03, m = new THREE.Matrix4().set(px, -kx * px, 0, (kx * level - o.x0) * px - 1, 0, kz * pz, -pz, 1 - (kz * level - o.z0) * pz, 0, -1 / (top - y0), 0, top / (top - y0), 0, 0, 0, 1);
    cam.matrixWorld.identity(); cam.matrixWorldInverse.identity(); cam.projectionMatrix.copy(m); cam.projectionMatrixInverse.copy(m).invert(); cam.coordinateSystem = THREE.WebGPUCoordinateSystem;
    const hide = [...skip]; scene.traverseVisible(q => { if (q.isMesh && (!q.castShadow || q.userData.noSunlit)) hide.push(q); }); const was = hide.map(q => q.visible); for (const q of hide) q.visible = false;
    const st = THREE.RendererUtils.resetRendererAndSceneState(renderer, scene, {}); scene.overrideMaterial = this.black; renderer.setClearColor(0xffffff, 1); renderer.setRenderTarget(this.raw); (places?.length ? places : [null]).forEach((put, i) => { put?.(); renderer.autoClear = !i; renderer.render(scene, cam); }); renderer.autoClear = true; scene.overrideMaterial = null; if (plants) shadowLeaves(renderer, plants, cam, new THREE.Vector3(o.x0 + o.w / 2, 20, o.z0 + o.h / 2));
    renderer.setRenderTarget(this.a); this.b1.render(renderer); renderer.setRenderTarget(this.out); this.b2.render(renderer); renderer.setRenderTarget(null); THREE.RendererUtils.restoreRendererAndSceneState(renderer, scene, st);
    hide.forEach((q, i) => { q.visible = was[i]; });
  }
  gpuMoving(renderer) { return renderer.backend.get(this.mv.texture).texture; }
  gpu(renderer) { return renderer.backend.get(this.out.texture).texture; }
}
