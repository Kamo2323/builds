import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X} from './path.js'
export function water(){
 const mat=shader(`
 vec2 p=P.xz;
 vec2 tides=vec2(sin(p.x*.109+3.1*cos(p.y*.079)),sin(.194*p.y+.627*sin(p.x*.31)));
 float dist=length(cameraPosition-P);
 vec2 delta=p-heliPos.xz;
 float height=max(0.,heliPos.y-P.y);
 float influence=1.-smoothstep(4.,24.,height);
 float off=length(delta*vec2(1.,.55));
 float rad=length(delta*vec2(1.,.72));
 float wash=influence*(1.-smoothstep(3.,11.,off));
 float s=P.y>26.?1.:0.,ice=smoothstep(628.,861.,-P.z)*(1.-smoothstep(114.,163.,P.x));
 float turbulence=1.+C.b*1.82;
 vec3 patch01=fnoise(p*.018);
 float inland=smoothstep(394.,513.,-P.z)*(1.-smoothstep(83.,142.,P.x));
 vec2 invScale=s>.5?1./vec2(204.,258.):1./vec2(422.,720.);
 vec2 shoreUv=(vec2(p.x,-p.y)-(s>.5?vec2(-62.,76.):vec2(28.,530.)))*invScale+.5;
 float nearRock=0.,shoal=0.;
 if(max(abs(shoreUv.x-.5),abs(shoreUv.y-.5))<.493){
  float j=hash(floor(p*5.))*6.28;
  float zd=s>.5?texture(streamMap,shoreUv).x:texture(shoreMap,shoreUv).x;
  shoal=1.-smoothstep(.552,.882,zd);
  float span=mix(.346,1.,(1.-s)*(1.-inland));
  for(int i=0;i<11;i++){
   float rad=(float(i)*.503+.164)*span;
   float a=2.39996*float(i)+j;
   vec2 off=vec2(sin(a),cos(a))*rad*invScale;
   float dep=s>.5?texture(streamMap,shoreUv+off).x:texture(shoreMap,shoreUv+off).x;
   nearRock+=(1.-smoothstep(.513,.614,dep))*(1.-rad*.113);
  }
  nearRock=clamp(nearRock*.201,0.,1.);
 }
 vec2 bend=vec2(.48,-.77)*noise(p*.012)+.34*patch01.gb;
 vec2 flow=vec2(-.051,.37)*clock*s+bend;
 vec2 drift=fnoise(p*.0087+vec2(.11,.41)).gb;
 vec2 warp=vec2(sin(p.x*.122-p.y*.103),cos(p.y*.117+p.x*.156))*.29+1.53*drift;
 flow+=warp;
 vec2 a=(fnoise((p+flow)*vec2(.037,.135)+clock*.034).rg-.5);
 vec2 b=(fnoise(p*vec2(.192,.281)-clock*.056+flow*.67).gb-.5);
 b=mix(b,fnoise(mat2(.62,.78,-.78,.62)*p*vec2(.152,.236)+clock*.048+warp*.412).rb-.5,.49);
 vec2 c=(fnoise(mat2(.79,.613,-.613,.79)*p*vec2(.469,.721)+flow*.75+clock*.081).rb-.5);
 c+=.4*(fnoise(p*.21+clock*.053).gb-.5);
 float blue=(1.-s)*(1.-inland);
 float wavePhase=dot(p,vec2(.24,-.41))+2.18*clock+.43*tides.x;
 float wavePhase2=dot(p,vec2(.38,.57))+.58*noise(p*.019)*4.+clock*2.64;
 vec2 fronts=fnoise(p*.012+.008*clock).gb-.5;
 vec2 wind=vec2(.18,-.411)*cos(wavePhase+5.23*fronts.x+.63*warp.y)+vec2(.37,.45)*cos(wavePhase2+6.97*fronts.y);
 vec2 chop=fnoise(p*vec2(.085,.29)+vec2(-.04,.23)*clock+drift+.26*tides).gr-.5;
 vec2 ripple=a*.149+b*.088+c*.061+blue*(wind*.058+chop*.229);
 ripple+=blue*(fnoise(p*.044+warp*.74+.231*tides).rg-.5)*.167;
 ripple+=blue*.088*(fnoise(p*.00457+.024*tides).gr-.5);
 ripple+=vec2(.019,.01)*sin(dot(p,vec2(.79,2.38))+clock*2.7+patch01.y*4.8);
 ripple*=mix(1.54,.772,s)*turbulence;
 ripple+=wash*(.113*normalize(delta+.0001)*sin(rad*6.9-clock*26.+patch01.x*15.+a.y*2.8)+.585*c+.327*b);
 ripple=mix(ripple,.023*(a+b+c)+vec2(.013*patch01.y),ice);
 n=normalize(vec3(ripple.x,1.,ripple.y));
 float sh=PCF(P+.093*n);
 vec4 proj=(s>.5?riverM:reflectM)*vec4(P,1.);
 vec2 r=proj.xy/proj.w*.5+.5;
 vec2 q=r+vec2(ripple.x,-ripple.y)*(.24+.08*s)*smoothstep(0.,.11,min(min(r.y,r.x),min(1.-r.x,1.-r.y)));
 vec3 ref=s>.5?texture(riverRefl,q).rgb:texture(reflection,q).rgb;
 float fissures=0.;
 if(ice>.01){
  vec2 grid=p*.087+(.41*patch01.rg+.053*b);
  vec2 fl=floor(grid);
  float d1=9.,d2=9.;
  for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
   vec2 k=fl+vec2(i,j);
   float dis=length(k+vec2(hash(k),hash(k+23.1))-grid);
   if(dis<d1){d2=d1;d1=dis;}else d2=min(d2,dis);
  }
  fissures=ice*(1.-smoothstep(.002,.016,d2-d1))*(.18+.82*patch01.x);
 }
 float fresnel=.076+.91*powp(1.-sat(dot(v,n)),4.68);
 float glint=sat(dot(reflect(-v,n),sun));
 float glitter=(.89*powp(glint,2140.)+.061*powp(glint,257.))*sh;
 vec3 deep=mix(vec3(.002,.035,.064),vec3(.007,.046,.039),s);
 vec3 light=mix(vec3(.009,.139,.161),vec3(.044,.193,.149),s);
 vec3 body=mix(deep,light,smoothstep(.19,.872,patch01.x*.373+C.r*.913+nearRock*.67));
 body=mix(body,vec3(.011,.072,.077),inland*.97);
 vec3 bed=texture(mossMap,p*.37+ripple*.37).rgb;
 body=mix(body,bed*bed*vec3(.397,.577,.54)+vec3(.004,.036,.053),shoal*.93);
 float foam=smoothstep(.52,.941,b.x+.38*c.x+patch01.b*.235+wash*.49+C.b*.583+C.g*.42);
 float sea=1.-s;
 float whitecaps=smoothstep(.428,.734,c.g*.31+a.r*.7+b.x*.53+patch01.g*.203);
 foam+=sea*whitecaps*.21;
 foam+=sea*C.b*.27*(.59+patch01.x);
 float coast=nearRock*(.28+smoothstep(.347,.78,.29+b.r*.64+c.g*.41+patch01.x*.74));
 float surge=sin(nearRock*7.-clock*2.1+patch01.x*7.7+b.x*2.87);
 float boil=smoothstep(.22,.62,patch01.g*.55+a.g*.83+b.x*.52+surge*.213);
 foam=sat(foam+coast*(.21+.53*boil)*(.41+.59*blue));
 foam+=.25*shoal*boil*(.55+patch01.x);
 float wakeRing=exp(-sq((length((delta-vec2(0.,2.8))*vec2(1.,.72))-5.1+patch01.x+b.x*1.1+.36*sin(rad*3.-clock*7.))*.94));
 wakeRing*=.62+.52*patch01.g+.584*c.y;
 foam=sat(foam+influence*wakeRing*(.095+.514*boil));
 fresnel*=1.-.73*foam;
 fresnel*=1.-shoal*.37;
 body=mix(body,vec3(.68,.772,.794),foam);
 vec3 diff=body*(.58*skyLight+(.155+.69*sh)*key*max(0.,dot(n,sun)));
 float farSea=blue*smoothstep(125.,442.,dist);
 ref=mix(ref,mix(vec3(.007,.088,.126),mist*.479,smoothstep(333.,2550.,dist)),farSea*.856);
 col=mix(diff,ref,mix(fresnel,.48,ice))+key*glitter*18.;
 col=mix(col,vec3(.003,.075,.103)+.035*mist+.237*key*glitter,farSea*.422);
 col=mix(col,mist,blue*smoothstep(920.,2870.,dist)*.77);
 vec2 vessel=vec2(136.+(clock-4.3)*13.,-316.+(clock-4.3)*5.5);
 vec2 rel=p-vessel;
 vec2 line=vec2(dot(rel,vec2(-.921,-.389)),dot(rel,vec2(-.389,.921)));
 float spread=.9+.21*max(0.,line.x);
 float trail=exp(-sq((abs(line.y)-spread+.81*patch01.b+1.24*a.x)/(1.+.037*max(.0,line.x))));
 float center=exp(-sq(line.y/(spread*.53)));
 float churn=.78*smoothstep(-3.,2.,line.x)*(1.-smoothstep(8.,89.,line.x))*(trail+.56*center)*(.24+patch01.x+b.g*.73+c.r*.41);
 col=mix(col,vec3(.602,.741,.754)*skyLight+key*.352,sat(churn));
 col+=wash*.055*skyLight;
 col+=skyLight*influence*wakeRing*(.083+.31*boil);
 vec2 cone=delta-vec2(0.,-.49*height-1.42);
 float beam=exp(-dot(cone*vec2(1.,.635),cone*vec2(1.,.635))/(height*.899+1.4));
 col+=vec3(1.,.812,.68)*night*(beam*.786)/(1.+height*.048);
 col+=vec3(1.,.031,.003)*night*beacon*exp(-length(delta-vec2(0.,5.))*.63)*.368;
 col+=ice*(.043+fissures*.813+smoothstep(.588,.875,patch01.b+b.r*.21)*.33)*skyLight;
 col+=lightning*ice*.012;
 col=mix(col,aerial(col,P),.62);
 `,{extra:'uniform sampler2D reflection,riverRefl,shoreMap,streamMap,mossMap;uniform mat4 riverM;',vert:`
 if(P.y<.5&&P.x>-179.){
  float blue=(1.-smoothstep(372.,465.,-P.z)*(1.-smoothstep(63.,166.,P.x)));
  P.y+=blue*(.114*sin(dot(P.xz,vec2(.24,-.41))+2.18*clock)+.081*sin(dot(P.xz,vec2(.38,.57))+clock*2.64));
 }
 P.y+=(1.-smoothstep(620.,845.,-P.z))*(.027*sin(P.z*1.37+clock*2.+P.x*.41)+.018*cos(P.x*2.2+clock*3.1+P.z*.7));
 `})
 let B=new Batch()
 B.grid(100,475,(u,v)=>{
  let s=mix(-99,lip,v),x=(u-.5)*(45.-17.*S(188,202,s))
  let bank=S(width(s)-6,width(s)+2,abs(x))
  B.vertex([X(s)+x,top,-s],u,v,[bank,bank,S(lip-17,lip+4,s),1])
 })
 B.draw(mat).layers.set(2)
 const ocean=new Batch()
 ocean.grid(80,80,(u,v)=>ocean.vertex([mix(-2960,2960,u),-1.6,mix(2310,-3030,v)],u,v,[.09,0,0,1]))
 ocean.draw(mat).layers.set(2)
 for(let j=0;j<12;j++){
  const g=new Batch()
  g.grid(232,88,(u,v)=>{
   const s=163+(v+j)*92
   const x=(u-.5)*291*(1.+3.6*(2*u-1)**6)
   let dx=abs(x-X(s)),far=S(778,925,s),span=mix(13.5+2*cos(s*.11),157,far)
   const shelf=mix(.163+.487*(1-S(17,134,abs(x+9))),S(span-11,span+1,dx),S(406,474,s))
   const rocks=S(23,39,dx)*S(395,440,s)*(1-S(443,485,s))
   const falls=S(24,7,Math.hypot((s-225)*1.3,max(0,dx-16)))
   const spill=S(22,4,Math.hypot(x+22,max(0,abs(s-312)-32)))
   const y=0
   g.vertex([x,y,-s],u,v,[shelf*(1-S(109,186,x)),shelf*.282*(1-S(109,186,x)),max(falls,spill,rocks*.74),1])
  })
  g.draw(mat).layers.set(2)
 }
}
