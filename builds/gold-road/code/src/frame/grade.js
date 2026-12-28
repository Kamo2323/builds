// The agreed curve (shared/curve.js) and the grading, baked into one table of 64 x 64 x 64. Input: light after exposure, log2 from -10 to +6. Output: ready for the screen (sRGB).
import * as THREE from 'three/webgpu';
import { Fn, globalId, vec3, vec4, float, exp2, uniform, textureStore, sRGBTransferOETF, smoothstep, mix, clamp } from 'three/tsl';
import { goldRoadCurve, toLab, toRGB } from '../shared/curve.js';
export const LO = -10, RANGE = 16, SIZE = 64;
export class Grade {
  constructor() {
    const t = this.tex = new THREE.Storage3DTexture(SIZE, SIZE, SIZE); t.name = 'colour table'; t.type = THREE.HalfFloatType; t.generateMipmaps = false;
    // contrast 1 = as the curve makes it. rich = colour strength. shade and light = small shifts of colour in dark and bright parts (OKLab a, b)
    const u = this.u = { contrast: uniform(1), rich: uniform(1), shade: uniform(new THREE.Vector2(0, 0)), light: uniform(new THREE.Vector2(0, 0)) };
    this.kernel = Fn(() => {
      const i = vec3(globalId), c = i.equal(vec3(0)).select(vec3(0), exp2(i.div(SIZE - 1).mul(RANGE).add(LO))), lab = toLab(goldRoadCurve(c, float(1))).toVar(), L = lab.x.toVar();
      const mid = float(.56), s = L.lessThan(mid).select(L.div(mid).pow(u.contrast).mul(mid), L.oneMinus().max(0).div(mid.oneMinus()).pow(u.contrast).oneMinus().mul(mid.oneMinus()).add(mid)).toVar();
      const ab = lab.yz.mul(s.div(L.max(1e-4)).min(1.3)).mul(u.rich).add(u.shade.mul(smoothstep(.02, .2, s).mul(smoothstep(.65, .3, s)))).add(u.light.mul(smoothstep(.55, .85, s).mul(smoothstep(1, .93, s))));
      textureStore(this.tex, globalId, vec4(sRGBTransferOETF(clamp(toRGB(vec3(s, ab)), 0, 1)), 1));
    })().computeKernel([4, 4, 4]).setName('colour table');
  }
  bake(renderer) { renderer.compute(this.kernel, [SIZE / 4, SIZE / 4, SIZE / 4]); }
}
