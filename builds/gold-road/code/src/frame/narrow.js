// Playing: fewer numbers from a corner to the points between. three.js hands every corner's place over five times (as it is, in the world, in front of the camera, its way to the eye, one picture ago) and its direction twice,
// 31 numbers for a wall, 31 for a leaf. Apple's chips write all corners of a pass into memory before they colour the first point, so with two million corners that is the fixed cost of a picture there.
// Here only the place in front of the camera travels, the others are worked out from it at the point (exact to .1 mm at the far end of the map). Wall 16, leaf 22. Film keeps three's own way. Must be loaded before the first shader is made (src/frame/view.js)
import { VaryingNode } from 'three/webgpu'; import { velocity, positionView, positionWorld, positionPrevious, normalViewGeometry, cameraViewMatrix, cameraWorldMatrix, vec4 } from 'three/tsl'; import { L } from '../shared/level.js';
const off = L.film || new URLSearchParams(globalThis.location?.search || '').has('wide');      // &wide: three's own way, for comparing
const FROM = { v_positionWorld: () => cameraWorldMatrix.mul(vec4(positionView, 1)).xyz, v_positionViewDirection: () => positionView.negate(), v_normalWorldGeometry: () => normalViewGeometry.transformNormalByInverseViewMatrix(cameraViewMatrix) };
const plain = b => { const m = b.material; return !!m && !m.vertexNode && !m.isSpriteNodeMaterial && !m.isPointsNodeMaterial && !!b.camera?.isPerspectiveCamera; };
if (!off) {
  const setup = VaryingNode.prototype.setup; VaryingNode.prototype.setup = function (b) { const f = b.shaderStage === 'fragment' && Object.hasOwn(FROM, this.name) && FROM[this.name]; return f && plain(b) ? f() : setup.call(this, b); };
  // the way on the screen since the last picture. What stands still (towers and everything else out of src/buildings/crowd.js) was where it is
  const was = velocity.setup; velocity.setup = function (b) {
    if (!plain(b)) return was.call(this, b); const now = this.currentProjectionMatrix.mul(vec4(positionView, 1)), V = this.previousCameraViewMatrix, old = this.previousProjectionMatrix.mul(b.object?.userData?.crowd ? V.mul(vec4(positionWorld, 1)) : V.mul(this.previousModelWorldMatrix).mul(positionPrevious));
    return now.xy.div(now.w).sub(old.xy.div(old.w)); };
}
