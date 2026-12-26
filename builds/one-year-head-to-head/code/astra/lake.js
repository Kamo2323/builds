import {T,V,U,scene,mesh,grid,canvas,batch,val,rand,rng,pi,tau,abs,max,min,sin,cos,pick,fb,sm,mix,road,exp,noise} from './base.js'
import {shader,plain} from './light.js'
function mountain(){
 const face=plain(`
 vec2 p=vec2(P.x+.36*P.z,P.y-.135*P.x)*.033;
 vec3 t=texture2D(stone,p).rgb;
 float ridge=fb(p*1.63);
 float cover=S(.23,.66,n.y+.28*t.r+.52*ridge-.47+P.y*.0015);
 vec3 a=mix(vec3(.042,.057,.091)*(t*.54+ridge),vec3(.68,.77,.94),cover);
 vec3 rgb=a*(dome*.47+solar*max(dot(sun,n),0.)*.6);
 rgb*=.52+.48*S(3.,141.,P.y);
 rgb+=mist*.12*exp(-P.y*.029);
 `,'uniform sampler2D stone;')
 for(let j=0;j<4;j++){
  const g=grid(403,172,(u,v)=>{
   let x=(u-.5)*1100,z=-558-j*91-148*v
   let y=0,d=1,k=.009
   for(let i=0;i<7;i++){
    let f=abs(noise((x+j*127+11*noise(x*.022,z*.041))*k,(z+.27*x+12*noise(x*.02,z*.02))*k)-.5)
    y+=d*(.682-f);d*=.51;k*=2.16
   }
   let h=(y-.24)*(.58+.37*sm(-1,1,sin(x*.021+j*2.7)))
   return V(x,(-.156+sm(-.14,.71,v)*h)*(87+j*38)+j*12+sin(x*.048)*5,z)
  })
  mesh(g,face,scene,false)
 }
}
function ice(){
 const mat=plain(`
 vec2 p=P.xz;
 float d=distance(P,cameraPosition);
 float misty=fb(p*.42);
 float crack=0.;
 vec2 f=p*.24+.043*vec2(noise(p*3.),noise(p*.6));
 vec2 a=floor(f);
 vec2 m=vec2(4.);
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
  vec2 g=a+vec2(float(x),float(y));
  float D=length(f-g-vec2(hash(g),hash(g+52.)));
  if(D<m.x)m=vec2(D,m.x);else if(D<m.y)m.y=D;
 }
 crack=(1.-S(.002,.011,m.y-m.x))*S(.42,.77,misty);
 vec2 nrm=texture2D(snowN,p*.19).rg-.5;
 float grit=texture2D(slush,p*.27).r;
 float t=noise(p*vec2(.61,4.9))-.5;
 float frost=S(.548,.756,misty+.17*(grit-.5)+.08*t);
 vec3 base=vec3(.062,.16,.262)*(.73+.51*misty)+vec3(.48)*crack;
 vec3 refl=vec3(0.);
 if(mirrorPass<.5){
  vec2 uv=vec2(.003*t+.014*nrm.x,.035*nrm.y+.013*t);
  refl=planar(P,uv);
  refl=(refl*2.+planar(P,uv*.63)+planar(P,uv*1.65))*.25;
 }
 vec3 rgb=mix(base,vec3(.79,.81,.875),frost*.81)*(dome+lamps(P));
 rgb+=refl*(.117+.514*pow(1.-sat(dot(v,n)),2.))*(1.-.82*frost);
 vec3 q=carspace(P);
 float red=exp(-sq((abs(q.x)-.6)/(.17+.044*abs(q.z+2.)))-abs(q.z+2.)*.43);
 rgb+=vec3(.56,.013,.002)*red*(.48+.65*grit);
 rgb+=vec3(1.,.384,.081)*.061*pow(max(0.,cos((abs(P.x+4.)-5.8)*.72)),6.)*exp(-abs(P.x+4.)*.073)*(.75+grit);
 rgb*=1.-.95*exp(-length(max(abs(q.xz)-vec2(.69,1.74),vec2(0.)))*4.3);
 `,'uniform sampler2D slush,snowN;')
 const flat=mesh(grid(2,2,(u,v)=>V((u-.5)*570,.023,-312-v*351)),mat,scene,false)
 flat.userData.flat=true
}
const color=(a,k)=>a.map(x=>x*k)
export function village(trees){
 mountain();ice()
 const solid=batch(plain(`
 float ash=fb(P.xy*1.2);
 vec3 rgb=C*(skyLight(n)+solar*max(dot(n,sun),0.)*.76)*(.5+.65*ash);
 rgb+=vec3(.38,.132,.022)*C*exp(-max(0.,P.y-2.)*.24)*ash;
 `),false)
 const shine=batch(plain('vec3 rgb=C*(.42+.26*night);'),false)
 const dots=[]
 const point=(p,c,w)=>{dots.push([p,c,w])}
 const amber=[8.1,2.77,.495],windowColors=[[6,2.04,.38],[3.3,1.29,.21],[1.23,.57,.239],[9,4.98,1.98],[1.35,.67,.19],[.128,.134,.132],[.063,.041,.016]]
 const snow=[.86,.94,1],wood=[.12,.061,.041]
 function chalet(x,y,z,w,h,d){
  const k=pick([[.46,.29,.145],[.54,.48,.36],[.18,.117,.077],[.32,.19,.09],[.67,.62,.47]])
  const p=(a,b,c)=>V(x+a,y+b,z+c)
  let a=w/2,b=d/2,H=h+w*rng(.264,.421)
  solid.box(p(0,h*.5-.66,0),w,h+1.35,d,k)
  for(let i of [-1,1]){
   let X=i*(a+.59)
   solid.quad(p(-a,h,i*b),p(a,h,i*b),p(.03,H,i*b),p(-.03,H,i*b),wood)
   solid.quad(p(0,H,b+.5),p(X,h-.2,b+.5),p(X,h-.2,-b-.5),p(0,H,-b-.5),snow)
   solid.quad(p(0,H,b+.5),p(X,h-.2,b+.5),p(X,h-.5,b+.5),p(0,H-.3,b+.5),snow)
   solid.box(p(X,h-.34,0),.21,.38,d+1.16,wood)
   for(let j=0;j<6;j++){
    const u=j/6
    if(rand()<.74)point(p(X*u,mix(H-.39,h-.46,u),b+.54),amber,.081)
   }
  }
  solid.box(p(a*.58,H-.6,0),.62,2.44,.78,wood)
  solid.box(p(a*.58,H+.69,0),.8,.24,.98,snow)
  const n=Math.max(2,Math.floor(w/2.1)),levels=Math.max(1,Math.floor(h/2.6))
  for(let j=0;j<levels;j++){
   const Y=(j+.54)*h/levels
   solid.box(p(0,Y+.83,b),w,.096,.27,wood)
   for(let l=0;l<n;l++){
    const X=w*((l+.5)/n-.5),c=pick(windowColors)
    solid.box(p(X,Y,b+.053),1.25,1.53,.129,wood)
    shine.box(p(X,Y,b+.13),.88,1.19,.06,c)
    solid.box(p(X,Y,b+.165),.074,1.32,.072,wood)
    solid.box(p(X,Y+.17,b+.166),.88,.059,.068,wood)
    if(c[0]>2)point(p(X,Y,b+.18),c,.83)
   }
   for(let i of [-1,1])for(let f of [-.61,0,.61])shine.box(p(i*(a+.006),Y,f*b),.072,1.18,.78,pick(windowColors))
  }
  shine.box(p(0,h+.76,b+.026),.87,.91,.051,pick(windowColors))
  if(rand()<.54){
   solid.box(p(0,h-2.42,b+.3),w+.28,.23,1.15,snow)
   solid.box(p(0,h-1.86,b+.83),w+.32,.114,.122,wood)
   for(let i=-a;i<a;i+=.29)solid.box(p(i,h-2.09,b+.83),.086,.51,.096,wood)
  }
 }
 const landY=(x,s)=>max(0,s-521+.12*abs(x))*mix(.09,.32,fb(x*.039,s*.02))+.32+1.38*fb(x*.1,s*.084)
 let slope=mesh(grid(247,141,(u,v)=>{
  const x=(u-.5)*500,s=506+v*160-abs(x)*.21
  return V(x,landY(x,s)-2.4*(1-sm(0,.068,v)),-s)
 }),plain(`
 vec3 rgb=vec3(.71,.83,1.)*light(P,n,.85);
 rgb+=vec3(.36,.127,.036)*noise(P.xz*.19);
 `),scene,false)
 slope.userData.terrain=false
 for(let j=0;j<9;j++){
  for(let x=-151+rng(0,12);x<155;){
   const w=rng(5.3,11.67),s=521+j*12+rng(-3.4,3.1)-abs(x)*.21,y=landY(x,s)
   if(abs(x-14)>10||j>2){
    if(rand()<.71)chalet(x,y-.43,-s,w,rng(4.62,9.73),rng(6.7,10.12))
    else trees.fir(V(x,y-.63,-s),rng(8,18),true)
   }
   x+=w+rng(1.43,7.39)
  }
  solid.flush();shine.flush();trees.pine.flush();trees.wood.flush()
 }
 function steeple(x,z,h){
  const b=landY(x,-z),p=(i,j,k)=>V(x+i,b+j,z+k)
  solid.box(p(0,h*.5-1,0),4.82,h+2,4.62,[.86,.69,.49])
  solid.box(p(0,h-5.6,0),5.31,.45,5.07,wood)
  for(let i of [-1,1]){
   shine.box(p(i*1.06,h-2.5,2.39),1.16,3.54,.18,[3.46,1.61,.283])
   solid.box(p(i*2.35,h*.45,2.28),.41,h*.94,.48,[.49,.31,.14])
  }
  solid.box(p(0,h,0),5.66,.47,5.63,snow)
  solid.tube(p(0,h,0),p(0,h+10.2,0),3.93,.11,[.2,.27,.25],8)
  for(let i=0;i<8;i++){
   let t=i*pi/4
   solid.tube(p(cos(t)*3.94,h,sin(t)*3.94),p(0,h+10.42,0),.147,.086,snow,5)
  }
  shine.tube(p(0,h+10.,0),p(0,h+12,0),.08,.08,amber)
  shine.box(p(0,h+11.36,0),1.33,.142,.137,amber)
  shine.tube(p(0,h-8,2.35),p(0,h-8,2.48),1.38,1.38,[1.76,.94,.33],24)
  shine.box(p(0,h-8,2.4),1.81,1.84,.094,[.84,.53,.215])
  for(let [a,c] of [[.25,1.12],[-.65,.18]])solid.tube(p(0,h-8,2.56),p(a,h-8+c,2.56),.097,.071,wood,5)
  point(p(0,h+11.2,.1),amber,.82)
  point(p(0,h-4,2.41),amber,4.9)
 }
 steeple(14,-521,18.3);steeple(-68,-550,21)
 for(let x=-148;x<=148;x+=rng(1,2.91)){
  let s=513+.6*sin(x*.32)-abs(x)*.21
  point(V(x,landY(x,s)+.7,-s),pick([amber,[4.27,1.3,.24],[3.11,1.91,.54]]),.22)
 }
 for(let k of [-1,1])for(let s=307;s<516;s+=8.18){
  const x=-4.1+(s-350)*.041+5.33*k
  let p=V(x,.41,-s)
  solid.box(p,.146,.74,.15,wood)
  solid.box(p.clone().add(V(0,.38)),.34,.067,.34,[.41,.31,.29])
  shine.box(p.clone().add(V(0,.196)),.217,.27,.21,amber)
  point(p.clone().add(V(0,.22,.11)),amber,.83)
 }
 solid.flush();shine.flush();glows(dots)
}
function glows(items){
 let a=[],c=[],r=[]
 for(let [p,col,w] of items){a.push(...p.toArray());c.push(...col);r.push(w)}
 let g=new T.BufferGeometry()
 for(let [k,d,size] of [['position',a,3],['tint',c,3],['radius',r,1]])g.setAttribute(k,new T.Float32BufferAttribute(d,size))
 const mat=new T.ShaderMaterial({uniforms:U,transparent:true,blending:T.AdditiveBlending,depthWrite:false,vertexShader:`
 uniform vec2 size;uniform float night,mirrorPass;
 attribute vec3 tint;attribute float radius;
 varying vec3 c;
 void main(){
  vec4 p=modelViewMatrix*vec4(position,1.);
  gl_Position=projectionMatrix*p;
  float px=size.y*projectionMatrix[1][1]*radius/(-p.z);
  gl_PointSize=clamp(px*4.8*(mirrorPass>1.?.46:.78),2.,184.);
  if(mirrorPass==1.)gl_PointSize=min(gl_PointSize,13.);
  c=tint*(.21+night*.33)*min(1.,px*.68)*exp(p.z*.0023);
  if(p.z> -1.||p.z< -290.)c*=0.;
 }`,fragmentShader:`
 varying vec3 c;
 void main(){float d=length(gl_PointCoord-.5)*2.;
 gl_FragColor=vec4(c*(.17*exp(-d*6.9)+.012*exp(-d*3.)+1.42*exp(-d*d*520.)),1.);
 }`})
 let o=new T.Points(g,mat);o.renderOrder=7;scene.add(o)
}
