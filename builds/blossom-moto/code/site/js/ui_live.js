// THE LIVE GAME: builds all programs, chooses a quality level that this computer can hold, melts the loading picture into the ride and runs the loop. Owner: ui. Called by main.js, never with ?man
import {store,calm} from './ui_load.js'
import {LEVELS,NAMES,detail} from './ui_levels.js'
const GOAL = 1000/60
export async function run(G,dawn,Q) {
  const {P,ride,cam,chase,mods,ctx} = G, r = ctx.R, gl = r.getContext(), ui = mods.ui?.update ? mods.ui : null
  // ---- quality
  const q = {name:'high', auto:true, k:1}, res = +Q.get('res') || 0
  // k: in the automatic choice the picture may have a few lines less than the level says
  const fit = () => { const L = LEVELS[q.name], h = Math.min(res || L.h, Math.round(innerHeight*Math.min(2, devicePixelRatio || 1)))*(q.auto && !res ? q.k : 1), k = h/innerHeight; G.size(Math.max(2, Math.round(innerWidth*k)), Math.max(2, Math.round(h))) }
  const shapes = detail(G)
  // upright windows see more to the left and right, otherwise sun and mountain would be outside
  const wide = () => { const a = cam.aspect; if (a < 1.3) cam.fov = 2*Math.atan(Math.tan(cam.fov*Math.PI/360)*Math.pow(1.3/a, .62))*180/Math.PI }
  const level = n => { const L = LEVELS[n]; q.name = n; P.quality(L.q); P.live = calm ? 0 : .35; try { shapes.set(L) } catch (e) { console.warn('shapes', e.message) } fit(); P.fresh = true; quiet = performance.now() }
  // how long does one picture take here? Waits for the card, so the answer is the same on every screen
  const px = new Uint8Array(4), done = () => { r.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px) }
  const step = dt => { G.tick(dt); shapes.trim(); wide(); ui?.pose?.(cam, dt); r.info.reset(); P.render() }, one = (n,lead=3) => { for (let i = 0;i < lead;i++) step(1/60); done(); const t = performance.now(); for (let i = 0;i < n;i++) step(1/60); done(); return (performance.now()-t)/n }
  let quiet = 0, last = 0, avg = GOAL, slow = 0, seen = 0
  const live = {quality:q, level, one, LEVELS, save() { live.want = true }, choose(n) { q.auto = n === 'auto'; store.set('level', q.auto ? null : n); if (q.auto) { const t = store.get('auto', null); q.k = live.k0 && t === live.n0 ? live.k0 : 1; level(NAMES.includes(t) ? t : 'medium') } else level(n); slow = 0 }}
  if (ui) ui.live = live; G.live = live
  const mine = Q.get('level') || store.get('level', null), card = (() => { try { return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL) } catch { return '' } })()
  const was = store.get('auto', null) || (/Apple M\d+(?! (Pro|Max|Ultra))|Intel|Iris|UHD|Radeon\(TM\) Graphics|Mali|Adreno|Swift/.test(card) ? 'low' : /RTX|Radeon RX|Apple M\d/.test(card) ? 'high' : 'medium')   // first guess, then it is measured
  const t0 = performance.now(), took = live.took = {}, mark = n => { took[n] = Math.round(performance.now()-t0) }   // ms since the last part was built
  if (dawn) await dawn.begin('warm')
  if (ui) mods.sound?.volume?.(0)
  const snd = mods.sound?.start && !Q.has('mute') ? Promise.race([mods.sound.start(), new Promise(ok => setTimeout(ok, 4000))]).catch(() => {}) : null   // the sound gets ready behind the loading picture (half a second of work), it may sound only after the first key
  q.name = NAMES.includes(mine) ? mine : NAMES.includes(was) ? was : 'medium'; fit()
  try { await P.warm() } catch (e) { console.warn('warm', e.message) }   // builds all programs and sends all shapes to the card before the first live picture, so that nothing stops the ride later (needs the size first)
  mark('programs'); await snd; mark('sound')
  if (NAMES.includes(mine)) { q.auto = false; level(mine) }
  if (q.auto) { // a few short looks at the heaviest place of the ride (clouds, waterfall and mist at once), behind the loading picture. Goal there: 17 ms per picture, on every level. The lowest gives up to 10 of 100 lines away for it. What lasts up to a quarter longer keeps its level and gets a few lines less. The best of three looks counts, so that other work of the computer does not
    const LIM = 17, HEAVY = 250, less = (t,goal,least) => t > goal ? Math.max(least, Math.sqrt(Math.max(.25, 1-(1-goal/t)/.62))) : 1, look = i => { q.k = 1; level(NAMES[i]); ride.reset(HEAVY); chase.cut(); P.fresh = true; one(1); let t = 1e9; for (let k = 0;k < 3;k++) t = Math.min(t, one(4, 1)); live.first.push(NAMES[i], +t.toFixed(1)); return t }; let i = NAMES.indexOf(q.name); live.first = []
    try {
      let t = look(i); if (t > LIM*1.25) while (i > 0 && t > LIM*1.25) t = look(--i); else while (i < 3 && t < LIM*[.72, .72, .36][i]) { const u = look(i+1); if (u > LIM*1.25) break; i++; t = u }
      q.k = live.k0 = less(t, LIM, i ? .7 : .9); level(NAMES[i]); live.first.push(+q.k.toFixed(2)) } catch (e) { console.warn('measure', e.message) }
    store.set('auto', q.name); live.n0 = q.name
  }
  took.shapes = shapes.ms; const tv = performance.now(); for (const s of [480, 655, 700, 830]) { ride.reset(s); chase.cut(); P.fresh = true; one(1, 1) } took.visits = Math.round(performance.now()-tv)   // what the ring and the tree build at their first sight (60 to 80 ms) is done behind the loading picture too
  mark('level'); addEventListener('resize', () => { fit(); P.fresh = true; if (ui) { ui.shots = 0; if (ui.S.paused) P.render() } })
  if (ui) ui.start(); else { ride.reset(); chase.cut() } P.fresh = true
  // ---- pause: the picture stands still, and within a second or two it is taken once more as in the film (soft shadows, lens, all shapes, full size). Then the card rests
  const N = 24, photo = () => { const n = ui.shots = (ui.shots || 0)+1; r.info.reset()
    if (n < 4) { P.render(); return } if (n === 4) { photo.on = true; G.tick(1e-5); wide(); ui?.pose?.(cam, 1e-5); if (q.name !== 'film') { shapes.set({...LEVELS.film, lod:Math.max(1, LEVELS[q.name].lod)}); shapes.trim(); const k = Math.min(1080/innerHeight, Math.min(2, devicePixelRatio || 1)); if (!res && innerHeight*k > P.h) G.size(Math.round(innerWidth*k), Math.round(innerHeight*k)); P.quality(2) } P.fresh = true; P.render(); return }
    if (n === 5) { P.fresh = true; P.begin(N) } if (n >= 5 && n < 5+N) P.step(); if (n === 5+N) P.end(); if (n > 5+N && live.want) { live.want = false; P.end(); r.domElement.toBlob(b => { if (!b) return; const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'blossom-moto.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000) }, 'image/png') } }
  // ---- the loop
  last = performance.now()
  const watch = ms => { // pictures come too slowly for some seconds: a few lines less, then one level down. Only down, so it never swings
    avg += (Math.min(ms, 100)-avg)*.04; live.fps = 1000/avg; if (!q.auto || document.hidden || performance.now()-quiet < 2500) { slow = 0; return } if (avg > (q.name === 'low' && q.k < .91 ? 1e9 : GOAL*1.22)) slow += ms; else slow = Math.max(0, slow-ms*2)
    if (slow > 2600) { slow = 0; const k = NAMES.indexOf(q.name); if (one(2) < GOAL*.8) { quiet = performance.now()+2e4; return }   // the card is quick, the screen or a power saver holds the pictures back
      if (q.k > (k ? .84 : .91)) { q.k = Math.max(k ? .7 : .9, q.k-.1); level(q.name); avg = GOAL } else if (k > 0) { q.k = 1; level(NAMES[k-1]); store.set('auto', q.name); avg = GOAL } else quiet = performance.now()+1e9 } }
  const loop = now => {
    requestAnimationFrame(loop); const ms = now-last, dt = Math.min(.05, Math.max(0, ms/1000)); last = now
    if (ui?.S.paused) { ui.pad?.(); photo(); avg = GOAL; return }
    if (photo.on) { photo.on = live.want = false; level(q.name) }
    step(dt || 1e-4); if (seen++ > 20) watch(ms)
  }
  step(1e-4); if (dawn) { dawn.done('warm'); requestAnimationFrame(t => { last = t; loop(t) }); await dawn.finish() } else requestAnimationFrame(loop)
}
