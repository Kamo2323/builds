// The pictures the main pass draws into, and what every material writes there without knowing it.
//   output    linear light, alpha = log2 of the light that falls on the surface (units of HANDOVER.md 1), -24 = no such light (sky, lamps, bare metal)
//   velocity  position on screen now minus one picture ago, -1 to 1, without the jitter
//   reactive  0 to 0.9, how much the smoothing trusts the new picture. material.js setReactive()
import * as THREE from 'three/webgpu';
import { positionView, mrt, output, velocity, float, vec2, vec3, vec4, property, diffuseColor, diffuseContribution, luminance, log2, max, screenUV, normalView, normalViewGeometry, negateOnBackSide, packNormalToOctahedral } from 'three/tsl';
import { skyTurn } from './motion.js'; import { L } from '../shared/level.js';

const totalDiffuse = property('vec3', 'totalDiffuse');
export const DARK = -24, isSky = m => m.name === 'Background.material' || m.isSky === true;

// The sky has no depth and no object, so three.js cannot know its motion
const skyVelocity = () => { const n = vec2(screenUV.x.mul(2).sub(1), screenUV.y.mul(-2).add(1)).toVar(), p = skyTurn.mul(vec4(n, 1, 1)).toVar(); return n.sub(p.xy.div(p.w)); };

class SolidOutput extends THREE.Node {                        // colour plus incoming light
  static get type() { return 'GRSolidOutput'; }
  constructor() { super('vec4'); }
  setup(b) {
    const m = b.material; if (m.transparent) return output;
    if (m.lights !== true || m.isMeshBasicNodeMaterial === true || isSky(m)) return vec4(output.rgb, DARK);
    const std = m.isMeshStandardNodeMaterial === true, own = luminance(std ? diffuseContribution : diffuseColor.rgb).toVar(), e = luminance(totalDiffuse).mul(Math.PI).div(max(own, 1e-4)).toVar();
    return vec4(output.rgb, own.greaterThan(.012).and(e.greaterThan(1e-5)).select(log2(max(e, 1e-5)), float(DARK)));
  }
}
class SolidVelocity extends THREE.Node { static get type() { return 'GRSolidVelocity'; } constructor() { super('vec2'); } setup(b) { return isSky(b.material) ? skyVelocity() : velocity; } }
// See-through things: glass and water that write depth own their pixel, smoke and spray leave the motion of what is behind them.
class ClearVelocity extends THREE.Node { static get type() { return 'GRClearVelocity'; } constructor() { super('vec4'); } setup(b) { return b.material.depthWrite ? vec4(velocity, 0, 1) : vec4(0); } convert() { return this; } }
class ClearReactive extends THREE.Node { static get type() { return 'GRClearReactive'; } constructor() { super('float'); } setup(b) { return b.material.depthWrite ? output.a.mul(.3) : output.a.min(.9); } }

const blend = (src, dst, eq) => Object.assign(new THREE.BlendMode(THREE.CustomBlending), { blendSrc: src, blendDst: dst, blendEquation: eq });
export const solidMRT = mrt({ output: new SolidOutput(), velocity: new SolidVelocity(), reactive: float(0) });
export const clearMRT = mrt({ output, velocity: new ClearVelocity(), reactive: new ClearReactive() });
clearMRT.setBlendMode('velocity', blend(THREE.SrcAlphaFactor, THREE.OneMinusSrcAlphaFactor, THREE.AddEquation));
// First pass, only when a part asks for it (view.need.pre): depth and the direction of the surface, two numbers from -1 to 1
// Playing: concrete, roads, steel and towers give the direction of the plain shape here, not that of every pore. This picture is only read for the shade in corners, and their full direction needs half the shader of the main pass again (M, 25 December: 1.1 MB of text in 20 shaders, and its time on the card)
class FirstNormal extends THREE.Node { static get type() { return 'GRFirstNormal'; } get nodeType() { return L.once ? 'vec4' : 'vec2'; } set nodeType(t) {} setup(b) { const n = packNormalToOctahedral(b.material.smoothFirst ? negateOnBackSide(normalViewGeometry) : normalView); return L.once ? vec4(n, packNormalToOctahedral(positionView.dFdx().cross(positionView.dFdy()).normalize())) : n; } }
export const preMRT = mrt({ normal: new FirstNormal() });
// three.js leaves out what a pass does not need, but not a colour that comes out of a function (Fn). So these materials say it themselves. Only for solid ones without holes
export const smoothFirst = m => { if (L.film) return m; for (const [k, no] of Object.entries({ setupDiffuseColor: () => { diffuseColor.assign(vec4(1)); }, setupAmbientOcclusion: () => {}, setupVariants: () => {}, setupLighting: () => vec3(0) })) { const own = m[k]; Object.defineProperty(m, k, { configurable: true, writable: true, enumerable: false, value(b) { return b.renderer.getMRT() === preMRT ? no() : own.call(this, b); } }); } m.smoothFirst = true; return m; };
clearMRT.setBlendMode('reactive', blend(THREE.OneFactor, THREE.OneFactor, THREE.MaxEquation));

export function sceneTarget(w, h) {
  const rt = new THREE.RenderTarget(w, h, { count: 3, type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: true });
  const [o, v, r] = rt.textures; o.name = 'output'; v.name = 'velocity'; r.name = 'reactive';
  v.format = THREE.RGFormat; v.type = THREE.HalfFloatType; v.minFilter = v.magFilter = THREE.NearestFilter; r.format = THREE.RedFormat; r.type = THREE.UnsignedByteType;
  const d = rt.depthTexture = new THREE.DepthTexture(w, h, THREE.FloatType); d.name = 'depth'; d.isRenderTargetTexture = true; d.minFilter = d.magFilter = THREE.NearestFilter;
  return rt;
}
// A second target onto the same depth picture, holding the normals
export function preTarget(rt) { const p = new THREE.RenderTarget(1, 1, { type: THREE.HalfFloatType, format: L.once ? THREE.RGBAFormat : THREE.RGFormat, /* Mac: with the direction of the flat triangle, for src/light/once.js */ minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false, depthBuffer: true, depthTexture: rt.depthTexture }); p.texture.name = 'normal'; return p; }
// Colour only, onto the picture of the main pass: haze and other layers over the whole screen
export function airTarget(rt) { const a = new THREE.RenderTarget(1, 1, { type: THREE.HalfFloatType, generateMipmaps: false, depthBuffer: false }); a.textures[0] = a.texture = rt.textures[0]; return a; }
// What water and glass see behind them
export function behindTarget() { const b = new THREE.RenderTarget(1, 1, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: true }); b.texture.name = 'behind'; const d = b.depthTexture = new THREE.DepthTexture(1, 1, THREE.FloatType); d.name = 'behind depth'; d.minFilter = d.magFilter = THREE.NearestFilter; return b; }
