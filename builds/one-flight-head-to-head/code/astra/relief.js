import * as T from 'three'
import {mesh,shader,world} from './core.js'
import {V,PI,TAU,rnd,mix,min,max,S,cl,top,lip,width,X,cos,sin,abs,arch} from './path.js'
import {N,crag} from './stone.js'
import {sideBank} from './valley.js'
import {readModel} from './forest.js'

const names=['coastal_cliff_01','coastal_cliff_02','coastal_cliff_04','namaqualand_cliff_01','namaqualand_cliff_02','coast_line_01','coast_rocks_01','coast_rocks_03']
async function acquire(id){
 const loader=new T.TextureLoader()
 async function texture(suffix){
  let t=await loader.loadAsync('./assets2/'+id+'_'+suffix+'_1k.jpg')
  t.anisotropy=4
  return {value:t}
 }
 const [db,albedo,relief]=await Promise.all([readModel(id),texture('diff'),texture('nor_gl')])
 const mat=shader(`
 if(dot(v,n)<0.)n=-n;
 vec3 nt=texture(relief,uvv).rgb-.5;
 vec3 base=texture(albedo,uvv).rgb;
 float luma=dot(base,vec3(.29,.55,.16));
 base=mix(base,vec3(luma)*vec3(1.02,.985,.926),.63);
 vec3 dir=vec3(P.x+.17*P.z,P.y-.062*P.x,P.z+.27*P.x);
 vec3 wt=pow(abs(n),vec3(3.1));
 wt/=dot(wt,vec3(1.));
 vec3 grit=texture(rockMap,dir.xy*.155).rgb*wt.z+texture(rockMap,dir.zy*.163).rgb*wt.x+texture(rockMap,dir.xz*.147).rgb*wt.y;
 base=mix(base,grit,.42);
 vec2 det=texture(rockN,dir.xz*.52+dir.yy*.383).rg-.5;
 vec3 vein=fnoise(P.xz*.031+P.yy*.044);
 vec3 geom=n;
 n=normalize(n+nt*.626+vec3(det,.0)*.463);
 float sh=PCF(P+n*.071);
 float coast=step(-465.,P.z)*step(P.z,-205.);
 float dry=smoothstep(.04,mix(.68,4.1,coast),P.y-106.*step(-202.,P.z)+vein.g*.35-.23);
 vec3 c=pow(base,vec3(2.26))*(.49+.87*grit+.29*vein.r);
 c*=mix(vec3(.891,.912,.885),vec3(1.29,1.29,1.24),coast)*(.26+.74*dry);
 float snow=smoothstep(585.,699.,-P.z)*smoothstep(.41,.89,n.y+.49*vein.r+nt.y*.31);
 c=mix(c,vec3(.71,.78,.85)*(.83+grit*.32),snow);
 col=c*lightAt(P,n,sh)*(.57+.43*sh)*(.72+.28*sat(dot(geom,n)));
 col+=key*sh*powp(dot(reflect(-v,n),sun),47.)*(.018+.182*(1.-dry));
 col=aerial(col,P);`,{attr:false,extra:'uniform sampler2D albedo,relief,rockMap,rockN;',uniforms:{albedo,relief}})
 const geos=db.map(d=>d[0])
 for(let g of geos)g.computeBoundingBox()
 return (level,deform)=>{
  const src=geos[level],g=new T.BufferGeometry(),p=src.attributes.position
  const attr=new T.BufferAttribute(new Float32Array(p.count*3),3)
  const box=src.boundingBox,center=box.getCenter(V()),d=box.getSize(V())
  for(let j=0;j<p.count;j++){
   let x=p.getX(j)-center.x,y=p.getY(j)-center.y,z=p.getZ(j)-center.z
   let q=deform(x/d.x+.5,y/d.y+.5,z/d.z+.5,x,y,z)
   attr.setXYZ(j,q.x,q.y,q.z)
  }
  g.setAttribute('position',attr)
  g.setAttribute('uv',src.attributes.uv);g.setIndex(src.index)
  g.computeVertexNormals();g.computeBoundingSphere()
  return mesh(g,mat)
 }
}
export async function relief(){
 const db=await Promise.all(names.map(acquire)),R=rnd(615)
 // Extend each geological bed around the lip of the opening. The scan's relief
 // points towards the sea and the edges return into the underlying mass.
 for(let k=0;k<6;k++){
  const start=(k-.299)*PI/6
  db[[1,4,0,1,4,2][k]](0,(u,v,w,x,y,z)=>{
   const a=start+u*PI*1.6/6,j=cos(a),sy=sin(a)
   const r=24.2+35.5*v+1.16*sin(17*a+v*5)
   let off=Math.sqrt(max(0,1-((r-41)/19.35)**2))
   let edge=S(.315,.5,abs(u-.5))
   let b=17.2*off+8.37*(w-.324)-edge*5.2
   b=mix(0,b,S(24.,38.,r))*S(.05,.69,sin(a))
   return V(X(arch)+j*r,sy*r*(1.14+.173*j)+4.67,-arch+b+j*5)
  })
 }
 // A pair of headlands with differently oriented fault lines.
 for(let side of [-1,1])for(let i=0;i<4;i++){
  const xx=side*(66+i*26),h=29+R()*29,depth=404+R()*15
  db[[3,4,1,4][i]](i<2?0:1,(u,v,w)=>{
   let rim=S(.27,.5,abs(u-.5))
   return V(xx+(u-.5)*53,v*h-9-sin(6*u)*3-14*rim,-depth+16*(w-.46)-15*rim-21*S(.53,1,v))
  })
 }
 for(let i=0;i<4;i++)for(let j=0;j<3;j++){
  const span=62+R()*12,start=194+41*i+R()*7,yy=j*31-9
  db[(j+i*3)%5](1,(u,v,w)=>{
   let s=start+span*u
   let rim=S(.295,.5,abs(u-.5))+S(.298,.5,abs(v-.5))
   return V(-39+10.91*(w-.25)-rim*8+3.6*sin(s*.089+j),yy+v*53+sin(s*.081)*3.1,-s)
  })
 }
 // Wet foreshore follows both bends of the river rather than a straight tile.
 for(let side of [-1,1])for(let zone=0;zone<2;zone++){
  let start=zone?450:-35,end=zone?867:200
  for(let k=start;k<end;k+=15+9*R()){
   let length=21+14*R(),depth=6+R()*7.2,shift=R()*3-1.6
   let flip=R()>.5
   let type=5+(R()*3|0),height=type===7?1.27+R()*2:1.04+R()*1.61
   db[type](zone&&k<552?0:1,(u,v,w,x,y,z)=>{
    let a=flip?u:1-u,b=flip?w:1-w
    let s=k+a*length
    let j=(b-.44)*depth+shift+N(.144*s,b)*1.59
    let bank=zone?sideBank(s,side):width(s)+side*1.36*sin(s*.171)+.74*sin(.423*s)
    let rim=S(.32,.483,abs(a-.5))+S(.32,.483,abs(b-.5))
    return V(X(s)+side*(bank+j), (zone?0:top)+height*(v-.456)+j*.092-rim*2.15-(!zone?S(199,202,s)*13:0),-s)
   })
  }
 }
 for(let [x,s,size,ht] of [[147,364,63,14],[185,398,32,8],[373,439,120,26],[69,311,18,4],[101,378,29,6],[-51,364,71,18],[-71,369,62,29]]){
  let phi=R()*3.14
  db[7](1,(u,v,w)=>{
   const a=u-.5,b=w-.5,k=crag(u*4.8+s,b*3.55)
   let r=Math.hypot(a,b*1.21)+.073*k
   let y=ht*(v-.40+.31*k-1.6*S(.17,.448,r))
   return V(x+size*(a*cos(phi)-b*sin(phi)),y,-s+size*(a*sin(phi)+b*cos(phi)))
  })
 }
 for(let side of [-1,1])for(let j=0;j<9;j++){
  let amp=37+R()*79,s0=508+35*j,rise=1+R()*19
  db[j%2?4:1](1,(u,v,w)=>{
   let s=s0+u*63
   let d=47+rise+v*19+S(.26,.5,abs(u-.5))*37-S(.64,1,v)*7
   return V(X(s)+side*(d-12*(w-.5)),v*amp-15+sin(u*6)*4.3-47*S(.275,.48,abs(u-.5)),-s)
  })
 }
}
