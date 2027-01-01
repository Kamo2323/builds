// PUTS THE PARTS TOGETHER. Address options for tests are listed in docs/CONTRACT.md
import * as T from 'three'
import {Pipe,U,V3,SUN} from './core.js'
import {makeSky} from './sky.js'
import * as K from './track.js'
import {Ride} from './ride.js'
import {Cam} from './camera.js'
import {tex,texs,bin} from './tex.js'
import {REAL} from './look.js'
export const Q = new URLSearchParams(location.search)
const ALL = 'far,rock,road,gates,trees,bigtree,temple,skyroad,waterfall,bike,rider,petals,dust,plants,sound,rumble,ui'.split(',')
const want = Q.has('m') ? Q.get('m').split(',').filter(Boolean) : ALL
const cv = document.querySelector('#c'), MAN = Q.has('man')
const R = new T.WebGLRenderer({canvas:cv, antialias:false, alpha:false, depth:false, stencil:false, powerPreference:'high-performance', preserveDrawingBuffer:MAN})
R.autoClear = false; R.info.autoReset = false; R.outputColorSpace = T.LinearSRGBColorSpace; R.toneMapping = T.NoToneMapping; R.shadowMap.enabled = false; R.setPixelRatio(1)
const cam = new T.PerspectiveCamera(52, 16/9, .12, 9000), P = new Pipe(R, cam); P.sky = makeSky(P)
const ride = new Ride, chase = new Cam(cam), mods = {}, errors = []
window.R_ = R
const ctx = {P, K, U, Q, R, cam, ride, mods, T, get:n => mods[n], tex, texs, bin, anis:R.capabilities.getMaxAnisotropy(), film:MAN && !Q.has('play')}
export const G = window.G = {ctx, P, ride, cam, chase, mods, errors, K, T, U, ready:false, took:{}}
if (!want.includes('bike')) { // stand-in so that there is something to follow
  const {mat} = await import('./core.js'), g = new T.Group, m = mat({frag:'alb=vec3(.8);ro=.4;'}), k = mat({frag:'alb=vec3(.03);ro=.8;'}), a = (q,mm,x,y,z) => { const o = new T.Mesh(q, mm); o.position.set(x, y, z); g.add(o) }
  a(new T.TorusGeometry(.29,.055,10,32).rotateY(Math.PI/2), k, 0, .345, -.74); a(new T.TorusGeometry(.28,.06,10,32).rotateY(Math.PI/2), k, 0, .335, .74); a(new T.BoxGeometry(.2,.45,1), m, 0, .75, 0); a(new T.CapsuleGeometry(.18,.6,6,16), m, 0, 1.35, .12); a(new T.SphereGeometry(.14,16,12), m, 0, 1.85, -.05); P.scene.add(g); mods.stub = {update(t,dt,r) { g.position.set(r.x, r.y, r.z); g.quaternion.set(...r.q) }}
}
const dawn = MAN ? null : window.DAWN   // the loading picture, ui_load.js
if (dawn) { dawn.done('code'); await dawn.gate() }
for (const n of want) {
  if (dawn) await dawn.begin(n)
  const t0 = performance.now()
  try { const M = await import(`./${n}.js`); if (!M.build) continue; const b = await M.build(ctx); mods[n] = b || {}; if (b?.group) P.add(b.group); if (b?.far) P.add(b.far, 'far'); if (b?.fx) P.add(b.fx, 'fx') }
  catch (e) { if (!/Failed to fetch dynamically/.test(e.message)) { errors.push(`${n}: ${e.stack || e.message}`); console.error(n, e) } else console.warn('no module', n) }
  G.took[n] = Math.round(performance.now()-t0); dawn?.done(n)
}
let T0 = 0
// one step of the whole game by dt seconds
// real = time in the film, dt = time in the game: they differ only in the slow motion of the last flight (ride.warp). air = time of petals, clouds and cloth: the same, only in the last picture of the played game it goes on a little (ride.world, ui.js)
G.tick = real => {
  const dt = ride.warp ? ride.warp(real) : real
  ride.step(dt); const r = ride.r, air = ride.world ? ride.world(dt, real) : dt; U.uT.value += air; T0 = U.uT.value; U.uBike.value.set(r.x, r.y, r.z, r.v); chase.update(dt, r, G); P.mood(r.s)   // light along the ride: core.js
  if (fixed) { cam.position.set(...fixed.p); cam.up.set(0, 1, 0); cam.lookAt(...fixed.l); if (fixed.fov) cam.fov = fixed.fov }
  for (const n in mods) mods[n].update?.(T0, air, r, real)
}
let fixed = null
G.look = (p,l,fov) => { fixed = p ? {p, l, fov} : null; P.fresh = true }
if (Q.has('cam')) { const a = Q.get('cam').split(',').map(Number); G.look(a.slice(0, 3), a.slice(3, 6), a[6]) }
G.size = (w,h) => { R.setSize(w, h, false); cam.aspect = w/h; cam.updateProjectionMatrix(); P.size(w, h) }
// tests and film: one finished picture made of n steps; sh = share of the time between two pictures in which the shutter is open
// on the sky road, where pieces fly past the lens, the shutter is shorter
const SH = REAL ? .13 : .25   // share of a picture that the shutter is open
const ramp = (s,a,b) => { s = Math.min(1, Math.max(0, (s-a)/(b-a))); return s*s*(3-2*s) }, short = s => 1-.36*ramp(s, 505, 525)*(1-ramp(s, 822, 834))-.20*ramp(s, 735, 750)*(1-ramp(s, 818, 830))
G.pass = (n=16,fps=60,sh=SH) => { const f = 1/fps; if (sh < 1) sh *= short(ride.r.s); for (let k = 0;k < n;k++) G.tick(f*sh/n); if (sh < 1) G.tick(f*(1-sh)) }   // the same steps as shot, without a picture
G.shot = (n=16,fps=60,sh=SH) => { const f = 1/fps; if (sh < 1) sh *= short(ride.r.s); P.begin(n); for (let k = 0;k < n;k++) { G.tick(f*sh/n); P.step() } P.end(); if (sh < 1) G.tick(f*(1-sh)) }
G.skip = (sec,fps=120) => { const n = Math.round(sec*fps); for (let i = 0;i < n;i++) G.tick(1/fps); P.fresh = true }
G.goto = (s,v=25) => { ride.reset(s, v); chase.cut(); P.fresh = true }
if (MAN) { G.size(+(Q.get('w') || 960), +(Q.get('h') || 540)) }
else await (await import('./ui_live.js')).run(G, dawn, Q)   // quality levels and the live loop
G.tick(1e-4); G.ready = true
