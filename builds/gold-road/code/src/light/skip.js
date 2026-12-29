// No light, no work. three.js works out the whole surface (gloss, grain, coat) for every light at every point, also where the light brings nothing: the sun in the shade, the nets of three waters on a street far away from all of them. Here a light without any colour at a point is left out. The picture stays the same. docs/speed.md
//   skipDark()    once, before any material is made. &skip=0 in the address: as three.js does it, to compare
// The sums the lights add to have to stand before the first If: three.js writes "sum = 0" where a sum is used first, and inside an If that is once in every branch. Each light then wiped out the ones before it, and the sun was gone (29 December, seen only in the pictures, the numbers looked good).
import * as THREE from 'three/webgpu'; import { If, vec3, max } from 'three/tsl';
export function skipDark() {
  const L = THREE.LightsNode.prototype; if (L.skipsDark || new URLSearchParams(location.search).get('skip') === '0') return; L.skipsDark = true; const work = L.setupDirectLight, begun = new WeakSet();
  L.setupDirectLight = function (b, node, data) {
    const { reflectedLight: sums, lightingModel: M } = b.context; if (M.everyPoint) return work.call(this, b, node, data); if (!begun.has(sums)) { begun.add(sums); for (const v of [...Object.values(sums), ...Object.values(M)]) if (v?.isVarNode) v.toStack(); }
    const c = vec3(data.lightColor).toVar(); If(max(c.r, max(c.g, c.b)).greaterThan(0), () => work.call(this, b, node, { ...data, lightColor: c }));
  };
}
