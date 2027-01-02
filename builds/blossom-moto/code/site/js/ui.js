// THE INTERFACE while he rides: start, hints, watching, a fall, the last picture, pause. Owner: ui. The loading picture is in ui_load.js, the loop and the quality levels in ui_live.js, the look in site/css/ui.css
// One row of text at the lower edge, and one voice: never two hints at once. A hint comes only when a key is needed for the first time and goes as soon as it was used.
import * as K from './track.js'
import {Line,store,calm} from './ui_load.js'
import {help} from './ui_help.js'
const {clamp,sm} = K, $ = s => document.querySelector(s), html = document.documentElement, Z = id => K.zone(id)
const arrow = d => `<svg class="a" viewBox="0 0 12 12" style="rotate:${{up:0, right:90, down:180, left:270}[d]}deg"><path d="M6 11.2V1.200M2.200 5 6 1.200 9.800 5"/></svg>`
// ---- what the keys are called. W A S D by their letter on this keyboard (Z on a French one), arrows if he rides with arrows, buttons of a gamepad, thumbs on glass
const L = {KeyW:'W', KeyA:'A', KeyS:'S', KeyD:'D', KeyR:'R', KeyP:'P'}
navigator.keyboard?.getLayoutMap?.().then(m => { for (const k in L) { const c = m.get(k); if (c && /^\p{L}$/u.test(c)) L[k] = c.toUpperCase() } }).catch(() => {})
const b = t => `<b>${t}</b>`, WORDS = {
  keys:a => ({ride:`Press ${b(L.KeyW)} or ${arrow('up')} to ride`, hold:`Keep ${a ? arrow('up') : b(L.KeyW)} pressed`, lean:a ? `${arrow('left')} ${arrow('right')} to steer` : `${b(L.KeyA)} and ${b(L.KeyD)} to steer`, jump:`Hold ${b('space')}`, flip:`On the last jump press ${b('shift')} to flip`, now:`${b('shift')} flip`, again:`${b(L.KeyR)} ride again`, watch:`${b(L.KeyP)} watch the ride`, take:`${a ? arrow('up') : b(L.KeyW)} take over`}),
  pad:() => ({ride:'Right trigger to ride', hold:'Keep the right trigger pressed', lean:'Left stick to steer', jump:`Hold ${b('A')}`, flip:`On the last jump press ${b('B')} to flip`, now:`${b('B')} flip`, again:`${b('A')} ride again`, watch:`${b('Y')} watch the ride`, take:'Right trigger takes over'}),
  touch:() => ({ride:'Touch to ride', hold:'Touch to ride', lean:'Touch left or right to steer', jump:'Both thumbs down', flip:'On the last jump, both thumbs to flip', now:'Both thumbs', again:'Touch to ride again', watch:'', take:'Touch to take over'})}
const BUILDS = 'https://snooptyx.dev/builds'
const clock = t => `${t/60|0}:${String(Math.floor(t%60)).padStart(2, '0')}<span style="font-size:.62em">.${Math.floor(t*10%10)}</span>`
export async function build(ctx) {
  if (ctx.film || !$('#foot')) return {}
  const {ride,chase,P,mods,Q} = {...ctx, chase:window.G.chase}, say = new Line($('#say')), name = new Line($('#name')), side = new Line($('#side')), veil = $('#veil'), menu = $('#menu'), G = window.G, LAST = K.ZONES[K.ZONES.length-1]
  const S = {mode:'load', paused:false, dev:matchMedia('(pointer:coarse)').matches && !matchMedia('(any-pointer:fine)').matches ? 'touch' : 'keys', arrows:false, used:{}, time:0, clean:true, idle:0, still:0, veil:0, back:0, end:0}
  const words = () => WORDS[S.dev](S.arrows), me = {S, words}
  help(ride)   // backflips that fit, a run-up after a stop, and only with "Riding help" from the pause menu (off until he wants it) somebody who holds him on the road and takes gas away before the bends. The pilot rides without it
  // ---- sound
  const set = {sound:store.get('sound', true), help:store.get('help', false)}, wake = () => { const s = mods.sound; if (!s?.start || S.paused) return; if (!me.woke) { me.woke = true; s.volume(set.sound ? 1 : 0); s.start() } else if (s.ctx?.state === 'suspended') s.ctx.resume() }
  const hush = on => { const s = mods.sound; if (!s?.volume) return; clearTimeout(me.hid); if (on) { s.volume(0); me.hid = setTimeout(() => S.paused && s.ctx?.suspend(), 140) } else { s.ctx?.resume(); s.volume(set.sound ? 1 : 0) } }
  ride.assist = set.help
  // ---- the ways between the pictures
  const put = () => { ride.reset(); ride.auto = false; chase.cut(); P.fresh = true; Object.assign(S, {time:0, clean:true, idle:0, still:0, end:0, flash:0, flips:0, whips:0, turn:0, bend:0}) }
  const row = () => { const w = words(), m = S.mode
    if (S.paused) { name.set('Blossom Moto'); say.set(''); side.set(''); return }
    if (m === 'start') { name.set(S.again ? '' : 'Blossom Moto'); say.set(w.ride, 'call'); side.set(S.again ? '' : w.watch, 'w') }
    else if (m === 'end') { if (S.end > 1) { name.set(S.clean ? clock(S.time)+(S.best ? `<span class="best">${S.best}</span>` : '') : 'Blossom Moto'); say.set(w.again, 'call'); side.set(S.clean && S.did ? S.did : w.watch, 'w') } }
    else { name.set(''); side.set('') } }
  me.playing = () => { const on = S.mode === 'ride' && !S.paused && !ride.auto; if (on === !!me.on) return; me.on = on; dispatchEvent(new Event(on ? 'game-on' : 'game-off')) }   // for the counter of the site, nothing in here listens
  me.start = again => { put(); S.mode = 'start'; S.again = !!again; row() }
  me.again = () => { if (S.paused) me.pause(false); if (S.fade) return; S.fade = 1e-6; say.set(''); name.set(''); side.set('') }
  me.watch = () => { if (S.mode === 'start' || S.mode === 'end') { S.next = 'watch'; me.again() } else if (S.mode === 'ride') { ride.auto = !ride.auto; S.clean = false; S.film = 0 } }
  me.pause = on => { if (on === S.paused || S.mode === 'load') return; S.paused = on; html.classList.toggle('paused', on); html.classList.remove('bare'); hush(on); $('#dim').style.opacity = on ? 1 : 0; menu.classList.toggle('on', on); me.shots = 0; $('#keys').classList.toggle('on', on); if (on) { item = 0; list(); draw() } else { P.fresh = true; all.classList.remove('on'); menu.blur() } me.playing(); row() }
  // ---- pause: a list of words. Up, down, enter; left and right change a value. The mouse works too
  const full = () => !!(document.fullscreenElement || document.webkitFullscreenElement), LV = ['auto', 'low', 'medium', 'high', 'film']; let item = 0
  const ITEMS = [['Ride on', null, () => me.pause(false)], ['Start again', null, () => me.again()], ['Watch the ride', null, () => { me.pause(false); S.next = 'watch'; me.again() }],
    ['Riding help', () => set.help ? 'on' : 'off', () => { set.help = !set.help; store.set('help', set.help); ride.assist = set.help }],
    ['Sound', () => set.sound ? 'on' : 'off', () => { set.sound = !set.sound; store.set('sound', set.sound) }],
    ['Quality', () => { const q = me.live?.quality; return !q ? 'high' : q.auto ? `${q.name}, chosen for you` : q.name }, (d=1) => { const q = me.live?.quality; if (!q) return; const i = (LV.indexOf(q.auto ? 'auto' : q.name)+d+LV.length)%LV.length; me.live.choose(LV[i]); me.shots = 0 }],
    ['Save this picture', null, () => me.live?.save?.()],
    ['Full screen', () => full() ? 'on' : 'off', () => { me.own = performance.now(); if (full()) (document.exitFullscreen || document.webkitExitFullscreen).call(document); else { const p = (html.requestFullscreen || html.webkitRequestFullscreen)?.call(html); Promise.resolve(p).then(() => navigator.keyboard?.lock?.(['Escape'])).catch(() => {}) } }],
    ['View all builds', null, () => { location.href = BUILDS }]], FULL = ITEMS[7], ALL = ITEMS.length-1
  const all = $('#all'); menu.innerHTML = ITEMS.slice(0, ALL).map(([t,v]) => `<button type="button" tabindex="-1">${t}${v ? ' <i></i>' : ''}</button>`).join(''); const btn = [...menu.children, all]
  const draw = () => { btn.forEach((e,i) => { e.classList.toggle('on', i === item); const v = ITEMS[i][1]; if (v) { const t = v(), q = e.querySelector('i'); if (q.textContent !== t) q.textContent = t } }); if (S.paused) btn[item].focus({preventScroll:true}) }
  const list = () => { const k = $('#keys'), u = arrow, A = L; k.innerHTML = (S.dev === 'pad' ? [['Right trigger','gas, nose up in the air'],['Left trigger','brake, nose down in the air'],['Left stick','steer, turn in the air'],[b('A'),'hold, let go at the edge'],[b('B'),'wheelie, flip in the air'],[b('Y'),'watch the ride'],['Menu button','pause']] : S.dev === 'touch' ? [] : [[b(A.KeyW)+u('up'),'gas, nose up in the air'],[b(A.KeyS)+u('down'),'brake, nose down in the air'],[b(A.KeyA)+b(A.KeyD)+u('left')+' '+u('right'),'steer, turn in the air'],[b('space'),'hold, let go at the edge'],[b('shift'),'wheelie, flip in the air'],[b(A.KeyR),'start again'],[b(A.KeyP),'watch the ride'],[b('M'),'sound'],[b('F'),'full screen'],[b('esc'),'pause'],[b('H'),'only the picture']]).map(([x,y]) => `<span>${x}</span><i style="font-style:normal">${y}</i>`).join('') }
  const act = d => { ITEMS[item][2](d); draw() }
  btn.forEach((e,i) => { e.onpointermove = () => { if (S.paused && item !== i) { item = i; draw() } }; e.onclick = v => { v.stopPropagation(); if (i === ALL) return; item = i; act() } })   // the last one is a link and goes by itself
  document.addEventListener('fullscreenchange', () => { draw(); if (!full() && !(performance.now()-me.own < 1500) && S.mode === 'ride') me.pause(true) })
  // ---- keys. This listener hears them before ride.js does and keeps those that are not for the bike
  const keep = e => { e.stopImmediatePropagation(); e.preventDefault() }, seen = d => { if (S.dev !== d) { S.dev = d; row() } }
  addEventListener('keydown', e => {
    if (e.thumb) return; const c = e.code; if (e.metaKey || e.ctrlKey || e.altKey) { e.stopImmediatePropagation(); return }
    if (/^(Key[WASD]|Arrow|Space|Enter|Escape|Shift)/.test(c)) seen('keys'); if (!S.paused) wake(); const ar = /^Arrow/.test(c); if (!S.paused && (ar || /^Key[WASD]$/.test(c)) && ar !== S.arrows) { S.arrows = ar }
    if (S.paused) { if (/^F\d+$|^Tab$/.test(c) && c !== 'Tab') return; keep(e); if (c === 'Escape') { if (!e.repeat) me.pause(false) } else if (c === 'ArrowDown' || c === 'KeyS' || c === 'Tab' && !e.shiftKey) { item = (item+1)%btn.length; draw() } else if (c === 'ArrowUp' || c === 'KeyW' || c === 'Tab') { item = (item+btn.length-1)%btn.length; draw() } else if ((c === 'ArrowLeft' || c === 'ArrowRight' || c === 'KeyA' || c === 'KeyD') && ITEMS[item][1]) act(c === 'ArrowLeft' || c === 'KeyA' ? -1 : 1); else if ((c === 'Enter' || c === 'Space') && !e.repeat) act(); else if (c === 'KeyR' && !e.repeat) me.again(); else if (c === 'KeyP' && !e.repeat) ITEMS[2][2](); else if (c === 'KeyM' && !e.repeat) { ITEMS[4][2](); draw() } else if (c === 'KeyF' && !e.repeat) FULL[2](); else if (c === 'KeyH' && !e.repeat) html.classList.toggle('bare'); return }
    if (c === 'Enter' && document.activeElement === all) { e.stopImmediatePropagation(); return }   // the browser follows the link
    if (S.mode === 'load') { if (/^Key[RP]$|Escape/.test(c)) keep(e); return }
    if (c === 'Escape') { keep(e); if (!e.repeat) me.pause(true); return }
    if (c === 'KeyR') { keep(e); if (!e.repeat) me.again(); return }
    if (c === 'KeyP') { keep(e); if (!e.repeat) me.watch(); return }
    if (c === 'KeyM') { keep(e); if (!e.repeat) { set.sound = !set.sound; store.set('sound', set.sound); mods.sound?.volume?.(set.sound ? 1 : 0) } return }
    if (c === 'KeyF') { keep(e); if (!e.repeat) FULL[2](); return }
    if (S.mode === 'end') { if (/^(KeyW|ArrowUp|Enter|Space)$/.test(c)) { keep(e); if (!e.repeat && S.end > 1) me.again() } else if (/^(Key[ASD]|Arrow)/.test(c)) keep(e); return }
    if (S.mode === 'start' && /^(Space|Enter)$/.test(c)) { keep(e); if (!e.repeat) nudge() }
  }, true)
  const nudge = () => { const s = say.now; if (s && !calm) s.animate([{transform:'none'}, {transform:'translateY(-.28em)'}, {transform:'none'}], {duration:520, easing:'cubic-bezier(.3,0,.2,1)'}) }
  // ---- glass: the first touch opens the throttle, left and right half lean, both together are the space bar on the ground and the backflip in the air
  const D = {}, key = (c,on) => { if (!!D[c] === !!on) return; D[c] = on; const e = new KeyboardEvent(on ? 'keydown' : 'keyup', {code:c}); e.thumb = true; dispatchEvent(e) }, F = new Map, hands = () => { const v = [...F.values()], l = v.some(x => x < .5), r = v.some(x => x >= .5), two = l && r, air = ride.r.air; key('KeyA', l && !two); key('KeyD', r && !two); key('Space', two && !air); key('ShiftLeft', two && air) }
  addEventListener('pointerdown', e => { if (e.pointerType !== 'touch') { if (e.pointerType) S.mouse = performance.now(); if (S.mode !== 'load') wake(); if (S.mode === 'start' && !S.paused) nudge(); return } seen('touch'); if (S.mode === 'load' || S.paused || e.target.closest?.('button,a')) return; wake(); if (S.mode === 'end') { if (S.end > 1) me.again(); return } key('KeyW', 1); F.set(e.pointerId, e.clientX/innerWidth); hands() })
  for (const n of ['pointerup','pointercancel']) addEventListener(n, e => { if (F.delete(e.pointerId)) hands() })
  addEventListener('blur', () => { for (const c in D) D[c] = false; F.clear() })   // ride.js lets go of its keys too
  const hold = $('#hold'); hold.onpointerdown = e => { e.stopPropagation(); me.pause(true) }
  addEventListener('contextmenu', e => { if (S.dev === 'touch') e.preventDefault() })
  // ---- gamepad: menu button = pause, A = choose, Y = watch
  const old = {}; const pad = () => { let g = null; try { g = [...(navigator.getGamepads?.() || [])].find(q => q && q.connected) } catch {} if (!g) return; const on = i => (g.buttons[i]?.value || 0) > .5, hit = (i,v=on(i)) => { const h = v && !old[i]; old[i] = v; return h }
    const a = hit(0), rt = hit(7), st = hit(9), y = hit(3), up = hit(12) | hit('u', g.axes[1] < -.6), dn = hit(13) | hit('d', g.axes[1] > .6), lf = hit(14) | hit('l', g.axes[0] < -.6), rg = hit(15) | hit('r', g.axes[0] > .6); if (a || rt || st || y || lf || rg) { seen('pad'); if (!S.paused) wake() } if (st) { me.pause(!S.paused); return }
    if (S.paused) { if (up || dn) { item = (item+(dn ? 1 : btn.length-1))%btn.length; draw() } if ((lf || rg) && ITEMS[item][1]) act(lf ? -1 : 1); if (a) act(); return } if (y) me.watch(); if (S.mode === 'end' && S.end > 1 && (a || rt)) me.again() }
  me.pad = pad
  document.addEventListener('visibilitychange', () => { if (document.hidden && S.mode === 'ride') me.pause(true); else if (S.paused) setTimeout(() => S.paused && mods.sound?.ctx?.suspend(), 60) }); addEventListener('blur', () => { if (S.mode === 'ride' && !ride.auto && !Q.has('noblur')) me.pause(true) })
  addEventListener('pointermove', e => { if (e.pointerType === 'mouse') S.mouse = performance.now() })
  // the last picture of the film is the last picture here (34.4 s, airT 1.776): the camera follows the place, so it is the same with and without a flip. 0..1 = how near
  const HANG = 1.785, rest = q => sm(1.50, HANG, q.airT)
  // ---- the last picture: time runs out softly towards HANG (from 1.5 s on, half of what is left every .55 s), then it only breathes: .05 s in ten seconds
  const warp = ride.warp.bind(ride); ride.warp = dt => { const d = warp(dt), q = ride.S; if (!q.air || q.crash || q.gap !== LAST.i) return d; const v = ride.r.slow, lim = Math.max(.005, 1.25*(HANG-q.airT)), x = v/lim, k = v ? 1/Math.pow(1+x**6, 1/6) : 1; ride.r.slow *= k; return d*k }
  // he hangs still, but petals, leaves and clouds drift on at a twelfth of their speed
  ride.world = (dt,real) => { const q = ride.S; return q.air && !q.crash && q.gap === LAST.i ? Math.max(dt, real*.5) : dt }
  // ---- while he waits under the gates the camera stands a hand's breadth further right and sways slowly, so that the sun comes out from behind the pillar and glitters at its edge
  const sway = {x:0, v:0}; me.pose = (c,dt) => { const goal = S.mode === 'start' && !ride.S.started ? (Q.has('sway') ? +Q.get('sway') : .15+.07*Math.sin(S.idle*.42)) : 0, w = goal ? 2.2 : 1.7; if (S.mode === 'start' && S.idle < .05) { sway.x = goal; sway.v = 0 } const e = Math.exp(-w*dt), a = sway.x-goal, q = sway.v+w*a; sway.x = goal+(a+q*dt)*e; sway.v = (sway.v-w*q*dt)*e; if (Math.abs(sway.x) < 1e-4) return; c.updateMatrixWorld(); const m = c.matrixWorld.elements; c.position.x += m[0]*sway.x; c.position.y += m[1]*sway.x; c.position.z += m[2]*sway.x; c.rotateY(Math.atan(sway.x/3.9)) }
  // ---- once per picture
  const rope = $('#rope'), tell = (html,cls) => say.set(html, cls); let ln = -1
  me.update = (t,dt,r,real) => {
    me.playing(); if (S.paused) return
    const w = words(), q = ride.S, now = performance.now(); html.classList.toggle('ended', S.mode === 'end' && S.end > 1); html.classList.toggle('waits', S.mode === 'start'); pad(); if (D.ShiftLeft && !r.air) hands(); html.classList.toggle('glass', S.dev === 'touch' && S.mode === 'ride'); html.classList.toggle('idle', S.mode === 'ride' && now-(S.mouse || 0) > 1800)
    // mist: after a fall, and between two rides
    let v = S.veil; if (r.mode === 'crash' && !S.fade) v = Math.max(v, sm(.55, 1.08, q.crash)); else if (S.fade) { S.fade += real/.24; v = Math.max(v, sm(0, 1, S.fade)); if (S.fade >= 1.15) { S.fade = 0; const nx = S.next; S.next = null; me.start(true); if (nx === 'watch') { ride.auto = true; S.mode = 'ride'; S.film = 0; S.clean = false; row() } S.veil = 1; veil.style.opacity = .97; return } } else if (S.back > 0) S.back -= real; else v = Math.max(0, v-real/.6)
    if (v !== S.veil) { S.veil = v; veil.style.opacity = v > 0 ? (v*v*(3-2*v)*.97).toFixed(3) : 0 }
    for (const e of r.ev) { if (e.type === 'back') { P.fresh = true; S.back = .14 } if (e.type === 'land' && !ride.auto) { if (S.turn > 5.2) { S.flips++; S.flash = 1.5; S.word = 'Backflip' } else if (S.bend > .52) { S.whips++; S.flash = 1.2; S.word = 'Whip' } } if (e.type === 'takeoff') S.turn = S.bend = 0 } if (r.air && r.mode === 'play') { S.turn = Math.max(S.turn, r.flip); S.bend = Math.max(S.bend, Math.abs(r.whip)) }
    if (S.mode === 'load' || S.fade) return
    if (S.mode === 'start') { S.idle += real; if (q.started) { S.mode = 'ride'; S.film = 0; row() } else if (S.idle > 45) { S.demo = true; me.watch(); return } else { row(); return } }
    const last = q.air && q.gap === LAST.i && !q.crash
    if (S.mode === 'end') { S.end += real; row(); if (S.end > (S.demo && ride.auto ? 14 : 50)) { S.demo = false; me.again() } return }   // nobody there any more: back to the start, from where the pilot shows the ride
    if (last && rest(q) > .04) { S.mode = 'end'; S.end = 0; say.set(''); { const n = (k,a) => k ? `${['one', 'two', 'three', 'four', 'five', 'six'][k-1] || k} ${a}${k > 1 ? 's' : ''}` : ''; S.did = [n(S.flips+(q.flipOn ? 1 : 0), 'backflip'), n(S.whips, 'whip')].filter(Boolean).join(', '); S.did = S.did && S.did[0].toUpperCase()+S.did.slice(1) } if (S.clean) { const B = store.get('best', 0); S.best = !B ? '' : S.time < B ? `before ${clock(B)}` : `best ${clock(B)}`; if (!B || S.time < B) store.set('best', +S.time.toFixed(2)) } return }
    // ---- riding: one voice
    if (ride.auto) { S.clean = false; S.film = (S.film || 0)+real; tell(S.film > .8 && S.film < 5 && !last ? w.take : '', 'w'); return }
    if (!last) S.time += real; const s = r.s, I = ride.inp, u = S.used; if (Math.abs(I.steer) > .35 && s > K.S0+3) u.lean = (u.lean || 0)+real; if (I.jump) u.jump = 1; if (q.flipOn && last) u.flip = 1
    S.still = !r.air && r.v < 4 && !(ride.want > .1) && r.mode === 'play' ? S.still+real : 0; S.flash = Math.max(0, (S.flash || 0)-real)
    const k1 = Z('kick1'); let h = '', line = -1
    if (r.mode !== 'play') h = ''
    else if (S.still > 1) h = w.hold
    else if (s > K.S0+4 && s < 112 && !(u.lean > .5)) h = w.lean   // the first bend comes at once, and nobody steers for him
    else if (s > 116 && s < k1.b && !u.jumped) { h = I.jump ? 'Let go at the edge' : w.jump; line = clamp((k1.b-s)/(k1.b-116), 0, 1) }
    else if (s > Z('sky3').a+8 && s < LAST.a && !u.flip) { h = w.flip; if (s > Z('lip').a-30) h = w.flip }
    else if (last && !q.flipOn && q.airT < .95) h = w.now
    else if (S.flash > 0) h = S.word
    if (s > k1.b && u.jump) u.jumped = 1
    tell(h); if (line !== ln) { if ((line >= 0) !== (ln >= 0)) rope.classList.toggle('on', line >= 0); if (line >= 0) rope.style.transform = `scaleX(${line.toFixed(4)})`; ln = line }
  }
  me.row = row; if (Q.has('uidev')) window.UI = me
  return me
}
