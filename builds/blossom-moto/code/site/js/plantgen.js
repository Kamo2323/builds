// SHAPES OF ALL SMALL PLANTS, grown by rules in code (no downloads): grass, seed stalks, moss, ferns, bushes, hanging shrubs, ivy, roots, mountain pines. Only numbers in, BufferGeometry out. Used by plants.js.
// Vertex colour aC: r = how far out / along the leaf (0 base or inside .. 1 tip or outside), g = random per leaf, b = kind (see KIND), a = how much it bends in the wind.
// Growing takes 1.5 s. In the played game a worker does it from the first moment on (this same file, started by ui_load.js), while the stones are still being laid; the list of wishes is assets/plants/shapes.json. In the film, or if the worker fails or a wish is not on the list, it grows here. The numbers are the same either way.
const WORKER = typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope, T = WORKER ? null : await import('three')   // a worker has no import map, and needs no three.js: it sends bare numbers
export const KIND = {blade:0, straw:.2, leaf:.4, needle:.6, wood:1, flower:.8}
export const rng = a => () => { a |= 0; a = a+0x6D2B79F5|0; let t = Math.imul(a^a>>>15, 1|a); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 }
const TAU = Math.PI*2, {sin,cos,sqrt,abs,min,max,pow,PI} = Math
const add = (a,b,k=1) => [a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k], dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
const nrm = a => { const l = Math.hypot(...a) || 1; return [a[0]/l, a[1]/l, a[2]/l] }, mixv = (a,b,k) => [a[0]+(b[0]-a[0])*k, a[1]+(b[1]-a[1])*k, a[2]+(b[2]-a[2])*k]
const rot = (v,k,a) => { const c = cos(a), s = sin(a), d = dot(k, v)*(1-c), x = cross(k, v); return [v[0]*c+x[0]*s+k[0]*d, v[1]*c+x[1]*s+k[1]*d, v[2]*c+x[2]*s+k[2]*d] }
const side = d => nrm(abs(d[1]) > .95 ? cross(d, [1,0,0]) : cross(d, [0,1,0]))
const solid = (p,n,c,i) => { const g = new T.BufferGeometry; g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(n, 3)); g.setAttribute('aC', new T.BufferAttribute(c, 4, true)); g.setIndex(new T.BufferAttribute(i, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g }
export class Geo {
  constructor() { this.p = []; this.n = []; this.c = []; this.i = []; this.k = 0 }
  v(p,n,r,g,b,a) { this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]); this.c.push(min(1, max(0, r))*255, g*255, b*255, min(1, max(0, a))*255); return this.k++ }
  t(a,b,c) { this.i.push(a, b, c) }
  get tris() { return this.i.length/3 }
  done() { if (WORKER) return {p:new Float32Array(this.p), n:new Float32Array(this.n), c:new Uint8Array(this.c), i:this.k < 65536 ? new Uint16Array(this.i) : new Uint32Array(this.i)}; return solid(new Float32Array(this.p), new Float32Array(this.n), new Uint8Array(this.c), this.k < 65536 ? new Uint16Array(this.i) : new Uint32Array(this.i)) }
  // a long leaf: starts at p in direction d, sinks by `droop` (rad over its length), turns by `twist`; w = greatest width, vee = folded along the middle
  blade(p,d,L,w,{seg=5,droop=1,twist=0,vee=0,kind=0,rnd=.5,flex=1,up=.35,out=[0,1,0],prof=0,r0=0,r1=1}={}) {
    let s = side(d), q = p, t = d; const row = []; const ax0 = nrm(cross([0,1,0], abs(d[1]) > .985 ? [d[0]+.15, d[1], d[2]+.1] : d))
    for (let k = 0;k <= seg;k++) {
      const f = k/seg, wd = w*(prof ? (f < .75 ? .55+.45*f/.75 : 1-(f-.75)/.25) : pow(sin(PI*min(1, .22+.78*f)), .8)*(f > .98 ? 0 : 1)), ss = rot(s, t, twist*f), n0 = nrm(cross(ss, t)), n = nrm(mixv(n0[1] < 0 && !vee ? [-n0[0],-n0[1],-n0[2]] : n0, out, up)), c = r0+(r1-r0)*f, a = flex*f*sqrt(f)
      if (k === seg) row.push([this.v(q, n, c, rnd, kind, a)])
      else if (vee) row.push([this.v(add(q, ss, -wd/2), nrm(add(n, ss, -.35)), c, rnd, kind, a), this.v(add(q, n0, -vee*wd), n, c, rnd, kind, a), this.v(add(q, ss, wd/2), nrm(add(n, ss, .35)), c, rnd, kind, a)])
      else row.push([this.v(add(q, ss, -wd/2), nrm(add(n, ss, -.3)), c, rnd, kind, a), this.v(add(q, ss, wd/2), nrm(add(n, ss, .3)), c, rnd, kind, a)])
      const an = -droop/seg*(.45+1.1*f), t1 = nrm(rot(t, ax0, an)); s = nrm(rot(s, ax0, an)); q = add(q, nrm(mixv(t, t1, .5)), L/seg); t = t1
    }
    for (let k = 0;k < seg;k++) { const a = row[k], b = row[k+1]; if (b.length === 1) for (let j = 0;j+1 < a.length;j++) this.t(a[j], a[j+1], b[0]); else for (let j = 0;j+1 < a.length;j++) { this.t(a[j], a[j+1], b[j]); this.t(b[j], a[j+1], b[j+1]) } }
    return q
  }
  // a broad leaf with a fold in the middle: 4 triangles (or 2). d = direction of the leaf, n = its upper side
  leaf(p,d,n,L,w,{rnd=.5,r=1,flex=.5,fold=.25,curl=.2,kind=KIND.leaf,out=null,k=0,low=false}={}) {
    const s = nrm(cross(d, n)), nn = nrm(cross(s, d)), m = add(add(p, d, L*.48), nn, -fold*w*.5), e = add(add(p, d, L), nn, -curl*L), o = out ? nrm(mixv(nn, out, k)) : nn, b = this.v(p, o, r*.7, rnd, kind, flex*.8)
    const l = this.v(add(add(p, d, L*.45), s, -w/2), nrm(add(o, s, -.45)), r, rnd, kind, flex), q = this.v(add(add(p, d, L*.45), s, w/2), nrm(add(o, s, .45)), r, rnd, kind, flex), t = this.v(e, nrm(add(o, d, .4)), r, rnd, kind, flex)
    if (low) { this.t(b, q, l); this.t(l, q, t); return }
    const c = this.v(m, o, r*.85, rnd, kind, flex*.9); this.t(b, c, l); this.t(l, c, t); this.t(b, q, c); this.t(c, q, t)
  }
  // a branch along points, radius from r0 to r1; knob = gnarled
  tube(P,R,{sides=6,rnd=.5,flex=0,knob=0,seed=0,cap=true}={}) {
    const m = P.length, rows = []; let u = null
    for (let k = 0;k < m;k++) {
      const d = nrm(add(P[min(m-1, k+1)], P[max(0, k-1)], -1)); u = u ? nrm(add(u, d, -dot(u, d))) : side(d); const w = cross(d, u), row = []
      for (let j = 0;j < sides;j++) { const a = j/sides*TAU, kn = 1+knob*(sin(a*2+k*.9+seed)*.5+sin(a*3-k*1.7+seed*3)*.35+sin(k*2.3+seed*7)*.3), n = add([u[0]*cos(a), u[1]*cos(a), u[2]*cos(a)], w, sin(a)); row.push(this.v(add(P[k], n, R[k]*kn), n, k/(m-1), rnd, 1, flex*k/(m-1))) }
      rows.push(row)
    }
    for (let k = 0;k+1 < m;k++) for (let j = 0;j < sides;j++) { const a = rows[k][j], b = rows[k][(j+1)%sides], c = rows[k+1][j], d = rows[k+1][(j+1)%sides]; this.t(a, b, c); this.t(c, b, d) }
    if (cap) { const e = this.v(P[m-1], nrm(add(P[m-1], P[m-2], -1)), 1, rnd, 1, flex), r = rows[m-1]; for (let j = 0;j < sides;j++) this.t(r[j], r[(j+1)%sides], e) }
  }
}
// ---- grass. Unit: metres
function tuft_(seed,{n=40,r=.05,len=[.12,.3],w=.0045,seg=5,lean=.55,droop=1.5,vee=0,straw=.12,stalks=0,stalkL=[.3,.5],clump=1}={}) {
  const g = new Geo, R = rng(seed), K = []; for (let k = 0;k < clump;k++) { const a = R()*TAU, d = r*(clump > 1 ? 1.3*sqrt(R()) : 0); K.push([cos(a)*d, sin(a)*d, .7+.6*R()]) }
  for (let k = 0;k < n;k++) {
    const c = K[k%clump], a = R()*TAU, d = r*.7*sqrt(R()), p = [c[0]+cos(a)*d, -.015, c[1]+sin(a)*d], az = a+(R()-.5)*1.6, L = (len[0]+(len[1]-len[0])*pow(R(), 1.3))*c[2], th = lean*(.15+.85*R())*(.4+.8*d/r), D = [sin(th)*cos(az), cos(th), sin(th)*sin(az)], dead = R() < straw
    g.blade(p, D, L*(dead ? .9 : 1), w*(.7+.6*R()), {seg, droop:droop*(.35+.9*R())*(dead ? 1.35 : 1), twist:(R()-.5)*2.4, vee, kind:dead ? KIND.straw : 0, rnd:R(), flex:L, out:nrm([cos(az)*.5, 1, sin(az)*.5])})
  }
  for (let k = 0;k < stalks;k++) stalk(g, R, [(R()-.5)*r*1.6, -.01, (R()-.5)*r*1.6], stalkL[0]+(stalkL[1]-stalkL[0])*R(), seg > 3)
  return g.done()
}
function stalk(g,R,p,L,fine) {   // a stem with a loose ear on top that catches the light
  const az = R()*TAU, th = .08+.25*R(), D = [sin(th)*cos(az), cos(th), sin(th)*sin(az)], P = [], rn = R(); let q = p, d = D; const m = fine ? 6 : 3, dr = (.25+.6*R())/m
  for (let k = 0;k <= m;k++) { P.push(q); q = add(q, d, L/m); d = nrm([d[0]+cos(az)*dr*k*.5, d[1]-dr*.25*k, d[2]+sin(az)*dr*k*.5]) }
  const w = .0016, s = side(D); let a0, b0
  P.forEach((q,k) => { const f = k/m, a = g.v(add(q, s, -w*(1-.6*f)), nrm([D[0], .6, D[2]]), f, rn, KIND.straw, L*f), b = g.v(add(q, s, w*(1-.6*f)), nrm([D[0], .6, D[2]]), f, rn, KIND.straw, L*f); if (k) { g.t(a0, b0, a); g.t(a, b0, b) } a0 = a; b0 = b })
  const N = fine ? 26 : 9
  for (let k = 0;k < N;k++) { const f = .62+.38*k/N, x = f*m, i = min(m-1, x|0), b = mixv(P[i], P[i+1], x-i), e = nrm(add(P[i+1], P[i], -1)), a = k*2.4+R(), u = side(e), v = cross(e, u), o = add([u[0]*cos(a), u[1]*cos(a), u[2]*cos(a)], v, sin(a)), dd = nrm(add(e, o, .55+.5*R())); g.leaf(add(b, o, .003), dd, o, (fine ? .014 : .024)*(1.1-.5*(k/N)), (fine ? .0042 : .008), {rnd:R(), r:1, flex:L*f, kind:KIND.straw, low:true}) }
}
// ---- small wild flowers: a rosette of leaves, thin stems, five petals each
function posy_(seed,{stems=9,L=[.05,.13],size=.011,leaves=11,low=false}={}) {
  const g = new Geo, R = rng(seed)
  for (let k = 0;k < leaves;k++) { const a = k*2.4+R(), th = .7+.6*R(), d = [Math.sin(th)*cos(a), cos(th), Math.sin(th)*sin(a)]; g.leaf([cos(a)*.008, 0, sin(a)*.008], d, nrm([-cos(a)*.5, 1, -sin(a)*.5]), .035+.03*R(), .018+.012*R(), {rnd:R()*.7, r:.5+.4*R(), flex:.03, curl:.3, low}) }
  for (let k = 0;k < stems;k++) {
    const a = R()*TAU, th = .15+.5*R(), l = L[0]+(L[1]-L[0])*R(), e = g.blade([(R()-.5)*.03, 0, (R()-.5)*.03], [sin(th)*cos(a), cos(th), sin(th)*sin(a)], l, .0016, {seg:low ? 2 : 4, droop:.5, kind:0, rnd:.2, flex:l, prof:1}), ax = nrm([cos(a)*(.4+.5*R()), .8, sin(a)*(.4+.5*R())]), u = side(ax), v = cross(ax, u), rn = R(), S = size*(.75+.5*R()), f = .10+l*.3
    for (let j = 0;j < 5;j++) { const c = j/5*TAU+rn, o = add([u[0]*cos(c), u[1]*cos(c), u[2]*cos(c)], v, sin(c)); g.leaf(e, nrm(add(o, ax, .35)), nrm(add(ax, o, -.3)), S*(.9+.2*R()), S*.8, {rnd:rn, r:1, flex:f, fold:-.12, curl:-.05, kind:KIND.flower, low}) }
  }
  return g.done()
}
// ---- moss: a round cushion of radius 1. `shells` thin skins one above the other, the shader cuts them into thousands of little shoots (cells per radius: cells); n = single shoots that break the outline
function cushion_(seed,{n=110,h=.42,sh=.17,sw=.03,rings=4,sides=10,shells=9,cells=22}={}) {
  const g = new Geo, R = rng(seed), ph = [R()*TAU, R()*TAU, R()*TAU], rad = a => 1+.16*sin(a*2+ph[0])+.12*sin(a*3+ph[1])+.07*sin(a*5+ph[2]), lump = (x,z) => .13*sin(x*4.1+ph[0])*sin(z*3.7+ph[1])
  const at = (f,a) => { const r = f*rad(a), x = cos(a)*r, z = sin(a)*r, y = h*(1.12*sqrt(max(0, 1-f*f*.97))-.17)+lump(x, z)*(1-f*f); return [x, y, z] }, no = (f,a) => { const e = .04, p = at(f, a), u = add(at(min(1, f+e), a), at(max(0, f-e), a), -1), v = add(at(f, a+e/max(f, .1)), at(f, a-e/max(f, .1)), -1), q = nrm(cross(v, u)); return f < .02 ? [0,1,0] : nrm(add(q[1] < 0 ? [-q[0],-q[1],-q[2]] : q, [cos(a)*f*.3, .1, sin(a)*f*.3])) }
  for (let S = 0;S < shells;S++) {
    const e = S/Math.max(1, shells-1), o = e*sh, top = g.v(add(at(0, 0), [0,1,0], o), [0,1,0], e, cells/40, 0, 0), rows = []
    for (let i = 1;i <= rings;i++) { const f = sin(i/rings*PI/2), row = []; for (let j = 0;j < sides;j++) { const a = (j+(i%2)*.5)/sides*TAU, q = no(f, a); row.push(g.v(add(at(f, a), q, o*(1-.25*f)), q, e, cells/40, 0, f)) } rows.push(row) }
    for (let j = 0;j < sides;j++) g.t(top, rows[0][(j+1)%sides], rows[0][j])
    for (let i = 0;i+1 < rings;i++) for (let j = 0;j < sides;j++) { const o = i%2 ? 0 : 1, a = rows[i][j], b = rows[i][(j+1)%sides], c = rows[i+1][j], d = rows[i+1][(j+1)%sides]; if (o) { g.t(a, b, d); g.t(a, d, c) } else { g.t(a, b, c); g.t(b, d, c) } }
  }
  for (let k = 0;k < n;k++) {
    const f = pow((k+.5)/n, .42)*.99, a = k*2.39996+R()*.7, nn = no(f, a), p = add(at(f, a), nn, sh*.3), d = nrm([nn[0]+(R()-.5)*.9, nn[1]+(R()-.35)*.6, nn[2]+(R()-.5)*.9]), L = sh*(.7+.7*R()), rn = R(), s0 = side(d)
    for (let j = 0;j < 2;j++) { const s = rot(s0, d, j*PI/2+rn*3), w = sw*(.7+.6*R()), o = nrm(mixv(nn, cross(s, d), .28)), A = g.v(add(p, s, -w), o, .45, rn, .2, .5), B = g.v(add(p, s, w), o, .45, rn, .2, .5), C = g.v(add(p, d, L), nrm(add(o, d, .5)), 1, rn, .2, .5); g.t(A, B, C) }
  }
  return g.done()
}
// ---- fern: arched fronds with pinnae that are cut themselves
function fern_(seed,{fronds=9,L=[.32,.6],pairs=20,cut=5,wid=.3}={}) {
  const g = new Geo, R = rng(seed)
  for (let k = 0;k < fronds;k++) {
    const az = k/fronds*TAU+(R()-.5)*.6, len = L[0]+(L[1]-L[0])*R(), th = .35+.55*R(), rn = R(), ax = [-sin(az), 0, cos(az)]; let d = [sin(th)*cos(az), cos(th), sin(th)*sin(az)], q = [cos(az)*.02, -.01, sin(az)*.02]; const st = len/pairs, bend = (.9+.7*R())/pairs, P = [], roll = (R()-.5)*.6
    for (let i = 0;i <= pairs;i++) { P.push([q, d]); q = add(q, d, st); d = nrm(rot(d, ax, -bend*(.4+1.3*i/pairs))) }
    let a0 = -1, b0 = -1
    P.forEach(([q,d],i) => {
      const f = i/pairs, u0 = nrm(cross(ax, d)), u = u0[1] < 0 ? [-u0[0],-u0[1],-u0[2]] : u0, s = rot(ax, d, roll*f), w = .0028*(1-.8*f), a = g.v(add(q, s, -w), u, f, rn, KIND.straw, len*f), b = g.v(add(q, s, w), u, f, rn, KIND.straw, len*f); if (i) { g.t(a0, b0, a); g.t(a, b0, b) } a0 = a; b0 = b
      const l = len*wid*pow(sin(PI*min(1, .13+.87*f)), .75)*(1-.45*f)*(f > .12 ? 1 : 0); if (l < .006) return
      for (const e of [-1,1]) {
        const pd = nrm(add(add([s[0]*e, s[1]*e, s[2]*e], d, .42+.35*f), u, .10-.18*R())), ps = nrm(cross(pd, u)), pw = st*.62*(1.05-.3*f)
        if (cut < 2) { g.leaf(q, pd, u, l, pw*1.7, {rnd:rn*.7+.3*R(), r:.35+.65*f, flex:len*f, fold:.2, curl:.18, low:true}); continue }
        // each side leaflet: a spine with teeth on both sides
        const m = cut, pr = rn*.7+.3*R()
        for (let j = 0;j < m;j++) { const h = j/m, c = add(add(q, pd, l*h), u, -.16*l*h*h), w = pw*(1-.72*h)*1.25, c2 = add(add(q, pd, l*(h+1.02/m)), u, -.16*l*(h+1/m)**2), V0 = g.v(c, u, .3+.6*f, pr, KIND.leaf, len*f), V1 = g.v(c2, u, .4+.6*max(f, h), pr, KIND.leaf, len*f); for (const z of [-1,1]) { const t = add(add(c, ps, z*w), pd, l/m*.78), V = g.v(add(t, u, .003-.12*w), nrm(add(u, ps, z*.4)), .45+.55*max(f, h), pr, KIND.leaf, len*f+.02); if (z*e > 0) g.t(V0, V, V1); else g.t(V0, V1, V) } }
      }
    })
  }
  return g.done()
}
// ---- bushes. Shape: lumps [x,y,z,r]; a stem goes from the root to every lump, twigs from there to the whorls of leaves on its outside. wall: hangs from a rock face, outwards is +z
function bush_(seed,{lumps=8,R0=.5,H=.42,whorls=1500,per=5,leaf=[.028,.012],low=false,twigs=.12,flowers=0,flat=.72,hang=0,wall=false,stems=true,tri=false,clump=0}={}) {
  const g = new Geo, R = rng(seed), B = [], ph = R()*TAU
  for (let k = 0;k < lumps;k++) {
    if (wall) { const f = k/(lumps-1), z = (R()-.5)*2; B.push([z*R0*(.95-.35*f), (.18-hang*f*1.25)*R0+(R()-.5)*R0*.25, R0*(.30+.22*R()-.10*f), R0*(.46-.17*f+.12*R())]) }
    else { const a = k*2.4+ph, d = R0*(k ? .38+.5*sqrt(R()) : 0); B.push([cos(a)*d, H*(.75+.45*R())*(1-.55*d/R0), sin(a)*d, R0*(.34+.22*R())]) }
  }
  const root = wall ? [0, .02, -.12] : [0, -.04, 0], base = B.map(b => { const c = wall ? [b[0]*.8, b[1], b[2]*.55] : [b[0]*.75, b[1]*.55, b[2]*.75]; if (stems) { const m = add(mixv(root, c, .5), [(R()-.5)*.16*R0, (wall ? .10 : -.05)*R0, (R()-.5)*.16*R0]); g.tube([root, m, c], [.026*R0, .018*R0, .011*R0], {sides:low ? 3 : 5, rnd:R(), flex:.05, knob:.2, cap:false}) } return c })
  for (let k = 0;k < whorls;k++) {
    const bi = (R()*lumps)|0, b = B[bi], y = wall ? 1-1.9*R() : 1-1.5*pow(R(), .9), a = R()*TAU, q = sqrt(max(0, 1-y*y)), wob = 1+.16*sin(a*3+bi*2+y*4), o = [cos(a)*q, y, sin(a)*q], dep = (.62+.42*pow(R(), .6))*wob, p = [b[0]+o[0]*b[3]*dep, b[1]+o[1]*b[3]*dep*flat, b[2]+o[2]*b[3]*dep]; if (wall ? p[2] < -.02 : p[1] < .012) continue
    let ins = 0; for (let c = 0;c < lumps;c++) if (c !== bi) { const e = B[c], d = Math.hypot(p[0]-e[0], (p[1]-e[1])/flat, p[2]-e[2])/e[3]; if (d < .78) ins = 1 } if (ins && R() < .8) continue
    const r = (ins ? .1 : .30+.7*min(1, max(0, (dep/wob-.62)/.42*.65+y*.25+.2))), ax = nrm([o[0]*.75+(R()-.5)*.7, o[1]*.6+.6+(R()-.5)*.4, o[2]*.75+(R()-.5)*.7+(wall ? .4 : 0)]), u = side(ax), v = cross(ax, u), rn = R(), m = per, tp = R()*TAU
    if (R() < twigs) { const c = base[bi]; g.tube([c, add(mixv(c, p, .55), [(R()-.5)*.05*R0, -.03*R0, (R()-.5)*.05*R0]), p], [.007*R0, .0045*R0, .002*R0], {sides:3, rnd:R(), flex:.12, cap:false}) }
    if (flowers && R() < flowers && r > .55) { for (let j = 0;j < 5;j++) { const c = tp+j/5*TAU, e = add([u[0]*cos(c), u[1]*cos(c), u[2]*cos(c)], v, sin(c)); g.leaf(add(p, ax, .008), nrm(add(e, ax, .55)), nrm(add(ax, e, -.4)), leaf[0]*.85, leaf[0]*.66, {rnd:rn, r:1, flex:.14, fold:-.15, curl:-.1, kind:KIND.flower, low}) } continue }
    if (tri) { for (let j = 0;j < m;j++) { const c = tp+j*2.4, d = nrm([ax[0]*.8+u[0]*cos(c)+v[0]*sin(c), ax[1]*.8+u[1]*cos(c)+v[1]*sin(c), ax[2]*.8+u[2]*cos(c)+v[2]*sin(c)]), n = nrm(add(o, [(R()-.5)*.9, .3+(R()-.5)*.6, (R()-.5)*.9])), s = side(d), L = leaf[0]*(.6+.8*R()), w = leaf[1]*(.6+.8*R())/2, rr = .2+.6*(rn*.7+R()*.3), q = add(p, d, L*.75), z = rot(s, d, R()*3); g.t(g.v(add(p, d, -L*.25), n, r*.6, rr, KIND.leaf, .10), g.v(add(q, z, -w), n, r, rr, KIND.leaf, .14), g.v(add(q, z, w), n, r, rr, KIND.leaf, .14)) } continue }
    for (let j = 0;j < m;j++) { const c = tp+j*2.4, op = .45+.8*j/m, e = add([u[0]*cos(c), u[1]*cos(c), u[2]*cos(c)], v, sin(c)), d = nrm(add([ax[0]*(1.25-op), ax[1]*(1.25-op), ax[2]*(1.25-op)], e, op)), n = nrm(add(ax, e, -.35)), z = .65+.7*R(); g.leaf(add(p, ax, -.012*j/m), d, n, leaf[0]*z, leaf[1]*z, {rnd:rn*.75+R()*.25, r:r*(.75+.25*(1-j/m)), flex:.10+.06*r, fold:.3, curl:.12+.2*R(), out:o, k:.4, low}) }
  }
  return g.done()
}
// ---- ivy and roots that hang over an edge. Anchor at 0, the wall is behind (-z), outwards is +z
function curtain_(seed,{strands=8,w=.9,L=[.5,2],leafS=.045,step=.045,roots=3,low=false}={}) {
  const g = new Geo, R = rng(seed)
  for (let k = 0;k < strands+roots;k++) {
    const isR = k >= strands, len = (L[0]+(L[1]-L[0])*pow(R(), 1.6))*(isR ? .7 : 1), P = [], rd = [], m = low ? 5 : 10, x = (R()-.5)*w; let q = [x, .02+.05*R(), -.16-.1*R()], vx = (R()-.5)*.35; const rn = R(), f0 = .10+.12*R(), ph = R()*9
    for (let i = 0;i <= m;i++) { const f = i/m; P.push([q[0]+sin(f*7+ph)*.025, q[1], q[2]]); rd.push((isR ? .009 : .0035)*(1-.75*f)*(low ? 1.5 : 1)); const out = f < f0 ? 1 : 0; q = add(q, out ? [vx*.2, -.02, 1.6*len/m/len*.5+.05] : [vx*(1-f)*.6, -1, .10*sin(f*5+ph)], len/m*(out ? 1 : 1)) }
    g.tube(P, rd, {sides:isR ? 4 : 3, rnd:rn, flex:len*.25, knob:isR ? .3 : 0, cap:false})
    if (isR) { for (let j = 0;j < 5;j++) { const i = 2+((R()*(m-2))|0), p = P[min(m, i)], d = nrm([(R()-.5), -1.4, (R()-.3)*.6]), l = len*(.12+.2*R()); g.tube([p, add(p, d, l*.5), add(add(p, d, l), [(R()-.5)*.04, 0, 0])], [.003, .002, .001], {sides:3, rnd:rn, flex:len*.3, cap:false}) } continue }
    const N = Math.round(len/step*(low ? .4 : 1))
    for (let j = 0;j < N;j++) { const f = (j+R()*.6)/N, xi = f*m, i = min(m-1, xi|0), p = mixv(P[i], P[i+1], xi-i), e = j%2 ? 1 : -1, S = leafS*(low ? 1.6 : 1)*(1.15-.6*f)*(.7+.6*R()), d = nrm([e*(.7+.5*R()), -.55-.5*R()+(f < f0 ? .8 : 0), .5+.5*R()]), n = nrm([e*.25+(R()-.5)*.6, .35+.4*R(), 1]), st = add(p, d, S*.5)
      const rr = rn*.4+R()*.6, fl = len*f*.25+.02; if (low) g.leaf(st, nrm([d[0]*.5, -1, .25]), n, S, S*.9, {rnd:rr, r:.4+.6*R(), flex:fl, low:true}); else { const dd = nrm([d[0]*.45, -1, .3]), s = nrm(cross(dd, n)); g.leaf(st, dd, n, S, S*.62, {rnd:rr, r:.45+.55*R(), flex:fl, fold:.3}); g.leaf(st, nrm(add([dd[0]*.45, dd[1]*.45, dd[2]*.45], s, 1)), n, S*.66, S*.5, {rnd:rr, r:.7, flex:fl, low:true}); g.leaf(st, nrm(add([dd[0]*.45, dd[1]*.45, dd[2]*.45], s, -1)), n, S*.66, S*.5, {rnd:rr, r:.7, flex:fl, low:true}) } }
  }
  return g.done()
}
// ---- mountain pine: a bent, twisted trunk, few heavy branches, flat clouds of needles in layers. Height about 1 (scale it). wall: grows out of a rock face whose outward side is +z
function pine_(seed,{wall=true,pads=16,shoots=60,needles=12,nl=.036,nw=.0026,sides=7,H=1,spread=.62,lean=.5,low=false}={}) {
  const g = new Geo, R = rng(seed), P = [], rd = [], m = 11, ph = R()*TAU, tw = (R() < .5 ? -1 : 1)*(1.1+.8*R())
  let q = wall ? [0, -.05, -.10] : [0, -.06, 0], d = wall ? nrm([(R()-.5)*.5, .25, 1]) : nrm([(R()-.5)*.5, 1, (R()-.5)*.5]); const lx = cos(ph)*lean, lz = wall ? .25 : sin(ph)*lean
  for (let i = 0;i <= m;i++) { const f = i/m; P.push(q); rd.push(.036*H*pow(1-f, .75)+.006*H+(i === 0 ? .016*H : 0)); const c = f*7*tw+ph; d = nrm([d[0]*.5+cos(c)*.42+lx*.35, d[1]*.5+(wall ? .25+.5*f : .55), d[2]*.5+sin(c)*.42+lz*.35*(1-f)+(wall ? .1 : 0)]); q = add(q, d, H/m*1.02) }
  const some = a => low ? a.filter((_,i) => i%3 === 0 || i === a.length-1) : a
  g.tube(some(P), some(rd), {sides, rnd:R(), knob:.22, seed, flex:.01})
  const pad = (c,o,r,h,ns) => { const big = r; for (let k = 0;k < ns;k++) {
      const f = sqrt((k+.5)/ns), a = k*2.39996+R()*.8, e = 1+.22*sin(a*3+seed+c[0]*9)+.13*sin(a*7+c[2]*20), x = cos(a)*f*r*e, z = sin(a)*f*r*e, y = h*(1-f*f)*(.35+.8*R())-.12*r*f*f, p = [c[0]+x, c[1]+y, c[2]+z], ax = nrm([cos(a)*f*.75+(R()-.5)*.35, 1-.35*f, sin(a)*f*.75+(R()-.5)*.35]), u = side(ax), v = cross(ax, u), rn = R(), lit = .35+.65*(1-f*.35)*(.7+.3*R()), fl = .03+.02*f
      for (let j = 0;j < needles;j++) { const b = j/needles*TAU+rn*6, op = .35+.75*((j*.618)%1), dd = nrm(add(add(ax, u, cos(b)*op), v, sin(b)*op)), s = nrm(cross(dd, abs(dd[1]) > .9 ? [1,0,0] : [0,1,0])), L = nl*H*(.75+.5*R()), w = nw*H, n = nrm(add(add(ax, dd, .5), [0,.5,0], 1)), p0 = add(p, ax, -.012*H*((j*.37)%1)); g.t(g.v(add(p0, s, -w), n, lit*.55, rn, KIND.needle, fl), g.v(add(p0, s, w), n, lit*.55, rn, KIND.needle, fl), g.v(add(p0, dd, L), n, lit, rn, KIND.needle, fl+.01)) }
      if (sides > 5 && k%3 === 0) { const b = add(c, [x*.3, -.02*H, z*.3]); g.tube([b, add(mixv(b, p, .6), [0,-.006*H,0]), p], [.0035*H, .0025*H, .0015*H], {sides:3, rnd:rn, flex:.02, cap:false}) } } }
  for (let k = 0;k < pads;k++) {
    const f = k === pads-1 ? 1 : .28+.68*pow(k/(pads-1), .85), x = f*m, i = min(m-1, x|0), b = mixv(P[i], P[i+1], x-i), a = k*2.39996+ph+(R()-.5)*.7, len = k === pads-1 ? .03 : H*spread*(1.05-.72*f)*(.6+.6*R()); let o = [cos(a), 0, sin(a)]; if (wall && o[2] < -.1) o = nrm([o[0], 0, o[2]*-.4])
    const e = [b[0]+o[0]*len, b[1]+H*(.02+.05*R())-len*.10, b[2]+o[2]*len], bend = (R()-.5)*.3, mid = [b[0]+o[0]*len*.5-o[2]*bend*len, b[1]-len*.14+H*.01, b[2]+o[2]*len*.5+o[0]*bend*len], q1 = mixv(mid, e, .55); q1[1] -= .02*H
    const br = [b, mixv(b, mid, .5), mid, q1, e], bw = [.017*H*(1.15-f*.7), .013*H*(1.1-f*.6), .010*H*(1.1-f*.5), .007*H, .004*H]; if (len > .05) g.tube(low ? [b, mid, e] : br, low ? [bw[0], bw[2], bw[4]] : bw, {sides:max(3, sides-2), rnd:R(), knob:.25, seed:seed+k, flex:.02, cap:false})
    const r = H*(.13+.10*R())*(1.1-.35*f), nn = len > .25*H ? 3 : len > .12*H ? 2 : 1
    for (let j = 0;j < nn;j++) { const w = j ? (j%2 ? 1 : -1)*(.75+.5*R()) : 0, h = j ? .62+.2*R() : 1.02, c = [b[0]+(e[0]-b[0])*h-o[2]*w*r*1.1, mix(mid[1], e[1], h)+H*.012+j*.012*H*(R()-.3), b[2]+(e[2]-b[2])*h+o[0]*w*r*1.1]; if (wall && c[2] < .06*H) c[2] = .06*H; if (j) { const rt = R(); if (!low) g.tube([mixv(mid, e, .3), mixv(mixv(mid, e, .5), c, .5), c], [.006*H, .005*H, .003*H], {sides:3, rnd:rt, flex:.02, cap:false}) } pad(c, o, r*(j ? .8 : 1), r*.34, Math.round(shoots*(j ? .7 : 1)*(.8+.4*R()))) }
  }
  return g.done()
}
const mix = (a,b,k) => a+(b-a)*k
// ---- who grows them
const RULES = {tuft:tuft_, posy:posy_, cushion:cushion_, fern:fern_, bush:bush_, curtain:curtain_, pine:pine_}, kept = new Map
export const keyOf = (k,seed,o) => `${k} ${seed} ${JSON.stringify(o || {})}`
const grown = k => (seed,o) => { const n = keyOf(k, seed, o), q = kept.get(n); if (!q) return RULES[k](seed, o); kept.delete(n); return solid(q.p, q.n, q.c, q.i) }
export const tuft = grown('tuft'), posy = grown('posy'), cushion = grown('cushion'), fern = grown('fern'), bush = grown('bush'), curtain = grown('curtain'), pine = grown('pine')
if (WORKER) self.onmessage = e => { for (const [k,seed,o] of e.data) { const q = RULES[k](seed, o || undefined); self.postMessage([keyOf(k, seed, o), q], [q.p.buffer, q.n.buffer, q.c.buffer, q.i.buffer]) } self.postMessage(0) }
else if (typeof window !== 'undefined' && window.GROW) for (const [n,q] of await window.GROW) kept.set(n, q)
