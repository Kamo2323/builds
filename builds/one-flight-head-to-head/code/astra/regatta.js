import * as T from 'three'
import {shader,Batch} from './core.js'
import {V,PI,TAU,rnd,mix,S,cos,sin,abs} from './path.js'
import {branch} from './orchard.js'
export function regatta(){
 const boat=new Batch()
 boat.grid(23,16,(u,v)=>{
  let w=1.38*(1.-u**4)*cos(v*PI)
  boat.vertex([136+(u-.5)*8.66-w*.39,1.-1.66*sin(v*PI),-316+(u-.5)*3.66+w*.92],u,v,[.81,.889,.94,0])
 })
 boat.grid(8,5,(u,v)=>boat.vertex([136+(u-.59)*3.,1.+.71*sin(u*PI),-316+(u-.59)*1.3+(v-.5)*2.1],u,v,[.01,.018,.024,0]))
 boat.draw(shader('col=aerial(C.rgb*(skyLight+key*.37),P);',{vert:'P.xz+=vec2(13.,5.5)*(clock-4.3);'}))
 const hull=new Batch(),R=rnd(938)
 const craft=[[88,329,.818,.46],[145,271,1.09,.92],[222,421,.67,-.64],[252,399,.744,-.513],[336,488,1.13,.91],[125,241,.76,.35],[472,389,1.8,1.64]]
 for(let [x,s,scale,theta] of craft){
  let bow=V(cos(theta),0,sin(theta)),beam=V(-sin(theta),0,cos(theta)),origin=V(x,.01,-s)
  function pt(a,b,c){return origin.clone().addScaledVector(bow,a*scale).addScaledVector(beam,c*scale).add(V(0,b*scale,0))}
  const white=[.82,.83,.77,1],blue=[.014,.054,.096,0]
  hull.grid(17,8,(u,v)=>{
   const a=mix(-4.3,5.6,u)
   let r=(1-.81*u*abs(u))*sin((.257+u*.743)*PI)
   hull.vertex(pt(a,.894-1.72*sin(v*PI)+.17*u,u*v*.09+1.66*r*cos(v*PI)),u,v,v<.16||v>.84?white:blue)
  })
  branch(hull,[pt(0,.1,0),pt(.22,14.2,0)],.101,.061,white)
  branch(hull,[pt(0,1.6,0),pt(-4.5,1.6,0)],.074,.074,blue)
  for(let sail of [1,-1]){
   hull.grid(8,12,(u,v)=>{
    let a=sail*(u*(1-v)*(4.36+.5*sail)+.18)+.21*v
    let h=mix(1.33+.52*u,sail>0?12.14:14.,v)
    hull.vertex(pt(a,h,(.52*sin(PI*u)-u*.753)*(1-v)),u,v,v<.17&&x>135?[.023,.085,.123,0]:u>.94&&sail==1?blue:white)
   })
  }
 }
 hull.n=[];hull.draw(shader(`
 if(dot(v,n)<0.)n=-n;
 col=aerial(C.rgb*(lightAt(P,n,1.)+key*C.a*.097),P);
 `,{vert:`P.y+=.21*sin(P.x*.21+clock*2.7); P.x+=P.y*.054*sin(P.z*.041+clock*1.4);`}))
}
