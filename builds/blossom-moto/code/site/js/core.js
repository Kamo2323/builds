// THE PICTURE. Deferred renderer on three.js / WebGL2.
// Every material only says what a surface IS (colour, roughness, normal, ...) and writes it into a G-buffer. One full screen pass lights all of it.
// Two ways to run: live (one picture per frame, smoothed over time) and film (many small steps of the game are summed up into one picture: true motion blur, soft shadows, clean edges).
// Tables of the air, noise, normal helpers, the frame of the materials and parts of the filters are adapted from "Down the Wall" (MIT), see CREDITS.md and licenses/.
import * as T from 'three'
import {SUNV} from './track.js'
import {NAT,REAL} from './look.js'
export const V3 = (x=0,y=0,z=0) => new T.Vector3(x,y,z), M4 = () => new T.Matrix4, val = v => ({value:v})
export const SUN = V3(...SUNV).normalize()
// shared by every shader
export const U = {uVeil:{value:0}, uFar:{value:0},
  uT:val(0), uStepT:val(.0003), uF:val(0), uSub:val(0), uCam:val(V3()), uSun:val(SUN), uSunJ:val(SUN.clone()), uE:val(6.5),   // time s, seconds since the picture (step) before: a shader that moves things itself sets wp to the place at uT-uStepT, frame number, number of the film step, camera, sun direction, sun direction of this step, strength of the sun
  uVP:val(M4()), uIVP:val(M4()), uPVP:val(M4()), uJit:val(new T.Vector2), uRes:val(new T.Vector2(1, 1)), uPx:val(.001),   // camera matrices, sub-pixel shift, size of the picture, size of a pixel in metres at 1 m
  uWind:val(new T.Vector4(.8, .2, 1, 0)),                                                     // direction x z, strength, gust phase
  uBike:val(new T.Vector4(0, 0, 0, 0)),                                                       // place of the bike and its speed, for things that react to it
  tTr:val(null), tMs:val(null), tEnv:val(null), tIrr:val(null), tN3:val(null), tBlue:val(null),
  uFd:val(new T.Vector4(0, .5, .86, 1)), uFc:val(V3(.80, .73, .77)), uFw:val(.26), uHk:{value:Object.assign(new T.Vector4(-.8, .4, .3, 1), {k0:1.55})}, uHb:val(V3(0, .3, 1)),   // rider and bike: warm light from the side of the sun (direction, strength), direction of their cool light
    // THE BIG SOFT LIGHT: the evening sky behind the camera. Direction (follows sun and camera) and strength, colour
  uFi:val(V3(.85, 1.28, 1.72)),   // light of the sky on solid things (times irr): cool, and little of it
  uSM:val([M4(), M4(), M4()]), uSM3:val(M4()), tS0:val(null), tS1:val(null), tS2:val(null), tS3:val(null), uST:val(V3(.01, .03, .15)), uFm:val(0)   // sun shadow maps 7, 30, 170 and 700 m; size of their points; 1 = film
}
export const NOISE = `
#define sat(x) clamp(x,0.,1.)
#define PI 3.14159265
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb2(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n2(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
float fb3(vec3 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n3(p);p=p*2.03+7.1;a*=.5;}return s;}
`
const OZ = +(new URLSearchParams(globalThis.location?.search || '').get('oz') || 1.9)   // ozone: more of it takes green out of the low sun, light turns from yellow to rose
export const COMMON = `precision highp float;precision highp int;precision highp sampler2DShadow;precision highp sampler3D;
uniform float uT,uStepT,uF,uSub,uE,uPx,uFm;uniform vec3 uCam,uSun,uSunJ,uST,uFi;uniform mat4 uVP,uIVP,uPVP,uSM[3],uSM3;uniform vec2 uJit,uRes;uniform vec4 uWind,uBike,uFd;uniform vec3 uFc;uniform float uFw;
uniform sampler2D tTr,tMs,tEnv,tIrr,tBlue;uniform sampler3D tN3;uniform sampler2DShadow tS0,tS1,tS2,tS3;
`+NOISE+`
// even noise that changes with frame and film step: use it for dithering and for the start of every ray
float ign(vec2 p){return fract(texelFetch(tBlue,ivec2(floor(p))&63,0).r+.61803399*mod(uF,1021.));}
float ign2(vec2 p,float k){return fract(ign(p)+.61803399*k);}
vec4 ig4(vec2 p){return fract(texelFetch(tBlue,ivec2(floor(p))&63,0)+mod(uF,1021.)*vec4(.8566749,.7338919,.6287067,.5385973));}   // four numbers that do not depend on each other
vec2 octE(vec3 n){n/=abs(n.x)+abs(n.y)+abs(n.z);vec2 o=n.y>=0.?n.xz:(1.-abs(n.zx))*vec2(n.x>=0.?1.:-1.,n.z>=0.?1.:-1.);return o*.5+.5;}
vec3 octD(vec2 e){e=e*2.-1.;vec3 n=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y);float t=max(-n.y,0.);n.x+=n.x>=0.?-t:t;n.z+=n.z>=0.?-t:t;return normalize(n);}
// ---- the air. km
const float RG=6371.,RT=6471.;
const vec3 bR=vec3(5.802,13.558,33.1)*1e-3,bO=vec3(.650,1.881,.085)*1e-3*${OZ.toFixed(2)};const float bMs=2.2e-3,bMe=2.5e-3;
vec3 dens(float h){return vec3(exp(-h/8.),exp(-h/1.2),max(0.,1.-abs(h-25.)/15.));}
vec3 ext(vec3 d){return bR*d.x+vec3(bMe)*d.y+bO*d.z;}
vec2 trUV(float h,float mu){float r=RG+max(h,.0),H=sqrt(RT*RT-RG*RG),rho=sqrt(max(0.,r*r-RG*RG)),D=max(0.,-r*mu+sqrt(max(0.,r*r*(mu*mu-1.)+RT*RT))),a=RT-r,b=rho+H;return vec2((D-a)/(b-a),rho/H);}
vec3 trans(float h,float mu){if(h>99.9)return vec3(1.);float r=RG+h,mh=-sqrt(max(0.,1.-(RG/r)*(RG/r)));return textureLod(tTr,trUV(h,mu),0.).rgb*smoothstep(mh-.006,mh+.004,mu);}
const float SEA=1.6;   // the game's y = 0 lies this many km above sea level
vec3 sunAt(float y){return trans(max(y*.001+SEA,0.),uSun.y)*uE;}                 // sunlight at world height y
vec3 msAt(float h,float mu){return textureLod(tMs,vec2(mu*.5+.5,sat(h/100.)),0.).rgb;}
float phR(float m){return .0596831*(1.+m*m);}
float phM(float m){const float g=.76;float k=1.5*.0795775*(1.-g*g)/(2.+g*g);return k*(1.+m*m)/pow(1.+g*g-2.*g*m,1.5);}
float hg(float m,float g){return .0795775*(1.-g*g)/pow(1.+g*g-2.*g*m,1.5);}
vec3 hits(float h,vec3 d){float b=(RG+h)*d.y,c=h*(2.*RG+h),D=b*b-c;float g=-1.;if(D>0.&&d.y<0.)g=c/(-b+sqrt(D));float ct=(h-100.)*(2.*RG+h+100.),E=b*b-ct;if(E<0.)return vec3(-1.);float s=sqrt(E);return vec3(g,max(0.,-b-s),-b+s);}
float htAt(float h,vec3 d,float t){float b=(RG+h)*d.y;float q=t*t+2.*t*b+h*(2.*RG+h);return q/(sqrt(RG*RG+q)+RG);}
void atmos(float h,vec3 d,float t0,float t1,int n,float j,out vec3 L,out vec3 Tr){L=vec3(0.);Tr=vec3(1.);float mu=dot(d,uSun),pr=phR(mu),pm=phM(mu),p0=t0;
 for(int i=0;i<n;i++){float f=(float(i)+1.)/float(n);float p1=t0+(t1-t0)*f*f,dt=p1-p0,t=p0+dt*j;p0=p1;float hh=max(0.,htAt(h,d,t));vec3 up=normalize(vec3(d.x*t,RG+h+d.y*t,d.z*t));float ms=dot(up,uSun);vec3 q=dens(hh),e=ext(q),s=bR*q.x*pr+vec3(bMs*q.y*pm);vec3 S=(s*trans(hh,ms)+(bR*q.x+bMs*q.y)*msAt(hh,ms))*uE*PI;vec3 k=exp(-e*dt);L+=Tr*(S-S*k)/max(e,vec3(1e-9));Tr*=k;}}
vec2 dirUV(vec3 d){return vec2(atan(d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5);}
vec3 uvDir(vec2 u){float a=(u.x-.5)*6.2831853,b=(u.y-.5)*PI;return vec3(cos(b)*cos(a),sin(b),cos(b)*sin(a));}
vec3 env(vec3 d,float r){return textureLod(tEnv,dirUV(d),r*6.).rgb;}             // what comes from direction d, blurred by roughness r
vec3 irr(vec3 n){return textureLod(tIrr,dirUV(n),0.).rgb;}                       // light of the whole sky on a surface facing n (already divided by PI: multiply by albedo)
vec3 glo(vec3 n){float a=.5+.5*dot(n,normalize(uSun+vec3(0.,.25,0.)));return vec3(1.,.56,.32)*(uFw*a*a*a);}   // the golden horizon round the sun: warm side of things in the shade
vec3 fil(vec3 n){return uFc*(uFd.w*pow(.5+.5*dot(n,uFd.xyz),2.))+glo(n);}                // the big soft light behind the camera (multiply by albedo)
vec3 irS(vec3 n){return irr(n)*uFi;}   // solid things: the cool light of the open sky. Mist, clouds, dust keep irr()
// ---- shadows of the sun, 4 maps around the camera
float pcf(sampler2DShadow s,vec3 q,float r,float a){float o=0.;int n=uFm>.5?8:9;for(int i=0;i<n;i++){float f=(float(i)+a)/float(n),t=a*6.283+float(i)*2.3999;o+=textureLod(s,vec3(q.xy+r*sqrt(f)*vec2(cos(t),sin(t)),q.z),0.);}return o/float(n);}
bool inS(vec3 q,float e){return all(lessThan(abs(q-.5),vec3(e,e,.499)));}
float shad(vec3 w,vec3 n,float a){float e=.49-.04*a;vec3 q=(uSM[0]*vec4(w+n*uST.x*3.1,1.)).xyz;if(inS(q,e))return pcf(tS0,q,uFm>.5?.0006:.0011,a);q=(uSM[1]*vec4(w+n*uST.y*3.3,1.)).xyz;if(inS(q,e))return pcf(tS1,q,.0009,a);q=(uSM[2]*vec4(w+n*uST.z*3.3,1.)).xyz;if(inS(q,e))return pcf(tS2,q,.0009,a);q=(uSM3*vec4(w+n*2.,1.)).xyz;if(inS(q,e))return pcf(tS3,q,.0012,a);return 1.;}
float shad1(vec3 w){float o=1.;vec3 q=(uSM[1]*vec4(w,1.)).xyz;if(inS(q,.49))o=textureLod(tS1,q,0.);else{q=(uSM[2]*vec4(w,1.)).xyz;if(inS(q,.49))o=textureLod(tS2,q,0.);else{q=(uSM3*vec4(w,1.)).xyz;if(inS(q,.49))o=textureLod(tS3,q,0.);}}return o;}   // one tap, for mist and particles
`
// helpers for the fragment part of materials
export const SURF = `
vec3 tnorm(vec3 N,vec3 P,vec2 uv,vec3 t){vec3 a=dFdx(P),b=dFdy(P);vec2 c=dFdx(uv),d=dFdy(uv);vec3 p=cross(b,N),q=cross(N,a);vec3 X=p*c.x+q*d.x,Y=p*c.y+q*d.y;float m=inversesqrt(max(max(dot(X,X),dot(Y,Y)),1e-20));return normalize(X*m*t.x+Y*m*t.y+N*t.z);}   // normal map without tangents: t = map*2-1
vec3 bump(vec3 N,vec3 P,float h){vec3 a=dFdx(P),b=dFdy(P);float x=dFdx(h),y=dFdy(h);vec3 r=cross(b,N),s=cross(N,a);float d=dot(a,r);vec3 g=sign(d)*(x*r+y*s);return normalize(abs(d)*N-g);}    // height in metres to normal
vec3 triW(vec3 n){vec3 w=pow(abs(n),vec3(6.));return w/(w.x+w.y+w.z);}
vec4 triT(sampler2D s,vec3 p,vec3 w){return texture(s,p.zy)*w.x+texture(s,p.xz)*w.y+texture(s,p.xy)*w.z;}
vec3 un(vec4 m){vec2 t=m.xy*2.-1.;return vec3(t,sqrt(max(.04,1.-dot(t,t))));}      // unpack a *_n picture: normal in rg, roughness in b, occlusion in a
vec3 triN(sampler2D s,vec3 p,vec3 n,vec3 w,float k){vec2 x=(texture(s,p.zy).xy*2.-1.)*k,y=(texture(s,p.xz).xy*2.-1.)*k,z=(texture(s,p.xy).xy*2.-1.)*k;return normalize(n+vec3(0.,x.y,x.x)*w.x+vec3(y.x,0.,y.y)*w.y+vec3(z.x,z.y,0.)*w.z);}   // triplanar normal map, k = strength
`
const VERT = (vdecl,vert,wvert) => `precision highp float;precision highp int;
in vec4 aI;
#ifdef HASC
in vec4 aC;
#endif
out vec3 vP,vN,vO;out vec2 vU;out vec4 vI,vC;out vec3 vW;uniform mat4 uMM,uPM,uVP,uPVP,uVPS;uniform float uT,uStepT,uPx;uniform vec4 uWind,uBike;uniform vec3 uCam;
`+NOISE+`
#include <skinning_pars_vertex>
${vdecl}
void main(){vec3 p=position,n=normal;vU=uv;vC=vec4(1.);vI=vec4(.5);
#ifdef HASC
vC=aC;
#endif
#ifdef USE_INSTANCING
vI=aI;
#endif
${vert}
vO=p;
#ifdef USE_SKINNING
mat4 bm_=skinWeight.x*getBoneMatrix(skinIndex.x)+skinWeight.y*getBoneMatrix(skinIndex.y)+skinWeight.z*getBoneMatrix(skinIndex.z)+skinWeight.w*getBoneMatrix(skinIndex.w);bm_=bindMatrixInverse*bm_*bindMatrix;p=(bm_*vec4(p,1.)).xyz;n=mat3(bm_)*n;
#endif
vec4 q_=vec4(p,1.);
#ifdef USE_INSTANCING
q_=instanceMatrix*q_;{mat3 im=mat3(instanceMatrix);n=im*(n/vec3(dot(im[0],im[0]),dot(im[1],im[1]),dot(im[2],im[2])));}
#endif
vec3 w=(uMM*q_).xyz,wp=(uPM*q_).xyz;vN=mat3(uMM)*n;
${wvert}
vP=w;
#ifdef DEPTH
gl_Position=uVPS*vec4(w,1.);
#else
vW=wp;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);
#endif
}`
const IO = 'in vec3 vP,vN,vO;in vec2 vU;in vec4 vI,vC;in vec3 vW;\n'
// ---- MATERIAL. frag may read: vP world place, vO place in the object, vU uv, vC vertex colour (attribute aC, set color:true), vI instance numbers (attribute aI), G flat normal.
// frag may write: alb colour (linear, 0..1), ro roughness, met metal, ao, N normal (world), tr light that shines through (petals, leaves: colour), cc clear coat 0..1, emi own light (times alb), or discard.
// vert changes p,n (object space); wvert changes w (world place, after instancing; do the same to wp) for wind. shroud:[a,b] = the thing dissolves into the mist between a and b metres from the camera.
// banks of mist (noise fixed in the world) eat the thing from place to place; along their edge its surface has the colour of the mist first, so it never looks like glass
const VQ = '(uFar*step(2900.,uShr.x)*step(vP.x,-70.)*step(vP.z,-230.))'
const SHR = `float sf_=smoothstep(uShr.x,uShr.y,distance(vP,uCam));if(uFar>0.){float vq=${VQ};if(vq>0.){float al=sat((1.-vq)*2.0-.22*(.6*n3(vP*.05+vec3(0.,uT*.1,0.))+.4*n3(vP*.14))-.35*smoothstep(0.,-70.,vP.y));if(ign(gl_FragCoord.xy)>=al*al*(3.-2.*al))discard;sg_=sat(1.15-al);}}if(sf_>0.){   // uFar (rock.js): the towers in the clouds on the far left go while they are outside the picture
if(sf_>=1.)discard;vec3 q_=vP*vec3(.034,.062,.034)+vec3(uT*.04,uT*.015,0.);float q=clamp((n3(q_)*.58+n3(q_*2.3+9.)*.27+n3(q_*5.1+3.)*.15-.5)*1.9+.5,0.,.95)-mix(-.55,1.1,sf_);if(ign(gl_FragCoord.xy)>smoothstep(-.035,.035,q))discard;sg_=1.-smoothstep(.0,.3,q);}`
// the same as a plain soft fade, as long as the limits move (gates.js): with the wide noise a whole gate came within two pictures
const SHRP = SHR.replace('if(sf_>0.){', 'if(uShr.y<65.9){if(ign(gl_FragCoord.xy)>=1.-sf_)discard;sg_=sf_;}else if(sf_>0.){')
const SHR2 = 'if(sg_>0.){sg_*=dot(tr,tr)>0.?.2:.4;alb=mix(alb,vec3(.44,.49,.60),sg_);tr*=1.-sg_;met*=1.-sg_;cc=0.;ro=mix(ro,1.,sg_);ao=mix(ao,1.,sg_);N=normalize(mix(N,normalize(vec3(0.,.55,0.)+normalize(uCam-vP)+.5*uSun),sg_));}\n'
export function mat({frag='',decl='',vdecl='',vert='',wvert='',uni={},defs={},side=T.FrontSide,color=false,shroud=null,name=''}={}) {
  const D = {...defs}; if (color) D.HASC = ''
  const u = {...U, ...uni, uMM:val(M4()), uPM:val(M4()), uId:val(0), uShr:val(new T.Vector2(...(shroud || [0, 0])))}
  const vs = VERT(vdecl, vert, wvert), sh = shroud ? shroud[2] ? SHRP : SHR : ''
  const body = `vec3 G=normalize(vN)*(gl_FrontFacing?1.:-1.),N=G,alb=vec3(.5),tr=vec3(0.);float ro=.6,met=0.,ao=1.,cc=0.,emi=0.;\n${shroud ? 'float sg_=0.;' : ''}{${sh}${frag}\n}${shroud ? SHR2 : ''}`
  const o = {glslVersion:T.GLSL3, uniforms:u, name}
  const m = new T.ShaderMaterial({...o, side, vertexShader:vs, defines:D, fragmentShader:COMMON+SURF+IO+'uniform vec2 uShr;uniform float uId,uVeil,uFar;'+decl+`
layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;layout(location=2) out vec4 o2;layout(location=3) out vec4 o3;
void main(){${body}
N=normalize(N);vec3 Vw=normalize(uCam-vP);float nv=dot(N,Vw);if(nv<.02)N=normalize(N+Vw*(.02-nv));{vec3 a=dFdx(N),b=dFdy(N);float k=min(.35*(dot(a,a)+dot(b,b)),.2);ro=sqrt(sqrt(ro*ro*ro*ro+k));}      // never look at a normal from behind
o0=vec4(sqrt(sat3(alb)),sat(ao));o1=vec4(octE(N),max(ro,.03),floor(sat(met)*31.+.5)+sat(cc)*.96);o2=vec4(sqrt(sat3(tr)),sqrt(sat(emi/32.)));
vec2 g=floor(octE(G)*255.+.5);vec4 s0_=uVP*vec4(vP,1.),s1_=uPVP*vec4(vW,1.);vec2 a=s0_.xy/s0_.w,b=s1_.xy/max(s1_.w,1e-4);o3=vec4((a-b)*.5,distance(vP,uCam),g.x*256.+g.y+uId*65536.);}`.replace(/sat3/g, 'sat')})
  const d = new T.ShaderMaterial({...o, side:T.DoubleSide, uniforms:{...u, uVPS:val(M4())}, vertexShader:vs, defines:{...D, DEPTH:''}, fragmentShader:COMMON+SURF+IO+'uniform vec2 uShr;uniform float uId,uVeil,uFar;'+decl+`
layout(location=0) out vec4 oC;void main(){${/discard/.test(frag)?body.replace(sh, ''):''}${shroud ? `if(uFar>0.&&fract(ign(gl_FragCoord.xy)+.37)<${VQ})discard;` : ''}oC=vec4(1.);}`})
  m.userData = {core:1, depth:d, holes:/discard/.test(frag) ? 1 : 0}; d.userData = {core:1, holes:m.userData.holes}
  return m
}
// called by three before each mesh is drawn: sends its place now and one frame ago
let FR = false   // the first picture after a jump: nothing has moved
export function hook(r,s,c,g,m) { const u = m.uniforms; if (!u || !u.uMM) return; u.uMM.value.copy(this.matrixWorld); u.uPM.value.copy(!FR && this.userData.pw || this.matrixWorld); if (u.uId) u.uId.value = this.userData.hero|0; m.uniformsNeedUpdate = true }
// ---- things you can see through (mist, dust, spray): drawn after the lighting, in order from far to near. frag writes vec4 col (rgb light, a cover); premultiplied. zd = metres to the solid thing behind.
export function fxmat({frag='',decl='',vdecl='',vert='',wvert='',uni={},defs={},side=T.DoubleSide,color=false,add=false,name=''}={}) {
  const D = {...defs}; if (color) D.HASC = ''
  const m = new T.ShaderMaterial({glslVersion:T.GLSL3, name, side, transparent:true, depthWrite:false, depthTest:true, defines:D, uniforms:{...U, ...uni, uMM:val(M4()), uPM:val(M4()), tGz:Pipe.gz},
    blending:T.CustomBlending, blendSrc:T.OneFactor, blendDst:add ? T.OneFactor : T.OneMinusSrcAlphaFactor, vertexShader:VERT(vdecl, vert, wvert),
    fragmentShader:COMMON+SURF+IO+`uniform sampler2D tGz;
vec3 litFx(vec3 a,vec3 w,vec3 n,float wrap,float fwd){float s=shad1(w);vec3 V=normalize(w-uCam),S=sunAt(w.y);S=mix(vec3(dot(S,vec3(.32,.58,.1))),S,.6)*vec3(1.03,.98,1.02);return a*(S*s*(sat((dot(n,uSun)+wrap)/(1.+wrap))+fwd*hg(dot(V,uSun),.7)*4.)+irr(n));}   // simple light for mist, dust, drops: a colour, w place, n normal, wrap soft edge, fwd glow against the sun
`+decl+`layout(location=0) out vec4 oC;void main(){vec3 G=normalize(vN)*(gl_FrontFacing?1.:-1.),N=G;vec4 col=vec4(0.);float zg=texelFetch(tGz,ivec2(gl_FragCoord.xy),0).z,zd=zg>0.?zg:1e6;${frag}
oC=col;}`})
  m.userData = {fx:1}
  return m
}
// ---- full screen passes
const FS = `out vec2 vU;void main(){vU=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}`
const tri = new T.BufferGeometry; tri.setAttribute('position', new T.BufferAttribute(new Float32Array([-1,-1,0,3,-1,0,-1,3,0]), 3))
const qs = new T.Scene, qm = new T.Mesh(tri), qc = new T.Camera; qm.frustumCulled = false; qs.add(qm)
export const fmat = (f,u={},out=1) => new T.ShaderMaterial({glslVersion:T.GLSL3, vertexShader:FS, uniforms:{...U, ...u}, depthTest:false, depthWrite:false, blending:T.NoBlending,
  fragmentShader:COMMON+'in vec2 vU;'+(out ? 'layout(location=0) out vec4 o0;' : '')+(out > 1 ? 'layout(location=1) out vec4 o1;' : '')+(out > 2 ? 'layout(location=2) out vec4 o2;' : '')+'\n'+f})
// reading the G-buffer: ray(uv) = direction through a pixel; gb(uv) fills the struct
// a colour that is not a number (some part divided by nothing) would stay in the picture for ever: take the point beside it
const OK = `bool nf(vec3 c){return any(equal(floatBitsToUint(c)&0x7f800000u,uvec3(0x7f800000u)));}vec3 okC(sampler2D t,vec2 u){vec3 c=textureLod(t,u,0.).rgb;if(nf(c)){vec2 p=1./vec2(textureSize(t,0));c=textureLod(t,u+vec2(4.,1.)*p,0.).rgb;if(nf(c))c=textureLod(t,u-vec2(4.,-2.)*p,0.).rgb;if(nf(c))c=textureLod(t,u+vec2(1.,5.)*p,0.).rgb;if(nf(c))c=vec3(.3,.25,.3);}return c;}
`
export const GB = `uniform sampler2D tG0,tG1,tG2,tG3;
vec3 ray(vec2 u){vec4 a=uIVP*vec4(u*2.-1.,1.,1.);return normalize(a.xyz/a.w-uCam);}
struct Sf{vec3 alb,N,G,tr,P,V;float ro,met,ao,cc,emi,z;int id;};
Sf gb(vec2 u){ivec2 i=ivec2(u*uRes);vec4 a=texelFetch(tG0,i,0),b=texelFetch(tG1,i,0),c=texelFetch(tG2,i,0),d=texelFetch(tG3,i,0);Sf s;s.alb=a.rgb*a.rgb;s.ao=a.a;s.N=octD(b.xy);s.ro=b.z;s.met=floor(b.w)/31.;s.cc=fract(b.w)/.96;s.tr=c.rgb*c.rgb;s.emi=c.a*c.a*32.;s.z=d.z;float w=d.w;s.id=int(w/65536.);w=mod(w,65536.);s.G=octD(vec2(floor(w/256.),mod(w,256.))/255.);vec3 r=ray(u);s.V=-r;s.P=uCam+r*d.z;return s;}
`
const LIGHT = `
vec3 ev(vec3 d,float r){vec3 c=env(d,r);float l=dot(c,vec3(.2126,.7152,.0722));return (l+(c-l)*.42)*vec3(1.05,1.,.97);}   // mirrored sky, less blue: grey tiles have to stay grey
float D_(float nh,float al){float a2=al*al,d=nh*nh*(a2-1.)+1.;return a2/(PI*d*d);}
float V_(float nv,float nl,float al){float k=al*.5;return .25/((nv*(1.-k)+k)*(nl*(1.-k)+k));}
// sun + sky on one surface point. s = share of the sun that arrives; E, Eb = light of sky and neighbours on the front and on the back (times albedo); so = share of the mirrored sky that is free; rf = what a ray in the mirror direction met (a = 1: something)
uniform float uSp;vec3 sunW(float y){vec3 c=sunAt(y)*vec3(1.,1.02,.98);return mix(c,dot(c,vec3(.4,.5,.1))*${REAL ? 'vec3(1.38,.94,.55)' : NAT ? 'vec3(1.25,.95,.62)' : 'vec3(1.16,.96,.74)'},uSp);}   // where the light comes from higher it is paler
uniform vec2 uSk;   // sun on solid things: strength, more of it where it only grazes (road, tiles)
vec3 lightAll(Sf f,float s,vec3 E,vec3 Eb,float so,vec4 rf,out vec3 dif){
 vec3 V=f.V,N=f.N,L=normalize(mix(uSunJ,uSun,smoothstep(130.,260.,f.z))),H=normalize(L+V);float nl=dot(N,L),nv=max(.03,dot(N,V)),nh=sat(dot(N,H)),vh=sat(dot(V,H)),al=f.ro*f.ro;vec3 F0=mix(vec3(.04),f.alb,f.met),da=f.alb*(1.-f.met),F=F0+(1.-F0)*pow(1.-vh,5.),sc=sunW(f.P.y)*(s*uSk.x);
 float g=smoothstep(-.02,.06,dot(f.G,L)),up=smoothstep(.5,.9,f.G.y);nl=mix(nl,dot(f.G,L),.35*up);nl*=1.+mix(1.2,uSk.y,up)*(1.-sat(nl))*(1.-sat(nl));dif=da*sc*sat(nl)*g;bool thin=dot(f.tr,f.tr)>0.;vec3 o=min(D_(nh,al)*V_(nv,max(nl,1e-3),al)*PI,80.)*F*sc*sat(nl)*g*(thin?.45:1.);
 dif+=f.tr*sc*vec3(.90,1.10,1.55)*(.25+.75*sat(-nl))*(.7+1.3*pow(sat(dot(-V,L)),5.));                    // light through petals and leaves, strongest against the sun
 dif+=da*E+f.tr*Eb*.8+f.alb*f.emi;
 vec3 R=reflect(-V,N);float hz=sat(1.+1.6*dot(R,f.G));so*=hz*hz;vec3 Fe=F0+(max(vec3(1.-f.ro),F0)-F0)*pow(1.-nv,5.);bool two=f.cc>.3;
 vec3 gr=uFc*vec3(.10,.095,.105)*(1.-so)*uFm;
 o+=(two?ev(R,f.ro)*so+gr:mix(ev(R,f.ro)*so+gr,rf.rgb,rf.a))*Fe;
 if(f.cc>0.){float c=(.04+.96*pow(1.-nv,5.))*f.cc;o*=1.-c;dif*=1.-c;o+=c*(two?mix(ev(R,.03)*so+gr,rf.rgb,rf.a):ev(R,.03)*so)+f.cc*sc*sat(nl)*min(D_(nh,.0036)*V_(nv,max(nl,1e-3),.0036)*PI*(.04+.96*pow(1.-vh,5.)),200.);}
 return o+dif;}
`
// ---- how much of the sun and of the sky a point sees. In film every step looks at the sky from one more direction (map K: depth from there), all steps together give exactly irS(N) on open ground.
const VIS = `uniform vec3 uAm;uniform sampler2D tK0,tK1,tKN;uniform mat4 uKM[2];uniform vec4 uKC[2],uKX[2],uKY[2],uKD[2],uKW[2];uniform vec4 uKR[3];uniform vec2 uKB;   // C centre, radius; X axis, metres per point; Y axis, depth range; D direction, spread; W light of this direction, row in tKN; R the three regions (centre, radius); B: on, steps per picture
layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
float mxD;   // things farther away than this shade only a third: the rider stands in the light also between the gates
float kv(sampler2D s,int m,vec3 w,vec3 N,float a,float b){
 vec4 X=uKX[m],Y=uKY[m],D=uKD[m];float rad=uKC[m].w,iv=.5/rad;vec3 q=(uKM[m]*vec4(w+N*X.w*1.4,1.)).xyz;float nd=max(dot(N,D.xyz),.15);vec2 sl=-vec2(dot(X.xyz,N),dot(Y.xyz,N))/nd;
 float R=min(rad*.14,3.),h=0.,c=0.;for(int i=0;i<6;i++){float f=(float(i)+a)/6.,t=b*6.283+float(i)*2.3999;vec2 o=R*f*f*vec2(cos(t),sin(t));float d=(q.z-textureLod(s,q.xy+o*iv,0.).r)*Y.w-dot(o,sl);if(d>X.w*.6){h+=d;c++;}}
 if(c==0.)return 1.;R=max(min(h/c*D.w,rad*.3),X.w*.8);c=0.;for(int i=0;i<6;i++){float f=(float(i)+b)/6.,t=a*6.283+float(i)*2.3999;vec2 o=R*sqrt(f)*vec2(cos(t),sin(t));float d=(q.z-textureLod(s,q.xy+o*iv,0.).r)*Y.w-dot(o,sl);if(d>X.w*.6)c+=d<mxD?1.:${NAT ? '1.' : '.35'};}
 return 1.-c/6.;}
vec3 kn(vec3 n,float row){vec2 u=dirUV(n);u.x=clamp(u.x,.5/64.,1.-.5/64.);u.y=(clamp(u.y,.5/32.,1.-.5/32.)+row)/6.;return textureLod(tKN,u,0.).rgb;}
void main(){Sf f=gb(vU);if(f.z<=0.){o0=o1=vec4(0.);return;}mxD=floor(texelFetch(tG3,ivec2(gl_FragCoord.xy),0).w/65536.)>.5?2.2:1e9;vec4 rn=ig4(gl_FragCoord.xy);float a=rn.x,b=rn.y;bool thin=dot(f.tr,f.tr)>0.;
 vec3 nS=thin&&dot(f.G,uSunJ)<0.?-f.G:f.G;float s=f.z>1500.?1.:!thin&&dot(f.G,uSunJ)<-.03?0.:shad(f.P,nS,a);
 // the last centimetres in front of the surface, too fine for the maps
 if(s>0.&&!thin&&f.z<40.){float l=clamp(f.z*.035,.04,.6),bi=.0012*f.z+.002;vec3 p0=f.P+f.G*bi;for(int i=0;i<8;i++){float t=(float(i)+rn.z)/8.;vec3 p=p0+uSunJ*l*t*t;vec4 q=uVP*vec4(p,1.);vec2 u=q.xy/q.w*.5+.5;if(any(lessThan(u,vec2(0.)))||any(greaterThan(u,vec2(1.))))break;float zz=textureLod(tG3,u,0.).z,d=distance(p,uCam)-zz;if(zz>0.&&d>bi*.6&&d<.03+l*.25){s=0.;break;}}}
 bool he=mxD<1e8;if(s<.5&&(he||!thin)&&f.z<400.){float nv=sat(dot(f.N,f.V));if(s<=0.&&nv<.85||he){vec3 ed=normalize(f.N-f.V*nv+1e-5);vec3 p=f.P+ed*(he?.05+.12*a:.03+.10*a+.0015*f.z)+uSunJ*.05;float q=shad1(p);if(he&&q<.5)q=max(q,.45*shad1(p+vec3(0.,1.+4.5*b,0.)));if(s<=0.)s=-q;else if(q>s)s=-q;}}   // for the golden edge: does the sun pass close by? (below 0)
 vec3 I=irS(f.N),B=thin?irS(-f.N):vec3(0.);float lv=1.;if(uFm<.5){float ff=smoothstep(60.,220.,f.z);lv=mix(.5,1.,ff);if(uKB.y==2.){vec3 pp=f.P+f.N*.7;float dd=distance(pp.xz,uKC[0].xz)/uKC[0].w;if(dd<.96)lv=mix(mix(.2,.72,kv(tK0,0,pp,vec3(0.,1.,0.),a,b)),lv,max(ff,smoothstep(.7,.96,dd)));}}o0=vec4(vec3(thin&&uFm<.5?lv*.7:lv),s);o1=vec4(vec3(thin?uFm>.5?1.:lv*.4:0.),1.);   // live has no sky maps: a fixed share instead

 if(uKB.x>0.){float e=1.-.12*a;int m=-1;float row=0.;vec3 am=irS(vec3(0.,1.,0.))*uAm;
  if(distance(f.P,uKR[0].xyz)<uKR[0].w*e){if(uKW[0].w==0.)m=0;}else if(distance(f.P,uKR[1].xyz)<uKR[1].w*e){row=1.;if(uKW[1].w==1.)m=1;}else if(distance(f.P,uKR[2].xyz)<uKR[2].w*e){row=2.;if(uKW[1].w==2.)m=1;}else return;
  if(m<0){o0.rgb=o1.rgb=vec3(0.);o1.a=0.;return;}
  vec3 D=uKD[m].xyz,W=uKW[m].rgb;float c=dot(f.N,D);vec3 n=c<0.&&thin?-f.G:f.G;vec3 Rf=reflect(-f.V,f.N);float cr=max(dot(Rf,D),0.);cr*=cr;cr*=cr;float v=c>0.||thin||cr>.05&&dot(f.G,D)>0.?(m==0?kv(tK0,0,f.P,n,a,b):kv(tK1,1,f.P,n,a,b)):0.;
  vec3 k=W*max(c,0.)/max(kn(f.N,row),vec3(1e-5))*uKB.y;o0.rgb=k*(v+am/max(I,vec3(1e-4))*(1.-v));o1.a=cr*W.g/max(kn(Rf,row+3.).g,1e-5)*uKB.y*v;
  if(thin){vec3 kb=W*max(-c,0.)/max(kn(-f.N,row),vec3(1e-5))*uKB.y;o1.rgb=kb*(v+am/max(B,vec3(1e-4))*(1.-v));}}
}`
// ---- light from neighbours: a few rays through the picture, half size. o0: r closeness of small things (occlusion), g distance; o1: light that comes back
const MARCH = `
bool march(vec3 P,vec3 d,float L,float j,int N,float th,out vec2 hu,out float ht){float t0=0.;for(int i=0;i<N;i++){float x=(float(i)+j)/float(N),t=L*x*x+.004*L*x;vec3 p=P+d*t;vec4 q=uVP*vec4(p,1.);if(q.w<.05)return false;vec2 u=q.xy/q.w*.5+.5;if(any(lessThan(u,vec2(0.)))||any(greaterThan(u,vec2(1.))))return false;
 float z=textureLod(tG3,u,0.).z,e=distance(p,uCam)-z;if(z>0.&&e>.0015*z&&e<max(th*z,(t-t0)*1.3)+.03){float a=t0,b=t;for(int k=0;k<3;k++){float m=(a+b)*.5;vec3 y=P+d*m;q=uVP*vec4(y,1.);vec2 w=q.xy/q.w*.5+.5;float zz=textureLod(tG3,w,0.).z;if(zz>0.&&distance(y,uCam)>zz){b=m;u=w;}else a=m;}hu=u;ht=b;return true;}t0=t;}return false;}
`
// 64 x 64 blue noise (void and cluster), four channels
function blue(S=64) {
  const N = S*S, e = new Float32Array(N), on = new Uint8Array(N), rank = new Float32Array(N), R = 7, G = []; for (let y = -R;y <= R;y++) for (let x = -R;x <= R;x++) G.push([x, y, Math.exp(-(x*x+y*y)/4.2)])
  const put = (i,s) => { const X = i%S, Y = i/S|0; for (const [x,y,g] of G) e[((Y+y+S)%S)*S+(X+x+S)%S] += s*g; on[i] = s > 0 ? 1 : 0 }, max = () => { let b = -1, v = -1; for (let i = 0;i < N;i++) if (on[i] && e[i] > v) { v = e[i]; b = i } return b }, min = () => { let b = -1, v = 1e9; for (let i = 0;i < N;i++) if (!on[i] && e[i] < v) { v = e[i]; b = i } return b }
  let s = 1; const rnd = () => (s = s*16807%2147483647)/2147483647, M = N/10|0; let c = 0; while (c < M) { const i = rnd()*N|0; if (!on[i]) { put(i, 1); c++ } }
  for (let k = 0;k < 400;k++) { const a = max(); put(a, -1); const b = min(); put(b, 1); if (a === b) break }
  const o0 = on.slice(), e0 = e.slice(); for (let r = M-1;r >= 0;r--) { const i = max(); rank[i] = r; put(i, -1) } on.set(o0); e.set(e0); for (let r = M;r < N;r++) { const i = min(); rank[i] = r; put(i, 1) }
  const d = new Float32Array(N*4), of = [[0,0],[23,41],[47,13],[11,29]]; for (let y = 0;y < S;y++) for (let x = 0;x < S;x++) of.forEach(([a,b],k) => { d[(y*S+x)*4+k] = (rank[((y+b)%S)*S+(x+a)%S]+.5)/N })
  const t = new T.DataTexture(d, S, S, T.RGBAFormat, T.FloatType); t.minFilter = t.magFilter = T.NearestFilter; t.wrapS = t.wrapT = T.RepeatWrapping; t.needsUpdate = true; return t
}
export class Pipe {
  static gz = val(null)
  constructor(r,cam) {
    this.r = r; this.cam = cam; this.frame = 0; this.fresh = true; this.exp = 1; this.film = null
    this.scene = new T.Scene; this.far = new T.Scene; this.fx = new T.Scene          // near things, far mountains (own depth range), things to see through
    for (const s of [this.scene, this.far, this.fx]) s.matrixWorldAutoUpdate = false
    this.farCam = cam.clone()
    this.sorts = [null, (a,b) => a.renderOrder-b.renderOrder || (a.material.userData.holes|0)-(b.material.userData.holes|0) || a.z-b.z || a.id-b.id]; r.setOpaqueSort(this.sorts[1])   // closed things first, then those with holes, both from near to far
    const f = {type:T.HalfFloatType, depthBuffer:false, generateMipmaps:false, minFilter:T.LinearFilter, magFilter:T.LinearFilter}
    this.LT = (w,h,x) => new T.WebGLRenderTarget(Math.max(1, w|0), Math.max(1, h|0), {...f, ...x})
    // shadow maps: half size (m), points
    this.sh = [[7, 3072, 160], [30, 2048, 260], [170, 2048, 700], [700, 2048, 1600]].map(([h,n,d],i) => {
      const t = new T.WebGLRenderTarget(n, n, {type:T.UnsignedByteType, format:T.RedFormat}); t.depthTexture = new T.DepthTexture(n, n, T.UnsignedIntType)
      t.depthTexture.compareFunction = T.LessEqualCompare; t.depthTexture.minFilter = t.depthTexture.magFilter = T.LinearFilter; U['tS'+i].value = t.depthTexture; r.setRenderTarget(t); r.clear()
      return {t, h, n, d, c:new T.OrthographicCamera(-h, h, h, -h, .1, 2*d)}
    })
    U.tBlue.value = blue()
    // tables of the air
    this.rTr = this.LT(512, 128, {type:T.FloatType}); this.rMs = this.LT(48, 48, {type:T.FloatType})
    this.rEnv = this.LT(512, 256, {generateMipmaps:true, minFilter:T.LinearMipmapLinearFilter, wrapS:T.RepeatWrapping}); this.rIrr = this.LT(64, 32, {wrapS:T.RepeatWrapping})
    this.pass(fmat(`void main(){float H=sqrt(RT*RT-RG*RG),rho=H*vU.y,r=sqrt(rho*rho+RG*RG),a=RT-r,b=rho+H,D=a+vU.x*(b-a),mu=D==0.?1.:clamp((H*H-rho*rho-D*D)/(2.*r*D),-1.,1.);vec3 s=vec3(0.);for(int i=0;i<200;i++){float t=D*(float(i)+.5)/200.;s+=ext(dens(sqrt(r*r+t*t+2.*r*mu*t)-RG))*D/200.;}o0=vec4(exp(-s),1.);}`), this.rTr); U.tTr.value = this.rTr.texture
    this.pass(fmat(`void main(){float ms=vU.x*2.-1.,h=vU.y*100.,r=RG+h;vec3 sd=vec3(sqrt(max(0.,1.-ms*ms)),ms,0.),L2=vec3(0.),F=vec3(0.);for(int i=0;i<64;i++){float a=float(i%8)+.5,b=float(i/8)+.5,ct=1.-2.*b/8.,st=sqrt(1.-ct*ct),ph=a/8.*6.28318;vec3 d=vec3(st*cos(ph),ct,st*sin(ph));vec3 hh=hits(h,d);float tm=hh.x>0.?hh.x:hh.z;vec3 Tr=vec3(1.);
 for(int k=0;k<24;k++){float dt=tm/24.,t=(float(k)+.5)*dt;vec3 p=vec3(0.,r,0.)+d*t;float q=length(p)-RG;vec3 n=dens(q),s=bR*n.x+vec3(bMs*n.y),e=ext(n),x=exp(-e*dt);L2+=Tr*(s-s*x)/max(e,vec3(1e-9))*trans(max(q,0.),dot(normalize(p),sd))/64.*.0795775;F+=Tr*(s-s*x)/max(e,vec3(1e-9))/64.;Tr*=x;}
 if(hh.x>0.){vec3 n=normalize(vec3(0.,r,0.)+d*tm);L2+=Tr*trans(0.,dot(n,sd))*max(0.,dot(n,sd))*.35/PI/64.;}}o0=vec4(L2/(1.-F),1.);}`), this.rMs); U.tMs.value = this.rMs.texture
    this.irrM = fmat(`uniform vec4 uTi;uniform vec2 uTp;void main(){vec3 n=uvDir(vU),s=vec3(0.);float w=0.;for(int y=0;y<16;y++)for(int x=0;x<32;x++){vec2 u=(vec2(x,y)+.5)/vec2(32.,16.);vec3 d=uvDir(u);float k=pow(max(0.,dot(d,n)),uTp.x)*cos((u.y-.5)*PI);s+=textureLod(tEnv,u,4.).rgb*k;w+=k;}s/=w;float l=dot(s,vec3(.2126,.7152,.0722)),m=dot(textureLod(tEnv,vec2(.5),8.).rgb,vec3(.2126,.7152,.0722));o0=vec4(max(vec3(0.),l+(s-l)*uTi.a)*uTi.rgb*pow(clamp(l/m,.05,20.),uTp.y),1.);}`, {uTi:val(new T.Vector4(1.26, .91, .88, .38)), uTp:val(new T.Vector2(3.5, .45))})   // soft light of the sky: tint, saturation. White cloth in the shade has to stay white
    // tiling 3D noise: r billows, g b finer cells, a value noise
    const S = 96, t3 = new T.WebGL3DRenderTarget(S, S, S, {type:T.UnsignedByteType, depthBuffer:false, generateMipmaps:false, minFilter:T.LinearFilter, magFilter:T.LinearFilter}); t3.texture.wrapS = t3.texture.wrapT = t3.texture.wrapR = T.RepeatWrapping
    const f3 = fmat(`uniform float uZ;float wor(vec3 p,float n){p*=n;vec3 i=floor(p),f=fract(p);float d=1.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){vec3 g=vec3(x,y,z),c=mod(i+g,n);vec3 r=g+vec3(h31(c+1.3),h31(c.yzx+7.7),h31(c.zxy+13.1))-f;d=min(d,dot(r,r));}return 1.-sqrt(d);}
#define Q(a) h31(mod(i+a,n)+3.7)
float gn(vec3 p,float n){p*=n;vec3 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(mix(Q(vec3(0,0,0)),Q(vec3(1,0,0)),f.x),mix(Q(vec3(0,1,0)),Q(vec3(1,1,0)),f.x),f.y),mix(mix(Q(vec3(0,0,1)),Q(vec3(1,0,1)),f.x),mix(Q(vec3(0,1,1)),Q(vec3(1,1,1)),f.x),f.y),f.z);}
void main(){vec3 p=vec3(vU,uZ);float a=0.,w=.5;for(int i=0;i<5;i++){a+=w*gn(p,4.*exp2(float(i)));w*=.5;}float w1=wor(p,4.)*.62+wor(p,8.)*.26+wor(p,16.)*.12,w2=wor(p,8.)*.62+wor(p,16.)*.26+wor(p,32.)*.12,w3=wor(p,6.)*.55+wor(p,13.)*.3+wor(p,27.)*.15;float pw=sat((a-(1.-w1)*.42)/(1.-(1.-w1)*.42)*1.35);o0=vec4(pw,w2,w3,a);}`, {uZ:val(0)})
    for (let i = 0;i < S;i++) { f3.uniforms.uZ.value = (i+.5)/S; qm.material = f3; r.setRenderTarget(t3, i); r.render(qs, qc) }
    U.tN3.value = t3.texture
    const g = this.g = {tG0:val(null), tG1:val(null), tG2:val(null), tG3:val(null)}
    this.visM = fmat(GB+VIS, {...g, uAm:val(V3(.047, .050, .060)), tK0:val(null), tK1:val(null), tKN:val(null), uKM:val([M4(), M4()]), uKC:val(V4s(2)), uKX:val(V4s(2)), uKY:val(V4s(2)), uKD:val(V4s(2)), uKW:val(V4s(2)), uKR:val(V4s(3)), uKB:val(new T.Vector2)}, 0)
    this.giM = fmat(GB+MARCH+`uniform sampler2D tLp;uniform vec2 uHs;uniform vec4 uKB;uniform int uN;void main(){vec2 uv=(floor(gl_FragCoord.xy)*2.+.5+floor(ig4(uHs).xy*2.))/uRes;Sf f=gb(uv);float z=f.z;if(z<=0.||z>2500.){o0=vec4(1.,1e6,0.,1.);o1=vec4(0.);return;}vec3 N=f.N,P=f.P+f.G*(.002+.0015*z);
 float R=uFm>.5&&uKB.x>0.?(distance(P,uKB.yzw)<uKB.x?.12:z<30.?.2:z<200.?1.2:z*.07):clamp(z*.08,.25,6.),pr=min(R/z/uPx,uRes.y*.25),o=0.;float he=uFm<.5&&textureLod(tG3,uv,0.).w>65536.*.5?1.:0.;vec4 rn=ig4(gl_FragCoord.xy);float r0=rn.x;
 for(int i=0;i<12;i++){float k=(float(i)+rn.y)/12.,t=r0*6.283+float(i)*2.3999;vec2 u=uv+vec2(cos(t),sin(t))*k*k*pr/uRes*.8;float zz=textureLod(tG3,u,0.).z;if(zz<=0.)continue;vec3 q=uCam+ray(u)*zz-f.P;float l=length(q);o+=he>.5?sat(dot(N,q/max(l,1e-5))-.02)*(sat(1.25-l/R)+1.6*sat(1.3-l/.09)):sat(dot(f.G,q/max(l,1e-5))-.08)*sat(1.25-l/R);}
 if(uFm>.5&&z<220.){float R2=z<30.?1.1:z*.05,p2=min(R2/z/uPx,uRes.y*.3),o2=0.;for(int i=0;i<12;i++){float k=(float(i)+rn.z)/12.,t=rn.w*6.283+float(i)*2.3999;vec2 u=uv+vec2(cos(t),sin(t))*k*p2/uRes*.8;float zz=textureLod(tG3,u,0.).z;if(zz<=0.)continue;vec3 q=uCam+ray(u)*zz-f.P;float l=length(q);o2+=sat(dot(f.G,q/max(l,1e-5))-.12)*sat(1.3-l/R2);}o+=o2*.75;}
 vec3 b=vec3(0.);float hs=0.;if(z<400.)for(int r=0;r<uN;r++){vec2 x=fract(rn.zw+float(r)*vec2(.5,.38));float a=6.2831853*x.x,sr=sqrt(x.y);vec3 t=normalize(abs(N.y)<.9?cross(N,vec3(0.,1.,0.)):cross(N,vec3(1.,0.,0.))),d=normalize(t*cos(a)*sr+cross(N,t)*sin(a)*sr+N*sqrt(1.-x.y));if(dot(d,f.G)<.01)continue;
  vec2 hu;float ht;if(march(P,d,min(1.+z*1.1,16.),fract(r0+float(r)*.618),uFm>.5?14:11,.04,hu,ht)){vec4 h=texelFetch(tG3,ivec2(hu*uRes),0);vec4 c=textureLod(tLp,hu-h.xy,0.);b+=min(c.rgb,vec3(12.));hs++;}}
 o0=vec4(sat(1.-1.7*o/12.),z,hs/float(max(uN,1)),1.);o1=vec4(b/float(max(uN,1)),1.);}`, {...g, tLp:val(null), uHs:val(new T.Vector2), uKB:val(new T.Vector4), uN:val(2)}, 2)
    // smooth things: one ray per pixel into the picture
    this.refM = fmat(GB+MARCH+`uniform sampler2D tLp;void main(){o0=vec4(0.);Sf f=gb(vU);if(f.z<=0.||f.z>500.)return;bool two=f.cc>.3;float r=two?.03:f.ro;if(r>.5||(!two&&f.met<.3&&r>.42))return;vec3 V=f.V,N=f.N;float a=r*r;vec4 rn=ig4(gl_FragCoord.xy+17.);vec2 x=rn.xy;
 vec3 t=normalize(abs(N.y)<.9?cross(N,vec3(0.,1.,0.)):cross(N,vec3(1.,0.,0.))),q=cross(N,t);x.y*=.92;float ph=6.2831853*x.x,ct=sqrt((1.-x.y)/(1.+(a*a-1.)*x.y)),st=sqrt(max(0.,1.-ct*ct));vec3 H=normalize(t*cos(ph)*st+q*sin(ph)*st+N*ct),d=reflect(-V,H);if(dot(d,f.G)<.02)return;
 vec2 hu;float ht;if(march(f.P+f.G*(.003+.002*f.z),d,min(4.+f.z*4.,90.),rn.z,24,.05,hu,ht)){vec4 h=texelFetch(tG3,ivec2(hu*uRes),0);vec2 e=smoothstep(vec2(0.),vec2(.06),hu)*smoothstep(vec2(0.),vec2(.06),1.-hu);o0=vec4(min(textureLod(tLp,hu-h.xy,0.).rgb,vec3(30.)),e.x*e.y*(two?1.:1.-smoothstep(.36,.5,r)));}}`, {...g, tLp:val(null)})
    this.litM = fmat(GB+LIGHT+`uniform sampler2D tAO,tGI,tV0,tV1,tRf,tLp;uniform float uAl;uniform vec3 uE1,uE2;uniform float uEw;${REAL ? 'uniform vec4 uNb;' : ''}uniform vec2 uGk;uniform float uAo,uFb,uGs;uniform vec2 uHe,uOf;uniform vec3 uRi,uHb;uniform vec4 uHk,uGe,uGw,uCs;uniform mat4 uBk;uniform vec3 uCol;uniform vec2 uGl;uniform float uGl2,uGe2;/*cloth*/uniform vec4 uCl,uCm;float cl_=0.;/*end cloth*/uniform vec4 uRm,uCh;uniform float uSa;uniform vec3 uBl;uniform float uCa,uCk,uFo,uSf;   // uCk: how sharp his own shadow is; uBl: sun on him only where N.V is between these two (only when the lens looks towards the sun), share
// how much of a broad light from direction d gets past a rod a-b of radius r (0..1)
float rod(vec3 o,vec3 d,vec3 a,vec3 b,float r,float k){vec3 ba=b-a,oa=o-a;float od=dot(oa,d),db=dot(d,ba),bb=dot(ba,ba),ob=dot(oa,ba);vec2 t=vec2(db*ob-od*bb,ob-od*db)/max(bb-db*db,1e-4);t=vec2(max(t.x,.02),sat(t.y));float q=sat(k*(length(a+ba*t.y-o-d*t.x)-r)/t.x+.5);return q*q*(3.-2.*q);}
// contact of the bike with what is under it, without the sun: two tyres, the wide shade under bike and rider, and the soft shadow they throw away from the bright horizon. p, n in the frame of the bike (tyres touch y = 0 at z = -+.74, -z ahead)
float touch(vec3 P,vec3 G){vec3 p=(uBk*vec4(P,1.)).xyz;if(dot(p,p)>49.)return 1.;vec3 n=mat3(uBk)*G,z=vec3(0.,0.,1.);z=normalize(z-n*n.z+1e-4);vec3 x=cross(n,z);float k=1.;
 for(int i=0;i<2;i++){vec3 q=vec3(0.,0.,i==0?-.74:.74)-p;float h=dot(q,n),fa=sat(1.-max(h,0.)/.6)*smoothstep(-.30,-.06,h);vec2 e=vec2(dot(q,x),dot(q,z));k*=1.-uCs.x*fa*fa*exp(-dot(e/vec2(.085,.20),e/vec2(.085,.20))*.9);}
 float h=-dot(p,n);vec2 e=vec2(dot(p,x)/.42,dot(p,z)/1.02);k*=1.-uCs.y*sat(1.-max(h,0.)/1.3)*smoothstep(-.5,-.1,h)*exp(-dot(e,e)*.9);
 // his own shadow away from the light, also where the sun itself hardly arrives (dark tiles, shade): two wheels, bike, legs, back, head
 vec3 d=mat3(uBk)*normalize(vec3(uSunJ.x,max(uSunJ.y,.28),uSunJ.z));float w=dot(n,d)*(1.-smoothstep(4.,7.,length(p)));if(w>0.){float q=rod(p,d,vec3(0.,.34,-.90),vec3(0.,.34,-.58),.24,uCk);q=min(q,rod(p,d,vec3(0.,.34,.58),vec3(0.,.34,.90),.24,uCk));q=min(q,rod(p,d,vec3(0.,.62,-.55),vec3(0.,.70,.75),.17,uCk));q=min(q,rod(p,d,vec3(0.,.80,.35),vec3(0.,1.48,.0),.24,uCk));q=min(q,rod(p,d,vec3(-.34,1.30,-.18),vec3(.34,1.30,-.18),.10,uCk));q=min(q,rod(p,d,vec3(0.,1.66,-.16),vec3(0.,1.76,-.16),.13,uCk));k*=1.-uCs.z*sat(w*3.)*(1.-q);}
 return k;}
// THE EDGE OF GOLD: the sun stands behind things, so only a thin edge of them is lit. The lens sees it as if the sun stood a little more to the side: the direction is turned across the line of sight until it stands at least at the angle with the sine k. N decides, so folds and bevels catch it too
vec3 gold(Sf f,float s,float k,bool he){if(s<=0.)return vec3(0.);if(!he)f.N=normalize(f.N+f.G*1.5);vec3 V=f.V;float c=-dot(V,uSun);if(c<=-.1)return vec3(0.);vec3 sp=uSun+V*c;float si=length(sp),sb=max(si,k),cb=sqrt(max(0.,1.-sb*sb));vec3 L=normalize(sp/max(si,1e-4)+vec3(0.,.15,0.))*sb-V*cb;
 float nv=sat(dot(f.N,V)),nl=dot(f.N,L)-1.5*max(dot(f.N,uSun),0.),lt=(he?smoothstep(.0,.45,nl):smoothstep(.0,.13,nl))*(.5+.5*sat(nl*1.8)),ro=1.-nv,r2=ro*ro,g,al=dot(f.alb,vec3(.3,.5,.2)),dk=smoothstep(0.,.35,al);
 float hot=0.; if(he){   // rider and bike: the edge is measured in the picture. What lies within uRm.x metres of the real outline on the side of the sun is warm, folds inside it are not
  vec3 ow=normalize(f.N+f.G-V*dot(f.N+f.G,V)+1e-4),sd=normalize(sp/max(si,1e-4)+vec3(0.,.15,0.)),dr=normalize(mix(ow,sd,smoothstep(.05,.25,si)));float w=max(uRm.x,2.2*uPx*f.z);vec4 qa=uVP*vec4(f.P,1.),qb=uVP*vec4(f.P+dr*w,1.);vec2 du=(qb.xy/qb.w-qa.xy/qa.w)*.5;float j=ign(gl_FragCoord.xy+7.),o=0.;
  for(int i=0;i<6;i++){float k=(float(i)+j)/6.;vec4 q=texelFetch(tG3,ivec2(clamp(vU+du*k,0.,.9999)*uRes),0);if(q.z<=0.||q.z>f.z+.10||q.z>f.z+.05&&q.w<65536.*.5){o=1.-k;break;}}
  float ns=dot(normalize(f.N+f.G),sd),fa=.12+.88*smoothstep(.0,.75,ns),o2=o*o,ho=o2*o2*fa,wh=smoothstep(.16,.32,al)*(1.-f.met);hot=ho;g=o2*fa*uRm.y+uRm.z*ho;
  {float d=smoothstep(-.15,.55,dot(normalize(f.N-V*nv+1e-5),sd)),e=smoothstep(.70,.28,max(nv,.62*dot(f.G,V))),e2=smoothstep(.42,.1,nv);g=mix((e+4.*e2)*d*(1.-.75*smoothstep(.84,.98,f.N.y)),g,wh);hot=mix(e2*d,hot,wh);}   // dark parts, metal and rubber: the surface itself must turn away, otherwise spokes and chain glow like wool
  g=(g+(cl_>0.?f.tr.r*uCm.y*o2*fa:0.)+lt*uGe.z)*mix(.22,1.,dk);}
 else g=lt*smoothstep(uGl.x,uGl.y,nv)*(1.-smoothstep(.3,.7,f.G.y));
 vec3 S=sunAt(f.P.y);S=vec3(dot(S,vec3(.45,.45,.1)))*mix(uCol,uCh.rgb,(he?max(hot,uCh.a*smoothstep(.16,.32,al)*(1.-f.met)):hot))*(s*smoothstep(-.1,.35,c)*(he?mix(1.,.3,f.met):1.));vec3 a=he?mix(f.alb,vec3(al),.75):f.alb;vec3 o=S*(a*(1.-f.met)+mix(vec3(.012),f.alb,f.met)*.6+(he?(.10+.5*f.cc)*r2*r2*ro*(1.-.75*f.ro):uGl2*r2*(1.-.5*f.ro)))*g;
 return o;}
void main(){Sf f=gb(vU);if(f.z<=0.){o0=o1=vec4(0.);return;}vec4 rn=ig4(gl_FragCoord.xy+3.);bool he=floor(texelFetch(tG3,ivec2(gl_FragCoord.xy),0).w/65536.)>.5;
float bl=1.;if(he){vec3 q=normalize(f.N+f.G);bl=mix(1.,smoothstep(uBl.x,uBl.y,dot(q,f.V)),smoothstep(.15,.55,-dot(f.V,uSun))*uBl.z);}
/*cloth*/cl_=he&&f.cc>.008&&f.cc<.035?1.:0.;if(cl_>0.)f.cc=0.;/*end cloth*/ float o=0.,w=0.;vec3 gi=vec3(0.);for(int i=0;i<6;i++){float t=rn.x*6.283+float(i)*2.3999,r=(float(i)+rn.y)/6.;vec2 u=vU+sqrt(r)*vec2(cos(t),sin(t))*uGk.y/uRes;vec4 q=textureLod(tAO,u,0.);float k=1./(.01+abs(q.g-f.z)/f.z);o+=q.r*k;gi+=textureLod(tGI,u,0.).rgb*k;w+=k;}o=pow(o/w*f.ao,uAo);if(cl_>0.)o=1.-pow(1.-sat(o),uCa);float tc=1.;if(!he&&f.z<40.){tc=touch(f.P,f.G);o*=tc;}gi=gi/w*uGk.x*mix(1.,f.ao,.5)*mix(1.,tc,uCs.w);gi=mix(vec3(dot(gi,vec3(.2126,.7152,.0722))),gi,uGs);
 ivec2 px=ivec2(gl_FragCoord.xy),pm=ivec2(uRes)-1;vec4 v0=texelFetch(tV0,px,0),v1=texelFetch(tV1,px,0);vec3 dif;
 float ga=abs(v0.a);vec4 rf=texelFetch(tRf,px,0);if(uFm>.5){rf.rgb*=rf.a;bool rg=f.cc<=.3&&f.ro>.2;vec4 r0=rf;float n=1.,su=max(v0.a,0.);vec3 e0=v0.rgb,e1=v1.rgb;float sa=v1.a;for(int i=0;i<5;i++){float t=rn.z*6.283+float(i)*2.3999,r=sqrt((float(i)+rn.w)/5.)*3.2+.6;ivec2 q=clamp(px+ivec2(round(r*vec2(cos(t),sin(t)))),ivec2(0),pm);vec4 g=texelFetch(tG3,q,0);float w1=mod(g.w,65536.);vec3 gn=octD(vec2(floor(w1/256.),mod(w1,256.))/255.);if(g.z>0.&&abs(g.z-f.z)<.012*f.z&&dot(gn,f.G)>.93){vec4 x=texelFetch(tV0,q,0);e0+=x.rgb;su+=max(x.a,0.);ga+=abs(x.a);if(rg){vec4 h=texelFetch(tRf,q,0);r0+=vec4(h.rgb*h.a,h.a);}vec4 y=texelFetch(tV1,q,0);e1+=y.rgb;sa+=y.a;n++;}}v0.rgb=e0/n;v1=vec4(e1,sa)/n;if(!he)v0.a=mix(max(v0.a,0.),su/n,uSa);ga/=n;if(rg)rf=r0/n;rf.rgb/=max(rf.a,1e-4);}
 float oF=pow(o,uOf.x)*(uFm>.5?mix(uOf.y,1.,v0.g):.75),fa=mix(1.,.4,smoothstep(200.,1800.,f.z));vec3 Ef=irS(f.N)*v0.rgb*o+fil(f.N)*oF*fa+gi;if(he){float vh=uFm>.5?v0.g:mix(.35,.85,sat(v0.r*1.3)),wb=sat(.5+.5*dot(f.N,uHb)),wk=sat(dot(f.N,uHk.xyz)*.85+.15),wu=.5+.5*f.N.y;
  Ef=(irS(f.N)*uE1*v0.rgb*uHe.x+uE2*(uFd.w*uHe.y*uGw.x*(uGe2+(1.-uGe2)*vh)*mix(pow(wb,2.2)*.62+wu*wu*wu*.62,pow(wb,4.)*.55+wu*wu*wu*.95,uFo))+vec3(1.,.66,.42)*(uHk.w*uGw.y*pow(wk,3.)*(.3+.7*vh)))*o;{float q=dot(Ef,vec3(.3,.5,.2))/uRm.w;Ef/=pow(1.+q*q*q,.3333);}${REAL ? `/*look b: light from the ground that is really lit round the bike: 16 places up to 3.4 m away in the plane of his wheels, each with its own colour, sun and shade from the picture. No ground there (flight) = nothing. What the surfaces near him throw back*/{mat3 B=transpose(mat3(uBk));vec3 l=vec3(0.);float n=.001,j_=mod(uF,1024.);/*film: the same places for every point of him, other ones in each step: no grain. Live has one step only: grain, so that his brightness does not jump*/vec2 jt=uFm>.5?fract(j_*vec2(.7548777,.5698403)):rn.xy;float m_=uFm>.5?16.:8.;/*live: half as many*/for(int i=0;i<16;i++){if(float(i)>=m_)break;float t=float(i)*2.3999+jt.x*6.2832,r=.7+2.7*sqrt((float(i)+jt.y)/m_);vec3 a=uBike.xyz+B*vec3(cos(t)*r,0.,sin(t)*r);vec4 q=uVP*vec4(a,1.);if(q.w<=.2)continue;vec2 u=q.xy/q.w*.5+.5,e=smoothstep(vec2(0.),vec2(.05),u)*smoothstep(vec2(1.),vec2(.95),u);float w=e.x*e.y;if(w<=0.)continue;ivec2 k=ivec2(u*uRes);vec4 g=texelFetch(tG3,k,0);if(g.w>=65536.*.5)continue;n+=w;if(g.z<=0.)continue;w*=1.-smoothstep(1.2,5.,abs(g.z-distance(a,uCam)));vec3 c=texelFetch(tG0,k,0).rgb;float h=sat(dot(octD(texelFetch(tG1,k,0).xy),uSunJ));l+=c*c*(w*max(texelFetch(tV0,k,0).a,0.)*h*(1.+.9*(1.-h)*(1.-h)));}l/=n;l=mix(l,vec3(dot(l,vec3(.3,.5,.2))),.45);vec3 S=sunAt(f.P.y);S=vec3(dot(S,vec3(.45,.45,.1)))*vec3(1.20,.97,.72);Ef+=(S*l*(uNb.x*5.*uSk.x*(.5-.5*dot(f.N,B[1])))+gi*uNb.z)*o;}` : ''}}else if(dot(f.tr,f.tr)==0.)Ef*=mix(uEw,1.,smoothstep(60.,200.,f.z));   // the rider and his bike: a big soft reflector beside the camera on the side of the sun, so that white cloth keeps its form in the shade
 float sv=max(v0.a,0.);if(he)sv=max(sv,uSf*smoothstep(.35,.9,o));/*cloth*//*was vec3 c=lightAll(f,max(v0.a,0.),Ef,irS(-f.N)*v1.rgb*o+fil(-f.N)*oF*fa*.7+gi,o*v1.a,rf,dif);dif-=*/ vec3 c;if(cl_>0.){Ef*=uCm.x;c=lightAll(f,0.,Ef,irS(-f.N)*v1.rgb*o+gi,o*v1.a*.7,rf,dif);float q=dot(f.N,uSunJ),sh=bl*sv*smoothstep(-.06,.30,dot(f.G,uSunJ));q=sat((q+uCm.z)/(1.+uCm.z));q=q*(.55+.45*q)*sh;vec3 S=sunAt(f.P.y);S=mix(S,dot(S,vec3(.45,.45,.1))*${REAL ? 'vec3(1.38,.94,.55)' : NAT ? 'vec3(1.25,.95,.62)' : 'vec3(1.16,.98,.74)'},uCl.y)*(uCl.x*q);c+=f.alb*S;dif+=f.alb*S;}else if(he&&f.met<.5){float wh=smoothstep(.30,.55,dot(f.alb,vec3(.3,.5,.2)))*uCm.w;c=lightAll(f,sv*(1.-wh)*mix(bl,1.,.3),Ef,vec3(0.),o*v1.a,rf,dif);float q=dot(f.N,uSunJ);q=sat((q+.05)/1.05);q*=(.6+.4*q)*smoothstep(-.02,.14,dot(f.G,uSunJ))*sv*bl;vec3 S=sunAt(f.P.y);S=mix(S,dot(S,vec3(.45,.45,.1))*${REAL ? 'vec3(1.38,.94,.55)' : NAT ? 'vec3(1.25,.95,.62)' : 'vec3(1.16,.98,.74)'},uCl.y)*(uCl.x*1.1*q*wh);c+=f.alb*S;dif+=f.alb*S;}else c=lightAll(f,max(v0.a,0.),Ef,irS(-f.N)*v1.rgb*o+fil(-f.N)*oF*fa*.7+gi,o*v1.a,rf,dif);dif-=/*end cloth*/gi*(f.alb*(1.-f.met)+f.tr*.8)*uFb;
 {float fe=1.-smoothstep(250.,400.,f.z);if(he){float nv=sat(dot(f.N,f.V)),fz=pow(1.-nv,uRi.z)*(1.-f.met)*smoothstep(.2,.5,f.ro);c+=f.alb*fz*ev(reflect(-f.V,f.N),.5)*o*v1.a*uRi.x+gold(f,max(abs(v0.a),uGe.w),uGe.x,true)*uGe.y;${REAL ? `/*look b: fibres and dust at the edge that the sun really grazes, only on the side of the sun and thin. Cloth has them, smooth plastic hardly, rubber and metal not*/{vec3 S=sunAt(f.P.y);float al=dot(f.alb,vec3(.3,.5,.2)),q=dot(normalize(f.N+f.G),uSunJ),s_=v0.a>0.?v0.a:-.6*v0.a;c+=mix(f.alb,vec3(al),.4)*vec3(dot(S,vec3(.45,.45,.1)))*vec3(1.38,.94,.55)*(uNb.y*.85*uSk.x*pow(1.-nv,3.4)*smoothstep(-.12,.40,q)*s_*(1.-f.met)*(cl_>0.?smoothstep(.08,.30,al):.35*smoothstep(.24,.42,al))*smoothstep(-.1,.5,-dot(f.V,uSun)));}` : ''}}else if(fe>0.&&dot(f.tr,f.tr)==0.)c+=gold(f,ga,uGw.z,false)*uGw.w*fe;}
 {float m=max(c.r,max(c.g,c.b));c*=min(1.,9./max(m,1e-4));}o0=vec4(c,1.);
 vec2 pv=vU-texelFetch(tG3,ivec2(gl_FragCoord.xy),0).xy;vec4 h=textureLod(tLp,pv,0.);bool ok=all(greaterThan(pv,vec2(0.)))&&all(lessThan(pv,vec2(1.)))&&abs(h.a-f.z)<.08*f.z;o1=vec4(mix(h.rgb,min(dif,vec3(60.)),ok?uAl:1.),f.z);}`, {...g, tAO:val(null), tGI:val(null), tV0:val(null), tV1:val(null), tRf:val(null), tLp:val(null), uAl:val(1), uGk:val(new T.Vector2(1, 5)), uNb:val(new T.Vector4(1, 1, 1, 0)), uAo:val(1.9), uFb:val(.6), uGs:val(.35), uSk:val(new T.Vector2(1.95, .9)), uSp:val(0), uOf:val(new T.Vector2(.9, .40)), uHe:val(new T.Vector2(.45, 1.12)), uRi:val(V3(.16, 0, 3.9)), uGe:val(new T.Vector4(.74, 2.6, .07, .05)), uGw:val(new T.Vector4(.58, .25, .78, 7.)), uCs:val(new T.Vector4(.96, .82, .85, 1)), uGl:val(new T.Vector2(.9, .45)), uGl2:val(.6), uGe2:val(.65), uSa:val(.8), uBl:val(V3(.80, .50, 1)), uCa:val(1.9), uCk:val(8), uFo:val(.8), uSf:val(0), /*cloth*/uCl:val(new T.Vector4(.72, .72, .8, .45)), uCm:val(new T.Vector4(.9, 1.6, .12, .85)), /*end cloth*/uRm:val(new T.Vector4(.045, .8, 3.2, .58)), uEw:val(1), uE1:val(V3(1.01, .975, .865)), uE2:val(V3(.94, .888, .785)), uCh:val(new T.Vector4(1.38, 1.04, .66, .7)), uCol:val(V3(1.4, .60, .12)), uBk:val(M4().makeTranslation(0, 1e4, 0))}, 2)
    this.taaM = fmat(OK+GB+`uniform sampler2D tC,tH;uniform float uB;vec3 tm(vec3 c){c=c/(1.+max(c.r,max(c.g,c.b)));return vec3(dot(c,vec3(.25,.5,.25)),(c.r-c.b)*.5,dot(c,vec3(-.25,.5,-.25)));}vec3 it(vec3 y){float t=y.x-y.z;vec3 c=max(vec3(t+y.y,y.x+y.z,t-y.y),0.);return c/max(1e-3,1.-max(c.r,max(c.g,c.b)));}
vec3 cat(vec2 u){vec2 p=u*uRes-.5,f=fract(p),i=floor(p)+.5;vec2 a=f*(-.5+f*(1.-.5*f)),b=1.+f*f*(-2.5+1.5*f),c=f*(.5+f*(2.-1.5*f)),d=f*f*(-.5+.5*f),m=b+c,k=i+c/m;vec2 q=(i-1.)/uRes,r=(i+2.)/uRes;k/=uRes;vec4 o=vec4(textureLod(tH,vec2(k.x,q.y),0.).rgb,1.)*(m.x*a.y)+vec4(textureLod(tH,vec2(q.x,k.y),0.).rgb,1.)*(a.x*m.y)+vec4(textureLod(tH,k,0.).rgb,1.)*(m.x*m.y)+vec4(textureLod(tH,vec2(r.x,k.y),0.).rgb,1.)*(d.x*m.y)+vec4(textureLod(tH,vec2(k.x,r.y),0.).rgb,1.)*(m.x*d.y);return max(o.rgb/o.a,0.);}
void main(){vec2 px=1./uRes;vec3 c=tm(okC(tC,vU)),m1=c,m2=c*c;float zm=textureLod(tG3,vU,0.).z;vec2 bo=vec2(0.);if(zm<=0.)zm=1e9;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){if(i==0&&j==0)continue;vec2 o=vec2(i,j)*px;vec3 q=tm(okC(tC,vU+o));m1+=q;m2+=q*q;float e=textureLod(tG3,vU+o,0.).z;if(e>0.&&e<zm){zm=e;bo=o;}}m1/=9.;m2=sqrt(max(vec3(0.),m2/9.-m1*m1))*1.35+1e-4;
 vec2 v;if(zm<1e8)v=textureLod(tG3,vU+bo,0.).xy;else{vec4 q=uPVP*vec4(uCam+ray(vU)*5e4,1.);v=vU-(q.xy/q.w*.5+.5);}vec2 pu=vU-v;vec3 H=tm(cat(pu)),d=H-m1;vec3 e=abs(d)/m2;float k=max(e.x,max(e.y,e.z));if(k>1.)H=m1+d/k;float b=mix(uB,.2,sat(length(v*uRes)*.02));if(textureLod(tG3,vU,0.).w>32768.)b=max(b,.32);if(any(lessThan(pu,vec2(0.)))||any(greaterThan(pu,vec2(1.))))b=1.;o0=vec4(it(mix(H,c,b)),1.);}`, {...g, tC:val(null), tH:val(null), uB:val(.1)})
    // film: every step is smeared along its own motion by a few steps (the shutter opens and closes softly), so that 16 to 32 steps give smooth motion blur without ghosts, although each step has other sky light. vtM: longest motion in blocks of 16 points, vnM: with the neighbours
    this.vtM = fmat(GB+`uniform float uVs;void main(){ivec2 b=ivec2(gl_FragCoord.xy)*16;vec2 v=vec2(0.);float l=-1.;for(int j=0;j<4;j++)for(int i=0;i<4;i++){ivec2 p=min(b+ivec2(i,j)*4+2,ivec2(uRes)-1);vec4 g=texelFetch(tG3,p,0);vec2 q=g.xy;if(g.z<=0.){vec2 u=(vec2(p)+.5)/uRes;vec4 a=uPVP*vec4(uCam+ray(u)*5e4,1.);q=u-(a.xy/a.w*.5+.5);}float m=dot(q*uRes,q*uRes);if(m>l){l=m;v=q;}}o0=vec4(v*uVs,0.,1.);}`, {...g, uVs:val(1)})
    this.vnM = fmat(`uniform sampler2D tC;void main(){ivec2 c=ivec2(gl_FragCoord.xy),z=textureSize(tC,0)-1;vec2 v=vec2(0.);float l=-1.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 q=texelFetch(tC,clamp(c+ivec2(i,j),ivec2(0),z),0).xy;float m=dot(q*uRes,q*uRes);if(m>l){l=m;v=q;}}o0=vec4(v,0.,1.);}`, {tC:val(null)})
    this.mbM = fmat(OK+GB+`uniform sampler2D tC,tV;uniform float uVs;vec3 gz(vec2 u){ivec2 p=clamp(ivec2(u*uRes),ivec2(0),ivec2(uRes)-1);vec4 g=texelFetch(tG3,p,0);if(g.z>0.)return vec3(g.xy*uVs*uRes,g.z);vec4 a=uPVP*vec4(uCam+ray(u)*5e4,1.);return vec3((u-(a.xy/a.w*.5+.5))*uVs*uRes,1e6);}
void main(){vec4 c=vec4(okC(tC,vU),1.);vec4 rn=ig4(gl_FragCoord.xy+31.);vec2 vm=texelFetch(tV,clamp(ivec2((gl_FragCoord.xy+(rn.xy-.5)*12.)/16.),ivec2(0),textureSize(tV,0)-1),0).xy*uRes;float L=length(vm);if(L<.7){o0=vec4(c.rgb,1.);return;}vm*=min(1.,140./L);L=min(L,140.);
 vec3 m=gz(vU);float lc=length(m.xy);int n=L>40.?11:L>14.?8:5;vec3 o=vec3(0.);for(int i=0;i<n;i++){float t=(float(i)+rn.z)/float(n)-.5,d=abs(t)*L;vec2 u=vU+vm*t/uRes;vec3 q=gz(u);bool k=q.z<=m.z*1.02&&length(q.xy)*.5+.5>=d||q.z>m.z*.98&&lc*.5+.5>=d;o+=k?okC(tC,u):c.rgb;}o0=vec4(min(o/float(n),vec3(900.)),1.);}`, {...g, tC:val(null), tV:val(null), uVs:val(1)})
    this.addM = fmat(OK+`uniform sampler2D tC;uniform float uW;void main(){vec3 c=min(max(okC(tC,vU),0.),vec3(250.));float w=uW*max(.12,1./(1.+max(max(c.r,max(c.g,c.b))-.6,0.)));o0=vec4(c*w,w);}`, {tC:val(null), uW:val(1)}); this.addM.blending = T.CustomBlending; this.addM.blendSrc = this.addM.blendDst = T.OneFactor; this.addM.transparent = true
    this.resM = fmat(`uniform sampler2D tC;void main(){vec4 c=textureLod(tC,vU,0.);o0=vec4(c.rgb/max(c.a,1e-6),1.);}`, {tC:val(null)})   // ends the sum: the steps are weighted (bright ones less), so that edges in front of the sky are smooth
    this.dnM = fmat(`uniform sampler2D tC;uniform vec2 uP;uniform float uK;void main(){vec3 o=vec3(0.);float w=0.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec3 c=min(textureLod(tC,vU+vec2(i,j)*uP,0.).rgb,vec3(60.));float k=(2.-abs(float(i)))*(2.-abs(float(j)));if(uK>0.)k/=1.+max(c.r,max(c.g,c.b));o+=c*k;w+=k;}o0=vec4(o/w,1.);}`, {tC:val(null), uP:val(new T.Vector2), uK:val(0)})
    this.upM = fmat(`uniform sampler2D tC,tL;uniform vec2 uP;void main(){vec3 o=vec3(0.);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)o+=textureLod(tL,vU+vec2(i,j)*uP,0.).rgb*(2.-abs(float(i)))*(2.-abs(float(j)))/16.;o0=vec4(mix(textureLod(tC,vU,0.).rgb,o,.62),1.);}`, {tC:val(null), tL:val(null), uP:val(new T.Vector2)})
    // local exposure: brightness of the surroundings, blurred without crossing strong edges
    this.leA = fmat(`uniform sampler2D tC;void main(){vec3 c=textureLod(tC,vU,0.).rgb;float l=log2(max(dot(c,vec3(.25,.6,.15)),1e-4));o0=vec4(l,l,0.,1.);}`, {tC:val(null)})
    this.leB = fmat(`uniform sampler2D tC;uniform vec2 uP;void main(){vec4 c=textureLod(tC,vU,0.);float o=0.,w=0.;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){vec4 q=textureLod(tC,vU+vec2(i,j)*uP,0.);float k=exp(-.22*float(i*i+j*j)-.55*(q.r-c.r)*(q.r-c.r));o+=q.r*k;w+=k;}o0=vec4(o/w,c.g,0.,1.);}`, {tC:val(null), uP:val(new T.Vector2)})
    // how much of the sun's disc is free: one number for the star
    this.sunM = fmat(`uniform sampler2D tC;uniform vec4 uSu;void main(){float s=0.;vec2 as=vec2(uRes.y/uRes.x,1.);if(uSu.z>0.)for(int i=0;i<40;i++){float f=(float(i)+.5)/40.,t=float(i)*2.3999;vec2 u=uSu.xy+as*uSu.w*sqrt(f)*vec2(cos(t),sin(t));if(any(lessThan(u,vec2(0.)))||any(greaterThan(u,vec2(1.))))continue;vec3 c=textureLod(tC,u,0.).rgb;s+=smoothstep(10.,40.,max(c.r,c.g));}o0=vec4(s/40.);}`, {tC:val(null), uSu:val(new T.Vector4)})
    // rays of the sun in the haze: how much bright sky near the sun can be seen along the line from the sun to this point. Posts, branches and blossoms in front of it cut them
    this.rayM = fmat(`uniform sampler2D tC;uniform vec4 uSu;void main(){o0=vec4(0.);if(uSu.z<=0.)return;vec2 as=vec2(uRes.x/uRes.y,1.),d=(vU-uSu.xy)*as;float L=length(d),s=0.,w=0.,R=min(L,.26);vec2 e=d/max(L,1e-4)/as;vec2 nz=ig4(gl_FragCoord.xy).xy;e=mat2(1.,(nz.y-.5)*.03,-(nz.y-.5)*.03,1.)*e;
 for(int i=0;i<36;i++){float r=R*(float(i)+nz.x)/36.;vec2 u=uSu.xy+e*r;float k=exp(-r*r/.016);w+=k;if(any(lessThan(u,vec2(0.)))||any(greaterThan(u,vec2(1.))))continue;vec3 c=textureLod(tC,u,0.).rgb;s+=k*smoothstep(.7,2.2,max(c.r,c.g));}vec2 ed=max(abs(uSu.xy-.5)-.5,0.);o0=vec4(s/w*exp(-L/.15)*(1.-smoothstep(0.,.12,max(ed.x,ed.y))));}`, {tC:val(null), uSu:this.sunM.uniforms.uSu})
    this.finM = fmat(`uniform sampler2D tC,tB,tE,tS,tW,tG3,tRy;uniform vec4 uRy;uniform float uEx,uFade,uShp,uCl,uSs;uniform vec4 uGr,uLo,uSu,uSt;uniform vec3 uSc;uniform vec4 uSh,uTo;uniform float uTs,uSh2,uHi,uGo,uWh,uSg,uSe,uSh3;uniform vec3 uSd;uniform vec3 uSn;uniform vec2 uRg;
void main(){vec2 q=vU-.5;float r=dot(q,q);vec3 s=textureLod(tC,vU,0.).rgb;
 if(uShp>0.){vec2 p=1./uRes;vec3 a=textureLod(tC,vU+vec2(p.x,0.),0.).rgb,b=textureLod(tC,vU-vec2(p.x,0.),0.).rgb,c=textureLod(tC,vU+vec2(0.,p.y),0.).rgb,d=textureLod(tC,vU-vec2(0.,p.y),0.).rgb;vec3 lo=min(s,min(min(a,b),min(c,d))),hi=max(s,max(max(a,b),max(c,d)));s=clamp(s+(s*4.-a-b-c-d)*uShp*.25,lo,hi);}
 float ll=log2(max(dot(s,vec3(.25,.6,.15)),1e-4)),bl=0.,bw=0.;ivec2 z=textureSize(tE,0);vec2 g=vU*vec2(z)-.5,gf=fract(g);ivec2 gi=ivec2(floor(g));for(int j=-1;j<3;j++)for(int i=-1;i<3;i++){vec4 e=texelFetch(tE,clamp(gi+ivec2(i,j),ivec2(0),z-1),0);vec2 h=max(2.-abs(vec2(i,j)-gf),0.);float k=h.x*h.y*(exp(-abs(e.g-ll)*uRg.x)+uRg.y)+1e-5;bl+=e.r*k;bw+=k;}bl/=bw;float dt=ll-bl;dt=dt>0.?min(dt,3.)*.7:max(dt,-4.);bl-=uLo.z;
 float gn=exp2(-(bl>0.?uLo.x:uLo.y)*bl+uCl*dt);
 vec3 bm=textureLod(tB,vU,0.).rgb;vec3 c=(mix(s,bm,uGr.x)+max(bm-1.6,0.)*uGr.y)*gn;
 c*=uEx*(1.-r*uLo.w);float y=dot(c,vec3(.2126,.7152,.0722));c=max(y+(c-y)*uGr.z,0.);
 // one curve for the brightest channel, the others keep their share of it: colours stay clean up into the lights. A little of the curve per channel (uTo.z) and a little white at the very top (uTo.w)
 float pk=max(c.r,max(c.g,c.b));c*=1.+uHi*smoothstep(.55,1.7,pk);pk=max(c.r,max(c.g,c.b));vec3 q3=pow(c/max(pk,1e-6),vec3(uTs+uGo*smoothstep(.45,1.3,pk)*smoothstep(0.,.25,(c.r-c.b)/max(pk,1e-3)))),pc=1.-pow(1.+pow(c/uTo.x,vec3(uTo.y))*.4,vec3(-2.5));float t1=1.-pow(1.+pow(pk/uTo.x,uTo.y)*.4,-2.5),t2=t1*t1;q3+=(1.-q3)*(mix(t2*t2*.29,t2*t2*t2*t2*.6,uWh)*smoothstep(.15,.75,q3.g));c=mix(t1*q3,pc,uTo.z);
 y=dot(c,vec3(.2126,.7152,.0722));c=mix(c,vec3(y),uSh2*smoothstep(.1,.6,(c.b-c.r)/max(c.b,1e-3)));c*=mix(uSh.rgb,vec3(1.),smoothstep(0.,uSh.a,y));   // the darkest places lean to blue
  if(uRy.w>0.){vec2 q=1./vec2(textureSize(tRy,0));float y=0.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)y+=textureLod(tRy,vU+vec2(i,j)*q*1.1,0.).r*(2.-abs(float(i)))*(2.-abs(float(j)))/16.;float z=texelFetch(tG3,ivec2(gl_FragCoord.xy),0).z;c=1.-(1.-min(c,1.))*exp(-uRy.rgb*(y*uRy.w*(z>0.?mix(.3,1.,smoothstep(3.,45.,z)):.8)));}
  float fr=texelFetch(tS,ivec2(0),0).r;if(fr>.001){vec2 d=(vU-uSu.xy)*vec2(uRes.x/uRes.y,1.);float l=length(d),a=0.;vec2 e=d/max(l,1e-5);
  if(l<.3)for(int i=0;i<18;i++){float k=float(i),t=(k+.35*sin(k*2.7))*.349066+.1;vec2 v=vec2(cos(t),sin(t));float b=dot(e,v);if(b<=0.)continue;float w=abs(e.x*v.y-e.y*v.x)*l,h=.5+.5*sin(k*4.3+1.),L=uSt.y*(.55+.55*h*h);a+=exp(-w*w/(7e-6+l*l*4.5e-5))*exp(-l/L)*(.45+.55*h);}a*=mix(1.,uSe,smoothstep(.45,.95,fr));   // rays of different length
  float g=smoothstep(0.,.65,fr);float zn=texelFetch(tG3,ivec2(gl_FragCoord.xy),0).z,ne=zn>0.?mix(.3,1.,smoothstep(20.,300.,zn)):1.;c*=mix(vec3(1.),uSn,.5*ne*exp(-l/.10)*pow(fr,.4));vec3 st=uSc*(uSt.x*a*g*mix(ne,1.,.5)+uSt.z*ne*exp(-l/uSt.w)*pow(fr,.4))+(uSd*exp(-l*l/uSs)*uSg+vec3(1.,.60,.22)*exp(-l/.03)*uSh3)*g*mix(ne,1.,.5);c=1.-(1.-min(c,1.))*exp(-st);}
 c=mix(12.92*c,1.055*pow(max(c,1e-6),vec3(1./2.4))-.055,step(.0031308,c));c+=(h21(gl_FragCoord.xy+mod(uF,97.)*3.7)-.5)/200.;o0=vec4(sat(c)*uFade,1.);}`, {tC:val(null), tB:val(null), tE:val(null), tS:val(null), tW:val(null), tG3:g.tG3, tRy:val(null), uRy:val(new T.Vector4(1, .38, .16, .75)), uEx:val(1), uFade:val(1), uShp:val(0), uCl:val(.12), uSe:val(.2), uSh3:val(.1), uSd:val(V3(1, .95, .84)), uSs:val(.0002), uGr:val(new T.Vector4(.02, .16, 1.04, 0)),   // veil of the blurred picture, glow of bright things, colour strength before the curve
      uTo:val(new T.Vector4(.635, 1.48, .12, .29)), uTs:val(1.12), uHi:val(1.1), uGo:val(.27), uWh:val(1), uSn:val(V3(1, .96, .9)), uSg:val(1.1), uSh2:val(.16), uSh:val(new T.Vector4(.92, .99, 1.12, .10)),   // the curve: brightness, contrast, share per channel, white at the top | colour strength | tint of the darkest tones, up to where | uSh2: how much colour blue things lose
      uLo:val(new T.Vector4(.06, .10, -1, .35)), uSu:this.sunM.uniforms.uSu, uSt:val(new T.Vector4(2., .062, .2, .10)), uSc:val(V3(1, .42, .14)), uRg:val(new T.Vector2(3, .006))})   // local exposure: how far bright and dark surroundings are pulled to the middle, the middle (log2), vignette | star: rays, length, glow
    // ---- sky maps (film)
    this.kt = [2048, 1536].map(n => { const t = new T.WebGLRenderTarget(n, n, {type:T.UnsignedByteType, format:T.RedFormat}); t.depthTexture = new T.DepthTexture(n, n, T.UnsignedIntType); t.depthTexture.minFilter = t.depthTexture.magFilter = T.NearestFilter; return t })
    this.kSets = {}; this.kc = new T.OrthographicCamera; this.sky3 = true; this.smear = true; this.live = .35; this.lens = .0012; this.focus = 0; this.sharp = .45; this.gi = .5; this.Q = 2; this.back0 = .15; this.edge0 = .25; this.sunD = SUN.clone()
    this.K = {fc:[.67, .76, .92], fcR:[.75, .765, .79], fw:.18, fwR:.18, me:1.52, meL:.25, meE:.5, lim:1.7, hb:.6, sf:.8, loop:.4, edge:4.2, sun:1.95, sunR:2.3, lift:1, la:[300, 345], lb:[503, 535], laz:-34, lel:17, lift2:1, sunT:1.4, pale:.12, fr:.08, fs:.45, cs:.55, fe:.3, gw:2, leE:-14, ew:.4, ry:.5, edE:-.07, ch:[1.5, .92, .46], chE:[1.5, 1.08, .55], paleT:.85, blE:.9, rim:.03, rimE:.05, rz:2.6, rzE:3.2, la2:[590, 645], lr:[415, 455], lc:[798, 834], lazR:-62, lelR:28, sunR2:1.8, laz2:-20, lel2:12, laz3:86}
  }
  // THE LIGHT ALONG THE RIDE. s = place of the bike (m). Called by main.js before every step. All numbers in P.K can be changed from the console
  mood(s) {
    if (NAT) return this.nat(s)
    const K = this.K, up = (a,b) => { const x = Math.min(1, Math.max(0, (s-a)/(b-a))); return x*x*(3-2*x) }, roof = up(372, 395)*(1-up(488, 510)), gate = 1-up(30, 62), tree = up(700, 735), wood = up(715, 745)*(1-up(812, 835)), ring = up(505, 525), loop = up(545, 562)*(1-up(618, 640)), last = up(786, 820), end = up(808, 838), old = up(652, 672)*(1-up(702, 722))
    this.exp = 1+.13*up(485, 520); U.uFw.value = K.fw+.45*up(680, 720)*(1-up(815, 840))+K.fwR*roof; this.gi = .5+.9*gate
    const b = (1+.65*wood+K.fr*roof+K.fs*old)*(1-K.loop*loop)*(1-K.fe*end), me = K.me+K.meL*loop+K.meE*last; U.uFd.value.w = b; for (const [i,k] of ['x', 'y', 'z'].entries()) U.uFc.value[k] = K.fc[i]+(K.fcR[i]-K.fc[i])*roof
    this.litM.uniforms.uHe.value.y = (1.12+.18*gate-.12*ring-.47*tree*(1-.45*up(812, 835)))*me/b; this.litM.uniforms.uRm.value.w = K.lim*(1+.9*(me/K.me-1)); this.litM.uniforms.uGe.value.y = K.edge*(1+K.edE*last); this.last = last; U.uHk.value.k0 = 1.55+2.25*gate
    // over the roofs the low sun is behind the crest: nothing there would throw a shadow. There the light on things comes from higher and more from the left than the sun in the sky
    const l = K.lift*up(...K.la)*(1-up(...K.lb)), l2 = K.lift2*up(...K.la2), r2 = up(...K.lr), sR = K.sunR+(K.sunR2-K.sunR)*r2, az = Math.atan2(SUN.x, -SUN.z)+(l*(K.laz+(K.lazR-K.laz)*r2)+l2*K.laz2+up(...K.lc)*K.laz3)*Math.PI/180, el = Math.asin(SUN.y)+(l*(K.lel+(K.lelR-K.lel)*r2)+l2*K.lel2+last*K.leE)*Math.PI/180; this.sunD.set(Math.sin(az)*Math.cos(el), Math.sin(el), -Math.cos(az)*Math.cos(el)); { const L = this.litM.uniforms; L.uSk.value.x = K.sun+(sR-K.sun)*l+(K.sunT-K.sun)*l2; L.uSp.value = K.pale*l+K.paleT*l2*(1-l); L.uBl.value.z = 1-K.blE*last; L.uGw.value.w = 7*(1+K.gw*last); L.uEw.value = 1+(K.ew-1)*end; this.finM.uniforms.uRy.value.w = .75*(1-K.ry*end); for (const [i,k] of ['x', 'y', 'z'].entries()) L.uCh.value[k] = K.ch[i]+(K.chE[i]-K.ch[i])*last; const c = 1-K.cs*old; L.uCs.value.set(.96*c, .82*c, .85*c, 1); L.uSf.value = K.sf*last; L.uRm.value.x = K.rim+(K.rimE-K.rim)*last; L.uRm.value.z = K.rz+(K.rzE-K.rz)*last }
  }
  // NATURAL LIGHT (?look=a and b): one sun from where it stands in the sky, the sky as the only second light, one exposure. All helper lights are zero. Numbers in P.N
  nat(s) {
    const up = (a,b) => { const x = Math.min(1, Math.max(0, (s-a)/(b-a))); return x*x*(3-2*x) }   // N.wood: under the giant tree the camera opens up like any camera does in the shade
    const N = this.N ||= {sun:2.5, graze:.9, pale:.85, gi:1, ao:1.5, exp:.49, wood:.42, sky:[1, 1, 1], sb:1.05, skin:1, to:[.62, 1.24, .25, .29], ts:1.05, hi:.25, lo:[0, 0, -1, .30], cl:.06, veil:.05, glow:.10, sat:1.32, ry:[1, .84, .60, .35], sc:[1, .86, .62], st:[1.2, .062, .2, .10], sh:[1, 1, 1, .1], sh2:.1, nb:[.20, 6, .2, 0], ...(REAL ? {sun:3.5, pale:.8, skin:.85, sb:.95, gate:.9, slope:.18, ring:.35, wood:.55, shade:.90, shade2:.60} : {})}
    const L = this.litM.uniforms, F = this.finM.uniforms; this.sunD.copy(SUN); this.last = 0; this.gi = N.gi; this.exp = N.exp*(1+N.wood*up(712, 742)*(1-up(800, 826)))*(REAL ? 1+N.gate*(1-up(12, 21))+N.slope*up(50, 72)*(1-up(150, 172))+N.ring*up(545, 575)*(1-up(704, 742)) : 1); if (REAL) { const k = (N.shade*up(552, 580)+N.shade2*up(636, 668))*(1-up(708, 742)); U.uFi.value.set(N.sky[0]*(1+1.10*k), N.sky[1]*(1+.95*k), N.sky[2]*(1+.72*k)).multiplyScalar(N.sb) } /*look b: inside the ring the open sky is the only light of the stones. Ends before the big tree*/ this.edge0 = 0; this.back0 = 0; if (this.natOn) { if (!this.natGo) return } else { this.natOn = true; this.irrM.uniforms.uTi.value.set(1, 1, 1, 1); this.irrM.uniforms.uTp.value.set(1, 0); this.fresh = true } this.natGo = false
    U.uFw.value = 0; U.uFd.value.w = 0; U.uFc.value.set(0, 0, 0); U.uHk.value.k0 = 0; U.uFi.value.set(...N.sky).multiplyScalar(N.sb); L.uSk.value.set(N.sun, N.graze); L.uSp.value = N.pale; L.uAo.value = N.ao; L.uGs.value = .8
    L.uHe.value.set(1, 0); L.uRi.value.x = 0; L.uGe.value.set(.74, 0, 0, 0); L.uGw.value.set(0, 0, .78, 0); L.uE1.value.set(1, 1, 1); L.uEw.value = 1; L.uBl.value.z = 0; L.uSf.value = 0; L.uRm.value.set(.03, 0, 0, 1e3); L.uCa.value = 1; L.uCl.value.set(N.sun*N.skin, N.pale, .8, .45); L.uCm.value.set(1, 0, .12, .85); L.uCs.value.set(.9, .6, 0, 1); L.uNb.value.set(...N.nb)
    F.uTo.value.set(...N.to); F.uTs.value = N.ts; F.uHi.value = N.hi; F.uGo.value = 0; F.uLo.value.set(...N.lo); F.uCl.value = N.cl; F.uGr.value.set(N.veil, N.glow, N.sat, 0); F.uRy.value.set(...N.ry); F.uSc.value.set(...N.sc); F.uSt.value.set(...N.st); F.uSh.value.set(...N.sh); F.uSh2.value = N.sh2; F.uSn.value.set(1, .98, .95)
  }
  pass(m,t,u={}) { for (const k in u) m.uniforms[k].value = u[k]; qm.material = m; this.r.setRenderTarget(t); this.r.render(qs, qc) }
  add(o,where='scene') { this[where].add(o); return o }
  size(w,h) {
    w |= 0; h |= 0; if (w === this.w && h === this.h) return; this.w = w; this.h = h; for (const t of this.all || []) t.dispose()
    const N = {minFilter:T.NearestFilter, magFilter:T.NearestFilter}
    this.G = this.LT(w, h, {count:4, depthBuffer:true, ...N}); const [a,b,c,d] = this.G.textures; a.type = c.type = T.UnsignedByteType; b.type = T.HalfFloatType; d.type = T.FloatType
    this.G.depthTexture = new T.DepthTexture(w, h, T.FloatType)
    this.rL = this.LT(w, h, {count:2}); this.rLp = this.LT(w, h, {count:2}); this.rV = this.LT(w, h, {count:2, ...N}); this.rR = this.LT(w, h, N)
    this.rC = this.LT(w, h, {depthBuffer:true}); this.rC.depthTexture = this.G.depthTexture; this.rAO = this.LT(w/2, h/2, {count:2}); this.h0 = this.LT(w, h); this.h1 = this.LT(w, h); this.acc = this.LT(w, h, {type:T.FloatType})
    this.B = []; for (let i = 0, x = w/2, y = h/2;i < 6;i++, x /= 2, y /= 2) this.B.push([this.LT(x, y), this.LT(x, y)])
    this.E = [this.LT(w/8, h/8), this.LT(w/8, h/8)]; this.rS = this.LT(1, 1, N); this.rY = this.LT(w/4, h/4); this.rM = this.LT(w, h, N); this.rT0 = this.LT(Math.ceil(w/16), Math.ceil(h/16), N); this.rT1 = this.LT(Math.ceil(w/16), Math.ceil(h/16), N)
    this.all = [this.G, this.rL, this.rLp, this.rV, this.rR, this.rC, this.rAO, this.h0, this.h1, this.acc, ...this.B.flat(), ...this.E, this.rS, this.rY, this.rM, this.rT0, this.rT1]
    this.g.tG0.value = a; this.g.tG1.value = b; this.g.tG2.value = c; this.g.tG3.value = d; Pipe.gz.value = d; U.uRes.value.set(w, h); this.sky?.size(w, h, this); this.fresh = true
  }
  // P.pf = {} turns on the stop watch: milliseconds of every part of a picture (slows everything down)
  mark(n) { const p = this.pf; if (!p) return; const g = this.r.getContext(), b = this.pfb ||= new Uint8Array(4), t = this.r.getRenderTarget(); this.r.setRenderTarget(this.pft ||= this.LT(1, 1, {type:T.UnsignedByteType})); this.r.clear(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, b); g.finish(); this.r.setRenderTarget(t); const now = performance.now(), i = this.r.info.render; if (n) { const q = p[n] ||= [0, 0, 0, 0]; q[0] += now-this.pf0; q[1]++; q[2] += i.triangles-this.pf1; q[3] += i.calls-this.pf2 } this.pf0 = now; this.pf1 = i.triangles; this.pf2 = i.calls }
  // live quality 0..3
  quality(q) { this.Q = q }
  // ---- depth pictures from the sun and from the sky
  gather() {
    const L = [], X = [], w = o => { if (!o.visible) return; if (o.isMesh) { if (o.material.userData?.depth && !o.userData.noShadow) L.push([o, o.material]); else X.push([o, o.layers.mask]) } for (const q of o.children) w(q) }; w(this.scene)
    for (const [o,m] of L) o.material = m.userData.depth; for (const [o] of X) o.layers.mask = 0; this.L = L; this.X = X
  }
  release() { for (const [o,m] of this.L) { o.material = m; o.layers.mask = 1 } for (const [o] of this.X.entries()) this.X[o][0].layers.mask = this.X[o][1] }
  depth(t,c,bit,sun) { const vp = M4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); for (const [o,m] of this.L) { m.userData.depth.uniforms.uVPS.value.copy(vp); let k = o.userData.casc ?? 15; const g = o.userData.ghost; if (g < 1 && sun && bit < 2 && U.uFm.value > .5 && ht((bit ? (this.k|0)>>1 : this.k|0)+1, 5) > g) k = 0; o.layers.mask = bit === 3 ? (k>>2&3 ? 1 : 0) : k>>bit&1 } this.r.setRenderTarget(t); this.r.clear(); this.r.render(this.scene, c); return vp }   // userData.casc: bit i = throws shadow in map i; userData.noShadow = never; userData.ghost 0..1 = only in so many steps of a film picture, near the rider: a shadow that comes softly
  frameOf(c,p,D,h,back,far,n) {   // orthographic camera that looks from direction D at p, moved in whole points
    const X = V3().crossVectors(Math.abs(D.y) > .98 ? V3(0, 0, 1) : V3(0, 1, 0), D).normalize(), Y = V3().crossVectors(D, X), tx = 2*h/n
    const j = U.uFm.value > .5 ? this.k|0 : 0, jx = j ? ht(j, 2)-.5 : 0, jy = j ? ht(j, 3)-.5 : 0   // film: every step has its points elsewhere
    const q = X.clone().multiplyScalar((Math.round(p.dot(X)/tx)+jx)*tx).addScaledVector(Y, (Math.round(p.dot(Y)/tx)+jy)*tx).addScaledVector(D, p.dot(D)+back)
    c.left = c.bottom = -h; c.right = c.top = h; c.near = .1; c.far = far; c.position.copy(q); c.up.copy(Y); c.lookAt(q.clone().sub(D)); c.updateMatrixWorld(); c.updateProjectionMatrix(); return [X,Y,tx]
  }
  shadows(which) {
    const f = this.cam.getWorldDirection(V3()), p0 = U.uCam.value, S = U.uSunJ.value
    this.sh.forEach((k,i) => {
      if (!(which>>i&1)) return; const [,,tx] = this.frameOf(k.c, p0.clone().addScaledVector(f, k.h*.72), S, k.h, k.d, 2*k.d, k.n), vp = this.depth(k.t, k.c, i, true), b = [.012, .05, .25, 1.2][i]/(2*k.d)
      const m = i < 3 ? U.uSM.value[i] : U.uSM3.value; m.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5-b, 0, 0, 0, 1).multiply(vp); if (i < 3) U.uST.value.setComponent(i, tx)
      this.mark('sun'+i)
    })
  }
  // the directions of the sky a film picture of n steps looks into: three sets (near box every step, middle and wide box in turns), more of them where the sky is bright
  kset(n) {
    if (this.kSets[n]) return this.kSets[n]
    const r = this.r, W = 32, H = 16
    if (!this.kE) { const t = this.LT(W, H, {type:T.FloatType}); this.pass(fmat('void main(){o0=vec4(textureLod(tEnv,vU,4.).rgb,1.);}'), t); this.kE = new Float32Array(W*H*4); r.readRenderTargetPixels(t, 0, 0, W, H, this.kE); t.dispose() }
    const E = this.kE, p = new Float32Array(W*H); let sum = 0, a = 0; for (let y = 0;y < H;y++) for (let x = 0;x < W;x++) { const i = y*W+x, c = Math.cos(((y+.5)/H-.5)*Math.PI), l = E[i*4]*.3+E[i*4+1]*.5+E[i*4+2]*.2; p[i] = l; sum += l*c; a += c } const av = sum/a; let P = 0
    for (let y = 0;y < H;y++) for (let x = 0;x < W;x++) { const i = y*W+x; p[i] = (.45+.55*Math.min(4, p[i]/av))*Math.cos(((y+.5)/H-.5)*Math.PI)*(y < H/2 ? .55 : 1); P += p[i] }
    const make = (m,row) => { const o = []; for (let j = 0;j < m;j++) { let u = (j+.5)/m*P; const v = (ht(j+1, 2)+row*.37)%1; let y = 0, q = 0
      for (;y < H-1;y++) { let R = 0; for (let x = 0;x < W;x++) R += p[y*W+x]; if (u < R) { q = u/R; break } u -= R; q = .999 }
      let R = 0; for (let x = 0;x < W;x++) R += p[y*W+x]; let z = v*R, x = 0; for (;x < W-1;x++) { if (z < p[y*W+x]) break; z -= p[y*W+x] }
      const az = ((x+Math.min(1, z/p[y*W+x]))/W-.5)*2*Math.PI, el = ((y+q)/H-.5)*Math.PI, i = y*W+x, pd = p[i]/Math.cos(((y+.5)/H-.5)*Math.PI)
      o.push({D:V3(Math.cos(el)*Math.cos(az), Math.sin(el), Math.cos(el)*Math.sin(az)), W:[E[i*4]/pd, E[i*4+1]/pd, E[i*4+2]/pd], row, w:pd*a/P}) }
      // order: jump around so that neighbours in time are far apart
      const g = [], st = Math.max(1, Math.round(m*.618)|1); const seen = new Set; let k = 0; while (g.length < m) { while (seen.has(k%m)) k++; seen.add(k%m); g.push(o[k%m]); k += st } return g }
    const nb = n>>1, sets = [make(n, 0), make(Math.max(1, n-nb), 1), make(Math.max(1, nb), 2)]
    const t = this.LT(64, 192, {type:T.FloatType}), ds = sets.flat(), m = fmat(`uniform vec4 uA[${ds.length}],uB[${ds.length}];void main(){float y=vU.y*6.,row=floor(y);bool sp=row>2.;if(sp)row-=3.;vec3 n=uvDir(vec2(vU.x,fract(y))),s=vec3(0.);for(int i=0;i<${ds.length};i++)if(uB[i].w==row){float c=max(0.,dot(n,uA[i].xyz));s+=(sp?c*c*c*c:c)*uB[i].rgb;}o0=vec4(s,1.);}`, {uA:val(ds.map(d => new T.Vector4(...d.D, 0))), uB:val(ds.map(d => new T.Vector4(...d.W, d.row)))}); this.pass(m, t)
    return this.kSets[n] = {sets, t}
  }
  skyMaps() {
    const n = this.n, k = this.k-1, S = this.kset(n), u = this.visM.uniforms, f = this.cam.getWorldDirection(V3()), p0 = U.uCam.value, B = this.sky3R || [[6.5, 5, 70], [28, 22, 140], [150, 110, 420]]
    B.forEach(([r,d],i) => { const p = p0.clone().addScaledVector(f, d); u.uKR.value[i].set(p.x, p.y, p.z, r) })
    const use = [S.sets[0][k%S.sets[0].length], k%2 ? S.sets[2][(k>>1)%S.sets[2].length] : S.sets[1][(k>>1)%S.sets[1].length]]
    use.forEach((d,i) => { const [r,,back] = B[d.row], c = u.uKR.value[d.row], q = this.kt[i], [X,Y,tx] = this.frameOf(this.kc, V3(c.x, c.y, c.z), d.D, r*1.02, back, back+r*1.3, q.width), vp = this.depth(q, this.kc, d.row); this.mark('sky'+d.row)
      u.uKM.value[i].set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(vp); u.uKC.value[i].set(c.x, c.y, c.z, r*1.02); u.uKX.value[i].set(X.x, X.y, X.z, tx); u.uKY.value[i].set(Y.x, Y.y, Y.z, back+r*1.3-.1); u.uKD.value[i].set(d.D.x, d.D.y, d.D.z, Math.min(.5, .62*Math.sqrt(4/S.sets[d.row].length/d.w))); u.uKW.value[i].set(...d.W, d.row) })
    u.tK0.value = this.kt[0].depthTexture; u.tK1.value = this.kt[1].depthTexture; u.tKN.value = S.t.texture; u.uKB.value.set(1, n)
  }
  // live: one map from straight above (every 6th picture, without the bike) says how much of the sky the gates, trees and rocks take away
  skyLive() {
    const u = this.visM.uniforms, r = 34, back = 90, q = this.kt[1], f = this.cam.getWorldDirection(V3()); f.y = 0; f.normalize(); const p = U.uCam.value.clone().addScaledVector(f, r*.6), D = V3(.12, 1, .07).normalize(), H = this.L.filter(([o]) => o.userData.hero); H.forEach(([o]) => { o.visible = false })
    const [X,Y,tx] = this.frameOf(this.kc, p, D, r*1.02, back, back+70, q.width), vp = this.depth(q, this.kc, 1); H.forEach(([o]) => { o.visible = true }); this.mark('skyLive'); this.liveMap = true
    u.uKM.value[0].set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(vp); u.uKC.value[0].set(p.x, p.y, p.z, r*1.02); u.uKX.value[0].set(X.x, X.y, X.z, tx); u.uKY.value[0].set(Y.x, Y.y, Y.z, back+70-.1); u.uKD.value[0].set(D.x, D.y, D.z, .5); u.tK0.value = q.depthTexture
  }
  // one picture of the scene into this.rC. jx,jy = shift inside the pixel (-.5..5); lx,ly = shift on the lens in metres
  draw(jx,jy,lx=0,ly=0) {
    const r = this.r, c = this.cam, film = U.uFm.value > .5; this.frame++; U.uF.value = this.frame; U.uStepT.value = this.fresh || this.lastT === undefined ? 1e-4 : Math.max(1e-6, U.uT.value-this.lastT); this.lastT = U.uT.value
    const c0 = c.position.clone(); c.updateMatrixWorld(); c.updateProjectionMatrix(); const pj = c.projectionMatrix.clone()
    const vp = M4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); if (this.fresh) this.pvp = vp.clone(); U.uPVP.value.copy(this.pvp); this.pvp = vp.clone()
    if (lx || ly) { const F = this.focus || Math.max(1, Math.hypot(U.uBike.value.x-c0.x, U.uBike.value.y+1-c0.y, U.uBike.value.z-c0.z)), e = c.matrixWorld.elements; c.position.x += e[0]*lx+e[4]*ly; c.position.y += e[1]*lx+e[5]*ly; c.position.z += e[2]*lx+e[6]*ly; c.updateMatrixWorld(); c.projectionMatrix.elements[8] -= c.projectionMatrix.elements[0]*lx/F; c.projectionMatrix.elements[9] -= c.projectionMatrix.elements[5]*ly/F }
    for (const s of [this.scene, this.far, this.fx]) s.updateMatrixWorld()
    U.uCam.value.setFromMatrixPosition(c.matrixWorld); U.uPx.value = 2*Math.tan(c.fov*Math.PI/360)/this.h; U.uVP.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)
    c.projectionMatrix.elements[8] += jx*2/this.w; c.projectionMatrix.elements[9] += jy*2/this.h; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); U.uJit.value.set(jx, jy)
    U.uIVP.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).invert()
    { const e = c.matrixWorld.elements, l = Math.hypot(e[8], e[10], .25), bx = e[8]/l, bz = e[10]/l, k = Math.hypot(bx, bz)+1e-6, rx = bz/k, rz = -bx/k, q = -1.7*(SUN.x*rx+SUN.z*rz), x = bx+rx*q, z = bz+rz*q, m = Math.hypot(x, z)+1e-6, y = .5; U.uFd.value.set(x/m/Math.hypot(1, y), y/Math.hypot(1, y), z/m/Math.hypot(1, y), U.uFd.value.w) 
      const sr = SUN.x*rx+SUN.z*rz, side = Math.max(-1, Math.min(1, sr*4)), ah = Math.max(0, Math.min(1, .5-1.5*(SUN.x*bx+SUN.z*bz))), v = V3(rx*side+bx*.30+SUN.x*.3, .42, rz*side+bz*.30+SUN.z*.3).normalize(); U.uHk.value.set(v.x, v.y, v.z, U.uHk.value.k0*ah*Math.min(1, Math.abs(sr*4))); U.uHb.value.set(bx+rx*side*this.K.hb, .38, bz+rz*side*this.K.hb).normalize() }   // from behind the camera, on the side away from the sun, 27 degrees high
    for (const s of [this.scene, this.far, this.fx]) s.traverseVisible(o => { if (o.isMesh && o.onBeforeRender !== hook && (o.material.userData?.core || o.material.userData?.fx)) { o.onBeforeRender = hook; for (let q = o;q && !o.userData.hero;q = q.parent) if (q.name === 'rider' || q.name === 'bike') o.userData.hero = 1 } })
    if (this.sky && (this.fresh || !this.envDone)) { this.sky.env(this); this.pass(this.irrM, this.rIrr, {tEnv:this.rEnv.texture}); U.tEnv.value = this.rEnv.texture; U.tIrr.value = this.rIrr.texture; this.envDone = true; this.kE = null; for (const k in this.kSets) this.kSets[k].t.dispose(); this.kSets = {} }
    if (film && this.sky3 && this.n > 3) this.kset(this.n)
    // depth from the sun: near map always, the wider ones in turns
    this.mark(); this.gather(); const k = film ? this.k-1 : this.frame; this.shadows(this.fresh ? 15 : film ? 1|(k%2 ? 4 : 2)|(k ? 0 : 8) : (this.Q > 2 || k%2 ? 1 : 0)|[2, 0, 4, 0][k%4]|(k%32 ? 0 : 8))
    if (film && this.sky3 && this.n > 3) this.skyMaps(); else { const up = !film && this.sky3 && this.Q > 0; if (up && (this.fresh || !this.liveMap || k%6 === 3)) this.skyLive(); if (!up) this.liveMap = false; this.visM.uniforms.uKB.value.set(0, up ? 2 : 1) } if (film) this.liveMap = false; this.release()
    FR = this.fresh; r.setRenderTarget(this.G); r.setClearColor(0, 0); r.clear()
    if (this.far.children.length) { const q = this.farCam; q.copy(c); q.near = 200; q.far = 2e5; q.updateProjectionMatrix(); q.projectionMatrix.elements[8] = c.projectionMatrix.elements[8]; q.projectionMatrix.elements[9] = c.projectionMatrix.elements[9]; r.render(this.far, q); r.clearDepth() }
    r.render(this.scene, c); this.mark('gbuffer')
    const lp = this.rL.textures[1]; [this.rL, this.rLp] = [this.rLp, this.rL]; if (this.fresh) { r.setRenderTarget(this.rLp); r.clear() }
    this.pass(this.visM, this.rV); this.mark('vis')
    const g = this.giM.uniforms, R0 = this.visM.uniforms.uKR.value[0], on = this.visM.uniforms.uKB.value.x > 0; g.uHs.value.set(this.frame%64, this.frame%53); if (on) g.uKB.value.set(R0.w, R0.x, R0.y, R0.z); else g.uKB.value.set(0, 0, 0, 0); g.uN.value = film ? 2 : [0, 1, 1, 2][this.Q]
    this.pass(this.giM, this.rAO, {tLp:lp})
    this.mark('gi'); if (film || this.Q > 1) this.pass(this.refM, this.rR, {tLp:lp}); else { r.setRenderTarget(this.rR); r.clear() }
    { const u = this.litM.uniforms, g = Math.max(0, Math.min(1, (U.uHk.value.k0-1.55)/2.25)), v = U.uBike.value.w; u.uGw.value.x = .58*(1+this.back0*g*Math.max(0, Math.min(1, (20-v)/8))); u.uGe.value.w = this.edge0+g*.16+.45*g*Math.max(0, Math.min(1, (17-v)/8))+.85*(this.last || 0)+.5*Math.max(0, Math.min(1, ((globalThis.G?.ride?.r.s ?? 0)-160)/12, (236-(globalThis.G?.ride?.r.s ?? 0))/10)) }   // at the start he stands under the blossoms: the sun comes through them in spots, so his edge glows there too
    if (!this.bk?.parent) this.bk = this.scene.getObjectByName('bike'); if (this.bk) this.litM.uniforms.uBk.value.copy(this.bk.matrixWorld).invert()
    this.mark('ref'); this.litM.uniforms.uGk.value.set(this.gi, film ? 7 : 5)
    this.pass(this.litM, this.rL, {tAO:this.rAO.textures[0], tGI:this.rAO.textures[1], tV0:this.rV.textures[0], tV1:this.rV.textures[1], tRf:this.rR.texture, tLp:lp, uAl:film ? .12 : .15})
    this.mark('light'); if (this.sky) this.sky.render(this, this.rL, this.rC); else this.pass(this.copyM ||= fmat('uniform sampler2D tC;void main(){o0=textureLod(tC,vU,0.);}', {tC:val(null)}), this.rC, {tC:this.rL.texture})
    this.mark('air'); if (this.fx.children.length) { r.setRenderTarget(this.rC); r.render(this.fx, c) }
    for (const s of [this.scene, this.far]) s.traverseVisible(o => { if (o.isMesh) (o.userData.pw || (o.userData.pw = M4())).copy(o.matrixWorld) })
    this.mark('fx'); c.position.copy(c0); c.updateMatrixWorld(); c.projectionMatrix.copy(pj); c.projectionMatrixInverse.copy(pj).invert(); this.fresh = false
  }
  post(src,out=null) {
    let s = src; this.B.forEach(([d],i) => { this.dnM.uniforms.uP.value.set(1/s.width, 1/s.height); this.pass(this.dnM, d, {tC:s.texture, uK:i ? 0 : 1}); s = d })
    // local exposure
    this.pass(this.leA, this.E[0], {tC:this.B[2][0].texture}); for (let i = 0;i < 4;i++) { this.leB.uniforms.uP.value.set((1<<i)/this.E[0].width, (1<<i)/this.E[0].height); this.pass(this.leB, this.E[1], {tC:this.E[0].texture}); this.E.reverse() }
    // where is the sun in the picture
    const q = new T.Vector4(U.uCam.value.x+SUN.x*5e4, U.uCam.value.y+SUN.y*5e4, U.uCam.value.z+SUN.z*5e4, 1).applyMatrix4(this.pvp); this.sunM.uniforms.uSu.value.set(q.x/q.w*.5+.5, q.y/q.w*.5+.5, q.w > 0 ? 1 : 0, .0135/(2*Math.tan(this.cam.fov*Math.PI/360))); this.pass(this.sunM, this.rS, {tC:this.B[0][0].texture}); this.pass(this.rayM, this.rY, {tC:this.B[1][0].texture})
    for (let i = 4;i >= 0;i--) { this.upM.uniforms.uP.value.set(1/s.width, 1/s.height); this.pass(this.upM, this.B[i][1], {tC:this.B[i][0].texture, tL:s.texture}); s = this.B[i][1] }
    this.pass(this.finM, out, {tC:src.texture, tB:s.texture, tE:this.E[0].texture, tS:this.rS.texture, tRy:this.rY.texture, uEx:this.exp, uShp:U.uFm.value > .5 ? this.sharp : .5})
  }
  // before the start: builds all programs side by side and sends all geometry and pictures to the card once, also what is still hidden, so that nothing stops the game later
  async warm() {
    const r = this.r, J = [], M = [], all = [this.scene, this.far, this.fx], job = (s,t) => { r.setRenderTarget(t); J.push(r.compileAsync(s, this.cam)) }
    all.forEach(s => s.traverse(o => { if (o.isMesh) M.push(o) })); const V = []; all.forEach(s => s.traverse(o => V.push([o, o.visible, o.frustumCulled])))
    job(this.scene, this.G); job(this.far, this.G); job(this.fx, this.rC)
    const old = M.map(o => o.material); M.forEach(o => { const d = o.material.userData?.depth; if (d && !o.userData.noShadow) o.material = d }); job(this.scene, this.sh[0].t); M.forEach((o,i) => { o.material = old[i] })
    const full = new T.Scene, end = new T.Scene; for (const m of new Set([...Object.values(this), ...Object.values(this.sky || {})])) if (m?.isShaderMaterial) (m === this.finM ? end : full).add(new T.Mesh(qm.geometry, m)); job(full, this.rC); job(end, null)
    r.setRenderTarget(null); await Promise.all(J)
    try { const X = new Set; for (const m of new Set(old)) for (const k in m.uniforms || {}) { const t = m.uniforms[k].value; if (t?.isTexture && !t.isRenderTargetTexture && !t.isDepthTexture && t.image) X.add(t) } for (const t of X) r.initTexture(t)
      for (const [o] of V) { o.visible = true; o.frustumCulled = false } this.fresh = true; this.render() } catch (e) { console.warn('warm', e.message) }
    for (const [o,v,f] of V) { o.visible = v; o.frustumCulled = f } this.fresh = true
  }
  // live: one picture, smoothed with the ones before
  render() {
    const n = this.frame%16+1; U.uFm.value = 0; U.uSub.value = 0; U.uSunJ.value.copy(this.sunD); const fr = this.fresh; this.draw(ht(n, 2)-.5, ht(n, 3)-.5)
    this.pass(this.taaM, this.h1, {tC:this.rC.texture, tH:this.h0.texture, uB:fr ? 1 : .1}); [this.h0, this.h1] = [this.h1, this.h0]; let out = this.h0
    if (this.smear && this.Q > 0 && !fr) { const vs = this.live; this.pass(this.vtM, this.rT0, {uVs:vs}); this.pass(this.vnM, this.rT1, {tC:this.rT0.texture}); this.pass(this.mbM, this.rM, {tC:out.texture, tV:this.rT1.texture, uVs:vs}); out = this.rM }   // a little motion blur
    this.post(out)
  }
  // film: call begin(), then step() n times (move the game a little before each), then end()
  begin(n) { this.n = n; this.k = 0; U.uFm.value = 1; const r = this.r; r.setRenderTarget(this.acc); r.setClearColor(0, 0); r.clear() }
  step() {
    const k = this.k++, n = this.n; U.uSub.value = k; U.uFm.value = 1; this.frame = 300+k   // the same noise in every picture of the film: what is still stands still
    // the sun is a disc: every step looks at another point of it, so shadows get soft with distance
    const a = 2*Math.PI*ht(k+1, 5), d = Math.sqrt(ht(k+1, 7))*.0075, sx = V3().crossVectors(V3(0, 1, 0), this.sunD).normalize(), sy = V3().crossVectors(this.sunD, sx); U.uSunJ.value.copy(this.sunD).addScaledVector(sx, Math.cos(a)*d).addScaledVector(sy, Math.sin(a)*d).normalize()
    // so is the lens: things near the camera and far behind the bike melt a little
    const fr = this.fresh, la = 2.399963*k+.7, lr = Math.sqrt((k+.5)/n)*this.lens
    this.draw((ht(k+1, 2)-.5)*1.1, (ht(k+1, 3)-.5)*1.1, Math.cos(la)*lr, Math.sin(la)*lr); let out = this.rC
    if (this.smear) { const e = U.uStepT.value; if (k === 1) this.dtS = e; const vs = (fr ? 0 : this.dtS ? Math.min(1, this.dtS/e) : k ? 1 : 0); this.pass(this.vtM, this.rT0, {uVs:vs}); this.pass(this.vnM, this.rT1, {tC:this.rT0.texture}); this.pass(this.mbM, this.rM, {tC:this.rC.texture, tV:this.rT1.texture, uVs:vs}); out = this.rM }
    this.pass(this.addM, this.acc, {tC:out.texture, uW:1/n}); this.mark('smear')
  }
  end() { this.pass(this.resM, this.h1, {tC:this.acc.texture}); this.post(this.h1); U.uFm.value = 0 }
}
const V4s = n => Array.from({length:n}, () => new T.Vector4)
export const ht = (i,b) => { let f = 1, s = 0; while (i > 0) { f /= b; s += f*(i%b); i = Math.floor(i/b) } return s }
