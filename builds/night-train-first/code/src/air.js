// Sky, aurora, smoke, mist, headlamp beam and falling snow.
import * as THREE from 'three'
import {NOISE,FSQ_V} from './glsl.js'
import {pass} from './tex.js'
import {U,COMMON} from './uber.js'
import {TRACK,EXTU,GS} from './world.js'
const HF=THREE.HalfFloatType
export const AIR={tSkyM:{value:null},tVol:{value:null},uMoonW:{value:new THREE.Vector3(-.36,.25,-.90).normalize()},uSpeed:{value:21},uSmoke:{value:1},uMist:{value:1},uSnowI:{value:1},uAur:{value:1},uPl:{value:new THREE.Vector2(1,1)},uCup:{value:new THREE.Vector4(0,0,0,0)},uHum:{value:0},uHLo:{value:new THREE.Vector3(-8.6,0,-1.6)},uHHi:{value:new THREE.Vector3(8.6,2.95,1.6)},uHLan:{value:1},uSea:{value:0},uAurO:{value:new THREE.Vector2(3.1,0)}}
export const SKYGLSL=`
uniform sampler2D tSkyM;uniform vec3 uMoonW;
vec3 skyW(vec3 d,float lod){vec2 u=vec2(atan(d.z,d.x)/TAU+.5,asin(clamp(d.y,0.,1.))/(PI*.5));vec2 x=dFdx(u);return textureLod(tSkyM,vec2(u.x,max(u.y,.002)),lod).rgb;}
vec3 sky(vec3 d0){vec3 d=normalize(mat3(uWorld)*d0);vec3 c=skyW(d,0.);
 // stars
 if(d.y>0.){for(float k=0.;k<3.;k++){float S=k<.5?70.:k<1.5?150.:260.;vec3 q=d*S;vec3 id=floor(q);vec3 r=h33(id+k*31.);if(r.x>(k<.5?.93:k<1.5?.9:.86)){vec3 s=normalize(id+.2+.6*h33(id+7.+k));float a=length(d-s);float m=pow(r.y,9.)*13.+.22;float w=k<.5?.00062:.00042;c+=mix(vec3(.65,.78,1.),vec3(1.,.82,.62),r.z*r.z)*m*(k<.5?1.5:k<1.5?.5:.22)*exp(-a*a/(w*w))*smoothstep(0.,.22,d.y)*(1.-sat(dot(c,vec3(1.6))));}}}
 float m=dot(d,uMoonW);float R=.030;float a=acos(min(m,1.));if(a<R*1.1){vec3 t=normalize(cross(uMoonW,vec3(0,1,0))),b=cross(t,uMoonW);vec2 p=vec2(dot(d,t),dot(d,b))/R;float n=fbm2(p*1.7+4.),n2=fbm2(p*6.);float mare=smoothstep(.42,.62,n);float lm=smoothstep(1.,.965,length(p));c=mix(c,vec3(1.,.96,.88)*(2.9-1.35*mare)*(.8+.35*n2)*pow(max(1.-dot(p,p)*.55,0.),.35),lm);}
 return c;}
vec3 skyR(vec3 R,float r){vec3 d=normalize(mat3(uWorld)*R);if(d.y<0.){return mix(skyW(vec3(d.x,.02,d.z),4.)*.8,vec3(.05,.07,.11),sat(-d.y*2.));}vec3 c=skyW(d,r*7.);float m=sat(dot(d,uMoonW));float s=.0004+r*r*.35;c+=uMoonC*.0;return c;}
`
export class Sky{
  constructor(R){this.R=R;this.rt=new THREE.WebGLRenderTarget(3072,1024,{type:HF,depthBuffer:false,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,wrapS:THREE.RepeatWrapping});AIR.tSkyM.value=this.rt.texture
    this.m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,vertexShader:FSQ_V,uniforms:{...U,...AIR},fragmentShader:`precision highp float;in vec2 uv0;out vec4 o;uniform vec3 uMoonW;uniform float uTime,uAur;uniform vec2 uAurO;${NOISE}
float zn(vec2 p){return vn(p)*2.-1.;}
float curt(vec2 p,float t,out float al){vec2 w=vec2(zn(p*.22+vec2(t*.012,2.)),zn(p*.22+vec2(7.,-t*.010)))*1.9;vec2 q=p+w;float n=zn(q*vec2(.16,.34))+.45*zn(q*vec2(.4,.8)+4.)+.16*zn(q*2.1+t*.05);al=n;float a=abs(n);return exp(-a*34.)*1.25+.26*exp(-a*8.)*step(0.,n);}
void main(){float az=(uv0.x-.5)*TAU,el=uv0.y*PI*.5;vec3 d=vec3(cos(el)*cos(az),sin(el),cos(el)*sin(az));float y=d.y;
 float m=max(dot(d,uMoonW),0.);vec3 c=mix(vec3(.030,.058,.125),vec3(.0035,.0085,.027),pow(sat(y*1.25),.5));c+=vec3(.05,.075,.12)*exp(-y*11.);
 c+=vec3(.30,.42,.62)*(pow(m,900.)*.6+pow(m,90.)*.16+pow(m,9.)*.055);
 float mw=dot(d,normalize(vec3(.55,.45,-.2)));mw=exp(-mw*mw*26.);float dust=fbm2(vec2(az*3.,el*7.)+fbm2(vec2(az*5.,el*9.))*1.4);c+=vec3(.05,.065,.10)*mw*smoothstep(.3,.75,dust)*.55;
 vec3 au=vec3(0);float j=h21(gl_FragCoord.xy);if(y>.015){float N=46.;for(float i=0.;i<N;i++){float f=(i+j)/N;float h=1.+f*f*2.1;vec2 p=d.xz/(y+.055)*h*1.35;float L=length(p);float al;float k=curt(p+vec2(uTime*.02,0.),uTime,al);float ray=.22+1.1*pow(vn(vec2(p.x*9.+p.y*5.,p.y*9.-p.x*4.)+uTime*.10),2.)+.9*pow(vn(vec2(p.x*26.+p.y*11.,p.y*24.-p.x*9.)-uTime*.16),3.);float e=(h-1.)/2.1;vec3 co=mix(vec3(.06,1.,.42),vec3(.10,.55,.75),smoothstep(.1,.45,e));co=mix(co,vec3(.62,.12,.75),smoothstep(.32,.85,e));float v=smoothstep(0.,.035,e)*exp(-e*3.9);float patch0=smoothstep(.22,.62,fbm2(p*.16+uAurO+vec2(0.,uTime*.004)));au+=co*k*ray*v*patch0*exp(-L*.055);}au/=N;}
 c+=au*uAur*3.3*smoothstep(.015,.20,y);
 float ci=fbm2(d.xz/(y+.12)*1.4+vec2(uTime*.004,0.)+fbm2(d.xz/(y+.12)*3.)*.6);ci=smoothstep(.48,.85,ci)*smoothstep(.0,.25,y);c=mix(c,vec3(.05,.075,.125)*(1.+5.*pow(m,14.)+16.*pow(m,160.)),ci*.42);
 o=vec4(c,1.);}`})}
  render(){pass(this.R,this.m,this.rt)}
}
// Tiling 3D noise. r soft billows, g fine detail.
export function noise3(R,S=96){const rt=new THREE.WebGL3DRenderTarget(S,S,S,{depthBuffer:false});const t=rt.texture;t.format=THREE.RGBAFormat;t.minFilter=t.magFilter=THREE.LinearFilter;t.wrapS=t.wrapT=t.wrapR=THREE.RepeatWrapping;
  const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,vertexShader:FSQ_V,uniforms:{z:{value:0}},fragmentShader:`precision highp float;in vec2 uv0;out vec4 o;uniform float z;${NOISE}
float wor(vec3 p,float n){p*=n;vec3 i=floor(p),f=fract(p);float d=1e3;for(int a=-1;a<2;a++)for(int b=-1;b<2;b++)for(int c=-1;c<2;c++){vec3 g=vec3(a,b,c);vec3 r=g+h33(mod(i+g,n)+n)-f;d=min(d,dot(r,r));}return 1.-sqrt(d);}
float pn(vec3 p,float n){p*=n;vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);float s=0.;for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++){vec3 g=vec3(a,b,c);vec3 w=mix(1.-f,f,g);s+=w.x*w.y*w.z*h31(mod(i+g,n)+n*3.);}return s;}
void main(){vec3 p=vec3(uv0,z);float w=wor(p,4.)*.55+wor(p,8.)*.3+wor(p,16.)*.15;float q=pn(p,4.)*.5+pn(p,8.)*.28+pn(p,16.)*.15+pn(p,32.)*.07;float w2=wor(p,10.)*.6+wor(p,20.)*.4;o=vec4(sat(w*.62+q*.42-.02),w2,q,1.);}`})
  for(let i=0;i<S;i++){m.uniforms.z.value=(i+.5)/S;R.setRenderTarget(rt,i);const q=pass3(R,m,rt,i)}R.setRenderTarget(null);AIR.tVol.value=t}
const c3=new THREE.OrthographicCamera(-1,1,1,-1,0,1),s3=new THREE.Scene(),q3=new THREE.Mesh(new THREE.PlaneGeometry(2,2));q3.frustumCulled=false;s3.add(q3)
const pass3=(R,m,rt,i)=>{q3.material=m;R.setRenderTarget(rt,i);R.render(s3,c3)}
export class Volume{
  constructor(R,pipe){this.R=R;const u={...U,...AIR,...EXTU,tL:{value:null},tD:{value:pipe.gb.depthTexture},iVP:pipe.cu.iVP,cam:pipe.cu.cam,uIns:{value:0}};this.u=u
    this.m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,depthWrite:false,vertexShader:FSQ_V,uniforms:u,fragmentShader:`precision highp float;precision highp sampler3D;in vec2 uv0;out vec4 o;uniform sampler2D tL,tD;uniform mat4 iVP;uniform vec3 cam;uniform highp sampler3D tVol;uniform vec2 uPl;uniform float uS,uLen,uHead,uSpeed,uSmoke,uMist,uIns;uniform vec4 uCup;uniform float uHum,uSea,uHLan;uniform vec3 uHLo,uHHi;
${NOISE}${COMMON}${SKYGLSL}${TRACK}
vec3 roseC(vec2 q){float a=atan(q.y,q.x),r=length(q);float ring=r<.50?0.:r<1.18?1.:2.;float n=ring<.5?8.:16.;float id=floor((a/TAU+.5)*n)+ring*37.;float h=h11(id*1.7+3.);return h<.34?vec3(.22,.48,1.):h<.60?vec3(.50,.80,1.):h<.74?vec3(1.,.58,.18):h<.86?vec3(1.,.18,.22):vec3(.28,.95,.70);}
float hg(float c,float g){return (1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*c,1.5));}
// Plume in track space. x distance behind the chimney.
vec2 axisP(float d){return vec2(-.055*d-.0006*d*d,4.55+3.9*(1.-exp(-d*.13))+.062*d);}
float rad(float d){return .24+.125*pow(d,.86);}
float plume(vec3 t,vec3 w,out float base){float d=uS-2.62-t.x;base=-9.;if(d<-.3||d>260.)return 0.;d=max(d,0.);vec2 c=axisP(d);float r=rad(d);float pf=.5+.5*sin(t.x*2.05);r*=mix(1.,.78+.42*pf,smoothstep(34.,2.,d));vec2 q=vec2(t.z-c.x,t.y-c.y);float k=1.-length(q)/r;base=k;if(k<-.75)return 0.;
 float ag=d/uSpeed;vec3 sw=w-vec3(0.,ag*.55,0.);float s1=texture(tVol,sw*.205).r,s2=texture(tVol,sw*.062+.3).r;float n=mix(s1,s2,smoothstep(1.2,5.,r));float f=texture(tVol,sw*.55).g;
 float x=k+(n-.52)*2.5-(f-.5)*.35;float den=smoothstep(.02,.42,x);return den*mix(4.2,.34,smoothstep(0.,70.,d))*smoothstep(260.,90.,d)*smoothstep(-.3,.5,d);}
float spray(vec3 t,vec3 w){float d=uS-t.x;if(d<-1.||d>uLen+40.||t.y>2.6||t.y<-1.5||abs(t.z)>5.||(abs(t.z)<1.75&&t.y>1.1&&d>18.&&d<uLen))return 0.;float a=abs(t.z);float n=texture(tVol,vec3(w.x*.35,w.y*.5-uTime*.2,w.z*.35)).r;float e=exp(-max(a-1.1,0.)*.95)*exp(-max(t.y+.5,0.)*1.5);return e*smoothstep(.46,.78,n+.10*e)*.5*smoothstep(-1.,4.,d)*smoothstep(uLen+40.,uLen,d);}
void main(){vec3 col=textureLod(tL,uv0,0.).rgb;float dz=textureLod(tD,uv0,0.).r;vec4 p4=iVP*vec4(vec3(uv0,min(dz,.9999999))*2.-1.,1.);vec3 P=p4.xyz/p4.w;vec3 rd=P-cam;float D=length(rd);rd/=D;if(dz>=1.)D=1e5;
 mat3 Wm=mat3(uWorld);vec3 ro=(uWorld*vec4(cam,1.)).xyz,rw=normalize(Wm*rd);float mu=dot(rw,uMoonW);float jt=ign(gl_FragCoord.xy+3.)+uSub*.6180339;jt=fract(jt);
 // clear air haze, thicker toward the valley floor
 {float H=90.,b0=.00016*uMist;float k=rw.y/H;float tt=min(D,9000.);float od=b0*exp(-(ro.y+60.)/H)*(abs(k)>1e-5?(1.-exp(-k*tt))/k:tt)*1.9+tt*.000045*uMist;od=min(od,4.);float T=exp(-od);vec3 hz=skyW(normalize(vec3(rw.x,max(rw.y,.03)+.02,rw.z)),5.)*1.05+vec3(.24,.33,.48)*(pow(max(mu,0.),10.)*.16+pow(max(mu,0.),60.)*.18);if(dz<1.)col=mix(hz,col,T);}
 // drifting mist in the gorge
 if(uMist>0.){float y0=-64.,y1=-14.;float a=(y0-ro.y)/rw.y,b=(y1-ro.y)/rw.y;float t0=max(min(a,b),0.),t1=min(max(a,b),min(D,2600.));if(t1>t0){float T=1.;vec3 S=vec3(0);const float N=14.;for(float i=0.;i<N;i++){float f=(i+jt)/N;float t=t0+(t1-t0)*f*f;float dt=(t1-t0)*2.*f/N;vec3 w=ro+rw*t;float g=abs(w.x-${GS}.);float n=texture(tVol,vec3(w.x*.0042+uTime*.0012,w.y*.013,w.z*.0042)).r+.35*texture(tVol,w*.017+vec3(uTime*.003,0.,0.)).r;float q=smoothstep(.66,1.06,n-.011*(w.y+50.))*.030*smoothstep(-14.,-30.,w.y);float e=exp(-q*dt);vec3 Lc=uMoonC*(hg(mu,.45)*2.1+.05)+vec3(.030,.045,.075);S+=T*(1.-e)*Lc;T*=e;}col=col*T+S;}}
 // smoke, marched with steps that follow the distance to the plume
 if(uSmoke>0.){vec3 S=vec3(0);float T=1.;float t=.02+jt*.25;vec3 fr=onFire();for(int i=0;i<72;i++){if(t>D||t>620.||T<.015)break;vec3 w=ro+rw*t;vec3 k=toTrack(w);float d=uS-2.62-k.x;float dc=clamp(d,0.,260.);vec2 c=axisP(dc);float r=rad(dc);float s=length(vec2(k.z-c.x,k.y-c.y))-r*1.75;s=max(s,max(-d-.4,d-262.));
   float low=max(max(abs(k.z)-5.,k.y-2.6),max(-(uS-k.x)-1.,uS-k.x-uLen-40.));
   if(s>.25&&low>.25){t+=max(min(s,low)*.82,.12)*(.8+.4*jt);continue;}
   float bs;float de=plume(k,w,bs)*uSmoke;float sp=uIns>=1.?0.:spray(k,w)*uSmoke*(1.-uIns);float st=s<=.25?max(.07,r*.17):.45;st*=(.75+.5*fract(jt+float(i)*.618));float tot=de+sp;
   if(tot>.002){float od=0.;if(de>.002){float hs=r*.28;for(float j=1.;j<=4.;j++){vec3 ws=w+uMoonW*hs*(j-.5);float b2;od+=plume(toTrack(ws),ws,b2)*hs;}}
    float b3=0.,ou=0.;if(de>.002){vec3 wu=w+vec3(0.,r*.42,0.);ou=plume(toTrack(wu),wu,b3)*r*.8;}vec3 Lc=uMoonC*uPl.x*(exp(-od*1.0)*(hg(mu,.55)*3.4+.06)+exp(-od*.20)*.10)*1.5+mix(vec3(.010,.013,.022),vec3(.050,.085,.125),exp(-ou*1.3));
    float b=uS-k.x;float ex=max(abs(k.z)-1.5,0.);float up=k.y-2.8;float near=1./(1.+.30*(ex*ex+up*up));Lc+=vec3(1.,.47,.17)*carT(b)*mix(near*near,near*.8,uPl.y-1.)*.42*uPl.y*smoothstep(17.,26.,b)*smoothstep(uLen+3.,uLen-6.,b);
    Lc+=vec3(1.,.30,.06)*exp(-max(d,0.)*1.0)*1.6*(.55+.45*sin(uS*2.05))*step(-1.,d);Lc+=vec3(1.,.3,.07)*.30*exp(-abs(b-13.2)*.55)*exp(-abs(k.y-2.6)*1.1);Lc+=vec3(1.,.56,.25)*.30*smoothstep(.8,2.6,b)*smoothstep(14.,10.5,b)*exp(-abs(k.y-1.5)*1.1)/(1.+1.2*ex*ex);
    float f=-b;if(f>-2.){vec3 q=vec3(f+.5,k.y-3.35,k.z);float l=length(q);Lc+=vec3(1.,.82,.55)*smoothstep(.95,.995,q.x/l)*40./(l*l+6.);}
    float e=exp(-tot*st);S+=T*(1.-e)*Lc;T*=e;}
   t+=st;}col=col*T+S;}
 // headlamp beam, sampled around the closest point to the lamp
 if(uHead>0.&&uIns<1.){float a=(uS-1.1)/TR;vec3 lp=vec3(sin(a)*TR,3.98,TR-cos(a)*TR),ld=vec3(cos(a),-.018,sin(a));vec3 q=lp-ro;float tc=dot(q,rw);float dd=sqrt(max(dot(q,q)-tc*tc,.0004));float Dm=min(D,400.);float A=atan((0.-tc)/dd),B=atan((Dm-tc)/dd);vec3 S=vec3(0);for(float i=0.;i<10.;i++){float x=mix(A,B,(i+jt)/10.);float t=tc+dd*tan(x);vec3 w=ro+rw*t;vec3 v=w-lp;float l=length(v);float cs=dot(v/l,ld);float cone=smoothstep(.975,.9995,cs);cone*=cone*1.3;float n=.55+.9*texture(tVol,w*.05+vec3(uTime*.05,0.,0.)).r;float ph=hg(dot(rw,-v/l)*-1.,.6);S+=vec3(1.,.80,.52)*cone*n*(hg(dot(v/l,-rw),.72)*.8+.10)*exp(-l*.010)*smoothstep(0.,3.,l)*(B-A)/10./dd;}col+=S*uHead*2.6*(1.-uIns);}
 if(uHum>0.){ // moonbeams in the damp air of the greenhouse
  vec3 lo=uHLo,hi=uHHi;vec3 a=(lo-cam)/rd,b=(hi-cam)/rd;vec3 mn=min(a,b),mx=max(a,b);float t0=max(max(mn.x,max(mn.y,mn.z)),0.),t1=min(min(mx.x,min(mx.y,mx.z)),D);
  if(t1>t0){float m2=dot(rd,uMoon);vec3 S=vec3(0);float T=1.;const float N=30.;float dt=(t1-t0)/N;for(float i=0.;i<N;i++){vec3 w=cam+rd*(t0+(i+jt)*dt);float n=.35+1.1*texture(tVol,w*vec3(.30,.42,.30)+vec3(uTime*.012,-uTime*.008,0.)).r;vec4 q=uMoonM*vec4(w,1.);vec3 c=q.xyz*.5+.5;float sh=step(c.z-uMoonP.z,textureLod(tMoon,c.xy,0.).r);
   float de=uHum*n;vec3 tn=vec3(1.);if(uHLan<.5&&sh>0.){vec3 h=w+uMoon*((-8.6-w.x)/uMoon.x);tn=mix(vec3(.86,.93,1.),roseC(vec2(-h.z,h.y-6.85)),.62);}vec3 Lc=uMoonC*tn*sh*(hg(m2,.55)*9.+.45)+vec3(.010,.020,.020);if(uHLan>0.)for(float k=-1.;k<=2.;k++){vec3 L=vec3(k*4.3-2.15,2.18,mod(k,2.)<.5?.5:-.5)-w;Lc+=vec3(1.,.56,.22)*.06/(dot(L,L)+.02);}
   float e=exp(-de*dt);S+=T*(1.-e)*Lc;T*=e;}col=col*T+S;}}
 if(uSea>0.){ // water outside the glass tunnel: absorption, glow and light shafts
  vec2 q=cam.yz-vec2(1.,0.),v=rd.yz;float A=dot(v,v),B=dot(q,v),C=dot(q,q)-2.62;float h=B*B-A*C;if(h>0.){float te=(-B+sqrt(h))/max(A,1e-6);float xe=cam.x+rd.x*te;if(te>0.&&abs(xe)<8.62&&D>te){
   float len=min(D-te,90.);vec3 sig=vec3(.170,.052,.034);vec3 T=exp(-sig*len);float up=rd.y*.5+.5;vec3 wc=mix(vec3(.0008,.0070,.0210),vec3(.0070,.078,.135),pow(up,1.7));wc+=vec3(.06,.34,.42)*pow(max(dot(rd,uMoon),0.),5.)*.42;
   vec3 S=vec3(0);const float N=22.;vec3 tx=normalize(cross(uMoon,vec3(0,0,1))),ty=cross(uMoon,tx);for(float i=0.;i<N;i++){float f=(i+jt)/N;float t=len*f*f*.55;float dt=len*.55*2.*f/N;vec3 w=cam+rd*(te+t);vec2 p=vec2(dot(w,tx),dot(w,ty));float r1=texture(tVol,vec3(p*.050,uTime*.010)).b,r2=texture(tVol,vec3(p*.13+.4,uTime*.018)).b;float ra=smoothstep(.50,.74,r1*.62+r2*.46);vec4 m=uMoonM*vec4(w,1.);vec3 c=m.xyz*.5+.5;float sh=(any(lessThan(c.xy,vec2(0)))||any(greaterThan(c.xy,vec2(1))))?1.:step(c.z-uMoonP.z,textureLod(tMoon,c.xy,0.).r);S+=exp(-sig*t*1.1)*ra*sh*dt*vec3(.040,.170,.200)*(.35+1.4*pow(max(dot(rd,uMoon),0.),2.))*exp(-max(5.-w.y,0.)*.05);}
   col=col*T+wc*(1.-T)+S*.80;}}}
 if(uCup.w>0.){vec3 c0=uCup.xyz;vec2 q=cam.xz-c0.xz,dv=rd.xz;float A=dot(dv,dv),B=dot(q,dv),C=dot(q,q)-.0225;float h=B*B-A*C;if(h>0.){h=sqrt(h);float a=max((-B-h)/A,0.),b=min((-B+h)/A,D);if(b>a){float T=1.;vec3 S=vec3(0);for(float i=0.;i<26.;i++){float t=a+(b-a)*(i+jt)/26.;vec3 w=cam+rd*t-c0;if(w.y<0.||w.y>.46)continue;float y=w.y;vec3 s=vec3(w.x,y-uTime*.16,w.z);float w1=texture(tVol,s*vec3(1.5,.9,1.5)).b-.5,w2=texture(tVol,s*vec3(1.5,.9,1.5)+.37).b-.5;vec2 p=w.xz+vec2(w1,w2)*(.10*y+.5*y*y)*2.2;float r=.026+.12*y;float de=smoothstep(1.,.1,length(p)/r);float n=texture(tVol,s*vec3(3.6,2.1,3.6)+.1).r*.6+texture(tVol,vec3(p*9.,y*2.2-uTime*.36).xzy).g*.5;de*=smoothstep(.50,.86,n)*smoothstep(0.,.02,y)*smoothstep(.46,.10,y);float e=exp(-de*26.*uCup.w*(b-a)/26.*3.);vec3 Lc=vec3(1.,.70,.42)*(1.5/(1.+30.*dot(w-vec3(0.,.35,.33),w-vec3(0.,.35,.33))))+vec3(.12,.11,.13);S+=T*(1.-e)*Lc;T*=e;}col=col*T+S;}}}
 o=vec4(min(col,vec3(400.)),1.);}`.replace('void main(){vec3 col','vec3 onFire(){return vec3(1.,.3,.06);}\nvoid main(){vec3 col')})}
  run(src,dst){this.u.tL.value=src.texture;pass(this.R,this.m,dst)}
}
export function snowfall(parent,n=15000){
  const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3));g.setIndex([0,1,2,0,2,3]);const a=new Float32Array(n*4);let s=1;const r=()=>(s=(s*16807)%2147483647)/2147483647;for(let i=0;i<n*4;i++)a[i]=r();g.setAttribute('seed',new THREE.InstancedBufferAttribute(a,4));g.instanceCount=n
  const u={...U,...AIR,...EXTU,tD:{value:null},uCamW:{value:new THREE.Vector3()},uInv:{value:new THREE.Matrix4()},uPix:{value:.001},uFoc:{value:30},uAp:{value:0},uDrift:{value:new THREE.Vector3()},uStep:{value:0}}
  const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,transparent:true,depthTest:false,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor,uniforms:u,vertexShader:`in vec4 seed;out vec2 q;out vec4 cc;uniform vec3 uCamW,uDrift;uniform float uStep;uniform mat4 uInv,uWorld;uniform float uTime,uS,uLen,uPix,uHead,uSnowI,uFoc,uAp;uniform vec3 uMoonC,uMoonW;
#define PI 3.14159265
${TRACK}
void main(){float k=seed.w;float B=k<.34?6.:k<.67?22.:80.;float sz=k<.34?.0042:k<.67?.0075:.014;sz*=.6+.8*fract(seed.x*71.3);
 vec3 v=vec3(1.4,-1.5-.9*fract(seed.y*37.),.9);vec3 p=seed.xyz*B+v*uTime+vec3(sin(uTime*1.7+seed.x*40.),0.,cos(uTime*1.4+seed.z*40.))*.16;p=mod(p-uCamW,B)-B*.5+uCamW;
 vec4 A=uInv*vec4(p,1.);bool in0=abs(A.x)<9.9&&abs(A.z)<1.76&&A.y>-.4&&A.y<3.1;vec3 t=toTrack(p);float b=uS-t.x;bool tr=b>0.&&b<uLen&&abs(t.z)<1.6&&t.y<4.2;
 vec4 c=viewMatrix*A;float d=-c.z;vec4 c2=viewMatrix*(uInv*vec4(p+(v-uDrift)*uStep,1.));vec2 sv=c2.xy/max(-c2.z,.05)*d-c.xy;float sl=length(sv);vec2 sd=sl>1e-5?sv/sl:vec2(1.,0.);float r=max(sz,d*uPix*.62)+uAp*abs(d-uFoc)/uFoc*.42;float al=sz*sz/(r*r);al*=smoothstep(.12,.5,d)*smoothstep(B*.5,B*.36,length(p-uCamW));
 vec3 L=uMoonC*.42+vec3(.05,.075,.12);float ex=max(abs(t.z)-1.6,.15);if(b>18.&&b<uLen)L+=vec3(1.,.52,.2)*carT(b)*1.5/(1.+ex*ex+pow(t.y-2.8,2.));
 vec3 h=vec3(-b+.5,t.y-3.35,t.z);float l=length(h);L+=vec3(1.,.8,.52)*uHead*smoothstep(.965,.998,h.x/l)*220./(l*l+12.);
 cc=vec4(L,al*uSnowI/(1.+sl/(r*2.6)));q=position.xy;c.xy+=sd*(q.x*r*1.3+sign(q.x)*sl*.5)+vec2(-sd.y,sd.x)*q.y*r*1.3;gl_Position=(in0||tr||d<.1)?vec4(2.,2.,2.,1.):projectionMatrix*c;}`,
  fragmentShader:`precision highp float;in vec2 q;in vec4 cc;out vec4 o;uniform sampler2D tD;void main(){if(gl_FragCoord.z>texelFetch(tD,ivec2(gl_FragCoord.xy),0).r)discard;float a=smoothstep(1.,.25,length(q))*cc.a;o=vec4(cc.rgb*a,a*.6);}`})
  const M=new THREE.Mesh(g,m);M.frustumCulled=false;M.layers.set(5);parent.add(M);return{u,M}
}
