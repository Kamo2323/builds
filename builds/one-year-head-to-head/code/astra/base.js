import * as T from 'three'
export {T}
export const scene=new T.Scene(),V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),pi=Math.PI,tau=2*pi
export const {sin,cos,pow,exp,abs,max,min,sqrt,atan2}=Math
let seed=1234567
export const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),rng=(a,b)=>a+rand()*(b-a),pick=a=>a[Math.floor(rand()*a.length)]
export const clamp=(n,a=0,b=1)=>max(a,min(n,b)),mix=(a,b,u)=>a+(b-a)*u
export function sm(a,b,x){x=clamp((x-a)/(b-a));return x*x*(3-2*x)}
export function curve(keys,x){
 let j=0
 while(j<keys.length-2&&x>keys[j+1][0])j++
 const a=keys[j],b=keys[j+1],p=keys[max(0,j-1)],q=keys[min(keys.length-1,j+2)],l=b[0]-a[0],u=clamp((x-a[0])/l)
 return a.slice(1).map((_,k)=>{
  k++
  let m=(b[k]-p[k])/(b[0]-p[0]),n=(q[k]-a[k])/(q[0]-a[0])
  if((b[k]-a[k])*(a[k]-p[k])<=0)m=0
  if((b[k]-a[k])*(q[k]-b[k])<=0)n=0
  return mix(a[k],b[k],u*u*(3-2*u))+u*(1-u)*l*((1-u)*m-u*n)
 })
}
const spine=[[-50,2,7],[-8,-5,6.6],[27,2,6],[66,-5,6.75],[88,0,6.3],[106,1,5.4],[149,-13,4.7],[170,-14,4.3],[201,-6,3],[234,-14,3.8],[266,-3,2],[294,-9,1.3],[320,-6,.05],[354,-4,.04],[403,-2,.04],[520,4,0]]
export function road(s,x=0,y=0){let [a,b]=curve(spine,s);return V(a+x,b+y,-s)}
export function lane(s){return 1.47+.28*sin(s*.072)+.17*sin(s*.124)}
export function center(s){return road(s,lane(s))}
export function noise(x,z){
 let i=Math.floor(x),k=Math.floor(z),a=sm(0,1,x-i),b=sm(0,1,z-k)
 function h(x,z){let v=Math.imul(x,1877923)^Math.imul(z,48271);v=Math.imul(v^v>>>16,0x45d9f3b);v=Math.imul(v^v>>>16,0x45d9f3b);return ((v^v>>>16)>>>0)/4294967296}
 return mix(mix(h(i,k),h(i+1,k),a),mix(h(i,k+1),h(i+1,k+1),a),b)
}
export function fb(x,z){return noise(x,z)*.51+noise(x*2.1,z*2.1)*.26+noise(x*4.4,z*4.4)*.13+noise(x*9,z*9)*.07+noise(x*19,z*19)*.03}
export const U={}
export function val(k,value){U[k]={value};return value}
for(let k of ['time','summer','fall','cold','night','wet','beam','flash','mirrorPass','shadSize','dust','water'])val(k,0)
for(let k of ['sun','solar','dome','mist','autoPos','forward','bloomColor'])val(k,V())
for(let k of ['shadowMat','mirrorMat','invVP','nextVP'])val(k,new T.Matrix4())
for(let k of ['shade','reflectTex','probe'])val(k,null)
export function canvas(w,h,paint){
 const e=document.createElement('canvas');e.width=w;e.height=h;paint(e.getContext('2d'),w,h)
 let tex=new T.CanvasTexture(e);tex.anisotropy=4;return tex
}
const maps={asphalt:'asphalt_02',roadN:'asphalt_02_n',snow:'snow_02',snowN:'snow_02_n',slush:'asphalt_snow',cliff:'cliff_side',cliffN:'cliff_side_n',stone:'rock_face_03',stoneN:'rock_face_03_n',grass:'leafy_grass',floorMap:'forest_ground_04',bark:'sakura_bark',clouds:'kloofendal_38d_partly_cloudy_puresky',alps:'alps_field',coast:'pizzo_pernice'}
export const ready=Promise.all(Object.entries(maps).map(async([k,f])=>{
 let t=await new T.TextureLoader().loadAsync('assets/'+f+'.jpg')
 t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=k==='asphalt'||k==='slush'||k==='snow'?8:2;val(k,t)
}))
export function mesh(g,m,parent=scene,shadow=true){
 let o=new T.Mesh(g,m);o.castShadow=shadow;parent.add(o);return o
}
export function grid(nx,ny,fn){
 const pts=[],uv=[],idx=[]
 for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){
  const u=i/nx,v=j/ny,k=j*(nx+1)+i
  let p=fn(u,v);pts.push(p.x,p.y,p.z);uv.push(u,v)
  if(i&&j)idx.push(k-nx-2,k-nx-1,k,k-nx-2,k,k-1)
 }
 let g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(pts,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();return g
}
export function batch(mat,shadow=true){
 let a=[],u=[],c=[],idx=[]
 function vert(p,x,y,col){a.push(p.x,p.y,p.z);u.push(x,y);c.push(...col)}
 function quad(p,q,r,s,col=[1,1,1],w=1,h=1){
  const n=a.length/3;vert(p,0,0,col);vert(q,w,0,col);vert(r,w,h,col);vert(s,0,h,col);idx.push(n,n+1,n+2,n,n+2,n+3)
 }
 function tube(p,q,r,b,col,sides=7){
  const axis=q.clone().sub(p).normalize(),x=axis.clone().cross(abs(axis.z)>.94?V(0,1):V(0,0,1)).normalize(),y=axis.clone().cross(x),len=p.distanceTo(q),n=a.length/3
  for(let i=0;i<=sides;i++){
   let k=n+i*2,theta=tau*i/sides,d=x.clone().multiplyScalar(cos(theta)).addScaledVector(y,sin(theta))
   vert(p.clone().addScaledVector(d,r),i/sides*max(.25,r*5),0,col);vert(q.clone().addScaledVector(d,b),i/sides*max(.25,r*5),len*.45,col)
   if(i)idx.push(k-2,k,k+1,k-2,k+1,k-1)
  }
 }
 function box(p,w,h,d,col){
  let P=(i,j,k)=>V(p.x+i*w*.5,p.y+j*h*.5,p.z+k*d*.5)
  for(let s of [-1,1]){
   quad(P(-s,-1,s),P(s,-1,s),P(s,1,s),P(-s,1,s),col,w,h)
   quad(P(s,-1,s),P(s,-1,-s),P(s,1,-s),P(s,1,s),col,d,h)
   quad(P(-1,s,s),P(1,s,s),P(1,s,-s),P(-1,s,-s),col,w,d)
  }
 }
 function flush(){
  if(!a.length)return
  let g=new T.BufferGeometry()
  for(let [k,d,size] of [['position',a,3],['uv',u,2],['tint',c,3]])g.setAttribute(k,new T.Float32BufferAttribute(d,size))
  g.setIndex(idx);g.computeVertexNormals()
  a=[];u=[];c=[];idx=[];return mesh(g,mat,scene,shadow)
 }
 return {box,quad,tube,flush}
}
