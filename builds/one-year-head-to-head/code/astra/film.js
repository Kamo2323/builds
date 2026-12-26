import {weather} from './weather.js';import {fireworks} from './fireworks.js'
import {village} from './lake.js'
import {coast} from './coast.js'
import {forest} from './forest.js'
import {T,scene,V,U,val,ready,sm,pi,center,mix,sin,cos,clamp} from './base.js'
import {global} from './light.js'
import {pose,season} from './lens.js'
import {coupe} from './coupe.js'
import {makeRoad,rails} from './road.js'
import {sky} from './sky.js'
const args=new URLSearchParams(location.search)
const FPS=+args.get('fps')||24,W=+args.get('w'),H=+args.get('h'),samples=+args.get('samples'),shutter=+args.get('shutter')
const R=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'})
R.setSize(W,H);R.info.autoReset=false
const gl=R.getContext()
console.log(gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL))
const camera=new T.PerspectiveCamera(36,W/H,.09,2200)
const high=W>=1600
const S=high?3584:2048
U.shadSize.value=S
function target(w,h,depth=false,mips=false){
 const opts={type:T.HalfFloatType,depthBuffer:depth,generateMipmaps:mips,minFilter:mips?T.LinearMipmapLinearFilter:T.LinearFilter}
 const t=new T.WebGLRenderTarget(w,h,opts)
 if(depth)t.depthTexture=new T.DepthTexture(w,h,T.UnsignedIntType)
 return t
}
const lightCam=new T.OrthographicCamera(-28,28,28,-28,.1,142)
const shadow=new T.WebGLRenderTarget(S,S)
shadow.depthTexture=new T.DepthTexture(S,S,T.UnsignedIntType);U.shade.value=shadow.depthTexture
const depthMat=new T.MeshBasicMaterial({side:T.DoubleSide,colorWrite:false})
const cube=new T.WebGLCubeRenderTarget(high?320:192,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,type:T.HalfFloatType})
const probe=new T.CubeCamera(.15,1600,cube);U.probe.value=cube.texture
const mirror=camera.clone(),reflection=target(Math.floor(W*.62),Math.floor(H*.62),true,true)
const main=target(W,H,true),final=target(W,H,false,true)
val('colorMap',main.texture);val('depthMap',main.depthTexture);val('imageMap',final.texture)
val('eye',V());val('size',new T.Vector2(W,H));val('samples',samples)
val('shutter',shutter)
const flatCam=new T.OrthographicCamera(-1,1,1,-1,0,1)
function pass(body,accum){
 let mat=new T.ShaderMaterial({uniforms:U,depthWrite:false,depthTest:false,
 blending:accum?T.AdditiveBlending:T.NoBlending,transparent:!!accum,
 vertexShader:'varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}',
 fragmentShader:global+`
 varying vec2 st;
 uniform float samples,shutter;
 uniform mat4 invVP,nextVP;
 uniform vec2 size;
 uniform vec3 eye;
 uniform sampler2D colorMap,depthMap,imageMap;
 `+body})
 let o=new T.Mesh(new T.PlaneGeometry(2,2),mat);o.frustumCulled=false;return o
}
const resolve=pass(`
vec3 pointAt(vec2 uv,float z){
 vec4 p=invVP*vec4(uv*2.-1.,z*2.-1.,1.);
 return p.xyz/p.w;
}
float contact(vec3 p,float d,float seed){
 vec3 n=normalize(cross(dFdx(p),dFdy(p)));
 vec2 a=vec2(cos(seed*6.283),sin(seed*6.283));
 float oc=0.;
 for(int i=0;i<10;i++){
   float r=(float(i)+1.)*.1;
   a=mat2(-.737,.675,-.675,-.737)*a;
   vec2 uv=st+a*((2.+r*r*min(84.,350./d))*size.y/1080.)/size;
   vec3 delta=pointAt(uv,texture2D(depthMap,uv).r)-p;
   float l=max(.0001,length(delta));
   oc+=max(0.,dot(n,delta)/l-.14)*(1.-S(.039,.61,l));
 }
 return 1.-min(.46,oc*.135);
}
void main(){
 float z=texture2D(depthMap,st).r;
 vec4 p=invVP*vec4(st*2.-1.,z*2.-1.,1.);
 vec3 P=p.xyz/p.w;
 vec3 color=texture2D(colorMap,st).rgb;
 vec3 D=P-eye;float d=length(D);vec3 dir=D/d;
 float seed=hash(gl_FragCoord.xy+fract(time)*374.);
 vec3 a=carspace(P);
 float occ=contact(P,d,seed);
 vec4 pp=nextVP*vec4(P,1.);
 vec2 vel=(pp.xy/pp.w*.5+.5-st)*shutter/samples;
 bool car=abs(a.x)<1.02&&abs(a.z)<2.23&&a.y>.049&&a.y<1.38;
 float stepSize=min(d,45.)/26.;
 float rays=0.;
 if(night<.99){
  for(int j=0;j<26;j++){
   vec3 w=eye+dir*(float(j)+seed)*stepSize;
   vec3 q=(shadowMat*vec4(w,1.)).xyz*.5+.5;
   float border=1.-S(.37,.49,max(abs(q.x-.5),abs(q.y-.5)));
   rays+=step(q.z,texture2D(shade,q.xy).r)*border;
  }
 }
 float g=pow(sat(dot(dir,sun)),8.);
 vec3 scatter=solar*rays*stepSize*(.00021+.0057*g)*dust*S(5.,19.,d);
 if(!car&&z<.99999){
  vec3 avg=vec3(0.);
  for(int j=0;j<8;j++){
    float theta=seed*6.283+float(j)*2.399;
    float coc=1.89*sat(abs(6.7-d)/d)*size.x/1920.;
    vec2 uv=st+vel*((float(j)+seed)/8.-.5)+vec2(sin(theta),cos(theta))*coc*sqrt((float(j)+seed)*.125)/size;
    float f=texture2D(depthMap,uv).r;
    avg+=mix(texture2D(colorMap,uv).rgb,color,S(.001,.012,z-f));
  }
  color=avg/8.;
 }
 if(d<43.)color*=mix(occ,1.,S(17.,43.,d));
 float spray=exp(-sq((time-7.966)*6.52));
 float wet=fb(st*vec2(4.,2.)+vec2(time*.23,-time));
 color=mix(color,vec3(.32,.33,.352),.158*spray*wet);
 if(car)color*=.983;
 vec3 sum=min((color+scatter)/samples,vec3(1000.));
 // one broken pixel would become a black square in the glow
 if(any(equal(floatBitsToUint(sum)&uvec3(0x7f800000u),uvec3(0x7f800000u))))sum=vec3(0.);
 gl_FragColor=vec4(sum,1.);
}`,true)
const grade=pass(`
vec3 blur(vec2 p,float m){
 vec2 x=vec2(exp2(m)*.58,0.);
 return .25*(textureLod(imageMap,p+x.xy/size,m).rgb+textureLod(imageMap,p-x.xy/size,m).rgb+textureLod(imageMap,p+x.yx/size,m).rgb+textureLod(imageMap,p-x.yx/size,m).rgb);
}
vec3 curve(vec3 x){
 return (x*(2.35*x+.05))/(x*(2.12*x+.62)+.203);
}
void main(){
 vec2 uv=st,off=st-.5;
 float h=dot(off,off);
 float drip=S(7.775,7.953,time)*(1.-S(8.06,9.79,time));
 vec2 dropOffset=vec2(0.);
 float wetLens=0.;
 if(drip>.001){
  for(int j=0;j<3;j++){
   vec2 p=uv*vec2(16.,9.)*(1.3+float(j)*.71)+vec2(.01,time*(.78+float(j)*.27));
   vec2 g=floor(p);
   float b=hash(g+14.7*float(j));
   vec2 local=fract(p)-mix(vec2(.26),vec2(.7),vec2(hash(g+2.),hash(g+51.)));
   float r=length(local)/(.035+.13*b*b);
   float w=(1.-S(.32,1.28,r))*S(.67,.91,b)*drip;
   dropOffset+=local*vec2(.122,.19)*w;
   wetLens+=w;
  }
 }
 uv+=dropOffset;
 vec3 rgb=textureLod(imageMap,uv,clamp(wetLens*3.6,0.,4.)).rgb;
 rgb+=wetLens*(.025+abs(dropOffset.y)*3.1);
 float fringe=.00118*h;
 rgb.r+=.29*(texture2D(imageMap,uv+off*fringe).r-rgb.r);
 rgb.b+=.29*(texture2D(imageMap,uv-off*fringe).b-rgb.b);
 float l=max(log2(size.x/1920.),-1.44);
 vec3 glow=blur(uv,2.5+l)*.29+blur(uv,4.+l)*.3+blur(uv,5.9+l)*.25+blur(uv,7.4+l)*.16;
 rgb=mix(rgb,glow,.054)+glow*(.062+.17*cold);
 vec3 halo=blur(uv,3.25+l);
 rgb+=vec3(.123,.038,.008)*max(0.,halo.r-.51);
 rgb+=vec3(.0019,.0026,.0042);
 rgb*=1.-.047*summer;
 rgb+=vec3(.026,.013,.002)*pow(sat(1.-length((st-vec2(.73,.97))*.94)),4.)*(1.-cold)*dust;
 rgb+=vec3(.0025,.001,.0005)*glow;
 rgb*=1.08-.55*h;
 rgb=curve(rgb);
 rgb=mix(vec3(luma(rgb)),rgb,1.035);
 rgb=pow(max(vec3(.00001),rgb),vec3(.473,.468,.465))*.98+vec3(.005,.009,.017);
 float g=hash(gl_FragCoord.xy+fract(time)*1683.4)+hash(gl_FragCoord.yx+time*919.)-1.;
 gl_FragColor=vec4(rgb+g*(.011+.008*cold),1.);
}`,false)
await ready
const car=coupe()
sky();makeRoad();rails();const trees=forest();coast()
const firstVillage=scene.children.length
village(trees);fireworks()
const town=scene.children.slice(firstVillage)
weather();trees.margins()
const extras=[]
const objects=[]
scene.traverse(o=>{if(o.isMesh||o.isPoints||o.isLineSegments)objects.push(o)})
const vp=(u,cam)=>U[u].value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse)
function lightPass(){
 const focus=center(U.time.value*20+10)
 lightCam.position.copy(focus).addScaledVector(U.sun.value,70)
 lightCam.lookAt(focus);lightCam.updateMatrixWorld();vp('shadowMat',lightCam)
 for(let o of objects){
  if(!o.castShadow){o.visible=false;continue}
  o.userData.main=o.material;o.material=o.customDepthMaterial||depthMat
 }
 R.setRenderTarget(shadow);R.render(scene,lightCam)
 for(let o of objects){
  if(!o.castShadow)o.visible=true
  else o.material=o.userData.main
 }
}
function envPass(t){
 U.mirrorPass.value=1;U.reflectTex.value=null
 car.root.visible=false
 probe.position.copy(U.autoPos.value).add(V(0,1.02,.47))
 probe.update(R,scene)
 car.root.visible=true
 U.mirrorPass.value=2
 mirror.copy(camera)
 let y=U.autoPos.value.y
 mirror.position.y=2*y-camera.position.y
 let at=camera.getWorldDirection(V());at.y=-at.y
 let up=V(0,1,0).applyQuaternion(camera.quaternion);up.y=-up.y
 mirror.up.copy(up);mirror.lookAt(mirror.position.clone().add(at))
 mirror.updateMatrixWorld();vp('mirrorMat',mirror)
 for(let o of objects)if(o.userData.flat||o.userData.terrain)o.visible=false
 R.setRenderTarget(reflection);R.render(scene,mirror)
 for(let o of objects)if(o.userData.flat||o.userData.terrain)o.visible=true;for(let o of town)o.visible=t>9.6
 U.mirrorPass.value=0;U.reflectTex.value=reflection.texture
}
const later=camera.clone()
export function shoot(i){
 const t=i/FPS
 R.info.reset()
 let box=pose(t,camera,car)
 season(t)
 for(let f of extras)f(t)
 lightPass();for(let o of town)o.visible=t>9.6;envPass(t)
 let count=0
 for(let j=0;j<samples;j++){
  const ts=t+shutter*((j+.5)/samples-.5)/FPS
  if(samples>1){pose(ts,camera,car);season(ts);for(let f of extras)f(ts)}
  pose(ts+1/FPS,later);vp('nextVP',later)
  if(samples>1){
   camera.projectionMatrix.elements[8]+=(2*((j*(samples%3===0?5:3))%samples+.5)/samples-1)/W
   camera.projectionMatrix.elements[9]+=(2*(j+.5)/samples-1)/H
  }
  vp('invVP',camera);U.invVP.value.invert();U.eye.value.copy(camera.position)
  const before=R.info.render.triangles
  R.setRenderTarget(main);R.render(scene,camera)
  count=Math.max(count,R.info.render.triangles-before)
  R.autoClear=j===0;R.setRenderTarget(final);R.render(resolve,flatCam);R.autoClear=true
 }
 R.setRenderTarget(null);R.render(grade,flatCam)
 return {png:R.domElement.toDataURL(),main:count,tris:R.info.render.triangles,draws:R.info.render.calls,pose:box}
}
