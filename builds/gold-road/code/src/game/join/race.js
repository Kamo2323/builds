// The lap: start line on the road, lap and time at the top left, round map at the bottom left (src/race, docs/race.md). With &hold (tools, film) nothing of it is there, &hold&race shows it.
import { Route, Laps, clock } from '../../race/laps.js'; import { MiniMap } from '../../race/map.js'; import { Gate } from '../../race/gate.js';
export const LINE = 507.8;                                                             // metre of the loop: the metal strip across the road in front of the car (joint 17 of the pink road)
const NOSE = 2.1, CSS = `#gr-lap,#gr-map{position:fixed;left:4.2vh;pointer-events:none;opacity:0;transition:opacity .6s}.gr-race #gr-lap.on,.gr-race #gr-map{opacity:1}
#gr-map{bottom:4.2vh;width:max(168px,25vh);aspect-ratio:1;border-radius:50%;overflow:hidden;background:#0d1522b8;box-shadow:0 0 0 .3vh #ffffffd9,0 .2vh 1.6vh #0008}#gr-map canvas{display:block;width:100%;height:100%}
#gr-lap{top:3.6vh;color:#fff;font:600 max(20px,2.5vh)/1.15 "Segoe UI",system-ui,sans-serif;letter-spacing:.06em;text-shadow:0 0 .35em #000b,0 .08em .12em #0008;font-variant-numeric:tabular-nums}#gr-lap b{display:block;font:400 max(30px,4.8vh)/1.1 "Segoe UI",system-ui,sans-serif;letter-spacing:-.01em}#gr-lap small{display:block;font:600 max(20px,2.1vh)/1.4 "Segoe UI",system-ui,sans-serif;letter-spacing:.01em;opacity:.92;min-height:1.4em}
.gr#gr-fps{left:auto;right:16px;text-align:right}`;
const keep = v => { try { if (v === undefined) return +localStorage.getItem('gr-best') || null; localStorage.setItem('gr-best', v.toFixed(3)); } catch { return null; } };
export default { name: 'race', order: 165, needs: ['world'], skip: g => !g.map?.loop || g.q.has('hold') && !g.q.has('race') || g.q.has('norace'),
  async create(g) {
    try { await Promise.race([document.fonts.load('600 200px Jost', 'START'), new Promise(r => setTimeout(r, 3000))]); } catch {}      // the letters of the start screen, they are there long before
    const L = g.map.loop, o = L.at(LINE), route = new Route(L), css = document.createElement('style'); css.textContent = CSS; document.head.append(css); const gate = new Gate(o), lap = document.createElement('div'); lap.id = 'gr-lap'; const n = lap.appendChild(document.createElement('span')), t = lap.appendChild(document.createElement('b')), more = lap.appendChild(document.createElement('small')); document.body.append(lap);
    const R = { name: 'race', group: gate.group, gate, route, laps: new Laps(L.length, LINE, keep()), map: new MiniMap(g.map, route, LINE), el: { lap, n, t, more }, told: '', shown: null, last: 0, far: 0, words: 0, dispose() { css.remove(); lap.remove(); R.map.el.remove(); } };
    g.scene.add(gate.group); g.core.on('pause', () => R.show?.()); return R;
  },
  update(dt, g) {
    const R = g.part.race, { core } = g, v = g.vehicle, p = core.player, on = !core.paused && (g.q.has('hold') || !!g.part.menu?.begun || !g.part.menu); if (on !== R.shown) { R.shown = on; document.body.classList.toggle('gr-race', on); if (on) R.gate.wish = 1; }
    if (core.paused) return; const q = v.pose, at = v.thing.position, f = R.route.find(at.x + q.fwd.x * NOSE, at.y, at.z + q.fwd.z * NOSE), now = core.time, gone = now - R.last; R.last = now;
    let said = ''; if (p.state !== 'drive' || gone >= .5 || gone < 0) R.laps.was = null; else if (gone > 0) said = R.laps.update(f.s, f.on, now, gone);      /* a fast screen shows pictures without a step of the game in between: nothing has moved, nothing is forgotten */ if (said) { R.gate.cross(f.side); R.el.lap.classList.add('on'); R.words = said === 'lap' ? now + 6 : 0; if (said === 'lap' && R.laps.record) keep(R.laps.best); }
    if (R.laps.lap) { const L = R.laps, a = clock(L.time(now)); if (a !== R.told) { R.el.t.textContent = R.told = a; const n = 'LAP ' + L.lap, b = now < R.words && !L.record ? `Last ${clock(L.last)}   Best ${clock(L.best)}` : L.best !== null ? (now < R.words ? 'New best ' : 'Best ') + clock(L.best) : ''; if (R.el.n.textContent !== n) R.el.n.textContent = n; if (R.el.more.textContent !== b) R.el.more.textContent = b; } }
    R.gate.update(dt); const E = g.ctx.camera.position, o = R.gate.mesh, G = R.route.p, i = Math.round(LINE / R.route.step) * 3; o.visible = Math.hypot(E.x - G[i], E.z - G[i + 2]) < 420;
    if (!on) return; const car = p.state === 'drive', yaw = Math.atan2(q.fwd.x, q.fwd.z);
    if (car) R.map.draw(dt, { x: at.x, z: at.z, yaw, s: f.s, speed: Math.abs(v.speed) }); else { const m = p.mover, e = R.route.find(m.x, m.y, m.z); R.map.draw(dt, { x: m.x, z: m.z, yaw: core.camera.yaw, s: e.s, speed: 0, arrow: m.yaw - core.camera.yaw, car: [at.x, at.z, yaw] }); }
  },
  switch(on, g) { const R = g.part.race; R.gate.group.visible = on; R.map.el.style.display = R.el.lap.style.display = on ? '' : 'none'; },
};
