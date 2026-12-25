// The game never ends in a dead picture. A lost graphics card, a part that breaks, a shader or a file that never comes, a tab that the browser killed: the player is back at the same place after one loading.
// First import of main.js, because it sets the safe level before core/level.js reads it: sessionStorage "od.safe" 1 or 2, absent when all is well. Every fall raises it, ten good minutes or a day take it back.
// The third fall within five minutes shows a page instead of a loop. ?hold (recordings, tests) never loads again by itself.
// Waiting is generous: an M2 laptop needs 20 s for its first load, so nothing is given up before a minute without any progress. ?patience=3 shortens that minute for tests, ?good=5 the ten good minutes. ?guard: a script driven browser looks for marks too.
const Q = new URLSearchParams(location.search), HOLD = Q.has('hold'), BOT = navigator.webdriver && !Q.has('guard'); // BOT: a measurement that was cut off leaves a mark behind, the next one must not start at a safer level
const DAY = 864e5, SOON = 3e5, GOOD = +(Q.get('good') || 600), LONG = +(Q.get('patience') || 60), KEY = 'od.live.', id = Math.random().toString(36).slice(2), now = Date.now();
// where things are kept. A browser that blocks storage still has history.state, which survives a reload
const box = n => { try { const s = window[n]; s.setItem('od.try', '1'); s.removeItem('od.try'); return s; } catch { return null; } }, tab = box('sessionStorage'), disk = box('localStorage') || tab;
const get = (s, k) => { try { const v = s ? s.getItem(k) : history.state?.[k]; return v ? JSON.parse(v) : null; } catch { return null; } };
const set = (s, k, v) => { try { const t = v === null || v === undefined ? null : JSON.stringify(v); if (s) t === null ? s.removeItem(k) : s.setItem(k, t); else { const h = { ...history.state }; if (t === null) delete h[k]; else h[k] = t; history.replaceState(h, ''); } } catch {} };
const sleep = ms => new Promise(q => setTimeout(q, ms)), clean = () => ({ lv: 0, at: 0, n: 0, falls: [], once: [] });
let R = { ...clean(), ...get(disk, 'od.guard') }; if (now - R.at > DAY) R = clean(); R.falls = R.falls.filter(t => now - t < SOON);
const save = () => { if (HOLD || BOT && !R.n) return; set(disk, 'od.guard', R.n ? R : null); set(tab, 'od.safe', R.lv || null); }, note = safer => { R.at = Date.now(); R.n++; R.falls.push(R.at); if (safer) R.lv = Math.min(2, R.lv + 1); save(); };
let gone = false, still = 0, sign = '', total = 0, quiet = 0, good = 0, ticks = 0, asked = 0, bad = 0, badT = 0, base = null, r = null;
const late = new Map(), told = new Map(); // late: shaders on their way

export const guard = {
  G: null, safe: 0, back: null, why: '', plain: !HOLD && R.once.includes('shader'), long: LONG, log: [], lost: [], sign: () => '', fetching: () => false, fixed: null, dev: null,
  tell(k, e) { const t = k + ': ' + (e?.stack || e?.message || e), n = (told.get(t) || 0) + 1; told.set(t, n); if (n === 1) { console.error('GUARD', t.slice(0, 700)); this.log.push(t.slice(0, 200)); } }, // every message once

  // ---- parts
  // From now on an error in o[k] costs that part one picture and nothing else. After 20 bad pictures in a row it is turned off with `off`. Without `off` the game can't go on without it and starts again from the last place
  wrap(o, k, name, off) {
    const f = o?.[k]; if (!f) return o; let n = 0; o[k] = function (a, b, c, d) { if (n < 0) return; try { const v = f.call(o, a, b, c, d); if (n) n -= .5; return v; } catch (e) { guard.tell(name, e); guard.reset(); guard.careful(); if (++n < 20) return; n = -1; if (!off) return guard.fall('part', name + ', ' + (e?.message || e), false); guard.lost.push(name); try { off(); } catch (x) { guard.tell(name, x); } } }; return o;
  },
  // three.js leaves its settings half changed when something throws in the middle of a picture
  reset() { if (r && base) for (const k in base) r[k] = base[k]; r?.setClearColor(0x000000, 0); try { this.fixed?.(); } catch (e) { this.tell('reset', e); } },
  // how three.js looks when all is well, for reset()
  draws() { base = {}; for (const k of ['_callDepth', '_currentRenderContext', '_currentRenderObjectFunction', '_handleObjectFunction', '_currentRenderBundle', '_currentSourceMaterial', '_renderTarget', '_activeCubeFace', '_activeMipmapLevel', '_mrt', '_renderObjectFunction', 'autoClear', 'autoClearColor', 'autoClearDepth', 'autoClearStencil', 'opaque', 'transparent', 'contextNode', 'lighting', 'toneMapping', 'outputColorSpace', 'dithering']) if (k in r) base[k] = r[k]; },
  // From the first error on, everything in the world is drawn under watch: one broken thing is left out of the picture and taken away after five errors, the others stay. Not earlier, because watching a thousand things costs processor time in every picture
  careful() {
    if (!base || this.watched) return; this.watched = true; const f = r.renderObject, om = new WeakMap(), n = new WeakMap(), K = ['colorNode', 'depthNode', 'positionNode', 'side'];
    r.renderObject = function (o, s, c, g, m, q, l, p, i) { const d = this._callDepth, w = s.overrideMaterial; if (w && !om.has(w)) om.set(w, K.map(k => w[k])); try { f.call(this, o, s, c, g, m, q, l, p, i); } catch (e) { if (o.isQuadMesh || this._callDepth !== d) throw e; /* a whole pass broke, not this thing */ if (w) K.forEach((k, j) => { w[k] = om.get(w)[j]; }); const t = (n.get(o) || 0) + 1; n.set(o, t); guard.tell('drawing ' + (o.name || m.name || o.type), e); if (t === 5) { guard.lost.push(o.name || m.name || o.type); o.removeFromParent(); } } };
  },

  // ---- the card
  // Asks again while the browser starts its graphics part anew. Measured in Chrome 159: 1 s after a first crash, after a second one the page must also be loaded again, after a third the browser keeps the card from this site for two minutes. page('none') waits for that
  async adapter(o) {
    const n = get(tab, 'od.none') || 0; for (const ms of this.why ? [0, 400, 1200, 2500] : [0, 400, 1200]) { if (!navigator.gpu) return null; await sleep(ms); const a = await Promise.race([navigator.gpu.requestAdapter(o).catch(() => null), sleep(10000)]); if (a) { set(tab, 'od.none', null); return a; } }
    if (this.why && n < 2 && !HOLD) { set(tab, 'od.none', n + 1); gone = true; set(disk, KEY + id, null); location.reload(); await new Promise(() => {}); } return null;
  },
  watch(x) {
    r = x; const d = this.dev = x.backend.device; d.lost.then(i => { if (gone || i.reason === 'destroyed') return; console.error('CARD LOST', i.message); this.fall('card', i.message); });
    const say = x.onError; x.onError = e => { const k = e.type + e.message, n = (told.get(k) || 0) + 1; told.set(k, n); if (n < 3) say.call(x, e); bad++; if (/OutOfMemory/.test(e.type) && R.lv < 2) this.fall('memory', e.message); };
    // plants are drawn from a table that starts in the middle of their list. A card that can't do that would show none, so each row becomes a plain draw
    if (!d.features.has('indirect-first-instance') || Q.has('plain')) { const E = GPURenderPassEncoder.prototype, was = E.drawIndexedIndirect; E.drawIndexedIndirect = function (b, at) { const t = b._rows, i = at >> 2; if (!t) return was.call(this, b, at); if (t[i + 1]) this.drawIndexed(t[i], t[i + 1], t[i + 2], t[i + 3], t[i + 4]); }; const make = x.backend.createIndirectStorageAttribute; x.backend.createIndirectStorageAttribute = function (a) { make.call(this, a); const b = this.get(a.isInterleavedBufferAttribute ? a.data : a).buffer; if (b) b._rows = a.array; }; }
  },

  // ---- shaders. q: the promise, o: what is drawn with it, make(o): orders it once more
  // What goes into `wait` always settles, also when the driver never answers, so loading may simply wait for all of them
  shader(q, o, wait, make, again = false) {
    let end; const p = new Promise(k => { end = k; }), done = () => { wait.delete(p); end(); }, e = { o, make, done, wait, again, quad: !!o.object.isQuadMesh, name: o.material.name || o.object.name || o.material.type }; late.set(q, e); wait.add(p);
    const off = () => { if (!late.delete(q)) return; done(); quiet = 0; if (r?.backend.get(o.pipeline).error) { this.lost.push(e.name); this.tell('shader ' + e.name, 'does not compile'); this.short(e); } }; q.then(off, off);
  },
  late() { quiet = 0; const l = [...late], fresh = l.filter(e => !e[1].again); for (const [q, e] of fresh.length ? fresh : l) { late.delete(q); if (!e.again) { this.tell('shader ' + e.name, 'ordered again'); const l = []; e.make(e.o, l); for (const p of l) this.shader(p, e.o, e.wait, e.make, true); e.done(); } else { e.done(); this.lost.push(e.name); this.tell('shader ' + e.name, 'never came'); if (this.short(e)) return; } } },
  // A shader is missing for good. The first time the game loads again and asks for simpler ones (guard.plain), after that it plays without that thing. Without a full screen step there is no picture at all
  short(e) { if (HOLD || !e.quad && (this.G?.ready || this.plain)) return false; if (!this.plain) R.once.push('shader'); this.fall('shader', e.name); return true; },

  // ---- files: a download that stops for a while is given up, core/net.js then asks again
  async ask(u) { const c = new AbortController(), ms = LONG * 500; let t; const go = () => { clearTimeout(t); t = setTimeout(() => c.abort(new Error(u + ' stopped on the way')), ms); }; go(); try { const a = await fetch(u, { signal: c.signal }); if (!a.ok || !a.body) { clearTimeout(t); return a; } return new Response(a.body.pipeThrough(new TransformStream({ transform(x, q) { go(); q.enqueue(x); }, flush() { clearTimeout(t); } })), a); } catch (e) { clearTimeout(t); throw e; } },

  // ---- falling and coming back
  place() { const G = this.G; try { return G?.ready && G.play && G.game ? G.game.place() : this.back; } catch { return this.back; } },
  fall(why, detail = '', safer = true) {
    if (gone) return; this.tell(why, detail); if (HOLD) { gone = true; return page('lost', detail); } gone = true; const G = this.G, p = this.place(); if (G) { G.paused = true; try { G.sound?.rest(); document.exitPointerLock?.(); } catch {} }
    set(disk, KEY + id, null); set(tab, 'od.back', { ...p, t: Date.now(), why }); curtain('Coming back');
    if (document.hidden) return document.addEventListener('visibilitychange', () => location.reload(), { once: true }); // the computer slept, or the card was taken while nobody looked: not our fault
    note(safer); if (R.falls.length > 2) page(why === 'net' ? 'net' : why === 'start' || why === 'part' || why === 'shader' ? 'fail' : 'lost', detail); else location.reload();
  },
  // loading ended with an error
  failed(e) {
    const t = String(e?.message || e), G = this.G; if (gone) return; if (G) G.failed = String(e); if (/no graphics adapter|Unable to create WebGPU adapter/i.test(t)) { gone = true; return page('none', t); }
    if (e?.net || /Failed to fetch|NetworkError|Load failed|stopped on the way|came with \d+ of|\b[45]\d\d$/.test(t)) { if (!navigator.onLine) { gone = true; addEventListener('online', again, { once: true }); return page('net', t); } return this.fall('net', t, false); } // after an upload the old files are gone, a fresh page has the new names
    this.fall('start', t);
  },
  started() { this.back = null; set(tab, 'od.back', null); },
  // another tab with the game is in front: this one gives its memory back and loads again when somebody looks at it
  park() { if (gone) return; gone = true; const G = this.G, p = this.place(); if (G) G.paused = true; set(disk, KEY + id, null); set(tab, 'od.back', { ...p, t: Date.now(), why: '' }); curtain('Open in another tab'); try { G?.sound?.ctx?.close(); } catch {} this.dev?.destroy(); document.addEventListener('visibilitychange', () => location.reload(), { once: true }); },
};
const page = (k, detail = '') => { set(disk, KEY + id, null); if (guard.G) { guard.G.failed ||= k; guard.G.paused = true; } if (k === 'none' && navigator.gpu && !HOLD) setInterval(async () => { if (await navigator.gpu.requestAdapter().catch(() => null)) again(); }, 5000); if (window.GATE) return window.GATE(k, detail, again, forget); curtain({ net: 'No connection', none: 'No graphics card' }[k] || 'It stopped again'); hint({ net: 'The download stopped on the way. Please look at the internet connection.', none: 'The browser does not give out the graphics card at the moment. This page keeps asking and goes on by itself.' }[k] || 'Close other tabs and games, then try again. You go on from the same place.'); const b = document.createElement('button'), w = document.querySelector('#load .wait'); b.textContent = 'Try again'; b.onclick = again; w ? w.after(b) : document.body.append(b); };
const forget = () => { R.falls = []; save(); set(tab, 'od.none', null); }, again = () => { forget(); location.reload(); };
// the loading picture comes back over everything
const curtain = t => { const l = document.getElementById('load'); if (!l) return; l.style.transition = 'none'; l.classList.remove('off'); l.style.setProperty('--k', 1); l.querySelector('span').textContent = t; hint(''); };
const hint = t => { const l = document.querySelector('#load p'); if (!l) return; l._was ??= l.textContent; if (l.textContent !== (t || l._was)) l.textContent = t || l._was; };
let shut = false; const mark = () => { if (gone || shut || HOLD || BOT) return; set(disk, KEY + id, { id, t: Date.now(), on: !document.hidden && !guard.G?.over, p: guard.place() }); };

if (HOLD) set(tab, 'od.safe', null); else {
  const was = get(tab, 'od.id'); let killed = false, b = get(tab, 'od.back');
  // marks that nobody took away: that page died without a word. One that is a few seconds old and not from this tab may still be alive
  let keys = []; try { keys = Object.keys(disk || history.state || {}); } catch {} if (!BOT) for (const k of keys) if (k.startsWith(KEY)) { const m = get(disk, k); if (m && m.id !== was && now - m.t < 4000) continue; set(disk, k, null); if (!m || now - m.t > DAY) continue; if (m.on) killed = true; if ((m.p || m.on) && !(b?.t > m.t)) b = { ...m.p, t: m.t, why: m.on ? 'killed' : '' }; }
  if (killed) note(true); else save(); set(tab, 'od.id', id); if (b && b.t !== get(tab, 'od.back')?.t) set(tab, 'od.back', b); /* from a mark, which is gone now: the place must outlive another fall before the start */ if (b && now - b.t < DAY / 8) { guard.why = b.why; if ('x' in b) guard.back = b; } guard.safe = R.lv; mark();
  addEventListener('pageshow', () => { shut = false; }); addEventListener('pagehide', () => { if (gone) return; shut = true; /* the browser says hidden after this, which must not leave a mark */ const p = guard.place(); set(disk, KEY + id, null); if (p) set(tab, 'od.back', { ...p, t: Date.now(), why: '' }); });
  let air = null; try { if (!BOT) air = new BroadcastChannel('overdeep'); } catch {} if (air) { air.onmessage = () => { if (document.hidden) guard.park(); }; if (!document.hidden) air.postMessage(id); }
  document.addEventListener('visibilitychange', () => { mark(); if (!document.hidden) air?.postMessage(id); });
  // once a second. Time in a hidden tab does not count
  setInterval(() => {
    if (gone) return; mark(); if (document.hidden) return; const G = guard.G; ticks++;
    if (G && !G.ready && !G.failed) { const s = guard.sign(); if (s !== sign) { sign = s; still = 0; } else still++; total++; if (still > LONG * 4) return guard.fall('start', 'loading stopped at ' + s); hint(still > LONG / 2 ? 'This part takes unusually long. The game keeps trying, please leave this page open.' : total <= LONG / 2 ? '' : guard.fetching() ? 'This is a big download, but only the first time. Your browser keeps it.' : 'The first start takes the longest: the light of a whole planet is prepared for your graphics card. Your browser keeps it for the next time.'); }
    if (late.size && !G?.ready) { const l = document.querySelector('#load span'); if (l && /^Preparing/.test(l.textContent)) l.textContent = `Preparing the light, ${late.size} left`; }
    if (late.size) { if (++quiet >= LONG * ([...late.values()].every(e => e.again) ? 2 : 1)) guard.late(); } else quiet = 0;
    if (!G?.ready || G.paused) { asked = 0; return; }
    if (bad > 4) { bad = 0; if (++badT > 5 && !R.once.includes('errors')) { R.once.push('errors'); return guard.fall('card', 'errors in every picture'); } } else bad = badT = 0; // the browser refuses every picture: one new start, not more
    if (!asked) { asked = ticks; guard.dev?.queue.onSubmittedWorkDone().then(() => { asked = 0; }, () => { asked = 0; }); } else if (ticks - asked > LONG / 2) return guard.fall('card', 'the card does not answer');
    if (G.play && ++good === GOOD && R.lv && R.n < 4) { R = clean(); save(); }
  }, 1000);
}
export const stopped = !HOLD && R.falls.length > 2; if (stopped) gone = true; // main.js shows the page instead of loading a fourth time
export const giveUp = () => page('lost', guard.back?.why || '');
