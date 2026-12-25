// Lamp shadows, moon shadow, bounced light and the reflection cube.
import * as THREE from 'three'
import {U,GLASSU,BAY,NB,LAMP,DOME,TANF} from './uber.js'
import {FSQ_V} from './glsl.js'
const depthMat=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,side:THREE.DoubleSide,vertexShader:`out vec3 w;void main(){vec4 p=vec4(position,1.);
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
p=modelMatrix*p;w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`,fragmentShader:`precision highp float;in vec3 w;out vec4 o;void main(){o=vec4(distance(w,cameraPosition),0.,0.,1.);}`})
export function lampShadows(R,scene,list){
  const S=640,rt=new THREE.WebGLRenderTarget(S*6,S*4,{type:THREE.FloatType,format:THREE.RedFormat,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});const c=new THREE.PerspectiveCamera(Math.atan(TANF)*360/Math.PI,1,.028,9);c.up.set(0,0,-1);c.layers.set(0)
  R.setRenderTarget(rt);R.autoClear=false;R.setClearColor(0xffffff,1);rt.scissorTest=true;rt.viewport.set(0,0,S*6,S*4);rt.scissor.set(0,0,S*6,S*4);R.setRenderTarget(rt);R.setClearColor(new THREE.Color(99,99,99),1);R.clear()
  const shot=(tile,x,y,z)=>{rt.viewport.set(tile%6*S,Math.floor(tile/6)*S,S,S);rt.scissor.copy(rt.viewport);R.setRenderTarget(rt);c.position.set(x,y,z);c.lookAt(x,y-1,z);c.updateMatrixWorld();R.render(scene,c)}
  scene.overrideMaterial=depthMat;if(list)list.forEach((q,i)=>shot(i,...q));else for(let b=0;b<NB;b++){const x=(b+.5-NB/2)*BAY;shot(b*2,x,LAMP[0],-LAMP[1]);shot(b*2+1,x,LAMP[0],LAMP[1]);shot(16+b,x,DOME-.03,0)}
  scene.overrideMaterial=null;U.tLamp.value=rt.texture;R.setRenderTarget(null);return rt.texture
}
export class Moon{
  constructor(R,size=2048){this.R=R;this.rt=new THREE.WebGLRenderTarget(size,size,{type:THREE.HalfFloatType,format:THREE.RedFormat,depthTexture:new THREE.DepthTexture(size,size,THREE.FloatType),minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});this.size=size;this.c=new THREE.OrthographicCamera(-1,1,1,-1,.1,100);this.mat=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,side:THREE.DoubleSide,vertexShader:depthMat.vertexShader,fragmentShader:`precision highp float;in vec3 w;out vec4 o;void main(){o=vec4(0);}`})}
  render(scene,center,half,depth,layers=[0,3],bias=.0012){const c=this.c,d=U.uMoon.value;c.left=c.bottom=-half;c.right=c.top=half;c.near=.1;c.far=depth*2;c.position.copy(center).addScaledVector(d,depth);c.lookAt(center);c.updateProjectionMatrix();c.updateMatrixWorld();c.matrixWorldInverse.copy(c.matrixWorld).invert();c.layers.set(layers[0]);layers.slice(1).forEach(l=>c.layers.enable(l))
    const R=this.R;R.autoClear=false;R.setRenderTarget(this.rt);R.clear(true,true);scene.overrideMaterial=this.mat;R.render(scene,c);scene.overrideMaterial=null;U.uMoonM.value.multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);U.tMoon.value=this.rt.depthTexture;U.uMoonP.value.set(1/this.size,0,bias,half*2/this.size*1500)}
}
// Irradiance volume. Each probe renders the lit car in six directions and stores first order harmonics.
export function bakeGI(R,scene,bounces=2,grid=[5,5,8],lo=[0,0,-1.62],sz=[BAY,2.68,3.24]){
  const [nx,ny,nz]=grid,N=nx*ny*nz,S=16,cols=24,rt=new THREE.WebGLRenderTarget(cols*S*6,Math.ceil(N/cols)*S,{type:THREE.FloatType,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter})
  const min=new THREE.Vector3(...lo),size=new THREE.Vector3(...sz);U.uGmin.value.copy(min);U.uGsz.value.copy(size)
  const dirs=[[1,0,0,0,1,0],[-1,0,0,0,1,0],[0,1,0,0,0,-1],[0,-1,0,0,0,1],[0,0,1,0,1,0],[0,0,-1,0,1,0]],c=new THREE.PerspectiveCamera(90,1,.03,400);c.layers.set(0);c.layers.enable(1);c.layers.enable(3)
  const basis=dirs.map(d=>{const f=new THREE.Vector3(d[0],d[1],d[2]),u=new THREE.Vector3(d[3],d[4],d[5]),r=f.clone().cross(u);return[f,u,r]})
  const hid=[];scene.traverse(o=>{if(o.isMesh&&o.material.userData.small&&o.visible){o.visible=false;hid.push(o)}});const W=[];let tot=0;for(let j=0;j<S;j++)for(let i=0;i<S;i++){const x=(i+.5)/S*2-1,y=(j+.5)/S*2-1,l=1+x*x+y*y,w=1/(l*Math.sqrt(l));W.push([x/Math.sqrt(l),y/Math.sqrt(l),1/Math.sqrt(l),w]);tot+=w*6}
  for(let b=0;b<bounces;b++){
    U.uMode.value=1;R.autoClear=false;rt.scissorTest=false;rt.viewport.set(0,0,rt.width,rt.height);R.setRenderTarget(rt);R.setClearColor(new THREE.Color(.02,.035,.075),1);R.clear();rt.scissorTest=true
    for(let p=0;p<N;p++){const ix=p%nx,iy=Math.floor(p/nx)%ny,iz=Math.floor(p/nx/ny);c.position.set(min.x+(ix+.5)/nx*size.x,min.y+(iy+.5)/ny*size.y,min.z+(iz+.5)/nz*size.z);
      for(let f=0;f<6;f++){const[fw,up]=basis[f];c.up.copy(up);c.lookAt(c.position.x+fw.x,c.position.y+fw.y,c.position.z+fw.z);c.updateMatrixWorld();rt.viewport.set((p%cols)*S*6+f*S,Math.floor(p/cols)*S,S,S);rt.scissor.copy(rt.viewport);R.setRenderTarget(rt);R.render(scene,c)}}
    const buf=new Float32Array(rt.width*rt.height*4);R.readRenderTargetPixels(rt,0,0,rt.width,rt.height,buf)
    const T=[0,1,2].map(()=>new Float32Array(N*4))
    for(let p=0;p<N;p++){const X=(p%cols)*S*6,Y=Math.floor(p/cols)*S;const a=[0,0,0,0,0,0,0,0,0,0,0,0];
      for(let f=0;f<6;f++){const[fw,up,ri]=basis[f];for(let j=0;j<S;j++)for(let i=0;i<S;i++){const q=((Y+j)*rt.width+X+f*S+i)*4,w=W[j*S+i],dx=ri.x*w[0]+up.x*w[1]+fw.x*w[2],dy=ri.y*w[0]+up.y*w[1]+fw.y*w[2],dz=ri.z*w[0]+up.z*w[1]+fw.z*w[2];for(let k=0;k<3;k++){const v=Math.min(buf[q+k],18)*w[3]/tot;a[k*4]+=v;a[k*4+1]+=v*dx*2;a[k*4+2]+=v*dy*2;a[k*4+3]+=v*dz*2}}}
      for(let k=0;k<3;k++)for(let m=0;m<4;m++)T[k][p*4+m]=a[k*4+m]}
    ;[U.tG0,U.tG1,U.tG2].forEach((u,k)=>{const h=new Uint16Array(N*4);for(let i=0;i<h.length;i++)h[i]=THREE.DataUtils.toHalfFloat(T[k][i]);const t=new THREE.Data3DTexture(h,nx,ny,nz);t.format=THREE.RGBAFormat;t.type=THREE.HalfFloatType;t.minFilter=t.magFilter=THREE.LinearFilter;t.wrapS=THREE.RepeatWrapping;t.wrapT=t.wrapR=THREE.ClampToEdgeWrapping;t.needsUpdate=true;u.value=t});U.uGI.value=1
  }
  hid.forEach(o=>o.visible=true);U.uMode.value=0;rt.dispose();R.setRenderTarget(null);return{g:[U.tG0.value,U.tG1.value,U.tG2.value],min,size}
}
export class EnvCube{
  constructor(R,size=384){this.R=R;this.rt=new THREE.WebGLCubeRenderTarget(size,{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});this.cc=new THREE.CubeCamera(.05,3000,this.rt);this.cc.layers.set(0);for(const c of this.cc.children){c.layers.set(0);c.layers.enable(1);c.layers.enable(6)}GLASSU.tEnv.value=this.rt.texture}
  render(scene,pos){const old=GLASSU.tEnv.value;GLASSU.tEnv.value=null;U.uMode.value=2;this.R.autoClear=true;this.R.setClearColor(new THREE.Color(.012,.022,.05),1);this.cc.position.copy(pos);this.cc.updateMatrixWorld(true);this.cc.update(this.R,scene);this.R.autoClear=false;U.uMode.value=0;GLASSU.tEnv.value=old;GLASSU.uCam.value.copy(pos)}
}
