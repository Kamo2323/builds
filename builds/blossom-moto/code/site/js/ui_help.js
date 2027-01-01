// A LITTLE HELP for whoever rides, never for the pilot (the film comes from him) and never with ?man. Owner: ui. Called by ui.js, tests: node tools/ui/fair.mjs
// It hangs itself before and after the inner step of ride.js (480 per second). Nobody should feel it, one should only fall less often.
import * as K from './track.js'
import {bendN} from './ride.js'
const {clamp,sm} = K, TAU = Math.PI*2, wrap = a => a-TAU*Math.round(a/TAU), H = 1/480, GAPS = K.ZONES.filter(z => z.kind === 'gap'), LAST = GAPS.at(-1)
const AIM = {jump1:3, jump2:5.5, jump3:4, jump4:4.5}                    // as in ride.js
export const HELP = {edge:.50, look:.42, turn:5.5, spin:.80, roll:.95}  // edge: m between wheel and edge where he is held. look: s he looks ahead. turn: how fast he is turned back, 1/s. spin: shortest backflip, s
export function help(ride) {
  const inner = ride.inner.bind(ride), land = ride.land.bind(ride), flight = ride.flight.bind(ride), L = K.zone('loop')
  ride.inner = (S,I) => {
    if (ride.auto || S.crash || S.mode) { inner(S, I); if (ride.auto && !S.air && !S.crash && !S.mode) ring(S); return }   // the pilot too comes off the ring when he took over a bike that is too slow for it
    if (S.air && I.flip > .5 && !S.flipOn && S.gap !== LAST.i && S.T0-S.airT < HELP.spin+.12) I.flip = 0   // too late for a whole turn: the key does nothing instead of throwing him on his back
    const air = S.air; inner(S, I); if (S.crash) return
    if (S.air && air) spin(S); else if (!S.air) { if (ride.assist) edge(S); ring(S); again(S) }
  }
  // with the riding help, whoever fell into a gap gets enough speed for it the second time, as long as he gives gas
  const again = S => { const g = K.ZONES[S.miss]; if (!g || !ride.assist) return; if (S.s > g.b || S.s < g.a-90) { S.miss = -1; return } const need = speed(S.s)*.93; if (S.thr > .3 && S.v < need) S.v += Math.min(14, (need-S.v)*3)*S.thr*H }
  const fall = ride.fall.bind(ride); ride.fall = (S,why) => { const z = K.zoneAt(S.s); if (!ride.auto && !S.crash && z.kind === 'gap') S.miss = z.i; fall(S, why) }
  // the ring: with gas he always gets through it, a slow one is helped a little. Who stops on the steep part, or is too slow to be pressed against the ceiling, comes off it and starts again in front of it
  const ring = S => {
    if (S.s < L.a-26 || S.s > L.b) return; const need = ride.pilot.P?.vp ? speed(S.s)*(ride.assist ? .84 : .70) : 20; if (S.thr > .3 && S.v < need) S.v += Math.min(ride.assist ? 15 : 9, (need-S.v)*3)*S.thr*H
    const ny = K.at(S.s).n[1]; if (S.s > L.a && (S.v < 3.5 && ny < .72 || ny < 0 && K.G*ny+S.v*S.v*bendN(S.s) < -1.5)) { S.safe = K.zone('sky1').i; ride.fall(S, 'ring') }
  }
  const speed = s => { const v = ride.assist ? ride.pilot.P.vp : ride.pilot.P.vq; return v[clamp(Math.round(s/K.DS), 0, v.length-1)] }
  // a gap needs a run-up. Far too slow: nothing carries him over, he falls into the clouds and gets his run-up
  ride.flight = S => { const z = K.ZONES[S.gap]; if (!ride.auto && z?.vx) { if (!S.airT) S.weak = S.v < z.vx*.5; if (S.weak) return null } return flight(S) }
  // a backflip over a short gap turns as fast as it has to, and is ready a tenth of a second before the wheels touch
  const spin = S => {
    const z = K.ZONES[S.gap], last = z === LAST; if (!S.flipOn || !z || last && S.flipT < .06) return; const e = last ? -.56 : wrap(K.at(z.b+(AIM[z.id] ?? 4)).p), T = last ? clamp(1.68-S.flipT, HELP.spin, 1.58) : Math.max(HELP.spin, S.T0-.10-S.flipT); if (!last && T >= 1.2 && S.T0-.25-S.flipT >= 1.2) return   // long flights: as ride.js does it. The last one: a late key turns faster, so that he is round in the last picture
    const k = clamp((S.airT-S.flipT)/T, 0, 1), f = k-Math.sin(TAU*k)/TAU*.62, d = TAU+e-S.p0, p = S.p0+d*f, q = sm(0, .12, S.airT-S.flipT); S.pV = q*d*(1-.62*Math.cos(TAU*k))/T*(k < 1 ? 1 : 0)+(1-q)*S.pV; S.p += (p-S.p)*q; S.flip = Math.max(0, S.p-S.p0)
  }
  // only with "Steering help" from the pause menu (ride.assist): close to the edge he is turned along it: softly as long as there is room, firmly at the end
  const edge = S => {
    const o = K.at(S.s), z = o.zone; if (z.kind === 'gap') return; let w = o.w; { const b = K.at(Math.min(K.LEN-1, S.s+S.v*.25)); if (b.zone.kind !== 'gap') w = Math.min(w, b.w) }
    const lim = w-HELP.edge, sg = Math.sign(S.side+S.v*Math.sin(S.chi)*HELP.look) || 1, a = S.side*sg, out = S.v*Math.sin(S.chi)*sg, over = a+out*HELP.look-lim; if (over <= 0) return
    const room = Math.max(0, lim-a), want = a > lim ? -Math.min(1.6, (a-lim)*5) : room/HELP.look; if (out > want) { const c = Math.asin(clamp(want/Math.max(3, S.v), -.5, .5))*sg; S.chi += (c-S.chi)*(1-Math.exp(-H*(HELP.turn+14*sm(.5, 0, room)))) }
  }
  // landings: half a metre too far to the side is no fall, the wheels find the road. With the riding help a metre, and not too crooked either
  ride.land = (S,o,u) => {
    if (!ride.auto) { const m = o.w-.35; if (Math.abs(S.side) > m && Math.abs(S.side) < o.w+(ride.assist ? 1.1 : .5)) { const d = Math.sign(S.side)*m-S.side; S.C[0] += o.r[0]*d; S.C[1] += o.r[1]*d; S.C[2] += o.r[2]*d; S.side += d } const e = wrap(S.p-o.p); if (ride.assist && Math.abs(e) > .9 && Math.abs(e) < 1.7) S.p -= Math.sign(e)*(Math.abs(e)-.9); if (ride.assist) S.yaw = clamp(S.yaw, -.95, .95) }
    land(S, o, u)
  }
}
