// Wine and champagne leaving their bottles as two long ribbons that wind down the aisle. The surface is swept in the vertex shader:
// thickness runs from threads to fat bulges, sheets carry a heavier rim, and the ends pinch off into beads.
import * as THREE from 'three';
import { tmat, G } from '../core/mats.js';
import { V, mulberry, ss, lerp, clamp } from '../core/geo.js';
import { LAMPK } from './dining-time.js';
export const MOUTH = { wine: V(-.80, 1.40, -15.05), fizz: V(.80, 1.52, -15.35) };
const f = x => x.toFixed(4), v3 = v => `vec3(${f(v.x)},${f(v.y)},${f(v.z)})`;
/** How much of each ribbon exists: head and tail along it, 0 to 1. */
export const flow = t => ({ h0: clamp((t - 8.55) / 1.75) * 1.02, h1: clamp((t - 8.75) / 1.75) * 1.02, t0: ss(10.2, 11.55, t) * 1.04, t1: ss(10.0, 11.45, t) * 1.04 });
const LEN = 16.2; // metres along one ribbon, used to keep beads round
const PATH = `
  uniform vec4 uF; // head and tail of wine, head and tail of champagne
  vec2 ends(float id){ return id<.5?uF.xy:uF.zw; }
  vec3 axisP(float z){ return vec3(.09*sin(z*1.9+uT*.6),1.60+.08*sin(z*2.3+1.+uT*.4),z); }
  vec3 C(float s,float id){ float q=id<.5?0.:1.; float zs=id<.5?${f(MOUTH.wine.z)}:${f(MOUTH.fizz.z)}; float z=mix(zs,-19.75,s);
    float a=(id<.5?3.14159:0.)-3.1*6.28318*s-(uT-9.)*1.15*smoothstep(0.,.3,s)+.30*sin(s*13.+uT*.9+id*2.);
    float rho=.80+.13*sin(s*17.+uT*1.2+id*3.)+.055*sin(s*43.-uT*1.9+id); vec3 c=axisP(z);
    float en=smoothstep(.80,1.,s); if(id>.5){ c.y=mix(c.y,3.28,en); rho*=mix(1.,.16,en); z+=-.55*en; } else { c=mix(c,vec3(-.70,1.02,-20.45),en); rho*=1.-en; }
    vec3 p=vec3(c.x+cos(a)*rho,c.y+sin(a)*rho*.86,z+.09*sin(a*1.5+uT)*(1.-en)); if(id<.5) p.z=mix(p.z,-20.45,en*en);
    vec3 m=id<.5?${v3(MOUTH.wine)}:${v3(MOUTH.fizz)}; return mix(m,p,smoothstep(0.,.035,s)); }
  float flatK(float s,float id){ float m=s*${f(LEN)}-uT*.8; return 1.+2.5*smoothstep(.40,.72,vn(vec3(m*.60+11.,id*3.,5.)))*(id<.5?smoothstep(.012,.045,s):1.); }
  // radius of the round-section equivalent, and how flat the ribbon is
  float rad(float s,float id){ vec2 e=ends(id); float dh=(e.x-s)*${f(LEN)}, dt=(s-e.y)*${f(LEN)}; if(dh<=0.||dt<=0.) return 0.; float m=s*${f(LEN)}-uT*1.25;
    float n=vn(vec3(m*.62,id*7.,1.)), n2=vn(vec3(m*2.1,id*9.,4.)); float b=.034*(.30+2.3*n*n+.45*n2*n2);
    if(id<.5) b=mix(.0105,b,smoothstep(.002,.042,s)); // leaves the bottle no wider than its neck
    float br=max(exp(-dh*.95),e.y>0.?exp(-dt*.95):0.)*1.15+.75*smoothstep(.66,.80,vn(vec3(m*.33+3.,id*5.,2.))); br*=1.-.85*smoothstep(1.15,1.9,flatK(s,id)); float w=cos(m*24.+6.*vn(vec3(m*1.7,id,7.)));
    float g=1.-br*(.55+.55*w); return b*sqrt(max(g,0.))*sqrt(clamp(dh/.10,0.,1.))*(e.y>0.?sqrt(clamp(dt/.10,0.,1.)):1.); }`;
const SHADE = `
  uniform vec3 uE; uniform float uEK;
  // every lamp stands in a long row with one per bay, so the one a ray passes closest to can be found directly
  vec3 row(vec3 P,vec3 R,vec2 at,float z0,float r,vec3 col,float pitch){ vec2 q=at-P.xy; float t=max(0.,dot(q,R.xy)/max(dot(R.xy,R.xy),1e-4)); t=min(t,12.); float n=clamp(floor((z0-(P.z+R.z*t))/pitch+.5),0.,floor(19.3/pitch)); vec3 L=vec3(at,z0-n*pitch); vec3 l=L-P; t=max(0.,dot(l,R)); vec3 e=l-R*t; return col*exp(-dot(e,e)/(r*r+t*t*.0002))*step(.001,t)*lampK(L.z); }
  vec3 lampsIn(vec3 P,vec3 R){ vec3 c=row(P,R,vec2(1.02,1.02),-1.4,.065,vec3(7.,3.9,1.5),2.4)+row(P,R,vec2(-1.02,1.02),-1.4,.065,vec3(7.,3.9,1.5),2.4)+row(P,R,vec2(1.52,1.90),-2.6,.05,vec3(4.,1.8,.6),2.4)+row(P,R,vec2(-1.52,1.90),-2.6,.05,vec3(4.,1.8,.6),2.4)+row(P,R,vec2(0.,3.06),-1.4,.16,vec3(5.,3.1,1.4),4.8);
    vec3 l=uE-P; float t=max(0.,dot(l,R)); vec3 e=l-R*t; return c+vec3(60.,33.,13.)*uEK*step(.001,t)*exp(-dot(e,e)/(.0012+t*t*.0002)); }
  // light arriving at P from the lamps nearby, stronger when they shine through the liquid toward the eye
  vec3 lampLight(vec3 P,vec3 D){ float z=mod(-1.4-P.z+1.2,2.4)-1.2, w=mod(-2.6-P.z+1.2,2.4)-1.2; vec3 a=vec3(1.02-P.x,1.04-P.y,z), b=vec3(-1.02-P.x,1.04-P.y,z), c=vec3(1.52-P.x,1.9-P.y,w), d=vec3(-1.52-P.x,1.9-P.y,w); vec4 q=vec4(dot(a,a),dot(b,b),dot(c,c),dot(d,d)); vec4 g=.6+.4*vec4(dot(a,D),dot(b,D),dot(c,D),dot(d,D))/sqrt(q); g/=q+.12; return (vec3(1.,.54,.21)*(g.x+g.y)+vec3(.8,.38,.14)*(g.z+g.w)+vec3(.5,.26,.1))*lampK(P.z); }
  vec3 cubeAt(vec3 R,float l){ return min(textureLod(uCube,vec3(-R.x,R.yz),l).rgb,vec3(30.)); }
  vec3 behind(vec3 P,vec3 T,float dist,vec2 uv0){ vec4 q=projectionMatrix*viewMatrix*vec4(P+T*dist,1.); vec2 u=q.xy/max(q.w,.02)*.5+.5; vec2 e=min(u,1.-u); float k=smoothstep(0.,.06,min(e.x,e.y))*step(.05,q.w); return mix(cubeAt(T,1.),texture(tScene,clamp(u,.002,.998)).rgb,k); }
  vec4 liquid(vec3 P,vec3 N,float th,float id,vec3 bub){ vec3 D=normalize(P-cameraPosition); N=normalize(N+bub); if(dot(N,D)>0.) N=normalize(N-D*dot(N,D)*1.02); float c=clamp(-dot(N,D),0.,1.); float F=.022+.978*pow(1.-c,5.);
    vec3 T1=refract(D,N,1./1.345); float chord=2.*th*max(.15,-dot(T1,N)); vec3 N2=normalize(N*th+T1*chord); vec3 T2=refract(T1,-N2,1.345); if(dot(T2,T2)<.1) T2=reflect(T1,-N2); vec3 P2=P+T1*chord;
    vec3 sg=id<.5?vec3(2.4,44.,30.):vec3(.3,5.5,34.); vec3 ab=exp(-sg*(chord+(id<.5?.014:.026)));
    vec3 bg=behind(P2,T2,1.5,gl_FragCoord.xy/uRes); bg+=lampsIn(P2,T2)*.55;
    vec3 el=uE-P; float ed=dot(el,el); vec3 em=vec3(1.,.50,.20)*uEK*(.55+.45*dot(normalize(el),-D))*.9/(ed+.10); vec3 amb=cubeAt(-N,5.)*.5+cubeAt(N,5.)*.3+em+lampLight(P,D)*.34+vec3(.20,.17,.15)*(id<.5?1.:8.5); vec3 body=id<.5?vec3(.95,.010,.035):vec3(1.,.60,.140); float dens=1.-exp(-(chord+(id<.5?0.:.016))*(id<.5?34.:30.));
    vec3 R=reflect(D,N); vec3 rf=cubeAt(R,0.)+lampsIn(P,R)*2.2; vec3 R2=reflect(T1,-N2); vec3 in2=cubeAt(-R2,1.)*.05*ab;
    vec3 col=bg*ab*1.12+body*amb*dens*(id<.5?.85:1.05)+in2; return vec4(mix(col,rf,F),1.); }`;
export function liquid(scene) {
  const U = { uF: { value: new THREE.Vector4(), type: 'vec4' }, uE: { value: V() }, uEK: { value: 1 } };
  const grid = (ns, nv, id, arr) => { const o = arr.p.length / 3; for (let i = 0; i <= ns; i++) for (let j = 0; j <= nv; j++) arr.p.push(i / ns, j / nv, id); for (let i = 0; i < ns; i++) for (let j = 0; j < nv; j++) { const a = o + i * (nv + 1) + j, b = a + 1, c = a + nv + 1, d = c + 1; arr.i.push(a, b, c, b, d, c); } };
  const A = { p: [], i: [] }; grid(3000, 40, 0, A); grid(3000, 40, 1, A); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(A.p, 3)); g.setIndex(A.i);
  const rib = tmat({ uniforms: U, vdecl: `uniform vec3 uE; out vec3 vN; out vec3 vW; out vec4 vD; ${PATH}
      vec3 Tn,Nn,Bn; float Wd,Hd;
      vec3 Pt(float s,float v,float id){ const float e=.0009; vec3 c=C(s,id); vec3 T=normalize(C(s+e,id)-C(s-e,id)); vec3 o=c-axisP(c.z); o.z=0.; vec3 n=normalize(o-T*dot(o,T)+vec3(0.,1e-5,0.)); vec3 b=cross(T,n); float tw=.9*sin(s*17.+uT*.55+id*4.); vec3 n1=n*cos(tw)+b*sin(tw); b=cross(T,n1);
        float r=rad(s,id), fl=flatK(s,id); float ph=v*6.2831853, ca=cos(ph), sa=sin(ph); float W=r*fl, H=r/pow(fl,.55); H*=mix(1.,.34+.80*ca*ca,smoothstep(1.3,2.4,fl)); float m=s*${f(LEN)}; float rp=1.+(.15*(vn(vec3(m*6.-uT*2.2,ca*1.4+id*5.,sa*1.4))-.5)+.26*(vn(vec3(m*2.3-uT*1.1,ca*.9+id*8.,sa*.9+3.))-.5))/sqrt(fl)+.025*sin(m*31.-uT*7.+ca*2.)*vn(vec3(m*1.3,id,9.));
        Tn=T; Nn=n1; Bn=b; Wd=W; Hd=H; return c+(b*ca*W+n1*sa*H)*rp; }`,
    vert: `float s=position.x, v=position.y, id=position.z; vec3 a=Pt(s+.00022,v,id), b=Pt(s-.00022,v,id), c=Pt(s,v+.012,id), d=Pt(s,v-.012,id); vec3 p=Pt(s,v,id); vec3 cr=cross(a-b,c-d); float cl=length(cr); float ph=v*6.2831853; vec3 rn=normalize(Bn*cos(ph)*Hd+Nn*sin(ph)*Wd+vec3(0.,1e-6,0.)); vN=cl>1e-11?cr/cl:rn; if(dot(vN,rn)<0.) vN=-vN; vW=p; vec2 nn=vec2(dot(vN,Bn)/max(Wd,1e-4),dot(vN,Nn)/max(Hd,1e-4)); vD=vec4(1./max(length(nn),1e-3),id,s*${f(LEN)}-uT*1.25,v); vD.x=min(vD.x,max(Wd,Hd)); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); if(Wd<1e-5) gl_Position=vec4(2.,2.,2.,1.);`,
    decl: `uniform mat4 projectionMatrix; in vec3 vN; in vec3 vW; in vec4 vD; ${LAMPK} ${SHADE}`,
    frag: `vec3 bub=vec3(0.); float gl=0.; if(vD.y>.5){ for(int k=0;k<2;k++){ float sc=k==0?70.:120.; vec2 q=vec2(vD.z*sc-uT*float(k)*6.,vD.w*sc*.12+float(k)*3.); vec2 i=floor(q), fr=fract(q)-.5; float h=h12(i+float(k)*9.); if(h>.62){ vec2 o=fr-(h22(i)-.5)*.5; float r=length(o), R=.10+.20*h12(i+2.); float x=smoothstep(R,R*.75,r); bub+=vec3(o*x*2.2,0.); gl+=smoothstep(R,R*.9,r)*smoothstep(R*.62,R*.86,r)*.9+smoothstep(R*.3,0.,length(o-vec2(-.05,.06)))*2.; } } }
      vec4 c=liquid(vW,normalize(vN),vD.x,vD.y,bub); c.rgb+=vec3(1.,.80,.42)*gl*.16*(cubeAt(vN,4.).r+uEK*.5/(dot(uE-vW,uE-vW)+.15)); O=vec4(c.rgb,1.);` });
  rib.depthWrite = true; const me = new THREE.Mesh(g, rib); me.frustumCulled = false; me.layers.set(1); me.renderOrder = -5; scene.add(me);
  // free drops riding beside the ribbons
  const rnd = mulberry(41), n = 420, ig = new THREE.InstancedBufferGeometry(), sg = new THREE.IcosahedronGeometry(1, 3); ig.setAttribute('position', sg.attributes.position); const D = new Float32Array(n * 4), E = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { D.set([rnd(), (i % 2), .0035 + .017 * rnd() ** 3.2, rnd()], i * 4); E.set([rnd(), rnd()], i * 2); } ig.setAttribute('aD', new THREE.InstancedBufferAttribute(D, 4)); ig.setAttribute('aE', new THREE.InstancedBufferAttribute(E, 2)); ig.instanceCount = n;
  const drop = tmat({ uniforms: U, vdecl: `in vec4 aD; in vec2 aE; uniform vec3 uE; out vec3 vN; out vec3 vW; out vec4 vD; ${PATH}`,
    vert: `float id=aD.y; float s=fract(aD.x+uT*.018)*.97; vec2 en=ends(id); float age=(en.x-s)*8., out_=(s-en.y)*14.; float k=smoothstep(0.,.35,age)*(en.y>0.?smoothstep(0.,.6,out_):1.); vec3 c=C(s,id), T=normalize(C(s+.002,id)-C(s-.002,id)); vec3 o=normalize(vec3((c-axisP(c.z)).xy,0.)); vec3 b=cross(T,o); float a=aE.x*6.283; float ds=(.045+.17*aE.y*aE.y)*(.5+.5*smoothstep(0.,2.,age)); c+=(o*cos(a)*.8+b*sin(a))*ds+vec3(0.,-.03*aE.y,0.)*sin(uT*1.1+aE.x*30.);
      float r=aD.z*k; float w=.24*sin(uT*(9.+7.*aD.w)+aD.w*40.)*smoothstep(.004,.014,aD.z); vec3 ax=normalize(T+.6*o*sin(aD.w*50.)); vec3 n0=position; float d=dot(n0,ax); vec3 q=n0+ax*d*w-(n0-ax*d)*w*.5; vN=normalize(n0-ax*d*w*1.6); vW=c+q*r; vD=vec4(r,id,0.,0.); gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.); if(r<1e-5) gl_Position=vec4(2.,2.,2.,1.);`,
    decl: `uniform mat4 projectionMatrix; in vec3 vN; in vec3 vW; in vec4 vD; ${LAMPK} ${SHADE}`, frag: `O=liquid(vW,normalize(vN),vD.x,vD.y,vec3(0.));` });
  drop.depthWrite = true; const dm = new THREE.Mesh(ig, drop); dm.frustumCulled = false; dm.layers.set(1); dm.renderOrder = -5; scene.add(dm);
  return { update(t, e, k) { const q = flow(t); U.uF.value.set(q.h0, q.t0, q.h1, q.t1); U.uE.value.copy(e); U.uEK.value = k; me.visible = dm.visible = t > 8.5 && t < 12.1; } };
}
