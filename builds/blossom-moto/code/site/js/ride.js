// THE RIDE. Motorcycle on the ribbon of track.js, 480 small steps per second, always the same result for any outer dt.
// On the ground: speed along the road, side, lean, two sprung wheels, pitch, rear wheel with its own turning speed, engine with 5 gears.
// In the air: a real parabola (G = 9.81); the first quarter second the flight is pulled a little towards the landing, after that nothing touches it.
// Who drives: pilot.js (film, and until somebody presses a key) or keyboard / gamepad (input.js part at the bottom).
import * as K from './track.js'
import {paving} from './ride_bump.js'
import {Pilot,TRICK} from './pilot.js'
import {Cam} from './camera.js'
const {clamp,mix,sm,DS,G,N} = K, A = K.arrays, TAU = Math.PI*2
export const START = K.S0                                                 // here he stands in the first picture: the last gate just before him, the valley open behind it
export const H = 1/480                                                    // inner step, s
export const BIKE = {M:192, I:54, L:1.49, HC:.94, RF:.345, RR:.335}       // bike + rider: mass, turning mass in pitch, wheelbase, height of the middle of mass over the tyres (hanging free), wheel radii
const {M,I,L,HC,RF,RR} = BIKE, W2 = L/2
export const state = () => ({
  t:0, mode:'play',            // seconds since the start; play | crash | end
  s:START, side:0, v:0, air:false, airT:0, landT:9, landV:0,          // place along the road, metres right of its middle, speed m/s, flying?, seconds in the air, seconds since landing, hardness of the landing m/s
  x:0, y:0, z:0, q:[0,0,0,1],  // the point on the ground midway between the wheels, and how the bike stands (quaternion; bike looks along -z, +y up, +x right)
  vx:0, vy:0, vz:0,            // speed in the world
  lean:0, steer:0,             // rad, + = right
  wF:0, wR:0, slip:0,          // turn of the wheels in rad (grows), how much faster the rear wheel turns than the ground moves, m/s
  susF:0, susR:0,              // how far fork and shock are pressed in, m (0 = hanging free, .30 = bottom)
  throttle:0, brake:0, rpm:0, gear:1, clutch:0,
  crouch:0, whip:0, flip:0,    // body: -1 stretched .. 1 pressed down; how far the bike is thrown sideways, rad; turn of the backflip, rad
  aF:0, aN:1, aR:0,            // acceleration forward m/s2, load in g (1 = standing, 0 = free flight), sideways m/s2
  hang:0, look:0, toLand:9,    // body hangs back (+) or over the bar (-), where he looks relative to the bike (rad, + = right), seconds until the wheels touch (9 = on the ground)
  slow:1,                      // how fast time runs (1 = normal, .27 = slow motion while he hangs at the end)
  drift:0, wheelie:0, load:1,  // rear stepped out (rad, + = nose points right of the way), front wheel height m, engine load 0..1
  lead:0, bar:0,               // body before the bike: where he wants to go (-1..1, + = right, for a player the key itself), the turn of the bar that answers at once (rad, part of steer)
  rough:0,                     // he rides on the loose last half metre before the edge 0..1
  slide:0, lock:0,             // how fast the rear tyre goes sideways over the ground (m/s, 0 = grips), rear wheel held by the brake 0..1
  pre:0, hop:0,                // pressed down before a jump 0..1, how well he let go at the edge 0..1
  landQ:1, landP:0, wob:0,     // the last landing: quality 0..1, nose too high (+) or too low (-) in rad, and the wobble after a bad one 0..1
  ev:[]                        // what happened in this step: {type:'start'|'takeoff'|'land'|'shift'|'crash'|'back'|'end', x,y,z, v, s}
})
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], wrap = a => a-TAU*Math.round(a/TAU), nrm = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0]/l, a[1]/l, a[2]/l] }, lin = (a,x,b,y) => [a[0]*x+b[0]*y, a[1]*x+b[1]*y, a[2]*x+b[2]*y]
// ---- the road seen by the wheels: real direction of the middle line (the loop also moves sideways), how it bends to the right (kr) and upwards (kn)
export const ROAD = (() => {
  const yo = new Float64Array(N), kr = new Float64Array(N), kn = new Float64Array(N), T = new Array(N), q = A.q, gap = i => K.ZONES[q[i]].kind === 'gap', ok = (i,j) => { if (j < 0 || j >= N) return false; const a = Math.min(i, j), b = Math.max(i, j); for (let k = a;k < b;k++) if (q[k] !== q[k+1] && (gap(k) !== gap(k+1))) return false; return true }
  for (let i = 0;i < N;i++) { let a = i, b = i; for (let d = 1;d <= 2;d++) { if (ok(i, i+d)) b = i+d; if (ok(i, i-d)) a = i-d } T[i] = nrm([A.x[b]-A.x[a], A.y[b]-A.y[a], A.z[b]-A.z[a]]) }
  for (let i = 0;i < N;i++) { let a = i, b = i; for (let d = 1;d <= 4;d++) { if (ok(i, i+d)) b = i+d; if (ok(i, i-d)) a = i-d } const o = K.at(i*DS+1e-6), l = (b-a)*DS || 1, c = [(T[b][0]-T[a][0])/l, (T[b][1]-T[a][1])/l, (T[b][2]-T[a][2])/l]; yo[i] = Math.atan2(dot(T[i], o.r), dot(T[i], o.f)); kr[i] = dot(c, o.r); kn[i] = dot(c, o.n) }
  return {yo, kr, kn}
})()
const rd = (a,s) => { const q = clamp(s/DS, 0, N-1.001), i = q|0; return a[i]+(a[i+1]-a[i])*(q-i) }
export const bendR = s => rd(ROAD.kr, s), bendN = s => rd(ROAD.kn, s)
// ---- small unevenness under the tyre, m. On paving the real height of the slabs (ride_bump.js), elsewhere a stand-in that is always >= 0 so that no tyre sinks into the picture
const hsh = i => { const x = Math.sin(i*127.1+11.7)*43758.5453; return x-Math.floor(x) }
const vn = x => { const i = Math.floor(x), f = x-i, u = f*f*(3-2*f); return hsh(i)*(1-u)+hsh(i+1)*u }
export function bump(s,t,kind) {
  if (kind === 'roof') return .004*vn(s*3.1+t*7)+.005*Math.max(0, Math.sin(s*TAU/.32))**6
  if (kind !== 'wood' && kind !== 'sky') { const a = paving(s-.05, t), b = paving(s+.05, t); if (a !== undefined && b !== undefined) return (a+b)/2 }     // the real slabs, the tyre evens out 10 cm
  if (kind === 'wood') return .016*vn(s*.9+t*.6+40)+.007*vn(s*2.7+9)
  return .010*vn(s*1.15+t*.9)+.006*vn(s*3.4+t*2+77)
}
// ---- engine: a 450 four stroke. Gears = turns of the engine per turn of the rear wheel
export const GEAR = [0, 23.5, 17.6, 13.7, 11.1, 9.3], IDLE = 1900, LIMIT = 11200
const WHEEL = .36
// a player steers himself (no help, the normal case). Full key = a (slow) to fast (at full speed) sideways, m/s2, but no tighter than a circle of r metres. q: how quickly the way follows the key, 1/s (the lean comes a moment later). up/back: how fast the key bites and lets go, 1/s. again/v: after a ride over the edge he starts this many metres before it, this fast. g: how hard the bends may pull him, m/s2 (the gas goes back before a bend, pilot.js). Without a key he rides straight on, whatever the road does
// edge/berm: how much the rough last half metre of the road brakes him, m/s2, and how much its heap holds against sliding outwards, m/s2. first: what a key gives at once, the rest comes with `up`. lean/damp: how the lean swings in (1/s, share of no overshoot). pull/aside: the most the flight is bent towards the road, m/s, along it and sideways. hop: how much faster upwards a jump gets when he lets go of space at the edge, m/s. gas/stop/tilt: how far gas and brake turn the bike in the air, rad. level: how much the bike turns by itself towards the slope it lands on (0..1). scrub: how much a fully held key slows him at speed, m/s2, the tyre scrubs in a hard bend. top: above this speed, m/s, every metre per second more costs this much, m/s2 (top speed about 110 km/h, as in the old game)
export const MAN = {scrub:8, top:[26, .7], a:20, fast:17, r:6, q:26, chi:1.2, first:.40, up:4.6, back:11, lean:15, damp:.72, again:14, v:9, g:9, slide:.42, pull:5.75, aside:6, hop:2.6, edge:7, berm:7, gas:.125, stop:-.46, none:-.10, level:.5}
// what the keys do to the steering: a tap steers a little, a held key more and more. Used by the keys and by the test players
export const press = (st,x,dt) => { if (!x) return st*Math.exp(-dt*MAN.back); let y = x*st; if (y < 0) y = Math.min(0, y+dt*MAN.back*2.4); else if (y < MAN.first) y = Math.min(MAN.first, y+dt*MAN.first/.02); else y += dt*MAN.up; return clamp(x*y, -1, 1) }
export const grip = v => Math.min(mix(MAN.a, MAN.fast, sm(17, 30, v)), v*v/MAN.r)
const torque = n => { const x = n/1000; return 56*Math.exp(-(((x-7.4)/4.7)**2))*sm(.6, 3, x) }                                                             // Nm at full throttle
// base directions from heading and pitch
const frame = (h,p) => { const sh = Math.sin(h), ch = Math.cos(h), sp = Math.sin(p), cp = Math.cos(p); return {f:[sh*cp, sp, -ch*cp], n:[-sh*sp, cp, ch*sp], r:[ch, 0, sh]} }
// turn a frame about its up direction (yaw, + right), then its right direction (pitch, + nose up), then about its forward direction (roll, + right)
const turned = (o,y,p,b) => {
  let c = Math.cos(y), s = Math.sin(y), f = lin(o.f, c, o.r, s), r = lin(o.r, c, o.f, -s), n = o.n
  if (p) { c = Math.cos(p); s = Math.sin(p); const f1 = lin(f, c, n, s); n = lin(n, c, f, -s); f = f1 }
  if (b) { c = Math.cos(b); s = Math.sin(b); const r1 = lin(r, c, n, -s); n = lin(n, c, r, s); r = r1 }
  return {f, n, r}
}
const bk = o => Math.abs(o.p) < .7 || Math.abs(wrap(o.p)) < .7 ? Math.asin(clamp(-o.r[1], -1, 1)) : 0
const quat = ({f,n,r}) => {
  const m00 = r[0], m10 = r[1], m20 = r[2], m01 = n[0], m11 = n[1], m21 = n[2], m02 = -f[0], m12 = -f[1], m22 = -f[2], t = m00+m11+m22
  if (t > 0) { const s = .5/Math.sqrt(t+1); return [(m21-m12)*s, (m02-m20)*s, (m10-m01)*s, .25/s] }
  if (m00 > m11 && m00 > m22) { const s = 2*Math.sqrt(1+m00-m11-m22); return [.25*s, (m01+m10)/s, (m02+m20)/s, (m21-m12)/s] }
  if (m11 > m22) { const s = 2*Math.sqrt(1+m11-m00-m22); return [(m01+m10)/s, .25*s, (m12+m21)/s, (m02-m20)/s] }
  const s = 2*Math.sqrt(1+m22-m00-m11); return [(m02+m20)/s, (m12+m21)/s, .25*s, (m10-m01)/s]
}
// where he should touch down behind each gap, metres after its edge
export const WHIP = [.88, .44]                                          // full whip: turned sideways, laid flat (rad)
export const STYLE = {jump1:{yaw:1.0, roll:-.30, dip:.10, w:24}, jump2:{yaw:1.42, roll:-.40, dip:-.46, w:44, peak:.43, rest:.15}, jump3:{yaw:.98, roll:.60, dip:0, w:24, peak:.44, rest:.18}, jump4:{yaw:.75, roll:-.30, dip:-.10, w:24, peak:.40, rest:0}, flip:{yaw:.35, roll:.45, dip:0, w:9}}         // the pilot's own way of flying over a gap: yaw and roll of his whip, dip = nose down along the bike (rad), w = how quickly he throws it
// the lean one sees: at 2 g a real rider would lie on the ground, so big leans are pressed together (rad; bank = how far the road itself leans)
// where he is on the arch of a whip (0..1..rest) and how fast that changes (1/s)
const arch = (S,pk,rest) => { const T = Math.max(.5, S.T0), a = .045, k = clamp(S.airT/T, 0, 1), b = k < pk, d = b ? pk-a : 1-pk, x = clamp((b ? k-a : k-pk)/d, 0, 1), A = b ? 1 : -(1-rest); return [(b ? 0 : 1)+A*(.5-.5*Math.cos(Math.PI*x)), x > 0 && x < 1 ? A*.5*Math.PI/d/T*Math.sin(Math.PI*x) : 0] }
const Zc = id => K.zone(id), CAP = s => 1-.60*sm(Zc('sky1').a-20, Zc('sky1').a+8, s)*(1-sm(Zc('loop').a-6, Zc('loop').a+20, s))-.25*sm(Zc('loop').b-10, Zc('loop').b+10, s)*(1-sm(Zc('sky4').a, Zc('sky4').b, s))   // on the road into the ring he lies less, so that he stays a clear figure
// on the bark of the last bough he stands more upright than the bend asks for: the front tyre stays on top of the wood and in the picture
const BARK = s => 1-.5*sm(Zc('branchB').a-6, Zc('branchB').a+12, s)*(1-sm(Zc('branchB').a+28, Zc('branchB').a+46, s))
const seen = (phi,bank,s=0) => { const c = CAP(s); return (c*Math.tanh((bank+phi*.92)/c)-bank)*BARK(s) }
export const AIM = {jump1:3, jump2:5.5, jump3:4, jump4:4.5}
const GAPS = K.ZONES.filter(z => z.kind === 'gap'), LAST = GAPS[GAPS.length-1]
export const ROLL = typeof window === 'undefined' || /[?&]man\b/.test(window.location?.search || '') ? 4 : 0      // m/s in the first picture of the film: he already pulls away. In the game he stands until somebody rides
export const SKEW = .27                                                 // he stands a little across the road at the start and pulls away with the rear stepped out (rad)
const NEW = (s,v) => ({
  dip:0, dipV:0,
  t:0, s, side:0, v, chi:0, phi:0, phiV:0, beta:s > START+1 ? 0 : SKEW, betaV:0,               // ground: way relative to the road, lean and its speed, rear stepped out
  u:HC-.105, uV:0, p:0, pV:0, xF:.1, xR:.1, FF:900, FR:900,              // height of the middle of mass over the road, pitch of the chassis in the world and its speed, suspension, wheel loads N
  air:0, airT:0, pL:0, landT:9, landV:0, C:[0,0,0], V:[0,0,0], h:0, yaw:0, yawV:0, gap:-1, tl:9, flipOn:0, flip:0, p0:0, T0:1,   // flight
  wF:0, wR:0, oF:v/RF, oR:v/RR, gear:1, shift:0, rpm:IDLE, clutch:1, spun:s > START+1 ? 99 : 0, beta0:s > START+1 ? 0 : SKEW, thr:0, brk:0, pre:0, pop:0, crouch:0, hang:0, look:0,
  aF:0, aR:0, aN:1, crash:0, safe:0, mode:0, endT:0, started:0, load:0,
  am:0, wl:0, Ft:0, weak:false, lead:0, bar:0, rough:0, sl:0, slT:0, slide:0, slid:0, lock:0, letT:9, preL:0, hop:0, landQ:1, landP:0, wob:0, tilt:0, pull:0, sL:0
})
// slow motion of the last flight: quick on the way up, slowest while he hangs upside down, a little quicker out of it, nearly still in the last picture
// at the top of the ring time holds its breath
export const TOPS = s => 1-.24*sm(Zc('loop').a+26, Zc('loop').a+40, s)*(1-sm(Zc('loop').a+52, Zc('loop').a+68, s))
export const SLOW = a => 1-.25*sm(.12, .40, a)-.36*sm(.64, .82, a)+.22*sm(1.04, 1.24, a)-.43*sm(1.38, 1.76, a)
// the last place before s from where the road goes straight on for a moment: there is time to see the bend
const calm = s => { for (let d = 0;d < 26;d++) { let k = 0; for (let j = 0;j < 9;j++) k = Math.max(k, Math.abs(bendR(s-d+j))); if (k < .009) return s-d } return s-26 }
export class Ride {
  constructor(opt={}) {
    this.r = state(); this.inp = {throttle:0, brake:0, steer:0, raw:0, jump:0, lean:0, flip:0}; this.auto = true; this.assist = false; this.pilot = new Pilot(this); this.ev = []; this.acc = 0
    this.S = NEW(START, 0); this.init(this.S); this.away(this.S); this.a = this.b = this.out(this.S)
    if (!opt.plain) this.trace = record()
    this.publish(1, 0)
    if (!opt.plain && typeof window !== 'undefined' && !/[?&]man\b/.test(location.search)) keys(this)
  }
  // put him somewhere. With a trace (always in the game) he gets exactly the state he has there in the film, so test pictures show the film.
  reset(s=START,v) {
    const T = this.trace; this.acc = 0; this.r.cam0 = null
    if (T && s > START+.01) { let i = T.findIndex(q => q.S.s >= s); if (i < 0) i = T.length-1; this.S = copy(T[i].S); this.r.cam0 = T[i].cam }
    else { this.S = NEW(s, s > START+.01 ? v ?? 25 : 0); this.init(this.S); if (s < START+.01) this.away(this.S); if (T) this.r.cam0 = T[0].cam }
    this.pilot.reset(); this.auto = true; Object.assign(this.r, state(), {cam0:this.r.cam0, ev:[], t:this.S.t}); this.a = this.b = this.out(this.S); this.publish(1, 0)
  }
  // the film begins while he pulls away: rear wheel spinning, front wheel a hand above the stones, tail pressed down
  away(S) { if (!ROLL) return; S.v = ROLL; S.oF = ROLL/RF; S.oR = (ROLL+8)/RR; S.rpm = 7600; S.thr = 1; S.spun = 1.5; S.wl = .16; S.p += .17; S.xR = .17; S.xF = .02; S.hang = .5; S.aF = 7; S.gear = 1 }
  restart() { this.reset(START); this.r.cut = true }
  init(S) { const o = K.at(S.s, S.side); S.p = o.p; S.phi = S.beta0*.28; S.h = o.h; S.yaw = rd(ROAD.yo, S.s)+S.chi+S.beta; S.pV = S.v*bendN(S.s); S.gear = S.v < 12 ? (S.v < 2 ? 2 : 1) : S.v < 17 ? 2 : S.v < 23 ? 3 : 4; if (K.isGap(S.s)) { const V = o.zone.vx/Math.cos(o.p); S.v = V; this.leave(S, o) } }
  // time runs slower when he hangs over the clouds at the end. main.js calls this before it moves anything
  warp(dt) { const S = this.S; return dt*(this.r.slow = S.crash ? 1 : !S.air || S.gap !== LAST.i ? TOPS(S.s) : SLOW(S.airT)) }
  // while he nearly stands still the world lives on: petals, clouds, cloth and leaves never run slower than half of real time in the last flight (main.js, film too)
  world(dt,real) { const S = this.S; return S.air && !S.crash && S.gap === LAST.i ? Math.max(dt, real*.5) : dt }
  step(dt) {
    const r = this.r; this.acc += dt; this.ev.length = 0; let n = 0
    while (this.acc >= H && n++ < 400) { this.acc -= H; if (this.auto) this.pilot.drive(this.S, this.inp); else { this.inp.throttle = this.want ?? this.inp.throttle; this.inp.brake = this.wantB ?? this.inp.brake; this.pilot.help(this.S, this.inp) } this.inner(this.S, this.inp); this.a = this.b; this.b = this.out(this.S); if (this.r.cut) this.a = this.b }
    this.publish(this.acc/H, dt)
  }
  push(type,S,v,more) { const o = this.root(S); this.ev.push({type, x:o.O[0], y:o.O[1], z:o.O[2], v, s:S.s, side:S.side, t:S.t, ...more}) }
  // ---------------------------------------------------------------- one inner step
  inner(S,inp) {
    S.t += H; S.landT += H; const live = S.mode === 0 && !S.crash
    const ap = (a,b,k) => a+(b-a)*(1-Math.exp(-H*k)); S.thr = ap(S.thr, live ? clamp(inp.throttle, 0, 1) : 0, 22); S.brk = ap(S.brk, live ? clamp(inp.brake, 0, 1) : 0, 18)
    if (!S.started && S.thr > .3) { S.started = 1; this.push('start', S, 0) }
    // preload: press down, then let go = pop
    S.letT += H; if (inp.jump && live && (!S.air || S.pre > 0 && S.airT < .09)) S.pre = Math.min(1, S.pre+H*5); else if (S.pre > 0) { S.pop = S.preL = S.pre; S.pre = 0; S.letT = 0; if (S.air && !S.crash && S.airT < .09 && !this.auto) this.hop(S, .7*S.preL) } S.pop = Math.max(0, S.pop-H*7)     // a little too late still counts a little
    // the body goes first: a player's key itself, in the film the bend that comes in a third of a second. The bar answers in the same picture
    const near = S.crash || S.air ? 0 : 1; S.lead = S.crash ? 0 : this.auto ? near*clamp(S.v*S.v*bendR(S.s+S.v*.34)/17, -1, 1) : clamp(inp.raw ?? inp.steer, -1, 1); S.bar = ap(S.bar, S.lead*near*mix(.22, .075, sm(5, 28, S.v))*(this.auto ? .6 : 1), 45); S.wob = S.wob < .004 ? 0 : S.wob*Math.exp(-H/.34)
    if (S.crash) this.tumble(S); else if (S.air) this.fly(S, inp); else this.roll(S, inp)
    this.engine(S)
    const cr = S.crash ? 0 : S.air ? mix(-.75, .25, sm(.55, .08, S.tl))*sm(0, .25, S.airT) : clamp((S.aN-1)*.30, -.5, .8)+S.pre*.75-S.pop*.8, hg = S.crash ? 0 : clamp(S.aF*.085+Math.max(0, S.p < Math.PI ? -S.p : 0)*.9-S.brk*.4+(inp.lean < 0 ? .5 : 0), -1, 1)
    S.crouch = ap(S.crouch, clamp(cr, -1, 1), 11); S.hang = ap(S.hang, hg, 7)
    const lk = S.air ? clamp(-S.yaw-S.yawV*.22, -1.2, 1.2) : clamp(bendR(S.s+7)*13-S.beta*.8, -.9, .9); S.look = ap(S.look, lk, 6)
    S.wF += S.oF*H; S.wR += S.oR*H
  }
  roll(S,inp) {
    const o = K.at(S.s, S.side), z = o.zone, gapN = z.kind === 'gap', kn = bendN(S.s), kr = bendR(S.s), v = S.v, gN = G*o.n[1]+v*v*kn, sF = S.s+W2, sR = S.s-W2
    // wheels: how deep the ground presses them in
    const edge = z.kind === 'gap' ? z.a : 1e9, zF = K.zoneAt(sF), off = Math.abs(S.side) > o.w+(this.auto || this.assist ? .25 : .45), gF = !off && zF.kind !== 'gap', gR = !off && !(sR > edge)
    const d = wrap(S.p-o.p), ru = S.rough ? .030*S.rough : 0, hF = gF ? .5*kn*W2*W2+bump(sF, S.side, z.kind)+ru*vn(sF*3.7) : -9, hR = gR ? .5*kn*W2*W2+bump(sR, S.side, z.kind)+ru*vn(sR*3.7) : -9
    const free = Math.exp(-H/.075), xF0 = S.xF, xR0 = S.xR, gFx = hF-(S.u-HC+W2*d), gRx = hR-(S.u-HC-W2*d); S.xF = clamp(Math.max(gFx, xF0*free), 0, .31); S.xR = clamp(Math.max(gRx, xR0*free), 0, .31)
    const spring = (x,x0,on) => { if (!on) return 0; const w = (x-x0)/H; return Math.max(0, 8300*x+98000*x*x*x+(x > .20 ? 300000*(x-.20)*(x-.20) : 0)+(w > 0 ? 960 : 1500)*clamp(w, -4, 6)) }
    const FF = spring(S.xF, xF0, gFx > 0), FR = spring(S.xR, xR0, gRx > 0); S.FF += (FF-S.FF)*(1-Math.exp(-H/.03)); S.FR += (FR-S.FR)*(1-Math.exp(-H/.03)); if (S.u < HC-.32) { S.u = HC-.32; S.uV = Math.max(0, S.uV) }
    // rear tyre: petals on wet stone hold little until the knobs have dug through (that is the spin at the start)
    const mu = Math.min(mix(.25, 1.35, sm(.9, 3.4, S.spun)), ROLL && S.t < 1.2 && S.s < START+12 ? .78+.5*sm(.5, 1.2, S.t) : 9), sl = S.oR*RR-v, Ft = S.FR*mu*Math.tanh(sl/(.45+.05*v)); if (S.spun < 30) S.spun += Math.max(0, sl)*H; S.Ft = Ft
    const man = !this.auto && !this.assist, ask = clamp(inp.steer, -1, 1), Fb = Math.max(0, S.brk*M*9*Math.min(1, (S.FF+S.FR)/(M*G))*Math.tanh(v*2)+(S.lock ? Math.min(0, Ft) : 0)), drag = .36*v*v+22*Math.tanh(v)+(man ? M*(MAN.slide*v*S.sl*Math.abs(Math.sin(S.beta))+MAN.scrub*sm(.5, 1, Math.abs(ask))*sm(14, 25, v)+MAN.top[1]*Math.max(0, v-MAN.top[0])) : 0), aT = (Ft-Fb-drag)/M, aF = aT-G*o.f[1]; S.v = Math.max(0, v+aF*H); S.aF += (aF-S.aF)*(1-Math.exp(-H*14))
    // up and down, pitch
    const push = -S.pre*650+S.pop*(S.pop > 0 ? 1500 : 0); S.uV += ((FF+FR+push*(FR > 0 ? 1 : 0))/M-gN)*H; S.u += S.uV*H
    // (weight back and gas: the front wheel comes up, WHEEL = nose up in rad at full weight back)
    const up = inp.lean < -.2 && S.thr > .4 ? WHEEL*-inp.lean : 0; S.wl = (S.wl || 0)+(up-(S.wl || 0))*(1-Math.exp(-H*(up ? 7 : 4.5))); const want = S.wl, wh = sm(0, .10, S.wl), high = man ? sm(.12, .45, d-want) : 0, mx = (man ? 430+2600*high : 640)+1900*wh, hold = clamp(-(d-want)*(man ? mix(1500, 4200, Math.max(wh, high)) : 4200)-(S.pV-v*kn)*620-wh*Math.min(0, W2*(FF-FR)+(Ft-Fb)*S.u*.72), -mx, mx)
    S.pV += (W2*(FF-FR)+(Ft-Fb)*S.u*(man ? .85 : .72)+hold)/I*H; S.p += S.pV*H; S.aN += ((FF+FR)/M/G-S.aN)*(1-Math.exp(-H*30))
    // lean and way. The lean that belongs to a curve is the one in which gravity and curve pull the bike straight down into its tyres
    const spd0 = sm(4, 10, v), gE = Math.max(5, gN), vt = v*Math.sin(S.chi), wv = 6.5, vw = clamp(inp.steer, -1, 1)*wv; let a = v*v*bendR(S.s+v*.20)+5.5*(vw-vt)
    if (man) a = (ask*grip(v)*(1+.10*S.sl)+ask*Math.max(0, -G*o.r[1]*Math.sign(ask))*spd0)*(1-.45*S.wob)     // a banked bend carries him
    else if (!this.auto && z.kind !== 'gap') { const rm = Math.max(.3, o.w-.9), lo = -1.9*(rm+S.side), hi = 1.9*(rm-S.side); a = v*v*bendR(S.s+v*.20)+5.5*(clamp(vw*.7-(Math.abs(vw) < .5 ? S.side*1.1 : 0), lo, hi)-vt) }   // a player is kept on the road
    const lim = o.w-.55, over = Math.abs(S.side+vt*.3)-lim; if (over > 0 && z.kind !== 'gap' && !man) a -= Math.sign(S.side)*Math.min(14, over*22)
    // the last half metre before the edge is rough and loose: the tyre digs in, the bike shakes and gets slower. Steering back bites better there, and what he slides outwards is braked by the heap of earth he pushes up
    S.rough = man && z.kind !== 'gap' ? sm(o.w-.62, o.w-.05, Math.abs(S.side)) : 0; if (S.rough > 0) { const sg = Math.sign(S.side), out = vt*sg; S.v = Math.max(0, S.v-MAN.edge*S.rough*sm(3, 9, v)*H); if (out > 0) a -= sg*Math.min(MAN.berm, out*5)*S.rough; if (a*sg < 0) a *= 1+.25*S.rough }
    const spd = sm(1.5, 7, v), pt = clamp(Math.atan2(a+G*o.r[1], gE), -1.02, 1.02)*spd; { const w = MAN.lean*mix(1.06, .92, sm(10, 32, v)); S.phiV += ((man ? w*w : 70)*(pt+(man ? .20*S.wob*Math.sin(S.t*23) : 0)-S.phi)-(man ? 2*MAN.damp*w : 15)*S.phiV)*H } S.phi += S.phiV*H
    const aR = gN > 1 ? clamp(gN, 0, 60)*Math.tan(S.phi)-G*o.r[1] : 0; S.aR += (aR-S.aR)*(1-Math.exp(-H*14))
    S.am = man ? (S.am || 0)+(a-(S.am || 0))*(1-Math.exp(-H*MAN.q)) : aR
    if (v > .3) { S.chi += (spd*S.am/Math.max(v, 3)-v*kr*spd)*H; S.chi *= Math.exp(-H*(spd < 1 ? 6*(1-spd) : 0)); if (man) S.chi = clamp(S.chi, -MAN.chi, MAN.chi) }
    const yo = rd(ROAD.yo, S.s); S.side += v*Math.sin(S.chi)*H; S.s += v*Math.cos(S.chi)*Math.cos(yo)/Math.max(.5, 1-S.side*kr)*H
    const kick = sm(2, 9, sl)*(v < 9 ? 1 : .25), bm = this.side(S, inp, man, z), bt = bm*spd+kick*.085*Math.sin(S.t*7.4+.9)+S.beta0*(1-sm(3, 12, v)); { const c = man && ask*S.beta < -.02 ? 1.5 : 1; S.betaV += (60*c*(bt-S.beta)-12*Math.sqrt(c)*S.betaV)*H*(v < .02 && S.t < .1 ? 0 : 1) } S.beta += S.betaV*H     // steering against the slide catches it sooner
    S.slide = gR && spd > .5 ? v*Math.max(0, Math.sin(Math.abs(S.beta)-.10)) : 0; if (S.rough > .15 && v > 4) S.slide = Math.max(S.slide, 1+3.2*S.rough); if (!S.slid && S.slide > 1.6) { S.slid = 1; this.push('slide', S, S.slide) } else if (S.slid && S.slide < .9) { S.slid = 0; this.push('grip', S, S.slide) }
    S.oF += (v/RF-S.oF)*(gFx > 0 ? 1-Math.exp(-H*60) : 0)
    S.h = o.h; S.yaw = yo+S.chi+S.beta; S.tl = 9
    if (z.kind !== 'gap' && !z.crisp && S.s > z.a+6 && Math.abs(S.side) < o.w-.6) S.safe = z.i
    if (z.kind !== 'gap') S.spot = S.s
    if (z.kind === 'gap' && sR > z.a) this.leave(S, o); else if (off) this.fall(S, 'edge'); else if (man && Math.abs(S.beta) > .98) this.fall(S, 'slide')
    if (S.s > K.LEN-3) S.mode = 2
  }
  // how far the rear steps out (rad). In the film it belongs to the bend. A player brings it out himself: gas in a full bend, or the brake while he steers. Much too fast for the bend: it goes too, so that he sees the mistake before he leaves the road. The brake held through a whole bend throws him down
  side(S,inp,man,z) {
    const v = S.v, ring = z.id === 'loop' ? 0 : 1, g = S.aR*(.55+.6*S.thr), nx = K.ZONES[z.i+1], lip = nx && nx.kind === 'gap' ? sm(1.5, 13, z.b-S.s) : 1
    if (!man) { S.sl = 0; S.lock = 0; return this.auto ? mix(clamp(g*.0095, -.27, .27), clamp(g*.024, -.35, .35), ring*lip) : clamp(g*.0095, -.27, .27) }
    const x = clamp(inp.steer, -1, 1), k = Math.abs(x), full = sm(.6, 1, k), stop = sm(.15, .6, S.brk)*sm(.2, .6, k)*sm(4, 10, v)*ring, gas = full*sm(.5, .95, S.thr)*sm(7, 14, v)*ring, hot = full*sm(23, 33, v)*ring
    S.lock = sm(.35, .8, S.brk)*sm(.2, .55, k)*ring; const want = clamp(.55*gas+.45*hot+stop, 0, 1); S.sl += (want-S.sl)*(1-Math.exp(-H*(want > S.sl ? 7 : 5))); S.slT = stop > .5 ? S.slT+H : Math.max(0, S.slT-H*3)
    return clamp(g*.0095, -.27, .27)+(x > 0 ? 1 : -1)*(MAN.slide*S.sl+.55*sm(.75, 1.5, S.slT)*stop)
  }
  // the push upwards from a well timed preload
  hop(S,q) { S.hop = q; const o = K.at(Math.min(S.s, K.ZONES[S.gap].a-.01)); S.V = lin(S.V, 1, o.n, MAN.hop*q); S.pull = Math.max(0, S.pull-1) }
  // lean and yaw on the road, said as the angles of a flight: nothing turns in the picture in which he goes over the edge
  stance(S,F) { const r0 = [Math.cos(S.h), 0, Math.sin(S.h)], sy = clamp(dot(F.f, r0), -.999, .999), y = Math.asin(sy), f0 = lin(F.f, 1/Math.cos(y), r0, -sy/Math.cos(y)), p = Math.atan2(f0[1], f0[0]*Math.sin(S.h)-f0[2]*Math.cos(S.h)), B0 = frame(S.h, p), r1 = lin(r0, Math.cos(y), B0.f, -sy); S.yaw = y; S.phi = Math.atan2(-dot(F.r, B0.n), dot(F.r, r1)); S.p = p+(S.xR-S.xF)/L; S.dip = S.dipV = 0 }
  // from the road into the air
  leave(S,o) {
    const h = this.root(S), F = h.B; S.C = lin(h.O, 1, F.n, HC-(S.xF+S.xR)/2); S.V = lin(h.V || F.f, S.v, o.n, clamp(S.uV, -1.5, 2)); S.air = 1; S.airT = 0; S.gap = o.zone.i; S.h = Math.atan2(S.V[0], -S.V[2]); S.aN = 0; S.flipOn = 0; S.flip = 0; S.dip = S.dipV = 0; S.pull = S.pullS = 0; S.slide = S.sl = S.slT = S.lock = 0; if (S.slid) { S.slid = 0; this.push('grip', S, 0) }
    S.hop = S.pre > 0 ? 0 : S.preL*sm(.22, .05, S.letT); S.preL = 0; if (!this.auto && S.hop > 0) this.hop(S, S.hop)
    // the same stance, now counted from the flight instead of from the road
    const r0 = [Math.cos(S.h), 0, Math.sin(S.h)], sy = clamp(dot(F.f, r0), -1, 1), y = Math.asin(sy), f0 = lin(F.f, 1/Math.cos(y), r0, -sy/Math.cos(y)), p = Math.atan2(f0[1], f0[0]*Math.sin(S.h)-f0[2]*Math.cos(S.h)), B0 = frame(S.h, p), r1 = lin(r0, Math.cos(y), B0.f, -sy)
    S.yawV = S.betaV; S.phiV *= .8; S.yaw = y; S.phi = Math.atan2(-dot(F.r, B0.n), dot(F.r, r1)); S.p = p+(S.xR-S.xF)/L
    const f = this.flight(S); S.T0 = f ? f.T : 9; S.pL = f ? S.v*1.05*bendN(f.o.s) : 0; S.tl = S.T0; S.tilt = this.auto ? 0 : mix(-.40, MAN.gas, S.thr); this.push('takeoff', S, S.v, {hop:S.hop})
  }
  // the flight that needs the smallest push from the speed he has now to the place where he should land
  flight(S) {
    const z = K.ZONES[S.gap]; if (z === LAST) return null; if (!this.auto && !this.assist) return this.reach(S, z); const sL = z.b+(AIM[z.id] ?? 4), side = clamp(S.side, -.9, .9)*.5, o = K.at(sL, side, HC-.02), dx = o.x-S.C[0], dy = o.y-S.C[1], dz = o.z-S.C[2]; let bT = 0, bd = 1e9
    const cost = T => { const a = dx/T-S.V[0], b = (dy+.5*G*T*T)/T-S.V[1], c = dz/T-S.V[2]; return a*a+b*b+c*c }, t0 = Math.hypot(dx, dz)/Math.max(6, Math.hypot(S.V[0], S.V[2]))
    let lo = t0*.6, hi = t0*1.5; for (let i = 0;i < 40;i++) { const a = lo+(hi-lo)*.382, b = lo+(hi-lo)*.618; if (cost(a) < cost(b)) hi = b; else lo = a } bT = (lo+hi)/2; bd = Math.sqrt(cost(bT))
    return {T:bT, d:bd, V:[dx/bT, (dy+.5*G*bT*bT)/bT, dz/bT], pL:o.p, o}
  }
  // a player: the smallest push that still brings him onto the road behind the gap, anywhere between its first metres and its far end, rather on the slope than on the flat. Who jumps well needs next to none
  reach(S,z) {
    const n = K.ZONES[z.i+1], a = z.b+2.6, b = Math.min(z.b+(AIM[z.id] ?? 4)+22, n.b-2, K.ZONES[z.i+2]?.kind === 'gap' ? n.b-9 : 1e9), left = Math.max(0, MAN.pull-S.pull), hz = Math.hypot(S.V[0], S.V[2]) || 1, across = S.ac = [-S.V[2]/hz, 0, S.V[0]/hz]; let best = null
    for (let i = 0;i <= 14;i++) { const sL = mix(a, b, i/14), m = K.at(sL, 0, HC-.02), dx = m.x-S.C[0], dz = m.z-S.C[2], hv = Math.max(6, Math.hypot(S.V[0], S.V[2])), t0 = Math.hypot(dx, dz)/hv
      for (let j = -4;j <= 4;j++) { const T = t0*(1+j*.05), px = S.C[0]+S.V[0]*T-m.x, pz = S.C[2]+S.V[2]*T-m.z, w = Math.max(.3, m.w*.32), side = clamp(px*m.r[0]+pz*m.r[2], -w, w), o = K.at(sL, side, HC-.02), V = [(o.x-S.C[0])/T, (o.y-S.C[1]+.5*G*T*T)/T, (o.z-S.C[2])/T], e = [V[0]-S.V[0], V[1]-S.V[1], V[2]-S.V[2]], ds = dot(e, across), d = Math.hypot(...e), dl = Math.sqrt(Math.max(0, d*d-ds*ds)), hard = -(V[0]*o.n[0]+(V[1]-G*T)*o.n[1]+V[2]*o.n[2]), cost = d+.20*Math.max(0, hard-3)+(dl > left ? 3*(dl-left) : 0); if (!best || cost < best.cost) best = {cost, T, d, dl, ds, V, pL:o.p, o, sL} } }
    S.sL = best.sL; return best
  }
  fly(S,inp) {
    const z = K.ZONES[S.gap]; S.airT += H
    const man = !this.auto && !this.assist
    if (S.airT < .3 && z !== LAST && (!man || S.airT < .004 || (S.fn = (S.fn || 0)+1)%6 === 0)) { const f = this.flight(S); if (f && f.T > .15) { const k = Math.min(1, 5.5/f.d)*(1-Math.exp(-H/.05)); if (man) { const e = lin(f.V, 1, S.V, -1), q = 1-Math.exp(-H*6/.05), kl = Math.min(q, Math.max(0, MAN.pull-S.pull)/Math.max(.01, f.dl)), ks = Math.min(q, Math.max(0, MAN.aside-S.pullS)/Math.max(.01, Math.abs(f.ds))); S.pull += kl*f.dl; S.pullS += ks*Math.abs(f.ds); S.V = lin(lin(S.V, 1, e, kl), 1, S.ac, (ks-kl)*f.ds) } else S.V = lin(S.V, 1-k, f.V, k); S.T0 = f.T+S.airT; S.tl = f.T } else S.tl = Math.max(0, S.T0-S.airT) } else if (z === LAST && S.airT < .35) { const o = K.at(S.s), a = dot(S.V, o.r)-(-S.side*.8); S.V = lin(S.V, 1, o.r, -a*(1-Math.exp(-H/.07))); S.tl = 9 } else S.tl = z === LAST ? 9 : Math.max(0, S.T0-S.airT)
    const V = S.V; V[1] -= G*H*.5; S.C = lin(S.C, 1, V, H); V[1] -= G*H*.5; S.v = Math.hypot(V[0], V[1], V[2]); S.h = Math.atan2(V[0], -V[2])
    const pv = Math.atan2(V[1], Math.hypot(V[0], V[2])), zl = z === LAST ? null : K.at(man && S.sL ? S.sL : z.b+(AIM[z.id] ?? 4))
    // pitch: nose follows the flight, a bit high first, and meets the landing. Backflip: one whole turn that is ready before the wheels touch
    if (inp.flip > .5 && !S.flipOn && S.airT < (S.gap === LAST.i ? 1 : man ? 9 : .5)) { S.flipOn = 1; S.p0 = S.p; S.flipT = S.airT }
    if (S.flipOn) {
      const T = z === LAST ? 1.58 : Math.max(1.2, S.T0-.25-S.flipT), e = zl ? wrap(zl.p) : -.36, k = clamp((S.airT-S.flipT)/T, 0, 1), f = k-Math.sin(TAU*k)/TAU*.5, pt = S.p0+(TAU+e-S.p0)*f, w = 90; S.pV += (w*(pt-S.p)-2*Math.sqrt(w)*S.pV+0)*H*sm(0, .25, S.airT-S.flipT+.05); S.p += S.pV*H; S.flip = Math.max(0, S.p-S.p0)
    } else if (man) {                                                       // a player turns the bike himself: gas lifts the nose, the brake drops it, without gas it sinks slowly. By itself it only follows its flight and a part of the slope it comes down on
      const to = mix(MAN.none, MAN.gas, S.thr)+(MAN.stop-MAN.none)*S.brk; S.tilt += (to-S.tilt)*(1-Math.exp(-H*(S.brk > .3 ? 12 : S.thr > .3 ? 9 : 2.5))); const own = pv < 0 ? pv*.94+.05 : pv*.72+.05, pt = (zl ? mix(own, wrap(zl.p)+.02, MAN.level*sm(.9, .15, S.tl)) : own)+S.tilt*(zl ? 1 : .6), e = wrap(S.p)-pt; S.pV += (-70*e-14.5*S.pV)*H; S.p += S.pV*H
    } else if (zl && S.tl < .95) { const T = Math.max(.06, S.tl), e = wrap(zl.p)+.02-wrap(S.p); S.pV += clamp(6*e/T/T-(4*S.pV+2*S.pL)/T, -40, 40)*H; S.p += S.pV*H }   // smoothest way to meet the landing exactly
    else { const pt = pv*.72+.13+clamp(inp.lean, -1, 1)*-.25, e = wrap(S.p)-pt; S.pV += (-17*e-7.6*S.pV)*H; S.p += S.pV*H }
    // whip: the bike is thrown sideways under him, and back straight before the ground comes (he helps himself in the last half second)
    const wh = clamp(inp.steer, -1, 1)*(S.flipOn ? .25 : 1), T = S.tl, st = this.auto ? STYLE[z.id] : null
    const ar = st && st.peak && !S.flipOn ? st : null
    if (ar) {                                                            // the film: one single arch through the whole flight. It rises until `peak` (share of the flight), falls back evenly and leaves `rest` of the turn for the ground, where it slides away
      const ty = arch(S, ar.peak, ar.rest), tr = arch(S, ar.peak+.04, 0), W = 130, C = 2*Math.sqrt(W), q = TRICK[z.id].whip
      S.yawV += (W*(q*ar.yaw*ty[0]-S.yaw)+C*(q*ar.yaw*ty[1]-S.yawV))*H; S.phiV += (W*(q*ar.roll*tr[0]-S.phi)+C*(q*ar.roll*tr[1]-S.phiV))*H
    } else if (man) {                                                       // thrown out while the key is held, back by itself when it is let go. Nobody straightens it before the ground
      const hold = Math.abs(wh) > .15, w = hold ? 24 : 60, c = 1.72*Math.sqrt(w); S.yawV += (w*(wh*WHIP[0]-S.yaw)-c*S.yawV)*H; S.phiV += (w*(wh*WHIP[1]-S.phi)-c*S.phiV)*H
    } else if (zl && (T < .5 || T < 1.0 && Math.abs(wh) < .15)) { const q = Math.max(.12, T-.10); S.yawV += clamp(-6*S.yaw/q/q-4*S.yawV/q, -30, 30)*H; S.phiV += clamp(-6*S.phi/q/q-4*S.phiV/q, -30, 30)*H }
    else { const w = st ? st.w : 15, c = 1.78*Math.sqrt(w); S.yawV += (w*(wh*(st ? st.yaw : WHIP[0])-S.yaw)-c*S.yawV)*H; S.phiV += (17*(wh*(st ? st.roll : WHIP[1])-S.phi)-7.4*S.phiV)*H }
    if (ar) { const td = arch(S, ar.peak+.08, 0), W = 90, C = 2*Math.sqrt(W); S.dipV += (W*(ar.dip*td[0]-S.dip)+C*(ar.dip*td[1]-S.dipV))*H; S.dip += S.dipV*H } else { const g = st && inp.lean > 0 && T > 1 ? st.dip : 0; if (T < 1 && zl) { const q = Math.max(.12, T-.10); S.dipV += clamp(-6*S.dip/q/q-4*S.dipV/q, -30, 30)*H } else S.dipV += (40*(g-S.dip)-11.3*S.dipV)*H; S.dip += S.dipV*H }
    S.yaw += S.yawV*H; S.phi += S.phiV*H
    const fr = Math.exp(-H/.075); S.xF *= fr; S.xR *= fr; S.aN += (0-S.aN)*(1-Math.exp(-H*30)); S.aF += (0-S.aF)*(1-Math.exp(-H*10)); S.aR += (0-S.aR)*(1-Math.exp(-H*10)); S.oF *= Math.exp(-H*.12); S.FF = S.FR = 0; S.Ft = 0; S.uV = 0; S.chi = 0; S.am = 0
    // where over the road is he? The place on the planned line
    const O = this.root(S).O; for (let i = 0;i < 2;i++) { const o = K.at(S.s), e = (O[0]-o.x)*o.f[0]+(O[1]-o.y)*o.f[1]+(O[2]-o.z)*o.f[2]; S.s = clamp(S.s+clamp(e, -2, 2), z.a+.01, K.LEN-2) }
    const o = K.at(S.s), e = [S.C[0]-o.x, S.C[1]-o.y, S.C[2]-o.z], u = dot(e, o.n); S.side = (O[0]-o.x)*o.r[0]+(O[1]-o.y)*o.r[1]+(O[2]-o.z)*o.r[2]
    if (o.zone.kind !== 'gap') { const d = wrap(S.p-o.p), gh = .5*bendN(S.s)*W2*W2, turn = S.flipOn && !this.auto, hc = turn ? HC*Math.abs(Math.cos(d)) : HC, wd = W2*(turn ? Math.sin(d) : d), low = Math.max(gh+bump(S.s+W2, S.side, o.zone.kind)-(u-hc+wd), gh+bump(S.s-W2, S.side, o.zone.kind)-(u-hc-wd)); if (low > .002 && dot(S.V, o.n) < -.3 || low > .3) this.land(S, o, u) }
    else if ((z !== LAST || S.weak) && u < -7) this.fall(S, 'short')
    if (z === LAST && (S.airT > 6 || S.C[1] < K.CLOUD_Y-12) && !S.mode) { S.mode = 2; this.push('end', S, 0) }
  }
  land(S,o,u) {
    const man = !this.auto && !this.assist; if (man && u < .12) return this.fall(S, 'short')      // his middle is already below the edge: he has hit the front of it
    const V = S.V, vn = dot(V, o.n), vf = dot(V, o.f), vr = dot(V, o.r), pe = wrap(S.p-o.p), lim = man ? .80 : 1.1; if (Math.abs(S.side) > o.w+.2) return this.fall(S, 'edge'); if (Math.abs(pe) > lim) return this.fall(S, pe > 0 ? 'tail' : 'nose'); if (Math.abs(S.yaw) > (man ? .98 : 1.1)) return this.fall(S, 'crooked')
    const h = this.root(S), F = h.B, y = Math.atan2(dot(F.f, o.r), dot(F.f, o.f)), d = Math.asin(clamp(dot(F.f, o.n), -1, 1)), T = turned({f:o.f, n:o.n, r:o.r}, y, d, 0), b = Math.atan2(-dot(F.r, T.n), dot(F.r, T.r)), bank = bk(o)
    S.landV = Math.max(0, -vn); S.landT = 0; S.landP = pe; S.landQ = clamp((1-sm(.12, .50, Math.abs(pe)))*(1-sm(.16, man ? .95 : .70, Math.abs(y)))*(1-.5*sm(7, 15, S.landV))*(S.thr > .3 ? 1 : .86), 0, 1); S.air = 0; S.airT = 0; S.u = (h.O[0]-o.x)*o.n[0]+(h.O[1]-o.y)*o.n[1]+(h.O[2]-o.z)*o.n[2]+HC-(S.xF+S.xR)/2; S.uV = vn; S.v = Math.hypot(vf, vr)*(man ? 1-.34*sm(.85, .10, S.landQ) : 1); S.chi = Math.atan2(vr, vf)*(man ? .5 : 1); S.p = o.p+d+(S.xR-S.xF)/L; S.beta = y-S.chi-rd(ROAD.yo, S.s); S.betaV = S.yawV; { const c = CAP(S.s); S.phi = (c*Math.atanh(clamp((b+bank)/c, -.95, .95))-bank)/.92 } S.dip = S.dipV = 0; S.flipOn = 0; S.flip = 0; S.oF = S.v/RF; if (man) { S.wob = sm(.62, .12, S.landQ); S.phiV += S.wob*2.2*(Math.sign(S.yaw) || 1) } this.push('land', S, S.landV, {q:S.landQ, p:S.landP})
  }
  // off the road: he falls for a moment. Who rode over the edge starts again a few metres before that place, who missed a jump or fell out of the ring gets his run-up again
  fall(S,why='edge') { if (S.crash) return; S.slide = S.slid = S.sl = S.lock = S.wob = 0; const o = this.root(S); S.off = !S.air && !this.auto && K.zoneAt(S.s).kind !== 'gap' && K.zoneAt(S.s).id !== 'loop' ? 1 : 0; if (!S.air) { S.C = lin(o.O, 1, o.B.n, HC-(S.xF+S.xR)/2); S.V = lin(o.B.f, S.v*.9, o.B.n, 1); this.stance(S, o.B) } S.crash = 1e-6; S.air = 1; S.gap = K.zoneAt(S.s).kind === 'gap' ? K.zoneAt(S.s).i : S.gap; this.push('crash', S, S.v, {why}) }
  tumble(S) {
    S.crash += H; S.V[1] -= G*H; S.V = lin(S.V, Math.exp(-H*.5), S.V, 0); S.C = lin(S.C, 1, S.V, H); S.v = Math.hypot(...S.V); S.p += 3.2*H; S.phi += 2.1*H; S.yaw += 1.3*H; S.xF *= Math.exp(-H*8); S.xR *= Math.exp(-H*8)
    if (S.crash > 1.15) { const z = K.ZONES[S.safe] || K.ZONES[0], g = [...K.ZONES].reverse().find(y => y.kind === 'gap' && y.b <= S.spot), s0 = S.off ? Math.max(START, calm(S.spot-MAN.again), g ? g.b+5 : 0) : Math.max(START, z.a+Math.min(8, (z.b-z.a)*.4)), nx = K.ZONES.find(y => y.kind === 'gap' && y.a > s0); if (S.off && nx && nx.a-s0 < 70) S.miss = nx.i
      const q = {...NEW(s0, S.off ? MAN.v : this.auto || this.assist ? 18 : 23), t:S.t, wF:S.wF, wR:S.wR, safe:S.safe, started:1, spun:99}; Object.assign(S, q); this.init(S); this.r.cut = true; this.push('back', S, 0) }
  }
  engine(S) {
    const g = S.gear, k = GEAR[g], free = S.air || S.FR < 40, w = S.oR*k*60/TAU, launch = S.v < 7 && !S.air
    S.shift = Math.max(0, S.shift-H); const cut = S.shift > 0 ? 1 : 0, lim = S.rpm > LIMIT ? 0 : 1, thr = cut ? 0 : S.thr*lim
    // clutch slips at the start so that the engine never dies; after that wheel and engine are one
    const want = Math.max(w, launch ? mix(IDLE, 7600, S.thr) : IDLE); S.rpm += (want-S.rpm)*(1-Math.exp(-H*(launch ? 24 : 45))); if (S.thr < .05 && w < IDLE) S.rpm += (IDLE-S.rpm)*(1-Math.exp(-H*5))
    const T = torque(S.rpm)*thr*(this.auto ? .9 : .79)-(S.thr < .08 ? 5+S.rpm*.0011 : 2)*Math.tanh(w/500), J = 1.0+.0095*k*k*.55; S.oR = Math.max(0, S.oR+(T*k-(S.Ft || 0)*RR-(free ? S.brk*160*Math.tanh(S.oR) : S.lock*620*Math.tanh(S.oR*.3)))/J*H); S.load += ((T > 0 ? T/44 : 0)-S.load)*(1-Math.exp(-H*30))
    const vg = S.air ? S.rpm : S.v/RR*k*60/TAU; if (!S.shift && !S.air) { if (vg > 10300 && g < 5) { S.gear++; S.shift = .075; this.push('shift', S, 1) } else if (vg < 6300 && g > 1 && S.v > 6) { S.gear--; S.shift = .06; this.push('shift', S, -1) } }
    S.clutch = launch ? 1-sm(2, 7, S.v) : cut
  }
  // ---------------------------------------------------------------- what the others see
  // the frame of the bike: both tyres on its floor
  root(S) {
    if (S.air) { const B = turned(frame(S.h, S.p-(S.xR-S.xF)/L), S.yaw, S.dip, S.phi); return {B, O:lin(S.C, 1, B.n, -(HC-(S.xF+S.xR)/2))} }
    const o = K.at(S.s, S.side); this.bank = bk(o); const d = wrap(S.p-o.p), yF = S.u-HC+W2*d+S.xF, yR = S.u-HC-W2*d+S.xR, B = turned({f:o.f, n:o.n, r:o.r}, S.yaw, Math.atan2(yF-yR, L), seen(S.phi, bk(o), S.s)), y = (yF+yR)/2
    return {B, O:[o.x+o.n[0]*y, o.y+o.n[1]*y, o.z+o.n[2]*y], yF, V:turned(o, S.chi+rd(ROAD.yo, S.s), 0, 0).f}
  }
  out(S) {
    const {B,O,yF,V} = this.root(S), v = S.air ? S.V : lin(V, S.v, B.n, S.uV)
    const st = S.air ? (S.yaw+S.yawV*.10)*-.25 : S.v < 1.5 && S.beta0 ? -S.beta*.7 : clamp(L*(S.aR/Math.max(16, S.v*S.v))-S.beta*.9-S.phiV*(this.auto ? .05 : .008)+(vn(S.t*13)-.5)*.02*sm(2, 20, S.v), -.6, .6)+S.bar+(S.wob ? .16*S.wob*Math.sin(S.t*23+.6) : 0)
    return {rough:S.air ? 0 : S.rough, lead:S.lead, bar:S.bar, slide:S.slide, lock:S.air ? 0 : S.lock, pre:S.pre, hop:S.hop, landQ:S.landQ, landP:S.landP, wob:S.wob, t:S.t, s:S.s, side:S.side, v:S.v, airT:S.air && !S.crash ? S.airT : 0, landT:S.air ? 0 : S.landT, landV:S.landV, x:O[0], y:O[1], z:O[2], q:quat(B), vx:v[0], vy:v[1], vz:v[2], lean:S.air ? S.phi : seen(S.phi, this.bank || 0, S.s), steer:st, wF:S.wF, wR:S.wR, slip:S.air ? 0 : S.oR*RR-S.v, susF:clamp(S.xF, 0, .3), susR:clamp(S.xR, 0, .3), throttle:S.thr, brake:S.brk, rpm:S.rpm, clutch:S.clutch, crouch:S.crouch, whip:S.air ? S.yaw : 0, flip:S.flip, aF:S.aF, aN:S.aN, aR:S.aR, hang:S.hang, look:S.look, toLand:S.air ? S.tl : 9, drift:S.air ? 0 : S.beta, wheelie:S.air ? 0 : Math.max(0, yF), load:S.load,
      air:!!S.air, gear:S.gear, mode:S.crash ? 'crash' : S.mode === 2 ? 'end' : 'play'}
  }
  publish(k,dt) {
    const r = this.r, a = this.a, b = this.b; for (const n in b) { const x = b[n]; if (typeof x === 'number' && n !== 'gear') r[n] = a[n]+(x-a[n])*k; else if (n !== 'q') r[n] = x }
    if (b.landT < a.landT) r.landT = b.landT; if (b.airT < a.airT) r.airT = b.airT
    const s = a.q[0]*b.q[0]+a.q[1]*b.q[1]+a.q[2]*b.q[2]+a.q[3]*b.q[3] < 0 ? -1 : 1, q = [0, 1, 2, 3].map(i => a.q[i]*s+(b.q[i]-a.q[i]*s)*k), l = Math.hypot(...q); r.q = q.map(x => x/l)
    r.ev = this.ev.slice(); r.cut = r.cut && dt === 0
  }
}
const copy = S => ({...S, C:[...S.C], V:[...S.V]})
// play the whole ride once at the start (about .2 s): every test picture can then begin in the middle of the film
let TR = null
export function record() {
  if (TR) return TR; const R = new Ride({plain:true}), C = new Cam(null), out = [], f = 1/120
  let dt = f; for (let i = 0;i < 120*60;i++) { C.update(dt, R.r); if (i%2 === 0) out.push({S:copy(R.S), cam:C.save(), t:R.r.t}); dt = R.warp(f); R.step(dt); if (R.r.mode === 'end' || R.r.airT > 3.4 && R.S.gap === LAST.i) break }
  return TR = out
}
// ---------------------------------------------------------------- keyboard and gamepad
function keys(R) {
  const D = {}, own = /^(Key[WASDR]|Arrow(Up|Down|Left|Right)|Space|Shift(Left|Right))$/, on = c => D[c] ? 1 : 0; let st = 0, back = 0, held = 0, was = 0
  addEventListener('keydown', e => { if (e.code === 'KeyP') { R.auto = !R.auto; return } if (e.code === 'KeyR') { R.restart(); R.auto = false; return } if (own.test(e.code)) { D[e.code] = 1; R.auto = false; e.preventDefault() } })
  addEventListener('keyup', e => { D[e.code] = 0 }); addEventListener('blur', () => { for (const k in D) D[k] = 0 })
  const pilot = R.pilot.drive.bind(R.pilot), step = R.step.bind(R)
  R.step = dt => {
    let gp = null; try { gp = [...(navigator.getGamepads?.() || [])].find(g => g && g.connected) } catch {}
    const ax = gp ? gp.axes[0] : 0, bt = i => gp ? gp.buttons[i]?.value || 0 : 0; const use = (Math.abs(ax) > .3 ? 1 : 0)+(bt(7) > .2 ? 2 : 0); if (use & ~was) R.auto = false; was = use   // only a new touch takes the bike from the pilot
    if (!R.auto) {
      const pad = Math.abs(ax) > .12, x = clamp(on('KeyD')+on('ArrowRight')-on('KeyA')-on('ArrowLeft')+(pad ? Math.sign(ax)*((Math.abs(ax)-.12)/.88)**1.4 : 0), -1, 1), I = R.inp, air = R.S.air; st = R.assist || air ? st+(x-st)*(1-Math.exp(-dt*(x ? 7 : 11))) : pad ? st+(x-st)*(1-Math.exp(-dt*26)) : press(st, x, dt)   // a short tap steers a little, a held key steers more and more
      
      const dn = on('KeyS') || on('ArrowDown'), sh = on('ShiftLeft') || on('ShiftRight'); R.want = Math.max(on('KeyW'), on('ArrowUp'), bt(7)); R.wantB = Math.max(dn, bt(6)); I.steer = st; I.raw = x; I.jump = Math.max(on('Space'), bt(0)) > .5 ? 1 : 0; const B = bt(1) > .5 || sh ? 1 : 0; if (!air) { back = B ? 2 : 0; held = B ? held+dt : 0 } else if (!B) back = 0; else if (!back || back === 2 && held < .2) back = 1; I.flip = air && back === 1 ? 1 : 0; I.lean = B && !air ? -1 : 0      // shift: wheelie on the ground, pressed new in the air, or less than .2 s before the edge, the backflip
      if (R.r.mode === 'end' && R.want) R.restart(), R.auto = false
    } else if (R.r.mode === 'end' || R.r.y < K.CLOUD_Y+4) { R.wait = (R.wait || 0)+dt; if (R.wait > 1.5) { R.wait = 0; R.restart() } }
    step(dt)
  }
}
