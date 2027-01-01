// THE SOUND of the ride: hears the game, feeds the calculator in sound_dsp.js. Nothing here makes a sound itself.
// Live: starts at the first key or click (browsers want that), everything runs in one audio thread (about 12 % of one core).
// Film: while the page is recorded (?man) every moment is written into a log, G.mods.sound.film() gives the finished stereo WAV of exactly this ride (48 kHz, 24 bit, -14 LUFS, true peak under -1 dB, repeats without an edge).
//   renderFilm(log, seconds) does the same for any log {frames:[makeFrame...], ev:[{type,t,s,v}]}.  tools/sound/film.mjs plays the ride in the page and saves film/motocross-sound.wav
import {Score,makeWorld,makeFrame,makeEvent,master,renderLog,isLoop} from './sound_dsp.js'
const SR = 48000, base = new URL('../assets/sound/', import.meta.url)
let files = null
const load = () => files ||= Promise.all([fetch(new URL('bank.flac', base)).then(r => r.arrayBuffer()), fetch(new URL('bank.json', base)).then(r => r.json())])
const decode = async ctx => { const [a,j] = await load(), b = await ctx.decodeAudioData(a.slice(0)); return {bank:b.getChannelData(0), tab:j.t} }
export function wav24(L,R,sr=SR) { const n = L.length, b = new ArrayBuffer(44+n*6), d = new DataView(b), s = (o,x) => { for (let i = 0;i < x.length;i++) d.setUint8(o+i, x.charCodeAt(i)) }; s(0, 'RIFF'); d.setUint32(4, 36+n*6, true); s(8, 'WAVEfmt '); d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 2, true); d.setUint32(24, sr, true); d.setUint32(28, sr*6, true); d.setUint16(32, 6, true); d.setUint16(34, 24, true); s(36, 'data'); d.setUint32(40, n*6, true); let o = 44; for (let i = 0;i < n;i++) for (const x of [L[i], R[i]]) { const v = Math.round(Math.max(-1, Math.min(1, x))*8388607); d.setUint8(o, v&255); d.setUint8(o+1, v>>8&255); d.setUint8(o+2, v>>16&255); o += 3 } return b }
export async function renderFilm(K,log,seconds,hits,fade,lockAt,chunks) {
  const {bank,tab} = await decode(new OfflineAudioContext(1, 1, SR)), W = makeWorld(K, hits, lockAt, chunks), T = seconds || log.frames.at(-1)[0], loop = fade === undefined && isLoop(log, W), {L,R} = await renderLog(new Score(SR, bank, tab, W), log, T, loop, () => new Promise(r => setTimeout(r)))
  const m = master(L, R, loop ? -1 : fade); return wav24(m.L, m.R)
}
export async function build(ctx) {
  const {K,cam,Q} = ctx, log = {frames:[], ev:[]}, me = {log, on:false}; let t = 0, tr = null, next = 0
  const eye = () => { cam.updateMatrixWorld(); const m = cam.matrixWorld.elements; return {x:m[12], y:m[13], z:m[14], r:[m[0],m[1],m[2]], f:[-m[8],-m[9],-m[10]]} }
  // seconds of the film since the last call: the ride's own clock runs slower in slow motion (r.slow)
  const step = (r,dt) => { const d = tr === null ? dt : r.t-tr; tr = r.t; return d > 0 && d < dt*3+1e-6 ? d/(r.slow || 1) : dt }, hits = () => ctx.get('skyroad')?.hits, falls = () => ctx.get('skyroad')?.chunks?.filter(c => c.S < 1e8).map(c => ({S:c.S, g:c.g, mid:c.mid, n:c.q.length, p:[...c.c]})), {lockAt} = await import('./skyroad.js').catch(() => ({}))   // when the paving of the sky road comes home
  me.film = (seconds,fade) => renderFilm(K, log, seconds || Math.round(t*60)/60, hits(), fade, lockAt, falls());   // whole pictures at 60 per second. The whole ride without fade: it repeats without an edge
  me.clear = () => { log.frames.length = log.ev.length = 0; t = next = 0; tr = null }
  if (ctx.film) { // recorded page: only write down what happens, 240 times per second of film whatever the steps are
    me.update = (_,dt,r,real) => { if (dt <= 0) return; t += real ?? step(r, dt); for (const e of r.ev) log.ev.push(makeEvent(e, r, t)); if (t >= next) { log.frames.push(makeFrame(r, eye(), t, r.slow || 1)); next = t+1/240-1e-9 } }
    return me
  }
  if (Q.has('mute')) return {}
  load().catch(() => {}); let A = null, N = null, off = null, box = [], vol = 1, busy = false, lead = .03
  me.start = async () => { if (busy) { A?.resume(); return } busy = true
    try { A = me.ctx = new AudioContext({sampleRate:SR, latencyHint:'balanced'}); A.resume(); const [b] = await Promise.all([decode(A), A.audioWorklet.addModule(new URL('sound_dsp.js', import.meta.url))]); N = new AudioWorkletNode(A, 'blossom', {numberOfInputs:0, outputChannelCount:[2]}); const bank = b.bank.slice(); N.port.postMessage({bank, tab:b.tab, world:makeWorld(K, hits(), lockAt, falls())}, [bank.buffer]); N.port.postMessage({vol}); N.connect(A.destination); me.on = true } catch (e) { console.warn('no sound:', e.message) } }
  me.tap = n => N?.connect(n)                                             // tests: hear the live sound somewhere else too
  me.volume = v => { vol = v; N?.port.postMessage({vol:v}) }
  const go = () => me.start(); for (const n of ['pointerdown','keydown','touchend']) addEventListener(n, go); document.addEventListener('visibilitychange', () => { if (A) document.hidden ? A.suspend() : A.resume() })
  // the gas key goes straight to the audio thread, it does not wait for the next picture
  const gasKey = (e,v) => { if (!e.repeat && (e.code === 'KeyW' || e.code === 'ArrowUp') && me.on && !ctx.ride.auto) N.port.postMessage({gas:v}) }; addEventListener('keydown', e => gasKey(e, 1)); addEventListener('keyup', e => gasKey(e, 0))
  me.update = (_,dt,r,real) => { const fd = real ?? step(r, dt); t += fd; lead += (Math.min(.12, Math.max(.024, fd*1.4))-lead)*(fd*1.4 > lead ? .3 : .01); if (!me.on || A.state !== 'running') return
    // game time -> audio time, one picture and a bit ahead (more on slow machines); corrected slowly so that uneven pictures do not bend the engine
    const want = A.currentTime+lead-t; if (off === null || Math.abs(want-off) > .12) off = want; else off += (want-off)*.03
    N.port.postMessage({f:[makeFrame(r, eye(), t+off, r.slow || 1, gas(r))]}); for (const e of r.ev) N.port.postMessage({e:makeEvent(e, r, t+off)}) }
  // what the player's hand asks for in this picture: ride.want is the key or the trigger itself, r.throttle follows it some 50 ms later
  const gas = r => ctx.ride.auto ? undefined : r.mode !== 'play' ? 0 : ctx.ride.want ?? r.throttle
  return me
}
