// How leaves and petals take light: front, light let through from behind, glow towards the sun, sky from both sides, a thin sheen.
import * as THREE from 'three/webgpu';
import { uniform, Fn, vec3, vec4, float, max, min, mix, pow, dot, exp2, normalView, positionViewDirection, normalWorld, cameraViewMatrix, diffuseColor, smoothstep } from 'three/tsl';
const PI = Math.PI; export const BACK = .92;
// what the sunlit road throws back at everything that leans over it. index.js fills it in every picture: sun x .64 (height) x road colour x share of the road in sun
export const ROAD = uniform(new THREE.Color(0, 0, 0));
export class LeafLight extends THREE.LightingModel {
  constructor({ T, rough, sheen = 1, lit = null }) { super(); Object.assign(this, { T, rough, sheen, lit }); }   // lit: share of the sun its own plant leaves over for this sprig, worked out while growing (sunAll in grow.js)
  direct({ lightDirection: l, lightColor: S0, reflectedLight: r }) {
    const S = this.lit ? S0.mul(this.lit) : S0, n = normalView, v = positionViewDirection, nl = n.dot(l).toVar(), front = nl.max(0), back = nl.negate().max(0), glow = pow(v.negate().dot(l).max(0), 8).mul(.35);
    const h = l.add(v).normalize(), nh = n.dot(h).max(0), a = this.rough.mul(this.rough).toVar(), a2 = a.mul(a), d = nh.mul(nh).mul(a2.sub(1)).add(1), D = a2.div(d.mul(d).mul(PI)), k = a.mul(.5), nv = n.dot(v).max(.04), G = float(.25).div(nv.mul(k.oneMinus()).add(k).mul(front.mul(k.oneMinus()).add(k))), F = pow(v.dot(h).max(0).oneMinus(), 5).mul(.96).add(.04);
    r.directDiffuse.addAssign(S.mul(diffuseColor.rgb.mul(front).add(this.T.mul(back.mul(BACK).add(glow).add(.05)))).div(PI)); r.directSpecular.addAssign(S.mul(D.mul(G).mul(F).mul(front).mul(this.sheen).min(6)));
  }
  indirect(b) {
    const { ambientOcclusion: o, irradiance: E, reflectedLight: r } = b.context, R = diffuseColor.rgb, colour = R.add(this.T).toVar();
    // light that bounced between leaves takes their colour instead of going grey
    const ao = pow(vec3(o.max(.002)), vec3(1).sub(colour.mul(.55).min(.42))); const down = normalWorld.y.negate().mul(.5).add(.5).clamp(0, 1).toVar(), up = down.oneMinus(); r.indirectDiffuse.addAssign(E.mul(R.add(this.T.mul(.8))).mul(ao).div(PI)); r.indirectDiffuse.addAssign(vec3(ROAD).mul(R.mul(down).add(this.T.mul(up).mul(.8))).mul(pow(o.max(.002), .85)).div(PI));
    const nv = normalView.dot(positionViewDirection).max(0), F = pow(nv.oneMinus(), 5).mul(this.rough.oneMinus()).mul(.9).add(.04); r.indirectSpecular.addAssign(E.mul(F).mul(o).mul(this.sheen).div(PI));
  }
}
export class LeafMaterial extends THREE.NodeMaterial {
  static get type() { return 'LeafMaterial'; }
  constructor(o = {}) { super(); this.lights = true; this.side = THREE.DoubleSide; this.leaf = null; this.setValues(o); }
  setupLightingModel() { return new LeafLight(this.leaf); }
}
// A surface that wears pictures from bake.js: lit holds the finished sunlight, own what the leaves make of the sky's light
class CoatLight extends THREE.LightingModel {
  constructor(lit, own) { super(); this.lit = lit; this.own = own; }
  direct({ lightDirection: l, lightColor: S, reflectedLight: r }) { const glow = pow(positionViewDirection.negate().dot(l).max(0), 8).mul(.30); r.directDiffuse.addAssign(S.mul(this.lit.mul(glow.add(1))).div(PI)); }
  indirect(b) { const { irradiance: E, reflectedLight: r } = b.context; r.indirectDiffuse.addAssign(E.mul(this.own).div(PI)); }
}
export class CoatMaterial extends THREE.NodeMaterial {
  static get type() { return 'CoatMaterial'; }
  constructor(o = {}) { super(); this.lights = true; this.side = THREE.DoubleSide; this.coat = null; this.sunBehind = true; this.sunBaked = true; this.setValues(o); }
  setupLightingModel() { return new CoatLight(...this.coat); }
}
