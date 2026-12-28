// Files arrive, also over a bad line. Sits under every fetch of the page, so a part needs nothing for it: const r = await fetch('/concrete/tex/a_0.ktx2').
//   A request that breaks off or gets no answer is asked again from the byte where it stopped (a server that cannot do that sends all of it, what had arrived is jumped over): the part sees one whole file. A file shorter than announced counts as broken off.
//   There is no time limit as long as anything arrives. Silence of PATIENCE seconds on the whole line ends a try. After five minutes without any luck it gives up.
//   Files with a stamp (G.files, made by tools/play.mjs) are asked for as /name?v=stamp, which the browser may keep for ever: the next visit asks for nothing.
//   A signal handed over (src/shared/files.js does it) still ends everything at once.
// N.got bytes so far, N.busy seconds with a file on its way, N.open files under way, N.wants how many of them somebody waits for already, N.last when the last byte came, N.trouble a sentence while the line is gone.
//   N.ahead(['/a.bin', ...])  starts files before their part asks for them (src/game/ahead.js, preload(g) in src/game/join/*.js). The part's own fetch then gets what is already on its way.
//   N.forget()  at the end of the loading: lets go of what nobody asked for and returns the names, so a list that is out of date is seen.
export const PATIENCE = 25, STUCK = 90, GIVE_UP = 300, AT_ONCE = 5;
export function net({ win = window, F = win.fetch.bind(win), now = () => performance.now(), sleep = s => new Promise(k => setTimeout(k, s * 1000)), stamps = null, room = 96e6, patience = PATIENCE } = {}) {
  let since = 0; const N = { got: 0, files: 0, last: now(), trouble: '', again: 0, held: 0, wants: 0, room /* bytes that ahead() may keep before their part asks for them */, get open() { return open; }, get busy() { return busy + (open ? (now() - since) / 1000 : 0); }, ahead, forget, stamped, fetch: get }; let open = 0, busy = 0;
  const enter = () => { if (!open++) since = now(); }, leave = () => { if (!--open) busy += (now() - since) / 1000; }, heard = n => { N.got += n; N.last = now(); if (N.trouble) N.trouble = ''; };
  function stamped(url) { const s = (stamps || win.G?.files)?.[url], at = win.G?.at; return !s ? url : at ? at + s : url + '?v=' + s; }          // G.at: the public web version (tools/web.mjs), every file lies in one folder under a name made of its content
  const path = u => { try { const a = new URL(typeof u === 'string' ? u : u.url || String(u), win.location.href); return a.origin === win.location.origin && /^https?:$/.test(a.protocol) ? decodeURIComponent(a.pathname) + a.search : ''; } catch { return ''; } };
  // One try with a watch on it: ends when the whole line has been silent, or this one file for much longer (others may stand before it in the queue of the browser)
  const watched = () => { const c = new AbortController(); let seen = now(); const t = setInterval(() => { const own = (now() - seen) / 1000, all = (now() - N.last) / 1000; if (own > STUCK || own > patience && all > patience) c.abort(new Error('nothing arrived for ' + Math.round(own) + ' s')); }, 1000); return { signal: c.signal, seen() { seen = now(); }, end() { clearInterval(t); }, stop() { clearInterval(t); c.abort(); } }; };
  // Waits longer from time to time. t0: since when nothing worked
  const rest = async (i, t0, e) => { N.again++; if ((now() - t0) / 1000 > GIVE_UP) throw e; if (i > 1) N.trouble = 'The connection is gone, trying again'; await sleep(Math.min(8, .4 * 2 ** i)); };
  async function ask(url, o) {                                               // the answer's head. A busy server is asked again too, a missing file is not
    for (let i = 0, t0 = now(); ; i++) { const w = watched(); try { const r = await F(stamped(url), { ...o, signal: o.signal ? AbortSignal.any([o.signal, w.signal]) : w.signal }); w.seen(); if (r.status < 500 && r.status !== 429 || i > 4) { heard(0); return { r, w }; } w.stop(); await rest(i, t0, new Error(url + ' ' + r.status)); } catch (e) { w.stop(); if (o.signal?.aborted) throw e; await rest(i, t0, e); if (o.signal?.aborted) throw e; } }
  }
  async function get(u, o) {
    const m = o?.method || (typeof u === 'object' && u.method) || 'GET', url = m === 'GET' ? path(u) : ''; if (!url || url.startsWith('/__')) return F(u, o);
    const p = early.get(url); if (p) { early.delete(url); if (!p.r) { const i = line.indexOf(p); if (i >= 0) line.splice(i, 1); } else { N.wants++; const r = await p.r.finally(() => N.wants--); N.held -= p.size; go(); if (r) return r; } }
    const q = typeof u === 'object' && !(u instanceof URL) ? u : null; return whole(url, { cache: o?.cache, headers: o?.headers || q?.headers, credentials: 'same-origin', signal: o?.signal || q?.signal });
  }
  const fromHere = new Set();                                                          // files whose server gives no usable pieces
  async function whole(url, o, early = false) {
    enter(); if (!early) N.wants++; N.files++; let done = false; const end = () => { if (!done) { done = true; if (!early) N.wants--; leave(); } }, a = await ask(url, o).catch(e => { end(); throw e; }); let { r, w } = a; if (!r.ok || !r.body) { w.end(); end(); return r; }
    const packed = r.headers.get('content-encoding'), want = +r.headers.get(packed ? 'x-bytes' : 'content-length') || 0, scale = packed && want && +r.headers.get('content-length') / want || 1 /* counted as what came over the line, not as what it was unpacked to */, tag = r.headers.get('etag'), head = { status: r.status, statusText: r.statusText, headers: r.headers }; let R = r.body.getReader(), got = 0, skip = 0, i = 0, t0 = 0;
    // the next piece, null at the end. After a break the file is asked for again and what was handed out already is jumped over
    const next = async () => { for (;;) { try { const { done: over, value } = await R.read(); w.seen(); if (over) { if (skip || want && got !== want) throw new Error(`${url} broke off after ${got} of ${want || '?'} bytes`); w.end(); end(); return null; }
          let v = value; if (skip) { const k = Math.min(skip, v.length); skip -= k; N.last = now(); if (k === v.length) continue; v = v.subarray(k); } got += v.length; i = 0; heard(v.length * scale); return v; }
        catch (e) { w.stop(); if (!i) t0 = now(); try { if (o.signal?.aborted) throw e; await rest(i++, t0, e); let from = got && tag && !/^W/.test(tag) && !fromHere.has(url), b = await ask(url, from ? { ...o, headers: { ...Object.fromEntries(new Headers(o.headers || {})), range: `bytes=${got}-`, 'if-range': tag } } : o); const at = b.r.status === 206 ? +/^bytes (\d+)-/.exec(b.r.headers.get('content-range') || '')?.[1] : 0;
          if (from && (b.r.status === 416 || b.r.status === 206 && (at !== got || b.r.headers.get('content-encoding')))) { fromHere.add(url); b.w.stop(); continue; }      // a server that counts pieces in another way: from the beginning then
          if (!b.r.ok || !b.r.body || got && tag !== b.r.headers.get('etag')) { b.w.stop(); throw Object.assign(new Error(`${url} changed or went away while it was loading`), { final: true }); } ({ r, w } = b); R = r.body.getReader(); skip = got - at; } catch (e2) { end(); throw e2; } } } };
    const out = new Response(new ReadableStream({ async pull(c) { const v = await next(); if (v) c.enqueue(v); else c.close(); }, cancel() { w.stop(); end(); } }, { highWaterMark: 0 }), head), native = out.arrayBuffer.bind(out); let used = false;
    // straight into one block of the right size: no second copy in memory
    out.arrayBuffer = async () => { if (used || out.bodyUsed || out.body.locked || !want) return native(); used = true; const b = new Uint8Array(want); let n = 0; for (let v; (v = await next());) { b.set(v, n); n += v.length; } return b.buffer; };
    return out;
  }
  // ---- before anybody asks ----
  const early = new Map(), line = []; let running = 0;
  function ahead(urls) { for (const u of urls) { const url = path(u); if (!url || early.has(url)) continue; const p = { url, r: null, size: 0 }; early.set(url, p); line.push(p); } go(); }
  function forget() { const l = [...early.values()].filter(p => p.r).map(p => p.url); early.clear(); line.length = 0; N.held = 0; return l; }
  function go() { while (running < AT_ONCE && line.length && N.held < N.room) { const p = line.shift(); running++; p.r = whole(p.url, { credentials: 'same-origin' }, true).then(async r => { if (!r.ok) return r; const b = await r.arrayBuffer(); p.size = b.byteLength; if (early.get(p.url) === p) N.held += p.size; else p.size = 0; const q = new Response(b, { status: r.status, headers: r.headers }); q.arrayBuffer = async () => b; return q; }).catch(() => null).finally(() => { running--; go(); }); } }
  return N;
}
// Pictures too: a file that is whole but could not be unpacked (happens when memory is short) gets three more tries.
export function install(win = window) {
  const N = net({ win }); if (win.G?.at) { const A = win.Audio; win.Audio = function (u) { return new A(u ? N.stamped(u) : u); }; }      /* the radio plays its song without fetch */ win.fetch = (u, o) => N.fetch(u, o); const make = win.createImageBitmap?.bind(win);
  if (make) win.createImageBitmap = async (...a) => { for (let i = 0; ; i++) try { return await make(...a); } catch (e) { if (i > 2 || !(a[0] instanceof Blob)) throw e; N.again++; await new Promise(k => setTimeout(k, 500 * (i + 1))); } }; return N;
}
// Pictures that three.js loads as <img> go the same way: src/game/main.js hands over its ImageLoader
export function pictures(ImageLoader) {
  const L = ImageLoader.prototype, load = L.load; L.load = function (u, ok, on, no) {
    if (/^(blob|data):/.test(u)) return load.call(this, u, ok, on, no); const url = this.manager.resolveURL((this.path || '') + u), M = this.manager; M.itemStart(url);
    const img = document.createElementNS('http://www.w3.org/1999/xhtml', 'img'); (async () => { const r = await fetch(url); if (!r.ok) throw new Error(`missing ${url} (${r.status})`); const b = await r.blob(); for (let i = 0; ; i++) { const s = URL.createObjectURL(b); try { await new Promise((k, x) => { img.onload = k; img.onerror = () => x(new Error('could not be unpacked')); img.src = s; }); return; } catch (e) { if (i > 2) throw new Error(url + ': ' + (e?.message || e)); await new Promise(k => setTimeout(k, 500 * (i + 1))); } finally { URL.revokeObjectURL(s); } } })().then(() => { ok?.(img); M.itemEnd(url); }, e => { no?.(e); M.itemError(url); M.itemEnd(url); }); return img; };
}
