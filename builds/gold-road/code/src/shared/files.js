// One way to fetch files, for every part. Small on purpose: no storage, no unpacking.
//   import { get, files } from '../shared/files.js';
//   const a = await get('/water/foam.bin');                          an ArrayBuffer that belongs to you alone (hand it to a worker if you like)
//   const j = await get('/light/clouds.json', { as: 'json', rank: 1 });   as: 'buffer' | 'json' | 'text' | 'blob'
// rank  0 the page itself, 1 what the first view needs, 3 the rest before "click to drive" (when you give none), 6 and above: afterwards, while he plays. Lower goes first.
//       Files of rank 6 and above wait until nobody has asked for an urgent one for files.gap ms, and only files.mostLate of them run at once, so they never take the line away from the start. When an urgent one comes after all, they stop reading until it is here.
// size  bytes, if you know them before: makes the progress line honest from the beginning. files.expect({ url: bytes, ... }) does it for a whole list.
// Every file gets five tries. A try ends when no byte has arrived for files.patience ms, not after a fixed time, so a slow line is no fault. A missing file (404, 410) is said at once.
//   raise(url, rank)     a waiting file becomes more (or less) urgent, for instance because he drives towards it
//   files.progress(5)    { got, all, open, known } bytes of all files up to that rank. all only knows what was asked for or expected. For the loading line
//   files.hold(true)     nothing of rank 6 and above starts until files.hold(false), for whoever keeps the order of the start
//   files.on(f)          f() after every piece that arrives, returns the way to stop listening
//   files.list           every file so far: { url, rank, got, size, tries, t0, t1, state }
const wait = ms => new Promise(k => setTimeout(k, ms)), heard = new Set(), sizes = new Map(), queue = []; let urgent = performance.now(), timer = 0;
export const files = { most: 6, mostLate: 2, late: 6, gap: 1500, patience: 20000, tries: 5, held: false, list: [], failed: [], hold(on) { files.held = on; next(); },
  expect(o) { for (const u in o) sizes.set(u, o[u]); }, on(f) { heard.add(f); return () => heard.delete(f); },
  progress(rank = 5) { let got = 0, all = 0, open = 0, known = true; const seen = new Set(); for (const f of files.list) { if (f.rank > rank) continue; seen.add(f.url); got += f.got; all += Math.max(f.size, f.got); if (f.state !== 'here') { open++; if (!f.size) known = false; } } for (const [u, n] of sizes) if (!seen.has(u)) all += n; return { got, all, open, known }; } };
export function get(url, { rank = 3, as = 'buffer', size = 0 } = {}) {
  return new Promise((ok, no) => { const f = { url, rank, as, size: size || sizes.get(url) || 0, got: 0, tries: 0, t0: 0, t1: 0, state: 'waits', ok, no }; files.list.push(f); queue.push(f); if (rank < files.late) urgent = performance.now(); next(); });
}
export const raise = (url, rank) => { for (const f of queue) if (f.url === url) f.rank = rank; next(); };
const busy = new Set();
function next() {
  for (;;) { if (!queue.length) return; let f = queue[0]; for (const q of queue) if (q.rank < f.rank) f = q;
    if (f.rank < files.late) { if (busy.size >= files.most) return; }
    else { if (files.held) return; let n = 0; for (const b of busy) { if (b.rank < files.late) return; n++; } if (n >= files.mostLate) return; const left = files.gap - (performance.now() - urgent); if (left > 0) { clearTimeout(timer); timer = setTimeout(next, left + 5); return; } }
    queue.splice(queue.indexOf(f), 1); busy.add(f); run(f); }
}
const first = () => { for (const b of busy) if (b.rank < files.late) return true; return false; };
const tell = () => { for (const h of heard) try { h(); } catch (e) { console.warn('files, listener', e); } };
async function run(f) {
  f.t0 = performance.now(); f.state = 'runs'; let last;
  for (; f.tries < files.tries;) { f.tries++; f.got = 0; const stop = new AbortController(); let seen = performance.now(); const watch = setInterval(() => { if (performance.now() - seen > files.patience) stop.abort(new Error('no byte for ' + files.patience / 1000 + ' s')); }, 1000);
    try {
      const r = await fetch(f.url, { signal: stop.signal }); seen = performance.now(); if (!r.ok) throw Object.assign(new Error(`missing ${f.url} (${r.status})`), { final: r.status === 404 || r.status === 410 });
      const packed = r.headers.get('content-encoding'), n = packed ? 0 : +r.headers.get('content-length') || 0; if (n) f.size = n;                       // packed on the way: the header counts the packed bytes, the reader the unpacked ones
      let a = n ? new Uint8Array(n) : null, parts = a ? null : []; const R = r.body.getReader();
      for (;;) { while (f.rank >= files.late && first()) { seen = performance.now(); await wait(40); } const { done, value } = await R.read(); if (done) break; seen = performance.now(); if (a) { if (f.got + value.length > n) throw new Error('longer than announced'); a.set(value, f.got); } else parts.push(value); f.got += value.length; tell(); }
      if (a ? f.got !== n : !f.got && f.size) throw new Error(`only ${f.got} of ${n} bytes`); if (!a) { a = new Uint8Array(f.got); let o = 0; for (const p of parts) { a.set(p, o); o += p.length; } f.size = f.got; }
      clearInterval(watch); let v = a.buffer; if (f.as === 'json' || f.as === 'text') { v = new TextDecoder().decode(a); if (f.as === 'json') v = JSON.parse(v); } else if (f.as === 'blob') v = new Blob([a], { type: r.headers.get('content-type') || '' });
      f.t1 = performance.now(); f.state = 'here'; busy.delete(f); if (f.rank < files.late) urgent = f.t1; const { ok } = f; f.ok = f.no = null; tell(); ok(v); return next();
    } catch (e) { clearInterval(watch); last = e; stop.abort(); if (e.final) break; if (f.tries < files.tries) await wait(300 * f.tries * f.tries); }
  }
  f.t1 = performance.now(); f.state = 'missing'; busy.delete(f); files.failed.push(f.url); const { no } = f; f.ok = f.no = null; no(new Error(`${f.url}: ${last?.message || last}`)); next();
}
