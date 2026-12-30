import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp} from './path.js'
const gold=[1,.51,.114],willow=[1,.783,.456],red=[1,.038,.045],blue=[.123,.387,1],rose=[1,.087,.424],green=[.1,.98,.614]
const events=[
 [15.79,-13,64,1169,29,gold],
 [16.38,88,72,1223,44,red],
 [16.75,113,59,1178,23,willow],
 [17.12,-61,81,1243,52,rose],
 [17.43,-136,64,1188,29,willow],
 [17.69,44,53,1179,25,blue],
 [18.06,161,75,1264,52,gold],
 [18.16,-91,92,1223,54,gold],
 [18.52,-13,61,1198,31,red],
 [18.81,91,85,1213,46,willow],
 [19.08,-153,77,1206,45,blue],
 [19.12,-73,72,1198,28,rose],
 [19.29,11,101,1265,53,gold],
 [19.39,150,68,1198,27,red],
 [19.53,54,63,1189,26,green],
 [19.61,-97,94,1236,51,willow],
 [19.79,102,84,1247,42,rose]]
export function fireworks(){
 const R=rnd(174)
 const spark=shader(`
 float tail=1.-uvv.y;
 float spark=powp(1.-abs(uvv.x*2.-1.),1.56);
 float j=.61+.34*sin(C.a*17.+clock*18.+uvv.y*11.);
 float streak=hash(floor(vec2(N.x*337.,uvv.y*32.+clock*3.)));
 j*=.48+.92*streak;
 col=C.rgb*spark*(.22+.78*j)*powp(1.-tail,1.56)*C.a;
 `,{vertex:`
 attribute vec4 tint;
 void main(){
  float age=clock-tint.a;
  vec3 o=position;
  vec3 vel=normal;
  float k=hash(vel.xy);
  float duration=1.21+k*.996;
  float time=max(.0,age-(1.-uv.y)*(.19+.674*k));
  float t=1.-exp(-time*1.674);
  vec3 pos=o+vel*t;
  pos.y-=(4.905+1.27*k)*time*time;
  pos.x+=2.74*time;
  pos+=vec3(cos(time*7.+k*55.),sin(time*6.+k*28.),0.)*1.17*time*k;
  vec3 dv=vel*(1.-t)*1.674+vec3(2.74,-9.81*time,0.);
  vec3 lateral=normalize(cross(dv,cameraPosition-pos)+vec3(.001));
  float bright=(1.-smoothstep(.21,duration,age))*mix(3.,16.,k)*(.82+.18*cos(clock*31.+k*67.));
  pos+=lateral*(uv.x-.5)*(.217+.298*k+.29*smoothstep(.87,1.,uv.y));
  uvv=uv;
  C=vec4(mix(tint.rgb,vec3(1.,.823,.568),.44*smoothstep(.92,1.,uv.y)),bright);
  L=P=pos;N=normal;
  if(age<0.||age>duration)gl_Position=vec4(3.,3.,3.,1.);
  else gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
 }`,opts:{transparent:true,blending:T.AdditiveBlending,depthWrite:false,forceSinglePass:true}})
 const core=shader(`
 float l=length((uvv-.5)*2.);
 float age=clock-C.a;
 float smoke=fnoise(uvv*.198+vec2(age*.029,-age*.033)).x;
 float bright=age<0.?1.:exp(-age*9.);
 vec3 ember=vec3(1.,.59,.195);
 col=mix(ember,C.rgb,step(.0,age))*(exp(-l*l*11.)*bright*.49+exp(-l*l*219.)*bright*7.);
 if(age>0.)col+=C.rgb*(.193+flash*.32)*smoke*(1.-smoothstep(.2,.8,l+smoke*.33))*exp(-age*.74);
 opacity=1.-smoothstep(.65,1.,l);
 `,{vert:`
 float age=clock-C.a;
 if(age<0.)P.y*=1.-sq(age/.712);
 float radius=age<0.?6.:mix(6.,normal.x*(.761+age*.64),smoothstep(.0,.11,age));
 vec2 q=(uvv-.5)*radius;
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 `,opts:{transparent:true,blending:T.AdditiveBlending,depthWrite:false,forceSinglePass:true}})
 const fx=[]
 for(let [time,x,y,s,r,c] of events){
  let B=new Batch(),p=[x,y,-s],M=new Batch()
  let count=R()*128+141
  for(let i=0;i<count;i++){
   let th=R()*TAU,h=2*R()-1,l=Math.sqrt(1-h*h)
   let speed=r*(R()<.24?R()*.71:.77+.341*R())
   let vel=[l*cos(th)*speed,h*speed+5.9,l*sin(th)*speed]
   let col=R()<.14?willow:c
   let seed=vel[0]*292.8
   for(let b=0;b<5;b++){
    let j=(.64+.07*b+.12*Math.sin(seed+b)),h=.22+.14*Math.cos(seed*13+b)
    const v2=vel.map((n,k)=>n*j+1.824*Math.sin(13*b+seed*.17+k*5))
    const col2=col.map((k,n)=>k*(.17+.051*b))
    const tint=[...col2,time+.06+.017*b]
    B.grid(1,2,(u,v)=>B.vertex(p,u,.89+v*.11,tint,v2))
   }
   B.grid(1,12,(u,v)=>B.vertex(p,u,v,[...col,time],vel))
  }
  M.grid(1,1,(u,v)=>M.vertex(p,u,v,[...c,time],[r*2.88,1,1]))
  let sparks=B.draw(spark),smoke=M.draw(core)
  for(let o of [sparks,smoke]){o.layers.set(1);o.frustumCulled=false;o.renderOrder=10}
  fx.push({sparks,smoke,time,p:V(...p),c:V(...c)})
 }
 return function tick(t){
  let peak=0
  U.lightning.value.set(0,0,0)
  for(let f of fx){
   const age=t-f.time
   f.sparks.visible=age>=0&&age<2.2
   f.smoke.visible=age>-.712&&age<3.41
   if(age>0&&age<3.12){
    let strength=S(0,.089,age)*(exp(-age*7.)*.71+exp(-age*2.21)*.36)
    U.lightning.value.addScaledVector(f.c,strength)
    if(strength>peak){peak=strength;U.burst.value.copy(f.p)}
   }
  }
  U.flash.value=peak
 }
}
