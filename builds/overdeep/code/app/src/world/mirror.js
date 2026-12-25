// The mirror image for still water: the scene drawn once from below the surface, at half size.
import * as THREE from 'three/webgpu';
import { texture, screenUV, vec2 } from 'three/tsl';
import { view } from '../core/many.js'; import { L } from '../core/level.js';
const SMALL = [1, .85, .74, .68, .62, .62, .62, .62], fr = new THREE.Frustum(), pm = new THREE.Matrix4(), ball = new THREE.Sphere(new THREE.Vector3(), 1.6); // by step of the card, like the picture itself
export class Mirror {
  constructor(y, scale = .5) { this.y = y; this.scale = scale; this.cam = new THREE.PerspectiveCamera(); this.rt = new THREE.RenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: true }); this.rt.texture.name = 'mirror'; this.tex = texture(this.rt.texture); this.on = true; }
  sample(offset) { return this.tex.sample(vec2(screenUV.x.oneMinus(), screenUV.y).add(offset)); } // the virtual view is flipped left to right
  // hide[0] is the water itself: while it is not in the picture nobody looks into the mirror
  render(r, scene, cam, hide) {
    const o = hide[0], b = o.geometry.boundingSphere || (o.geometry.computeBoundingSphere(), o.geometry.boundingSphere), c0 = b.center, m0 = o.matrixWorld.elements; if (!view.hit(view.pl, c0.x + m0[12], c0.y + m0[13], c0.z + m0[14], b.radius + 1)) return;
    const size = r.getDrawingBufferSize(new THREE.Vector2()), k = this.scale * (SMALL[L.card] ?? .62), w = Math.round(size.x * k), h = Math.round(size.y * k); if (this.rt.width !== w || this.rt.height !== h) this.rt.setSize(w, h);
    const v = this.cam, n = new THREE.Vector3(0, 1, 0), R = new THREE.Matrix4().extractRotation(cam.matrixWorld), p = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), t = new THREE.Vector3(0, 0, -1).applyMatrix4(R).add(p); p.y = 2 * this.y - p.y; t.y = 2 * this.y - t.y;
    v.coordinateSystem = cam.coordinateSystem; v.position.copy(p); v.up.set(0, 1, 0).applyMatrix4(R).reflect(n); v.lookAt(t); v.near = cam.near; v.far = cam.far; v.updateMatrixWorld(); v.projectionMatrix.copy(cam.projectionMatrix); fr.setFromProjectionMatrix(pm.multiplyMatrices(v.projectionMatrix, v.matrixWorldInverse), v.coordinateSystem); ball.center.setFromMatrixPosition(cam.matrixWorld); if (!fr.intersectsSphere(ball)) hide = [...hide, cam]; // the rifle hangs above, only somebody who looks down sees it in the water
    // near plane moved onto the water so nothing below it shows
    const pl = new THREE.Plane().setFromNormalAndCoplanarPoint(n, new THREE.Vector3(0, this.y - .02, 0)).applyMatrix4(v.matrixWorldInverse), c = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant), e = v.projectionMatrix.elements;
    const q = new THREE.Vector4((Math.sign(c.x) + e[8]) / e[0], (Math.sign(c.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); c.multiplyScalar(1 / c.dot(q)); e[2] = c.x; e[6] = c.y; e[10] = c.z; e[14] = c.w; v.projectionMatrixInverse.copy(v.projectionMatrix).invert();
    for (const o of hide) o.visible = false; const st = THREE.RendererUtils.resetRendererState(r, {}); r.setRenderTarget(this.rt); r.setClearColor(0x000000, 0); const au = r.shadowMap.enabled; r.render(scene, v); r.setRenderTarget(null); THREE.RendererUtils.restoreRendererState(r, st); for (const o of hide) o.visible = true;
  }
}
