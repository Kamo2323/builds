import {T,V,U,scene,mesh,grid,canvas,batch,val,rand,rng,pi,tau,abs,max,min,sin,cos,pick,fb,sm,mix,road,exp,noise} from './base.js'
import {ground} from './road.js'
import {shader,plain} from './light.js'
export function coast(){
 const rock=plain(`
 vec2 p=vec2(-P.z*.086+P.x*.024,P.y*.113+P.z*.019);
 vec3 a=texture2D(cliff,p).rgb;
 vec3 b=texture2D(stone,p*1.82).rgb;
 vec3 m=texture2D(cliffN,p).rgb-.5;
 float q=fb(P.zy*.21);
 vec3 tint=mix(a,b,.18+.66*q);
 n=normalize(n+vec3(m.z*.19,m.y,-m.x)*.91);
 float moss=S(.46,.77,n.y*.41+q*.67+.11*b.g);
 vec3 albedo=mix(lin(tint)*vec3(1.11,1.08,1.05),vec3(.041,.094,.024)*(.17+q),moss);
 float depth=S(-31.,-19.,P.y);
 vec3 rgb=albedo*light(P,n,.49+q*.53)*(.5+depth*.5);
 rgb=mix(rgb,vec3(.235,.423,.614),.315*S(80.,315.,distance(cameraPosition,P)));rgb=mix(rgb,vec3(.813,.906,.941),.62*(1.-S(-19.,-18.0,P.y+q*.78)));
 `,'uniform sampler2D cliff,stone,cliffN;')
 for(let j=0;j<7;j++){
  const g=grid(85,118,(u,v)=>{
   let s=40+20*(j+u),y=-2+v*34
   const rough=fb(s*.21,y*.25),t=fb(s*.51,y*.71),bias=max(0,y-9)
   let x=-6.02-.21*bias+(rough-.5)*4.8+(t-.5)*1.76
   x+=.047*y+min(s-67,0)*.91+min(166-s,0)*1.2
   x+=.42*sin(y*3.4-s*.34+rough*2)
   return road(s,x,y+.24*(rough-.39)+.081*sin(s*4.))
  })
  mesh(g,rock)
 }
 // Karst spurs, buried at different depths in the cliff
 function crag(p,w,h,d){
  const g=grid(37,34,(u,v)=>{
   let a=tau*u,y=v*h,z=sin(a)*d,x=cos(a)*w
   let f=fb((x+p.x)*.32+y*.06,z*.26+p.z+y*.19)
   let r=(1.-sm(.77,1,v))**.45*(.83+.52*(f-.5)+.07*sin(y*2.5+x*.43+f*2.))
   return V(p.x+x*r+.077*y,p.y+y+(.25+sm(.63,.98,v)*1.62)*(f-.5),p.z+z*r)
  })
  return mesh(g,rock)
 }
 for(let s=69;s<157;s+=rng(1.7,3.8)){
  let w=rng(1.3,4.9)
  crag(road(s,-4.45-w,-1.23),w,rng(3,18),rng(1.93,6.2))
 }
 const lip=road(152,-3.1)
 crag(lip.clone().add(V(-2,6.6,0)),7.93,9.93,6.8)
 crag(lip.clone().add(V(-1.65,7.05,-2.36)),8.7,13.55,5.1)
 for(let s=148;s<245;s+=3){
  let x=road(s).x+16.29+max(0,s-151)*.58
  const p=V(x,-31,-s)
  crag(p,rng(4,10),rng(19,27)+sm(154,212,s)*7,rng(5,12))
 }
 // The exposed edge of the headland slopes into the sea.
 for(let j=0;j<14;j++){
  const x=rng(5,25),s=rng(148,157),height=rng(19,31),w=rng(1.7,4.7),d=rng(4.5,9.3)
  crag(road(s,6+x,-29.7),w,height,d)
 }
 for(let j=0;j<42;j++){
  const x=6+j*.61
  const p=road(154+sin(j*.32)*1.31,x,-25)
  crag(p,1.3+2.52*noise(j,6),24.7+2.45*sin(j*.36)-.064*x,4.64+2.37*noise(j,41))
 }
 for(let [x,z,r,h] of [[173,325,117,43],[352,372,179,49],[98,277,49,11],[186,226,26,12],[55,332,71,26]]){
  mesh(grid(138,138,(u,v)=>{
   let a=(u-.5)*2,b=(v-.5)*2,d=Math.hypot(a,b),i=x+r*a,j=z+r*b
   let f=fb(i*.014,j*.017)+.19*fb(i*.094,j*.11)+.091*noise(i*.31,j*.39)
   let ridge=1.-Math.abs(2*fb(i*.067,j*.082)-1)
   const y=-22+h*(.11*ridge+1.05*f-.078-.75*d+.089*Math.sin(i*.049))-.26*r*sm(.58,1,d)
   return V(i+.42*noise(i*.62,j*.65),y,-j)
  }),rock,scene,false)
 }
 const ocean=shader(`
 vec2 p=P.xz;
 float d=distance(P,cameraPosition);
 float chop=noise(p*vec2(.6,1.9)+time*.3)*.51+noise(p*vec2(1.83,6.1)+time*.64)*.33+noise(p*vec2(5.,11.6)-time*.7)*.16;
 float reef=fb(p*.053);
 vec3 sea=mix(vec3(.002,.176,.262),vec3(.002,.599,.523),S(.32,.89,reef));
 sea=mix(sea,vec3(.009,.184,.314),S(48.,165.,d));
 float c=pow(chop,5.);
 vec3 rgb=sea*(.706+.37*chop)+vec3(.53,.788,.9)*(.021+.39*c);
 rgb+=solar*(.22*pow(sat(dot(normalize(sun+v),normalize(vec3(chop-.51,1.,.51-reef)))),310.));
 rgb=mix(rgb,vec3(.256,.507,.734),S(115.,854.,d));
 vec2 ks=p-vec2(39.,-138.);
 float l=clamp(-ks.x/12.,0.,1.);
 float wake=(1.-S(.12,.52,abs(abs(ks.y)-(.61+1.57*l))+.39*chop))*(1.-S(.49,1.,l))*S(-1.,1.,-ks.x);
 rgb+=vec3(.52,.67,.67)*wake*(.26+chop);
 gl_FragColor=vec4(rgb,1.);
 `)
 let o=mesh(grid(2,2,(u,v)=>V(-15+u*970,-19,-1200*v+200)),ocean,scene,false)
 o.userData.flat=true
 const boats=batch(plain('vec3 rgb=C*(dome+solar*.46);'),false)
 for(let [x,z,r] of [[39,-138,.7],[98,-184,.77],[63,-178,.28],[117,-138,.51]]){
  const base=V(x,-18.68,z),p=(u,y,v)=>base.clone().add(V(u*r,y*r,v*r))
  boats.tube(p(-3,.18,0),p(3,.18,0),.67,.33,[.084,.099,.11],8)
  boats.tube(p(0,0,0),p(0,9,0),.068,.043,[.32,.26,.24])
  boats.quad(p(-3.23,1,.1),p(-.18,1,.1),p(-.18,8.7,.1),p(-.4,8.4,.1),[.74,.81,.82])
  boats.tube(p(-3,.77,.1),p(2.4,.77,.1),.093,.16,[.086,.1,.132],6)
  boats.quad(p(.08,1,.1),p(2.4,1,.1),p(.32,7.15,.1),p(.11,7.43,.1),[.64,.53,.42])
 }
 boats.flush()
 falls()
}
function falls(){
 const mat=shader(`
 float x=uv.x*10.,d=1.-uv.y,age=sqrt(.02+d)*1.54;
 float seed=C.r;
 vec2 p=vec2(x,age-time+seed);
 float w=fb(p*vec2(3.13,3.6));
 float misting=fb(p*vec2(17.,8.)-time*.19);
 float strand=fb(vec2(x*19.+w*3.1+misting*.54,p.y*6.1));
 float split=noise(vec2(x*2.17+w*.29,seed+.18*time));
 float cover=split*.38+strand*.46+w*.16;
 float opacity=S(.31,.62,cover)*(.46+.26*misting);
 opacity*=S(0.,.07,uv.x)*(1.-S(.93,1.,uv.x));
 opacity*=1.-.94*exp(-sq((x-6.49)*.61));opacity*=.28+.72*S(.25,.68,w);
 float spray=1.-S(-.2,2.4,P.y-4.66);
 vec3 c=vec3(.49,.65,.78)*(.28+1.01*strand+.28*spray)*(.82+.6*split);
 c+=vec3(.42,.38,.26)*misting*.86;
 c+=vec3(.52,.61,.65)*S(.54,.91,misting)*spray;
 opacity*=.61+.62*S(.28,.65,misting);
 opacity*=.48+.52*S(.53,3.54,length(P-cameraPosition));
 gl_FragColor=vec4(air(c,P),opacity*.661);
 `,{transparent:true,depthWrite:false,forceSinglePass:true})
 for(let i=0;i<4;i++){
  const g=grid(115,59,(u,v)=>{
   let age=Math.sqrt(1-v),x=-5.66+u*10.91
   let a=i*.36+sin(11*u+i*4)*.28
   let z=151.29+a+.31*sin(u*12)+age*(i*.5-.86)+.13*sin(v*15+u*18)
   return road(z,x+(1-age)*-1.6+.3*sin(u*13+i+v),v*14.5-1.75)
  })
  let attr=new Float32Array(g.attributes.position.count*3).fill(i*3.7)
  g.setAttribute('tint',new T.BufferAttribute(attr,3))
  let o=mesh(g,mat,scene,false);o.renderOrder=10+i
 }
}
