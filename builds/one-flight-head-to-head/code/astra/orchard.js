import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp} from './path.js'
import {grow} from './forest.js'
export let bark,leaves,earth,stones
export function garden(){
 bark=shader(`
 vec2 u=uvv;
 vec3 t=texture(barkMap,u).rgb;
 vec3 detail=texture(barkN,u).xyz-.5;
 n=normalize(n+detail*.36);
 float sh=PCF(P+.046*n);
 col=t*t*C.rgb*lightAt(P,n,sh)*(.68+.32*sh);
 col=mix(col,lightAt(P,n,sh)*.69,C.a*smoothstep(.15,.83,n.y+detail.x*.4));
 col=aerial(col,P);`,{extra:'uniform sampler2D barkMap,barkN;'})
 leaves=shader(`
 vec3 al=sampleLeaf.rgb/max(.3,sampleLeaf.a);
 al=al*al*C.rgb;
 float term=abs(dot(n,sun)), sh=PCF(P+sun*.069);
 float back=powp(dot(-v,sun),5.);
 float trans=(.31+.531*term+back*.6);
 vec3 ambient=skyLight*(.38+.35*max(0.,n.y)+.08*sh)+bounce*.19;
 vec3 ray=key*(sh+.04)*trans;
 col=al*(ambient+ray+lightning*.32)+sh*back*key*al*.38;
 col=aerial(col,P);`,{extra:'uniform sampler2D sprig;',prefix:`
 vec4 sampleLeaf=texture(sprig,uvv);
 if(sampleLeaf.a<.379)discard;`,vert:`
 float wind=.046*sin(clock*1.14+P.z*.7+P.x*.42)+.043*sin(P.x+clock*2.7+P.y);
 P.x+=wind*C.a;
 P.y+=.36*wind*C.a;`})
 earth=shader(`
 vec2 u=P.xz;
 vec3 nt=fnoise(u*.032);
 float frost=C.a;
 vec3 alb=texture(grassMap,u*.183).rgb;
 vec3 m=texture(mossMap,u*.34).rgb;
 float patch01=smoothstep(.38,.57,nt.y+.2*(.64-n.y));
 alb=mix(alb,m,patch01);
 if(P.z< -416.)alb=mix(alb,texture(litterMap,u*.16).rgb,.86);
 vec3 detail=texture(grassN,u*.23).xzy-.5;
 n=normalize(n+detail*.52);
 vec3 tint=C.rgb*(.62+nt.z*.75);
 vec3 snow=texture(snowMap,u*.145).rgb;
 float cover=smoothstep(.34,.62,frost+nt.r*.34-.15);
 float sh=PCF(P+.075*n);
 vec3 color=mix(alb*alb*tint,snow*snow*.93,cover);
 vec3 rad=lightAt(P,n,sh);
 col=color*rad*(.58+.42*sh+.12*cover);
 col=aerial(col,P);`,{extra:'uniform sampler2D grassMap,mossMap,snowMap,litterMap,grassN;'})
 stones=shader(`
 vec2 u=uvv;
 vec3 c=texture(mossMap,u).rgb;
 vec3 nf=texture(mossN,u).rgb-.5;
 n=normalize(n+nf*.52);
 float sh=PCF(P+.055*n);
 col=c*c*C.rgb*lightAt(P,n,sh)*(.54+.46*sh);
 col=mix(col,lightAt(P,n,sh)*.64,C.a*smoothstep(.36,.7,n.y+nf.x*.6));
 col=aerial(col,P);`,{extra:'uniform sampler2D mossMap,mossN;'})
}
export function branch(B,pts,r0,r1,color,sides=6){
 let base=pts[0].clone(),u=V(0,0,1),v=V(),first=true
 for(let j=0;j<pts.length;j++){
  const t=pts[min(j+1,pts.length-1)].clone().sub(pts[max(0,j-1)]).normalize()
  if(first&&abs(t.z)>.94)u.set(1,0,0)
  first=false
  v.crossVectors(t,u).normalize()
  u.crossVectors(v,t).normalize()
  let r=mix(r0,r1,j/(pts.length-1))
  for(let i=0;i<=sides;i++){
   let a=i/sides*TAU,n=u.clone().multiplyScalar(cos(a)).addScaledVector(v,sin(a))
   let p=pts[j].clone().addScaledVector(n,r),id=B.vertex(p,i/sides*r0*2.7,p.distanceTo(base)*.41,color,n)
   if(i&&j)B.quad(id-sides-2,id-sides-1,id,id-1)
  }
 }
}
export function card(B,p,a,slant,w,h,rgba,ix,tilt=0){
 let u=V(cos(a),0,sin(a)),v=V(-sin(a)*sin(slant),cos(slant),cos(a)*sin(slant))
 const n=u.clone().cross(v).normalize()
 let x=u.clone().multiplyScalar(cos(tilt)).addScaledVector(v,sin(tilt)).multiplyScalar(w*.5)
 let y=v.multiplyScalar(cos(tilt)).addScaledVector(u,-sin(tilt)).multiplyScalar(h*.5)
 let start=B.p.length/3
 for(let i=0;i<4;i++){
  const xx=i==1||i==2?1:-1,yy=i>1?1:-1
  B.vertex(p.clone().addScaledVector(x,xx).addScaledVector(y,yy),(ix%4+.5+.49*xx)*.25,(Math.floor(ix/4)+.5+.49*yy)*.2,rgba,n.clone().addScaledVector(x,xx*.36).addScaledVector(y,yy*.36).normalize())
 }
 B.quad(start,start+1,start+2,start+3)
}
export function tree(B,F,R,root,z,scale,kind,far=false){
 if(kind===0)grow(0,root,scale*13.4,R,far?1:0)
 else grow(1,root,scale*10.88,R,far?2:1,kind)
}
export function boulder(B,R,p,d,color,detail=7){
 const a=R()*TAU,shape=R()*2+1
 B.grid(detail+2,detail,(s,t)=>{
  let b=s*TAU,c=PI*t
  let n=V(cos(b)*sin(c),cos(c),sin(b)*sin(c))
  let rad=.93+.113*sin(n.x*8+n.y*3+shape)+.069*sin(n.y*9+n.z*9)+.062*cos(n.x*13+n.z*4+shape)
  let x=n.x*d.x*rad,y=n.y*d.y*rad,z=n.z*d.z*rad
  let o=V(x*cos(a)+z*sin(a),y+n.x*.119*d.y,z*cos(a)-x*sin(a)).add(p)
  B.vertex(o,s*2.5*d.x,t*d.y,color)
 })
}
function shore(s,side){return width(s)+side*1.36*sin(s*.171)+.74*sin(.423*s)}
function rise(j,s){
 return -.18+max(-2,j)*.25+.46*sin(j*.91+s*.34)*sin(.37*s+j*.215)+.15*sin(s*1.71+j*.86)+.064*sin(s*3.85-j*3.12)
}
export function spring(){
 garden()
 let R=rnd(805)
 const T=rnd(5561)
 for(let i=0;i<8;i++){
  let side=i%2==0?1:-1,s=166+i*4.43
  if(side<0)s-=4
  grow(0,V(X(s)+side*(17.1+T()*2.45),top+1.13,-s),22.3+T()*2.8,T,0,0,.875,side*.357)
 }
 for(let side of [-1,1]){
  for(let i=0;i<3;i++){
   let s=193+3.1*i
   grow(0,V(X(s)+side*(15.8+T()*1.24),top+1.6,-s),25.84+T()*2.2,T,0,0,.93,side*.451)
  }
  for(let start=-78;start<lip;start+=35){
   let B=new Batch(),F=new Batch(),G=new Batch(),K=new Batch()
   let end=min(start+35,lip)
   G.grid(78,95,(u,v)=>{
    let s=mix(start,end,v),j=-8+u*u*77,dy=rise(j,s)
    let wet=.47+.47*S(0,2,dy)
    G.vertex([X(s)+side*(shore(s,side)+j),top+dy,-s],u,v,[wet*.84,wet,wet*.61,0])
   },side<0)
   for(let i=start;i<end;i+=7.3+R()*3.8){
    for(let row=0;row<3;row++){
     let s=i+R()*3,j=1.28+R()*3.4+row*(7+R()*4)
     if(s>lip-3)continue
     if(side==1&&s<44)j+=9.36
     if(side==-1&&s<35)j-=2.2
     if(side==-1&&s>58&&s<164)j+=10.
     j+=S(86,144,s)*(3.92+1.23*sin(s*.27));
     let root=V(X(s)+side*(shore(s,side)+j),top+rise(j,s)-.71,-s)
     let delta=S(116,168,s)
     let h=10.5+R()*6.1+row*2.93+delta*3.2
     let lean=side*(.053+delta*.093)
     let lod=row===0?0:row===1?1:2
     grow(row>0&&R()<.28?1:0,root,h,R,lod,2,1.01+delta*.012,lean)
    }
   }
   for(let i=0;i<322;i++){
    let s=mix(start,end,R()),j=-R()*4+R()*7
    let p=V(X(s)+side*(shore(s,side)+j),top+rise(j,s)-.12,-s)
    let size=.12+R()**3*1.16
    if(i<70)boulder(K,R,p,V(size,size*(.47+R()*.64),size*1.14),[.97,.91,.819,0],5)
    if(j>.8)for(let k=0;k<3;k++){
     let d=.47+size*.87
     card(F,p.clone().add(V(.52*(R()-.5),d*.39,.54*(R()-.5))),R()*TAU,R()*1.45-.7,d,d,[.43,.97,.214,.41],8+(4*R()|0))
    }
   }
   B.draw(bark);F.draw(leaves);G.draw(earth);K.draw(stones)
  }
 }
}
