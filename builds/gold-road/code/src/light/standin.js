// The stand-in asphalt of src/plants/stage.js is nearly black. A sunny street is pale grey, and half of every picture is street: until a real road lies there, this one is bleached.
// A road brought by another part (new mesh, old one gone or hidden) is never touched.
import { vec3, vec4, uniform } from 'three/tsl';
export function bleach(scene) {
  const S = { gain: uniform(3.6), soft: uniform(1), road: null };
  for (const o of scene.children) {
    const n = o.geometry?.attributes.normal, u = o.geometry?.attributes.uv, m = o.material; if (!o.isMesh || o.isInstancedMesh || !n || !u || n.count !== 442 || n.getY(0) !== 1 || Math.abs(u.getY(0) - 5.05) > .01 || !m.colorNode) continue;
    const c = m.colorNode.xyz.mul(S.gain); m.colorNode = vec4(c.div(c.mul(S.soft).add(1)).mul(vec3(1.03, 1, .955)), 1); m.needsUpdate = true; S.road = o;
  } return S;
}
