import { HEAD, CAM, ATMU } from './glsl_common.js'; import { ROCK } from './glsl_canyon.js'; import { SHADE } from './glsl_cloud.js';
// 3D tiling gradient noise, built once on the GPU: r,g,b three fbm fields, a cellular
export const NOISE_FS = HEAD + `uniform float uZ,uS; vec3 sd; out vec4 o;
vec3 gr(vec3 i,float f){ i=mod(i,f); vec3 r=h33(i+sd); return normalize(r*2.-1.+1e-4); }
float pn(vec3 p,float f){ vec3 i=floor(p),w=fract(p),u=w*w*w*(w*(w*6.-15.)+10.); float r[8]; for(int k=0;k<8;k++){ vec3 c=vec3(k&1,(k>>1)&1,(k>>2)&1); r[k]=dot(gr(i+c,f),w-c);} return mix(mix(mix(r[0],r[1],u.x),mix(r[2],r[3],u.x),u.y),mix(mix(r[4],r[5],u.x),mix(r[6],r[7],u.x),u.y),u.z); }
float fb(vec3 p,float f,int n){ float a=1.,s=0.,w=0.; for(int i=0;i<n;i++){ s+=a*pn(p*f,f); w+=a; f*=2.; a*=.5; } return s; }
float wo(vec3 p,float f){ p*=f; vec3 i=floor(p),w=fract(p); float d=9.; for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec3 c=vec3(x,y,z); vec3 r=h33(mod(i+c,f)+sd)+c-w; d=min(d,dot(r,r)); } return 1.-sqrt(d); }
void main(){ vec3 p=vec3(gl_FragCoord.xy/uS,uZ); sd=vec3(0); 
#ifdef CLOUDN
 sd=vec3(3.); float per=fb(p,4.,5)*.62+.5; float w1=wo(p,4.),w2=wo(p,8.),w3=wo(p,16.),w4=wo(p,32.); float wf=w1*.625+w2*.25+w3*.125; float pw=remap(per,1.-1.,1.,0.,1.); pw=remap(per,-(1.-wf),1.,0.,1.); sd=vec3(9.); float d1=wo(p,8.),d2=wo(p,16.),d3=wo(p,32.); o=vec4(sat(pw),sat(wf),sat(d1*.625+d2*.25+d3*.125),sat(per));
#else
 float a=fb(p,4.,4); sd=vec3(41.); float b=fb(p,4.,4); sd=vec3(83.); float c=fb(p,3.,3); sd=vec3(5.); o=vec4(a*.62+.5,b*.62+.5,c*.62+.5,wo(p,6.)*.6+wo(p,12.)*.4);
#endif
}`;
// light arriving at each point of the canyon: sky plus two bounces off sunlit stone
export const PROBE_FS = HEAD + ATMU + ROCK + `uniform float uY; uniform vec3 uDim; uniform int uMode,uPass; uniform sampler3D tL0,tL1; uniform vec3 uSkyUp,uSkySun,uSkyAnti; layout(location=0) out vec4 o0; layout(location=1) out vec4 o1;
vec3 skyc(vec3 d){ float s=dot(normalize(vec3(d.x,0.,d.z)+1e-4),normalize(vec3(uSun.x,0,uSun.z)))*.5+.5; vec3 h=mix(uSkyAnti,uSkySun,s*s); return mix(h,uSkyUp,smoothstep(0.,.75,d.y)); }
void main(){ vec3 u=vec3(gl_FragCoord.xy/uDim.xy,uY); vec3 p=mix(cMin,cMax,u.xzy); float d0=sdfC(p); vec3 L=vec3(0); vec3 D=vec3(0); if(d0<-14.){o0=vec4(0);o1=vec4(0);return;} if(d0<3.)p+=sdfN(p)*(3.5-d0);
 vec3 sunT=uSunE*uSunT*transm(uPh+.05,uSun.y); const int N=72; float rot=h13(p)*6.28; for(int i=0;i<N;i++){ float z=1.-2.*(float(i)+.5)/float(N),r=sqrt(1.-z*z),a=float(i)*2.39996+rot; vec3 d=vec3(r*cos(a),z,r*sin(a)); vec3 c=vec3(0); float t=2.; bool hit=false; vec3 q=p; for(int k=0;k<30;k++){ q=p+d*t; if(q.y<0.){hit=true;break;} if(q.y>345.||t>1500.)break; float s=sdfC(q); if(s<1.){hit=true;break;} t+=max(s,3.); }
  if(!hit)c=skyc(d); else if(q.y<0.)c=vec3(.05,.06,.05)*uSkyUp+skyc(vec3(d.x,abs(d.y),d.z))*(.03+.9*pow(1.-abs(d.y),5.)); else { vec3 n=sdfN(q); vec3 alb=mix(vec3(.44,.215,.115),vec3(.40,.26,.17),smoothstep(.5,.8,n.y)); vec3 e=sunT*max(0.,dot(n,uSun))*sunCoarse(q+n*4.,uSun); if(uPass>0){ vec3 v=(q+n*7.-cMin)/(cMax-cMin); vec4 a0=textureLod(tL0,v.xzy,0.); vec3 a1=textureLod(tL1,v.xzy,0.).rgb; e+=PI*a0.rgb*max(0.,1.+dot(a1,n)); } c=alb/PI*e; }
  L+=c; D+=d*lum(c); }
 L/=float(N); D/=float(N); o0=vec4(L,1.); o1=vec4(D*2./max(lum(L),1e-5),1.); }`;       // irradiance(n) = pi * L * (1 + D.n)
// ---- the visible world: rock, water, sun disc
export const WORLD_FS = (def) => HEAD + def + CAM + ATMU + ROCK + '#define uSunS uSun\n' + (/SHAFT/.test(def) ? SHADE : '') + `
uniform sampler3D tL0,tL1; uniform sampler2D tSkyP; uniform vec4 uTrk,uTr2,uVap; uniform vec3 uFlash,uWA,uNight,uNiW; uniform float uShk; uniform vec4 uBu[8],uLn[6]; uniform vec3 uBuC[8],uLnC[6];
#ifdef BAY
uniform sampler2D tC,tPan; uniform vec3 uPanP;
#endif
 uniform float uTime,uSea; uniform vec3 uFlA,uFlB,uFlC; uniform sampler2D tW0,tW1,tW2; uniform vec3 uWL; uniform vec4 uJetS[4]; out vec4 o;
vec3 skyP(vec3 d,float lod){ return textureLod(tSkyP,vec2(atan(d.x,-d.z)/(2.*PI)+.5,sqrt(sat(d.y))*sign(d.y)*.5+.5),lod).rgb; }
vec3 irr(vec3 p,vec3 n){ vec3 v=(p-cMin)/(cMax-cMin); vec3 a=textureLod(tL0,v.xzy,0.).rgb,b=textureLod(tL1,v.xzy,0.).rgb; return PI*a*max(.05,1.+dot(b,n)); }
vec3 sunJ; vec3 sunCol;
float jetShadow(vec3 p){ float s=1.; for(int i=0;i<4;i++){ vec3 a=uJetS[i].xyz; float t=dot(a-p,uSun); if(t>0.){ float d=length(p+uSun*t-a); float w=.35+t*.006; s*=1.-.9*smoothstep(uJetS[i].w+w,uJetS[i].w-w,d); } } return s; }
vec3 flame(vec3 p,vec3 n){ vec3 r=vec3(0); for(int i=0;i<3;i++){ vec3 c=mix(uFlA,uFlB,float(i)/2.)-p; float d=dot(c,c); r+=uFlC*max(0.,dot(n,c)/sqrt(d)*.8+.2)/(d+4.); } return r/3.; }
vec3 rockShade(vec3 p,vec3 rd,float t,bool full){
 float st; vec3 n0; float e=max(.05,t*.0011); vec2 k=vec2(1,-1); vec3 n; if(full){ float s2; vec3 q; n=normalize(k.xyy*rockD(p+k.xyy*e,t,s2,q)+k.yyx*rockD(p+k.yyx*e,t,s2,q)+k.yxy*rockD(p+k.yxy*e,t,s2,q)+k.xxx*rockD(p+k.xxx*e,t,s2,q)); } else { float g=1.5; n=normalize(k.xyy*rockCoarse(p+k.xyy*g)+k.yyx*rockCoarse(p+k.yyx*g)+k.yxy*rockCoarse(p+k.yxy*g)+k.xxx*rockCoarse(p+k.xxx*g)); }
 n0=sdfN(p); float by=bedY(p); st=smoothstep(.80,.38,n0.y); vec4 b=textureLod(tBeds,vec2(by/400.,.5),0.); float lod=clamp(log2(max(t,1.)*.0006*1024./21.*uLodK),0.,8.);
 vec3 w=triW(n0); vec2 ux=p.zy*vec2(1.,-1.),uz=p.xy*vec2(1.,-1.); float wx=w.x/(w.x+w.z+1e-4),wz=1.-wx,s1=1./21.,s2=1./5.3; float r=noi(p/410.).b; float L=r>.5?1.:0.;
 vec3 c1=mix(wx*texture(tScan,vec3(ux*s1,0.),lod-9.).rgb+wz*texture(tScan,vec3(uz*s1,0.),-9.).rgb,vec3(0),0.);
 c1=wx*mix(textureLod(tScan,vec3(ux*s1,0.),lod).rgb,textureLod(tScan,vec3(ux*s1*.8+.37,2.),lod).rgb,L)+wz*mix(textureLod(tScan,vec3(uz*s1,0.),lod).rgb,textureLod(tScan,vec3(uz*s1*.8+.37,2.),lod).rgb,L);
 vec3 mean=mix(vec3(.205,.092,.035),vec3(.33,.21,.105),L); c1=c1*c1/ (mean+.02);                                   // variation around its own mean
 vec3 c2=wx*textureLod(tScan,vec3(ux*s2+.2,1.),lod+1.).rgb+wz*textureLod(tScan,vec3(uz*s2+.2,1.),lod+1.).rgb; c2=c2*c2/vec3(.46,.32,.22);
 vec3 bed=mix(vec3(.50,.235,.115),vec3(.56,.335,.19),sat(b.b*.5+.5)); bed=mix(bed,vec3(.36,.15,.085),sat(-b.a*.9)); bed=mix(bed,vec3(.60,.42,.28),smoothstep(.55,1.,b.b)*.7);
 vec4 vn=noi(vec3(p.x/47.,p.y/520.,p.z/47.)); vec4 vn2_=noi(vec3(p.x/13.,p.y/300.,p.z/13.)+.5); float varn=smoothstep(.50,.70,vn.r+.35*(vn2_.g-.5)+.10*b.r)*st; 
 vec3 cliff=bed*mix(vec3(1),c1,.72)*mix(vec3(1),c2,.45); cliff=mix(cliff,cliff*vec3(.30,.27,.29),varn*.78); float pale=smoothstep(.62,.72,vn2_.r+.3*(vn.b-.5))*st; cliff=mix(cliff,vec3(.62,.47,.36)*mix(vec3(1),c2,.5),pale*.35);
 vec3 g1=textureLod(tScan,vec3(p.xz/27.,4.),lod).rgb,g2=textureLod(tScan,vec3(p.zx/7.1+.4,4.),lod+1.).rgb; vec3 soil=mix(vec3(.40,.215,.125),vec3(.47,.30,.19),noi(p/130.).g)*mix(vec3(1),g1*g1/vec3(.19,.135,.045)*.5+.35,.8)*mix(vec3(1),g2.ggg*g2.ggg/.135,.4);
 vec3 alb=mix(soil,cliff,smoothstep(.1,.6,st)); float rough=.92;
 float bu=st<.6&&p.y<120.&&p.y>.4?bush(p,st):0.; vec3 bc=mix(vec3(.095,.105,.045),vec3(.17,.15,.07),h12(floor(p.xz/3.3))); float bm=smoothstep(.02,.22,bu); alb=mix(alb,bc*(.35+1.3*noi(p/1.3).r)*(.5+.6*smoothstep(0.,.9,bu)),bm);
 float wet=smoothstep(2.6+1.2*vn2_.r,.3,p.y); alb*=mix(1.,.34,wet*(1.-bm)); 
 vec3 v=-rd; float ndl=max(0.,dot(n,uSun)); vec3 c=vec3(0); if(ndl>0.){ float sh=full?sunRock(p+n*.25,sunJ,.4+t*.002):sunCoarse(p+n0*5.,uSun); if(sh>0.)sh*=jetShadow(p); c+=alb/PI*sunCol*ndl*sh; vec3 h=normalize(v+uSun); float nh=max(0.,dot(n,h)); float a=mix(.5,.16,wet); float D=a*a/(PI*pow(nh*nh*(a*a-1.)+1.,2.)); c+=sunCol*ndl*sh*D*.25*(.03+.97*pow(1.-max(0.,dot(v,h)),5.))*mix(.25,1.2,wet); }
 float ao=1.; if(full){ float s=0.,q; vec3 qn; for(int i=1;i<=4;i++){ float h=float(i*i)*.55; float d=rockCoarse(p+n*h)/.7; s+=max(0.,h-d)/h*pow(.72,float(i)); } ao=sat(1.-.62*s); ao*=mix(1.,.55,st*smoothstep(.45,.15,textureLod(tScan,vec3((wx>.5?ux:uz)*s1,L*2.),lod).a)); }
 vec3 I=irr(p+n0*7.,n); c+=alb/PI*I*ao; c+=alb/PI*flame(p,n); return c; }
bool hitRock(vec3 ro,vec3 rd,float t0,float tmax,float jit,out float th){ float t=t0; if(rd.y>0.){ float a=(345.-ro.y)/rd.y; tmax=min(tmax,a);} float s;vec3 n; for(int i=0;i<150;i++){ vec3 p=ro+rd*t; if(t>tmax)return false; float d=rockD(p,t,s,n); if(d<.0007*t+.015){th=t;return true;} t+=d*(i<100?1.:1.6); } th=t; return t<tmax; }
// ---- water: one surface, calm in the river, a real swell outside
float wake(vec2 x,vec3 n3){ vec2 e=x-uTrk.xy; float s=-dot(e,uTrk.zw),l=dot(e,vec2(-uTrk.w,uTrk.z)); float al=abs(l); float shk=uShk<=0.?0.:uShk*exp(-al/95.)*(exp(-pow((s-2.-al*.40)/(1.1+al*.030),2.))+.45*smoothstep(0.,2.,s-2.-al*.40)*exp(-max(s-2.-al*.40,0.)/26.))*smoothstep(.34,.60,noi(vec3(x/6.1,.4)).r*.5+noi(vec3(x/1.9,.8)).g*.5); if(s<-4.||uVap.z<=0.)return shk; l=abs(l-uTr2.x*s*s*.5); float w=1.2+(s+3.)*.120; float n=noi(vec3(x/27.,.2)).r*.6+noi(vec3(x/7.3,.6)).g*.4; float a=exp(-pow((l-w)/(1.+s*.02),2.))+.8*smoothstep(w+1.,w*.3,l)*exp(-s/160.); return a*smoothstep(-3.,5.,s)*exp(-s/420.)*smoothstep(.30,.62,n+.10*exp(-s/40.))*uVap.z+shk; }
float seaAmt(vec3 p){ return smoothstep(-930.,-1330.,p.z+.25*p.x)*uSea; }
vec3 waterG(vec2 x,float t,out float hgt,out float var,out float foam,float amt){ // slope (dx,dz) from three wave fields plus wind ripples
 float px=max(t*.0008*uLodK,.01); vec4 a=vec4(0); vec3 L=uWL; float l0=log2(px/(L.x/512.)),l1=log2(px/(L.y/512.)),l2=log2(px/(L.z/512.)); vec4 A=textureLod(tW0,x/L.x,max(l0,0.)),B=textureLod(tW1,x/L.y,max(l1,0.)),C=textureLod(tW2,x/L.z,max(l2,0.)); vec3 k=vec3(amt,mix(.16,1.,amt),mix(.42,1.,amt))*uWA; hgt=A.x*k.x+B.x*k.y+C.x*k.z; vec2 g=A.yz*k.x+B.yz*k.y+C.yz*k.z; vec4 a0=textureLod(tW0,x/L.x,9.),b0=textureLod(tW1,x/L.y,9.); foam=A.w*k.x*.6+B.w*k.y*.7; 
 var=.0016+.0035*amt*uWA.z+sat(max(l2,0.)/6.)*.010*k.z+sat(max(l1,0.)/7.)*.012*k.y+sat(max(l0,0.)/8.)*.012*k.x; return vec3(g,0.); }
uniform float uGlE,uGale,uDuskN,uCtR;
vec3 nightC(vec3 d){ float e=max(d.y,0.); return uNight*(.35+.65*exp(-e*3.))+uNiW*exp(-e*9.)*(.55+.9*pow(sat(dot(normalize(d.xz+1e-5),vec2(-.20,-.98))*.5+.5),6.)); }
// what a ray meets of the bolts, the comets and the open shells
vec3 glowRay(vec3 p,vec3 r,float var){ vec3 c=vec3(0); float hl=max(length(r.xz),1e-3); vec2 rh=r.xz/hl;
 for(int i=0;i<6;i++){ if(uLn[i].w<=0.)continue; vec2 d=uLn[i].xz-p.xz; float al=dot(d,rh); if(al<=0.)continue; float m=abs(d.x*rh.y-d.y*rh.x),y=p.y+r.y/hl*al,w=(uDuskN>0.?.7+max(y,0.)*.11:1.1)+al*(.012+.05*sqrt(var)); c+=(uDuskN>0.?uLnC[i]*uLnC[i]/max(uLnC[i].r,1e-6):uLnC[i])*(uDuskN>0.?5.:1.)*exp(-m*m/(w*w))*smoothstep(-2.,3.,y)*smoothstep(uLn[i].w*1.05,uLn[i].w*.8,y)/w; }
 for(int i=0;i<8;i++){ if(uBu[i].w<=0.)continue; vec3 e=uBu[i].xyz-p; float R=uBu[i].w,a=dot(e,r); if(a<-R)continue; vec3 q=r*max(a,0.)-e; float d=length(q)/R; if(d<1.2){ float f=smoothstep(1.2,.86,d)*(.50+.5*d*d); vec3 n=(q-r*R*sqrt(max(1.-d*d,0.)))/R; float s=textureLod(tNoi,n*.93+float(i)*.17,0.).a; float st=smoothstep(.52,.80,s); c+=uBuC[i]*f*(.80+7.0*st)*(1.+uDuskN)/(R*R*12.); } }
 return c; }
vec3 lightAt(vec3 p,vec3 n){ vec3 c=vec3(0); for(int i=0;i<8;i++){ if(uBu[i].w<=0.)continue; vec3 e=uBu[i].xyz-p; float d2=dot(e,e); c+=uBuC[i]*max(0.,dot(n,e)/sqrt(d2)*.8+.2)/(d2+uBu[i].w*uBu[i].w*.2)/12.566; } for(int i=0;i<6;i++){ if(uLn[i].w<=0.)continue; vec3 e=vec3(uLn[i].x,uLn[i].w*.4,uLn[i].z)-p; float d2=dot(e,e); c+=uLnC[i]*uLn[i].w*(.25+.75*max(0.,dot(n,e)/sqrt(d2)))/(d2+60.)*.5; } return c; }
#ifdef BAY
// the lit shore as the water sees it: the strip around the camera, moved to where this ray really meets the shore
vec3 cityR(vec3 p,vec3 r,float lod){ float hl=max(length(r.xz),1e-3); vec2 rh=r.xz/hl,o=p.xz-uPanP.xz; vec2 q=rh; float az=atan(rh.x,-rh.y),D=textureLod(tPan,vec2(az/6.2831853+.5,.115),0.).a; if(D>20000.)D=3000.; for(int i=0;i<2;i++){ float t=max(D-dot(o,rh),20.); q=o+rh*t; az=atan(q.x,-q.y); float D1=textureLod(tPan,vec2(az/6.2831853+.5,.115),0.).a; if(D1<20000.)D=D1; } float lq=length(q),t=length(q-o),y=p.y+r.y/hl*t-uPanP.y; float v=(y/lq+.03)/.33; if(v<=0.||v>=1.)return vec3(0); return textureLod(tPan,vec2(az/6.2831853+.5,v),lod).rgb; }
#endif
vec3 reflC(vec3 p,vec3 r,float var){ r.y=abs(r.y)+.004; r=normalize(r); vec3 c=skyP(r,2.5)+nightC(r); float js=1.; for(int i=0;i<4;i++){ vec3 e=uJetS[i].xyz-p; float t=dot(e,r); if(t>0.){ float d=length(e-r*t),w=.25+t*sqrt(var)*1.4; js*=1.-.85*smoothstep(uJetS[i].w*.8+w,uJetS[i].w*.8-w,d)*min(1.,uJetS[i].w*uJetS[i].w/(w*w)); } } if(p.z>-1500.){ float t=3.; bool h=false; vec3 q; for(int i=0;i<44;i++){ q=p+r*t; if(q.y>345.||t>1500.)break; float d=sdfC(q); if(d<.8){h=true;break;} t+=max(d*.95,1.2); } if(h){ vec3 n=sdfN(q); float by=bedY(q); vec4 b=textureLod(tBeds,vec2(by/400.,.5),0.); vec3 alb=mix(vec3(.44,.21,.11),vec3(.52,.32,.19),b.b*.5+.5)*(1.-.35*step(.55,noi(vec3(q.x/47.,q.y/520.,q.z/47.)).r)); c=alb/PI*(sunCol*max(0.,dot(n,uSun))*sunCoarse(q+n*5.,uSun)+irr(q+n*7.,n)); } }
#ifdef BAY
 { vec3 k=cityR(p,r,1.5); c=c*smoothstep(-.01,.02,r.y)+k*uCtR; }
#endif
 c+=glowRay(p,r,var); return c*js; }
vec3 waterShade(vec3 p,vec3 rd,float t,vec3 jit,float jr){ float amt=seaAmt(p); float h,var,foam; vec3 g=waterG(p.xz,t,h,var,foam,amt); float brk=foam; vec3 n=normalize(vec3(-g.x,1.,-g.y)); vec3 v=-rd; if(dot(n,v)<.02)n=normalize(n+v*(.02-dot(n,v))*1.2);
 // one facet of the unresolved ripples per sample
 float a2=var*2.; float ph=jit.x*2.*PI,rr=sqrt(-log(max(1e-4,1.-jit.y))*a2); vec3 m=normalize(n+vec3(cos(ph)*rr,0.,sin(ph)*rr)); if(dot(m,v)<.02)m=n; float F=.02+.98*pow(1.-max(0.,dot(m,v)),5.); F*=1.-.25*sqrt(var); F=mix(F,pow(F,.55),uDuskN*.7);
 vec3 r=reflect(rd,m); vec3 refl=reflC(p,r,var);
 // a facet counts by the area it shows to the camera, and low reflected rays meet the next wave
 F*=mix(1.,min(2.2,max(0.,dot(m,v))/max(dot(n,v),.07))*mix(.30,1.,smoothstep(-.02,.24,reflect(rd,m).y)),amt*.92); refl*=mix(vec3(1.),vec3(.84,.97,1.12),amt*.6); float gale=uGale*amt; refl=mix(refl,lum(refl)*vec3(.70,.98,1.20)*.80,gale*.80);
 vec2 lu=(p.xz-cMin.xz)/(cMax.xz-cMin.xz); float land=lu.y>0.?mix(60.,textureLod(tDet,lu,0.).g*63.75,smoothstep(0.,.02,min(lu.y,min(lu.x,1.-lu.x)))):60.; vec3 deep=mix(vec3(.013,.023,.017),vec3(.0018,.0092,.0225),amt); vec3 I=p.z>-1420.?irr(p+vec3(0,6,0),vec3(0,1,0)):PI*mix(skyP(vec3(0,1,0),5.),skyP(normalize(vec3(uSun.x,.5,uSun.z)),5.),.35); float shw=1.; if(p.z>-1480.)shw=sunRock(p+vec3(0,.3,0),sunJ,1.); shw*=jetShadow(p);
#ifdef SHAFT
 shw*=cloudShade(p);
#endif
 shw*=1.-.8*gale; vec3 sunW=sunCol*shw;
 vec3 body=deep*(I+sunW*max(0.,uSun.y))*1.15; float sss=pow(sat(dot(rd,uSun)*.5+.5),4.)*sat(h*.5+.25)*amt; body+=vec3(.003,.018,.040)*sunW*sss*.52; body+=vec3(.10,.075,.04)*(I+sunW*uSun.y)*exp(-max(land,0.)*.35)*.5;
 vec3 hh=normalize(v+uSun); float nh=max(1e-3,dot(n,hh)); float tan2=(1.-nh*nh)/(nh*nh); float s2=var+.0006; float D=exp(-tan2/(2.*s2))/(2.*PI*s2*nh*nh*nh*nh); float Fh=.02+.98*pow(1.-max(0.,dot(v,hh)),5.); vec3 spec=sunW*Fh*D/(4.*max(.12,dot(n,v)));
 vec3 c=mix(body,refl,F)+spec/(1.+lum(spec)*.045); c+=vec3(.02,.03,.03)*flame(p,n); { vec3 fl=vec3(0); for(int i=0;i<5;i++){ vec3 e=mix(uFlA,uFlB,float(i)/3.)-p; float d2=dot(e,e); vec3 ld=e/sqrt(d2),h2=normalize(v+ld); float q=max(1e-3,dot(n,h2)),tn=(1.-q*q)/(q*q),sv=var*1.4+.0012; float D2=exp(-tn/(2.*sv))/(2.*PI*sv*q*q*q*q); fl+=(.02+.98*pow(1.-max(0.,dot(v,h2)),5.))*D2/(4.*max(.15,dot(n,v)))/(d2+6.); } c+=min(uFlC*fl*.3,vec3(30.)); } 
 { vec2 wv=vec2(-.588*p.x+.809*p.z,.809*p.x+.588*p.z); float n1=noi(vec3(p.xz/3.3,.35)).g,n2=noi(vec3(p.xz/1.07,.71)).r,fr=smoothstep(50.,420.,t); float web=mix(smoothstep(.38,.62,n1*.55+n2*.45),.42,fr); float st=noi(vec3(wv.x/8.,wv.y/95.,.15)).r*.62+n1*.38; foam=max(sat(foam*1.45)*web,mix(smoothstep(.56,.74,st),.12,fr)*smoothstep(-.9,.9,h)*.15*amt); }
 { float cr=foam; float n1=noi(vec3(p.xz/5.1,.2)).g,n2=noi(vec3(p.xz/37.,.6)).r; vec2 wv=vec2(-.588*p.x+.809*p.z,.809*p.x+.588*p.z); float n3=noi(vec3(wv.x/9.,wv.y/70.,.45)).g*.6+noi(vec3(wv.x/23.,wv.y/31.,.85)).r*.4; foam=max(foam,gale*smoothstep(.38,.72,brk*(.55+.9*n2)+.10*h)*mix(.25+.75*smoothstep(.35,.65,n1),.50*smoothstep(.47,.66,n3),smoothstep(60.,300.,t))); } float fm=max(foam,wake(p.xz,n)); float shore=exp(-max(land-.6,0.)*.62)*(.35+.65*noi(vec3(p.xz/23.,uTime*.05)).a); fm=max(fm,smoothstep(.25,.7,shore)); vec3 fa=textureLod(tScan,vec3(p.xz/9.,4.),clamp(log2(max(t,1.)*.1),0.,6.)).aaa; fm=sat(fm*(.5+fa.x)); vec3 LA=lightAt(p,normalize(vec3(n.x*2.,n.y,n.z*2.))); c+=LA*vec3(.010,.022,.026); c=mix(c,vec3(.72)/PI*(sunW*(uSun.y*.6+.25)+I+LA*PI),fm*.85); return c; }
bool hitWater(vec3 ro,vec3 rd,out float th){ float top=3.4*uSea*max(uWA.x,uWA.y*.6); float t; if(rd.y>-.0004)return false; t=max(0.,(ro.y-top)/-rd.y); float tb=(ro.y+3.2*uSea*max(uWA.x,uWA.y*.6)+.01)/-rd.y; th=ro.y/-rd.y; if(uSea<.01||(ro+rd*t).z>-880.&&(ro+rd*tb).z>-880.)return true; float a=t,dt=(tb-t)/26.,pr=1.; for(int i=0;i<26;i++){ float q=a+dt*float(i+1); vec3 p=ro+rd*q; float amt=seaAmt(p),px=max(q*.0008*uLodK,.01); float h=textureLod(tW0,p.xz/uWL.x,max(0.,log2(px/(uWL.x/512.)))).x*amt*uWA.x+textureLod(tW1,p.xz/uWL.y,max(0.,log2(px/(uWL.y/512.)))).x*mix(.16,1.,amt)*uWA.y; float d=p.y-h; if(d<0.){ th=q-dt*(-d)/(pr-d+1e-4); return true; } pr=d; } th=tb; return true; }
void main(){ ivec2 ip=ivec2(gl_FragCoord.xy); float tau=shutterTime(ip); vec3 ro,rd; camRay(gl_FragCoord.xy,tau,ro,rd); vec2 b2=blue(ip+ivec2(17,41)); vec2 b3=blue(ip+ivec2(5,23)); 
 vec3 tx=normalize(cross(uSun,vec3(0,1,0))),ty=cross(tx,uSun); float sr=sqrt(b2.x)*.0047,sa=b2.y*2.*PI; sunJ=normalize(uSun+tx*cos(sa)*sr+ty*sin(sa)*sr); sunCol=uSunE*uSunT*transm(uPh+max(ro.y,0.)*.001,uSun.y);
 float th=1e9,tw=1e9; bool hr=false,hw=false; 
 hw=hitWater(ro,rd,tw);
 if(!hw)tw=1e9;
#ifdef CANYON
 hr=hitRock(ro,rd,1.,min(tw,3600.),b3.x,th);
#endif
 if(hr){ 
#ifdef ENV
 o=vec4(rockShade(ro+rd*th,rd,th,false),th);
#else
 o=vec4(rockShade(ro+rd*th,rd,th,true),th);
#endif
 }
 else if(hw&&tw<60000.){ vec3 p=ro+rd*tw; o=vec4(waterShade(p,rd,tw,vec3(b3,b2.x),b2.y),tw); }
 else { vec3 c=vec3(0); float cs=dot(rd,uSun); if(cs>.9999892){ c=uSunE*uSunT*uSunT*transm(uPh+ro.y*.001,rd.y)*2500.; }
 c+=nightC(rd);
#ifdef ENV
 c+=glowRay(ro,rd,0.)*uGlE;
#endif
 o=vec4(c*min(1.,3000./max(c.r,max(c.g,max(c.b,1e-3)))),64000.); }
#ifdef BAY
#ifdef ENV
 { float az=atan(rd.x,-rd.z),te=rd.y/max(length(rd.xz),.01); vec2 pu=vec2(az/6.2831853+.5,(te+.03)/.33); if(pu.y>0.&&pu.y<1.){ vec4 P=textureLod(tPan,pu,3.); vec4 P0=textureLod(tPan,pu,0.); o.rgb=(P0.a<20000.&&P0.a<o.a?vec3(0):o.rgb)+P.rgb; } }
#else
 { vec4 C=texelFetch(tC,ip,0); if(C.a<o.a)o=C; else if(C.a>60000.)o.rgb+=C.rgb; else if(o.a>60000.)o.rgb+=C.rgb; }
#endif
#endif
 if(!(o.r>=0.&&o.g>=0.&&o.b>=0.))o=vec4(0,0,0,o.a>0.?o.a:64000.); o.rgb=min(o.rgb,vec3(6000.)); }`;
