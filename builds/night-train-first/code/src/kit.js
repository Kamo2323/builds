// Geometry helpers. Every surface in the film is built here from numbers. UVs are in metres.
import * as THREE from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'
export const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z)
export const PI=Math.PI, TAU=PI*2
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x))
export const mix=(a,b,t)=>a+(b-a)*t
export const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
export const rng=seed=>()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}
export const M=(x=0,y=0,z=0,rx=0,ry=0,rz=0,s=1)=>new THREE.Matrix4().compose(V(x,y,z),new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz,'YXZ')),Array.isArray(s)?V(...s):V(s,s,s))
const norm=g=>{
  if(!g.index){const n=g.attributes.position.count,a=new Uint32Array(n);for(let i=0;i<n;i++)a[i]=i;g.setIndex(new THREE.BufferAttribute(a,1))}
  else if(!(g.index.array instanceof Uint32Array))g.setIndex(new THREE.BufferAttribute(Uint32Array.from(g.index.array),1))
  for(const k of Object.keys(g.attributes))if(!['position','normal','uv'].includes(k))g.deleteAttribute(k)
  if(!g.attributes.uv)g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(g.attributes.position.count*2),2))
  g.morphAttributes={};g.clearGroups();return g
}
export class Kit{
  constructor(){this.parts=new Map()}
  add(mat,geo,m){
    const g=norm(geo.clone());if(m){g.applyMatrix4(m);if(m.determinant()<0){const a=g.index.array;for(let i=0;i<a.length;i+=3){const t=a[i];a[i]=a[i+1];a[i+1]=t}}}
    if(!this.parts.has(mat))this.parts.set(mat,[]);this.parts.get(mat).push(g);return this
  }
  kit(k,m){for(const[mat,list]of k.parts)for(const g of list)this.add(mat,g,m);return this}
  merged(){const o=new Map();for(const[mat,l]of this.parts)o.set(mat,mergeGeometries(l,false));return o}
  mesh(mats,parent){for(const[mat,g]of this.merged()){if(!mats[mat])throw Error('no material '+mat);const m=new THREE.Mesh(g,mats[mat]);m.frustumCulled=false;place(m,mats[mat]);parent.add(m)}return this}
  instances(mats,parent,list){for(const[mat,g]of this.merged()){if(!mats[mat])throw Error('no material '+mat);const m=new THREE.InstancedMesh(g,mats[mat],list.length);list.forEach((x,i)=>m.setMatrixAt(i,x));m.frustumCulled=false;place(m,mats[mat]);parent.add(m)}return this}
  tris(){let n=0;for(const l of this.parts.values())for(const g of l)n+=g.index.count/3;return n}
}
const place=(m,mat)=>{m.layers.set(mat.userData.layer||0);m.renderOrder=mat.userData.order||0}
// Rounded box with clean flat faces. grain picks the axis that runs along texture u.
export function rbox(w,h,d,r=.01,s=2,grain='x'){
  r=Math.min(r,w/2,h/2,d/2);const n=2*s+1,g=new THREE.BoxGeometry(2,2,2,n,n,n),p=g.attributes.position,N=g.attributes.normal,uv=g.attributes.uv,H=[w/2,h/2,d/2],per=(n+1)*(n+1)
  for(let i=0;i<p.count;i++){
    const f=Math.floor(i/per),q=[p.getX(i),p.getY(i),p.getZ(i)],c=[],a=[]
    for(let k=0;k<3;k++){const j=Math.round((q[k]+1)/2*n);if(j<=s){c[k]=-1;a[k]=-Math.tan((1-j/s)*PI/4)}else{c[k]=1;a[k]=Math.tan((j-s-1)/s*PI/4)}}
    const l=Math.hypot(...a)||1,o=a.map((v,k)=>c[k]*(H[k]-r)+v/l*r);p.setXYZ(i,...o);N.setXYZ(i,a[0]/l,a[1]/l,a[2]/l)
    const ax=f<2?[2,1]:f<4?[0,2]:[0,1],gi={x:0,y:1,z:2}[grain];let[u,v]=ax;if(v===gi)[u,v]=[v,u];uv.setXY(i,o[u],o[v])
  }
  return norm(g)
}
export function lathe(pts,seg=48){
  // Turn every profile so its surface faces outward. Flat discs face up.
  let area=0;for(let i=1;i<pts.length;i++)area+=(pts[i][0]+pts[i-1][0])*.5*(pts[i][1]-pts[i-1][1]);if(area<-1e-9||(Math.abs(area)<=1e-9&&pts.at(-1)[0]>pts[0][0]))pts=[...pts].reverse()
  const g=new THREE.LatheGeometry(pts.map(p=>new THREE.Vector2(Math.max(p[0],1e-5),p[1])),seg),uv=g.attributes.uv,R=Math.max(...pts.map(p=>p[0]));let len=[0];for(let i=1;i<pts.length;i++)len.push(len[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]))
  for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*TAU*R,len[i%pts.length]);return norm(g)
}
export function tube(pts,r=.01,seg=24,rad=8,closed=false){
  const c=new THREE.CatmullRomCurve3(pts.map(p=>p.isVector3?p:V(...p)),closed,'centripetal'),g=new THREE.TubeGeometry(c,seg,r,rad,closed),uv=g.attributes.uv,L=c.getLength();for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*L,uv.getY(i)*TAU*r);return norm(g)
}
export const cyl=(r,h,seg=32,r2=r)=>{const b=Math.min(r,r2,h)*.08;return lathe([[0,-h/2],[r-b,-h/2],[r,-h/2+b],[r2,h/2-b],[r2-b,h/2],[0,h/2]],seg)}
export const torus=(R,r,a=12,b=64,arc=TAU)=>{const g=new THREE.TorusGeometry(R,r,a,b,arc),uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*arc*R,uv.getY(i)*TAU*r);return norm(g)}
export const ball=(r,a=24,b=16)=>norm(new THREE.SphereGeometry(r,a,b))
export function shape(pts){const s=new THREE.Shape();pts.forEach((p,i)=>i?s.lineTo(...p):s.moveTo(...p));s.closePath();return s}
export function rrect(w,h,rt,rb=rt,cx=0,cy=0,P=THREE.Shape){
  const s=new P(),x=w/2,y=h/2;s.moveTo(cx-x+rb,cy-y);s.lineTo(cx+x-rb,cy-y);s.absarc(cx+x-rb,cy-y+rb,rb,-PI/2,0);s.lineTo(cx+x,cy+y-rt);s.absarc(cx+x-rt,cy+y-rt,rt,0,PI/2);s.lineTo(cx-x+rt,cy+y);s.absarc(cx-x+rt,cy+y-rt,rt,PI/2,PI);s.lineTo(cx-x,cy-y+rb);s.absarc(cx-x+rb,cy-y+rb,rb,PI,PI*1.5);return s
}
export const extrude=(s,depth,bevel=0,seg=12,bs=2)=>norm(new THREE.ExtrudeGeometry(s,{depth,bevelEnabled:bevel>0,bevelThickness:bevel,bevelSize:bevel,bevelOffset:-bevel,bevelSegments:bs,curveSegments:seg}))
// A moulding profile in (z,y) swept along x.
export function mould(profile,len){const g=extrude(shape(profile),len);g.applyMatrix4(new THREE.Matrix4().makeRotationY(PI/2));g.translate(-len/2,0,0);const p=g.attributes.position,uv=g.attributes.uv;for(let i=0;i<p.count;i++)uv.setXY(i,p.getX(i),p.getY(i)+p.getZ(i));return g}
export function param(fn,nu,nv,uvf,flip=false){
  const pos=[],uv=[],idx=[];for(let j=0;j<=nv;j++)for(let i=0;i<=nu;i++){const u=i/nu,v=j/nv,p=fn(u,v);pos.push(p[0],p[1],p[2]);const t=uvf?uvf(u,v,p):[u,v];uv.push(t[0],t[1])}
  for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const a=j*(nu+1)+i,b=a+1,c=a+nu+1,d=c+1;flip?idx.push(a,c,b,b,c,d):idx.push(a,b,c,b,d,c)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();return norm(g)
}
// Average normals across a closed u seam.
export function seam(g,nu,nv){const n=g.attributes.normal;for(let j=0;j<=nv;j++){const a=j*(nu+1),b=a+nu,x=n.getX(a)+n.getX(b),y=n.getY(a)+n.getY(b),z=n.getZ(a)+n.getZ(b),l=Math.hypot(x,y,z)||1;n.setXYZ(a,x/l,y/l,z/l);n.setXYZ(b,x/l,y/l,z/l)}return g}
