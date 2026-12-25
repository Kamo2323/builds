// Ambient light from the sea, the horizon and the ground, added to every standard material.
import * as THREE from 'three/webgpu';
import { Fn, If, cameraProjectionMatrix, vec2, vec3, vec4, float, mix, smoothstep, normalWorld, normalView, roughness, positionViewDirection, cameraWorldMatrix, positionWorld, texture, exp, min, max, uniform } from 'three/tsl';
import { U, SUN, seaField, absorb, uvw, W } from './env.js';
const sunV = vec3(SUN.x, SUN.y, SUN.z);
export const extra = { irradiance: null, screen: null, above: null }; // optional probe light, set by the world
export const skyRad = Fn(([d, rough]) => {
  const y = d.y.toVar(), s = rough.mul(.5).add(.12);
  const c = mix(U.ambSide, U.ambTop, smoothstep(float(0).sub(s.mul(.4)), s.add(.45), y)).toVar();
  c.assign(mix(c, U.ambLow, smoothstep(s.mul(.5), s.negate(), y)));
  const g = d.dot(sunV).max(0).toVar();
  c.addAssign(U.sun.mul(g.pow(mix(90, 6, rough)).mul(mix(2.4, .5, rough)).add(g.pow(4).mul(.22))).mul(U.sunI.mul(.16)));
  return c;
});
class SeaLight extends THREE.LightingNode {
  constructor(wet = 0, wetFar = false) { super(); this.wet = wet; this.wetFar = wetFar; } // wet: how much of last frame's picture shows up in the reflections
  setup(b) {
    const occ = texture(W.normTex, uvw(positionWorld.xz)).z.mul(.6).add(.4);
    const thick = absorb(seaField(positionWorld.xz).y.sub(.34).max(0).mul(1.4)).toVar();
    const n = normalWorld, irr = mix(mix(U.ambSide, U.ambTop, n.y.mul(.5).add(.5)), U.ambLow, smoothstep(.25, -1, n.y)).mul(Math.PI * .92).mul(thick).toVar();
    if (extra.irradiance) irr.assign(extra.irradiance(irr, n));
    b.context.irradiance.addAssign(irr.mul(occ));
    const rv = positionViewDirection.negate().reflect(normalView).transformDirection(cameraWorldMatrix);
    let rad = skyRad(rv, roughness).mul(thick);
    if (this.wetFar && extra.above) { const dry = rad, k = smoothstep(.0, .14, rv.y).mul(smoothstep(.02, .22, float(this.wet))).toVar(); rad = Fn(() => { const c = dry.toVar(); If(k.greaterThan(.004), () => { const m = extra.above(positionWorld, rv).toVar(), L = m.dot(vec3(.3, .6, .1)); m.mulAssign(L.min(L.sub(.4).mul(.12).add(.4)).div(L.max(.001))); m.assign(mix(vec3(L.min(.5)), m, 1.3).max(0).mul(smoothstep(.02, .7, L).mul(.55).add(.32))); c.assign(mix(c, m.mul(thick.mul(.3).add(.7)), k)); }); return c; })(); } // puddles mirror the real crowns
    if (this.wet && extra.screen) {
      const r = positionViewDirection.negate().reflect(normalView).toVar(), flat = r.xy.mul(float(.62).add(r.z.mul(.10))), pr = cameraProjectionMatrix, far = vec2(r.x.mul(pr.element(0).x), r.y.mul(pr.element(1).y)).div(r.z.negate().max(.05)), ahead = smoothstep(-.12, -.4, r.z);
      const q = mix(flat, far, ahead).mul(vec2(.5, -.5)).add(.5).toVar(), e = q.sub(.5).abs(), inside = smoothstep(.5, .40, max(e.x, e.y)), c = extra.screen.sample(q.clamp(.01, .99)).level(roughness.mul(6)).rgb;
      if (this.wetFar) rad = rad.mul(mix(1, extra.above ? 1 : .42, float(this.wet))); rad = mix(rad, c.mul(this.wetGain || (this.wetFar && extra.above ? .72 : 1.15)), this.wetFar ? float(this.wet).mul(inside).mul(ahead).mul(extra.above ? smoothstep(.36, .16, rv.y) : 1) : float(this.wet));
    }
    b.context.radiance.addAssign(rad.mul(occ));
  }
}
THREE.MeshStandardNodeMaterial.prototype.setupEnvironment = function () { return new SeaLight(this.wet || 0, this.wetFar); };
