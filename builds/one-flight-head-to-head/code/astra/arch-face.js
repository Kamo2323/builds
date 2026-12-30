// The broken rock on the seaward face of the arch, on top of the placed cliff scans.
import {relief as placeCliffs} from './relief.js'
import {world,Batch} from './core.js'
import {rock,N,crag} from './stone.js'
import {X,arch,S,TAU,mix,PI} from './path.js'

// Distances to two intersecting joint faces. The coordinates here are metres
// in the cliff, independent of the radius of the passage and of the scan UVs.
const {floor,sqrt,sin,cos,min}=Math
function fault(x,y){
 let a=floor(x),b=floor(y),d=10,e=10,id,dx,dy
 for(let i=a-1;i<=a+1;i++)for(let j=b-1;j<=b+1;j++){
  const u=x-i-.5-.46*N(i-82,j+701),v=y-j-.5-.47*N(i+97,j+52),s=u*u+v*v
  if(s<d){e=d;d=s;id=N(i+1,j+171);dx=u;dy=v}
  else if(s<e)e=s
 }
 return [sqrt(e)-sqrt(d),id,dx,dy]
}
function bed(x,y,z){
 const u=x+.37*y+.27*z+2.7*crag(.058*x+.027*z,.058*y)+.24*crag(.4*x,.47*y)
 const v=y-.12*x+.26*z+1.58*crag(.052*x+.18,.05*y)+.21*crag(.37*x,.41*y-.21*z)
 const [joint,id,dx,dy]=fault(u*.064+.13,v*.149+.5)
 const [fissure,flint]=fault(u*.183+17.8,v*.373+u*.06)
 const edge=S(.012,.153,joint),chip=S(0,.176,fissure)
 const seam=1-edge,vein=1-chip
 const tilt=.54*dx+.64*dy-.4*id*dy
 const p=(.91+1.07*id+tilt)*(.7+.30*edge)-(.36+.24*id)*seam
 const d=p+.39*flint-.18*vein+.14*crag(.46*u,.41*v)
 return [d,(.948+.133*id+.064*flint)*(.58+.42*edge)*(.78+.22*chip)]
}
function archFace(){
 const width=316,rows=123,stride=width+1,front=Math.ceil(rows/2),center=X(arch)
 const shell=world.children.find(o=>o.material===rock&&o.geometry.attributes.position.count===stride*(rows+1))
 const g=shell.geometry,src=g.attributes.position.array
 const mesh=new Batch(),step=stride*3
 // Subdivide the seaward half of the surface. The silhouette, the passage and
 // the inland face stay where they are.
 mesh.grid(width*3,front*3,(u,_,i,j)=>{
  const row=j/3,col=i/3
  const a=min(floor(col),width-1),b=floor(row),f=col-a,h=row-b
  const k=(b*stride+a)*3
  function at(offset){
   const t=k+offset
   return f+h<=1?(1-f-h)*src[t]+f*src[t+3]+h*src[t+step]:
    (f+h-1)*src[t+step+3]+(1-f)*src[t+step]+(1-h)*src[t+3]
  }
  let x=at(0),y=at(1),z=at(2)
  const v=row/rows,t=v*TAU
  const strength=S(1,10,y)*S(.006,.50,sin(t))
  let tint=1
  if(strength>0){
   const theta=mix(-.27,PI+.27,u),r=41+19*cos(t)
   const sx=r*cos(theta),sy=r*sin(theta)*(1.14+.173*cos(theta))+4.67
   const [D,A]=bed(mix(sx,x-center,.16),mix(sy,y,.16),18*sin(t)+cos(theta)*5)
   let d=D*strength*(.72+.34*N(x*.072,y*.085))
   z+=d
   x+=d*((x-center)*.008*cos(t)+.085)
   y+=d*(.37*cos(t)-.025)
   tint=mix(1,A,strength)
  }
  mesh.vertex([x,y,z],u,v,[1.11*tint,1.016*tint,.87*tint,0])
 })
 // Join each group of three small edges to its original triangle. The
 // inland side keeps the source vertices, diagonal directions and normals.
 const first=mesh.p.length/3,join=first-width*3-1
 for(let j=front+1;j<=rows;j++)for(let i=0;i<=width;i++){
  const k=(j*stride+i)*3
  const p=mesh.vertex([src[k],src[k+1],src[k+2]],i/width,j/rows,[1.11,1.016,.87,0])
  if(!i)continue
  if(j===front+1){
   const t=join+3*i
   mesh.i.push(t-3,t-2,p-1,t-2,t-1,p-1,t-1,t,p-1,t,p,p-1)
  }else mesh.quad(p-stride-1,p-stride,p,p-1)
 }
 shell.geometry=mesh.geo()
 const normal=shell.geometry.attributes.normal.array,old=g.attributes.normal.array
 normal.set(old.subarray((front+1)*step),3*first)
 for(let i=0;i<=width*3;i++){
  const a=min(floor(i/3),width-1)
  for(const [offset,b] of [[0,0],[join,front]])for(let q=0;q<3;q++){
   const k=b*step+a*3+q
   normal[(offset+i)*3+q]=mix(old[k],old[k+3],i/3-a)
  }
 }
 g.dispose()
}
export async function relief(){
 const start=world.children.length
 await placeCliffs()
 // The broken face takes the place of the six flat panels around the opening.
 const panels=world.children.slice(start,start+6)
 for(let panel of panels){world.remove(panel);panel.geometry.dispose()}
 archFace()
}
