import * as T from 'three'
import {shader,Batch} from './core.js'
import {V,X,PI,TAU,sin,cos,min,max,rnd,abs,exp,mix,S,cl,track} from './path.js'
import {N,crag} from './stone.js'
import {grow} from './forest.js'
const profile=[[-1180,230],[-895,342],[-701,207],[-558,447],[-448,294],[-364,375],[-275,257],[-203,311],[-148,333],[-69,320],[0,267],[42,244],[107,258],[169,266],[221,261],[249,311],[333,171],[401,214],[510,410],[569,308],[655,305],[786,379],[1040,214],[1170,288]]
function summit(x,t){
 const a=crag(x*.0041,t*3.1)
 const k=crag(x*.0251,t*10.17)
 const g=x+.086*x*t+7.61*a-1.6*k+7*sin(t*4.3+x*.017)
 const buttress=abs(crag(g*.016,t*2.7+.13*k))
 const rib=abs(crag(g*.071,t*7.4))
 const cut=1.28*buttress+.41*rib
 let d=S(.64,1,t)
 let s=1380+(-.00018*x*x)+t*226+41*a+22*cut
 const amplitude=track(profile,g)
 const level=amplitude+18*crag(g*.021,t*.4)-mix(19,5.3,d)*cut
 let y=-31+t*level+S(0,.39,t)*(17*a+5*k+10*(1.-cut))+1.39*crag(g*.179,t*16.1)
 y*=.968-S(295,748,abs(x))*.938
 return [x,y,-s,cut,a,k]
}
export function summitWall(){
 let mat=shader(`
 if(n.z<0.)n=-n;
 vec2 p=vec2(P.x+.17*P.y+P.z*.21,P.y*.78+P.z*.09);
 vec3 nt=fnoise(p*.0081);
 p+=(nt.xy-.5)*8.34;
 vec3 chip=texture(rockMap,p*.076).rgb;
 vec3 strata=texture(cliffMap,vec2(p.x*.083,p.y*.229)).rgb;
 vec3 det=texture(rockN,p*.09).rgb-.5;
 float g=C.x;
 vec3 geom=n;
 n=normalize(n+vec3(det.rg,det.b*.31)*.815+vec3(nt.y-.5,0.,0.)*.6);
 vec3 stone=pow(.54*chip+.46*strata,vec3(2.2))*vec3(.44,.436,.481);
 float chutes=smoothstep(.113,.56,n.y*.573+geom.y*.453+.12*g+.31*nt.x+.145*C.z+.33*(chip.y-.46));
 float snow=smoothstep(.233,.532,chutes+.51*nt.g+P.y*.00061+.16*C.y-.074*g);
 vec3 base=mix(stone,vec3(.842,.919,.999)*(.78+.36*nt.g),snow);
 float rim=smoothstep(168.,268.,P.y+P.x*.132+C.y*66.+nt.y*58.);
 float wrap=clamp(.268+dot(n,normalize(vec3(-.861,.457,.21))),.0,1.);
 vec3 skyGlow=skyLight*(.498+.424*max(0.,geom.y)+.14*nt.x);
 vec3 direct=vec3(1.69,.67,.39)*wrap*(.48+.52*sat(.89-.57*g+.37*C.y));
 vec3 illum=mix(skyGlow*.78+direct*rim,skyLight*.59+lightning*.208,night);
 vec3 air=mist*(.64+.27*nt.r);
 float dust=1.-exp(-distance(P,eye)*.00041*exp(-max(0.,P.y)*.00265));
 col=mix(base*illum*(.72+.16*n.y+.194*sat(1.-g)),air,dust+.126*exp(-abs(P.y)*.014));
 float visibility=smoothstep(.04,1.,winter);
 col=mix(air*.258+mist*.694+key*phase(-v)*.0046,col,.019+.981*visibility);
 col=mix(col,air,.117*visibility);
 `,{extra:'uniform sampler2D rockMap,rockN,cliffMap;'})
 const R=rnd(734)
 for(let i=0;i<10;i++){
  const B=new Batch()
  B.grid(168,173,(u,t)=>{
   const x=(i+u-5)*226,p=summit(x,t)
   B.vertex(p.slice(0,3),u,t,[p[3],p[4],p[5],1])
  })
  B.draw(mat).layers.set(1)
  if(i<2||i>7)continue
  for(let k=0;k<244;k++){
   let x=(i+R()-5)*226,t=.141+R()**2*.37,p=summit(x,t)
   if(p[1]<29||p[1]>99+R()*46)continue
   grow(2,V(x,p[1]-3.4,p[2]+2.4),5.41+R()*10.7,R,2,1,.89)
  }
 }
}
