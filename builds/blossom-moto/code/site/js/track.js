// THE ROUTE. Pure data and maths, no three.js. Every part of the game asks this file where things are.
// World: metres, +y up, -z north, +x east. s = metres along the middle of the road, t = metres to the right of it.
// heading h (rad): forward = (sin h, 0, -cos h). pitch p: + is uphill; it runs through 2*PI in the loop. bank: + leans the road to the right.
const RAD = Math.PI/180
export const clamp = (x,a,b) => x < a ? a : x > b ? b : x
export const mix = (a,b,k) => a+(b-a)*k
export const sm = (a,b,x) => { x = clamp((x-a)/(b-a), 0, 1); return x*x*(3-2*x) }
export const DS = .25, G = 9.81
const dir = (az,el) => [Math.sin(az*RAD)*Math.cos(el*RAD), Math.sin(el*RAD), -Math.cos(az*RAD)*Math.cos(el*RAD)]
// ---- light and far things. Azimuth in degrees, 0 = north = the way he looks at the start, + = right
export const SUN_AZ = -19, SUN_EL = 6.8, SUNV = dir(SUN_AZ, SUN_EL)
export const VOLCANO = {az:9, dist:36000, base:-200, top:5100, r:16000}   // as far.js builds it (SUN_AZ+28), seen from the start; top and base in world y. Only tools read it
export const CLOUD_Y = -78                                                // middle height of the top of the sea of clouds
// ---- the plan. [id, length m, turn deg, pitch at its end deg, half width m, kind, bank deg in its middle, crisp end]
// kinds: stone (paved road), roof, sky (the road that builds itself), wood (the branch), gap (nothing underfoot: he flies)
// gap rows: [id, 'gap', design speed m/s, drop m (+ = lands lower)]
export const PLAN = [
  ['start', 14.5, 0, 0, 2.6, 'stone', 0],
  ['brink', 7.5, 0, -15, 2.6, 'stone', 0],
  ['dive', 38, 9, -17, 2.6, 'stone', 3],
  ['bowl',   20,  -5,   1, 2.4, 'stone', 0],
  ['ridgeA', 30, -24,   3, 2.2, 'stone', -7],
  ['ridgeB', 38,  38,  -2, 2.1, 'stone', 9],
  ['ridgeC', 24, -12,   0, 2.2, 'stone', -4],
  ['kick1',  12,   0,  20, 2.4, 'stone', 0, 1],
  ['jump1', 'gap', 26, 6],
  ['pillarA',12,   0,   0, 2.8, 'stone', 0],
  ['pillarB',18,  18,   1, 2.8, 'stone', 5],
  ['kick2',  10,   0,  22, 2.6, 'stone', 0, 1],
  ['jump2', 'gap', 27, 15],
  ['roof1a', 24,  -4,  -5, 9,   'roof', 0],
  ['roof1b', 14,  -6,   6, 9,   'roof', 0],
  ['roof1c', 15,   0,  17, 9,   'roof', 0, 1],
  ['jump3', 'gap', 25, 5],
  ['roof2a', 18,  -8,  -6, 8,   'roof', 0],
  ['roof2b', 17,   0,  14, 8,   'roof', 0, 1],
  ['jump4', 'gap', 26, -0.6],
  ['sky1',   26, 8.787870622208034, -13.11107724060045, 2.8, 'sky', 2],
  ['sky2',   25, 29.212129377791967, 0, 2.8, 'sky', 24],
  ['loop',  'loop', 15, -10.606012017617031],                          // radius, how far it shifts to the right. Rows jump4 .. sky4 since 00:36: he lands early, 50 m of road sweep down into the whole ring
  ['sky3',   36, -71.9208796266475, 7.812764477220395, 2.8, 'sky', -30],
  ['sky4',   22.5, -0.07912037335249522, 11, 2.8, 'sky', -12],
  ['branchA',30,  -4,   6, 3.4, 'wood', 0],
  ['branchB',48, 100,   8, 3.2, 'wood', 14],
  ['lip',     9,   0,  36, 2.6, 'wood', 0, 1],
  ['flip',  'gap', 23, 60],
]
export const S0 = 11                                                      // where the bike stands at the start
// ---- walk the plan. Arrays every DS metres
const A = {x:[],y:[],z:[],h:[],p:[],b:[],w:[],q:[]}
export const ZONES = []
{
  let x = -0.0231, y = 10.0026, z = S0-1.6339, h = 0, p = 0, b = 0, w = 2.6, s = 0
  const push = i => { A.x.push(x); A.y.push(y); A.z.push(z); A.h.push(h); A.p.push(p); A.b.push(b); A.w.push(w); A.q.push(i); s += DS }
  const go = () => { const c = Math.cos(p); x += Math.sin(h)*c*DS; y += Math.sin(p)*DS; z -= Math.cos(h)*c*DS }
  PLAN.forEach((r,i) => {
    const id = r[0], a = s, Z = {id, i, a, kind:'gap'}
    ZONES.push(Z)
    if (r[1] === 'gap') {
      const v = r[2], drop = r[3], y0 = y, vy = v*Math.sin(p), T = (vy+Math.sqrt(vy*vy+2*G*drop))/G
      Object.assign(Z, {v, T, vx:v*Math.cos(p), vy, drop, L:v*Math.cos(p)*T, pitch0:p})
      let u = 0; const vx = Z.vx
      b = 0
      while (y > y0-drop || u < .5) { const vyt = vy-G*u; p = Math.atan2(vyt, vx); push(i); const V = Math.hypot(vx, vyt), dt = DS/V; const vm = vyt-G*dt/2; x += Math.sin(h)*vx*dt; z -= Math.cos(h)*vx*dt; y += vm*dt; u += dt }
    } else if (r[1] === 'loop') {
      Z.kind = 'sky'; Z.R = r[2]; Z.shift = r[3]
      const n = Math.round(2*Math.PI*r[2]/DS), p0 = p
      Z.cx = x; Z.cy = y+r[2]; Z.cz = z; Z.h = h; Z.p0 = p0
      for (let k = 0;k < n;k++) { const f = k/n; p = p0+2*Math.PI*f; push(i); go(); const d = r[3]/n*(1-Math.cos(2*Math.PI*f)); x += Math.cos(h)*d; z += Math.sin(h)*d }
      p = p0
    } else {
      const [,len,turn,p1,hw,kind,bank,crisp] = r, n = Math.round(len/DS), h0 = h, p0 = p, w0 = i ? w : hw, was = i && ZONES[i-1].kind
      Z.kind = kind; Z.crisp = !!crisp; Z.turn = turn
      for (let k = 0;k < n;k++) {
        const f = k/n, g = f-Math.sin(2*Math.PI*f)/(2*Math.PI)
        h = h0+turn*RAD*g; p = p0+(p1*RAD-p0)*(crisp ? f*f*(1.5-.5*f) : f*f*(3-2*f)); b = (bank||0)*RAD*Math.sin(Math.PI*f)**2
        w = was === kind ? mix(w0, hw, sm(0, 1, f)) : hw; push(i); go()
      }
      h = h0+turn*RAD; p = p1*RAD; b = 0
    }
    Z.b = s
  })
}
export const LEN = A.x.length*DS, N = A.x.length
for (const k in A) A[k] = Float64Array.from(A[k])
export const zone = id => ZONES.find(z => z.id === id)
export const zoneAt = s => ZONES[A.q[clamp(Math.floor(s/DS), 0, N-1)]]
export const isGap = s => zoneAt(s).kind === 'gap'
// frame of the road at s, t metres to the right, u metres above it.
// o: x y z = the point; f = forward, r = right, n = up from the road surface (unit vectors as arrays); h heading, p pitch, b bank, w half width, zone
export function at(s,t=0,u=0,o={}) {
  const q = clamp(s/DS, 0, N-1.001), i = q|0, k = q-i, j = i+1, same = A.q[i] === A.q[j] || !ZONES[A.q[i]].crisp && ZONES[A.q[i]].kind !== 'gap' && ZONES[A.q[j]].kind !== 'gap'
  const L = a => a[i]+(a[j]-a[i])*k, An = a => same ? L(a) : a[i]
  let p = An(A.p); if (same && Math.abs(A.p[j]-A.p[i]) > 1) p = A.p[i]
  const h = L(A.h), b = An(A.b), sh = Math.sin(h), ch = Math.cos(h), sp = Math.sin(p), cp = Math.cos(p), sb = Math.sin(b), cb = Math.cos(b)
  const f = [sh*cp, sp, -ch*cp], n0 = [-sh*sp, cp, ch*sp], r0 = [ch, 0, sh]
  const r = [r0[0]*cb-n0[0]*sb, r0[1]*cb-n0[1]*sb, r0[2]*cb-n0[2]*sb], n = [n0[0]*cb+r0[0]*sb, n0[1]*cb+r0[1]*sb, n0[2]*cb+r0[2]*sb]
  o.h = h; o.p = p; o.b = b; o.w = An(A.w); o.f = f; o.r = r; o.n = n; o.s = s; o.zone = ZONES[A.q[i]]
  o.x = L(A.x)+r[0]*t+n[0]*u; o.y = L(A.y)+r[1]*t+n[1]*u; o.z = L(A.z)+r[2]*t+n[2]*u
  return o
}
// nearest place on the road to a world point, searched near s0 (or everywhere when s0 is undefined): {s, t, u, d}
export function locate(x,y,z,s0,range=12) {
  let i0 = 0, i1 = N-1, best = 1e18, bi = 0
  if (s0 !== undefined) { i0 = clamp(Math.floor((s0-range)/DS), 0, N-1); i1 = clamp(Math.ceil((s0+range)/DS), 0, N-1) }
  for (let i = i0;i <= i1;i++) { const a = A.x[i]-x, b = A.y[i]-y, c = A.z[i]-z, d = a*a+b*b+c*c; if (d < best) { best = d; bi = i } }
  const o = at(bi*DS), a = x-o.x, b = y-o.y, c = z-o.z, ds = a*o.f[0]+b*o.f[1]+c*o.f[2], q = at(bi*DS+clamp(ds, -DS, DS)), e = x-q.x, g = y-q.y, k = z-q.z
  return {s:q.s, t:e*q.r[0]+g*q.r[1]+k*q.r[2], u:e*q.n[0]+g*q.n[1]+k*q.n[2], d:Math.hypot(e, g, k)}
}
export const arrays = A
// ---- named places other parts build around
const pt = (s,t=0,u=0) => { const o = at(s,t,u); return [o.x,o.y,o.z] }
const Z = zone
// red gates over the road: s = place, hw = half distance between the pillars' middles, hgt = height of the clear opening, r = pillar radius, roof = with the black curved top (picture 03)
export const GATES = []
for (let k = 0;k < 11;k++) GATES.push({s:2.8+1.12*k, hw:2.75, hgt:3.36, r:.27, roof:0})
for (let k = 0;k < 5;k++) GATES.push({s:31+8.25*k, hw:3.7, hgt:5.4, r:.33, roof:0})   // wide apart and far from the lens: 12 gates 3 m apart beat 8 times per second at the edges of the picture (tools/change.py: 52, now 31)
for (const [z,f] of [['ridgeA',.35],['ridgeB',.30],['ridgeB',.95],['ridgeC',.75]]) GATES.push({s:mix(Z(z).a, Z(z).b, f), hw:2.95, hgt:5.6, r:.36, roof:1})
GATES.push({s:Z('pillarB').a+3, hw:3.3, hgt:5.4, r:.36, roof:1})
// the giant cherry tree of the end: middle of the trunk where the branch leaves it, radius there, how high it stands above that and how wide the crown is
export const TREE = {x:46, y:-34, z:-657, r:13, up:165, crown:95}
// the great cliff on the right hand side of the second half: waterfall first, then the temple built into it. t = metres to the right of the road where the rock starts, top = world y of its edge
export const CLIFF = {a:Z('jump2').a+2, b:Z('jump4').a+10, t:s => mix(56, 19, sm(Z('jump2').a+30, Z('roof1a').a+6, s)), top:s => 34+8*Math.sin(s*.05), fall:Z('jump2').a+66, fallW:15}
// the buttress of the waterfall stands by itself in front of the temple cliff (picture 05): way = points of its front edge from south to north [x, z, height of the edge], at = middle of the fall, w = width at the lip, lip = height of the lip
export const FALLS = {way:[[76,-240,28],[84,-262,34],[90,-284,34],[93.5,-304,31],[94.8,-318,28],[95.2,-329.5,26],[95.2,-338,27],[95.4,-347,27],[97.5,-355,28],[102,-361.5,30],[110,-366,32],[122,-368.5,33],[136,-369,33]], at:[95.2,-329.5], w:9, lip:23}
