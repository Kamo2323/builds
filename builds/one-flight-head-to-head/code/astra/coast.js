import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp,arch,track} from './path.js'
import {N,crag,knoll,rock} from './stone.js'
import {bark,leaves,tree,card,branch,boulder,stones} from './orchard.js'
const sidePath=[[-241,132,268],[-171,128,354],[-79,125,373],[-29,113,361],[-26,110,324],[-24,112,235],[-21,106,208],[-18,106,202],[17,106,202],[40,109,174],[90,100,146],[222,94,83]]
function edge(x,y){
 let s=track(sidePath,x,2),e=track(sidePath,x,1)
 let gate=S(16,31,abs(x)),height=y+.07*x
 let q=crag(x*.054,height*.092)
 return V(X(lip)+x+gate*q*2.61,y,-s+2.3+S(71,5,y)*1.7-gate*(q*3.1+N(x*.032,height*.59)*1.29))
}
function coastWall(){
 const R=rnd(304),B=new Batch(),F=new Batch(),A=new Batch(),K=new Batch()
 for(let i=0;i<9;i++){
  let C=new Batch()
  C.grid(113,88,(u,v)=>{
   let x=mix(-218,227,(i+u)/9),h=track(sidePath,x,1)+S(18,39,abs(x))*N(.09*x,1)*2-.31
   let p=edge(x,mix(-5,h,v))
   let at=1.+.23*N(x*.13,p.y*.064)
   C.vertex(p,u,v,[at,at*.939,at*.845,0])
  })
  C.draw(rock)
 }
 B.grid(376,103,(u,v)=>{
  let x=mix(-218,227,u),h=track(sidePath,x,1)+S(18,39,abs(x))*N(.09*x,1)*2-.31
  let p=edge(x,h)
  p.z+=v*128
  p.y+=S(0,.12,v)*(6+18*crag(x*.02,p.z*.02))*S(19,63,abs(x))+S(0,.17,v)*(-16.)-S(.24,.63,v)*61.
  if(-p.z<206)p.y=Math.min(p.y,104-S(9,39,abs(p.x-X(-p.z)))*1.48);
  B.vertex(p,u,v,[.68,.78,.56,0])
 })
 B.draw(rock)
 for(let i=0;i<113;i++){
  let x=mix(-189,170,R())
  if(abs(x)<49||x>56)continue
  let p=edge(x,track(sidePath,x,1))
  p.z+=3+R()*14;p.y-=2
  tree(A,F,R,p,190,.61+.65*R(),2,true)
 }
 for(let i=0;i<115;i++){
  let x=mix(-133,101,R())
  let p=edge(x,R()*3-1),d=1+R()**2*6
  boulder(K,R,p,V(d,d*.9,d),[.96,.97,.9,0],7)
 }
 A.draw(bark);F.draw(leaves);K.draw(stones)
}
function gate(){
 const R=rnd(6461),B=new Batch(),A=new Batch(),F=new Batch(),K=new Batch()
 const x0=X(arch)
 // A wave-cut opening with thicker shoulders and staggered horizontal beds.
 B.grid(316,123,(u,v)=>{
  let a=mix(-.27,PI+.27,u),b=v*TAU
  let x=cos(a),y=sin(a)
  let h=41+19*cos(b),z=18*sin(b),rough=crag(x*4.2+z*.043,h*y*.132+z*.085)
  let k=h+rough*1.84+N(a*17,z*.267)*.39
  let yy=y*k*(1.14+.173*x)+4.67+rough*1.14
  let xx=x0+x*k+rough*.94
  B.vertex([xx,yy,-arch+z+1.66*rough+x*5],u,v,[1.11,1.016,.87,0])
 })
 B.draw(rock)
 for(let side of [-1,1]){
  const block=new Batch()
  for(let i=0;i<6;i++){
   let x=x0+side*(49+R()*(side==1?21:79)),s=451+R()*24,h=15+R()*27
   knoll(block,x,3,s,min(abs(x)-32,19+R()*22),h,24+R()*34,R()*250,[.93,.89,.76,0],19)
  }
  block.draw(rock)
  for(let i=0;i<42;i++){
   let p=V(x0+side*(39+R()*44),-1,-arch+R()*41)
   let size=1.+R()**2*7
   boulder(K,R,p,V(size,size*1.23,size),[.816,.717,.57,0],8)
  }
  for(let i=0;i<34;i++){
   const a=mix(.59,1.54,R()),x=cos(a)*side
   let y=sin(a)*56*(1.14+x*.173)
   tree(A,F,R,V(x0+56*x,y,-arch+4*x+R()*8-4),arch,.53+R()*.71,2,true)
  }
 }
 K.draw(stones);A.draw(bark);F.draw(leaves)
}
function spray(F,o,span,rise,sz,R){
 for(let j=0;j<189;j++){
  const p=o.clone().add(V((R()-.5)*span,R()**2*rise*.65,(R()-.5)*span))
  let d=sz*(.215+.53*R())
  let c=[d,R(),R(),R()]
  let k=F.p.length/3
  for(let i=0;i<4;i++)F.vertex(p,+(i==1||i==2),+(i>1),c,[0,1,0])
  F.quad(k,k+1,k+2,k+3)
 }
}
function falls(){
 const R=rnd(1199),B=new Batch(),F=new Batch()
 const groups=[[X(lip),-lip,106,14.2,0],[-39,-294,111,12,PI*.49],[-39,-319,110,18.5,PI*.49],[-39,-345,112,7,PI*.48]]
 for(let [x,z,height,span,theta] of groups){
  let w=V(cos(theta),0,sin(theta)),f=V(sin(theta),0,-cos(theta))
  for(let i=0;i<36;i++){
   const center=(R()-.5)*1.89*span
   const breadth=i==0?span:span*(.021+.147*R()**2)
   let speed=4.7+R()*4.45,seed=R(),shift=R()*.7
   B.grid(i==0?118:12,60,(u,v)=>{
    let a=(u-.5)*2*breadth+(i==0?0:center),j=v*5.09
    let drop=4.905*j*j
    let depth=j*(speed+N(a*.21,4)*2+N(a*.9,3))+(i==0?0:shift)+.66*v*crag(a*.31,j*2.3)
    let p=V(x,height-(i==0?.01:shift*.87)-drop,z).addScaledVector(w,a*(1.+.063*j)).addScaledVector(f,depth)
    p.y+=.172*N(a*1.8,1)
    B.vertex(p,u,j,[seed,speed,i==0?1:0,a])
   })
  }
  spray(F,V(x,1,z).addScaledVector(f,22),span*2.92,24,23,R)
 }
 const drops=new Batch(),stream=rnd(532)
 for(let [x,z,height,span,theta] of groups){
  for(let i=0;i<3800;i++){
   let k=(stream()-.5)*span*2.17,origin=[x+cos(theta)*k,height,z+sin(theta)*k]
   let vel=6.47+stream()*4.22+N(k*.33,x)*2.34
   let seed=stream(),size=.043+stream()**2*.67
   let tint=[sin(theta)*vel,cos(theta)*vel,size,seed]
   let n=[stream(),stream(),stream()]
   drops.grid(1,1,(u,v)=>drops.vertex(origin,u,v,tint,n))
  }
 }
 const drop=shader(`
 vec2 co=2.*(uvv-.5);
 float nt=noise(uvv*.36+vec2(C.a,N.z));
 float flicker=noise(uvv*.93+C.x*.14+vec2(C.a,N.z));
 float rim=length(co)+1.15*(nt-.54)+.613*(flicker-.44);
 opacity=(1.-smoothstep(.23,1.,rim))*(.151+.414*N.y)*smoothstep(.05,.47,L.x);
 col=aerial((key*.392+skyLight*.82)*(.43+.91*nt),P);
 `,{vert:`
 float age=fract(C.a+clock/4.86)*4.86;
 L.x=age;
 P+=vec3(C.r*age,-4.905*age*age,-C.g*age);
 P.xz+=(normal.xy-.5)*age*2.14;
 P.xz+=.089*age*vec2(sin(clock*4.74+C.w*59.),cos(clock*5.91+C.w*44.));
 vec2 q=(uvv-.5)*C.b*(1.+age*.13);
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x;
 P.y+=q.y*(1.02+.692*age);
 `,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
 let droplets=drops.draw(drop);droplets.layers.set(1);droplets.renderOrder=2;droplets.frustumCulled=false
 let cascade=shader(`
 float y=uvv.y,edge=min(uvv.x,1.-uvv.x);
 vec2 p=vec2(C.a*.072,(y-clock)*.39);
 vec3 n1=fnoise(p),n2=fnoise(p*vec2(4.6,1.66)+C.x),n3=fnoise(p*vec2(11.,5.1)+C.x);
 vec3 chunk=fnoise(vec2(C.a*.13+C.x+sin(y-clock)*.12,(y-clock)*.76));
 float mass=smoothstep(.219,.769,.646*chunk.r+.26*n3.g+.29*n2.y);
 float foam=sat(.097+n1.x*.55+n2.z*.34+n3.x*.23+.31*mass);
 float froth=smoothstep(.02,.74,y+n1.z*.28);
 vec3 c=mix(vec3(.074,.236,.21),vec3(.53,.718,.76),foam);
 c=mix(c,vec3(.67,.791,.826),froth*mass*.847);
 float light=.061+.429*n1.z+.36*n2.y+.139*n3.b;
 light*=.329+.99*mass+.25*noise(vec2(C.a*.018,y*.14)+C.x);
 float streak=smoothstep(.03,.784,n1.r*.4+n2.y*.39+chunk.b*.3);
 col=c*(skyLight*.91+key*.388)*(.68+.48*streak)*light*(.88+.27*n3.z);
 float border=smoothstep(.013,.211,edge+n3.r*.195+mass*.147-.217);
 opacity=mix(.763,.94,C.b)*border*smoothstep(.282,.793,foam-.086*y+n3.g*.23);
 if(opacity<.028)discard;
 col=aerial(col,P);`,{vert:`
 float s=uv.y-clock;
 float billow=noise(vec2(C.a*.083+C.x,s*.43))-.41;
 P.x+=uv.y*(.32+billow*.54)*sin(6.7*s+C.x*38.+C.a*.31);
 P.z+=uv.y*(.35+billow*.58)*cos(8.7*s+C.x*32.+C.a*.35);
 `,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
 let cascadeMesh=B.draw(cascade);cascadeMesh.layers.set(1);cascadeMesh.renderOrder=1
 const vapor=shader(`
 vec2 u=(uvv-.5)*2.;
 float a=length(u);
 vec3 nt=fnoise(uvv*.35+vec2(C.y,C.z));
 opacity=(.058+.207*C.a)*smoothstep(.0,.13,fract(C.y+clock*.32))*(1.-smoothstep(.69,1.,fract(C.y+clock*.32)))*max(0.,.92-a)*smoothstep(.17,.75,nt.r+.33*nt.b);
 col=aerial((skyLight+key*.332)*(.71+.34*nt.z),P);
 `,{vert:`
 float j=fract(C.y+clock*.32);
 P.y+=7.*j;
 P.x+=sin(clock*1.24+C.y*8.)*2.;
 vec2 q=(uvv-.5)*C.x*(.78+j*.55);
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 `,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
 let vap=F.draw(vapor);vap.layers.set(1);vap.renderOrder=3
}
export function coast(){coastWall();gate();falls()}
