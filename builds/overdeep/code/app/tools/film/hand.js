// A person at the mouse. Loaded after ../clip/pilot.js. The numbers come from measured play:
// the eye is late, the hand moves in short pushes that land near the target and not on it, rests, then corrects. Bursts run on past the kill.
const HN = { R: () => .5, mv: [], hist: [], next: 0, id: null, vy: 0, vp: 0, err: 9, gy: 1, shots: 0 };
const handSeed = n => { let s = (n * 7919 + 13) % 2147483647; HN.R = () => (s = (s * 48271) % 2147483647) / 2147483647; Object.assign(HN, { mv: [], hist: [], next: 0, id: null, vy: 0, vp: 0, err: 9, gy: 1, shots: 0 }); };
const rr = (a, b) => a + (b - a) * HN.R(), gauss = () => Math.sqrt(-2 * Math.log(HN.R() + 1e-9)) * Math.cos(6.2832 * HN.R()), pick = (...l) => l[Math.floor(HN.R() * l.length) % l.length];
const push01 = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * x * (20 - 45 * x + 36 * x * x - 10 * x * x * x); // how far a push has come: fast start, soft landing
const dirTo = (x, y, z) => { const c = G.cam.position, dx = x - c.x, dy = y - c.y, dz = z - c.z; return [Math.atan2(-dx, -dz), clamp(Math.atan2(dy, Math.hypot(dx, dz)), -1.45, 1.45)]; };
// one frame of the hand. g: { id, y, p, w (how exact, radians), track (follow what moves), calm (a look around, no hurry), late (seconds before the hand starts) } or null for a resting hand
const hand = (t, g) => {
  const dt = 1 / 60, cp = Math.cos(P.pitch); let dy = 0, dp = 0; HN.mv = HN.mv.filter(m => { const a = push01((t - m.t) / m.D), b = push01((t + dt - m.t) / m.D); dy += m.y * (b - a); dp += m.p * (b - a); m.left = 1 - b; return b < 1; });
  let gy = 0, gp = 0; if (g) {
    if (g.id !== HN.id) { HN.id = g.id; HN.hist.length = 0; HN.next = t + (g.late ?? 0); HN.gy = rr(.84, 1.02); let vy = 0, vp = 0; for (const m of HN.mv) { const x = (t + dt - m.t) / m.D, q = x > 0 && x < 1 ? 60 * x * x * (1 - x) ** 3 / m.D : 0; vy += m.y * q; vp += m.p * q; } HN.vy += vy; HN.vp += vp; HN.mv.length = 0; } HN.hist.push([t, g.y, g.p]); if (HN.hist.length > 40) HN.hist.shift();
    const lag = g.calm ? .05 : .075, at = s => { let i = HN.hist.length - 1; while (i > 0 && HN.hist[i][0] > s) i--; return HN.hist[i]; }, a = at(t - lag), b = at(t - lag - .07), q = Math.max(a[0] - b[0], 1e-3), vy = q > .02 ? wrap(a[1] - b[1]) / q : 0, vp = q > .02 ? (a[2] - b[2]) / q : 0;
    if (g.track && t > HN.next - .12) { const L = lag + .03; gy = clamp(vy * HN.gy + clamp(wrap(a[1] + vy * L - P.yaw), -.12, .12) * 5, -3.4, 3.4); gp = clamp(vp * HN.gy + clamp(a[2] + vp * L - P.pitch, -.12, .12) * 5, -2, 2); }
    let ry = 0, rp = 0; for (const m of HN.mv) { ry += m.y * m.left; rp += m.p * m.left; } const ey = wrap(a[1] + vy * lag * .9 - P.yaw) - ry - dy, ep = a[2] + vp * lag * .9 - P.pitch - rp - dp, e = Math.hypot(ey * cp, ep), w = g.w || .03;
    if (t >= HN.next && e > w * (g.track ? .55 : 1)) { const big = e > w * 3.2, k = g.calm ? rr(.93, 1.03) : big ? (HN.R() < .34 ? rr(1.03, 1.13) : rr(.86, .98)) : rr(.75, 1.1), n = gauss() * (g.calm ? .02 : .045), W = Math.max(w, .02); let D = (.075 + .042 * Math.log2(1 + e / W)) * rr(.9, 1.12); const top = g.calm ? 1.7 : 4.6; if (g.calm) D *= 1.9; D = Math.max(D, e * 2.07 / top); HN.mv.push({ t, D, y: ey * k - ep * n / cp, p: ep * k + ey * n, left: 1 }); HN.next = t + D * rr(.82, .97) + (g.calm ? rr(.12, .4) : rr(.045, .12)); }
    HN.err = Math.hypot(wrap(g.y - P.yaw) * cp, g.p - P.pitch);
  } else { HN.err = 9; HN.id = null; }
  const f = 1 - Math.exp(-dt / .04); HN.vy += (gy - HN.vy) * f; HN.vp += (gp - HN.vp) * f; dy += HN.vy * dt; dp += HN.vp * dt;
  if (G.gun.shots !== HN.shots) { HN.shots = G.gun.shots; HN.pull = rr(.0014, .0036); } if (HN.pull) { const u = HN.pull * .22; HN.pull -= u; if (HN.pull < 2e-4) HN.pull = 0; dp -= u; } // pulls down against the recoil, never quite right
  const s = P.sens * (1 - (G.gun.aimK || 0) * .42); I.dx = -dy / s; I.dy = -dp / s; M.err = HN.err;
};
// legs: which keys are down for how long. A finger leaves one key a moment before the other goes down
const LG = { t: 0, x: 0, z: 0, X: 0, Z: 0, gap: 0, dodge: 0 };
const legs = (t, dx, dz) => { const dt = 1 / 60; if (dx !== LG.X && LG.X && dx) LG.gap = rr(.03, .07); LG.X = dx; LG.Z = dz; if ((LG.gap -= dt) > 0) dx = 0; I.x = dx; I.z = dz; I.run = false; };
// a fight. o: way [x, z] the player wants to get to, back (never gives ground), aim (uses the sight from afar), far (does not look at animals further away)
const FI = { tg: null, at: 0, seen: new Map(), off: null, offT: 0, down: 0, up: 0, burst: 0, kill: -9, aimT: -9, dodged: null, legT: 0, lx: 1, lz: 0, open: null };
const fightReset = () => { LG.dodge = 0; Object.assign(FI, { tg: null, at: 0, seen: new Map(), off: null, offT: 0, down: 0, up: 0, burst: 0, kill: -9, aimT: -9, dodged: null, legT: 0, lx: 1, lz: 0 }); Object.assign(LG, { x: 0, z: 0, X: 0, Z: 0, gap: 0 }); };
const flat = m => Math.hypot(m.p.x - P.p.x, m.p.z - P.p.z), angOf = m => Math.abs(wrap(Math.atan2(-(m.p.x - P.p.x), -(m.p.z - P.p.z)) - P.yaw));
const duel = (t, list, o = {}) => {
  const dt = 1 / 60, L = list.filter(m => m.active && m.alive && m.st !== 'plant' && flat(m) < (o.far || 40)); for (const m of L) if (!FI.seen.has(m)) FI.seen.set(m, t + (angOf(m) < .75 ? rr(.12, .24) : rr(.30, .55)));
  const val = m => flat(m) * (m === FI.tg ? .55 : 1) * (1 + angOf(m) * .55) * ({ charge: .5, wind: .3, leap: .22, back: .9, rise: 1.0, stalk: 1, stagger: .65 }[m.st] || 1), B = L.filter(m => t >= FI.seen.get(m)).sort((a, b) => val(a) - val(b))[0];
  if (FI.tg && !FI.tg.alive && FI.kill < FI.at) { FI.kill = t; FI.lin = t + rr(.10, .22); FI.up = Math.max(FI.up, t + rr(.07, .17)); }
  if (B && B !== FI.tg && (!FI.tg || (FI.tg.alive ? t - FI.at > .55 : t > FI.lin))) { FI.tg = B; FI.at = t; FI.ads = HN.R() < .6; FI.offT = 0; FI.kill = -9; FI.burst = 0; if (!o.stay) FI.legT = Math.min(FI.legT, t + rr(.05, .2)); }
  const crowd = L.filter(m => flat(m) < 9.5).length, close = L.reduce((b, m) => Math.min(b, flat(m)), 99), dry = G.gun.ammo <= 0 || G.gun.rl >= 0; if (G.gun.rl < 0 && !G.gun.alt && t > FI.kill + .12 && t > FI.up + .1 && ((G.gun.ammo <= 7 && close > 6.5 && !L.some(m => ['leap', 'wind'].includes(m.st))) || (G.gun.ammo <= 15 && close > 13))) I.reload = true; const m = FI.tg; if (!m || (!m.alive && t > FI.lin + .05 && !B)) { I.fire = I.aim = false; return null; }
  const d = flat(m), high = m.st === 'leap' || d < 3.6; if ((FI.offT -= dt) < 0) { FI.offT = rr(.5, 1.1); FI.off = [gauss() * .10, gauss() * .09, HN.R() < .45 ? .12 : .62]; }
  const c = m.world('head', new V3(), 0, .15).lerp(m.world('spine_4', new V3(), .05), high ? .7 : FI.off[2]); c.x += FI.off[0]; c.y += FI.off[1]; c.z -= FI.off[0]; let [y, p] = dirTo(c.x, c.y, c.z); p = Math.max(p, o.low ?? -1.4); const w = Math.atan(.30 / Math.max(1.2, d));
  hand(t, { id: 'm' + m.id + '_' + FI.at.toFixed(2), y, p, w: w * .8, track: m.alive && !(m.st === 'leap' && d < 2.5), late: .02 });
  // the finger: goes down a little early, stays down a little long
  const busy = G.gun.rl >= 0 || G.gun.alt > 0, near = d < 6.5 || ['leap', 'wind', 'charge'].includes(m.st), want = m.alive && !busy && t > (o.hold ?? -9) && t - FI.at > .10 && HN.err < w * (near ? 3.0 : 2.0) && t >= FI.burst;
  if (want && t >= FI.up) { FI.down = t; FI.up = t + (d > 8.5 ? rr(.26, .5) : rr(.45, .95)); } if (t > FI.up && FI.down > FI.burst) FI.burst = t + (d > 8.5 ? rr(.12, .26) : rr(.03, .12)); I.fire = !busy && t < FI.up && t >= FI.down && FI.down > 0; if (HN.err > w * 5.5 && m.alive) I.fire = false;
  if (o.aim && d > (o.aim === true ? 7.2 : o.aim) && FI.ads !== false && m.alive && !busy && t - FI.at > .14) FI.aimT = t + rr(.10, .24); if (d < 5.2) FI.aimT = Math.min(FI.aimT, t); I.aim = t < FI.aimT;
  // the legs
  if (t > FI.legT) { FI.legT = t + rr(.30, .85); { const side = m.v.x * Math.cos(P.yaw) - m.v.z * Math.sin(P.yaw); FI.lx = HN.R() < .22 ? 0 : Math.abs(side) > 1 && HN.R() < .72 ? Math.sign(side) : -Math.sign(FI.lx || 1); } FI.lz = d < 4.6 || (crowd > 1 && d < 7.5) || (dry && d < 10) ? (o.back ? 0 : -1) : d > 8 ? (HN.R() < .7 ? 1 : 0) : HN.R() < .28 ? 1 : HN.R() < .3 ? -1 : 0; }
  let lx = FI.lx, lz = FI.lz; if (m.st === 'leap' && FI.dodged !== m && d < 6.5) { FI.dodged = m; FI.legT = t + rr(.5, .75); LG.dodge = FI.legT; FI.lx = lx = pick(-1, 1); FI.lz = lz = 0; if (HN.R() < (o.jump ?? .25)) I.jump = true; } if (m.alive && d < 3 && !o.back && m.st !== 'leap') lz = -1;
  if (o.way && close > 9.5 && LG.dodge < t) { const s = Math.sin(P.yaw), q = Math.cos(P.yaw), ax = o.way[0] - P.p.x, az = o.way[1] - P.p.z, l = Math.hypot(ax, az); if (l > (o.roam || 4)) { const f = (-ax * s - az * q) / l, r = (ax * q - az * s) / l; if (Math.abs(r) > .45) lx = Math.sign(r); if (Math.abs(f) > .45 && !(f > 0 && (d < 5 || crowd > 1))) lz = Math.sign(f); } }
  legs(t, lx, lz); return m;
};
// running along the walk: the camera rests, steers in small pushes when the way bends, and looks at things for a moment. looks: [[from, to, () => [x, y, z]], ...]
const WK = { id: 0, y: 0, p: 0, t: -9 };
const stroll = (t, far, up, looks = [], run = true, o = {}) => {
  const p = P.p, s = looks.find(l => t >= l[0] && t < l[1]), a = o.to || ahead(p.x, p.z, far), q = o.to || ahead(p.x, p.z, 5.5); let g; if (s) { const [y, h] = dirTo(...s[2]()); g = { id: 'l' + s[0], y, p: h, w: .05, calm: s[3] !== 1, track: true }; } else { const y = Math.atan2(-(a[0] - p.x), -(a[1] - p.z)); if (Math.abs(wrap(y - WK.y)) > .10 || t - WK.t > 1.4 || WK.s !== !!s) { if (Math.abs(wrap(y - WK.y)) > .10 || WK.s !== !!s) { WK.id++; WK.y = y; WK.p = up + rr(-.03, .03); } WK.t = t; } g = { id: 'w' + WK.id, y: WK.y, p: WK.p, w: .045, calm: true }; } WK.s = !!s;
  hand(t, g); keys(q[0] - p.x, q[1] - p.z, run); I.fire = I.aim = false; };
