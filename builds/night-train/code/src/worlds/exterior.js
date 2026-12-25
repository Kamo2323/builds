// Everything outside the train: track, viaduct, valley, forest. shot = engine | window (the reveal lives in reveal.js)
import * as THREE from 'three';
import { pmat, tmat, G } from '../core/mats.js';
import { LampPool, halton } from '../core/engine.js';
import { Builder, V, mtx, box, rbox, cyl, sph, torus, lathe, slathe, tube, vtube, para, extrude, shape, archPts, warp, mulberry, TAU, lerp, clamp, ss } from '../core/geo.js';
import { brass, wood, velvet, glows, glowMat, Ember } from '../core/lib.js';
import { trainMats, trainU, engine, tender, coach, coachZ, COACH, KINDS } from './train.js';
import { skyU, skyDome, snowfall, SKY } from './sky.js';
const HP = Math.PI / 2;

// ---------------------------------------------------------------- materials
const GLINT = `float gl=step(.9965,h13(floor(vWp*210.)+floor(VV*9.)*3.1)); `;
export const snowMat = (o = {}) => pmat({ name: 'snow', color: 0xffffff, rough: .72, hf: 9, uniforms: o.uniforms, decl: o.decl,
  H: `return .035*fbm(p*vec3(1.1,1.1,.55))+.010*fbm(p*vec3(7.,7.,3.))+.0022*vn(p*46.);`,
  S: `col=vec3(.66,.74,.86); float n=fbm(vWp*vec3(.9,1.,.5)); col*=.86+.22*n; ${GLINT} float dd=distance(vWp,cameraPosition); emi+=vec3(.75,.88,1.)*gl*.55*smoothstep(26.,2.,dd); rgh=.72-.35*gl; ${o.S || ''}` });
const pineMat = () => pmat({ name: 'pine', color: 0x10231c, rough: .85, double: true, transl: [.25, .4, .3], S: `float up=smoothstep(.05,.62,WN.y*(gl_FrontFacing?1.:-1.)+ (vn(vWp*3.7)-.5)*.7); col*=.55+.9*vSeed; col=mix(col,vec3(.58,.67,.80),up*(.55+.45*smoothstep(.2,.7,fbm(vWp*1.3)))); if(vTint.b>vTint.r*1.8) col=vec3(.05,.035,.028);` });
/** Conifer made of drooping jagged tiers. tiers and spikes set the detail. */
function pine(tiers, spikes, seed) {
  const r = mulberry(seed), pos = [], id = []; const H = 1; const push = (x, y, z) => { pos.push(x, y, z); return pos.length / 3 - 1; };
  for (let k = 0; k < tiers; k++) { const t = k / tiers; const y = lerp(.10, .93, t ** .92), R = .235 * (1 - t) ** .85 * (.82 + r() * .34) + .012; const h = .20 * (1 - t * .62); const apex = push(0, y + h, 0); const n = spikes, a0 = r() * TAU; const rim = []; for (let i = 0; i < n; i++) { const a = a0 + (i + r() * .5) / n * TAU, q = R * (.62 + .55 * r()); const md = push(Math.cos(a) * q * .52, y + h * .40, Math.sin(a) * q * .52), tip = push(Math.cos(a + .06) * q, y - R * .28 * (.5 + r()), Math.sin(a + .06) * q); const a2 = a + .5 / n * TAU, v = push(Math.cos(a2) * q * .40, y + h * .20, Math.sin(a2) * q * .40); rim.push([md, tip, v]); }
    for (let i = 0; i < n; i++) { const [m, tp, v] = rim[i], [m2, , v2] = rim[(i + 1) % n], vp = rim[(i + n - 1) % n][2]; id.push(apex, v, m, apex, m2, v, m, v, tp, m, tp, vp); } }
  const g0 = new THREE.BufferGeometry(); g0.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g0.setIndex(id); const g = g0.toNonIndexed(); g.computeVertexNormals(); g.deleteAttribute('uv'); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); return g; }
const ridge = (x, z, s, oct = 5) => { let a = .5, f = 1, v = 0, w = 1; for (let i = 0; i < oct; i++) { let n = 1 - Math.abs(2 * vn2(x * f * s + i * 17.3, z * f * s + i * 9.1) - 1); n = n * n * w; w = clamp(n * 1.8); v += a * n; a *= .5; f *= 2.07; } return v; };
const hsh = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
const vn2 = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); return lerp(lerp(hsh(i, j), hsh(i + 1, j), f), lerp(hsh(i, j + 1), hsh(i + 1, j + 1), f), g); };
const fb2 = (x, y, o = 4) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { s += a * vn2(x, y); x = x * 2.03 + 11.7; y = y * 2.03 + 5.1; a *= .5; } return s; };
const mountMat = () => pmat({ name: 'mount', rough: .9, H: `return 9.*fbm(p*.010)+2.5*fbm(p*.045);`, hf: .01, S: `float st=WN.y+(fbm(P*.012)-.5)*.55+(fbm(P*.05)-.5)*.3; float sn=smoothstep(.50,.70,st); col=mix(vec3(.035,.042,.06),vec3(.60,.68,.82),sn);` });
function mountains(B, mat, { r0 = 700, r1 = 2400, h = 620, y = -60, seed = 0, a0 = 0, a1 = TAU, nu = 420, nv = 60 } = {}) { const g = para((u, v) => { const a = lerp(a0, a1, u), r = lerp(r0, r1, v ** 1.3), x = Math.cos(a) * r, z = Math.sin(a) * r; const e = ss(0, .5, v); return [x, y + e * h * (ridge(x + seed * 991, z - seed * 377, .00135, 6) * 1.25 + .12) - v * 20, z]; }, nu, nv); if (g.attributes.normal.getY(5000) < 0) { g.index.array.reverse(); g.computeVertexNormals(); } B.add(mat, g); }

// ---------------------------------------------------------------- track
const railG = (len, n = 1) => { const s = shape([[-.068, -.172], [.068, -.172], [.068, -.162], [.012, -.148], [.009, -.06], [.034, -.046], [.036, -.012], [.026, -.001], [0, .001], [-.026, -.001], [-.036, -.012], [-.034, -.046], [-.009, -.06], [-.012, -.148], [-.068, -.162]]); const g = new THREE.ExtrudeGeometry(s, { depth: len, bevelEnabled: false, steps: n }); g.translate(0, 0, -len / 2); return g; };
export function trackMats() { return {
  rail: pmat({ name: 'rail', color: 0x9aa0a8, metal: 1, rough: .14, hf: 60, H: `return .0002*vn(p*vec3(300.,300.,14.))+.0008*fbm(p*vec3(30.,30.,30.))*step(p.y,-.004);`, S: `float top=smoothstep(-.006,-.001,P.y); float g=fbm(P*vec3(40.,40.,9.)); col=mix(mix(vec3(.10,.06,.045),vec3(.20,.13,.10),g),vec3(.80,.83,.88),top); mtl=mix(.5,1.,top); rgh=mix(.62,.085+.10*vn(P*vec3(260.,1.,5.)),top); float fr=smoothstep(.22,.50,fbm(P*vec3(60.,60.,45.))*.6+fbm(P*vec3(9.,9.,2.5))*.45+.15*smoothstep(-.10,-.17,P.y)); fr*=1.-top; col=mix(col,vec3(.70,.80,.94),fr*.92); mtl*=1.-fr; float sp=step(.982,h13(floor(P*420.)))*fr; emi+=vec3(.6,.8,1.)*sp*.35; float e=smoothstep(.45,.7,fbm(P*vec3(90.,60.,40.)))*top*smoothstep(.022,.034,abs(P.x)); col=mix(col,vec3(.75,.84,.95),e); mtl*=1.-e; rgh=mix(rgh,.6,e);` }),
  sleeper: pmat({ name: 'sleeper', color: 0x2a1c14, rough: .9, H: `return .004*fbm(vec3(p.x*3.,p.yz*40.));`, hf: 40, S: `float g=fbm(vec3(P.x*2.+vSeed*9.,P.yz*30.)); col*=.5+1.1*g; float sn=smoothstep(.40,.62,fbm(vWp*vec3(3.,1.,5.))+.25*(WN.y-.5)); col=mix(col,vec3(.62,.70,.82),sn*step(.3,WN.y+.4));` }),
  iron: pmat({ name: 'chair', color: 0x2c2724, metal: .6, rough: .6, S: `float sn=smoothstep(.45,.7,fbm(P*30.+vSeed*7.)+.3*WN.y-.1); col=mix(col,vec3(.65,.74,.88),sn); mtl*=1.-sn;` }) }; }
function track(B, T, z0, z1, detailZ = 0) { const L = z1 - z0; for (const s of [-1, 1]) B.add(T.rail, railG(L, Math.ceil(L / 8)), mtx([s * .75, 0, (z0 + z1) / 2]));
  const sl = [], ch = [], bo = [], n = Math.floor(L / .62); for (let i = 0; i < n; i++) { const z = z0 + i * .62, r = hsh(i, 3); sl.push({ m: mtx([(r - .5) * .08, -.235, z], [0, (r - .5) * .03, 0]), seed: r }); for (const s of [-1, 1]) { ch.push({ m: mtx([s * .75, -.165, z]), seed: hsh(i, s) }); for (const q of [-1, 1]) bo.push({ m: mtx([s * .75 + q * .115, -.135, z + q * .04]), seed: r }); } }
  B.instance(T.sleeper, rbox(2.55, .16, .25, .015), sl); B.instance(T.iron, rbox(.32, .035, .17, .01), ch); B.instance(T.iron, cyl(.022, .02, .05, 6), bo); }
/** Tiny frost needles growing off the near rail. */
function hoar(B, mat, z0, z1, n) { const r = mulberry(5), L = []; const spots = [[.036, -.03, 1], [.068, -.165, 1], [.012, -.11, 1], [.026, -.002, .6]]; for (let i = 0; i < n; i++) { const s = r() < .8 ? 1 : -1, k = spots[Math.floor(r() * 4)]; const z = lerp(z0, z1, r()); if (vn2(z * 9, k[1] * 40) < .42) continue; const side = r() < .75 ? 1 : -1; const len = (.006 + .022 * r() * r()) * k[2]; L.push({ m: mtx([s * .75 + side * k[0], k[1] + (r() - .5) * .01, z], [(r() - .5) * 1.5, r() * 3, -side * (HP * (.35 + .6 * r()))], [.0016 + .0016 * r(), len, .0016]), seed: r() }); } const g = new THREE.ConeGeometry(1, 1, 4, 1); g.translate(0, .5, 0); B.instance(mat, g, L); }
const frostMat = () => pmat({ name: 'hoar', color: 0xe4f0ff, rough: .25, transl: [.7, .85, 1], S: `emi=vec3(.55,.8,1.)*.02*(.5+vSeed);` });

// ---------------------------------------------------------------- air
const STEAM = /* glsl */`
float puff(vec3 p,float f){ return fbm(p*f); }
/** steam density in engine space (engine at origin, forward +z) */
float steam(vec3 q, out float hot){ hot=0.; float d=0.; float s=6.2-q.z;
  if(s>-.6&&s<60.){ float ss=max(s,0.); float beat=.5+.5*sin(ss*2.1-uDist*2.0); vec3 c=vec3(.25*sin(ss*.35+uT)*min(ss*.2,1.5)+ss*.05, 4.45+2.3*(1.-exp(-ss*.42))+ss*.035, 0.); float R=.26+.42*pow(ss,.72)*(.80+.35*beat); vec3 w=vec3(q.x,q.y,q.z+uDist*.55); float n=fbm(w*vec3(.95)+vec3(0.,-uT*1.1,0.)); float n2=fbm(w*2.7+vec3(3.,-uT*2.1,0.)); float r=length((q-c).xy)/R; float e=smoothstep(1.15,.25,r+(n-.5)*1.5+(n2-.5)*.75); d+=e*3.4*exp(-ss*.030)*smoothstep(-.6,.1,s)*smoothstep(60.,34.,s); hot=exp(-ss*1.6)*e; }
  // cylinder cocks and plough: low rolling clouds either side
  float s2=7.9-q.z; if(s2>-.8&&s2<34.&&q.y<5.){ float a=max(s2,0.); float cx=1.75+a*.13+.35*sin(a*.6); vec3 w=vec3(q.x,q.y,q.z+uDist*.62); float n=fbm(w*1.25+vec3(0.,-uT*.8,0.)), n2=fbm(w*3.6+vec3(1.,-uT*1.9,2.)); float hy=.30+.26*pow(a,.62); vec2 e=vec2((abs(q.x)-cx)/(.42+.17*a),(q.y-hy*.8)/(hy*1.25)); float r=length(e); float g=smoothstep(1.15,.2,r+(n-.5)*1.9+(n2-.5)*.8); d+=g*1.5*(q.x<0.?smoothstep(3.,8.,a):1.)*smoothstep(-.8,.7,s2)*exp(-a*.055)*uLow*(1.-.93*smoothstep(1.2,2.8,a)*smoothstep(13.5,9.5,a)*smoothstep(2.6,1.9,abs(q.x))); }
  return d; }
`;
const AIR_U = () => ({ uLP: { value: V(), type: 'vec3' }, uLD: { value: V(0, 0, 1), type: 'vec3' }, uTP: { value: V(), type: 'vec3' }, uDist: { value: 0, type: 'float' }, uMoon: { value: V(), type: 'vec3' }, uLow: { value: 1, type: 'float' }, uEm: { value: V(), type: 'vec3' }, uEv: { value: V(0, .1, -1), type: 'vec3' }, uEk: { value: 1, type: 'float' }, uEs: { value: 1, type: 'float' }, uHz: { value: 1, type: 'float' }, uJ: { value: 0, type: 'float' } });
// The ember is drawn inside the air pass so steam behind it cannot hide it.
const EMBER = /* glsl */`
vec3 emberGlow(vec3 ro,vec3 rd){ vec3 a=uEm-ro; float te=dot(a,rd); if(te<0.) return vec3(0); float r2=(dot(a,a)-te*te)/(uEs*uEs); vec3 c=vec3(1.,.36,.09)*(exp(-r2*160.)*9.+exp(-sqrt(max(r2,0.))*9.)*.75)+vec3(1.,.82,.5)*exp(-r2*1500.)*70.;
  vec3 v=uEv; float b=dot(rd,v), cc=dot(v,v), d1=dot(rd,-a), e=dot(v,-a); float den=max(cc-b*b,1e-5); float s=clamp((b*d1-e)/den,0.,1.); vec3 w=uEm+v*s+vec3(sin(s*17.+uT*6.),cos(s*13.+uT*5.),0.)*.05*s-ro; float tw=dot(w,rd); float q2=max(dot(w,w)-tw*tw,0.); c+=vec3(1.,.34,.07)*exp(-q2/(uEs*uEs)*mix(2600.,500.,s))*7.*(1.-s)*(1.-s); return c*uEk; }
`;
const engineAir = `${STEAM} ${EMBER}
vec2 aabb(vec3 ro,vec3 rd,vec3 a,vec3 b){ vec3 i=1./rd; vec3 t0=(a-ro)*i,t1=(b-ro)*i; vec3 mn=min(t0,t1),mx=max(t0,t1); return vec2(max(max(mn.x,mn.y),mn.z),min(min(mx.x,mx.y),mx.z)); }
vec4 air(vec3 ro,vec3 rd,float tm,float j){ vec3 L=vec3(0); float T=1.; float te=dot(uEm-ro,rd), Te=1.; 
  // steam
  vec2 b=aabb(ro,rd,uTP+vec3(-9.,0.,-42.),uTP+vec3(9.,11.,8.8)); b.x=max(b.x,.02); b.y=min(b.y,tm); float mu=dot(rd,uMoon); float ph=.5+1.6*pow(max(mu,0.),6.);
  if(b.y>b.x){ const int N=24; for(int i=0;i<N;i++){ float a=(float(i)+j)/float(N); float t=mix(b.x,b.y,a); float dt=(b.y-b.x)/float(N); vec3 p=ro+rd*t; vec3 q=p-uTP; float h; float d=steam(q,h); if(d<.004) continue; if(t<te) Te=T; float h2; float sh=steam(q+uMoon*.55,h2)*.55+steam(q+uMoon*1.4,h2)*.8; float vis=exp(-sh*2.3);
      vec3 s=vec3(.34,.48,.80)*(.045+1.05*vis*ph); s+=vec3(.03,.17,.11)*(.15+.5*smoothstep(1.,8.,q.y))*(.3+.7*exp(-sh*.5)); vec3 l=p-uLP; float ll=dot(l,l); s+=vec3(1.,.72,.38)*1.5/(ll+.5)*(.4+smoothstep(-.4,1.,dot(l/sqrt(ll),uLD))*2.); vec3 f=q-vec3(0.,1.,-2.9); s+=vec3(1.,.34,.07)*1.3/(dot(f,f)*.8+.6); s+=vec3(1.,.35,.08)*h*7.; vec3 mk=vec3(abs(q.x)-1.12,q.y-1.62,q.z-7.7); s+=vec3(1.,.55,.2)*.22/(dot(mk,mk)+.1); vec3 e=p-uEm; s+=vec3(1.,.4,.1)*.10/(dot(e,e)+.04);
      float k=1.-exp(-d*dt); L+=T*s*k; T*=1.-k; if(t<te) Te=T; if(T<.01) break; } }
  if(te>0.&&te<tm+.3) L+=Te*emberGlow(ro,rd);
  // lamp beam and blowing snow haze
  { float tb=min(tm,70.); const int N=16; float T2=1.; for(int i=0;i<N;i++){ float a=(float(i)+j)/float(N); float t=tb*a*a; float dt=tb*2.*a/float(N); vec3 p=ro+rd*t; vec3 l=p-uLP; float ll=length(l); float c=dot(l/ll,uLD); float cone=smoothstep(.965,.999,c); cone*=cone; float n=.45+1.1*fbm(p*vec3(.8,.8,.5)+vec3(uT*2.,uT*1.,0.)); float d=.050*n; vec3 s=vec3(1.,.80,.50)*(cone*4.6/(1.+ll*ll*.022)+.30/(ll*ll+.25)); s+=vec3(.10,.17,.32)*.16*exp(-max(p.y,0.)*.35); L+=T*T2*s*d*dt; T2*=exp(-d*dt*.22); } T*=T2; }
  float hz=1.-exp(-min(tm,2600.)*.00055*uHz); vec3 hc=vec3(.030,.055,.110)+vec3(.30,.38,.52)*pow(max(mu,0.),14.)*.5; if(tm>5e3) hz=0.; L+=T*hc*hz; T*=1.-hz; return vec4(L,T); }`;

export default async function exterior(film, shot = 'engine') { return shot === 'window' ? windowShot(film) : engineShot(film); }

// ================================================================ 1. the engine
function engineShot(film) {
  const scene = new THREE.Scene(), M = trainMats(), T = trackMats(), B = new Builder(), F = new Builder(); const U = skyU(); const rnd = mulberry(21);
  U.uMoon.value.set(.34, .235, -.90).normalize(); U.uMoonR.value = .062; U.uAur.value = 1.9; U.uAS.value.set(1, 0, 0, .5);
  const dome = skyDome(U); scene.add(dome);
  // ground: ballast bed, shoulders, banks
  const gh = (x, z) => { const a = Math.abs(x); let y = -.20 + .045 * (fb2(x * 2.2, z * 1.1) - .47) * 2; if (a < .62) y += -.015 + .05 * (vn2(x * 3, z * 1.61) - .5); if (a > .82 && a < 1.5) y += .03 * Math.sin((a - .82) / .68 * Math.PI); y -= ss(1.5, 3.2, a) * .55; const rise = x > 0 ? ss(5.5, 24, x) * 3.2 + ss(24, 90, x) * 9 : ss(6, 20, -x) * 4.2 + ss(20, 90, -x) * 14; y += rise + ss(2, 9, a) * (fb2(x * .22 + 40, z * .16) - .45) * 1.6; return y; };
  const sm = snowMat(); const near = para((u, v) => { const s = 1 - 2 * u, x = Math.sign(s) * (Math.abs(s) * 5 + Math.abs(s) ** 3 * 27), z = lerp(12, -70, v ** 1.6); return [x, gh(x, z), z]; }, 360, 420), far = para((u, v) => { const s = (u - .5) * 2, x = -Math.sign(s) * (Math.abs(s) ** 2.2) * 260, z = lerp(60, -520, v ** 1.4); return [x, gh(x, z) - (Math.abs(x) < 31 && z < 11 && z > -69 ? .9 : 0), z]; }, 160, 200);
  for (const g of [near, far]) { if (g.attributes.normal.getY(999) < 0) { g.index.array.reverse(); g.computeVertexNormals(); } B.add(sm, g); }
  track(B, T, -300, 12); hoar(B, frostMat(), -9, 1.6, 15000);
  mountains(B, mountMat(), { a0: Math.PI * .9, a1: TAU * 1.05, r0: 900, r1: 3200, h: 430, y: -30, seed: 5 });
  // ballast stones and loose snow
  { const st = pmat({ name: 'stone', color: 0x4a4a50, rough: .85, H: `return .01*fbm(p*3.);`, S: `col*=.4+1.2*vSeed; float sn=smoothstep(.35,.6,WN.y*.6+(vn(vWp*30.)-.4)); col=mix(col,vec3(.64,.72,.85),sn);` }); const g = warp(new THREE.IcosahedronGeometry(1, 1), v => { const k = .72 + .5 * hsh(Math.round(v.x * 50), Math.round(v.y * 50 + v.z * 90)); v.multiplyScalar(k); }), L = [], C2 = []; for (let i = 0; i < 9000; i++) { const s = rnd() < .5 ? -1 : 1, a = rnd(), x = s * (rnd() < .45 ? rnd() * .62 : .9 + rnd() ** 1.5 * 1.7), z = 6 - rnd() ** 1.4 * 60; if (fb2(x * 2 + 9, z * .9) < .44) continue; const q = .012 + .030 * a * a; (i % 3 ? L : C2).push({ m: mtx([x, gh(x, z) + q * .25, z], [rnd() * 6, rnd() * 6, 0], [q, q * .75, q * 1.2]), seed: rnd() }); } B.instance(st, g, L); B.instance(sm, g, C2); }
  // forest walls either side
  const pm = pineMat(), hi = [pine(25, 23, 1), pine(23, 21, 2), pine(27, 24, 9)], lo = [pine(7, 9, 4), pine(8, 8, 5)]; const hiL = [[], [], []], loL = [[], []];
  for (let i = 0; i < 2600; i++) { const s = rnd() < .5 ? -1 : 1, x = s * (11 + rnd() ** 1.7 * 170), z = 25 - rnd() * 470; const d = Math.hypot(x - 2, z); const open = s > 0 ? ss(9, 60, -z) * 26 : 0; if (Math.abs(x) < 11 + open * .4 + rnd() * 5) continue; const h = 7 + rnd() * 9; const it = { m: mtx([x, gh(x, z) - .3, z], [(rnd() - .5) * .06, rnd() * TAU, (rnd() - .5) * .06], [h * (.85 + rnd() * .3), h, h * (.85 + rnd() * .3)]), seed: rnd() }; if (d < 60) hiL[i % 3].push(it); else loL[i % 2].push(it); }
  hi.forEach((g, i) => B.instance(pm, g, hiL[i])); lo.forEach((g, i) => B.instance(pm, g, loL[i]));
  B.build(scene);
  // the train
  const train = new THREE.Group(), E = engine(M); train.add(E.group, tender(M)); for (let i = 0; i < 2; i++) { const c = coach(M, i, { near: false }); c.position.set(0, COACH.floor, coachZ(i)); train.add(c); } scene.add(train);
  // light: moon rim, cool front fill, headlamp, firebox
  const moon = dirLight(scene, 0x9dbdff, 3.0, 26, 4096), amb = dirLight(scene, 0x74b0e0, .55, 20, 2048);
  const spot = new THREE.SpotLight(0xffd29a, 520, 90, .30, .85, 1.7); spot.castShadow = true; spot.shadow.mapSize.set(1024, 1024); spot.shadow.camera.near = .3; spot.shadow.camera.far = 60; spot.shadow.bias = -.001; spot.layers.enableAll(); train.add(spot, spot.target);
  const pool = new LampPool(scene, 2, { size: 512, far: 16, near: .1 }); const Lf = [pool.add(V(), 0xff5c1a, 52, .3), pool.add(V(), 0xff5c1a, 52, .3), pool.add(V(), 0xff9a48, 5, .05), pool.add(V(), 0xff9a48, 5, .05), pool.add(V(), 0xffc68a, 20, .1), pool.add(V(), 0xff7020, 7, .03)]; const Lo = [V(1.3, .75, -2.6), V(-1.3, .75, -2.6), V(1.12, 1.62, 7.75), V(-1.12, 1.62, 7.75), V(0, 4.1, 7.6), null];
  // two aimed fills for the engine's face, kept out of the pool so the firebox lamps stay well sampled: snow bounce (warm, low) and sky (cool, high left)
  const fills = [[0xffc890, 62, V(1.6, .5, 13), V(0, 1.9, 7.6), .42], [0x8fc0ff, 85, V(-4.2, 4.6, 13.2), V(-.1, 1.9, 7.4), .34]].map(([c, w, a, b, g]) => { const l = new THREE.SpotLight(c, w, 14, g, .8, 2); l.position.copy(a); l.target.position.copy(b); l.layers.enableAll(); train.add(l, l.target); return l; });
  const wind = V(-5.5, -2.6, 8); const LP = V(), LD = V(0, -.085, 1).normalize(); const su = { uLP: { value: LP, type: 'vec3' }, uLD: { value: LD, type: 'vec3' } };
  const s1 = snowfall(17000, V(26, 13, 30), { size: .017, wind, k: .95, lampK: 14, uniforms: su }), s2 = snowfall(2200, V(7, 5, 9), { size: .010, wind, k: .8, lampK: 10, uniforms: su }); scene.add(s1, s2);
  const ember = { pos: V(), set(p) { this.pos.copy(p); } }; const spk = sparks(420); scene.add(spk); const star = lampStar(2.6, 5); scene.add(star);
  const AU = AIR_U(); AU.uMoon.value = U.uMoon.value; AU.uLP.value = LP; AU.uLD.value = LD; AU.uEm.value = ember.pos; const air = { uniforms: AU, code: engineAir };
  const speed = 20, tPass = 4.52, front = 8.5;
  const zAt = t => -(tPass - t) * speed - front + 0; // the plough crosses the camera plane at tPass
  const world = { scene, air, t: 4.33, envPos: V(1.5, 1.4, -4), envK: .95, look: { exp: 0.525, giR: 3.2, giK: 1.1, thick: .5, ssr: 14, bloom: .13, con: 1.14, sat: 1.1, vig: .7, shad: [.90, .98, 1.16], high: [1.05, 1, .93], clamp: 7.5 },
    update(t, i, n, rr, c) { const z = zAt(t); train.position.z = z; E.set(z); trainU.uTZ.value = z; LP.set(0, E.lamp.y, z + E.lamp.z + .02); spot.position.copy(E.lamp); spot.target.position.copy(E.lamp).addScaledVector(LD, 20); AU.uTP.value.set(0, 0, z); AU.uDist.value = z; U.uJ.value = (i * .61803) % 1; if (world.look.as) U.uAS.value.set(...world.look.as); if (world.look.aur) U.uAur.value = world.look.aur;
      Lo.forEach((o, k) => o && Lf[k].pos.set(o.x, o.y, o.z + z)); ember.set(emberAt(t, z)); AU.uEv.value.set(-.55, .42, -1.5); Lf[5].pos.copy(ember.pos); spk.position.set(0, 4.4, z + 5.75); spk.material.uniforms.uD.value = t;
      aimDir(moon, U.uMoon.value, V(0, 1, z * .6 - 4), rr, .012); { const a = rr(4) * TAU, y = Math.sqrt(rr(5)) * .85 + .12, q = Math.sqrt(Math.max(0, 1 - y * y)); aimDir(amb, V(Math.cos(a) * q * .8 + .45, y, Math.sin(a) * q * .8 + .55).normalize(), V(0, 1.5, z), rr, 0); amb.color.setHSL(.40 + .19 * rr(7), .62, .62); }
      star.position.set(0, E.lamp.y, z + E.lamp.z + .06); for (const s of [s1, s2]) { const W = s.material.uniforms; W.uDt.value = 1 / 60 / n * 1.4; if (c) W.uLens.value.set(c.focus, c.aperture * 1.7 / Math.sqrt(n) * 2.2); } pool.update(i, rr, c || { pos: V(2, 1, 0) }); },
    camera: t => { const k = ss(2.6, 4.45, t); const shake = Math.exp(-Math.abs(t - 4.55) * 2.6) * .018; // starts almost touching the rail, then backs off as the engine arrives
      return { pos: V(lerp(1.05, 3.35, k) + shake * Math.sin(t * 71), lerp(.10, .40, k) + shake * Math.sin(t * 93), 3), target: V(lerp(.62, .95, k), lerp(1.2, 2.62, k), -6), fov: lerp(34, 46, k), roll: -.018, focus: Math.max(3, 3 - zAt(t) - front + .8), aperture: .0045, near: .05, far: 4000 }; } };
  const emberAt = (t, z) => V(2.75 + .2 * Math.sin(t * 3), 3.55 + .15 * Math.sin(t * 4.1), z + 8.4);
  return world;
}
function dirLight(scene, col, k, R, size) { const l = new THREE.DirectionalLight(col, k); l.castShadow = true; l.shadow.mapSize.set(size, size); Object.assign(l.shadow.camera, { left: -R, right: R, top: R, bottom: -R, near: 1, far: R * 8 }); l.shadow.bias = -.0004; l.shadow.normalBias = R / size * 2.5; l.layers.enableAll(); scene.add(l, l.target); l.userData.R = R; return l; }
function aimDir(l, dir, at, rr, spread) { const a = rr(9) * TAU, q = spread * Math.sqrt(rr(10)); l.target.position.copy(at); l.target.updateMatrixWorld(); l.position.copy(dir).add(V(Math.cos(a) * q, Math.sin(a) * q * .6, Math.sin(a) * q)).normalize().multiplyScalar(l.userData.R * 4).add(at); }
function sparks(n) { const m = glows([...Array(n)].map((_, i) => ({ p: [0, 0, 0], c: i % 5 ? 0xff6a1a : 0xffb050, s: .15, k: 30, seed: Math.random() })), { soft: .05, uniforms: { uD: { value: 0, type: 'float' } }, move: `float id=vC.w; float a=fract(uD*(.55+.5*h11(id*91.))+id*37.); float ag=a*1.5; vec3 v=vec3(h11(id*13.)-.5,h11(id*29.),h11(id*41.)-.5); c+=vec3(v.x*3.4+.9,2.6+v.y*4.6,v.z*2.2+1.2)*ag*(1.-.22*ag)+vec3(sin(ag*7.+id*50.)*.22,0.,cos(ag*6.+id*70.)*.2)*ag; c.z-=ag*ag*5.5+ag*2.2; c.x+=ag*ag*.45; s*=(.35+h11(id*7.)*1.1)*(1.-a*.55); vC.rgb*=pow(1.-a,1.3)*(.5+1.6*h11(id*3.));` }); return m; }
/** Lens glare on a lamp: soft halo, thin rays and a horizontal streak. */
function lampStar(size, k, c = 0xffc88c) { return glows([{ p: [0, 0, 0], c, s: size, k, seed: .3 }], { soft: .4, frag: `float an=atan(vU.y,vU.x); float ray=pow(abs(cos(an*3.+.35)),90.)+.6*pow(abs(cos(an*4.+1.1)),160.); col=vC.rgb*(exp(-r*r*260.)*2.6+exp(-r*9.)*.16+ray*exp(-r*5.5)*.20*(1.-r))+vec3(.55,.75,1.)*k9(vU)*.9; col*=(1.-r)*(1.-r)*1.4;`, decl: `float k9(vec2 u){ return exp(-abs(u.y)*150.)*exp(-abs(u.x)*3.2); }` }); }
// ================================================================ 2. in through the window
const windowAir = `${EMBER}
float noiseD(vec3 p){ return .4+1.2*fbm(p*vec3(.7,.9,.25)+vec3(uT*1.5,0.,uDist*.12)); }
vec4 air(vec3 ro,vec3 rd,float tm,float j){ vec3 L=vec3(0); float T=1.; float te=dot(uEm-ro,rd), Te=1.; float tb=min(tm,45.); const int N=18; float mu=dot(rd,uMoon);
  for(int i=0;i<N;i++){ float a=(float(i)+j)/float(N); float t=tb*a*a, dt=tb*2.*a/float(N); vec3 p=ro+rd*t; float inside=step(abs(p.x),1.72)*step(1.28,p.y)*step(p.y,4.7); float d=mix(.013*noiseD(p),.030,inside); if(t<te) Te=T;
    vec3 s=vec3(.07,.15,.36)*(.35+1.0*pow(max(mu,0.),6.))*(1.-inside); s+=vec3(.02,.12,.08)*(1.-inside)*.6;
    // light falling out of each window: a warm slab that spreads and fades away from the coach
    if(p.x>1.7){ float zz=mod(p.z-uTP.z+1.4+1.2,2.4)-1.2; float o=p.x-1.8; float wd=.62+.32*o; float wy=p.y-(1.28+1.72)+.22*o; float sl=smoothstep(wd+.12,wd-.12,abs(zz))*smoothstep(.72+.3*o,.55+.25*o,abs(wy)); float id=floor((p.z-uTP.z+2.6)/2.4); float op=exp(-pow((p.z-uTP.z-uOpen)/.9,2.)); s+=vec3(1.,.46,.13)*(sl*(2.3+7.*op)*smoothstep(26.,4.,t))/(1.+1.3*o*o); }
    s+=vec3(1.,.42,.12)*.42*inside; vec3 e=p-uEm; s+=vec3(1.,.36,.1)*.05/(dot(e,e)+.02);
    L+=T*s*d*dt; T*=exp(-d*dt*.6); }
  if(te>0.&&te<tm+.3) L+=Te*emberGlow(ro,rd); float hz=1.-exp(-min(tm,2600.)*.0009); if(tm>5e3) hz=0.; L+=T*vec3(.010,.024,.060)*hz; T*=1.-hz; return vec4(L,T); }`;
async function windowShot(film) {
  const scene = new THREE.Scene(), M = trainMats(), T = trackMats(), rnd = mulberry(33), OPEN = 4; const U = skyU();
  U.uMoon.value.set(.10, .225, -.96).normalize(); U.uMoonR.value = .062; U.uAur.value = 1.9; U.uSkyK.value = .85; U.uAS.value.set(.8, .4, 2.0, -.5); scene.add(skyDome(U)); const key = V(.62, .42, -.62).normalize();
  // the real dining car, seen from outside
  const din = await (await import('./dining.js')).default(film); const car = new THREE.Group(); car.position.set(0, COACH.floor, 0); const drop = [];
  for (const o of [...din.scene.children]) { if (o.isDirectionalLight || o === din.scene.children.find(c => c === o && false)) continue; if (o.isMesh && o.geometry.type === 'PlaneGeometry' && o.geometry.parameters.height === 6) continue; if (o.isMesh && o.geometry.type === 'PlaneGeometry' && o.geometry.parameters.height === 1.5) continue; if (o.isMesh && o.geometry.isInstancedBufferGeometry && o.geometry.instanceCount === 60) continue; if (o.isMesh && o.geometry.isInstancedBufferGeometry && o.geometry.instanceCount === 1) continue; if (o.type === 'Object3D') continue; car.add(o); }
  scene.add(car);
  const shell = new THREE.Group(); shell.add(coach(M, 0, { near: true, lit: false, open: OPEN, side: 1 })); shell.position.y = COACH.floor; scene.add(shell); const next = coach(M, 1, { near: false }); next.position.set(0, COACH.floor, -COACH.pitch); scene.add(next); const tn = tender(M); tn.position.z = -coachZ(0); scene.add(tn);
  const zo = COACH.Z0 - OPEN * COACH.BAY; // centre of the open window
  { const B = new Builder(), cu = sheerMat(); // curtain and lace pulled out by the wind
    // folds run along the stream; the travelling flap is added on the graphics card
    // one long sheer curtain streaming back along the coach; the flap itself is added on the graphics card
    B.add(cu, para((u, v) => { const L = 2.3 - .75 * v * v, top = COACH.floor + 2.26, h = lerp(1.0, .74, ss(0, .7, u)) * (1 - .10 * u); const y = top - v * h - .10 * u - .26 * u * u + .05 * Math.sin(u * 5.2 + v * 1.4); const dg = u * 6.5 + v * 2.6; const f = Math.sin(dg * 1.9 + v * 5.) * .045 + Math.sin(v * 15. - u * 4.) * .022 * (1 - .4 * u) + Math.sin(v * 31. - u * 7. + 1.) * .008; return [1.81 + .52 * Math.sin(Math.min(1, u * 1.15) * HP) * (1 - .25 * v) + f * (.35 + u), y, zo - .50 - u * L]; }, 160, 110), undefined, { seed: 1 }); B.build(scene); }
  // glass in the closed windows
  for (const s of [-1, 1]) for (let i = 0; i < COACH.N; i++) if (!(s === 1 && i === OPEN)) { const g = new THREE.Mesh(new THREE.ShapeGeometry(shape(archPts(1.46, 1.28, .42, 16, 0, 1.05))), PANE); g.position.set(s * 1.79, COACH.floor, COACH.Z0 - i * COACH.BAY); g.rotation.y = s * HP; g.layers.set(1); scene.add(g); }
  // ground, track and trees stream past; they repeat every STEP metres
  const STEP = 62, land = new THREE.Group(); scene.add(land); { const B = new Builder(), sm = snowMat({ S: `if(vWp.x>1.9){ float zz=mod(vWp.z+1.4+1.2,2.4)-1.2; float o=vWp.x-1.8; float w=.46+.07*o; float win=smoothstep(w+.14+.11*o,w-.06*o,abs(zz))*smoothstep(1.7,2.5,vWp.x)*exp(-max(o-.9,0.)*.55); emi+=vec3(1.,.33,.055)*win*(.55+.25*n)*step(vWp.z,1.); }` }); const per = z => Math.sin(z / STEP * TAU), gh = (x, z) => { const a = Math.abs(x); const cz = Math.cos(z / STEP * TAU) * 6 + 20, sz = per(z) * 6; let y = -.2 - ss(1.5, 3.4, a) * .5 + ss(5, 26, a) * 3.4 + ss(2, 7, a) * (fb2(x * .3 + cz * .5, sz * .5 + 9) - .45) * 1.3; if (a < 1.6) y += .03 * (fb2(x * 3 + cz, sz * 3) - .5); return y; };
    for (let k = -1; k < 2; k++) { const g = para((u, v) => { const s2 = (u - .5) * 2, x = -Math.sign(s2) * Math.abs(s2) ** 1.9 * 70, z = -v * STEP; return [x, gh(x, z), z]; }, 150, 130); if (g.attributes.normal.getY(999) < 0) { g.index.array.reverse(); g.computeVertexNormals(); } B.add(sm, g, mtx([0, 0, (k + .5) * STEP])); }
    track(B, T, -STEP * 1.5, STEP * 1.5); const pm = pineMat(), hi = [pine(22, 20, 1), pine(20, 19, 2), pine(24, 21, 3)]; const L = [[], [], []]; for (let i = 0; i < 150; i++) { const s = rnd() < .6 ? 1 : -1, x = s * (8.5 + rnd() ** 1.3 * 40), z = -rnd() * STEP, h = 6 + rnd() * 8; for (let k = -1; k < 2; k++) L[i % 3].push({ m: mtx([x, gh(x, z) - .3, z + (k + .5) * STEP], [0, rnd() * TAU, 0], [h * .95, h, h * .95]), seed: rnd() }); } hi.forEach((g, i) => B.instance(pm, g, L[i])); B.build(land); }
  { const B = new Builder(); mountains(B, mountMat(), { r0: 900, r1: 3200, h: 430, y: -30, seed: 5, nu: 300, nv: 44 }); B.build(scene); }
  const moon = dirLight(scene, 0x9dbdff, 2.6, 20, 4096), amb = dirLight(scene, 0x74b0e0, .5, 16, 2048);
  const V0 = 20, wind = V(-1.5, -2.2, -V0); // the train is still, the world moves back past it
  const s1 = snowfall(16000, V(18, 10, 30), { size: .013, wind, k: .8, lampK: 0 }), s2 = snowfall(1500, V(5, 4, 8), { size: .008, wind, k: 1, lampK: 0 }); scene.add(s1, s2);
  const AU = { ...AIR_U(), uOpen: { value: zo, type: 'float' } }; AU.uMoon.value = U.uMoon.value; const air = { uniforms: AU, code: windowAir }; const eL = new THREE.PointLight(0xff7a2a, 3, 6, 2); eL.layers.enableAll(); scene.add(eL);
  const spill = new THREE.SpotLight(0xffa050, 90, 9, .75, .9, 1.6); spill.layers.enableAll(); spill.position.set(.6, COACH.floor + 2.1, zo); spill.target.position.set(4.2, 0, zo - .4); scene.add(spill, spill.target);
  const world = { scene, air, t: 6.6, envPos: V(3.2, 2.4, zo + 3), envK: 1, look: { exp: 0.525, giR: 2.6, giK: 1.2, thick: .3, ssr: 9, bloom: .13, con: 1.12, sat: 1.1, vig: .75, shad: [.90, .97, 1.14], high: [1.05, 1, .94], clamp: 6.25 },
    update(t, i, n, rr, c) { land.position.z = -((t * V0) % STEP); AU.uDist.value = -t * V0 * 8; U.uJ.value = uSd.value = (i * .61803) % 1; trainU.uTZ.value = 0; const e = emberAt(t); AU.uEm.value.copy(e); AU.uEv.value.set(.42, .10, .95); eL.position.copy(e);
      const lc = c ? { pos: V(c.pos.x, c.pos.y - COACH.floor, zo) } : { pos: V(0, 1.4, zo) }; din.update(t, i, n, rr, lc); 
      aimDir(moon, key, V(1, 2, zo), rr, .012); { const a = rr(4) * TAU, y = Math.sqrt(rr(5)) * .85 + .12, q = Math.sqrt(1 - y * y); aimDir(amb, V(Math.abs(Math.cos(a)) * q + .35, y, Math.sin(a) * q + .2).normalize(), V(1, 2, zo), rr, 0); }
      for (const s of [s1, s2]) { const W = s.material.uniforms; W.uDt.value = 1 / 60 / n * 1.4; if (c) W.uLens.value.set(c.focus, c.aperture * 1.7 / Math.sqrt(n) * 2.2); } },
    camera: t => { const [pos, target] = cam(t); return { pos, target, fov: 56, roll: .07 * Math.sin(clamp((t - 5.5) / 2) * Math.PI), focus: Math.max(.9, pos.distanceTo(V(1.8, COACH.floor + 1.6, zo))), aperture: .0045, near: .05, far: 4000 }; } };
  const cam = keyed([[5.0, [3.1, 1.0, 14], [1.6, 2.2, 2]], [5.5, [3.4, 1.7, 6.5], [1.8, 2.5, -4]], [6.1, [3.75, 2.75, -2.6], [1.5, 2.75, -9.6]], [6.6, [3.62, 3.02, -7.0], [1.72, 2.74, -11.6]], [7.05, [1.95, 2.85, -10.35], [-.1, 2.62, -14.2]], [7.5, [-.2, 2.55, -12.6], [-.15, 2.45, -20]]]);
  const emberAt = t => { const k = ss(5.8, 7.3, t); return V(lerp(2.75, .4, k), COACH.floor + lerp(2.05, 1.62, k) + .05 * Math.sin(t * 9), lerp(zo + 1.6, zo - 1.4, k)); };
  return world;
}
const uSd = { value: 0, type: 'float' };
const FLAP = `{ float s=uv.x; float w=uT*15.; float k=s*.7+uv.y*.35; VP.x+=s*(.11*sin(k*8.5-w)+.035*sin(k*19.-w*1.7+uv.y*3.)); VP.y+=s*(.06*sin(k*7.-w*.8)+.02*sin(k*17.-w*1.4)); VN=normalize(VN-vec3(0.,0.,1.)*s*.55*cos(k*8.5-w)); }`;
const sheerMat = () => pmat({ name: 'sheer', color: 0xf6ecdc, rough: .85, double: true, transl: [1.25, 1.05, .75], vert: FLAP, uniforms: { uSd }, H: `return .0009*fbm(p*vec3(20.,60.,8.));`, S: `col*=.86+.2*fbm(P*vec3(6.,22.,3.));`, cut: `{ float a=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715)))+uSd); float fold=pow(1.-abs(dot(WN,VV)),1.4); if(a>.50+.55*fold) discard; }` });
/** Smooth camera path through timed keys [t, pos, target]. */
export function keyed(K) { const n = K.length; const h = (a, b, c, d, u) => { const u2 = u * u, u3 = u2 * u; return a * (2 * u3 - 3 * u2 + 1) + c * (u3 - 2 * u2 + u) + b * (-2 * u3 + 3 * u2) + d * (u3 - u2); }; return t => { let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++; const A = K[i], B = K[i + 1], P = K[Math.max(0, i - 1)], N = K[Math.min(n - 1, i + 2)], dt = B[0] - A[0], u = clamp((t - A[0]) / dt, -.2, 1.2); return [1, 2].map(k => V(...[0, 1, 2].map(j => { const m0 = (B[k][j] - P[k][j]) / Math.max(.001, B[0] - P[0]) * dt, m1 = (N[k][j] - A[k][j]) / Math.max(.001, N[0] - A[0]) * dt; return h(A[k][j], B[k][j], m0, m1, u); }))); }; }
const PANE = tmat({ double: true, vdecl: 'out vec3 vW; out vec3 vN; out vec3 vL;', vert: `vL=position; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w;`, decl: 'in vec3 vW; in vec3 vN; in vec3 vL;', frag: `vec3 N=normalize(vN), D=normalize(vW-cameraPosition); if(dot(N,D)>0.) N=-N; float c=abs(dot(D,N)); float F=.05+.95*pow(1.-c,5.); vec3 R=reflect(D,N); vec3 e=min(textureLod(uCube,vec3(-R.x,R.yz),1.).rgb,vec3(3.)); float ed=max(smoothstep(.40,.73,abs(vL.x)),max(smoothstep(1.40,1.05,vL.y),smoothstep(1.95,2.33,vL.y))); float n=fbm(vec3(vW.zy*14.,1.)), n2=vn(vec3(vW.zy*90.,2.)); float fr=smoothstep(.52,.80,n*.65+ed*.52+n2*.12); O=vec4(e*F*.8+vec3(.42,.56,.80)*.075*fr,clamp(fr*.62+F*.8,0.,1.)); ` });
