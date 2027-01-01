// THE ENGINE: a 450 cc single cylinder four stroke, calculated, not played back. No imports, runs in the audio thread, in the page and in node.
// Gas in the cylinder (pressure, mass, valves, fire) -> pressure wave in the header pipe that steepens into a shock -> silencer with packing -> open end that radiates. Plus intake, valve train, gears.
// step(rpm, throttle 0..1, spark 0|1) gives one sample at the inner rate fs; results in .ex (exhaust) .in (intake) .me (mechanics), roughly -1..1 at full load
const {PI,sin,cos,sqrt,abs,max,min,exp} = Math, TAU = 2*PI, D2R = PI/180
export const rng = seed => { let a = seed>>>0; return () => { a = a+0x6D2B79F5|0; let t = Math.imul(a^a>>>15, 1|a); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 } }
// resonator: a mode with frequency and ring time
export class Mode {
  constructor(fs,f,t60,g=1) { const r = exp(-6.91/(t60*fs)), w = TAU*f/fs; this.a = 2*r*cos(w); this.b = -r*r; this.g = g*(1-r)*sqrt(1-2*r*cos(2*w)+r*r)*1.4; this.y = 0; this.z = 0 }
  go(x) { const y = this.g*x+this.a*this.y+this.b*this.z; this.z = this.y; this.y = y; return y }
}
export class LP { constructor(fs,f) { this.k = 1-exp(-TAU*f/fs); this.y = 0 } go(x) { return this.y += this.k*(x-this.y) } }
export class Engine {
  constructor(fs,seed=5,o={}) {
    this.fs = fs; this.dt = 1/fs; this.r = rng(seed); this.sd = seed*7919|1
    const p = this.p = Object.assign({header:.90, can:.27, c1:610, c2:520, steep:1.2, noiseV:.66, noiseT:1.0, absorb:4200, pack:.35, tail:.72, evo:115, low:.0, skin:2.4, air:11000, cyc:.45, jit:18, sq:.55, sf:.77, tc:1, ov:.72, body:3.5, mid:1.2, pk:.8, hi:.9, m1:2, m2:2, h2:.9, alt:0, crk:.22}, o)
    // cylinder 96 x 62.1, compression 12.8
    this.Ap = PI*.048*.048; this.rc = .03105; this.l = .105; this.Vc = this.Ap*.0621/11.8
    this.th = 200; this.P = 1.1e5; this.m = 4e-4; this.V = this.vol(200*D2R); this.Pm = .9e5; this.T = 600; this.fuel = 0; this.burn = 0; this.q = 0; this.ig = 12; this.unb = 0
    // pipes: forward and backward lines
    this.n1 = Math.round(p.header/p.c1*fs); this.n2 = Math.round(p.can/p.c2*fs); this.F1 = new Float32Array(this.n1); this.B1 = new Float32Array(this.n1); this.F2 = new Float32Array(this.n2); this.B2 = new Float32Array(this.n2); this.i1 = 0; this.i2 = 0
    this.e0 = 0; this.e9 = 0; this.la = new LP(fs, p.air); this.la2 = new LP(fs, 14000); this.ns = 36; this.sx = new Float32Array(this.ns+1)
    this.Z1 = p.c1/1.385e-3                                                     // p = Z * mass flow
    this.lf = new LP(fs, p.absorb); this.lb = new LP(fs, p.absorb*.8); this.lt = new LP(fs, 3800); this.lw = new LP(fs, 5200); this.lw2 = new LP(fs, 5200); this.dc = 0; this.u1 = 0; this.lq = new LP(fs, 2500); this.ln = new LP(fs, 7000); this.lnv = new LP(fs, 6000)
    // skin of the silencer and the header, driven by the pressure inside
    this.sk = [[118,.03,.35*p.body],[248,.03,1.5*p.body],[430,.016,.9],[690,.012,1.5*p.mid],[980,.009,2.0*p.mid],[1150,.008,3.0*p.m1],[1340,.0075,3.2*p.m2],[1660,.0075,6.6*p.pk],[2140,.005,5.4],[2800,.004,4.4],[3700,.0035,3.2*p.hi],[5200,.003,1.8*p.hi],[6900,.0025,1.2*p.h2]].map(a => new Mode(fs, a[0]*p.sf, a[1]*p.sq, a[2]))
    // intake: airbox and boot
    this.ib = [[118,.030,1.2],[262,.020,1],[545,.012,.8],[980,.008,.6]].map(a => new Mode(fs, a[0], a[1], a[2])); this.li = new LP(fs, 1800); this.li2 = new LP(fs, 1800); this.mi = 0
    // engine cases: valve train, piston, gears
    this.mb = [[640,.012,.6],[1180,.010,.7],[2050,.009,.9],[2870,.008,1],[3760,.007,1],[4900,.006,.8],[6400,.005,.6]].map(a => new Mode(fs, a[0], a[1], a[2])); this.kick = 0; this.kd = exp(-1/(.0009*fs)); this.gp = 0; this.gp2 = 0
    this.ex = 0; this.in = 0; this.me = 0; this.peak = 0; this.pop = 0; this.popE = 0; this.warm = 0; this.jit = 0
  }
  vol(a) { const s = sin(a); return this.Vc+this.Ap*(this.rc+this.l-this.rc*cos(a)-sqrt(this.l*this.l-this.rc*this.rc*s*s)) }
  n() { this.sd = Math.imul(this.sd, 1664525)+1013904223|0; return this.sd/2147483648 }
  step(rpm,thr,spark=1) {
    const dt = this.dt, p = this.p, R = 287, g = 1.33, n = this.n()
    this.jit += (n*.004-this.jit)*.0006; const w = rpm*6*(1+this.jit*p.jit)*this.cv
    let th0 = this.th, th = th0+w*dt
    // a new cycle: how it will burn
    if (th >= 720) { th -= 720; th0 -= 720; this.spk(rpm) }
    this.th = th
    const V = this.vol(th*D2R), dV = V-this.V; let P = this.P, m = this.m; const T = max(250, min(3200, P*this.V/(m*R)))
    // valves
    let ae = 0, ai = 0; { let a = (th-p.evo)/(384-p.evo); if (a > 0 && a < 1) { a = sin(PI*a); ae = 1.02e-3*a*(1.6-.6*a) } if (th < 18) ae = max(ae, 0); a = (th-338)/(596-338); if (a > 0 && a < 1) { a = sin(PI*a); ai = 1.35e-3*a*(1.5-.5*a) } }
    // exhaust flow into the pipe
    const back = this.B1[this.i1], Pp = 1.013e5+this.pin; let me = 0
    if (ae > 0) { const hi = P > Pp, P0 = hi ? P : Pp, pr = (hi ? Pp : P)/P0, T0 = hi ? T : 850; let psi = .676; if (pr > .54) { const z = (pr-.54)/.46; psi *= sqrt(max(0, 1-z*z)) } me = (hi ? 1 : -1)*ae*P0/sqrt(R*T0)*psi*.8; const lim = abs(P-Pp)/(this.Z1*1.2+g*R*T0*dt/V*.5); if (abs(me) > lim) me = me > 0 ? lim : -lim }
    // intake: throttle -> small volume -> valve
    const At = 1.4e-5+1.35e-3*thr*thr*(1.7-.7*thr); let mt = 0; { const pr = min(1, this.Pm/1.0e5); let psi = .684; if (pr > .528) { const z = (pr-.528)/.472; psi *= sqrt(max(0, 1-z*z)) } mt = At*1.0e5/293*psi*.82; if (this.Pm > 1.0e5) mt = -At*(this.Pm-1e5)*4e-3 }
    let mi = 0; if (ai > 0) { const hi = this.Pm > P, P0 = hi ? this.Pm : P, pr = (hi ? P : this.Pm)/P0, T0 = hi ? 310 : T; let psi = .684; if (pr > .528) { const z = (pr-.528)/.472; psi *= sqrt(max(0, 1-z*z)) } mi = (hi ? 1 : -1)*ai*P0/sqrt(R*T0)*psi*.8; const lim = abs(this.Pm-P)/(1.4*R*310*dt*(1/V+1/3.2e-4))*.5; if (abs(mi) > lim) mi = mi > 0 ? lim : -lim }
    this.Pm += 1.4*R*310/3.2e-4*(mt-mi)*dt
    // fire
    let Q = 0; { const x = (th > 500 ? th-720 : th)+this.ig; if (x > 0 && x < this.bd && this.fuel > 0) { const z = x/this.bd, f = 1-exp(-5.5*z*z*z), dq = max(0, f-this.burn); this.burn = f; Q = this.fuel*dq } }
    Q -= .9*(T-480)*(.02+V*40)*dt*(1+rpm*2e-4)
    P += (-g*P*dV+(g-1)*Q+g*R*((mi > 0 ? 310 : T)*mi-(me > 0 ? T : 800)*me)*dt)/V
    m += (mi-me)*dt; if (P < 1.5e4) P = 1.5e4; if (m < 2e-5) m = 2e-5; this.P = P; this.m = m; this.V = V
    if (P > this.peak) this.peak = P
    if (th0 < 596 && th >= 596) { // mixture is closed in: decide the fire
      const fill = min(1.15, m/5.2e-4), rr = this.r(), lean = fill < .33 ? (.33-fill)/.33 : 0; this.fill = fill; { const z = max(0, min(1, (fill-.24)/.5)); this.qk = p.ov+(1-p.ov)*z*z*(3-2*z) }
      let k = 1+(rr-.5)*(p.cyc+.5*lean+.9*this.idl); if (lean > .25 && this.r() < lean*.9) k *= .15*this.r(); if (!spark) k = 0
      this.fuel = m*1.95e6*k; this.unb = m*(k < .4 ? 1 : .05)*(thr < .15 ? .7 : 1); if (thr < .3 && rpm > 4500 && this.warm > .2 && this.r() < p.crk+.7*this.dec) this.unb = 3.4e-4*(.5+this.r()); this.burn = 0; this.ig = 16+rpm*.0012+(this.r()-.5)*5*p.tc; this.bd = 52+(this.r()-.5)*16*p.tc+rpm*.0012
    }
    // pops: unburnt mixture lights in the hot pipe
    let popn = 0; if (th0 < 150 && th >= 150) { this.warm += ((thr > .5 && spark ? 1 : .0)-this.warm)*.035; if (this.unb > 1.1e-4 && this.r() < (spark ? .22+.40*this.dec : .42)*(.15+this.warm)) { this.pop = (.4+1.2*this.r()*this.r())*(1+.7*this.dec)*min(1, this.unb/3.5e-4); this.popT = this.r()*.5 } }
    if (this.pop > 0) { this.popT -= w*dt/200; if (this.popT <= 0) { this.popE = this.pop*2.1e5; this.pop = 0 } }
    if (this.popE > 10) { popn = this.popE*(1+.8*this.n()); this.popE *= exp(-dt/.00055) }
    // header: junction at the valve, steepening, noise of the jet
    let f = me*this.Z1; f = f/(1+abs(f)/3.2e5)*this.qk
    const un = abs(me)*this.Z1/1e5; const nz = this.lnv.go(this.n())*un*un*p.noiseV*1e5
    let fwd = back*.86+f+nz+popn*.55; this.pin = (fwd+back)*.9; if (this.pin < -7e4) this.pin = -7e4
    const X = this.sx, ks = p.steep/1e5; let x = fwd; for (let i = 0;i < this.ns;i++) { const q = X[i]; X[i] = x; let a = .5+ks*x; a = a > 1 ? 1 : a < .02 ? .02 : a; x = q+(x-q)*a }
    let i1 = this.i1; const o1 = this.F1[i1]*.985; this.F1[i1] = x
    // silencer: step in area, packing eats the high notes, open end
    const i2 = this.i2, b2 = this.lb.go(this.B2[i2]), rj = -.22, inC = o1*(1+rj)-b2*rj*.6; this.B1[i1] = o1*rj+b2*(1-rj)*.75; this.i1 = i1+1 === this.n1 ? 0 : i1+1
    const e = this.F2[i2], e1 = this.lf.go(e)*p.pack+e*(1-p.pack); this.F2[i2] = inC
    const refl = this.lt.go(e1); this.B2[i2] = -p.tail*refl; this.i2 = i2+1 === this.n2 ? 0 : i2+1
    const u = e1+p.tail*refl; // flow through the end
    const du = u-this.u1; this.u1 = u
    const uq = this.lq.go(abs(u)*1e-5), jet = this.lw.go(this.n())*uq*uq*p.noiseT*1e5*(.35+.65*min(1.5, uq))
    const rad = du*fsk(this.fs)+u*p.low+jet
    // each part of the skin feels the pressure of its own end: one sum of both ends would be a comb with holes at 2.9, 4.8 and 6.7 kHz
    const FK = fsk(this.fs), ea = e*.78, eb = inC*.78, da = (ea-this.e0)*FK+jet*.5, db = (eb-this.e9)*FK+jet*.5, S = this.sk, al = p.alt; this.e0 = ea; this.e9 = eb; let sk = 0; for (let i = 0;i < S.length;i++) { const y = S[i].go(i&1 ? db : da); sk += al && i&2 ? -y : y }
    this.ex = this.la.go(this.la2.go(rad+sk*p.skin))*5e-5
    // intake: the pull of the valve sings in the airbox
    const im = mt-this.mi; this.mi = mt; const pull = (1.0e5-this.Pm)*1e-5*thr+this.li.go(this.n())*mt*9; let ib = 0; for (const k of this.ib) ib += k.go(pull); this.in = this.li2.go(ib*1.4+im*300)*.9
    // mechanics: valves close, piston tips over, cam chain and gears
    const hit = (a,k) => { if (th0 < a && th >= a) this.kick += k*(.7+.6*this.r()) }; const rk = min(1.4, rpm/7000); hit(384, .5*rk+.12); hit(596, .6*rk+.12); hit(8, (.2+.5*(this.fill||0))*(.5+rk)); hit(368, .2)
    this.kick *= this.kd; this.gp += w*dt/360*23; if (this.gp > 1) this.gp--; this.gp2 += w*dt/360*2.7*13; if (this.gp2 > 1) this.gp2--
    const mex = this.kick*this.n()*1.6+(sin(TAU*this.gp)*.05+sin(TAU*2*this.gp)*.025+sin(TAU*this.gp2)*.03)*(.3+thr)*rk+this.n()*.05*rk; let mb = 0; for (const k of this.mb) mb += k.go(mex); this.me = mb+mex*.12
  }
  spk(rpm) { this.idl = max(0, min(1, 1-(rpm-1700)/2600)); this.cv = 1+(this.r()-.5)*.24*this.idl }   // idle: no turn is like the other
}
Engine.prototype.dec = 0; Engine.prototype.pin = 0;   // dec 0..1: the throttle has just closed, the hot pipe crackles
 Engine.prototype.qk = 1; Engine.prototype.cv = 1; Engine.prototype.idl = 0; Engine.prototype.bd = 55
const fsk = fs => fs/96000*7.5
