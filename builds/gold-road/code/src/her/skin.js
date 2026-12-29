// Skin: light that softens and reddens as it turns away, two layers of shine, pores that fade with distance, sweat and dirt.
import * as THREE from 'three/webgpu';
import { Fn, attribute, uniform, texture, uv, vec2, vec3, vec4, float, normalView, normalGeometry, positionViewDirection, positionView, positionWorld, normalMap, dot, max, min, pow, exp, saturate, mix, smoothstep, cameraWorldMatrix, BRDF_GGX, TBNViewMatrix, normalViewGeometry, varying, fract, screenCoordinate, normalWorldGeometry } from 'three/tsl'; import { cam } from '../frame/motion.js';
import { setReactive } from '../shared/material.js'; import { calm4, faint } from './bones.js';
// while playing the pale street sends no light back up (the film works that out), so the shade side gets it here
const LIFT = 3.1;
class SkinLight extends THREE.LightingModel {
  everyPoint = true;                                                          // calm4 asks the points next door, so the light may not be left out at some of them (src/light/skip.js)
  constructor(o) { super(); this.o = o; }
  direct({ lightDirection: L, lightColor: raw, reflectedLight }) {
    const lightColor = calm4(raw);
    const { colour, rough, smooth, fine, oil, wide, shine } = this.o, a = dot(smooth, L), b = dot(fine, L);
    // three softened edges: red travels furthest in skin, blue hardly at all
    const wrap = (n, w) => saturate(n.add(w).div(1 + w)), soft = vec3(pow(wrap(mix(b, a, .85), wide), 1.45), pow(wrap(mix(b, a, .5), .10), 1.12), pow(wrap(mix(b, a, .3), .04), 1.05));
    reflectedLight.directDiffuse.addAssign(lightColor.mul(soft).mul(colour).mul(1 / Math.PI));
    const face = saturate(b).toVar(), one = BRDF_GGX({ lightDirection: L, f0: vec3(.028), f90: float(1), roughness: rough, normalView: fine }), two = BRDF_GGX({ lightDirection: L, f0: vec3(.028), f90: float(1), roughness: oil, normalView: fine }); reflectedLight.directSpecular.addAssign(lightColor.mul(face).mul(mix(one, two, .25)).mul(shine));
  }
  indirect(b) { const { irradiance, reflectedLight, ambientOcclusion } = b.context, { colour, ao } = this.o, k = faint(ambientOcclusion, this.o.film).mul(ao).toVar(); reflectedLight.indirectDiffuse.addAssign(irradiance.mul(colour).mul(vec3(...this.o.warm)).mul(this.o.film ? 1 : LIFT).mul(pow(vec3(k), vec3(.62, .92, 1.0))).mul(1 / Math.PI)); }
  indirectRadiance(at, b) { const { fine, rough, ao } = this.o, V = positionViewDirection, nv = saturate(dot(fine, V)), r = V.negate().reflect(fine), d = cameraWorldMatrix.mul(vec4(r, 0)).xyz.normalize(), f = pow(nv.oneMinus(), 5).mul(float(1).sub(rough).max(.028).sub(.028)).add(.028); b.context.reflectedLight.indirectSpecular.addAssign(at(d, rough).mul(f).mul(ao).mul(smoothstep(-.3, .6, nv).mul(.6).add(.4))); }
}
class SkinMaterial extends THREE.MeshStandardNodeMaterial { static get type() { return 'HerSkinMaterial'; } constructor(o) { super(); this.o = o; this.metalness = 0; this.sunBehind = true; } setupLightingModel() { return new SkinLight(this.o); } }
export function makeSkin(ctx, pts, D, T) {
  const L = T.limbs, o = { warm: T.warm || [1, 1, 1], film: ctx.film, wide: L ? .20 : .30, shine: L ? 1.55 : 1 }, m = new SkinMaterial(o), at = uv(), c = texture(T.colour, at), d = texture(T.data, at), wet = uniform(0), dirt = uniform(.0), far = positionView.z.negate(), near = smoothstep(4.5, .7, far); pts.dress(m, .007);
  const n = normalMap(texture(T.normal, at), vec2(near.mul(.9).add(.1)));
  const limb = L ? varying(attribute('limb', 'float'), 'vLimb') : null, base = L ? mix(vec3(dot(c.rgb, vec3(.2126, .7152, .0722))), c.rgb, mix(float(1), float(L.sat), limb)).mul(mix(vec3(1), vec3(...L.tint), limb)) : c.rgb;                  // arms: closer to the face, less orange
  Object.assign(o, { colour: base.toVar(), smooth: normalView, fine: n, rough: mix(d.r, .22, wet).clamp(.18, 1).toVar(), oil: mix(d.r, .22, wet).mul(.74).clamp(.16, 1), ao: d.g });
  if (ctx.film) { const q = screenCoordinate.xy, ign = v => fract(fract(dot(v, vec2(.06711056, .00583715))).mul(52.9829189)), o3 = fract(vec3(ign(q), ign(q.yx.add(vec2(37, 113))), ign(q.add(vec2(91, 17)))).add(vec3(.8191725, .6710436, .5497005).mul(float(cam.count.bitAnd(8191))))).sub(.5); const way = o3.mul(.06), up = normalWorldGeometry; m.skyAt = positionWorld.add(way.sub(up.mul(dot(way, up)))).add(up.mul(.006)); }          // light wanders 3 cm along the skin: the light part asks the sky there, so no leaf leaves a hard edge on her. Along it only: a point inside her is dark and makes grain
  m.colorNode = base; m.roughnessNode = d.r; setReactive(m, 0); m.name = 'her-skin'; const g = pts.shape(D.index, D.uv, L ? { limb: new THREE.BufferAttribute(Float32Array.from({ length: pts.n }, (_, i) => THREE.MathUtils.smoothstep(Math.abs(D.position[i * 3]), .150, .235)), 1) } : {}), mesh = new THREE.Mesh(g, m); mesh.name = 'her-skin'; mesh.castShadow = mesh.receiveShadow = true; return { mesh, wet, dirt, dispose() { g.dispose(); m.dispose(); } };
}
