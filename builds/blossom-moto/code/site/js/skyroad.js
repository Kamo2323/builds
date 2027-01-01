// THE ROAD THAT BUILDS ITSELF (picture 08). Stones, red beams, pillars and roofs fly in from everywhere, slam together under his wheels, stand as a road with a giant ring, and fall into the clouds behind him.
// Every piece is one instance: target place on the road (K.at), a start far away, lock = place of the bike at which it is home, brk = place of the bike at which it falls. Its state is a pure function of the place of the bike S = r.s (time = metres / 25 m/s). All motion happens in the vertex shader (chunk FLY); flyJS is the same in JavaScript (for level of detail and to keep the way of the rider and of the lens free).
import * as T from 'three'
import {mergeVertices,mergeGeometries,toCreasedNormals} from 'three/addons/utils/BufferGeometryUtils.js'
import {mat,fxmat,U,V3} from './core.js'
import * as K from './track.js'
import {STONE as GRANITE} from './road.js'
import {REAL} from './look.js'
import {paintMat} from './gates.js'
import {isles,RISE,RISE0,RISE1,DEEP} from './skyisles.js'
import {Ride} from './ride.js'
import {Cam} from './camera.js'
const {mix,sm,clamp} = K, PI = Math.PI
// ---- seeded chance
let seed = 7; const rnd = (a=0,b=1) => { seed = (seed*48271)%2147483647; return a+(b-a)*seed/2147483647 }, pick = a => a[Math.floor(rnd()*a.length*.99999)]
const h3 = (x,y,z) => { let s = Math.sin(x*127.1+y*311.7+z*74.7)*43758.5453; return s-Math.floor(s) }
const vn = (x,y,z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), s = q => q*q*(3-2*q), f = s(x-i), g = s(y-j), h = s(z-k), L = (a,b,t) => a+(b-a)*t
  return L(L(L(h3(i,j,k), h3(i+1,j,k), f), L(h3(i,j+1,k), h3(i+1,j+1,k), f), g), L(L(h3(i,j,k+1), h3(i+1,j,k+1), f), L(h3(i,j+1,k+1), h3(i+1,j+1,k+1), f), g), h) }
const fbm = (x,y,z) => vn(x,y,z)*.55+vn(x*2.1+5,y*2.1,z*2.1)*.29+vn(x*4.3,y*4.3+9,z*4.3)*.16
// ---- the way of the road, with the true direction of travel (the loop drifts sideways)
const Z1 = K.zone('sky1'), ZL = K.zone('loop'), Z4 = K.zone('sky4'), J4 = K.zone('jump4'), SA = Z1.a, SB = Z4.b, LA = ZL.a, LB = ZL.b
const sub = (a,b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], add = (a,b,k=1) => [a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k], dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], len = a => Math.hypot(...a), scl = (a,k) => [a[0]*k, a[1]*k, a[2]*k], nrm = a => { const l = len(a) || 1; return [a[0]/l, a[1]/l, a[2]/l] }
const o1 = {}, o2 = {}, o3 = {}
export function frame(s) {
  s = clamp(s, SA+.01, SB+1.5); const a = K.at(Math.max(SA+.01, s-.3), 0, 0, o1), b = K.at(s+.3, 0, 0, o2), c = K.at(s, 0, 0, o3), f = nrm([b.x-a.x, b.y-a.y, b.z-a.z]); let n = c.n; n = nrm(add(n, f, -dot(n, f)))
  return {p:[c.x, c.y, c.z], f, n, r:cross(f, n), s, w:c.w}
}
const on = (F,t,u) => add(add(F.p, F.r, t), F.n, u)
// ---- when things come home. Place of the bike at which the deck at s is finished: the road runs ahead of him, races round the ring before he reaches it, and then waits for him at its end
// The ring draws itself first: from its foot up both sides until the two ends meet at the top. Then the road grows out of it towards him.
const WAVE = [[SA-2, J4.a+6], [LA-3, J4.a-4], [LA, J4.a-24], [LA+(LB-LA)*.25, J4.a-2.5], [LA+(LB-LA)*.5, J4.a+33], [LA+(LB-LA)*.75, J4.a-2.5], [LB, J4.a-24], [LB+2, LA+10], [SB, LB-18], [SB+30, LB+10]]
export const lockAt = s => { for (let i = 1;i < WAVE.length;i++) if (s <= WAVE[i][0]) { const [a,x] = WAVE[i-1], [b,y] = WAVE[i]; return mix(x, y, clamp((s-a)/(b-a), 0, 1)) } return WAVE.at(-1)[1] }
const inRing = s => sm(LA-20, LA-1, s)*(1-sm(LB+1, LB+18, s))                                  // 0 = roofs stand on pillars, 1 = roofs are the rim of the ring
// THE RING OPENS. While he climbs, its right side (where the lens flies) and the rail and crown at the left come off about a second before he is there and swing outwards: light and sky come in, nothing stands between him and the lens
const OPEN = s => s > LA+12 && s < LB-1.5 ? 1 : 0, CUT = 1.45                                    // where it is open, metres right of the middle where the deck ends then
let way = s => 0                                     // metres right of the middle where the rider passes (planned line of pilot.js): stones there stay until he is over them
// Towards the sun (left) whole lengths of the deck are missing while he climbs: light falls through the gaps on him, in strips. [from, to]
const GAPS = (() => { const L = []; for (let s = LA+13;s < LA+50;) { const d = rnd(2.5, 3.7); L.push([s, s+d]); s += d+rnd(1.3, 2.1) } return L })(), cutL = s => GAPS.some(g => s > g[0] && s < g[1]) ? Math.min(way(s), .1)-.78 : -2.7
const DW = 3.42, KB = 3.68, RT = 4.45                                                            // metres from the middle: end of the paving, red kerb, line of the pillars and roofs
// the line of the roofs: beside the road on pillars, then it sinks, turns over and becomes the outer rim of the ring
function rim(s,side) {
  const F = frame(s), k = inRing(s), g = 1-k, lift = s > LB ? .82 : 1, u = mix(-.78, 3.75*lift, g*g*(3-2*g)), t = RT+.3*Math.sin(PI*clamp(k*1.1, 0, 1))-.25*k, a = side*k*2.25
  return {F, u, t:t*side, p:on(F, t*side, u), up:nrm(add([F.n[0]*Math.cos(a), F.n[1]*Math.cos(a), F.n[2]*Math.cos(a)], F.r, Math.sin(a))), k}
}
// ---- one piece
const PR = 1.42                                      // pillars: 1 = 20 cm radius
const LAUNCH = J4.a-33, PA = .84, V = 25, all = {}
const piece = (type,X,Y,Z,p,size,q) => { (all[type] ||= []).push(Object.assign({type, X, Y, Z, p, h:size, id:rnd(), age:rnd(.25, .85), F:32, hov:.6, ang:4}, q)) }
const out = [0,0,0], EL = [.62, .30, -.03, -.22]                                          // how steep each kind of piece leaves (roofs, upper beams, kerbs, pillars)
const rotV = (w,a,v) => { const c = Math.cos(a), s = Math.sin(a), x = cross(w, v), d = dot(w, v)*(1-c); return [v[0]*c+x[0]*s+w[0]*d, v[1]*c+x[1]*s+w[1]*d, v[2]*c+x[2]*s+w[2]*d] }
export function flyJS(q,S,o=out) { fly0(q, S, o); if (q.up) o[1] += RISE(S); return o }
function fly0(q,S,o) {
  if (q.hov < -50 && q.hov > -80 && S < q.lock) { const e = 1-clamp((S-q.lock+q.F)/(q.F*.55), 0, 1); o.on = S > q.lock-q.F; o[0] = q.off[0]*e*1.2; o[1] = -11*e*e; o[2] = q.off[2]*e*1.2; return o }
  if (q.hov < -50) { const t = (S-q.lock)/V; o.on = t > -.05 && t < q.bul; o[0] = q.off[0]*t; o[1] = q.off[1]*t-4.7*t*t; o[2] = q.off[2]*t; return o }
  const HV = q.hov < -20 ? 0 : q.hov
  const k = (S-q.lock+q.F)/q.F; o.on = k > 0; if (k <= 0) { o[0] = q.off[0]; o[1] = q.off[1]; o[2] = q.off[2]; return o }
  if (k < 1) { const a = Math.min(1, k/PA), e = 1-(1-a)**(q.str ? 1.25 : 2.2), b = Math.max(0, (k-PA)/(1-PA)), h = HV*(1-b*b), w0 = (1-e)*(1-e), w1 = 2*e*(1-e), w2 = e*e*h, c = q.ctl; for (let i = 0;i < 3;i++) o[i] = q.off[i]*w0+c[i]*w1+q.Y[i]*w2; return o }
  const t = (S-q.brk)/V; o[0] = o[1] = o[2] = 0; if (t > 0 && q.split) { o.on = false; return o }
  if (t > 0 && q.C) { const C = q.C, th = C.w*t*t/(t+.5), d = Math.max(0, t-q.dl), c = q.cp, r = rotV(C.ax, th, c), u = rotV(C.ax, th, nrm(c.map(x => -x+1e-3))), hs = [17.3, 41.7, 97.1].map(k => { const x = q.id*k+q.dl*7.7; return x-Math.floor(x)-.5 }), m = 1.5*d+.5*d*d, l = C.v*t*(1+.5*t); for (let i = 0;i < 3;i++) o[i] = c[i]-r[i]+LAT[i]*l+(u[i]*.55+hs[i]*1.7)*m; o[1] -= GV*t*t; o.on = t < 4.4; return o }
  if (t > 0 && q.rib) { const d = q.dir, L = 1.6*t+8*t*t, h = Math.max(0, t-1); o[0] = d[0]*L; o[1] = EL[q.rib-1]*L-9*h*h; o[2] = d[2]*L; o.on = t < 2.6; return o } if (t > 0) { const d = q.dir, m = (.8+3.4*q.id)*t+1.2*t*t; o[0] = d[0]*m; o[1] = -4.7*t*t+3.2*q.id*q.id*t; o[2] = d[2]*m; o.on = t < 4.4 } return o
}
const GV = 6.4, LAT = (() => { const r = frame((LA+LB)/2).r, l = Math.hypot(r[0], r[2]); return [r[0]/l, 0, r[2]/l] })()          // half of the pull downwards (m/s2), level direction across the ring
const FLY = `uniform float uS,uSp;const vec3 LAT=vec3(${LAT.map(x => x.toFixed(5))});
mat3 rotA(vec3 a,float g){float s=sin(g),c=cos(g),k=1.-c;return mat3(c+a.x*a.x*k,a.x*a.y*k+a.z*s,a.x*a.z*k-a.y*s,a.x*a.y*k-a.z*s,c+a.y*a.y*k,a.y*a.z*k+a.x*s,a.x*a.z*k+a.y*s,a.y*a.z*k-a.x*s,c+a.z*a.z*k);}
// a = lock, brk, seed, F + 100 * quarter turns of the falling direction; k_ = start xyz, hover; l = turning axis * angle, bulge; up = own up. out: offset, turn, size
// cp = turning point of the chunk seen from this piece, cp.w = seconds until it comes loose from the chunk; cq = turning axis * speed of the chunk, cq.w = speed across
void fly(float S,vec4 a,vec4 k_,vec4 l,vec3 up,vec4 cp,vec4 cq,float sz,out vec3 o,out mat3 R,out float z){float qd=floor(a.w*.01);a.w-=qd*100.;bool up_=qd>15.;if(up_)qd=0.;float k=(S-a.x+a.w)/a.w,A=length(l.xyz);vec3 ax=l.xyz/max(A,1e-4);z=smoothstep(0.,a.w<7.?.16:.1,k);o=vec3(0.);float g=0.;
 if(k_.w<-50.){float t=(S-a.x)/25.;bool st=k_.w>-80.;if(st&&t<0.){float q=clamp((S-a.x+a.w)/(a.w*.55),0.,1.),e=1.-q;z=smoothstep(0.,.12,q);o=vec3(k_.x*e*1.2,-11.*e*e,k_.z*e*1.2);R=rotA(ax,A*e*.5);return;}z=t>=0.&&t<l.w?(st?1.:smoothstep(0.,.03,t))*smoothstep(l.w,l.w*.8,t):0.;o=k_.xyz*t*(1.-.12*t)+vec3(0.,-4.7*t*t,0.);R=rotA(ax,A*t+(st?0.:a.z*6.));return;}     // small stones: thrown at S = lock, k_ = speed
 bool dr=k_.w<-20.;float H=dr?0.:k_.w;if(dr)g=(S-a.x)*.012*(a.z-.5)*3.+.35*sin(uT*.7+a.z*40.);
 if(k<1.){float bu=l.w,P=2.2,li=5.;if(bu>5.){bu-=10.;P=1.25;li=.6;}vec3 c=vec3(k_.x*.5-k_.z*bu,max(k_.y,0.)*.4+li,k_.z*.5+k_.x*bu);float q=min(1.,max(k,0.)/${PA}),e=1.-pow(1.-q,P),b=max(0.,(k-${PA})/${(1-PA).toFixed(2)}),h=H*(1.-b*b);o=k_.xyz*(1.-e)*(1.-e)+c*2.*e*(1.-e)+up*h*e*e;g+=A*pow(1.-e,1.3)+(dr?0.:(.03+.07*a.z)*(1.-b*b*b)*smoothstep(0.,.3,k));}
 else{float x=S-a.x;float d=exp(-x*.50);o=-up*H*.24*d*sin(x*1.35);g+=dr?0.:.05*d*sin(x*2.1);if(dr)o.y+=.25*sin(uT*.9+a.z*31.);
  float t=(S-a.y)/${V}.;if(t>-.14){float w=smoothstep(-.14,.0,t);o+=up*.012*w*sin(t*90.+a.z*40.)*(1.-smoothstep(.0,.2,t));}
  if(t>0.&&qd>8.5)z=0.;                                                                  // broken in two: the halves take over in the same moment
  else if(t>0.&&qd>7.5){float w=length(cq.xyz),th=w*t*t/(t+.5),q=max(0.,t-cp.w);vec3 wa=cq.xyz/max(w,1e-4);mat3 C=rotA(wa,th);vec3 hs=fract(vec3(a.z*17.3,a.z*41.7,a.z*97.1)+cp.w*7.7)-.5,ou=normalize(-cp.xyz+1e-3);
   o=cp.xyz-C*cp.xyz+LAT*cq.w*t*(1.+.5*t)-vec3(0.,${GV}*t*t,0.)+(C*ou*.55+hs*1.7)*(1.5*q+.5*q*q);R=rotA(normalize(hs+.01),q*q/(q+.25)*(1.1+2.6*fract(a.z*53.))*clamp(.55/sz,.45,3.))*C;z*=1.-smoothstep(4.2,4.4,t);return;}
  else if(t>0.&&qd>3.5){vec2 d2=normalize(k_.xz+1e-3);float L=1.6*t+8.*t*t,h=max(0.,t-1.),el=qd<4.5?.62:qd<5.5?.30:qd<6.5?-.03:-.22;o+=vec3(d2.x*L,el*L-9.*h*h,d2.y*L);g+=(qd>6.5?.0:.25+.8*a.z)*t*(a.z>.5?1.:-1.);ax=normalize(ax+vec3(d2.y,.3,-d2.x)*.8);z*=1.-smoothstep(2.2,2.6,t);}     // leaves in a ribbon: outwards, hardly turning
  else if(t>0.){vec2 d2=normalize(k_.xz+1e-3);d2=qd<.5?d2:qd<1.5?-d2:qd<2.5?vec2(d2.y,-d2.x):vec2(-d2.y,d2.x);float m=(.8+3.4*a.z)*t+1.2*t*t;o+=vec3(d2.x*m,-4.7*t*t+3.2*a.z*a.z*t,d2.y*m);g+=(1.2+2.6*a.z)*pow(t,1.35)*1.6;ax=normalize(ax+vec3(d2.y,0.,-d2.x)*1.4);if(t>4.4)z=0.;}}
 if(up_)o.y-=${DEEP}.*pow(1.-clamp((S-${RISE0}.)/${RISE1-RISE0}.,0.,1.),2.2);                     // the old road rises out of the clouds as one body: RISE in skyisles.js
 R=rotA(ax,g);}
`
const VD = `in vec4 aJ,aK,aL,aP,aQ;out vec3 oN,vH;flat out vec3 bX,bY,bZ;${FLY}`
const WV = `vec3 c_=(uMM*vec4(instanceMatrix[3].xyz,1.)).xyz,o_;mat3 R_;float z_;vec3 ux=normalize(instanceMatrix[0].xyz),uy=normalize(instanceMatrix[1].xyz),uz=normalize(instanceMatrix[2].xyz),w0=w;
fly(uS,aI,aK,aL,uy,aP,aQ,length(aJ.xyz),o_,R_,z_);float z0_=z_;w=c_+o_+R_*((w0-c_)*z_);vN=R_*vN;oN=vec3(dot(n,ux),dot(n,uy),dot(n,uz));vH=aJ.xyz;bX=R_*ux;bY=R_*uy;bZ=R_*uz;
#ifndef DEPTH
fly(uSp,aI,aK,aL,uy,aP,aQ,length(aJ.xyz),o_,R_,z_);wp=c_+o_+R_*((w0-c_)*z0_);
#endif
`
// SC: blows of the chisel. Every blow leaves a shallow scoop, ridges stand between them. x = depth 0..1, yz = slope, w = own number of the blow. an = direction of the strokes, st = how much longer than wide
const SC = `
vec4 sc(vec2 p,float sd,float an,float st,float ti){float c=cos(an),s=sin(an);mat2 M=mat2(c,-s,s,c);p=M*p;p.y/=st;vec2 g=floor(p);float m=9.,id=0.;vec2 b=vec2(0.);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 o=g+vec2(i,j),h=h22(o+sd),t=(h22(o+sd+17.3)-.5)*ti,d=p-o-.12-.76*h;float e=dot(d,d)+dot(t,d)+.22*h.y;if(e<m){m=e;b=2.*d+t;id=h.x;}}b.y/=st;return vec4(m,b*M,id);}
// faces of split stone: flat pieces of all sizes that meet in sharp edges. xy = slope -.5...5, z = own number
vec3 fa(vec2 p,float sd){p+=vec2(n2(p*1.7+sd)-.5,n2(p*1.7+sd+31.)-.5)*.42;vec2 g=floor(p);float m=9.;vec2 b=vec2(0.);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 o=g+vec2(i,j),h=h22(o+sd),d=p-o-h;float e=dot(d,d)-.35*h21(o+sd+3.);if(e<m){m=e;b=o;}}vec2 t=h22(b+sd+17.3)-.5;return vec3(t,h21(b+sd+29.));}
// distance to the next crack, cells of 1, crooked lines
float ck(vec2 p,float sd,float a){p+=(vec2(n2(p*2.3+sd),n2(p*2.3+sd+31.))-.5)*.7*a+(vec2(n2(p*9.+sd),n2(p*9.+sd+11.))-.5)*.16*a;vec2 g=floor(p);float m=9.,k=9.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 o=g+vec2(i,j);float e=length(p-o-h22(o+sd));if(e<m){k=m;m=e;}else k=min(k,e);}return k-m;}
`
const FD = GRANITE+SC+`in vec3 oN,vH;uniform vec3 uSD;uniform vec4 uPt[6];uniform float uPe,uRi,uFz;uniform vec3 uC0,uC1;uniform mat3 uRR;flat in vec3 bX,bY,bZ;uniform sampler2D tC,tN,tPC,tPN;
vec3 W_(vec3 n){return normalize(bX*n.x+bY*n.y+bZ*n.z);}
float edge(vec3 p){vec3 e=max(vH-abs(p),0.);return min(max(e.x,e.y),min(max(e.y,e.z),max(e.x,e.z)));}   // metres to the next edge of a box shaped piece
`
// keeps rounded edges while the box is stretched to its own size aJ.xyz. H0 = size of the drawing, M = zone that is never stretched
// a big stone broken out of the road: worn on top, the side to the lens (+z) and the outer end (-x) are rough fractures (aC.x = 1)
const CH = [.62, .29, .48]
function chunk(sd) {
  const g = box(CH, .03, [14, 7, 11], {chip:.07, lum:.02, sd:sd*13.7+4}), p = g.attributes.position, c = g.attributes.aC
  for (let i = 0;i < p.count;i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const st = a => { const k = Math.floor(a); return k+sm(.72, 1, a-k) }, n = (a,b) => vn(a*3.1+sd*7.3, b*3.7+sd, sd)*.6+vn(st(a*4.3+sd), st(b*5.1), sd+9)*.3+vn(a*15, b*15, sd)*.10
    const lz = CH[2]*(1-(.04+.50*n(x, y))*(1-.55*sm(-.1, .29, y))), lx = -CH[0]*(1-(.02+.42*n(z+5, y))*(1-.5*sm(-.1, .29, y))); let f = 0; if (z > lz) { z = lz; f = 1 } if (x < lx) { x = lx; f = 1 } const by = -CH[1]*(1-.45*n(x*.8+9, z)); if (y < by) { y = by; f = 1 }
    p.setXYZ(i, x, y, z); if (f) { c.setX(i, 1); c.setZ(i, 0) } }
  return weld(g)
}
// A HEWN BLOCK. h = half size, step = distance of its points, torn = its +x end is a fresh break. aC.x = 1 where stone broke away (light, rough)
// worn faces that are not quite flat, ends not quite square, edges and corners knocked off along planes of different size
export function hewn(h,sd,step,{torn=0,cuts=9,crisp=true}={}) {
  const R = (i,j) => h3(sd*1.37+i, j*2.1+sd, i*.77+j), r = .014, lines = a => { const n = Math.max(1, Math.round((2*a-.07)/step)), L = [-a, -a+r, -a+r*2.4]; for (let i = 1;i < n;i++) L.push(-a+.035+(2*a-.07)*i/n); return [...L, a-r*2.4, a-r, a] }
  const L = h.map(lines), pos = [], idx = [], C = []
  const planes = []; for (let i = 0;i < cuts;i++) { const big = i < 2, corner = R(i, 1) < (big ? .75 : .35), sg = [R(i, 2) < .5 ? -1 : 1, R(i, 3) < (corner ? .8 : .68) ? 1 : -1, R(i, 4) < .5 ? -1 : 1], ax = corner ? -1 : R(i, 5) < .22 ? 1 : R(i, 5) < .62 ? 0 : 2   // ax = the direction along the edge
    const n = nrm([0,1,2].map(k => k === ax ? 0 : sg[k]*(.45+R(i, 6+k)*1.1))), P = [0,1,2].map(k => k === ax ? (R(i, 9)*2-1)*h[k]*.95 : sg[k]*h[k]), d = (big ? mix(.05, .165, R(i, 10)) : mix(.012, .065, R(i, 10)**1.5))*clamp(h[0]/.5, .7, 1.25); planes.push({n, P, d, ax, sl:mix(.22, .75, R(i, 11))}) }
  const lean = [R(50, 1)-.5, R(50, 2)-.5, R(50, 3)-.5, R(50, 4)-.5]
  for (let a = 0;a < 3;a++) for (const sg of [-1, 1]) { const u = (a+1)%3, v = (a+2)%3, A = L[u], B = L[v], b0 = pos.length/3
    for (const y of B) for (const x of A) { const q = [0,0,0]; q[a] = sg*h[a]; q[u] = x; q[v] = y
      const c = q.map((x,k) => clamp(x, -h[k]+r, h[k]-r)), nd = nrm(sub(q, c)); let p = add(c, nd, r), f = 0; const e = q.map((x,k) => h[k]-Math.abs(x)).sort((a,b) => a-b), ed = e[1]
      const top = sm(.5, .9, nd[1]), w1 = fbm(p[0]*3.1+sd*3, p[1]*3.1+7, p[2]*3.1+sd)-.5, w2 = vn(p[0]*9+sd, p[1]*9, p[2]*9+sd*5)-.5; p = add(p, nd, (w1*.030+w2*.012*(1-.7*top))*(1-.62*top)-.006*(1-top))                 // uneven faces, the top is worn
      p[0] *= 1-.045*(1+Math.sign(p[0])*lean[0]*2*p[2]/h[2])*Math.min(1, .5/h[0])*.7; p[2] *= 1-.05*(1+Math.sign(p[2])*lean[1]*2*p[0]/h[0])*.7                                                                         // ends not square
      if (p[1] < 0) { const k = -p[1]/h[1]; p[0] *= 1-.05*k*k; p[2] *= 1-.06*k*k }
      const ro = (vn(p[0]*21+sd, p[1]*21, p[2]*21)-.5)*.016+(vn(p[0]*8+sd, p[1]*8+3, p[2]*8)-.5)*.022
      for (const t of planes) { const o = sub(p, t.P); let k = dot(o, t.n)+t.d+ro*Math.min(1, t.d*22); if (t.ax >= 0) k -= Math.abs(o[t.ax])*t.sl*(.6+.8*vn(p[0]*6, p[2]*6, sd)); if (k > 0) { p = add(p, t.n, -k); f = Math.max(f, Math.min(1, k/.014)) } }
      if (ed < .05) { const k = Math.exp(-ed/.012)*Math.max(0, vn(p[0]*26+sd, p[1]*26, p[2]*26+sd)-.45)*.030; p = add(p, nrm(p.map((x,j) => x/h[j])), -k); if (k > .006) f = Math.max(f, .6) }
      if (torn) { const a = p[1]/h[1], b = p[2]/h[2], st = x => { const k = Math.floor(x); return k+sm(.78, 1, x-k) }, N = (i,j) => vn(i*1.7+sd*5.3, j*2.1+sd, sd)*.55+vn(st(i*2.3+sd)*1.9, st(j*2.9), sd+9)*.33+vn(i*8, j*8, sd)*.12, lx = h[0]-torn*(.10+.90*N(a, b))-torn*.35*(a < 0 ? -a*lean[2] : a*lean[3]); if (p[0] > lx) { p[0] = lx+(h3(Math.round(p[1]*40)+sd, Math.round(p[2]*40), 3)-.5)*torn*.22; f = 1 } }
      pos.push(...p); C.push(f, 0, Math.max(0, 1-ed/.035), 1) }
    for (let j = 0;j < B.length-1;j++) for (let i = 0;i < A.length-1;i++) { const a = b0+j*A.length+i, b = a+1, c = a+A.length, d = c+1, s1 = (i+j)&1; sg > 0 ? (s1 ? idx.push(a, b, d, a, d, c) : idx.push(a, b, c, b, d, c)) : (s1 ? idx.push(a, d, b, a, c, d) : idx.push(a, c, b, b, c, d)) } }
  let g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(pos.length/3*2), 2)); g.setAttribute('aC', new T.Float32BufferAttribute(C, 4)); return crisp ? toCreasedNormals(g, .55) : weld(g)
}
const STR = (h,m) => `{vec3 H0=vec3(${h.map(x => x.toFixed(4))}),M=min(vec3(${m.map(x => x.toFixed(4))}),aJ.xyz*.8),a=abs(p);p=sign(p)*mix(a*(aJ.xyz-M)/(H0-M),a-H0+aJ.xyz,step(H0-M,a));}`
// ================= shapes
// box with worn edges: r = rounding, chip = depth of broken edges, lum = unevenness of the faces
function box(h,r,seg,{chip=.0,lum=.0,sd=0,fr=5,skirt=0,few=0}={}) {
  const lines = (h,n) => { const a = few ? [-h, -h+r*1.1] : [-h, -h+r*.35, -h+r*1.1, -h+r*2.6], b = a.map(x => -x).reverse(), i0 = a.at(-1), i1 = b[0], m = []; for (let i = 1;i < n;i++) m.push(i0+(i1-i0)*i/n); return [...a, ...m, ...b] }
  const L = h.map((x,i) => seg[i] ? lines(x, seg[i]) : [-x, -x+r*.8, x-r*.8, x]), pos = [], idx = [], fc = [], uv = [], col = [], ed1 = []
  for (let ax = 0;ax < 3;ax++) for (const sg of [-1, 1]) { const u = (ax+1)%3, v = (ax+2)%3, A = L[u], B = L[v], b0 = pos.length/3
    for (const y of B) for (const x of A) { const q = [0,0,0]; q[ax] = sg*h[ax]; q[u] = x; q[v] = y; pos.push(...q); fc.push(ax) }
    for (let j = 0;j < B.length-1;j++) for (let i = 0;i < A.length-1;i++) { const a = b0+j*A.length+i, b = a+1, c = a+A.length, d = c+1; sg > 0 ? idx.push(a, b, d, a, d, c) : idx.push(a, d, b, a, c, d) } }
  for (let i = 0;i < pos.length;i += 3) { const q = [pos[i], pos[i+1], pos[i+2]], c = q.map((x,k) => clamp(x, -h[k]+r, h[k]-r)); let d = sub(q, c); const nd = nrm(d); let p = add(c, nd, r)
    const e = h.map((x,k) => x-Math.abs(q[k])).sort((a,b) => a-b), ed = e[1], co = e[2]
    if (chip) { const N = fbm(p[0]*fr+sd, p[1]*fr+sd*1.7, p[2]*fr+3), n2 = vn(p[0]*17+sd, p[1]*17, p[2]*17); const k = Math.exp(-ed/(chip*1.1))*Math.max(0, N-.42)*3.2*chip+Math.exp(-(ed+co)/(chip*2.4))*chip*(.2+1.1*h3(sd, Math.sign(q[0])+Math.sign(q[1])*3, Math.sign(q[2])))+Math.exp(-ed/.02)*n2*chip*.22; p = add(p, nrm(c.map((x,j) => p[j]/h[j])), -k) }
    if (lum) p = add(p, nd, (fbm(p[0]*3+sd, p[1]*3+7, p[2]*3)-.5)*lum*(Math.abs(q[1]-h[1]) < 1e-6 ? .7 : 2.2))
    if (skirt) { const dn = sm(h[1]-.045, h[1]-.085, q[1])*skirt; p[0] += Math.sign(q[0])*dn*sm(h[0]-.03, h[0], Math.abs(q[0])); p[2] += Math.sign(q[2])*dn*sm(h[2]-.03, h[2], Math.abs(q[2])); if (q[1] > -h[1]*.2) { p[0] += (vn(q[2]*5+sd, 3, sd)-.5)*.045*(q[0]/h[0])**3; p[2] += (vn(q[0]*4+sd, 7, sd)-.5)*.04*(q[2]/h[2])**3 } }
    pos[i] = p[0]; pos[i+1] = p[1]; pos[i+2] = p[2]; const x = q[0], fx = fc[i/3]; ed1.push(ed); uv.push(...(fx === 0 ? [.5+q[2]/1.5, .5+q[1]/1.5] : fx === 1 ? [q[2]/1.5+.1, x/1.5] : [q[1]/1.5+.43, x/1.5])); col.push(0, fx === 0 ? 1 : 0, Math.max(0, 1-ed/.035), 1) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setAttribute('aC', new T.Float32BufferAttribute(col, 4)); return weld(g)
}
// normals smooth over seams of the picture coordinates
function weld(g) { const p = g.attributes.position, I = g.index.array, m = new Map, key = i => `${Math.round(p.getX(i)*2e3)},${Math.round(p.getY(i)*2e3)},${Math.round(p.getZ(i)*2e3)}`, N = [], id = Array.from({length:p.count}, (_,i) => { const k = key(i); if (!m.has(k)) { m.set(k, N.length); N.push([0,0,0]) } return m.get(k) }), P = i => [p.getX(i), p.getY(i), p.getZ(i)]
  for (let k = 0;k < I.length;k += 3) { const a = P(I[k]), c = cross(sub(P(I[k+1]), a), sub(P(I[k+2]), a)); for (let e = 0;e < 3;e++) { const n = N[id[I[k+e]]]; n[0] += c[0]; n[1] += c[1]; n[2] += c[2] } }
  const o = new Float32Array(p.count*3); for (let i = 0;i < p.count;i++) o.set(nrm(N[id[i]]), i*3); g.setAttribute('normal', new T.BufferAttribute(o, 3)); return g }
function stump(sd,tn,lo) {
  const G = [], x0 = BH_[0]-.40, body = box([(x0+BH_[0])/2, BH_[1], BH_[2]], .012, lo ? [0,0,0] : [6, 1, 1], {chip:.016, lum:.004, sd:sd*9.1+2, fr:9}); { body.translate((x0-BH_[0])/2, 0, 0); const c = body.attributes.aC; for (let i = 0;i < c.count;i++) c.setY(i, 0) } G.push(body)
  if (tn) for (const [h,x,r,g] of [[[.075, .058, .036], -BH_[0]-.066, 0, 1], [[.032, BH_[1]+.0055, BH_[2]+.0055], -BH_[0]+.15, 1, 0]]) { const q = box(h, .006, [0,0,0]), c = q.attributes.aC; q.translate(x, 0, 0); for (let i = 0;i < c.count;i++) c.setXYZ(i, r, g, 1); G.push(q) }
  const P = [], C = [], U = [], n = lo ? 3 : 10, d = 2*BH_[1]/n, sl = [h3(sd, 1, 77)-.5, h3(sd, 2, 77)-.5], quad = (a,b,c,e,k) => { for (const p of [a,b,c,a,c,e]) { P.push(...p); C.push(0, k, .5, 1); U.push(p[1]/1.5+.43, p[0]/1.5) } }
  for (let i = 0;i < n;i++) for (let j = 0;j < n;j++) { const y0 = -BH_[1]+i*d, z0 = -BH_[2]+j*d, u = vn(i*.42+sd*7, j*.42, sd*3)*.62+vn(i*1.1+sd, j*1.1, 7)*.2+h3(i+sd*3, j, 5)*.22+(sl[0]*i+sl[1]*j)/n*.7, L = .012+.11*clamp((u-.15)/.6, 0, 1)+.30*clamp((u-.52)/.45, 0, 1)**1.5, xa = x0-.03, x1 = x0+L*.55, x2 = x0+L, cy = y0+d/2, cz = z0+d/2, dy = (h3(i, j, sd)-.5)*.05*L/.3, dz = (h3(j, i, sd+2)-.5)*.05*L/.3
    const ring = (x,k,a,b) => [[x, cy+a-d/2*k, cz+b-d/2*k], [x, cy+a+d/2*k, cz+b-d/2*k], [x, cy+a+d/2*k, cz+b+d/2*k], [x, cy+a-d/2*k, cz+b+d/2*k]], R = [ring(xa, 1, 0, 0), ring(x1, .86, dy*.4, dz*.4), ring(x2, .18+.3*h3(i, j, 9), dy, dz)], out = [j === 0, i === n-1, j === n-1, i === 0]
    for (let k = 0;k < 2;k++) for (let e = 0;e < 4;e++) { const f = (e+1)%4; quad(R[k][e], R[k][f], R[k+1][f], R[k+1][e], out[e] && k === 0 ? 0 : 2) } quad(R[2][0], R[2][1], R[2][2], R[2][3], 2) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('aC', new T.Float32BufferAttribute(C, 4)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.computeVertexNormals()
  return mergeGeometries([...G.map(g => g.toNonIndexed()), g])
}
const BH_ = [.9, .1, .1]
// one splinter along x, length 2, pointed at both ends
function splinter(sd) { const P = [], n = 4, R = (x,r,a) => Array.from({length:n}, (_,i) => { const q = a+i/n*2*PI+h3(sd, i, 1)*.5; return [x, Math.cos(q)*r*(1+.6*h3(sd, i, 2)), Math.sin(q)*r*.55] }), L = [R(-1, .012, 0), R(-.35, .10+.06*h3(sd, 1, 5), .2), R(.3, .085, .35), R(1, .008, .5)]; for (let k = 0;k < 3;k++) for (let i = 0;i < n;i++) { const j = (i+1)%n, a = L[k][i], b = L[k][j], c = L[k+1][j], d = L[k+1][i]; P.push(...a, ...b, ...c, ...a, ...c, ...d) } const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(P.length/3*2), 2)); g.computeVertexNormals(); return g }
const tint = (g,r,gg=.5,b=.5,a=1) => { const n = g.attributes.position.count, c = new Float32Array(n*4); for (let i = 0;i < n;i++) { c[i*4] = r; c[i*4+1] = gg; c[i*4+2] = b; c[i*4+3] = a } g.setAttribute('aC', new T.BufferAttribute(c, 4)); if (!g.attributes.uv) g.setAttribute('uv', new T.BufferAttribute(new Float32Array(n*2), 2)); return g }
// surface swept along a line: at(i/n) gives {p, x, y}; sec = [[x,y],...]
function sweep(n,at,sec,closed=false) {
  const pos = [], idx = [], m = sec.length; for (let i = 0;i <= n;i++) { const a = at(i/n), k = a.k ?? 1; for (const [x,y] of sec) pos.push(...add(add(a.p, a.x, x*k), a.y, y*k)) }
  for (let i = 0;i < n;i++) for (let j = 0;j < (closed ? m : m-1);j++) { const a = i*m+j, b = i*m+(j+1)%m, c = a+m, d = b+m; idx.push(a, c, b, b, c, d) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g
}
// round end tile with a simple flower of eight petals, looking along +z
function disc(R,hi) {
  if (!hi) { const g = new T.CircleGeometry(R, 7); g.deleteAttribute('uv'); return g }
  const rr = [0, .12, .21, .27, .36, .52, .66, .75, .80, .91, 1, 1], na = 32, pos = [], idx = []
  rr.forEach((q,i) => { for (let j = 0;j < na;j++) { const a = j/na*2*PI, pet = Math.pow(Math.abs(Math.cos(a*4)), .6), z = i === rr.length-1 ? -.35*R : q < .22 ? .16*Math.sqrt(Math.max(0, 1-(q/.24)**2)) : q < .3 ? 0 : q < .75 ? .13*pet*Math.sin(PI*clamp((q-.27)/.48, 0, 1))**.7 : q < .8 ? 0 : .17*Math.sin(PI*clamp((q-.78)/.24, 0, 1))**.5; pos.push(Math.cos(a)*q*R, Math.sin(a)*q*R, i === rr.length-1 ? z : z*R) } })
  for (let i = 0;i < rr.length-1;i++) for (let j = 0;j < na;j++) { const a = i*na+j, b = i*na+(j+1)%na, c = a+na, d = b+na; idx.push(a, c, b, b, c, d) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g
}
// one length of roof (ML m along z): ridge, two falling sides with round and flat tiles, red rafters below. y = 0 is the under side at the ridge
const ML = .99, MW = .74, ROW = ML/3
function roof(hi) {
  const G = [], P = (g,k) => { if (g.index) g = g.toNonIndexed(); g.deleteAttribute('uv'); G.push(tint(g, k, rnd())) }, X = [1,0,0], slope = x => { const q = x/MW; return .40-.34*q+.075*q*q*q }             // height of the roof over x, a little lifted at the eave
  const arc = (r,n,a0=-.12,a1=PI+.12) => Array.from({length:n+1}, (_,i) => { const a = a0+(a1-a0)*i/n; return [Math.cos(a)*r, Math.sin(a)*r] })
  for (const sd of [-1, 1]) { const line = (x0,x1,dy=0) => f => { const x = mix(x0, x1, f), e = .01, t = nrm([sd, (slope(x+e)-slope(x-e))/(2*e), 0]); return {p:[sd*x, slope(x)+dy, 0], t, x:[0,0,sd], y:nrm(cross(t, [0,0,sd]).map(v => v*(cross(t, [0,0,sd])[1] < 0 ? -1 : 1)))} }
    for (let r = 0;r < 3;r++) { const z = (r-1)*ROW, mv = (g,j=0) => { g.translate(0, j, z+rnd(-.006, .006)); return g }
      const parts = hi ? [[.08, .43], [.40, MW]] : [[.08, MW]]
      parts.forEach(([a,b],i) => P(mv(sweep(hi ? 5 : 2, line(a, b, .035+i*.006), arc(.078+i*.003, hi ? 9 : 3))), 1+rnd(0,.02)))
      if (hi) { const l = line(.385, .425, .037)(0); P(mv(sweep(1, line(.37, .405, .036), arc(.089, 9))), 1) }
      const e = line(MW-.001, MW, .035)(1), d = disc(.098, hi); if (sd > 0) d.rotateY(PI/2); else d.rotateY(-PI/2); d.rotateZ(-sd*.12); d.translate(e.p[0]+sd*.02, e.p[1]+.012, 0); P(mv(d), 1)
      // flat tile between this row and the next
      const pan = Array.from({length:hi ? 6 : 3}, (_,i, n=hi ? 5 : 2) => { const f = i/n; return [mix(-ROW*.5, ROW*.5, f), -.035*Math.sin(PI*f)] }), zz = ROW*.5
      const steps = hi ? 3 : 1; for (let i = 0;i < steps;i++) { const g = sweep(hi ? 2 : 1, line(mix(.08, MW-.03, i/steps), mix(.08, MW-.03, (i+1)/steps)+.02, .012-i*.0+(hi ? .014 : 0)*0), pan); if (hi) { const pa = g.attributes.position; for (let k = 0;k < pa.count;k++) pa.setY(k, pa.getY(k)+.016*(Math.abs(pa.getX(k))-mix(.08, MW-.03, i/steps))/((MW-.11)/steps)) ; g.computeVertexNormals() } g.translate(0, 0, zz); P(mv(g), 1) }
      if (hi) { const g = sweep(1, f => ({p:[sd*(MW-.012), slope(MW)+.012-f*.055, 0], x:[0,0,1], y:[sd,0,0]}), pan.map(([x,y]) => [x, y*.25])); const pa = g.attributes.position; for (let k = pa.count/2;k < pa.count;k++) { const z = pa.getZ(k); pa.setY(k, pa.getY(k)-.02*Math.cos(z/ROW*PI)) } g.computeVertexNormals(); g.translate(0, 0, zz); P(mv(g), 1) }
    }
    // board and rafters
    const b = sweep(hi ? 3 : 1, line(.0, MW-.05, -.045), [[-ML/2, 0], [ML/2, 0]]); P(b, 0)
    if (hi) for (let r = 0;r < 4;r++) { const g = new T.BoxGeometry(MW-.1, .06, .055, 1, 1, 1), q = line(.37, .371, 0)(0); g.rotateZ(Math.atan2(q.t[1], q.t[0]*1)*(sd > 0 ? 1 : 1)+(sd < 0 ? PI : 0)); g.translate(sd*.35, slope(.35)-.085, (r-1.5)*ML/4); P(g, 0) }
  }
  // ridge: two flat layers and a round one
  for (const [w,h,y] of hi ? [[.17, .035, .425], [.145, .035, .462], [.12, .03, .497]] : [[.16, .1, .46]]) { const g = new T.BoxGeometry(w*2, h, ML, 1, 1, 1); g.translate(0, y, 0); P(g, 1) }
  const rl = f => ({p:[0, .515, mix(ML/2+.01, -ML/2-.01, f)], x:[1,0,0], y:[0,1,0]}); P(sweep(hi ? 2 : 1, rl, arc(.092, hi ? 12 : 4)), 1)
  if (hi) for (const z of [-ML*.25, ML*.25]) P(sweep(2, f => ({p:[0, .515, z+mix(.03, -.03, f)], x:[1,0,0], y:[0,1,0], k:f === .5 ? 1.13 : 1.1}), arc(.092, 12)), 1)
  const g = mergeGeometries(G); return hi ? smooth(g) : g
}
// joins equal corners again and keeps hard edges above 40 degrees apart (normals are already right per part)
const smooth = g => mergeVertices(g, 1e-4)
// one round tile with its flower, flying alone
function tile() { const L = .62, arc = (r,n) => Array.from({length:n+1}, (_,i) => { const a = -.1+(PI+.2)*i/n; return [Math.cos(a)*r, Math.sin(a)*r] }), r = .15, at = f => ({p:[0, .05*Math.sin(f*PI)-.06, mix(-L/2, L/2, f)], x:[-1,0,0], y:[0,1,0]}), a = sweep(8, at, arc(r, 12)), b = sweep(8, at, arc(r*.8, 12)); { const i = b.index.array; for (let k = 0;k < i.length;k += 3) [i[k], i[k+1]] = [i[k+1], i[k]]; b.computeVertexNormals() } const d = disc(r*1.2, true); d.translate(0, -.045, L/2+.02); return mergeGeometries([a, b, d].map(g => { g = g.toNonIndexed(); g.deleteAttribute('uv'); return tint(g, 1, .5) })) }
// ornament that rides on the ridge every few metres: a short round tile that lifts its end, closed by a big flower. +z looks towards the rider
function crest(hi) { const G = [], n = hi ? 18 : 7, arc = r => Array.from({length:n+1}, (_,i) => { const a = -.25+(PI+.5)*i/n; return [Math.cos(a)*r, Math.sin(a)*r] }), at = f => ({p:[0, .52+.16*f*f, mix(-.42, .2, f)], x:[-1,0,0], y:nrm([0, 1, -.5*f]), k:mix(.75, 1, f)}), d = disc(.205, hi)
  G.push(sweep(hi ? 8 : 2, at, arc(.165)), sweep(1, f => ({...at(.86+f*.09), k:1.16}), arc(.165))); d.rotateX(-.16); d.translate(0, .70, .235); G.push(d); if (hi) { const b = new T.BoxGeometry(.30, .22, .5); b.translate(0, .50, -.08); G.push(b) }
  return mergeGeometries(G.map(g => { g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv'); return tint(g, 1, .35) })) }
// closes the end of a roof: red boards along both slopes, filled in between, big flower on top
function gable(hi) { const G = [], slope = x => { const q = x/MW; return .40-.34*q+.075*q*q*q }, wood = g => { g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv'); G.push(tint(g, 0, .4)) }
  const xs = [-MW, -.5, -.25, 0, .25, .5, MW], sh = new T.Shape; sh.moveTo(-MW+.03, slope(MW)-.12); for (const x of xs) sh.lineTo(x*.97, slope(Math.abs(x))-.02); sh.lineTo(MW-.03, slope(MW)-.12); for (const x of [.5, .2, 0, -.2, -.5]) sh.lineTo(x, slope(Math.abs(x))-.24)
  const e = new T.ExtrudeGeometry(sh, {depth:.055, bevelEnabled:hi, bevelSize:.012, bevelThickness:.012, bevelSegments:1}); e.translate(0, 0, .0); wood(e); const f = new T.Shape; f.moveTo(-.52, .1); f.lineTo(0, .36); f.lineTo(.52, .1); f.lineTo(0, .06); const q = new T.ExtrudeGeometry(f, {depth:.03, bevelEnabled:false}); q.translate(0, 0, -.03); wood(q)
  const c = crest(hi); c.scale(1.05, 1.05, .9); c.translate(0, -.045, .0); return mergeGeometries([...G, c]) }
// turned bodies along y, -1..1 is stretched to the length aJ.y. black = lacquered foot
function turned(prof,n,black) { const g = new T.LatheGeometry(prof.map(a => new T.Vector2(...a)), n), u = g.attributes.uv, p = g.attributes.position, c = []; for (let i = 0;i < p.count;i++) { const flat = Math.abs(p.getY(i)) > .995 && Math.hypot(p.getX(i), p.getZ(i)) < .19; u.setXY(i, u.getX(i)*1.05, p.getY(i)/1.5); c.push(black, 0, black ? (p.getY(i) > .6 ? .8 : .2) : 0, 1) } g.setAttribute('aC', new T.Float32BufferAttribute(c, 4)); return g }
const pillar = hi => { const pr = [], m = hi ? 10 : 2; for (let i = 0;i <= m;i++) { const f = i/m; pr.push([.205-.022*f+.006*Math.sin(f*PI)+(hi ? .003*Math.sin(i*2.4) : 0), -1+2*f]) } return turned(pr, hi ? 32 : 10, 0) }
const collar = hi => turned([[.0,-1],[.245,-1],[.25,-.96],[.25,-.62],[.262,-.6],[.262,-.5],[.25,-.48],[.247,.7],[.262,.72],[.262,.9],[.25,.93],[.236,1],[.0,1]], hi ? 32 : 10, 1)
function rock(sd,d=2) { let g = new T.IcosahedronGeometry(1, d); g.deleteAttribute('uv'); g.deleteAttribute('normal'); g = mergeVertices(g, 1e-3); const cut = Array.from({length:9}, (_,i) => [nrm([h3(sd,i,1)-.5, h3(sd,i,2)-.5, h3(sd,i,3)-.5]), .42+.35*h3(sd,i,4)]); const p = g.attributes.position; for (let i = 0;i < p.count;i++) { let a = [p.getX(i), p.getY(i), p.getZ(i)]; for (const [n,d] of cut) { const e = dot(a, n)-d; if (e > 0) a = add(a, n, -e) } const k = .62+.75*vn(a[0]*1.6+sd, a[1]*1.6, a[2]*1.6+sd); p.setXYZ(i, a[0]*k, a[1]*k*.75, a[2]*k*.9) } g = g.toNonIndexed(); g.computeVertexNormals(); return tint(g, 2) }
// ================= the plan of the pieces
// roots that came through the road: [s, t, height of its middle over the road] along f = 0 (tree) .. 1 (tip), thickness
let RTS = []
function rootLines() {
  const L = [], put = (side,t0,t1,len_,r0,id,lift=.15) => { const P = [], n = Math.round(len_*5); for (let i = 0;i <= n;i++) { const f = i/n, s = SB+2-f*len_, r = mix(r0, .022, f**.8); let t = mix(t0, t1, f)+.34*Math.sin(f*len_*.62+id*3)+.15*Math.sin(f*len_*1.7+id*7); const c = way(Math.min(s, SB+3)); if (side && (t-c)*side < .80+r) t = c+side*(.80+r); P.push([s, t, side ? r*lift+.04*Math.sin(f*len_*1.3+id)-.02 : -r+.020, r]) } L.push({P, r0, id, n}) }
  put(-1, -1.5, -2.6, 19, .23, 31, .40); put(-1, -2.4, -1.5, 26, .19, 32, .35); put(1, 2.5, 1.9, 23, .22, 33, .40); put(1, 1.9, 2.9, 15, .17, 34, .35); put(-1, -2.9, -3.2, 30, .12, 35, .3); put(1, 3.0, 2.5, 31, .11, 36, .3)
  put(0, -1.9, 1.9, 8.5, .10, 37); put(0, 2.2, -2.1, 14, .09, 38); put(0, -2.4, 1.2, 20, .065, 39)
  return RTS = L
}
// what a root does to the stone over it: [lift, lean across, lean along]
function lifted(s,t,hx,hz) { let u = 0, a = 0, b = 0; for (const {P} of RTS) for (let i = 0;i < P.length;i += 2) { const [rs,rt,ru,r] = P[i], x = (rt-t)/(hx+.05), z = (rs-s)/(hz+.05); if (Math.abs(x) > 1 || Math.abs(z) > 1 || r < .03) continue; const k = (r+ru)*(1-.35*Math.max(Math.abs(x), Math.abs(z))); if (k > u) { u = k; a = x*k/hx*.9; b = z*k/hz*.9 } } return [Math.min(u, .17), clamp(a, -.24, .24), clamp(b, -.2, .2)] }
function plan() {
  const dir3 = (F,a,b,c) => add(add([F.r[0]*a, F.r[1]*a, F.r[2]*a], F.n, b), F.f, c)
  // paving: rows of hewn stones across the road. Rows of very different depth, stones from 35 cm to 2 m, pairs of small ones, large ones that reach over two rows
  const stone = (s,t,hx,hy,hz,u,q={},tl=.007) => { const F = frame(s), yaw = rnd(-.02, .02); let X = nrm(add(F.r, F.f, yaw)), Y = nrm(add(add(F.n, F.r, rnd(-tl, tl)-(q.la || 0)), F.f, rnd(-tl, tl)-(q.lb || 0))), Z = nrm(cross(X, Y)); X = nrm(cross(Y, Z)); const p = on(F, t, u-hy), e_ = q.torn ? hx : Math.max(hx, hz), cl = e_ < .36 ? 0 : e_ < .66 ? 1 : 2; if (q.flip) { X = X.map(v => -v); Z = Z.map(v => -v) }
    if (hz > hx*1.15 && !q.torn) piece('slab', Z, Y, X.map(v => -v), p, [hz, hy, hx], {s, t, w:0, cl, ...q}); else piece('slab', X, Y, Z, p, [hx, hy, hz], {s, t, w:0, cl, ...q}) }
  const rows = []; { const D = [.46, .60, .60, .74, .74, .74, .92, .92, 1.16]; let s = SA-.35, g = 0; while (s < SB+1.2) { const ring = s > LA+3 && s < LB-3; if (ring && g > 3.1) { rows.push({s, d:.42, beam:1}); s += .42; g = 0; continue } const d = pick(D)*rnd(.95, 1.05); rows.push({s, d}); s += d; g += d } }
  let held = []; rows.forEach((R,row) => { const {s,d:dz} = R
    if (R.beam) { const F = frame(s+.21), Zb = nrm(cross(F.r, F.n)); if (OPEN(s+.21) > 0) { const q = {s:s+.21, w:1, ang:2}, br = CUT+(s > LA+40 ? rnd(-.5, -.25) : rnd(-.35, .45)), E = DW+.12, m = -.45, R0 = scl(F.r, -1), Z0 = scl(Zb, -1), gap = cutL(s+.21) > -2, bl = gap || s < LA+47 && rnd() < .3 ? cutL(s+.21)-rnd(.35, 1.5) : -E, put = (type,a,b,fl,o) => piece(type, fl ? R0 : F.r, F.n, fl ? Z0 : Zb, on(F, (a+b)/2, -.10), [(b-a)/2-.002, .115, .195], {...q, t:(a+b)/2, ...o})
      put('stump', m, br, 0, {core:1, tn:0}); put('stump', br, E, 1, {tn:1, out:1}); const sleeve = (x,out) => { const k = seed; piece('beam', F.r, F.n, Zb, on(F, x, -.10), [.36, .121, .201], {...q, t:x+out*.2, out, cover:1}); seed = k }; sleeve(br, 1); if (bl > -E+.9) { sleeve(bl, -1); put('stump', bl, m, 1, {core:1, tn:0}); put('stump', -E, bl, 0, {tn:1, out:-1}) } else put('beam', -E, m, 0, {core:1}) } else piece('beam', F.r, F.n, Zb, on(F, 0, -.10), [DW+.12, .115, .195], {s:s+.21, t:.5, w:1, ang:2}); held = []; return }
    const W = DW, tail = 0, sink = sm(SB-7, SB+1, s), head = 1-sm(SA+.2, SA+2.6, s), nx = rows[row+1], turn = dot(cross(frame(s).f, frame(s+dz).f), frame(s+dz/2).n)/dz, old = sm(LB+10, LB+30, s), H = held; held = []
    const full = s < LB+4; let t = full ? -3.53 : -W+rnd(-.22, .16), end = full ? 3.53 : W+rnd(-.16, .22)
    const lay = (t,w,s0,d,q0) => { const c = t+w/2, lf = 1+c*turn, far = Math.abs(c-way(s0+d/2))-w/2; if (head > 0 && Math.abs(c) > 1.2 && rnd() < head*.75) return; if (tail > 0 && (rnd() < tail*.8 || Math.abs(c) > mix(3.4, 1.4, tail)) && far > .55) return
      if (OPEN(s0+d/2) > 0 && !q0) { const cr = CUT+rnd(-.3, .3), cl = cutL(s0+d/2)+rnd(-.2, .2); if (cr > t+.38 && cr < t+w-.38) { lay(t, cr-t, s0, d, {torn:1, core:1}); lay(cr, t+w-cr, s0, d, {torn:1, flip:1, out:1}); return } if (s0 < LA+48 && cl > t+.38 && cl < t+w-.38) { lay(t, cl-t, s0, d, {torn:1, out:-1}); lay(cl, t+w-cl, s0, d, {torn:1, flip:1, core:1}); return } }
      const lane = sm(.15, 1.0, far), g = rnd(.006, .016), rg = s0 > LA && s0 < LB ? 1 : 0, u = rnd(-.008, .004)+lane*(rnd(-.030, .016)*(1+old*.9+rg*1.1)-sink*(.05+.17*rnd())*sm(.2, 2.2, far)), R = old > .2 ? lifted(s0+d/2, c, w/2, d/2).map(v => v*lane) : [0,0,0]; if (R[0] > 0 || sink > 0) q0 = {...q0, la:R[1]+lane*sink*(rnd() < .5 ? -1 : 1)*rnd(.05, .14), lb:R[2]+lane*sink*(rnd() < .5 ? -1 : 1)*rnd(.03, .10)}; stone(s0+d/2+rnd(-.01, .01), c, w/2-g, rnd(.13, .21), d*lf/2-g*1.1, u+R[0]*.75, {edge:Math.abs(c)+w/2 > 3.0, ...q0}, .005+lane*(.010+.022*old+.018*rg)) }
    while (t < end-.25) { const h = H.find(h => t > h[0]-.25 && t < h[1]); if (h) { t = h[1]; continue } const lim = Math.min(end, ...H.filter(h => h[0] > t).map(h => h[0])), r = rnd(); let w = r < .22 ? rnd(.36, .58) : r < .52 ? rnd(.62, .90) : r < .84 ? rnd(.95, 1.35) : rnd(1.5, 2.05); if (dz < .55) w = Math.min(w, 1.1); if (s > LA && s < LB) w = Math.min(w, rnd(1.1, 1.5)); if (lim-t-w < .34) w = lim-t; if (w > 2.3) w /= 2
      if (w < .60 && dz > .7) { const k = rnd(.4, .6); lay(t, w, s, dz*k); lay(t, w, s+dz*k, dz*(1-k)) }                                           // two small ones, one behind the other
      else if (nx && !nx.beam && dz+nx.d < 1.75 && w > .6 && rnd() < .17) { lay(t, w, s, dz+nx.d); held.push([t, t+w]) }                            // one that reaches into the next row
      else lay(t, w, s, dz)
      t += w } })
  // a second, rough layer of large dark slabs 25 cm below: no sky shows through a joint. In the ring it breaks with the stones above it, half a metre behind their edge
  for (let s = SA-.2;s < LB+5.5;s += 1) { const m = s+.5, F = frame(m), Z = nrm(cross(F.r, F.n)), put = (a,b,o={}) => { if (b-a < .3) return; piece('under', F.r, F.n, Z, on(F, (a+b)/2, -.25-.11+rnd(-.02, .005)-(m > LA+2 && Math.round(m-SA)%2 ? .04 : 0)), [(b-a)/2, .11, m > LA+2 && m < LB-1 ? .68 : .53], {s:m, t:(a+b)/2, w:0, hov:-.9, ...o}) }
    if (OPEN(m) > 0) { const a = m < LA+48 ? cutL(m)+.08 : -3.56, b = CUT-.35; if (a > -3.5) put(-3.68, a+.28, {out:-1}); put(a > -3.5 ? a : -3.68, b, {core:1}); put(b-.28, 3.68, {out:1}) } else if (s < SA+.5) { for (let t = -3.56;t < 3.3;) { const w = Math.min(rnd(.6, 1.7), 3.56-t), b = rnd(0, .75), F1 = frame(m+b/2); piece('under', F1.r, F1.n, nrm(cross(F1.r, F1.n)), on(F1, t+w/2, -.36+rnd(-.07, .02)), [w/2-.01, rnd(.09, .15), .53-b/2], {s:m, t:t+w/2, w:0, hov:-.9}); t += w } }        // the torn beginning of the road
    else { const c = rnd(-.4, .4); const w = m > LA-2 && m < LB+2 ? 3.74 : 3.56; put(-w, c); put(c, w) } }
  { const F = frame(SA+10); piece('block', F.r, F.n, nrm(cross(F.r, F.n)), on(F, 0, -60), [.3, .3, .3], {s:SA+10, t:-2, w:0, drop:2}) }          // (the list must not be empty)
  // long edge stones that hang on the sides, some missing
  for (const sd of [-1, 1]) for (let s = SA+.4;s < SB-2;) { const L = rnd(.9, 1.7); if (rnd() < .6) stone(s+L/2, sd*(KB+.30+rnd(-.03, .06)), rnd(.17, .23), rnd(.13, .2), L/2-.03, rnd(-.16, -.04), {edge:true, w:6, side:1}); s += L }
  // red beams. A to B, thickness
  const beam = (A,B,up,a,b,q) => { const X = nrm(sub(B, A)), Z = nrm(cross(X, up)), Y = cross(Z, X); piece('beam', X, Y, Z, add(A, sub(B, A), .5), [len(sub(B, A))/2-.006, a, b], q) }
  const half = (F,a,b,u,th,fl,q) => { const X = fl ? scl(F.r, -1) : F.r, Z = nrm(cross(X, F.n)); piece('stump', X, F.n, Z, on(F, (a+b)/2, u), [(b-a)/2-.002, ...th], {...q, t:(a+b)/2}) }      // half a beam, broken at its +X end
  const band = (F,p,X,Y,h,q) => piece('band', X, Y, nrm(cross(X, Y)), p, h, {hov:.4, ang:3, ...q})      // black iron round every joint
  for (const sd of [-1, 1]) for (let s = SA+.2;s < SB-6;) { const L = rnd(2.2, 3.0), a = frame(s), b = frame(Math.min(SB+1, s+L)); const kh = s < LB ? .22 : .135; beam(on(a, sd*KB, .185-kh), on(b, sd*KB, .185-kh), a.n, kh, .125, {s:s+L/2, t:sd*KB, w:4, edge:true, side:1}); s += L }            // kerb
  for (let s = SA+1;s < SB-1.5;s += s > LA && s < LB ? 2.1 : 3) { const F = frame(s), k = inRing(s), e = RT-.15, op = OPEN(s) > 0, q0 = {s, t:rnd(-1, 1), w:3, hov:-1.1}; const E0 = s < LA-14 ? -1.15 : -e, th = [.15+.06*k, .14+.13*k]; if (op) { const b1 = CUT-rnd(.9, 1.5), b0 = s < LA+48 ? cutL(s)-rnd(.1, 1.1) : E0; half(F, -.5, b1, -.44, th, 0, {...q0, core:1, tn:0}); if (b0 > E0+.95) { half(F, b0, -.5, -.44, th, 1, {...q0, core:1, tn:0}); half(F, E0, b0, -.44, th, 0, {...q0, out:-1, tn:1}) } else beam(on(F, E0, -.44), on(F, -.5, -.44), F.n, ...th, {...q0, core:1}) } else beam(on(F, E0, -.44), on(F, e, -.44), F.n, ...th, q0); if (op) beam(on(F, CUT-.08, -.44), on(F, e, -.44), F.n, .15+.06*k, .14+.13*k, {...q0, t:2.6}) }                                                                             // ribs
  for (const t of [-3.3, -2.35, -1, 0, 1, 2.35, 3.3]) for (let s = SA+1;s < SB-4;s += 2.98) { const rg = s > LA-14 && s < LB; if (rg !== [-2.35, 0, 2.35].includes(t) || !rg && s < LA && t < -2) continue;  const a = frame(s), b = frame(s+3); beam(on(a, t, -.69), on(b, t, -.69), a.n, rg ? .17 : .13, rg ? .18 : .13, {s:s+1.5, t, w:5, hov:-1.2, low:Math.abs(t) > 3}) }                                                 // girders below
  // the roofs, their beams and pillars
  for (const sd of [-1, 1]) {
    const EA = SA+1.6, EB = SB-13; let s = EA, i = 0, gs = s
    const step = (s,d) => { let e = s, p = rim(s, sd).p; for (let k = 0;k < 80;k++) { e += .05; if (len(sub(rim(e, sd).p, p)) >= d) break } return e }
    while (s < EB) { if (i%4 === 0) gs = s; const e = step(s, ML-.02), a = rim(s, sd), b = rim(e, sd), m = rim((s+e)/2, sd), Z = nrm(sub(a.p, b.p)), Y = nrm(add(m.up, Z, -dot(m.up, Z))), late = s > LB ? sm(EB-9, EB, s) : 0, rw = s > LA && s < LB ? 6*(s-LA)/(LB-LA) : 0
      const hole = sd < 0 && s > LB-6 && s < LB+29; if (!hole && rnd() > late*.8) piece('roof', cross(Y, Z), Y, Z, add(add(a.p, sub(b.p, a.p), .5), Y, -.06), [MW, .3, ML/2], {s:(s+e)/2, t:sd*RT, w:11+rw, big:i%4 === 0, hov:1.1, rb:1, gs, n:i, sx:mix(.66, 1.12, m.k), sy:mix(1.12, 1.35, m.k)})
      if (i%2 === 1 && late < .1 && !hole) piece('crest', cross(Y, Z), Y, Z, add(add(a.p, sub(b.p, a.p), .5), Y, -.06), [.2, .3, .3], {s:(s+e)/2, t:sd*RT, w:13+rw, hov:1.3, rb:1, gs, n:i, sx:1.3, sy:1.2})
      if (i === 0) piece('gable', cross(Y, Z), Y, Z, add(add(a.p, Y, -.06), Z, .03), [MW, .3, .1], {s, t:sd*RT, w:13, big:true, hov:1.2, rb:1, gs, sx:.72, sy:1.1})
      s = e; i++ }
    for (let s = EA;s < EB;) { if (sd < 0 && s > LB-6 && s < LB+29) { s = LB+29; continue } const e = step(s, 1.98), a = rim(s, sd), b = rim(e, sd); beam(add(a.p, a.up, -.13), add(b.p, b.up, -.13), a.up, .135, .115, {s:(s+e)/2, t:sd*RT, w:8, hov:.9, rb:2}); if (a.u > 1.7) beam(add(a.p, a.up, -.66), add(b.p, b.up, -.66), a.up, .10, .08, {s:(s+e)/2, t:sd*RT, w:7.5, hov:.9, rb:2}); const X = nrm(sub(b.p, a.p)); if (inRing(e) > .5) band(b.F, add(b.p, b.up, -.13), X, nrm(add(b.up, X, -dot(b.up, X))), [.045, .147, .127], {s:e, t:sd*RT, w:10, rb:2}); s = e }
    for (let s = EA+.9;s < EB;) { if (sd < 0 && s > LB-6 && s < LB+29) { s = LB+29.9; continue } const R = rim(s, sd), {F,u,t} = R
      if (u > 1.5) { const top = u-.24, h0 = .24, hc = .34, sh = (top-h0-2*hc)/2, ax = F.n, X = F.r, Z = nrm(cross(X, ax))
        piece('slab', X, ax, Z, on(F, t, -.20), [.60, .24, .60], {s, t, w:5, big:true, edge:true, rb:4}); piece('collar', X, ax, Z, on(F, t, h0-.20+hc), [PR, hc, PR], {s, t, w:7, edge:true, rb:4}); piece('pillar', X, ax, Z, on(F, t, h0-.20+2*hc+sh+.02), [PR, sh+.17, PR], {s, t, w:7.6, big:true, hov:1.6, edge:true, rb:4})
        beam(on(F, t-1.12, u-.78), on(F, t+1.12, u-.78), F.n, .165, .125, {s, t, w:8.6, hov:1.2, rb:4}); beam(on(F, t-sd*.1, -.44), on(F, t+sd*.75, -.44), F.n, .15, .13, {s, t, w:4, hov:-.8, rb:4}) ; s += 4.6 }
      else { const A = on(F, sd*KB, -.12), B = add(R.p, R.up, -.2); beam(A, B, F.f, .095, .095, {s, t, w:6, hov:.8, rb:2}); s += 1.5 } }
    // inside the ring a red rail on short posts runs along both edges: seen from the road it draws the ring as two red lines with rungs
    for (let s = LA+2.5;s < LB-3;s += 1.72) { const a = frame(s), b = frame(s+1.72); beam(on(a, sd*KB, .16), on(a, sd*KB, 1.0), a.f, .12, .12, {s, t:sd*KB, w:7, hov:.6}); beam(on(a, sd*KB, 1.12), on(b, sd*KB, 1.12), a.n, .14, .17, {s:s+.86, t:sd*KB, w:9, hov:.6, rail:1}) }
  }
  return all
}
// small stones jump where a piece slams in and where one breaks away. off = speed, bul = seconds they live
function crumbs() {
  const mk = (q,S,n,up,sp,big) => { for (let i = 0;i < n;i++) { const e = q.h, a = rnd(-1, 1), c = rnd(-1, 1), p = add(add(add(q.p, q.X, e[0]*a), q.Z, e[2]*c), q.Y, e[1]*rnd(-.5, 1)), r = big === 3 ? rnd()**1.7*.13+.03 : big === 2 ? rnd(.17, .36) : big ? rnd(.07, .24) : rnd()**2.6*.085+.012, v = add(add([rnd(-sp, sp), rnd(-.3, .6)*sp, rnd(-sp, sp)], q.Y, rnd(.3, 1)*up), q.X, Math.sign(q.t || 1)*rnd(0, 1.6)); piece('rock', [1,0,0], [0,1,0], [0,0,1], p, [r, r, r], {s:q.s, t:q.t, lock:S+rnd(0, 1.5), F:1, brk:1e9, hov:-99, off:v, ax:nrm([rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)]).map(x => x*rnd(3, 16)), bul:rnd(1.2, 2.6)}) } }
  all.rock ||= []; for (const q of all.block) for (const [n,b] of [[17, 3], [2, 1]]) { const m = all.rock?.length || 0; mk(q, q.lock-.6, n, 1.5, 1.9, b); for (const r of all.rock.slice(m)) r.off = add(r.off, q.off, .85) }
  for (const q of all.slab) { if (q.drop || q.C || q.F === .02) continue; const e = Math.abs(q.t) > 1.4; if (rnd() < (e ? .25 : .10) && !(q.s > LA && q.s < LB)) mk(q, q.lock, 2, 2.2, 1.0); if (e && !q.rib && q.brk < SB && q.brk < q.s+6) { mk(q, q.brk-.8, 2, .9, .8); mk(q, q.brk+.4, q.t < 0 ? 1 : 2, .8, .7, 1)
      if (q.t < 0) for (const w of [rnd(4, 9)]) { const S = q.brk+w, a = flyJS(q, S, [0,0,0]), b = flyJS(q, S+.5, [0,0,0]), v = [(b[0]-a[0])*V*2, (b[1]-a[1])*V*2, (b[2]-a[2])*V*2], p = q.p, n = all.rock.length; q.p = add(p, a); mk(q, S, 2, .7, 1.1, 1); if (rnd() < .4) mk(q, S-1, 1, .9, 1.3, 2); q.p = p; for (const r of all.rock.slice(n)) { r.off = add(r.off, v, .8); r.h = r.h.map(x => x*.8) } } } }
}
// where a chunk tears off and where a piece comes loose from it: grit, a few lumps, splinters of the beams. They fly on with the speed of the piece they come from
function grit() {
  const bit = (p,v,S,wood) => { const r = wood ? rnd(.06, .20)+.28*rnd()**4 : rnd()**3.2*.16+.014; piece(wood ? 'splin' : 'rock', [1,0,0], [0,1,0], [0,0,1], p, [r, r, r], {s:0, t:0, lock:S, F:1, brk:1e9, hov:-99, off:v, ax:nrm([rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)]).map(x => x*rnd(3, 15)), bul:rnd(1.6, 3.2)}) }
  const at = q => add(add(add(q.p, q.X, q.h[0]*rnd(-1, 1)), q.Z, q.h[2]*rnd(-1, 1)), q.Y, q.h[1]*rnd(-1, 1)), j = a => rnd(-a, a)
  for (const C of chunks) { if (C.S > 1e8) continue; const M = C.q.filter(q => !q.split), sd = C.g === 'R' ? 1 : -1, E = C.g === 'C' ? M : M.slice().sort((a,b) => sd*(a.t-b.t)).slice(0, Math.ceil(M.length*.4))
    for (let i = 0;i < (C.g === 'C' ? 20 : 36);i++) { const q = pick(E); bit(at(q), [LAT[0]*C.v*rnd(0, 1.5)+j(1.3), rnd(-.5, 2.2), LAT[2]*C.v*rnd(0, 1.5)+j(1.3)], C.S+rnd(-1.5, 5), (q.type === 'stump' || q.type === 'beam') && rnd() < .6) }
    for (let i = 0;i < (C.g === 'C' ? 5 : 11);i++) { const q = pick(E); puffs.push({p:at(q), S:C.S+rnd(-1, 4), r:rnd(.7, 2.3), v:[LAT[0]*C.v+j(1.2), rnd(-3.2, .4), LAT[2]*C.v+j(1.2)], id:rnd(), a:rnd(.5, .95), own:1}) }
    for (const q of M) { if (q.dl > 5 || rnd() < .25) continue; const S = q.brk+q.dl*V, a = flyJS(q, S, [0,0,0]), b = flyJS(q, S+.5, [0,0,0]), v = [0,1,2].map(i => (b[i]-a[i])*V*2), wood = q.type === 'stump' || q.type === 'beam', p = q.p; if (p[1]+a[1] < K.CLOUD_Y+6) continue
      for (let i = 0, n = wood ? q.type === 'stump' ? 4 : 1 : q.torn ? 4 : 2;i < n;i++) bit(add(wood && q.type === 'stump' ? add(q.p, q.X, q.h[0]*rnd(.6, 1)) : at(q), a), [v[0]+j(1.2), v[1]+j(1.2), v[2]+j(1.2)], S+rnd(-.6, 1.2), wood && rnd() < .85)
      if (!wood && rnd() < .32) puffs.push({p:add(p, a), S, r:rnd(.35, .95), v:scl(v, .8), id:rnd(), a:rnd(.30, .55), own:1}) } }
  // nothing small flies close past the lens or between lens and rider
  const {L,B,S0} = clearWay, ok = q => { for (let S = Math.ceil(q.lock);S < q.lock+q.bul*V;S += .5) { const i = Math.floor(S)-S0, l = L[i], h = B[i]; if (!l) break; const o = flyJS(q, S), d = sub(h, l), x = sub(add(q.p, o), l), k = clamp(dot(x, d)/dot(d, d), 0, 1), r = q.h[0]; if (len(x) < (q.type === 'splin' ? 7+r*14 : 2.6+r*9) || len(sub(x, scl(d, k))) < .7+r*2) return false } return !clearWay.loud(q, q.lock) }
  // no small bit draws a bright line across the picture: what moves more than 3 % of its width while the shutter is open, and four times its own size, is left out
  const {W} = clearWay, see = (q,S) => { const i = Math.round(S)-S0, w = W[i], l = L[i]; if (!w) return null; const o = flyJS(q, Math.round(S)); if (!o.on) return null; const v = [q.p[0]+o[0]-l[0], q.p[1]+o[1]-l[1], q.p[2]+o[2]-l[2]], z = dot(v, w.F); return z > .3 ? [dot(v, w.X)/z/w.h, dot(v, w.Y)/z/w.h, q.h[0]*2/z/w.h] : null }
  const line = q => { let a = null; for (let S = Math.ceil(q.lock);S < q.lock+q.bul*V;S++) { const b = see(q, S); if (a && b && Math.min(Math.abs(a[0]), Math.abs(b[0])) < 1.1 && Math.min(Math.abs(a[1]), Math.abs(b[1])) < .65) { const d = Math.hypot(b[0]-a[0], b[1]-a[1])*.067; if (d > .06 && d > 4*Math.min(a[2], b[2])) return true } a = b } return false }
  for (const q of all.splin || []) { let m = 0; for (let S = Math.ceil(q.lock);S < q.lock+q.bul*V;S++) { const b = see(q, S); if (b && Math.abs(b[0]) < 1.1 && Math.abs(b[1]) < .65) m = Math.max(m, b[2]) } if (m > .06) q.h = q.h.map(x => x*.06/m) }        // a splinter close to the lens looked like a bright streak (22.9 s): never longer than 3 % of the picture
  { const n0 = all.rock.length+(all.splin?.length || 0); for (const k of ['rock', 'splin']) if (all[k]) { const n = all[k].filter(q => !line(q)); if (n.length) all[k] = n } console.log('skyroad bright lines left out:', n0-all.rock.length-(all.splin?.length || 0), 'of', n0) }
  for (const k of ['rock', 'splin']) if (all[k]) { const n = all[k].filter(ok); if (n.length) all[k] = n }
}
// ---- where every piece comes from. Order, not chaos: neighbours fly the same way one after the other, so every group is a readable ribbon, and a piece keeps the direction of the road while it flies
// start turn: the piece begins with its axes along f0 (forwards) and up, tilted a little, and turns into its place on the way
function aim(q,f0,tilt) {
  const u0 = nrm(add([0,1,0], f0, -f0[1])), r0 = cross(f0, u0), along = q.type === 'beam' || q.type === 'stump' ? [f0, u0, r0] : q.type === 'roof' || q.type === 'crest' || q.type === 'gable' ? [r0, u0, f0.map(v => -v)] : [r0, u0, f0.map(v => -v)]
  const w = nrm([rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)]), a = rnd(.3, 1)*tilt, rot = v => { const c = Math.cos(a), s = Math.sin(a), x = cross(w, v), d = dot(w, v)*(1-c); return [v[0]*c+x[0]*s+w[0]*d, v[1]*c+x[1]*s+w[1]*d, v[2]*c+x[2]*s+w[2]*d] }, B = along.map(rot), F = [q.X, q.Y, q.Z]
  let best = null; for (const g of q.type === 'slab' || q.type === 'beam' ? [[1,1,1], [1,-1,-1], [-1,1,-1], [-1,-1,1]] : [[1,1,1]]) { const m = (i,j) => g[0]*B[0][i]*F[0][j]+g[1]*B[1][i]*F[1][j]+g[2]*B[2][i]*F[2][j], tr = m(0,0)+m(1,1)+m(2,2); if (!best || tr > best.tr) best = {tr, ax:[m(2,1)-m(1,2), m(0,2)-m(2,0), m(1,0)-m(0,1)]} }
  const A = Math.acos(clamp((best.tr-1)/2, -1, 1)), x = nrm(best.ax); q.ax = x.map(v => v*A)
}
const BEAT = (LB-LA)/24
// one piece of the growing ring: cells across (left, middle, right) in every blow. Its own numbers come from h3, so the order of rnd() stays as it was
const cell = (q,bt) => () => {
  const c = q.t < -1.25 ? -1 : q.t > 1.25 ? 1 : 0, F = frame(bt), up = bt < (LA+LB)/2 ? 1 : -1, h = k => h3(Math.round(bt*7)*.13, c+2, k), m = on(F, c*2.5, 0), h_ = 1-Math.abs(2*clamp((bt-LA)/(LB-LA), 0, 1)-1)
  const ax = nrm([h(1)-.5, h(2)-.5, h(3)-.5]), A = .14+.20*h(4), lev = sub(q.p, m), D = sub(rotV(ax, A, lev), lev), side = [F.r[0]*c, 0, F.r[2]*c]
  q.lock = lockAt(bt)+(c ? .9+.9*h(5) : 0); q.F = 6.5; q.off = [0,1,2].map(i => F.f[i]*up*(2.6+h(6))-F.n[i]*(1.6+1.2*h(7))+side[i]*(1.8+h(8))-(i === 1 ? 2+1.5*h_ : 0)+D[i]); q.bul = 0; q.str = true; q.hov = .35; q.ax = scl(ax, A); q.dir = (l => [q.off[0]/l, 0, q.off[2]/l])(Math.hypot(q.off[0], q.off[2]) || 1)
  q.ctl = [q.off[0]*.5, Math.max(q.off[1], 0)*.4+.6, q.off[2]*.5]; q.brk = Math.max(q.brk, q.lock+5)
}
const HR = (() => { const f = frame(LA).f; return nrm([f[0], 0, f[2]]) })()
function fate(q) {
  const F = frame(q.s), sd = Math.sign(q.t) || (q.id < .5 ? -1 : 1), ring = q.s > LA-3 && q.s < LB+2, side = nrm([F.r[0]*sd, 0, F.r[2]*sd]), j = a => rnd(-a, a), clouds = K.CLOUD_Y-rnd(5, 9)-q.p[1]
  const bt = ring ? LA+(Math.floor((q.s-LA)/BEAT)+.5)*BEAT : q.s                                           // in the ring a length of 3.9 m comes home in one blow, one beat after the other
  q.lock = lockAt(bt)+(ring ? q.type === 'slab' && !q.big ? 2.4 : (q.w || 0)*.34 : (q.w || 0)*(q.s < LA ? .5 : .8))+j(ring ? .16 : .7); q.str = false; let f0 = nrm([F.f[0], 0, F.f[2]]), tilt = .5
  if (ring && f0.some(Number.isNaN)) f0 = [side[2], 0, -side[0]]
  // stones that break away beside the rear wheel: thrown outwards, tumbling slowly. drop 1 = plates, gone before he comes, 2 = the big ones
  if (q.drop) { const b = q.drop > 1, o = b ? rnd(2.6, 4.6) : rnd(1.5, 3), fw = b ? rnd(2, 5) : 0; q.lock = q.s-(b ? rnd(3.5, 8) : rnd(12, 17)); q.F = b ? 27 : 20; q.brk = 1e9; q.hov = -60; q.bul = 2.4; q.off = [side[0]*o+F.f[0]*fw, b ? rnd(-1.8, .4) : rnd(-8, -5), side[2]*o+F.f[2]*fw]; const w = nrm(add(add([0, 0, 0], F.f, rnd(-1.2, -.4)), F.r, rnd(-1, 1))); const wa = rnd(1.5, 3.6); q.ax = w.map(v => v*wa); q.dir = [1, 0, 0]; q.ctl = [0, 0, 0]; return }
  // stones and kerbs beside the road: every third one comes home only just before him, out of the clouds along the edge
  if (q.side && !ring && q.s > LB && rnd() < .42) { q.lock = Math.max(q.lock, q.s-rnd(7, 10)); q.F = Math.min(30, q.lock-LAUNCH); q.off = [side[0]*(9+j(1))-F.f[0]*6, clouds*.8, side[2]*(9+j(1))-F.f[2]*6]; q.bul = 0; tilt = .35 }
  // the paving where he lands closes towards him like a zip while he is in the air: rows slide in from both sides, far ones first
  else if (q.type === 'slab' && !q.big && !q.side && q.s < SA+13) { q.lock = J4.a+9+15.5*(1-clamp((q.s-SA)/13, 0, 1))+Math.abs(q.t)*.55+j(.35); q.F = 15; q.off = [side[0]*(11+j(.6))-f0[0]*7, -4+j(.7), side[2]*(11+j(.6))-f0[2]*7]; q.bul = .1*sd; tilt = .5 }
  // gaps in the paving close right before him, on both ways: the right edge slides in stone by stone, single stones in the middle drop into their holes
  else if (q.type === 'slab' && !q.big && !q.side && !ring && q.s < SB-14 && (q.t > 1.6 ? rnd() < .5 : q.t > -1.3 && rnd() < .15)) { const e = q.t > 1.6, sk = e ? sd : F.s < LA && q.t < 1 ? -1 : 1; q.lock = Math.max(q.lock+2, q.s-(e ? rnd(26, 31) : rnd(28, 34))); q.F = e ? 17 : 19; const m = e ? 1 : sk*sd; q.off = [side[0]*m*(e ? 8 : 6.5)-f0[0]*5, e ? -1.2+j(.8) : 2.6+j(.6), side[2]*m*(e ? 8 : 6.5)-f0[2]*5]; q.bul = 0; q.str = e; q.hov = e ? .12 : .8; tilt = .45 }
  // the ring: two streams climb out of the clouds along its outside to the two growing ends
  else if (ring) { const u = clamp((q.s-LA)/(LB-LA), 0, 1), h = 1-Math.abs(2*u-1), e = (u < .5 ? 1 : -1)*(6+7*h); q.F = 13+rnd(0, 1.5); q.off = [HR[0]*e+side[0]*(5+j(.8)), -9-7*h+j(1), HR[2]*e+side[2]*(5+j(.8))]; q.bul = 0; q.hov = q.hov < 0 ? -.9 : .9; tilt = .5 }
  else { const A = 24+7*Math.sin(q.s*.09), B = -16; q.F = Math.max(14, Math.min(ring ? 32 : 27, q.lock-LAUNCH-rnd(0, 1))); q.off = [side[0]*A+F.r[0]*q.t*.8-f0[0]*16+j(1.1), clouds+j(1), side[2]*A+F.r[2]*q.t*.8-f0[2]*16+j(1.1)]; q.bul = .16*sd; tilt = .7 }
  if (ring && (q.type === 'slab' || q.type === 'under')) q.age = 2.5                                                                                                                             // the ring is built of lighter stone
  const T = q.F; q.F = Math.max(12, T)
  // how it goes: roofs, beams and pillars open like a flower before him and swing out of the way in ribbons, the paving holds until he is over it
  q.brk = q.s+(q.edge ? rnd(-.5, 5) : rnd(5, 11)+(3-Math.min(3, Math.abs(q.t)))*1.5)+(q.w > 4 ? 4 : 0)
  if (!ring && q.low && q.s > LB && q.s < SB-22) { q.rib = 3; q.brk = q.s-10+j(1) }
  if (!ring && q.rb && q.s > LB && q.s < SB-22 && inRing(q.s) < .3) { q.rib = q.rb; q.brk = q.s-[15, 13, 9, 9][q.rb-1]+(q.rb === 4 ? 0 : j(.7)) }
  if (ring && q.s > LA+34 && rnd() < sm(LA+34, LA+52, q.s)*.93) q.brk += 400                       // only the first half of the ring comes down, the rest would rain on his way out
  if (q.s > SB-22) q.brk += 200                                                                                                                                        // the end of the road at the tree stays
  if (!ring && !q.rib && (q.edge || q.type === 'slab' && q.t < -1.15) && q.s > LB && q.s < SB-24) { if (q.side) { q.rib = 3; q.brk = q.s-(q.type === 'beam' ? 11.5 : 13.5)+j(.8) } }
  // the road to the ring: pillars and beams stand when he lands, then the roof comes down on them in pieces of four metres, from both sides, always 15 to 30 m ahead of him. What he has reached is finished and holds until the lens is past
  if (q.s < LA && !ring) { q.rib = 0; q.brk = q.s+(q.type === 'slab' || q.type === 'under' ? 13 : 7)+rnd(0, 7)+(q.rb ? 2 : 0)
    if (q.gs) { q.lock = q.gs-5; q.F = 17; q.off = [side[0]*13+F.f[0]*7, 9, side[2]*13+F.f[2]*7]; q.bul = 0; q.hov = 2.2; q.hit = 1 }
    else if (q.rb === 2 || q.side && q.type === 'beam' && q.t > 0) { const kb = q.side; q.lock = q.s-(kb ? 6 : 8)+j(.8); q.F = 17; q.off = [side[0]*(kb ? 15 : 17)+F.f[0]*7+j(1), kb ? -1.5+j(1.2) : 3+j(1.5), side[2]*(kb ? 15 : 17)+F.f[2]*7+j(1)]; q.bul = 0; q.hov = kb ? .5 : .8; tilt = .45 }     // beams and kerbs shoot in level from both sides
    // the left edge breaks off beside his rear wheel, stone by stone
    if (q.s > SA+4 && q.s < LA-6 && q.side && q.t < 0) q.brk = q.s-rnd(3, 9.5)*clamp((-q.t-1.5)/1.3, 0, 1)+.5 }
  if (OPEN(q.s) && !q.core) {
    const u = (q.s-LA)/(LB-LA), slab = (q.type === 'slab' || q.type === 'under') && !q.big, lim = q.type === 'under' ? -9 : cutL(q.s), right = q.out > 0 || q.t > CUT-.1 || q.type === 'slab' && q.t > CUT-.6 && slab && rnd() < .4, left = q.out < 0 || u < .56 && q.t < (slab ? lim : -2.6), hole = slab && u > .5 && q.t < -1.3 && rnd() < .16
    if (right || left || hole) { q.go = 1; q.rib = right ? q.type === 'roof' || q.type === 'crest' || q.id < .5 ? 2 : 3 : 0; q.brk = q.s-(right ? 27 : 30)+j(right ? 1.6 : 5); const e = sd*(8+j(1)); q.off = [F.r[0]*e+q.off[0]*.25, q.off[1], F.r[2]*e+q.off[2]*.25] } }
  // the ring grows in large clean pieces: a third of the width, a blow long (3.9 m), everything in it flies as one body, turned at most 20 degrees. Only the last 6 m at its two ends are loose
  const body = ring && q.type !== 'block' ? cell(q, bt, j) : null
  if (ring && q.s > LA+6 && q.s < LB-8 && !q.go) q.brk = q.s+2.4+rnd(0, 3.2)                    // behind his rear wheel the ring falls at once
  q.brk = Math.max(q.brk, q.lock+(q.rib ? 2 : 5)); if (q.type === 'slab' && Math.abs(q.t-way(q.s)) < q.h[0]+.5) q.brk = Math.max(q.brk, q.s+2.2)
  q.ctl = [q.off[0]*.5-q.off[2]*q.bul, Math.max(q.off[1], 0)*.4+(q.str ? .6 : 5), q.off[2]*.5+q.off[0]*q.bul]
  const l = Math.hypot(q.off[0], q.off[2]) || 1; q.dir = [q.off[0]/l, 0, q.off[2]/l]; aim(q, f0, tilt); if (body) { body() } if (q.hit) { q.ax = [0, 0, 0]; q.id *= .3 }
}
// The road from the ring to the tree is finished when he comes out, nothing loose lies about. Four equal gates drop out of the sky onto it, one beat after the other, the last one stands 27 m ahead of him
export const GATES = [[712, 604]]                                 // place on the road, place of the bike from which it stands. It is not seen before the road comes out of the clouds (S 638), rises with it and never moves against it: no slam, no sound
const railU = s => .96-.80*sm(SB-4.6, SB+1.2, s)
function gates() {
  const A0 = LB-5; for (const k in all) all[k] = all[k].filter(q => !(q.rb && q.s > A0))
  for (const k in all) for (const q of all[k]) if (q.s > LB+2 && !q.drop) { q.rib = 0; q.brk = 1e9; if (q.lock > 594) { q.lock = 604-9*q.id; q.F = 14; const F = frame(q.s), d = Math.sign(q.t) || 1, y = Math.min(-14, K.CLOUD_Y-6-q.p[1]); q.off = [F.r[0]*d*7-F.f[0]*5, y, F.r[2]*d*7-F.f[2]*5]; q.ctl = [q.off[0]*.6, y*.25, q.off[2]*.6]; q.str = false; q.hov = q.hov < 0 ? -.5 : .5 } q.F = Math.max(12, Math.min(q.F, q.lock-LAUNCH)); if (q.type === 'slab' && !q.side) q.age = -sm(2.4, .4, Math.abs(q.t-way(q.s)))*(1-.5*sm(LB+20, LB+40, q.s))-(rnd() < sm(LB+4, LB+26, q.s) ? 2 : 0) }
  const put = (type,X,Y,Z,p,h,q) => { piece(type, X, Y, Z, p, h, q); const o = all[type].at(-1); fate(o); return o }
  for (const [s,S] of GATES) { const F0 = frame(s), N = [0,1,0], R = nrm([F0.r[0], 0, F0.r[2]]), F = {...F0, p:add(F0.p, N, .02), r:R, n:N, f:nrm([F0.f[0], 0, F0.f[2]])}, Z = nrm(cross(R, N)), H = 5.3, own = [], g = (type,X,Y,Z,p,h,q={}) => own.push(put(type, X, Y, Z, p, h, {s, t:0, w:0, ...q}))
    const bar = (a,b,u,v,th,tw) => { const P = on(F, a, u), Q = on(F, b, v), X = nrm(sub(Q, P)), Zb = nrm(cross(X, N)); g('beam', X, cross(Zb, X), Zb, add(P, sub(Q, P), .5), [len(sub(Q, P))/2, th, tw]) }
    for (const d of [-1, 1]) { const t = d*RT
      g('slab', R, N, Z, on(F, t, -.16), [.62, .26, .62], {t, big:true}); g('collar', R, N, Z, on(F, t, .44), [PR, .36, PR], {t}); g('pillar', R, N, Z, on(F, t, .78+(H-.78)/2), [PR, (H-.78)/2+.02, PR], {t, big:true}); bar(d*3.5, d*(RT+.8), -.50, -.50, .17, .22)
      for (const [u,h] of [[H-1.02, .17], [H+.10, .2]]) g('band', R, N, Z, on(F, t, u), [.33, h, .30], {t}) }
    bar(-RT-.75, RT+.75, H-1.02, H-1.02, .145, .12); bar(-RT-.02, RT+.02, H+.10, H+.10, .17, .17); for (const d of [-1, 1]) bar(d*RT, d*(RT+1.45), H+.10, H+.27, .17, .168); bar(-.16, .16, H-.46, H-.46, .44, .07)
    const n = 13, W = 6.1, up = x => .62*Math.abs(x/W)**2.5; for (let i = 0;i < n;i++) { const a = -W+2*W*i/n, b = a+2*W/n, P = on(F, a, H+.20+up(a)), Q = on(F, b, H+.20+up(b)), Zr = nrm(sub(Q, P)), Y = nrm(add(N, Zr, -dot(N, Zr))); g('roof', cross(Y, Zr), Y, Zr, add(P, sub(Q, P), .5), [MW, .3, ML/2], {t:a, sx:1.45, sy:1.35}); if (i === 3 || i === 9) g('crest', cross(Y, Zr), Y, Zr, add(P, sub(Q, P), .5), [.2, .3, .3], {t:a, sx:1.3, sy:1.25}) }
    for (const d of [-1, 1]) { const P = on(F, d*W, H+.20+up(W)), Zr = nrm(sub(P, on(F, d*(W-.5), H+.20+up(W-.5)))), Y = nrm(add(N, Zr, -dot(N, Zr))); g('gable', cross(Y, Zr), Y, Zr, P, [MW, .3, .1], {t:d*W, sx:1.45, sy:1.35, big:true}) }
    for (const q of own) { q.still = 1; q.lock = S; q.F = 15; q.brk = 1e9; q.rib = 0; q.go = 1; q.str = false; q.hov = 2.6; q.ax = [0, 0, 0]; q.bul = 0; q.off = [-F.f[0]*3, 17, -F.f[2]*3]; q.ctl = [q.off[0]*.5, q.off[1]*.4+5, q.off[2]*.5]; q.id *= .3 } }
  // a low red rail on both edges, at the tree it goes down into the roots
  for (const d of [-1, 1]) for (let s = d < 0 ? LB-2.6 : LB+13;s < SB-.6;s += 2.2) { const a = frame(s), b = frame(s+2.2), l = {t:d*KB, w:0}; for (const o of [put('beam', a.n, nrm(cross(a.f, a.n)), a.f, on(a, d*KB, railU(s)-.46), [.42, .085, .085], {...l, s}), put('beam', ...(() => { const P = on(a, d*KB, railU(s)), X = nrm(sub(on(b, d*KB, railU(s+2.2)), P)), Zb = nrm(cross(X, a.n)); return [X, cross(Zb, X), Zb, add(P, sub(on(b, d*KB, railU(s+2.2)), P), .5)] })(), [1.10, .085, .10], {...l, s:s+1.1})]) { o.rib = 0; o.brk = 1e9; o.lock = 596+(s-LB)*.14; o.F = 14; o.go = 1 } }
}
// THE RING COMES DOWN IN CHUNKS. What breaks off in the ring is cut into lengths of 2.5 to 6 m: the whole length with stones, beams, rail and roof tears off, leans over, falls and turns as one body, and while it falls one piece after the other comes loose from it.
// Every fourth piece stays with its chunk. Long beams splinter, large stones crack in two.
const chunks = [], HOLD = 612.2                          // he climbs on a whole wall: nothing breaks beside or before him until the bike is here, and nothing less than 10 m behind him
// round its top the ring has no rail and no crown on the side of the sun: there he hangs upside down before the free golden sky, nothing has to break away for it
const FREE = [613.5, 641.5], open_ = q => q.s > FREE[0] && q.s < FREE[1] && q.t < -3.45 && q.type !== 'slab' && q.type !== 'under' && !q.cover
function collapse() {
  for (const k in all) if (all[k].some(open_)) all[k] = all[k].filter(q => !open_(q))
  const cells = {}; for (const [k,lo,hi] of [['R', 3.2, 6.2], ['L', 2.4, 5], ['C', 2.6, 4.6]]) { const c = []; for (let s = LA-2;s < LB+8;) { c.push(s); s += rnd(lo, hi) } cells[k] = c }
  const by = new Map; for (const k in all) for (const q of all[k]) { if (q.drop || q.hov < -50 || q.brk > SB || q.s < LA-2 || q.s > LB+2) continue; const g = q.go ? q.t > 0 ? 'R' : 'L' : 'C', i = cells[g].findLastIndex(x => x <= q.s), id = g+i; if (!by.has(id)) by.set(id, {g, q:[]}); by.get(id).q.push(q) }
  for (const {g,q:Q} of by.values()) { const n = Q.length, c = [0,0,0]; let m = 0, s0 = 1e9, s1 = 0, lk = 0; for (const q of Q) { const w = q.h[0]*q.h[1]*q.h[2]+.01; m += w; for (let i = 0;i < 3;i++) c[i] += q.p[i]*w; s0 = Math.min(s0, q.s); s1 = Math.max(s1, q.s); lk = Math.max(lk, q.lock) } for (let i = 0;i < 3;i++) c[i] /= m
    const sd = g === 'R' ? 1 : g === 'L' ? -1 : rnd() < .5 ? -1 : 1, mid = (s0+s1)/2, F = frame(mid), j_ = g === 'R' ? rnd(0, 1.5) : g === 'L' ? rnd(0, 3) : rnd(0, 1.2), e_ = g === 'L' ? rnd(0, 1.5) : 0, a_ = g === 'C' ? 0 : HOLD+Math.max(0, mid-HOLD-6)*.26+j_*.4+e_*.4,
      tb = Math.max(lk+4, g !== 'C' && s0 > a_+14 ? a_ : s1+10+j_)      // the ring stays whole until the wall stands before him
    // it leans away from the side where it still held
    const hinge = add(c, LAT, -sd*(g === 'C' ? .4 : 1.3)), ax = nrm(add(add(scl(cross([0,1,0], LAT), sd*(g === 'C' ? rnd(-1, 1) : 1)), LAT, rnd(-.7, .7)), [0,1,0], rnd(-.5, .5))), C = {g, c:hinge, ax, w:rnd(.5, 1.25)*(n > 24 ? .8 : 1.1), v:g === 'C' ? sd*rnd(.1, .8) : sd*rnd(1.0, 2.4), S:tb, q:Q, mid}
    chunks.push(C)
    for (const q of [...Q]) { const light = q.type === 'roof' || q.type === 'crest' || q.type === 'band'; q.C = C; q.rib = 0; q.brk = tb; if (g !== 'C' && q.type === 'slab') q.age = 1.5; q.dl = rnd() < .27 ? 9 : light ? rnd(.25, .9) : q.type === 'beam' ? rnd(.1, 1.0) : rnd(.15, 1.4); q.cp = sub(hinge, q.p)
      const far = g !== 'C', hx = q.h[0], half = (type,dx,h,fl,o) => { const X = fl ? q.X.map(v => -v) : q.X, Z = fl ? q.Z.map(v => -v) : q.Z, p = add(q.p, q.X, dx); piece(type, X, q.Y, Z, p, h, {...q, type, h, id:q.id, age:q.age, lock:tb, F:.02, hov:0, off:[0,0,0], ax:[0,0,0], ctl:[0,0,0], bul:0, str:false, C, p, h, X, Z, cp:sub(hinge, p), dl:q.dl === 9 ? rnd(.3, .8) : Math.max(.05, q.dl+rnd(-.1, .15)), split:0, big:false, ...o}); C.q.push(all[type].at(-1)) }
      if (!far) continue
      if (q.type === 'beam' && hx > 1.0 && rnd() < .62) { const f = rnd(-.25, .25)*hx, a = (hx+f)/2, b = (hx-f)/2; half('stump', -hx+a, [a, q.h[1], q.h[2]], 0, {tn:1}); half('stump', hx-b, [b, q.h[1], q.h[2]], 1, {tn:1}); q.split = 1 }
      else if (q.type === 'slab' && !q.torn && hx > .54 && rnd() < .5) { const f = rnd(-.25, .25)*hx, a = (hx+f)/2, b = (hx-f)/2; half('slab', -hx+a, [a+.03, q.h[1], q.h[2]], 0, {torn:1, cl:a < .33 ? 0 : 1}); half('slab', hx-b, [b+.03, q.h[1], q.h[2]], 1, {torn:1, cl:b < .33 ? 0 : 1}); q.split = 1 } } }
}
// where the lens and he are at every metre of the way: the film is played once without pictures (ride.js and camera.js, so it follows every change there)
function sight(S0,n) {
  const R = new Ride({plain:true}), C = new Cam(null), L = [], B = [], W = []; let S1 = S0
  for (let i = 0;i < 60*60 && L.length < n;i++) { const d = R.warp(1/60); R.step(d); C.update(d, R.r); const r = R.r; if (r.s >= S1-1 && C.v) { const [x,y,z,w] = r.q, b = [r.x+2*(x*y-w*z)*.95, r.y+(1-2*(x*x+z*z))*.95, r.z+2*(y*z+w*x)*.95]; while (S1 <= r.s && L.length < n) { L.push([...C.v.P]); W.push({F:C.v.F, X:C.v.X, Y:C.v.Y, h:C.v.tH, v:C.v.tV}); B.push(b); S1++ } } if (r.mode === 'end' || r.s > S0+n+3) break }
  while (L.length < n) { const k = K.at(Math.min(K.LEN-1, S0+L.length), 0, 1); L.push([k.x, k.y, k.z]); B.push([k.x, k.y, k.z]) } return {L, B, W}
}
// nothing flies, falls or hangs between him and the lens (the ring crosses above its own way in and out): other direction, else it stays where it is
function clearWay() {
  const S0 = Math.floor(LAUNCH-4), n = Math.ceil(SB+70-S0), {L,B,W} = sight(S0, n); let turned = 0, kept = 0, gone = 0, whole = 0; Object.assign(clearWay, {L, B, W, S0})
  const free = (q,a,b,m,lens=.9) => { const r = Math.min(1.5, Math.max(...q.h))*.9+m; for (let S = Math.max(S0, Math.ceil(a));S < b && S-S0 < n;S++) { const o = flyJS(q, S); if (!o.on) continue; const x = q.p[0]+o[0], y = q.p[1]+o[1], z = q.p[2]+o[2], l = L[S-S0], h = B[S-S0], dx = h[0]-l[0], dy = h[1]-l[1], dz = h[2]-l[2], dd = dx*dx+dy*dy+dz*dz, k = clamp(((x-l[0])*dx+(y-l[1])*dy+(z-l[2])*dz)/dd, 0, 1), e = Math.hypot(x-l[0]-dx*k, y-l[1]-dy*k, z-l[2]-dz*k); if (e < r+lens*(1-k)**2) return false } return true }
  const shown = (q,a,b) => { for (let S = Math.ceil(Math.max(a, q.brk+1));S < b && S-S0 < n;S++) { const w = W[S-S0]; if (!w) continue; const o = flyJS(q, S), l = L[S-S0]; if (!o.on || q.p[1]+o[1] < K.CLOUD_Y-2) return false; const v = [q.p[0]+o[0]-l[0], q.p[1]+o[1]-l[1], q.p[2]+o[2]-l[2]], z = dot(v, w.F); if (z > .5 && z < 60 && Math.abs(dot(v, w.X)) < z*w.h*1.1+1 && Math.abs(dot(v, w.Y)) < z*w.v*1.1+1) return true } return false }
  // one event at a time: while the giant tree grows (bike from s 626 to 680) nothing falls through the right two thirds of the picture
  const loud = clearWay.loud = (q,S0_=q.brk) => { for (let S = Math.max(626, Math.ceil(S0_)+1);S < 681;S += 2) { const w = W[S-S0]; if (!w) continue; const o = flyJS(q, S), l = L[S-S0]; if (!o.on) continue; if (q.p[1]+o[1] < K.CLOUD_Y-1) return false; const v = [q.p[0]+o[0]-l[0], q.p[1]+o[1]-l[1], q.p[2]+o[2]-l[2]], z = dot(v, w.F), r = Math.max(...q.h)*.5; if (z > .5 && dot(v, w.X)+r > -.32*z*w.h && dot(v, w.X)-r < z*w.h && Math.abs(dot(v, w.Y))-r < z*w.v) return true } return false }
  const turns = d => [[-d[0], 0, -d[2]], [d[2], 0, -d[0]], [-d[2], 0, d[0]]].entries()
  // a chunk that would pass between lens and rider gets another direction or stays; so does one that would fall through the picture on his way to the tree
  for (const C of chunks) { const T = [[C.v, C.w], [C.v*1.8, C.w*.7], [-C.v, -C.w], [C.v*.2, C.w*.5], [-C.v*1.8, C.w], [C.v*3, C.w], [-C.v*3, C.w], [C.v*5, C.w], [-C.v*5, C.w]], late = C.S+(C.g === 'C' ? 4 : 1), nl = C.g === 'C' ? 2.6 : 2.2, M = C.q.filter(q => !q.split), hid = q => M.some(q => shown(q, LB-4, LB+30)); let ok = false
    for (const [v,w] of T) { C.v = v; C.w = w; if (M.every(q => free(q, late, C.S+96, .3, nl)) && !M.some(q => loud(q))) { ok = true; break } } if (ok && C.g === 'C' && hid()) { ok = false; whole++ } else if (!ok) kept++
    if (!ok) { C.S = 1e9; for (const q of C.q) { if (q.F === .02) { q.lock = 2e9; q.brk = 3e9 } else { q.brk = 1e9; q.split = 0 } } } }
  for (const k in all) for (const q of all[k]) { if (q.drop || q.F === .02) continue
      for (const y of [10, -20, 26]) { if (free(q, q.lock-q.F, q.lock-2, .25)) break; q.off[1] += y; q.ctl[1] = Math.max(q.off[1], 0)*.4+(q.str ? .6 : 5); gone++ }
      if (q.C || q.brk > SB+100) continue
      if (!q.rib && !q.go && q.s < LB+2 && shown(q, LB-10, LB+36)) { q.brk += 400; whole++; continue }          // on the way to the tree nothing from behind falls through the picture
      if (q.go) continue
      if (q.rib) { if (free(q, q.brk+2, q.brk+64, .3)) continue; q.rib = 0; q.brk = Math.max(q.brk, q.s+4) }
      const late = q.brk+2, nl = q.s > LA && q.s < LB ? 6 : .9; if (free(q, late, q.brk+108, .35, nl)) continue; const d = q.dir; let ok = false; for (const [i,e] of turns(d)) { q.dir = e; if (free(q, late, q.brk+108, .35, nl)) { ok = true; q.turn = i+1; turned++; break } } if (!ok) { q.dir = d; kept++; q.brk += 400 } }
  clearWay.out = chunks.map(C => C.g+Math.round(C.mid)+(C.S > 1e8 ? '-' : '')+':'+C.q.length).join(' ')
  console.log('skyroad way clear: turned', turned, 'kept', kept, 'moved', gone, 'whole', whole)
}
// THE PLAYED GAME (never the film): a player rides anywhere on the road, up to 3.25 m beside its middle (ride.js), and his camera hangs 5 m behind him (chase.js). So every stone and beam that carries him holds until he and his lens are past.
// Rail, kerb and roof at the sides still tear off before him as in the film. What would fall through his view stays where it is
function forPlayer() {
  const EDGE = 3.45, n = Math.ceil(SB+60-LAUNCH), L = [], B = []; for (let i = 0;i < n;i++) { const s = LAUNCH+i, a = frame(Math.max(1, s-5.6)), b = frame(Math.min(K.LEN-2, s+7)); L.push(on(a, way(a.s)*.9, 2.15)); B.push(on(b, way(b.s), 1)) }
  const wide = q => { const r = frame(q.s).r; return Math.abs(dot(q.X, r))*q.h[0]+Math.abs(dot(q.Y, r))*q.h[1]+Math.abs(dot(q.Z, r))*q.h[2] }, carries = q => (q.type === 'slab' || q.type === 'under' || q.type === 'beam' || q.type === 'stump') && !q.side && !q.rail && !q.rb && !q.big && Math.abs(q.t)-wide(q) < EDGE
  const free = (q,a) => { const r = Math.min(1.5, Math.max(...q.h))*.9+1.5; for (let i = Math.max(0, Math.ceil(a-LAUNCH));i < n && LAUNCH+i < a+112;i++) { const o = flyJS(q, LAUNCH+i); if (!o.on) break; const l = L[i], d = sub(B[i], l), x = sub(add(q.p, o), l), k = clamp(dot(x, d)/dot(d, d), 0, 1); if (len(sub(x, scl(d, k))) < r) return false } return true }
  const stay = C => { C.S = 1e9; for (const q of C.q) { if (q.F === .02) { q.lock = 2e9; q.brk = 3e9 } else { q.brk = 1e9; q.split = 0 } } }; let held = 0, still = 0
  for (const C of [...chunks]) { if (C.S > 1e8) continue
    if (C.g !== 'C') { const own = new Set; for (const q of C.q) if (q.F !== .02 && carries(q)) own.add(q.id); if (own.size) { const q = C.q.filter(q => own.has(q.id)), D = {...C, q, S:0, v:C.v*.5, mid:C.mid}; C.q = C.q.filter(q => !own.has(q.id)); D.S = Math.max(C.S, Math.max(...q.map(q => q.s))+11); for (const o of q) { o.C = D; if (o.F === .02) o.lock = o.brk = D.S; else o.brk = D.S } chunks.push(D); held += own.size; if (!C.q.some(q => !q.split)) C.S = 1e9 } } }
  for (const C of chunks) if (C.S < 1e8 && C.q.some(q => !q.split && !free(q, C.S+1))) { stay(C); still++ }
  for (const k in all) for (const q of all[k]) if (!q.C && !q.drop && q.hov > -50 && q.brk < SB+60) { if (carries(q)) q.brk = Math.max(q.brk, q.s+11); if (!free(q, q.brk+1)) { q.brk = 1e9; still++ } }
  console.log('skyroad for the player: held', held, 'stay', still)
}
// ---- dust where stones slam in and where they break off: [place, S, size, seed, speed]
const puffs = []
function dustPlan() { for (const q of [...all.slab, ...all.roof, ...(all.pillar || [])]) { if (q.wait || q.drop) continue; const e = Math.abs(q.t) > 1.6
    if (rnd() < (e ? .16 : .08)) puffs.push({p:add(add(q.p, q.X, rnd(-.4, .4)), q.Y, .05), S:q.lock+rnd(0, .4), r:rnd(.35, .95), v:add([q.X[0]*Math.sign(q.t)*rnd(.2, 1.6), 0, q.X[2]*Math.sign(q.t)*rnd(.2, 1.6)], q.Y, rnd(.1, .8)), id:rnd(), a:rnd(.35, .9), up:q.up})
    if (q.type === 'slab' && e && !q.C && !q.rib && q.brk < SB && rnd() < .45) for (let i = q.brk < q.s ? 0 : 1;i < 2;i++) puffs.push({p:add(q.p, q.Y, rnd(-.1, .1)-(1-i)*.5), S:q.brk-1+(1-i)*4, r:rnd(.5, 1.3), v:[q.X[0]*Math.sign(q.t)*rnd(.3, 2), rnd(-.8, .5), q.X[2]*Math.sign(q.t)*rnd(.3, 2)], id:rnd(), a:rnd(.25, .6)}) } 
  // a ring of dust jumps out of the joints with every blow of the ring, the last piece at the top gives the largest; smaller ones under the roofs that come down on the road
  for (let i = 0;i < 24;i++) { const s = LA+(i+.5)*BEAT, S = lockAt(s), top = Math.abs(i-11.5) < 1, n = top ? 12 : 6; for (let k = 0;k < n;k++) { const F = frame(s+rnd(-1.6, 1.6)), t = (k%2 ? 1 : -1)*rnd(2.4, 4.3); puffs.push({p:on(F, t, rnd(-.6, .3)), S:S+rnd(.2, 2.2), r:rnd(1.1, 2.2)*(top ? 1.4 : 1), v:add(add(scl(F.r, Math.sign(t)*rnd(1, 3.6)), F.n, rnd(-1.5, 2.2)), F.f, rnd(-1, 1)), id:rnd(), a:rnd(.55, .95), own:1}) } }
  for (const q of all.roof) if (q.hit && rnd() < .55) puffs.push({p:add(q.p, q.X, rnd(-.7, .7)), S:q.lock+.2, r:rnd(.45, .95), v:add(scl(q.X, rnd(-2, 2)), q.Y, rnd(-.6, .5)), id:rnd(), a:rnd(.22, .42), own:1})
  // no puff close to the lens or between lens and rider
  if (clearWay.L) { const {L,B,S0} = clearWay; for (const u of puffs) if (u.own) for (let S = Math.ceil(u.S);S < u.S+34;S += 2) { const l = L[S-S0], h = B[S-S0]; if (!l) break; const t = (S-u.S)/V, p = add(u.p, u.v, (1-Math.exp(-2*t))*.6), d = sub(h, l), k = clamp(dot(sub(p, l), d)/dot(d, d), 0, 1), e = len(sub(p, add(l, d, k))); if (e < u.r*1.5+1.4) { u.a = 0; break } } }
  for (const u of puffs) if (u.S > J4.a && !u.own) u.a *= u.S < LA ? .16 : .22
  for (const k in all) for (const q of all[k]) { if (q.s > LA && q.s < LB || q.drop) continue; if (q.wait ? rnd() > .5 : rnd() > .16 || q.hov < -50 || !q.off || q.off[1] > -20) continue; const S0 = q.lock-q.F; let S = S0, o; for (;S < q.lock;S += .4) { o = flyJS(q, S, [0,0,0]); if (q.p[1]+o[1] > K.CLOUD_Y-1) break } const o2 = flyJS(q, S+.4, [0,0,0]), vy = Math.min(16, (o2[1]-o[1])/.4*V)
    for (let i = 0;i < 2;i++) puffs.push({p:add(q.p, [o[0]+rnd(-1, 1), o[1]+rnd(-2, 1)+i*2, o[2]+rnd(-1, 1)]), S:S+i*.8, r:rnd(1.6, 3.8), v:[(o2[0]-o[0])*8, vy*rnd(.25, .5), (o2[2]-o[2])*8], id:rnd(), a:rnd(.16, .38), mist:1, up:q.up}) }
  for (let i = puffs.length;i--;) if (!(puffs[i].a > 0) || puffs[i].up) puffs.splice(i, 1)
  cloudsOff()
  puffs.length -= 22                                              // (the clouds round the small island that is gone; counted, so that the order of rnd() stays)
  puffs.sort((a,b) => a.S-b.S) }
// the old road breaks through the clouds: they are lifted on its deck, roll to both sides and fall over the edges, a few hang below it
function cloudsOff() {
  const top = K.CLOUD_Y+9, cross_ = y => RISE0+(RISE1-RISE0)*(1-clamp((y-top)/DEEP, .004, 1)**(1/2.2)), put = (p,dir,r,late) => { const S = cross_(p[1])+late, y = p[1]+RISE(S), h = p[1]-y; puffs.push({p:[p[0], y+rnd(-1.2, .8), p[2]], S, r, v:[dir[0]*rnd(3, 9), h/.6*rnd(.55, 1.05), dir[2]*rnd(3, 9)], id:rnd(), a:rnd(.36, .80), mist:1, long:1}) }
  for (let s = LB+3;s < SB+1;s += 1.1) { const F = frame(s); for (const d of [-1, 1]) { put(on(F, d*rnd(3.0, 4.6), rnd(-1.5, .2)), scl(F.r, d), rnd(1.3, 2.9), rnd(-2, 8)); put(on(F, d*rnd(.3, 3), .5), scl(F.r, d), rnd(1.4, 2.8), rnd(-1, 9)) } }
  for (let i = 0;i < 22;i++) { const a = i*2.4, r = rnd(2, 4.6); put([84.5+Math.sin(a)*r, -49.5-rnd(0, 6), -598+Math.cos(a)*r], [Math.sin(a), 0, Math.cos(a)], rnd(1.4, 2.8), rnd(-1, 6)) }
}
function dustMesh(uS, FILM) {
  const N = 1100, g = new T.InstancedBufferGeometry, pl = new T.PlaneGeometry(2, 2); g.index = pl.index; for (const k of ['position','normal','uv']) g.setAttribute(k, pl.attributes[k]); for (const k of ['aI','aJ','aK']) { const a = new T.InstancedBufferAttribute(new Float32Array(N*4), 4); a.setUsage(T.DynamicDrawUsage); g.setAttribute(k, a) }
  const m = fxmat({uni:{uS}, vdecl:'in vec4 aJ,aK;uniform float uS;out vec4 vD;out float vM;', wvert:`float t=max(0.,uS-aJ.x)/${V}.,L=(1.15+.5*aJ.z)*(1.+aK.w*1.1),f=t/L;float R=aJ.y*(.35+1.5*(1.-exp(-t*3.2)));vec3 c=aI.xyz+aK.xyz*(1.-exp(-t*2.))*.6+uWind.xyw*0.+vec3(uWind.x,.15,uWind.y)*t*.7;float ro_=aJ.z*40.+t*(aJ.z-.5)*1.6,cr=cos(ro_),sr=sin(ro_);vec2 e=mat2(cr,sr,-sr,cr)*position.xy*R;if(f>=1.||uS<aJ.x)e=vec2(0.);
vec3 rx=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),ry=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);w=c+rx*e.x+ry*e.y;wp=w;vN=normalize(uCam-c);vD=vec4(f,aJ.z,aJ.w,R*(1.-aK.w*.6));vM=aK.w+10.*aI.w;vU=position.xy;`,
    decl:'in vec4 vD;in float vM;'+(REAL ? 'vec3 litR(vec3 a,vec3 w,vec3 n,float wrap,float fwd){float s=shad1(w),S=dot(sunAt(w.y),vec3(.32,.58,.1)),I=dot(irr(n),vec3(.3,.6,.1));return a*(S*vec3(1.22,1.,.74)*s*(sat((dot(n,uSun)+wrap)/(1.+wrap))+fwd*hg(dot(normalize(w-uCam),uSun),.7)*4.)+I*vec3(.80,1.,1.32));}' : ''), frag:`float r=length(vU);if(r>=1.)discard;float ow=step(15.,vM),lo=step(5.,vM)*(1.-ow),vm=vM-10.*lo-20.*ow;vec3 q=vec3(vU*(.17+.12*vm)*(.6+vD.w*.5),vD.y*7.+vD.x*.12);float a=textureLod(tN3,q,0.).a,b=textureLod(tN3,q*2.7+.3,0.).g;float d=smoothstep(.12,.75,(1.-r*r)*(.35+.95*a)+(b-.5)*.35-.10-.35*vD.x);d*=pow(1.-vD.x,1.6)*smoothstep(0.,.05,vD.x)*vD.z;d*=sat((zd-distance(vP,uCam)+.02)*2.2)*smoothstep(.4,1.6,distance(vP,uCam));
vec3 n=normalize(vec3(vU.x,.6,0.)+vN*.8);d=mix(d*.8,sat(d*1.1)*.9,lo);// the shadow on a cloud is the mean of eight places inside it, one place was a grain of sand per pixel
vec3 jj=vec3(ign(gl_FragCoord.xy),ign(gl_FragCoord.xy+17.),ign(gl_FragCoord.xy+41.)),al_=mix(vec3(.58,.54,.49),mix(${REAL ? 'vec3(.66,.67,.69),vec3(.98,.97,.95)' : 'vec3(.66,.66,.70),vec3(1.02,.93,.88)'},lo),vm),C_=vec3(0.);float kr=(ow*smoothstep(7.,4.5,distance(vP,uCam))*.8+lo*1.7)*vD.w;int K_=lo>.5?${FILM?8:3}:1;for(int i=0;i<K_;i++)C_+=${REAL ? 'litR' : 'litFx'}(al_,vP+kr*(fract(jj+float(i)*vec3(.7548777,.5698403,.4301597))-.5),n,.8,mix(.9*(1.-.8*vm),.5,lo));d*=1.-lo*.35;col=vec4(C_/float(K_)*d,d);`})
  const M = new T.Mesh(g, m); M.frustumCulled = false; M.userData.noShadow = true
  return {M, fill(S,cam) { let n = 0; const A = g.attributes, L = []; for (const q of puffs) { if (q.S > S+1) break; if (S-q.S > (q.long ? 88 : 46)) continue; L.push(q); q.d = (q.p[0]-cam.x)**2+(q.p[1]-cam.y)**2+(q.p[2]-cam.z)**2 } L.sort((a,b) => b.d-a.d); for (const q of L.slice(-N)) { A.aI.setXYZW(n, ...q.p, q.long ? 1 : q.own ? 2 : 0); A.aJ.setXYZW(n, q.S, q.r, q.id, q.a); A.aK.setXYZW(n, ...q.v, q.mist || 0); n++ } g.instanceCount = n; M.visible = n > 0; for (const k of ['aI','aJ','aK']) A[k].needsUpdate = true }}
}
// ---- instances with level of detail
class Set2 {
  constructor(list,geos,mats,near,{pairs=0,far=420,wide=1e9,tiny=false,lod=null}={}) { this.tiny = tiny; this.lod = lod; this.pairs = pairs; this.far = far; this.wide = wide;       // pairs = shapes per level of detail; levels change at near and wide
    this.list = list.sort((a,b) => (a.lock-a.F)-(b.lock-b.F)); this.near = near; this.end = null; this.M = geos.map((g,i) => { const n = list.length, m = new T.InstancedMesh(g, mats[i] || mats[0], n); m.frustumCulled = false; m.count = 0; m.userData.n = 0
      for (const k of ['aI','aJ','aK','aL','aP','aQ']) { const a = new T.InstancedBufferAttribute(new Float32Array(n*4), 4); a.setUsage(T.DynamicDrawUsage); g.setAttribute(k, a) } m.instanceMatrix.setUsage(T.DynamicDrawUsage); return m }) }
  fill(S,cam,fw) {
    const hi = this.M.length-1, cnt = this.M.map(() => 0)
    const E = this.end ||= this.list.map(q => q.hov < -50 && q.hov > -80 ? 1e9 : q.hov < -50 ? q.lock+q.bul*V+1 : q.brk+4.5*V), N = this.list.length                // place of the bike from which a piece is gone for good
    for (let qi = 0;qi < N;qi++) { const q = this.list[qi]; if (S < q.lock-q.F-1.5) break; if (S > E[qi] || q.up && S < RISE0-1) continue; const o = flyJS(q, S); if (S > q.brk && !o.on) continue; const d = Math.hypot(q.p[0]+o[0]-cam.x, q.p[1]+o[1]-cam.y, q.p[2]+o[2]-cam.z); if (d > this.far || this.tiny && q.h[0] < d*.0014 || fw && d > 18 && (q.p[0]+o[0]-cam.x)*fw.x+(q.p[1]+o[1]-cam.y)*fw.y+(q.p[2]+o[2]-cam.z)*fw.z < -16) continue      // far behind the lens: its shadow falls backwards, away from the picture
     
      const L = this.lod, lv = L ? d > this.wide ? 2 : d > this.near ? 1 : 0 : 0, l = L ? (lv ? L[0]+(lv > 1 ? L[1] : 0) : 0)+Math.floor(q.id*997)%L[lv] : this.pairs ? Math.floor(q.id*997)%this.pairs+(d > this.near ? d > this.wide ? this.pairs*2 : this.pairs : 0) : hi === 0 ? 0 : this.near > 1e8 ? Math.floor(q.id*997)%(hi+1) : d > this.near ? hi : Math.floor(q.id*997)%hi, m = this.M[l], i = cnt[l]++, g = m.geometry.attributes, a = m.instanceMatrix.array, j = i*16, e = i*4, X = q.X, Y = q.Y, Z = q.Z
      const kx = q.sx || 1, ky = q.sy || 1; a[j] = X[0]*kx; a[j+1] = X[1]*kx; a[j+2] = X[2]*kx; a[j+3] = 0; a[j+4] = Y[0]*ky; a[j+5] = Y[1]*ky; a[j+6] = Y[2]*ky; a[j+7] = 0; a[j+8] = Z[0]; a[j+9] = Z[1]; a[j+10] = Z[2]; a[j+11] = 0; a[j+12] = q.p[0]; a[j+13] = q.p[1]; a[j+14] = q.p[2]; a[j+15] = 1
      const s4 = (n,x,y,z,w) => { const b = g[n].array; b[e] = x; b[e+1] = y; b[e+2] = z; b[e+3] = w }; s4('aI', q.lock, q.brk, q.id, q.F+(q.up ? 20 : q.split ? 9 : q.C ? 8 : q.rib ? 3+q.rib : q.turn || 0)*100); if (q.C) { const C = q.C; s4('aP', ...q.cp, q.dl); s4('aQ', C.ax[0]*C.w, C.ax[1]*C.w, C.ax[2]*C.w, C.v) }; s4('aJ', ...q.h, q.age); s4('aK', ...q.off, q.hov); s4('aL', ...q.ax, q.str ? q.bul+10 : q.bul) }
    this.cnt = cnt; this.tris = this.M.reduce((a,m,i) => a+cnt[i]*(m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count)/3, 0); this.M.forEach((m,i) => { m.count = cnt[i]; m.visible = cnt[i] > 0; for (const a of [m.instanceMatrix, ...['aI','aJ','aK','aL','aP','aQ'].map(k => m.geometry.attributes[k])]) { a.clearUpdateRanges(); a.addUpdateRange(0, cnt[i]*a.itemSize); a.needsUpdate = true } })
  }
}
// ================= the end: roots of the giant tree have grown over the road, hold its edges and hang down from them (bark of the bigtree part)
function rootGeo() {
  const P = [], U = [], C = [], I = []; const wayAt = s => way(Math.min(s, SB+3))
  // line(f) gives [s, t, u], f = 0 at the tree; radius r0 -> r1
  const tube = (line,r0,r1,n,id) => { const m = r0 > .15 ? 18 : 9, b0 = P.length/3, ctr = []; for (let i = 0;i <= n;i++) { const [s,t,u] = line(i/n), k = K.at(Math.min(s, K.LEN-2), 0, 0, o1); ctr.push(add(add([k.x, k.y, k.z], k.r, t), k.n, u)) }
    let len_ = 0, X = null; for (let i = 0;i <= n;i++) { const f = i/n, T_ = nrm(sub(ctr[Math.min(n, i+1)], ctr[Math.max(0, i-1)])); if (!X) X = nrm(cross(T_, [0,1,0])); X = nrm(add(X, T_, -dot(X, T_))); const Y = cross(X, T_); if (i) len_ += len(sub(ctr[i], ctr[i-1])); const r = mix(r0, r1, f**.75)*(1+.16*Math.sin(f*17+id*9)+.10*Math.sin(f*41+id*5))
      for (let j = 0;j <= m;j++) { const a = j/m*2*PI, rg = Math.cos(a*3+id*7+len_*.5)*.5+Math.cos(a*5-len_*.8+id*3)*.35+(fbm(Math.cos(a)*1.6+id*9, Math.sin(a)*1.6, len_*.9)-.5)*1.5, q = r*(1+.15*rg), c = Math.cos(a)*q, d = Math.sin(a)*q; P.push(ctr[i][0]+X[0]*c+Y[0]*d, ctr[i][1]+X[1]*c+Y[1]*d, ctr[i][2]+X[2]*c+Y[2]*d); U.push(j/m*Math.max(1, Math.round(6.283*r0/.62))*.62, len_); C.push(clamp(.72+.4*rg, 0, 1), clamp(.85+.3*rg, .4, 1), 0, 0) } }
    for (let i = 0;i < n;i++) for (let j = 0;j < m;j++) { const a = b0+i*(m+1)+j, b = a+m+1; I.push(a, b, a+1, a+1, b, b+1) } }
  const big = (sd,t0,t1,L,r0,lift,id) => tube(f => { const s = SB+3.5-f*L, w = .28*Math.sin(f*9+id*4)+.16*Math.sin(f*23+id*7), r = r0*(1-.8*f); let t = sd*(mix(t0, t1, f**.8)+w); const c = wayAt(s); if (Math.abs(t-c) < 1.15+r) t = c+sd*(1.15+r); return [s, t, lift+r*.25+.10*Math.sin(f*14+id*3)*(1-f)-.35*sm(.10, 0, f)-.10*f] }, r0, .035, Math.round(L*4), id)
  big(-1, 2.6, 3.55, 27, .40, .02, 1); big(-1, 3.9, 4.15, 34, .52, -.30, 2); big(-1, 1.9, 2.7, 15, .26, 0, 3); big(-1, 4.7, 4.5, 22, .42, -.75, 4); big(-1, 1.5, 2.1, 9, .17, 0, 5)
  big(1, 2.9, 3.6, 25, .40, .02, 6); big(1, 3.9, 4.2, 36, .50, -.30, 7); big(1, 2.6, 3.0, 13, .24, 0, 8); big(1, 4.7, 4.45, 20, .44, -.75, 9)
  for (const {P:Q,r0,id,n} of RTS) { const at = f => { const x = clamp(f, 0, 1)*n, i = Math.min(n-1, Math.floor(x)), k = x-i; return Q[i].map((v,j) => mix(v, Q[i+1][j], k)) }; tube(f => at(f).slice(0, 3), r0, .020, n, id) }
  for (const d of [-1, 1]) { const S0 = d < 0 ? LB-2.6 : LB+13, sp = S0+Math.floor((SB-4.4-S0)/2.2)*2.2, r = d < 0 ? .135 : .11, W1 = 8.6*d, W2 = 8*d                                     // place of the post
    tube(f => { const a = clamp(f/.38, 0, 1), b = clamp((f-.38)/.26, 0, 1), c = clamp((f-.64)/.36, 0, 1), q = .085+r*(1-.5*f)*.8; if (a < 1) return [mix(SB+3, sp+q, a), d*(KB-.02+.26*Math.sin(a*5)*(1-a)), mix(.20, .05, a)+.06*Math.sin(a*9)*(1-a)]; if (c <= 0) return [sp+Math.cos(W1*b)*q, d*KB+Math.sin(W1*b)*q, .05+b*(railU(sp)-.10)]; const e = Math.min(1, c*5), w = W1+W2*c, sr = sp-c*3.4; return [mix(sp+Math.cos(W1)*q, sr, e), d*KB+Math.sin(w)*q, railU(sr)+mix(-.05, Math.cos(W2*c)*-q, e)] }, r, .020, 130, 61+d) }
  // thin ones creep over the edge and hang down
  for (let i = 0;i < 26;i++) { const sd = i%2 ? 1 : -1, s0 = SB-1-(i/26)*29-rnd(0, 1.5), L = rnd(1.8, 5.2)*(1-.4*i/26), id = 20+i*1.7, cr = rnd(-1.6, 1.6), r = rnd(.045, .12); tube(f => { const g = f*1.25; return [s0-g*1.2+cr*f*f*.6, sd*(3.5+.55*sm(0, .2, f)-.5*sm(.3, .8, f)+.16*Math.sin(f*13+id)), -.06-f**1.3*L] }, r, .010, 26, id) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('aC', new T.Float32BufferAttribute(C, 4)); g.setIndex(I); return weld(g)
}
// earth and moss under the old road, it fills the joints and holds the roots
function bed() {
  const P = [], I = [], a0 = LB+5, n = Math.round((SB+2.5-a0)/.2), m = 34; for (let i = 0;i <= n;i++) { const s = Math.min(a0+i*.2, K.LEN-2), k = K.at(s, 0, 0, o1), c = [k.x, k.y, k.z], r = [...k.r], u = [...k.n]; for (let j = 0;j <= m;j++) { const t = -3.45+6.9*j/m, ed = sm(3.1, 3.45, Math.abs(t)), h = -.055+(fbm(s*1.3, t*1.3, 3)-.5)*.07+(vn(s*5, t*5, 8)-.5)*.03-.16*ed+.03*sm(LB+20, LB+40, s); P.push(...add(add(c, r, t), u, h)) } }
  for (let i = 0;i < n;i++) for (let j = 0;j < m;j++) { const a = i*(m+1)+j, b = a+m+1; I.push(a, a+1, b, a+1, b+1, b) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(P.length/3*2), 2)); g.setIndex(I); g.computeVertexNormals(); return g
}
const SUNNY = [[681.6, .2, 2.5], [689.6, -.5, 1.6], [696.4, .6, 1.9], [704.2, -.3, 1.5], [711.6, .6, 2.1], [719.6, -.6, 1.6], [727.4, .3, 2.0], [734.6, -.4, 1.3]]                         // patches of sun on the old road: place, metres beside his line, half length. Up to s 701 the light comes through holes of a sheet, behind it the trunk stands in the sun: there the stones draw their patches themselves
// from where the light on things comes when the bike is at s (core.js lifts it above the sun of the picture on the way to the tree)
function sunOf(P,s) { const d = U.uSun.value.clone(), K = P?.K; if (!K?.lift2) return d; const az = Math.atan2(d.x, -d.z)+K.lift2*K.laz2*PI/180, el = Math.asin(d.y)+K.lift2*K.lel2*PI/180; return s > K.la2[1] ? d.set(Math.sin(az)*Math.cos(el), Math.sin(el), -Math.cos(az)*Math.cos(el)) : d }
function crown(uSD,d0) {
  const D = nrm([d0.x, 0, d0.z]), P = [], I = [], a0 = 676, a1 = 706, st = .15, n = Math.round((a1-a0)/st), m = 50, C = SUNNY.map(([s,t,l]) => [on(frame(s), way(s)+t, 0), l]), full = []
  for (let i = 0;i <= n;i++) for (let j = 0;j <= m;j++) { const s = a0+i*st, t = -3.75+7.5*j/m, p = on(frame(s), t, .17); P.push(...p); let v = -1; for (const [c,l] of C) { const x = p[0]-c[0], z = p[2]-c[2], a = (x*D[0]+z*D[2])/l, b = (z*D[0]-x*D[2])/(.55+.30*l); v = Math.max(v, 1-a*a-b*b) }
    const q = v+(vn(p[0]*1.6, 4, p[2]*1.6)-.5)*1.3+(vn(p[0]*4.6, 7, p[2]*4.6)-.5)*.8; full.push(q < .16 && vn(p[0]*3.1, 1, p[2]*3.1) < .80 && s > a0+2.2*vn(t*1.3, 3, 5)) }
  for (let i = 0;i < n;i++) for (let j = 0;j < m;j++) { const a = i*(m+1)+j, b = a+m+1; if (full[a] && full[b]) I.push(a, a+1, b, a+1, b+1, b) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(P.length/3*2), 2)); g.setIndex(I); g.computeVertexNormals()
  const M = new T.Mesh(g, mat({name:'crownshade', uni:{uSD}, vdecl:'uniform vec3 uSD;', wvert:'w+=uSD*9.+vec3(.05*sin(uT*1.1+w.z*.3),0.,.06*sin(uT*.83+w.x*.4));\n#ifndef DEPTH\nw=wp=vec3(0.,-9e3,0.);\n#endif\n', side:T.DoubleSide})); M.frustumCulled = false; M.userData.casc = 3; return M
}
const BED = `float a=n3(vP*2.3),b=n3(vP*9.),c=n3(vP*33.),k=b*.6+c*.4,ms=smoothstep(.44,.60,a*.6+k*.4);alb=mix(mix(vec3(.040,.029,.020),vec3(.135,.100,.068),k),mossC(k,n3(vP*3.7))*1.2,ms);ro=.96;N=normalize(G+.9*(vec3(n3(vP*27.),n3(vP*27.+9.),n3(vP*27.+19.))-.5));ao=.55+.45*k;`
// ================= surfaces
// hewn grey granite. vI.x = own number of the stone; vI.y: above 1 = stone of the ring, below 0 = worn by wheels (-1 = fully), below -1.5 = old road under the tree (worn = -2 - vI.y); vC.x = fresh break
// look b: the stones of the worn road at the start (road_real.js): every slab from another quarry, stains as large as a hand, black crust, thin plates, chips at the edges, earth in the joints. No streaks. Hq = height in metres for the light
const WORN_ = `
float Hq=0.;{float q3=fract(id*4.3+.6),lm_=max(dot(textureLod(tC,vec2(.5),20.).rgb,vec3(.33)),.02),lq=l_/lm_,lr=dot(triT(tC,h*3.1+.4,w).rgb,vec3(.33))/lm_,u0=n3(h*1.9),u1=n3(h*5.1),u2=n3(h*14.),r0=n3(h*2.7),r1=n3(h*6.2),near_=1.-smoothstep(.014,.045,px);
vec3 a=quarry(fract(id*7.31),fract(id*2.17+.3),q3)*mix(.66,1.12,fract(id*5.13+.2));a*=mix(vec3(1.12,1.14,1.08),vec3(1.38,1.31,1.10),max(rg,old));a=mix(a,dot(a,vec3(.33))*vec3(1.05,1.,.92),.70*smoothstep(-.02,.05,a.b-a.r));a*=clamp(mix(1.,lq,.60)*mix(1.,lr,.55),.45,1.7);
a*=mix(.50,1.36,smoothstep(.34,.64,u0*.58+u1*.42))*mix(vec3(1.07,1.,.91),vec3(.93,1.,1.10),smoothstep(.34,.66,n3(h*1.5+11.)));vec2 cl=cleft(h,1.);a*=mix(.80,1.20,h11(floor(cl.x+.002)*1.7+id*37.));
float cru=smoothstep(.50,.64,n3(h*1.35+31.)*.50+u1*.28+k*.22)*(1.-.7*lw*top),hol=sat(1.15*(1.-smoothstep(.24,.56,r0*.40+r1*.50+u2*.10))+.55*cl.y);a=mix(a,a*vec3(.44,.45,.46),cru*.8);a=mix(a,a*vec3(.60,.55,.49),hol*.75);
vec3 li=lichen(fu*1.1,id*37.,k,q3>.5?.36:.05);a=mix(a,mix(vec3(.30,.315,.27),vec3(.41,.405,.35),k),li.x*smoothstep(.42,.60,u0)*mix(.25,.65,k)*near_);
float cw=.075*smoothstep(.50,.72,n3(h*8.5+3.)*.68+u2*.32)+.006,chp=smoothstep(cw,cw*.72,ed)*(1.-br);a=mix(a,a*1.30+.022,chp*.75);
a=mix(a,a*vec3(.46,.43,.40),smoothstep(.120,.015,ed+(u1-.5)*.09)*.62*(1.-.5*chp));a=mix(a,mix(vec3(.040,.034,.028),vec3(.098,.080,.062),k),smoothstep(.030,.008,ed+(k-.5)*.022)*.85);
float cr3=n3(h*46.);a*=1.+(cr3-.5)*.45*near_;alb=mix(a,fr*mix(.80,1.,k1)*.85,br*mix(.85,.34,sh_));
Hq=(cl.x*.0130+(r0-.5)*.085+(r1-.5)*.050+((u2-.5)*.0090+(cr3-.5)*.0030-chp*.0060)*near_)*(1.-smoothstep(.03,.10,px))*(1.-.35*lw*top)*.62;}
`
const STONE = `vec3 no=normalize(oN),vT=vO;float id=vI.x,old=step(vI.y,-1.5),lw=sat(vI.y<-1.5?-vI.y-2.:-vI.y),rg=step(1.,vI.y),sh_=rg*step(.01,uFz),rd=rg*(vI.y>2.?1.:.5)*(1.-.86*sh_),px=length(fwidth(vO))*.7;
// film, ring: the road races past the lens with 7 cm per shutter, that drew its grain out to soft fields. Here every point looks up the pattern where it was seen when the shutter opened (same ray of the lens, same face), so the stone stays sharp and only its outline is soft from the speed
if(sh_>.5){vec3 d0=uRR*(vP-uC1);float e=dot(d0,G);if(abs(e)>1e-3*length(d0)){vec3 D=uC0+d0*(dot(vP-uC0,G)/e)-vP;float l=length(D);D*=uFz*(1.-smoothstep(.16,.32,l));vec3 q=vO+vec3(dot(D,bX),dot(D,bY),dot(D,bZ));vT=sign(q)*(vH-abs(abs(q)-vH));}}
vec3 h=vT+id*vec3(91.,37.,53.);
vec3 a_=abs(no);vec2 fu;vec3 ex,ey;float top=smoothstep(.55,.85,no.y),fc=0.;if(a_.y>=max(a_.x,a_.z)){fu=vT.xz;ex=vec3(1,0,0);ey=vec3(0,0,1);}else if(a_.x>a_.z){fu=vT.zy;ex=vec3(0,0,1);ey=vec3(0,1,0);fc=1.;}else{fu=vT.xy;ex=vec3(1,0,0);ey=vec3(0,1,0);fc=2.;}
float ed=edge(vT),n1=n3(h*2.3),n2_=n3(h*6.1),n4=n3(h*17.),br=smoothstep(.35-.10*sh_,.75+.10*sh_,vC.x+(n4-.5)*mix(.5,.3,sh_)),side=1.-top;no=normalize(mix(no,sign(no)*step(max(a_.yzx,a_.zxy),a_),.90*br*sh_));br*=mix(1.,.30,sh_*side);
float an=6.283*fract(id*13.7+fc*.37),f1=1.-smoothstep(.25,1.,px*9.),f2=1.-smoothstep(.25,1.,px*26.),f3=(1.-smoothstep(.3,1.1,px*120.))*(1.-.85*rd);   // the ring races past the lens: fine grain would be drawn into lines there and look like wood
// flat faces of 25 cm where the block was split, strokes of the point chisel 3 x 8 cm, on fresh breaks small sharp faces instead
vec3 s1=fa(fu*mix(3.6,5.5,br),floor(id*977.)+fc*13.),s3=fa(fu*15.,floor(id*331.)+fc*5.);vec4 s2=sc(fu*mix(25.,3.9,rg),floor(id*613.)+fc*7.,an,mix(2.3,1.3,rg),mix(1.,1.6,rg));
float d1=mix(mix(mix(.20,.34,side),mix(.66,.25,sh_),rg),mix(.85,.24,sh_),br)*(1.-.6*lw*top),d2=mix(mix(.11*(.3+1.*n2_)*f2,${REAL ? '.02' : '.07'}*(.35+.9*n1),rg),.0,br)*(1.-.75*lw*top);
vec2 g_=(s1.xy*d1+s3.xy*mix(.10*(1.-.7*lw*top)*(1.-.9*rd),mix(.60,.34,sh_),br)*f1)+s2.yz*d2;
/*F*/float fq=sh_*(1.-smoothstep(5.,13.,distance(vP,uCam))),f4=fq*(1.-smoothstep(.35,1.3,px*210.)),f5=fq*(1.-smoothstep(.25,.9,px*105.)),ch=0.,gr_=0.,gm=0.;
if(fq>0.){   // near the lens: grooves of the tooth chisel (11 mm apart, every blow has its own direction), and fresh chips of 1 to 5 cm along the edges
float cw=.005+.050*pow(s3.z,2.5)*step(.34,n3(h*6.3));ch=smoothstep(cw,cw*.55,ed+(n4-.5)*.012)*(1.-br)*fq;g_+=s3.xy*.55*ch;
float ga=an+(s1.z-.5)*1.3+(fract(s2.w*7.3)-.5)*.30;vec2 gd=vec2(cos(ga),sin(ga));vec2 gq=vec2(dot(fu,gd)*105.,dot(fu,vec2(-gd.y,gd.x))*13.)+id*17.;gm=smoothstep(.44,.66,n2(fu*4.1+id*23.)*.6+n2(fu*15.+id*3.)*.4)*(1.-br)*(1.-ch)*f5;gr_=n2(gq)*2.-1.;g_+=gd*(n2(gq+vec2(.5,0.))-n2(gq-vec2(.5,0.)))*${REAL ? '.10' : '.80'}*gm;}/*E*/
// every second larger stone of the ring: a smooth margin of 10 cm along the edges, the middle stands 2 cm higher with a rough slope around it. Large enough to be seen when the road races past the lens
float mg=0.,ml=0.;if(rg>.5&&top>.02){vec2 er=vH.xz-abs(vT.xz);float e_=min(er.x,er.y)+(n3(h*9.)-.5)*.055+(n3(h*3.)-.5)*.05,mk=step(.48,fract(id*19.3))*step(.29,min(vH.x,vH.z))*top*(1.-br);mg=mk*smoothstep(.125,.10,e_);ml=mk*smoothstep(.030,.0,abs(e_-.125));vec2 sg=sign(vT.xz)*(er.x<er.y?vec2(1.,0.):vec2(0.,1.));g_=g_*(1.-.6*mg)-sg*mix(.75,.42,sh_)*ml;}
vec3 w=triW(no);vec4 c=triT(tC,h*.9,w),m=triT(tN,h*.9,w);float l_=dot(c.rgb,vec3(.33));
vec3 nn=triN(tN,h*1.9,normalize(no-ex*g_.x-ey*g_.y),w,mix(.50,.25,lw*top)*(1.-.75*rd));
// colour: grey, some bluish, some warm, few rose ones; water stains, soot in the hollows, pale ridges
/*F*/vec4 c5=triT(tC,h.zxy*4.9+.31,w);nn=triN(tN,h.zxy*4.9+.31,nn,w.zxy,.50*fq);nn=triN(tN,h*11.3,nn,w,.34*fq);/*E*/
float k1=fract(id*31.7),k2=fract(id*17.3),k=n3(vT*8.+id*40.)*.6+n3(vT*25.)*.4;
alb=mix(vec3(.270,.256,.240),vec3(.580,.548,.500),k1*k1*.45+k1*.55)*mix(vec3(.95,.985,1.03),vec3(1.14,1.,.82),smoothstep(.30,.95,k2));alb=mix(alb,vec3(.46,.37,.33),step(.93,fract(id*7.9))*.7);
alb*=vec3(1.05,1.,.93)*mix(1.,.5+1.45*l_,mix(.5,.10,rd));float st=mix(fb3(h*1.5),n3(h*1.5)*.6+n3(h*3.1)*.3+.06,rg),sv=n2(vec2(fu.x*11.,fu.y*1.1)+id*9.);alb*=mix(mix(.70,.88,rd),1.10,smoothstep(.34,.62,st))*mix(1.,.72+.5*sv,side*.7*(1.-.8*rg));
{float q=n3(h*vec3(1.9)+4.)*.66+n3(h*4.6)*.34,q_=q+((n3(h*19.)-.5)*.16+(n3(h*63.)-.5)*.08)*sh_,wa=smoothstep(.50-.07*sh_,.56+.07*sh_,q_),ri=smoothstep(.44,.50,q)*(1.-wa)*(1.-sh_);alb*=1.-mix(mix(.30,.20,sh_),.13,rd)*wa*(1.-br);alb=mix(alb,alb*1.14+.012,ri*(1.-br)*.7*(1.-.9*rd));}
alb*=(1.+(s1.z-.5)*mix(.20,mix(.38,.15,sh_),rg))*mix(1.,.86+.45*s2.x,mix(f2*.8,.10,rg))*(1.+(s3.z-.5)*.10*f1*(1.-rd));
float cr1=n3(h*96.),cr2=n3(h*183.+3.);alb*=1.+f3*((cr1-.5)*.55+(cr2-.5)*.45);alb*=1.-.5*f3*smoothstep(.70,.80,cr2*.6+cr1*.4);
vec3 fr=mix(vec3(.175,.164,.150),vec3(.285,.265,.236),mix(.5*s3.z+.5*s1.z,n1*.5+n2_*.5,sh_*.8))*(.80+mix(.22,.08,sh_)*s1.z+mix(.20,.10,sh_)*s3.z)*(1.+f3*(cr1-.5)*.7);alb=mix(alb,fr*mix(.80,1.,k1),br*mix(.85,.34,sh_));
alb*=mix(1.,1.16,smoothstep(.030,.006,ed+k*.012)*(1.-br));
if(rg>.5){float g1=n3(h*5.3),g2=n3(h*12.);alb*=(1.+(g1-.5)*mix(.42,.16,sh_)+(g2-.5)*mix(.34,.20,sh_))*(1.-.15*smoothstep(.62,.80,n3(h*vec3(7.)+5.)*.75+g2*.25));alb*=mix(1.,mix(1.45,1.20,sh_),smoothstep(mix(.075,.045,sh_),mix(.030,.012,sh_),ed+k*.02)*(1.-br)*top);}      // soft granite grain of 8 to 20 cm, pits, worn pale edges: what is larger than the way of a stone during one picture
alb*=(1.+.16*mg)*(1.-mix(.30,.14,sh_)*ml);
/*F*/if(fq>0.){float l5=dot(c5.rgb,vec3(.33)),cr3=n3(h*410.+9.),cr4=n3(h.yzx*260.);alb*=mix(1.,.44+1.62*l5,.80*fq)*(1.+f4*((cr3-.5)*.55+(cr4-.5)*.60));alb*=1.-.62*f4*smoothstep(.69,.76,cr4*.7+cr3*.3);alb+=vec3(.150,.141,.130)*f4*smoothstep(.70,.80,n3(h*230.+31.)*.75+cr3*.25);      // granite: grey quartz, dark mica, pale feldspar, 2 to 5 mm
alb=mix(alb,fr*1.35*(.80+.5*s3.z)*(.55+1.35*l5),ch*.80);alb*=1.+.15*gr_*gm;
vec3 gl=vec3(bX.y,bY.y,bZ.y);vec2 gg=vec2(dot(ex,gl),dot(ey,gl));float gv=length(gg);gg/=max(gv,1e-3);float al_=dot(fu,gg),ac=dot(fu,vec2(-gg.y,gg.x));float r1=n2(vec2(ac*8.+id*9.+.35*n2(fu*5.),al_*.9+id))*.62+n2(vec2(ac*31.+3.+id*5.,al_*2.1))*.38;
alb*=mix(vec3(1.),vec3(.56,.53,.50),smoothstep(.56,.80,r1)*smoothstep(.36,.62,n2(fu*1.7+id*13.))*smoothstep(.15,.6,gv)*.62*fq*(1.-ch));alb=mix(alb,alb*1.18+.02,smoothstep(.70,.86,n2(vec2(ac*11.+50.+id*7.,al_*.8)))*smoothstep(.15,.6,gv)*.6*fq);}/*E*/
if(rg>.5)alb*=mix(vec3(.97,.97,1.),vec3(.71,.655,.59),smoothstep(46.,20.,distance(vP,uCam)));${REAL ? WORN_ : ''}
ro=mix(mix(.84,.66,mix(l_,.5,rd)),.90,br);ao=mix(1.,m.a,mix(.6,.08,rd))*mix(1.,.78+.24*s3.z,br)*mix(1.,.80+.32*s2.x,mix(f2,.12,rg)*(1.-br));
alb*=mix(vec3(1.),vec3(1.16,1.11,1.04),lw*top);ro=mix(ro,.40+.22*n4,lw*top*.9);
// cracks through two stones of five, pale veins through a few
if(rd<.7&&fract(id*11.3)<mix(.42,.16,rg)){float q=ck(fu*mix(1.5,2.6,fract(id*5.9)),floor(id*191.)+fc*3.,mix(1.,.45,sh_)),wd=mix(.016,.05,n1*n1)*mix(1.,.55,sh_);float cr=1.-smoothstep(wd*.4,wd,q);if(rg<.5&&fract(id*23.1)<.25)alb=mix(alb,vec3(.56,.53,.48),cr*.55);else{alb*=1.-.72*cr;alb*=1.+.16*smoothstep(wd*3.5,wd,q)*(1.-cr);ao*=1.-.5*cr;}}
// earth and moss in the joints, moss creeps up the sides and over the edges
float e1=smoothstep(.075,.0,ed),dp=vH.y-vT.y;alb*=mix(vec3(1.),vec3(.36,.31,.25),side*(1.-br*mix(1.,.22,sh_))*smoothstep(.02,.10,dp)*mix(.62,.52,sh_*br));alb*=mix(vec3(1.),vec3(.50,.43,.34),smoothstep(.35,1.,e1*.75+k*.5-.12)*top*(1.-br*.6)*mix(.8,.34,rg));
float mo=n3(vT*1.9+id*31.)*.65+n3(h*5.)*.35,ms=smoothstep(mix(.62,.66,rg),mix(.80,1.02,rg),(e1*.60*top+side*smoothstep(.16,.03,dp)*.5)*(1.-.6*br)+k*.42+(mo-.5)*mix(.55,1.2,old)+.12*old-.16*lw-.10-.10*rg*top)*smoothstep(-.5,.25,no.y);ms*=mix(1.,smoothstep(.10,.75,e1*top+side*smoothstep(.16,.03,dp)+.25*mo),.9*rg);
float we=old*smoothstep(.50,.62,n3(vP*.9)*.6+n3(vP*3.1)*.25+.12*lw)*top*(1.-ms);alb*=1.-.34*we;ro=mix(ro,.30,we*.8);alb*=1.-rg*.22*smoothstep(.035,.0,ed+(n2_-.5)*.05)*(1.-br);alb=mix(alb,mossC(k,n3(vT*3.+id*9.))*mix(1.15,.62,rg),ms);ro=mix(ro,.95,ms);nn=normalize(mix(nn,no,ms*.55)+ms*.5*(vec3(n3(h*31.),n3(h*31.+9.),n3(h*31.+19.))-.5));ao*=1.-.30*e1*top;N=W_(nn);
${REAL ? 'N=bumpS(N,vP,Hq*(1.-.7*ms));N=normalize(mix(N,G,.62*smoothstep(.34,.04,abs(dot(G,uSun)))));ro=max(ro,.90);//' : ''}alb*=mix(1.,clamp(1.+mix(1.25,.95,sh_)*(1.-br*sh_)*dot(N-G,normalize(uSD+vec3(0.,.25,0.))),.55,1.55),rg);      // the faces of a split stone: lighter towards the glow of the evening, darker away from it
float tr_=smoothstep(-2.,3.,dot(vP.xz-uPt[5].xz,vec2(-.40,-.92)))*old;{float sf=(1.-rg)*smoothstep(.0,.20,dot(G,uSD))*(1.-ms)*(1.-tr_);alb*=mix(vec3(1.),mix(${REAL ? 'vec3(1.),vec3(.75)' : 'vec3(.78,.77,.77),vec3(.31,.295,.28)'},old),sf);ro=mix(ro,.96,sf);float gs=dot(mix(G,W_(no),br*sh_),uSD),cf=rg*(1.-vI.z)*smoothstep(.10,.50,dot(G,uSD));alb*=mix(vec3(1.),${REAL ? 'vec3(1.)' : 'vec3(.40,.50,.80)'},cf);ro=mix(ro,.97,cf);if(rg>.5&&vI.z<.5&&abs(no.y)<.7&&dot(G,uSD)>-.35)tr=vec3(.012);      // (tr above 0 = no golden edge of core.js on the cut faces, they glowed like lava)
sf=rg*vI.z*smoothstep(-.14,.02,gs);alb*=mix(vec3(1.),${REAL ? 'vec3(1.)' : 'vec3(.56,.63,.75)'},sf);ro=mix(ro,.97,sf);${REAL ? '' : 'G=normalize(G+vec3(0.,.9*sf*top,0.));'}}      // ring, way down: low sun along the stones. The flat normal leans up, so the golden edge of core.js (gold()) leaves out the faces of the road: they stay stone
      // full sun: a stone stays a stone, no glare
// behind the trunk the low light comes through holes in the crown: warm patches, longer along the light, their edges move a little with the branches. His shadow falls through them
if(tr_>0.){vec2 sd_=normalize(uSD.xz);float m_=-1.;for(int i=0;i<5;i++){vec3 d=vP-uPt[i].xyz;d.y-=uRi;float a=dot(d.xz,sd_)/uPt[i].w,b=dot(d.xz,vec2(-sd_.y,sd_.x))/(.60+.32*uPt[i].w);m_=max(m_,1.-a*a-b*b-step(3.,abs(d.y))*9.);}
if(m_>-.9){vec3 q=vP+vec3(.05*sin(uT*1.1+vP.z*.3),0.,.06*sin(uT*.83+vP.x*.4));m_=smoothstep(.06,.30,m_+(n3(q*1.5)-.5)*1.4+(n3(q*4.6)-.5)*.9)*tr_;vec2 d=vP.xz-uBike.xz;float a=-dot(d,sd_),b=abs(dot(d,vec2(-sd_.y,sd_.x)));m_*=1.-.9*smoothstep(.46,.18,b-.03*a)*smoothstep(-1.1,-.7,a)*smoothstep(3.8,1.4,a);
float nl=sat(dot(N,normalize(uSD+vec3(0.,.30,0.))));alb*=mix(vec3(1.),vec3(1.30,.99,.70),m_);ro=mix(ro,.9,m_);emi=uPe*m_*nl*ao;}}`
// roof: vC.x 1 = burnt clay, 0 = red wood below
const ROOF = `vec3 no=normalize(oN),q=vO+vI.x*vec3(37.,11.,23.);float n1=fb3(q*2.2),n2_=n3(q*34.),n4=n3(q*9.);
if(vC.x>.5){float sd=fract(vC.y*7.7+vI.x*3.3);vec3 w=triW(no);vec4 c=triT(tC,q*.9,w),m=triT(tN,q*.9,w);float l=dot(c.rgb,vec3(.33));float qx=abs(vO.x)/.74,sh=smoothstep(-.03,.10,vO.y-(.40-.34*qx+.075*qx*qx*qx));alb=mix(vec3(.135,.112,.095),vec3(.37,.305,.25),sd*.6+.35*n1)*(.72+1.0*l)*(.92+.16*n2_)*mix(.34,1.15,sh);      // dark between the rows, light on their backs
float up=sat(G.y),dust=smoothstep(.35,.8,n1+.25*c.a)*up;alb=mix(alb,vec3(.17,.14,.11)*(.6+l),dust*.4);float li=smoothstep(.60,.70,n3(q*2.1)*.55+n4*.3+n2_*.2);alb=mix(alb,mix(vec3(.21,.215,.165),vec3(.36,.36,.29),n2_),li*.28*smoothstep(-.1,.5,up));
ro=mix(.36,.62,sat(l*1.6+dust*.4));ro=mix(ro,.9,li);float mo=smoothstep(.62,.76,n3(q*3.3+7.)*.8+.22*n2_)*up;alb=mix(alb,vec3(.06,.078,.02),mo*.7);N=W_(triN(tN,q*1.7,no,w,.55));ao=mix(.8,1.,m.a)*mix(.55,1.,sh);{float sf=smoothstep(.05,.45,dot(G,uSD));alb*=mix(vec3(1.),vec3(.46,.44,.42)*(.55+.9*n1),sf);ro=mix(ro,.95,sf);}}      // tiles in full sun keep their colour
else{vec2 u=abs(no.x)>.6?q.yz:q.zx;vec4 c=texture(tPC,u.xy*.66),m=texture(tPN,u.xy*.66);float th=.86-.25*n1,bare=smoothstep(th-.012,th+.012,c.a);${REAL ? 'bare=smoothstep(.70-.25*n1,.74-.25*n1,c.a);vec3 rw=mix(vec3(.250,.036,.022),vec3(.430,.085,.048),m.b*.6+n1*.4);rw=mix(rw,vec3(.330,.175,.130),.45*smoothstep(.45,.70,n4*.5+n1*.5));alb=mix(rw*mix(.5,1.05,n4),c.rgb*.75,bare);ro=.92;ao=m.a*.85;//' : ''}alb=mix(mix(vec3(.40,.022,.0085),vec3(.55,.05,.016),m.b)*mix(.7,1.05,n4),c.rgb*.85,bare);ro=mix(.45,.85,bare);ao=m.a*.85;
 float qx=abs(vO.x)/.74,bd=smoothstep(-.062,-.052,vO.y-(.40-.34*qx+.075*qx*qx*qx))*smoothstep(-.3,-.6,no.y);alb=mix(alb,mix(vec3(.075,.047,.034),vec3(.16,.105,.075),c.g*1.6)*(.8+.4*n4),bd);ro=mix(ro,.85,bd);ao*=1.-.35*bd;}`      // boards between the rafters: old bare wood
export async function build(ctx) {
  const FILM = ctx.film && !ctx.Q.has('srlive')                                // srlive=1: the shapes of the live game in a test picture
  const t0 = performance.now(); if (ctx.ride?.pilot?.line) way = s => ctx.ride.pilot.line(s); rootLines(); plan(); for (const k in all) for (const q of all[k]) { const k_ = seed; fate(q); if (q.cover) seed = k_ } gates(); for (const k in all) for (const q of all[k]) if (q.s > LB+2 && q.brk > 1e8) q.up = 1; collapse(); clearWay(); if (!ctx.film) forPlayer()
  crumbs(); all.rock = all.rock.filter(q => !(q.s > LB+2)); grit(); dustPlan()
  const [gc,gn,pc,pn] = await ctx.texs('road/granite_c', 'road/granite_n', 'road/paint_c', 'road/paint_n'), v = value => ({value})
  const d0 = sunOf(ctx.P, 700), uSD = v(d0.clone()), uS = v(0), uSp = v(0), uni = {uS, uSp, uSD, uPt:v([...SUNNY.slice(-5).map(([s,t,l]) => new T.Vector4(...on(frame(s), way(s)+t, 0), l)), new T.Vector4(...on(frame(702), 0, 0), 1)]), uPe:v(3.3), uRi:v(0), uFz:v(FILM ? .94 : 0), uC0:v(new T.Vector3), uC1:v(new T.Vector3), uRR:v(new T.Matrix3), tC:v(gc), tN:v(gn), tPC:v(pc), tPN:v(pn)}, VI = 'vI=vec4(aI.z,aJ.w,smoothstep(620.,640.,uS),0.);'
  const STN = FILM ? STONE : STONE.replace(/\/\*F\*\/[\s\S]*?\/\*E\*\//g, '')          // the layers near the lens only in the film
  const M = (frag,vert='',o={}) => mat({uni, vdecl:VD, wvert:WV, decl:FD, vert:VI+vert, frag, ...o})
  const paint = async vert => { const m = await paintMat(ctx, {vdecl:VD, wvert:WV, vert:VI+(REAL ? 'vI.y=mix(vI.y,1.,.45);' : '')+vert}); for (const u of [m.uniforms, m.userData.depth.uniforms]) { u.uS = uS; u.uSp = uSp } return m }       // the paint of the gates, on flying beams
  // stones of three sizes (half size, zone at the faces that is never stretched), near, middle, far
  const CL = [[[.27, .16, .23], [.10, .07, .09]], [[.50, .17, .36], [.17, .08, .14]], [[.86, .18, .48], [.26, .08, .18]]], fine = FILM ? .066 : .11
  const BH = [.9, .1, .1], bm0 = [.08, .03, .03]
  const slabM = CL.map(c => M(STN, STR(...c), {color:true})), blockM = M(STN, `p*=aJ.xyz/vec3(${CH});`, {color:true}), rockM = M(STN.replace('edge(vT)', '.5')+'alb*=.62;', 'p*=aJ.x;vC.x=.25+.6*step(.4,fract(aI.z*5.7));', {color:true}), beamM = await paint('float x0=p.x;'+STR(BH, bm0)+'vU.y+=(p.x-x0)/1.5;'), pilM = await paint('p.y*=aJ.y;p.xz*=aJ.x;vU.y*=aJ.y;')
  // the torn ends show fresh wood: pale, fibres along the beam
  const fresh = m => { const k = 'N=normalize(N);vec3 Vw=', w = 'if(vC.g>1.5){vec3 q=vO+vI.x*vec3(17.,5.,9.);float f=n3(q*vec3(7.,120.,120.))*.6+n3(q*vec3(18.,260.,260.))*.4,b=n3(q*vec3(2.,9.,9.));alb=mix(vec3(.13,.062,.034),vec3(.40,.235,.125),f)*mix(.55,1.1,b);ro=.86;met=0.;cc=0.;ao=1.;N=normalize(G+(f-.5)*.3*vec3(.4,.8,-.3));}'; if (!m.fragmentShader.includes(k)) console.log('! skyroad: no place for the fresh wood'); m.fragmentShader = m.fragmentShader.replace(k, w+k); return m }
  const stumpM = fresh(await paint('float x0=p.x;'+STR(BH, [.42, .03, .03])+'vU.y+=(p.x-x0)/1.5;')), splinM = M('float f=n3(vO*vec3(9.,90.,90.)+vI.x*50.);alb=mix(vec3(.22,.125,.065),vec3(.60,.42,.25),f)*mix(vec3(1.),vec3(.95,.16,.08),step(.72,fract(vI.x*9.1)));ro=.85;', 'p*=aJ.x;')
  const roofM = M(ROOF, '', {color:true, side:T.DoubleSide}), tileM = M(ROOF, 'p*=aJ.x;', {color:true, side:T.DoubleSide})
  const stones = (c,torn) => { const [h] = CL[c], k = [.75, 1, 1.35][c], g = (i,q,o) => hewn(h, i*3.7+c*11.3+1+(torn ? 50 : 0), q*k, {torn:torn ? [.12, .20, .26][c] : 0, ...o}); return [[0,1,2,3].map(i => g(i, fine, {})), [0,1,2].map(i => g(i, .17, {crisp:false})), [box(h, .03, [0, 0, 0], {sd:c*13.7+1})]] }
  // a beam as a carpenter leaves it: tenons at both ends, every second one with black iron straps
  const part = (h,r,x,cr,cg) => { const g = r ? box(h, r, [0, 0, 0]) : tint(new T.BoxGeometry(...h.map(v => v*2)), 0), c = g.attributes.aC; g.translate(x, 0, 0); for (let i = 0;i < c.count;i++) c.setXYZ(i, cr, cg, 1); return g }
  const joiner = (body,i,lo) => mergeGeometries([body, ...[-1, 1].flatMap(k => [part([.075, .058, .036], lo ? 0 : .007, k*(BH[0]+.066), 0, 1), ...(i ? [part([.032, BH[1]+.0055, BH[2]+.0055], lo ? 0 : .005, k*(BH[0]-.15), 1, 0)] : [])])])
  const beams = [0,1].map(i => joiner(box(BH, .012, [8, 1, 1], {chip:.016, lum:.004, sd:i*9.1+2, fr:9}), i)), beamLo = [0,1].map(i => joiner(box(BH, .016, [0, 0, 0]), i, true)), beamFar = [0,1].map(i => joiner(part(BH, 0, 0, 0, 0), i, true))
  const bandGeo = box(BH, .014, [0, 0, 0]); { const c = bandGeo.attributes.aC; for (let i = 0;i < c.count;i++) { c.setX(i, 1); c.setY(i, 0) } }
  for (const q of all.slab) q.cl ??= Math.max(q.h[0], q.h[2]) < .36 ? 0 : Math.max(q.h[0], q.h[2]) < .66 ? 1 : 2; const fm = FILM ? 2.2 : 1, g = new T.Group, near = 13*fm, slabSet = (c,torn) => { const L = stones(c, torn), q = all.slab.filter(q => q.cl === c && !!q.torn === torn); return q.length ? [new Set2(q, L.flat(), [slabM[c]], [7, 9, 12][c]*(FILM ? 1.7 : .8), {lod:L.map(a => a.length), wide:[20, 24, 28][c]*(FILM ? 1.25 : .6)})] : [] }, sets = [        // the film takes the fine shapes twice as far
   
    ...[0,1,2].flatMap(c => [...slabSet(c, false), ...slabSet(c, true)]), new Set2(all.under, [hewn(CL[2][0], 71.3, .24, {crisp:false}), hewn(CL[2][0], 83.1, .24, {crisp:false}), box(CL[2][0], .03, [0, 0, 0], {sd:5})], [slabM[2]], FILM ? 14 : 6), new Set2(all.block, [1, 2, 3, 4, 5].map(chunk), [blockM], 1e9), new Set2(all.beam, [...beams, ...beamLo, ...beamFar], [beamM], FILM ? 16 : 7, {pairs:2, wide:FILM ? 45 : 18}), new Set2(all.roof, [roof(true), roof(false)], [roofM], FILM ? 15 : 8),
    new Set2(all.pillar, [pillar(true), pillar(false)], [pilM], near), new Set2(all.collar, [collar(true), collar(false)], [pilM], near), new Set2(all.crest, [crest(true), crest(false)], [roofM], 18*fm), new Set2(all.gable, [gable(true), gable(false)], [roofM], 30), new Set2(all.band, [bandGeo], [beamM], 1e9, {far:120}), new Set2(all.tile || [], [tile()], [tileM], 1e9), ...[0,1].flatMap(t => { const q = (all.stump || []).filter(q => !!q.tn === !!t); return q.length ? [new Set2(q, [...[1,2,3].map(i => stump(i+t*5, t)), stump(1+t*5, t, true)], [stumpM], FILM ? 22 : 9, {lod:[3, 1, 0]})] : [] }), new Set2(all.splin || [], [1,2].map(splinter), [splinM], 1e9, {far:55, tiny:true}), new Set2(all.rock, [...[3, 8, 21].map(i => rock(i, FILM ? 3 : 1)), ...[3, 8, 21].map(i => rock(i, FILM ? 1 : 0))], [rockM], FILM ? 13 : 7, {far:62, tiny:true, lod:[3, 3, 0]})]
  for (const s of sets) for (const m of s.M) { m.userData.casc = s.list === all.band || s.list === all.rock || s.list === all.splin ? 1 : 7; g.add(m) }
  const earth = new T.Mesh(bed(), mat({name:'earth', decl:GRANITE, frag:BED, side:T.DoubleSide})); earth.frustumCulled = false; earth.userData.casc = 3; g.add(earth); const shade = crown(uSD, d0); g.add(shade)
  const big = Object.values(all).flat().filter(q => q.big && !q.still).sort((a,b) => a.lock-b.lock)
  const land = ctx.Q.get('isles') === '0' ? null : await isles(ctx); if (land) g.add(land.group)
  const fx = new T.Group, dust = dustMesh(uS, FILM); fx.add(dust.M)
  const lists = [...sets, dust]; let turnNo = 0, roots = null, last = -1e9, Sp = null, evS = -1e9; const fwd = new T.Vector3
  const n = Object.fromEntries(Object.entries(all).map(([k,v]) => [k, v.length])); console.log('skyroad', JSON.stringify(n), Math.round(performance.now()-t0), 'ms')
  const hits = big.map(q => ({S:q.lock, s:q.s, x:q.p[0], y:q.p[1], z:q.p[2], type:q.type, size:Math.max(...q.h)*2}))      // for the sound: when and where big pieces slam home
  const lens0 = {p:new T.Vector3, m:new T.Matrix3, on:false}, m1_ = new T.Matrix3
  return {group:g, fx, all, sets, hits, chunks, info:clearWay.out, update(t,dt,r,real=dt) {
    const S = r.s;
    // film: where the lens stood when the shutter opened. The steps of one picture are shorter than 1.5 ms, the step between two pictures is long
    if (FILM) { const c = ctx.cam; c.updateMatrixWorld(); m1_.setFromMatrix4(c.matrixWorld); if (real > .0015 || !lens0.on) { lens0.on = true; lens0.p.copy(c.position); lens0.m.copy(m1_) } uni.uC0.value.copy(lens0.p); uni.uC1.value.copy(c.position); uni.uRR.value.copy(m1_).transpose().premultiply(lens0.m) }
    if (Sp === null || Math.abs(S-Sp) > 6) Sp = S; uSp.value = Sp; uS.value = S
    fx.visible = g.visible = S > LAUNCH-2 && S < SB+130; if (!g.visible) { Sp = S; last = -1e9; return }
    land?.update(t, S); earth.visible = S > RISE0-1; earth.position.y = shade.position.y = uni.uRi.value = RISE(S); uni.uPe.value = 3.3*sm(652, 690, S); shade.visible = S > RISE0-1 && S < SB+6; if (ctx.P?.sunD) uSD.value.copy(ctx.P.sunD)
    if (!roots) { const b = ctx.get('bigtree')?.bark; if (b) { roots = new T.Mesh(rootGeo(), b); roots.frustumCulled = false; roots.userData.casc = 7; g.add(roots) } } if (roots) { roots.visible = S > RISE0-1; roots.position.y = RISE(S) }
    if (Math.abs(S-last) > .7) { const all_ = FILM || Math.abs(S-last) > 5 || S < last; last = S; turnNo ^= 1; ctx.cam.getWorldDirection(fwd); for (let i = 0;i < lists.length;i++) if (all_ || i%2 === turnNo || i === lists.length-1) lists[i].fill(S, ctx.cam.position, fwd) }     // live: one half of the lists in turns
    if (S < evS-20) evS = -1e9; if (S > Sp) for (const q of big) { if (q.lock > S) break; if (q.lock > Sp && q.lock-evS > 4) { evS = q.lock; r.ev.push({type:'piece', x:q.p[0], y:q.p[1], z:q.p[2], v:6}) } }
    Sp = S
  }}
}
