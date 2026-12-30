import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp} from './path.js'
import {N,crag,knoll,rock} from './stone.js'
import {bark,leaves,tree,card,branch,boulder,stones,earth} from './orchard.js'
import {spruce} from './valley.js'
function shore(a){
 return 178+14*sin(a*2.83)+12*N(9.*cos(a),9.*sin(a))+7*cos(2*a)
}
function xyz(a,d,y=0){
 let l=shore(a)+d
 return V(6+l*sin(a),base(a,d)+y,-1045-l*cos(a))
}
function base(a,d){
 return -1.15+min(3.2,d*.58)+max(0,d)*( .138+.084*cos(4*a)+.038*sin(12*a))+.76*N(20*a,.057*d)+.38*N(43*a,d*.19)+S(27,139,d)*(17+13*crag(cos(a)*3+d*.01,sin(a)*4-d*.007))
}
const chimney=new Batch()
function house(B,R,p,angle,w,d,h,church=false){
 let u=V(cos(angle),0,sin(angle)),v=V(-sin(angle),0,cos(angle))
 function pt(x,y,z){return p.clone().addScaledVector(u,x).addScaledVector(v,z).add(V(0,y,0))}
 function face(a,b,c,d,col,uw=1,vh=1){
  let j=B.p.length/3
  B.vertex(pt(...a),0,0,col);B.vertex(pt(...b),uw,0,col)
  B.vertex(pt(...c),uw,vh,col);B.vertex(pt(...d),0,vh,col)
  B.quad(j,j+1,j+2,j+3)
 }
 const shade=.051+R()*.33
 const wall=R()<.73?[shade*1.1,shade*.58,shade*.39,1]:[shade*1.49,shade*1.37,shade*1.26,1]
 const tint=.486+.48*abs(sin(p.x*.916+p.z));const snow=[tint*.865,tint*.927,tint,2],wood=[.111,.048,.024,0],dark=[.038,.021,.015,0]
 function box(x,y,z,W,H,D,col){
  let l=x-W/2,r=x+W/2,b=y,t=y+H,o=z+D/2,i=z-D/2
  face([l,b,o],[r,b,o],[r,t,o],[l,t,o],col,W,H)
  face([r,b,i],[l,b,i],[l,t,i],[r,t,i],col,W,H)
  face([r,b,o],[r,b,i],[r,t,i],[r,t,o],col,D,H)
  face([l,b,i],[l,b,o],[l,t,o],[l,t,i],col,D,H)
  face([l,t,o],[r,t,o],[r,t,i],[l,t,i],col,W,D)
 }
 box(0,-2,0,w,h+2,d,wall)
 if(h>6.25&&R()<.7){
  box(0,h-2.67,d*.505,w*.822,.239,1.14,wood)
  box(0,h-2.11,d*.5+.52,w*.86,.11,.14,wood)
 }
 const alt=Math.abs(Math.sin(angle*15.28+p.x*28.773+p.z*6.112))
 const pitch=church?5.83:w*(.091+.308*R()+alt*.185)
 if(alt>.67){
  if(alt>.841){
   let origin=pt(w*.32,h+pitch+1.1,d*.16)
   for(let j=0;j<14;j++)chimney.grid(1,1,(u,v)=>chimney.vertex(origin,u,v,[j/14,alt,p.x*.26,p.z*.067],[0,1,0]))
  }
  box(w*.32,h+.4,d*.16,.69,pitch+.51,.77,wood)
  box(w*.32,h+pitch+.88,d*.16,.882,.248,1.04,snow)
 }
 if(alt<.33){
  let x=w*.31
  box(x,h,d*.5,w*.33,pitch*.45,d*.267,wood)
  box(x,h+pitch*.45,d*.5,w*.39,.27,d*.30,snow)
  box(x,h+pitch*.18,d*.647,w*.119,.553,.036,[2.82,.991,.212,4])
 }
 if(alt>.467&&alt<.681){
  let k=d*.5+.623
  for(let i=0;i<8;i++){
   let x=w*(i-3.5)/7
   box(x,h+pitch*(1.-Math.abs(x)/(.5*w+.62))-.27,k,.146,.146,.12,[4.31,1.73,.601,4])
  }
 }
 if(alt>.847)box(0,0,d*.5+.16,w*1.01,1.422,.41,[.61,.511,.413,0])
 for(let side of [-1,1]){
  const t=(w*.5+.62)*side,k=d*.5+.59
  face([0,h+pitch,k],[t,h-.18,k],[t,h-.18,-k],[0,h+pitch,-k],snow)
  face([0,h+pitch-.26,k],[t,h-.44,k],[t,h-.18,k],[0,h+pitch,k],wood)
  face([t,h-.18,k],[t,h-.44,k],[t,h-.44,-k],[t,h-.18,-k],dark)
  face([0,h-.3,k-.59],[w*.5*side,h-.3,k-.59],[0,h+pitch-.25,k-.59],[0,h+pitch-.25,k-.59],wood)
  if(R()<.25)box(side*w*.221,h+pitch*.31,-d*.17,.77,pitch*.45+1.062,.69,wood)
 }
 if(!church)return
 let x=w*.48,z=d*.36,q=2.65
 box(x,-2,z,5.23,26,5.24,[.71,.56,.45,3])
 box(x,22.69,z,5.63,.66,5.63,wood)
 for(let i=0;i<4;i++){
  let a=PI*.5*i+.785,r=q*1.61
  let l=[x+cos(a)*r,23.35,z+sin(a)*r],b=[x+cos(a+PI*.5)*r,23.35,z+sin(a+PI*.5)*r]
  face(l,b,[x,39,z],[x,39,z],i%2?snow:[.215,.156,.107,0])
 }
 box(x,38.5,z,.18,4.2,.18,[8,3,1,4])
 box(x,41.31,z,1.84,.184,.174,[6.1,2.38,.55,4])
}
export function town(){
 let R=rnd(10517)
 const mat=shader(`
 if(dot(v,n)<0.)n=-n;
 float glow=0.;
 if(C.a>.5&&C.a<1.5){
  float occupied=hash(vec2(floor(C.x*788.),8.77));
  vec2 pane=uvv/vec2(2.19+1.29*occupied,2.48+.57*occupied);
  vec2 k=fract(pane);
  float rand=hash(floor(pane)+floor(P.y/28.)+floor(C.x*788.));
  if(abs(k.x-.5)<.178+rand*.057&&abs(k.y-.5)<.237&&abs(k.x-.5)>.029&&uvv.y>2.32){
   glow=step(.227,occupied)*step(.395+.218*occupied,rand)*(.24+powp(rand,4.)*6.);
  }
 }
 if(C.a>2.5&&C.a<3.5){
  float k=abs(uvv.x-2.62);
  glow=1.054*exp(-abs(uvv.y-14.)*.066);
  if(length(vec2(k,uvv.y-21.87))<1.39)glow=7.;
  if(abs(uvv.y-17.)<2.1&&abs(k-.91)<.42)glow=4.;
 }
 float x=noise(P.xz*.043+P.yy*.018);
 float tex=noise(P.xz*.22+P.yy*.131);
 float seam=smoothstep(.77,1.,fract(P.y*3.86));
 float lampTemp=hash(floor(uvv/vec2(2.67,2.77))+floor(C.x*788.));
 vec3 light=vec3(1.,.197+lampTemp*.52,.036+lampTemp*lampTemp*.37);
 float patchA=smoothstep(.341,.70,x);
 vec3 fill=vec3(.327,.119,.037)*patchA;
 col=C.rgb*(lightAt(P,n,1.)+fill*.53)*(.7+.5*x);
 col*=.727+.48*tex;
 if(C.a>.5&&C.a<1.5)col*=1.-seam*.37;
 col+=light*glow;
 if(C.a>3.5)col=C.rgb;
 col=aerial(col,P);`)
 const ground=shader(`
 vec3 al=texture(snowMap,P.xz*.086).rgb;
 float l=noise(P.xz*.017);
 float spot=fract(uvv.x*22.15955-.413)-.5;
 float street=exp(-abs(uvv.y-6.)*.394-abs(spot)*2.1);
 float grid=exp(-abs(fract((uvv.y+3.)/16.)-.5)*8.);
 vec3 cityLight=(vec3(.72,.249,.063)*(2.45*street+grid*.813+.068))*smoothstep(.24,.76,l)*(1.-smoothstep(65.,126.,uvv.y));
 col=al*al*(lightAt(P,n,1.)*.931+cityLight);
 col=aerial(col,P);`,{extra:'uniform sampler2D snowMap;'})
 const point=shader(`
 vec2 q=uvv-.5;
 float radius=dot(q,q);
 col=C.rgb*(2.76*exp(-radius*318.)+.138*exp(-radius*17.));
 opacity=1.-smoothstep(.14,.25,radius);
 `,{vert:`
 vec2 q=(uvv-.5)*C.a;
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 `,opts:{transparent:true,blending:T.AdditiveBlending,depthWrite:false,forceSinglePass:true}})
 for(let segment=0;segment<10;segment++){
  let G=new Batch(),B=new Batch(),A=new Batch(),F=new Batch(),L=new Batch()
  const a=-2.482+segment*.4964
  G.grid(74,76,(u,v)=>{
   let an=a+u*.4964,d=-8+201*v
   let p=xyz(an,d)
   p.y-=S(138,191,d)*149+S(2.294,2.474,abs(an))*112
   G.vertex(p,an,d,[1,1,1,1])
  },true)
  G.draw(ground)
  function lamp(p,size,col){
   let id=L.p.length/3
   for(let j=0;j<4;j++)L.vertex(p,+(j==1||j==2),+(j>1),[...col,size],[0,1,0])
   L.quad(id,id+1,id+2,id+3)
  }
  for(let i=0;i<11;i++){
   let an=a+(i+R()*.876)*.4964/11
   let p=xyz(an,5+R(),0)
   branch(A,[p,p.clone().add(V(0,3.54,0))],.112,.074,[.104,.097,.097,0],4)
   let age=.54+.53*abs(sin(p.x*.941+p.z*1.216))
   if(age>.586)lamp(p.clone().add(V(0,3.62,0)),3.48+age,[3.13*age,1.173*age,.369*age])
   if(age>.586)lamp(p.clone().add(V(0,.27,0)),8.48,[.919*age,.338*age,.138*age])
  }
  for(let row=0;row<8;row++){
   let j=0
   let cnt=Math.round((181+row*14)*.4964/13)
   for(let k=0;k<cnt;k++){
    let an=a+(k+.434+R()*.173)*.4964/cnt,d=14+row*15.3+R()*3.2
    let church=row==1&&((segment==5&&k==1)||(segment==3&&k==0)||(segment==7&&k==3))
    if(abs(an)>2.27)continue
    if(R()>.8-.56*S(4,8,row)&&!church){
     for(let q=0;q<2;q++)spruce(A,F,R,xyz(an+R()*.063-.032,d+R()*14-7,-.72),7+R()*13,1,true)
     continue
    }
    let p=xyz(an,d,-.5),theta=-an+R()*.676-.338+Math.PI*.5*+(Math.sin(an*41+row*36.261)>.49)
    house(B,R,p,theta,church?11:6+R()*5,church?17:8+R()*4.6,church?12:4.3+R()*8,church)
    if(R()<.49)lamp(xyz(an,d-5.8,2.71),6+R()*4,[1.72,.736,.19])
   }
  }
  for(let j=0;j<22;j++){
   let an=a+R()*.4964,d=R()**2*42+6
   spruce(A,F,R,xyz(an,d,-.44),4+R()**2*13,1,true)
  }
  B.draw(mat);A.draw(bark);F.draw(leaves)
  let lamps=L.draw(point);lamps.layers.set(1);lamps.renderOrder=10
 }

 const smoke=shader(`
 float rad=length(uvv-.5);
 float j=C.x;
 vec3 f=fnoise(uvv*.32+C.zw-vec2(.01,.027)*clock);
 opacity=(1.-smoothstep(.24,.5,rad+.184*(f.g-.5)))*(.61+f.x)*.118*sin(j*3.14);
 col=aerial(skyLight*1.41+lightning*.29+vec3(.16,.073,.021)*(1.-j),P);
 `,{vert:`
 float j=fract(C.x+clock*.127+C.y);
 P+=vec3(9.*j*j+.97*j*sin(clock*.98+C.z+j*5.87),j*14.,1.5*j*cos(C.w+j*4.8));
 vec2 q=(uvv-.5)*(1.56+j*10.);
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 C.x=j;
 `,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
 let steam=chimney.draw(smoke);steam.layers.set(1);steam.renderOrder=5
}
