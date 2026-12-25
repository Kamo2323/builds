// Carriage 2. An overgrown glasshouse under the moon. Same frame as the dining car: x along the car, y up, z across.
import * as THREE from 'three'
import {Kit,V,M,PI,TAU,mix,clamp,smooth,rng,rbox,lathe,tube,cyl,torus,ball,shape,rrect,extrude,param} from './kit.js'
import {bake} from './tex.js'
import {uber,glass} from './uber.js'
export const HL=8.6
const TILES=`Mat mat(vec2 u){vec2 p=u*S;vec2 g=u*vec2(4.,4.);vec2 id=floor(g),f=fract(g)-.5;float n=tf(u*9.,vec2(9)),n2=tf(u*40.+3.,vec2(40));float a=atan(f.y,f.x),l=length(f);
 vec3 ivory=vec3(.50,.45,.35),ink=vec3(.030,.045,.050),teal=vec3(.035,.16,.15),rust=vec3(.36,.12,.05);vec3 c=ivory;float e=.012;
 float star=l-.30*(.72+.28*cos(a*8.));c=mix(c,teal,smoothstep(e,-e,star));c=mix(c,ivory*.95,smoothstep(e,-e,l-.15*(.8+.2*cos(a*8.+PI))));c=mix(c,rust,smoothstep(e,-e,l-.075));
 vec2 q=.5-abs(f);float cr=length(q);c=mix(c,ink,smoothstep(e,-e,cr-.20));c=mix(c,ivory,smoothstep(e,-e,cr-.15));c=mix(c,teal,smoothstep(e,-e,cr-.10));c=mix(c,ink,smoothstep(e,-e,abs(abs(f.x)+abs(f.y)-.58)-.012));
 float gr=min(q.x,q.y);float gm=smoothstep(.006,.016,gr);c*=.72+.5*n;c=mix(vec3(.06,.055,.045),c,gm);float moss=smoothstep(.50,.66,n+.35*smoothstep(.05,.0,gr)-.10);c=mix(c,vec3(.030,.062,.016)*(.6+.9*n2),moss);
 return Mat(c,mix(.16+.25*n,.95,moss),0.,gm*.0012+moss*(.004+.006*n2),mix(.7,1.,gm));}`
const SOIL=`Mat mat(vec2 u){float n=tf(u*10.,vec2(10)),n2=tf(u*46.,vec2(46));vec3 c=mix(vec3(.030,.020,.013),vec3(.075,.050,.030),n2);float m=smoothstep(.48,.62,n);c=mix(c,vec3(.035,.075,.018)*(.5+1.1*n2),m);return Mat(c,.95,0.,n*.03+n2*.012,.6+.4*n2);}`
// Lanterns hang at these places.
export const LANT=[[-6.45,2.18,-.5],[-2.15,2.18,.5],[2.15,2.18,-.5],[6.45,2.18,.5]]
const THEME=`
vec3 interior(vec3 P){vec3 s=vec3(0);${LANT.map(l=>`s+=pl(P,vec3(${l.map(v=>v.toFixed(2))}),vec3(1.,.55,.21)*1.35,.012);`).join('')}return s*uLampI;}
vec3 amb(vec3 P,vec3 N){float h=smoothstep(-.1,1.7,P.y);vec3 up=vec3(.030,.105,.085)*1.15+vec3(.02,.03,.07),dn=vec3(.006,.013,.008);vec3 a=mix(dn,up,N.y*.5+.5)*(.22+.78*h);a+=vec3(.10,.050,.018)*.28*(1.-h);a+=vec3(.010,.085,.095)*exp(-abs(P.y-.50)*5.)*exp(-abs(abs(P.z)-.60)*3.2);return a*1.30;}
float moonK(vec3 P){return 3.1;}
`
const sway=`{float ph=dot(p.xyz,vec3(1.1,.4,1.7));float k=smoothstep(.0,1.6,length(position))*.020;p.x+=sin(uTime*1.5+ph*2.1)*k;p.z+=cos(uTime*1.2+ph*2.7)*k;p.y+=sin(uTime*2.3+ph*3.)*k*.45;{vec2 q=vec2(p.z,p.y-1.40);float l=length(q);if(l<.74)p.zy=vec2(0.,1.40)+q/max(l,.001)*mix(.50,.74,l/.74);}}`
export function materials(R){
  const T={tiles:bake(R,[.84,.84],[2048,2048],TILES),soil:bake(R,[1.2,1.2],[1024,1024],SOIL)},t=THEME,leafK=(v,extra='')=>`float ax=abs(vUv.y);float mid=smoothstep(.030,.006,ax);float vn1=abs(fract(vUv.x*${v}-ax*1.6)-.5);float ve=smoothstep(.09,.0,vn1)*.55;col*=(.62+.75*vId)*(1.+.9*mid+.45*ve)*(.82+.4*fbm2(vUv*vec2(9.,5.)+vId*9.));rough+=.12*ve;float dewn=vn(vO.xz*260.+vO.y*130.);float dew=smoothstep(.93,.97,dewn);rough=mix(rough,.06,dew);${extra}`
  const L=(col,o={})=>uber({col,r:.36,f0:.045,double:true,tr:.62,theme:t,deform:sway,hook:leafK(o.v||'9.',o.x||''),...o.u})
  return{
    gtile:uber({tex:T.tiles,r:1,bump:1,theme:t}),gsoil:uber({tex:T.soil,r:1,bump:1.5,theme:t}),
    giron:uber({col:[.10,.155,.135],r:.42,f0:.05,theme:t,hook:`float n=fbm2(vO.xy*11.+vO.z*7.);col=mix(col,vec3(.17,.085,.035),smoothstep(.60,.78,n)*.75);col=mix(col,vec3(.030,.065,.018),smoothstep(.42,.62,fbm2(vO.xz*6.+3.))*smoothstep(.35,.95,N.y));rough+=.28*n;`}),
    gstone:uber({col:[.22,.205,.175],r:.8,theme:t,hook:`float n=fbm2(vO.xy*7.+vO.z*5.),n2=fbm2(vO.xy*31.+vO.z*23.);col*=.55+.75*n2;col=mix(col,vec3(.030,.070,.018)*(.6+n2),smoothstep(.44,.60,n+.22*N.y));float b=abs(fract(vO.x/.43)-.5);col*=mix(.45,1.,smoothstep(.49,.47,b));`}),
    gbrass:uber({col:[.95,.60,.24],m:1,r:.26,theme:t}),gwood:uber({col:[.07,.034,.016],r:.55,theme:t}),
    fern:L([.030,.105,.022],{v:'3.'}),palm:L([.022,.088,.026],{v:'4.'}),
    banana:L([.040,.135,.026],{v:'22.',x:`float tear=step(.93,h11(floor(vUv.x*24.)+floor(vId*97.)))*smoothstep(.12,.3,ax)*smoothstep(.40,.5,fract(vUv.x*24.));if(tear>.5)discard;`}),
    monst:L([.016,.072,.022],{v:'7.',x:`float sl=abs(fract(vUv.x*6.5-ax*.9)-.5);if(ax>.17&&sl<.085*smoothstep(.17,.34,ax)&&vUv.x<.86&&vUv.x>.10)discard;float ho=length(vec2((fract(vUv.x*6.5-ax*.9)-.0)*.30-.15,ax-.105));if(ho<.018&&vUv.x>.2&&vUv.x<.7)discard;`}),
    ivy:L([.028,.085,.024],{v:'4.'}),bloomW:uber({col:[.78,.80,.86],r:.5,double:true,tr:.75,theme:t,deform:sway,hook:`col*=.65+.5*vUv.x;col=mix(col,vec3(.75,.30,.42),smoothstep(.35,.0,vUv.x)*.8);em+=vec3(.30,.62,1.)*.16*smoothstep(.75,.0,vUv.x);`}),
    bloomV:uber({col:[.30,.15,.62],r:.5,double:true,tr:.8,theme:t,deform:sway,hook:`col=mix(col,vec3(.62,.50,.85),vId);col*=.7+.6*vUv.x;em+=vec3(.20,.09,.62)*(.10+.34*smoothstep(.2,1.,vUv.x));`}),bloomR:uber({col:[.62,.035,.06],r:.45,double:true,tr:.6,theme:t,deform:sway,hook:`col*=.5+.8*vUv.x;`}),
    shroom:uber({col:[.10,.30,.34],r:.35,tr:.6,double:true,theme:t,hook:`float gl=gl_FrontFacing?0.:1.;float rim=pow(1.-sat(dot(N,V)),2.);float pu=.75+.25*sin(uTime*1.3+vId*30.);em+=mix(vec3(.04,.62,.78),vec3(.10,.95,.62),vId)*(.35+1.5*rim+1.2*gl)*step(.5,vUv.y)*pu+vec3(.10,.40,.46)*step(vUv.y,.5)*.35;`}),
    lampG:uber({em:[9.,4.6,1.6],layer:1,theme:t,double:true,hook:`em*=uLampI*(.35+.9*pow(sat(dot(N,V)),1.5));`}),
    fly:uber({em:[1.,1.,.3],layer:1,theme:t,hook:`float b=.5+.5*sin(uTime*(1.7+1.9*vId)+vId*80.);em=vec3(.85,1.,.22)*(1.2+24.*b*b*b);`}),
    morpho:uber({col:[.01,.10,.42],r:.28,f0:.08,double:true,tr:.4,theme:t,em:[0,0,0],pre:`{float f=sin(uTime*13.+float(gl_InstanceID)*2.1)*1.05+.25;float s=sign(p.z);float r=abs(p.z);p.z=s*r*cos(f);p.y+=r*sin(f);n=normalize(vec3(0.,cos(f),-s*sin(f)));}`,hook:`vec2 w=vec2(vUv.x,vUv.y);float ed=smoothstep(.72,.95,w.x);col=mix(vec3(.012,.16,.62),vec3(.006,.006,.010),ed);em+=vec3(.02,.22,.75)*(1.-ed)*.55;`}),
    gpane:glass({layer:2,code:`vec3 R=reflect(-V,N);float Fr=.04+.96*pow(1.-nv,5.);float a=fbm2(vUv*vec2(5.,5.)+vId*9.);
      vec2 cell=vUv*vec2(34.,30.);vec2 ci=floor(cell);vec2 cf=fract(cell)-.5-(h22(ci+3.)-.5)*.6;float dr=h21(ci+7.);float rr=.10+.26*dr*dr;float dl=length(cf*vec2(1.,.82));float drop=smoothstep(rr,rr*.55,dl)*step(.50,dr);
      vec2 off=drop*cf*.045;vec3 back=textureLod(tBack,clamp(suv+off+(a-.5)*.0025,.001,.999),0.).rgb;float fog=smoothstep(.40,.80,a)*.30*(1.-drop);vec3 env=textureLod(tEnv,box(vP,R),0.).rgb;
      c=back*(1.-Fr)*mix(vec3(.86,.96,.91),vec3(1.),drop)+env*Fr*.9;c=mix(c,vec3(.020,.046,.052)+uMoonC*.035,fog);c+=drop*smoothstep(.2,.45,cf.y/rr)*uMoonC*.22;`}),
  }
}
const blade=(len,w,prof,arc,fold,nu=10,nv=4)=>param((u,v)=>{const s=v*2-1,x=u*len,W=w*prof(u),y=arc(u)*len-Math.abs(s)*fold*W;return[x*(1-.25*Math.max(0,-arc(u))),y,s*W]},nu,nv,(u,v)=>[u,(v-.5)*(prof(u)>.02?1:0)],true)
const Pp=(a,b)=>u=>Math.pow(Math.sin(PI*Math.pow(clamp(u*.98+.015),a)),b)
function frond(k,mat,len,pairs,w,arch,m,seed,pin=.26){ // arching stem with paired leaflets
  const r=rng(seed),C=u=>V(u*len*(1-.16*u),len*(arch[0]*u-arch[1]*u*u),0);const pts=[];for(let i=0;i<=8;i++)pts.push(C(i/8));k.add(mat,tube(pts,.0042*len+.002,10,4),m)
  const g=blade(1,.11,Pp(.75,.7),u=>-.20*u*u,.5,4,2)
  for(let i=0;i<pairs;i++){const u=(i+1.2)/(pairs+1),p=C(u),q=C(Math.min(1,u+.02)),an=Math.atan2(q.y-p.y,q.x-p.x),L=len*pin*Math.pow(Math.sin(PI*Math.pow(u,.62)),.8)+.012;for(const s of[-1,1])k.add(mat,g,m.clone().multiply(M(p.x,p.y,p.z,0,0,an)).multiply(M(0,0,0,s*.28,-s*(1.18-.35*u+.1*r()),0,[L,L,L*w])))}
}
const fernPlant=(seed,n=11,len=.75)=>{const k=new Kit(),r=rng(seed);for(let i=0;i<n;i++){const a=i/n*TAU+r()*.4,l=len*(.72+.45*r());frond(k,'fern',l,17,1.3,[.75+.5*r(),.95+.5*r()],M(0,0,0,0,a,0),seed+i)}return k}
const palmPlant=(seed,h=1.1)=>{const k=new Kit(),r=rng(seed);const tip=V(.10,h,.04);k.add('gwood',tube([[0,-.1,0],[.03,h*.5,.01],[tip.x,tip.y,tip.z]],.048,14,9));for(let i=0;i<40;i++)k.add('gwood',torus(.05,.008,4,9),M(tip.x*Math.pow(i/40,1.6),h*i/40,tip.z*i/40,PI/2,0,0));for(let i=0;i<13;i++){const a=i*2.4,t=i/13;frond(k,'palm',1.05+.3*r(),26,.62,[1.15-.95*t,1.0+.35*t],M(tip.x,tip.y,tip.z,0,a,0),seed+i*3,.34)}return k}
const bananaPlant=seed=>{const k=new Kit(),r=rng(seed);k.add('banana',cyl(.055,.9,12,.035),M(0,.42,0));for(let i=0;i<8;i++){const a=i*2.4+r(),L=1.15+.45*r(),y=.65+.10*i*.7,st=.18+.1*r();const up=1.15-.08*i,g=blade(L,.19,Pp(.62,.42),u=>.72*u-1.02*u*u,.35,22,6);const m=M(0,y,0,0,a,up*.42);k.add('banana',tube([[0,0,0],[st*.6,.05,0],[st,.06,0],[st+L*.5,.06+L*.10,0]],.012,10,6),m);k.add('banana',g,m.clone().multiply(M(st,.06,0)))}return k}
const monstPlant=seed=>{const k=new Kit(),r=rng(seed);for(let i=0;i<13;i++){const a=i*2.4,d=.10+.32*Math.sqrt(i/13),h=.28+.55*r(),L=.30+.16*r();const tip=V(Math.cos(a)*d,h,Math.sin(a)*d);k.add('monst',tube([[0,0,0],[tip.x*.4,h*.7,tip.z*.4],[tip.x,tip.y,tip.z]],.0055,10,5));k.add('monst',blade(L,.19,u=>Math.pow(Math.sin(PI*Math.pow(clamp(u*.96+.03),.55)),.62),u=>.10*u-.42*u*u,.22,20,10),M(tip.x,tip.y,tip.z,0,-a,-.25-.5*r()))}return k}
const vine=(seed,L)=>{const k=new Kit(),r=rng(seed),n=Math.round(L*64),pts=[];for(let i=0;i<=7;i++)pts.push([Math.sin(i*1.3+seed)*.035,-L*i/7,Math.cos(i*1.7+seed)*.035]);k.add('ivy',tube(pts,.0035,16,4));const g=blade(1,.46,u=>Math.pow(Math.sin(PI*Math.pow(clamp(u+.03),.55)),.7),u=>-.22*u*u,.25,5,2);for(let i=0;i<n;i++){const t=i/n,a=i*2.4,s=(.026+.034*r())*(1-.5*t);k.add('ivy',g,M(Math.sin(t*7*1.3+seed)*.035,-L*t,Math.cos(t*7*1.7+seed)*.035,(r()-.5)*.9,a,-.15-1.1*r(),s))}return k}
const wisteria=(seed,L=.55)=>{const k=new Kit(),r=rng(seed);k.add('ivy',tube([[0,.06,0],[0,-L*.5,0],[.01,-L,0]],.003,8,4));const g=blade(1,.5,Pp(.7,.6),u=>.35*u-.5*u*u,.5,4,2);for(let i=0;i<110;i++){const t=i/110,a=i*2.4,R=(.075*Math.sin(PI*Math.pow(t*.9+.08,.55))+.008)*(.8+.4*r());k.add('bloomV',g,M(Math.cos(a)*R*.45,-L*t,Math.sin(a)*R*.45,0,-a,-.35-.5*t,.018+R*.48))}return k}
const bloom=(mat,n,size,seed)=>{const k=new Kit(),r=rng(seed);const g=blade(1,.30,Pp(.8,.6),u=>.55*u-.62*u*u,.3,7,4);for(let L=0;L<2;L++)for(let i=0;i<n;i++)k.add(mat,g,M(0,L*.004,0,0,(i+L*.5)/n*TAU+.1*r(),.55*L+.15,size*(1-.25*L)));k.add('gbrass',ball(size*.09,8,6),M(0,size*.08,0));return k}
export function build(mats,parent){
  const g=new THREE.Group();parent.add(g);const r=rng(41),Z=1.60,H0=.62,H1=1.95,A=.98,put=(k,l)=>l.length&&k.instances(mats,g,l)
  // iron frame: ribs, purlins and a ridge
  const arch=(a,R=Z)=>V(0,H1+A*Math.pow(Math.sin(a),.9),Math.cos(a)*R),ribP=[[0,H0,Z],[0,H1-.2,Z]];for(let i=0;i<=24;i++){const p=arch(i/24*PI);ribP.push([0,p.y,p.z])}ribP.push([0,H1-.2,-Z],[0,H0,-Z])
  const rib=new Kit();rib.add('giron',tube(ribP,.030,90,10));for(const s of[-1,1]){rib.add('giron',tube([[0,1.52,s*Z],[0,1.78,s*(Z-.10)],[0,2.10,s*(Z-.32)]],.011,12,6));rib.add('giron',torus(.085,.009,6,26),M(0,1.86,s*(Z-.11),0,PI/2,0));rib.add('giron',torus(.05,.007,6,20),M(0,2.04,s*(Z-.185),0,PI/2,0))}
  const ribs=[];for(let i=0;i<=16;i++)ribs.push(M(-HL+i*HL/8,0,0));put(rib,ribs)
  const bar=new Kit();for(const a of[0,.16,.33,.5,.67,.84,1]){const p=arch(a*PI);bar.add('giron',rbox(HL*2,.032,.032,.008,1),M(0,p.y,p.z))}for(const s of[-1,1]){bar.add('giron',rbox(HL*2,.05,.05,.01,1),M(0,1.32,s*Z));bar.add('giron',rbox(HL*2,.07,.09,.01,1),M(0,H0,s*Z))}
  // ridge scrollwork
  for(let i=0;i<32;i++)bar.add('giron',torus(.07,.006,5,18),M(-HL+(i+.5)*HL/16,H1+A-.10,0));bar.mesh(mats,g)
  // glass
  const pane=new Kit(),W=HL/8-.03;for(const s of[-1,1])for(const[y0,y1]of[[H0+.03,1.30],[1.34,H1]]){const q=new THREE.PlaneGeometry(W,y1-y0);const u=q.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*W,u.getY(i)*(y1-y0)+y0);pane.add('gpane',q,M(0,(y0+y1)/2,s*Z,0,s>0?PI:0,0))}
  pane.add('gpane',param((u,v)=>{const p=arch(v*PI);return[(u-.5)*W,p.y,p.z]},1,48,(u,v)=>[u*W,v*3.9]));const ps=[];for(let i=0;i<16;i++)ps.push(M(-HL+(i+.5)*HL/8,0,0));put(pane,ps)
  // floor, stone beds, soil
  const base=new Kit();{const f=new THREE.PlaneGeometry(HL*2,1.0);f.rotateX(-PI/2);const u=f.attributes.uv,p=f.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,p.getX(i),p.getZ(i)+.42);base.add('gtile',f);const sg=new THREE.PlaneGeometry(HL*2,1.2,170,12);sg.rotateX(-PI/2);const q=sg.attributes.position;for(let i=0;i<q.count;i++)q.setY(i,.045*Math.sin(q.getX(i)*3.1)*Math.cos(q.getZ(i)*5.)+.03*Math.sin(q.getX(i)*7.7+q.getZ(i)*6.));sg.computeVertexNormals();const u2=sg.attributes.uv;for(let i=0;i<u2.count;i++)u2.setXY(i,q.getX(i),q.getZ(i))
    for(const s of[-1,1]){base.add('gsoil',sg,M(0,.40,s*1.08));base.add('gstone',rbox(HL*2,.46,.10,.02,2),M(0,.21,s*.52));base.add('gstone',rbox(HL*2,.05,.17,.018,3),M(0,.455,s*.52));base.add('gstone',rbox(HL*2,H0+.05,.10,.02,1),M(0,H0/2,s*(Z+.02)))}}base.mesh(mats,g)
  // end walls: old stone with a doorway, mostly lost under ivy
  {const w=new Kit();for(const q of[-1,1]){const s=new THREE.Shape(),o=.04;s.moveTo(-Z-o,0);s.lineTo(Z+o,0);s.lineTo(Z+o,H1);for(let i=1;i<40;i++){const p=arch(i/40*PI,Z+o);s.lineTo(p.z,p.y+o)}s.lineTo(-Z-o,H1);s.closePath();s.holes.push(rrect(.82,2.04,.18,.012,0,1.02,THREE.Path));const T=M(q*(HL+.05),0,0,0,-q*PI/2,0);w.add('gstone',extrude(s,.05,0,24),T);const a=rrect(1.06,2.22,.30,.012,0,1.07);a.holes.push(rrect(.83,2.05,.185,.012,0,1.025,THREE.Path));w.add('giron',extrude(a,.05,.010,20,3),T.clone().multiply(M(0,0,.052)));for(let i=0;i<13;i++){const t=i/12*PI;w.add('gbrass',ball(.012,8,6),T.clone().multiply(M(Math.cos(t)*.47,1.86+Math.sin(t)*.26,.108)))}}w.mesh(mats,g)}
  // planting, dense at the glass and low along the path
  const F=[fernPlant(3),fernPlant(17,9,.55),fernPlant(29,13,.95)],fl=[[],[],[]],P=[palmPlant(5,1.05),palmPlant(9,.75)],pl=[[],[]],Bn=[bananaPlant(7),bananaPlant(23)],bl=[[],[]],Mo=[monstPlant(11),monstPlant(31)],ml=[[],[]]
  for(const s of[-1,1])for(let i=0;i<34;i++){const x=-HL+.35+(i+.2+.6*r())*(HL*2-.7)/34,k=i%3;fl[k].push(M(x,.42,s*(k===2?1.22:k===1?.74:.95),0,r()*TAU,s*.12,.72+.45*r()))}
  for(const s of[-1,1])for(let i=0;i<7;i++){const x=-7.4+i*2.45+(s>0?.9:0)+r()*.4;if(Math.abs(x)>8)continue;(i%2?pl[(i>>1)%2]:bl[(i>>1)%2]).push(M(x,.40,s*(1.18+.08*r()),0,(s>0?PI:0)+r()*2,0,.82+.22*r()))}
  for(const s of[-1,1])for(let i=0;i<11;i++){const x=-7.9+i*1.55+(s>0?.6:0);ml[i%2].push(M(x,.42,s*(.80+.14*r()),0,r()*TAU,0,.8+.4*r()))}
  F.forEach((k,i)=>put(k,fl[i]));P.forEach((k,i)=>put(k,pl[i]));Bn.forEach((k,i)=>put(k,bl[i]));Mo.forEach((k,i)=>put(k,ml[i]))
  // hanging growth, kept clear of the camera lane at 1.2 to 1.6 m
  const Vn=[vine(1,.55),vine(2,.95),vine(3,1.35)],vl=[[],[],[]],Wi=[wisteria(4,.42),wisteria(8,.62)],wl=[[],[]]
  for(let i=0;i<120;i++){const x=-HL+.2+r()*(HL*2-.4),a=(r()<.5?.10+.22*r():.68+.22*r()),p=arch(a*PI,Z-.05),k=Math.abs(p.z)>.95?1+(i%2):0;vl[k].push(M(x,p.y-.03,p.z,0,r()*TAU,0,.8+.4*r()))}
  for(let i=0;i<74;i++){const x=-HL+.3+r()*(HL*2-.6),a=.24+.52*r(),p=arch(a*PI,Z-.04);wl[i%2].push(M(x,p.y-.05,p.z,0,r()*TAU,0,.8+.35*r()))}
  for(const q of[-1,1])for(let i=0;i<46;i++){const z=(r()*2-1)*1.5,top=H1+A*Math.sqrt(Math.max(0,1-z*z/2.56))-.05,y=Math.abs(z)<.52?mix(2.16,top,r()):mix(1.0,top,Math.pow(r(),.6));vl[Math.abs(z)<.52?0:i%3].push(M(q*(HL-.07-.06*r()),y,z,0,r()*TAU,0,Math.abs(z)<.52?.45+.3*r():.7+.5*r()))}
  Vn.forEach((k,i)=>put(k,vl[i]));Wi.forEach((k,i)=>put(k,wl[i]))
  const B=[bloom('bloomW',6,.10,3),bloom('bloomR',8,.085,9)],bl2=[[],[]];for(const s of[-1,1])for(let i=0;i<46;i++){const x=-8.3+r()*16.6;bl2[r()<.62?0:1].push(M(x,.72+.42*r(),s*(.60+.42*r()),-s*.7*r(),r()*TAU,(r()-.5)*.9,.75+.6*r()))}B.forEach((k,i)=>put(k,bl2[i]))
  // glowing mushrooms along the stone edges
  {const q=new Kit(),R=rng(3);for(let i=0;i<9;i++){const a=i*2.4,d=.022*Math.sqrt(i)*1.5,h=.035+.05*R(),s=.014+.016*R(),x=Math.cos(a)*d,z=Math.sin(a)*d;const st=tube([[x*.7,0,z*.7],[x,h*.6,z],[x*1.05,h,z*1.05]],s*.16,5,6);st.attributes.uv.array.fill(.2);q.add('shroom',st);const cp=lathe([[s,-.15*s],[s*1.02,.0],[s*.86,s*.42],[s*.5,s*.72],[0,s*.82]],16);const u=cp.attributes.uv;for(let j=0;j<u.count;j++)u.setXY(j,u.getX(j),.9);q.add('shroom',cp,M(x*1.05,h,z*1.05,(R()-.5)*.4,0,(R()-.5)*.4))}const l=[];for(const s of[-1,1])for(let i=0;i<64;i++){const k=r();l.push(k<.55?M(-8.4+16.8*r(),.478,s*(.46+.11*r()),0,r()*TAU,0,.8+.9*r()):M(-8.4+16.8*r(),.43,s*(.62+.30*r()),0,r()*TAU,0,1.+1.4*r()))}put(q,l)}
  // lanterns
  const la=new Kit();la.add('gbrass',tube([[0,.0,0],[0,.62,0]],.005,2,6));la.add('gbrass',lathe([[0,.02],[.05,.01],[.085,-.03],[.09,-.04],[0,-.035]],28));la.add('gbrass',lathe([[0,-.25],[.07,-.245],[.075,-.235],[.07,-.225],[0,-.225]],28));la.add('lampG',lathe([[.045,-.225],[.066,-.17],[.066,-.09],[.045,-.04]],24));for(let i=0;i<6;i++){const a=i/6*TAU;la.add('gbrass',tube([[Math.cos(a)*.068,-.235,Math.sin(a)*.068],[Math.cos(a)*.078,-.13,Math.sin(a)*.078],[Math.cos(a)*.068,-.035,Math.sin(a)*.068]],.0035,8,5))}put(la,LANT.map(l=>M(l[0],l[1]+.13,l[2])))
  // living things
  const fk=new Kit();fk.add('fly',ball(.0062,8,6));const flies=[...Array(340)].map(()=>[(r()*2-1)*8.4,.55+r()*1.75,(r()*2-1)*1.45,r()*TAU,.4+r()]);const fm=inst(fk,mats,g,flies.length)
  const mk=new Kit();for(const s of[-1,1]){mk.add('morpho',param((u,v)=>{const a=mix(-.15,1.35,u),R=v*.075*(1+.18*Math.sin(u*PI));return[Math.sin(a)*R*.95-.012,0,s*Math.cos(a)*R]},8,6,(u,v)=>[v,u]));mk.add('morpho',param((u,v)=>{const a=mix(-1.25,-.1,u),R=v*.058;return[Math.sin(a)*R,-.0008,s*Math.cos(a)*R]},8,5,(u,v)=>[v,u]))}const bf=[...Array(16)].map((_,i)=>[(r()*2-1)*7.8,1.05+r()*1.0,(r()*2-1)*.95,r()*TAU,.5+.6*r()]);const bm=inst(mk,mats,g,bf.length)
  const m=new THREE.Matrix4();g.userData.tick=t=>{flies.forEach((f,i)=>{const a=t*f[4]*.7+f[3];m.makeTranslation(f[0]+.28*Math.sin(a)+.1*Math.sin(a*2.7),f[1]+.16*Math.sin(a*1.3+1),f[2]*(1)+.18*Math.cos(a*.9));fm.forEach(q=>q.setMatrixAt(i,m))});fm.forEach(q=>q.instanceMatrix.needsUpdate=true)
    bf.forEach((f,i)=>{const a=t*f[4]+f[3],x=f[0]+.75*Math.sin(a),z=f[2]+.35*Math.cos(a*1.3),y=f[1]+.12*Math.sin(a*2.9),dx=.75*Math.cos(a),dz=-.455*Math.sin(a*1.3);m.copy(M(x,y,z,0,Math.atan2(-dz,dx),.25,1.0));bm.forEach(q=>q.setMatrixAt(i,m))});bm.forEach(q=>q.instanceMatrix.needsUpdate=true)}
  g.userData.tick(0);return g
}
export function inst(kit,mats,g,n){const out=[];for(const[mat,geo]of kit.merged()){const I=new THREE.InstancedMesh(geo,mats[mat],n);I.frustumCulled=false;I.layers.set(mats[mat].userData.layer||0);I.renderOrder=mats[mat].userData.order||0;g.add(I);out.push(I)}return out}
