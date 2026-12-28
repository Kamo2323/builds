// Where everything was one picture ago, and the camera as numbers for every shader.
//   moves(material, (p, t) => p.add(...))   bends a material in the vertex shader (wind, waves) and tells the smoothing how it was bent before
//   still(object)                           after a jump to a new place or pose: this object has no motion in the coming picture
//   rides(wheel, car)                       a spinning part moves on screen like the body it sits on: its spin is drawn (a disc), not smeared sideways
//   clock.now, clock.last                   game time of this picture and the last one, for shaders. Never three's own time
//   cam.*, worldAt(uv, depth), farOf(depth) the camera of this picture
import * as THREE from 'three/webgpu';
import { velocity, uniform, Fn, positionLocal, positionPrevious, vec2, vec3, vec4 } from 'three/tsl';

export const clock = { now: uniform(0), last: uniform(0) };
export const moves = (material, where) => { material.positionNode = Fn(builder => { if (builder.needsPreviousData()) positionPrevious.assign(where(positionPrevious, clock.last)); return where(positionLocal, clock.now); })(); return material; };

// clip = projection x view. "steady" is without the tiny shift of the smoothing. Depth is 0 near, 1 far.
export const cam = { clip: uniform(new THREE.Matrix4()), clipInv: uniform(new THREE.Matrix4()), steady: uniform(new THREE.Matrix4()), last: uniform(new THREE.Matrix4()), proj: uniform(new THREE.Matrix4()), projInv: uniform(new THREE.Matrix4()), view: uniform(new THREE.Matrix4()), world: uniform(new THREE.Matrix4()),
  pos: uniform(new THREE.Vector3()), near: uniform(.1), far: uniform(3000), size: uniform(new THREE.Vector2(1, 1)), count: uniform(0, 'uint'), jitter: uniform(new THREE.Vector2()) };
export const farOf = depth => cam.near.mul(cam.far).div(cam.far.sub(depth.mul(cam.far.sub(cam.near))));                     // metres in front of the camera
export const viewAt = (uv, depth) => { const p = cam.projInv.mul(vec4(uv.x.mul(2).sub(1), uv.y.mul(-2).add(1), depth, 1)).toVar(); return p.xyz.div(p.w); };
export const worldAt = (uv, depth) => { const p = cam.clipInv.mul(vec4(uv.x.mul(2).sub(1), uv.y.mul(-2).add(1), depth, 1)).toVar(); return p.xyz.div(p.w); };
export const lastUvAt = world => { const p = cam.last.mul(vec4(world, 1)).toVar(); return vec2(p.x.div(p.w).mul(.5).add(.5), p.y.div(p.w).mul(-.5).add(.5)); };   // where a fixed point was on screen one picture ago

// three.js keeps the last matrix of each object, also when it was out of sight for minutes. Here an object that was not drawn in the last picture has no motion of its own.
const objects = new WeakMap(), V = new THREE.Matrix4(), V0 = new THREE.Matrix4(), P = new THREE.Matrix4(), P0 = new THREE.Matrix4(), turnNow = new THREE.Matrix4(), turnLast = new THREE.Matrix4(), _m = new THREE.Matrix4();
export const skyTurn = uniform(new THREE.Matrix4());          // carries a direction from this picture into the last one
let picture = 0; const skinned = new Set();
export function aim(camera, projection, fresh, size, count, drawn) {
  picture = drawn; V0.copy(V); P0.copy(P); V.copy(camera.matrixWorldInverse); P.copy(projection); if (fresh) { V0.copy(V); P0.copy(P); }
  for (const o of skinned) if (!o.parent) skinned.delete(o); else if (o.visible && objects.get(o).at !== picture - 1) o.skeleton.update();   // was out of sight: old and new pose are the same
  cam.last.value.copy(cam.steady.value); cam.steady.value.multiplyMatrices(P, V); if (fresh) cam.last.value.copy(cam.steady.value);
  turnNow.multiplyMatrices(P, _m.copy(V).setPosition(0, 0, 0)); turnLast.multiplyMatrices(P0, _m.copy(V0).setPosition(0, 0, 0)); skyTurn.value.multiplyMatrices(turnLast, _m.copy(turnNow).invert());
  cam.proj.value.copy(camera.projectionMatrix); cam.projInv.value.copy(camera.projectionMatrixInverse); cam.view.value.copy(V); cam.world.value.copy(camera.matrixWorld); cam.clip.value.multiplyMatrices(camera.projectionMatrix, V); cam.clipInv.value.copy(cam.clip.value).invert();
  cam.pos.value.setFromMatrixPosition(camera.matrixWorld); cam.near.value = camera.near; cam.far.value = camera.far; cam.size.value.copy(size); cam.count.value = count;
  cam.jitter.value.set(camera.projectionMatrix.elements[8] - projection.elements[8], camera.projectionMatrix.elements[9] - projection.elements[9]);
}
const entry = object => { let o = objects.get(object); if (!o) { objects.set(object, o = { at: -9, now: new THREE.Matrix4(), last: new THREE.Matrix4(), host: null }); if (object.isSkinnedMesh) skinned.add(object); } return o; };
const track = object => { const o = entry(object); if (o.at !== picture) { if (o.at === picture - 1) o.last.copy(o.now); else o.last.copy(object.matrixWorld); o.now.copy(object.matrixWorld); o.at = picture; } return o; };
export const rides = (object, host) => object.traverse(x => { entry(x).host = host; });
velocity.update = function ({ object }) {
  const o = track(object);
  if (o.host) { const h = track(o.host); this.previousModelWorldMatrix.value.multiplyMatrices(h.last, _m.copy(h.now).invert()).multiply(o.now); } else this.previousModelWorldMatrix.value.copy(o.last); this.previousCameraViewMatrix.value.copy(V0); this.previousProjectionMatrix.value.copy(P0); this.currentProjectionMatrix.value.copy(P);
};
const calm = o => { const d = objects.get(o); if (d) d.at = -9; if (o.skeleton) { o.skeleton.bones.forEach(b => b.updateWorldMatrix(true, false)); o.skeleton.update(); } };
export function still(object) { object.updateWorldMatrix(true, true); object.traverse(calm); }
