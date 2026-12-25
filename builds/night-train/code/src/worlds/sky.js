// Night sky, moon, aurora and falling snow, shared by every exterior shot.
import * as THREE from 'three';
import { NOISE } from '../core/glsl.js';
import { G } from '../core/mats.js';
import { tmat } from '../core/mats.js';
import { V } from '../core/geo.js';

export const skyU = () => ({
  uMoon: { value: V(.35, .3, -.9).normalize(), type: 'vec3' }, uMoonR: { value: .075, type: 'float' }, uAur: { value: 1, type: 'float' }, uAS: { value: new THREE.Vector4(.5, 0, 0, 0), type: 'vec4' }, // scale, offset x, offset z, rotation
  uJ: { value: 0, type: 'float' }, uSkyK: { value: 1, type: 'float' }, uHaze: { value: new THREE.Vector3(.035, .06, .12), type: 'vec3' }, uAF: { value: 0, type: 'float' },
});
export const SKY = /* glsl */`
vec3 aurora(vec3 d, float j){ if(d.y<.0) return vec3(0); vec3 c=vec3(0); const int N=20; float cr=cos(uAS.w), sr=sin(uAS.w); vec2 dd=mat2(cr,-sr,sr,cr)*d.xz;
  for(int i=0;i<N;i++){ float h=(float(i)+j)/float(N); float H=1.+1.15*h; vec2 p=dd/(d.y+.10)*H; vec2 q=p*uAS.x+uAS.yz; vec2 w=vec2(vn2(q*.7+uT*.05),vn2(q*.7+9.3-uT*.04))-.5; q+=w*1.1; q.x+=.16*sin(q.y*5.+uT*.2)+.07*sin(q.y*12.7);
    float a=fract(q.x*.55)-.5, id=floor(q.x*.55); float s1=.35+.9*vn2(vec2(q.y*.8+id*7.,id*3.1)); float b=exp(-abs(a)*30.)*s1+exp(-abs(a)*6.5)*.16*s1; 
    float ray=.18+1.75*pow(vn2(vec2(q.y*30.+w.x*8.,id*5.+uT*.5)),1.7)+.55*pow(vn2(vec2(q.y*85.,id+uT*.9)),2.);
    float v=smoothstep(0.,.05,h)*exp(-h*3.0)*2.3; vec3 col=mix(vec3(.08,1.,.40),vec3(.10,.60,.95),smoothstep(.12,.45,h)); col=mix(col,vec3(.78,.13,.80),smoothstep(.28,.75,h)); col=mix(vec3(.85,.98,.30),col,smoothstep(.0,.08,h));
    c+=col*b*ray*v; }
  return c/float(N)*smoothstep(.0,.16,d.y)*uAur; }
vec3 starsky(vec3 d){ vec3 g=d*140.; vec3 i=floor(g), f=fract(g)-.5; float h=h13(i); vec3 o=(h33(i)-.5)*.6; float r=length(f-o); float b=step(.972,h)*exp(-r*r*70.)*pow((h-.972)/.028,3.); vec3 tc=mix(vec3(1.,.8,.6),vec3(.65,.8,1.),h33(i+3.).x);
  vec3 g2=d*330.; vec3 i2=floor(g2), f2=fract(g2)-.5; float h2=h13(i2+7.); float b2=step(.975,h2)*exp(-dot(f2,f2)*30.)*.16*h13(i2+2.); return tc*(b*3.2)+vec3(.7,.8,1.)*b2; }
vec3 sky(vec3 d,float j){ float y=max(d.y,0.); vec3 c=mix(vec3(.016,.030,.075),vec3(.0022,.0045,.018),pow(smoothstep(0.,.75,y),.6)); c+=uHaze*exp(-y*9.)*.9; 
  float mw=fbm(vec3(d*3.+4.)); float mb=exp(-pow(dot(d,normalize(vec3(.6,.35,.7)))*3.2,2.)); c+=vec3(.05,.055,.09)*mb*pow(mw,2.)*.5;
  vec3 st=starsky(d)*smoothstep(.02,.3,y); c+=st*(.5+mb);
  c+=aurora(d,j)*1.0;
  float m=acos(clamp(dot(d,uMoon),-1.,1.)); vec3 mx=normalize(cross(vec3(0,1,0),uMoon)), my=cross(uMoon,mx); vec2 mu=vec2(dot(d,mx),dot(d,my))/sin(uMoonR);
  float disc=smoothstep(uMoonR,uMoonR*.985,m); if(disc>0.){ float z=sqrt(max(0.,1.-dot(mu,mu))); vec3 s=vec3(mu,z); float ma=fbm(s*1.7+vec3(3.1,1.7,0.)); float cr1=fbm(s*7.+4.); vec3 vv=vor(s*4.3+2.); float rim=smoothstep(.09,.0,abs(vv.x-.30))*.22; vec3 v2=vor(s*10.); float rim2=smoothstep(.12,.0,abs(v2.x-.28))*.12; float al=mix(1.,.44,smoothstep(.42,.62,ma))*(.80+.35*cr1)+rim+rim2; c=mix(c,vec3(1.,.96,.88)*al*(.55+.45*sqrt(z))*1.5,disc); }
  c+=vec3(.55,.68,.95)*(exp(-m*16.)*.20+exp(-m*5.)*.075); 
  float cl=fbm(vec3(d.xz/(y+.22)*1.4,uT*.01)); c=mix(c,(vec3(.02,.035,.075)+vec3(.35,.42,.55)*exp(-m*6.)*.8),smoothstep(.60,.86,cl)*.55*smoothstep(.65,.05,y)); return c*uSkyK; }
`;
/** The same sky with a moon that holds up in a long lens: shaded bowls instead of rings, dark seas, bright rays round two young craters. */
export const SKY_CLOSE = `
float bowls(vec2 p,float keep){ vec2 i=floor(p), f=fract(p); float o=0.; for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++){ vec2 g=vec2(x,y), k=i+g; if(h12(k+9.)>keep) continue; vec2 h=h22(k+2.); float e=h12(k+5.), r=.09+.34*e*e*e; vec2 q=(f-g-.2-.6*h)/r; float d=length(q); if(d>1.7) continue; float sl=dot(q,vec2(.62,.78)); o+=sl*smoothstep(1.02,.55,d)*.55-sl/max(d,.2)*exp(-pow((d-1.08)*5.,2.))*.38+.10*exp(-pow((d-1.05)*3.,2.)); } return o; }
float rays(vec2 m,vec2 c,float n){ vec2 q=m-c; float d=length(q), a=atan(q.y,q.x); return exp(-d*3.4)*(.35+.9*pow(vn2(vec2(a*n,d*1.5+3.)),2.))+exp(-d*d*900.)*.5; }
` + SKY.replace(SKY.slice(SKY.indexOf('float ma=fbm(s*1.7'), SKY.indexOf('c=mix(c,vec3(1.,.96,.88)*al')), `vec2 sp=mu/(.62+.38*z); float ma=fbm6(s*1.55+vec3(3.1,1.7,0.)+.35*fbm(s*3.+8.)); float sea=smoothstep(.40,.58,ma); float gr=fbm6(s*8.+4.), fine=fbm6(s*26.); float al=mix(1.,.50,sea)*(.70+.36*gr+.26*fine); al+=(bowls(sp*4.2+3.,.75)*.11+bowls(sp*8.5+17.,.8)*.10+bowls(sp*18.+31.,.85)*.08)*(1.-.45*sea); al+=rays(sp,vec2(.18,-.62),5.)*.42+rays(sp,vec2(-.42,.10),4.)*.24; al=max(al,.12)*.84; `);
const decl = U => Object.entries(U).map(([k, v]) => `uniform ${v.type} ${k};`).join(' ');
export function skyDome(U, R = 3000, src = SKY) {
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false, uniforms: { ...U, uT: G.uT },
    vertexShader: `out vec3 vD; void main(){ vD=(modelMatrix*vec4(position,0.)).xyz; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(vD,1.); gl_Position=p.xyww; gl_Position.z*=.99999; }`,
    fragmentShader: `precision highp float; in vec3 vD; layout(location=0) out vec4 O; layout(location=1) out vec4 o1; layout(location=2) out vec4 o2; layout(location=3) out vec4 oN; layout(location=4) out vec4 o4; uniform float uT; ${decl(U)} ${NOISE} ${src} void main(){ float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+uJ); O=vec4(sky(normalize(vD),j),1.); oN=vec4(0.); o1=o2=o4=vec4(0.); }` });
  const me = new THREE.Mesh(new THREE.SphereGeometry(R, 32, 24), m); me.frustumCulled = false; me.renderOrder = -10; me.castShadow = false; return me;
}
/** Falling snow in a box that wraps round the camera. uOff and uOV: position and velocity of the air mass, uCV: camera velocity, uDt: streak time. lamp: headlamp position and direction so flakes flare inside the beam. */
export function snowfall(n, box, { size = .008, wind = V(-2, -1.6, 1), k = 1, lampK = 60, lit = '' , uniforms = {} } = {}) {
  const g = new THREE.PlaneGeometry(2, 2), ig = new THREE.InstancedBufferGeometry(); ig.index = g.index; ig.attributes.position = g.attributes.position; const A = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) A[i] = Math.random(); ig.setAttribute('aP', new THREE.InstancedBufferAttribute(A, 4)); ig.instanceCount = n;
  const U = { uBox: { value: box, type: 'vec3' }, uW: { value: wind, type: 'vec3' }, uCV: { value: V(), type: 'vec3' }, uOff: { value: V(), type: 'vec3' }, uOV: { value: V(), type: 'vec3' }, uDt: { value: 1 / 60 / 32, type: 'float' }, uLP: { value: V(0, 4, 0), type: 'vec3' }, uLD: { value: V(0, 0, 1), type: 'vec3' }, uLK: { value: lampK, type: 'float' }, uSz: { value: size, type: 'float' }, uK: { value: k, type: 'float' }, uLens: { value: new THREE.Vector2(5, 0), type: 'vec2' }, ...uniforms };
  const m = tmat({ additive: true, uniforms: U, vdecl: 'in vec4 aP; out vec2 vU; out vec3 vC; ' + decl(U), decl: 'in vec2 vU; in vec3 vC;',
    vert: `vec3 cp=(inverse(viewMatrix)*vec4(0,0,0,1)).xyz; vec3 b=aP.xyz*uBox+uW*(uT+aP.w*50.)*(.7+.6*aP.w)+vec3(sin(uT*1.7+aP.w*60.),cos(uT*1.3+aP.w*40.)*.4,sin(uT*1.1+aP.w*90.))*.35+uOff; vec3 c=mod(b-cp,uBox)-uBox*.5+cp;
      vec3 rv=(uW*(.7+.6*aP.w)+uOV-uCV)*uDt; vec4 q=viewMatrix*vec4(c,1.); vec3 vv=mat3(viewMatrix)*rv; float dist=-q.z; float s0=uSz*(.45+1.1*aP.w*aP.w); float s=max(s0,dist*.00042); s+=uLens.y*abs(dist/uLens.x-1.)*.42; vec2 dir=vv.xy-q.xy/min(q.z,-.05)*vv.z; float len=length(dir); vec2 ax=len>1e-6?dir/len:vec2(1.,0.); vec2 ay=vec2(-ax.y,ax.x);
      q.xy+=ax*position.x*(s+len*.5)+ay*position.y*s; vU=position.xy; vec3 L=c-uLP; float ld=length(L); float cs=dot(L/ld,uLD); float bm=smoothstep(.90,.992,cs)*uLK/(1.+ld*ld*.045); vec3 amb=vec3(.42,.58,.85)*uK; vC=amb+vec3(1.,.80,.52)*bm; ${lit}
      vC*=smoothstep(.12,.7,dist)*smoothstep(uBox.z*.5,uBox.z*.3,dist)*(s0*s0)/((s+len*.5)*s); gl_Position=projectionMatrix*q;`,
    frag: `float r=dot(vU,vU); if(r>1.) discard; O=vec4(vC*(1.-r)*(1.-r)*soft(.05),0.);` });
  const me = new THREE.Mesh(ig, m); me.frustumCulled = false; me.layers.set(1); return me;
}
