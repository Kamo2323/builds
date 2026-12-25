// The outside: track curve, terrain, sky, forest, viaduct. One height function in GLSL drives all of it.
import * as THREE from 'three'
import {Kit,V,M,PI,TAU,mix,clamp,smooth,rng,rbox,lathe,tube,cyl,shape,extrude,param} from './kit.js'
import {bake,pass} from './tex.js'
import {uber,U} from './uber.js'
import {NOISE,FSQ_V} from './glsl.js'
export const TR=700, GS=120, GW=150, FLOORY=1.28
// Track space: s metres along the curve, y up from the rail, l metres toward the inside of the curve.
export const onTrack=(s,l=0,y=0)=>{const a=s/TR;return V(Math.sin(a)*(TR-l),y,TR-Math.cos(a)*(TR-l))}
export const trackM=(s,l=0,y=0)=>{const p=onTrack(s,l,y);return new THREE.Matrix4().makeRotationY(-s/TR).setPosition(p)}
// A vehicle rests on two bogies, so it sits on the chord.
export const carM=(s,half=7,y=0)=>{const a=onTrack(s+half,0,y),b=onTrack(s-half,0,y),d=a.clone().sub(b);return new THREE.Matrix4().makeRotationY(Math.atan2(-d.z,d.x)).setPosition(a.add(b).multiplyScalar(.5))}
export const TRACK=`
#define TR ${TR}.
vec3 toTrack(vec3 w){vec2 q=vec2(w.x,TR-w.z);return vec3(atan(q.x,q.y)*TR,w.y,TR-length(q));}
// Colour of the light each carriage throws, by distance behind the engine front.
vec3 carC(float k){return k<1.5?vec3(1.):k<2.5?vec3(.35,2.1,1.1):k<3.5?vec3(.08,1.5,7.5):k<4.5?vec3(1.9,1.25,.65):vec3(.80,.80,2.7);}
// The same colours for the windows themselves, where the picture behind the glass is first drained of its own warm tint.
vec3 carW(float k){return k<1.5?vec3(1.15,1.,.85):k<2.5?vec3(.22,1.55,.50):k<3.5?vec3(.05,.85,2.3):k<4.5?vec3(2.2,.98,.28):vec3(.75,.55,2.3);}
vec3 winT(vec3 c,float b){float k=floor((b-20.95)/19.9),l=dot(c,vec3(.35,.5,.15));return (k<1.5?c*.86:mix(vec3(l),c,.18)*carW(k)*1.9)*1.25;}
vec3 carT(float b){float x=(b-21.4)/19.9,m=floor(x+.5);return mix(carC(m-1.),carC(m),smoothstep(-.07,.07,x-m));}
`
export const HEIGHT=`${TRACK}
vec2 gh(vec2 p){p=vec2(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3)));return -1.+2.*fract(sin(p)*43758.5453123);}
float gn(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(dot(gh(i),f),dot(gh(i+vec2(1,0)),f-vec2(1,0)),u.x),mix(dot(gh(i+vec2(0,1)),f-vec2(0,1)),dot(gh(i+1.),f-1.),u.x),u.y);}
float gf(vec2 p,int o){float s=0.,a=.5;for(int i=0;i<o;i++){s+=a*gn(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
float ridged(vec2 p){float s=0.,a=.55,w=1.;for(int i=0;i<11;i++){float n=1.-abs(gn(p)*1.55);n=n*n;n*=mix(1.,w,.85);s+=a*n;w=sat(n*1.7);p=mat2(1.62,1.2,-1.2,1.62)*p+3.7;a*=.47;}return s;}
float gorge(vec3 t){float m=34.*gn(vec2(t.z*.0042,3.))+12.*gn(vec2(t.z*.013,8.))*smoothstep(10.,60.,abs(t.z));return abs(t.x-${GS}.-m*smoothstep(0.,120.,abs(t.z)));}
float height(vec2 p){
 vec3 t=toTrack(vec3(p.x,0.,p.y));float l=t.z,d=abs(l);
 vec2 w=p+vec2(gf(p*.0011,3),gf(p*.0011+7.,3))*260.;
 float out1=max(-l,0.),in1=max(l,0.);
 float h=1.5+min(out1,700.)*.075*smoothstep(0.,200.,out1)-95.*(1.-exp(-in1*.0042))+gf(p*.006,6)*(6.+d*.10)*smoothstep(6.,80.,d)+gf(p*.035,4)*1.6*smoothstep(7.,30.,d);
 float mt=ridged(w*.00052+vec2(2.3,.7));vec2 md=normalize(vec2(-.5,-.79));float no=dot(normalize(p-vec2(190.,20.)),md);float notch=smoothstep(.90,.985,no);float mask=smoothstep(350.,1900.,out1)*(1.-.62*notch)+smoothstep(900.,2700.,in1)*.95;h+=mask*(mt*mt*820.+mt*130.-120.);
 float g=gorge(t);float wall=gf(p*.02,6)*26.*smoothstep(8.,50.,d)+gf(p*.07,4)*5.;float G=1.-smoothstep(42.,${GW}.,g+wall*.9);float bed=-63.+smoothstep(14.,60.,g)*9.+gf(p*.05,4)*3.;h=mix(h,bed,G*(1.-.0*d));
 float c=smoothstep(30.,6.5,d)*(1.-smoothstep(.0,.16,G));h=mix(h,-.62+.10*gf(p*.8,3)*smoothstep(1.4,3.,d)+.55*smoothstep(3.2,8.,d)*(.4+gf(p*.11,3)),c);
 return h;}
`
export class Terrain{
  constructor(R){
    this.R=R
    const mk=(size,res,cx,cz)=>{const rt=new THREE.WebGLRenderTarget(res,res,{type:THREE.FloatType,format:THREE.RGBAFormat,depthBuffer:false,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter});const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,vertexShader:FSQ_V,uniforms:{o:{value:new THREE.Vector4(cx-size/2,cz-size/2,size,size/res)}},fragmentShader:`precision highp float;in vec2 uv0;out vec4 c;uniform vec4 o;${NOISE}${HEIGHT}void main(){vec2 p=o.xy+uv0*o.z;float e=o.w,h=height(p);c=vec4(h,(height(p+vec2(e,0.))-height(p-vec2(e,0.)))/(2.*e),(height(p+vec2(0.,e))-height(p-vec2(0.,e)))/(2.*e),0.);}`});pass(R,m,rt);m.dispose();return{rt,size,res,cx,cz}}
    this.far=mk(9000,2048,0,200);this.near=mk(900,2048,200,20)
    // moon visibility and open sky for the far field
    const sh=new THREE.WebGLRenderTarget(2048,2048,{type:THREE.HalfFloatType,depthBuffer:false});this.shade=sh
    this.buf=new Float32Array(2048*2048*4);R.readRenderTargetPixels(this.near.rt,0,0,2048,2048,this.buf);R.setRenderTarget(null)
  }
  shadeFar(moon){const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,vertexShader:FSQ_V,uniforms:{t:{value:this.far.rt.texture},L:{value:moon}},fragmentShader:`precision highp float;in vec2 uv0;out vec4 c;uniform sampler2D t;uniform vec3 L;void main(){float S=${this.far.size}.;float h=texture(t,uv0).r+3.;float s=1.;vec2 d=L.xz/length(L.xz);float tn=L.y/length(L.xz);for(float i=1.;i<220.;i++){float x=i*i*.09+i*4.;vec2 u=uv0+d*x/S;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)break;s=min(s,(h+tn*x-texture(t,u).r)/(x*.03+2.)*.5+.5);}float ao=0.;for(float k=0.;k<8.;k++){float a=k*.785;vec2 q=vec2(cos(a),sin(a));float m=0.;for(float i=1.;i<14.;i++){float x=i*i*7.;m=max(m,(texture(t,uv0+q*x/S).r-h)/x);}ao+=1.-m/sqrt(1.+m*m);}c=vec4(smoothstep(0.,1.,s),ao/8.,0.,1.);}`});pass(this.R,m,this.shade);this.R.setRenderTarget(null);m.dispose()}
  h(x,z){const n=this.near,u=(x-n.cx)/n.size+.5,v=(z-n.cz)/n.size+.5;if(u<0||v<0||u>=1||v>=1)return null;const i=(Math.floor(v*n.res)*n.res+Math.floor(u*n.res))*4;return[this.buf[i],this.buf[i+1],this.buf[i+2]]}
}
// Light that reaches the snow from the train: rows of windows, the headlamp and the firebox.
export const EXTU={uS:{value:0},uLen:{value:170},tShade:{value:null},uHead:{value:1}}
export const EXTGLSL=`${TRACK}
uniform float uS,uLen,uHead;uniform sampler2D tShade;
vec3 trainLight(vec3 w,vec3 n){vec3 t=toTrack(w);float b=uS-t.x;vec3 c=vec3(0);
 float al=abs(t.z);float ex=max(al-1.75,.05),dy=2.85-t.y;if(b>18.&&b<uLen&&t.y>-40.){float r2=ex*ex+dy*dy;float sp=.62+.38*cos((b-23.)*TAU/2.15)*exp(-ex*.35);vec2 dir=vec2(sign(t.z)*-ex,dy)/sqrt(r2);float a=t.x/TR;vec3 lat=vec3(-sin(a),0.,cos(a));float nl=sat(dot(n,lat)*dir.x+n.y*dir.y);c+=vec3(1.,.5,.19)*carT(b)*sp*nl*smoothstep(uLen,uLen-8.,b)*smoothstep(18.,24.,b)*ex/(r2+.6)*2.9*exp(-max(ex-3.,0.)*.07)*smoothstep(-.02,.25,ex/sqrt(r2));}
 float f=-b;if(f>-.5&&f<260.){float hy=3.35;vec3 q=vec3(f+.5,t.y-hy,t.z);float l=length(q);vec3 d=q/l;float cone=smoothstep(.955,.998,d.x-.0);float a=t.x/TR;vec3 D=vec3(cos(a)*d.x-sin(a)*d.z,d.y,sin(a)*d.x+cos(a)*d.z);c+=vec3(1.,.8,.52)*uHead*cone*sat(dot(n,-D))*900./(l*l+30.);}
 float fb=b-13.2;c+=vec3(1.,.34,.07)*2.6/(fb*fb*.6+t.z*t.z+(t.y-1.)*(t.y-1.)+.8)*sat(.6+.4*n.y)*step(0.,b)*smoothstep(9.,3.,abs(fb));
 if(b>.5&&b<14.5&&al<5.&&t.y>-1.&&t.y<4.6){float a=t.x/TR;vec3 nt=vec3(cos(a)*n.x+sin(a)*n.z,n.y,(-sin(a)*n.x+cos(a)*n.z)*sign(t.z));bool up=t.y>1.905;for(int i=0;i<5;i++){vec3 L=vec3(uS-(2.35+2.1*float(i)),up?2.03:1.80,1.39)-vec3(t.x,t.y,al);float r2=dot(L,L);float nl=sat(dot(nt,L)/sqrt(r2)*.85+.15);c+=vec3(1.,.56,.25)*nl/(r2+.07)*(up?.30:.62)*(al>1.5?.45:1.);}}
 return c;}
`
export function worldMats(R,ter){
  const stone=bake(R,[3.2,2.4],[2048,1536],`Mat mat(vec2 u){vec2 g=u*vec2(4.,6.);float row=floor(g.y);g.x+=.5*mod(row,2.)+.18*h11(row);vec2 id=vec2(mod(floor(g.x),4.),row),f=fract(g);vec2 e=min(f,1.-f)*vec2(.8,.4);float n=tf(u*18.,vec2(18)),n2=tf(u*60.+3.,vec2(60));float d=min(e.x,e.y)-.004-.016*n;float b=smoothstep(0.,.03,d);float v=h21(id+3.);vec3 c=mix(vec3(.21,.19,.17),vec3(.34,.31,.27),v)*(.6+.8*n)*(.8+.4*n2);c*=mix(.86,1.1,h21(id*3.7+1.));c=mix(vec3(.20,.185,.165)*(.55+.5*n),c,b);return Mat(c,.85,0.,b*(.022+.022*v)+n*.034+n2*.009,mix(.62,1.,b));}`)
  const metal=bake(R,[1,1],[1024,1024],`Mat mat(vec2 u){float a=tf(u*8.,vec2(8)),b=tf(u*40.,vec2(40)),s=tn(u*vec2(90.,6.),vec2(90,6));return Mat(vec3(.8+.4*a*b),.75+.5*a+.15*s,1.,a*.0012+b*.0002,1.);}`)
  const W={...EXTU};EXTU.tShade.value=ter.shade.texture
  const fn=`${EXTGLSL}`,ext=`vec3 wp=(uWorld*vec4(vP,1.)).xyz,wn=mat3(uWorld)*N;{vec3 tl=trainLight(wp,wn);direct+=tl*col*(1.-mt)/PI*3.+tl*gF*.6;}`
  const snowHook=`vec3 wq=(uWorld*vec4(vP,1.)).xyz,wm=mat3(uWorld)*N;`
  const X=(o)=>uber({...o,ext_:1,fn,ext:(o.pre||'')+ext,uniforms:W,layer:o.layer??3})
  const FS=ter.far.size,far=ter.far,near=ter.near
  const ground=(tx,cut)=>{const m=uber({ext_:1,col:[1,1,1],r:.6,layer:3,fn:fn+`uniform sampler2D tH,tFar;uniform vec4 uHo;`,uniforms:{...W,tH:{value:tx.rt.texture},tFar:{value:far.rt.texture},uHo:{value:new THREE.Vector4(tx.cx-tx.size/2,tx.cz-tx.size/2,tx.size,tx.size/tx.res)}},
    hook:`vec3 wp0=(uWorld*vec4(vP,1.)).xyz;vec2 hu=(wp0.xz-uHo.xy)/uHo.z;vec4 hh=texture(tH,hu);${cut?`vec2 nq=abs(wp0.xz-vec2(${near.cx}.,${near.cz}.))/${near.size/2}.;if(max(nq.x,nq.y)<.985)discard;`:''}
     vec3 wn0=normalize(vec3(-hh.y,1.,-hh.z));float dist=length(cameraPosition-vP);float ice=smoothstep(.35,.0,wp0.y+62.2);
     vec2 q=wp0.xz;float k1=smoothstep(260.,20.,dist),k2=smoothstep(60.,4.,dist);
     float s1=fbm2(q*.9),s2=fbm2(q*.9+vec2(.15,0.)),s3=fbm2(q*.9+vec2(0.,.15));wn0=normalize(wn0+vec3(s1-s2,0.,s1-s3)*k1*1.5*(1.-ice));
     float slope=wn0.y;float rk=fbm2(q*.11+wp0.y*.05);float rock=smoothstep(.74,.56,slope+(rk-.5)*.42);rock*=smoothstep(-70.,-40.,wp0.y);
     float st=fbm2(vec2(wp0.y*.22+fbm2(q*.02)*3.,dot(q,vec2(.02,.013))));vec3 rc=mix(vec3(.028,.027,.029),vec3(.12,.11,.105),st*st)*(.5+rk);
     float tl=smoothstep(430.,250.,wp0.y+120.*(fbm2(q*.004)-.5));float fo=smoothstep(.50,.56,fbm2(q*.0032+3.)+.35*(fbm2(q*.021)-.5)+.22*(fbm2(q*.09)-.5)+.1*(slope-.8))*tl;fo*=${cut?'1.':'smoothstep(60.,200.,dist)*smoothstep(330.,430.,max(abs(wp0.x-200.),abs(wp0.z-20.)))'};float cr=fbm2(q*.16);
     vec3 sn=vec3(.80,.86,.95)*(.93+.1*s1);col=mix(sn,rc,rock);col=mix(col,mix(vec3(.012,.02,.02),vec3(.2,.24,.3),smoothstep(.5,.8,cr)),fo*.93*(1.-ice));
     col=mix(col,vec3(.05,.09,.12)+.25*smoothstep(.45,.75,fbm2(q*.05))*vec3(.8,.9,1.),ice);rough=mix(mix(.62,.85,rock),.09,ice*smoothstep(.75,.45,fbm2(q*.05)));cav=1.-.35*fo;
     N=normalize(transpose(mat3(uWorld))*mix(wn0,vec3(0,1,0),ice*.97));
     {float gl=h21(floor(q*38.));vec3 gd=normalize(h33(vec3(floor(q*38.),3.))-.5);em+=uMoonC*k2*(1.-rock)*step(.985,gl)*pow(sat(dot(reflect(-V,normalize(N+gd*.6)),uMoon)),40.)*9.;}
     vec2 fs0=texture(tShade,(wp0.xz-vec2(${far.cx-FS/2}.,${far.cz-FS/2}.))/${FS}.).rg;`});
    m.fragmentShader=m.fragmentShader.replace('direct+=brdf(uMoon)*uMoonC*sh;ind=mix(uSkyB,uSkyA,N.y*.5+.5);','sh*=fs0.x;direct+=brdf(uMoon)*uMoonC*sh;ind=mix(uSkyB,uSkyA,N.y*.5+.5)*fs0.y;');
    m.vertexShader=m.vertexShader.replace('uniform float uFlag,uTime;','uniform float uFlag,uTime;uniform sampler2D tH;uniform vec4 uHo;').replace('vec4 w=modelMatrix*p;','vec2 hu=(p.xz-uHo.xy)/uHo.z;p.y=texture(tH,hu).r;'+(cut?`vec2 nq=abs(p.xz-vec2(${near.cx}.,${near.cz}.))/${near.size/2}.;p.y-=smoothstep(1.02,.94,max(nq.x,nq.y))*30.;`:'')+'vec4 w=modelMatrix*p;');return m}
  const capSnow=(a,b,n=.5)=>`vec3 wq=(uWorld*vec4(vP,1.)).xyz;float sn=smoothstep(${a},${b},N.y+(fbm2(wq.xz*2.3+wq.y)-.5)*${n});col=mix(col,vec3(.80,.86,.95),sn);rough=mix(rough,.65,sn);mt*=1.-sn;`
  return{far:ground(far,true),near:ground(near,false),
    stone:X({tex:stone,r:1,bump:1.,hook:capSnow('.35','.6','.6')+`float st=fbm2(vec2(vUv.x*1.7,vUv.y*.12));col*=.5+.8*st;`}),
    rail:X({tex:metal,col:[.5,.5,.52],m:1,r:.3}),sleeper:X({col:[.05,.035,.025],r:.85,hook:capSnow('.2','.7','1.3')}),
    pine:X({col:[.012,.03,.018],r:.8,double:true,tr:.1,hook:`float sd=abs(vUv.y);if(vUv.x>.01){float tz=abs(fract(vUv.x*11.+vId*3.)-.5)*2.;if(sd>.42+.58*tz)discard;}vec3 wq=(uWorld*vec4(vP,1.)).xyz;float n=fbm2(wq.xz*2.6+wq.y*2.1),n2=vn(wq.xz*17.+wq.y*9.);float up=gl_FrontFacing?1.:0.;float sn=up*smoothstep(.49,.74,N.y*.42+n*.62+(1.-sd)*.16-.04)*step(.01,vUv.x);col=mix(vec3(.010,.028,.018)*(.5+1.1*n2),vec3(.66,.75,.88),sn);rough=.85;cav=mix(.12,1.,vUv.x*vUv.x);if(vUv.x<.005)col=vec3(.03,.02,.014);`}),
    X,capSnow,metal,stoneT:stone}
}
export function pine(H,whorls,per,seg,seed){
  const r=rng(seed),k=new Kit(),pos=[],uv=[],idx=[];const R=H*.205
  for(let w=0;w<whorls;w++){const t=w/(whorls-1),y=mix(H*.12,H*.965,Math.pow(t,.93)),L=R*Math.pow(1-t,.82)*(.82+.3*r())+.06*H*.12,n=Math.max(4,Math.round(per*(1-.45*t))),a0=r()*TAU
    for(let i=0;i<n;i++){const a=a0+(i+r()*.5)/n*TAU,l=L*(.78+.4*r()),wd=l*TAU/n*.46+.05,dr=mix(.62,.12,t)*(.8+.4*r()),b=pos.length/3,c=Math.cos(a),s=Math.sin(a),yy=y+(r()-.5)*H*.03
      for(let j=0;j<=seg;j++){const u=j/seg,W=seg===1?(j?0:wd*1.5):wd*Math.pow(Math.sin(Math.min(1,u*.93+.07)*PI),.75)*(j%2&&j<seg?1.18:.82)*(j==seg?0:1),q=l*u,h=yy+l*(.16*u-dr*u*u);for(const sd of[-1,0,1]){pos.push(c*q-s*sd*W,h-(sd?W*.42:0),s*q+c*sd*W);uv.push(.15+.85*u,sd?(seg===1?.4:1):0)}}
      for(let j=0;j<seg;j++)for(let m=0;m<2;m++){const p=b+j*3+m;idx.push(p,p+1,p+3,p+1,p+4,p+3)}}}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();k.add('pine',g);if(seg>2){const tr=lathe([[H*.018,-.6],[H*.011,H*.4],[.01,H*.97]],7);tr.attributes.uv.array.fill(0);k.add('pine',tr)}return k.merged().get('pine')
}
// Overlapping ragged skirts: a full silhouette for distant trees and a dense core for the closer ones.
function skirts(H,tiers,pts,seed,scale=1){
  const r=rng(seed),pos=[],uv=[],idx=[],R=H*.20*scale,gap=H*.86/tiers
  for(let w=0;w<tiers;w++){const t=w/tiers,y=H*.13+gap*w,L=R*Math.pow(1-t,.88)*(.88+.24*r())+.05,top=Math.min(H*1.0,y+gap*2.1),b=pos.length/3,a0=r()*TAU,n=Math.max(5,Math.round(pts*(1-.4*t)))*2
    pos.push((r()-.5)*.06,top,(r()-.5)*.06);uv.push(.25,0)
    for(let i=0;i<n;i++){const a=a0+(i+(r()-.5)*.5)/n*TAU,l=L*(i%2?.56+.12*r():.86+.34*r());pos.push(Math.cos(a)*l,y+(i%2?gap*.42:-gap*.25*r()),Math.sin(a)*l);uv.push(i%2?.45:1,0)}
    for(let i=0;i<n;i++)idx.push(b,b+1+(i+1)%n,b+1+i)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();return g}
function dense(H,whorls,per,seg,seed){const k=new Kit();k.add('pine',pine(H,whorls,per,seg,seed));k.add('pine',skirts(H*.96,Math.round(whorls*.8),per,seed+40,.74));return k.merged().get('pine')}
export function forest(ter,mat,parent,S0=-330,S1=620){
  const r=rng(77),near=[[],[],[]],mid=[[],[]],low=[[],[],[]],P=[pine(11,24,12,4,1),pine(14,28,12,4,5),pine(8,18,11,4,9)],Q=[dense(12,16,8,2,3),dense(9,13,8,2,4)],L=[skirts(12,13,8,6),skirts(10,11,8,17),skirts(13.5,15,7,29)]
  const dens=(x,z)=>Math.sin(x*.021+1.3)*Math.sin(z*.026+.4)+Math.sin(x*.053+z*.031)*.6
  let n=0;for(let i=0;i<46000;i++){const s=mix(S0,S1,r()),l=(r()<.5?-1:1)*(5.2+Math.pow(r(),1.7)*330),p=onTrack(s,l),h=ter.h(p.x,p.z);if(!h)continue;const sl=Math.hypot(h[1],h[2]);if(h[0]<-58||sl>1.05)continue;const d=Math.abs(l),g=Math.abs(s-GS);if(d<9&&g<GW)continue;if(dens(p.x,p.z)<-.55+r()*.9+(d<12?.15:0))continue;if(s>235&&l<0&&d<75&&r()<.8)continue;const sc=(.45+.75*r())*(d<14?.72:1),m=M(p.x,h[0]-.25,p.z,(r()-.5)*.05,r()*TAU,(r()-.5)*.05,[sc,sc*(.9+.35*r()),sc]);
    if(s>-190&&s<-38&&d<70&&Math.sin(i*127.1)*.5+.5>.04+.16*Math.max(0,(d-30)/40)){n++;continue} // open ground beside the observatory, so the sky shows
    if(d<34)near[n%3].push(m);else if(d<120)mid[n%2].push(m);else low[n%3].push(m);n++}
  // one instanced mesh per 90 m of line so the renderer can skip what is out of view
  const put=(g,list)=>{const cells=new Map();for(const m of list){const e=m.elements,k=Math.floor(e[12]/90)+','+Math.floor(e[14]/90);if(!cells.has(k))cells.set(k,[]);cells.get(k).push(m)}for(const l of cells.values()){const I=new THREE.InstancedMesh(g,mat,l.length);l.forEach((m,i)=>I.setMatrixAt(i,m));I.computeBoundingSphere();I.frustumCulled=true;I.layers.set(3);parent.add(I)}}
  near.forEach((l,i)=>put(P[i],l));mid.forEach((l,i)=>put(Q[i],l));low.forEach((l,i)=>put(L[i],l));return[near.flat().length,mid.flat().length,low.flat().length]
}
export function viaduct(mats,parent){
  const span=15.5,n=Math.round(GW*2.15/span),s0=GS-n*span/2,k=new Kit(),w=5.4,pw=2.5,r=(span-pw)/2,top=-.55,spring=top-1.5-r
  const sh=new THREE.Shape();sh.moveTo(-span/2,top);sh.lineTo(-span/2,spring-2);sh.lineTo(-r,spring-2);sh.lineTo(-r,spring);sh.absarc(0,spring,r,PI,0,true);sh.lineTo(r,spring-2);sh.lineTo(span/2,spring-2);sh.lineTo(span/2,top);sh.closePath()
  k.add('stone',extrude(sh,w,0,28),M(0,0,-w/2))
  // voussoirs stand proud of the face
  for(let i=0;i<27;i++){const a=PI*(i+.5)/27;for(const z of[-1,1])k.add('stone',rbox(r*PI/27*.93,i===13?.95:.72,.2,.03,1),M(Math.cos(a)*(r+.36),spring+Math.sin(a)*(r+.36),z*(w/2+.02),0,0,a-PI/2))}
  for(const x of[-span/2]){const pier=(y0,y1,a,b,A,B)=>{const g=new THREE.BoxGeometry(1,1,1,1,12,1),p=g.attributes.position,u=g.attributes.uv,N=g.attributes.normal;for(let i=0;i<p.count;i++){const t=p.getY(i)+.5,X=p.getX(i)*2*mix(a,A,t)/2,Z=p.getZ(i)*2*mix(b,B,t)/2,Y=mix(y0,y1,t);const fx=Math.abs(N.getX(i))>.5;u.setXY(i,(fx?Z:X),Y);p.setXYZ(i,X,Y,Z)}k.add('stone',g,M(x,0,0))}
    pier(-75,spring-2,4.6,8.6,pw,w);pier(spring-2.5,spring-1.7,pw+.5,w+.5,pw+.5,w+.5);pier(-75,-34,5.6,9.8,4.1,7.6);pier(-34.3,-33.7,4.25,7.75,4.25,7.75)
    for(const z of[-1,1])k.add('stone',rbox(1.3,-top-spring+2,.36,.05,1),M(x,(top+spring-2)/2,z*(w/2+.12)))}
  for(const z of[-1,1]){k.add('stone',rbox(span,.34,.62,.05,1),M(0,top-.1,z*(w/2+.1)));k.add('stone',rbox(span,.8,.34,.03,1),M(0,top+.45,z*(w/2+.12)));k.add('stone',rbox(span,.14,.5,.04,1),M(0,top+.9,z*(w/2+.12)));for(let i=0;i<14;i++)k.add('stone',rbox(.34,.36,.4,.03,1),M(-span/2+(i+.5)*span/14,top-.42,z*(w/2+.13)))}
  k.add('stone',rbox(span,.3,w,.02,1),M(0,top-.1,0))
  const list=[];for(let i=0;i<=n;i++)list.push(trackM(s0+(i+.5)*span));k.instances(mats,parent,list);return{s0,n,span}
}
export function rails(mats,parent,S0=-330,S1=620){
  const k=new Kit(),L=10;const pf=[[-.036,0],[.036,0],[.034,-.03],[.012,-.045],[.010,-.13],[.07,-.155],[.07,-.165],[-.07,-.165],[-.07,-.155],[-.010,-.13],[-.012,-.045],[-.034,-.03]];const g=extrude(shape(pf),L+.02);g.rotateY(PI/2);for(const z of[-1,1])k.add('rail',g,M(-L/2,0,z*.7175));for(let i=0;i<16;i++)k.add('sleeper',rbox(.25,.16,2.5,.02,1),M(-L/2+(i+.5)*L/16,-.292,0));const l=[];for(let s=S0;s<S1;s+=L)l.push(trackM(s));k.instances(mats,parent,l)
  // snow bed between the rails
  const bed=param((u,v)=>{const s=mix(S0,S1,u),q=mix(-3.2,3.2,v),a=Math.abs(q),y=a<.64?-.2:a<.80?-.2-.03:a<1.4?-.235:-.235-(a-1.4)*.28,p=onTrack(s,q,y);return[p.x,p.y,p.z]},950,24,(u,v)=>[u*950,v*6.4],true);const m=new THREE.Mesh(bed,mats.bed);m.layers.set(3);m.frustumCulled=false;parent.add(m)
}
