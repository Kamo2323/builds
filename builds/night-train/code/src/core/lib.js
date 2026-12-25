// Shared materials and props.
import * as THREE from 'three';
import { pmat, tmat, G } from './mats.js';
import { Builder, V, mtx, box, rbox, cyl, sph, lathe, slathe, tube, para, TAU, mulberry } from './geo.js';

const WOODF = ax => `vec3 q=${ax === 'z' ? 'p.zxy' : ax === 'y' ? 'p.yxz' : 'p.xyz'}+vSeed*vec3(7.1,3.3,5.7);`;
export const wood = (ax = 'z', { dark = [.030, .011, .005], mid = [.115, .043, .016], light = [.27, .115, .045], cc = .9, rough = .42, scale = 1 } = {}) => pmat({
  name: 'wood' + ax, clearcoat: cc, ccRough: .09, rough, hf: 260,
  H: `${WOODF(ax)} q*=${scale.toFixed(2)}; return -.00022*smoothstep(.62,.9,vn(vec3(q.x*9.,q.yz*260.)));`,
  S: `vec3 p=P; ${WOODF(ax)} q*=${scale.toFixed(2)}; float w=fbm(vec3(q.x*.9,q.yz*3.5)); float r=length(vec2(q.y*1.7+.35,q.z*.8-.2)+w*.22); float g=sin(r*95.+w*16.+vn(vec3(q.x*2.,q.yz*30.))*2.5)*.5+.5;
    float fib=vn(vec3(q.x*7.,q.yz*240.)); float bl=fbm(vec3(q.x*1.5,q.yz*9.)+9.); vec3 c=mix(vec3(${dark}),vec3(${mid}),smoothstep(.1,.9,g*.75+bl*.35)); c=mix(c,vec3(${light}),smoothstep(.55,1.,bl)*.55*g); c*=.72+.5*fib; col=c*vTint*(.8+.4*h11(vSeed*91.)); rgh=.35+.25*fib;` });
export const brass = (o = {}) => pmat({ name: 'brass', color: o.color ?? 0xd9a24e, metal: 1, rough: o.rough ?? .22, env: 1.15, hf: 120,
  H: `return .00006*vn(p*vec3(900.,60.,900.))+.00025*fbm(p*22.);`,
  S: `float t=fbm(P*14.+vSeed*9.); float s=vn(P*vec3(50.,700.,50.)); rgh=${(o.rough ?? .22).toFixed(2)}+.22*smoothstep(.45,.8,t)+.06*s; col*=mix(vec3(1.),vec3(.52,.40,.26),smoothstep(.5,.85,t)*.7);` });
export const velvet = (c = 0x4d0612, sc = 0xff5a50) => pmat({ name: 'velvet' + c, color: c, rough: .95, sheen: 1, sheenColor: sc, sheenRough: .32, hf: 90,
  H: `return .00035*fbm(p*70.);`, S: `float n=fbm(P*5.+vSeed*7.); col*=.6+.75*n;` });
export const linen = () => pmat({ name: 'linen', color: 0xe9e2d2, rough: .85, transl: [.35, .3, .22], double: true, hf: 420, H: `return .00012*(sin(p.x*2600.)*sin(p.z*2600.)+sin(p.y*2600.))+.0012*fbm(p*6.);`, S: `col*=.93+.07*vn(P*300.);` });
export const china = () => pmat({ name: 'china', color: 0xf2eee6, rough: .16, clearcoat: 1, ccRough: .04, S: `float r=length(P.xz), a=atan(P.z,P.x); float rim=smoothstep(.0795,.0805,r); // midnight blue rim, gold lines and stars, a compass star in the well
    vec3 blue=mix(vec3(.010,.028,.12),vec3(.018,.06,.24),vn(vec3(P.xz*90.,1.))); float in1=smoothstep(.054,.0548,r)*smoothstep(.0795,.0787,r);
    float g=0.; for(int i=0;i<5;i++){ float R=i==0?.1215:i==1?.0835:i==2?.0768:i==3?.0562:.0465; g=max(g,smoothstep(.0011,.0005,abs(r-R)-(i==0?.0016:0.))); }
    float n1=20., q1=(fract(a/6.2832*n1)-.5)*6.2832/n1*.102; vec2 s1=vec2(q1,r-.102); float sa=atan(s1.y,s1.x), sr=length(s1); g=max(g,smoothstep(.0008,0.,sr-.0072*(.32+.68*pow(abs(cos(sa*2.)),6.)))*rim);
    float n2=14., q2=(fract(a/6.2832*n2+.25)-.5)*6.2832/n2*.066; vec2 s2=vec2(q2,r-.0665); g=max(g,smoothstep(.0007,0.,length(s2)-.0055*(.35+.65*pow(abs(cos(atan(s2.y,s2.x)*2.)),5.)))*in1);
    float c1=r-.040*(.22+.78*pow(abs(cos(a*2.)),7.)), c2=r-.026*(.25+.75*pow(abs(sin(a*2.)),7.)); g=max(g,smoothstep(.0008,0.,min(c1,c2)));
    col=mix(col,blue,max(rim,in1)); col=mix(col,vec3(1.,.66,.24),g); mtl=g; rgh=mix(rgh,.2,g);` });
export const silver = () => pmat({ name: 'silver', color: 0xe8e4dc, metal: 1, rough: .13, H: `return .00004*vn(p*600.);`, S: `rgh=.1+.15*fbm(P*30.);` });
export const glowMat = (col, k, extra = '') => pmat({ name: 'glow', color: 0x000000, rough: 1, env: 0, S: `emi=vec3(${new THREE.Color(col).toArray().map(x => x.toFixed(4))})*${k.toFixed(3)}*vTint; ${extra}` });

/** Refractive glass drawn over the lit scene. */
export const glass = ({ tint = [1, 1, 1], ior = 1.45, thick = .04, disp = .02, spec = 1, decl = '', S = '' } = {}) => tmat({
  vdecl: 'out vec3 vN; out vec3 vW; out vec3 vL;', vert: `vec4 p=vec4(position,1.); vec3 n=normal;\n#ifdef USE_INSTANCING\n p=instanceMatrix*p; n=mat3(instanceMatrix)*n;\n#endif\n vL=position; p=modelMatrix*p; vW=p.xyz; vN=normalize(mat3(modelMatrix)*n); gl_Position=projectionMatrix*viewMatrix*p;`,
  decl: `in vec3 vN; in vec3 vW; in vec3 vL; uniform mat4 projectionMatrix; ${decl}`,
  frag: `vec3 N=normalize(vN), D=normalize(vW-cameraPosition); if(dot(N,D)>0.) N=-N; vec3 tint=vec3(${tint}); float a=1.; ${S}
    float c=clamp(-dot(N,D),0.,1.); float F=.04+.96*pow(1.-c,5.); vec3 R=reflect(D,N); vec3 T=refract(D,N,1./${ior.toFixed(3)});
    vec2 u0=gl_FragCoord.xy/uRes; vec3 e=vW+T*${thick.toFixed(4)}; vec4 q=projectionMatrix*viewMatrix*vec4(e,1.); vec2 u1=q.xy/q.w*.5+.5; vec2 d=u1-u0; d*=1.6;
    vec3 bg=vec3(texture(tScene,clamp(u0+d*(1.-${disp.toFixed(3)}*4.),.001,.999)).r,texture(tScene,clamp(u0+d,.001,.999)).g,texture(tScene,clamp(u0+d*(1.+${disp.toFixed(3)}*4.),.001,.999)).b);
    vec3 rf=min(textureLod(uCube,vec3(-R.x,R.yz),0.).rgb,vec3(60.))*${spec.toFixed(2)}; vec3 pt=pow(tint,vec3(1./max(c,.25))); O=vec4(mix(bg*pt,rf,F)*a,a);` });

/** Camera-facing soft lights. items: {p:[x,y,z], c:hex, s:size, k:power, seed} */
export function glows(items, { frag = '', move = '', soft = .15, uniforms = {}, decl = '' } = {}) {
  const g = new THREE.PlaneGeometry(2, 2); const n = items.length; const A = new Float32Array(n * 4), C = new Float32Array(n * 4); const c = new THREE.Color();
  items.forEach((it, i) => { A.set([it.p.x ?? it.p[0], it.p.y ?? it.p[1], it.p.z ?? it.p[2], it.s], i * 4); c.set(it.c ?? 0xffffff); C.set([c.r * (it.k ?? 1), c.g * (it.k ?? 1), c.b * (it.k ?? 1), it.seed ?? Math.random()], i * 4); });
  const ig = new THREE.InstancedBufferGeometry(); ig.index = g.index; ig.attributes.position = g.attributes.position; ig.setAttribute('aP', new THREE.InstancedBufferAttribute(A, 4)); ig.setAttribute('aC', new THREE.InstancedBufferAttribute(C, 4)); ig.instanceCount = n;
  const m = tmat({ additive: true, uniforms, vdecl: 'in vec4 aP; in vec4 aC; out vec2 vU; out vec4 vC; ' + Object.entries(uniforms).map(([k, v]) => `uniform ${v.type} ${k};`).join(' '), vert: `vec3 c=aP.xyz; float s=aP.w; vC=aC; ${move} vec4 q=modelViewMatrix*vec4(c,1.); q.xy+=position.xy*s; vU=position.xy; gl_Position=projectionMatrix*q;`,
    decl: 'in vec2 vU; in vec4 vC; ' + decl, frag: `float r=length(vU); if(r>1.) discard; float core=exp(-r*r*90.)*6.; float halo=pow(max(0.,1.-r),3.)*.22; vec3 col=vC.rgb*(core+halo); ${frag} O=vec4(col*soft(${soft.toFixed(3)}),0.);` });
  const me = new THREE.Mesh(ig, m); me.frustumCulled = false; me.layers.set(1); return me;
}
/** The ember: a white-hot dot, a warm halo and its own shadow-casting light. */
export class Ember {
  constructor(scene, color = 0xff7a22, k = 1) { this.k = k; this.pos = V(); this.g = glows([{ p: [0, 0, 0], c: color, s: .55, k: 5 * k }], { frag: `col*=vec3(1.); col+=vec3(1.,.8,.5)*exp(-r*r*900.)*60.;`, soft: .3 }); scene.add(this.g); this.trail = glows([...Array(60)].map((_, i) => ({ p: [0, 0, 0], c: color, s: .05, k: .8, seed: i / 60 })), { uniforms: { uV: { value: V(0, .02, .9), type: 'vec3' } }, move: `float a=vC.w; c+=uV*pow(a,1.5)*1.6+vec3(sin(a*19.+uT*3.)*.09,cos(a*23.+uT*2.)*.07,sin(a*31.)*.05)*a*1.6; s*=(1.-a*.7)*(.3+h11(a*77.)); vC.rgb*=(1.-a)*(1.-a);` }); scene.add(this.trail); this.vel = this.trail.material.uniforms.uV.value; }
  set(p) { this.pos.copy(p); this.g.position.copy(p); this.trail.position.copy(p); }
}
