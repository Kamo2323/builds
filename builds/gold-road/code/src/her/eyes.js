// Eyes: one skin of points with a bulging clear front. The iris lies behind it, so the look into the eye is bent and the pupil has depth. A wet, sharp shine on top.
import * as THREE from 'three/webgpu';
import { Fn, uniform, attribute, varying, vec2, vec3, vec4, float, normalView, positionViewDirection, positionLocal, positionWorld, cameraPosition, dot, max, min, pow, exp, sin, atan, saturate, mix, smoothstep, cameraWorldMatrix, cameraViewMatrix, BRDF_GGX, select, length, normalize, mx_noise_float, cross, sqrt, refract } from 'three/tsl';
import { setReactive } from '../shared/material.js';
class EyeLight extends THREE.LightingModel {
  constructor(o) { super(); this.o = o; }
  direct({ lightDirection: L, lightColor, reflectedLight }) { const { colour, lid, iris, bowl } = this.o, N = normalView, w = saturate(dot(N, L).add(.22).div(1.22)), catchlight = saturate(dot(bowl, L)); reflectedLight.directDiffuse.addAssign(lightColor.mul(colour).mul(mix(w, catchlight.mul(1.35), iris)).mul(lid).mul(1 / Math.PI)); reflectedLight.directSpecular.addAssign(lightColor.mul(saturate(dot(N, L))).mul(BRDF_GGX({ lightDirection: L, f0: vec3(.03), f90: float(1), roughness: float(.012), normalView: N })).mul(lid)); }
  indirect(b) { const { irradiance, reflectedLight, ambientOcclusion } = b.context, { colour, lid } = this.o; reflectedLight.indirectDiffuse.addAssign(irradiance.mul(colour).mul(lid).mul(1 / Math.PI)); }
  indirectRadiance(at, b) { const N = normalView, V = positionViewDirection, d = cameraWorldMatrix.mul(vec4(V.negate().reflect(N), 0)).xyz.normalize(), f = pow(saturate(dot(N, V)).oneMinus(), 5).mul(.9).add(.03); b.context.reflectedLight.indirectSpecular.addAssign(at(d, float(.06)).mul(f).mul(this.o.lid)); }
}
class EyeMaterial extends THREE.MeshStandardNodeMaterial { static get type() { return 'HerEyeMaterial'; } constructor(o) { super(); this.o = o; this.metalness = 0; } setupLightingModel() { return new EyeLight(this.o); } }
export function makeEyes(ctx, bones, pts, D) {
  const o = {}, m = new EyeMaterial(o); pts.dress(m); const g = pts.shape(D.index, null, { place: new THREE.BufferAttribute(D.local, 3), which: new THREE.BufferAttribute(new Float32Array(D.side), 1) });
  const p = attribute('place', 'vec3'), which = attribute('which', 'float'), ids = ['eye_l', 'eye_r'].map(n => bones.ix[n]), row = r => select(which.lessThan(.5), bones.rows.element(ids[0] * 3 + r), bones.rows.element(ids[1] * 3 + r)), ax = [0, 1, 2].map(r => row(r).xyz), intoEye = d => vec3(ax[0].x.mul(d.x).add(ax[1].x.mul(d.y)).add(ax[2].x.mul(d.z)), ax[0].y.mul(d.x).add(ax[1].y.mul(d.y)).add(ax[2].y.mul(d.z)), ax[0].z.mul(d.x).add(ax[1].z.mul(d.y)).add(ax[2].z.mul(d.z)));
  const view = varying(intoEye(cameraPosition.sub(positionWorld)), 'vEyeView'), zAxis = varying(vec3(ax[0].z, ax[1].z, ax[2].z), 'vEyeZ'), R = Math.sin(D.iris), Z = Math.cos(D.iris) - .06;
  const colour = Fn(() => {
    const q = p.toVar(), v = view.normalize().negate().toVar(), nrm = q.sub(vec3(0, 0, .32)).normalize(), inside = refract(v, nrm, 1 / 1.336).toVar(), t = q.z.sub(Z).div(max(inside.z.negate(), .2)), hit = q.xy.add(inside.xy.mul(t)), onFront = smoothstep(R * 1.02, R * .97, length(q.xy)).mul(smoothstep(0, .1, q.z)), k = mix(length(q.xy), length(hit), onFront).div(R).toVar(), an = atan(hit.y, hit.x);
    const fibre = mx_noise_float(vec3(sin(an).mul(9), sin(an.add(1.57)).mul(9), k.mul(1.4))).mul(.6).add(mx_noise_float(vec3(sin(an).mul(26), sin(an.add(1.57)).mul(26), k.mul(2.2).add(4))).mul(.5)).toVar(), ringy = k.sub(.52).add(fibre.mul(.07)), inner = vec3(.165, .072, .022), outer = vec3(.060, .026, .0105);
    const iris = mix(inner, outer, smoothstep(-.16, .22, ringy)).mul(fibre.mul(.9).add(1)).mul(smoothstep(1.03, .82, k).mul(.88).add(.12)), pupil = smoothstep(.335, .375, k), i = iris.mul(pupil).add(.0015);
    const away = length(p.xy.sub(vec2(0, 0))), vein = smoothstep(.62, .80, mx_noise_float(p.mul(vec3(5, 16, 5)).add(which.mul(9)))).mul(smoothstep(.42, .75, away)), white = mix(vec3(.63, .575, .535), vec3(.52, .27, .22), smoothstep(.40, .92, away).mul(.55).add(vein.mul(.35)));
    return mix(white, i, smoothstep(1.06, .95, k).mul(smoothstep(0, .1, q.z)));
  })();
  const at = length(p.xy).div(R), iris = smoothstep(1.0, .9, at).mul(smoothstep(0, .1, p.z)), lid = smoothstep(.305, .10, p.y).mul(smoothstep(-.42, -.24, p.y)).mul(smoothstep(.86, .62, p.x.abs())).mul(.82).add(.18), z = cameraViewMatrix.mul(vec4(zAxis, 0)).xyz.normalize(), bowl = z.mul(1.6).sub(normalView.mul(.6)).normalize();
  Object.assign(o, { colour: colour.toVar(), lid: lid.toVar(), iris, bowl }); m.colorNode = colour; m.roughnessNode = float(.08); setReactive(m, 0); m.name = 'her-eyes'; const mesh = new THREE.Mesh(g, m); mesh.name = 'her-eyes'; mesh.receiveShadow = true; mesh.castShadow = false; return { mesh, dispose() { g.dispose(); m.dispose(); } };
}
