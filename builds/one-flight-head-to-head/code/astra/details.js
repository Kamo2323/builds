import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp} from './path.js'
export function navigation(heli){
 const m=shader(`
 float d=length((uvv-.5)*2.);
 float pulse=mix(.19+beacon*1.25+night*(.226+beacon*1.94),1.,step(.5,C.a));
 col=C.rgb*(.21+.258*winter+night*.74)*pulse;
 opacity=.23*exp(-d*d*6.)+.83*exp(-d*d*117.);
 `,{vert:`
 float s=distance(cameraPosition,P);
 vec2 q=(uvv-.5)*(.168+night*.18+winter*.091+.009*s+night*.008*s);
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 P+=normalize(cameraPosition-P)*.119;
 `,opts:{transparent:true,blending:T.AdditiveBlending,depthWrite:false,forceSinglePass:true}})
 const B=new Batch()
 for(let [p,c] of [[[0,1.756,7.033],[7.3,.048,.009,0]],[[-1.577,.437,4.735],[1.68,.016,.005,1]],[[1.577,.437,4.735],[.032,1.54,.66,1]],[[0,-.766,.65],[4,.028,.002,0]]]){
  B.grid(1,1,(u,v)=>B.vertex(p,u,v,c,[0,1,0]))
 }
 let o=B.draw(m,heli);o.layers.set(1);o.renderOrder=15
}
export function activity(){
 const R=rnd(286)
 const birds=new Batch()
 for(let i=0;i<26;i++){
  const scale=.66+R()*.38
  let center=i<9?V(11+14*R(),12+14*R(),-325-24*R()):V(-34+18*R(),22+R()*11,-390-24*R())
  if(i>14)center=V(44+R()*38,66+R()*18,-294-51*R())
  let base=R()
  for(let side of [-1,1]){
   birds.grid(5,2,(u,v)=>{
    let a=side*u*scale,h=(.064+.16*sin(PI*u)-.062*u)
    let p=center.clone().add(V(a,h*(v-.5),sin(u*PI)*.21+(v-.5)*.045))
    birds.vertex(p,u,v,[R()*.15+.76,base,side,scale],[0,1,0])
   })
  }
 }
 const bird=shader(`
 col=aerial(mix(vec3(.021,.017,.024),vec3(.69,.75,.812),1.-smoothstep(.59,.87,uvv.x))*(skyLight+key*.23),P);
 `,{vert:`
 P.x-=(clock-5.62)*(5.42+3.*C.a);
 P.y+=.87*sin(clock*1.71+C.g*14.)+uvv.x*(.29*sin(19.*clock+13.*C.g)+.37*C.b);
 `})
 birds.draw(bird).layers.set(1)
 const breeze=new Batch()
 for(let i=0;i<6200;i++){
  let a=TAU*R(),s=R(),k=R(),v=R()
  let d=R()*.043+.016
  breeze.grid(1,1,(x,y)=>breeze.vertex([0,0,0],x,y,[a,s,k,v],[d,0,1]))
 }
 const plume=shader(`
 vec2 u=(uvv-.5)*2.;
 if(length(u)>.918)discard;
 float wake=(1.-smoothstep(6.,16.,heliPos.y-waterY))*smoothstep(.05,.46,C.g)*(1.-smoothstep(.52,.98,C.g));
 float fall=smoothstep(.32,.68,C.b);
 col=mix(skyLight*1.48,vec3(1.,.51,.48)*skyLight,fall*(1.-winter));
 opacity=wake*.87*smoothstep(1.,5.,length(P-cameraPosition));
 `,{vert:`
 float a=C.r, j=fract(C.g+clock*(.729+.584*C.b));
 C.g=j;
 float sp=2.7+j*(3.28+C.a*4.85);
 P=heliPos+vec3(cos(a)*sp,0.,sin(a)*sp*.78+j*17.);
 P.y=waterY+.058+3.46*j*(1.-j)*(.04+pow(C.b,3.)*1.96)+.08*sin(clock*5.+a);
 float size=normal.x*(.82+.53*winter);
 vec2 q=(uvv-.5)*size;
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 `,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
 let b=breeze.draw(plume);b.layers.set(2);b.renderOrder=11;b.frustumCulled=false
}
