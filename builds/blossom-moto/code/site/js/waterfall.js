// THE WATERFALL (picture 05). Water that falls is a volume: every pixel marches through the curtain and through the spray. Pure functions of time.
// Frame of the fall: x = metres along the wall (+ = further along the ride), d = metres below the lip, z = metres in front of the wall.
// A parcel that left the lip tau seconds ago is d(tau) deep (gravity and drag of the air). The picture of the water (assets/water/strands, made by tools/water/strands.py) is laid over x and "time of birth" t - tau: so it accelerates, stretches and breaks up by itself.
import * as T from 'three'
import {fxmat,val,V3} from './core.js'
import * as K from './track.js'
import {REAL} from './look.js'
const C = K.FALLS
export function frame() {   // place of the fall: FALLS in track.js, W = along its wall northwards, N = away from the wall
  const p = V3(C.at[0], C.lip, C.at[1]), i = C.way.findIndex(q => Math.hypot(q[0]-C.at[0], q[1]-C.at[1]) < 1), a = C.way[i-1], b = C.way[i+1], W = V3(b[0]-a[0], 0, b[1]-a[1]).normalize(), N = V3(W.z, 0, -W.x)
  return {p, W, N, w:C.w, H:p.y-K.CLOUD_Y}
}
export const FALL = `
uniform sampler2D tW;uniform vec3 uFP,uFW,uFN;uniform vec4 uFq;   // uFq: width, steps of the curtain, steps of the mist, height
const float VT=31.,D0=.35;
float tauV(float d,float v){float e=exp(9.81*(d+D0)/(v*v));return v/9.81*log(e+sqrt(e*e-1.));}
vec3 toF(vec3 w){vec3 q=w-uFP;return vec3(dot(q,uFW),-q.y,dot(q,uFN));}
vec3 dirF(vec3 d){return vec3(dot(d,uFW),-d.y,dot(d,uFN));}
float fade(){return smoothstep(600.,520.,distance(uCam,uFP-vec3(0.,20.,0.)));}   // there from the start, hidden behind the gates
`
const SUNW = `
// sunlight inside white water and mist: it is scattered many times and mixes with the pink sky, so it is paler than on stone
${REAL ? `vec3 sunW(float y,float k){return dot(sunAt(y),vec3(.3,.6,.1))*vec3(1.14,1.,.82);}   // look b: cream, never pink
vec3 skyW(vec3 c){return dot(c,vec3(.3,.6,.1))*vec3(.72,.97,1.42);}   // light of the sky inside white water: blue grey` : 'vec3 sunW(float y,float k){vec3 s=sunAt(y);return mix(s,dot(s,vec3(.3,.6,.1))*vec3(1.17,.99,.79),k);}'}
`
export async function build(ctx) {
  const {tex} = ctx, F = frame(), g = new T.Group, tW = await tex('water/strands'), uni = {tW:val(tW), uFP:val(F.p), uFW:val(F.W), uFN:val(F.N), uCv:val(V3()), uTv:val(new T.Vector4(1.55,1.,.085,21)), uTx:val(new T.Vector4(1,1.75,.87,.76)), uFq:val(new T.Vector4(F.w, ctx.film ? 30 : 22, ctx.film ? 22 : 14, 55))}
  const box = (x0,x1,d0,d1,z0,z1) => { const b = new T.BoxGeometry(x1-x0, d1-d0, z1-z0); b.translate((x0+x1)/2, -(d0+d1)/2, (z0+z1)/2); const m = new T.Matrix4().makeBasis(F.W, V3(0, 1, 0), F.N).setPosition(F.p); b.applyMatrix4(m); return b }
  const inner = V3().crossVectors(F.W, V3(0, 1, 0)).dot(F.N) > 0 ? T.BackSide : T.FrontSide        // the far faces of the box, also when the camera is inside
  const RAY = `vec3 rd=normalize(vP-uCam),o=toF(uCam),d=dirF(rd);vec3 iv=1./(d+vec3(1e-6)),a=(B0-o)*iv,b=(B1-o)*iv,mn=min(a,b),mx=max(a,b);float t0=max(max(mn.x,mn.y),max(mn.z,.05)),t1=min(min(mx.x,mx.y),min(mx.z,zd));float fd=fade();if(t1<=t0||fd<=0.)discard;`
  // ---- the curtain
  const cb = [[-15, -.8, -2.2], [15, F.H+8, 13]], v3 = a => `vec3(${a.map(x => x.toFixed(2)).join(',')})`
  const curtain = fxmat({name:'fall', uni, side:inner, decl:FALL+SUNW+`
const vec3 B0=${v3(cb[0])},B1=${v3(cb[1])};
// thickness of the water at x. At the lip it is one sheet. Ledges in the rock tear it apart: a heavy strand in the middle, two smaller ones beside it, a thin one at the edge, torn veils and wet dark rock between them
uniform vec4 uTx;
float bd(float c,float a,float w){float q=abs(c-a)/w;return exp(-pow(q,2.6));}
float mass(float x,float d){float s=sat(d/60.),c=(x+.3-1.0*s)/uTx.z,k=smoothstep(3.,17.,d);float top=exp(-pow(abs(c)/mix(4.3,5.6,s),4.2));
 float w1=.35*sin(d*.11+.6),w2=.5*sin(d*.085+2.1),w3=.45*sin(d*.10+4.);
 float m=bd(c,-1.3+w1-.6*s,1.45+1.35*s)+.92*bd(c,3.2+w2+.8*s,.72+1.0*s)*smoothstep(2.,9.,d)+.80*bd(c,-4.5+w3-1.5*s,.55+.95*s)*smoothstep(9.,19.,d)+.60*bd(c,6.3+w1+1.3*s,.34+.6*s)*smoothstep(13.,26.,d);
 float veil=.20*exp(-pow(abs(c)/(5.0+3.6*s),3.))*(.35+.65*s);
 return mix(top,min(1.,max(m,veil)),k);}
// where the water strikes a ledge it jumps away from the wall
float ledge(float x,float d){float a=exp(-pow((x-3.4)/1.6,2.))*exp(-pow((d-8.5)/2.2,2.)),b=exp(-pow((x+5.0)/1.5,2.))*exp(-pow((d-18.5)/2.6,2.)),c=exp(-pow((x+1.2)/2.2,2.))*exp(-pow((d-25.)/3.,2.));return 1.1*a+1.2*b+.9*c;}
// density at p (frame of the fall), l = blur
float vs(float x){return .085*sin(x*4.3+1.)+.055*sin(x*9.7+.4)+.035*sin(x*19.3+2.)+.10*sin(x*1.37);}   // every thread left the lip a little earlier or later than its neighbour: no bars across the water
float gx,gt;   // where this water left the lip and when, of the last call
float water(vec3 p,float l){
 float d=max(p.y,-D0+.01),ta=tauV(d,VT),s=sat(d/85.),ss=sqrt(s);float x=p.x+sin(uT*.31+ta*.9)*.4*s+sin(uT*.17-ta*.5+2.)*.6*s;
 gx=x+p.z*.12;float vx=vs(gx)*smoothstep(1.,9.,d);gt=ta+vx;float zc=.4+3.6*(1.-exp(-ta*.5))+1.8*sat(1.-x*x/50.)*sat(d/14.);
 vec4 q=textureLod(tW,vec2(x*.05+p.z*.008,(uT-gt)*.3125),l),r=textureLod(tW,vec2(x*.037+.37-p.z*.006,(uT-tauV(d,23.)-vx)*.23+.4),l+.3);
 float a=smoothstep(2.,18.,d),b=smoothstep(26.,85.,d);float n=mix(mix(q.r*1.25,q.g,a),q.b*.85,b*.75)*.6+mix(mix(r.r*1.2,r.g,a),r.b*.9,b*.8)*.5;n+=(q.a+r.a-.5)*.24*a;
 float m=mass(x,d),th=.30+1.7*s,lip=smoothstep(5.5,.3,d);zc+=ledge(x,d)*1.3;n=mix(n,.55+.25*q.r+.12*r.b,lip*.8);
 float zd=p.z-zc-(n-.4)*mix(.9,3.2,ss);zd=zd<0.?zd*(1.-.86*smoothstep(1.4,.0,d)):zd*(1.+1.5*lip);float zz=zd/th;                 // at the lip the sheet reaches back over the edge
 float core=smoothstep(.72,1.75,n*1.45*smoothstep(.02,.45,m)+m*.92)+m*m*m*.05*n+.065*sat(m*3.)*(.25+n)*smoothstep(3.,30.,d);float up=p.y+.10*sin(p.x*1.3+uT*.8)+.07*sin(p.x*2.9-uT*1.1)-.25*q.r-.18*sat(p.z+.3)*0.;return core*exp(-zz*zz)*smoothstep(51.,35.,d+5.*q.g)*smoothstep(14.8,10.5,abs(p.x))*mix(6.5,2.0,ss)*smoothstep(-.35,.45,up);}
`, frag:RAY+`
float n=uFq.y,dt=(t1-t0)/n,jt=ign(gl_FragCoord.xy),t=t0+dt*jt,Tr=1.;vec3 L=vec3(0.),sd=normalize(dirF(uSun)+vec3(0.,0.,.62)),hd=normalize(vec3(sd.x,0.,sd.z));
float mu=dot(rd,uSun),ph=.62+1.5*hg(mu,.6)*4.;vec3 su=sunW(uFP.y,.5)*.66,a0=irr(normalize(uFN+vec3(0.,.8,0.)))*vec3(.94,1.,1.08)*1.5,a1=irr(normalize(uFN*.6+vec3(0.,-1.,0.)))*vec3(.94,1.,1.08)*1.3;
${REAL ? 'a0=skyW(a0)*1.15;a1=skyW(a1)*1.15;su*=1.65;' : 'a0=mix(a0,vec3(dot(a0,vec3(.3,.6,.1)))*vec3(1.02,.99,1.10),.5);a1=mix(a1,vec3(dot(a1,vec3(.3,.6,.1)))*vec3(1.02,.99,1.10),.5);'}
for(float i=0.;i<n;i++,t+=dt){vec3 p=o+d*t;float de=water(p,0.);if(de<.01)continue;
 vec4 h=textureLod(tW,vec2(gx*.140+.31,(uT-gt)*.62),0.),k=textureLod(tW,vec2(gx*.31+.13,(uT-gt)*1.05+.5),0.);float ag=smoothstep(3.,22.,p.y),fi=mix(h.r*1.25+k.r*.45,h.g+k.g*.45,ag)*.72+h.a*.10;   // fine threads of water inside the big strands
 {vec4 k2=textureLod(tW,vec2(gx*.62+.57,(uT-gt)*1.7+.2),0.);fi=fi*.78+.34*mix(k2.r,k2.g,ag)*mix(1.,.5,ag);}fi=mix(.42,fi,uTx.x);de*=.22+1.9*fi;
 float f=water(p+sd*.4,1.)*.7+water(p+sd*1.2,1.6)*1.1,g=uFm>.5?water(p+sd*2.6,2.6)*1.8+water(p+sd*5.,4.)*3.:f*1.9;vec3 w=uCam+rd*t;float s=shad1(w+uFN*.6+vec3(0.,(fract(jt+i*.618)-.5)*7.,0.));
 float ms=.72*exp(-(f+g)*.75)+.26*exp(-(f+g)*.2)+.06*exp(-(f+g)*.05),occ=.13+.47*exp(-f*.8)+.30*exp(-g*.3);
 ms*=mix(.16,2.1,smoothstep(-4.5,6.5,p.x));occ*=mix(.56,.90,smoothstep(-6.,5.,p.x));float ab=1.-exp(-de*dt);vec3 S=(.05+1.75*fi*sqrt(fi))*(su*s*ms*ph+mix(a1,a0,.6)*occ);L+=Tr*ab*S;Tr*=1.-ab;if(Tr<.015)break;}
{float ts=mix(t0,t1,.5),ta=0.;vec3 q=vec3(0.);for(int i=0;i<3;i++){q=o+d*ts;ta=tauV(max(q.y,0.),VT);ts=clamp((1.1+3.6*(1.-exp(-ta*.5))-o.z)/min(d.z,-1e-3),t0,t1);}q=o+d*ts;ta=tauV(max(q.y,0.),VT);   // sharp threads on the front of the water, laid on the sheet itself
 float s_=sat(q.y/85.),ag=smoothstep(3.,24.,q.y),x=q.x+sin(uT*.31+ta*.9)*.4*s_+sin(uT*.17-ta*.5+2.)*.6*s_+q.z*.12,v=uT-ta-vs(x)*smoothstep(1.,9.,q.y);
 vec4 a=textureLod(tW,vec2(x*.05,v*.3125),0.),b=textureLod(tW,vec2(x*.125+.31,v*.60),0.),c=textureLod(tW,vec2(x*.27+.13,v*1.15+.5),0.);float th=.40*mix(a.r,a.g,ag)+.36*mix(b.r,b.g,ag)+.30*mix(c.r,c.g,ag)+.12*b.a;th=smoothstep(.10,.66,th);
 float k=uTx.w;L*=mix(1.,.27+1.06*th,k);Tr=mix(Tr,1.-(1.-Tr)*mix(mix(.84,.42,smoothstep(.25,.95,s_)),1.,th),k);L*=mix(vec3(1.),vec3(.60,.64,.70),smoothstep(1.5,-6.5,q.x)*smoothstep(.0,.5,s_));}
col=vec4(L,1.-Tr)*fd;`})
  curtain.depthTest = false
  const m1 = new T.Mesh(box(cb[0][0], cb[1][0], cb[0][1], cb[1][1], cb[0][2], cb[1][2]), curtain); m1.renderOrder = 1; m1.frustumCulled = true
  // ---- spray that climbs out of the clouds and drifts to the ride
  const mb = [[-40, 6, -.5], [34, F.H+16, 52]]
  const mist = fxmat({name:'spray', uni, side:inner, decl:FALL+SUNW+`
const vec3 B0=${v3(mb[0])},B1=${v3(mb[1])};
uniform vec4 uTv;
float spray(vec3 p,bool det){float h=uFq.w-p.y,hh=max(h,0.);   // h = height above the foot. Thickest within one and a half widths of the line where the water strikes, lower to both sides, leaning a little with the wind
 float xc=p.x-1.-hh*.10,dx=max(0.,xc>0.?(xc-6.)*1.7:(-xc-6.5)*1.0),dz=max(0.,p.z-9.),q2=dx*dx+dz*dz*2.1,Hs=uTv.w*(.26+.74*exp(-q2/130.));
 float e=exp(-pow(hh/Hs,2.2))*exp(-q2/mix(420.,760.,smoothstep(9.,-4.,hh)))*mix(1.,.34,smoothstep(9.5,1.,abs(xc))*smoothstep(3.,16.,hh));   // thinner in front of the water: one sees it fall into the glow
 float ax=abs(p.x-.6)-5.2-.02*p.y,sk=.42*exp(-ax*ax/(9.+.26*p.y))*exp(-pow((p.z-3.5-.02*p.y)/(3.+.06*p.y),2.))*smoothstep(8.,58.,p.y);   // skirt of fine spray beside the curtain: no bare rock between water and mist
 if(max(e,sk)<.012)return 0.;
 vec3 q=vec3(p.x+hh*.22-uT*1.6,p.y*.9+uT*3.4,p.z+hh*.20-uT*2.4);vec3 wp=textureLod(tN3,q*.0130+vec3(0.,uT*.006,0.),0.).agr-.5;q+=wp*${REAL ? '4.5' : '9.'};
 float n=textureLod(tN3,q*.0190,0.).r*.34+textureLod(tN3,q*.0370+.3,0.).g*.46+.10;if(det)n+=${REAL ? '.44*(textureLod(tN3,q*.071+vec3(0.,uT*.03,0.),0.).g-.5)+.26*(textureLod(tN3,q.zxy*.15+vec3(0.,uT*.05,0.),0.).g-.5)+.14*(textureLod(tN3,q.yzx*.34,0.).g-.5)' : '.30*(textureLod(tN3,q*.071+vec3(0.,uT*.03,0.),0.).g-.5)+.13*(textureLod(tN3,q*.17,0.).b-.5)'};
 n=(n-.5)*2.1+.5;float cov=sat(e*uTv.x)+1e-3,dd=smoothstep(1.-cov*.98,1.-cov*.98+mix(.62,.34,uTv.y),n+.10)*smoothstep(0.,.35,cov);   // rolling heads of 2 to 6 m, whole at the foot, open towards the edge
 float hz=e*e*.5+sk*(.3+2.2*n*n);
 ${REAL ? 'dd*=mix(.30,1.,smoothstep(.06,.60,e));' : ''}return (dd*.95+hz*.16+uTv.y*.42*e*smoothstep(16.,-2.,h)*(.6+.8*n))*smoothstep(-1.,3.,p.z)*smoothstep(52.,34.,p.z)*smoothstep(34.,22.,p.x)*smoothstep(-40.,-20.,p.x)*smoothstep(-16.,0.,h)*smoothstep(B0.y,B0.y+14.,p.y);}
`, frag:RAY+`
float n=uFm>.5?uFq.z:min(uFq.z,ceil((t1-t0)*.42)+2.),dt=(t1-t0)/n,jt=ign(gl_FragCoord.xy+17.),t=t0+dt*jt,Tr=1.;vec3 L=vec3(0.),sd=dirF(uSun);float mu=dot(rd,uSun),ph=(.7*hg(mu,.6)+.3*hg(mu,-.15))*12.57*.7+.25;float far_=smoothstep(90.,160.,distance(uCam.xz,uFP.xz));vec3 su=sunW(uFP.y-60.,.72)*1.12*mix(1.,.60,far_),am=irr(vec3(0.,1.,0.))*vec3(.80,1.,1.12)*.85+irr(vec3(0.,-1.,0.))*.18;${REAL ? 'am=skyW(am)*1.10;su*=2.35;' : 'am=mix(am,vec3(dot(am,vec3(.3,.6,.1)))*vec3(1.05,.95,1.20),.75);'}
for(float i=0.;i<n;i++,t+=dt){vec3 p=o+d*t;float de=spray(p,true)*uTv.z*mix(1.,.42,far_);if(de<.0003)continue;vec3 w=uCam+rd*t;float od=(spray(p+sd*1.6,uFm>.5)*2.6+spray(p+sd*5.5,false)*6.)*mix(${REAL ? '.26,.30' : '.15,.24'},far_),s=mix(${REAL ? '.03,.10' : '.10,.26'},smoothstep(-8.,6.,p.x));vec3 jw=vec3(fract(jt+i*.618),fract(jt*7.3+i*.755),fract(jt*3.7+i*.57))-.5;s+=(1.-s)*(.5*shad1(w+jw*9.)+.5*shad1(w-jw.zxy*15.+vec3(0.,3.,0.)));
 float ab=1.-exp(-de*dt);vec3 S=su*s*ph*mix(.50,1.,smoothstep(2.,46.,uFq.w-p.y))*${REAL ? '' : 'vec3(1.05,.97,.96)*'}(1.95*exp(-od*2.6)+.20*exp(-od*.5)+.02)*1.25+am*1.0*(.26+.74*exp(-od*.9));L+=Tr*ab*S;Tr*=1.-ab;if(Tr<.02)break;}
col=vec4(L,1.-Tr)*fd;`})
  mist.depthTest = false
  const m2 = new T.Mesh(box(mb[0][0], mb[1][0], mb[0][1], mb[1][1], mb[0][2], mb[1][2]), mist); m2.renderOrder = 2
  // ---- single drops: fine grain that glitters in the sun, around the curtain and in the spray
  const ND = 14000, gd = new T.InstancedBufferGeometry; { let sd = 99; const h = () => (sd = (sd*16807)%2147483647)/2147483647, A = new Float32Array(ND*4), B = new Float32Array(ND*4); for (let i = 0;i < ND*4;i++) { A[i] = h(); B[i] = h() }
    gd.setAttribute('position', new T.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0], 3)); gd.setAttribute('normal', new T.Float32BufferAttribute([0,0,1,0,0,1,0,0,1,0,0,1], 3)); gd.setAttribute('uv', new T.Float32BufferAttribute([0,0,1,0,1,1,0,1], 2)); gd.setIndex([0,1,2,0,2,3]); gd.setAttribute('aA', new T.InstancedBufferAttribute(A, 4)); gd.setAttribute('aB', new T.InstancedBufferAttribute(B, 4)); gd.boundingSphere = new T.Sphere(F.p, 160) }
  const drop = fxmat({name:'drops', uni, vdecl:'in vec4 aA,aB;flat out float vK;'+FALL.replace(/uniform vec4 uFq;/, 'uniform vec4 uFq;'), vert:`{
float k;vec3 q,v;if(aB.w<.62){float T0=2.2+2.6*aA.w,f=fract(uT/T0+aB.x),a=f*T0;float side=aA.x<.62?1.:-1.;q=vec3(side*(3.9+1.7*f-log(1.-.96*fract(aA.x*7.))*(.35+1.3*f))-.2+1.2*f,aA.y*70.+(1.4*a+9.81/1.1*(a-(1.-exp(-1.1*a))/1.1)),1.+aA.z*3.5+f*(2.+6.*aB.z)+a*.6);v=vec3(side*.9,8.9*(1.-exp(-1.1*a))+1.4,1.);k=smoothstep(0.,.12,f)*(1.-f);}
else{float T0=5.+5.*aA.w,f=fract(uT/T0+aB.x),a=f*T0;q=vec3(-9.+aA.x*24.+a*1.6+sin(a*.9+aB.y*40.)*1.3,uFq.w-4.-aA.y*42.*(1.-aA.x*.35)-a*1.6+sin(a*1.1+aB.z*50.)*1.1,3.+aA.z*15.+a*2.);v=vec3(2.4,-1.5,2.6);k=smoothstep(0.,.15,f)*smoothstep(1.,.7,f)*.8;}
vec3 c=uFP+uFW*q.x-vec3(0.,q.y,0.)+uFN*q.z,vw=uFW*v.x-vec3(0.,v.y,0.)+uFN*v.z;float dc=distance(c,uCam);float r=max(.005+.011*aB.y*aB.y,dc*uPx*.62);k*=min(1.,pow((.005+.011*aB.y*aB.y)/r,1.5))*smoothstep(1.,3.,dc)*fade();
vec3 V=normalize(c-uCam),up=normalize(vw-V*dot(vw,V)),rt=cross(up,V);p=c+rt*position.x*r+up*position.y*(r+length(vw)*.0022);n=-V;vK=k;}`, decl:FALL+SUNW+'flat in float vK;', frag:`
float r=length(vU*2.-1.);float mu=dot(normalize(vP-uCam),uSun);float a=smoothstep(1.,.2,r)*vK*step(vP.y,1e5);if(zd<distance(vP,uCam))a=0.;vec3 L=sunW(vP.y,.4)*shad1(vP)*(.45+hg(mu,.8)*9.)+irr(vec3(0.,1.,0.));a*=.75;col=vec4(L*a,a*.6);`})
  const m3 = new T.Mesh(gd, drop); m3.renderOrder = 3; m3.frustumCulled = false
  // ---- fine drops the wind carries across the way: they rush past the camera as golden threads
  const NK = 420, gk = gd.clone(); { let sd = 4711; const h = () => (sd = (sd*16807)%2147483647)/2147483647, A = new Float32Array(NK*4), B = new Float32Array(NK*4); for (let i = 0;i < NK;i++) { const s = K.zone('jump2').a+6+h()*68, r = Math.pow(h(), .6)*7.5, a = -1.75+h()*2.0, o = K.at(s, Math.cos(a)*r*1.25-.2, .9+Math.sin(a)*r)   /* right of the way and below it: against the bright sky they would look like scratches */; A.set([o.x, o.y, o.z, h()], i*4); B.set([h(), h(), h(), Math.min(1, (s-K.zone('jump2').a-6)/22)*Math.min(1, (K.zone('jump2').a+76-s)/16)], i*4) }
    gk.setAttribute('aA', new T.InstancedBufferAttribute(A, 4)); gk.setAttribute('aB', new T.InstancedBufferAttribute(B, 4)); gk.instanceCount = NK }
  const thread = fxmat({name:'threads', uni, vdecl:'in vec4 aA,aB;flat out float vK;uniform vec3 uCv;'+FALL, vert:`{
float T0=2.+2.*aA.w,f=fract(uT/T0+aB.x),a=(f-.5)*T0;vec3 vw=uFN*(1.6+1.6*aB.y)+uFW*(.8*aB.z)-vec3(0.,.5+1.1*aB.y,0.);vec3 c=aA.xyz+vw*a+.22*vec3(sin(a*2.1+aB.y*40.),sin(a*1.7+aB.z*50.),cos(a*1.9+aB.x*60.));
float dc=distance(c,uCam),r0=.0022+.0042*aB.z*aB.z*aB.z,r=max(r0*1.6,dc*uPx*1.1);vK=aB.w*smoothstep(0.,.2,f)*smoothstep(1.,.8,f)*pow(r0/r,1.4)*smoothstep(.35,.9,dc)*smoothstep(26.,12.,dc);
vec3 V=normalize(c-uCam),sv=uCv-V*dot(uCv,V)+V.zxy*1e-5,up=normalize(sv),rt=cross(up,V);float len=min(length(sv),dc*.045);vK*=r/(r+len*.35);p=c+rt*position.x*r+up*position.y*(r+len);n=-V;}`, decl:FALL+SUNW+'flat in float vK;', frag:`
float r=length(vU*2.-1.),mu=dot(normalize(vP-uCam),uSun),a=(1.-r)*sat(1.6*(1.-r))*vK;vec3 L=sunW(vP.y,.15)*shad1(vP)*(.5+hg(mu,.75)*14.)+irr(vec3(0.,1.,0.));col=vec4(L*a*1.3,a*.7);`})
  const m4 = new T.Mesh(gk, thread); m4.renderOrder = 7; m4.frustumCulled = false
  g.add(m1, m2, m3)   // m4 (threads past the lens) is off: in P2 they read as white specks in the empty air
  const dir = V3(); g.userData.past = 27; let lp = null   // where the camera was one step ago: the drops near it are drawn as long as they move in a few steps
  return {fx:g, F, uni, update(t,dt,r) { uni.uTv.value.z = .085*(1-.7*K.sm(326, 342, r?.s ?? 0));   // behind the fall the spray thins out, so that it does not lie over the temple
    const q = ctx.film ? 4 : ctx.P.Q ?? 2; uni.uFq.value.y = [10, 12, 16, 22, 30][q]; uni.uFq.value.z = [6, 9, 13, 19, 34][q]; const s0 = K.zone('jump2').a; const c = ctx.cam.position; if (lp && dt > 0) { uni.uCv.value.copy(c).sub(lp); if (uni.uCv.value.length() > 2) uni.uCv.value.set(0, 0, 0); uni.uCv.value.multiplyScalar(ctx.film ? 3 : .5) } (lp ||= V3()).copy(c); m4.visible = r.s > s0-12 && r.s < s0+92; const past = (c.x-F.p.x)*F.W.x+(c.z-F.p.z)*F.W.z > g.userData.past && ctx.cam.getWorldDirection(dir).dot(F.W) > .78; g.visible = c.distanceTo(F.p) < 560 && !past }}   // past: the lens has left the fall behind and looks away from it
}
