// WHAT STANDS BESIDE THE ROAD and rushes past the lens: old stone lanterns with a light in them (no letters), and silver grass whose plumes burn gold against the low sun.
// Built by gates.js. The places come from site/assets/road/side.json, written by tools/road/side.mjs, which rides the film with the real camera and throws out everything that would stand between lens and rider.
import * as T from 'three'
import * as K from './track.js'
import {mat} from './core.js'
import {pn,rng,Buf,rockMat,Along,placed} from './road.js'
import {landY} from './land.js'
import {REAL} from './look.js'
import {WIND} from './flowers.js'
const mix = K.mix, sm = K.sm, PI = Math.PI
// ---- lantern: rows [height, radius, how hexagonal 0..1, lift of the corners], turned round the axis. aI = seed, moss, tone (rockMat)
function turnHex(B,rows,na,seed,rough=1) {
  const st = B.n; rows.forEach(([y,r,hx=0,lift=0],j) => { for (let i = 0;i <= na;i++) { const a = i/na*2*PI, h = ((a+PI/6)%(PI/3))-PI/6, k = mix(1, Math.cos(PI/6)/Math.cos(PI/6-Math.abs(h)), hx), c = Math.max(0, 1-Math.abs(h)/.30)*hx, X = Math.cos(a), Z = -Math.sin(a), R = r*k, n = pn(X*R*9+seed, y*9, Z*R*9), m = pn(X*R*31+seed, y*31, Z*R*31), e = Math.max(0, pn(X*R*14+seed*3, y*14, Z*R*14)-.25)*.030*Math.min(1, r*6)
    const d = Math.max(0, R+(n*.0045+m*.0022-e)*rough*Math.min(1, r*8)); B.p.push(X*d, y+lift*c*c+n*.003*rough, Z*d); B.uv.push(i/na, y); B.n++ } })
  for (let j = 0;j < rows.length-1;j++) for (let i = 0;i < na;i++) { const a = st+j*(na+1)+i, b = a+na+1; B.i.push(a, a+1, b+1, a, b+1, b) }
}
const FOOT = [[-.45,.35,1],[.02,.35,1],[.09,.345,1],[.118,.325,1],[.124,.27,.8],[.15,.262,.3],[.185,.235,0],[.212,.175,0],[.222,.128,0],[.30,.117,0],[.46,.110,0],[.60,.108,0],[.612,.128,0],[.635,.136,0],[.66,.128,0],[.672,.108,0],[.86,.108,0],[1.00,.114,0],[1.03,.135,0],[1.06,.20,.4],[1.095,.272,1],[1.11,.285,1],[1.17,.287,1],[1.186,.272,1],[1.192,.20,1],[1.222,.196,1],[1.228,.172,1],[1.230,.0,1]]
const HEAD = [[1.462,.0,1],[1.462,.170,1],[1.468,.196,1],[1.500,.200,1],[1.506,.215,1],[1.500,.385,1,.060],[1.512,.420,1,.092],[1.546,.424,1,.100],[1.566,.400,1,.082],[1.592,.325,1,.040],[1.632,.232,1,.014],[1.676,.158,1],[1.704,.118,.7],[1.712,.082,0],[1.728,.066,0],[1.742,.088,0],[1.766,.108,0],[1.796,.112,0],[1.830,.094,0],[1.866,.055,0],[1.902,.012,0],[1.906,.0,0]]
const fine = (rows,n) => n < 2 ? rows : rows.flatMap((r,i) => { const q = rows[i+1]; if (!q || Math.abs(q[0]-r[0]) < .09 && Math.abs(q[1]-r[1]) < .09) return [r]; const o = []; for (let k = 0;k < n;k++) o.push([0,1,2,3].map(c => mix(r[c] ?? 0, q[c] ?? 0, k/n))); return o })
function lantern(hi,seed) { const B = new Buf, na = hi ? 54 : 18
  turnHex(B, fine(FOOT, hi ? 4 : 1), na, seed); turnHex(B, fine(HEAD, hi ? 4 : 1), na, seed+5)
  for (let k = 0;k < 6;k++) { const a = k*PI/3, X = Math.cos(a), Z = -Math.sin(a), w = .036, d = .030, r = .140, n = hi ? 5 : 1, st = B.n; for (let j = 0;j <= n;j++) for (const [u,v] of [[-w,-d],[w,-d],[w,d],[-w,d],[-w,-d]]) { const y = mix(1.226, 1.466, j/n), m = 1+.10*pn(j*1.7+k, seed, u*30); B.p.push(X*(r+v*m)-Z*u*m, y, Z*(r+v*m)+X*u*m); B.uv.push(u, y); B.n++ } for (let j = 0;j < n;j++) for (let i = 0;i < 4;i++) { const p = st+j*5+i, q = p+5; B.i.push(p, q, q+1, p, q+1, p+1) } }   // six posts round the light
  return B.mesh() }
function lamp() { const B = new Buf; turnHex(B, [[1.232,.112,1],[1.34,.114,1],[1.46,.112,1]], 24, 1, 0); return B.mesh() }
// ---- silver grass: thin stems with a plume that hangs to one side, long arched blades. aC: r = 0 blade .. 1 plume, g random, b foot .. tip, a how much it moves
function grass(seed,hi) {
  const R = rng(seed), B = new Buf, rib = (P,wd,kind,rnd,t0,t1,y1) => { const st = B.n, n = P.length; for (let i = 0;i < n;i++) { const p = P[i], a = P[Math.max(0, i-1)], b = P[Math.min(n-1, i+1)], f = i/(n-1); let x = -(b[2]-a[2])+wd.a*.6*(b[1]-a[1]), z = (b[0]-a[0])+wd.b*.6*(b[1]-a[1]); const l = Math.hypot(x, z) || 1, w = wd.w*(wd.f ? wd.f(f) : 1-f*.9); x = x/l*w; z = z/l*w; const t = mix(t0, t1, f), m = Math.min(1, (Math.max(0, p[1])/y1)**1.6)
      for (const s of [-1, 1]) { B.p.push(p[0]+x*s, p[1], p[2]+z*s); B.uv.push(s*.5+.5, f); B.c.push(kind*255, rnd*255, t*255, m*255); B.n++ } } for (let i = 0;i < n-1;i++) { const q = st+i*2; B.i.push(q, q+1, q+3, q, q+3, q+2) } }
  const arc = (x,z,a,len,lean,bend,n) => { const P = []; let px = x, py = -.05, pz = z, th = lean; for (let i = 0;i <= n;i++) { P.push([px, py, pz]); const d = len/n; px += Math.cos(a)*Math.sin(th)*d; pz += Math.sin(a)*Math.sin(th)*d; py += Math.cos(th)*d; th += bend/n*(.4+1.2*i/n) } return P }
  const ns = hi ? 13 : 9, nb = hi ? 30 : 12, W = hi ? 1 : 2.2
  for (let k = 0;k < nb;k++) { const a = R()*6.283, r = .11*Math.sqrt(R()), c = R(); rib(arc(Math.cos(a)*r, Math.sin(a)*r, a+(R()-.5), .45+.55*R(), .10+.35*R(), 1.0+1.5*R(), hi ? 7 : 4), {w:.0052*W, a:c-.5, b:R()-.5, f:f => Math.min(1, .5+f*2)*(1-f**3)}, 0, c, 0, 1, 1.2) }
  for (let k = 0;k < ns;k++) { const a = R()*6.283, r = .09*Math.sqrt(R()), len = .78+.50*R(), c = R(), S = arc(Math.cos(a)*r, Math.sin(a)*r, a, len, .05+.24*R(), .25+.35*R(), hi ? 8 : 4); rib(S, {w:.0024*W, a:.5, b:.5, f:() => 1}, .25, c, .2, 1, 1.2)
    const q = S.at(-1), b = S.at(-2), up = [q[0]-b[0], q[1]-b[1], q[2]-b[2]], l = Math.hypot(...up), hang = .35+.5*R(), nh = hi ? 15 : 6, L = .17+.10*R()
    for (let i = 0;i < nh;i++) { const f = i/nh, g = a+(i*2.4)+R(), o = -.10*f, x = q[0]+up[0]/l*o, y = q[1]+up[1]/l*o, z = q[2]+up[2]/l*o, P = []; let th = .25+.5*R(), X = x, Y = y, Z = z; const le = L*(.65+.5*R())*(1-.35*f), m = hi ? 5 : 3, cx = Math.cos(a)*hang+Math.cos(g)*.55, cz = Math.sin(a)*hang+Math.sin(g)*.55; for (let j = 0;j <= m;j++) { P.push([X, Y, Z]); const d = le/m; X += cx*Math.sin(th)*d; Z += cz*Math.sin(th)*d; Y += Math.cos(th)*d; th += .32+.15*R() } rib(P, {w:.0044*W, a:Math.cos(g), b:Math.sin(g), f:f => .35+.9*Math.sin(Math.min(1, f*1.15)*2.6)}, 1, c*.6+.4*R(), .1, 1, 1.2) } }
  return B.mesh()
}
// every place that could be taken, before the camera has been asked: [kind 0 lantern 1 grass, s, t, u, turn, size, a, b]
export function places() {
  const R = rng(4711), o = [], lie = (s,t) => { const p = K.at(s, t); return landY(p.x, p.z)-p.y }
  const near = s => Math.min(...K.GATES.map(g => Math.abs(g.s-s)))
  // lanterns: only two between the wide gates of the slope (at most 3 things a second may pass the edge of the picture there), then along ridge and pillar, now left, now right
  for (const [s,sd] of [[43.4,-1],[59.9,1],[77.0,-1],[86.8,1],[97.5,1],[110.0,1],[127.0,-1],[136.0,-1],[150.5,-1],[163.0,1],[174.0,1],[252.5,-1],[255.0,1],[265.5,1],[273.5,-1]]) { const w = K.at(s).w, t = sd*(w+(s < 66 ? .30 : .42)); o.push([0, s, t, Math.max(-.30, lie(s, t)-.02), R()*6.283, .92+.16*R(), R(), R()]) }
  for (const [a,b] of [[24,184],[249,283]]) for (const sd of [-1, 1]) for (let s = a;s < b;s += .30+.25*R()) { const c = pn(s*.13+sd*9, 4.4+sd)*.9+pn(s*.45, sd*3.1)*.5, hill = 1-sm(58, 74, s); if (c < .10+.25*hill) continue; const t = sd*(K.at(s).w+.30+.25*hill+1.55*R()**1.4), u = lie(s, t); if (sd < 0 && s > 76 && s < 127) continue; if (s < 76 && K.GATES.some(g => s > g.s-2.6 && s < g.s+1.2)) continue; if (u < -.9 || u > .6 || near(s) < .75) continue; o.push([1, s, t, u-.03, R()*6.283, (.62+.42*R())*(.85+.4*Math.min(1, c)), R(), R()]) }
  return o
}
export async function build(ctx,{shroud=null}={}) {
  const L = (await fetch('./assets/road/side.json').then(r => r.json()).catch(() => places())).filter(o => !(o[0] && o[2] < 0 && o[1] > 76 && o[1] < 127)), group = new T.Group, all = [], row = []
  const items = (k,f) => L.filter(o => o[0] === k).map((o,i) => ({k:f(o, i), s:o[1], m:placed(o[1], o[2], o[3], o[4], k ? 0 : (o[6]-.5)*.07, k ? 0 : (o[7]-.5)*.07, o[5], o[5], o[5]), a:[o[6], k ? o[7] : .42+.30*o[7], k ? 0 : .35+.4*o[7], 0]})).sort((a,b) => a.s-b.s)
  const shapes = [1,2].map(i => ({hi:lantern(1, i*7.3), lo:lantern(0, i*7.3)})), glow = {hi:lamp()}, tuft = [11,12,13,14].map(i => ({hi:grass(i, 1), lo:grass(i, 0)}))
  const Me = o => mat({name:'lamp', shroud:o, frag:'float g=n3(vO*vec3(22.,9.,22.)+vI.x*9.);float f=.86+.14*sin(uT*7.+vI.x*40.)*sin(uT*11.3+vI.x*17.);alb=vec3(.88,.30,.075)*(.75+.4*g);emi=2.6*f*(.45+.75*exp(-pow((vO.y-1.315)*11.,2.)));ro=.9;'})
  const Mg = mat({name:'plume', color:true, side:T.DoubleSide, vdecl:WIND, wvert:'{vec3 dw=sway(w,vC.w)*2.6+quiver(w,vC.y,vC.w)*1.6;w+=dw;wp+=dw;}', frag:`float pl=smoothstep(.5,.9,vC.r),st=step(.1,vC.r)*(1.-pl),tip=vC.b,g=fract(vC.g*7.3+vI.x);
vec3 leaf=mix(vec3(.060,.072,.016),vec3(.235,.175,.062),sat(tip*.75+g*.5-.15));leaf=mix(leaf,vec3(.24,.16,.07),st*.8);vec3 plu=mix(vec3(.40,.28,.185),vec3(.61,.50,.385),sat(tip*.6+g*.5));
alb=mix(leaf,plu,pl);tr=mix(alb*vec3(1.05,.95,.38),plu*vec3(1.05,.84,.62),pl);ro=.78;ao=mix(.30,1.,smoothstep(.0,.42,vO.y));${REAL ? 'float g2=fract(vC.g*17.1+vI.x*5.3);vec3 bl=mix(mix(vec3(.050,.058,.022),vec3(.090,.098,.040),g2),mix(vec3(.300,.240,.140),vec3(.190,.140,.085),g2),smoothstep(.25,.75,tip*.5+g*.75))*mix(.35,1.,smoothstep(.0,.45,tip));alb=mix(bl,mix(vec3(.300,.235,.170),vec3(.470,.405,.325),sat(tip*.6+g*.5)),pl);tr=mix(bl*vec3(.34,.30,.16),alb*vec3(.50,.43,.34),pl);ro=.88;' : ''}`})
  const S1 = await rockMat(ctx, {shroud}), S2 = await rockMat(ctx), I0 = items(0, (o,i) => i%2), I1 = items(1, o => o[6]*4|0), cut = 66
  all.push(new Along(tuft, I1, Mg, {near:20, far:96, name:'plume', casc:[7, 2]}))
  for (const [f,m,e] of [[o => o.s < cut, S1, Me(shroud)], [o => o.s >= cut, S2, Me(null)]]) { all.push(new Along(shapes, I0.filter(f), m, {near:22, far:110, name:'lantern', casc:[7, 7]}), new Along([glow], I0.filter(f).map(o => ({...o, k:0})), e, {near:110, name:'lamp', casc:[0, 0]})); if (f({s:0})) row.push(m, e) }
  for (const a of all) group.add(a.group)
  for (const a of all) a.group.traverse(m => { if (m.isMesh && m.name.startsWith('lamp')) m.userData.noShadow = true })
  return {group, row, see(s) { for (const a of all) a.see(s) }, count:L.length}
}
