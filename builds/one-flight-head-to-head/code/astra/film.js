import * as T from 'three'
import {arg,w,h,ns,world,camera,r,mesh,maps,U,common,light,uni} from './core.js'
import {shader} from './night-sky.js'
import {V,mix,S,sin,cos,min,max,PI,TAU} from './path.js'
import {pose} from './camera.js'
import {aircraft} from './aircraft.js'
import {build,animate} from './world.js'
const RT=(x,y,d=false,mip=false,color=T.HalfFloatType)=>new T.WebGLRenderTarget(x,y,{type:color,depthBuffer:d,generateMipmaps:mip,minFilter:mip?T.LinearMipmapLinearFilter:T.LinearFilter,depthTexture:d?new T.DepthTexture(x,y,T.UnsignedIntType):null})
import {navigation} from './details.js'
const cube=new T.WebGLCubeRenderTarget(w>1200?256:96,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
const probe=new T.CubeCamera(.35,3000,cube)
probe.layers.enable(1)
const s=w>1200?3072:1536
const main=RT(w,h,true),sum=RT(w,h,false,true),shadow=RT(s,s,true,false,T.UnsignedByteType),reflection=RT(Math.floor(w*.796),Math.floor(h*.796),true)
const riverReflection=RT(Math.floor(w*.796),Math.floor(h*.796),true)
uni('riverM',new T.Matrix4());uni('riverRefl',null)
const sunCam=new T.OrthographicCamera(-55,55,55,-55,.25,480)
const reflCam=camera.clone(),ortho=new T.OrthographicCamera(-1,1,1,-1,0,1)
camera.layers.enable(1);camera.layers.enable(2);reflCam.layers.enable(1)
U.shadowSize.value=s;U.frameMap.value=main.texture;U.imageMap.value=sum.texture;U.depthMap.value=main.depthTexture
function full(code,add=false){
 let m=new T.ShaderMaterial({uniforms:U,depthTest:false,depthWrite:false,transparent:add,blending:add?T.AdditiveBlending:T.NoBlending,
 vertexShader:'varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,0.,1.);}',
 fragmentShader:common+'varying vec2 q;uniform sampler2D frameMap,depthMap,imageMap;'+code})
 const plane=new T.Mesh(new T.PlaneGeometry(2,2),m)
 plane.frustumCulled=false;return plane
}
const blend=full(`
void main(){
 vec3 c=texture(frameMap,q).rgb;
 float z=texture(depthMap,q).r;
 vec4 endP=invM*vec4(q*2.-1.,z*2.-1.,1.);
 vec3 ray=endP.xyz/endP.w-eye;float d=length(ray);ray/=max(.001,d);
 float travel=min(d,90.);
 if(d<145.){
  float j=hash(gl_FragCoord.xy+frame*10.17);
  float occlusion=0.;
  float radius=min(2.4,.15+d*.017);
  vec3 norm=normalize(cross(dFdx(endP.xyz/endP.w),dFdy(endP.xyz/endP.w)));
  if(dot(norm,ray)>0.)norm=-norm;
  for(int k=0;k<6;k++){
   float th=6.283*j+float(k)*2.399963;
   vec2 u=q+vec2(cos(th),sin(th))*vec2(.5625,1.)*radius*(.07+.146*float(k))/d;
   float z2=texture(depthMap,u).r;
   vec4 other=invM*vec4(u*2.-1.,z2*2.-1.,1.);
   vec3 v=other.xyz/other.w-endP.xyz/endP.w;
   float f=length(v);
   occlusion+=max(0.,dot(norm,v)/max(.001,f)-.109)*(1.-smoothstep(.0,radius*1.9,f));
  }
  c*=max(.452,1.-occlusion*.181*(1.-smoothstep(3.,4.,clock)*(1.-smoothstep(6.,6.92,clock))));
 }

 if(stage<.5&&winter<.99){
  float j=hash(gl_FragCoord.xy+frame*21.);
  vec3 start=(shadowM*vec4(eye,1.)).xyz*.5+.5,stepP=(shadowM*vec4(ray*travel,0.)).xyz*.5/12.;
  vec3 p=start+stepP*j;
  float shaft=0.;
  for(int i=0;i<12;i++){
   float edge=1.-smoothstep(.404,.5,max(abs(p.x-.5),abs(p.y-.5)));
   shaft+=edge*step(p.z,texture(shadeMap,p.xy).r);
   p+=stepP;
  }
  c+=key*phase(ray)*shaft*travel*(1.-winter)*haze*.000528;
 }
 if(clock<2.66){
  float alignment=length(ray-sun);
  float glare=exp(-alignment*12.7)*.074+.392*exp(-alignment*68.);
  float spoke=powp(.56+.44*cos(8.*atan(ray.y-sun.y,ray.x-sun.x)),15.);
  float beam=spoke*exp(-alignment*39.)*.483*smoothstep(2200.,2810.,d);
  c+=key*(glare+beam)*smoothstep(42.,130.,d)*(1.-smoothstep(.85,2.66,clock));
 }
 if(night>.0){
  vec3 from=heliPos+vec3(0.,-.77,-1.68);
  vec3 axis=normalize(vec3(.0,-1.,-.49));
  vec3 delta=eye-from;
  float cosA=dot(axis,ray);
  float nearT=(dot(axis,delta)*cosA-dot(ray,delta))/max(.02,1.-cosA*cosA);
  float spread=max(2.4,.235*from.y+1.);
  float density=.0;
  if(nearT>0.&&nearT<d+spread){
   for(int j=0;j<14;j++){
    float q=nearT+spread*(float(j)-6.5)*.24;
    vec3 at=delta+ray*q;
    float along=dot(at,axis),rad=.24+.204*max(.0,along);
    float r=length(at-axis*along)/rad;
    density+=exp(-2.01*r*r)*smoothstep(.0,.28,along)*(1.-smoothstep(d-.2,d+.2,q))*smoothstep(-.02,.37,from.y+at.y)/(.64+along*along*.044);
   }
  }
  c+=density*spread*.24*vec3(.157,.13,.099)*night;
 }
 gl_FragColor=vec4(safe(c)*factor,1.);
}`,true)
const finish=full(`
vec3 glow(vec2 p,float m){
 vec2 a=vec2(.57,-.57)*exp2(m)/size;
 return .25*(textureLod(imageMap,p+a.xx,m).rgb+textureLod(imageMap,p+a.yy,m).rgb+
 textureLod(imageMap,p+a,m).rgb+textureLod(imageMap,p-a,m).rgb);
}
vec3 curve(vec3 x){
 x=max(x,0.);
 vec3 t=x*(2.14*x+.081)/(x*(2.12*x+.8)+.189);
 float lum=dot(t,vec3(.2126,.7152,.0722));
 t=mix(t,vec3(lum),.056+.38*smoothstep(.64,1.,lum));
 return pow(max(vec3(.0),t),vec3(.457));
}
void main(){
 vec2 l=q-.5;
 float v=dot(l,l);
 vec2 p=q+l*(v-.2)*.018;
 vec3 c=textureLod(imageMap,p,0.).rgb;
 vec2 aberr=l*.0014*v;
 c.r=textureLod(imageMap,p+aberr,0.).r;
 c.b=textureLod(imageMap,p-aberr,0.).b;
 vec3 b=.17*glow(p,1.)+.19*glow(p,2.)+.19*glow(p,3.)+.17*glow(p,4.)+.16*glow(p,5.)+.12*glow(p,6.);
 c=c*.946+b*(.119+.283*night);
 c=curve(safe(c)*exposure*(1.-.86*v));
 c=clamp((c-.29)*vec3(1.082,1.083,1.079)+.263,0.,1.);
 float sea=summer-fall;
 c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,1.01+.074*sea+.056*(1.-summer)-.103*night);
 c=clamp((c-.47)*(1.+.085*sea+.028*(1.-night))+.47,0.,1.);
 c=c*vec3(1.,.996,.985)+vec3(.031,.035,.041)*(1.-c);
 c+=.015*(hash(gl_FragCoord.xy+frame*7.)+hash(gl_FragCoord.yx+frame*.037)-1.);
 gl_FragColor=vec4(c,1.);
}`)
function mirror(y,target,projection,map){
 const p=camera.position,d=camera.getWorldDirection(V()),u=V(0,1,0).applyQuaternion(camera.quaternion)
 reflCam.position.set(p.x,2*y-p.y,p.z)
 reflCam.up.set(u.x,-u.y,u.z);d.y=-d.y
 reflCam.lookAt(d.add(reflCam.position))
 reflCam.fov=camera.fov*1.17;reflCam.updateProjectionMatrix();reflCam.updateMatrixWorld()
 projection.value.multiplyMatrices(reflCam.projectionMatrix,reflCam.matrixWorldInverse)
 U.mirrorY.value=y
 U.stage.value=1;map.value=null
 r.setRenderTarget(target);r.clear();r.render(world,reflCam)
 map.value=target.texture
}
function cast(p,t,a,b){
 const ctr=p.clone().add(V(0,-2,-18)),off=U.sun.value.clone().add(V(a,b,0))
 sunCam.position.copy(ctr).addScaledVector(off,219)
 sunCam.lookAt(ctr);sunCam.updateMatrixWorld()
 U.shadowM.value.multiplyMatrices(sunCam.projectionMatrix,sunCam.matrixWorldInverse)
 U.stage.value=2;U.shadeMap.value=null
 r.setRenderTarget(shadow);r.clear();r.render(world,sunCam)
 U.shadeMap.value=shadow.depthTexture
}
const shutter=Number(arg.get('shutter')||.49)
const frac=x=>x-Math.floor(x)
async function init(){
 await maps()
 const heli=aircraft();navigation(heli);await build()
 function bathymetry(x,z,width,length,level,resX,resY){
  const target=RT(resX,resY,true,false,T.UnsignedByteType)
  const c=new T.OrthographicCamera(-width/2,width/2,length/2,-length/2,.1,9)
  c.position.set(x,level+5,z);c.up.set(0,0,-1);c.lookAt(x,level,z)
  U.stage.value=2
  r.setRenderTarget(target);r.clear();r.render(world,c)
  return target.depthTexture
 }
 U.shoreMap.value=bathymetry(28,-530,422,720,0,2048,3072)
 U.streamMap.value=bathymetry(-62,-76,204,258,106,1024,1280)
 U.stage.value=0
 let sky=mesh(new T.SphereGeometry(2900,40,24),shader(`
 vec3 dir=-v;
 float a=max(0.,dot(dir,sun));
 col=sky(dir,.08);
 col+=key*((1.-smoothstep(.0043,.0057,length(dir-sun)))*30.+.028*phase(dir)+1.2*powp(a,360.));
 col=mix(mist,col,smoothstep(-.044,.056,dir.y));
 vec2 u=vec2(atan(dir.x,-dir.z),asin(dir.y))*423.;
 float k=hash(floor(u));
 col+=night*step(.9976,k)*powp(k,75.)*(1.-smoothstep(.01,.47,length(fract(u)-.5)))*2.;
 `,{attr:false,opts:{side:T.BackSide,depthWrite:false}}))
 sky.layers.set(1);sky.renderOrder=60
 U.factor.value=1/ns;U.alphaStep.value=shutter/(60*ns)
 // Keep individual command buffers small so long frames never stall the GPU.
 const gl=r.getContext()
 async function drain(){
  const fence=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0)
  gl.flush()
  try{
   for(let j=0;j<1800;j++){
    const status=gl.clientWaitSync(fence,0,0)
    if(status===gl.ALREADY_SIGNALED||status===gl.CONDITION_SATISFIED)return
    if(status===gl.WAIT_FAILED||gl.isContextLost())throw Error('GPU context lost at fence')
    await new Promise(done=>setTimeout(done,2))
   }
   throw Error('GPU did not finish in time')
  }finally{gl.deleteSync(fence)}
 }
 window.shoot=async function(frame){
  r.info.reset()
  r.setRenderTarget(sum);r.clear()
  let maxTris=0,st,shadows=min(ns,ns>=36?16:4)
  for(let j=0;j<ns;j++){
   let x=ns==1?0:frac(.5+j*.754877666)-.5,y=ns==1?0:frac(.5+j*.5698403)-.5
   let f=frame+((j+.5)/ns-.5)*shutter,t=f/60
   st=pose(t,camera,heli)
   light(t,st.p);animate(t,st)
   U.eye.value.copy(camera.position)
   U.frame.value=f
   const focus=st.d
   let dx=ns>12?.0146*Math.sin(j*2.39996)*Math.sqrt((j+.5)/ns):0
   let dy=ns>12?.0146*Math.cos(j*2.39996)*Math.sqrt((j+.5)/ns):0
   camera.translateX(dx);camera.translateY(dy);camera.updateMatrixWorld()
   camera.projectionMatrix.elements[8]+=2*x/w-dx*camera.projectionMatrix.elements[0]/focus
   camera.projectionMatrix.elements[9]-=dy*camera.projectionMatrix.elements[5]/focus
   camera.projectionMatrix.elements[9]+=2*y/h
   U.invM.value.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse).invert()
   sky.position.copy(camera.position)
   if(j%Math.ceil(ns/shadows)==0){
    let a=j/Math.ceil(ns/shadows)
    cast(st.p,t,.00465*Math.cos(a*2.399963)*Math.sqrt(a/shadows),.00465*Math.sin(a*2.399963)*Math.sqrt(a/shadows))
   }
   if(j==0){
    U.stage.value=0
    heli.visible=false
    probe.position.copy(st.p)
    r.autoClear=true
    probe.update(r,world)
    r.autoClear=false
    U.localSky.value=cube.texture
    heli.visible=true
   }
   if(j%Math.ceil(ns/(ns>=36?12:4))==0){
    if(t<4.58)mirror(106,riverReflection,U.riverM,U.riverRefl)
    if(t>3.32)mirror(0,reflection,U.reflectM,U.reflection)
   }
   U.stage.value=0
   r.setRenderTarget(main);r.clear()
   let pre=r.info.render.triangles
   r.render(world,camera)
   maxTris=max(maxTris,r.info.render.triangles-pre)
   r.setRenderTarget(sum);r.render(blend,ortho)
   if(ns>=36 && j%8==7)await drain()
  }
  r.setRenderTarget(null);r.render(finish,ortho)
  if(r.getContext().isContextLost())throw Error('GPU context lost')
  return {png:r.domElement.toDataURL(),main:maxTris,tris:r.info.render.triangles,draws:r.info.render.calls,pose:+st.d.toFixed(2)}
 }
}
init().catch(e=>{console.error(e.stack||e);window.err=true})
