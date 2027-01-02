// The game: loads the places in src/game/join/ one after the other and runs them. What belongs to a part stands in its own file there. Shape, order and stand-ins: docs/game.md
import * as PACE from '../frame/pace.js'; import * as THREE from 'three/webgpu'; import { makeCtx } from '../shared/ctx.js'; import { still } from '../shared/material.js'; import { create as gameCore } from '../core/index.js'; import { LIST } from './join/list.js'; import { Film } from '../frame/film.js'; import { rides, replay } from './ride.js'; import { pictures } from './net.js'; import { files } from '../shared/files.js'; import { AHEAD, CODE } from './ahead.js'; import { L, FORCED, memFor } from '../shared/level.js';
const SILENT = 90;                                            // seconds without a byte, without a file on its way and with the page awake, then a part counts as hung

export async function play(hud) {
  const G = (window.G ||= {}), q = new URLSearchParams(location.search), off = new Set((q.get('off') || '').split(',')), broken = new Set((q.get('break') || '').split(',')), parts = {}, faults = [], bad = {};
  if (!q.has('chance')) { let s = 20261224; Math.random = () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }      // the same flowers and the same world every time the page opens, so a ride can be played back later
  const warn = (what, e) => { const t = `${what}: ${String(e?.message || e).slice(0, 300)}`; if (!faults.includes(t)) { faults.push(t); console.warn('game, ' + t, e?.stack ? String(e.stack).slice(0, 900) : ''); } };
  // Only silence counts, not time: a slow line or a slow computer is no fault
  const net = G.net || { got: 0, open: 0 }, patient = (p, what) => new Promise((ok, no) => { let quiet = 0, last = performance.now(), had = -1; const t = setInterval(() => { const n = performance.now(), d = (n - last) / 1000, f = files.progress(9), got = net.got + f.got; last = n; if (got !== had || net.open || f.open) { had = got; quiet = 0; } else quiet += Math.min(d, 1.5); if (quiet > SILENT) { clearInterval(t); no(new Error(`${what}: nothing happened for ${SILENT} s`)); } }, 1000); Promise.resolve(p).then(v => { clearInterval(t); ok(v); }, e => { clearInterval(t); no(e); }); });
  if (G.net) files.patience = 330000;      /* net.js watches for silence and goes on where a file stopped */ pictures(THREE.ImageLoader);
  // The end of this start: the picture stands, a sentence says why, one click loads again. Never by itself, so it can never run in a circle
  let ctx = null, core = null, g = null, halted = false; const again = () => location.reload(), halt = (title, text) => { if (halted) return; halted = true; G.failed = title + '. ' + text; place(); try { core?.pause(true); } catch {} try { ctx?.renderer.setAnimationLoop(null); } catch {} hud.stop(title, text, again); };
  // Where he is, for the start after a fault (join/world.js reads gr-place). keep: only for the case that the tab dies without a word (src/pages/game.js)
  const place = keep => { try { const s = g?.vehicle?.road?.s; if (Number.isFinite(s) && G.game?.ready && !ctx.film) sessionStorage.setItem(keep ? 'gr-here' : 'gr-place', JSON.stringify([Math.round(s + (g.path.zero || 0)), Date.now()])); } catch {} };
  // Counts how often the graphics card gave up in this tab: the next start is lighter (src/shared/level.js). Not after the computer has slept, that is nobody's fault
  let seen = -1e9; document.addEventListener('visibilitychange', () => { seen = performance.now(); }); const fell = () => { let n = 1; try { n = (+sessionStorage.getItem('gr-fell') || 0) + (document.hidden || performance.now() - seen < 10000 ? 0 : 1); sessionStorage.setItem('gr-fell', n); } catch {} return n; };
  // An update that throws three times within ten seconds is left out from then on, the others go on. Without the core there is no game
  const safe = (name, f) => { let n = 0, good = 0; return (a, b) => { if (n > 2) return; try { f(a, b); if (n && ++good > 600) n = good = 0; } catch (e) { good = 0; warn(name + ' update', e); if (++n > 2) { bad[name] = true; parts[name] = 'stopped after errors'; if (name === 'core') halt('The game got stuck', 'Click to load again. You will be back at the same place.'); } } }; };

  // What this level needed at the last start on the builders' computer, all of it side by side and in that order (tools/pack/ahead.mjs writes the list), from the moment the level is known. The physics first, nothing moves without them. A part's own fetch finds its file here or on its way
  const line = () => { if (!G.net || L.film || q.has('hold') || q.has('noahead')) return; net.room = [96e6, 64e6, 40e6][L.mem]; if (hud.screen) hud.screen.side = AHEAD.length > 0; net.ahead(AHEAD.filter(([, m]) => m & 1 << L.mem).map(([u]) => u)); };
  ctx = await makeCtx({ ahead: line }); const { scene } = ctx, step = ctx.step, device = ctx.renderer.backend.device; let stuck = 0; ctx.step = async dt => { if (halted) return; try { await step(dt); stuck = 0; } catch (e) { warn('picture', e); if (++stuck > 30 && G.game?.ready) halt('The game got stuck', 'Click to load again. You will be back at the same place.'); } };
  // The page goes (closed, loaded again, another address): everything on the graphics card and in the sound is given back at once. Left to itself Chrome keeps the old game's memory while the new one loads (2 GB twice). A page brought back out of the browser's store starts anew
  addEventListener('pagehide', () => { halted = true; try { core?.pause(true); ctx.renderer.setAnimationLoop(null); } catch {} try { ctx.parts.sound?.dispose(); } catch {} try { device.destroy(); } catch {} }); addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
  device.lost.then(i => { if (i.reason === 'destroyed') return; const n = fell(); warn('graphics card gave up', new Error(i.message || i.reason || 'no word')); halt('The graphics card stopped', n > 2 ? `That was ${n} times now. Close other programs and other tabs, then click to load again.` : 'Click to load again' + (G.game?.ready ? '. You will be back at the same place.' : memFor({ ...L.who, fell: n }) > L.mem ? ' in a lighter version.' : '.')); });
  device.addEventListener?.('uncapturederror', e => { warn('graphics card', e.error); if (/OutOfMemory/.test(e.error?.constructor?.name) && !G.game?.ready && !ctx.film && L.mem < 2 && FORCED.mem === null) { fell(); halt('The graphics card is full', 'Click to load a lighter version.'); } });
  if (hud.screen) hud.screen.kind = '-' + L.mem; ctx.renderer.domElement.setAttribute('aria-label', 'Gold Road, driving game'); ctx.renderer.domElement.setAttribute('role', 'img');
  core = await ctx.add(gameCore, { spawn: { at: [0, 0, 0], yaw: 0 } }); core.player.floorLimit = -40; core.fault = warn;
  // What every place gets. part: what create or plain returned. real: true when it was create
  g = { THREE, ctx, scene, core, q, hud, warn, faults, ahead: urls => net.ahead?.(urls), part: {}, real: {}, mirrors: [], path: null, span: null, start: { at: [0, 0, 0], yaw: 0 }, get vehicle() { return this.part.driving; }, solid: (name, pieces) => core.world.loadCell(name, pieces, { now: true }) };
  core.input.may = () => !!G.game?.ready && !halted;            // a click while loading does not take the mouse away
  G.game = { parts, faults, g, files, quick: on => (G.game.pace?.quick || PACE.quick)?.(on), switch(name, on) { const j = LIST.find(j => j.name === name), p = g.part[name]; if (j?.switch) j.switch(on, g); else if (p?.group) p.group.visible = on; return parts[name]; } };

  const seat = () => {                                       // she starts in the seat: beside the door, then the core's own way in, before the first picture
    const v = g.vehicle, { yaw, at } = g.start, p = core.player, w = v ? core.vehicles.world(v, v.doors[0].at).slice() : at; core.spawn = p.start = { at: [w[0], w[1] + .02, w[2]], yaw }; p.place(...core.spawn.at, yaw); for (const s of p.safe) s.splice(0, 4, ...core.spawn.at, yaw);
    for (let i = 0; i < 60; i++) core.step(); if (v) { core.vehicles.enter(p, v); for (let i = 0; i < 1200 && p.state !== 'drive'; i++) core.step(); if (p.state !== 'drive') warn('start', new Error('she is not in the seat but in state ' + p.state)); } core.camera.turn(yaw); core.camera.cut(); for (let i = 0; i < 90; i++) core.update(1 / 60);      // places for drawing are only written in update(), and a paused core writes none
  };
  const running = [];
  let slim = 0;
  // Everything a part can start fetching before its turn: preload(g) in its join file. g.ahead([urls]) keeps the files until the part's own fetch asks for them, get(url, { rank }) of src/shared/files.js does the same with ranks
  for (const j of LIST) if (j.preload && j.create && !off.has(j.name)) try { Promise.resolve(j.preload(g)).catch(e => warn(j.name + ' preload', e)); } catch (e) { warn(j.name + ' preload', e); }
  for (const j of LIST) {
    const { name } = j, t0 = performance.now(), lack = j.needs?.filter(n => !g.real[n]) || []; let v = null; if (halted) return;
    if (j.skip?.(g)) { parts[name] = 'not needed'; continue; } hud.step(name);
    const had = { objects: new Set(scene.children), parts: new Set(Object.keys(ctx.parts)), pre: ctx.view?.pre.length, air: ctx.view?.air.length }; let dead = false;
    // the same as ctx.add, but a part that was given up and comes all the same is not let in any more
    const add = async (create, options) => { const p = await create(ctx, options); if (dead) { p.dispose?.(); throw new Error(name + ' came too late'); } ctx.parts[p.name] = p; if (p.group) scene.add(p.group); return p; }, own = new Proxy(g, { get: (t, k) => k === 'add' ? add : t[k] });
    if (j.create && !off.has(name) && !lack.length) try { v = await patient(j.create(own), name); if (broken.has(name)) throw new Error('broken on purpose'); g.real[name] = true; parts[name] = 'real, ' + Math.round(performance.now() - t0) + ' ms'; }
      catch (e) { dead = true; warn(name, e); scene.children.filter(o => !had.objects.has(o)).forEach(o => o.removeFromParent()); for (const k in ctx.parts) if (!had.parts.has(k)) delete ctx.parts[k]; if (ctx.view) { ctx.view.pre.length = had.pre; ctx.view.air.length = had.air; } }
    if (!g.real[name]) { parts[name] = !j.create && !j.plain ? 'empty' : j.plain ? 'stand-in' : 'left out' + (lack.length ? ', needs ' + lack : ''); if (j.plain) try { v = await j.plain(g); } catch (e) { warn(name + ' stand-in', e); parts[name] = 'missing'; v = null; } }
    g.part[name] = v ?? null; if (j.update && v) running.push(safe(name, dt => { if (broken.has(name + ':update')) throw new Error('broken on purpose'); j.update(dt, g); })); if (name === 'driving') seat();
    if (name === 'paint' && !ctx.film && !q.has('nosoon')) try { ctx.view?.soon(); slim = setInterval(() => { for (const b of ctx.slim || []) b.forget(); }, 300); /* asking for the shaders brings the shapes to the card: 130 MB of the page's own copies go while the driver still works */ } catch (e) { warn('shaders while loading', e); }      // all lights stand now, and they are part of every shader: what is there gets its shaders while she, the smoke and the sound still arrive
  }
  // Once per picture: core, then update() of the places in their order, then what the parts themselves brought with g.add, in the same order.
  let cuts = -1; const joined = { name: 'joined', update(dt) {
    for (const f of running) f(dt); const c = core.camera, v = g.vehicle; if (ctx.view) ctx.view.look.speed = v && core.player.state === 'drive' ? Math.abs(v.speed) : 0;
    if (c.cuts !== cuts) { if (cuts >= 0 && ctx.view) { ctx.view.cut(); for (const n of ['car', 'her']) if (g.part[n]?.group) still(g.part[n].group); } cuts = c.cuts; } } };
  ctx.parts = Object.fromEntries([['core', core], ['joined', joined], ...Object.entries(ctx.parts).filter(([k]) => k !== 'core')]); for (const k in ctx.parts) { const p = ctx.parts[k]; if (p.update && k !== 'joined') p.update = safe(k, p.update.bind(p)); }

  if (halted) return; const t0 = performance.now(); if (!q.has('hold')) core.pause(true); hud.step('shaders'); ctx.later = true; await ctx.start(); if (halted) return; parts.start = Math.round(performance.now() - t0) + ' ms'; if (!ctx.view) warn('frame', new Error('drawn plain'));
  if (ctx.view) G.film = new Film(ctx.view); Object.assign(G, { core, car: g.vehicle, path: g.path, g, hud, THREE }); for (const j of LIST) if (j.ready && g.part[j.name]) try { await j.ready(g); } catch (e) { warn(j.name + ' ready', e); }
  { const t = performance.now(); hud.step('last'); try { await ctx.done?.(); } catch (e) { warn('last shaders', e); } if (q.has('hold')) hud.clear(); /* tools and film: the step above put the sheet back over the picture */ clearInterval(slim); parts.last = Math.round(performance.now() - t) + ' ms'; if (ctx.early) parts.shaders = JSON.stringify(ctx.early.count); try { g.part.plants?.forget?.(); } catch (e) { warn('plants, memory', e); } }
  if (halted) return; if (!G.at /* the public web version keeps no rides */ && !q.has('hold') && !ctx.film && !q.has('noride') && (!navigator.webdriver || q.has('rides'))) { G.game.rides = rides(g); if (G.eyes) import('./eyes.js').then(m => { m.eyes(g, G.game.rides.name, G.game.rides.at); m.health(g, G.game.rides.name, G.game.rides.at); }); } G.game.replay = (file, free) => replay(g, file, free);
  if (!ctx.film && ctx.view?.size && !q.has('hold') && !q.has('nopace') && (!navigator.webdriver || q.has('pace') || q.has('ratio'))) G.game.pace = PACE.pace(ctx.view, { fixed: +q.get('ratio') || 0, idle: () => g.core.paused }); if (G.game.pace && !document.hidden) await G.game.pace.first(); /* a tab in the background gets no pictures and one tick of the clock a second: on his Mac 6 s went by there for nothing */      // the inner picture follows the card (src/frame/pace.js)
  if (G.game.pace?.pick?.mac) G.game.rides?.trace(G.game.pace);
  if (G.game.pace && L.quick) G.game.quick(true);
  if (!q.has('hold') && !ctx.film) {
    core.on('pause', on => dispatchEvent(new Event(on ? 'game-off' : 'game-on')));      // play.js on snooptyx.dev counts the time somebody drives
    core.on('pause', on => { if (!on) try { sessionStorage.removeItem('gr-place'); } catch {} }); setInterval(() => { if (!core.paused) place(true); }, 5000);
    if (!navigator.webdriver) addEventListener('beforeunload', e => { if (!core.paused && !halted) { e.preventDefault(); e.returnValue = true; } });      // Cmd+W, Ctrl+W, a swipe back while he drives: the browser asks first
  }
  G.game.code = CODE; G.game.unused = net.forget?.() || []; if (G.game.unused.length) console.warn('game: fetched for nothing, run tools/pack/ahead.mjs again: ' + G.game.unused.join(' '));
  G.game.ready = true; console.log('game ready', JSON.stringify(parts), 'faults', faults.length);
}
