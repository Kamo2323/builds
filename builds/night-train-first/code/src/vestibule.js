// The gangways between carriages. Two sliding doors with etched glass, so each new world opens like a curtain.
import * as THREE from 'three'
import {Kit,V,M,PI,TAU,mix,clamp,smooth,rng,rbox,lathe,tube,cyl,torus,ball,shape,rrect,extrude,param} from './kit.js'
import {bake,WALNUT,METAL} from './tex.js'
import {uber} from './uber.js'
export const DX=8.6 // door plane in car coordinates
// uVL: lamp in the gangway. uDL, uDC: light from inside the carriage the camera is in.
export const VU={uVL:{value:new THREE.Vector3()},uDL:{value:new THREE.Vector3()},uDC:{value:new THREE.Color(0,0,0)}}
const THEME=`uniform vec3 uVL,uDL,uDC;
vec3 interior(vec3 P){return pl(P,uVL,vec3(1.,.58,.26)*.80,.012)*uLampI+pl(P,uDL,uDC,.35);}
vec3 amb(vec3 P,vec3 N){float a=smoothstep(2.6,.6,length(P-uVL)),b=smoothstep(3.2,.6,length(P-uDL));return vec3(.075,.040,.020)*(.35+.65*a)*(.75+.25*N.y)+uDC*.050*b;}
float moonK(vec3 P){return 0.;}
`
// Etched pictures, one for each world. Distance below zero is frosted glass.
const ART=[`float d=1e3;for(int i=0;i<6;i++){float a=float(i)*1.0472+.52;vec2 r=rot(a)*(q-vec2(0.,.10));r.x-=.02;float t=sat(r.x/.21);d=min(d,max(abs(r.y)-.052*pow(sin(PI*pow(t,.7)),.8),max(-r.x,r.x-.21)));}d=max(d,-(abs(length(q-vec2(0.,.10))-.10)-.003));for(int i=0;i<7;i++){float y=-.42+float(i)*.055;float s=mod(float(i),2.)<.5?1.:-1.;vec2 r=rot(-s*.75)*(vec2(q.x*1.,q.y)-vec2(0.,y));r.x*=s;float t=sat(r.x/.12);d=min(d,max(abs(r.y)-.026*pow(sin(PI*pow(t,.6)),.8),max(-r.x,r.x-.12)));}d=min(d,max(abs(q.x)-.004,abs(q.y+.2)-.26));`,
`float d=1e3;for(int i=0;i<6;i++){float y=-.40+float(i)*.052;d=min(d,abs(q.y-y-.018*sin(q.x*26.+float(i)*1.3))-.0045);}vec2 w=q-vec2(0.,.14);float a=atan(w.x,w.y+.16),l=length(w+vec2(0.,.16));float sh=max(l-.30-.012*cos(a*18.),abs(a)-1.02);d=min(d,max(sh,-(abs(fract(a*9.)-.5)*.10*l/.3-.006)));d=min(d,length((w+vec2(0.,.17))*vec2(1.,1.4))-.035);for(int i=0;i<5;i++)d=min(d,abs(length(q-vec2(-.17+.085*float(i),-.06+.035*sin(float(i)*2.1)))-.012-.004*float(i/2))-.002);`,
`float d=1e3;vec2 w=q-vec2(0.,.02);w.x=abs(w.x);float top=.10+.05*sin(w.x*13.),bt=-.12+.05*sin(w.x*13.);d=max(max(w.y-top,bt-w.y),max(w.x-.235,.006-w.x));for(int i=0;i<5;i++)d=max(d,-(max(abs(w.y-.07-.05*sin(w.x*13.)+float(i)*.036)-.003,max(.03-w.x,w.x-.205))));vec2 f=q-vec2(0.,.26);float k=length(f*vec2(1.6-.9*smoothstep(-.05,.12,f.y),1.))-.075+.35*max(f.y-.02,0.)*step(0.,f.y);d=min(d,k);for(int i=0;i<16;i++){float a=float(i)/16.*TAU;vec2 r=rot(a)*(q-vec2(0.,.24));d=min(d,max(abs(r.y)-.0018,max(.15-r.x,r.x-(mod(float(i),2.)<.5?.23:.19))));}d=min(d,max(abs(abs(q.y+.30)-.02)-.003,abs(q.x)-.2));`,
`float d=1e3;vec2 w=q-vec2(0.,.06);float l=length(w),a=atan(w.y,w.x);for(int i=0;i<4;i++){float R=.075+.055*float(i);d=min(d,abs(l-R)-.0024);float b=float(i)*2.2+.6;d=min(d,length(w-R*vec2(cos(b),sin(b)))-.011-.004*float(i));}float st=l-.034*(.6+.4*cos(a*8.));d=min(d,st);for(int i=0;i<11;i++){vec2 r=h22(vec2(float(i)*3.1,7.));vec2 c=vec2((r.x-.5)*.46,i<5?.36+.11*r.y:-.46+.22*r.y);vec2 e=abs(q-c);d=min(d,max(e.x*e.y*260.-.018,max(e.x,e.y)-.018));d=min(d,length(q-c)-.004);}`]
const GLOW=[['vec3(.16,.62,.22)','vec3(.62,1.,.42)'],['vec3(.02,.34,.62)','vec3(.30,.95,1.15)'],['vec3(.95,.46,.14)','vec3(1.25,.82,.42)'],['vec3(.22,.18,.80)','vec3(.80,.72,1.45)']]
export function materials(R){
  const t=THEME,T={w:bake(R,[1.5,.75],[1024,512],WALNUT),m:bake(R,[.5,.5],[512,512],METAL)},m={}
  const glow=i=>i===1?`fl=.55+1.1*pow(.5+.5*sin(q.x*21.+sin(q.y*17.+uTime*1.6)*1.7+uTime)*sin(q.y*19.-uTime*1.3+sin(q.x*15.)*1.5),2.);`:i===2?`fl=.78+.22*sin(uTime*9.)*sin(uTime*5.3+q.y*4.);`:i===0?`fl=.70+.5*fbm2(q*6.+vec2(uTime*.2,0.));`:`fl=.75+.35*sin(uTime*1.4+q.y*5.);`
  ART.forEach((a,i)=>{m['vglass'+i]=uber({col:[.2,.22,.25],r:.3,f0:.06,layer:1,theme:t,uniforms:VU,hook:`vec2 q=vUv;${a}float fr=1e3;for(int i=0;i<3;i++){vec2 e=abs(q)-vec2(.262-.018*float(i),.494-.018*float(i));fr=min(fr,abs(max(e.x,e.y))-.0015);}vec2 cq=abs(q)-vec2(.20,.43);fr=min(fr,abs(length(cq)-.028)-.002);d=min(d,fr);float et=smoothstep(.0015,-.0015,d);float fl=1.;${glow(i)}float hz=fbm2(q*3.+9.);em=mix(${GLOW[i][0]}*.55,${GLOW[i][1]}*1.75,et)*fl*(.75+.5*hz)*(1.-.35*length(q*vec2(1.4,.8)))*1.15;rough=mix(.10,.65,et);`})})
  Object.assign(m,{vwood:uber({tex:T.w,r:1.,f0:.05,theme:t,uniforms:VU}),vwoodD:uber({tex:T.w,col:[.45,.40,.38],r:1.15,theme:t,uniforms:VU}),vbrass:uber({tex:T.m,col:[1.,.66,.26],m:1,r:.24,theme:t,uniforms:VU}),vleather:uber({double:true,col:[.085,.018,.016],r:.46,f0:.05,theme:t,uniforms:VU,hook:`float n=vn(vUv*vec2(90.,90.))*.5+vn(vUv*vec2(210.,210.))*.5;col*=.6+.7*n;rough+=.15*n;cav=.5+.5*abs(cos(vO.x*PI/.15));`}),
    vfloor:uber({tex:T.m,col:[.62,.42,.2],m:1,r:.5,theme:t,uniforms:VU,hook:`vec2 f=fract(vUv*18.)-.5;float s=mod(floor(vUv.x*18.)+floor(vUv.y*18.),2.)<.5?1.:-1.;vec2 k=rot(.785*s)*f;float st=smoothstep(.02,-.02,max(abs(k.x)-.40,abs(k.y)-.085));rough=mix(.62,.26,st);col*=mix(.35,1.,st);`}),
    vbulb:uber({em:[20,11.5,4.6],layer:1,theme:t,uniforms:VU})});return m
}
// Built for the +x end of a car. Seen from both sides.
const leafKit=i=>{const k=new Kit(),d=rrect(.84,2.07,.19,.012,0,1.02);d.holes.push(rrect(.56,1.02,.12,.04,0,1.36,THREE.Path));const T=M(0,0,0,0,PI/2,0);const sw=extrude(d,.034,.004);k.add('vwood',sw,M(DX+.058,0,0,0,PI/2,0))
  for(const[x,s]of[[DX+.052,-1],[DX+.096,1]]){const g=rrect(.595,1.055,.135,.05,0,1.36);g.holes.push(rrect(.55,1.01,.115,.035,0,1.36,THREE.Path));k.add('vbrass',extrude(g,.006,.003,16),M(x-.003,0,0,0,PI/2,0));k.add('vbrass',rbox(.005,.20,.76,.002,1),M(x,.14,0));const p=rrect(.56,.48,.04);p.holes.push(rrect(.535,.455,.03,.03,0,0,THREE.Path));k.add('vbrass',extrude(p,.003,.001),M(x-.001,.51,0,0,PI/2,0));k.add('vbrass',tube([[x,1.10,-.345],[x+s*.045,1.10,-.345],[x+s*.050,1.05,-.345],[x+s*.050,.90,-.345],[x+s*.045,.85,-.345],[x,.85,-.345]],.0085,22,10))}
  const g=new THREE.PlaneGeometry(.57,1.03);{const u=g.attributes.uv,q=g.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,q.getX(i),q.getY(i))}for(const[x,ry]of[[DX+.070,-PI/2],[DX+.080,PI/2]])k.add('vglass'+i,g,M(x,1.36,0,0,ry,0));return k}
const frameKit=()=>{const k=new Kit(),a=rrect(1.50,2.46,.10,.012,0,1.21);a.holes.push(rrect(.82,2.04,.18,.012,0,1.02,THREE.Path));k.add('vwoodD',extrude(a,.02),M(DX+.108,0,0,0,PI/2,0));const b=rrect(.96,2.13,.25,.012,0,1.055);b.holes.push(rrect(.83,2.045,.185,.012,0,1.02,THREE.Path));k.add('vbrass',extrude(b,.014,.005,20,3),M(DX+.130,0,0,0,PI/2,0));k.add('vbrass',rbox(.16,.012,.84,.004,1),M(DX+.07,.004,0));return k}
const shellKit=()=>{const k=new Kit(),L=1.22,W=.64,H=2.30,n=120,c=v=>{const a=v*PI;const x=Math.cos(a),y=Math.sin(a);return[Math.sign(x)*Math.pow(Math.abs(x),.34)*W,Math.pow(y,.40)*H]}
  k.add('vleather',param((u,v)=>{const x=mix(-L,L,u),q=c(v),f=1+.045*Math.pow(Math.abs(Math.sin(x*PI/.15)),.7);return[x,q[1]*(.985+.03*(f-1)/.045),q[0]*f]},260,64,(u,v)=>[u*2.4,v*5.]));for(const s of[-1,-.333,.333,1]){const p=[];for(let i=0;i<=60;i++){const q=c(i/60);p.push([s*(L-.02),q[1]-.02,q[0]*.965])}k.add('vbrass',tube(p,.016,110,8))}
  const f=new THREE.PlaneGeometry(L*2+.1,W*2);f.rotateX(-PI/2);const u=f.attributes.uv,p=f.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,p.getX(i),p.getZ(i));k.add('vfloor',f);k.add('vbrass',lathe([[0,0],[.095,0],[.10,-.012],[.07,-.03],[.065,-.035],[0,-.035]],32),M(0,2.285,0));k.add('vbulb',lathe([[0,-.095],[.030,-.088],[.052,-.060],[.058,-.034],[0,-.030]],28),M(0,2.285,0))
  for(const s of[-1,1])k.add('vbrass',tube([[-L+.12,.98,s*.60],[-L+.18,.98,s*.565],[L-.18,.98,s*.565],[L-.12,.98,s*.60]],.012,20,8));return k}
// One gangway: shell, the rear door of the carriage ahead and the front door of the one behind.
export function build(mats,parent,i){
  const mk=ks=>{const g=new THREE.Group();g.matrixAutoUpdate=false;for(const k of ks)k.mesh(mats,g);parent.add(g);return g},o={shell:mk([shellKit()]),a:mk([frameKit()]),b:mk([frameKit()]),la:mk([leafKit(i)]),lb:mk([leafKit(i)])};o.all=[o.shell,o.a,o.b,o.la,o.lb];return o
}
