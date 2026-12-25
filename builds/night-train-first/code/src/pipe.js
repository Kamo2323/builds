// Frame renderer. Each output frame is the mean of N sub-frames with a moving lens, shutter, pixel and light sample.
import * as THREE from 'three'
import {NOISE,FSQ_V} from './glsl.js'
import {pass} from './tex.js'
import {U,GLASSU,COMMON} from './uber.js'
const HF=THREE.HalfFloatType,FL=THREE.FloatType
const rt=(w,h,o={})=>new THREE.WebGLRenderTarget(w,h,{type:HF,depthBuffer:false,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,...o})
const fs=(code,uniforms,o={})=>new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,depthWrite:false,vertexShader:FSQ_V,fragmentShader:`precision highp float;precision highp sampler3D;in vec2 uv0;out vec4 o;\n${code}`,uniforms,...o})
const halton=(i,b)=>{let f=1,r=0;while(i>0){f/=b;r+=f*(i%b);i=Math.floor(i/b)}return r}
export class Pipe{
  constructor(renderer,w,h){
    this.r=renderer;this.w=w;this.h=h
    const dt=new THREE.DepthTexture(w,h,FL);dt.minFilter=dt.magFilter=THREE.NearestFilter
    this.gb=new THREE.WebGLRenderTarget(w,h,{count:4,type:HF,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter,depthTexture:dt})
    this.lit=rt(w,h,{depthBuffer:true});this.copy=rt(w,h);this.vol=rt(w,h,{depthBuffer:true})
    this.acc=rt(w,h,{type:FL,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter})
    this.mips=[];let a=w,b=h;for(let i=0;i<7&&b>8;i++){a=Math.ceil(a/2);b=Math.ceil(b/2);this.mips.push([rt(a,b),rt(a,b)])}
    const G={t0:{value:this.gb.textures[0]},t1:{value:this.gb.textures[1]},t2:{value:this.gb.textures[2]},t3:{value:this.gb.textures[3]},tD:{value:dt}}
    this.cu={iVP:{value:new THREE.Matrix4()},VP:{value:new THREE.Matrix4()},V:{value:new THREE.Matrix4()},P11:{value:1},cam:{value:new THREE.Vector3()},envCam:GLASSU.uCam,uRes:{value:new THREE.Vector2(w,h)},tEnv:GLASSU.tEnv,tSky:{value:null},uAO:{value:new THREE.Vector4(.45,1.8,1,1)}}
    GLASSU.uRes.value.set(w,h);GLASSU.tBack.value=this.copy.texture;GLASSU.tDepth.value=dt
    this.mComp=fs(`uniform sampler2D t0,t1,t2,t3,tD,tSky;uniform samplerCube tEnv;uniform mat4 iVP,VP,V;uniform float P11;uniform vec3 cam,envCam;uniform vec2 uRes;uniform vec4 uAO;${NOISE}${COMMON}
vec3 wpos(vec2 uv,float d){vec4 p=iVP*vec4(vec3(uv,d)*2.-1.,1.);return p.xyz/p.w;}
vec3 at(vec2 uv){return wpos(uv,textureLod(tD,uv,0.).r);}
SKYFN
vec3 box(vec3 P,vec3 R){vec3 lo=uBoxLo,hi=uBoxHi;vec3 t=max((hi-P)/R,(lo-P)/R);float k=min(t.x,min(t.y,t.z));return P+R*max(k,0.)-envCam;}
float gtao(vec3 P,vec3 N,vec3 Vd,vec2 uv,float rad){
 float dist=length(P-cam);float sr=clamp(rad*P11*.5/dist,.004,.22);float ao=0.;vec2 r=rnd(1.);
 for(float s=0.;s<2.;s++){float ph=(s+r.x)*PI*.5;vec2 d=vec2(cos(ph),sin(ph));vec2 ds=d*sr*vec2(uRes.y/uRes.x,1.);
  vec3 T=wpos(uv+d*.002*vec2(uRes.y/uRes.x,1.),.9)-wpos(uv,.9);T=normalize(T-Vd*dot(T,Vd));vec3 Bn=cross(T,Vd);vec3 pn=N-Bn*dot(N,Bn);float pl=length(pn)+1e-5;float n=sign(dot(pn,T))*acos(clamp(dot(pn,Vd)/pl,-1.,1.));
  float h1=-1.,h2=-1.;for(float i=0.;i<5.;i++){float t=(i+r.y)/5.;t=t*t+.006;for(int k=0;k<2;k++){vec2 u2=uv+(k==0?ds:-ds)*t;if(any(lessThan(u2,vec2(0)))||any(greaterThan(u2,vec2(1))))continue;vec3 D=at(u2)-P;float l=length(D);float c=dot(D,Vd)/l;c=mix(-1.,c,sat(1.6-1.6*l/rad));if(k==0)h1=max(h1,c);else h2=max(h2,c);}}
  float a1=n+min(acos(h1)-n,PI*.5),a2=n+max(-acos(h2)-n,-PI*.5);
  ao+=pl*.25*((-cos(2.*a1-n)+cos(n)+2.*a1*sin(n))+(-cos(2.*a2-n)+cos(n)+2.*a2*sin(n)));}
 return sat(ao*.5);}
void main(){float d=textureLod(tD,uv0,0.).r;vec3 P=wpos(uv0,d);vec3 Vd=normalize(cam-P);
 if(d>=1.){o=vec4(sky(-Vd),1.);return;}
 vec4 a=textureLod(t0,uv0,0.),b=textureLod(t1,uv0,0.),c=textureLod(t2,uv0,0.),e=textureLod(t3,uv0,0.);vec3 N=normalize(e.xyz);bool inn=e.w>.5;
 float ao=gtao(P+N*.004,N,Vd,uv0,inn?uAO.x:uAO.y);float alb=b.a;vec3 aoc=max(vec3(ao),((ao*(2.0404*alb-.3324)-(4.7951*alb-.6417))*ao+(2.7552*alb+.6903))*ao);
 vec3 col=a.rgb+b.rgb*aoc;float ro=c.a;
 if(dot(c.rgb,vec3(1.))>.004){
  vec2 r=rnd(9.);float al=ro*ro;float ct=sqrt((1.-r.x)/(1.+(al*al-1.)*r.x)),st=sqrt(1.-ct*ct),ph=r.y*TAU;vec3 up=abs(N.y)<.99?vec3(0,1,0):vec3(1,0,0);vec3 tx=normalize(cross(up,N)),ty=cross(N,tx);vec3 H=normalize(tx*st*cos(ph)+ty*st*sin(ph)+N*ct);vec3 R=reflect(-Vd,H);if(dot(R,N)<0.)R=reflect(R,N);
  vec3 env=inn?min(textureLod(tEnv,box(P,R),1.+ro*5.).rgb,vec3(mix(22.,6.,sat(ro*2.6)))):skyR(R,ro);
  float so=sat(pow(sat(dot(N,Vd))+ao,exp2(-16.*al-1.))-1.+ao);if(inn)so=mix(1.,so,.75);env*=so;
  if(ro<.5){float L=inn?2.6:60.;float hit=0.;vec3 hc=vec3(0);vec4 q0=VP*vec4(P+N*.006,1.),q1=VP*vec4(P+N*.006+R*L,1.);if(q1.w<.05){float k=(q0.w-.05)/(q0.w-q1.w);q1=mix(q0,q1,k*.98);}
   vec3 s0=q0.xyz/q0.w,s1=q1.xyz/q1.w;float w0=1./q0.w,w1=1./q1.w;float n=28.;float pz=0.;float jt=rnd(13.).x;
   for(float i=0.;i<n;i++){float t=(i+jt+.25)/n;t=t*t*.6+t*.4;vec3 s=mix(s0,s1,t);vec2 u2=s.xy*.5+.5;if(any(lessThan(u2,vec2(0)))||any(greaterThan(u2,vec2(1))))break;float rw=1./mix(w0,w1,t);vec3 S=at(u2);float sw=(VP*vec4(S,1.)).w;float df=rw-sw;float th=max(.05,(rw-pz)*1.2+.02);if(i>0.&&df>0.004&&df<th){vec3 sn=textureLod(t3,u2,0.).xyz;if(dot(sn,R)<.1){vec2 ed=smoothstep(vec2(0),vec2(.07),u2)*smoothstep(vec2(0),vec2(.07),1.-u2);hit=ed.x*ed.y;hc=textureLod(t0,u2,0.).rgb+textureLod(t1,u2,0.).rgb;break;}}pz=rw;}
   env=mix(env,min(hc,vec3(mix(22.,5.,sat(ro*2.6)))),hit*smoothstep(.5,.35,ro));}
  col+=env*c.rgb;}
 o=vec4(min(col,vec3(400.)),1.);}`,{...U,...G,...this.cu})
    this.mBlit=fs(`uniform sampler2D t;void main(){o=texture(t,uv0);}`,{t:{value:null}})
    this.mAdd=fs(`uniform sampler2D t;uniform float k;void main(){vec3 c=texture(t,uv0).rgb;if(!(c.r+c.g+c.b<1e6))c=vec3(0);o=vec4(c*k,k);}`,{t:{value:null},k:{value:1}},{transparent:true,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,blendEquation:THREE.AddEquation})
    this.mDown=fs(`uniform sampler2D t;uniform vec2 px;uniform float first;void main(){vec3 s=vec3(0);float w=0.;for(int j=-1;j<=2;j++)for(int i=-1;i<=2;i++){vec2 d=vec2(i,j)-.5;vec3 c=texture(t,uv0+d*px).rgb;float k=exp(-dot(d,d)*.55);if(first>.5)k/=1.+max(c.r,max(c.g,c.b))*.02;s+=c*k;w+=k;}o=vec4(s/w,1.);}`,{t:{value:null},px:{value:new THREE.Vector2()},first:{value:0}})
    this.mUp=fs(`uniform sampler2D t,b;uniform vec2 px;uniform float k;void main(){vec3 s=vec3(0);float w=0.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){float g=(i==0?2.:1.)*(j==0?2.:1.);s+=texture(t,uv0+vec2(i,j)*px).rgb*g;w+=g;}o=vec4(mix(texture(b,uv0).rgb,s/w,k),1.);}`,{t:{value:null},b:{value:null},px:{value:new THREE.Vector2()},k:{value:.6}})
    // Fills the gaps between lens samples. Radius follows the blur circle divided by the sample count.
    this.coc=rt(w,h,{type:FL,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});this.mCoc=fs(`uniform sampler2D t,tD;uniform mat4 iVP;uniform vec3 cam;uniform vec4 k;uniform vec2 uRes;${NOISE}
float cr(vec2 uv){float d=textureLod(tD,uv,0.).r;vec4 p=iVP*vec4(vec3(uv,min(d,.999999))*2.-1.,1.);float z=length(p.xyz/p.w-cam);return min(abs(z-k.x)/(z*k.x)*k.y,k.w);}
void main(){float c0=cr(uv0);float m=c0;for(float i=0.;i<6.;i++){float a=i*1.047;m=max(m,cr(uv0+vec2(cos(a),sin(a))*c0*.8/uRes));}float r=max(c0,0.)*k.z;if(r<.45){o=texture(t,uv0);return;}vec3 s=vec3(0);float w=0.;float a0=h21(gl_FragCoord.xy)*TAU;for(float i=0.;i<20.;i++){float q=sqrt((i+.5)/20.)*r,a=a0+i*2.39996;vec2 u=uv0+vec2(cos(a),sin(a))*q/uRes;float c=cr(u);float g=c*k.z>q*.6?1.:.04;s+=min(textureLod(t,u,0.).rgb,vec3(60.))*g;w+=g;}o=vec4(s/w,1.);}`,{t:{value:null},tD:{value:dt},iVP:this.cu.iVP,cam:this.cu.cam,k:{value:new THREE.Vector4()},uRes:this.cu.uRes})
    this.fin={t:{value:null},b:{value:null},ex:{value:1},bl:{value:.07},seed:{value:0},vig:{value:.32},grain:{value:.012},fade:{value:new THREE.Vector4(0,0,0,0)},fadeT:{value:0},wb:{value:new THREE.Vector3(1,1,1)},uRes:this.cu.uRes}
    // Filmic curve with hue-preserving shoulder, then a light split grade.
    this.mFin=fs(`uniform sampler2D t,b;uniform float ex,bl,seed,vig,grain;uniform vec4 fade;uniform float fadeT;uniform vec3 wb;uniform vec2 uRes;${NOISE}
vec3 curve(vec3 x){const float a=2.51,b1=.03,c=2.43,d=.59,e=.14;return sat((x*(a*x+b1))/(x*(c*x+d)+e));}
vec3 tone(vec3 c){const mat3 I=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777),O=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);c=I*c;vec3 a=c*(c+.0245786)-.000090537,q=c*(.983729*c+.4329510)+.238081;return sat(O*(a/q));}
void main(){vec2 q=uv0-.5;float ca=dot(q,q)*.0016;vec3 c=vec3(texture(t,uv0+q*ca).r,texture(t,uv0).g,texture(t,uv0-q*ca).b);c=mix(c,texture(b,uv0).rgb,bl);c*=ex*wb;float v=dot(q*vec2(1.,.86),q*vec2(1.,.86));c*=mix(1.,smoothstep(.62,.08,v),vig);c*=1.-fade.a;
 c=tone(c*1.35);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.06);c=mix(c,c*vec3(.93,1.,1.09)+vec3(0.,.002,.006),smoothstep(.35,0.,l)*.6);
 c=mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));float g=h21(gl_FragCoord.xy+seed*91.7)+h21(gl_FragCoord.yx*1.37+seed*37.1)-1.;c+=g*grain*(1.-.6*l);o=vec4(c,1.);}`,this.fin)
    this.hooks={};this.cam=new THREE.PerspectiveCamera()
  }
  setSky(code){this.mComp.fragmentShader=this.mComp.fragmentShader.replace('SKYFN',code);this.mComp.needsUpdate=true}
  // frame(sub,n) places the world and returns {cam, focus, ap}
  render(scene,frame,n,fi=0){
    const r=this.r,cu=this.cu;r.autoClear=false;r.setRenderTarget(this.acc);r.setClearColor(0,0);r.clear()
    for(let i=0;i<n;i++){
      const u=(i+.5)/n;U.uSub.value=i+fi*n*0
      const f=this.last=frame(u,i);const src=f.cam,c=this.cam;src.updateMatrixWorld(true)
      c.fov=src.fov;c.near=src.near;c.far=src.far;c.aspect=this.w/this.h;c.matrixAutoUpdate=false;c.matrixWorldAutoUpdate=false;c.clearViewOffset();c.updateProjectionMatrix()
      // lens sample and pixel sample
      const a=halton(i+1,2)*Math.PI*2,q=Math.sqrt(halton(i+1,3))*(f.ap||0),lx=Math.cos(a)*q,ly=Math.sin(a)*q
      const g=k=>{const z=halton(i+1,k)*2-1;return Math.sign(z)*(1-Math.sqrt(1-Math.abs(z)))*1.1}
      const jx=g(5),jy=g(7),P=c.projectionMatrix.elements
      c.matrixWorld.copy(src.matrixWorld).multiply(new THREE.Matrix4().makeTranslation(lx,ly,0));c.matrixWorldInverse.copy(c.matrixWorld).invert()
      P[8]+=jx*2/this.w;P[9]+=jy*2/this.h;if(f.ap){P[8]-=lx/f.focus*P[0];P[9]-=ly/f.focus*P[5]}
      c.projectionMatrixInverse.copy(c.projectionMatrix).invert();c.position.setFromMatrixPosition(c.matrixWorld)
      cu.VP.value.multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);cu.iVP.value.copy(cu.VP.value).invert();cu.V.value.copy(c.matrixWorldInverse);cu.P11.value=P[5];cu.cam.value.copy(c.position)
      this.hooks.shadow?.(f,u,i)
      r.setRenderTarget(this.gb);r.setClearColor(0,0);r.clear(true,true);c.layers.set(0);c.layers.enable(1);c.layers.enable(3);r.render(scene,c)
      pass(r,this.mComp,this.lit);c.layers.set(5);r.setRenderTarget(this.lit);r.render(scene,c)
      this.copyTo(this.lit,this.copy);r.setRenderTarget(this.lit);r.clear(false,true);c.layers.set(2);r.render(scene,c)
      if(f.crystal!==false){this.copyTo(this.lit,this.copy);r.setRenderTarget(this.lit);c.layers.set(4);r.render(scene,c)}
      let out=this.lit;if(this.hooks.volume){this.hooks.volume(this.lit,this.vol,f);out=this.vol;if(f.late){this.copyTo(this.vol,this.copy);r.setRenderTarget(this.vol);r.clear(false,true);c.layers.set(7);r.render(scene,c)}}
      this.mAdd.uniforms.t.value=out.texture;this.mAdd.uniforms.k.value=1/n;pass(r,this.mAdd,this.acc)
    }
    let full=this.acc;if(this.last?.ap){this.mCoc.uniforms.t.value=this.acc.texture;this.mCoc.uniforms.k.value.set(this.last.focus,this.last.ap*cu.P11.value*.5*this.h,1.75/Math.sqrt(n),this.h*.06);pass(r,this.mCoc,this.coc);full=this.coc}
    let src=full;this.mips.forEach(([d],i)=>{this.mDown.uniforms.t.value=src.texture;this.mDown.uniforms.px.value.set(1/src.width,1/src.height);this.mDown.uniforms.first.value=i?0:1;pass(r,this.mDown,d);src=d})
    let up=this.mips.at(-1)[0];for(let i=this.mips.length-2;i>=0;i--){const[d,e]=this.mips[i];this.mUp.uniforms.t.value=up.texture;this.mUp.uniforms.b.value=d.texture;this.mUp.uniforms.px.value.set(1/up.width,1/up.height);pass(r,this.mUp,e);up=e}
    this.fin.t.value=full.texture;this.fin.b.value=up.texture;this.fin.seed.value=fi%977;pass(r,this.mFin,null)
  }
  copyTo(a,b){this.mBlit.uniforms.t.value=a.texture;pass(this.r,this.mBlit,b)}
}
