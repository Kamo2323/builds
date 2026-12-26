import {T,V,U,scene,mesh,grid,canvas,batch,val,rand,rng,pi,tau,abs,max,min,sin,cos,pick,fb,sm,mix,road} from './base.js'
import {ground} from './road.js'
import {shader,plain} from './light.js'
function foliageMap(kind){
 return canvas(768,768,(c,w,h)=>{
  const flower=kind===0
  function dab(x,y,a,s,r,col){
   c.fillStyle=col;c.beginPath();c.ellipse(x,y,s,r,a,0,tau);c.fill()
  }
  function twig(x,y,u,v,r){
   c.strokeStyle='#4b3b33';c.lineWidth=r;c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(mix(x,u,.54)+rng(-10,10),mix(y,v,.56)+rng(-12,12),u,v);c.stroke()
  }
  let tips=[]
  for(let i=0;i<17;i++){
   let t=i*2.39,l=rng(125,264),x=382+cos(t)*l,y=399+sin(t)*l*.91
   twig(375,386,x,y,rng(2,5))
   for(let j=0;j<12;j++){
    let a=t+rng(-1.37,1.37),r=rng(31,115)
    let u=x+cos(a)*r,v=y+sin(a)*r
    if(u<43||u>724||v<44||v>720)continue
    twig(x,y,u,v,rng(.64,2.1));tips.push([u,v,rand()])
   }
  }
  for(const [x,y,a] of tips){
   for(let i=0;i<(flower?54:29);i++){
    let t=rng(0,tau),r=rng(0,51),u=x+cos(t)*r,v=y+sin(t)*r
    if(u<14||v<14||u>752||v>752)continue
    let g=Math.floor(72+92*a+rng(-22,85)),l=rng(4.5,13),angle=rng(0,pi)
    let color='rgb('+g+','+(g*rng(.88,1.05))+','+g+')'
    dab(u,v,angle,l,flower?l*.84:l*rng(.28,.62),color)
    if(flower)dab(u-l*.22,v-l*.21,angle,l*.48,l*.42,'rgba(255,230,244,0.42)')
    else dab(u+1,v+2,angle,l*.87,l*.13,'rgba(255,222,140,0.22)')
   }
  }
 })
}
function firMap(){
 return canvas(768,482,(c,w,h)=>{
  function path(x,y,x1,y1,x2,y2,b,col){
   c.lineWidth=b;c.strokeStyle=col;c.lineCap='round';c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(x1,y1,x2,y2);c.stroke()
  }
  path(15,104,342,274,725,316,10,'#2e3631')
  for(let i=0;i<95;i++){
   let t=i/96,x=22+t*662,y=115+262*t-63*t*t
   let d=(1.1-t*.58)*rng(72,159),k=i%3===0?-1:1
   let u=min(737,x+d*rng(.43,.88)),v=y+k*d*rng(.37,1.03)
   path(x,y,x+44,y+27,u,v,5,'#18262b')
   let g=rng(.59,1.06)
   for(let j=0;j<45;j++){
    let f=rand(),X=mix(x,u,f),Y=mix(y,v,f)+sin(f*pi)*23
    let a=rng(-.24,2.97),len=rng(12,40)
    path(X,Y,X+6,Y+7,X+cos(a)*len,Y+sin(a)*len,rng(1,4),'#212d32')
   }
   for(let j=0;j<21;j++){
    let f=rand(),X=mix(x,u,f),Y=mix(y,v,f)+sin(f*pi)*20-11
    let len=rng(9,24),a=rng(-.54,.71)
    const b=rng(141,248)*g
    path(X,Y,X+6,Y-7,X+cos(a)*len,Y+sin(a)*len,rng(4,17),'rgb('+b+','+(b*1.03)+','+(b*1.06)+')')
   }
  }
 })
}
function wildMap(){
 return canvas(512,256,(c,w,h)=>{
  for(let i=0;i<810;i++){
   let x=rng(23,489),y=rng(66,249)+abs(x-256)*.24
   let d=rng(-37,37),l=rng(2,8),g=rng(75,222)
   c.fillStyle='rgb('+g+','+g+','+(g*.59)+')'
   c.beginPath();c.moveTo(x,256);c.quadraticCurveTo(x,176,x+d,y);c.lineTo(x+l,257);c.fill()
   if(rand()<.042){c.fillStyle='#ffeca1';c.beginPath();c.arc(x+d,y,3.8,0,tau);c.fill()}
  }
 })
}
function leafBatch(map,kind){
 const k='leaf'+kind;val(k,map)
 const mat=plain(`
 vec4 m=texture2D(`+k+`,uv);
 if(m.a<.43) discard;
 float sh=sunAt(P+sun*.135);
 vec3 a=m.rgb*C;
 float back=pow(max(0.,dot(-v,sun)),3.);
 float ao=.61+.37*S(2.,11.,P.y);
 vec3 rgb=a*(dome*ao*(.58+uv.y*.42)+solar*(.56+.26*abs(dot(n,sun))+.27*back)*(sh+.065*back));
 rgb+=a*lamps(P)*.73;
 rgb*=.79+.41*S(.12,.79,noise(P.xz*.87+P.y*.466));
 
 `+(kind===2?`rgb*=.25+m.g*.83;`:``),
 'uniform sampler2D '+k+';')
 const batcher=batch(mat,kind!==3)
 const depth=new T.MeshBasicMaterial({side:T.DoubleSide,map,alphaTest:.81,colorWrite:false})
 const done=()=>{let m=batcher.flush();if(m)m.customDepthMaterial=depth;return m}
 return {...batcher,flush:done}
}
const mul=(v,s)=>v.map(x=>s*x)
function leaf(b,p,x,y,color){
 b.quad(p.clone().sub(x).sub(y),p.clone().add(x).sub(y),p.clone().add(x).add(y),p.clone().sub(x).add(y),color)
}
export function forest(){
 const wood=batch(plain(`
  vec3 t=texture2D(bark,uv).rgb;
  vec3 a=C*lin(t)*(.68+.57*noise(P.xy*3.1));
  vec3 rgb=a*light(P,n,.57+.31*S(1.,9.,P.y));
 `,'uniform sampler2D bark;'))
 const spring=leafBatch(foliageMap(0),0),maple=leafBatch(foliageMap(1),1),pine=leafBatch(firMap(),2),wild=leafBatch(wildMap(),3)
 function bunch(b,p,r,col,n){
  for(let i=0;i<n;i++){
   const a=rng(0,pi*2),az=rng(-.95,.95)
   const x=V(cos(a),az*.49,sin(a)).normalize().multiplyScalar(r*rng(.56,1.15))
   let y=V(-sin(a)*az,rng(.16,.88),cos(a)*az).normalize().multiplyScalar(r*rng(.48,.86))
   let q=p.clone().add(V(rng(-.54,.54)*r,rng(-.45,.49)*r,rng(-.61,.61)*r))
   leaf(b,q,x,y,mul(col,rng(.61,1.23)))
  }
 }
 function broad(s,x,type,scale=1,far=false){
  const tree=type===0?spring:maple
  if(x>0&&type===1&&s<175)x=4.75+.76*(x-4.75)
  if(x>0&&type===1&&s<225)x+=2.02*sm(164,184,s)
  if(x>0&&type===0&&s<40)x+=2.33*sm(40,13,s)
  const p=ground(s,x).add(V(0,-.37,0))
  const hot=pick([[1.03,.236,.009],[.81,.061,.006],[.965,.485,.024],[.84,.113,.004],[.64,.024,.004],[.97,.335,.014]])
  const petal=pick([[1.24,.59,.79],[1.39,.92,.99],[1.23,.426,.697],[1.4,.74,.92]])
  const base=type===0?petal:type===1?hot:[.098,.177,.034]
  let r=(type===2?.22:rng(.118,.327))*scale
  const bark=mul([.49,.38,.35],rng(.49,1.09))
  let p1=p.clone(),lean=rng(-.65,.65)
  const h=rng(2.24,3.77)*scale*(type===1?1.31:1)
  for(let i=0;i<4;i++){
   let q=p1.clone().add(V((lean/3.5+rng(-.23,.23))*scale,h*.25,rng(-.25,.25)*scale))
   wood.tube(p1,q,r*(i===0?1.54:1),r*.935,bark,far?5:9)
   p1=q;r*=.939
  }
  const arms=far?5:8
  for(let i=0;i<arms;i++){
   let a=tau*i/arms+rng(-.4,.4),len=rng(1.34,2.56)*scale
   const dir=V(cos(a),rng(.42,1.36),sin(a))
   let fork=p1.clone().lerp(p,.066*(i%4))
   let q=fork.clone().addScaledVector(dir,len*.48)
   if(i%3==0)q.y+=scale*.54
   if(abs(q.x-road(s).x)<3.94)q.y+=.95
   let end=q.clone().addScaledVector(dir,len*.52).add(V(rng(-.4,.4),rng(-.5,.4),rng(-.4,.4)))
   wood.tube(fork,q,r*.65,r*.409,bark,7)
   wood.tube(q,end,r*.45,r*.235,bark)
   for(let k=0;k<(far?2:4);k++){
    let start=k===0?q:end
    let t=a+rng(-1.38,1.38),length=rng(.94,2.72)*scale
    let tip=start.clone().add(V(cos(t)*length,rng(.06,1.65)*scale,sin(t)*length))
    if(abs(tip.x-road(-tip.z).x)<3.91)tip.y=max(tip.y,road(-tip.z).y+4.56)
    let elbow=start.clone().lerp(tip,.57).add(V(.078,-rng(.023,.445),-.14))
    wood.tube(start,elbow,r*.284,r*.117,bark,5)
    wood.tube(elbow,tip,r*.129,.012,bark,4)
    if(!far)for(let j of [-1,1]){
     let m=tip.clone().add(V(j*sin(a)*.74,rng(-.18,.77),j*cos(a)*.63))
     wood.tube(elbow,m,.035,.008,bark,4)
    }
    bunch(tree,tip,scale*rng(1.01,1.68),mul(base,rng(.69,1.22)),far?3:5)
   }
  }
 }
 for(let sign of [-1,1]){
  for(let s=-16;s<69;s+=rng(5.1,8.5)){
   broad(s,sign*rng(4.61,6.11),0,rng(.9,1.24));broad(s,sign*rng(10,16),0,rng(.84,1.35),true)
   spring.flush();wood.flush()
  }
  for(let s=156;s<232;s+=rng(3.21,6.55)){
   broad(s,sign*rng(4.98,7.16),1,rng(1.05,1.46))
   broad(s,sign*rng(9.2,15),1,rng(1.21,1.74),true)
   broad(s,sign*rng(18,31),1,rng(.95,1.64),true)
   maple.flush();wood.flush()
  }
  for(let a=-12;a<229;a+=12){
   for(let i=0;i<45;i++){
    const s=a+rng(0,12),x=(rng(4.37,7.88)+(sign>0&&(s<36||s>174&&s<225)?2.44:0))*sign,p=ground(s,x)
    if(s>71&&s<151&&sign>0)continue
    const autumn=s>155
    let r=rng(.47,1.29),k=rng(.18,.49)
    const color=mul(autumn?[.53,.145,.007]:[.16,.276,.035],rng(.4,.99))
    leaf(wild,p.clone().add(V(0,k*.7)),V(r*.54,0,r*.54),V(0,k*.97,0),color)
    if(rand()<.53)bunch(maple,p.add(V(0,.27,0)),r*.88,color,7)
   }
   wild.flush();maple.flush()
  }
 }
 for(let s=71;s<155;s+=rng(3,10)){
  broad(s,-rng(6.6,8.9),2,rng(.71,1.07),true);maple.flush();wood.flush()
 }
 function fir(p,h,far=false){
  const col=mul([.79,.88,.96],rng(.57,1.05)),width=h*rng(.113,.189)
  const trunk=[.36,.355,.37]
  let tip=p.clone().add(V(0,h,0))
  wood.tube(p,tip,h*.018,.027,trunk,6)
  const n=far?50:165
  for(let i=0;i<n;i++){
   const f=i/n,a=i*2.399+rng(-.34,.34),r=(.041+(1-f)**.77)*width*rng(.75,1.16)
   let o=p.clone().lerp(tip,.092+.92*f),x=V(cos(a),0,sin(a)),y=V(-sin(a),0,cos(a))
   const b=far?.6:.47
   let u=x.clone().multiplyScalar(r*.68)
   let v=y.clone().multiplyScalar(b*rng(.36,.86)*r).add(V(0,r*.389,0))
   let m=o.clone().addScaledVector(x,r*.494).add(V(0,-r*rng(.053,.43),0))
   leaf(pine,m,u,v,mul(col,(.59+.47*f)*rng(.65,1.22)))
   if(!far)leaf(pine,m,u,y.multiplyScalar(.47*r).add(V(0,rng(-.1,.19)*r)),mul(col,rng(.51,.91)))
  }
 }
 for(let k of [-1,1])for(let a=226;a<316;a+=9){
  for(let i=0;i<20;i++){
   let s=a+rng(0,9),x=(i<4?rng(5,9):rng(9,39))*k
   if(s>301&&abs(x)<(s-301)*1.24)continue
   fir(ground(s,x).add(V(0,-.46)),rng(6.13,15.95)*(i>7?1.3:1),i>=5)
  }
  pine.flush();wood.flush()
 }
 function margins(){
  for(let i=0;i<165;i++){
   let x=rng(5.3,36),s=rng(154.31,178.32)
   let p=ground(s,x),r=rng(.59,1.98)
   const top=p.clone().add(V(0,rng(.33,.86)*r,0))
   wood.tube(p.clone().add(V(0,-.17)),top,.079,.03,[.42,.34,.29])
   const green=pick([[.036,.068,.017],[.078,.123,.032],[.074,.095,.019],[.12,.147,.036]])
   bunch(maple,top,r,mul(green,rng(.48,1.28)),11)
  }
  wood.flush();maple.flush()
  for(let j=0;j<3;j++){
   for(let i=0;i<126;i++){
    const s=rng(78,150),x=-rng(4.63,6.37),r=rng(.41,1.25)
    let p=road(s,x,rng(.1,2.4)+j*2.35)
    bunch(maple,p,r,pick([[.086,.16,.026],[.071,.124,.021],[.055,.084,.013]]),6)
   }
   maple.flush()
  }
  for(let i=0;i<145;i++){
   let s=rng(149.,155.9),p=ground(s,rng(5.7,30.5)),r=rng(.78,1.86)
   bunch(maple,p.add(V(0,.27,0)),r,[.062,.085,.014],10)
  }
  maple.flush()
 }
 return {fir,wood,pine,margins}
}
