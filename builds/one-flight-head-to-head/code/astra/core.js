import * as T from 'three'
import {V,mix,cl,S,sin,cos,PI,TAU,rnd,max,min,exp,abs,track} from './path.js'
export const arg=new URLSearchParams(location.search),w=+arg.get('w')||960,h=w*9/16,ns=+arg.get('samples')||1
export const world=new T.Scene(),camera=new T.PerspectiveCamera(36,16/9,.32,4400),r=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'})
r.setSize(w,h)
r.info.autoReset=false
r.autoClear=false
document.body.appendChild(r.domElement)
const gl=r.getContext(),dbg=gl.getExtension('WEBGL_debug_renderer_info')
console.log('device',dbg&&gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL))

const loader=new T.TextureLoader()
export const tex={},U={},uni=(k,v)=>(U[k]={value:v})
const add=(k,v)=>uni(k,v)
for(let k of ['clock','stage','night','winter','summer','fall','flash','waterY','cut','alphaStep','exposure','haze','sunAzi','stars','beacon','frame','shadowSize','factor','mirrorY'])add(k,0)
for(let k of ['sun','key','skyLight','bounce','mist','heliPos','burst','lightning','skyTint','eye','aim','right','up'])add(k,V())
for(let k of ['shadowM','reflectM','invM'])add(k,new T.Matrix4())
for(let k of ['shadeMap','reflection','frameMap','depthMap','imageMap'])add(k,null)
add("localSky",null);add("shoreMap",null);add("streamMap",null)
add('size',new T.Vector2(w,h))
add('skyMix',new T.Vector4())
export async function maps(){
 let names={noiseMap:'noise.png',sprig:'../assets2/sprays.png'}
 for(let i=0;i<5;i++)names['sky'+i]='sky'+i+'.jpg'
 for(let [k,n] of Object.entries({bark:'sakura_bark',grass:'leafy_grass',rock:'rock_face_03',cliff:'marble_cliff_04',moss:'mossy_rock',snow:'snow_02',litter:'forest_leaves_04'})){
  names[k+'Map']=n+'_diff.jpg'
  names[k+'N']=n+'_nor_gl.jpg'
 }
 await Promise.all(Object.entries(names).map(async([k,n])=>{
  let t=await loader.loadAsync('./assets/'+n);t.wrapS=T.RepeatWrapping;t.wrapT=k.startsWith('sky')||k=='sprig'?T.ClampToEdgeWrapping:T.RepeatWrapping
  t.anisotropy=k.endsWith('Map')?4:2;tex[k]=t;add(k,t)
 }))
}
export const common=`
uniform float clock,stage,night,winter,summer,fall,flash,waterY,cut,alphaStep,exposure,haze,sunAzi,stars,beacon,frame,shadowSize,factor,mirrorY;
uniform vec3 sun,key,skyLight,bounce,mist,heliPos,burst,lightning,skyTint,eye,aim,right,up;
uniform vec2 size;
uniform vec4 skyMix;
uniform mat4 shadowM,reflectM,invM;
uniform sampler2D shadeMap,noiseMap,sky0,sky1,sky2,sky3,sky4;
float sat(float v){return clamp(v,0.,1.);}
float sq(float x){return x*x;}
float hash(vec2 p){vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float powp(float x,float e){return pow(max(x,0.),e);}
vec3 fnoise(vec2 u){return texture(noiseMap,u).rgb;}
float noise(vec2 u){return fnoise(u).r;}
vec3 safe(vec3 col){return (any(isnan(col))||any(isinf(col)))?vec3(.1):clamp(col,vec3(0.),vec3(80.));}
float PCF(vec3 pt){
 vec3 q=(shadowM*vec4(pt,1.)).xyz*.5+.5;
 float edge=max(abs(q.x-.5),abs(q.y-.5));
 if(edge>.499||q.z<0.||q.z>1.)return 1.;
 float z=q.z-.000082,b=0.;
 vec2 f=fract(q.xy*shadowSize-.5);
 vec2 p=q.xy-f/shadowSize;
 vec2 d=vec2(1./shadowSize,0.);
 b=mix(mix(step(z,texture(shadeMap,p).r),step(z,texture(shadeMap,p+d.xy).r),f.x),
       mix(step(z,texture(shadeMap,p+d.yx).r),step(z,texture(shadeMap,p+d.xx).r),f.x),f.y);
 return mix(b,1.,smoothstep(.415,.5,edge));
}
vec3 sky(vec3 d,float lod){
 vec2 uv=vec2(atan(d.x,-d.z)*.15915494+.598-sunAzi,.032+asin(clamp(d.y,-.045,.99999))*.616);
 vec3 a=mix(textureLod(sky0,uv,lod).rgb,textureLod(sky1,uv,lod).rgb,skyMix.x);
 a=mix(a,textureLod(sky2,uv,lod).rgb,skyMix.y);
 a=mix(a,textureLod(sky3,uv,lod).rgb,skyMix.z);
 a=mix(a,textureLod(sky4,uv,lod).rgb,skyMix.w);
 return pow(a,vec3(2.63158))*12.*skyTint;
}
float phase(vec3 dir){return 1./(.032+max(0.,1.-dot(dir,sun)));}
vec3 aerial(vec3 c,vec3 p){
 vec3 ray=p-cameraPosition;
 float d=max(.001,length(ray));ray/=d;
 float e=max(0.,d-11.)*smoothstep(12.,64.,d);
 float z=max(0.,p.y-waterY);
 float a=1.-exp(-haze*(e*(.44+.56*exp(-z*.012))+.8*min(e,95.)*exp(-z*.097)));
 vec3 fog=mist+key*phase(ray)*.0042;
 return mix(c,fog,a);
}
vec3 skyBounce(vec3 n){return mix(bounce,skyLight,sat(.5+.5*n.y));}
vec3 lightAt(vec3 p,vec3 n,float sh){
 vec3 c=key*sh*max(0.,dot(n,sun))+skyBounce(n);
 vec3 v=burst-p;
 c+=lightning*(.25+.75*sat(dot(n,normalize(v))))/(1.+dot(v,v)*.000043);
 return c;
}
`
export const varying=`varying vec3 P,N,L;varying vec2 uvv; varying vec4 C;`
export function shader(body,{vert='',extra='',vf='',vertex='',opts={},attr=true,uniforms={},prefix=''}={}){
 const vs=vertex||`
 ${attr?'attribute vec4 tint;':''}
 void main(){
 L=position;uvv=uv;C=${attr?'tint':'vec4(1.)'};
 mat4 m=modelMatrix;
 #ifdef USE_INSTANCING
 m=m*instanceMatrix;
 #endif
 P=(m*vec4(position,1.)).xyz;N=mat3(m)*normal;
 ${vert}
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`
 return new T.ShaderMaterial({side:T.DoubleSide,uniforms:{...U,...uniforms},
 vertexShader:common+varying+vf+vs,fragmentShader:common+varying+vf+extra+`
 void main(){
 if(stage==1.&&P.y<mirrorY-.05)discard;
 vec3 n=normalize(N),v=normalize(cameraPosition-P);
 vec3 col=vec3(0.); float opacity=1.;
 ${prefix}
 if(stage>1.5){gl_FragColor=vec4(1.);return;}
 ${body}
 gl_FragColor=vec4(safe(col),sat(opacity));
 }`,...opts})
}
export const mesh=(g,m,group=world)=>{let o=new T.Mesh(g,m);group.add(o);return o}
export function geometry(p,ind,uv=[],colors=[],norm=[]){
 let g=new T.BufferGeometry()
 for(let [k,a,n] of [['position',p,3],['uv',uv,2],['normal',norm,3],['tint',colors,4]])if(a.length)g.setAttribute(k,new T.Float32BufferAttribute(a,n))
 if(ind.length)g.setIndex(ind);if(!norm.length)g.computeVertexNormals()
 g.computeBoundingSphere()
 return g
}
export class Batch{
 p=[];i=[];u=[];c=[];n=[]
 vertex(p,u,v,c,n){let idx=this.p.length/3;this.p.push(...p);this.u.push(u,v);this.c.push(...c);if(n)this.n.push(...n);return idx}
 quad(a,b,c,d){this.i.push(a,b,d,b,c,d)}
 geo(){return geometry(this.p,this.i,this.u,this.c,this.n)}
 draw(m,g=world){if(this.p.length)return mesh(this.geo(),m,g)}
 grid(a,b,fn,rev=false){
  let j=this.p.length/3
  for(let y=0;y<=b;y++)for(let x=0;x<=a;x++,j++){
   fn(x/a,y/b,x,y)
   if(x&&y)rev?this.quad(j-a-2,j-1,j,j-a-1):this.quad(j-a-2,j-a-1,j,j-1)
  }
 }
}
export function light(t,p){
 const s=S(3.765,4.093,t),a=S(7.32,8.28,t),b=S(11.04,12.25,t),d=S(15.07,16.24,t)
 const v=(x0,x1,x2,x3,x4)=>mix(mix(mix(mix(x0,x1,s),x2,a),x3,b),x4,d)
 const colour=(name,...colors)=>U[name].value.set(...[0,1,2].map(j=>v(...colors.map(k=>k[j]))))
 U.summer.value=s;U.fall.value=a;U.winter.value=b;U.night.value=d
 U.skyMix.value.set(s,a,b,d)
 let az=v(.064+.225*S(.18,1.51,t),1.406,.13,-.39,-.42),el=v(.176,.581,.196,.126,.52)
 U.sunAzi.value=v(.064+.225*S(.18,1.51,t),1.406,.13,-.39,-.42)/TAU
 U.sun.value.set(sin(az)*cos(el),sin(el),-cos(az)*cos(el))
 colour('key',[6.1,3.58,2.04],[3.25,3.072,2.86],[4.22,2.36,1.08],[1.16,.735,.534],[.045,.072,.16])
 colour('skyLight',[.452,.507,.645],[.444,.628,.91],[.419,.458,.559],[.219,.352,.665],[.055,.094,.21])
 colour('bounce',[.208,.133,.125],[.105,.195,.205],[.22,.085,.044],[.139,.182,.34],[.035,.056,.117])
 colour('mist',[.357,.337,.332],[.38,.568,.842],[.439,.368,.321],[.244,.312,.494],[.014,.028,.091])
 colour('skyTint',[.377,.345,.359],[.476,.692,.967],[1.35,.678,.29],[.253,.359,.64],[.026,.061,.14])
 U.haze.value=v(.00133,.00054,.00224,.00155,.00094)
 U.exposure.value=v(.816,.65,.981,.752,.582)
 U.waterY.value=mix(106,0,S(3.72,4.01,t))
 let canopy=S(2.36,3.26,t)*(1.-S(3.72,4.063,t))
 U.key.value.multiplyScalar(1-.66*canopy)
 U.skyLight.value.multiplyScalar(1-.37*canopy)
 U.exposure.value*=1.-.253*canopy
 U.haze.value+=.00128*canopy
 U.clock.value=t;U.heliPos.value.copy(p)
 U.beacon.value=powFlash(t,1.14)
}
export const powFlash=(t,f)=>Math.pow(.5+.5*cos(TAU*t*f),23)
