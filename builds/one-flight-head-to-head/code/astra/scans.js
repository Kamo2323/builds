import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {mesh,shader,world} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp,arch} from './path.js'
import {rock} from './stone.js'
import {sideBank} from './valley.js'
async function load(id){
 const loader=new GLTFLoader()
 let gl=await loader.loadAsync('./assets/'+id+'/'+id+'.gltf')
 const proto=gl.scene.children[0].material
 let a=proto.map,b=proto.normalMap
 a.anisotropy=4
 const mat=shader(`
 vec3 al=texture(scanColor,uvv).rgb;
 vec3 nt=texture(scanNormal,uvv).rgb-.5;
 if(dot(n,v)<0.)n=-n;
 n=normalize(n+nt*.68);
 float sh=PCF(P+n*.078);
 vec3 c=al*vec3(1.,.959,.913)*(.439+.58*smoothstep(-.1,1.66,P.y));
 float area=noise(vec2(P.x,P.y+P.z)*.074);
 if(P.z< -278.&&P.z> -469.)c=mix(c,vec3(dot(c,vec3(.39,.39,.39)))*vec3(1.37,1.24,1.06),.66);
 float snow=smoothstep(578.,692.,-P.z);
 c=mix(c,vec3(.668,.714,.82),snow*smoothstep(.22,.62,n.y+area*.271));
 col=aerial(c*(.66+.48*area)*lightAt(P,n,sh),P);
 `,{attr:false,extra:'uniform sampler2D scanColor,scanNormal;',uniforms:{scanColor:{value:a},scanNormal:{value:b}}})
 return gl.scene.children.map(m=>({geo:m.geometry,mat}))
}
function put(scan,p,scale,rot){
 const o=mesh(scan.geo,scan.mat)
 o.position.copy(p);o.scale.set(...scale);o.rotation.set(...rot,'YXZ')
 return o
}
export async function scans(){
 const rocks=await load('rock_moss_set_01'),R=rnd(477)
 for(let side of [-1,1]){
  for(let i=0;i<31;i++){
   let x=side*(28+R()*66),s=394+R()*35
   let r=1+R()**2*5
   put(rocks[R()*6|0],V(x,.06,-s),[r,r*.964,r*1.21],[R()*.32,R()*TAU,R()*.52])
  }
  for(let i=0;i<50;i++){
   let s=R()<.47?R()*203:R()*356+486
   let x=X(s)+side*((s<300?width(s):sideBank(s,side))-R()*3.81)
   let r=.58+R()**2*1.648
   put(rocks[R()*6|0],V(x,s<300?top-.22:-.232,-s),[r,r*.96,r*1.12],[R()*.25,R()*TAU,R()*.25])
  }
 }
}
