import {T,V,U,scene,mesh,grid,canvas,batch,val,rand,rng,pi,tau,abs,max,min,sin,cos,pick,fb,sm,mix,road,exp,noise} from './base.js'
import {shader,plain,global} from './light.js'
function litter(){
 const mat=plain(`
 vec2 q=uv*2.-1.;
 float r=dot(q,q);
 if(r>1.-.26*abs(sin(atan(q.y,q.x)*3.)))discard;
 vec3 rgb=C*(dome*.86+solar*sunAt(P+vec3(0.,.03,0.))*.75)*(.74+uv.y*.37);
 `)
 const b=batch(mat,false)
 for(let s=-15;s<230;s+=7){
  if(s>65&&s<148)continue
  let spring=s<80
  for(let j=0;j<(spring?971:468);j++){
   const k=rand()<.5?1:-1,z=s+rng(0,7)
   let x=k*(rand()<.17?rng(.08,3.8):3.87-rand()**2*1.39)
   const p=road(z,x,rng(.006,.021)),r=(spring?.031:.081)*rng(.47,1.28)
   const t=rand()*tau
   let c=spring?pick([[1.1,.64,.65],[.9,.45,.56],[1,.74,.72]]):pick([[.87,.18,.021],[.63,.045,.009],[.81,.34,.043],[.36,.097,.011]])
   const point=(a,d)=>p.clone().add(V(r*(a*cos(t)-d*sin(t)*.67),r*.12*a*d,r*(a*sin(t)+d*cos(t)*.67)))
   b.quad(point(-1,-1),point(1,-1),point(1,1),point(-1,1),c)
  }
  b.flush()
 }
}
export function weather(){
 litter()
 const pos=[],attr=[],col=[]
 function add(p,s,c){pos.push(p.x,p.y,p.z);attr.push(...s);col.push(...c)}
 for(let i=0;i<26800;i++){
  const petal=i<4100,autumn=i>=4100&&i<6700
  let s=petal?rng(-14,79):autumn?rng(148,246):rng(218,454)
  let p=road(s,rng(-10,10),rand()*10)
  let r=petal?rng(.019,.059):autumn?rng(.054,.135):rng(.009,.042)
  let c=petal?pick([[1.1,.46,.55],[1.3,.96,.78],[1.1,.71,.83]]):autumn?pick([[.89,.12,.006],[.77,.27,.005],[.94,.054,.009],[1.4,.51,.012]]):[.91,.96,1]
  add(p,[r,rand()*823,petal?0:autumn?1:2,road(s).y],c)
 }
 for(let i=0;i<3600;i++){
  let h=rng(.5,11),s=rng(148.8,153),p=road(s,rng(-5,5),h)
  add(p,[rng(.008,.047),rand()*19,3,road(s).y],[.7,.83,1.])
 }
 for(let i=0;i<1550;i++){
  let t=rand()*4
  add(V(rand()<.5?1:-1,rand(),rand()),[rng(.034,.32),t,4,0],[.6,.68,.76])
 }
 let g=new T.BufferGeometry()
 for(let [k,d,size] of [['position',pos,3],['data',attr,4],['tint',col,3]])g.setAttribute(k,new T.Float32BufferAttribute(d,size))
 const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:U,vertexShader:global+`
 attribute vec4 data;
 attribute vec3 tint;
 uniform vec2 size;
 varying vec4 c;
 varying vec3 tilt;
 void main(){
  float h=data.y,t=time+h;vec3 p=position;
  float r=data.x,l=1.;
  float type=data.z;
  if(type<2.5){
   float snow=type>1.5?1.:0.;
   float v=type<.5?.71:type<1.5?1.48:1.72;
   p.y=data.w+mod(p.y-data.w-(time-(-p.z)/20.)*v,10.);
   p.x+=.92*sin(2.42*t)+sin(1.28*t+h);
   p.z+=.61*sin(t*3.);
   float wake=autoPos.z-p.z;
   p.y+=exp(-sq((wake+3.)*.52))*exp(-sq((p.x-autoPos.x)*.42))*.92;
   l=S(.05,.81,p.y-data.w);if(type<.5)l*=1.-S(63.,78.,-p.z);
   if(type>1.5)l*=.71*S(216.,245.,-p.z)*(1.-.72*S(304.,343.,-p.z));
   if(type>.5&&type<1.5)l*=1.-S(225.,246.,-p.z);
  }else if(type<3.5){
   float f=fract(time*.97+h);
   p.y=data.w+12.1*(1.-f*f);
   p.x+=(f-.8)*.89;
   l=.46;
  }else{
   float f=fract(time*(1.4+.68*position.y)+h);
   float trail=.58+2.01*position.z;
   vec3 side=vec3(-forward.z,0.,forward.x);
   p=autoPos+side*position.x*(.69+.66*position.z*f)+vec3(0.,.091+.79*f*position.y,0.)-forward*(1.32+f*trail*2.4);
   l=sin(f*3.14159)*(.021*water+.021*cold*(1.-night*.86)+.001*fall);
   r*=.53+f*1.69;
  }
  vec3 q=carspace(p);
  vec4 a=modelViewMatrix*vec4(p,1.);float d=-a.z;
  if(type<3.5&&abs(q.x)<.91&&abs(q.z)<2.13&&q.y<1.32)l=0.;
  vec3 color=tint*(dome+solar*(.49+.26*sin(t*8.))+lamps(p));
  if(type>1.5)color+=vec3(.29,.36,.41)*(.16+.51*position.y*.06);
  if(type>3.5)color+=vec3(.62,.061,.018)*beam*.27;
  if(type>.5&&type<1.5)color=mix(color,vec3(.72,.79,.96),S(226.,242.,-p.z));
  float coc=.022*abs(7.-d)/max(.26,d);
  float w=r/max(.35,d);
  float fov=size.y*projectionMatrix[1][1]*.5;
  float px=fov*(w+coc*.22);
  gl_PointSize=clamp(px,1.28,130.);
  c=vec4(air(color,p),l*S(1.38,3.54,d)*(1.-S(18.,42.,d))*min(1.,px*.61)*w/(w+coc*.29));
  gl_Position=projectionMatrix*a;
  if(c.a<.0006||mirrorPass>.1)gl_Position=vec4(2.,2.,2.,1.);
  tilt=vec3(cos(t*5.61),sin(t*5.61),type);
 }`,fragmentShader:`
 varying vec4 c;varying vec3 tilt;
 void main(){
  vec2 p=gl_PointCoord*2.-1.;
  vec2 q=mat2(tilt.x,tilt.y,-tilt.y,tilt.x)*p;
  float type=tilt.z;
  if(type<1.5)q.y*=1.28+abs(tilt.y)*1.6;
  if(type==3.)q.x*=2.6;
  float r=dot(q,q);
  float a=type>3.5?exp(-4.*r):1.-smoothstep(type>1.5?.01:.36,.96,r);
  if(type==1.)a*=1.-smoothstep(.26,.64,r-.23*cos(atan(q.y,q.x)*5.));
  gl_FragColor=vec4(c.rgb,c.a*a);
 }`})
 let o=new T.Points(g,mat);o.renderOrder=18;o.frustumCulled=false;scene.add(o)
}
