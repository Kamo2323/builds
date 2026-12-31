import { HEAD, CAM, ATMU } from './glsl_common.js'; import { ROCK } from './glsl_canyon.js';
// Air at half size: scattering of the sky, haze lit through gaps in the rock, spray, vapour and cloud. Result: light added, light let through.
export const AIR_FS = (def, extra = '') => HEAD + def + CAM + ATMU + `
uniform sampler2D tW,tJ; uniform vec2 uOffF;
#define uOff ivec2(uOffF)
uniform float uTime,uHaze,uRbw,uFar,uDcl; uniform vec3 uCtG;
#ifdef SMOKE
uniform vec4 uBu[8]; uniform vec3 uBuC[8];
#endif
 uniform vec3 uFlA,uFlB,uFlC; uniform vec3 uSkyUp,uSkySun,uSkyAnti; out vec4 o;
#ifndef CANYON
uniform sampler3D tNoi; uniform float uLodK;
#endif
#define uSunS uSun
#ifdef CANYON
` + ROCK + `
uniform sampler3D tL0,tL1;
#endif
` + extra + `
float noi3(vec3 p){return textureLod(tNoi,p,0.).r;}
bool cloudOn(vec3 q){return q.y<700.;}
void main(){ ivec2 hp=ivec2(gl_FragCoord.xy);
#ifdef ENV
 ivec2 ip=hp;
#else
 ivec2 ip=min(hp*2+uOff,ivec2(uRes)-1);
#endif
 float tau=shutterTime(ip); vec3 ro,rd; camRay(vec2(ip)+.5,tau,ro,rd); float jit=fract(texelFetch(uBlue,(hp+ivec2(29,3)+ivec2(uBo))&63,0).y+floor(uI*.25)*.61803399+mod(uI,4.)*.1545); // the four half-size offsets each get a full, even set of start points
 
#ifdef PANO
 float dw=64000.;
#elif defined(ENV)
 float dw=texelFetch(tW,ip,0).a;
#else
 float dw=min(texelFetch(tW,ip,0).a,texelFetch(tJ,ip,0).a);
#endif
 bool sky=dw>60000.; float h0=uPh+ro.y*.001,mu=rd.y; vec2 top=hitShell(h0,mu,100.); vec2 gr=hitShell(h0,mu,0.); float a=0.,bk=sky?(gr.x>0.?gr.x:top.y):dw*.001; bk=max(bk,0.); if(h0>100.){ if(top.y<=0.){o=vec4(0,0,0,1);return;} a=max(top.x,0.); }
 float cs=dot(rd,uSun); float pr=phR(cs),pm=mix(hg(cs,.80),hg(cs,-.2),.15),ph=mix(hg(cs,.72),hg(cs,.1),.45);
 vec3 L=vec3(0),T=vec3(1); vec3 rnA=vec3(0),src0=vec3(0);
#ifdef CLOUDS
 vec4 cl=clouds(ro,rd,sky?1e9:dw,jit,hp);           // rgb light, a transmittance, gCD mean distance km
 bool cdone=cl.a>.999;
#endif
 float NS=float(STEPS); float len=bk-a; float k=h0>20.?1.5:(sky?9.5:6.5); float ek=exp(k)-1.; float tp=0.; for(int i=0;i<STEPS;i++){ float u=(float(i)+jit)/NS,u1=float(i+1)/NS; float t=(exp(k*u)-1.)/ek*len,t1=(exp(k*u1)-1.)/ek*len; float dt=t1-tp; tp=t1; t+=a; float h=hAt(h0,mu,t); vec3 R,e; float m; media(h,R,m,e); float ms=(cs*t+(Rg+h0)*uSun.y)/(Rg+h); vec3 Tr=transm(h,ms); vec3 q=ro+rd*(t*1000.);
  float sh=1.; vec3 amb=msky(h,ms);
#ifdef CLOUDS
  if(q.y<900.&&t<20.){ vec3 s2=toS(q); amb*=1.-.93*smoothstep(-20.,240.,s2.x)*smoothstep(1420.,1150.,s2.x)*smoothstep(4700.,3900.,abs(s2.y)); }
#endif
  vec3 S=R*pr+m*pm; vec3 lit=uSunE;
  float hz=0.,ab=0.; src0=vec3(0); vec3 hzA=vec3(0);
#ifdef CANYON
  if(uHaze>0.&&q.y<1500.){ hz=uHaze*exp(-max(q.y,0.)/170.)*(t<6.?.55+.9*noi(q/690.+vec3(uTime*.002,0,0)).r:1.); hz+=uHaze*2.6*exp(-max(q.y,0.)/14.)*smoothstep(.35,.75,noi(q/310.+.2).g)*smoothstep(-1300.,-950.,q.z); if(q.z>cMin.z&&q.y<345.){ sh=sunCoarse(q,uSun); vec3 v=(q-cMin)/(cMax-cMin); hzA=textureLod(tL0,v.xzy,0.).rgb; } else hzA=amb*uSunE*2.; }
#else
  if(uHaze>0.&&q.y<1500.){ hz=uHaze*exp(-max(q.y,0.)/170.)*(t<6.?.55+.9*noi3(q/690.+vec3(uTime*.002,0,0)):1.); hzA=amb*uSunE*2.; }
#endif
#ifdef CLOUDS
  // a black bank of cloud beyond, open only along the horizon
  if(uFar>0.&&t>.7&&t<17.){ float az=atan(rd.x,-rd.z); float nb=noi3(vec3(az*.55,mu*1.7,.31))*.6+noi3(vec3(az*1.9,mu*5.3,.77))*.4; float el=mu+(nb-.5)*.16; ab=uFar*1.7*smoothstep(.012,.23,el)*smoothstep(.7,1.8,t)*smoothstep(17.,9.,t); src0=uCA*ab*.055*(.4+1.5*smoothstep(.42,.62,nb)); }
  // rain under the storm, thicker in curtains, lit by the strikes
  if(uRainK>0.&&t<14.&&q.y<620.){ vec3 sq=toS(q); float ins=smoothstep(40.,330.,sq.x)*smoothstep(1330.,1120.,sq.x)*smoothstep(4600.,3900.,abs(sq.y))*smoothstep(620.,430.,q.y); if(ins>0.){ vec2 w=sq.xy+vec2(.30,-.12)*sq.z; float rs=noi3(vec3(w/vec2(610.,900.),.37))*.62+noi3(vec3(w/vec2(150.,190.),.71))*.38; float r1=uRainK*ins*(.16+2.6*smoothstep(.42,.72,rs)); hz+=r1; hzA+=uCA*.045*vec3(.86,1.,1.16)+uGlw*mix(.012,.10,smoothstep(8.6,9.6,uTime))*exp(-(uGlD.x<0.?max(sq.x-60.,0.):max(1290.-sq.x,0.))/300.); rnA+=T*r1*dt; sh*=mix(1.,mix(.0016,.0003,smoothstep(40.,260.,sq.x)),sat(r1/(hz+1e-4))); for(int j=0;j<4;j++){ if(uBolt[j].w>0.){ vec3 e=vec3(uBolt[j].xy-sq.xy,clamp(sq.z,0.,uBolt[j].z)-sq.z); float r2=dot(e,e); hzA+=uBoltC*uBolt[j].w*(exp(-sqrt(r2)/300.)/(r2+1.6e3)*1.5e3); } } } }
#endif
#ifdef SHAFT
  if(t<30.&&cloudOn(q))sh*=cloudShade(q);
#endif
#ifdef SMOKE
  if(t<6.){ hzA+=uCtG*smoothstep(.5,1.3,t)*exp(-max(q.y,0.)/60.)*(.55+.9*noi3(q/510.+.3)); }
#endif
  vec3 ex=e+hz*1.08+ab; vec3 src=src0+lit*Tr*sh*(S+hz*ph*uSunT)+uSunE*amb*(R+m)+hz*hzA*1.; 
  { vec3 c=mix(uFlA,uFlB,.4)-q; float d2=dot(c,c); src+=(m+hz+.004)*uFlC*.08/(d2+9.); }
  vec3 st=exp(-ex*dt); vec3 g=T*src*(1.-st)/max(ex,1e-8); if(uFar>0.&&t>1.2&&mu<.3)g*=mix(vec3(1.),vec3(1.60,.84,.46),.85*smoothstep(7.9,8.8,uTime)*smoothstep(10.4,9.2,uTime));
#ifdef CLOUDS
  if(!cdone&&t>gCD){ L+=T*cl.rgb; T*=cl.a; g*=cl.a; cdone=true; }
#endif
  L+=g; T*=st; }
#ifdef CLOUDS
 if(!cdone){ L+=T*cl.rgb; T*=cl.a; }
#endif
#ifdef CLOUDS
 // a piece of rainbow where the last sun meets the rain
 if(uRbw>0.){ float an=acos(clamp(-cs,-1.,1.))*57.2958; vec3 bw=exp(-pow((an-vec3(42.2,41.6,40.9))/vec3(.60,.62,.62),vec3(2.)))+.10*smoothstep(41.,38.,an); L+=uSunE*uSunT*transm(.05,uSun.y)*bw*rnA*uRbw; }
#endif
#ifndef PANO
 if(uDcl>0.&&sky&&rd.y>.004){ vec2 q=rd.xz/(rd.y+.055)*.42; vec2 w=vec2(q.x*.80+q.y*.60,q.y*.80-q.x*.60)*vec2(1.,.42); float n1=noi3(vec3(w*.23,.13)),n2=noi3(vec3(w*.71+.3,.47)),n3=noi3(vec3(w*2.3+.7,.81)),n4=noi3(vec3(w*6.1,.29)); float n=n1*.46+n2*.30+n3*.16+n4*.08; float a=smoothstep(.47,.66,n)*smoothstep(.004,.05,rd.y)*uDcl; float edge=smoothstep(.70,.50,n); vec2 sd=normalize(uSun.xz+1e-5); float tw=pow(sat(dot(normalize(rd.xz),sd)*.5+.5),5.)*exp(-rd.y*3.2); vec3 cc=L*.42+uSkySun*vec3(1.35,.50,.34)*tw*(.35+1.5*edge)*1.5; L=mix(L,cc,a*.90); T*=1.-a*.9; }
#endif
#ifdef SMOKE
 // the haze around each burst, summed along the whole view ray in one go
 for(int i=0;i<8;i++){ if(uBu[i].w<=0.)continue; vec3 e2=uBu[i].xyz-ro; float b=dot(e2,rd),c=sqrt(max(dot(e2,e2)-b*b,0.)+uBu[i].w*uBu[i].w*.35); L+=uBuC[i]*3.4e-5*uHaze*exp(-max(uBu[i].y,0.)/170.)*(atan((min(dw,1e5)-b)/c)+atan(b/c))/c; }
 { float Ts=1.; smoke(ro,rd,dw,jit,L,Ts); T*=Ts; }
#endif
#ifdef EXTRA_NEAR
 float Tn=1.; near(ro,rd,dw,jit,L,Tn); T*=Tn;
#endif
 o=vec4(L,lum(T)); if(!(o.r>=0.&&o.g>=0.&&o.b>=0.&&o.a>=0.))o=vec4(0,0,0,1); o.rgb=min(o.rgb,vec3(5000.)); }`;
// the whole sky at the camera, for reflections and fill light
export const SKYP_FS = HEAD + ATMU + `uniform float uAlt; out vec4 o; void main(){ vec2 u=gl_FragCoord.xy/vec2(256.,128.); float az=(u.x-.5)*2.*PI; float y=u.y*2.-1.; y=sign(y)*y*y; float c=sqrt(1.-y*y); vec3 rd=vec3(sin(az)*c,y,-cos(az)*c); float h0=uAlt,mu=rd.y; vec2 top=hitShell(h0,mu,100.),gr=hitShell(h0,mu,0.); float a=0.,b=gr.x>0.?gr.x:top.y; if(h0>100.){if(top.y<=0.){o=vec4(0);return;}a=max(top.x,0.);} float cs=dot(rd,uSun),pr=phR(cs),pm=hg(cs,.75); vec3 L=vec3(0),T=vec3(1); float len=b-a,tp=0.; for(int i=0;i<40;i++){ float k=5.,ek=exp(k)-1.; float t=(exp(k*(float(i)+.5)/40.)-1.)/ek*len,t1=(exp(k*float(i+1)/40.)-1.)/ek*len,dt=t1-tp; tp=t1; t+=a; float h=hAt(h0,mu,t); vec3 R,e;float m;media(h,R,m,e); float ms=(cs*t+(Rg+h0)*uSun.y)/(Rg+h); vec3 src=uSunE*(transm(h,ms)*(R*pr+m*pm)+msky(h,ms)*(R+m)); vec3 st=exp(-e*dt); L+=T*src*(1.-st)/max(e,1e-8); T*=st; } if(gr.x>0.)L+=T*uSunE*vec3(.02,.03,.04)*max(uSun.y,.01); o=vec4(L,1.); }`;
