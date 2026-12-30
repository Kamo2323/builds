import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'
import {V,PI,TAU,sin,cos,abs,min,max,track,mix} from './path.js'
import {world,mesh,shader,Batch,U} from './core.js'
const paint=[1,.194,.008],cream=[.92,.848,.692],black=[.009,.013,.018],steel=[.19,.175,.16],navy=[.008,.022,.03]
const sealed=`
uniform samplerCube localSky;
float boxdist(vec2 p,vec2 h,float r){
 vec2 a=abs(p)-h+r;
 return min(max(a.x,a.y),0.)+length(max(a,0.))-r;
}
float panes(vec3 p){
 float y=p.y,z=p.z;
 float b=boxdist(vec2(z+.175,y-.121),vec2(.444,.338),.079);
 float a=boxdist(vec2(z+1.097+.041*y,y-.118),vec2(.347,.343),.065);
 float c=max(max(z+1.59-.19*y,abs(y-.18)-.511),.032-abs(p.x));
 return min(c,min(a,b));
}
float seam(float x,float w){return 1.-smoothstep(w,w+max(.0001,fwidth(x)*.66),abs(x));}
`
const coating=`
 vec3 cream=vec3(.92,.848,.692),navy=vec3(.008,.022,.03),paint=vec3(1.,.194,.008),black=vec3(.009,.013,.018),steel=vec3(.19,.175,.16);
 float type=C.a;
 if(dot(n,v)<0.)n=-n;
 float y=L.y,z=L.z,x=abs(L.x),fine=texture(noiseMap,vec2(z+.21*x,y)*.66).a;
 vec2 panel=vec2(z+.61*x,y-.43*x);
 vec3 dust=fnoise(panel*.33);
 vec3 albedo=C.rgb;
 float rough=.26,metal=0.,ao=1.;
 if(type==1.){
  float g=panes(L);
  float sweep=-.315+.47*smoothstep(-.45,2.,z)+.084*(1.-smoothstep(-2.6,-1.,z));
  if(y<sweep+.043)albedo=cream;
  if(y<sweep-.047)albedo=navy;
  if(y<sweep-.13)albedo=paint*.61;
  if(y<-.63)albedo=navy;
  if(g<.037)albedo=black;
  if(g>.025&&g<.038)albedo=steel;
  vec2 door=vec2(z+.17,y+.047);
  float frame1=boxdist(door,vec2(.497,.607),.092);
  float frame2=boxdist(vec2(z+1.11+.072*y,y+.043),vec2(.421,.589),.074);
  float latch=boxdist(vec2(z-1.11,y+.08),vec2(.43,.39),.057);
  float joint=min(min(abs(frame1),abs(frame2)),abs(latch));
  joint=min(joint,abs(y+.556));
  ao*=1.-.85*seam(joint,.006);
  if(g>.04&&joint<.064&&length(vec2(joint-.027,mod(.66*z-.77*y,.065)-.032))<.010)ao*=.5;
  ao*=1.-.44*smoothstep(.33,.9,y)*smoothstep(-1.9,-1.,z);
 }
 if(type==2.){
  float cy=.279+.036*(z-1.6),a=(y-cy)/(.315-.038*(z-1.6));
  if(a<.32&&a>-.04)albedo=cream;
  if(a<=-.04)albedo=navy;
  if(z>5.7&&z<6.12)albedo=mod(z-5.7,.21)<.095?cream:paint;
  ao*=1.-.55*seam(mod(z-.18,.92)-.46,.005);
  if(abs(a-.58)<.022&&fract(z*15.)<.25)ao*=.61;
 }
 if(type==3.){
  float vent=boxdist(vec2(z-.61,y-.876),vec2(.58,.186),.068);
  if(vent<.024&&x>.31)albedo=black;
  if(vent<0.&&x>.29&&fract(z*23.)<.31)albedo=steel;
  if(y<.664)albedo=navy;
  ao*=1.-.66*smoothstep(.65,1.58,z)*(.32+.68*dust.x);
  ao*=1.-.74*seam(z-.006,.008);
  ao*=1.-.74*seam(z-1.247,.01);
 }
 if(type==4.||type==11.){metal=.69;rough=.29;}
 if(type==5.){
  if(y>1.41||y<-.22)albedo=navy;
  if(abs(y-1.39)<.047||abs(y+.23)<.048)albedo=cream;
  ao*=1.-.7*seam(z-6.955-.28*y,.008);
 }
 if(type==6.)ao=.527;
 if(type==7.){metal=.29;rough=.46;ao=.46;}
 float dirty=(.227+.56*max(0.,-.1-y))*dust.x;
 if(type==2.||type==3.){
  float soot=smoothstep(1.09,1.68,z)*(1.-smoothstep(1.7,3.98,z))*smoothstep(.24,.91,y);
  dirty+=soot*(.32+.241*dust.r+.149*fine);
 }
 if(type==1.){
  float stud=abs(mod(z+.53,.087)-.0435);
  float row=min(abs(y-.552),abs(y+.489));
  if(stud*stud+row*row<.000044)metal=.79;
 }
 albedo*=ao*mix(1.284,.72,summer-fall)*(1.-dirty)*(.91+.14*fine);
 n=normalize(n+(dust-.5)*.039);
 if(albedo.r>albedo.g*2.7)albedo.g*=mix(.88,.752,summer-fall);
 float nv=sat(dot(n,v)),sh=PCF(P+n*.027);
 vec3 refl=reflect(-v,n);
 float e=sat(.5+refl.y*.98);
 vec3 env=mix(bounce*.68,sky(refl,rough*8.),smoothstep(-.16,.5,refl.y));
 vec3 grove=mix(vec3(.24,.105,.156),vec3(.132,.082,.043),fall);
 grove=mix(grove,vec3(.128,.156,.205),winter);
 float branches=noise(refl.xy*.22+refl.z*.21+heliPos.xz*.0056);
 float shade=smoothstep(.3,.72,branches);
 float treeLine=(1.-summer+fall)*(1.-night)*(1.-smoothstep(.1,.97,abs(refl.y)));
 env=mix(env,grove*skyLight*(.21+2.*shade),treeLine*.82);
 vec3 F=mix(vec3(.077),albedo,metal);
 F+= (1.-F)*powp(1.-nv,4.7);
 vec3 mirrorLight=textureLod(localSky,refl,1.18).rgb;
 env=mix(env,mirrorLight,.876);
 env+=smoothstep(.045,.22,refl.y)*skyLight*.27;
 float hl=powp(dot(refl,sun),420.);
 vec3 k=lightAt(P,n,sh);
 col=albedo*(1.-metal*.65)*k*(1.-F*.53)+F*(env*1.21+key*sh*(hl*43.+powp(dot(refl,sun),60.)*2.7));
 col+=night*vec3(.538,.382,.181)*albedo*sat(.69+n.y);
 if(night>.0){
   col+=vec3(1.,.51,.19)*night*powp(1.-nv,3.5)*.069;
   col+=key*night*powp(dot(reflect(-v,n),normalize(vec3(.71,.61,.233))),63.)*.51;
 }
 if(type==8.)col=C.rgb*(1.+18.*beacon);
 if(type==9.)col=C.rgb*4.;
 if(type==10.)col=(.12+night*3.)*C.rgb;
 col+=vec3(1.,.017,.002)*beacon*.21*exp(-length(L-vec3(0.,1.62,7.17))*3.);
 col=aerial(col,P);
`
function cabinGlass(){
 return shader(`
 if(dot(n,v)<0.)n=-n;
 vec3 refl=reflect(-v,n);
 float f=.054+.79*powp(1.-abs(dot(v,n)),3.3);
 vec3 env=mix(bounce*.34,sky(refl,1.4),smoothstep(-.15,.42,refl.y));
 env=mix(env,textureLod(localSky,refl,.72).rgb,.88);
 col=aerial(env*vec3(.41,.69,.79)*(.13+.89*f)+.008*skyLight+key*powp(dot(refl,sun),780.)*4.,P);
 opacity=.384+.503*f;`,{extra:sealed,prefix:'if(panes(L)>=0.)discard;',opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
}
function rotor(small){
 return shader(`
 vec2 co=uvv*2.-1.; float radius=length(co);
 if(radius>1.||radius<.026)discard;
 float spin=clock*${small?'261.57':'41.73'}+.306;
 float angle=abs(mod(atan(co.y,co.x)-spin+1.570796,3.14159265)-1.570796);
 float halfWidth=${small?'.071':'.0318'}/max(.08,radius);
 float blur=${small?'.27':'.033'}+alphaStep*${small?'130.':'20.8'};
 float weight=clamp(min(halfWidth+blur-angle,min(2.*halfWidth,2.*blur))/(2.*blur),0.,1.);
 vec3 metal=vec3(.026,.028,.03);
 if(radius>.928||(radius>.764&&radius<.808))metal=vec3(.81,.784,.737);
 if(radius>.981)metal=vec3(.98,.132,.022);
 col=aerial(metal*(skyLight+key*abs(dot(n,sun))*.8)+skyLight*.018,P);
 opacity=.024+min(1.,weight*1.34);
 `,{attr:false,opts:{transparent:true,depthWrite:false,forceSinglePass:true}})
}
export function aircraft(){
 const body=new T.Group();world.add(body);body.scale.set(1.055,1.057,1.)
 const bits=[]
 function add(g,pos,rgb,type=0,rot=[0,0,0]){
  if(g.index)g=g.toNonIndexed()
  g.rotateX(rot[0]);g.rotateY(rot[1]);g.rotateZ(rot[2]);g.translate(...pos)
  const n=g.attributes.position.count,cs=new Float32Array(n*4)
  for(let i=0;i<n;i++)cs.set([...rgb,type],4*i)
  g.setAttribute('tint',new T.BufferAttribute(cs,4))
  bits.push(g)
  return g
 }
 const box=(p,d,c,k=0,r=.015,rot=[0,0,0])=>add(new RoundedBoxGeometry(...d,2,r),p,c,k,rot)
 const ball=(p,d,c,k=0)=>add(new T.SphereGeometry(1,14,9).scale(...d),p,c,k)
 function rod(a,b,w,c,k=4,w2=w,n=9){
  let A=V(...a),B=V(...b),dir=B.clone().sub(A)
  let g=new T.CylinderGeometry(w2,w,dir.length(),n)
  g.applyQuaternion(new T.Quaternion().setFromUnitVectors(V(0,1,0),dir.normalize()))
  return add(g,A.lerp(B,.5).toArray(),c,k)
 }
 function tube(pts,w,c,k=4){
  return add(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p=>V(...p))),pts.length*5,w,8,false),[0,0,0],c,k)
 }
 function loft(rows,type,n=88,m=64){
  const b=new Batch()
  b.grid(n,m,(u,v)=>{
   let z=mix(rows[0][0],rows.at(-1)[0],v),read=i=>track(rows,z,i)
   let r=read(1),y=read(2),h=read(3),e=read(4)
   const f=t=>Math.sign(t)*Math.pow(abs(t),e)
   b.vertex([r*f(sin(u*TAU)),y+h*f(cos(u*TAU)),z],u,v,[...paint,type])
  })
  let g=b.geo()
  let normals=g.attributes.normal
  for(let j=0;j<=m;j++){
   let i=j*(n+1),nn=V().fromBufferAttribute(normals,i).add(V().fromBufferAttribute(normals,i+n)).normalize()
   normals.setXYZ(i,...nn);normals.setXYZ(i+n,...nn)
  }
  return add(g,[0,0,0],paint,type)
 }
 const shell=loft([[-2.63,.02,-.342,.014,1],[-2.59,.249,-.314,.145,.92],[-2.38,.516,-.224,.359,.91],[-2.03,.674,-.111,.58,.82],[-1.59,.76,.006,.743,.7],[-1.23,.785,-.008,.801,.6],[-.65,.795,-.018,.806,.56],[.23,.798,-.024,.817,.55],[.63,.775,-.001,.78,.62],[1.14,.718,.061,.705,.71],[1.55,.59,.15,.551,.82],[1.98,.394,.25,.365,.89],[2.43,.234,.316,.231,1]],1,88,114)
 const glass=mesh(shell,cabinGlass(),body);glass.renderOrder=5
 loft([[-1.33,.16,.72,.034,.89],[-1.19,.47,.77,.13,.86],[-.51,.562,.85,.323,.63],[.18,.603,.837,.404,.58],[.9,.569,.882,.361,.59],[1.51,.49,.856,.331,.73],[1.96,.307,.776,.143,.88],[2.15,.1,.699,.038,1]],3,48,62)
 loft([[1.63,.331,.27,.325,1],[2.4,.267,.308,.259,1],[5,.174,.404,.172,1],[6.68,.112,.465,.128,1],[6.99,.081,.476,.089,1]],2,36,35)
 box([0,-.644,-.46],[1.35,.17,3.27],black,6,.053)
 box([0,0,.37],[1.31,1.27,.138],navy,6,.07)
 box([0,.59,-.555],[1.28,.092,2.1],black,6)
 box([0,-.205,-1.835],[1.14,.422,.41],black,6,.08)
 for(let side of [-1,1]){
  const x=side*.355
  for(let z of [-1.04,-.08]){
   box([x,-.387,z],[.619,.16,.601],[.17,.102,.056],6,.065)
   box([x,-.039,z+.215],[.602,.75,.152],[.157,.101,.087],6,.078,[.102,0,0])
   box([x,.32,z+.255],[.38,.211,.125],black,6,.049)
  }
  for(let z of [-1.492,-.67,.318]){
   box([.792*side,.06,z],[.027,1.108,.034],paint,0,.008)
   for(let y of [-.446,.39])box([.793*side,y,z],[.031,.076,.087],steel,4)
  }
  for(let z of [-.792,.202,1.39])box([side*(z<.8?.81:.65),-.257,z],[.042,.035,.149],steel,4)
  for(let z of [-1.33,.679]){
   tube([[.415*side,-.61,z],[.692*side,-.833,z],[.868*side,-1.112,z],[.931*side,-1.365,z]],.049,navy)
   rod([.882*side,-1.264,z],[.94*side,-1.374,z],.061,steel)
   rod([.93*side,-1.357,z-.104],[.93*side,-1.357,z+.104],.062,black)
  }
  tube([[side*.91,-1.138,-2.324],[side*.928,-1.328,-2.049],[side*.931,-1.374,-1.54],[side*.931,-1.374,.547],[side*.931,-1.363,1.252]],.046,steel)
  tube([[side*.887,-1.11,-1.33],[side*1.043,-1.111,-1.32],[side*1.051,-1.11,.66],[side*.867,-1.11,.689]],.026,black)
  rod([.94*side,-1.425,-1.6],[.94*side,-1.421,1.11],.014,black)
  rod([side*.31,1.117,1.004],[side*.32,1.37,1.369],.134,steel,4,.146,19)
  rod([side*.32,1.366,1.363],[side*.324,1.386,1.393],.121,black,7,.124,19)
  box([side*.786,.387,4.87],[1.57,.087,.629],paint,0,.039,[.045,side*.091,0])
  box([side*1.55,.315,4.803],[.049,.297,.613],navy,0,.021,[.035,0,.054*side])
  ball([side*1.577,.437,4.735],[.046,.043,.071],side==1?[.013,.807,.259]:[1,.01,.002],9)
  for(let j=0;j<3;j++){
   let z=-.705+j*.532
   for(let k=0;k<8;k++)if(j!==1||k==0||k>5)ball([side*.795,.508-k*.129,z],[.009,.008,.009],steel)
  }
 }
 // Pilot helmet, visor, cuffs, shoulder harness and cyclic.
 ball([.35,-.087,-1.026],[.246,.366,.18],[.111,.142,.118],6)
 ball([.351,.296,-1.082],[.168,.186,.181],cream,0)
 ball([.348,.313,-1.167],[.169,.101,.135],black,4)
 for(let side of [-1,1]){
  ball([.345+side*.159,.255,-1.061],[.043,.089,.073],navy)
  tube([[.35+side*.17,.061,-1.007],[.35+side*.23,-.163,-1.173],[.35+side*.134,-.079,-1.425]],.063,[.154,.18,.142],6)
  tube([[.35+side*.17,.12,-.973],[.35+side*.134,.041,-1.145],[.35,-.251,-1.187]],.026,black)
  ball([.35+side*.134,-.071,-1.446],[.063,.059,.069],[.393,.236,.127],6)
 }
 rod([.38,-.565,-1.46],[.46,-.064,-1.446],.022,black)
 tube([[.511,.234,-1.085],[.491,.187,-1.204],[.414,.183,-1.254]],.01,black)
 // Main gearbox, control links and rotor head.
 rod([0,1.067,0],[0,1.272,0],.243,black,4,.201,20)
 rod([0,1.125,0],[0,1.834,0],.071,steel,4,.061,18)
 for(let y of [1.32,1.59,1.737,1.798])rod([0,y,0],[0,y+.045,0],.139,steel,4,.145,16)
 rod([-.453,1.78,0],[.453,1.78,0],.063,steel,11)
 for(let q=0;q<4;q++){
  let a=q*1.57
  rod([cos(a)*.215,1.157,sin(a)*.216],[cos(a)*.136,1.722,sin(a)*.136],.014,steel)
 }
 rod([0,.882,-1.18],[0,1.48,-1.719],.021,black,4,.006)
 rod([0,.933,1.836],[0,1.451,2.048],.016,black,4,.006)
 rod([0,-.642,-1.854],[0,-1.05,-2.88],.028,navy,4,.009)
 ball([.183,-.594,-2.06],[.102,.089,.108],[1,.772,.44],10)
 // Swept stabilizer, tail rotor gearbox and skid.
 const shape=new T.Shape()
 const outline=[[6.207,.367],[6.785,1.715],[7.156,1.715],[6.892,.488],[7.172,-.612],[6.87,-.612],[6.334,.232]]
 outline.forEach(([z,y],i)=>i?shape.lineTo(-z,y):shape.moveTo(-z,y));shape.closePath()
 add(new T.ExtrudeGeometry(shape,{depth:.052,bevelThickness:.014,bevelSize:.014,bevelSegments:3}),[-.026,0,0],paint,5,[0,PI/2,0])
 ball([0,1.756,7.033],[.047,.062,.059],[1,.004,.001],8)
 ball([0,.471,6.771],[.13,.14,.21],steel,4)
 rod([.029,.471,6.751],[-.266,.471,6.751],.046,steel)
 tube([[0,-.558,7.065],[0,-.703,7.336],[0,-.713,7.583]],.014,black)
 const all=mergeGeometries(bits)
 mesh(all,shader(coating,{extra:sealed,vert:`
 if(C.a==11.){
  float t=clock*41.73+.306;
  mat2 r=mat2(cos(t),-sin(t),sin(t),cos(t));
  L.xz=r*L.xz;
  vec3 norm=normal;
  norm.xz=r*norm.xz;
  N=mat3(modelMatrix)*norm;
  P=(modelMatrix*vec4(L,1.)).xyz;
 }`,prefix:'if(C.a==1.&&panes(L)<0.)discard;'}),body)
 const a=mesh(new T.PlaneGeometry(10.16,10.16),rotor(false),body)
 a.position.y=1.782;a.rotation.x=-PI/2;a.renderOrder=6
 const b=mesh(new T.PlaneGeometry(1.65,1.65),rotor(true),body)
 b.position.set(-.262,.471,6.751);b.rotation.y=PI/2;b.renderOrder=6
 for(let o of [a,b,glass])o.layers.set(1)
 return body
}
