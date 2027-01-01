// THE TEMPLE. A fictional wooden cliff temple. Two of its roofs are ridden, the others climb the cliff on the right. All geometry is built in code (temple_kit.js), own work.
// Tuning: ROOFS (ridden roofs), HALLS (buildings), PITCH / COVER / PAN (tiles), LIFT (how far the roof curves up at its sides).
import * as T from 'three'
import {mat,fxmat,val,U} from './core.js'
import * as K from './track.js'
import {Blossoms} from './flowers.js'
import {woodMat} from './trees.js'
import {Geo,add,sub,mul,dot,cross,len,nrm,lerp3,rng,hs,arc,X,Y,Z} from './temple_kit.js'
import {REAL} from './look.js'
// ---- LOOK B: an old temple that has stood in wind and rain. hall() writes into vC.a how high a piece hangs (see weather()), so that the wood under the eaves stays red and dark and everything that lies open turns grey.
// wind and rain: wthr = side that looks at sun and weather, eav = how well a roof or a deck above keeps it dry, fS / fM = fine and middle detail fades out before it gets smaller than a few pixels, rn = streaks of rain that run down
const WEA = `float sd=vC.r,px=length(fwidth(vU))*.7,fS=1.-smoothstep(.005,.018,px),fM=1.-smoothstep(.022,.075,px),up=sat(G.y),wthr=sat(dot(G,normalize(vec3(-.55,.1,-.6)))),kn=step(vC.a,.985),hh=(vC.a-.5)*4.,dn=(.5-vC.a)*50.;
float eav=kn*(vC.a>.5?smoothstep(.30,1.05,hh):.9*exp(-dn*.40));
vec3 L=vec3(vU.x,vU.y,sd*50.);float a=n3(L*vec3(1.9,.34,1.)),b=n3(L*vec3(8.5,.80,1.)+7.),s1=mix(.5,n3(L*vec3(21.,.50,1.)+19.),fM),s2=mix(.5,n3(L*vec3(52.,1.7,1.)+40.),fS),h1=fract(sd*37.),h2=fract(sd*91.);
float rn=n3(vec3(vP.x*3.1,vP.y*.22,vP.z*3.1)+61.)*.55+mix(.5,n3(vec3(vP.x*9.,vP.y*.34,vP.z*9.)+5.),fM)*.45,drip=smoothstep(.53,.70,rn+.07*eav)*(1.-up);
`
// red lacquer: the deep red of the picture he picked (WOOD part below), here only what the years add: soot under the eaves, rain marks, a few small worn places, dust on ledges
const REDB = `${WEA}
float wr=a*.44+b*.44+(s1-.5)*.62+(s2-.5)*.20+(h1-.5)*.22+vC.g*.14+up*.18+wthr*.05-eav*.26+ed*.16*b,fk=smoothstep(.74,.83,wr)*(1.-vC.b);
alb=mix(alb,vec3(.070,.046,.036)*(.45+1.0*g1.a),fk*.50);alb*=mix(.90,1.06,h2)*mix(.86,1.08,s2);
alb=mix(alb,alb*vec3(.46,.42,.42),drip*mix(.35,.60,eav));alb=mix(alb,vec3(.120,.096,.078)*(.7+.6*b),up*.34*smoothstep(.3,.65,a));
alb*=mix(1.08,.90,eav);ao*=mix(1.,.90,eav);
`
// timber without paint: the picked brown, greyer where rain reaches it, dark under the eaves
const WOODB = `${WEA}
float gy=sat(.10+.30*up+.16*wthr+.35*(a-.5)+.30*(h1-.5)-.40*eav)*(1.-vC.b);alb=mix(alb,vec3(dot(alb,vec3(.35,.5,.15)))*vec3(1.16,1.06,.95),gy);
alb=mix(alb,alb*vec3(.46,.43,.42),drip*.6);alb*=mix(1.,.76,eav)*mix(.88,1.10,s2);ao*=mix(1.,.86,eav);
`
// old lime: uneven, yellow grey, water has run down under the beams, dirt along the lower edge, here and there the skin is off
const LIMEB = `float px=length(fwidth(vP))*.7,fM=1.-smoothstep(.03,.10,px),a=fb3(vP*.9),b=fb3(vP*vec3(3.6,.45,3.6)+9.),d=mix(.5,n3(vP*vec3(11.,.9,11.)+3.),fM),q=fb3(vP*2.6+31.);
alb=mix(vec3(.245,.232,.208),vec3(.405,.390,.358),smoothstep(.22,.72,a))*mix(1.,.50,smoothstep(.42,.72,b*.75+d*.25));alb=mix(alb,vec3(.215,.180,.138),.55*smoothstep(.52,.68,q*.6+b*.4));alb=mix(alb,vec3(.150,.128,.102),.75*smoothstep(.66,.70,q));
ro=.95;N=bump(N,vP,.004*fb3(vP*14.)-.006*smoothstep(.66,.70,q));`
// roof tiles: clay as light as old grey tiles really are, every tile a little different; lichen in grey green crusts, some ochre
const CLAYB = `clay=mix(vec3(.112,.121,.136),vec3(.198,.208,.224),h1);clay=mix(clay,vec3(.196,.170,.150),smoothstep(.84,.90,h2)*.8);clay=mix(clay,vec3(.074,.080,.089),smoothstep(.17,.10,h2)*.8);clay=mix(clay,vec3(.290,.292,.290),smoothstep(.90,.95,h3)*.8);clay*=mix(.64,1.30,fract(sd*71.));clay=mix(clay,vec3(.158,.165,.176),min(1.,fr*1.3)*.85)*mix(.80,1.16,big)*mix(.80,1.20,mid);`
const LICHB = `{float li=smoothstep(.535,.600,FB(vP*2.3+.7)*.55+mid*.25+.20*h2)*smoothstep(.25,.6,up)*(1.-smoothstep(18.,46.,dist))*mix(.35,1.,crest)*(1.-jn)*plain*.75;alb=mix(alb,mix(vec3(.205,.220,.196),vec3(.196,.178,.126),step(.80,h3)*.6),li);met*=1.-li;ro=mix(ro,.97,li);}
alb*=mix(1.,mix(.80,1.06,smoothstep(.40,.56,FB(vP*.95+5.)*.65+scr*.35)),1.-.6*fr);`
// how high every corner of a hall hangs: .5 to .98 = above the floor (a wall is .25 high), below .5 = under the deck, 50 m per unit
const weather = (L,fl,H) => { for (const [G,k0] of L) for (let k = k0;k < G.k;k++) { const y = G.p[k*3+1]-G.o[1]-fl; G.c[k*4+3] = y > -.34 ? .5+Math.min(.48, Math.max(.004, y/H*.25)) : .5-Math.min(.5, (-.34-y)/50) } }
const {mix,sm,clamp} = K, SH0 = [2000, 2400]   /* no fading: all of it is there from SHOW (rock.js) on */, SH = SH0
const BRK = 3.1, BRS = 1.75
export const PITCH = .46, COVER = .68, PAN = .47, RAD = .128, FLAT = .86, STL = .012, HT = RAD*FLAT   // distance of the rows, length of a round and of a flat tile, half width of the round ones, height against width, how high they stand on their sides, height
const z1 = K.zone('roof1a').a, z1e = K.zone('roof1c').b, z2 = K.zone('roof2a').a, z2e = K.zone('roof2b').b, valley = (a,b) => { let m = a; for (let s = a;s < b;s += .25) if (K.at(s).p < 0) m = s; return m }
// w half width between the side ridges, Ds skirt at the sides, De0 / De1 slopes at the ends (length, fall), low = floor of the building under it (world y)
export const ROOFS = [
  {a:z1+.05, b:z1e-.1, w:7, Ds:2.3, Hs:1.5, De0:7.5, He0:4.6, De1:6.5, He1:4.6, id:1, kl:.001, kr:.052, el:.046, er:.064},
  {a:z2+.05, b:z2e-.1, w:6.5, Ds:2.3, Hs:1.5, De0:7, He0:4.4, De1:6, He1:4.4, id:2, kl:.003, kr:.056, el:.050, er:.066}
]
for (const R of ROOFS) { R.v = valley(R.a, R.b); R.st = (R.b-R.v)/Math.round((R.b-R.v)/COVER) }
const TA = {uRA:val(-99), uHp:val(new T.Vector4(0, 0, 0, 1e9)), uHf:val(new T.Vector3(0, 0, -1)), uHc:val(0), uRS:val(-99), uRT:val(0), uRV:val(25), uHit:val(new T.Vector4(0, 0, 0, -99)), uTk:val(new T.Vector4(0, 0, 0, -99)), uK:val(new T.Vector4(.86, .55, .50, 1.35)), uO:val(new T.Vector4(.50, .62, 0, .14)), uBd:val(.85), uCr:val(.95), uSh:val(new T.Vector4(1.15, .85, 1.7, .10))}   // place of the bike on the road, its side, speed; last landing (s, t, hardness, time); last take-off
// ---- the surface he rides on
// The left edge lies low in the middle and sweeps up at the corners: through this dip the low sun (33 to 43 degrees to the left of the road) skims over the whole valley. The right side rises and catches it.
// In the played game he rides everywhere on it, and the road of ride.js is level across: with the sweep of the film his wheels sank up to 70 cm into the tiles 4 to 6 m beside the middle. There the roof is level as far as 1.7 m before its side ridges and turns up only there. The film keeps its shape
let LIVE = false
const lift = (R,s,t) => { if (LIVE) { const d = Math.max(0, Math.abs(t)-R.w+1.7), k = mix(t < 0 ? .03 : .16, .28, Math.max(sm(R.a+13, R.a, s), sm(R.b-11, R.b, s))); return [d*d*k, 2*d*k*Math.sign(t)] } const d = Math.max(0, Math.abs(t)-1.3), e = Math.max(sm(R.a+13, R.a, s), sm(R.b-11, R.b, s)), k = t < 0 ? mix(R.kl, R.el, e) : mix(R.kr, R.er, e); return [d*d*k, 2*d*k*Math.sign(t)] }
export function RS(R,s,t,u=0) { const [l,g] = lift(R, s, t), o = K.at(s, t, l), c = 1/Math.hypot(1, g), r = add(mul(o.r, c), o.n, g*c), n = add(mul(o.n, c), o.r, -g*c); return {o:add([o.x, o.y, o.z], n, u), r, n, f:o.f, h:o.h} }
const fall = q => 1-Math.pow(Math.max(0, 1-q), 1.55)
// ---- materials
// flight of the shards: 1 = burst of a ridge (time since uTk.w), 2 = splash of a landing at uHp (velocity in right, up, forward of uHf), 3 = thrown up by the rear wheel (aVel.w = place on the road)
const FLY = `float w=length(aRot.xyz),a=w*tt;vec3 k=aRot.xyz/w,q=p-aCen;q=q*cos(a)+cross(k,q)*sin(a)+k*dot(k,q)*(1.-cos(a));n=n*cos(a)+cross(k,n)*sin(a)+k*dot(k,n)*(1.-cos(a));`
const SHV = [0, `{float tt=uT-uTk.w-aVel.w;if(tt>0.){${FLY}p=aCen+q+aVel.xyz*tt-vec3(0.,4.905*tt*tt,0.);p-=q*max(1.-smoothstep(1.1,4.2,distance(p-q,uCam)),aRot.w>.1&&aRot.w<.4?smoothstep(.02,.11,tt):0.);}else if(aRot.w>.5)p=aCen;}`,
  `{float tt=uT-uHp.w-aVel.w;if(tt>0.&&tt<4.){${FLY}vec3 rr=normalize(vec3(-uHf.z,0.,uHf.x));vec3 cc=aCen+aVel.xyz*tt;bool sl=aRot.w>1.5;vec3 uu=cross(rr,uHf);p=uHp.xyz+mat3(rr,uu,-uHf)*(vec3(cc.x,cc.y+uHc*cc.z*cc.z,cc.z)+q)-vec3(0.,sl?0.:4.905*tt*tt,0.);n=mat3(rr,uu,-uHf)*n;q=mat3(rr,uu,-uHf)*q;p-=q*(1.-smoothstep(1.1,4.2,distance(p-q,uCam)));}else p=vec3(0.,-500.,0.);}`,
  `{float tt=(uRA-aVel.w)/max(uRV,8.);if(tt>0.&&tt<3.){${FLY}p=aCen+q+aVel.xyz*tt-vec3(0.,4.905*tt*tt,0.);p-=q*(1.-smoothstep(1.7,3.8,distance(p-q,uCam)));}else p=aCen;}`]
function mats(tx,SH=SH0) {
  const LIB = `
vec4 lich(vec3 p,float s){float a=n3(p*1.3+s*2.),b=n3(p*14.+s*31.),c=n3(p*43.),d=n3(p*120.);float m=smoothstep(.60,.67,b*.50+c*.34+d*.20)*smoothstep(.50,.78,a+.3*fract(s*19.));return vec4(mix(vec3(.070,.074,.052),vec3(.165,.165,.125),d*.6+c*.4),m);}
`
  const still = (sh,f) => sh ? f.replaceAll('FB(vP', 'FB(vS.xyz').replaceAll('n3(vP', 'n3(vS.xyz') : f   // flying pieces carry their stains with them, otherwise they would flicker
  const tile = (inst,sh=0,tk) => mat({name:'tile'+sh, color:true, shroud:SH, side:sh ? T.DoubleSide : T.FrontSide, uni:{...TA, ...(tk ? {uTk:tk} : {}), tT:tx[0], tTn:tx[1]}, defs:inst ? {INST:''} : {},
    vdecl:'uniform float uRS,uRT,uRV,uRA;uniform vec4 uHit,uTk,uHp;uniform vec3 uHf;uniform float uHc;'+(inst ? 'out vec4 vR;' : 'in float aZ;flat out float vZ;')+(sh ? 'in vec3 aCen;in vec4 aVel,aRot;out vec4 vS;' : ''),
    vert:sh ? `vZ=0.;vS=vec4(p,${sh > 1 ? '1.' : 'step(0.,uT-uTk.w-aVel.w)'});`+SHV[sh] : inst ? `vR=vec4(mat3(uMM)*(mat3(instanceMatrix)*vec3(0.,1.,0.)),p.y);
// far away the relief gets flatter: lines melt into a calm sheen, no flicker
{float k=mix(1.,.42,smoothstep(10.,46.,distance((uMM*instanceMatrix*vec4(0.,0.,0.,1.)).xyz,uCam)));p.y*=k;n=normalize(vec3(n.x,n.y/k,n.z));}{float ds=uRS-aI.z,dt=aI.w-uRT,nr=exp(-dt*dt*5.),ta=ds/max(uRV,6.),r=0.,up=0.;if(ds>-.35&&ds<12.){r=nr*exp(-max(ta,0.)*9.)*sin(max(ta,0.)*92.+aI.x*6.28);up=nr*exp(-max(ta,0.)*11.);}
 float d=length(vec2(aI.z,aI.w)-uHit.xy),t2=uT-uHit.w-d/42.;if(t2>0.&&t2<1.2&&d<14.){float k=exp(-t2*8.)*exp(-d*.24)*uHit.z*.11;r+=k*sin(t2*76.+aI.x*6.28);up+=abs(k)*.6;}
 float kp=(ds>0.?nr:0.)*step(.35,abs(aI.y));float yaw=kp*(aI.x-.5)*.16;r=r*.060+kp*(fract(aI.x*7.)-.5)*.035;float cr=cos(r),sr=sin(r),cy=cos(yaw),sy=sin(yaw);p.yz=mat2(cr,sr,-sr,cr)*p.yz;n.yz=mat2(cr,sr,-sr,cr)*n.yz;p.xz=mat2(cy,sy,-sy,cy)*p.xz;n.xz=mat2(cy,sy,-sy,cy)*n.xz;p.z+=kp*(aI.x-.3)*.05;p.y+=up*.02*aI.x;if(aI.y>1.5&&uRA>aI.z+.62)p=vec3(0.,-.5,0.);if(aI.y>0.&&t2>-.02&&uHit.w>0.&&abs(aI.w-uHit.y)<${HITW}&&aI.z-uHit.x>${HIT0.toFixed(2)}&&aI.z-uHit.x<${HIT1.toFixed(2)})p=vec3(0.,-.5,0.);}` : 'vZ=aZ*255.;',
    decl:'uniform sampler2D tT,tTn;uniform vec4 uK,uO,uSh;uniform float uBd,uCr;'+(inst ? 'in vec4 vR;' : 'flat in float vZ;')+(sh ? 'in vec4 vS;' : '')+`
#define FB(p) textureLod(tN3,p,0.).a
`, frag:still(sh, `
float dist=distance(vP,uCam),fr=smoothstep(16.,62.,dist);
#ifdef INST
bool pan_=vI.y<0.;const float plain=1.;float sd=vI.x,LN=pan_?${PAN.toFixed(3)}:${COVER.toFixed(3)},al_=.5-vO.z/LN,hy=vR.w*${(1/HT).toFixed(3)},crest=pan_?0.:smoothstep(-.85,-.15,hy),top_=pan_?0.:smoothstep(-.50,-.10,hy);vec2 pl=vO.xz;
#else
const bool pan_=false;const float LN=${COVER.toFixed(3)};float plain=step(vC.b,.1),sd=vC.r,al_=vC.a,crest=vC.g,top_=smoothstep(.55,1.,vC.g),cz_=0.;vec2 pl=vec2(vU.x-sd*5.,-al_*LN);
{float kz=smoothstep(${REAL ? '.14,.30' : '.17,.36'},dist*uPx*1.6)*step(.5,vZ);if(kz>0.){float az=((vZ-1.)/254.-.5)*6.2831853;vec3 X_=vec3(-sin(az),0.,cos(az));N=normalize(N-X_*dot(N,X_)*kz);G=normalize(mix(G,N,kz));crest=mix(crest,.55,kz);al_=mix(al_,.45,kz*.8);cz_=kz;}}   // rows that are thinner than a few pixels melt into a calm slope: no wavy patterns on the far halls
#endif
vec2 uv=vU*1.35+vec2(sd*7.31,sd*3.17);vec4 c=texture(tT,uv),m=texture(tTn,uv);float l=dot(c.rgb,vec3(.33)),up=sat(N.y),h1=fract(sd*13.),h2=fract(sd*37.),h3=fract(sd*57.);
float big=smoothstep(.36,.62,FB(vP*.043+.17)),mid=FB(vP*.61),fin=mix(FB(vP*3.7),.48,fr),scr=mix(FB(vec3(pl.x*3.6,pl.y*2.5,sd*9.)),.48,fr);
// old fired clay: a smoked grey skin, silver blue where it looks at the sky. Every tile came out of the kiln a little different: lighter, darker, a few brown, a few new ones. Far away the differences melt together
vec3 clay=mix(vec3(.088,.095,.111),vec3(.172,.183,.206),h1);clay=mix(clay,vec3(.160,.140,.126),smoothstep(.86,.93,h2)*.8);clay=mix(clay,vec3(.060,.065,.076),smoothstep(.17,.10,h2)*.8);clay=mix(clay,vec3(.245,.248,.256),smoothstep(.92,.96,h3)*.8);
clay=mix(clay,vec3(.130,.136,.151),fr*.7)*mix(.78,1.18,big)*mix(.80,1.20,mid);${REAL ? 'vec3 c0_=clay;'+CLAYB+'clay=mix(c0_,clay,.45);' : ''}
alb=clay*uK.x*(.55+1.45*l)*mix(.72,1.28,smoothstep(.30,.66,scr))*mix(.80,1.20,smoothstep(.34,.64,fin));
float sil=smoothstep(.50,.96,G.y)*mix(.35,1.,crest);met=mix(.10,uK.y,sil);alb*=mix(vec3(1.),vec3(.95,1.05,1.22)*1.15,sil);ro=mix(.72,uK.z,sil)*mix(.86,1.14,fin*.6+l*.4+.15);${REAL ? 'met*=.25;ro=mix(.92,.68,sil)*mix(.92,1.06,fin*.6+l*.4);' : ''}
// rain and dust: darker at the sides and in the valleys, a soft pale back on the crest
alb*=mix(uK.w,1.,crest);ao*=mix(.92,1.,crest);
#ifdef INST
alb*=mix(vec3(1.),vec3(.76,.80,.88),smoothstep(455.,465.,vI.z));   // the second roof stands squarer to the sun
if(pan_){float e_=${(PITCH/2-RAD).toFixed(3)}-abs(vO.x);ao*=mix(.55,1.,smoothstep(-.01,.03,e_));}else ao*=mix(.60,1.,smoothstep(-1.1,-.65,hy));
#else
alb*=mix(mix(${REAL ? '.50' : '.42'},1.,smoothstep(.15,.75,crest)),${REAL ? '.80' : '.72'},cz_);
if(vC.b>.03&&vC.b<.1){float w_=(vU.y-vC.r*3.)*${(1/COVER).toFixed(3)},i_=floor(w_),j_=w_-i_;alb*=1.-.70*smoothstep(.055,.015,j_)*step(.5,w_)*(1.-fr);alb*=mix(1.,mix(.74,1.26,fract(sin(i_*12.99+floor(vC.r*255.+.5)*4.17)*43758.5)),1.-fr*.75);}   // the long pieces of the hall roofs get the joints of single tiles painted on
#endif
// joints: a thin dark line under the next tile, a worn lighter edge in front of it
float e0=al_*LN,jn=smoothstep(-.062,-.036,e0-LN)*plain*step(e0,LN+.01);alb*=(1.-${REAL ? 'mix(.60,.90,smoothstep(0.,.3,dot(G,uSun)))' : '.86'}*jn)*(1.-${REAL ? '.26' : '.34'}*smoothstep(-.19,-.05,e0-LN)*plain*(1.-fr));met*=1.-jn;ao*=1.-.5*jn;
float rub=smoothstep(.026,.006,e0)*plain*(1.-fr);alb=mix(alb,clay*1.7*uK.x,rub*.38);
// chips: the front edge has broken out here and there, the inside is brown and dull
{float cs=(FB(vec3(pl.x*1.9,sd*7.,.5))-.47)*5.,dp=.055*sat(cs)*step(.55,h3)*plain*(1.-fr)*(1.-uO.z),ch=smoothstep(.0,.006,dp-e0)*step(0.,e0);vec3 inn=mix(vec3(.120,.082,.060),vec3(.205,.150,.112),fin)*uK.x;alb=mix(alb,inn,ch);met*=1.-ch;ro=mix(ro,.95,ch);alb*=1.-.55*smoothstep(.0,.006,dp+.009-e0)*(1.-ch)*step(.004,dp);if(e0<-.02*LN)alb*=.55;}
// moss sits in the valleys and joints, in patches, more towards the edges of the roof
#ifdef INST
float side_=smoothstep(2.2,6.,abs(vI.w)),vl=pan_?1.:smoothstep(-.35,-.95,hy),ms=smoothstep(.50,.66,FB(vP*.12+.4)*.62+mid*.26+fin*.18+side_*.05+.05*vl+.05*jn)*mix(.10,1.,max(vl,jn));
#else
float ms=smoothstep(.50,.66,FB(vP*.12+.4)*.62+mid*.26+fin*.18)*smoothstep(.2,.6,up)*plain*mix(.9,.15,crest)*(1.-.6*cz_);
#endif
ms*=uO.y${REAL ? '*1.4' : ''};alb=mix(alb,mix(${REAL ? 'vec3(.017,.027,.013),vec3(.046,.068,.031)' : 'vec3(.022,.030,.012),vec3(.072,.086,.030)'},sat(fin*1.6-.3)),ms*.85);met*=1.-ms;ro=mix(ro,.97,ms);
// lichen: small pale spots
{float li=smoothstep(.60,.66,fin*.55+mid*.30+.20*fract(sd*19.))*smoothstep(.3,.7,up)*(1.-smoothstep(5.,22.,dist))*plain*.6;alb=mix(alb,vec3(.20,.205,.170),li);met*=1.-li;}${REAL ? LICHB : ''}
N=tnorm(N,vP,uv,mix(vec3(0,0,1),un(m),${REAL ? '(pan_?.38:.85)' : '.85'}*(1.-fr)));
#ifdef INST
// a few petals the wind has left in the valleys
if(pan_&&dist<26.){vec2 q=vO.xz/.085+sd*31.,ic=floor(q);vec2 jo=vec2(h21(ic+3.1),h21(ic+7.7))-.5;float a=h21(ic+1.3)*6.28;vec2 d=(q-ic-.5-jo*.45)*.085;d=mat2(cos(a),sin(a),-sin(a),cos(a))*d;float w_=step(h21(ic),.55*smoothstep(.52,.66,FB(vP*.085+.7)*.8+mid*.2+.10*smoothstep(.60,.95,al_)))*smoothstep(1.,.75,length(d/vec2(.0165,.0115)));w_*=1.-smoothstep(12.,26.,dist);alb=mix(alb,mix(vec3(.50,.24,.28),vec3(.66,.42,.44),h21(ic+5.)),w_);met*=1.-w_;ro=mix(ro,.8,w_);}
N=normalize(mix(N,normalize(vR.xyz),mix(.0,.78,smoothstep(8.,40.,dist))));G=normalize(mix(G,normalize(vR.xyz),.55*smoothstep(.2,-.7,hy)));
#endif
if(vC.b>.5){vec2 q=vU;float r=length(q),a=atan(q.y,q.x);float pet=abs(cos(a*4.)),hh=0.;float rp=.30+.38*pow(pet,.55);hh=smoothstep(rp+.05,rp-.05,r)*(.55+.45*smoothstep(0.,.5,abs(sin(a*4.))))*.012;hh+=smoothstep(.24,.18,r)*.010;hh+=smoothstep(.76,.82,r)*.016;N=bump(G,vP,hh*2.);alb*=mix(.6,1.15,sat(hh*70.));}
ao*=mix(.75,1.,m.a);${REAL ? 'ao=mix(ao,1.,.45*smoothstep(.22,-.12,dot(G,uSun)));' : ''}
if(vC.b>.1&&vC.b<.5){alb=mix(vec3(.160,.126,.102),vec3(.265,.208,.166),fin)*(.7+.6*mid)*uK.x;if(vC.b>.25)alb*=vec3(.52,.58,.68);ro=.95;met=0.;}   // a fresh break and the inside
${sh ? `// shards in the air (vS.w = 1): they fly through sunlit dust, which lights them from all sides. Skin paler (uSh.x), fresh breaks light as new clay (uSh.y)
if(vC.b<.1){alb*=mix(1.,uSh.x,vS.w);met*=1.-.5*vS.w;}else if(vC.b<.215)alb=mix(vec3(.44,.345,.265),vec3(.66,.55,.44),fin)*(.72+.5*mid)*uSh.y;else if(vC.b<.25)alb=mix(vec3(.17,.140,.118),vec3(.40,.325,.262),h1)*(.6+.8*fin)*uSh.y;else alb=mix(vec3(.20,.172,.150),vec3(.34,.290,.245),smoothstep(.30,.66,scr))*(.42+1.35*l)*mix(.70,1.20,fin)*uSh.y;
emi=uSh.w*vS.w;` : ''}
// the low sun is many times stronger than the sky: what faces it would turn to sand and the rest to black. So its share is smaller here (uO.x), the light of the sky stays whole
{vec3 sL=normalize(mix(uSunJ,uSun,smoothstep(130.,260.,dist)));float a=dot(N,sL),b=dot(G,sL),tw=min(uBd*smoothstep(.30,.88,dot(normalize(vP-uCam),uSun)),1.)*(1.-.75*smoothstep(.42,.72,b)*mix(.25,1.,smoothstep(.34,.62,n3(vP*1.15)*.65+n3(vP*4.3)*.35))),lm;{float fa=smoothstep(70.,150.,dist);alb*=mix(vec3(1.),vec3(.78,.84,.96),fa*smoothstep(-.05,.25,b));tw=max(tw,.88*fa);}float cr=uCr*top_*(1.-smoothstep(20.,42.,dist)),sh_=mix(uO.x,.95,cr);tw*=1.-.7*cr;lm=uO.w*(1.-.8*tw)*(1.+1.8*cr)${sh ? '*mix(1.,uSh.z,vS.w)' : ''};alb*=mix(${REAL ? 'vec3(4.3,4.0,3.5)' : '1.85'},${REAL ? 'vec3(1.)' : '1.'},smoothstep(-.12,.22,b));if(a>0.){float q=smoothstep(0.,.30,a);alb*=mix(vec3(1.),${REAL ? 'vec3(.51,.65,.92)' : 'vec3(.86,.94,1.05)'},q*(1.-met));ro=mix(ro,.86,q*.8);N=normalize(N-sL*(a-lm*(1.-exp(-a*sh_/lm))));}if(b>.1)G=normalize(G-sL*(b-.1)*(1.-sh_)*.8);b=dot(G,sL);if(b>.02)G=normalize(G-sL*(b-.02)*tw);${sh ? 'G=normalize(G+vec3(0.,2.2,0.));' : ''}}   // tw: looking towards the sun the whole roof would glow like sand
#ifndef INST
{float q=smoothstep(.30,.56,n3(vP*1.3)*.6+n3(vP*5.1)*.4)*(1.-smoothstep(30.,60.,dist));G=normalize(G+vec3(0.,(1.1+.6*q)*(1.-smoothstep(30.,60.,dist)),0.));}   // the edge of gold of core.js would run along the whole ridge like a neon tube: here it is off, far roofs keep it
#endif
`)})
  const WOOD = `vec2 wu=vec2(vU.y,vU.x);`
  const redM = (a,b,up) => mat({name:'tred', color:true, shroud:SH, uni:{uA:val(new T.Vector3(...a)), uB:val(new T.Vector3(...b)), uC:val(new T.Vector3(...up)), tP:tx[2], tPn:tx[3], tW:tx[4]}, decl:'uniform sampler2D tP,tPn,tW;uniform vec3 uA,uB,uC;'+LIB, frag:WOOD+`
vec2 uv=wu*vec2(.55,.9);vec4 c=texture(tP,uv),m=texture(tPn,uv),c2=texture(tP,wu*vec2(.13,.21)+.37);float big=n3(vP*.8+vC.r*9.),fin=n3(vP*vec3(14.,3.,14.));
float bare=smoothstep(.04,.13,c.r-c.b*1.05)*smoothstep(.42-.35*vC.g,.70-.25*vC.g,big*.7+c2.a*.5);vec4 g1=texture(tW,vU*vec2(1.1,.45)+vC.r*3.),g2=texture(tW,vU*vec2(.42,.17)+vC.r*5.);float grain=g1.a,crack=smoothstep(.30,.12,g2.a)*(1.-vC.b);
vec3 fl=normalize(cross(dFdx(vP),dFdy(vP)));float ed=smoothstep(.975,.90,abs(dot(fl,G)))*smoothstep(.25,.55,n3(vP*5.)*.6+n3(vP*23.)*.5);bare=max(bare,ed*.9);
vec3 paint=mix(uA,uB,sat(big*.8+vC.r*.4));paint*=(.12+.75*c.a+.85*grain)*(.8+.4*fin);paint=mix(paint,uC,sat(N.y)*.5*n3(vP*3.));
vec3 wood=mix(vec3(.10,.058,.036),vec3(.19,.130,.088),c.g*2.)*(.6+.8*c.a);
alb=mix(paint,wood,bare*.85);ro=mix(.92,.98,bare);float streak=n3(vec3(vU.x*9.+vC.r*50.,vU.y*.22,vC.r*7.));alb*=mix(.62,1.12,streak);alb*=1.-.72*crack;ao*=1.-.5*crack;
float dirt=smoothstep(.55,.85,n3(vP*vec3(2.5,.35,2.5))*.7+n3(vP*7.)*.4);alb*=1.-.6*dirt;
if(vC.b>.5){float r=length(vU-floor(vU+.5));alb=mix(vec3(.20,.13,.075),vec3(.34,.25,.16),.5+.5*sin(r*170.+fb2(vU*9.)*6.));alb*=.55+.6*c.a;ro=.85;}
N=tnorm(N,vP,uv,mix(vec3(0,0,1),un(m),1.));N=bump(N,vP,(g2.a*.008+g1.a*.003)*(1.-vC.b));
`+(REAL ? REDB : '')}), red = redM([.080,.0085,.0070], [.155,.0165,.0105], [.13,.050,.035]), dred = redM([.090,.018,.010], [.185,.038,.018], [.15,.075,.05])
  const wood = mat({name:'twood', color:true, shroud:SH, uni:{tP:tx[4], tPn:tx[5]}, decl:'uniform sampler2D tP,tPn;'+LIB, frag:WOOD+`
vec2 uv=vU*vec2(.9,.55);vec4 c=texture(tP,uv),m=texture(tPn,uv);float big=n3(vP*.7+vC.r*17.),l=dot(c.rgb,vec3(.33));
vec3 w=mix(vec3(.050,.027,.015),vec3(.165,.090,.050),sat(vC.r*.75+big*.4));alb=w*(.35+3.4*l);
alb=mix(alb,vec3(.23,.205,.175)*(.4+3.*l),sat(vC.g*.8*big+.35*sat(N.y)*n3(vP*2.)));ro=.84+.14*c.a;
if(vC.b>.5){float r=length(vU-floor(vU+.5));alb=mix(vec3(.22,.14,.075),vec3(.42,.30,.18),.5+.5*sin(r*150.+fb2(vU*9.)*7.));alb*=.45+1.7*l;ro=.85;}
N=tnorm(N,vP,uv,mix(vec3(0,0,1),un(m),1.1));
`+(REAL ? WOODB : '')})
  // windows: some open and dark with a lamp deep inside, the others warm paper. vC.b = 1: paper of a hanging lantern
  const paper = mat({name:'paper', color:true, shroud:SH, side:T.DoubleSide, frag:`float f=fb2(vP.xy*3.+vP.z),g=fb2(vU*vec2(40.,22.));
if(vC.b>.5){alb=vec3(.85,.235,.045)*(.85+.3*f);emi=3.6*(.45+1.1*exp(-dot(vU-vec2(.5,.4),vU-vec2(.5,.4))*7.));ro=.9;}else{vec2 d=vec2(vU.x-.5,(vU.y-.45)*.8);float lamp=exp(-dot(d,d)*4.5),on=step(.60,vC.r);ro=.95;alb=mix(vec3(.030,.018,.011),vec3(.40,.235,.115)*(.8+.35*g)*(.85+.3*f),on);emi=mix(.9*exp(-dot(vU-vec2(.5,.62),vU-vec2(.5,.62))*18.),(.35+1.5*lamp)*vC.r,on);if(on<.5)alb=mix(alb,vec3(1.,.48,.17),exp(-dot(vU-vec2(.5,.62),vU-vec2(.5,.62))*22.));}`})
  const plaster = mat({name:'plaster', color:true, shroud:SH, frag:REAL ? LIMEB : `float a=fb3(vP*1.3),b=fb3(vP*vec3(6.,1.2,6.));alb=mix(vec3(.30,.265,.22),vec3(.44,.40,.345),a)*(1.-.45*smoothstep(.45,.8,b));ro=.92;N=bump(N,vP,.004*fb3(vP*14.));`})
  const metal = mat({name:'bronze', color:true, shroud:SH, frag:`float a=fb3(vP*5.),b=n3(vP*40.);float p=smoothstep(.42,.62,a+.15*b);alb=mix(vec3(.42,.27,.12),vec3(.09,.15,.125),p);met=1.-p;ro=mix(.38,.75,p);`})
  const stone = mat({name:'tstone', color:true, shroud:SH, decl:'\n#define FB(p) textureLod(tN3,p,0.).a\n', frag:`float a=FB(vP*.35),b=FB(vP*3.1),c=FB(vP*9.),sd=vC.r,h1=fract(sd*17.3),h2=fract(sd*41.7);alb=mix(vec3(.082,.080,.080),vec3(.190,.178,.164),smoothstep(.34,.64,a)*.55+h1*.5)*(.45+.7*b+.45*c);alb=mix(alb,alb*vec3(1.18,.96,.76),step(.72,h2)*.8);alb*=mix(1.,.45,smoothstep(.50,.64,FB(vP*vec3(.55,.07,.55)))*(1.-smoothstep(.5,.9,G.y)));
float top_=smoothstep(.75,.95,G.y);vec2 pq=vec2(vP.x*.9+vP.z*.3,vP.z*.9-vP.x*.3)/vec2(1.9,1.25);pq.x+=.5*mod(floor(pq.y),2.)+.35*n2(vec2(floor(pq.y),3.));pq+=(vec2(FB(vP*.3+2.),FB(vP*.3+5.))-.48)*.5;vec2 pf=abs(fract(pq)-.5);float jt=max(smoothstep(.455,.49,pf.x),smoothstep(.44,.485,pf.y))*top_;alb=mix(alb,alb*mix(.70,1.45,h21(floor(pq)))*vec3(1.,.98,.95),top_);
float ms=max(smoothstep(.53-.09*top_-.06*G.y,.66-.09*top_,FB(vP*.16+.31)*.62+b*.24+a*.16),jt*.95);alb=mix(alb,mix(vec3(.022,.030,.010),vec3(.085,.100,.034),sat(c*1.7-.35)),ms*.92);
float fl=smoothstep(.56,.62,FB(vP*1.9+.7)*.72+FB(vP*.12)*.28)*top_;alb=mix(alb,vec3(.50,.25,.28),fl*.65);ro=.90;N=bump(N,vP,.030*a+.014*b+.005*c-.03*jt+.010*ms);`})
  return {tile:tile(false), tileI:tile(true), dred, shard:(k,tk) => tile(false, k, tk), red, wood, paper, plaster, metal, stone}
}
const lum = {}
// ---- pieces of buildings. M = {red, wood, tile, paper, plaster, metal, stone}: lists of geometry
const armPoly = (l,h) => [[-l+.17,0],[l-.17,0],[l-.07,h*.18],[l,h*.5],[l,h],[-l,h],[-l,h*.5],[-l+.07,h*.18]]
// tile row pieces
const coverProf = (r,m,y=0,st=STL,f=FLAT) => [[-r, y-st, -1, 0, .1], ...arc(r, m, -Math.PI*.5, Math.PI*.5, 0).map(([a,b,c,d]) => { const l = Math.hypot(c*f, d); return [a, y+b*f, c*f/l, d/l, .35+.65*clamp(d*1.4, 0, 1)] }), [r, y-st, 1, 0, .1]], panProf = (p=PITCH,r=RAD,st=STL) => [[r*.62, .026-st, .28, .96, 0],[p/2, -.006-st, 0, 1, .15],[p-r*.62, .026-st, -.28, .96, 0]]   // fifth number: 1 on the crest, 0 in the valley
function disc(G,o,x,y,z,r,seed,d=.05) {      // round end tile with a flower
  const N = 18, c = [seed, .5, 1, 1], rings = [0, .78, .80, .97, 1], hgt = [.0, .0, .012, .012, .0].map(v => v*r/.1), L = []
  for (let k = 0;k < rings.length;k++) { const a = []; for (let i = 0;i <= N;i++) { const t = i/N*2*Math.PI, co = Math.cos(t)*rings[k], si = Math.sin(t)*rings[k]; a.push(G.v(add(add(add(o, x, co*r), y, si*r), z, hgt[k]), k === 4 ? nrm(add(add(mul(x, co), y, si), z, .7)) : z, co, si, c)) } L.push(a) }
  const hand = dot(cross(x, y), z) > 0, Q = (a,b,c2,d2) => hand ? G.q(a, b, c2, d2) : G.q(a, d2, c2, b)
  for (let k = 0;k < rings.length-1;k++) for (let i = 0;i < N;i++) Q(L[k][i], L[k+1][i], L[k+1][i+1], L[k][i+1])
  G.lathe(add(o, z, -d), [[0, 0], [r, 0], [r, d]], N, seed, .5, [x, mul(z, 1), y], 0)
}
const flat = (G,a,b,c,d,n,col,uv=[[0,0],[1,0],[1,1],[0,1]]) => { const P = [a,b,c,d].map((p,i) => G.v(p, n, uv[i][0], uv[i][1], col)); dot(cross(sub(b, a), sub(c, a)), n) > 0 ? G.q(...P) : G.q(P[0], P[3], P[2], P[1]) }
// one row of tiles from the low end: S(k) = frame at the k-th joint
function row(G,S,n,seed,{m=6,pan=true,end=true,lip=0,kind=0}={}) {
  G.chain(S, n, coverProf(RAD, m, .0), {step:.010, lip, seed, wear:.5, lead:.02, kind})
  if (pan) G.chain(k => S(k), n, panProf(), {step:.014, lip:0, seed:seed+3.3, lead:.02, jit:.003, kind})
  if (end) { const a = S(0), b = S(1), z = nrm(sub(a.o, b.o)); disc(G, add(add(a.o, z, .035), a.n, .008), a.r, a.n, z, RAD*1.13, hs(seed, 2)); if (pan) G.box(add(add(add(a.o, a.r, PITCH/2), a.n, -.03), z, .03), a.r, a.n, z, PITCH-RAD*1.5, .075, .025, .006, hs(seed, 5)) }
}
// a big ridge along frames fr(k), joints of about .45 m: flat tiles in layers, a round one on top
function ridge(G,fr,n,{k=1,layers=3,seed=1,ends=[0, 0],m=10,skip=null}={}) {
  const h = .078*k, r0 = .175*k, yc = layers*h+.05*k
  for (let i = 0;i < layers;i++) { const w = (.31-.030*i+(i === layers-1 ? .050 : 0))*k, y0 = i*h-.02, y1 = (i+1)*h-.010; G.chain(q => fr(clamp(q+(i%2)*.5, 0, n)), n, [[-w,y0,-1,0],[-w,y1-.014,-1,.15],[-w+.018,y1,-.2,1],[w-.018,y1,.2,1],[w,y1-.014,1,.15],[w,y0,1,0]], {step:.005, lip:0, seed:seed+i*3.7, lead:.0, jit:.009, skip:i < layers-2 ? null : skip}) }
  G.chain(fr, n, arc(r0, m, -Math.PI*.62, Math.PI*.62, yc), {step:.016*k, lip:0, wear:.85, seed:seed+50, lead:.02, jit:.007, skip})
  const R = .30*k; for (const e of [0, 1]) if (ends[e]) { const a = fr(e ? n : 0), b = fr(e ? n-1 : 1), z = nrm(sub(a.o, b.o)), y = nrm(sub(a.n, mul(z, dot(a.n, z)))), x = nrm(cross(y, z)), c = add(add(a.o, y, yc*.72), z, .10*k); disc(G, c, x, y, z, R*ends[e], hs(seed, e), .22*k); G.lathe(add(c, z, -.34*k), [[R*.9*ends[e], 0], [R*1.08*ends[e], .03], [R*1.10*ends[e], .11], [R*1.0*ends[e], .15]], 22, .4, .5, [x, z, y]) }
}
// the knob on a corner of a ridge: a block that swallows the ends of both ridges, a neck, a ring and a flat ball. up = y
function finial(G,p,k=1,h=0,seed=1,B=G) { const x = [Math.cos(h), 0, Math.sin(h)], z = [-Math.sin(h), 0, Math.cos(h)]; G.noend = true; G.box(add(p, Y, .16*k), x, Y, z, .62*k, .62*k, .62*k, .07*k, hs(seed, 1), .7); G.noend = false; B.lathe(add(p, Y, .46*k), [[.35*k, 0*k], [.37*k, .05*k], [.28*k, .09*k], [.25*k, .15*k], [.31*k, .19*k], [.385*k, .27*k], [.405*k, .36*k], [.375*k, .46*k], [.3*k, .56*k], [.2*k, .64*k], [.11*k, .71*k], [.05*k, .78*k], [.018*k, .85*k], [0*k, .865*k]], 24, hs(seed, 2), .5) }
function bracket(M,p,out,al,tiers=2,k=1) {       // p = top of the column
  const {red,wood} = M, sd = hs(p[0]*3.1, p[2]*1.7); red.box(add(p, Y, .13*k), al, Y, out, .42*k, .26*k, .42*k, .03, sd)
  let y = .26*k, reach = 0
  for (let i = 0;i < tiers;i++) { reach = (.50+.46*i)*k
    red.prism(add(add(p, Y, y), out, i*.46*k), al, Y, out, armPoly((.78-.06*i)*k, .17*k), .15*k, hs(sd, i), .3); red.prism(add(add(p, Y, y), out, reach*.5-.12*k), out, Y, al, armPoly(reach*.5+.36*k, .17*k), .15*k, hs(sd, i+4), .3)
    for (const [a,o] of [[-.66, i*.46],[.66, i*.46],[0, reach/k+.10],[0, 0]]) red.box(add(add(add(p, Y, y+.235*k), al, a*k), out, o*k), al, Y, out, .22*k, .14*k, .22*k, .02, hs(sd, a+i))
    y += .31*k }
  return [y, reach]
}
// a wall with columns from p0 to p1 (floor level), out = outside
function wall(M,p0,p1,out,{bay=2.6,H=3.9,lit=1,tiers=2,k=1,seed=1,cols=true,detail=1}={}) {
  const L = len(sub(p1, p0)), al = mul(sub(p1, p0), 1/L), n = Math.max(1, Math.round(L/bay)), b = L/n, at = (x,y,o=0) => add(add(add(p0, al, x), Y, y), out, o), {red,wood,paper,plaster,metal} = M
  const bar = (G,x0,x1,y,o,h,d,s) => G.box(at((x0+x1)/2, y, o), al, Y, out, x1-x0, h, d, .012, s, .4)
  for (let i = 0;i <= n;i++) if (cols) { red.post(at(i*b, 0), .20*k, H, 18, hs(seed, i), .55); bracket(M, at(i*b, H), out, al, tiers, k); for (const y of [.95, 2.82]) metal.lathe(at(i*b, y, .20*k+.035), [[.075, 0], [.07, .02], [.03, .045], [0, .05]], 10, .5, .5, [al, out, Y]) }
  bar(red, -.3, L+.3, .11, 0, .22, .26, .1); bar(red, -.35, L+.35, .95, .1, .15, .14, .2); bar(red, -.35, L+.35, 2.82, .1, .19, .16, .3); bar(red, -.4, L+.4, H-.14, 0, .26, .24, .4)
  for (let i = 0;i < n;i++) { const x0 = i*b+.2, x1 = (i+1)*b-.2, w = x1-x0, xm = (x0+x1)/2, on = lit*(.35+.65*hs(seed+i, 7))
    wood.box(at(xm, .55, -.02), al, Y, out, w, .66, .05, .008, hs(seed, i+20), .5); for (const f of [-.25, .25]) wood.box(at(xm+w*f, .55, .02), al, Y, out, .07, .62, .05, .01, hs(seed, i+30))
    flat(paper, at(x0, 1.02, -.05), at(x1, 1.02, -.05), at(x1, 2.73, -.05), at(x0, 2.73, -.05), out, [on, 0, 0, 1])
    const nv = Math.round(w/(.15*(detail ? 1 : 2))); for (let j = 0;j <= nv;j++) wood.box(at(x0+w*j/nv, 1.875, 0), al, Y, out, j%Math.round(nv/2) ? .026 : .075, 1.71, j%Math.round(nv/2) ? .03 : .06, .004, hs(seed+i, j), .2)
    for (let j = 0;j <= 4;j++) wood.box(at(xm, 1.04+j*.42, .004), al, Y, out, w, j%4 ? .024 : .07, j%4 ? .03 : .06, .004, hs(seed+i, j+9), .2)
    flat(plaster, at(x0-.1, 2.9, -.03), at(x1+.1, 2.9, -.03), at(x1+.1, H-.2, -.03), at(x0-.1, H-.2, -.03), out, [.5, .5, 0, 1])
    red.box(at(xm, 3.25, .02), al, Y, out, .20, .66, .08, .01, hs(seed, i+40), .4)
    if (cols) { flat(plaster, at(x0-.1, H, -.03), at(x1+.1, H, -.03), at(x1+.1, H+1.8*k, -.03), at(x0-.1, H+1.8*k, -.03), out, [.4, .5, 0, 1]); red.box(at(xm, H+.18, 0), al, Y, out, .13, .36, .12, .015, .3); red.box(at(xm, H+.42, 0), al, Y, out, .26, .15, .24, .02, .6) }
  }
  if (cols) { bar(red, -.6, L+.6, H+.62*k, 0, .2, .2, .5); bar(red, -.9, L+.9, H+.31*tiers*k+.36*k, (.5+.46*(tiers-1))*k+.1, .22, .2, .6) }
}
function railing(M,p0,p1,out,{h=1.0,gap=2.2,seed=1,over=.5}={}) {
  const L = len(sub(p1, p0)), al = mul(sub(p1, p0), 1/L), n = Math.max(1, Math.round(L/gap)), at = (x,y,o=0) => add(add(add(p0, al, x), Y, y), out, o), {wood,metal} = M
  for (let i = 0;i <= n;i++) { const q = at(i*L/n, 0), big = i === 0 || i === n || i%4 === 0; wood.box(add(q, Y, (big ? h+.16 : h*.92)/2), al, Y, out, big ? .19 : .10, big ? h+.16 : h*.92, big ? .19 : .10, .02, hs(seed, i), .5)
    if (big) metal.lathe(add(q, Y, h+.15), [[.115, 0], [.115, .05], [.08, .07], [.075, .10], [.125, .16], [.13, .21], [.09, .27], [.035, .31], [.012, .37], [0, .38]], 14)
    if (i < n) for (const f of [.33, .67]) wood.box(at((i+f)*L/n, h*.36), al, Y, out, .06, h*.62, .06, .01, hs(seed, i+f)) }
  wood.beam(at(-over, h*.93), at(L+over, h*.93), .10, .09, Y, .03, hs(seed, 90)); wood.beam(at(-over*.8, h*.66), at(L+over*.8, h*.66), .07, .06, Y, .01, hs(seed, 91)); wood.beam(at(-over*.6, h*.12), at(L+over*.6, h*.12), .09, .10, Y, .01, hs(seed, 92))
}
// A roof over a rectangle: ridge along local x. A, B = half size of the eaves, H height, D1 = depth of the hipped part (B = pure hip, less = with a gable above), over = how far the eaves stand out. sides = which slopes to build (0 front +z, 1 right +x, 2 back, 3 left)
function roof(M,G0,y0,{A,B,H,D1=B,over=2.2,up=1.0,C=6,sides=[0,1,3],m=5,raf=.46,rk=1,lip=0}) {
  const {tile,red,wood,plaster,metal} = M, prof = d => { const x = d/B; return H*(.50*x+.50*x*x*x*.55+.225*x*x) }, N = [Z, X, mul(Z, -1), mul(X, -1)], Tg = [X, mul(Z, -1), mul(X, -1), Z], ex = [A, B, A, B], ou = [B, A, B, A]
  const crn = (q,a) => { const c = clamp((ex[q]-Math.abs(a))/C, 0, 1); return Math.pow(1-c, 2.3) }
  const P = (q,a,d) => { const g = crn(q, a)*Math.pow(1-clamp(d/B, 0, 1), 2), o = ou[q]-d+.45*up*g; return add(add([0, y0+prof(d)+up*g, 0], N[q], o), Tg[q], a+Math.sign(a)*.45*up*g) }
  const F = (q,a,d) => { const o = P(q, a, d), r = mul(sub(P(q, a+.05, d), P(q, a-.05, d)), 10), l = nrm(sub(P(q, a, d+.06), P(q, a, d-.06))); let n = nrm(cross(r, l)); if (n[1] < 0) n = mul(n, -1); return {o, r, n} }
  for (const q of sides) {
    const long = q%2 === 0, dm = long ? B : D1, E = ex[q], nr = Math.floor(E/PITCH)
    for (let j = -nr;j <= nr;j++) { const a = j*PITCH, c = E-Math.abs(a); let d1 = Math.min(dm, c); if (long && D1 < B && Math.abs(a) <= A-D1+.35) d1 = B; if (d1 < .3) continue; const st = COVER*(tile.lite ? 2 : .96), n = Math.max(1, Math.round(d1/st)); row(tile, k => F(q, a, Math.max(0, k*d1/n)), n, j*7.7+q*101, {m, lip, kind:.04}) }
    // under the eaves: boards, two layers of rafters, edge boards
    const wallD = over, nS = Math.ceil(E*2/1.2)
    for (let i = 0;i < nS;i++) { const a0 = -E+i*2*E/nS, a1 = -E+(i+1)*2*E/nS, g = (a,d) => add(P(q, clamp(a, -E+d, E-d), d), Y, -.10); flat(wood, g(a0, 0), g(a1, 0), g(a1, wallD+.6), g(a0, wallD+.6), [0, -1, 0], [hs(i, q), .3, 0, 1], [[0,a0],[0,a1],[1.5,a1],[1.5,a0]])
      for (const [d,y,h,w] of [[.03,-.075,.11,.09],[.16,-.16,.08,.16],[over*.46,-.24,.10,.12]]) wood.beam(add(P(q, a0, d), Y, y), add(P(q, a1, d), Y, y), w, h, Y, .012, hs(i*3, d), .4, .01) }
    const rn = Math.floor((E-.12)/raf)
    for (let j = -rn;j <= rn;j++) { const a = j*raf, c = E-Math.abs(a), d1 = Math.min(wallD+.4, c), sd = hs(j, q+5); if (d1 > .3) red.beam(add(P(q, a, .10), Y, -.21), add(P(q, a, d1), Y, -.19), .085, .10, Y, .008, sd, .35); const c0 = over*.44; if (d1 > c0+.2) red.beam(add(P(q, a, c0), Y, -.35), add(P(q, a, d1), Y, -.31), .10, .12, Y, .008, hs(sd, 1), .35) }
  }
  // ridges: top, hips, gable ends
  const xr = A-D1, sp = (f,L,s=.45) => { const n = Math.max(2, Math.round(L/s)); return [k => f(clamp(k/n, 0, 1)), n] }, fr = (f,k,n) => { const e = .004, o = f(k), t = nrm(sub(f(Math.min(1, k+e)), f(Math.max(0, k-e)))), r = nrm(cross(t, n)); return {o, r, n:nrm(cross(r, t))} }
  if (xr > .3) { const top = k => { const x = (k*2-1)*(xr+.42); return [x, y0+prof(B)-.10+.24*up*Math.pow(Math.abs(k*2-1), 3), 0] }, [g,n] = sp(k => fr(top, k, Y), 2*xr); ridge(tile, g, n, {k:1.35*rk, layers:4, seed:9, ends:[1.5, 1.5]}); for (const e of [-1, 1]) finial(tile, add(top(e > 0 ? .985 : .015), Y, .05), 1.15*rk, 0, 5+e) }
  const hips = [[1,1],[-1,1],[1,-1],[-1,-1]].filter(([sx,sz]) => sides.includes(sz > 0 ? 0 : 2) || sides.includes(sx > 0 ? 1 : 3))
  for (const [sx,sz] of hips) { const dTop = D1 < B ? D1 : B-.05, h = k => { const d = k*dTop+.02, g = Math.pow(1-clamp(d/B, 0, 1), 2)*Math.pow(1-clamp(d/C, 0, 1), 2.3); return [sx*(A-d+.45*up*g), y0+prof(d)+up*g+.03, sz*(B-d+.45*up*g)] }, [g,n] = sp(k => fr(h, k, Y), dTop*1.5); ridge(tile, g, n, {k:.92*rk, layers:4, seed:21+sx+sz*3, ends:[1.05, 0]})
    wood.beam(add(h(0), Y, -.26), add(h(Math.min(1, (over+.4)/dTop)), Y, -.30), .2, .26, Y, .02, .5, .4) }
  if (D1 < B) for (const sx of [1, -1]) if (sides.includes(sx > 0 ? 1 : 3)) {
    const x = sx*(xr-.35), nS = 7, d2 = i => D1+(B-D1)*i/nS
    for (const sz of [1, -1]) { for (let i = 0;i < nS;i++) { const a = d2(i), b = d2(i+1), p = [x, y0+prof(a)-.12, sz*(B-a)], q = [x, y0+prof(b)-.12, sz*(B-b)]; flat(plaster, [x, y0+prof(D1), sz*(B-a)], [x, y0+prof(D1), sz*(B-b)], q, p, [sx, 0, 0], [.5, .5, 0, 1]); wood.beam([x+sx*.62, p[1]-.02, p[2]], [x+sx*.62, q[1]-.02, q[2]], .12, .42, Y, .02, .4, .5, .03) }
      const v = k => { const d = mix(D1, B-.1, k); return [sx*(xr+.28), y0+prof(d)+.05, sz*(B-d)] }, [g,n] = sp(k => fr(v, k, Y), (B-D1)*1.4); ridge(tile, g, n, {k:.85*rk, layers:3, seed:31+sx+sz, ends:[1, 0]}) }
    red.box([x+sx*.1, y0+prof(D1)+.35, 0], X, Y, Z, .3, .3, 2*(B-D1)-1.2, .02, .4); red.box([x+sx*.1, y0+(prof(B)+prof(D1))/2, 0], X, Y, Z, .25, prof(B)-prof(D1)-.3, .3, .02, .6); metal.lathe([x+sx*.72, y0+prof(B)-.75, 0], [[.26, 0], [.24, .03], [.1, .07], [0, .08]], 12, .5, .5, [Z, mul(X, sx), Y])
  }
  return {prof, P}
}
const stack = (M,p,out,al,n,k=1) => { let y = 0; for (let i = 0;i < n;i++) { const l = (.55+.62*i)*k, h = .34*k; M.red.prism(add(add(p, Y, y), out, l*.32), out, Y, al, armPoly(l, h), .42*k, hs(p[0]+i, p[2]), .5, .02); y += h+.02; if (i < n-1) M.red.box(add(add(p, Y, y+.07), out, l*1.0), al, Y, out, .5*k, .14*k, .5*k, .02, hs(p[2], i)), y += .14*k } return y }
// a hanging lantern, top of its chain at p
function lantern(M,p,k,seed) {
  const {metal,paper} = M, y = -.55*k; metal.lathe(add(p, Y, y+.02), [[.012, 0], [.012, .55*k]], 5); metal.lathe(add(p, Y, y-.10*k), [[.27*k, 0], [.24*k, .025*k], [.13*k, .07*k], [.05*k, .13*k], [0, .15*k]], 6, .3); metal.lathe(add(p, Y, y-.56*k), [[0, -.06*k], [.08*k, -.05*k], [.16*k, 0], [.17*k, .04*k], [0, .045*k]], 6, .3)
  const G = paper, n = 6, a = [], P = (i,h,r) => { const t = i/n*2*Math.PI; return add(p, [Math.cos(t)*r*k, y-.52*k+h*k, Math.sin(t)*r*k]) }; for (let i = 0;i < n;i++) { const t = (i+.5)/n*2*Math.PI, o = [Math.cos(t), 0, Math.sin(t)]; flat(G, P(i, 0, .15), P(i+1, 0, .15), P(i+1, .42, .19), P(i, .42, .19), o, [.5, .5, 1, 1]); metal.beam(P(i, 0, .155), P(i, .42, .195), .018*k, .018*k, Y, .003) }
}
// a terrace of old fitted stones, wider at its foot. local frame, top at y = 0, +z = front. Every face is cut into rough polygons (voronoi cells, larger further down), each one a stone of its own that stands out a little
function terrace(M,{a,b,bot=-20,seed=1,sides=[0,1,3]}) {
  const {stone} = M, off = y => .13*y+.0045*y*y, N = [Z, X, mul(Z, -1), mul(X, -1)], Tg = [X, mul(Z, -1), mul(X, -1), Z], R = rng(seed*77), D9 = Math.min(-bot, 24)
  for (const q of sides) { const E = q%2 ? b : a, D = q%2 ? a : b, P = []
    for (let y = .05;y < D9;) { const h = .62+.035*y+.25*R(), W = E+off(y); for (let x = -W;x < W;) { const w = h*(.95+.9*R()); P.push([x+w*(.25+.5*R()), y+h*(.15+.7*R()), h]); x += w } y += h*.86 }
    for (const [cx,cy,h] of P) { let L = [[-h*1.5,-h*1.3],[h*1.5,-h*1.3],[h*1.5,h*1.3],[-h*1.5,h*1.3]]; const cut = (nx,ny,d) => { const O = []; L.forEach((p,k) => { const r = L[(k+1)%L.length], u = p[0]*nx+p[1]*ny-d, v = r[0]*nx+r[1]*ny-d; if (u <= 0) O.push(p); if (u*v < 0) { const f = u/(u-v); O.push([p[0]+(r[0]-p[0])*f, p[1]+(r[1]-p[1])*f]) } }); L = O }
      for (const [qx,qy] of P) { const dx = qx-cx, dy = qy-cy, l = Math.hypot(dx, dy); if (l < 1e-6 || l > h*3.2) continue; cut(dx/l, dy/l, l/2-.012) } const W = E+off(cy); cut(1, 0, W-cx+.10); cut(-1, 0, W+cx+.10); cut(0, -1, cy-.02-.16*R()); if (L.length < 3) continue
      // turned, so that y points up; knocked off corners
      const po = L.flatMap((p,k) => { const n = L[(k+1)%L.length], m = L[(k+L.length-1)%L.length], f = .10+.12*R(); return [[p[0]+(m[0]-p[0])*f, p[1]+(m[1]-p[1])*f], [p[0]+(n[0]-p[0])*f, p[1]+(n[1]-p[1])*f]] }).map(([x,y]) => [x, -y]).reverse()
      const sl = .13+.009*cy, z = nrm(add(add(N[q], Y, sl+(R()-.5)*.14), Tg[q], (R()-.5)*.14)), x = nrm(sub(Tg[q], mul(z, dot(Tg[q], z)))), y = cross(z, x), dp = .9; stone.prism(add(add(mul(N[q], D+off(cy)-dp/2+.02+R()*R()*.26), Tg[q], cx), Y, -cy), x, y, z, po, dp, R(), .5, .07+.05*R()) }
    for (let i = 0, n = 6;i < n;i++) { const y0 = -bot*i/n, y1 = -bot*(i+1)/n, o0 = off(y0)-.20, o1 = off(y1)-.20, P = (sx,o,yy) => add(add(mul(N[q], D+o), Tg[q], sx*(E+o)), Y, -yy-.15); flat(stone, P(-1, o0, y0), P(1, o0, y0), P(1, o1, y1), P(-1, o1, y1), N[q], [.05, 0, 0, 1]) }
    // rim: worn slabs of different length and height, some are missing
    for (let x = -E-.1;x < E;) { const w = .8+1.5*R(); if (R() > .16) { const h = .30+.16*R(); stone.box(add(add(mul(N[q], D-.30+.16*R()), Tg[q], x+w/2), Y, -h/2+.05+.12*R()), nrm(add(add(Tg[q], Y, (R()-.5)*.07), N[q], (R()-.5)*.08)), Y, N[q], w-.04, h, .8+.25*R(), .07, R(), .5) } x += w } }
  stone.box([0, -.25, 0], X, Y, Z, 2*a-.3, .4, 2*b-.3, .05, .5, 1)
}
// what grows on the terraces: bushes and ivy over the rim, grass and ferns on the paving, one old pine. Shapes and material from the plants part
async function growth(ctx,g) {
  if (ctx.notrees) return
  const [{bush,curtain,fern,tuft,pine},{green}] = await Promise.all([import('./plantgen.js'), import('./plants.js')]), R = rng(4242), m = green(SH0), I = {}, GEO = {
    bush0:() => bush(301, {whorls:620, per:3, leaf:[.062,.040], tri:true, twigs:0}), bush1:() => bush(302, {whorls:620, per:3, leaf:[.062,.040], tri:true, twigs:0}), wall0:() => bush(311, {wall:true, hang:.9, lumps:10, whorls:700, per:3, leaf:[.075,.050], tri:true, twigs:0, stems:false}), wall1:() => bush(312, {wall:true, hang:1.4, lumps:12, whorls:800, per:3, leaf:[.075,.050], tri:true, twigs:0, stems:false}),
    ivy0:() => curtain(321, {low:true, strands:12, w:1.4, L:[.8,3.0]}), ivy1:() => curtain(322, {low:true, strands:14, w:1.7, L:[.6,2.2]}), fern:() => fern(331, {cut:1, pairs:9, wid:.34}), tuft:() => tuft(341, {seg:2}), pine0:() => pine(351, {wall:false, shoots:30, needles:9, nw:.0060, nl:.046, sides:5}) }
  const m4 = new T.Matrix4, q = new T.Quaternion, q2 = new T.Quaternion, put = (k,p,n,an,s) => { const nn = new T.Vector3(...n); q.setFromUnitVectors(new T.Vector3(0, 1, 0), nn); q2.setFromAxisAngle(new T.Vector3(0, 1, 0), an); (I[k] ||= []).push(m4.compose(new T.Vector3(...p), q.multiply(q2), new T.Vector3(s, s, s)).clone()) }
  for (const [s0,s1,t0,t1,y0,,seed] of TERR) { const o = K.at((s0+s1)/2), h = o.h+Math.PI/2, tt = (t0+t1)/2, a = (s1-s0)/2, b = (t1-t0)/2, ch = Math.cos(h), sh = Math.sin(h), O = [o.x+Math.cos(o.h)*tt, y0, o.z+Math.sin(o.h)*tt], W = (x,y,z) => [O[0]+x*ch-z*sh, O[1]+y, O[2]+x*sh+z*ch]
    for (const [nx,nz,E,D] of [[0,1,a,b],[1,0,b,a],[-1,0,b,a]]) for (let x = -E+.2;x < E;x += .55+1.1*R()) { const px = nx ? D*nx : x, pz = nx ? x : D*nz, an = Math.atan2(nx, nz)-h, c = R(), i = R() < .5 ? 0 : 1   // atan2: +z of the plant looks out of the wall
      if (c < .34) put('bush'+i, W(px-nx*.5, .02, pz-nz*.5), [0, 1, 0], R()*6.3, .55+.75*R()); else if (c < .62) put('wall'+i, W(px-nx*.02, -.10-.5*R(), pz-nz*.02), [0, 1, 0], an, .7+.8*R()); else if (c < .86) put('ivy'+i, W(px+nx*.12, .03, pz+nz*.12), [0, 1, 0], an, .9+.8*R()) }
    const cl = Array.from({length:5}, () => [(R()*2-1)*a*.9, (R()*2-1)*b*.9]); for (let i = 0;i < 70;i++) { const c = cl[i%5], x = clamp(c[0]+(R()+R()-1)*1.6, -a+.2, a-.2), z = clamp(c[1]+(R()+R()-1)*1.6, -b+.2, b-.2), k = R(); put(k < .62 ? 'tuft' : k < .92 ? 'fern' : 'bush0', W(x, -.05, z), [0, 1, 0], R()*6.3, k < .62 ? .8+1.0*R() : k < .92 ? .5+.4*R() : .4+.4*R()) }
    if (seed === 11) put('pine0', W(a-1.1, -.1, b-1.3), [0, 1, 0], 2.1, 4.6) }
  // on the rock beside the pagoda and under the halls
  try { for (const [k,x,y,z,nx,ny,nz,s] of (await (await fetch('./assets/temple/green.json')).json()).p) put(k, ny > .6 ? [x, y-.05, z] : [x+nx*.10, y+(k[0] === 'i' ? .5*s : 0), z+nz*.10], [0, 1, 0], ny > .6 ? R()*6.3 : Math.atan2(nx, nz), s) } catch (e) { console.warn('green.json', e.message) }
  for (const k in I) { const L = I[k], ge = GEO[k](), x = new Float32Array(L.length*4); for (let i = 0;i < L.length;i++) x.set([R(), .15+.5*R(), .30+.35*R(), R()], i*4); ge.setAttribute('aI', new T.InstancedBufferAttribute(x, 4)); const o = new T.InstancedMesh(ge, m, L.length); L.forEach((M,i) => o.setMatrixAt(i, M)); o.computeBoundingSphere(); o.userData.casc = 6; o.name = 'growth.'+k; g.add(o) }
}
// a hall: local frame, front = +z. a, b half size of the body, floor y, balc = balcony widths [front, right, back, left], stilts down to y0
function hall(M,{a,b,fl=0,H=3.9,over=2.3,rH=5.5,D1,up=1.1,balc=[2.4,2.4,0,2.4],y0=-26,bay=2.6,sides=[0,1,3],lit=1,k=1,m=5,seed=1,post=1.0,span=6.2,lip=0,detail=1,braces=1}) {
  const L0 = REAL ? [M.red, M.dred, M.wood].map(G => [G, G.k]) : null
  const {red,wood,metal,stone} = M, MU = {...M, red:M.dred}, A = a+over, B = b+over, c = [[-a,fl,b],[a,fl,b],[a,fl,-b],[-a,fl,-b]], N = [Z, X, mul(Z, -1), mul(X, -1)]
  for (const q of sides) wall(MU, c[q], c[(q+1)%4], N[q], {bay, H, lit, k, seed:seed+q*7, detail})
  const R = {A, B, H:rH, D1:D1 ?? B*.52, over, up, sides, m, lip}, pr = x => rH*(.50*x+.50*x*x*x*.55+.225*x*x); roof(MU, 0, fl+H+1.54*k-pr((over-1.06*k)/B), R)
  for (const q of sides) { const L = len(sub(c[(q+1)%4], c[q])), al = nrm(sub(c[(q+1)%4], c[q])), n = Math.max(1, Math.round(L/bay)); if (k > .9) for (let i = 0;i < n;i += 2) lantern(M, add(add(add(c[q], al, (i+.5)*L/n), N[q], 1.35), Y, H+.75), 1.5, seed+i+q) }
  // balcony
  const f0 = fl-.02, x0 = -a-balc[3], x1 = a+balc[1], z1 = b+balc[0], z0 = -b-balc[2]
  if (balc[0]) {
    const nb = Math.round((x1-x0)/.30); for (let i = 0;i < nb;i++) wood.box([x0+(i+.5)*(x1-x0)/nb, f0-.04, (b+z1)/2+.05], X, Y, Z, (x1-x0)/nb-.012, .07, z1-b+.22, .008, hs(i, seed), .8)
    for (const [q,xa,xb] of [[1,a,x1],[3,x0,-a]]) if (sides.includes(q)) { const n = Math.round((b-z0)/.3); for (let i = 0;i < n;i++) wood.box([(xa+xb)/2, f0-.04, z0+(i+.5)*(b-z0)/n], X, Y, Z, xb-xa+.2, .07, (b-z0)/n-.012, .008, hs(i, seed+q), .8) }
    for (const [p,q,o] of [[[x0,0,z1],[x1,0,z1],Z],[[x1,0,z1],[x1,0,z0],X],[[x0,0,z0],[x0,0,z1],mul(X, -1)]]) {
      if (o[0] && !sides.includes(o[0] > 0 ? 1 : 3)) continue; const L = len(sub(q, p)), al = nrm(sub(q, p)), at = (x,y,w=0) => add(add(add([p[0], f0, p[2]], al, x), Y, y), o, w)
      wood.beam(at(-.5, -.19), at(L+.5, -.19), .20, .24, Y, .02, .7, .5); red.beam(at(-.8, -.95, -.55), at(L+.8, -.95, -.55), .34, .42, Y, .03, .4, .6)
      const n = Math.round(L/.62); for (let i = 0;i <= n;i++) wood.box(at(i*L/n, -.52, -.85), al, Y, o, .20, .30, 2.5, .025, hs(i, seed+3), .4)                    // joists, their ends stand out
      railing(M, at(.15, 0, -.12), at(L-.15, 0, -.12), o, {seed:seed+4})
    }
  } else red.beam([x0, f0-.2, z1], [x1, f0-.2, z1], .3, .36)
  // underside of the floor
  { const yb = f0-.30; wood.box([(x0+x1)/2, yb, (z0+z1)/2], X, Y, Z, x1-x0-.5, .12, z1-z0-.5, .02, .3, .8); const n = Math.round((x1-x0)/1.1); for (let i = 0;i <= n;i++) wood.box([x0+.3+(x1-x0-.6)*i/n, yb-.24, (z0+z1)/2-.5], X, Y, Z, .24, .34, z1-z0-1.6, .02, hs(i, seed+8), .5); for (const z of [b-1.2, -b*.3]) M.red.box([(x0+x1)/2, yb-.60, z], X, Y, Z, x1-x0-.4, .42, .46, .03, .4, .6) }
  // stilts
  if (y0 < fl-3) { const top = f0-1.16, n = Math.max(1, Math.round((x1-x0-1.6)/span)), zs = [z1-.75, b-1.2, -b*.3].filter((z,i) => i < 2 || detail), xi = i => x0+.8+(x1-x0-1.6)*i/n, lv = []; for (let y = top-3.3;y > y0+1;y -= 6.4) lv.push(y)
    zs.forEach((z,r) => { for (let i = 0;i <= n;i++) { const x = xi(i), sd = hs(i, r+seed), capY = r === 0 ? 1.62*.8 : 1.0; red.box([x, (top-capY+y0)/2, z], X, Y, Z, post, top-capY-y0, post, .05, sd, .75); if (r === 0) { stack(M, [x, top-capY, z], Z, X, 3, .8); stack(M, [x, top-capY, z], X, Z, 2, .8); stack(M, [x, top-capY, z], mul(X, -1), Z, 2, .8) } else { stack(M, [x, top-1.0, z], X, Z, 2, .8); stack(M, [x, top-1.0, z], mul(X, -1), Z, 2, .8) }
      for (const y of lv) { wood.box([x, y, z], X, Y, Z, post+.22, .62, post+.22, .04, hs(sd, y), .7); if (r === 0) for (const w of [-.17, .17]) red.box([x+w*1.1, y-.02, z+post/2+.14], X, Y, Z, .20, .30, .16, .03, hs(sd, w), .8); if (r < zs.length-1) red.box([x, y+.02, (z+zs[r+1])/2], X, Y, Z, .30, .46, Math.abs(z-zs[r+1])+1.4, .03, hs(sd, y+1), .7) } }
      for (const y of lv) red.box([(x0+x1)/2, y, z], X, Y, Z, x1-x0-.2, .66, .42, .03, hs(y, r), .7)
      if (r === 0 && detail) for (let i = 0;i < n;i++) lantern(M, [(xi(i)+xi(i+1))/2, f0-.75, z1-.25], 2.1, seed+i);
      if (braces) for (let i = 0;i < n;i++) for (let j = 0;j < lv.length;j++) if ((i+j)%2 === 0 && r === 0) { const ya = lv[j], yb = j ? lv[j-1] : top-1.5; red.beam([xi(i)+post*.45, ya+.3, z], [xi(i+1)-post*.45, yb-.5, z], .34, .56, Y, .03, hs(i, j), .7) } })
  }
  if (REAL) for (const q of sides) { const d = c[(q+1)%4], h = (k > .9 ? 2 : 1.75*k)+.15; wood.box(add(add(lerp3(c[q], d, .5), N[q], -.06), Y, H-.15+h/2), nrm(sub(d, c[q])), Y, N[q], len(sub(d, c[q])), h, .06, .01, .35, .4) }   // boards behind the brackets: one saw the sky through the roof there
  if (L0) weather(L0, fl, H)
}
function pagoda(M,{n=5,a=3.3,seed=1,y=0}={}) {
  for (let i = 0;i < n;i++) { const k = 1-.105*i, h = 2.5*k+.4, rH = i === n-1 ? 3.4 : 2.5*k; hall(M, {a:a*k, b:a*k, fl:y, H:h, over:2.5*k, rH, D1:a*k+2.5*k, up:.75, balc:[.95, .95, .95, .95], y0:1e3, bay:a*k*2/3, k:.8, seed:seed+i*5, sides:[0, 1, 3], m:4, lit:.9, detail:0}); y += h+1.0+rH*.62+.25 }
  y += .9; M.metal.lathe([0, y, 0], [[.62, 0], [.62, .35], [.45, .45], [.30, .75], [.12, .95], [.10, 1.3], ...Array.from({length:9}, (_,i) => [[.10, 1.45+i*.62], [.46-.028*i, 1.5+i*.62], [.46-.028*i, 1.62+i*.62], [.10, 1.68+i*.62]]).flat(), [.08, 7.4], [.26, 7.7], [.22, 8.0], [.05, 8.3], [.03, 9.1], [0, 9.2]], 16)
}
// the ridge across the road: low in the middle where he rides, high at the sides. nr 0 = where he lands, 1 = where he takes off
function ridgeFrame(R,nr) {
  const n = Math.round(2*R.w/.45), rf = k => { const t = mix(-R.w-.1, R.w+.1, k), e = RS(R, nr ? R.b : R.a, clamp(t, -R.w, R.w)), up = sm(2.2, 6.5, Math.abs(t)); return add(add(e.o, [Math.sin(e.h), 0, -Math.cos(e.h)], nr ? .12 : -.20), Y, (nr ? -.44 : -.53)+up*(nr ? .30 : .48)) }
  return k => { const f = clamp(k/n, 0, 1), o = rf(f), t = nrm(sub(rf(Math.min(1, f+.003)), rf(Math.max(0, f-.003)))), r = nrm(cross(t, Y)); return {o, r, n:nrm(cross(r, t))} }
}
// ---- the two ridden roofs: skirts, ridges, body under them (tiles in the middle are single bodies, see tiles())
function shape(R) {
  const e0 = K.at(R.a), e1 = K.at(R.b), hv = h => [Math.sin(h), 0, -Math.cos(h)], rv = h => [Math.cos(h), 0, Math.sin(h)]
  const crn = (c,C=4) => Math.pow(1-clamp(c/C, 0, 1), 2.2)
  // side skirt: x = metres along the road from R.a-De0 to R.b+De1, q 0 at the ridge .. 1 at the eaves
  const side = sg => (x,q) => { const s = clamp(x, R.a, R.b), e = RS(R, s, sg*R.w), be = x-s, r = mul(rv(e.h), sg), De = be < 0 ? R.De0 : R.De1, qx = Math.abs(be)/De, k = be ? clamp(qx/Math.max(q, 1e-3), 0, 1)**2 : 0; return add(add(add(e.o, r, R.Ds*q), hv(e.h), be+Math.sign(be)*.18*k), Y, .5*q*q*crn(Math.max(0, x < (R.a+R.b)/2 ? x-(R.a-R.De0*q) : R.b+R.De1*q-x))-k*(be < 0 ? .35 : .12)-R.Hs*fall(q)*mix(1, (be < 0 ? R.He0 : R.He1)/R.Hs, k) ) }
  const end = nr => (t,q) => { const s = nr ? R.b : R.a, De = nr ? R.De1 : R.De0, He = nr ? R.He1 : R.He0, tc = clamp(t, -R.w, R.w), e = RS(R, s, tc), f = mul(hv(e.h), nr ? 1 : -1), c = crn(R.w+R.Ds*q-Math.abs(t)); return add(add(add(e.o, rv(e.h), t-tc), f, De*q+.18), Y, -He*fall(q)-(nr ? .12 : .35)+.5*c*q*q) }
  const frm = (P,u,q,qs=1) => { const o = P(u, q), r = mul(sub(P(u+.05, q), P(u-.05, q)), 10), l = nrm(sub(P(u, Math.max(0, q-.02)), P(u, Math.min(1, q+.02)))); let n = nrm(cross(r, l)); if (n[1] < 0) n = mul(n, -1); return {o, r, n} }
  return {e0, e1, hv, rv, crn, side, end, frm}
}
function ridden(M,R,part,far=false) {     // part 0 front end, 1 rear end, 2 bed and long sides. far = simple version for the distance
  const {tile,red,wood} = M, {e0, e1, hv, rv, crn, side, end, frm} = shape(R), TL = far ? COVER*2.4 : COVER, RF = far ? .9 : .46, rm = far ? 5 : 12
  if (part < 2) for (const nr of [part]) { const P = end(nr), De = nr ? R.De1 : R.De0, He = nr ? R.He1 : R.He0, L = Math.hypot(De, He)*1.03, W = R.w+R.Ds, n0 = Math.floor(W/PITCH)
    for (let j = -n0;j <= n0;j++) { const t = j*PITCH, q0 = clamp((Math.abs(t)-R.w)/R.Ds, 0, 1), n = Math.round((1-q0)*L/TL); if (n > 0) row(tile, k => frm(P, t, 1-(1-q0)*k/n), n, j*3.1+nr*55+R.id*9, {m:far ? 4 : 8, lip:0, kind:nr ? 0 : .082}) }
    for (let j = -Math.floor(W/RF);j <= W/RF;j++) { const t = j*RF, q1 = Math.max(.62, clamp((Math.abs(t)-R.w)/R.Ds, 0, 1)); if (q1 < .95) red.beam(add(P(t, .985), Y, -.24), add(P(t, q1), Y, -.30), .085, .11, Y, .008, hs(j, nr)); }
    for (let i = 0;i < 20;i++) { const a = -W+i*W/10, b = a+W/10; wood.beam(add(P(a, .995), Y, -.10), add(P(b, .995), Y, -.10), .10, .13, Y, .012, hs(i, nr)); flat(wood, add(P(a, 1), Y, -.17), add(P(b, 1), Y, -.17), add(P(clamp(b, -R.w, R.w), .62), Y, -.26), add(P(clamp(a, -R.w, R.w), .62), Y, -.26), [0, -1, 0], [.4, .4, 0, 1]) }
    // the ridge across: low in the middle where he rides, high at the sides
    const n9 = Math.round(2*R.w/.45), kf = ridgeFrame(R, nr); ridge(tile, kf, n9, {k:1.12, layers:3, seed:R.id*70+nr*9, ends:[1.1, 1.1], m:rm, skip:nr && !far ? k => Math.abs((k+.5)/n9*2-1)*(R.w+.1) < BRK : null})
  }
  if (part === 2) { const ns = Math.ceil((R.b-R.a)/1.2), nt = 24, id = [], W = R.w+.12; for (let i = 0;i <= ns;i++) for (let j = 0;j <= nt;j++) { const s = mix(R.a+.12, R.b+.1, i/ns), t = mix(-W, W, j/nt), e = RS(R, clamp(s, R.a, R.b), t, -.195); id.push(M.tile.v(add(e.o, e.f, s-clamp(s, R.a, R.b)), e.n, t, s, [.05, .9, .35, 1])) } for (let i = 0;i < ns;i++) for (let j = 0;j < nt;j++) { const a = i*(nt+1)+j; M.tile.q(id[a], id[a+1], id[a+nt+2], id[a+nt+1]) }
    for (const nr of [0, 1]) { const P = end(nr); for (let i = 0;i < 28;i++) for (let j = 0;j < 6;j++) { const a = i/14-1, b = (i+1)/14-1, q0 = j/6, q1 = (j+1)/6, g = (u,q) => add(P(u*(W+R.Ds*q), q), Y, -.13); flat(M.tile, g(a, q0), g(b, q0), g(b, q1), g(a, q1), Y, [.05, .9, .35, 1]) } }
    // boards under the long sides and the corners: no sky through the gaps beside the hips
    for (const sg of [-1, 1]) { const P = side(sg); for (let i = 0;i < 40;i++) for (let j = 0;j < 5;j++) { const g = (u,q) => add(P(mix(R.a-R.De0*q, R.b+R.De1*q, u), q), Y, -.13), c = [g(i/40, j/5), g((i+1)/40, j/5), g((i+1)/40, (j+1)/5), g(i/40, (j+1)/5)]; flat(M.tile, ...(sg > 0 ? c : [c[1], c[0], c[3], c[2]]), Y, [.05, .9, .35, 1]) } } }
  if (part === 2) for (const sg of [-1, 1]) { const P = side(sg), L = Math.hypot(R.Ds, R.Hs)*1.05, x0 = R.a-R.De0, x1 = R.b+R.De1
    for (let j = 0, N = Math.floor((x1-x0)/PITCH);j <= N;j++) { const x = x0+j*PITCH, q0 = x < R.a ? (R.a-x)/R.De0 : x > R.b ? (x-R.b)/R.De1 : 0, n = Math.round((1-q0)*L/TL); if (n > 0) row(tile, k => frm(P, x, 1-(1-q0)*k/n), n, j*5.3+sg*77+R.id*31, {m:far ? 4 : 6, lip:0}) }
    // side ridge, sweeping with the roof
    const n = Math.round((R.b-R.a)/.5); ridge(tile, k => { const s = mix(R.a, R.b, clamp(k/n, 0, 1)), e = RS(R, s, sg*R.w); return {o:add(e.o, e.n, -.13), r:e.r, n:e.n} }, n, {k:1.12, layers:3, seed:R.id*30+sg, ends:[1.45, 1.45], m:rm})
    // hips at the corners
    for (const nr of [0, 1]) { const h = q => add(end(nr)(sg*(R.w+R.Ds*q), q), Y, .04), n2 = 14, g = k => { const q = clamp(1-k/n2, 0, 1), o = h(q), t = nrm(sub(h(Math.max(0, q-.02)), h(q+.02))), r = nrm(cross(t, Y)); return {o, r, n:nrm(cross(r, t))} }; ridge(tile, g, n2, {k:.95, layers:3, seed:R.id*40+nr+sg*3, ends:[1.1, 0], m:far ? 5 : 9}) }
    for (const nr of [0, 1]) { const e = RS(R, nr ? R.b : R.a, sg*R.w); finial(tile, add(e.o, Y, -.08), .86, e.h, R.id*3+nr+sg) }
    for (let x = R.a-R.De0+.5, i = 0;x < R.b+R.De1-.4;x += RF, i++) { const q1 = Math.max(.1, x < R.a ? (R.a-x)/R.De0 : x > R.b ? (x-R.b)/R.De1 : 0); if (q1 < .9) red.beam(add(P(x, .98), Y, -.24), add(P(x, Math.max(q1, .4)), Y, -.36), .085, .11, Y, .008, hs(i, sg)) }
  }
}
function body(M,R) {
  const {red,wood} = M, {e0, e1, hv, rv, side, end} = shape(R)
  // body: two floors under the ends, one along the sides, stilts down into the clouds
  const fl = K.at(R.v).y-7.6, ov = 1.9, wx = R.w-.1, x0 = R.a-R.De0+ov, x1 = R.b+R.De1-ov, base = (x,t,y) => { const s = clamp(x, R.a, R.b), o = K.at(s); return [o.x+Math.sin(o.h)*(x-s)+Math.cos(o.h)*t, y, o.z-Math.cos(o.h)*(x-s)+Math.sin(o.h)*t] }
  R.floor = fl; const nx = Math.round((x1-x0)/5.2), px = i => mix(x0, x1, i/nx), hd = x => K.at(clamp(x, R.a, R.b)).h
  for (const [x,sg,top] of [[x0, -1, e0.y-R.He0-.35],[x1, 1, e1.y-R.He1-.12]]) { const out = mul(hv(hd(x)), sg), A = base(x, sg < 0 ? wx : -wx, fl), B = base(x, sg < 0 ? -wx : wx, fl), al = nrm(sub(B, A)), H2 = top-fl-6.35
    wall(M, A, B, out, {H:3.4, tiers:1, seed:R.id*11+sg, lit:1}); if (H2 > 1.5) wall(M, add(A, Y, 5.0), add(B, Y, 5.0), out, {H:H2, tiers:2, seed:R.id*17+sg, lit:.8})
    for (const y of [0, 5.0]) { const w = y ? 1.0 : 1.7, a = add(add(A, Y, y), al, -w), b = add(add(B, Y, y), al, w); wood.box(add(add(lerp3(a, b, .5), out, w/2), Y, -.06), al, Y, out, len(sub(b, a)), .09, w+.1, .01, .6, .7); wood.beam(add(add(a, out, w), Y, -.2), add(add(b, out, w), Y, -.2), .2, .24, Y, .02, .7); for (let i = 0;i <= 28;i++) wood.box(add(add(lerp3(a, b, i/28), out, w-.45), Y, -.42), al, Y, out, .16, .24, 1.3, .02, hs(i, y)); railing(M, add(a, out, w-.12), add(b, out, w-.12), out, {seed:R.id+y, h:.95}) } }
  for (const sg of [-1, 1]) for (let i = 0;i < nx;i++) { const a = base(px(i), sg*wx, fl), b = base(px(i+1), sg*wx, fl), out = mul(rv(hd((px(i)+px(i+1))/2)), sg); if (sg < 0) wall(M, a, b, out, {H:3.4, tiers:1, seed:i+R.id*50, lit:.9, detail:0})
    const tp = x => (x < R.a ? end(0)(sg*wx, (R.a-x)/R.De0) : x > R.b ? end(1)(sg*wx, (x-R.b)/R.De1) : side(sg)(x, 0))[1]-1.05, A = add(a, Y, 3.4), B = add(b, Y, 3.4); flat(M.wood, A, B, [b[0], tp(px(i+1)), b[2]], [a[0], tp(px(i)), a[2]], out, [.2, .5, 0, 1], [[0,0],[0,5],[3,5],[3,0]]); red.beam(add(A, out, .1), [a[0]+out[0]*.1, tp(px(i)), a[2]+out[2]*.1], .3, .3) }
  for (let i = 0;i <= nx;i++) for (const t of [-wx, 0, wx]) { const q = base(px(i), t, 0); red.beam([q[0], -92, q[2]], [q[0], fl-.3, q[2]], .85, .85, Y, .05, hs(i, t), .8); for (let y = fl-4, j = 0;y > -86;y -= 6, j++) { const c = i < nx ? base(px(i+1), t, y) : null; if (c) { red.beam([q[0], y, q[2]], c, .36, .56, Y, .03, hs(i, j), .8); if ((i+j)%2 === 0 && t) red.beam([q[0], y-5.6, q[2]], [c[0], y-.4, c[2]], .3, .46, Y, .03, hs(i, j+3), .8) } wood.box([q[0], y, q[2]], X, Y, Z, 1.05, .66, 1.05, .04, hs(i, j), .7); if (t < wx) red.beam([q[0], y+.1, q[2]], base(px(i), t+wx, y+.1), .32, .5, Y, .03, hs(j, i), .8) } }
}
// single round tiles that break out behind the wheel: every few metres one within reach of the tyre. [row, place on the road]
const LOOSE = new Map; const loosen = R => { if (LOOSE.has(R)) return LOOSE.get(R); const rnd = rng(R.id*313), L = []; for (let s = R.a+2.4;s < R.b-2.6;s += 1.5+1.9*rnd()) { const c = R.line(s)/PITCH, sg = rnd() < .6 ? -1 : 1; L.push([sg < 0 ? Math.floor(c-.25) : Math.ceil(c+.25), s, sg]) }; LOOSE.set(R, L); return L }
ROOFS[0].line = s => mix(.34, .14, sm(370, 404, s)); ROOFS[1].line = s => mix(.40, .61, sm(468, 490, s))   // where he rides, metres to the right of the middle
// every tile of the ridden middle is a body of its own
function tiles(R,G,tm,ctx) {
  const rnd = rng(R.id*991), one = (prof,L,o) => { const g = new Geo; g.chain(k => ({o:[0, 0, (.5-k)*L], r:X, n:Y}), 1, prof, o); return g.mesh(tm).geometry }
  const cs = coverProf(RAD, 11, -HT), cHi = one(cs, COVER, {step:.018, lip:0, lead:.030, jit:0}), cLo = one(coverProf(RAD, 6, -HT), COVER, {step:.018, lip:0, lead:.030, jit:0})
  const pp = panProf(PITCH).map(([x,y,a,b]) => [x-PITCH/2, y-HT, a, b]), fine = Array.from({length:7}, (_,i) => { const f = i/6*2-1; return [f*(PITCH/2-RAD*.62), -.006+.034*f*f-HT-STL, -f*.28, Math.sqrt(1-.0784*f*f)] }), pHi = one(fine, PAN, {step:.014, lip:0, lead:.03, jit:0}), pLo = one(pp, PAN, {step:.014, lip:0, lead:.03, jit:0})
  const CH = 7, nc = Math.ceil((R.b-R.a)/CH), out = [], nj = Math.round((R.w-.22)/PITCH), m4 = new T.Matrix4
  for (let c = 0;c < nc;c++) { const C = {cov:[], pan:[], ci:[], pi:[], s:R.a+(c+.5)*CH}; out.push(C) }
  const gone = loosen(R), put = (s,t,L,A,I,cov) => { const c = out[clamp(Math.floor((s-R.a)/CH), 0, nc-1)], d = s < R.v ? 1 : -1, e = RS(R, s, t), l0 = rnd(), loose = !cov ? -l0 : gone.some(([j,g]) => Math.abs(g-s) < COVER*.5 && Math.abs(j*PITCH-t) < .1) ? 2 : l0, k = cov ? 1 : .5, z = mul(e.f, d), tr = nrm(sub(z, mul(e.n, dot(z, e.n)))); let n = nrm(add(add(e.n, e.r, (rnd()-.5)*.05*k), tr, (rnd()-.5)*.018)); const zz = nrm(add(sub(tr, mul(n, dot(tr, n))), e.r, (rnd()-.5)*(Math.abs(loose) > .94 ? .10 : .018)*k)), x = mul(nrm(cross(n, zz)), Math.hypot(1, lift(R, s, t)[1])), o = add(add(e.o, n, (rnd()-.6)*.010), tr, (rnd()-.5)*.02); n = nrm(cross(zz, nrm(x))); m4.set(x[0], n[0], zz[0], o[0], x[1], n[1], zz[1], o[1], x[2], n[2], zz[2], o[2], 0, 0, 0, 1); c[A].push(...m4.elements); c[I].push(rnd(), loose, s, t) }
  for (let j = -nj;j <= nj;j++) for (const [a,b] of [[R.a, R.v],[R.v, R.b]]) { const n = Math.round((b-a)/COVER), n2 = Math.round((b-a)/PAN); for (let i = 0;i < n;i++) if (!taken(R, j, a+(i+.5)*(b-a)/n)) put(a+(i+.5)*(b-a)/n, j*PITCH, 0, 'cov', 'ci', true); if (j < nj) for (let i = 0;i < n2;i++) if (!taken(R, j, a+(i+.5)*(b-a)/n2)) put(a+(i+.5)*(b-a)/n2, (j+.5)*PITCH, 0, 'pan', 'pi', false) }
  const list = []
  for (const C of out) for (const [A,I,hi,lo] of [['cov','ci',cHi,cLo],['pan','pi',pHi,pLo]]) { const n = C[A].length/16, im = new T.InstancedBufferAttribute(new Float32Array(C[A]), 16), ia = new T.InstancedBufferAttribute(new Float32Array(C[I]), 4), pair = [hi, lo].map((g0,l) => { const g = new T.BufferGeometry; for (const k in g0.attributes) g.setAttribute(k, g0.attributes[k]); g.setIndex(g0.index); g.setAttribute('aI', ia); const m = new T.InstancedMesh(g, tm, n); m.instanceMatrix = im; m.computeBoundingSphere(); m.boundingSphere.radius += .5; m.userData.casc = l ? 6 : 3; G.add(m); return m }); list.push({s:C.s, hi:pair[0], lo:pair[1]}) }
  return list
}
// ---- what breaks: tiles cut into shards. Every shard knows its middle, its throw (aVel, w = delay s) and its turn (aRot); the shader moves it as a pure function of the time since the take-off (uTk.w)
function cells(rnd,w,l,n,jag=.045) {     // a rectangle w x l cut into n rough pieces: polygons with jagged edges that fit together
  const S = Array.from({length:n}, (_,i) => [(rnd()-.5)*w, ((i+.2+.6*rnd())/n-.5)*l]), wob = (x,y) => [(hs(x*31.7, y*17.3)-.5)*jag, (hs(y*23.1, x*41.9)-.5)*jag]
  return S.map((a,i) => { let P = [[-w/2,-l/2],[w/2,-l/2],[w/2,l/2],[-w/2,l/2]]; S.forEach((b,j) => { if (i === j) return; const mx = (a[0]+b[0])/2, my = (a[1]+b[1])/2, nx = b[0]-a[0], ny = b[1]-a[1], f = p => (p[0]-mx)*nx+(p[1]-my)*ny, O = []; P.forEach((p,k) => { const q = P[(k+1)%P.length], u = f(p), v = f(q); if (u <= 0) O.push(p); if (u*v < 0) O.push([p[0]+(q[0]-p[0])*u/(u-v), p[1]+(q[1]-p[1])*u/(u-v)]) }); P = O })
    const O = []; P.forEach((p,k) => { const q = P[(k+1)%P.length], m = Math.max(1, Math.round(Math.hypot(q[0]-p[0], q[1]-p[1])/.05)); for (let e = 0;e < m;e++) { const x = p[0]+(q[0]-p[0])*e/m, y = p[1]+(q[1]-p[1])*e/m, rim = Math.abs(Math.abs(x)-w/2) < 1e-4 || Math.abs(Math.abs(y)-l/2) < 1e-4, g = rim ? [0, 0] : wob(Math.round(x*500)/500, Math.round(y*500)/500); O.push([x+g[0], y+g[1]]) } }); return O }).filter(P => P.length > 2)
}
function clod(G,rnd,o,r) { const k0 = G.k, ax = [nrm([rnd()-.5, rnd()-.5, rnd()-.5])]; ax.push(nrm(cross(ax[0], [.3, .8, .5]))); ax.push(cross(ax[0], ax[1])); G.box(o, ax[0], ax[1], ax[2], r*(1+rnd()), r*(.6+.7*rnd()), r*(.4+.6*rnd()), r*.16, rnd(), .5); for (let i = k0;i < G.k;i++) { G.c[i*4+2] = .2; const f = 1+.35*(hs(i*.7, r*99)-.5); for (let j = 0;j < 3;j++) G.p[i*3+j] = o[j]+(G.p[i*3+j]-o[j])*f } }
class Shards {
  constructor() { this.g = new Geo; this.cen = []; this.vel = []; this.rot = [] }
  // bend(x,y,h) -> [point, normal]: turns the flat plate (h = 0 outside, -th inside) into the tile. The plate is cut into strips of width sw across its curve, so a shard of a round tile is really round
  plate(rnd,w,l,n,th,bend,thr,round=false,sw=.045) { const G = this.g, ns = Math.max(1, Math.round(w/sw)), us = Array.from({length:ns-1}, (_,i) => (i+1)/ns*w-w/2)
    for (const P0 of cells(rnd, w, l, n, this.jag).filter((_,i) => !(i >= this.keep))) { const k0 = G.k, sd = rnd(); let cx = 0, cy = 0; for (const p of P0) { cx += p[0]/P0.length; cy += p[1]/P0.length }
      const mid = bend(cx, cy, -th/2)[0], e0 = bend(cx, cy, 0), hand = dot(cross(sub(bend(cx+.01, cy, 0)[0], e0[0]), sub(bend(cx, cy+.01, 0)[0], e0[0])), e0[1]) > 0, edge = p => Math.abs(Math.abs(p[0])-w/2) < 1e-4 || Math.abs(Math.abs(p[1])-l/2) < 1e-4
      const P = []; P0.forEach((p,i) => { const q = P0[(i+1)%P0.length]; P.push(p); const c = us.filter(u => (p[0]-u)*(q[0]-u) < -1e-9).map(u => (u-p[0])/(q[0]-p[0])).sort((a,b) => a-b); for (const f of c) P.push([p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f]) })
      const cut = (A,u,s) => { const O = []; A.forEach((p,i) => { const q = A[(i+1)%A.length], a = (p[0]-u)*s, b = (q[0]-u)*s; if (a >= -1e-9) O.push(p); if (a*b < -1e-14) { const f = a/(a-b); O.push([u, p[1]+(q[1]-p[1])*f]) } }); return O }, B = [-w/2-1, ...us, w/2+1]
      for (let i = 0;i < ns;i++) { const Q = cut(cut(P, B[i], 1), B[i+1], -1).filter((p,i,A) => { const q = A[(i+1)%A.length]; return Math.hypot(p[0]-q[0], p[1]-q[1]) > 1e-5 }); if (Q.length < 3) continue; const V = Q.map(p => new T.Vector2(...p)); let tri; if (T.ShapeUtils.area(V) < 0) { V.reverse(); Q.reverse() } tri = T.ShapeUtils.triangulateShape(V, [])
        for (const [h,s] of [[0, 1],[-th, -1]]) { const id = Q.map(p => { const [q,m] = bend(p[0], p[1], h), r = 1-.10*hs(p[0]*9+sd, p[1]*7); return G.v(q, mul(m, s), p[0]+sd*5, p[1]+sd*3, [sd, s < 0 ? .5 : .9*r, s < 0 ? .3 : .02, .5]) }); for (const [a,b,c] of tri) (s > 0) === hand ? G.t(id[a], id[b], id[c]) : G.t(id[a], id[c], id[b]) } }
      const N = P.length; for (let i = 0;i < N;i++) { const p = P[i], q = P[(i+1)%N], rim = edge(p) && edge(q), a = bend(p[0], p[1], 0)[0], b = bend(q[0], q[1], 0)[0], c = bend(q[0], q[1], -th)[0], d = bend(p[0], p[1], -th)[0]; let m = nrm(cross(sub(b, a), sub(d, a))); if (dot(m, sub(a, mid)) < 0) m = mul(m, -1); if (!rim) m = nrm(add(m, [hs(p[0]*71, p[1]*53)-.5, hs(p[1]*67, p[0]*31)-.5, hs(p[0]*23, p[1]*91)-.5], .9)); const col = [sd, .5, rim ? .02 : .2, .5]; dot(cross(sub(b, a), sub(c, a)), m) > 0 ? G.q(G.v(a, m, 0, 0, col), G.v(b, m, .1, 0, col), G.v(c, m, .1, .03, col), G.v(d, m, 0, .03, col)) : G.q(G.v(a, m, 0, 0, col), G.v(d, m, 0, .03, col), G.v(c, m, .1, .03, col), G.v(b, m, .1, 0, col)) }
      this.tag(k0, mid, thr(mid, Math.sqrt(w*l/n), round), rnd) } }
  // a broken lump of clay
  lump(rnd,o,r,thr) { const k0 = this.g.k; clod(this.g, rnd, o, r); if (this.dim) for (let i = k0;i < this.g.k;i++) this.g.c[i*4+2] = .235; this.tag(k0, o, thr(o, r), rnd) }
  tag(k0,mid,[v,delay,hide],rnd) { const sl = this.slide, sp = this.spin, ax = sl ? [0, 1, 0] : sp ? nrm(sp.slice(0, 3)) : nrm([rnd()-.5, rnd()-.5, rnd()-.5]), w = sl || (sp ? sp[3] : 2.5+7*rnd()*rnd()); for (let i = k0;i < this.g.k;i++) { this.cen.push(...mid); this.vel.push(...v, delay); this.rot.push(ax[0]*w, ax[1]*w, ax[2]*w, sl ? 2 : hide === 'short' ? .25 : hide ? 1 : 0) } }   // slide: it stays on the roof and turns slowly
  mesh(mt,o) { const m = this.g.mesh(mt, o), A = (n,a,k) => m.geometry.setAttribute(n, new T.BufferAttribute(new Float32Array(a), k)); A('aCen', this.cen, 3); A('aVel', this.vel, 4); A('aRot', this.rot, 4); m.frustumCulled = false; if (LIVE) m.geometry.setDrawRange(0, (m.geometry.index || m.geometry.attributes.position).count); return m }   // played game: with a fixed range ui_levels.js does not join points that lie close together. Joined points of two shards drew black sheets across half the picture when the shards flew apart (21.6 s, level low)
}
const taken = (R,j,s) => { const i = Math.floor((R.b-s)/R.st); return i < 3 && Math.abs(j) <= BRS/PITCH-i*1.2 }
//         // the ridge breaks for |t| < BRK, the rows below it for |t| < BRS
function breaking(R,mt) {
  const S = Object.assign(new Shards, {dim:true}), rnd = rng(77), e0 = RS(R, R.b, 0), v0 = 25, thr = (o,size,kind) => { const d = sub(o, e0.o), t = dot(d, e0.r), k = Math.exp(-(t*t)/2.2), bk = Math.max(0, -dot(d, e0.f)), f = rnd(), free = Math.abs(t-R.line(R.b)) > .7, hero = free && (kind ? f < .62 : f < .07), vf = v0*(hero ? mix(.16, .46, rnd())*mix(.75, 1, k) : mix(.03, .30, rnd()*k)), side = hero ? Math.sign(t-R.line(R.b))*mix(.8, 4.6, rnd()) : (rnd()-.5)*5+Math.sign(t)*rnd()*2; return [add(add(mul(e0.f, vf), e0.r, side), Y, hero ? .8+2.4*rnd() : (rnd()*5-.6)*(.35+.65*k)+vf*.02), Math.max(0, Math.abs(t)*.03+bk*.02+rnd()*.03), 'short'] }   // 'short': gone after .1 s, inside the dust. Only the dozen below flies on
  const n = Math.round(2*R.w/.45), kf = ridgeFrame(R, 1), L = .45*1.05, th = .030
  for (let k = 0;k < n;k++) { const a = kf(k), b = kf(k+1), m = lerp3(a.o, b.o, .5), tt = dot(sub(m, e0.o), e0.r); if (Math.abs(tt) > BRK) continue; const z = nrm(sub(a.o, b.o)), y = a.n, x = a.r, q = 1.12, l = len(sub(a.o, b.o)), W = 2*.62*Math.PI*.175*q
    S.plate(rnd, W, l, 2, th, (u,v,h) => { const an = u/(.175*q), rr = .180*q+h, nn = add(mul(x, Math.sin(an)), y, Math.cos(an)); return [add(add(m, z, v), add(mul(y, 3*.078*q+.05*q), nn, rr)), nn] }, thr, true)
    for (let i = 1;i < 3;i++) { const w = (.31-.030*i+(i === 2 ? .050 : 0))*q*2, yy = (i+1)*.078*q-.01; S.plate(rnd, w, l, 9, .042, (u,v,h) => [add(add(add(m, z, v+(i%2)*.0), x, u), y, yy+h), y], thr, false, 9) } }
  // a dozen curved pieces in three sizes with a broken end: thrown out of the break beside the wheel, two thirds of them on the open side. A little slower than he is: they stay behind, turn over and fall
  for (let i = 0;i < (R.id === 1 ? 12 : 10);i++) { const z = i%3, sg = i%6 < 4 ? -1 : 1, q = [1, .70, .44][z]*mix(.92, 1.08, rnd()), t = R.line(R.b)+sg*mix(.95, 2.6, rnd()), f = RS(R, R.b-.3*rnd(), t, .15+.2*rnd()), v = add(add(mul(e0.f, v0*mix([.80, .68, .55][z], [.95, .90, .86][z], rnd())), e0.r, sg*mix(1.0, 3.4, rnd())), Y, mix(.3, 2.7, rnd())), nn = (a) => add(mul(f.r, Math.sin(a)), f.n, Math.cos(a))
    S.spin = [rnd()-.3, rnd()-.5, rnd()-.5, (rnd() < .5 ? -1 : 1)*mix(2.6, 5.5, rnd())]; S.keep = 1; S.jag = .10*q; S.plate(rnd, 2.9*RAD*q, 1.05*q, 2, .034, (u,w,h) => { const n = nn(u/(RAD*q)); return [add(add(add(f.o, f.f, w), f.n, -RAD*q), n, RAD*q+h), n] }, () => [v, .01+.05*rnd(), true]) } S.spin = S.keep = S.jag = undefined
  // what stays behind inside the ridge: broken clay
  for (let i = 0;i < 260;i++) { const t = (rnd()*2-1)*(BRK+.15), a = kf((t/(R.w+.1)+1)/2*n); S.g.frame(); const k0 = S.g.k; clod(S.g, rnd, add(add(a.o, a.n, .06+.12*rnd()), a.r, (rnd()-.5)*.50), .06+.12*rnd()); S.tag(k0, a.o, [[0, 0, 0], 1e6, false], rnd) }
  // round and flat tiles of the last metre
  for (let j = -Math.floor(BRS/PITCH);j <= BRS/PITCH;j++) for (let i = 0;i < 3;i++) { const s = R.b-(i+.5)*R.st, f = RS(R, s, j*PITCH), g = RS(R, s, (j+.5)*PITCH); if (!taken(R, j, s)) continue
    S.plate(rnd, Math.PI*RAD, R.st*1.03, 3, .024, (u,v,h) => { const an = u/RAD, nn = add(mul(f.r, Math.sin(an)), f.n, Math.cos(an)); return [add(add(add(f.o, f.f, v), f.n, -RAD), nn, RAD+h+.003), nn] }, thr, true)
    S.plate(rnd, PITCH-RAD*1.2, R.st, 3, .022, (u,v,h) => [add(add(add(g.o, g.f, v), g.r, u), g.n, -RAD-STL-.004+h+.6*u*u), g.n], thr) }
  for (let i = 0;i < 160;i++) { const t = (rnd()+rnd()+rnd()-1.5)*1.6, bk = rnd()*1.0, e = RS(R, R.b-bk, t, -.12-.1*rnd()), z = rnd(); S.lump(rnd, add(e.o, e.f, .15*rnd()), mix(.010, .055, z*z*z), (o,r) => { const [v,d] = thr(o, r); return [add(v, [(rnd()-.5)*3, rnd()*2.5, (rnd()-.5)*3]), d, 'short'] }) }
  return S.mesh(mt, {casc:3})
}
// landing: the covers of the row under the wheel (HITW wide, from HIT0 to HIT1 along the road) give way. Frame: x right, y up from the roof, z back along the roof
const HIT0 = -1.5, HIT1 = 1.9, HITW = .36
// [right, along, speed right, up, along (he rides about 27), length, cut into, pieces kept, axis and speed of the turn]
const BIG = [
  [-.55, .3, -2.1, 3.3, 25.2, .74, 2, 2, [.8, .3, .5, 3.2]], [-.34, -.3, -3.5, 2.5, 23.4, .80, 2, 1, [.3, .8, -.6, 4.1]], [-.95, .1, -4.3, 2.9, 25.8, .80, 2, 1, [.9, -.2, .5, -3.6]],
  [.78, -.5, 3.9, 3.0, 23.6, .80, 2, 1, [.7, .5, -.4, -3.4]], [1.05, -.3, 4.6, 2.6, 22.2, .74, 2, 2, [.5, .2, .9, 2.9]], [-.15, -.8, -1.1, 3.9, 22.2, .80, 2, 1, [1, .2, .1, 4.4]]
]
function splash(mt) { const S = Object.assign(new Shards, {dim:true}), rnd = rng(5), bendT = (x,z,y=0) => (u,v,h) => { const an = u/RAD, c = Math.cos(an), q = Math.sin(an); return [[x+q*(RAD+h), y+c*(RAD+h)-RAD, -z-v], [q, c, 0]] }
  for (const x of [-.34, .12]) for (let i = 0;i < 5;i++) { const z = HIT0+.34+i*COVER, sg = x < 0 ? -1 : 1; S.plate(rnd, Math.PI*RAD, COVER*.97, 3+Math.floor(rnd()*3), .034, bendT(x, z), o => { const k = Math.exp(-((o[2]+.1)**2)/1.1), s1 = rnd() < .22 ? -sg : sg; return [[s1*(1.2+3.6*rnd()*(.5+.5*k)), 1.0+3.1*rnd()*(.35+.65*k), -9-11*rnd()], Math.abs(o[2])*.03+rnd()*.03, true] }) }
  // three whole tiles come loose beside it and slide down the slope
  for (const [x,z,vx,vz,w] of [[.62, .9, .9, 17, 1.1],[-.74, .2, -1.5, 14.5, -1.7],[.95, -.3, 2.2, 12, 2.3]]) { S.slide = w; S.plate(rnd, Math.PI*RAD, COVER*.95, 1, .030, bendT(x, z, .02), () => [[vx, 0, -vz], .02, true]) } S.slide = 0
  for (let i = 0;i < 230;i++) { const z = rnd(), sd = rnd() < .5 ? -1 : 1, c = [sd*(.10+rnd()*.5), .02, (rnd()-.5)*2.2]; S.lump(rnd, c, mix(.007, .045, z*z*z), () => [[sd*(1.4+rnd()*5.5), .8+rnd()*3.9, -5-rnd()*16], rnd()*.07, true]) }
  // a few large curved pieces fly along with him, nearly as fast as he is: the lens sees them sharp, each with a broken end
  for (const [x,z,vx,vy,vz,l,n,keep,spin] of BIG) { S.spin = spin; S.keep = keep; S.jag = .10; S.plate(rnd, Math.PI*RAD, l, n, .034, bendT(x, z, .03), o => [[vx+(o[0]-x)*1.5, vy, -vz+(o[2]+z)*2.2], .01, true]) } S.spin = S.keep = S.jag = undefined
  return S.mesh(mt, {casc:3}) }
function kicked(mt) { const S = Object.assign(new Shards, {dim:true}), rnd = rng(6)
  for (const R of ROOFS) for (const [j,s,sg] of loosen(R)) { const f = RS(R, s, j*PITCH), v0 = 12+6*rnd(), up = 1.9+1.7*rnd(), sd = sg*(1.6+2.2*rnd()); S.plate(rnd, Math.PI*RAD, COVER*.98, 3+Math.floor(rnd()*3.6), .034, (u,v,h) => { const an = u/RAD, nn = add(mul(f.r, Math.sin(an)), f.n, Math.cos(an)); return [add(add(add(f.o, f.f, v), f.n, -RAD), nn, RAD+h), nn] }, o => { const d = sub(o, f.o), k = dot(d, f.f)/COVER, q = dot(d, f.r)/RAD; return [add(add(mul(f.f, v0+k*5+2*(rnd()-.5)), f.r, sd+q*1.3+.8*(rnd()-.5)), Y, up-k*1.6+1.1*(rnd()-.5)), s+.62, true] }) }
  for (const R of ROOFS) for (let s = R.a+1.5;s < R.b-1;s += .34) { const e = RS(R, s, R.line(s)+(rnd()-.5)*.25, .01), z = rnd(), v = add(add(add(mul(e.f, 4+rnd()*13), e.r, (rnd()-.5)*3.4), Y, 1.0+rnd()*3.0), e.n, .5); S.lump(rnd, e.o, mix(.006, .030, z*z*z), () => [v, s+.74, true]) }
  return S.mesh(mt, {casc:1}) }
// terraces for the trees between the halls: [from s, to s, from t, to t, world y of the top, depth, seed]
const TERR = [[371, 382.5, 14, 22, -28.5, -26, 11], [422.5, 433, 14, 23, -31, -24, 12], [464, 481, 13.6, 22, -40, -22, 13], [508, 520, 15, 25, -46, -30, 15], [387.5, 399.5, 12.6, 15.2, -32.9, -22, 16], [399, 420, -16.6, -10.5, -38.6, -26, 17]]
// cherry trees: [shape, s, t, world y, turn deg against the road (0 = leans to the left, over the road), size, tint]
const TREES = [
  ['k', 373.5, 15.2, -28.6, 10, 1.75, .45], ['c', 378.5, 17.5, -28.6, 60, 1.5, .4], ['l', 381.5, 15.2, -28.6, -25, 1.5, .55],
  ['k', 390.5, 14, -33, 62, 1.15, .5], ['l', 396.8, 14, -33, -75, 1.15, .45],
  ['l', 424.5, 15.5, -31.1, 15, 1.65, .5], ['c', 429, 18, -31.1, 100, 1.5, .4], ['k', 432, 15.4, -31.1, -20, 1.7, .55],
  ['c', 466, 17, -40.1, 200, 1.5, .4], ['k', 471, 15, -40.1, 5, 1.35, .5], ['a', 477, 17.5, -40.1, 90, 1.7, .45],
  ['c', 404.5, -13.6, -38.7, 200, 1.7, .5], ['a', 413.8, -13.9, -38.7, 20, 1.9, .45],   // left of roof 1: their shade falls over the valley
  ['c', 511, 19, -46.1, 30, 1.9, .45], ['l', 517, 17, -46.1, 0, 1.9, .5]
]
async function trees(ctx,g) {
  if (ctx.notrees) return {update() {}}
  const names = [...new Set(TREES.map(q => q[0]))], S = Object.fromEntries(await Promise.all(names.map(async n => [n, await ctx.bin('trees/'+n)]))), wm = await woodMat(ctx, {moss:.1, shroud:SH}), R = rng(41), wood = [], groups = [], q = new T.Quaternion, up = new T.Vector3(0, 1, 0), m = new T.Matrix4, v = new T.Vector3, d = new T.Vector3, pl = []
  for (const [id,s,t,y,turn,size,tint] of TREES) {
    const o = K.at(s), S1 = S[id], x = o.x+Math.cos(o.h)*t, z = o.z+Math.sin(o.h)*t; q.setFromAxisAngle(up, Math.PI-o.h+turn*Math.PI/180); m.compose(v.set(x, y, z), q, new T.Vector3(size, size, size))
    const w = new T.Mesh(S1.wood0, wm); w.matrixAutoUpdate = false; w.matrix.copy(m); w.userData.casc = 6; g.add(w); wood.push({w, a:S1.wood0, b:S1.wood1, c:new T.Vector3(x, y+3, z)}); pl.push({x, y, z, size, kind:'tree'})
    const B = S1.bloom.attributes, n = B.position.count, out = new Float32Array(n*12); for (let i = 0;i < n;i++) { v.fromArray(B.position.array, i*3).applyMatrix4(m); d.fromArray(B.d.array, i*4).applyQuaternion(q); out.set([v.x, v.y, v.z, B.d.array[i*4+3]*Math.pow(size, .8), d.x, d.y, d.z, R()*6.283, 0, B.e.array[i*2], tint-.1+(R()-.5)*.35, B.e.array[i*2+1]], i*12) } groups.push({data:out})
  }
  const bloom = new Blossoms(ctx, {groups, thin:30, shroud:SH}); g.add(bloom.group)
  return {update(cam) { for (const t of wood) t.w.geometry = cam.position.distanceTo(t.c) < 26 ? t.a : t.b; bloom.update(cam) }}
}
// ---- soft mist that rises from the sea of clouds between the roofs, the cliff and the halls: it parts one hall from the next and lights up on its side to the sun
const MIST = [[372,13,-50,11],[384,17,-44,10],[392,11,-52,12],[402,24,-47,13],[412,14,-52,12],[420,22,-45,12],[428,10,-58,13],[436,24,-50,14],[446,16,-55,12],[456,25,-47,13],[466,15,-57,12],[476,22,-51,13],[486,14,-60,13],[496,27,-48,14],[508,20,-58,15],[410,31,-34,9],[470,30,-36,10],[486,31,-38,11]]
function mist() {
  const q = new T.PlaneGeometry(2, 2), g = new T.InstancedBufferGeometry; for (const k in q.attributes) g.setAttribute(k, q.attributes[k]); g.setIndex(q.index); const a = new Float32Array(MIST.length*4); MIST.forEach(([s,t,y,r],i) => { const o = K.at(s); a.set([o.x+Math.cos(o.h)*t, y, o.z+Math.sin(o.h)*t, r], i*4) }); g.setAttribute('aP', new T.InstancedBufferAttribute(a, 4)); g.instanceCount = MIST.length
  const m = new T.Mesh(g, fxmat({name:'tmist', vdecl:'uniform float uVeil;in vec4 aP;flat out vec4 vA;flat out vec3 vR,vT;', vert:`
float sd=fract(aP.x*.137+aP.z*.311);vec3 c=aP.xyz+vec3(sin(uT*.13+sd*40.)*1.6,sin(uT*.10+sd*70.)*.8,cos(uT*.11+sd*23.)*1.6);float r=aP.w,dc=distance(c,uCam);if(dc<1.||uVeil>.98){gl_Position=vec4(2.,2.,2.,1.);return;}
vec3 V=normalize(c-uCam),X=normalize(cross(V,vec3(0.,1.,0.))),Y=cross(X,V);p=c+(X*position.x*1.7+Y*position.y)*r;n=-V;vA=vec4(sd,r,dc,1.-uVeil);vR=X;vT=Y;`, decl:'flat in vec4 vA;flat in vec3 vR,vT;', frag:`
vec2 e=vU*2.-1.;float rr=dot(e,e);if(rr>1.)discard;vec3 V=normalize(vP-uCam);float dist=distance(vP,uCam),z=sqrt(1.-rr);vec3 w=vP*vec3(.050,.085,.050)+vec3(uT*.010,-uT*.016,vA.x*5.);
float a=textureLod(tN3,w*.55,0.).g,b=textureLod(tN3,w*1.5+.3,0.).g,d=smoothstep(.10,.95,z*.80+(a-.5)*.85+(b-.5)*.22)*z;
float al=d*.60*vA.w*smoothstep(-.35*vA.y,.9*vA.y,zd-dist)*smoothstep(3.,14.,dist);if(al<.004)discard;
vec3 nn=normalize(vR*e.x*1.1+vT*(e.y+.25)*1.1-V*(z*.7)+(vec3(a,b,a*b*2.)-.5)*1.2);vec3 L=litFx(vec3(.56,.55,.57),vP-V*vA.y*.3*z,nn,.35,.25);col=vec4(L,1.)*sat(al);`}))
  m.frustumCulled = false; m.renderOrder = 3; return m
}
// for others (skyroad.js): shapes of single tiles and their material. Local axes: x across, y up, +z = low end. Units metres, top of the round tile at y = 0.
// The materials are there at once, their pictures (TX, filled by TP) load while the geometry is being built
let MATS = null, TP = null; const TX = Array.from({length:6}, () => val(null))
const load = ctx => { TP ||= ctx.texs('concrete_floor_painted_c', 'concrete_floor_painted_n', 'wood_peeling_paint_weathered_c', 'wood_peeling_paint_weathered_n', 'rough_wood_c', 'rough_wood_n').then(t => t.forEach((q,i) => TX[i].value = q)); return MATS ||= mats(TX) }
export async function tileParts(ctx) {
  const m = load(ctx), one = f => { const g = new Geo; f(g); return g.mesh(m.tile).geometry }, fr = L => k => ({o:[0, 0, (.5-k)*L], r:X, n:Y})
  await TP
  return {geometries:{cover:one(g => g.chain(fr(.40), 1, coverProf(.098, 8, -.098, .002, 1), {step:.019, lip:.15})), pan:one(g => g.chain(fr(.27), 1, panProf(.36, .098, 0).map(([x,y,a,b]) => [x-.18, y-.098, a, b]), {step:.018, lip:0})), ridge:one(g => ridge(g, k => ({o:[0, -.5, (1.5-k)*.45], r:X, n:Y}), 3, {k:1.1, layers:5, ends:[1, 1]})), disc:one(g => disc(g, [0, 0, 0], X, Y, Z, .3, .4, .2))}, materials:{tile:m.tile}}
}
export async function build(ctx) {
  LIVE = !ctx.film
  if (LIVE) for (const [id,w] of [['roof1a',6.3],['roof1b',6.3],['roof1c',6.3],['roof2a',5.8],['roof2b',5.8]]) { const Z = K.zone(id); K.arrays.w.fill(w, Math.round(Z.a/K.DS), Math.round(Z.b/K.DS)) }   // track.js says 9 and 8 m half width, but the side ridges stand at 7 and 6.5: a player rode up to 2.4 m beside the roof on air. Only the played game gets the true width (ride.js lets him fall .45 m outside it)
  const t0_ = performance.now(), lap = (q => n => { const t = performance.now(); parts.push([n, 0, t-q]); q = t })(t0_), m = load(ctx), treesG = new T.Group, treesP = trees(ctx, treesG), mFar = mats(TX, [2000, 2400]), root = new T.Group, g = new T.Group, set = () => ({red:new Geo, dred:new Geo, wood:new Geo, tile:new Geo, paper:new Geo, plaster:new Geo, metal:new Geo, stone:new Geo}), parts = [], seen = []
  const region = (name,fn,casc=7,upto=1e9,lite=false,from=-1e9) => { const t0 = performance.now(), M = set(); if (lite) for (const k in M) M[k].lite = true; fn(M); const G = new T.Group; G.name = name; let tri = 0; for (const k in M) if (M[k].ni) { const q = M[k].mesh((name === 'far' ? mFar : m)[k], {casc}); q.name = name+'.'+k; if (k === 'paper') q.userData.noShadow = true; tri += M[k].tris; G.add(q) } (name === 'far' ? root : g).add(G); parts.push([name, tri, performance.now()-t0]); seen.push([G, upto, from]); return G }
  const F = (M,s,t,y,turn) => { const o = K.at(s), r = [Math.cos(o.h), 0, Math.sin(o.h)], p = [o.x+r[0]*t, y, o.z+r[2]*t]; for (const k in M) M[k].frame(p, o.h+turn) }, side = Math.PI/2
  for (const R of ROOFS) { R.fr = -99; for (const p of [0, 1, 2]) region('roof'+R.id+'.'+p, M => ridden(M, R, p), 7, [R.a+20, R.b+55, R.b+30][p], false, R.fr); region('body'+R.id, M => body(M, R), 4, R.b+20, true) }
  // the great halls: their long front looks at the road (local +z = to the left of the road, local +x = back towards the start)
  region('hallA', M => { F(M, 402, 19.2, -24.7, side); hall(M, {a:16.5, b:4.4, H:4.0, rH:5.6, over:2.5, y0:-24, seed:3, lit:1}) }, 6, 450)
  region('hallB', M => { F(M, 448, 19.6, -24.5, side); hall(M, {a:12, b:4.4, H:3.9, rH:5.4, over:2.5, y0:-30, seed:13, lit:1}) }, 6, 500)
  // a lower hall to the left of roof 1: one sees its roof over the edge, under the two cherry trees
  region('hallL', M => { M.tile.lite = false; F(M, 409, -21.5, -47.5, side); hall(M, {a:10, b:4.6, H:3.7, rH:6.2, over:2.6, D1:3.6, y0:-45, seed:53, detail:0, m:5, sides:[0, 1, 2, 3], balc:[1.6, 1.6, 0, 1.6]}) }, 4, 452, true)
  // far ones: hall C steps down behind hall B, the pagoda stands free ahead on the right, small pavilions left below
  region('far', M => {
    F(M, 494, 25, -32, side); hall(M, {a:9, b:4.2, H:3.6, rH:5.2, over:2.4, y0:-40, seed:33, detail:0, m:4})
  }, 4, 1e9, true)
  const spire = region('far', M => { F(M, 531, 25, -47, side-.35); pagoda(M, {seed:5}) }, 4, 1e9, true)   // the far pagoda. From s 397 to 424 only its top would look over the roof beside his helmet
  // the small house on the far stone tower. From s 528 it is behind the island with the old tree, and it stays away afterwards. From s 271 to 408 the whole tower is away (rock.js, isletrees.js too): it stood exactly under the rear wheel during the jump
  const house = region('far', M => {
    const pv = y => { for (const k in M) M[k].frame([40.5, y, -560], .55) }; pv(-56.4); hall(M, {a:4.6, b:3.2, H:3.0, rH:4.2, over:2.1, y0:1e3, balc:[1.4, 1.4, 0, 1.4], seed:43, detail:0, m:4, sides:[0, 1, 2, 3]}); pv(-57); terrace(M, {a:5.5, b:4.3, bot:-5, seed:4, sides:[0, 1, 2, 3]})
  }, 4, 528, true)
  region('terraces', M => { for (const [s0,s1,t0,t1,y,bot,seed] of TERR) { F(M, (s0+s1)/2, (t0+t1)/2, y, side); terrace(M, {a:(s1-s0)/2, b:(t1-t0)/2, bot, seed}) } }, 4, 545)
  lap('all before'); const crown = await treesP; lap('trees'); const grownG = new T.Group; grownG.name = 'growth'; await growth(ctx, grownG); g.add(grownG); seen.push([grownG, 545, -1e9]); lap('growth')
  const list = ROOFS.flatMap(R => tiles(R, g, m.tileI, ctx)); lap('tiles')
  for (const R of ROOFS) { R.tk = val(new T.Vector4(0, 0, 0, 1e9)); const b = breaking(R, m.shard(1, R.tk)); g.add(b); seen.push([b, R.b+60, R.fr]) }
  const burst = splash(m.shard(2)); g.add(burst, kicked(m.shard(3)))
  lap('breaking'); await TP; lap('pictures'); let tris = 0; for (const [,t] of parts) tris += t; G_.info = {parts, tris}
  const places = TREES.map(([id,s,t,y,,size]) => { const o = K.at(s), f = v => +v.toFixed(2); return {x:f(o.x+Math.cos(o.h)*t), y, z:f(o.z+Math.sin(o.h)*t), nx:0, ny:1, nz:0, size:f(size*4), kind:'tree', shape:id} })
  g.add(treesG); root.add(g); const fx = new T.Group
  return {group:root, fx, TA, info:G_.info, places, update(t,dt,r) {
    root.visible = r.s < 640; g.visible = fx.visible = root.visible; if (!g.visible) return
    TA.uRS.value = r.air ? -99 : r.s+.3; TA.uRA.value = r.s; TA.uRT.value = r.side; TA.uRV.value = r.v
    for (const e of r.ev) { if (e.type === 'land' && r.s > 350 && r.s < 505) { TA.uHit.value.set(r.s, r.side, Math.min(9, e.v || 5), t); TA.uHp.value.set(e.x, e.y, e.z, t); const o = K.at(r.s), q = K.at(r.s+5); TA.uHf.value.set(...o.f); TA.uHc.value = dot(sub([q.x, q.y, q.z], [o.x, o.y, o.z]), o.n)/25 } }
    for (const R of ROOFS) { const T0 = R.tk.value, past = r.s-R.b; if (past < -.2) T0.w = 1e9; else if (T0.w > 1e8) { T0.w = t-past/Math.max(r.v, 5); const e = RS(R, R.b, r.side); if (past < 3) for (let i = 0;i < 3;i++) r.ev.push({type:'tile', x:e.o[0]+(i-1)*e.r[0], y:e.o[1], z:e.o[2]+(i-1)*e.r[2], v:r.v}) } }
    for (const [G,b,a] of seen) G.visible = r.s < b && r.s >= a; if (LIVE) burst.visible = t-TA.uHp.value.w < 5 && t >= TA.uHp.value.w; else { spire.position.y = r.s < 424 ? -18*K.sm(384, 397, r.s) : 0; if (r.s > 397 && r.s < 424) spire.visible = false }   // (played game: from behind one would see the far pagoda sink and come back)
    if (r.s > 271 && r.s < 408) house.visible = false
    crown.update(ctx.cam)
    for (const c of list) { const near = Math.abs(c.s-(r.s+1)) < 13, on = r.s < c.s+45; c.hi.visible = on && near; c.lo.visible = on && !near }
  }}
}
const G_ = {}
