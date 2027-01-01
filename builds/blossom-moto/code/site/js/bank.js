// THE BANK OF CLOUDS ROUND THE TEMPLE: heaps of round tops piled up against the cliff. It stands there from the first moment on and never moves away: the roofs are islands in it, he flies over it and lands.
// The block of numbers (assets/rock/bank.bin: r = distance to the surface, g = share of the sun, b = share of the sky) is made by tools/rock/bank.py. Here every pixel walks through it; noise frays the heaps. Colours and light are those of the sea of clouds in sky.js.
import * as T from 'three'
import {fxmat,val,V3} from './core.js'
import {SK} from './sky.js'
import {MeshoptDecoder as MD} from 'three/addons/libs/meshopt_decoder.module.js'
export async function bank(ctx) {
  const [f] = await Promise.all([fetch('./assets/rock/bank.bin'), MD.ready]), b = await f.arrayBuffer(), k = new DataView(b).getUint32(0, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, k))), [x,y,z] = j.n, d = new Uint8Array(x*y*z*4)
  MD.decodeVertexBuffer(d, x*y*z, 4, new Uint8Array(b, 4+k))
  const t = new T.Data3DTexture(d, x, y, z); t.format = T.RGBAFormat; t.type = T.UnsignedByteType; t.minFilter = t.magFilter = T.LinearFilter; t.wrapS = t.wrapT = t.wrapR = T.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true
  const g = new T.BoxGeometry(j.hi[0]-j.lo[0], j.hi[1]-j.lo[1], j.hi[2]-j.lo[2]); g.translate(...[0, 1, 2].map(i => (j.hi[i]+j.lo[i])/2))
  const uni = {tK:val(t), uB0:val(V3(...j.lo)), uB1:val(V3(...j.hi)), uBq:val(new T.Vector4(96, .27, 1, 1)), uBf:val(new T.Vector4(.022, 4.5, 0, 0)), uMood:SK.uMood, uLow:SK.uLow, uRoad:SK.uRoad, uRd2:SK.uRd2, uPa:SK.uPa, uSh:SK.uSh, uL1:SK.uL1, uL2:SK.uL2, uL3:SK.uL3, uL4:SK.uL4}   // uBq: steps, thickness per metre, how much is frayed, light. uBf: thin mist close over the clouds: per metre, how far it reaches
  const m = fxmat({name:'bank', uni, side:T.BackSide, decl:`precision highp sampler3D;uniform sampler3D tK;uniform vec3 uB0,uB1;uniform vec4 uBq,uBf,uRoad,uRd2,uPa,uL1,uL2,uL3,uL4;uniform float uMood,uLow,uSh;
// the same light as on the sea of clouds (sky.js): shadows of the high clouds, road of light below the sun
float sunny(vec2 p){vec2 s=normalize(uSun.xz),q=vec2(dot(p,vec2(-s.y,s.x)),dot(p,s))+uT*vec2(2.,3.);float n=textureLod(tN3,vec3(q/vec2(4200.,9500.),.19),0.).a*.68+textureLod(tN3,vec3(q/vec2(1500.,3100.),.57),0.).a*.32;return mix(uPa.x,1.,smoothstep(uPa.y,uPa.z,n));}
float sunRoad(vec3 d){vec2 s=normalize(uSun.xz),h=normalize(d.xz+1e-6);float c=dot(h,s);if(c<.8)return 0.;float a=asin(clamp(h.x*s.y-h.y*s.x,-1.,1.))*57.2958/mix(uRoad.y,uRoad.z,smoothstep(0.,.16,-d.y));return exp(-a*a)*smoothstep(-.156,-.045,d.y);}
float fr(vec3 p,float t){vec3 w=p+vec3(uT*.5,-uT*.25,uT*.3);float o=(textureLod(tN3,w/46.,0.).g-.47)*9.+(textureLod(tN3,w.zxy/17.,0.).g-.47)*3.4;if(t<170.)o+=(textureLod(tN3,w.yxz/6.3,0.).g-.47)*1.7*smoothstep(170.,90.,t);if(t<60.)o+=(textureLod(tN3,w.zyx/2.9,0.).g-.47)*1.1*smoothstep(60.,20.,t);return o*uBq.z;}
`, frag:`
vec3 rd=normalize(vP-uCam),iv=1./(rd+vec3(1e-6)),a_=(uB0-uCam)*iv,b_=(uB1-uCam)*iv,mn=min(a_,b_),mx=max(a_,b_);float t0=max(max(mn.x,mn.y),max(mn.z,.3)),t1=min(min(mx.x,mx.y),min(mx.z,zd));if(t1<=t0)discard;
vec3 iS=1./(uB1-uB0);const vec3 Ls=vec3(-.844,.225,-.487);float mu=dot(rd,uSun),j=ign(gl_FragCoord.xy),mp=max(mu,0.),gw=pow(mp,7.),ph=.62+.5*(min(hg(mu,.72)*3.2,2.2)+.5*hg(mu,.3)*12.56*.3);
float Mo=uLow*.75+uMood*.25,rk=sunRoad(rd)*uRoad.x;
vec3 sC=mix(uL1.rgb,uL2.rgb,gw)*mix(.55,1.,smoothstep(-.1,.75,mu)),aT=uL3.rgb*mix(vec3(1.),vec3(1.2,1.06,1.),gw),aB=uL4.rgb,s2=dot(sC,vec3(.3,.6,.1))*mix(vec3(.55,.68,1.10),vec3(.56,.60,.86),Mo);
vec3 fM=(sC*.17*ph+aT*.95+s2*.05)*uBq.w;float Tr=1.,t=t0;vec3 L=vec3(0.);
for(float i=0.;i<uBq.x;i++){if(t>=t1||Tr<.012)break;vec3 p=uCam+rd*t;vec4 q=textureLod(tK,(p-uB0)*iS,0.);float s=(q.r-.5)*24.,fine=max(uFm>.5?.45:.62,t*(uFm>.5?.0075:.0105));
 float st=(s<-7.?max(fine,(-s-6.)*.8):0.),fq=min(min(p.x-uB0.x,uB1.x-p.x),min(p.z-uB0.z,uB1.z-p.z)),hz=smoothstep(-uBf.y,-1.,s)*smoothstep(0.,6.,min(uB1.y-p.y,fq));if(s<-7.){if(hz>0.){float e=exp(-uBf.x*hz*hz*min(st,zd-t));L+=Tr*fM*(1.-e);Tr*=e;}t+=st*(.75+.5*fract(j+i*.618034));continue;}
 float soft=mix(1.3,3.2,smoothstep(20.,160.,t)),e=s+1.+fr(p,t)-15.*smoothstep(16.,0.,fq)-14.*smoothstep(27.,10.,distance(p.xz,vec2(94.,-332.))),de=smoothstep(0.,soft,e),dt=fine*mix(1.6,1.,de)*(1.+(1.-Tr)*1.4);
 if(de>.004){de*=smoothstep(0.,2.5,zd-t);float o2=smoothstep(0.,soft,(textureLod(tK,(p+Ls*2.2-uB0)*iS,0.).r-.5)*24.+fr(p+Ls*2.2,uFm>.5?t:200.))*3.+smoothstep(0.,soft,(textureLod(tK,(p+Ls*6.5-uB0)*iS,0.).r-.5)*24.+fr(p+Ls*6.5,200.))*6.;
  float g=max(q.g,.0008)*exp(-o2*(.055+uBf.z)),T1=pow(g,2.3)*1.15,T2=pow(g,.7),T3=pow(g,.3),ao=q.b*mix(1.,exp(-o2*(.03+uBf.w)),.6),sg=de*uBq.y,pw=1.-.35*exp(-sg*12.);
  float su=sunny(p.xz),qr=rk*mix(1.,su,uRoad.w);vec3 S=sC*T1*ph*pw*su;S/=1.+uSh*max(S.r,S.g);S=(S*(1.+uRd2.x*qr*vec3(1.12,.98,.70)*T2)+s2*mix(1.,su,.5)*(T2*.10+T3*.02)*.9+mix(aB,aT,ao)*(.25+.75*ao)*(1.+uRd2.y*rk*vec3(1.35,.95,.62)))*uBq.w;float ee=exp(-sg*min(dt,t1-t));L+=Tr*S*(1.-ee);Tr*=ee;}
 else{float e=exp(-uBf.x*hz*hz*dt);L+=Tr*fM*(1.-e);Tr*=e;}
 t+=dt*(.75+.5*fract(j+i*.618034));}
col=vec4(L,1.-Tr);`})
  m.depthTest = false; const q = new T.Mesh(g, m); q.renderOrder = 3; q.frustumCulled = true
  return {mesh:q, uni, update(r) { q.visible = r.s < 640; const Q = ctx.film ? 4 : ctx.P.Q ?? 2; uni.uBq.value.x = [24, 32, 42, 56, 130][Q] }}
}
