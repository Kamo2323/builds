import * as T from 'three'
import {V,PI,TAU,rnd,sin,cos,min,max,S,cl,top,X} from './path.js'
import {world,shader,Batch,U} from './core.js'
import {card} from './orchard.js'
const species=['jacaranda_tree','island_tree_02','fir_sapling_medium']
export async function binary(name,ext){
 const r=await fetch('./assets2/'+name+'.'+ext)
 if(!r.ok)throw Error('Missing '+name+'.'+ext)
 return r.arrayBuffer()
}
export async function readModel(name,parts=1){
 const data=await binary(name,'geo')
 let offset=0
 return [0,1,2].map(level=>Array.from({length:parts},()=>{
  const [nv,ni]=new Uint32Array(data,offset,2);offset+=8
  const g=new T.BufferGeometry(),buf=new T.InterleavedBuffer(new Float32Array(data,offset,nv*8),8)
  offset+=nv*32
  g.setAttribute('position',new T.InterleavedBufferAttribute(buf,3,0))
  g.setAttribute('normal',new T.InterleavedBufferAttribute(buf,3,3))
  g.setAttribute('uv',new T.InterleavedBufferAttribute(buf,2,6))
  g.setIndex(new T.BufferAttribute(new Uint32Array(data,offset,ni),1))
  offset+=ni*4
  return g
 }))
}
const db=[],groups=new Map()
const move=`
 vec3 root=m[3].xyz;
 float ht=max(.01,P.y-root.y);
 float rndTree=hash(root.xz);
 float shear=sin(root.x*3.4+root.z);
 P.x+=ht*(shear*.138+.044*sin(ht*.61+P.z*.21));
 P.z+=ht*(rndTree-.5)*.123;
 if(root.z> -220. && root.y>81.){
  float r=abs(P.x+65.-.682*(-P.z-124.));
  float range=1.-smoothstep(5.8,15.2+1.6*sin(P.z*.31),r);
  float nearExit=smoothstep(173.,204.,-P.z);
  float bend=range*smoothstep(105.,144.,-P.z);
  float limit=118.8+nearExit*5.7+1.31*sin(P.z*.5+P.x*.19)+.68*sin(P.z*1.14+P.x*.48);
  P.y+=bend*max(0.,limit-P.y)*.89;
 }
`
const tissue=`
 if(dot(v,n)<0.)n=-n;
 vec3 nt=texture(barkN,uvv).rgb-.5;
 vec3 a=texture(barkMap,uvv).rgb;
 n=normalize(n+nt*.51);
 float sh=PCF(P+n*.051);
 vec3 c=pow(a,vec3(2.34))*vec3(.62,.54,.51);
 float snow=smoothstep(598.,710.,-P.z)*smoothstep(.41,.76,n.y+nt.x*.54);
 col=aerial(mix(c,vec3(.74),snow)*lightAt(P,n,sh)*(.38+.41*sh+.18*smoothstep(0.,9.,L.y)),P);`
const canopy=`
 vec3 base=sampleLeaf.rgb/max(.153,sampleLeaf.a);
 float a=dot(base,vec3(.33,.51,.16));
 float pink=1.-step(.2,uvv.y);
 float fir=step(.4,uvv.y);
 float snow=smoothstep(607.,701.,-P.z+10.*sin(P.x*.153)) * fir;
 float shade=sat(C.a);
 float grove=1.-smoothstep(0.,58.,abs(-P.z-167.));
 float j=noise(vec2(P.x+P.z*.52,P.y)*.129);
 vec3 colour=(base*base)*C.rgb;
 if(pink>.5){
   float pet=smoothstep(.22,.429,a);
   colour=mix(base*base*.49,vec3(1.,.801,.808)*(1.24*a*a+.124)*C.rgb,pet);
 }else if(fir>.5){
   float cover=smoothstep(.263,.66,.16+n.y*.26+j*.53+shade*.24+(a-.21)*1.5);
   colour=mix(base*base*.82,vec3(.824,.889,.956)*(.56+a*.92),snow*cover);
 }else{
   colour=mix(base*base*C.rgb,C.rgb*(.17+.77*a),.57)*smoothstep(.035,.38,a);
   if(P.z< -397.&&P.z> -678.){
    float onset=smoothstep(408.,499.,-P.z+18.*j)+.4*fall;
    vec3 early=vec3(.236,.374,.043)*(.29+a*.61)*(.41+.64*j);
    colour=mix(early,colour,sat(onset));
   }
 }
 float sh=PCF(P+sun*.092);
 float trans=max(0.,dot(-v,sun));
 float k=abs(dot(n,sun));
 float scatter=powp(trans,6.);
 float rad=(.29+.55*k+scatter*.83)*(1.-snow*.42);
 float occlusion=.263+.96*shade;
 vec3 env=(skyLight*(.93+.37*n.y)+bounce*.26)*occlusion+lightning*.094;
 vec3 direct=key*(sh+.022)*rad;
 col=colour*(env+direct)*(.67+.604*shade)*(1.-grove*.26);
 col=aerial(col,P);`
function clustered(id,level,values){
 const b=new Batch(),R=rnd(406+id)
 const count=[[28000,5400,670],[11400,2900,390],[8100,1630,183]][id][level]
 const radius=[[.527,1.08,2.52],[.196,.379,.905],[.396,.792,1.94]][id][level]
 for(let j=0;j<count;j++){
  let k=j*7,p=V(values[k],values[k+1],values[k+2]),q=values[k+6]
  let a=R()*TAU
  let size=radius*(.54+.81*R())
  let v=R()*.33+.813
  let ix=4*id+(4*R()|0)
  let c=[p.x,p.y,p.z,q]
  if(id==2)a=Math.atan2(p.z,p.x)+R()*.93-.46
  card(b,p,a,id==2?(.68+R()*.96):R()*2.85-1.42,size,size*(.71+.51*R()),c,ix,id==2?R()*1.23-.62:R()*6.28)
 }
 return b.geo()
}
let wood,leaf
export async function loadForest(){
 wood=shader(tissue,{attr:false,extra:'uniform sampler2D barkMap,barkN;',vert:move})
 leaf=shader(canopy,{extra:'uniform sampler2D sprig;',prefix:`
  vec4 sampleLeaf=texture(sprig,uvv);
  if(sampleLeaf.a<.228)discard;`,vert:move.replace("vec3 root=", "vec3 keep=P-(m*vec4(C.rgb,1.)).xyz; P-=keep; vec3 root=")+`
  P+=keep; C.rgb=instanceColor*(.813+.33*hash(C.rb));
  float gust=exp(-length((P-heliPos)*vec3(.107,.126,.091)));
  float wind=.041*sin(clock*1.78+P.z*.33+P.x*.42)+(.036+gust*.284)*sin(P.x+clock*4.4+P.y);
  P.x+=wind; P.y+=wind*.58;`})
 for(let i=0;i<3;i++){
  const name=species[i],leaves=new Float32Array(await binary(name,'leaves'))
  const bark=await readModel(name,i==2?1:2)
  db.push(bark.map((geo,k)=>({bark:geo,leaf:clustered(i,k,leaves)})))
 }
}
export function grow(spec,root,h,R,level=1,hue=0,wide=1,lean=0){
 const k=[spec,level,Math.floor(root.z/39),Math.floor(root.x/56)].join(':')
 if(!groups.has(k))groups.set(k,{spec,level,instances:[]})
 const group=groups.get(k)
 let sy=h/[19.322,3.389,8.72][spec]
 let sc=sy*(.87+.28*R())*wide
 let tr=new T.Matrix4().compose(root,new T.Quaternion().setFromEuler(new T.Euler((R()-.5)*.124,R()*TAU,lean+(R()-.5)*.15,'ZXY')),V(sc,sy,sc*(.84+.302*R())))
 const palette=[[.74,.116,.039],[1.08,.417,.047],[1.04,.647,.099],[.731,.037,.021],[.63,.304,.028],[.41,.462,.027],[.48,.094,.021]]
 let c=spec==0?[1.03,.83+.235*R(),.849+.156*R()]:spec==2?[1,1,1]:hue==2?[.142,.311,.054]:palette[Math.floor(R()*palette.length)]
 group.instances.push([tr,new T.Color(...c).multiplyScalar(.705+.439*R())])
}
const gallery=[]
export function plant(){
 for(const {spec,level,instances} of groups.values()){
  const source=db[spec][level]
  function place(g,mat){
   if(!g.index.count)return
   const o=new T.InstancedMesh(g,mat,instances.length)
   instances.forEach(([tr,c],i)=>{o.setMatrixAt(i,tr);if(mat===leaf)o.setColorAt(i,c)})
   o.computeBoundingSphere()
   world.add(o)
   gallery.push(o)
  }
  for(const g of source.bark)place(g,wood)
  place(source.leaf,leaf)
 }
}
export function forestView(s){
 for(let o of gallery){
  const sphere=o.boundingSphere,d=-sphere.center.z-s
  o.visible=d+sphere.radius> -170&&(s>145||-sphere.center.z-sphere.radius<416)&&(s>245||-sphere.center.z-sphere.radius<636)
 }
}
