// The extra parts of the 60 second video. Loaded after x2.js: --shots=x2.js+x3.js
Object.assign(SHOTS, {
  // the red forest as a player meets it: a run down the path, a red plant stands up right in front, more come down the path
  wood: () => { begin(SD, 40); for (const p of g.packs) p.live = true; const z0 = -103, x0 = onZ(z0), a0 = ahead(x0, z0, 9); place(x0, z0, toYaw(x0, z0, a0[0], a0[1]), .04, 7.4); G.mobs.max = 3; let ph = 'run', lastN = -9; const l = [], on = (z, b) => { const x = onZ(z), y = toYaw(x, z, onZ(z - 3), z - 3); return [x + Math.cos(y) * b, z - Math.sin(y) * b]; };
    // when, z, metres to the side, how it starts
    const plan = [[-9, -114.2, .5, 'plant'], [1.5, -128, -.8, 'charge'], [2.2, -130.5, 1.7, 'charge'], [3.0, -121.5, -3.4, 'rise'], [3.7, -131, .2, 'charge'], [4.6, -123.5, 2.8, 'rise'], [5.3, -132, -1.2, 'charge']];
    return { pre: .5, len: 9, ph: () => ph, ...stepT(t => { while (plan.length && t >= plan[0][0]) { const [, z, b, st] = plan.shift(), m = spawn(...on(z, b), st, { size: 1.2 + (l.length % 3) * .05, wait: .2 }); if (st === 'charge') { G.mobs.tk.add(m); m.v.set(P.p.x - m.p.x, 0, P.p.z - m.p.z).setLength(8); } m.wait = .4 + (l.length % 3) * .35; l.push(m); }
      const f = l[0]; if (f && f.st === 'plant' && flat(f) < 7.6) { f.st = 'rise'; f.t = 0; } for (const m of l) if (m.active && flat(m) < 1.9 && t - lastN > .3) { lastN = t; note('NEAR@' + t.toFixed(2)); }
      if (ph === 'run') { stroll(t, 12, .03, [], true); if (f && f.st !== 'plant') { ph = 'fight'; note('fight@' + t.toFixed(2)); } return; }
      const m = duel(t, l, { way: ahead(P.p.x, P.p.z, 10), roam: 6, aim: 9.5 }); if (P.p.z < -117.5 && I.z > 0) I.z = 0; if (!m) { if (l.length > 6 && l.every(q => !q.alive)) stroll(t, 12, .02, [], true); else { stroll(t, 12, .0, [], false); if (P.p.z < -117.5) stop(); } } }) }; },
  // over the bridge beside the river that climbs into the sky. One Fanback comes the other way, the player slides under it
  climb: () => { begin(SD, 40); const A = [-6.5, -286.5], B = [33, -307.2], at = k => [A[0] + (B[0] - A[0]) * k, A[1] + (B[1] - A[1]) * k], s = at(.06), e = at(1.05), far = { to: e }; place(...s, toYaw(...s, ...e), .06, 7.4); let f = null, ph = 'run', pt = 0, sy = 0, by = null, dn = null; const go = (p, t) => { ph = p; pt = t; note(p + '@' + t.toFixed(2)); };
    return { pre: .5, len: 7.5, ph: () => ph, ...stepT(t => {
      if (t > 1.0 && !f) { const q = at(.97); f = spawn(...q, 'charge', { size: 1.3, wait: .1 }); G.mobs.tk.add(f); f.v.set(P.p.x - f.p.x, 0, P.p.z - f.p.z).setLength(7); }
      if (ph === 'run') { stroll(t, 14, .04, [[.1, 1.15, () => [15.5, 66, -326]]], true, far); if (f && t > 1.2) go('meet', t); }
      else if (ph === 'meet') { duel(t, [f], { way: e, roam: 1, aim: 99 }); keys(e[0] - P.p.x, e[1] - P.p.z, true); if (!f.alive) go('on', t); else if (flat(f) < 10.5 && angOf(f) < .7) { sy = P.yaw; I.slide = true; go('slip', t); } }
      else if (ph === 'slip') { const u = t - pt, c = f.world('spine_2', new V3(), -.05), [y, p] = dirTo(c.x, c.y, c.z), gone = !f.alive || (f.p.x - P.p.x) * -Math.sin(sy) + (f.p.z - P.p.z) * -Math.cos(sy) < .5; if (!f.alive && !dn) dn = t; if ((!gone || (dn && t - dn < .3 && f.active)) && !by) { hand(t, { id: 'slip', y, p, w: .07, track: true, late: .02 }); I.fire = u > .02 && HN.err < .26; } else { by ??= t; I.fire = t - by < .14; stroll(t, 13, .05, [], true, far); } keys(e[0] - P.p.x, e[1] - P.p.z, true); if (P.slideT > 0 && P.slideK < .01 && u < .05) I.slide = true; if (by && t - by > .3 && !P.slideT) go(f.alive ? 'turn' : 'on', t); }
      else if (ph === 'turn') { const m = duel(t, [f], { aim: 9 }); if (!m) go('on', t); }
      else { const u = t - pt; stroll(t, 13, .05, [[pt + .1, pt + 2.4, () => [15.5, 112, -326]]], u < 1.2, far); if (u > 1.6) stop(); }
    }) }; },
});
