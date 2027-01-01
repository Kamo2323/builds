// THE BIKE. A fictional 450 cc motocross machine in plain white, every part modelled by scripts in tools/bike (numpy, no foreign model). Geometry: assets/bike/bike.bin.
// build() returns {group, root, update, grips:[L,R], pegs:[L,R], seat, bar, levers:[L,R], info}. root = the frame of r (origin on the ground midway between the wheels, both tyres touch y = 0, -z forward).
// The chassis sinks towards the wheels by r.susF / r.susR. grips, pegs, seat, bar are Object3Ds inside root: +x right, +y up, -z forward; grips sit in the middle of the palm and turn with the bars (their +x runs along the bar).
import * as T from 'three'
import {mat,fxmat} from './core.js'
import {REAL} from './look.js'
import {WORN,W_BIKE} from './rider_worn.js'
import {plast} from './gear.js'
const FRAG = I => `
int id=int(floor(vC.r*255./8.+.01));vec3 p=vO;float occ=vC.g,rnd=vC.a,low=uLow>0.?sat(1.-(p.y-.30)/.55):.55;float nA=fb3(p*23.+rnd*7.),nB=n3(p*210.),nC=n3(p*900.);
vec3 VW=normalize(uCam-vP);float shd=1.-smoothstep(-.1,.5,dot(N,uSun));   // shd = the side away from the sun: a touch warmer, like white things in an evening sky (storyboard 05)
vec3 DU=vec3(.27,.215,.170);float du=0.;                                                    // stone dust: lies low, in corners and on edges the hands do not touch
float uDustK=1.,cr=1.-occ,ft=uPx*distance(vP,uCam);nC=mix(nC,.5,smoothstep(.0002,.0010,ft));float nB1=nB;nB=mix(nB,.5,smoothstep(.0008,.0026,ft));
if(id==0){alb=mix(vec3(.73,.82,.90),vec3(.95,.85,.80),shd);ro=.30;cc=.75;met=.06;                                               // white plastic with gloss: hairlines, boot marks, splashes of dirt, a little light comes through where nothing is behind it
  float fs=smoothstep(.0011,.0003,ft),sc=smoothstep(.80,.97,n3(vec3(p.x*160.,p.y*1500.+p.z*340.,p.z*60.)))*smoothstep(.45,.7,nA)*fs;ro+=sc*.22+.05*nA;cc*=1.-sc*.6;N=bump(N,vP,nA*.0004);
  if(uLow>0.){float sd=smoothstep(.070,.098,abs(p.x))*smoothstep(-.50,-.44,p.z)*(1.-smoothstep(.66,.72,p.z)),yc=mix(.885,.855,smoothstep(-.45,.60,p.z)),cw=clamp((p.y-yc)/.115,-1.25,1.1);N=normalize(N+uBkU*(.50*cw-.05)*sd+uBkF*.16*sd*clamp((.12-p.z)/.5,-1.,1.));alb*=mix(1.,mix(.83,1.03,smoothstep(-1.15,.45,cw)),sd);}   // side covers are crowned like real ones: upper half looks into the sky, lower half to the dark ground
  float fd=max(smoothstep(.36,.52,p.z)*smoothstep(.70,.80,p.y),smoothstep(-.50,-.62,p.z));tr=mix(vec3(.030,.026,.022),vec3(.105,.088,.068),fd*(p.z>0.?.38:1.));
  vec3 pw=p+vec3(0.,(nA-.5)*.05,(fb3(p*17.+5.)-.5)*.06);float hz=smoothstep(.60,.40,abs(p.z-.12))*smoothstep(.90,.70,p.y)*uLow,sk=smoothstep(.55,.95,fb3(vec3(pw.x*14.,pw.y*26.+pw.z*9.,pw.z*60.-pw.y*34.))+.35*(nA-.5))*hz;alb*=1.-vec3(.24,.25,.26)*sk;cc*=1.-.7*sk;ro+=.12*sk;
  float fp=smoothstep(.0030,.0012,ft),sp=smoothstep(.77,.84,n3(p*330.))*smoothstep(.40,.75,n3(p*31.+3.))*fp+.10*(1.-fp),un=smoothstep(.086,.080,abs(p.x))*smoothstep(.33,.345,p.z)*(1.-smoothstep(.44,.50,p.z))*uLow;un=max(un,smoothstep(.33,.345,p.z)*smoothstep(-.1,-.45,G.y)*uLow*.7);
  float mud=uLow*sat((.90-p.y)/.24)*smoothstep(.40,.72,fb3(p*vec3(13.,9.,13.)+1.7)+.30*(nA-.5)+.22*cr);du=low*.30*smoothstep(.35,.8,nA+cr*.5)+mud*.30+cr*cr*.20+sp*.5*mix(.12,1.,low)+un*(.10+.42*smoothstep(.52,.74,nA+.25*nB1));}
else if(id==1){alb=vec3(.017,.017,.018);ro=.80;float fg=1.-smoothstep(.0003,.0010,ft);vec2 q=vec2(p.x+p.y*.7,p.z)*250.;q.x+=.5*mod(floor(q.y),2.);vec2 f=fract(q)-.5;float d=smoothstep(.42,.12,length(f));N=bump(N,vP,mix(d*.0005,0.,1.-fg)+nA*.0005);ro-=d*fg*.10;du=.10*smoothstep(.4,.8,nA);}
else if(id==2){float h=vC.b;alb=vec3(.021,.020,.0195)*(1.+.25*nB);ro=.90;float top=smoothstep(.80,.98,h),flo=1.-smoothstep(.0,.35,h);DU=vec3(.15,.122,.098);du=mix(.12,.42,smoothstep(.32,.75,nA))+top*.16+flo*.16*smoothstep(.4,.7,nA);N=bump(N,vP,(nB*.00022+nC*.00008)*(1.+top*1.6));alb=mix(alb,vec3(.052,.048,.044),top*.5*smoothstep(.3,.7,nB));}
else if(id==3){alb=vec3(.66,.66,.665);met=.90;ro=.20+.26*smoothstep(.30,.72,nA);N=bump(N,vP,nA*.0016);if(uLow>0.&&p.z>.10&&p.y<.50){float d=clamp((p.y-mix(${I.PIV[1].toFixed(4)},${I.RA[1].toFixed(4)},sat((p.z-${I.PIV[2].toFixed(4)})/${(I.RA[2]-I.PIV[2]).toFixed(4)})))/.036,-1.2,1.2);N=normalize(N+uBkU*(.62*d+.10));}N=bump(N,vP,nC*.000030+nB*.000022);float sc=smoothstep(.82,.98,n3(vec3(p.x*300.,p.y*900.+p.z*260.,p.z*90.)));ro+=sc*.15;alb*=1.-.12*sc;du=low*.20*smoothstep(.4,.8,nA+cr*.4)+cr*cr*.26;}
else if(id==4){alb=vec3(.80,.80,.81);met=.80;ro=.17+.08*nA;du=.05*nA+cr*.10;}
else if(id==5){alb=vec3(.63,.62,.60);met=.80;ro=.25+.12*nB;du=.04*nA+cr*.14;}
else if(id==6){vec2 q=can(p);float g=mix(n2(vec2(q.y*2600.,q.x*6.)),.5,smoothstep(.0001,.0005,ft))*.5+mix(n2(vec2(q.y*420.,q.x*3.)),.5,smoothstep(.0007,.0020,ft))*.5;alb=vec3(.60,.55,.50);met=.85;ro=.27+.12*g;alb*=.86+.22*g;N=bump(N,vP,g*.00005);du=.06*nA;}
else if(id==7){vec2 q=can(p)*vec2(28.,560.);float w=mod(floor(q.x)+floor(q.y)*1.,4.)<2.?1.:0.;alb=mix(vec3(.012),vec3(.040),w);ro=.42-.1*w;cc=.9;}
else if(id==8){float u=vC.b+.03*(nA-.5);vec3 c=vec3(.60,.54,.47);c=mix(c,vec3(.56,.44,.30),smoothstep(.70,.50,u));c=mix(c,vec3(.45,.33,.29),smoothstep(.40,.28,u));c=mix(c,vec3(.33,.31,.37),smoothstep(.24,.12,u));c=mix(c,vec3(.42,.42,.44),smoothstep(.10,.02,u));alb=c;met=.85;ro=.25+.12*nA;du=.05*nA+cr*.08;}
else if(id==9){alb=vec3(.93,.50,.125);met=.94;ro=.16+.05*nA;N=bump(N,vP,nC*.00001);du=cr*.12;}
else if(id==10){alb=vec3(.70,.70,.72);met=1.;ro=.07;}
else if(id==11){alb=vec3(.135,.132,.130)*(1.+.3*nB);ro=.42+.12*nA;met=.55;N=bump(N,vP,nB*.00012+nC*.00006);du=low*.08*nA+cr*.16;}
else if(id==12){alb=vec3(.024,.024,.025);ro=.50+.12*nB;N=bump(N,vP,nB*.00008);du=low*.34*nA+cr*.14;}
else if(id==13){alb=vec3(.020);ro=.78;N=bump(N,vP,nB*.0001);du=.06*nA;}
else if(id==14){alb=vec3(.050,.050,.053);met=.75;ro=.33+.06*nA;du=cr*.10;}
else if(id==15){alb=vec3(.74,.74,.73);ro=.35;cc=.4;du=.12*nA+cr*.2;}
else if(id==16){alb=vec3(.66,.47,.22);met=1.;ro=.33+.1*nB;du=.14*nA;}
else if(id==17){alb=vec3(.020);ro=.48;du=.05*nA+low*.06;}
else if(id==18){float f=smoothstep(.25,.5,abs(fract(p.y*620.)-.5))*.6+.4;float g=smoothstep(.2,.4,abs(fract(p.x*120.)-.5));alb=vec3(.10)*f*mix(.35,1.,g);met=.6;ro=.45;}
else if(id==19){alb=vec3(.012);ro=.95;}
else if(id==20){alb=vec3(.045);ro=.55;}
else if(id==21){alb=vec3(.50,.50,.51);met=.80;ro=.30+.26*smoothstep(.30,.72,nA);N=bump(N,vP,nA*.0012);N=bump(N,vP,nB*.00012+nC*.00005);du=low*.07*smoothstep(.35,.8,nA+cr*.5)+cr*cr*.24;}
else if(id==24){alb=vec3(.30,.285,.265)*(1.+.12*nA);met=.78;ro=.34+.12*nA;N=bump(N,vP,nB*.0001+nC*.00005);du=low*.05*nA+cr*cr*.2;}
else if(id==26){alb=vec3(.40,.40,.415);met=.85;ro=.20+.10*nA;du=.05*nA+cr*.10;}
else if(id==25){alb=vec3(.82,.56,.63);ro=.55;tr=vec3(.42,.22,.28);uDustK=.15;}
else if(id==23){alb=vec3(.070,.071,.077);met=.55;ro=.36+.08*nA;N=bump(N,vP,nB*.00006);float sc=smoothstep(.80,.97,n3(vec3(p.x*300.,p.y*700.+p.z*260.,p.z*90.)));ro+=sc*.12;alb+=sc*.05;float rm=smoothstep(.112,.127,abs(p.x))*smoothstep(.39,.50,p.y)*(1.-smoothstep(.58,.74,p.y))*smoothstep(-.01,.10,p.z),ln=mix(n3(vec3(p.x*90.,(p.y+p.z*.35)*1100.,p.z*30.)),.5,smoothstep(.0003,.0012,ft));   // boots have polished the black off the frame
  float rub=rm*smoothstep(.34,.72,rm*.55+.42*fb3(p*vec3(20.,16.,20.)+3.)+.16*(ln-.5));alb=mix(alb,vec3(.50,.50,.515),rub*.72);met=mix(met,.90,rub);ro=mix(ro,.30,rub);du=low*.05*smoothstep(.4,.8,nA+cr*.4)+cr*cr*.16;}
else{alb=vec3(.026);ro=.85;N=bump(N,vP,nB*.0002);}
if(met>.5&&id!=2&&id!=26&&id!=16){vec3 rv=reflect(-VW,N);float nv=sat(dot(N,VW)),sk=smoothstep(-.62,.30,rv.y+.14*(nA-.5)),ed=smoothstep(.02,.55,nv);float k=id==9?1.:id==8||id==6?.75:.85;alb*=mix(1.,mix(.26,1.14,sk)*mix(.42,1.10,ed),k);if(id!=9)alb=min(alb*${REAL ? 'vec3(.90,.88,.84)' : 'mix(vec3(.46,.62,.90),vec3(1.15,.97,.83),shd)'},vec3(.95));}
${REAL ? plast(W_BIKE) : ''}du=sat(du*uDust*uDustK);alb=mix(alb,DU*(.8+.4*nB),du);ro=mix(ro,.92,du);met*=1.-sat(du*1.3);cc*=1.-du;ao=id==2?mix(.10,1.,smoothstep(.05,.85,occ)):mix(.45,1.,occ);if(id==2)alb*=mix(.45,1.,smoothstep(.1,.8,occ));
// what is smaller than a point: its bends make the mirror duller (no sparks in spokes and rims), and satin metal far away mirrors only the sky (no noise)
vec3 nx=dFdx(G),ny=dFdy(G);float dull=min(.45*(dot(nx,nx)+dot(ny,ny)),.22);ro=pow(ro*ro*ro*ro+dull,.25);if(id==3||id==5||id==21||id==23||id==24)ro=mix(ro,max(ro,mix(.53,.30,uFm)),smoothstep(.0014,.0034,ft));else if(id==6||id==8||id==16)ro=mix(ro,max(ro,mix(.505,.38,uFm)),smoothstep(.0020,.0034,ft));
`
export async function build(ctx) {
  const B = await ctx.bin('bike/bike'), I = Object.values(B).find(g => g.userData.SA).userData, V = a => new T.Vector3(...a), uDust = {value:1}, uBkU = {value:new T.Vector3(0, 1, 0)}, uBkF = {value:new T.Vector3(0, 0, -1)}
  const mk = low => mat({name:'bike', color:true, decl:`${REAL ? WORN : ''}uniform float uLow,uDust;uniform vec3 uBkU,uBkF;vec2 can(vec3 p){const vec3 d=normalize(vec3(${I.MB.map((b,i) => (b-I.MA[i]).toFixed(5))})),e=normalize(cross(vec3(0,1,0),d)),f=cross(d,e);p-=vec3(${I.MA.map(a => a.toFixed(5))});return vec2(atan(dot(p,f),dot(p,e)),dot(p,d));}`, frag:FRAG(I), uni:{uLow:{value:low}, uDust, uBkU, uBkF}}), mc = mk(1), mw = mk(0)
  // the bar is WIDE m wider on each side: everything outside the clamps moves out, so both hands stand free beside the rider
  const WIDE = .055; for (const n in B) if (n.startsWith('steer')) { const q = B[n].attributes.position, x = q.array; for (let i = 0;i < x.length;i += 3) { const a = Math.min(1, Math.max(0, (Math.abs(x[i])-.165)/.075)); if (a) x[i] += Math.sign(x[i])*WIDE*a*a*(3-2*a) } q.needsUpdate = true; B[n].computeBoundingSphere(); if (B[n].boundingBox) B[n].computeBoundingBox() }
  for (const a of I.grip) if (Math.abs(a[0]) < .36) a[0] += Math.sign(a[0])*WIDE
  const root = new T.Group, ch = new T.Group, st = new T.Group, st0 = new T.Group, fk = new T.Group, wF = new T.Group, arm = new T.Group, wR = new T.Group, spF = new T.Group; root.name = 'bike'
  const add = (n,to,m,casc=3) => { const g = B[n]; if (!g) return null; const o = new T.Mesh(g, m); o.userData.casc = casc; o.name = n; to.add(o); for (let i = 1;B[n+'~'+i];i++) { const q = new T.Mesh(B[n+'~'+i], m); q.userData.casc = casc; q.name = n+'~'+i; to.add(q) } return o }
  const SA = V(I.SA), SP = V(I.SP), FA = V(I.FA), RA = V(I.RA), PIV = V(I.PIV), CS = V(I.CS), SHU = V(I.SHU), SHL = V(I.SHL), armV = RA.clone().sub(PIV), armL = armV.length()
  // st turns around the steering axis: st0 carries the pieces that are given in the chassis frame
  st.position.copy(SP); st0.position.copy(SP).negate(); ch.add(st); st.add(st0); st0.add(fk); fk.add(wF); wF.position.copy(FA); ch.add(arm); arm.position.copy(PIV); const arm0 = new T.Group; arm0.position.copy(PIV).negate(); arm.add(arm0); arm0.add(wR); wR.position.copy(RA); ch.add(spF); spF.position.copy(CS); root.add(ch)
  add('chassis', ch, mc); add('steer', st0, mc); add('forkL', fk, mc); add('whF', wF, mw); add('arm', arm0, mc); add('whR', wR, mw); add('spF', spF, mw, 1)
  const shB = add('shB', ch, mw), shS = add('shS', ch, mw), spr = add('spring', ch, mw)
  // chain
  const p = I.pitch, chain = (() => { const mkI = (n,k) => { const g = new T.InstancedBufferGeometry, s = B[n]; for (const a in s.attributes) g.setAttribute(a, s.attributes[a]); g.setIndex(s.index); g.setAttribute('aI', new T.InstancedBufferAttribute(new Float32Array(k*4).fill(.5), 4)); const o = new T.InstancedMesh(g, mw, k); o.frustumCulled = false; o.userData.casc = 1; ch.add(o); return o }; return {mkI} })()
  const path = (Cy,Cz) => { const Dy = CS.y-Cy, Dz = CS.z-Cz, D = Math.hypot(Dy, Dz), bD = Math.atan2(Dy, -Dz), k = Math.acos((I.rR-I.rF)/D), bt = bD+k, bl = bD-k, L = Math.sqrt(D*D-(I.rR-I.rF)**2), w = 2*Math.PI; return {bt, bl, L, u1:L/p, u2:L/p+(bt-bl)*I.TF/w, wr:(w-(bt-bl))*I.TR/w} }
  let NL = 0; for (let k = 0;k <= 10;k++) { const a = -.3*k/10/armL, c = Math.cos(a), s = Math.sin(a), y = PIV.y+armV.y*c-armV.z*s, z = PIV.z+armV.y*s+armV.z*c, q = path(y, z); NL = Math.max(NL, q.u2+q.L/p+q.wr) } NL = 2*Math.ceil((NL+.2)/2)
  const lkO = chain.mkI('lkO', NL/2), lkI = chain.mkI('lkI', NL/2), py = new Float64Array(NL+1), pz = new Float64Array(NL+1), M = new T.Matrix4
  // places for the rider
  const spot = (to,v,n) => { const o = new T.Object3D; o.name = n; o.position.copy(v); to.add(o); return o }, gd = Math.atan2(.021, .104)
  const grips = I.grip.map((a,i) => { const o = spot(st0, V(a), 'grip'+i); o.rotation.y = (i ? -1 : 1)*gd; return o }), pegs = I.peg.map((a,i) => spot(ch, V(a), 'peg'+i)), seat = spot(ch, V(I.seat), 'seat'), bar = spot(st0, V(I.grip[0]).add(V(I.grip[1])).multiplyScalar(.5), 'bar')
  const levers = I.grip.map((a,i) => { const o = spot(st0, V(a).add(new T.Vector3(i ? .010 : -.010, -.016, -.058)), 'lever'+i); o.rotation.y = (i ? -1 : 1)*gd; return o })
  // warm breath of the exhaust in the cold morning air: puffs that remember where and when they left the pipe, so any dt gives the same picture
  const NP = 56, RATE = 40, LIFE = 1.15, tip = new T.Object3D, dir = new T.Vector3(...I.MB).sub(new T.Vector3(...I.MA)).normalize(); tip.position.set(...I.MB).addScaledVector(dir, .02); ch.add(tip)
  const pg = new T.InstancedBufferGeometry; pg.setAttribute('position', new T.BufferAttribute(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]), 3)); pg.setAttribute('normal', new T.BufferAttribute(new Float32Array([0,0,1,0,0,1,0,0,1,0,0,1]), 3)); pg.setAttribute('uv', new T.BufferAttribute(new Float32Array([0,0,1,0,1,1,0,1]), 2)); pg.setIndex([0,1,2,0,2,3])
  const aI = new T.InstancedBufferAttribute(new Float32Array(NP*4), 4); aI.setUsage(T.DynamicDrawUsage); pg.setAttribute('aI', aI)
  const pm = fxmat({name:'breath', wvert:'vec3 cc_=w-mat3(instanceMatrix)*p;float sz=vI.y;vec3 vd=normalize(uCam-cc_),rx=normalize(cross(vec3(0.,1.,0.),vd)),ry=cross(vd,rx);w=cc_+(rx*p.x+ry*p.y)*sz;wp=w;', frag:`vec2 q=vU*2.-1.;float r=length(q);float n=texture(tN3,vec3(q*.16,vI.z)+vec3(0.,0.,uT*.12)).x;float a=smoothstep(1.,.15,r+(.5-n)*1.1)*vI.x;a*=smoothstep(0.,.12,zd-distance(vP,uCam)+.04);col=vec4(litFx(vec3(.80,.80,.82),vP,normalize(uCam-vP),.7,.55)*a,a);`})
  const puff = new T.InstancedMesh(pg, pm, NP); puff.frustumCulled = false; const fx = new T.Group; fx.add(puff); const PU = Array.from({length:NP}, () => ({t:-9, x:0, y:0, z:0, vx:0, vy:0, vz:0, a:0, s:0})); let nextP = 0, lastT = null, tipL = new T.Vector3, tipN = new T.Vector3, dw = new T.Vector3
  const hs = k => { const v = Math.sin(k*127.1+3.7)*43758.5453; return v-Math.floor(v) }
  function breath(t,dt,r) {
    tip.getWorldPosition(tipN); dw.copy(dir).transformDirection(ch.matrixWorld); if (lastT === null || t < lastT || tipN.distanceTo(tipL) > 3) { tipL.copy(tipN); nextP = Math.ceil(t*RATE) }
    while (nextP/RATE <= t) { const k = nextP++, T0 = k/RATE, f = dt > 0 ? Math.min(1, Math.max(0, (T0-(t-dt))/dt)) : 1, o = PU[k%NP], v = 1.5+1.6*r.throttle+hs(k)*.7; o.t = T0; o.x = tipL.x+(tipN.x-tipL.x)*f; o.y = tipL.y+(tipN.y-tipL.y)*f; o.z = tipL.z+(tipN.z-tipL.z)*f; o.vx = dw.x*v+r.vx*.25+(hs(k+.1)-.5)*.25; o.vy = dw.y*v+r.vy*.25+(hs(k+.2)-.5)*.2; o.vz = dw.z*v+r.vz*.25+(hs(k+.3)-.5)*.25; o.a = (.008+.010*r.throttle)*(.5+hs(k+.4))/(1+r.v*.22); o.s = hs(k+.5) }
    for (let i = 0;i < NP;i++) { const o = PU[i], a = t-o.t, on = a >= 0 && a < LIFE, d = (1-Math.exp(-3.2*a))/3.2; M.identity(); if (on) M.setPosition(o.x+o.vx*d+.10*a*a, o.y+o.vy*d+.34*a*a, o.z+o.vz*d); puff.setMatrixAt(i, M); aI.setXYZW(i, on ? o.a*Math.min(1, a*22)*(1-a/LIFE)**1.6 : 0, on ? .030+.34*Math.pow(a, .75)*(.7+.6*o.s) : 0, o.s*7.3, 0) }
    aI.needsUpdate = puff.instanceMatrix.needsUpdate = true; tipL.copy(tipN); lastT = t
  }
  const X = new T.Vector3(1, 0, 0), Y = new T.Vector3(0, 1, 0), v1 = new T.Vector3, v2 = new T.Vector3, TAU = 2*Math.PI, sL0 = SHU.distanceTo(SHL)
  // THE TURNING OF THE WHEELS. Film: the small steps of one picture are spread over `deg` degrees (16) at speed (own, longer shutter than the world), so spokes melt to a soft disc and knobs to a broken edge.
  // core: 0 = all steps spread evenly (knobs vanish, looks like a road tyre), towards 1 = more steps in the middle, so knobs and spokes stay as a soft hint.
  // Slow wheels (under 4 degrees per picture) stay sharp; in between the shutter opens wide, otherwise spokes (10 degrees apart) seem to stand or to run backwards.
  // In the last flip (slow motion) the seen wheels calm down to `slow` rad per picture, so one can follow a knob with the eye. Live: the true angle, the smear of the picture (core.js, mbM) follows it and blurs the wheel by itself.
  const blur = {deg:ctx.film ? 16 : 0, core:.94, slow:.062, F:{a:0, l:null, b:0, k:1, new:true}, R:{a:0, l:null, b:0, k:1, new:true}}
  const smo = (a,b,x) => { x = Math.min(1, Math.max(0, (x-a)/(b-a))); return x*x*(3-2*x) }
  function turn(o,w,real,g) {
    let d = o.l === null || Math.abs(w-o.l) > 9 ? 0 : w-o.l; o.l = w; if (g > 0) { const v = Math.abs(d)/Math.max(real, 1e-6)/60; if (v > blur.slow) d *= 1+(blur.slow/v-1)*g } o.a += d
    if (!blur.deg || real > .004) { o.new = true; o.b = o.a; return o.a }
    if (o.new) { const n = ctx.P.n || 1, v = Math.abs(d)/Math.max(real, 1e-7)/60, sh = real*n*60, sp = Math.min(blur.deg*Math.PI/180, v*(.25+.60*smo(.075, .16, v))); o.new = false; o.b = o.a; o.k = v*sh > 1e-5 ? sp/(v*sh) : 1; o.v = v; o.sp = sp }
    const q = o.sp > 1e-6 ? 2*Math.min(1, Math.abs(o.a-o.b)*o.k/o.sp)-1 : 0, c = blur.core; return o.sp > 1e-6 ? o.b+Math.sign(o.a-o.b)*o.sp*(.5+.5*((1-c)*q+c*q*q*q)) : o.a
  }
  function spin(r,real) { const g = r.s > 800 && r.airT > 0 ? smo(.15, .75, r.airT) : 0; return [turn(blur.F, r.wF, real, g), turn(blur.R, r.wR, real, g)] }
  function update(t,dt,r,real = dt) {
    const [aF,aR] = spin(r, real)
    root.position.set(r.x, r.y, r.z); root.quaternion.set(...r.q)
    const sf = r.susF, a = -r.susR/armL, c = Math.cos(a), s = Math.sin(a), ry = PIV.y+armV.y*c-armV.z*s, rz = PIV.z+armV.y*s+armV.z*c, fy = FA.y+SA.y*sf, fz = FA.z+SA.z*sf
    // stand the chassis on both wheels
    const dy = fy-ry, dz = fz-rz, D = Math.hypot(dy, dz), th = Math.asin((I.RF-I.RR)/D)-Math.atan2(dy, -dz), C = Math.cos(th), S = Math.sin(th), hum = Math.sin(t*2*Math.PI*r.rpm/60)*.00016*Math.min(1, r.rpm/3000)
    ch.rotation.x = th; ch.position.set(hum*.6, I.RR-(ry*C-rz*S)+hum, -((ry*S+rz*C)+(fy*S+fz*C))/2)
    st.quaternion.setFromAxisAngle(SA, -r.steer); fk.position.copy(SA).multiplyScalar(sf); wF.rotation.x = -aF; arm.rotation.x = a; wR.rotation.x = -aR-a
    // shock
    v1.copy(SHU).sub(SHL).normalize(); v2.copy(SHL).addScaledVector(v1, Math.min(.135, r.susR*.44)); v2.z += r.susR*.05; const u = v1.copy(SHU).sub(v2), L = u.length(); u.divideScalar(L); for (const o of [shB, shS, spr]) if (o) o.quaternion.setFromUnitVectors(Y, u); shB?.position.copy(SHU); shS?.position.copy(v2); if (spr) { spr.position.copy(v2).addScaledVector(u, .044); spr.scale.y = L-.150 }
    // chain: pins every pitch along the path, held by the teeth of the rear sprocket
    const q = path(ry, rz), slack = Math.max(.02, NL-q.u2-q.wr-q.L/p), sag = Math.min(.034, Math.sqrt(3*q.L*slack*p/8))+Math.sin(t*61)*.0022*Math.min(1, r.v/12), nb = NL-q.u2-q.wr, ph = (aR+q.bt)*I.TR/TAU, sy = Math.sin(q.bt), sz = -Math.cos(q.bt), ly = Math.sin(q.bl), lz = -Math.cos(q.bl)
    const Ay = ry+I.rR*sy, Az = rz+I.rR*sz, By = CS.y+I.rF*sy, Bz = CS.z+I.rF*sz, Ey = CS.y+I.rF*ly, Ez = CS.z+I.rF*lz, Fy = ry+I.rR*ly, Fz = rz+I.rR*lz
    for (let j = 0;j <= NL;j++) {
      let k = (ph+j)%NL; if (k < 0) k += NL
      if (k < q.u1) { const f = k/q.u1, w = Math.sin(Math.PI*f)*(-.006+Math.sin(t*53+1)*.0016*Math.min(1, r.v/12)); py[j] = Ay+(By-Ay)*f+w; pz[j] = Az+(Bz-Az)*f }
      else if (k < q.u2) { const b = q.bt-(k-q.u1)*TAU/I.TF; py[j] = CS.y+I.rF*Math.sin(b); pz[j] = CS.z-I.rF*Math.cos(b) }
      else if (k < q.u2+nb) { const f = (k-q.u2)/nb; py[j] = Ey+(Fy-Ey)*f-4*sag*f*(1-f); pz[j] = Ez+(Fz-Ez)*f }
      else { const b = q.bt+(NL-k)*TAU/I.TR; py[j] = ry+I.rR*Math.sin(b); pz[j] = rz-I.rR*Math.cos(b) }
    }
    for (let j = 0;j < NL;j++) { const e = py[j+1]-py[j], g = pz[j+1]-pz[j], l = Math.hypot(e, g) || 1, cy = e/l, cz = g/l; M.set(1, 0, 0, CS.x, 0, cz, cy, (py[j]+py[j+1])/2, 0, -cy, cz, (pz[j]+pz[j+1])/2, 0, 0, 0, 1); (j&1 ? lkI : lkO).setMatrixAt(j>>1, M) }
    lkO.instanceMatrix.needsUpdate = lkI.instanceMatrix.needsUpdate = true
    spF.rotation.x = -((ph-q.u1)*TAU/I.TF-q.bt); root.updateMatrixWorld(true); { const e = ch.matrixWorld.elements; uBkU.value.set(e[4], e[5], e[6]); uBkF.value.set(-e[8], -e[9], -e[10]) } breath(t, dt, r)
  }
  // light(true): a fifth of the triangles for the live game on small computers (file is fetched at the first call). The film and high quality never call it
  const all = []; root.traverse(o => { if (o.isMesh && !o.isInstancedMesh) all.push({o, g:o.geometry}) }); let LB = null, lit = false
  async function light(on) { on = !!on; if (on === lit) return; lit = on; if (on) LB ||= ctx.bin('bike/light').catch(e => (console.warn('bike/light', e), null)); const L = on ? await LB : null; if (on !== lit) return; for (const {o,g} of all) { const n = o.name.split('~')[0], l = L && L[n]; if (!l) { o.geometry = g; o.visible = true } else if (L[o.name]) { o.geometry = L[o.name]; o.visible = true } else o.visible = false } }
  return {light, group:root, fx, root, chassis:ch, steer:st0, grips, pegs, seat, bar, levers, info:I, update, uDust, blur}
}
