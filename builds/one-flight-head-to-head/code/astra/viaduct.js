import * as T from 'three'
import {shader,Batch,mesh} from './core.js'
import {V,X,PI,TAU,sin,cos,min,max,rnd,abs} from './path.js'
import {branch} from './orchard.js'

export function viaduct(){
 const R=rnd(7883),B=new Batch(),train=new Batch(),lamp=new Batch()
 const z=-795,cx=X(-z)
 const bed=(x,y,d)=>V(cx+x,y,z+d-.16*x-.00162*x*x)
 const stone=[.34,.317,.291,0],trim=[.48,.438,.375,0],cap=[.87,.91,.92,1],metal=[.049,.057,.063,1]
 function panel(b,p,q,r,s,c){
  const k=b.p.length/3
  for(let v of [p,q,r,s])b.vertex(v,v.x,v.y,c)
  b.quad(k,k+1,k+2,k+3)
 }
 function box(b,x,y,d,w,h,l,c){
  let a=x-w*.5,e=x+w*.5,j=d-l*.5,k=d+l*.5,f=y+h
  let p=bed(a,y,k),q=bed(e,y,k),r=bed(e,y,j),s=bed(a,y,j)
  let t=bed(a,f,k),u=bed(e,f,k),v=bed(e,f,j),w1=bed(a,f,j)
  panel(b,p,q,u,t,c);panel(b,q,r,v,u,c);panel(b,r,s,w1,v,c);panel(b,s,p,t,w1,c)
  panel(b,t,u,v,w1,c);panel(b,p,s,r,q,c)
 }
 for(let span=-2;span<=2;span++){
  const center=span*52,rad=23,spring=13.4
  for(let i=0;i<57;i++){
   let a=i*PI/57,b=(i+1)*PI/57
   const pt=(t,r,d)=>bed(center+cos(t)*r,spring+sin(t)*r,d)
   let p=pt(a,rad,3.54),q=pt(b,rad,3.54)
   panel(B,p,q,pt(b,rad,-3.54),pt(a,rad,-3.54),stone)
   for(let side of [-1,1]){
    let d=3.54*side,l=pt(a,rad,d),r=pt(b,rad,d)
    panel(B,l,r,bed(r.x-cx,39.9,d),bed(l.x-cx,39.9,d),stone)
    let e=3.65*side,m=rad+1.33
    panel(B,pt(a+.003,rad,e),pt(b-.003,rad,e),pt(b-.003,m,e),pt(a+.003,m,e),trim)
   }
  }
  for(let side of [-1,1]){
   let x=center+side*24.5
   box(B,x,-7,0,3.04,47,7.14,stone)
   box(B,x,12.88,0,3.22,.55,7.84,trim)
   box(B,x,13.43,0,3.34,.23,7.92,cap)
   box(B,x,1.42,0,3.88,2.1,8.44,trim)
   box(B,x,3.52,0,3.98,.31,8.6,cap)
  }
  box(B,center,39.62,0,52.07,.75,7.93,trim)
  box(B,center,40.31,0,52.07,.38,8.12,cap)
  box(B,center,41.53,3.38,52.09,.064,.08,metal)
  for(let j=0;j<20;j++){
   let x=center+(j-10)*2.6
   box(B,x,40.6,3.38,.074,.95,.08,metal)
  }
  box(B,center,40.62,-2.14,.186,6.12,.154,metal)
  box(B,center,46.6,-.52,.092,.084,3.65,metal)
  box(B,center,46.2,0,52.07,.039,.037,metal)
  box(B,center,40.51,3.36,.127,2.96,.144,metal)
  box(B,center,43.32,3.36,.31,.52,.33,[3.96,2.02,.61,2])
 }
 const masonry=shader(`
 if(dot(v,n)<0.)n=-n;
 vec2 u=(vec2(P.x,P.y)+vec2(P.z*.36,0.))*vec2(.73,1.77);
 u.x+=floor(u.y)*.5;
 vec2 f=abs(fract(u)-.5);
 float mortar=smoothstep(.454,.493,max(f.x,f.y));
 vec3 base=texture(rockMap,vec2(P.x+P.z*.7,P.y)*.13).rgb;
 float stain=noise(vec2(P.x*.041,P.y*.014));
 vec3 a=mix(base*base*(.62+.49*hash(floor(u))+.21*mortar)*(.46+.62*stain),vec3(.86),step(.5,C.a));
 float frost=smoothstep(.63,.91,.5*n.y+stain*.67);
 vec3 al=mix(C.rgb*a,vec3(.67,.75,.91),frost);
 float depth=exp(-abs(P.y-35.)*.49);
 float nightLight=exp(-abs(P.y-40.8)*.63);
 vec3 rad=lightAt(P,n,PCF(P+n*.087))*(.562+.32*max(0.,n.z)+.37*nightLight);
 col=al*rad+vec3(.94,.31,.12)*nightLight*.209;
 if(C.a>1.5)col=C.rgb;
 col=aerial(col,P);`,{extra:'uniform sampler2D rockMap;'})
 B.draw(masonry)
 // Illuminated alpine electric train. Cars move along the curved track.
 const red=[.394,.014,.006,1],stripe=[.79,.813,.766,1]
 for(let car=0;car<7;car++){
  let x=-car*17.64
  box(train,x,40.85,0,17.38,3.51,3.21,red)
  box(train,x,44.36,0,17.42,.16,3.245,cap)
  box(train,x,44.52,0,10.43,.34,2.4,metal)
  box(train,x,44.84,0,10.43,.14,2.4,cap)
  box(train,x,40.81,0,17.46,.24,3.248,metal)
  for(let side of [-1,1]){
   box(train,x+side*7.94,41.53,1.63,.32,2.01,.07,red)
   box(train,x+side*7.92,42.31,1.68,.64,1.2,.073,metal)
   box(train,x+side*6.38,40.52,1.28,3,.44,.55,metal)
  }
  box(train,x,41.46,0,17.4,.271,3.24,stripe)
  box(train,x,42.23,1.614,16.78,1.68,.041,metal)
  for(let j=0;j<9;j++){
   let light=R()>.214?.264+R()**1.25*1.3:.041
   box(train,x+(j-4)*1.79,42.5,1.66,1.32,1.09,.062,[light,light*.55,light*.215,2])
  }
  for(let side of [-1,1])box(train,x+7.86*side,41.18,1.677,.147,2.71,.078,metal)
 }
 box(train,8.74,42.5,0,.12,1.28,2.8,metal)
 for(let s of [-1,1])box(train,8.76,41.621,1.26*s,.21,.442,.42,[18.,10.,4.,2])
 train.draw(shader(`
 if(dot(v,n)<0.)n=-n;
 float variation=texture(rockMap,uvv*.21).r;
 col=C.rgb*(skyLight+key*.31+vec3(.141,.116,.093))*(.67+.36*variation);
 if(C.a>1.5){
  float seed=hash(vec2(floor(C.r*1644.),19.11));
  float pos=fract((uvv.x+22.)*(.46+.56*seed)+seed);
  float person=1.-smoothstep(.12,.49,abs(pos-.5)+.89*max(0.,P.y-42.99));
  float glass=1.-.886*step(.463,seed)*person;
  col=C.rgb*glass*(.59+.47*variation)*(.44+.56*smoothstep(42.4,43.46,P.y));
  col*=mix(vec3(1.),vec3(.624,.907,1.44),seed*seed);
 }
 col=aerial(col,P);`,{extra:'uniform sampler2D rockMap;',vert:`
 float s=(clock-13.274)*23.;
 P.z-=.16*s+.00162*s*(2.*(P.x+28.)+s);
 P.x+=s;
 `}))
}
