// LOADING. The first thing the page runs, long before three.js: a drawn dawn in which the sun comes up exactly as far as the game is loaded. Owner: ui
// The drawing (site/index.html, made by tools/ui/art.mjs) has sun and volcano where the first picture of the ride has them, so it melts into the picture at the end.
// Building the world blocks the page for seconds at a time, so nothing here is moved by code: every step only sets a new goal and the browser glides there by itself.
const $ = s => document.querySelector(s), html = document.documentElement
export const store = {get(k,d) { try { return JSON.parse(localStorage.getItem('blossom.'+k)) ?? d } catch { return d } }, set(k,v) { try { localStorage.setItem('blossom.'+k, JSON.stringify(v)) } catch {} }}
export const calm = matchMedia('(prefers-reduced-motion:reduce)').matches
// what the visitor reads while a part is built, and how long it takes here (ms, Mac M2; after the first visit the times of this computer are used)
const PARTS = {code:[700, 'Waking the valley'], far:[450, 'Raising the volcano'], rock:[330, 'Carving the cliffs'], road:[650, 'Laying the stones'], gates:[200, 'Painting the gates'], trees:[1800, 'Planting the cherry trees'], bigtree:[200], temple:[1500, 'Building the temple, tile by tile'], skyroad:[380, 'Breaking the road'], waterfall:[60], bike:[70], rider:[150, 'Waking the rider'], petals:[3900, 'Shaking the branches'], dust:[90], plants:[3300, 'Growing moss and grass'], sound:[30], ui:[20], warm:[2200, 'Waiting for the sun']}
// ---- a place for one line of text: the old one goes, the new one comes
export class Line {
  constructor(el,wait=0) { if (el.line) return el.line; el.line = this; this.el = el; this.html = ''; this.wait = wait }
  set(html,cls='') {
    if (html === this.html) return this.now; this.html = html; const old = this.now; if (old) { old.classList.remove('on'); setTimeout(() => old.remove(), 420) } this.now = null; if (!html) return null
    const s = document.createElement('span'); s.className = 't '+cls; s.innerHTML = html; this.el.append(s); this.now = s; const on = () => { if (this.now === s) { s.offsetWidth; s.classList.add('on') } }; clearTimeout(this.id); this.id = setTimeout(on, old ? 200+this.wait : this.wait+16); return s
  }
}
const frame = () => new Promise(ok => { let d = 0; const go = () => d++ || ok(); requestAnimationFrame(() => setTimeout(go)); setTimeout(go, 90) })   // one picture has been shown (or the tab is hidden)
export class Dawn {
  constructor(want) {
    this.el = $('#dawn'); this.sun = this.el.querySelector('.sun'); this.day = this.el.querySelector('.day'); this.dusk = [...this.el.querySelectorAll('.dusk')]; this.say = new Line($('#say')); this.name = new Line($('#name')); this.side = new Line($('#side'))
    const T = store.get('took', {}), L = this.L = ['code', ...want.filter(n => PARTS[n]), 'warm']; this.w = {}; let sum = 0; for (const n of L) sum += this.w[n] = Math.max(15, T[n] ?? PARTS[n][0]); for (const n of L) this.w[n] /= sum; this.ms = sum; this.p = 0; this.took = {}; this.textAt = -1e9
    this.name.set('Blossom Moto'); this.petals(); this.busy = true
    try { performance.setResourceTimingBufferSize(4000) } catch {} this.slow = setInterval(() => this.wire(), 600)
    addEventListener('error', this.err = e => { if (this.busy && e.error) this.fail(e.error) }); addEventListener('unhandledrejection', this.rej = e => { if (this.busy) this.fail(e.reason) })
  }
  petals() { const f = this.el.querySelector('.fall'); let s = 7; const R = () => (s = s*16807%2147483647)/2147483647; let h = ''; for (let i = 0;i < 15;i++) { const x = R()*118-14, z = .5+R()*R()*1.5, t = 15-5*z+R()*4; h += `<div class="p" style="--s:${(z*1.25).toFixed(2)}vh;--x0:${x.toFixed(1)}vw;--x1:${(x+14+R()*14).toFixed(1)}vw;--t:${t.toFixed(1)}s;--d:-${(R()*t).toFixed(1)}s;--r:${(1.6+R()*1.6).toFixed(1)}s;--a:${R()*360|0}deg"><i style="opacity:${(.5+.4*R()).toFixed(2)}"></i></div>` } f.innerHTML = h }
  // the sun glides to p (0..1) within sec seconds
  to(p,sec) { const q = p*p*(3-2*p)*.35+p*.65; for (const [e,k,v] of [[this.sun, 'transform', `translateY(calc(${((1-q)*.23).toFixed(4)}*var(--u)))`], [this.day, 'opacity', Math.pow(q, 1.25)], ...this.dusk.map(e => [e, 'opacity', 1-q])]) { e.style.transition = `${k} ${sec.toFixed(2)}s ${sec > 1.2 ? 'cubic-bezier(.3,.1,.6,1)' : 'ease-out'}`; e.style[k] = v } }
  // a slow line: when a part takes much longer than planned, say how much has arrived. On a quick one nobody ever sees it
  bytes() { let n = 0; for (const e of performance.getEntriesByType('resource')) n += e.encodedBodySize || e.decodedBodySize || 0; return n/1e6 }
  wire() { if (!this.busy || !this.now || performance.now()-this.t0 < this.w[this.now]*this.ms*1.6+2500 && !this.mb) return; const all = store.get('mb', 223), n = Math.min(all, this.bytes()), t = `${Math.round(n)} of ${Math.round(all)} MB`; if (!this.mb) this.mb = this.side.set(`<span>${t}</span>`, 'w').firstChild; else if (this.mb.textContent !== t) this.mb.textContent = t }
  async begin(n) { if (!(n in this.w)) return; const w = this.w[n], ms = w*this.ms, t = performance.now(); this.t0 = t; this.now = n; if (PARTS[n][1] && ms > 260 && (t-this.textAt > 850 || ms > 1200)) { this.textAt = t; this.say.set(`<span class="w">${PARTS[n][1]}</span>`) } this.to(this.p+w*.94, Math.max(.35, ms/1000)); if (ms > 90) await frame(); this.t0 = performance.now() }
  done(n) { if (!(n in this.w)) return; this.took[n] = Math.round(performance.now()-this.t0); this.p = Math.min(1, this.p+this.w[n]) }
  // phones and tablets: honest words instead of 223 MB. The film is one tap away
  async gate() {
    if (!phone) return; clearInterval(this.slow)   // nothing is loading, so nothing is counted
    this.to(.94, 2.6); $('#foot').classList.add('note'); this.say.set('<span class="w">This ride needs the graphics card of a computer. Open this page on a Mac or PC.</span>'); this.side.set('<a href="https://snooptyx.dev/builds#blossom-moto">Watch the film</a>', 'w'); await new Promise(() => {})
  }
  fail(e) { if (this.dead) return; this.dead = true; clearInterval(this.slow); console.error('start failed', e); const gl = (() => { try { return !!document.createElement('canvas').getContext('webgl2') } catch { return false } })(); this.to(.5, 2); $('#foot').classList.add('note'); this.say.set(`<span class="w">${gl ? 'Something went wrong while the world was being built.' : 'This browser cannot draw the ride. It needs a computer with a graphics card, and Chrome, Edge or Safari.'}</span>`); this.side.set('<a href="">Try again</a>', 'w') }
  // everything is there: full daylight, then the drawing melts into the picture
  async finish() { this.busy = false; clearInterval(this.slow); store.set('mb', Math.round(this.bytes())); if (this.mb) this.side.set(''); removeEventListener('error', this.err); removeEventListener('unhandledrejection', this.rej); store.set('took', {...store.get('took', {}), ...this.took}); this.to(1, .7); this.say.set(''); await new Promise(r => setTimeout(r, calm ? 60 : 520)); this.el.classList.add('off'); setTimeout(() => this.el.classList.add('gone'), 2000); html.classList.add('live') }
}
const phone = html.classList.contains('phone')   // index.html decides it at the start and does not load main.js there. ?anyway loads the game on a phone too
// two workers grow the small plants from now on (plantgen.js), so that they are ready when it is their turn. Empty list = they grow later, in the page
const grow = async () => { const L = await (await fetch('./assets/plants/shapes.json')).json(), N = 2, out = []; await Promise.all(Array.from({length:N}, (_,k) => new Promise((ok,no) => { const w = new Worker(new URL('./plantgen.js', import.meta.url), {type:'module'}), end = () => { clearTimeout(id); w.terminate(); ok() }, id = setTimeout(end, 15000); w.onerror = end; w.onmessage = e => e.data ? out.push(e.data) : end(); w.postMessage(L.filter((_,i) => i%N === k)) }))); return out }
// on a slow line (not on this computer, not from the cache) a worker fetches the big files four at a time from the beginning, in the order in which they are needed, while the page is busy building the first parts. fetch waits for the worker's copy; what a part asks for comes next
const FETCH = `let L=[],Z=new Set,un;const go=async()=>{while(L.length){const k=L.shift(),z=Z.has(k);try{const r=await fetch(z?k+'.z':k);if(!r.ok)throw 0;let b=await r.arrayBuffer();if(z)b=await un(b);postMessage([k,b],[b])}catch{postMessage([k,null])}}},on=async e=>{const d=e.data;if(Array.isArray(d)){if(d[1].length){un=(await import(d[2])).restore;onmessage=on;Z=new Set(d[1])}L=d[0];for(let i=0;i<4;i++)go()}else{const i=L.indexOf(d);if(i>0)L.unshift(...L.splice(i,1))}};onmessage=on`
const ahead = async () => { const e = performance.getEntriesByType('resource').filter(e => /three\.(module|core)/.test(e.name) && e.transferSize > 1e5); if (!e.length || e.some(q => q.transferSize/q.duration > 3e4)) return   // faster than 30 MB per second
  const get = window.fetch.bind(window), full = u => new URL(u, document.baseURI).href, asked = new Set; window.fetch = (u,o) => { asked.add(full(u?.url || String(u))); return get(u, o) }
  // in the package (tools/release/small.mjs) the shapes are packed as <name>.z: which ones stands in unpack_fetch.js, the worker unpacks them with the same unpack.js
  const u = document.querySelector('script[src*="unpack_fetch"]'), packed = u ? JSON.parse((await (await get(u.src)).text()).match(/new Set\((\[[^\]]*\])\)/)[1]).map(f => full('./assets/'+f)) : []
  const L = (await (await get('./assets/live.json')).json()).map(full).filter(k => !asked.has(k)), wait = new Map, w = new Worker(URL.createObjectURL(new Blob([FETCH], {type:'text/javascript'}))); let n = L.length
  for (const k of L) { let ok; const p = new Promise(r => ok = r); wait.set(k, {p, ok}) } w.onmessage = ({data:[k,b]}) => { wait.get(k)?.ok(b); if (!--n) w.terminate() }; w.onerror = () => { for (const q of wait.values()) q.ok(null) }
  window.fetch = async (u,o) => { const k = full(u?.url || String(u)), q = wait.get(k); if (!q || q.used) return get(u, o); q.used = true; w.postMessage(k); const b = await q.p; wait.delete(k); return b ? new Response(b, {headers:{'Content-Length':String(b.byteLength)}}) : get(u, o) }; w.postMessage([L, packed, full('./js/unpack.js')]) }
// starts by itself, before three.js is there (not while the film or a test picture is taken)
const q = new URLSearchParams(location.search)
if (!q.has('man') && $('#dawn')) { window.DAWN = new Dawn(q.has('m') ? q.get('m').split(',') : Object.keys(PARTS).filter(n => !/code|warm/.test(n))); window.DAWN.begin('code'); if (phone) window.DAWN.gate(); else if (!q.has('m') || /plants/.test(q.get('m'))) window.GROW = grow().catch(() => []); if (!q.has('m') && !q.has('noahead') && !phone) addEventListener('load', () => ahead().catch(() => {})) }
