import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X} from './path.js'
export function weather(){
 const mat=shader(`
 float snow=smoothstep(605.,701.,-P.z);
 vec2 u=(uvv-.5)*2.;
 vec2 coord=vec2((floor(C.z*3.999)+.013+uvv.x*.974)*.25,((P.z>-280.?3.:4.)+.013+uvv.y*.974)*.2);
 vec4 leafSample=texture(sprig,coord);
 float mask=mix(leafSample.a,1.-smoothstep(.48,.97,length(u)),snow);
 if(mask<.29)discard;
 float sh=PCF(P+sun*.048);
 vec3 colour=leafSample.rgb/max(.27,leafSample.a);
 vec3 hue=P.z>-280.?colour*vec3(1.,.701+.244*C.y,.737+.237*C.y):colour*vec3(1.,.334+.511*C.y,.32);
 col=mix(hue,vec3(.98),snow)*(skyLight*(.86+.44*C.z)+key*sh*(.44+abs(sin(C.x+clock*4.))*.61));
 col=aerial(col,P);
 opacity=mask*smoothstep(2.23,6.17,length(P-cameraPosition))*(1.-smoothstep(72.,135.,length(P-cameraPosition)));
 `,{extra:'uniform sampler2D sprig;',vert:`
 float s=-P.z;
 float snow=smoothstep(605.,701.,s);
 float a=C.x+clock*(.66+C.y*1.92);
 vec3 delta=P-heliPos;
 float behind=delta.z;
 float gust=smoothstep(-5.,8.,behind)*(1.-smoothstep(26.,49.,behind))*exp(-abs(delta.x)*.072);
 P.x+=sin(a)*.94+cos(P.z*1.6+clock*1.65)*1.25;
 P.y+=.77*cos(a*.83)+.39*sin(a*2.7);
 P.z+=.83*sin(a*1.54)+.74*cos(a);
 P.x+=gust*(sign(delta.x)*3.2+sin(a*5.)*1.86);
 P.y+=gust*(sin(a*3.+behind*.25)*2.12-.7);
 P.z+=gust*(C.z*4.);
 vec3 line=normalize(heliPos-cameraPosition);
 vec3 toP=P-cameraPosition;
 float onAxis=length(cross(line,toP))/max(.01,length(toP));
 float nearAircraft=smoothstep(.021,.097,onAxis);
 float h=C.w*mix(.36,1.,nearAircraft);
 vec2 u=(uvv-.5)*h;
 float th=a*1.78;
 u.x*=mix(.67+.32*sin(a*2.44),1.,snow);
 vec2 q=mat2(cos(th),sin(th),-sin(th),cos(th))*u;
 P+=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0])*q.x+vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1])*q.y;
 `,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
 let R=rnd(144)
 for(let start=-52;start<930;start+=40){
  if(start>=226&&start<390)continue
  let B=new Batch()
  for(let i=0;i<(start>590?1452:1804);i++){
   const s=start+40*R(),y=s<256?top:0
   if(s>211&&s<431)continue
   const x=(R()-.5)*42,sy=y+1.5+R()*(s>601?29:14)
   const size=mix(s<276?.072:.181,.063,S(630,714,s))*(.58+R()*.962)
   const p=[X(s)+x,sy,-s],c=[TAU*R(),R(),R(),size]
   let j=B.p.length/3
   for(let q=0;q<4;q++)B.vertex(p,+(q==1||q==2),+(q>1),c,[0,1,0])
   B.quad(j,j+1,j+2,j+3)
  }
  let o=B.draw(mat)
  o.layers.set(2);o.renderOrder=10
 }
}
