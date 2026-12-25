// One physically based surface shader for the whole train, inside and out.
import * as THREE from 'three'
import {NOISE} from './glsl.js'
export const BAY=2.15, NB=8, LAMP=[1.17,1.36], DOME=2.5, TANF=2.246
export const U={
  uWorld:{value:new THREE.Matrix4()},uMoon:{value:new THREE.Vector3(.35,.42,.84).normalize()},uMoonC:{value:new THREE.Color(.36,.55,1.).multiplyScalar(1.5)},
  tMoon:{value:null},uMoonM:{value:new THREE.Matrix4()},uMoonP:{value:new THREE.Vector4(1/2048,20,.0012,60)},
  tLamp:{value:null},tG0:{value:null},tG1:{value:null},tG2:{value:null},uGmin:{value:new THREE.Vector3()},uGsz:{value:new THREE.Vector3(1,1,1)},uGI:{value:0},
  uSub:{value:0},uLens:{value:new THREE.Vector2(3,0)},uMode:{value:0},uTime:{value:0},uLampI:{value:1},uSkyA:{value:new THREE.Color(.05,.085,.17)},uSkyB:{value:new THREE.Color(.05,.075,.13)},uAurC:{value:new THREE.Color(.038,.088,.096)},uAurD:{value:new THREE.Vector3(.25,.62,.74).normalize()},
  uGlow:{value:new THREE.Vector4(0,0,0,0)},uBoxLo:{value:new THREE.Vector3(-8.65,0,-1.62)},uBoxHi:{value:new THREE.Vector3(8.65,2.66,1.62)}
}
export const COMMON=`
uniform mat4 uWorld;uniform vec3 uBoxLo,uBoxHi;uniform vec3 uMoon,uMoonC,uSkyA,uSkyB;uniform sampler2D tMoon,tLamp;uniform mat4 uMoonM;uniform vec4 uMoonP;
uniform highp sampler3D tG0,tG1,tG2;uniform vec3 uGmin,uGsz;uniform float uGI,uSub,uMode,uTime,uLampI;
#define BAY ${BAY.toFixed(3)}
#define NB ${NB}.
#define TANF ${TANF}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
vec2 rnd(float k){vec2 p=gl_FragCoord.xy;return fract(vec2(ign(p+k*37.31),ign(p.yx+k*61.7+11.))+(uSub+k*.37)*vec2(.7548776662,.5698402909));}
vec2 vogel(float i,float n,float a){float r=sqrt((i+.5)/n),t=i*2.39996323+a;return r*vec2(cos(t),sin(t));}
float moonSh(vec3 P,vec3 N,float soft){
 vec4 q=uMoonM*vec4(P+N*uMoonP.w*.001,1.);vec3 c=q.xyz/q.w*.5+.5;if(any(lessThan(c.xy,vec2(.002)))||any(greaterThan(c.xy,vec2(.998)))||c.z>1.)return 1.;
 vec2 r=rnd(3.);float a=r.x*TAU,s=0.;for(float i=0.;i<6.;i++){vec2 o=vogel(i,6.,a)*soft*uMoonP.x;s+=step(c.z-uMoonP.z,textureLod(tMoon,c.xy+o,0.).r);}return s/6.;}
float lampSh(vec3 L,float tile,float size){
 float y=max(-L.y,.01);vec2 q=vec2(L.x,-L.z)/(y*TANF);if(max(abs(q.x),abs(q.y))>.985)return 1.;
 float d=length(L);vec2 base=vec2(mod(tile,6.),floor(tile/6.));vec2 r=rnd(tile*.31+5.);float a=r.x*TAU;float bl=0.,bn=0.;
 for(float i=0.;i<5.;i++){vec2 o=vogel(i,5.,a)*size*.9/(TANF*.35);vec2 uv=(base+clamp((q+o)*.5+.5,.003,.997))/vec2(6.,4.);float z=textureLod(tLamp,uv,0.).r;if(z<d-.02){bl+=z;bn++;}}
 if(bn<.5)return 1.;bl/=bn;float w=size*(d-bl)/bl/(y*TANF);w=clamp(w,.0025,.12);float s=0.;
 for(float i=0.;i<6.;i++){vec2 o=vogel(i,6.,a+1.)*w;vec2 uv=(base+clamp((q+o)*.5+.5,.003,.997))/vec2(6.,4.);s+=step(d-.018,textureLod(tLamp,uv,0.).r);}return s/6.;}
vec3 giE(vec3 P,vec3 N){vec3 q=(P+N*.1-uGmin)/uGsz;vec2 h=.5/vec2(textureSize(tG0,0).yz);q.yz=clamp(q.yz,h,1.-h);vec4 r=texture(tG0,q),g=texture(tG1,q),b=texture(tG2,q);vec4 n=vec4(1.,N);return max(vec3(dot(r,n),dot(g,n),dot(b,n)),0.)*uGI;}
const vec3 WARM=vec3(1.,.64,.33);
`
const DINING=`vec3 interior(vec3 P){vec3 s=vec3(0);
 float b0=floor(P.x/BAY+NB*.5);
 for(float k=-1.;k<=1.;k++){float b=b0+k;if(b<0.||b>NB-1.)continue;float x=(b+.5-NB*.5)*BAY;
  for(float z=-1.;z<=1.;z+=2.){
   vec3 c=vec3(x,${LAMP[0]},z*${LAMP[1]});vec3 L=c-P;float d2=dot(L,L),d=sqrt(d2);vec3 l=L/d;
   if(l.y>.36){float cone=smoothstep(.36,.62,l.y);s+=brdf(l)*WARM*cone*lampSh(-L,b*2.+(z>0.?1.:0.),.035)*(2.1/(d2+.004));}
   vec3 c2=c+vec3(0,.1,0);L=c2-P;d2=dot(L,L);l=L*inversesqrt(d2);if(l.y<-.3)s+=brdf(l)*WARM*smoothstep(.3,.7,-l.y)*(.75/(d2+.02));
   // glow of the silk shade itself
   L=c+vec3(0,.04,0)-P;d2=dot(L,L);l=L*inversesqrt(d2);s+=brdf(l)*WARM*vec3(1.,.9,.72)*(.16/(d2+.02))*smoothstep(1.6,.6,sqrt(d2));
   // sconce on the pillar to the right of the bay
   c=vec3(x+BAY*.5,1.78,z*1.47);L=c-P;d2=dot(L,L);l=L*inversesqrt(d2);s+=brdf(l)*WARM*(.2/(d2+.012))*smoothstep(1.9,.5,sqrt(d2));
  }
  vec3 c=vec3(x,${DOME},0.);vec3 L=c-P;float d2=dot(L,L);vec3 l=L*inversesqrt(d2);s+=brdf(l)*WARM*vec3(1.,.96,.86)*smoothstep(-.05,.4,l.y)*lampSh(-L,16.+b,.11)*(1.05/(d2+.03));
 }
 return s*uLampI;}
vec3 amb(vec3 P,vec3 N){return giE(P,N);}
float moonK(vec3 P){return 1.;}
`
const VERT=`
out vec3 vP,vN,vO;out vec2 vUv;out float vId;
uniform float uFlag,uTime;
uniform vec2 uLens;
void main(){vec4 p=vec4(position,1.);vec3 n=normal;vId=0.;vO=position;PREDEF
#ifdef USE_INSTANCING
 vId=fract(dot(instanceMatrix[3].xyz,vec3(1.37,7.91,3.17)));mat3 m=mat3(instanceMatrix);n/=vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]));n=m*n;p=instanceMatrix*p;
#endif
 DEFORM
 vec4 w=modelMatrix*p;vP=w.xyz;vN=normalize(mat3(modelMatrix)*n);vUv=uv;gl_Position=projectionMatrix*viewMatrix*w;}`
const FRAG=`precision highp float;precision highp sampler3D;
in vec3 vP,vN,vO;in vec2 vUv;in float vId;
layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;layout(location=2) out vec4 o2;layout(location=3) out vec4 o3;
uniform vec3 uCol,uSheen,uEm,uAurC,uAurD;uniform float uR,uMt,uIn,uBump,uTr,uF0;uniform sampler2D tA,tB;uniform vec2 uTile;
${NOISE}${COMMON}
vec3 gN,gV,gA,gF;float ga,gNV,gMt;vec3 gD,gTrans;
vec3 brdf(vec3 L){float nl=dot(gN,L);vec3 tr=uTr*gA*sat(-nl*.8+.2)/PI;if(nl<=0.)return tr;vec3 H=normalize(L+gV);float nh=sat(dot(gN,H)),vh=sat(dot(gV,H)),a2=ga*ga;
 float d=nh*nh*(a2-1.)+1.;float D=a2/(PI*d*d);float k=ga*.5;float G=.25/((gNV*(1.-k)+k)*(nl*(1.-k)+k));vec3 F=gF+(1.-gF)*pow(1.-vh,5.);
 vec3 c=gA*(1.-gMt)/PI+min(D*G,60.)*F;
 float sh=sqrt(max(1.-nh*nh,0.));c+=uSheen*(2.+1./.32)*pow(sh,1./.32)/(TAU*4.*(nl+gNV-nl*gNV)+.001);return c*nl+tr;}
vec3 perturb(vec3 N,vec3 P,vec2 uv,vec3 n){vec3 p1=dFdx(P),p2=dFdy(P);vec2 u1=dFdx(uv),u2=dFdy(uv);vec3 a=cross(p2,N),b=cross(N,p1);vec3 T=a*u1.x+b*u2.x,B=a*u1.y+b*u2.y;float m=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));return normalize(T*m*n.x+B*m*n.y+N*n.z);}
vec3 pl(vec3 P,vec3 c,vec3 k,float r){vec3 L=c-P;float d2=dot(L,L);return brdf(L*inversesqrt(d2))*k/(d2+r);}
THEMEFN
MATFN
void main(){
 vec2 uv=vUv/uTile;vec4 A=vec4(1),B=vec4(.5,.5,1.,1.);
#ifdef TEX
 A=texture(tA,uv);A.rgb*=A.rgb;B=texture(tB,uv);
#endif
 vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;vec3 V=normalize(cameraPosition-vP);
 vec3 col=uCol*A.rgb,em=uEm;float rough=uR,mt=uMt;
#ifdef TEX
 rough=uR*A.a;mt=uMt*B.b;vec2 nx=(B.rg*2.-1.)*uBump;N=perturb(N,vP,vUv,vec3(nx,sqrt(max(1.-dot(nx,nx),.05))));
#endif
 float cav=B.a;
 HOOK
 gN=N;gV=V;gNV=max(dot(N,V),.04);gA=col;gMt=mt;{vec3 dn=fwidth(N);float k=min(.22*dot(dn,dn),.16);rough=sqrt(sqrt(min(pow(rough,4.)+k*k*.6+k*.09,1.)));}ga=max(rough*rough,.012);gF=mix(vec3(uF0),col,mt);
 vec3 direct=em,ind=vec3(0);
 if(uIn>.5){direct+=interior(vP);ind=amb(vP,N);
  float ml=dot(N,uMoon);if(ml>0.||uTr>0.){float mk=moonK(vP);if(mk>0.)direct+=brdf(uMoon)*uMoonC*moonSh(vP,vN,2.2)*mk;}
 }else{float sh=moonSh(vP,vN,1.6);direct+=brdf(uMoon)*uMoonC*sh;ind=mix(uSkyB,uSkyA,N.y*.5+.5);{vec3 ad=normalize(transpose(mat3(uWorld))*uAurD);float an=sat(dot(N,ad)*.6+.4);ind+=uAurC*an*an;}EXTLIGHT}
 vec3 dcol=col*(1.-mt);vec3 indC=ind*dcol*cav+uSheen*ind*pow(1.-gNV,3.)*.9;
 vec4 r4=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float a4=min(r4.x*r4.x,exp2(-9.28*gNV))*r4.x+r4.y;vec2 ab=vec2(-1.04,1.04)*a4+r4.zw;vec3 spec=gF*ab.x+ab.y;spec*=sat(cav*1.3-.2);
 if(uMode>.5){o0=vec4(min(direct+indC+(uMode>1.5?spec*(uIn>.5?ind:ind):vec3(0)),vec3(60.)),1.);return;}
 o0=vec4(min(direct,vec3(400.)),1.);o1=vec4(indC,dot(dcol,vec3(.333)));o2=vec4(spec,rough);o3=vec4(N,uIn>.5?1.:0.);}
`
const white=new THREE.DataTexture(new Uint8Array([255,255,255,255]),1,1);white.needsUpdate=true
export function uber(o={}){
  const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,vertexShader:VERT.replace('DEFORM',o.deform||'').replace('PREDEF',o.pre||''),
    fragmentShader:FRAG.replace('HOOK',o.hook||'').replace('THEMEFN',o.theme||DINING).replace('MATFN',o.fn||'').replace('EXTLIGHT',o.ext||''),side:o.double?THREE.DoubleSide:THREE.FrontSide,defines:o.tex?{TEX:1}:{},
    uniforms:{...U,uCol:{value:new THREE.Color(...(o.col||[1,1,1]))},uSheen:{value:new THREE.Color(...(o.sheen||[0,0,0]))},uEm:{value:new THREE.Color(...(o.em||[0,0,0]))},uR:{value:o.r??.5},uMt:{value:o.m??0},uIn:{value:o.ext_?0:1},uBump:{value:o.bump??1},uTr:{value:o.tr||0},uF0:{value:o.f0??.04},tA:{value:o.tex?.A||white},tB:{value:o.tex?.B||white},uTile:{value:new THREE.Vector2(...(o.tile||o.tex?.size||[1,1]))},uFlag:{value:0},...(o.uniforms||{})}})
  m.userData.layer=o.layer||0;return m
}
// Glass. Drawn after the opaque pass with a copy of the picture behind it.
export const GLASSU={tBack:{value:null},tDepth:{value:null},tEnv:{value:null},uRes:{value:new THREE.Vector2()},uCam:{value:new THREE.Vector3()}}
export function glass(o={}){
  const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,side:THREE.DoubleSide,vertexShader:VERT.replace('DEFORM',o.deform||'').replace('PREDEF',o.pre||''),uniforms:{...U,...GLASSU,uFlag:{value:0},uTint:{value:new THREE.Color(...(o.tint||[1,1,1]))},uRef:{value:o.refract??.05},...(o.uniforms||{})},
  fragmentShader:`precision highp float;precision highp sampler3D;in vec3 vP,vN,vO;in vec2 vUv;in float vId;out vec4 o;uniform sampler2D tBack,tDepth;uniform samplerCube tEnv;uniform vec2 uRes;uniform vec3 uCam,uTint;uniform float uRef;
${NOISE}${COMMON}${o.fn||''}
vec3 box(vec3 P,vec3 R){vec3 lo=uBoxLo,hi=uBoxHi;vec3 t=max((hi-P)/R,(lo-P)/R);float k=min(t.x,min(t.y,t.z));return P+R*max(k,0.)-uCam;}
void main(){ivec2 px=ivec2(gl_FragCoord.xy);if(gl_FragCoord.z>texelFetch(tDepth,px,0).r)discard;
 vec3 V=normalize(cameraPosition-vP),N=normalize(vN);if(dot(N,V)<0.)N=-N;vec2 suv=gl_FragCoord.xy/uRes;float nv=sat(dot(N,V));float F=.04+.96*pow(1.-nv,5.);
 vec3 c=vec3(0);
 ${o.code||`vec3 vn=(viewMatrix*vec4(N,0.)).xyz;vec2 off=-vn.xy*uRef*(1.-nv*.6);vec3 back=textureLod(tBack,clamp(suv+off,.001,.999),0.).rgb;vec3 R=reflect(-V,N),T=refract(-V,N,1./1.5);
 vec3 env=textureLod(tEnv,box(vP,R),0.).rgb;vec3 rf=textureLod(tEnv,box(vP,normalize(T-N*.35)),1.).rgb;float edge=pow(1.-nv,2.2);
 c=mix(back,rf,.25+.6*edge)*mix(vec3(1.),uTint,.4+.6*edge)*(1.-F)+env*(F+.05);`}
 o=vec4(min(c,vec3(200.)),1.);}`})
  m.userData.layer=o.layer||2;m.userData.order=o.order||0;return m
}
