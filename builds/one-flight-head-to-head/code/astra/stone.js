import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp} from './path.js'
export let rock,far
export function geology(){
 rock=shader(`
 if(dot(v,n)<0.)n=-n;
 vec3 m=pow(abs(n),vec3(3.2));
 m/=dot(m,vec3(1.));
 vec3 geom=n;
 vec3 p=P;
 vec3 sc=vec3(.083,.121,.092);
 vec3 nt=fnoise(P.xz*.016+P.y*.003)-.5;
 p+=nt*2.22;
 p.y+=.143*P.x+.062*P.z+nt.x*2.63;
 p.x+=N.y*.11+1.22*sin(p.z*.086);
 vec3 u=p*sc;
 vec3 f=texture(rockMap,u.zy).rgb*m.x+texture(rockMap,u.xz).rgb*m.y+texture(rockMap,u.xy).rgb*m.z;
 vec3 a=texture(cliffMap,u.zy*.47).rgb*m.x+texture(cliffMap,u.xz*.47).rgb*m.y+texture(cliffMap,u.xy*.47).rgb*m.z;
 vec2 nn=texture(rockN,u.zy).rg*m.x+texture(rockN,u.xz).rg*m.y+texture(rockN,u.xy).rg*m.z-.5;
 vec2 uv=vec2(p.x+p.z,p.y)*vec2(.31,.43);
 vec3 det=texture(cliffN,uv).rgb-.5;
 n=normalize(n+vec3(nn.x*m.z,nn.y*(1.-m.y),nn.x*m.x)*1.32+.46*det);
 vec3 base=mix(a,f,.43+nt.y*.61);
 float strata=.864+.061*sin(p.y*1.71+noise(p.xy*.013)*4.)+.46*nt.z;
 float cleft=smoothstep(.17,.695,texture(cliffMap,uv*.85).r+texture(rockMap,uv*.27).b*.41);
 strata*=mix(.53,1.33,cleft);
 float wet=smoothstep(.15,3.8,P.y+.32*nt.y);
 vec3 al=pow(base,vec3(2.49))*C.rgb*strata*(.38+.62*wet);
 float h=geom.y*.82+.45*nt.x+.39*nn.x;
 float g=smoothstep(.48,.82,h);
 vec3 moss=texture(grassMap,p.xz*.089).rgb*vec3(.74,1.,.51);
 float snow=smoothstep(.17,.48,h+nt.x*.4)*C.a;
 al=mix(al,moss*moss*.418,(1.-C.a)*g);
 al=mix(al,vec3(.68,.75,.808)*(.97+.23*det.x),snow);
 float sh=PCF(P+geom*.092);
 vec3 secondary=vec3(.186,.23,.26)*sat(n.z*.84+.42*nt.x)*(.32+.68*summer)*(1.-winter);
 col=al*(lightAt(P,n,sh)+secondary)*(.55+.45*sh)*(.68+.32*sat(dot(n,geom)));
 col+=key*sh*powp(dot(reflect(-v,n),sun),62.)*(.029+.28*(1.-wet));
 col=aerial(col,P);`,{extra:'uniform sampler2D rockMap,rockN,cliffMap,cliffN,grassMap;'})
 far=shader(`
 if(n.y<0.)n=-n;
 vec2 uv=vec2(P.x*.45+P.z*.65,P.y+P.x*.14)*.021;
 vec3 det=texture(rockMap,uv).rgb;
 vec3 nt=fnoise(P.xz*.0025);
 n=normalize(n+(det-.41)*.37);
 float level=P.y*.0011+smoothstep(-295.,-995.,P.z)*.11;
 float snow=smoothstep(.51,.667,level+nt.r*.34+n.y*.36)*(.14+.86*smoothstep(388.,793.,-P.z));
 vec3 base=mix(vec3(.051,.064,.071),vec3(.104,.152,.073),smoothstep(.41,.84,n.y-nt.g*.4));
 base=mix(base,vec3(.73,.773,.82),snow);
 base*=.56+det.r*.96+nt.y*.24;
 vec3 rad=lightAt(P,n,1.);
 float slope=smoothstep(.29,.64,n.y*.47+nt.x*.37+det.r*.43);
 rad*=.76+.31*slope+.29*nt.x;
 rad+=vec3(.396,.19,.097)*winter*(1.-night)*smoothstep(271.,412.,P.y+nt.x*51.)*sat(-n.x+.19);
 col=base*rad*(.58+.42*C.x);
 float d=distance(P,eye);
 vec3 air=mist*(.83+.28*nt.b)+key*.006*phase(-v);
 float fog=1.-exp(-d*mix(.00038,.00116,1.-winter)*exp(-max(0.,P.y)*.0012));
 col=mix(col,air,fog);
 col=mix(col,mist,.43*exp(-abs(P.y)*.023));
 `,{extra:'uniform sampler2D rockMap;'})
}
const hsh=(a,b)=>{let k=Math.imul(a,1597334677)^Math.imul(b,3812015801);k=Math.imul(k^(k>>>15),2246822519);return ((k^(k>>>13))>>>0)/4294967296}
export function N(x,y){
 let a=Math.floor(x),b=Math.floor(y),u=x-a,v=y-b
 u=u*u*(3-2*u);v=v*v*(3-2*v)
 return mix(mix(hsh(a,b),hsh(a+1,b),u),mix(hsh(a,b+1),hsh(a+1,b+1),u),v)*2-1
}
export function crag(x,y){
 return N(x,y)+.48*N(2.121*x,2.38*y)+.24*N(x*4.21,y*5.14)+.13*N(x*8.15,y*8.38)+.079*N(x*16.35,y*17.82)
}
export async function ranges(){
 let raw=new Uint16Array(await (await fetch('./assets/ridge.bin')).arrayBuffer())
 const get=(x,y)=>raw[((y+768)%768)*768+((x+768)%768)]
 for(let j=0;j<6;j++)for(let i=0;i<6;i++){
  const B=new Batch()
  B.grid(99,99,(u,v)=>{
   const a=Math.round((i+u)*99),b=Math.round((j+v)*99)
   const x=(a-297)*7.5,s=(b-208)*7.5+138
   const gap=max(abs(x)-190,s-1360,-s-138)
   const fade=S(0,513,gap)
   const h=get(a+94,b+85)
   const adj=(get(a+79,b+85)+get(a+94,b+70)+get(a+101,b+93)+get(a+115,b+77))*.25
   let y=max(0,(h-691)*.33+(h-adj)*.162+N(x*.034,s*.043)*9)*fade-29
   const low=1-.63*S(864,423,s)
   y*=low*(.467+.176*S(1450,2170,s))*(1.-S(83,296,x)*(1-S(881,1450,s)))*(1.-S(90,368,x)*S(660,1140,s)*(1-S(1293,1920,s)))
   B.vertex([x,y-S(137.,418.,x)*68*(1.-S(1190,1510,s)),-s],u,v,[cl(.56+(h-adj)*.003),0,0,0])
  })
  let o=B.draw(far);o.layers.set(1)
 }
}
export function knoll(B,x,y,s,w,h,d,seed,c,steps=22){
 B.grid(steps*2,steps,(u,v)=>{
  let a=u*TAU,b=v*PI
  let k=cos(a)*sin(b),j=sin(a)*sin(b),t=cos(b)
  let rough=crag(k*1.5+seed+j*.375,t*1.8+j*1.35)
  let f=1.+rough*.2+.05*N(j*11,t*6)
  const p=V(x+w*k*f,y+h*(t+.14*rough),-s+d*j*f)
  B.vertex(p,u,v,c)
 })
}
