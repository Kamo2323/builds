import * as THREE from 'three';
import { NOISE } from './glsl.js';

export const G = { uT: { value: 0 }, uGB: { value: 1 } }; // global uniforms

const VDECL = `
attribute vec3 lp; attribute vec3 tint; attribute float seed;
varying vec3 vLp; varying vec3 vTint; varying vec3 vWp; varying float vSeed; varying vec3 vWn;
uniform float uT;
`;
const FDECL = `
varying vec3 vLp; varying vec3 vTint; varying vec3 vWp; varying float vSeed; varying vec3 vWn;
uniform float uT; uniform float uGB;
layout(location=1) out highp vec4 gInd; layout(location=2) out highp vec4 gSpec;
layout(location=3) out highp vec4 gNrm; layout(location=4) out highp vec4 gAlb;
`;
const BUMP = `
vec3 bumpN(vec3 sp, vec3 n, vec2 d, float fd){
  vec3 sx=dFdx(sp), sy=dFdy(sp); vec3 R1=cross(sy,n), R2=cross(n,sx); float det=dot(sx,R1);
  vec3 g=sign(det)*(d.x*R1+d.y*R2); return normalize(abs(det)*n-g+1e-12*n); }
`;
let uid = 0;
/** Procedural physical material. H: height function body (vec3 p)->float in metres. S: surface statements. */
export function pmat(o = {}) {
  const M = new THREE.MeshPhysicalMaterial({
    color: o.color ?? 0xffffff, roughness: o.rough ?? .6, metalness: o.metal ?? 0,
    emissive: o.emissive ?? 0, emissiveIntensity: o.emInt ?? 1,
    side: o.double ? THREE.DoubleSide : (o.side ?? THREE.FrontSide), envMapIntensity: o.env ?? 1,
  });
  if (o.clearcoat) { M.clearcoat = o.clearcoat; M.clearcoatRoughness = o.ccRough ?? .1; }
  if (o.sheen) { M.sheen = o.sheen; M.sheenColor = new THREE.Color(o.sheenColor ?? 0xffffff); M.sheenRoughness = o.sheenRough ?? .4; }
  if (o.irid) { M.iridescence = o.irid; M.iridescenceIOR = 1.6; M.iridescenceThicknessRange = [150, 500]; }
  if (o.ior) M.ior = o.ior;
  const U = o.uniforms || {};
  const udecl = Object.entries(U).map(([k, v]) => `uniform ${v.type || (v.value?.isVector3 || v.value?.isColor ? 'vec3' : v.value?.isVector2 ? 'vec2' : v.value?.isVector4 ? 'vec4' : v.value?.isMatrix4 ? 'mat4' : v.value?.isTexture ? 'sampler2D' : 'float')} ${k};`).join('\n');
  const key = JSON.stringify([o.hf, o.H, o.S, o.vert, o.decl, o.transl, o.cut, o.tail, udecl, o.vdecl]);
  M.customProgramCacheKey = () => key;
  M.onBeforeCompile = sh => {
    sh.uniforms.uT = G.uT; sh.uniforms.uGB = G.uGB; for (const k in U) sh.uniforms[k] = U[k];
    sh.vertexShader = VDECL + udecl + NOISE + (o.vdecl || '') + sh.vertexShader
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n vec3 VN=objectNormal; vec3 VP=position; ${o.vert || ''}\n objectNormal=VN;`)
      .replace('#include <begin_vertex>', `vec3 transformed=VP; vLp=lp; vTint=tint; vSeed=seed;`)
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 wpp=vec4(transformed,1.); vec3 wnn=objectNormal;
        #ifdef USE_INSTANCING
          wpp=instanceMatrix*wpp; wnn=mat3(instanceMatrix)*wnn;
        #endif
        vWp=(modelMatrix*wpp).xyz; vWn=normalize(mat3(modelMatrix)*wnn);`);
    let f = sh.fragmentShader;
    f = f.replace('#include <common>', '#include <common>\n' + FDECL + udecl + NOISE + BUMP + (o.decl || '') +
      (o.H ? `float HF(vec3 p){ ${o.H} }\n` : ''));
    f = f.replace('#include <color_fragment>', `vec3 col=diffuseColor.rgb*vTint; float rgh=roughness; float mtl=metalness; vec3 emi=totalEmissiveRadiance; float ccm=1.; float bmp=1.;
      vec3 P=vLp; vec3 WN=normalize(vWn)*(gl_FrontFacing?1.:-1.); vec3 VV=normalize(cameraPosition-vWp);
      { ${o.S || ''} }
      ${o.cut || ''}
      diffuseColor.rgb=max(col,vec3(0.));`);
    f = f.replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(rgh,.03,1.);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor=clamp(mtl,0.,1.);')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance=emi;');
    if (o.H) f = f.replace('#include <normal_fragment_maps>', `{ vec3 px=dFdx(vLp), py=dFdy(vLp); float h0=HF(vLp);
        vec2 dh=vec2(HF(vLp+px)-h0, HF(vLp+py)-h0)*bmp; dh*=smoothstep(.75,.2,length(fwidth(vLp))*${(o.hf ?? 60).toFixed(1)});
        normal=bumpN(-vViewPosition,normal,dh,faceDirection); }`);
    if (o.transl) f = f.replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
      void RE_DX(const in IncidentLight dl,const in vec3 gp,const in vec3 gn,const in vec3 gv,const in vec3 gc,const in PhysicalMaterial m,inout ReflectedLight rl){
        RE_Direct_Physical(dl,gp,gn,gv,gc,m,rl);
        rl.directDiffuse+=saturate(-dot(gn,dl.direction))*dl.color*m.diffuseColor*vec3(${o.transl.map(x => x.toFixed(3)).join(',')})*.318; }
      #undef RE_Direct
      #define RE_Direct RE_DX`);
    // split outputs for the screen-space light pass
    f = f.replace('#include <opaque_fragment>', `
      vec3 oDir=reflectedLight.directDiffuse+reflectedLight.directSpecular+totalEmissiveRadiance;
      vec3 oIndD=reflectedLight.indirectDiffuse; vec3 oIndS=reflectedLight.indirectSpecular;
      #ifdef USE_SHEEN
        oDir+=sheenSpecularDirect; oIndD+=sheenSpecularIndirect;
      #endif
      #ifdef USE_CLEARCOAT
        vec3 kk=1.-material.clearcoat*Fcc; oDir=oDir*kk+clearcoatSpecularDirect*material.clearcoat; oIndD*=kk; oIndS=oIndS*kk+clearcoatSpecularIndirect*material.clearcoat;
      #endif
      if(uGB<.5){ oDir+=oIndD+oIndS; }
      gl_FragColor=vec4(min(oDir,vec3(400.)),1.);
      gInd=vec4(oIndD,1.); gSpec=vec4(min(oIndS,vec3(60.)),1.);
      #ifdef USE_CLEARCOAT
        float outR=mix(roughnessFactor,clearcoatRoughness,.75*material.clearcoat);
      #else
        float outR=roughnessFactor;
      #endif
      gNrm=vec4(normal,outR); gAlb=vec4(diffuseColor.rgb,metalnessFactor); ${o.tail || ''}
    `).replace('#include <tonemapping_fragment>', '').replace('#include <colorspace_fragment>', '').replace('#include <fog_fragment>', '')
      .replace('#include <premultiplied_alpha_fragment>', '').replace('#include <dithering_fragment>', '');
    sh.fragmentShader = f;
  };
  if (o.vert || o.cut) {
    const mk = C => { const d = new C({ side: THREE.DoubleSide }); d.customProgramCacheKey = () => 'd' + key; d.onBeforeCompile = sh => {
      sh.uniforms.uT = G.uT; for (const k in U) sh.uniforms[k] = U[k];
      sh.vertexShader = 'attribute vec3 lp; attribute vec3 tint; attribute float seed; uniform float uT;\n' + udecl + NOISE + (o.vdecl || '') + sh.vertexShader.replace('#include <begin_vertex>', `vec3 VP=position, VN=normal; ${o.vert || ''}\n vec3 transformed=VP;`); }; return d; };
    M.userData.depth = mk(THREE.MeshDepthMaterial); M.userData.dist = mk(THREE.MeshDistanceMaterial);
  }
  M.name = o.name || 'p' + (uid++);
  return M;
}

/** Forward transparent shader (drawn after the opaque light pass). */
export function tmat({ vert, frag, uniforms = {}, additive, double, depthTest = true, decl = '', vdecl = '' }) {
  return new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, depthTest,
    side: double ? THREE.DoubleSide : THREE.FrontSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: additive ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: Object.assign({ uT: G.uT, tScene: { value: null }, tDepth: { value: null }, uRes: { value: new THREE.Vector2() }, uNF: { value: new THREE.Vector2() }, uCube: { value: null } }, uniforms),
    vertexShader: `precision highp float; uniform float uT; ${NOISE} ${vdecl}\n void main(){ ${vert} }`,
    fragmentShader: `precision highp float; layout(location=0) out vec4 O; uniform float uT; uniform sampler2D tScene; uniform sampler2D tDepth; uniform vec2 uRes; uniform vec2 uNF; uniform samplerCube uCube; ${NOISE}
      float eyeZ(float d){ float z=d*2.-1.; return 2.*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x)); }
      float soft(float w){ float s=eyeZ(texture(tDepth,gl_FragCoord.xy/uRes).r); float m=eyeZ(gl_FragCoord.z); return clamp((s-m)/w,0.,1.); }
      ${decl}\n void main(){ ${frag} }`,
  });
}
