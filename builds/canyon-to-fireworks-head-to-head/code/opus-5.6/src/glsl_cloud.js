// Storm: a squall line with a shelf cloud. Shape from a baked distance field, surface from cellular noise carved at four sizes, light marched towards the sun with several orders of scattering
export const CLOUD_BASE = `
#ifndef CLOUD_BASE
#define CLOUD_BASE
uniform sampler3D tStorm,tCN; uniform vec4 uSt; // storm origin xz, cos, sin
const vec3 sLO=vec3(-900.,-4608.,0.),sSZ=vec3(3456.,9216.,6408.);
vec3 toS(vec3 p){ vec2 q=p.xz-uSt.xy; return vec3(q.x*uSt.w-q.y*uSt.z,q.x*uSt.z+q.y*uSt.w,p.y); }
vec3 dirS(vec3 d){ return vec3(d.x*uSt.w-d.z*uSt.z,d.x*uSt.z+d.z*uSt.w,d.y); }
float stormD(vec3 s){ vec3 c=clamp(s,sLO+vec3(14.,20.,2.),sLO+sSZ-vec3(14.,20.,20.)); float d=textureLod(tStorm,(c-sLO)/sSZ,0.).r; return d+length(s-c)*.9; }
#endif
`;
export const SHADE = CLOUD_BASE + `
float cloudShade(vec3 p){ vec3 s=toS(p),l=dirS(uSunS); float t=60.,od=0.; for(int i=0;i<18;i++){ vec3 q=s+l*t; if(q.z>6300.)break; float d=stormD(q); float st=max(d*.8,130.+t*.05); od+=smoothstep(30.,-70.,d)*st*.012; t+=st; if(od>5.||t>9000.)break; } return exp(-od); }
`;
export const CLOUDS = CLOUD_BASE + `
uniform vec4 uBolt[4]; uniform vec3 uBoltC,uCA; uniform vec3 uGlw,uGlD,uUnd; uniform float uRainK,uCloudN; float gCD=0.,gD=0.;
float den(vec3 s,float det,out float prof){ // extinction per metre
 float d=stormD(s); prof=0.; gD=d; if(d>120.)return 0.; float shf=smoothstep(1150.,600.,s.z)*smoothstep(900.,500.,s.x);
 vec4 a=textureLod(tCN,s/vec3(1730.,1730.,1490.)+vec3(uTime*.0011,0,uTime*.0006),det*.6); vec4 b=textureLod(tCN,s/mix(vec3(523.,523.,470.),vec3(300.,900.,240.),shf)+.3,det*.8+.3);
 float bs=mix(.42,1.,smoothstep(600.,1250.,s.z)),fr=1.-.55*smoothstep(2.2,4.6,det); d+=((.56-a.g)*250.*fr+(.55-b.g)*120.)*bs; d+=shf*(11.*sin(s.z/13.+s.x/60.+5.*a.r)+7.*sin(s.z/5.7+s.x/33.+9.*b.r)); float soft=mix(26.,70.,smoothstep(760.,420.,s.z)); if(d>70.)return 0.;
 if(det<4.){ vec4 c=textureLod(tCN,s/vec3(171.,171.,150.)+.7,det); d+=(.5-c.b)*62.; if(det<1.7){ vec4 e=textureLod(tCN,s/49.+.1,det+.6); d+=(.5-e.b)*24.*(1.-det/1.7); } }
 prof=clamp(-d/420.,0.,1.); return smoothstep(0.,soft,-d)*mix(.028,.062,prof); }
vec4 clouds(vec3 ro,vec3 rd,float tmax,float jit,ivec2 hp){ gCD=1e3; vec3 s0=toS(ro),d=dirS(rd),l=dirS(uSun); 
 float a=0.,b=tmax; { vec3 i0=(sLO-150.-s0)/d,i1=(sLO+sSZ+150.-s0)/d; vec3 mn=min(i0,i1),mx=max(i0,i1); a=max(a,max(mn.x,max(mn.y,mn.z))); b=min(b,min(mx.x,min(mx.y,mx.z))); } if(b<=a)return vec4(0,0,0,1);
 float t=a; vec3 L=vec3(0); float T=1.; float dw=0.,ww=0.; float cs=dot(rd,uSun); float ph0=mix(hg(cs,.86)*1.0,hg(cs,-.18),.30),ph1=mix(hg(cs,.55),hg(cs,-.12),.35),ph2=mix(hg(cs,.25),1./(4.*PI),.5);
 bool sk=false; float stp; int n=int(uCloudN); t+=jit*(9.+t*.0055); 
 for(int i=0;i<n;i++){ if(t>b||T<.012)break; vec3 s=s0+d*t; float fine=11.+t*.0060; float pr; float far=stormD(s)-150.;
  if(far>fine){ t+=max(far*.92,fine); if(far>fine*3.)sk=true; continue; } if(sk){ sk=false; t-=fine*1.6*fract(jit*5.317+.11); continue; } 
  float lod=clamp(log2(t*.0011*uLodK/1.35),0.,6.); float k=den(s,lod,pr);
  if(k<=1e-5){ t+=max(fine*1.6,min((gD-100.)*.72,240.+t*.03)); continue; }
  vec3 sun=vec3(0); if(uSun.y>-.02){ float od=0.,q=14.+22.*fract(jit*7.3+float(i)*.618),pq; for(int j=0;j<5;j++){ float dl=j<2?30.:30.*pow(2.2,float(j-1)); vec3 z=s+l*q; od+=den(z,max(lod,float(j)*.9),pq)*dl; q+=dl; if(z.z>5900.)break; } { vec3 z=s+l*(q+700.); od+=smoothstep(40.,-120.,stormD(z))*1500.*.02; }
  vec3 Ts=transm(max(s.z,0.)*.001,uSun.y); sun=uSunE*uSunT*Ts*(exp(-od)*ph0+.42*exp(-od*.32)*ph1+.20*exp(-od*.085)*ph2)*PI*1.05*mix(.07,1.,smoothstep(-900.,-3700.,s.y+.35*(s.z-600.))); }
  float up=clamp((s.z-600.)/2600.,0.,1.); float occ=exp(-pr*5.5); vec3 amb=(uCA*mix(.26,1.,up)*(.22+.78*occ)+uSkySun*.16*occ*up)*.92; amb*=mix(1.,.30,smoothstep(50.,-150.,stormD(s+vec3(0,0,230.))))*mix(1.,.42,smoothstep(80.,-250.,stormD(s+vec3(0,0,700.))));
  // light that leaks in under the cloud from the clear sky at its edge
  if(uGlw.r+uGlw.b>0.){ vec3 gd=uGlD; float q2,o2=den(s+gd*60.,max(lod,1.),q2)*70.+den(s+gd*190.,max(lod,1.6),q2)*170.; amb+=uGlw*exp(-o2*.75)*(.25+.75*occ)*smoothstep(1500.,520.,s.z); }
  vec3 bl=vec3(0); for(int j=0;j<4;j++){ if(uBolt[j].w>0.){ vec3 e=uBolt[j].xyz+vec3(0,0,60.)-s; float r2=dot(e,e),r=sqrt(r2); vec3 en=e/r; float q1,o1=den(s+en*45.,2.5,q1)*90.+den(s+en*150.,3.,q1)*150.; bl+=uBoltC*uBolt[j].w*(exp(-o1*.55)*.9+.40*exp(-r/420.))/(r2+3.2e4)*3.2e5; } }
  { vec3 e=mix(uFlA,uFlB,.3)-(ro+rd*t); float r2=dot(e,e); bl+=uFlC*.10/(r2+60.); }
  float st=exp(-k*fine); L+=T*(1.-st)*(sun+amb+bl); dw+=T*(1.-st)*t; ww+=T*(1.-st); T*=st; t+=fine; }
 gCD=ww>1e-4?dw/ww*.001:1e3; if(T<.02)T=0.; return vec4(L,T); }
`;
// things close to the jet: vapour on the wings, tip trails, the shock cone, spray, rain haze
export const NEAR = `
uniform mat4 uJInv; uniform vec4 uVap; uniform vec4 uTrk,uTr2; uniform vec3 uAccJ; uniform vec4 uCone; uniform vec3 uNearA,uSunL; uniform sampler3D tCN2; 
// uVap: wing vapour, tip trails, spray, rain fog; uTrk: jet x,z, forward x,z; uTr2: curve, speed, jet height, time
vec2 slab(vec3 e,vec3 r,vec3 lo,vec3 hi){ vec3 a=(lo-e)/r,b=(hi-e)/r,l=min(a,b),h=max(a,b); return vec2(max(max(l.x,max(l.y,l.z)),0.),min(h.x,min(h.y,h.z))); }
float vapD(vec3 p){ float ax=abs(p.x),sd=sign(p.x),T=uTr2.w; float w1=textureLod(tNoi,vec3(sd*.21+.3,p.z*.035-T*7.,.4),0.).r-.5,w2=textureLod(tNoi,vec3(sd*.13+.7,p.z*.10-T*21.,.8),0.).g-.5; float fl=.75+1.1*(textureLod(tNoi,vec3(sd*.17,.2,T*2.3),0.).r-.5);
 // the twisted cores that roll off the wing roots
 float zc=p.z+4.6; vec2 c=vec2(mix(.92,2.05,sat(zc/6.))+w1*.10*zc*.4,.44+.062*zc+w2*.05*zc*.5); vec2 q=vec2(ax,p.y)-c; float R=(.085+.048*max(zc,0.))*(1.+1.3*smoothstep(7.5,12.,zc)); float r=length(q)/R; float an=atan(q.y,q.x); float sw=textureLod(tNoi,vec3(cos(an+zc*1.9)*.10+.5,sin(an+zc*1.9)*.10+sd*.3,p.z*.09-T*27.),0.).g; float n3=textureLod(tNoi,vec3(p.x*.9,p.y*.9,p.z*.16-T*31.),0.).b;
 float vort=exp(-r*r*1.5)*smoothstep(.2,2.2,zc)*smoothstep(15.,6.,zc)*(.45+.55*smoothstep(.25,.75,sw*.55+n3*.45+.08))*min(1.6,.5/R+.35);
 // the thin torn sheet behind the leading edge
 float le=ax<2.35?mix(-4.6,-.4,sat((ax-.7)/1.65)):mix(-.4,3.0,(ax-2.35)/3.9); float z=p.z-le-.55; float sheet=0.; if(z>0.&&ax<6.1&&p.y>-.15){ float yw=.13-.02*ax; float H=.07+.050*z; float y=(p.y-yw)/H; if(y>-.3&&y<3.5){ float s1=textureLod(tNoi,vec3(p.x*.10+3.,.3+p.y*.06,p.z*.045-T*1.9),0.).r,s2=textureLod(tNoi,vec3(p.x*.23,.7+p.y*.2,p.z*.13-T*7.),0.).g,s3=textureLod(tNoi,vec3(p.x*.55,p.y*.5,p.z*.30-T*23.),0.).r; float cut=(s1-.5)*2.6; float env=smoothstep(0.,.9,z)*smoothstep(4.2+cut,1.2+cut*.5,z)*smoothstep(6.1,4.4,ax)*smoothstep(1.2,2.3,ax); sheet=exp(-y*y*.55)*env*(.35+.65*smoothstep(.30,.66,s1*.40+s2*.36+s3*.24))*.95; } }
 return (vort*1.55+sheet)*fl; }
float coneD(vec3 p,out float hot){ hot=0.; vec2 q=vec2(p.x,p.y-.10); float r=length(q),T=uTr2.w; vec2 u=q/max(r,.01); float w1=textureLod(tNoi,vec3(u*.10+.5,T*1.1),0.).r-.5,w2=textureLod(tNoi,vec3(u*.38+.2,T*2.1+r*.03),0.).g-.5,w3=textureLod(tNoi,vec3(u*1.3,r*.06-T*3.1),0.).b-.5; float d=0.;
 { float Rm=uCone.y*(1.+.07*w1+.03*w2),v=r/Rm,zc=1.0+uCone.z+r*.17,hf=2.5*(1.-v)*(1.-.2*v); d+=smoothstep(hf+.30,min(hf-1.0,.1),abs(p.z-zc))*smoothstep(1.,.80,v)*smoothstep(.5,1.3,r)*(.85+.9*w2+.5*w3); }
 { float Rm=1.75*(1.+.2*w1),v=r/Rm; float zf=-5.2+uCone.z*.5+r*.55,zb=zf+(Rm-r)*.55+.30; float s=p.z-zf; d+=smoothstep(0.,.10,s)*smoothstep(.06,-.10,p.z-zb)*smoothstep(1.02,.85,v)*smoothstep(.45,.85,r)*.55*step(0.,q.y+.3); }
 return uCone.x*d*.62; }
float sprayD(vec3 w,out float lump){ lump=0.; vec2 e=w.xz-uTrk.xy; float s=-dot(e,uTrk.zw); float l=dot(e,vec2(-uTrk.w,uTrk.z)); if(s<-7.||s>230.)return 0.; l-=uTr2.x*s*s*.5; float age=max(s-1.,0.)/uTr2.y; float hgt=uVap.w; float al=abs(l); float g=s-1.5; float w0=.9+max(g,0.)*.095; float H=hgt*(1.-exp(-max(g,0.)/13.))*(1.-.55*smoothstep(110.,230.,s)); if(w.y>H*1.45||al>w0+16.)return 0.; float yy=w.y/max(H,.2);
 vec3 q=vec3(w.x,w.y-7.*age*(1.-age*.5),w.z); float a=textureLod(tNoi,q/31.,0.).r,b=textureLod(tNoi,q/11.3+.3,0.).g,c=textureLod(tNoi,q/3.9+.6,0.).r; float N=a*.42+b*.36+c*.22; float lean=yy*yy*2.4; float th=.9+g*.040+2.0*yy; float wall=1.25*exp(-pow((al-w0-lean)/(th*.62),2.)); float mid=.16*exp(-pow(l/(w0+1.),2.))*smoothstep(.75,.0,yy); float base=exp(-max(w.y,0.)*.9)*smoothstep(w0+5.+g*.04,w0,al)*.45; float env=(wall*smoothstep(1.35,.15,yy)+mid+base)*smoothstep(1.5,13.,s); float thr=.34+.24*yy; lump=smoothstep(thr,thr+.13,N); float sf=smoothstep(4.02,4.4,uTime)*smoothstep(8.3,7.95,uTime); lump=mix(lump,.13+.42*smoothstep(thr-.16,thr+.30,textureLod(tNoi,q/47.+.7,0.).r*.55+a*.25+b*.2),sf); return env*lump*mix(1.,.5,smoothstep(8.,30.,s))*(1.-.65*smoothstep(80.,230.,s)); }
void near(vec3 ro,vec3 rd,float dw,float jit,inout vec3 L,inout float Tn){ vec3 e=(uJInv*vec4(ro,1.)).xyz,r=(uJInv*vec4(rd,0.)).xyz; float cs=dot(rd,uSun); vec3 sunL=uSunL; float ph=mix(hg(cs,.78),hg(cs,.0),.42)*PI; vec3 A=uNearA; vec3 acc=vec3(0); float T=1.;
 if(uVap.x>0.){ vec2 h=slab(e,r,vec3(-6.3,-.15,-4.6),vec3(6.3,2.6,11.)); h.y=min(h.y,dw); if(h.y>h.x){ const int N=60; float dt=(h.y-h.x)/float(N); for(int i=0;i<N;i++){ vec3 p=e+r*(h.x+(float(i)+jit)*dt); float k=vapD(p)*uVap.x*5.6; if(k<=.001)continue; float sh=vapD(p+(uJInv*vec4(uSun,0.)).xyz*.45)*.9; float st=exp(-k*dt); vec3 iri=1.+.07*sat((cs-.70)*3.6)*cos(6.2832*(p.z*.135+abs(p.x)*.16+cs*2.6)+vec3(0.,2.3,4.4)); acc+=T*(1.-st)*(sunL*iri*(ph*.85+.10)*(.30+.70*exp(-sh*1.4))+A*.95); T*=st; } } }
 if(uCone.x>0.){ vec2 h=slab(e,r,vec3(-9.2,-9.2,-3.),vec3(9.2,9.2,6.8)); h.y=min(h.y,dw); if(h.y>h.x){ const int N=52; float dt=(h.y-h.x)/float(N),ht; for(int i=0;i<N;i++){ vec3 p=e+r*(h.x+(float(i)+jit)*dt); float k=coneD(p,ht)*.30; if(k<=.0008)continue; float lo=mix(.62,1.08,smoothstep(-5.2,2.8,p.y)); float st=exp(-k*dt); vec3 sl=(uJInv*vec4(uSun,0.)).xyz; float sh=coneD(p+sl*.8,ht)*1.2+coneD(p+sl*2.1,ht)*1.7+coneD(p+sl*4.4,ht)*2.6; acc+=T*(1.-st)*(sunL*vec3(.86,1.,1.24)*(ph*2.7+.34)*(.07+.93*exp(-sh*.85))*lo+A*vec3(1.,1.08,1.2)*1.1); T*=st; } } }
 if(uVap.y>0.)for(int k=0;k<2;k++){ // trails from the wing tips, bent by the turn
  float sx=k==0?1.:-1.; vec3 o=vec3(sx*6.22,0.,4.6); float bt=1e9; vec3 c0; for(int j=0;j<3;j++){ float zz=j==0?18.:c0.z; float tau=max(zz-4.6,0.)/uTr2.y; vec3 ax=o+vec3(uAccJ.xy*.5*tau*tau+vec2(-uAccJ.z*0.,uAccJ.z*sx*6.22)*tau,0.); vec2 q=e.xy-ax.xy; float tt=-dot(q,r.xy)/max(dot(r.xy,r.xy),1e-5); tt=clamp(tt,0.,dw); c0=e+r*tt; bt=tt; }
  float tau=max(c0.z-4.6,0.)/uTr2.y; vec2 ax=o.xy+uAccJ.xy*.5*tau*tau+vec2(0.,uAccJ.z*sx*6.22)*tau; float d=length(c0.xy-ax); float s=c0.z-4.6; if(s>0.){ float w=.045+.0028*s; float n=textureLod(tNoi,vec3(.3+sx*.1,.7,c0.z*.013-uTr2.w*uTr2.y*.013),0.).r; float I=exp(-d*d/(2.*w*w))*uVap.y*(.30+.70*smoothstep(.32,.66,n+.10))*exp(-s/90.)*smoothstep(0.,.6,s)*min(1.,.05/w*2.); float si=max(length(r.xy),.08); float al=sat(I*.62/si*.5); acc+=T*al*(sunL*(ph*.75+.10)+A); T*=1.-al; } }
 if(uVap.z>0.){ float t1=min(dw,150.); float top=uVap.w*1.5; if(rd.y>0.)t1=min(t1,max(0.,(top-ro.y)/rd.y)); float t0=(ro.y>top&&rd.y<0.)?(ro.y-top)/-rd.y:0.; if(t1>t0){ const int N=40; float dt=(t1-t0)/float(N); for(int i=0;i<N;i++){ float u=(float(i)+jit)/float(N); float t=t0+(t1-t0)*u; vec3 p=ro+rd*t; float lu; float k=sprayD(p,lu)*uVap.z*.34*smoothstep(8.,26.,t); if(k<=.0008)continue; float l2; float sh=sprayD(p+uSun*2.2,l2)*1.1+sprayD(p+uSun*6.,l2)*1.8; float st=exp(-k*dt); vec3 f=mix(uFlA,uFlB,.6)-p; acc+=T*(1.-st)*(sunL*vec3(.90,1.,1.18)*(ph*1.75+.18)*(.10+.90*exp(-sh*.95))+A*.95+uFlC*.05/(dot(f,f)+20.)); T*=st; } } }
 L=L*T+acc; Tn*=T; }
`;
