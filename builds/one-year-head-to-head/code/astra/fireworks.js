import {T,V,U,scene,rand,rng,pi,tau,abs,max,min,sin,cos,pick,sqrt} from './base.js'
export function fireworks(){
 const gold=[1,.51,.159],rose=[1,.043,.125],pearl=[1,.792,.46],aqua=[.21,.68,.96],coral=[1,.143,.03]
 const shows=[
  [16.54,-39,33,-521,16,rose,1],[16.92,47,38,-553,18,gold,0],
  [17.36,8,47,-557,16,aqua,0],[17.71,-69,28,-546,15,pearl,1],
  [18.04,65,41,-528,21,rose,1],[18.26,-18,33,-518,15,gold,2],
  [18.71,-52,41,-522,21,coral,0],[18.94,28,32,-513,15,pearl,2],
  [19.22,-7,44,-551,19,rose,1],[19.41,58,27,-525,15,gold,2],
  [19.54,-34,29,-518,14,aqua,1],[19.68,19,49,-557,16,coral,0]]
 let pos=[],d=[],col=[],timing=[]
 function add(c,v,h,t){pos.push(...c);d.push(...v);col.push(...h);timing.push(...t)}
 for(let [start,x,y,z,r,color,type] of shows){
  let p=[x,y,z]
  const n=type===1?184:131
  for(let i=0;i<n;i++){
   let f=2*i/n-1,a=i*2.399963+rng(-.084,.084)
   let k=r*rng(.74,1.04)*(rand()<.22?.56:1),l=sqrt(1-f*f)
   let v=[k*l*cos(a),k*f*(type===2?1.14:1),k*l*sin(a)]
   let life=(type===2?1.74:1.28)*rng(.65,1.16),s=start+rng(-.028,.051)
   let h=rand()<.18?pearl:color,hue=h.map(c=>c*rng(.68,1.38))
   for(let j=0;j<39;j++)add(p,v,hue,[s,life,j/38,type])
  }
  for(let i=0;i<164;i++)add(p,[rng(-.31,.31),rng(-.16,.19),rng(-.12,.12)],gold,[start,.81,i/164,3])
  add(p,[0,0,0],color,[start,1,0,4])
  for(let j=0;j<16;j++)add(p,[rng(-.81,.81),rng(-.56,.74),rng(-.64,.64)],color,[start,1.35,rng(.3,.63),5])
 }
 let g=new T.BufferGeometry()
 for(let [name,a,k] of [['position',pos,3],['velocity',d,3],['tint',col,3],['params',timing,4]])g.setAttribute(name,new T.Float32BufferAttribute(a,k))
 let mat=new T.ShaderMaterial({uniforms:U,transparent:true,blending:T.AdditiveBlending,depthWrite:false,vertexShader:`
 uniform float time,mirrorPass;
 uniform vec2 size;
 attribute vec3 velocity,tint;
 attribute vec4 params;
 varying vec3 c;varying float type;
 void main(){
  float t=time-params.x,life=params.y,j=params.z;type=params.w;
  vec3 p=position;
  float width;
  float lum=1.;
  float x=dot(velocity,vec3(73.,29.,17.));
  if(type<3.){
   float len=type==2.?.58:.307;
   t-=len*j*(.53+.47*smoothstep(0.,.61,t));
   float q=max(0.,t);
   p+=velocity*(1.-exp(-2.51*q))+vec3(q*1.83,-5.24*q*q,0.);
   float flicker=.54+.46*sin(x+31.*q);
   lum=(1.-smoothstep(life*.51,life,t))*(.4+.88*flicker);
   lum*=j<.005?13.:1.76*pow(1.-j,1.61);
   width=j<.005?.41:.214;
   if(t<0.||t>life)lum=0.;
  }else if(type==3.){
   float u=(t+.87)/.87-j*.25;
   p.y=1.+(position.y-1.)*u*(1.34-.34*u);
   p.x+=sin(position.x)*6.*(1.-u);
   p+=velocity*sqrt(j);
   width=.24+j*.16;
   lum=u<0.||u>1.?0.:1.31*pow(1.-j,2.);
  }else if(type==4.){
   width=11.+max(t,0.)*35.;
   lum=t>=0.?.762*exp(-5.3*t):0.;
  }else{
   p+=velocity*min(1.7,t)*13.;
   width=j*28.*(.3+max(0.,t));
   lum=t<0.?0.:.043*exp(-1.83*t);
  }
  vec4 a=modelViewMatrix*vec4(p,1.);
  gl_Position=projectionMatrix*a;
  float px=.5*size.y*projectionMatrix[1][1]*width/max(1.,-a.z);
  if(mirrorPass>.5)px*=mirrorPass==1.?.22:.62;
  gl_PointSize=clamp(px,1.22,255.);
  c=tint*lum*min(1.,px*px*.62);
  if(lum<.0004)gl_Position=vec4(2.,2.,2.,1.);
 }`,fragmentShader:`
 varying vec3 c;varying float type;
 void main(){
 vec2 uv=gl_PointCoord*2.-1.;float r=dot(uv,uv);
 float a=type<4.?exp(-3.7*r):exp(-4.4*r);
 gl_FragColor=vec4(c*a,1.);
 }`})
 let o=new T.Points(g,mat);o.renderOrder=14;scene.add(o)
}
