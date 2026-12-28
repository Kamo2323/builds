// Keeps every ride he plays. From "ready" on the hands are recorded 60 times a second (src/core/record.js), and 30 times a second where the car and she really are and how fast.
// At every pause, when the page is closed and from time to time (each time the ride has grown by a third) the whole session so far goes to shots/rides/<date and time>.json. tools/film/ride.mjs draws any part of it later in the film setting. M marks the moment.
// The same hands alone do not give quite the same ride: loose things get their bodies once per picture, and the game may change after he played. So the replay plays the hands and is put back onto the recorded places 30 times a second. What it is put right by is fractions of a millimetre as long as nothing else has changed.
import { Recorder } from '../core/record.js'; import { L } from '../shared/level.js';
const two = n => String(n).padStart(2, '0'), b64 = a => { const b = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let t = ''; for (let i = 0; i < b.length; i += 8192) t += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(t); };
export const EVERY = 4, ROW = 27;                              // steps (1/120 s) between two lines, numbers in a line
// car: place 3, turn 4, speed 3, spin 3, wheels 4. She: place 3, facing 1, speed 3, wish 2, in the car or led 1
export const row = (core, v, o = new Float32Array(ROW)) => { const p = core.player, m = p.mover; if (v?.thing) { const b = v.thing.b; for (let i = 0; i < 7; i++) o[i] = b[i]; const l = v.thing.body.GetLinearVelocity(); o[7] = l.GetX(); o[8] = l.GetY(); o[9] = l.GetZ(); const w = v.thing.body.GetAngularVelocity(); o[10] = w.GetX(); o[11] = w.GetY(); o[12] = w.GetZ(); for (let i = 0; i < 4; i++) o[13 + i] = v.wheels?.[i]?.w?.GetAngularVelocity?.() || 0; } o[17] = m.x; o[18] = m.y; o[19] = m.z; o[20] = m.yaw; o[21] = m.vx; o[22] = m.vy; o[23] = m.vz; o[24] = p.v.x; o[25] = p.v.z; o[26] = m.held ? 1 : 0; return o; };
const set = (core, v, q) => {
  const w = core.world, p = core.player, m = p.mover; if (v?.thing) { const t = v.thing; if (t.body.IsActive() || Math.hypot(q[7], q[8], q[9]) > .02) { w.r1.Set(q[0], q[1], q[2]); w.q1.Set(q[3], q[4], q[5], q[6]); w.v1.Set(q[7], q[8], q[9]); w.v2.Set(q[10], q[11], q[12]); w.B.SetPositionRotationAndVelocity(t.id, w.r1, w.q1, w.v1, w.v2); t.read(); for (let i = 0; i < 4; i++) v.wheels?.[i]?.w?.SetAngularVelocity?.(q[13 + i]); } }
  if (!q[26] && !m.held) { m.put(q[17], q[18], q[19], q[20]); m.vx = q[21]; m.vy = q[22]; m.vz = q[23]; p.v.x = q[24]; p.v.z = q[25]; m.b[0] = m.x; m.b[1] = m.y + m.ease; m.b[2] = m.z; m.b[3] = m.yaw; }
};
// which door she takes and where she gets out: that depends on what stands beside the car, so it is kept as well
const seat = p => { const s = p.seat; return s ? { way: s.way, door: s.door, to: s.to || null, i: s.i } : null; };
// How the game really ran on the computer it was played on, for us who cannot measure there. One line every 2 s of play (read it with tools/speed/ran.mjs), under 40 kB for ten minutes. Nothing about him or his computer beyond the browser's version, the maker of the graphics chip and sizes, and it goes nowhere but into the ride's own file
export const RAN = ['s', 'm', 'state', 'step', 'cpu', 'every', 'refresh', 'card', 'own', 'begun', 'done', 'gap', 'inner', 'innerH', 'canvas', 'canvasH', 'dpr', 'limit', 'water', 'late', 'held', 'ownMax', 'cardRaw', 'shownOdd'];
// The refresh time and the time JS actually started can differ. The queue
// column counts refreshes we deliberately skipped after the frame was due.
// blockedAt is the queue depth on the first skipped refresh. The existing
// pending column measures it later, when the next picture finally began.
// Only exceptions allocate rows. Keep totals even if the detail fills up.
export function macTrace(pace, ride, at, metre, win = null) {
  const k = pace.pick, out = ride.cadence = {
    cols: ['s', 'm', 'pageMs', 'cause', 'refreshGap', 'startGap', 'queue', 'pending', 'card', 'prevOwn', 'prevStep', 'step', 'mode', 'k', 'blockedAt'],
    frames: 0, even: 0, over50: 0, max: 0, late: 0, hold3: !!pace.hold3, byMode: {}, longtasks: [], rows: []
  };
  const bucket = key => out.byMode[key] ||= {
    frames: 0, even: 0, late: 0, over50: 0, max: 0,
    start: [0, 0, 0, 0, 0, 0], finish: [0, 0, 0, 0, 0, 0, 0, 0, 0], shown: [0, 0, 0, 0, 0, 0],
    held: 0, heldFrames: 0, notice0: 0, ownMax: 0, own20: 0, rafErrMax: 0, rafErrOver1: 0
  };
  let last = 0, cpu = 0, step = -1, lastDone = 0, prevShow = 0, haveDone = false;
  const ms = x => Math.round(x * 10) / 10;
  try {
    if (typeof PerformanceObserver === 'function' && (!PerformanceObserver.supportedEntryTypes || PerformanceObserver.supportedEntryTypes.includes('longtask'))) {
      new PerformanceObserver(list => {
        for (const e of list.getEntries()) if (out.longtasks.length < 100) out.longtasks.push([ms(at()), Math.round(e.duration)]);
      }).observe({ type: 'longtask', buffered: false });
    }
  } catch {}
  pace.trace = (t, a, b, before, held, blockedAt = 0) => {
    out.hold3 = !!pace.hold3;
    const own = b - a;
    if (!before) haveDone = false;
    if (last && before && k.H > 0) {
      const gap = a - last, refresh = t - before, tolerance = k.H * .5, mode = k.C.top > 0 ? 'quick' : 'sharp', m = bucket(mode + '/' + k.k);
      out.frames++; m.frames++;
      if (Math.abs(refresh - k.T) < tolerance) { out.even++; m.even++; }
      if (gap > 50) { out.over50++; m.over50++; }
      if (gap > out.max) out.max = ms(gap);
      if (gap > m.max) m.max = ms(gap);
      m.start[Math.min(5, Math.max(0, Math.round(gap / k.H) - 1))]++;
      if (held) { m.held += held; m.heldFrames++; }
      if (own > m.ownMax) m.ownMax = ms(own);
      if (own > 20) m.own20++;
      const rafErr = Math.abs(refresh - Math.round(refresh / k.H) * k.H);
      if (rafErr > m.rafErrMax) m.rafErrMax = ms(rafErr);
      if (rafErr > 1) m.rafErrOver1++;
      if (win) { win.held += held; if (own > win.ownMax) win.ownMax = own; }
      if (refresh >= k.T + tolerance || gap >= k.T + tolerance) {
        out.late++; m.late++; if (win) win.late++;
        const cause = held ? 'queue' : refresh >= k.T + tolerance ? 'refresh' : 'callback';
        if (out.rows.length < 2048) out.rows.push([ms(at()), Math.round(metre()), Math.round(a), cause,
          ms(refresh), ms(gap), held, k.waiting - 1, ms(k.card), ms(cpu), step, k.i, mode, k.k, blockedAt]);
      }
    }
    last = a; cpu = own; step = k.i;
  };
  pace.doneTrace = (t, a, b, c, every, quick) => {
    const H = k.H; if (!(H > 0)) return;
    const m = bucket((quick ? 'quick' : 'sharp') + '/' + every);
    m.finish[Math.min(8, Math.max(0, Math.floor((c - t) / H)))]++;
    if (haveDone && c - lastDone < 2) m.notice0++;
    const show = t + Math.ceil((c + 2 - t) / H) * H;
    if (haveDone && c - lastDone < 500) {
      const diff = Math.max(1, Math.round((show - prevShow) / H));
      m.shown[Math.min(5, diff - 1)]++;
      if (win && diff !== every) win.shownOdd++;
    }
    prevShow = show; lastDone = c; haveDone = true;
  };
}
function ran(g, at, win) {
  const G = globalThis.G, R = { version: 1, cols: RAN, rows: [], start: null, log: null }, r1 = x => +(+x || 0).toFixed(1); let b = 0, d = 0;
  const first = () => { const L = G.view?.level?.L || {}, m = {}; for (const e of performance.getEntriesByType('mark')) m[e.name] = Math.round(e.startTime); let mb = 0, kept = 0, files = 0, last = 0; for (const e of performance.getEntriesByType('resource')) { files++; mb += e.transferSize || 0; if (!e.transferSize && e.decodedBodySize) kept++; if (e.responseEnd > last && !/__save/.test(e.name)) last = e.responseEnd; }
    const w = L.who || {}, F = G.game.pace?.found; return { found: F || null, ready: Math.round(performance.now()), marks: m, parts: G.game.parts, files, filesFromCache: kept, MB: r1(mb / 1e6), got: r1((G.net?.got || 0) / 1e6), lastFile: Math.round(last), vendor: w.vendor, chip: w.chip, gb: w.gb, chrome: w.chrome, mem: L.mem, wild: L.wild, dense: L.dense, page: [innerWidth, innerHeight], screen: [screen.width, screen.height], quick: G.game.pace?.pick ? G.game.pace.pick.C.top > 0 : null, code: (G.game.code || []).length || undefined }; };
  setInterval(() => { try { if (g.core.paused || document.hidden) { const c = G.game?.pace?.count; if (c) { b = c.begun; d = c.done; c.gap = 0; } if (win) win.late = win.held = win.ownMax = win.shownOdd = 0; return; } R.start ||= first(); if (R.rows.length > 1800) return; const P = G.game.pace, k = P?.pick, c = P?.count, V = G.view, L = V.level.L, v = g.vehicle, p = g.core.player;
    R.rows.push([r1(at()), Math.round((v?.road?.s || 0) + (g.path?.zero || 0)), p.state, L.step, L.cpu, k?.k || 0, r1(k?.H), r1(k?.card), r1(k?.own), c ? c.begun - b : 0, c ? c.done - d : 0, c ? Math.round(c.gap) : 0, V.rw, V.rh, V.w, V.h, r1(devicePixelRatio), k ? k.limit + (k.loading ? ' loading' : '') : '', (g.part.water?.parts || []).map(w => (w.o?.id || w.name || '?') + ' ' + Math.round(w.far ?? -1) + (w.asleep ? ' asleep' : w.hid ? ' hidden' : w.seen ? '' : ' out') ).join(', '), win ? win.late : 0, win ? win.held : 0, win ? r1(win.ownMax) : 0, r1(k?.rawCard), win ? win.shownOdd : 0]); if (c) { b = c.begun; d = c.done; c.gap = 0; } if (win) win.late = win.held = win.ownMax = win.shownOdd = 0; if (k) R.log = k.log.slice(-400); } catch {} }, 2000); return R;
}
export function rides(g) {
  const { core } = g, d = new Date(), name = `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}_${two(d.getHours())}-${two(d.getMinutes())}-${two(d.getSeconds())}`, rec = core.record, win = { late: 0, held: 0, ownMax: 0, shownOdd: 0 }, S = { name, marks: [], parts: [], states: [], seats: [], saved: 0, off: false /* this server takes no rides */, at: () => (core.steps - base) / 120 };
  S.ran = ran(g, S.at, win); let base = core.steps, from = 0, box = null, timer = 0, busy = false, again = false, T = new Float32Array(ROW * 3600), n = 0; rec.start(true); const line = new Float32Array(ROW);
  core.on('after', () => { if ((core.steps - base) % EVERY) return; if (n + ROW > T.length) { const b = new Float32Array(T.length * 2); b.set(T); T = b; } T.set(row(core, g.vehicle, line), n); n += ROW; }); let ask = false; core.on('state', p => { S.states.push([+S.at().toFixed(3), p.state]); ask = p.state === 'enter' || p.state === 'exit'; }); S.states.push([0, core.player.state]); core.on('after', () => { if (ask) { ask = false; S.seats.push(seat(core.player)); } });
  // what was turned into text once is kept, so saving a long session costs no more than saving a short one. Pieces of whole threes of lines, so that they can stand one behind the other
  const kept = { rec: [[], 0], trace: [[], 0] }, grow = (k, have, cut, lines) => { const K = kept[k], m = have - (have - K[1]) % (lines * 3); if (m > K[1]) { K[0].push(b64(cut(K[1], m))); K[1] = m; } return [...K[0], have > m ? b64(cut(m, have)) : '']; };
  const text = () => [JSON.stringify({ version: 3, name, query: location.search, odd: base & 1, seconds: +S.at().toFixed(3), parts: S.parts, marks: S.marks, states: S.states, seats: S.seats, start: core.stats.start, ran: S.ran }).slice(0, -1), ',"rec":"', ...grow('rec', rec.data.length, (a, b) => Float32Array.from(rec.data.slice(a, b)), 10), '","trace":"', ...grow('trace', n, (a, b) => T.slice(a, b), ROW), '"}'];
  S.save = async last => { if (!rec.on || S.off || S.at() < 1 || S.saved && S.at() - S.saved < 20 && !last) return; if (busy) { again = true; return; } busy = true; const at = S.at(), t0 = performance.now(); try { const body = new Blob(text()), t1 = performance.now(); const r = await fetch(`/__save/rides/${name}.json`, { method: 'POST', body, keepalive: !!last && body.size < 60000 }); if (r.ok) { S.saved = at; (S.ran.saves ||= []).push([+at.toFixed(1), Math.round(t1 - t0), Math.round(performance.now() - t0), +(body.size / 1e6).toFixed(2)]); } else if (r.status >= 400 && r.status < 500) S.off = true; } catch (e) { g.warn('saving the ride', e); } busy = false; if (again) { again = false; S.save(); } };
  const note = t => { if (!box) { box = document.createElement('div'); box.className = 'gr'; box.style.cssText = 'left:50%;top:7%;transform:translateX(-50%);font-size:22px;transition:opacity .6s;opacity:0'; document.body.append(box); } box.textContent = t; box.style.opacity = 1; clearTimeout(timer); timer = setTimeout(() => { box.style.opacity = 0; }, 1800); };
  addEventListener('keydown', e => { if (e.code !== 'KeyM' || e.repeat || core.paused) return; const t = +S.at().toFixed(2); S.marks.push(t); note(`Moment ${S.marks.length} marked`); });
  core.on('pause', on => { const t = +S.at().toFixed(2); if (!on) { from = t; return; } if (t - from > 1) S.parts.push([from, t]); S.save(); });
  addEventListener('pagehide', () => S.save(true)); if (!L.one) setInterval(() => { if (!core.paused && S.at() - S.saved > Math.max(60, S.at() / 3)) S.save(); }, 5000);      // the whole ride is sent every time, 7.5 kB for a second of play: every minute that would be 800 MB in an hour, so it is about four times the last size in all
  S.trace = pace => macTrace(pace, S.ran, S.at, () => (g.vehicle?.road?.s || 0) + (g.path?.zero || 0), win);
  S.note = note; return S;
}
// Plays a saved ride back in a page opened with &hold. Quick: without pictures up to second "to". off: the farthest the car or she was from the recorded place, in metres, before being put right. free: hands alone, nothing is put right
export function replay(g, file, free = false) {
  g.part.her?.move?.seat?.pace?.(false); const { core } = g, bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), T = new Float32Array(bytes(file.trace).buffer), base = core.steps, line = new Float32Array(ROW), R = { off: 0, second: 0, at: 0, wrong: null, over: 0, mean: 0, states: [[0, core.player.state]], get t() { return (core.steps - base) / 120; } }; let lines = 0;
  if ((base & 1) !== file.odd) g.warn('ride', new Error('starts on the other half step')); let ask = false, seats = 0; core.on('state', p => { R.states.push([+R.t.toFixed(3), p.state]); ask = p.state === 'enter' || p.state === 'exit'; }); core.on('after', () => { if (!ask) return; ask = false; const k = file.seats?.[seats++], p = core.player, s = p.seat; if (k && s && !free) { s.way = k.way; s.i = k.i; s.to = k.to; s.door = s.v.doors.find(d => d.side === k.door.side && d.at[0] === k.door.at[0]) || k.door; s.v.doorSide = Math.sign(s.door.at[0]) || 1; } });
  core.on('after', () => { const n = core.steps - base; if (n % EVERY) return; const i = (n / EVERY - 1) * ROW; if (i < 0 || i + ROW > T.length) return; row(core, g.vehicle, line); let o = Math.hypot(line[0] - T[i], line[1] - T[i + 1], line[2] - T[i + 2]); if (!T[i + 26]) o = Math.max(o, Math.hypot(line[17] - T[i + 17], line[18] - T[i + 18], line[19] - T[i + 19])); if (o > R.off) { R.off = o; R.second = n / 120; } if (o > .02) { R.over++; R.wrong ||= { second: n / 120, off: o }; } R.mean += (o - R.mean) / ++lines; R.at = n / 120; if (!free) set(core, g.vehicle, T.subarray(i, i + ROW)); });
  core.record.play(Recorder.fromText(file.rec), true); R.to = s => { while (R.t < s && core.record.film) { core.step(); if (core.record.last && !(core.steps & 1)) { core.record.last = false; core.record.end(); } } core.camera.cut(); }; return R;
}
