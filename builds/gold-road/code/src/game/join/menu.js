// Start picture, pause, keys, credits (src/menu, docs/start.md), help line, prompt for E, frames per second on F3. Owner: the builder of the start. With &hold (tools, film) nothing of it is there. g.hud: src/game/hud.js
import { L } from '../../shared/level.js';
import { Orbit } from '../../menu/orbit.js';
const HELP = { car: 'W A S D drive     Space drift     Mouse look     E get out     R back on the road', foot: 'W A S D walk     Shift run     Space jump     Mouse look     E get in     R back to the car' };
const keep = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch { return null; } };
// what both have: click to start, F3
function base(g, M, begin) {
  const { core, hud, ctx } = g, canvas = ctx.renderer.domElement; let show = false, n = 0, last = performance.now(), prev = last, slow = 0;
  canvas.addEventListener('mousedown', () => { if (core.paused && window.G.game.ready) begin(); });
  if (!ctx.film && !g.q.has('hold')) core.on('pause', paused => hud.playing?.(!paused));
  core.input.onPad = k => { if ((k === 'Pad0' || k === 'Pad9') && window.G.game.ready) begin(); };                  // gamepad: A or Menu starts and carries on
  core.input.onFree = () => hud.help('The browser keeps the mouse. Hold a mouse button and move to look around', 12);
  addEventListener('keydown', e => { if (e.code === 'F3') { e.preventDefault(); show = !show; if (!show) hud.fps(''); } });
  core.on('frame', () => { if (M.echo) return; const t = performance.now(), G = window.G, F = g.faults; slow = Math.max(slow, t - prev); prev = t; n++; if (t - last < 500) return; const f = n * 1000 / (t - last); if (show) hud.fps(`${f.toFixed(0)} pictures a second   ${(1000 / f).toFixed(1)} ms   slowest ${slow.toFixed(0)} ms\n${(g.vehicle.speed * 3.6).toFixed(0)} km/h   ${canvas.width} x ${canvas.height}${G.kept ? '\nOLD COPY, a file does not build: ' + G.kept.slice(0, 160) : ''}${F.length ? '\n' + F.length + ' faults, first: ' + F[0].slice(0, 160) : ''}`); G.game.fps = f; n = 0; last = t; slow = 0; });
  return M;
}
export default { name: 'menu', order: 170,
  create(g) {
    const { core, hud, ctx } = g, S = hud.screen /* made by src/pages/game.js long before */, M = { begun: false, foot: false, told: '', seen: 0, open: false, screen: S, orbit: new Orbit(ctx.camera, g.start) }; if (!S) return base(g, M, () => core.pause(false));
    // sound, mouse and picture, kept for the next time. Quicker: the cheapest steps of src/shared/level.js (src/frame/pace.js), or a smaller inner picture where nothing steers that
    let loud = +(keep('gr-loud') ?? 1), quick = Number(L.quick); const sound = () => g.part.sound?.volume?.(loud * loud), V = ctx.view, whole = V?.ratio || 1, size = () => { if (window.G.game?.pace) return window.G.game.quick(!!quick); if (V && V.ratio !== whole * (quick ? 1.3 : 1)) { V.ratio = whole * (quick ? 1.3 : 1); V.size(); } };
    S.slider('Sound', loud, v => { loud = v; keep('gr-loud', v); sound(); });
    if (V && !ctx.film) S.pick('Picture', ['Sharp', 'Quicker'], quick, i => {
      quick = i; keep('gr-quick', i); size();
      if (L.laptop) S.say('Click to carry on', !!i === L.light ? '' : 'Reload for the new texture and resolution settings.');
    });
    const turn = +(keep('gr-mouse') ?? 1), look = core.input.settings.look, speed = v => { core.input.settings.look = look * v; }; speed(turn); S.slider('Mouse', turn, v => { keep('gr-mouse', v); speed(v); }, { min: .4, max: 2.5, step: .05 });
    M.settle = () => { if (quick && !ctx.film) size(); g.part.sound?.ready?.then(sound); };
    core.on('pause', on => { if (on) { if (M.begun) S.pause(); return; } sound(); S.clear(); if (!M.begun) { M.begun = true; if (M.open && !core.camera.replay) M.orbit.go(); hud.help(HELP.car); } });
    const begin = () => { if (!S.credits) core.pause(false); }; addEventListener('keydown', e => { if (e.code !== 'Enter' || e.repeat || !core.paused || !window.G.game.ready || e.target?.closest?.('button')) return; begin(); core.input.lock?.(); });
    return base(g, M, begin);
  },
  // should the menu itself fail: the old sheet
  plain(g) {
    g.hud.screen?.remove(); g.hud.screen = null; const { core, hud } = g, M = { begun: false, foot: false, told: '', plain: true }; core.on('pause', on => on ? hud.say('Gold Road', M.begun ? 'Click to carry on' : 'Click to start') : hud.clear());
    return base(g, M, () => { core.pause(false); if (!M.begun) { M.begun = true; hud.help(HELP.car); } });
  },
  ready(g) { const M = g.part.menu; if (g.q.has('hold')) g.hud.clear(); else if (M.plain) g.hud.say('Gold Road', 'Click to start'); else M.settle(); },
  update(dt, g) {
    const p = g.core.player, M = g.part.menu, on = p.state === 'foot', u = on && g.core.use.current; const text = u ? g.core.input.label('use') + '   ' + u.text : ''; if (text !== M.told) g.hud.use(M.told = text);
    if (on && !M.foot && !g.core.paused) { M.foot = true; g.hud.help(HELP.foot); }
    if (!M.screen) return; if (!M.begun) { if (g.core.paused) { M.echo = true; g.core.tell('frame', dt || 1 / 60, g.core.alpha); M.echo = false; }      /* a paused core moves nobody, so she would stand up through the roof of the car. This poses her in the seat, breathing */
      M.orbit.wait(M.open ? Math.min(dt, .05) : 0); if (!M.open && window.G.game.ready && ++M.seen > 8) { M.open = true; M.screen.live(); } } else M.orbit.glide(dt);      // the core has written its own camera just before
  },
};
