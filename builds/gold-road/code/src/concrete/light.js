// Baked light on the second set of places. lmRect of each copy: offset x, offset y, scale, layer. Without a bake the rect scale is 0 and the reader is not built.
import { attribute, texture, uv, vec2, vec3, dot, max, mix, cameraWorldMatrix, vec4 } from 'three/tsl';
export function bakedLight({ colour, direction = null, gain = 1 }, normalV) {
  const r = attribute('lmRect', 'vec4'), u = uv(1).mul(r.z).add(r.xy), E = texture(colour, u).depth(r.w.add(.5).floor()).xyz.mul(gain); if (!direction) return E;
  const d = texture(direction, u).depth(r.w.add(.5).floor()).toVar(), n = cameraWorldMatrix.mul(vec4(normalV, 0)).xyz, dir = d.xyz.mul(2).sub(1); return E.mul(max(dot(n, dir).add(d.w), .06));   // direction picture: main direction times its share, and the share that comes from everywhere
}
